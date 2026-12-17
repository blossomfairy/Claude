package com.privatevault

import android.content.ContentResolver
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageDecoder
import android.media.MediaDataSource
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.nio.ByteBuffer
import java.util.UUID
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.Executors

/** [damaged] = the item's metadata did not authenticate (corrupted or tampered with); it can only be deleted. */
/**
 * [rot] = clockwise degrees the viewer turns the decoded picture for display, on top of what the decoder
 * already applies (EXIF, MP4 rotation): set for in-app video recordings, whose file keeps the unrotated picture,
 * and taken from received packages. Absent in older metadata = 0. [from] = the confirmed contact a received item came from, else "".
 */
data class Item(
    val id: String, val mime: String, val added: Long, val damaged: Boolean = false,
    val rot: Int = 0, val from: String = ""
) {
    val isVideo get() = mime.startsWith("video/")
}

/** Another vault whose safety code the user confirmed. [id] = agreement key (65) || signing key (65). */
class Contact(val id: ByteArray, val name: String) {
    val agreePub: ByteArray get() = id.copyOfRange(0, PvShare.PUB)
    val signPub: ByteArray get() = id.copyOfRange(PvShare.PUB, PvShare.ID)
}

/** The public half of this vault's sharing identity. */
class MyCode(val id: ByteArray, val name: String, val text: String)

/** Encrypted on-device store. Everything lives in app-private internal storage. */
object Vault {
    enum class Outcome { REMOVED, KEPT, SIZE_MISMATCH, KEPT_UNDISPLAYABLE }

    /** Free space that an import must leave on the device. */
    private const val RESERVE = 64L shl 20

    // Guarded by the Vault monitor. Workers never see this array: they get keyCopy() and zero their copy.
    private var key: ByteArray? = null

    /** Changes on every lock; a running import compares it to stop as soon as the vault locks. */
    @Volatile var generation = 0
        private set

    val isUnlocked: Boolean @Synchronized get() = key != null

    private lateinit var root: File
    private val items get() = File(root, "items").apply { mkdirs() }
    val wrappedKeyFile get() = File(root, "key.bin")

    // noBackupFilesDir: excluded from every backup mechanism.
    fun init(ctx: Context) = init(File(ctx.noBackupFilesDir, "vault"))

    internal fun init(dir: File) {
        root = dir.apply { mkdirs() }
        // A crash between writing and renaming the key file must not lose the only copy of the wrapped key.
        val kf = wrappedKeyFile
        val kt = File(kf.path + ".tmp")
        if (!kf.exists() && kt.exists() && VaultCrypto.keyFileLooksValid(kt)) kt.renameTo(kf)
        // Half-written temp files, and media/thumbnails of imports that never got their metadata. An unfinished
        // recording ("<id>.bin.tmp" whose metadata exists) is kept: the next list() finishes it, see recoverCaptures.
        val d = File(root, "items")
        fun hasMeta(f: File) = File(d, f.name.substringBefore('.') + ".meta").exists()
        root.walkTopDown().filter { it.isFile && it.name.endsWith(".tmp") }
            .forEach { if (it.parentFile != d || !it.name.endsWith(".bin.tmp") || !hasMeta(it)) it.delete() }
        d.listFiles()?.forEach { f -> if (!f.name.endsWith(".meta") && !hasMeta(f)) f.delete() }
    }

    /** Takes ownership of [dataKey]; it is zeroed on lock. */
    @Synchronized fun unlock(dataKey: ByteArray) {
        key?.fill(0)
        key = dataKey
    }

    @Synchronized fun lock() {
        generation++
        key?.fill(0)
        key = null
        // Told on the main thread (lock() also runs on worker threads), so stopped activities drop what they decrypted.
        if (lockListeners.isNotEmpty()) Handler(Looper.getMainLooper()).let { h -> lockListeners.forEach { h.post(it) } }
    }

    private val lockListeners = CopyOnWriteArrayList<Runnable>()
    fun addLockListener(r: Runnable) { lockListeners += r }
    fun removeLockListener(r: Runnable) { lockListeners -= r }

