package com.privatevault

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyPermanentlyInvalidatedException
import android.security.keystore.KeyProperties
import android.security.keystore.StrongBoxUnavailableException
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.InputStream
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.channels.FileChannel
import java.nio.file.StandardOpenOption
import java.security.GeneralSecurityException
import java.security.KeyStore
import java.security.SecureRandom
import javax.crypto.AEADBadTagException
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.PBEKeySpec
import javax.crypto.spec.SecretKeySpec

/** The vault can never be opened again (key destroyed, key file damaged). Only a reset helps. */
class VaultUnrecoverableException(msg: String, cause: Throwable? = null) : Exception(msg, cause)
class BadPassphraseException : Exception("Wrong passphrase")

/**
 * Envelope encryption:
 *  - A hardware-backed Android Keystore key (non-exportable, needs biometric/PIN on EVERY use)
 *    wraps a random 256-bit data key. Optionally the data key is first wrapped with a key derived
 *    from a vault passphrase (PBKDF2-HMAC-SHA256), so the phone PIN alone does not open the vault.
 *  - The data key lives only in RAM while unlocked and encrypts media with AES-256-GCM
 *    in 1 MiB authenticated chunks (random IV per chunk; AAD = file id + chunk index + last flag,
 *    so chunks can't be swapped or reordered; the final chunk is authenticated when a file is
 *    opened, so truncation and appended data are detected before anything is served).
 */
object VaultCrypto {
    private const val KS = "AndroidKeyStore"
    private const val ALIAS = "private_vault_wrap_key"
    private const val GCM = "AES/GCM/NoPadding"
    const val CHUNK = 1 shl 20
    const val IV = 12
    const val TAG = 16
    const val REC = IV + CHUNK + TAG
    const val KEY = 32
    const val SALT = 16
    const val PBKDF2_ITERS = 600_000
    /** Largest image that is accepted into the vault (import, receive): images are decrypted whole into RAM to view them. */
    const val MAX_IMAGE = 64L shl 20
    /** Largest file that is ever decrypted whole into RAM. Kept above [MAX_IMAGE] so anything already stored stays readable. */
    const val MAX_IN_MEMORY = 256L shl 20
    private val KMAGIC = "PVK2".toByteArray()
    private const val KHDR = 4 + 1 + SALT + IV
    private const val INNER_PASS = IV + KEY + TAG
    private val MAGIC = byteArrayOf('P'.code.toByte(), 'V'.code.toByte(), 'L'.code.toByte(), '1'.code.toByte())
    private val rng = SecureRandom()

    // ---------- Keystore wrapping key ----------

    private fun keyStore() = KeyStore.getInstance(KS).apply { load(null) }

    private fun newWrapKey(): SecretKey {
        fun spec(strongBox: Boolean) = KeyGenParameterSpec.Builder(
            ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setUserAuthenticationRequired(true)
            // timeout 0 = a fresh biometric/PIN check is required for each unlock (CryptoObject-bound)
            .setUserAuthenticationParameters(
                0, KeyProperties.AUTH_BIOMETRIC_STRONG or KeyProperties.AUTH_DEVICE_CREDENTIAL
            )
            .setInvalidatedByBiometricEnrollment(false)
            .setIsStrongBoxBacked(strongBox)
            .build()
        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KS)
        try {
            gen.init(spec(true)); return gen.generateKey()
        } catch (_: StrongBoxUnavailableException) {
        } catch (_: java.security.ProviderException) {
        }
        gen.init(spec(false)); return gen.generateKey()
    }

    /** True when the hardware key is verifiably gone afterwards. */
    fun deleteWrapKey(): Boolean = runCatching {
        val ks = keyStore()
        if (ks.containsAlias(ALIAS)) ks.deleteEntry(ALIAS)
        !ks.containsAlias(ALIAS)
    }.getOrDefault(false)

    // ---------- Key file: "PVK2" | flag (0 = no passphrase, 1 = passphrase) | salt | iv | ciphertext ----------

    /** True when [all] is a structurally valid key file with a passphrase layer, false without; throws otherwise. */
    private fun header(all: ByteArray): Boolean {
        if (all.size < KHDR || !all.copyOfRange(0, KMAGIC.size).contentEquals(KMAGIC))
            throw VaultUnrecoverableException("Key file is damaged")
        val pass = when (all[KMAGIC.size].toInt()) {
            0 -> false
            1 -> true
            else -> throw VaultUnrecoverableException("Key file is damaged")
        }
        if (all.size != KHDR + (if (pass) INNER_PASS else KEY) + TAG) throw VaultUnrecoverableException("Key file is damaged")
        return pass
    }

