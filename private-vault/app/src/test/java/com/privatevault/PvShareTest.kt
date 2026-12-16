package com.privatevault

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import java.io.InputStream
import java.security.MessageDigest
import java.util.Base64
import java.util.concurrent.TimeUnit
import kotlin.random.Random

/** PVS1 / PVID1 against the shared test vectors (private-vault-spec/vectors/vectors.json) and the Node reference. */
class PvShareTest {
    @Suppress("UNCHECKED_CAST")
    private val v = PvShare.Json.parse(javaClass.getResourceAsStream("/vectors.json")!!.readBytes().toString(Charsets.UTF_8)) as Map<String, Any?>
    private fun hex(s: String) = ByteArray(s.length / 2) { s.substring(2 * it, 2 * it + 2).toInt(16).toByte() }
    private fun hex(b: ByteArray) = b.joinToString("") { "%02x".format(it) }
    @Suppress("UNCHECKED_CAST")
    private fun obj(o: Any?) = o as Map<String, Any?>
    @Suppress("UNCHECKED_CAST")
    private fun list(o: Any?) = o as List<Any?>
    private fun kp(who: String, kind: String) = obj(obj(obj(v["keys"])[who])[kind]).let {
        PvShare.KeyPair(hex(it["privHex"] as String), hex(it["pubHex"] as String))
    }
    private fun id(who: String) = kp(who, "agree").pub + kp(who, "sign").pub
    private val bob = kp("bob", "agree")
    private val alice = kp("alice", "sign")
    private val trustAlice = { p: ByteArray -> p.contentEquals(alice.pub) }
    private fun file(o: Any?) = Base64.getDecoder().decode(obj(o)["fileB64"] as String)

    private fun openAll(pkg: ByteArray, recipient: PvShare.KeyPair = bob, trusted: (ByteArray) -> Boolean = trustAlice): Pair<PvShare.Opened, ByteArray> {
        val o = PvShare.open(ByteArrayInputStream(pkg), recipient, trusted)
        return o to o.media.readBytes()
    }

    @Test fun vectorsArePresent() {
        assertEquals(2, list(v["identity"]).size)
        assertEquals(4, list(v["identityInvalid"]).size)
        assertEquals(3, list(v["safetyCode"]).size)
        assertEquals(2, list(v["packagesValid"]).size)
        assertEquals(7, list(v["packagesInvalid"]).size)
    }

    @Test fun identityValid() = list(v["identity"]).forEach {
        val e = obj(it)
        val d = PvShare.decodeIdentity(e["string"] as String)
        assertEquals(e["name"], d.name)
        assertEquals(e["idHex"], hex(d.id))
        assertEquals(e["string"], PvShare.encodeIdentity(d.agreePub, d.signPub, d.name))
    }

    @Test fun identityInvalid() {
        list(v["identityInvalid"]).forEach { s -> assertThrows(ShareException::class.java) { PvShare.decodeIdentity(s as String) } }
        val good = obj(list(v["identity"])[0])["string"] as String
        listOf("", "PVID1:", good + "=", good + "A", good.dropLast(1), good.lowercase(), " $good", good.replace('_', '/')).forEach { s ->
            assertThrows(s, ShareException::class.java) { PvShare.decodeIdentity(s) }
        }
    }

    @Test fun pointsOffCurveAreRejected() {
        val p = alice.pub.copyOf()
        PvShare.toPublic(p)
        p[64] = (p[64].toInt() xor 1).toByte()
        assertThrows(ShareException::class.java) { PvShare.toPublic(p) }
        assertThrows(ShareException::class.java) { PvShare.toPublic(alice.pub.copyOf(64)) }
        assertThrows(ShareException::class.java) { PvShare.toPublic(byteArrayOf(2) + alice.pub.copyOfRange(1, 65)) }
        assertThrows(ShareException::class.java) { PvShare.toPublic(byteArrayOf(4) + ByteArray(64)) }
        assertThrows(ShareException::class.java) { PvShare.toPublic(byteArrayOf(4) + ByteArray(64) { -1 }) }
        assertThrows(ShareException::class.java) { PvShare.ecdh(bob.priv, p) }
    }

    @Test fun safetyCodes() = list(v["safetyCode"]).forEach {
        val e = obj(it)
        assertEquals(e["code"], PvShare.safetyCode(id(e["a"] as String), id(e["b"] as String)))
    }

    @Test fun kdf() {
        val k = obj(v["kdf"])
        val eph = hex(k["ephPubHex"] as String)
        val shared = PvShare.ecdh(bob.priv, eph)
        assertEquals(k["sharedHex"], hex(shared))
        assertEquals(k["keyHex"], hex(PvShare.deriveKey(shared, hex(k["saltHex"] as String), eph, bob.pub, alice.pub)))
    }