    /** Told on the main thread when a capture was stored (it finishes after the camera screen has closed). */
    private val changeListeners = CopyOnWriteArrayList<Runnable>()
    fun addChangeListener(r: Runnable) { changeListeners += r }
    fun removeChangeListener(r: Runnable) { changeListeners -= r }
    private fun changed() {
        if (changeListeners.isNotEmpty()) Handler(Looper.getMainLooper()).let { h -> changeListeners.forEach { h.post(it) } }
    }

    /** Recordings being written right now: their metadata exists before their media file does. */
    private val capturing: MutableSet<String> = java.util.concurrent.ConcurrentHashMap.newKeySet()

    /** Counts wipes, so a capture that finishes after a wipe does not leave a file under the destroyed key. */
    @Volatile private var wipes = 0

    /** A private copy of the data key. The caller must zero it when done. */
    @Synchronized fun keyCopy(): ByteArray = key?.copyOf() ?: throw IllegalStateException("Vault locked")

    /** Encrypted files exist (checked without creating the directory). */
    fun hasItems() = File(root, "items").list()?.isNotEmpty() == true

    fun list(): List<Item> {
        val k = keyCopy()
        try {
            recoverCaptures(k)
            return items.listFiles { f -> f.name.endsWith(".meta") }.orEmpty().filter { it.name.removeSuffix(".meta") !in capturing }.map { f ->
                val id = f.name.removeSuffix(".meta")
                runCatching {
                    val b = VaultCrypto.decryptAll(k, "$id/meta", f)
                    val j = try { JSONObject(String(b)) } finally { b.fill(0) }
                    Item(id, j.getString("mime"), j.getLong("added"), rot = PvShare.displayRotation(j.opt("rot")), from = j.optString("from", ""))
                }.getOrElse { Item(id, "", 0, damaged = true) }
            }.sortedByDescending { it.added }
        } finally { k.fill(0) }
    }

    /**
     * Finishes recordings that a crash, a killed process or a dead battery cut off: what was encrypted up
     * to the last complete chunk becomes a normal item. Needs the key, so it runs at the first list() after unlock.
     */
    @Synchronized private fun recoverCaptures(k: ByteArray) {
        items.listFiles { f -> f.name.endsWith(".bin.tmp") }?.forEach { t ->
            val id = t.name.removeSuffix(".bin.tmp")
            if (id in capturing || mediaFile(id).exists() || !metaFile(id).exists()) return@forEach
            if (VaultCrypto.recoverPartial(k, "$id/bin", t, mediaFile(id)) == 0L) delete(id) else addThumb(k, id, false)
        }
    }

    fun mediaFile(id: String) = File(items, "$id.bin")
    private fun thumbFile(id: String) = File(items, "$id.thm")
    private fun metaFile(id: String) = File(items, "$id.meta")

    fun thumbnail(id: String): Bitmap? = try {
        val k = keyCopy()
        val b = try { VaultCrypto.decryptAll(k, "$id/thm", thumbFile(id)) } finally { k.fill(0) }
        try { BitmapFactory.decodeByteArray(b, 0, b.size) } finally { b.fill(0) }
    } catch (_: Throwable) { null }

