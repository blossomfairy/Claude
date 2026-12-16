package com.privatevault

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.io.IOException
import java.io.RandomAccessFile
import java.nio.file.Files
import javax.crypto.Cipher
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec
import kotlin.random.Random

class VaultCryptoTest {
    private val key = Random.nextBytes(32)
    private val C = VaultCrypto.CHUNK
    private fun tmp() = File.createTempFile("vault", ".bin")
    private fun enc(n: Int, f: File = tmp()) = f.also { VaultCrypto.encryptBytes(key, "id", Random.nextBytes(n), it) }
    private fun cut(f: File, len: Long) = RandomAccessFile(f, "rw").use { it.setLength(len) }
    private fun open(f: File) = VaultCrypto.EncryptedReader(key, "id", f)

    private fun roundTrip(n: Int) {
        val data = Random.nextBytes(n)
        val f = tmp()
        assertEquals(n.toLong(), VaultCrypto.encryptBytes(key, "id", data, f))
        assertArrayEquals(data, VaultCrypto.decryptAll(key, "id", f))
        assertEquals(n.toLong(), VaultCrypto.verify(key, "id", f))
        open(f).use { r ->
            assertEquals(n.toLong(), r.size)
            repeat(50) {
                if (n == 0) return@repeat
                val pos = Random.nextInt(n); val len = Random.nextInt(1, 300_000)
                val buf = ByteArray(len)
                val got = r.readAt(pos.toLong(), buf, 0, len)
                assertEquals(minOf(len, n - pos), got)
                assertArrayEquals(data.copyOfRange(pos, pos + got), buf.copyOf(got))
            }
            assertEquals(-1, r.readAt(n.toLong(), ByteArray(1), 0, 1))
        }
    }

    @Test fun sizes() = listOf(0, 1, 1000, C - 1, C, C + 1, 3 * C + 12345, 2 * C).forEach(::roundTrip)

    @Test fun tamperDetected() {
        val f = enc(5000)
        RandomAccessFile(f, "rw").use { it.seek(100); val b = it.read(); it.seek(100); it.write(b xor 1) }
        assertThrows(IOException::class.java) { VaultCrypto.decryptAll(key, "id", f) }
    }

    @Test fun tamperInMiddleChunkDetectedByVerify() {
        val f = enc(2 * C + 10)
        RandomAccessFile(f, "rw").use { it.seek(4L + VaultCrypto.REC + 500); val b = it.read(); it.seek(4L + VaultCrypto.REC + 500); it.write(b xor 1) }
        open(f).close() // only the final chunk is checked at open
        assertThrows(Exception::class.java) { VaultCrypto.verify(key, "id", f) }
    }

    /** Every kind of length change must fail when the file is opened, before any chunk is served for streaming. */
    @Test fun lengthChangesRejectedAtOpen() {
        val full = 4L + 2 * VaultCrypto.REC + 10 + 28
        val cuts = listOf(
            4L + VaultCrypto.REC,          // exact record boundary
            4L + VaultCrypto.REC + 5,      // mid-record, shorter than IV + tag
            4L + VaultCrypto.REC + 28,     // looks like an empty final chunk
            4L + VaultCrypto.REC + 1000,   // mid-record
            full - 1, 4L, 3L, 0L, 20L,
        )
        for (len in cuts) {
            val f = enc(2 * C + 10)
            assertEquals(full, f.length())
            cut(f, len)
            assertThrows("length $len", IOException::class.java) { open(f) }
            assertThrows("length $len", IOException::class.java) { VaultCrypto.decryptAll(key, "id", f) }
        }
        val f = enc(2 * C + 10)
        f.appendBytes(ByteArray(40))
        assertThrows(IOException::class.java) { open(f) }
        assertThrows(IOException::class.java) { open(File(f.path + ".missing")) }
    }

    @Test fun wrongIdOrKeyRejected() {
        val f = enc(100)
        assertThrows(IOException::class.java) { VaultCrypto.decryptAll(key, "other", f) }
        assertThrows(IOException::class.java) { VaultCrypto.decryptAll(Random.nextBytes(32), "id", f) }
        // What a lock used to do to an import: an all-zero key must never open real data.
        assertThrows(IOException::class.java) { VaultCrypto.decryptAll(ByteArray(32), "id", f) }
    }

    @Test fun cancelledOrOversizedEncryptLeavesNoFile() {
        val f = tmp().also { it.delete() }
        val data = Random.nextBytes(3 * C)
        var calls = 0
        assertThrows(IOException::class.java) {
            VaultCrypto.encryptStream(key, "id", data.inputStream(), f, cancelled = { ++calls > 1 })
        }
        assertThrows(IOException::class.java) {
            VaultCrypto.encryptStream(key, "id", data.inputStream(), f, maxBytes = 2L * C)
        }
        assertFalse(f.exists())
        assertFalse(File(f.path + ".tmp").exists())
        assertEquals(data.size.toLong(), VaultCrypto.encryptStream(key, "id", data.inputStream(), f, maxBytes = 3L * C))
    }

