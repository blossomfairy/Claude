package com.privatevault

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.File
import java.io.RandomAccessFile
import kotlin.random.Random

class VaultCryptoTest {
    private val key = Random.nextBytes(32)
    private fun roundTrip(n: Int) {
        val data = Random.nextBytes(n)
        val f = File.createTempFile("vault", ".bin")
        VaultCrypto.encryptBytes(key, "id", data, f)
        assertArrayEquals(data, VaultCrypto.decryptAll(key, "id", f))
        VaultCrypto.EncryptedReader(key, "id", f).use { r ->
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

    @Test fun sizes() = listOf(0, 1, 1000, VaultCrypto.CHUNK - 1, VaultCrypto.CHUNK, VaultCrypto.CHUNK + 1,
        3 * VaultCrypto.CHUNK + 12345, 2 * VaultCrypto.CHUNK).forEach(::roundTrip)

    @Test fun tamperDetected() {
        val f = File.createTempFile("vault", ".bin")
        VaultCrypto.encryptBytes(key, "id", Random.nextBytes(5000), f)
        RandomAccessFile(f, "rw").use { it.seek(100); val b = it.read(); it.seek(100); it.write(b xor 1) }
        assertThrows(Exception::class.java) { VaultCrypto.decryptAll(key, "id", f) }
    }

    @Test fun truncationDetected() {
        val f = File.createTempFile("vault", ".bin")
        VaultCrypto.encryptBytes(key, "id", Random.nextBytes(2 * VaultCrypto.CHUNK + 10), f)
        RandomAccessFile(f, "rw").use { it.setLength(4L + VaultCrypto.REC) } // drop final chunks
        assertThrows(Exception::class.java) { VaultCrypto.decryptAll(key, "id", f) }
    }

    @Test fun wrongIdOrKeyRejected() {
        val f = File.createTempFile("vault", ".bin")
        VaultCrypto.encryptBytes(key, "id", Random.nextBytes(100), f)
        assertThrows(Exception::class.java) { VaultCrypto.decryptAll(key, "other", f) }
        assertThrows(Exception::class.java) { VaultCrypto.decryptAll(Random.nextBytes(32), "id", f) }
    }
}
