package com.privatevault

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageDecoder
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
import java.util.UUID
import java.util.concurrent.Executors

/** [damaged] = the item's metadata did not authenticate (corrupted or tampered with); it can only be deleted. */
data class Item(val id: String, val mime: String, val added: Long, val damaged: Boolean = false) {
    val isVideo get() = mime.startsWith("video/")
}

/** Encrypted on-device store. Everything lives in app-private internal storage. */
object Vault {
    enum class Outcome { REMOVED, KEPT, SIZE_MISMATCH }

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
        // Half-written temp files, and media/thumbnails of imports that never got their metadata.
        root.walkTopDown().filter { it.isFile && it.name.endsWith(".tmp") }.forEach { it.delete() }
        val d = File(root, "items")
        d.listFiles()?.forEach { f ->
            if (!f.name.endsWith(".meta") && !File(d, f.name.substringBeforeLast('.') + ".meta").exists()) f.delete()
        }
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
    }

    /** A private copy of the data key. The caller must zero it when done. */
    @Synchronized fun keyCopy(): ByteArray = key?.copyOf() ?: throw IllegalStateException("Vault locked")

    /** Encrypted files exist (checked without creating the directory). */
    fun hasItems() = File(root, "items").list()?.isNotEmpty() == true

    fun list(): List<Item> {
        val k = keyCopy()
        try {
            return items.listFiles { f -> f.name.endsWith(".meta") }.orEmpty().map { f ->
                val id = f.name.removeSuffix(".meta")
                runCatching {
                    val b = VaultCrypto.decryptAll(k, "$id/meta", f)
                    val j = try { JSONObject(String(b)) } finally { b.fill(0) }
                    Item(id, j.getString("mime"), j.getLong("added"))
                }.getOrElse { Item(id, "", 0, damaged = true) }
            }.sortedByDescending { it.added }
        } finally { k.fill(0) }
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
        try {
            val thumb = makeThumb(ctx, uri, image)
            // Images are decrypted whole into RAM to view them, so they are capped; nothing may fill the disk.
            val cap = (root.usableSpace - RESERVE).let { if (image) minOf(it, VaultCrypto.MAX_IN_MEMORY) else it }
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
            ImageDecoder.decodeBitmap(ImageDecoder.createSource(ctx.contentResolver, uri)) { d, info, _ ->
                var s = 1
                while (minOf(info.size.width, info.size.height) / (s * 2) >= 320) s *= 2
                d.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                d.setTargetSampleSize(s)
            }
        }
        bmp?.let { ByteArrayOutputStream().apply { it.compress(Bitmap.CompressFormat.JPEG, 80, this) }.toByteArray() }
    } catch (_: Throwable) { null }

    /** Unlinks the item's files. Not a secure erase: flash may keep the (encrypted) blocks; only wipeAll destroys the key. */
    fun delete(id: String) {
        listOf(metaFile(id), mediaFile(id), thumbFile(id)).forEach { it.delete() }
    }

    /**
     * Crypto-erase, irreversible. The key file goes first so a crash can never leave a key file
     * without its Keystore key; then the hardware key, then the files.
     */
    fun wipeAll() {
        lock()
        wrappedKeyFile.delete()
        VaultCrypto.deleteWrapKey()
        root.deleteRecursively()
        root.mkdirs()
    }
}

/** Runs imports on a process-wide thread so they do not depend on an activity instance. State is main-thread only. */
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

    fun start(app: Context, uris: List<Uri>, deleteOriginals: Boolean) {
        val gen = Vault.generation
        val k = try { Vault.keyCopy() } catch (_: IllegalStateException) {
            report = "The vault was locked. Nothing was imported; the originals are untouched."
            listener?.invoke()
            return
        }
        running = true
        progress = "Encrypting 1 of ${uris.size}…"
        listener?.invoke()
        exec.execute {
            val cancelled = { Vault.generation != gen }
            var ok = 0; var removed = 0; var mismatch = 0; var failed = 0
            try {
                for ((i, u) in uris.withIndex()) {
                    if (cancelled()) break
                    ui.post { if (running) { progress = "Encrypting ${i + 1} of ${uris.size}…"; listener?.invoke() } }
                    try {
                        when (Vault.import(app, u, deleteOriginals, k, cancelled)) {
                            Vault.Outcome.REMOVED -> removed++
                            Vault.Outcome.SIZE_MISMATCH -> mismatch++
                            Vault.Outcome.KEPT -> {}
                        }
                        ok++
                    } catch (_: Throwable) {
                        if (!cancelled()) failed++
                    }
                }
            } finally { k.fill(0) }
            val aborted = uris.size - ok - failed
            val kept = ok - removed
            val text = buildString {
                append("Stored $ok of ${uris.size} in the vault (encrypted and verified).")
                if (aborted > 0) append("\n\n$aborted item(s) were NOT imported because the vault locked (app left the screen, screen off, Lock or idle timeout). Their originals are untouched; import them again and keep the app open.")
                if (failed > 0) append("\n\n$failed item(s) failed (not a photo/video, unreadable, too large, or no space). Their originals are untouched.")
                if (deleteOriginals && removed > 0) append("\n\n$removed original(s) were removed from where you picked them.")
                if (deleteOriginals && kept > 0) append("\n\n$kept original(s) could NOT be removed" +
                    (if (mismatch > 0) " ($mismatch because the source reported a different size than it delivered; check those vault copies first)" else "") +
                    ". Delete them yourself in your gallery or files app.")
                if (!deleteOriginals && ok > 0) append("\n\nThe originals were kept and are still visible to other apps.")
                if (ok > 0) append("\n\nThe vault cannot reach other copies: empty your gallery's trash and delete copies in cloud backup (Google Photos etc.), chat apps and Downloads yourself.")
            }
            ui.post { running = false; progress = null; report = text; listener?.invoke() }
        }
    }
}
