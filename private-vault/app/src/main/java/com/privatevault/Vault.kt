package com.privatevault

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.UUID

data class Item(val id: String, val mime: String, val added: Long) {
    val isVideo get() = mime.startsWith("video/")
}

/** Encrypted on-device store. Everything lives in app-private internal storage. */
object Vault {
    @Volatile private var key: ByteArray? = null
    /** True while the system file picker is open so the app doesn't auto-lock mid-import. */
    @Volatile var pickerOpen = false

    val isUnlocked get() = key != null

    private lateinit var root: File
    private val items get() = File(root, "items").apply { mkdirs() }
    val wrappedKeyFile get() = File(root, "key.bin")

    fun init(ctx: Context) {
        // noBackupFilesDir: excluded from every backup mechanism.
        root = File(ctx.noBackupFilesDir, "vault").apply { mkdirs() }
        // Clear any half-written temp files from an interrupted import.
        root.walkTopDown().filter { it.name.endsWith(".tmp") }.forEach { it.delete() }
    }

    fun unlock(dataKey: ByteArray) { key = dataKey }

    fun lock() {
        key?.fill(0)
        key = null
    }

    fun requireKey(): ByteArray = key ?: throw IllegalStateException("Vault locked")

    fun list(): List<Item> {
        val k = requireKey()
        return items.listFiles { f -> f.name.endsWith(".meta") }.orEmpty().mapNotNull { f ->
            val id = f.name.removeSuffix(".meta")
            runCatching {
                val j = JSONObject(String(VaultCrypto.decryptAll(k, "$id/meta", f)))
                Item(id, j.getString("mime"), j.getLong("added"))
            }.getOrNull()
        }.sortedByDescending { it.added }
    }

    fun mediaFile(id: String) = File(items, "$id.bin")
    private fun thumbFile(id: String) = File(items, "$id.thm")
    private fun metaFile(id: String) = File(items, "$id.meta")

    fun thumbnail(id: String): Bitmap? = runCatching {
        val b = VaultCrypto.decryptAll(requireKey(), "$id/thm", thumbFile(id))
        BitmapFactory.decodeByteArray(b, 0, b.size)
    }.getOrNull()

    /** Imports one item. Returns true if the original was also removed from the shared gallery. */
    fun import(ctx: Context, uri: Uri, deleteOriginal: Boolean): Boolean {
        val k = requireKey()
        val cr = ctx.contentResolver
        val mime = cr.getType(uri) ?: "application/octet-stream"
        if (!mime.startsWith("image/") && !mime.startsWith("video/")) return false
        val id = UUID.randomUUID().toString()

        val thumb = makeThumb(ctx, uri, mime)
        cr.openInputStream(uri)!!.use { VaultCrypto.encryptStream(k, "$id/bin", it, mediaFile(id)) }
        if (thumb != null) VaultCrypto.encryptBytes(k, "$id/thm", thumb, thumbFile(id))
        val meta = JSONObject().put("mime", mime).put("added", System.currentTimeMillis())
            .put("name", displayName(ctx, uri))
        // Meta written last: an item only appears once fully stored.
        VaultCrypto.encryptBytes(k, "$id/meta", meta.toString().toByteArray(), metaFile(id))

        if (!deleteOriginal) return false
        return runCatching { DocumentsContract.deleteDocument(cr, uri) }.getOrDefault(false)
    }

    private fun displayName(ctx: Context, uri: Uri): String = runCatching {
        ctx.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { c -> if (c.moveToFirst()) c.getString(0) else "" } ?: ""
    }.getOrDefault("")

    private fun makeThumb(ctx: Context, uri: Uri, mime: String): ByteArray? = runCatching {
        val bmp: Bitmap? = if (mime.startsWith("video/")) {
            MediaMetadataRetriever().run {
                try {
                    setDataSource(ctx, uri)
                    getScaledFrameAtTime(1_000_000, MediaMetadataRetriever.OPTION_CLOSEST_SYNC, 320, 320)
                } finally { release() }
            }
        } else {
            val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            ctx.contentResolver.openInputStream(uri)!!.use { BitmapFactory.decodeStream(it, null, o) }
            var s = 1
            while (o.outWidth / (s * 2) >= 320 && o.outHeight / (s * 2) >= 320) s *= 2
            ctx.contentResolver.openInputStream(uri)!!.use {
                BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = s })
            }
        }
        bmp?.let { ByteArrayOutputStream().apply { it.compress(Bitmap.CompressFormat.JPEG, 80, this) }.toByteArray() }
    }.getOrNull()

    fun delete(id: String) {
        listOf(metaFile(id), mediaFile(id), thumbFile(id)).forEach { it.delete() }
    }

    /** Destroys the hardware key first (crypto-erase), then the files. Irreversible. */
    fun wipeAll() {
        lock()
        VaultCrypto.deleteWrapKey()
        root.deleteRecursively()
        root.mkdirs()
    }
}
