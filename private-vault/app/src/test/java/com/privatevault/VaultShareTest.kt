package com.privatevault

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.io.IOException
import java.nio.file.Files
import kotlin.random.Random

/** The sharing identity and the contact list are ordinary encrypted vault files. */
class VaultShareTest {
    private val key = Random.nextBytes(32)

    @Test fun identityAndContactsLiveEncryptedInTheVaultAndDieWithIt() {
        val dir = Files.createTempDirectory("vault").toFile()
        Vault.init(dir)
        assertNull(Vault.myCode(key))                       // nothing is created until sharing is first used
        assertFalse(File(dir, "share/me.bin").exists())
        val mine = Vault.myCode(key, "My phone")!!
        val again = Vault.myCode(key)!!
        assertEquals(mine.text, again.text)                 // stable across calls
        assertEquals(mine.text, Vault.myCode(key, "Other name")!!.text) // never replaced once it exists
        val idn = PvShare.decodeIdentity(mine.text)
        assertEquals("My phone", idn.name)
        assertArrayEquals(mine.id, idn.id)
        assertFalse(idn.agreePub.contentEquals(idn.signPub))

        // The file is vault ciphertext: unreadable without the data key, and it holds no plaintext key or name.
        val raw = File(dir, "share/me.bin").readBytes()
        assertThrows(IOException::class.java) { Vault.myCode(ByteArray(32)) }
        assertFalse(String(raw, Charsets.ISO_8859_1).contains("My phone"))
        assertFalse(String(raw, Charsets.ISO_8859_1).contains(String(idn.agreePub, Charsets.ISO_8859_1)))

        assertTrue(Vault.contacts(key).isEmpty())
        val a = PvShare.newKeyPair().pub + PvShare.newKeyPair().pub
        val b = PvShare.newKeyPair().pub + PvShare.newKeyPair().pub
        Vault.addContact(key, Contact(a, "Alice"))
        Vault.addContact(key, Contact(b, "Bob é"))
        Vault.addContact(key, Contact(a, "Alice renamed"))  // same keys: replaced, not duplicated
        assertEquals(listOf("Bob é", "Alice renamed"), Vault.contacts(key).map { it.name })
        assertArrayEquals(a, Vault.contacts(key)[1].id)
        assertThrows(IOException::class.java) { Vault.addContact(key, Contact(ByteArray(130), "bad")) } // not curve points
        assertThrows(IOException::class.java) { Vault.contacts(ByteArray(32)) }
        assertFalse(String(File(dir, "share/contacts.bin").readBytes(), Charsets.ISO_8859_1).contains("Alice"))
        Vault.removeContact(key, a)
        assertEquals(listOf("Bob é"), Vault.contacts(key).map { it.name })

        Vault.wipeAll()
        assertFalse(File(dir, "share").exists())
        assertNull(Vault.myCode(key))
        assertTrue(Vault.contacts(key).isEmpty())
    }
}