    /**
     * Imports one item with the caller's private key copy [k]. The stored copy is decrypted again and
     * compared in length with what was read before the original is touched. Any failure (including the
     * vault locking, via [cancelled]) removes the partial item, keeps the original and throws.
     */
    fun import(ctx: Context, uri: Uri, deleteOriginal: Boolean, k: ByteArray, cancelled: () -> Boolean): Outcome {
        val cr = ctx.contentResolver
        val mime = cr.getType(uri) ?: "application/octet-stream"
        val image = mime.startsWith("image/")
        if (!image && !mime.startsWith("video/")) throw IOException("Not a photo or video")
        val id = UUID.randomUUID().toString()
        val n: Long
        val thumb: ByteArray?
        try {
            thumb = makeThumb(ctx, uri, image)
            // Images are decrypted whole into RAM to view them, so they are capped; nothing may fill the disk.
            val cap = (root.usableSpace - RESERVE).let { if (image) minOf(it, VaultCrypto.MAX_IMAGE) else it }
            n = (cr.openInputStream(uri) ?: throw IOException("Cannot open source")).use {
                VaultCrypto.encryptStream(k, "$id/bin", it, mediaFile(id), cap, cancelled)
            }
            if (thumb != null) VaultCrypto.encryptBytes(k, "$id/thm", thumb, thumbFile(id))
            val meta = JSONObject().put("mime", mime).put("added", System.currentTimeMillis())
                .put("name", displayName(ctx, uri))
            // Meta written last: an item only appears once fully stored.
            VaultCrypto.encryptBytes(k, "$id/meta", meta.toString().toByteArray(), metaFile(id))

            if (cancelled()) throw IOException("Vault locked")
            if (VaultCrypto.verify(k, "$id/bin", mediaFile(id)) != n) throw IOException("Stored copy failed verification")
            VaultCrypto.decryptAll(k, "$id/meta", metaFile(id)).fill(0)
            // Import times are not readable from file timestamps.
            listOf(mediaFile(id), thumbFile(id), metaFile(id)).forEach { it.setLastModified(0) }
        } catch (t: Throwable) {
            delete(id)
            throw t
        }
        // No preview could be made: this phone probably cannot display the item, and nothing can be exported
        // again, so the original is the only usable copy and is never removed.
        if (thumb == null) return Outcome.KEPT_UNDISPLAYABLE
        if (!deleteOriginal) return Outcome.KEPT
        // A provider that reports a size different from what it delivered may have cut the stream short.
        val declared = declaredSize(ctx, uri)
        if (declared > 0 && declared != n) return Outcome.SIZE_MISMATCH
        return if (runCatching { DocumentsContract.deleteDocument(cr, uri) }.getOrDefault(false)) Outcome.REMOVED else Outcome.KEPT
    }

    private fun displayName(ctx: Context, uri: Uri): String = runCatching {
        ctx.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { c -> if (c.moveToFirst()) c.getString(0) else "" } ?: ""
    }.getOrDefault("")

    private fun declaredSize(ctx: Context, uri: Uri): Long = runCatching {
        ctx.contentResolver.query(uri, arrayOf(OpenableColumns.SIZE), null, null, null)
            ?.use { c -> if (c.moveToFirst() && !c.isNull(0)) c.getLong(0) else -1L } ?: -1L
    }.getOrDefault(-1L)

    private fun makeThumb(ctx: Context, uri: Uri, image: Boolean): ByteArray? = try {
        val bmp: Bitmap? = if (!image) {
            MediaMetadataRetriever().run {
                try {
                    setDataSource(ctx, uri)
                    getScaledFrameAtTime(1_000_000, MediaMetadataRetriever.OPTION_CLOSEST_SYNC, 320, 320)
                } finally { release() }
            }
        } else {
            // ImageDecoder applies the EXIF orientation, so portrait photos are stored upright.
            ImageDecoder.decodeBitmap(ImageDecoder.createSource(ctx.contentResolver, uri), thumbSampler)
        }
        bmp?.let(::jpeg)
    } catch (_: Throwable) { null }

    private val thumbSampler = ImageDecoder.OnHeaderDecodedListener { d, info, _ ->
        var s = 1
        while (minOf(info.size.width, info.size.height) / (s * 2) >= 320) s *= 2
        d.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
        d.setTargetSampleSize(s)
    }

    private fun jpeg(b: Bitmap): ByteArray = ByteArrayOutputStream().apply { b.compress(Bitmap.CompressFormat.JPEG, 80, this) }.toByteArray()

