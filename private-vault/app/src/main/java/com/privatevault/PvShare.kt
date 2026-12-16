package com.privatevault

import java.io.ByteArrayInputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.io.SequenceInputStream
import java.math.BigInteger
import java.nio.ByteBuffer
import java.security.AlgorithmParameters
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.MessageDigest
import java.security.PrivateKey
import java.security.PublicKey
import java.security.SecureRandom
import java.security.Signature
import java.security.interfaces.ECPrivateKey
import java.security.interfaces.ECPublicKey
import java.security.spec.ECFieldFp
import java.security.spec.ECGenParameterSpec
import java.security.spec.ECParameterSpec
import java.security.spec.ECPoint
import java.security.spec.ECPrivateKeySpec
import java.security.spec.ECPublicKeySpec
import java.util.Base64
import javax.crypto.Cipher
import javax.crypto.KeyAgreement
import javax.crypto.Mac
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/** A package or identity string was rejected. The message is shown to the user. */
class ShareException(msg: String) : IOException(msg)

/**
 * Vault-to-vault sharing, formats PVS1 (package) and PVID1 (identity) exactly as in
 * private-vault-spec/SHARE_FORMAT.md. Pure JVM (no android.* imports) so it is unit-tested against
 * the shared test vectors. Sealing and opening are streaming: two 1 MiB buffers, whatever the size.
 */
object PvShare {
    const val CHUNK = 1 shl 20
    const val PUB = 65
    const val ID = 2 * PUB
    const val HEADER = 4 + PUB + PUB + 32 + 32
    const val MAX_META = 65536
    const val MAX_NAME = 64
    private const val NONCE = 12
    private const val TAG = 16
    private const val REC = NONCE + CHUNK + TAG
    private const val PREFIX = "PVID1:"
    private val MAGIC = "PVS1".toByteArray(Charsets.US_ASCII)
    private val rng = SecureRandom()

    /** [priv] is the 32-byte big-endian scalar, [pub] the 65-byte uncompressed point. */
    class KeyPair(val priv: ByteArray, val pub: ByteArray)

    class Identity(val agreePub: ByteArray, val signPub: ByteArray, val name: String) {
        val id: ByteArray get() = agreePub + signPub
    }

    /** [rot] = clockwise degrees to turn the decoded media for upright display (0, 90, 180 or 270). */
    class Meta(val mime: String, val name: String, val added: Long, val rot: Int = 0)

    /**
     * Only the numbers 0, 90, 180 and 270 count (a parsed JSON integer is a Long here, an Int in org.json);
     * anything else (string, fraction, 45, null, absent) is 0, never an error. Like the reference (JS numbers),
     * 90.0 and 9e1 are the number 90; Json.number() gives a Double for them.
     */
    fun displayRotation(v: Any?): Int {
        val n = when (v) { is Long -> v; is Int -> v.toLong(); is Double -> if (v % 1.0 == 0.0) v.toLong() else return 0; else -> return 0 }
        return if (n == 90L || n == 180L || n == 270L) n.toInt() else 0
    }

    /** [media] delivers the plaintext; it returns end-of-stream only after every record has authenticated. */
    class Opened(val meta: Meta, val senderSignPub: ByteArray, val media: InputStream)

    // ---------- P-256 ----------

    private val curve: ECParameterSpec by lazy {
        AlgorithmParameters.getInstance("EC").run {
            init(ECGenParameterSpec("secp256r1"))
            getParameterSpec(ECParameterSpec::class.java)
        }
    }

    private fun fixed32(v: BigInteger): ByteArray {
        val b = v.toByteArray()
        val out = ByteArray(32)
        val n = minOf(b.size, 32)
        System.arraycopy(b, b.size - n, out, 32 - n, n)
        return out
    }

    /** Rejects anything that is not `04 || X || Y` with (X, Y) a point on P-256. */
    fun toPublic(pub: ByteArray): PublicKey {
        if (pub.size != PUB || pub[0].toInt() != 4) throw ShareException("Bad public key")
        val x = BigInteger(1, pub.copyOfRange(1, 33))
        val y = BigInteger(1, pub.copyOfRange(33, 65))
        val p = (curve.curve.field as ECFieldFp).p
        if (x >= p || y >= p) throw ShareException("Bad public key")
        val rhs = x.pow(3).add(curve.curve.a.multiply(x)).add(curve.curve.b).mod(p)
        if (y.multiply(y).mod(p) != rhs) throw ShareException("Bad public key")
        return try {
            KeyFactory.getInstance("EC").generatePublic(ECPublicKeySpec(ECPoint(x, y), curve))
        } catch (e: Exception) { throw ShareException("Bad public key") }
    }