    // ---------- Vault key handling ----------

    @Test fun lockNeverZeroesAWorkersKey() {
        val master = key.copyOf()
        Vault.unlock(master)
        val gen = Vault.generation
        val worker = Vault.keyCopy()
        val f1 = tmp(); val f2 = tmp()
        VaultCrypto.encryptBytes(worker, "a", byteArrayOf(1, 2, 3), f1)
        Vault.lock() // lands between two encrypt calls of one import
        VaultCrypto.encryptBytes(worker, "b", byteArrayOf(4, 5, 6), f2)
        assertArrayEquals(key, worker)
        assertArrayEquals(byteArrayOf(4, 5, 6), VaultCrypto.decryptAll(key, "b", f2))
        assertThrows(IOException::class.java) { VaultCrypto.decryptAll(ByteArray(32), "b", f2) }
        assertArrayEquals(ByteArray(32), master) // the vault's own array is wiped
        assertFalse(Vault.isUnlocked)
        assertTrue(Vault.generation != gen)      // which is what makes a running import stop
        assertThrows(IllegalStateException::class.java) { Vault.keyCopy() }
    }

    @Test fun initRecoversKeyFileAndSweepsOrphans() {
        val dir = Files.createTempDirectory("vault").toFile()
        val items = File(dir, "items").apply { mkdirs() }
        val ks = softCipher(Cipher.ENCRYPT_MODE, null)
        val stage = File(dir, "stage")
        VaultCrypto.createVault(ks, stage, null, VaultCrypto.newSalt())
        stage.renameTo(File(dir, "key.bin.tmp")) // crash after write, before rename
        File(items, "a.bin").writeText("x"); File(items, "a.thm").writeText("x")   // import never finished
        File(items, "b.bin").writeText("x"); File(items, "b.meta").writeText("x")
        File(items, "c.bin.tmp").writeText("x")
        Vault.init(dir)
        assertTrue(File(dir, "key.bin").exists())
        assertFalse(File(dir, "key.bin.tmp").exists())
        assertEquals(setOf("b.bin", "b.meta"), items.list()!!.toSet())
        assertTrue(Vault.hasItems())

        val dir2 = Files.createTempDirectory("vault").toFile()
        File(dir2, "key.bin.tmp").writeBytes(ByteArray(10)) // half-written: not a key file
        Vault.init(dir2)
        assertFalse(File(dir2, "key.bin").exists())
        assertFalse(File(dir2, "key.bin.tmp").exists())
        assertFalse(Vault.hasItems())
        assertFalse(File(dir2, "items").exists())
    }

    // ---------- Captures: kept when cut off (crash, full storage) ----------

    /** An unfinished recording: records 0..n-1 written, none marked last, as a killed process leaves it. */
    @Test fun recoverPartialKeepsCompleteRecords() {
        val data = Random.nextBytes(3 * C + 1000)
        val out = File(Files.createTempDirectory("vault").toFile(), "x.bin")
        val t = File(out.path + ".tmp")
        // A source that dies after 3 full chunks and part of a 4th.
        val src = object : java.io.InputStream() {
            var pos = 0
            override fun read() = throw UnsupportedOperationException()
            override fun read(b: ByteArray, off: Int, len: Int): Int {
                if (pos >= 3 * C + 500) throw IOException("process died")
                val n = minOf(len, 3 * C + 500 - pos); System.arraycopy(data, pos, b, off, n); pos += n; return n
            }
        }
        assertThrows(IOException::class.java) { VaultCrypto.encryptStream(key, "id", src, out, keepPartial = true) }
        assertTrue(t.exists()); assertFalse(out.exists())
        // Records 0 and 1 were written (each is written once the next chunk has been read); tear record 1.
        cut(t, t.length() - 7)
        assertEquals(C.toLong(), VaultCrypto.recoverPartial(key, "id", t, out))
        assertFalse(t.exists())
        assertArrayEquals(data.copyOf(C), VaultCrypto.decryptAll(key, "id", out))
        // Without keepPartial nothing is left behind, as before.
        val out2 = File(out.parentFile, "y.bin")
        assertThrows(IOException::class.java) { VaultCrypto.encryptStream(key, "id", src.also { it.pos = 0 }, out2) }
        assertFalse(File(out2.path + ".tmp").exists())
    }

    @Test fun recoverPartialOfNothingDeletes() {
        val out = File(Files.createTempDirectory("vault").toFile(), "x.bin")
        val t = File(out.path + ".tmp").apply { writeBytes(ByteArray(5)) }
        assertEquals(0L, VaultCrypto.recoverPartial(key, "id", t, out))
        assertFalse(t.exists()); assertFalse(out.exists())
    }