    /** Thumbnail of an item that exists only as its encrypted vault copy (captures, received items). */
    private fun thumbFromStored(k: ByteArray, id: String, image: Boolean): ByteArray? = try {
        val bmp: Bitmap? = if (image) {
            val b = VaultCrypto.decryptAll(k, "$id/bin", mediaFile(id))
            try { ImageDecoder.decodeBitmap(ImageDecoder.createSource(ByteBuffer.wrap(b)), thumbSampler) } finally { b.fill(0) }
        } else VaultCrypto.EncryptedReader(k, "$id/bin", mediaFile(id)).use { r ->
            MediaMetadataRetriever().run {
                try {
                    setDataSource(object : MediaDataSource() {
                        override fun readAt(position: Long, buffer: ByteArray, offset: Int, size: Int) = r.readAt(position, buffer, offset, size)
                        override fun getSize() = r.size
                        override fun close() {}
                    })
                    getScaledFrameAtTime(0, MediaMetadataRetriever.OPTION_CLOSEST_SYNC, 320, 320)
                } finally { release() }
            }
        }
        bmp?.let(::jpeg)
    } catch (_: Throwable) { null }

    private fun writeMeta(k: ByteArray, id: String, mime: String, name: String, from: String?, rot: Int) {
        val meta = JSONObject().put("mime", mime).put("added", System.currentTimeMillis()).put("name", name.take(200))
        if (from != null) meta.put("from", from)
        if (rot != 0) meta.put("rot", rot)
        VaultCrypto.encryptBytes(k, "$id/meta", meta.toString().toByteArray(), metaFile(id))
    }

    /** Best effort, after the metadata: the item is safe before the (slow, fallible) preview is made. */
    private fun addThumb(k: ByteArray, id: String, image: Boolean) {
        runCatching { thumbFromStored(k, id, image)?.let { VaultCrypto.encryptBytes(k, "$id/thm", it, thumbFile(id)) } }
        listOf(mediaFile(id), thumbFile(id), metaFile(id)).forEach { it.setLastModified(0) }
    }

    /** Free space a new recording may use. */
    fun captureSpace() = root.usableSpace - RESERVE

    /** Ends the stream after [max] bytes instead of failing: a recording that fills the storage is kept. */
    internal class CappedInput(private val src: InputStream, private var left: Long) : InputStream() {
        var hit = false
            private set
        override fun read(): Int {
            val b = ByteArray(1)
            return if (read(b, 0, 1) < 0) -1 else b[0].toInt() and 0xff
        }
        override fun read(b: ByteArray, off: Int, len: Int): Int {
            if (len == 0) return 0
            if (left <= 0) { hit = true; return -1 }
            val n = src.read(b, off, minOf(len.toLong(), left).toInt())
            if (n > 0) left -= n
            return n
        }
    }

    /**
     * Stores a photo or recording made by the in-app camera: [src] is encrypted as it arrives, nothing is
     * written in plaintext. Not cancelled by a lock: the caller's private key copy [k] finishes the item.
     *
     * A capture has no original to fall back on, so a video's metadata is written first and its media file
     * can be finished from any point: when the free space runs out or writing fails, what was recorded so
     * far is kept (returns true = cut short, the caller must stop the recorder), and a recording interrupted
     * by a killed process is finished by [recoverCaptures] at the next unlock.
     */
    fun addCaptured(k: ByteArray, mime: String, src: InputStream, rot: Int = 0): Boolean {
        val id = UUID.randomUUID().toString()
        val video = mime.startsWith("video/")
        val w = wipes
        var cut = false
        capturing += id
        try {
            val space = captureSpace()
            val n = if (!video) VaultCrypto.encryptStream(k, "$id/bin", src, mediaFile(id), space) else {
                writeMeta(k, id, mime, "", null, rot)
                val capped = CappedInput(src, space)
                try {
                    VaultCrypto.encryptStream(k, "$id/bin", capped, mediaFile(id), keepPartial = true).also { cut = capped.hit }
                } catch (e: IOException) {
                    cut = true
                    VaultCrypto.recoverPartial(k, "$id/bin", File(mediaFile(id).path + ".tmp"), mediaFile(id))
                }
            }
            if (n == 0L) throw IOException("Nothing was captured")
            if (!video) writeMeta(k, id, mime, "", null, rot)
            if (w != wipes) throw IOException("The vault was wiped")
        } catch (t: Throwable) {
            delete(id)
            throw t
        } finally { capturing -= id }
        changed() // listed from here on; the preview follows
        addThumb(k, id, !video)
        if (w != wipes) delete(id)
        changed()
        return cut
    }