    private fun toPrivate(d: ByteArray): PrivateKey {
        val s = BigInteger(1, d)
        if (d.size != 32 || s.signum() == 0 || s >= curve.order) throw ShareException("Bad private key")
        return KeyFactory.getInstance("EC").generatePrivate(ECPrivateKeySpec(s, curve))
    }

    fun newKeyPair(): KeyPair {
        val kp = KeyPairGenerator.getInstance("EC").apply { initialize(ECGenParameterSpec("secp256r1"), rng) }.generateKeyPair()
        val w = (kp.public as ECPublicKey).w
        val pub = byteArrayOf(4) + fixed32(w.affineX) + fixed32(w.affineY)
        return KeyPair(fixed32((kp.private as ECPrivateKey).s), pub)
    }

    /** ECDH, 32-byte X coordinate. The peer point is validated first. */
    fun ecdh(priv: ByteArray, peerPub: ByteArray): ByteArray {
        val peer = toPublic(peerPub)
        val s = KeyAgreement.getInstance("ECDH").run { init(toPrivate(priv)); doPhase(peer, true); generateSecret() }
        if (s.size == 32) return s
        val out = ByteArray(32)
        val n = minOf(s.size, 32)
        System.arraycopy(s, s.size - n, out, 32 - n, n)
        s.fill(0)
        return out
    }

    private fun sign(priv: ByteArray, data: ByteArray): ByteArray =
        Signature.getInstance("SHA256withECDSA").run { initSign(toPrivate(priv), rng); update(data); sign() }

    private fun verify(pub: ByteArray, data: ByteArray, sig: ByteArray): Boolean = try {
        Signature.getInstance("SHA256withECDSA").run { initVerify(toPublic(pub)); update(data); verify(sig) }
    } catch (e: Exception) { false }

    private fun sha256(vararg parts: ByteArray): ByteArray =
        MessageDigest.getInstance("SHA-256").run { parts.forEach { update(it) }; digest() }

    private fun hmac(key: ByteArray, vararg parts: ByteArray): ByteArray =
        Mac.getInstance("HmacSHA256").run { init(SecretKeySpec(key, "HmacSHA256")); parts.forEach { update(it) }; doFinal() }

    /** HKDF-SHA256 (RFC 5869), one output block (L = 32). */
    fun hkdf(ikm: ByteArray, salt: ByteArray, info: ByteArray): ByteArray {
        val prk = hmac(salt, ikm)
        try { return hmac(prk, info, byteArrayOf(1)) } finally { prk.fill(0) }
    }

    fun deriveKey(shared: ByteArray, salt: ByteArray, ephPub: ByteArray, recipAgreePub: ByteArray, senderSignPub: ByteArray): ByteArray =
        hkdf(shared, salt, "PVS1-KEY".toByteArray(Charsets.US_ASCII) + ephPub + recipAgreePub + senderSignPub)

    // ---------- Identity string and safety code ----------

    /** Cuts [s] to at most [MAX_NAME] UTF-8 bytes without splitting a character. */
    fun clipName(s: String): String {
        var out = s.trim()
        while (out.toByteArray(Charsets.UTF_8).size > MAX_NAME) out = out.dropLast(1)
        return out
    }

    fun encodeIdentity(agreePub: ByteArray, signPub: ByteArray, name: String): String {
        toPublic(agreePub); toPublic(signPub)
        val n = name.toByteArray(Charsets.UTF_8)
        if (n.size > MAX_NAME) throw ShareException("Name too long")
        return PREFIX + Base64.getUrlEncoder().withoutPadding().encodeToString(agreePub + signPub + byteArrayOf(n.size.toByte()) + n)
    }

    fun decodeIdentity(s: String): Identity {
        val bad = ShareException("This is not a valid vault code")
        if (!s.startsWith(PREFIX)) throw bad
        val body = s.substring(PREFIX.length)
        if (body.isEmpty() || body.length > 400 || !body.all { it in 'A'..'Z' || it in 'a'..'z' || it in '0'..'9' || it == '-' || it == '_' }) throw bad
        val b = try { Base64.getUrlDecoder().decode(body) } catch (e: IllegalArgumentException) { throw bad }
        if (b.size < ID + 1) throw bad
        val nl = b[ID].toInt() and 0xff
        if (nl > MAX_NAME || b.size != ID + 1 + nl) throw bad
        val agree = b.copyOfRange(0, PUB)
        val sign = b.copyOfRange(PUB, ID)
        try { toPublic(agree); toPublic(sign) } catch (e: ShareException) { throw bad }
        return Identity(agree, sign, String(b, ID + 1, nl, Charsets.UTF_8))
    }