    fun keyFileLooksValid(f: File) = runCatching { header(f.readBytes()) }.isSuccess
    fun hasPassphrase(wrapped: File) = header(wrapped.readBytes())
    fun salt(wrapped: File): ByteArray = wrapped.readBytes().also { header(it) }.copyOfRange(KMAGIC.size + 1, KMAGIC.size + 1 + SALT)
    fun newSalt() = ByteArray(SALT).also { rng.nextBytes(it) }

    fun deriveKek(pass: CharArray, salt: ByteArray): ByteArray {
        val spec = PBEKeySpec(pass, salt, PBKDF2_ITERS, KEY * 8)
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded
        } finally { spec.clearPassword() }
    }

    /**
     * Cipher to hand to BiometricPrompt: decrypt mode for an existing vault, encrypt mode for a new one.
     * Never creates a Keystore key while a key file exists: a missing or invalidated key means the
     * vault is gone, and that is reported instead of being papered over with a fresh key.
     */
    fun unlockCipher(wrapped: File): Cipher {
        val c = Cipher.getInstance(GCM)
        if (wrapped.exists()) {
            val all = wrapped.readBytes()
            header(all)
            val k = try {
                keyStore().getKey(ALIAS, null) as SecretKey?
            } catch (e: java.security.UnrecoverableKeyException) {
                throw VaultUnrecoverableException("Keystore key was invalidated", e)
            } ?: throw VaultUnrecoverableException("Keystore key is missing")
            try {
                c.init(Cipher.DECRYPT_MODE, k, GCMParameterSpec(128, all, KHDR - IV, IV))
            } catch (e: KeyPermanentlyInvalidatedException) {
                throw VaultUnrecoverableException("Keystore key was invalidated", e)
            }
        } else {
            deleteWrapKey() // a stale alias without a key file protects nothing
            c.init(Cipher.ENCRYPT_MODE, newWrapKey())
        }
        return c
    }

    /** New vault: makes the data key, wraps it ([kek] = optional passphrase layer) and stores it durably. */
    fun createVault(authedCipher: Cipher, wrapped: File, kek: ByteArray?, salt: ByteArray): ByteArray {
        require(salt.size == SALT)
        val dk = ByteArray(KEY).also { rng.nextBytes(it) }
        val inner = if (kek == null) dk.copyOf() else {
            val c = Cipher.getInstance(GCM)
            c.init(Cipher.ENCRYPT_MODE, SecretKeySpec(kek, "AES"))
            c.iv + c.doFinal(dk)
        }
        val ct = try { authedCipher.doFinal(inner) } finally { inner.fill(0) }
        val tmp = File(wrapped.path + ".tmp")
        FileOutputStream(tmp).use {
            it.write(KMAGIC); it.write(if (kek == null) 0 else 1); it.write(salt)
            it.write(authedCipher.iv); it.write(ct); it.fd.sync()
        }
        if (!tmp.renameTo(wrapped)) { tmp.delete(); dk.fill(0); throw IOException("Could not store the vault key") }
        syncDir(wrapped.parentFile)
        if (!keyFileLooksValid(wrapped)) { dk.fill(0); throw IOException("Vault key was not stored correctly") }
        return dk
    }

    /** After authentication: removes the Keystore layer. Result is the data key, or the passphrase-wrapped data key. */
    fun openOuter(authedCipher: Cipher, wrapped: File): ByteArray {
        val all = wrapped.readBytes()
        header(all)
        try {
            return authedCipher.doFinal(all, KHDR, all.size - KHDR)
        } catch (e: AEADBadTagException) {
            throw VaultUnrecoverableException("Key file does not match the Keystore key", e)
        }
    }

    fun openInner(inner: ByteArray, kek: ByteArray): ByteArray {
        val c = Cipher.getInstance(GCM)
        c.init(Cipher.DECRYPT_MODE, SecretKeySpec(kek, "AES"), GCMParameterSpec(128, inner, 0, IV))
        try {
            return c.doFinal(inner, IV, inner.size - IV)
        } catch (e: AEADBadTagException) {
            throw BadPassphraseException()
        }
    }

    /** Best effort: makes a rename in [dir] survive power loss. */
    private fun syncDir(dir: File?) {
        if (dir != null) runCatching { FileChannel.open(dir.toPath(), StandardOpenOption.READ).use { it.force(true) } }
    }

    // ---------- Chunked file encryption ----------

    private fun aad(id: String, index: Long, last: Boolean): ByteArray {
        val idb = id.toByteArray()
        return ByteBuffer.allocate(idb.size + 9).put(idb).putLong(index).put(if (last) 1 else 0).array()
    }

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
     * Streams [input] into [out] encrypted and returns the number of plaintext bytes. Plaintext never
     * touches disk. Fails, leaving no file behind, when [cancelled] turns true or more than [maxBytes] arrive.
     * With [keepPartial] a failure leaves the unfinished "<out>.tmp" for [recoverPartial].
     */
    fun encryptStream(
        key: ByteArray, id: String, input: InputStream, out: File,
        maxBytes: Long = Long.MAX_VALUE, cancelled: () -> Boolean = { false }, keepPartial: Boolean = false
    ): Long {
        val sk = SecretKeySpec(key, "AES")
        val tmp = File(out.path + ".tmp")
        var total = 0L
        try {
            FileOutputStream(tmp).use { fos ->
                fos.write(MAGIC)
                var cur = ByteArray(CHUNK)
                var next = ByteArray(CHUNK)
                try {
                    var curLen = readFull(input, cur)
                    var index = 0L
                    while (true) {
                        if (cancelled()) throw IOException("Cancelled")
                        total += curLen
                        if (total > maxBytes) throw IOException("Too large")
                        val nextLen = if (curLen == CHUNK) readFull(input, next) else 0
                        val last = nextLen == 0
                        val iv = ByteArray(IV).also { rng.nextBytes(it) }
                        val c = Cipher.getInstance(GCM)
                        c.init(Cipher.ENCRYPT_MODE, sk, GCMParameterSpec(128, iv))
                        c.updateAAD(aad(id, index, last))
                        fos.write(iv)
                        fos.write(c.doFinal(cur, 0, curLen))
                        if (last) break
                        val t = cur; cur = next; next = t
                        curLen = nextLen
                        index++
                    }
                } finally { cur.fill(0); next.fill(0) }
                fos.fd.sync()
            }
            if (!tmp.renameTo(out)) throw IOException("rename failed")
        } catch (t: Throwable) {
            if (!keepPartial) tmp.delete()
            throw t
        }
        syncDir(out.parentFile)
        return total
    }

    /**
     * Finishes an unfinished [encryptStream] file [tmp] (a recording cut off by a full disk, a crash or a
     * killed process) into [out]: everything after the last complete record that authenticates is dropped
     * and that record is re-encrypted in place as the final one. Needs no extra space. Returns the
     * plaintext length kept; 0 = nothing could be kept and [tmp] is deleted.
     */
    fun recoverPartial(key: ByteArray, id: String, tmp: File, out: File): Long {
        val sk = SecretKeySpec(key, "AES")
        var n = 0L
        runCatching {
            RandomAccessFile(tmp, "rw").use { raf ->
                val m = ByteArray(MAGIC.size); raf.readFully(m)
                if (!m.contentEquals(MAGIC)) return@use
                n = (raf.length() - MAGIC.size) / REC
                val rec = ByteArray(REC)
                while (n > 0) {
                    val pos = MAGIC.size + (n - 1) * REC
                    raf.seek(pos); raf.readFully(rec)
                    fun open(last: Boolean): ByteArray? = try {
                        Cipher.getInstance(GCM).run {
                            init(Cipher.DECRYPT_MODE, sk, GCMParameterSpec(128, rec, 0, IV))
                            updateAAD(aad(id, n - 1, last))
                            doFinal(rec, IV, REC - IV)
                        }
                    } catch (_: GeneralSecurityException) { null }
                    // Already final: an earlier recovery was interrupted before the rename.
                    val done = open(true)
                    val plain = done ?: open(false)
                    if (plain != null) {
                        raf.setLength(pos + REC)
                        if (done == null) {
                            val iv = ByteArray(IV).also { rng.nextBytes(it) }
                            val c = Cipher.getInstance(GCM)
                            c.init(Cipher.ENCRYPT_MODE, sk, GCMParameterSpec(128, iv))
                            c.updateAAD(aad(id, n - 1, true))
                            raf.seek(pos); raf.write(iv); raf.write(c.doFinal(plain))
                        }
                        plain.fill(0)
                        raf.fd.sync()
                        break
                    }
                    n-- // torn by power loss: fall back to the record before it
                }
            }
        }.onFailure { n = 0 }
        if (n == 0L || !tmp.renameTo(out)) { tmp.delete(); return 0 }
        syncDir(out.parentFile)
        return n * CHUNK
    }

    fun encryptBytes(key: ByteArray, id: String, data: ByteArray, out: File) =
        encryptStream(key, id, data.inputStream(), out)

    /** Decrypts a whole file into one exactly sized array (so the caller can zero the only copy). */
    fun decryptAll(key: ByteArray, id: String, file: File): ByteArray =
        EncryptedReader(key, id, file).use { r ->
            if (r.size > MAX_IN_MEMORY) throw IOException("Too large to open in memory")
            val out = ByteArray(r.size.toInt())
            var o = 0
            for (i in 0 until r.chunkCount) { val c = r.chunk(i); System.arraycopy(c, 0, out, o, c.size); o += c.size }
            out
        }

    /** Authenticates every chunk of [file]; returns the plaintext length. */
    fun verify(key: ByteArray, id: String, file: File): Long =
        EncryptedReader(key, id, file).use { r -> for (i in 0 until r.chunkCount) r.chunk(i); r.size }

    /**
     * Random-access decrypting reader (used for video seeking). Opening it authenticates the final
     * chunk, which proves the total length; a truncated, extended or malformed file fails with IOException.
     */
    class EncryptedReader(key: ByteArray, private val id: String, file: File) : AutoCloseable {
        private val sk = SecretKeySpec(key, "AES")
        private val raf = RandomAccessFile(file, "r")
        private val body = raf.length() - MAGIC.size
        val chunkCount: Long = ((body + REC - 1) / REC).coerceAtLeast(1)
        private val lastRec = body - (chunkCount - 1) * REC
        val size: Long = (chunkCount - 1) * CHUNK + (lastRec - IV - TAG)
        private var cachedIndex = -1L
        private var cached = ByteArray(0)

        init {
            try {
                if (lastRec < IV + TAG) throw IOException("Vault file is truncated")
                val m = ByteArray(MAGIC.size); raf.readFully(m)
                if (!m.contentEquals(MAGIC)) throw IOException("Not a vault file")
                chunk(chunkCount - 1)
            } catch (t: Throwable) {
                runCatching { raf.close() }
                throw t as? IOException ?: IOException("Vault file failed authentication", t)
            }
        }

        @Synchronized
        fun chunk(i: Long): ByteArray {
            if (i == cachedIndex) return cached
            if (i < 0 || i >= chunkCount) throw IOException("No such chunk")
            val off = MAGIC.size + i * REC
            val len = (if (i == chunkCount - 1) lastRec else REC.toLong()).toInt()
            val rec = ByteArray(len)
            raf.seek(off); raf.readFully(rec)
            val c = Cipher.getInstance(GCM)
            c.init(Cipher.DECRYPT_MODE, sk, GCMParameterSpec(128, rec, 0, IV))
            c.updateAAD(aad(id, i, i == chunkCount - 1))
            val plain = c.doFinal(rec, IV, len - IV)
            cached.fill(0)
            cached = plain
            cachedIndex = i
            return cached
        }

        @Synchronized
        fun readAt(pos: Long, buf: ByteArray, off: Int, len: Int): Int {
            if (pos >= size) return -1
            var p = pos; var o = off; var remaining = minOf(len.toLong(), size - pos).toInt()
            val total = remaining
            while (remaining > 0) {
                val ci = p / CHUNK
                val within = (p % CHUNK).toInt()
                val data = chunk(ci)
                val n = minOf(remaining, data.size - within)
                System.arraycopy(data, within, buf, o, n)
                p += n; o += n; remaining -= n
            }
            return total
        }

        @Synchronized
        override fun close() {
            cached.fill(0)
            cached = ByteArray(0); cachedIndex = -1
            raf.close()
        }
    }
}