    // ---------- Vault-to-vault sharing (PVS1 / PVID1). Identity and contacts are ordinary encrypted vault files. ----------

    private val shareLock = Any()
    private fun shareFile(name: String) = File(File(root, "share").apply { mkdirs() }, name)

    private class Me(val agree: PvShare.KeyPair, val sign: PvShare.KeyPair, val name: String) {
        fun zero() { agree.priv.fill(0); sign.priv.fill(0) }
    }

    /** The two private keys live only in this encrypted file; [createName] != null creates them on first use. */
    private fun me(k: ByteArray, createName: String? = null): Me? = synchronized(shareLock) {
        val f = shareFile("me.bin")
        val fixed = 2 * (32 + PvShare.PUB)
        if (f.exists()) {
            val b = VaultCrypto.decryptAll(k, "share/me", f)
            try {
                if (b.size < fixed) throw IOException("Sharing identity is damaged")
                Me(
                    PvShare.KeyPair(b.copyOfRange(0, 32), b.copyOfRange(32, 97)),
                    PvShare.KeyPair(b.copyOfRange(97, 129), b.copyOfRange(129, 194)),
                    String(b, fixed, b.size - fixed)
                )
            } finally { b.fill(0) }
        } else if (createName == null) null else {
            val a = PvShare.newKeyPair()
            val s = PvShare.newKeyPair()
            val name = PvShare.clipName(createName)
            val nb = name.toByteArray()
            val b = ByteBuffer.allocate(fixed + nb.size).put(a.priv).put(a.pub).put(s.priv).put(s.pub).put(nb).array()
            try { VaultCrypto.encryptBytes(k, "share/me", b, f) } finally { b.fill(0) }
            Me(a, s, name)
        }
    }

    /** This vault's public identity; null when none exists yet and [createName] is null. */
    fun myCode(k: ByteArray, createName: String? = null): MyCode? {
        val m = me(k, createName) ?: return null
        try {
            return MyCode(m.agree.pub + m.sign.pub, m.name, PvShare.encodeIdentity(m.agree.pub, m.sign.pub, m.name))
        } finally { m.zero() }
    }

    fun contacts(k: ByteArray): List<Contact> = synchronized(shareLock) {
        val f = shareFile("contacts.bin")
        if (!f.exists()) return emptyList()
        val b = ByteBuffer.wrap(VaultCrypto.decryptAll(k, "share/contacts", f))
        try {
            List(b.short.toInt() and 0xffff) {
                val id = ByteArray(PvShare.ID).also { b.get(it) }
                val name = ByteArray(b.get().toInt() and 0xff).also { b.get(it) }
                Contact(id, String(name))
            }
        } catch (e: java.nio.BufferUnderflowException) { throw IOException("Contact list is damaged") }
    }

    private fun saveContacts(k: ByteArray, list: List<Contact>) {
        val out = ByteArrayOutputStream()
        out.write(list.size shr 8); out.write(list.size)
        for (c in list) {
            val n = PvShare.clipName(c.name).toByteArray()
            out.write(c.id); out.write(n.size); out.write(n)
        }
        VaultCrypto.encryptBytes(k, "share/contacts", out.toByteArray(), shareFile("contacts.bin"))
    }

    /** Only called after the user confirmed the safety code. Replaces an entry with the same keys. */
    fun addContact(k: ByteArray, c: Contact) = synchronized(shareLock) {
        if (c.id.size != PvShare.ID) throw IOException("Bad contact")
        PvShare.toPublic(c.agreePub); PvShare.toPublic(c.signPub)
        val rest = contacts(k).filterNot { it.id.contentEquals(c.id) }
        if (rest.size >= 1000) throw IOException("Too many contacts")
        saveContacts(k, rest + c)
    }