    private fun compareBytes(a: ByteArray, b: ByteArray): Int {
        for (i in 0 until minOf(a.size, b.size)) {
            val d = (a[i].toInt() and 0xff) - (b[i].toInt() and 0xff)
            if (d != 0) return d
        }
        return a.size - b.size
    }

    fun safetyCode(idA: ByteArray, idB: ByteArray): String {
        val (lo, hi) = if (compareBytes(idA, idB) <= 0) idA to idB else idB to idA
        val d = ByteBuffer.wrap(sha256("PVSAFETY1".toByteArray(Charsets.US_ASCII), lo, hi))
        return (0 until 6).joinToString(" ") { i ->
            ((d.getInt(4 * i).toLong() and 0xffffffffL) % 100000).toString().padStart(5, '0')
        }
    }

    // ---------- Package ----------

    private fun aad(i: Long, last: Boolean): ByteArray =
        ByteBuffer.allocate(13).put(MAGIC).putLong(i).put(if (last) 1 else 0).array()

    private fun readFull(input: InputStream, buf: ByteArray): Int {
        var n = 0
        while (n < buf.size) {
            val r = input.read(buf, n, buf.size - n)
            if (r < 0) break
            n += r
        }
        return n
    }

    /**
     * Stream-encrypts [media] with [meta] into a package for exactly one recipient and writes it to
     * [out]. A fresh ephemeral key and salt are used and the ephemeral private key is zeroed.
     */
    fun seal(
        senderSign: KeyPair, recipientAgreePub: ByteArray, meta: Meta, media: InputStream, out: OutputStream,
        cancelled: () -> Boolean = { false }
    ) {
        toPublic(recipientAgreePub); toPublic(senderSign.pub)
        val mj = metaJson(meta).toByteArray(Charsets.UTF_8)
        if (mj.size > MAX_META) throw ShareException("Item description is too long to share")
        val eph = newKeyPair()
        val salt = ByteArray(32).also { rng.nextBytes(it) }
        val header = MAGIC + eph.pub + senderSign.pub + sha256(recipientAgreePub) + salt
        val sig = sign(senderSign.priv, "PVS1-SIG".toByteArray(Charsets.US_ASCII) + header)
        val shared = try { ecdh(eph.priv, recipientAgreePub) } finally { eph.priv.fill(0) }
        val key = try { deriveKey(shared, salt, eph.pub, recipientAgreePub, senderSign.pub) } finally { shared.fill(0) }
        var cur = ByteArray(CHUNK)
        var next = ByteArray(CHUNK)
        try {
            val sk = SecretKeySpec(key, "AES")
            out.write(header)
            out.write(byteArrayOf((sig.size shr 8).toByte(), sig.size.toByte()))
            out.write(sig)
            val src = SequenceInputStream(ByteArrayInputStream(ByteBuffer.allocate(4).putInt(mj.size).array() + mj), media)
            var curLen = readFull(src, cur)
            var index = 0L
            while (true) {
                if (cancelled()) throw IOException("Cancelled")
                // The final chunk may be full; it is the one after which the source is exhausted.
                val nextLen = if (curLen == CHUNK) readFull(src, next) else 0
                val last = nextLen == 0
                val nonce = ByteArray(NONCE).also { rng.nextBytes(it) }
                val c = Cipher.getInstance("AES/GCM/NoPadding")
                c.init(Cipher.ENCRYPT_MODE, sk, GCMParameterSpec(128, nonce))
                c.updateAAD(aad(index, last))
                out.write(nonce)
                out.write(c.doFinal(cur, 0, curLen))
                if (last) break
                val t = cur; cur = next; next = t
                curLen = nextLen
                index++
            }
            out.flush()
        } finally { key.fill(0); cur.fill(0); next.fill(0) }
    }

