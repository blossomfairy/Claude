package com.privatevault

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.security.keystore.StrongBoxUnavailableException
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.InputStream
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.security.KeyStore
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * Envelope encryption:
 *  - A hardware-backed Android Keystore key (non-exportable, needs biometric/PIN on EVERY use)
 *    wraps a random 256-bit data key.
 *  - The data key lives only in RAM while unlocked and encrypts media with AES-256-GCM
 *    in 1 MiB authenticated chunks (random IV per chunk; AAD = file id + chunk index + last flag,
 *    so chunks can't be swapped, reordered or truncated).
 */
object VaultCrypto {
    private const val KS = "AndroidKeyStore"
    private const val ALIAS = "private_vault_wrap_key"
    private const val GCM = "AES/GCM/NoPadding"
    const val CHUNK = 1 shl 20
    const val IV = 12
    const val TAG = 16
    const val REC = IV + CHUNK + TAG
    private val MAGIC = byteArrayOf('P'.code.toByte(), 'V'.code.toByte(), 'L'.code.toByte(), '1'.code.toByte())
    private val rng = SecureRandom()

    // ---------- Keystore wrapping key ----------

    private fun keyStore() = KeyStore.getInstance(KS).apply { load(null) }

    fun hasWrapKey() = keyStore().containsAlias(ALIAS)

    private fun wrapKey(): SecretKey {
        keyStore().getKey(ALIAS, null)?.let { return it as SecretKey }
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
            .setUnlockedDeviceRequired(true)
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

    fun deleteWrapKey() {
        runCatching { keyStore().deleteEntry(ALIAS) }
    }

    /** Cipher to hand to BiometricPrompt. Encrypt mode on first run, decrypt mode afterwards. */
    fun unlockCipher(wrapped: File): Cipher {
        val c = Cipher.getInstance(GCM)
        if (wrapped.exists()) {
            val iv = wrapped.readBytes().copyOfRange(0, IV)
            c.init(Cipher.DECRYPT_MODE, wrapKey(), GCMParameterSpec(128, iv))
        } else {
            c.init(Cipher.ENCRYPT_MODE, wrapKey())
        }
        return c
    }

    /** Called after successful authentication; returns the in-memory data key. */
    fun finishUnlock(authedCipher: Cipher, wrapped: File): ByteArray {
        return if (wrapped.exists()) {
            val all = wrapped.readBytes()
            authedCipher.doFinal(all, IV, all.size - IV)
        } else {
            val dk = ByteArray(32).also { rng.nextBytes(it) }
            val ct = authedCipher.doFinal(dk)
            val tmp = File(wrapped.path + ".tmp")
            FileOutputStream(tmp).use { it.write(authedCipher.iv); it.write(ct); it.fd.sync() }
            tmp.renameTo(wrapped)
            dk
        }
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

    /** Streams [input] into [out] encrypted. Plaintext never touches disk. */
    fun encryptStream(key: ByteArray, id: String, input: InputStream, out: File) {
        val sk = SecretKeySpec(key, "AES")
        val tmp = File(out.path + ".tmp")
        FileOutputStream(tmp).use { fos ->
            fos.write(MAGIC)
            var cur = ByteArray(CHUNK)
            var next = ByteArray(CHUNK)
            var curLen = readFull(input, cur)
            var index = 0L
            while (true) {
                val nextLen = if (curLen == CHUNK) readFull(input, next) else 0
                val last = nextLen == 0
                val iv = ByteArray(IV).also { rng.nextBytes(it) }
                val c = Cipher.getInstance(GCM)
                c.init(Cipher.ENCRYPT_MODE, sk, GCMParameterSpec(128, iv))
                c.updateAAD(aad(id, index, last))
                fos.write(iv)
                fos.write(c.doFinal(cur, 0, curLen))
                cur.fill(0)
                if (last) break
                val t = cur; cur = next; next = t
                curLen = nextLen
                index++
            }
            fos.fd.sync()
        }
        if (!tmp.renameTo(out)) throw IllegalStateException("rename failed")
    }

    fun encryptBytes(key: ByteArray, id: String, data: ByteArray, out: File) =
        encryptStream(key, id, data.inputStream(), out)

    fun decryptAll(key: ByteArray, id: String, file: File): ByteArray =
        EncryptedReader(key, id, file).use { r ->
            val bos = ByteArrayOutputStream(r.size.toInt().coerceAtLeast(0))
            for (i in 0 until r.chunkCount) bos.write(r.chunk(i))
            bos.toByteArray()
        }

    /** Random-access decrypting reader (used for video seeking). */
    class EncryptedReader(key: ByteArray, private val id: String, file: File) : AutoCloseable {
        private val sk = SecretKeySpec(key.copyOf(), "AES")
        private val raf = RandomAccessFile(file, "r")
        private val body = raf.length() - MAGIC.size
        val chunkCount: Long = ((body + REC - 1) / REC).coerceAtLeast(1)
        val size: Long
        private var cachedIndex = -1L
        private var cached = ByteArray(0)

        init {
            val m = ByteArray(MAGIC.size); raf.readFully(m)
            require(m.contentEquals(MAGIC)) { "Not a vault file" }
            val lastRec = body - (chunkCount - 1) * REC
            size = (chunkCount - 1) * CHUNK + (lastRec - IV - TAG)
        }

        @Synchronized
        fun chunk(i: Long): ByteArray {
            if (i == cachedIndex) return cached
            val off = MAGIC.size + i * REC
            val len = minOf(REC.toLong(), raf.length() - off).toInt()
            val rec = ByteArray(len)
            raf.seek(off); raf.readFully(rec)
            val c = Cipher.getInstance(GCM)
            c.init(Cipher.DECRYPT_MODE, sk, GCMParameterSpec(128, rec, 0, IV))
            c.updateAAD(aad(id, i, i == chunkCount - 1))
            cached.fill(0)
            cached = c.doFinal(rec, IV, len - IV)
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
            raf.close()
        }
    }
}