    fun removeContact(k: ByteArray, id: ByteArray) = synchronized(shareLock) {
        saveContacts(k, contacts(k).filterNot { it.id.contentEquals(id) })
    }

    private class ReaderStream(private val r: VaultCrypto.EncryptedReader) : InputStream() {
        private var pos = 0L
        override fun read(): Int {
            val b = ByteArray(1)
            return if (read(b, 0, 1) < 0) -1 else b[0].toInt() and 0xff
        }
        override fun read(b: ByteArray, off: Int, len: Int): Int {
            if (len == 0) return 0
            val n = r.readAt(pos, b, off, len)
            if (n > 0) pos += n
            return n
        }
    }

    /** Writes item [id] to [out] as a .pvshare package that only [to] can open. Only ciphertext is written. */
    fun sendTo(k: ByteArray, id: String, to: Contact, out: OutputStream, cancelled: () -> Boolean) {
        val m = me(k) ?: throw ShareException("This vault has no vault code yet")
        try {
            val b = VaultCrypto.decryptAll(k, "$id/meta", metaFile(id))
            val j = try { JSONObject(String(b)) } finally { b.fill(0) }
            val meta = PvShare.Meta(j.getString("mime"), j.optString("name", ""), j.getLong("added"), PvShare.displayRotation(j.opt("rot")))
            VaultCrypto.EncryptedReader(k, "$id/bin", mediaFile(id)).use { r ->
                // Earlier in-app recordings (MPEG-2 TS) go out as MP4, which iPhone and PC play; strictly, so a
                // conversion failure fails the send instead of sending a cut-short video. An MP4 recording cut
                // short by a crash goes without its torn last fragment, which some players refuse.
                val toMp4 = meta.mime == "video/mp2t" && TsToMp4(ReaderStream(r)).probe()
                val media = when {
                    toMp4 -> TsToMp4(ReaderStream(r), strict = true)
                    meta.mime.startsWith("video/") -> CappedInput(ReaderStream(r), SeekableFmp4(r.size) { p, b, o, n -> r.readAt(p, b, o, n) }.completeSize)
                    else -> ReaderStream(r)
                }
                PvShare.seal(m.sign, to.agreePub, if (toMp4) PvShare.Meta("video/mp4", meta.name, meta.added, meta.rot) else meta, media, out, cancelled)
            }
        } finally { m.zero() }
    }

    /**
     * Opens a .pvshare package from [input] (every check of the format's section 4) and decrypts it
     * record by record straight into encrypted vault storage. Returns the confirmed contact it came
     * from. Any failure, including a later record that does not authenticate, removes the partial item.
     */
    fun receive(k: ByteArray, input: InputStream, cancelled: () -> Boolean): String {
        val m = me(k) ?: throw ShareException("This vault has no vault code yet, so no package can be meant for it")
        val known = contacts(k)
        var sender: Contact? = null
        val o = try {
            PvShare.open(input, m.agree) { p -> known.firstOrNull { it.signPub.contentEquals(p) }.also { sender = it } != null }
        } finally { m.zero() }
        val from = sender?.name ?: throw ShareException("The sender is not one of your confirmed contacts")
        val id = UUID.randomUUID().toString()
        try {
            val cap = (root.usableSpace - RESERVE).let { if (o.meta.mime.startsWith("image/")) minOf(it, VaultCrypto.MAX_IMAGE) else it }
            o.media.use {
                VaultCrypto.encryptStream(k, "$id/bin", it, mediaFile(id), cap, cancelled)
                if (it.read() != -1) throw IOException("Package was not read to its end")
            }
            if (cancelled()) throw IOException("Vault locked")
            writeMeta(k, id, o.meta.mime, o.meta.name, from, o.meta.rot)
        } catch (t: Throwable) {
            delete(id)
            throw t
        }
        addThumb(k, id, o.meta.mime.startsWith("image/"))
        return from
    }