    /**
     * Receive checks of the spec, section 4, in order: 1 structure, 2 addressed to [recipientAgree],
     * 3 sender is a confirmed contact ([isTrustedSender]), 4 signature. Then the first record is
     * authenticated and the metadata checked (6). The remaining records (5) authenticate as [Opened.media]
     * is read: the caller must read it to the end and discard everything it stored if that throws.
     */
    fun open(input: InputStream, recipientAgree: KeyPair, isTrustedSender: (ByteArray) -> Boolean): Opened {
        val head = ByteArray(HEADER + 2)
        if (readFull(input, head) < head.size || !head.copyOfRange(0, 4).contentEquals(MAGIC))
            throw ShareException("This is not a Private Vault package")
        val malformed = ShareException("The package is damaged or incomplete")
        val sigLen = ((head[HEADER].toInt() and 0xff) shl 8) or (head[HEADER + 1].toInt() and 0xff)
        if (sigLen < 8 || sigLen > 80) throw malformed
        val sig = ByteArray(sigLen)
        if (readFull(input, sig) < sigLen) throw malformed
        val first = ByteArray(REC)
        val firstLen = readFull(input, first)
        if (firstLen < NONCE + TAG) throw malformed
        val header = head.copyOfRange(0, HEADER)
        val ephPub = header.copyOfRange(4, 69)
        val senderSignPub = header.copyOfRange(69, 134)
        val recipFp = header.copyOfRange(134, 166)
        val salt = header.copyOfRange(166, 198)
        if (!MessageDigest.isEqual(sha256(recipientAgree.pub), recipFp)) throw ShareException("This package was made for a different vault")
        if (!isTrustedSender(senderSignPub.copyOf())) throw ShareException("The sender is not one of your confirmed contacts")
        if (!verify(senderSignPub, "PVS1-SIG".toByteArray(Charsets.US_ASCII) + header, sig)) throw ShareException("The package signature is not valid")
        val shared = ecdh(recipientAgree.priv, ephPub)
        val key = try { deriveKey(shared, salt, ephPub, recipientAgree.pub, senderSignPub) } finally { shared.fill(0) }
        val body = Records(key, input, first, firstLen)
        try {
            val l4 = ByteArray(4)
            if (readFull(body, l4) < 4) throw malformed
            val ml = ByteBuffer.wrap(l4).int
            if (ml < 0 || ml > MAX_META) throw malformed
            val mj = ByteArray(ml)
            if (readFull(body, mj) < ml) throw malformed
            val o = try { Json.parse(String(mj, Charsets.UTF_8)) } catch (e: IllegalArgumentException) { throw malformed }
            val map = o as? Map<*, *>
            val mime = map?.get("mime") as? String
            if (mime == null || !(mime.startsWith("image/") || mime.startsWith("video/")))
                throw ShareException("The package does not contain a photo or video")
            val meta = Meta(mime, map["name"] as? String ?: "", (map["added"] as? Number)?.toLong() ?: 0L,
                displayRotation(map["rot"]))
            return Opened(meta, senderSignPub, body)
        } catch (t: Throwable) {
            body.close()
            throw t
        }
    }

    /** Decrypts record after record. A record is the last one iff the input ends exactly after it. */
    private class Records(key: ByteArray, private val input: InputStream, private var cur: ByteArray, private var curLen: Int) : InputStream() {
        private val sk = SecretKeySpec(key, "AES").also { key.fill(0) }
        private var next = ByteArray(REC)
        private val plain = ByteArray(CHUNK + TAG) // some providers size the output for the tag too
        private var plainLen = 0
        private var pos = 0
        private var index = 0L
        private var done = false

        private fun fill(): Boolean {
            if (done) return false
            if (curLen < NONCE + TAG) throw ShareException("The package is damaged or incomplete")
            val nextLen = if (curLen == REC) readFull(input, next) else 0
            val last = nextLen == 0
            val c = Cipher.getInstance("AES/GCM/NoPadding")
            c.init(Cipher.DECRYPT_MODE, sk, GCMParameterSpec(128, cur, 0, NONCE))
            c.updateAAD(aad(index, last))
            plainLen = try {
                c.doFinal(cur, NONCE, curLen - NONCE, plain, 0)
            } catch (e: java.security.GeneralSecurityException) {
                plainLen = 0; pos = 0
                throw ShareException("The package is damaged or was altered")
            }
            pos = 0
            val t = cur; cur = next; next = t
            curLen = nextLen
            index++
            done = last
            return true
        }

        override fun read(): Int {
            val b = ByteArray(1)
            return if (read(b, 0, 1) < 0) -1 else b[0].toInt() and 0xff
        }