    @Test fun generatedKeysAgree() {
        val a = PvShare.newKeyPair(); val b = PvShare.newKeyPair()
        assertEquals(32, a.priv.size); assertEquals(65, a.pub.size)
        assertArrayEquals(PvShare.ecdh(a.priv, b.pub), PvShare.ecdh(b.priv, a.pub))
    }

    @Test fun validPackagesOpen() = list(v["packagesValid"]).forEach {
        val e = obj(it)
        val (o, media) = openAll(file(e))
        val m = obj(e["meta"])
        assertEquals(m["mime"], o.meta.mime)
        assertEquals(m["name"], o.meta.name)
        assertEquals((m["added"] as Number).toLong(), o.meta.added)
        assertEquals(e["mediaHex"], hex(media))
        assertArrayEquals(alice.pub, o.senderSignPub)
    }

    @Test fun invalidPackagesAreRejected() = list(v["packagesInvalid"]).forEach {
        val e = obj(it)
        assertThrows(e["name"] as String, ShareException::class.java) { openAll(file(e)) }
    }

    @Test fun rejectionReasonsFollowTheCheckOrder() {
        val bad = list(v["packagesInvalid"]).associate { obj(it)["name"] as String to file(it) }
        fun msg(n: String) = assertThrows(ShareException::class.java) { openAll(bad.getValue(n)) }.message!!
        assertTrue(msg("for-other-recipient").contains("different vault"))
        assertTrue(msg("untrusted-sender").contains("confirmed contacts"))
        assertTrue(msg("bad-signature").contains("signature"))
        assertTrue(msg("non-media-mime").contains("photo or video"))
        val good = file(list(v["packagesValid"])[0])
        // Nobody trusted: rejected at check 3, never auto-trusted.
        assertTrue(assertThrows(ShareException::class.java) { openAll(good, trusted = { false }) }.message!!.contains("confirmed contacts"))
        // Wrong recipient is reported before the sender is even looked up.
        var asked = false
        assertThrows(ShareException::class.java) { openAll(good, kp("mallory", "agree")) { asked = true; true } }
        assertFalse(asked)
        for (n in listOf(0, 3, 4, 100, PvShare.HEADER + 1, PvShare.HEADER + 2 + 60))
            assertThrows(ShareException::class.java) { openAll(good.copyOf(n)) }
        assertThrows(ShareException::class.java) { openAll(good.copyOf().also { it[0] = 'X'.code.toByte() }) }
        for (len in listOf(0, 7, 81, 65535)) assertThrows(ShareException::class.java) {
            openAll(good.copyOf().also { it[PvShare.HEADER] = (len shr 8).toByte(); it[PvShare.HEADER + 1] = len.toByte() })
        }
    }

    /** Delivers data in awkward pieces, like a pipe or a content provider would. */
    private class Dribble(private val src: InputStream) : InputStream() {
        override fun read() = src.read()
        override fun read(b: ByteArray, off: Int, len: Int) = src.read(b, off, minOf(len, 1 + Random.nextInt(70_000)))
    }

    private fun seal(media: ByteArray, meta: PvShare.Meta = PvShare.Meta("video/mp4", "clip \"a\"\\ é\n.mp4", 1234567890123L)): ByteArray =
        ByteArrayOutputStream().also { PvShare.seal(alice, bob.pub, meta, Dribble(media.inputStream()), it) }.toByteArray()