    /** Unlinks the item's files. Not a secure erase: flash may keep the (encrypted) blocks; only wipeAll destroys the key. */
    fun delete(id: String) {
        listOf(metaFile(id), mediaFile(id), thumbFile(id), File(mediaFile(id).path + ".tmp")).forEach { it.delete() }
    }

    /**
     * Crypto-erase, irreversible. The key file goes first so a crash can never leave a key file
     * without its Keystore key; then the hardware key, then the files (items, sharing identity, contacts).
     * False when the files are gone but the hardware key could not be confirmed destroyed.
     */
    fun wipeAll(): Boolean {
        lock()
        wipes++
        wrappedKeyFile.delete()
        val keyGone = VaultCrypto.deleteWrapKey()
        root.deleteRecursively()
        root.mkdirs()
        return keyGone
    }
}

/** Runs imports, sends and receives on a process-wide thread so they do not depend on an activity instance. State is main-thread only. */
object Importer {
    private val exec = Executors.newSingleThreadExecutor()
    private val ui = Handler(Looper.getMainLooper())

    var running = false
        private set
    var progress: String? = null
        private set
    /** Result of the last batch, shown once by the activity. */
    var report: String? = null
    var listener: (() -> Unit)? = null

    /** Serialised with imports (used for wipe, so it never races files still being written). */
    fun run(task: () -> Unit) = exec.execute(task)

    /**
     * One background job at a time (import, send, receive). While it runs the activities keep the screen on
     * and do not idle-lock; [body] gets a private key copy and must stop when cancelled() (the vault locked).
     */
    fun job(first: String, locked: String, body: (k: ByteArray, cancelled: () -> Boolean, progress: (String) -> Unit) -> String) {
        val gen = Vault.generation
        val k = try { Vault.keyCopy() } catch (_: IllegalStateException) {
            report = locked
            listener?.invoke()
            return
        }
        running = true
        progress = first
        listener?.invoke()
        exec.execute {
            val cancelled = { Vault.generation != gen }
            val text = try {
                body(k, cancelled) { p -> ui.post { if (running) { progress = p; listener?.invoke() } } }
            } catch (t: Throwable) { "Failed (${t.javaClass.simpleName})." } finally { k.fill(0) }
            ui.post { running = false; progress = null; report = text; listener?.invoke() }
        }
    }

    private fun why(t: Throwable, cancelled: Boolean) = when {
        cancelled -> "the vault locked (app left the screen, screen off, Lock or idle timeout). Keep the app open and try again."
        t is ShareException -> t.message + "."
        else -> "the file could not be read or written, or there is not enough space (${t.javaClass.simpleName})."
    }

    /** Writes the encrypted package for one contact to the document the user created. */
    fun send(app: Context, itemId: String, contactId: ByteArray, uri: Uri) =
        job("Encrypting for your contact…", "The vault was locked. Nothing was shared.") { k, cancelled, _ ->
            val ourOwn = isEmpty(app.contentResolver, uri) // measured before anything is written
            var opened = false
            try {
                val to = Vault.contacts(k).firstOrNull { it.id.contentEquals(contactId) } ?: throw ShareException("That contact no longer exists")
                opened = true
                openTruncated(app.contentResolver, uri).use {
                    Vault.sendTo(k, itemId, to, it, cancelled)
                }
                "An encrypted package for ${to.name} was saved where you chose. Only that vault can open it; send the file " +
                    "by any channel.\n\nOnce ${to.name} has it, it cannot be taken back, and nothing stops them from photographing their screen."
            } catch (t: Throwable) {
                discardTarget(app.contentResolver, uri, ourOwn, opened)
                "Nothing was shared: " + why(t, cancelled())
            }
        }

    /** "w" may keep the old tail of an overwritten document (Android 10+); "wt" truncates. Some providers only take "w". */
    fun openTruncated(cr: ContentResolver, uri: Uri): OutputStream =
        runCatching { cr.openOutputStream(uri, "wt") }.getOrNull() ?: cr.openOutputStream(uri, "w") ?: throw IOException("Cannot open target")