        override fun read(b: ByteArray, off: Int, len: Int): Int {
            if (len == 0) return 0
            while (pos == plainLen) if (!fill()) return -1
            val n = minOf(len, plainLen - pos)
            System.arraycopy(plain, pos, b, off, n)
            pos += n
            return n
        }

        override fun close() {
            plain.fill(0); plainLen = 0; pos = 0; done = true
        }
    }

    // ---------- Minimal JSON (org.json is not available on a plain JVM) ----------

    fun metaJson(m: Meta) = "{\"mime\":" + Json.quote(m.mime) + ",\"name\":" + Json.quote(m.name) + ",\"added\":" + m.added +
        displayRotation(m.rot).let { if (it != 0) ",\"rot\":" + it else "" } + "}"

    object Json {
        fun quote(s: String) = buildString {
            append('"')
            for (ch in s) when {
                ch == '"' -> append("\\\"")
                ch == '\\' -> append("\\\\")
                ch < ' ' || ch == ' ' || ch == ' ' -> append("\\u").append(ch.code.toString(16).padStart(4, '0'))
                else -> append(ch)
            }
            append('"')
        }

        /** Strict parser. Objects become Map, arrays List, numbers Long or Double. Throws IllegalArgumentException. */
        fun parse(s: String): Any? {
            val p = P(s)
            val v = p.value(0)
            p.ws()
            require(p.i == s.length)
            return v
        }

        private class P(val s: String) {
            var i = 0
            fun ws() { while (i < s.length && (s[i] == ' ' || s[i] == '\t' || s[i] == '\n' || s[i] == '\r')) i++ }
            fun eat(c: Char) { require(i < s.length && s[i] == c); i++ }
            fun lit(w: String, v: Any?): Any? { require(s.startsWith(w, i)); i += w.length; return v }

            fun value(depth: Int): Any? {
                require(depth < 32)
                ws()
                require(i < s.length)
                return when (s[i]) {
                    '{' -> obj(depth)
                    '[' -> arr(depth)
                    '"' -> string()
                    't' -> lit("true", true)
                    'f' -> lit("false", false)
                    'n' -> lit("null", null)
                    else -> number()
                }
            }

            fun obj(depth: Int): Map<String, Any?> {
                eat('{')
                val m = LinkedHashMap<String, Any?>()
                ws()
                if (i < s.length && s[i] == '}') { i++; return m }
                while (true) {
                    ws()
                    val k = string()
                    ws(); eat(':')
                    m[k] = value(depth + 1)
                    ws()
                    require(i < s.length)
                    if (s[i] == ',') i++ else { eat('}'); return m }
                }
            }

            fun arr(depth: Int): List<Any?> {
                eat('[')
                val l = ArrayList<Any?>()
                ws()
                if (i < s.length && s[i] == ']') { i++; return l }
                while (true) {
                    l += value(depth + 1)
                    ws()
                    require(i < s.length)
                    if (s[i] == ',') i++ else { eat(']'); return l }
                }
            }

            fun string(): String {
                eat('"')
                val sb = StringBuilder()
                while (true) {
                    require(i < s.length)
                    val c = s[i++]
                    when {
                        c == '"' -> return sb.toString()
                        c < ' ' -> throw IllegalArgumentException()
                        c == '\\' -> {
                            require(i < s.length)
                            when (val e = s[i++]) {
                                '"', '\\', '/' -> sb.append(e)
                                'b' -> sb.append('\b')
                                'f' -> sb.append('\u000c')
                                'n' -> sb.append('\n')
                                'r' -> sb.append('\r')
                                't' -> sb.append('\t')
                                'u' -> {
                                    require(i + 4 <= s.length)
                                    val h = s.substring(i, i + 4)
                                    require(h.all { it in '0'..'9' || it in 'a'..'f' || it in 'A'..'F' })
                                    sb.append(h.toInt(16).toChar())
                                    i += 4
                                }
                                else -> throw IllegalArgumentException()
                            }
                        }
                        else -> sb.append(c)
                    }
                }
            }

            fun number(): Any {
                val st = i
                while (i < s.length && (s[i] in '0'..'9' || s[i] == '-' || s[i] == '+' || s[i] == '.' || s[i] == 'e' || s[i] == 'E')) i++
                val t = s.substring(st, i)
                require(Regex("-?(0|[1-9][0-9]*)(\\.[0-9]+)?([eE][+-]?[0-9]+)?").matches(t))
                return t.toLongOrNull() ?: t.toDouble()
            }
        }
    }
}