    @Test fun roundTripsThroughTheStreamingPaths() {
        val c = PvShare.CHUNK
        val rec = 12 + c + 16
        // The plaintext is 4 + meta + media, so these sizes land before, on and after chunk borders.
        val metaLen = PvShare.metaJson(PvShare.Meta("video/mp4", "clip \"a\"\\ é\n.mp4", 1234567890123L)).toByteArray().size
        for (n in listOf(0, 1, 1000, c - 4 - metaLen - 1, c - 4 - metaLen, c - 4 - metaLen + 1, 2 * c - 4 - metaLen, 3 * c + 12345)) {
            val media = Random.nextBytes(n)
            val pkg = seal(media)
            val total = 4 + metaLen + n
            val chunks = maxOf(1, (total + c - 1) / c)
            val sigLen = ((pkg[PvShare.HEADER].toInt() and 0xff) shl 8) or (pkg[PvShare.HEADER + 1].toInt() and 0xff)
            assertEquals("size $n", PvShare.HEADER + 2 + sigLen + total + chunks * 28, pkg.size)
            val o = PvShare.open(Dribble(pkg.inputStream()), bob, trustAlice)
            assertEquals("clip \"a\"\\ é\n.mp4", o.meta.name)
            assertEquals(1234567890123L, o.meta.added)
            assertArrayEquals("size $n", media, o.media.readBytes())
            assertEquals(-1, o.media.read())
            if (chunks > 1) {
                // A cut exactly on a record border leaves a "last" record that was not sealed as last.
                val body = PvShare.HEADER + 2 + sigLen
                assertThrows(IOException::class.java) { openAll(pkg.copyOf(body + rec)) }
                // Tampering in a later record is only found when the stream gets there.
                val t = pkg.copyOf().also { it[pkg.size - 20] = (it[pkg.size - 20].toInt() xor 1).toByte() }
                val o2 = PvShare.open(t.inputStream(), bob, trustAlice)
                assertThrows(ShareException::class.java) { o2.media.readBytes() }
            }
            assertThrows(IOException::class.java) { openAll(pkg + byteArrayOf(0)) }
            assertThrows(IOException::class.java) { openAll(pkg.copyOf(pkg.size - 1)) }
        }
    }

    @Test fun onlyTheAddressedVaultCanOpen() {
        val pkg = seal(Random.nextBytes(500))
        assertThrows(ShareException::class.java) { openAll(pkg, kp("mallory", "agree")) }
        assertThrows(ShareException::class.java) { openAll(pkg, PvShare.KeyPair(kp("mallory", "agree").priv, bob.pub)) }
    }

    @Test fun cancelledSealStops() {
        assertThrows(IOException::class.java) {
            PvShare.seal(alice, bob.pub, PvShare.Meta("image/png", "", 0), ByteArray(10).inputStream(), ByteArrayOutputStream()) { true }
        }
    }

    @Test fun jsonParserIsStrict() {
        assertEquals(mapOf("a" to listOf(1L, 2.5, true, null, "xé\n")), PvShare.Json.parse(" {\"a\": [1, 2.5, true, null, \"x\\u00e9\\n\"]} "))
        for (s in listOf("", "{", "{\"a\":1,}", "[1,]", "{\"a\" 1}", "01", "\"a", "{} x", "nul", "'a'"))
            assertThrows(s, IllegalArgumentException::class.java) { PvShare.Json.parse(s) }
    }

    /** A package sealed here must open in the reference implementation. Skipped when Node is not installed. */
    @Test fun nodeReferenceAcceptsOurPackages() {
        val ref = File("/home/user/Claude/private-vault-spec/reference/pvshare.js")
        val node = System.getenv("PATH").orEmpty().split(File.pathSeparator).map { File(it, "node") }.firstOrNull { it.canExecute() }
        assumeTrue("node or the reference implementation is not available", node != null && ref.isFile)
        val script = """
            const P = require(process.argv[1]), fs = require('fs'), crypto = require('crypto')
            const h = s => Buffer.from(s, 'hex')
            const r = P.open({ file: fs.readFileSync(process.argv[2]), recipientAgree: { priv: h(process.argv[3]), pub: h(process.argv[4]) },
              isTrustedSender: p => p.equals(h(process.argv[5])) })
            console.log(JSON.stringify({ meta: r.meta, len: r.media.length, sha: crypto.createHash('sha256').update(r.media).digest('hex') }))
        """.trimIndent()
        val meta = PvShare.Meta("image/jpeg", "café \"q\" \\   😀.jpg", 1797379200000L)
        for (n in listOf(0, 777, PvShare.CHUNK, 2 * PvShare.CHUNK + 4321)) {
            val media = Random.nextBytes(n)
            val f = File.createTempFile("kotlin", ".pvshare")
            try {
                f.writeBytes(seal(media, meta))
                val p = ProcessBuilder(node!!.path, "-e", script, ref.path, f.path, hex(bob.priv), hex(bob.pub), hex(alice.pub))
                    .redirectErrorStream(true).start()
                val out = p.inputStream.readBytes().toString(Charsets.UTF_8)
                assertTrue(p.waitFor(60, TimeUnit.SECONDS))
                assertEquals("node said: $out", 0, p.exitValue())
                val r = obj(PvShare.Json.parse(out.trim()))
                assertEquals(n.toLong(), r["len"])
                assertEquals(hex(MessageDigest.getInstance("SHA-256").digest(media)), r["sha"])
                val m = obj(r["meta"])
                assertEquals(meta.mime, m["mime"]); assertEquals(meta.name, m["name"]); assertEquals(meta.added, m["added"])
            } finally { f.delete() }
        }
    }
}