    /** True only for a document known to hold nothing, i.e. the one the save dialog just created. */
    fun isEmpty(cr: ContentResolver, uri: Uri): Boolean = runCatching {
        cr.query(uri, arrayOf(OpenableColumns.SIZE), null, null, null)?.use { c -> c.moveToFirst() && !c.isNull(0) && c.getLong(0) == 0L }
    }.getOrNull() == true

    /**
     * Cleans up a save target that will not hold a finished package. Only an empty document (the one just
     * created) is deleted; an existing file the user chose to overwrite is never deleted, only emptied if
     * a partial package was already written into it.
     */
    fun discardTarget(cr: ContentResolver, uri: Uri, empty: Boolean = isEmpty(cr, uri), written: Boolean = false) {
        val deleted = empty && runCatching { DocumentsContract.deleteDocument(cr, uri) }.getOrDefault(false)
        if (!deleted && written) runCatching { openTruncated(cr, uri).close() }
    }

    fun receive(app: Context, uri: Uri) =
        job("Checking and decrypting the package…", "The vault was locked. Nothing was received.") { k, cancelled, _ ->
            try {
                val from = (app.contentResolver.openInputStream(uri) ?: throw IOException("Cannot open package")).use {
                    Vault.receive(k, it, cancelled)
                }
                "Received 1 item from your confirmed contact \"$from\". It is now in this vault. " +
                    "The package file is still where it was; it is useless to anyone else and can be deleted."
            } catch (t: Throwable) {
                "Nothing was received: " + why(t, cancelled())
            }
        }

    fun start(app: Context, uris: List<Uri>, deleteOriginals: Boolean) =
        job("Encrypting 1 of ${uris.size}…", "The vault was locked. Nothing was imported; the originals are untouched.") { k, cancelled, progress ->
            var ok = 0; var removed = 0; var mismatch = 0; var failed = 0; var undisplayable = 0
            for ((i, u) in uris.withIndex()) {
                if (cancelled()) break
                progress("Encrypting ${i + 1} of ${uris.size}…")
                try {
                    when (Vault.import(app, u, deleteOriginals, k, cancelled)) {
                        Vault.Outcome.REMOVED -> removed++
                        Vault.Outcome.SIZE_MISMATCH -> mismatch++
                        Vault.Outcome.KEPT_UNDISPLAYABLE -> undisplayable++
                        Vault.Outcome.KEPT -> {}
                    }
                    ok++
                } catch (_: Throwable) {
                    if (!cancelled()) failed++
                }
            }
            val aborted = uris.size - ok - failed
            val kept = ok - removed - undisplayable
            buildString {
                append("Stored $ok of ${uris.size} in the vault (encrypted and verified).")
                if (aborted > 0) append("\n\n$aborted item(s) were NOT imported because the vault locked (app left the screen, screen off, Lock or idle timeout). Their originals are untouched; import them again and keep the app open.")
                if (failed > 0) append("\n\n$failed item(s) failed (not a photo/video, unreadable, too large, or no space). Their originals are untouched.")
                if (undisplayable > 0) append("\n\n$undisplayable item(s) were stored, but this phone could not make a preview of them, so it probably cannot display them. Their ORIGINALS WERE KEPT, because nothing can be exported from the vault again. Open them in the vault; if they do not show, delete the vault copy.")
                if (deleteOriginals && removed > 0) append("\n\n$removed original(s) were removed from where you picked them.")
                if (deleteOriginals && kept > 0) append("\n\n$kept original(s) could NOT be removed" +
                    (if (mismatch > 0) " ($mismatch because the source reported a different size than it delivered; check those vault copies first)" else "") +
                    ". Delete them yourself in your gallery or files app.")
                if (!deleteOriginals && ok > 0) append("\n\nThe originals were kept and are still visible to other apps.")
                if (ok > 0) append("\n\nThe vault cannot reach other copies: empty your gallery's trash and delete copies in cloud backup (Google Photos etc.), chat apps and Downloads yourself.")
            }
        }
}