    @Test fun cappedInputEndsInsteadOfFailing() {
        val data = Random.nextBytes(C + 10)
        val capped = Vault.CappedInput(data.inputStream(), C.toLong())
        val f = tmp()
        assertEquals(C.toLong(), VaultCrypto.encryptStream(key, "id", capped, f))
        assertTrue(capped.hit)
        assertArrayEquals(data.copyOf(C), VaultCrypto.decryptAll(key, "id", f))
        val free = Vault.CappedInput(data.inputStream(), Long.MAX_VALUE)
        VaultCrypto.encryptStream(key, "id", free, tmp())
        assertFalse(free.hit)
    }

    /** New images are capped at MAX_IMAGE, but anything up to the old 256 MiB limit must stay readable. */
    @Test fun readLimitAboveImportLimit() {
        assertTrue(VaultCrypto.MAX_IN_MEMORY >= 256L shl 20)
        assertTrue(VaultCrypto.MAX_IN_MEMORY > VaultCrypto.MAX_IMAGE)
    }

    @Test fun initKeepsUnfinishedCaptureWithMeta() {
        val dir = Files.createTempDirectory("vault").toFile()
        val items = File(dir, "items").apply { mkdirs() }
        File(items, "v.meta").writeText("x"); File(items, "v.bin.tmp").writeText("x") // recording cut off
        File(items, "w.bin.tmp").writeText("x")                                       // import cut off
        Vault.init(dir)
        assertEquals(setOf("v.meta", "v.bin.tmp"), items.list()!!.toSet())
    }


    private val ksKey = SecretKeySpec(Random.nextBytes(32), "AES")
    private fun softCipher(mode: Int, wrapped: File?, k: SecretKeySpec = ksKey): Cipher =
        Cipher.getInstance("AES/GCM/NoPadding").apply {
            if (mode == Cipher.ENCRYPT_MODE) init(mode, k)
            else init(mode, k, GCMParameterSpec(128, wrapped!!.readBytes(), 21, 12))
        }

    @Test fun keyFileWithoutPassphrase() {
        val f = tmp().also { it.delete() }
        val dk = VaultCrypto.createVault(softCipher(Cipher.ENCRYPT_MODE, null), f, null, VaultCrypto.newSalt())
        assertEquals(32, dk.size)
        assertEquals(81L, f.length())
        assertFalse(File(f.path + ".tmp").exists())
        assertTrue(VaultCrypto.keyFileLooksValid(f))
        assertFalse(VaultCrypto.hasPassphrase(f))
        assertArrayEquals(dk, VaultCrypto.openOuter(softCipher(Cipher.DECRYPT_MODE, f), f))
        // A different Keystore key (regenerated alias) is reported as unrecoverable, not as a generic failure.
        val other = SecretKeySpec(Random.nextBytes(32), "AES")
        assertThrows(VaultUnrecoverableException::class.java) { VaultCrypto.openOuter(softCipher(Cipher.DECRYPT_MODE, f, other), f) }
    }

    @Test fun keyFileWithPassphrase() {
        val f = tmp().also { it.delete() }
        val salt = VaultCrypto.newSalt()
        val pass = "correct horse".toCharArray()
        val dk = VaultCrypto.createVault(softCipher(Cipher.ENCRYPT_MODE, null), f, VaultCrypto.deriveKek(pass.copyOf(), salt), salt)
        assertEquals(109L, f.length())
        assertTrue(VaultCrypto.hasPassphrase(f))
        assertArrayEquals(salt, VaultCrypto.salt(f))
        val inner = VaultCrypto.openOuter(softCipher(Cipher.DECRYPT_MODE, f), f)
        assertEquals(60, inner.size)
        assertFalse(inner.copyOfRange(12, 44).contentEquals(dk)) // the Keystore layer alone does not yield the data key
        assertArrayEquals(dk, VaultCrypto.openInner(inner, VaultCrypto.deriveKek(pass.copyOf(), VaultCrypto.salt(f))))
        assertThrows(BadPassphraseException::class.java) {
            VaultCrypto.openInner(inner, VaultCrypto.deriveKek("correct horsf".toCharArray(), salt))
        }
    }

    @Test fun damagedKeyFileIsUnrecoverable() {
        val f = tmp().also { it.delete() }
        VaultCrypto.createVault(softCipher(Cipher.ENCRYPT_MODE, null), f, null, VaultCrypto.newSalt())
        val good = f.readBytes()
        for (bad in listOf(good.copyOf(5), good.copyOf(80), good + 0, ByteArray(0),
            good.copyOf().also { it[0] = 'X'.code.toByte() }, good.copyOf().also { it[4] = 1 }, good.copyOf().also { it[4] = 7 })) {
            f.writeBytes(bad)
            assertFalse(VaultCrypto.keyFileLooksValid(f))
            assertThrows(VaultUnrecoverableException::class.java) { VaultCrypto.hasPassphrase(f) }
        }
        f.writeBytes(good.copyOf().also { it[60] = (it[60].toInt() xor 1).toByte() })
        assertThrows(VaultUnrecoverableException::class.java) { VaultCrypto.openOuter(softCipher(Cipher.DECRYPT_MODE, f), f) }
    }
}
