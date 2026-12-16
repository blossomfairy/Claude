package com.privatevault

import android.app.Activity
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.ImageDecoder
import android.media.MediaDataSource
import android.media.MediaPlayer
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.ViewGroup
import android.view.WindowInsets
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.MediaController
import android.widget.Toast
import java.nio.ByteBuffer
import java.util.concurrent.Executors

/** Displays one item. Decrypts in memory only; no share, export, open-with, or copy actions exist. */
class ViewerActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private val ui = Handler(Looper.getMainLooper())
    private var player: MediaPlayer? = null
    private var reader: VaultCrypto.EncryptedReader? = null
    private var controller: MediaController? = null
    private var surface: SurfaceView? = null
    private var surfaceCb: SurfaceHolder.Callback? = null
    private var image: ImageView? = null
    private var videoW = 0
    private var videoH = 0
    private var visible = false

    private val idle = Runnable { onIdle() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val id = intent.getStringExtra("id")
        if (!Vault.isUnlocked || id == null) { finish(); return }
        // The root takes the system-bar and cutout insets as padding; content and video controls live inside it.
        val root = FrameLayout(this).apply {
            setBackgroundColor(Color.BLACK)
            setOnApplyWindowInsetsListener { v, i ->
                val b = i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                v.setPadding(b.left, b.top, b.right, b.bottom)
                i
            }
        }
        val frame = FrameLayout(this)
        root.addView(frame, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(root)
        if (intent.getStringExtra("mime").orEmpty().startsWith("video/")) showVideo(frame, id) else showImage(frame, id)
    }

    override fun onStart() {
        super.onStart()
        visible = true
    }

    override fun onResume() {
        super.onResume()
        if (!Vault.isUnlocked) finish() else armIdle()
    }

    override fun onStop() {
        super.onStop()
        visible = false
        ui.removeCallbacks(idle)
        controller?.hide() // stops the controller's progress ticks before the player can be released
        mp(Unit) { if (it.isPlaying) it.pause() }
        if (!Vault.isUnlocked) finish()
    }

    override fun onUserInteraction() = armIdle()

    private fun armIdle() {
        ui.removeCallbacks(idle)
        if (visible) ui.postDelayed(idle, VaultApp.IDLE_MS)
    }

    private fun onIdle() {
        if (mp(false) { it.isPlaying }) return armIdle()
        Vault.lock(); finish()
    }

    /** Runs [f] on the player; [d] when it is gone or in a state that rejects the call. */
    private inline fun <T> mp(d: T, f: (MediaPlayer) -> T): T =
        try { player?.let(f) ?: d } catch (_: IllegalStateException) { d }

    private fun fail(msg: String) {
        if (isFinishing || isDestroyed) return
        Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
        finish()
    }

    private fun showImage(frame: FrameLayout, id: String) {
        val iv = ImageView(this).apply { scaleType = ImageView.ScaleType.FIT_CENTER }.also { image = it }
        frame.addView(iv, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        val dm = resources.displayMetrics
        val budget = 2L * dm.widthPixels * dm.heightPixels
        io.execute {
            var bytes: ByteArray? = null
            val bmp = try {
                val k = Vault.keyCopy()
                bytes = try { VaultCrypto.decryptAll(k, "$id/bin", Vault.mediaFile(id)) } finally { k.fill(0) }
                decode(bytes, budget)
            } catch (_: Throwable) { null } finally { bytes?.fill(0) }
            ui.post {
                if (isDestroyed) return@post
                if (bmp != null) iv.setImageBitmap(bmp) else fail("This item could not be opened.")
            }
        }
    }

    /**
     * ImageDecoder applies the EXIF orientation. The sample size keeps the bitmap within about two
     * screens of pixels and 4096 px per side, so huge photos and panoramas neither exhaust memory nor
     * exceed what a canvas can draw.
     */
    private fun decode(bytes: ByteArray, maxPixels: Long): Bitmap {
        var extra = 1
        while (true) try {
            return ImageDecoder.decodeBitmap(ImageDecoder.createSource(ByteBuffer.wrap(bytes))) { d, info, _ ->
                val w = info.size.width.toLong(); val h = info.size.height.toLong()
                var s = extra
                while ((w / s) * (h / s) > maxPixels || maxOf(w, h) / s > 4096) s *= 2
                d.setTargetSampleSize(s)
            }
        } catch (e: OutOfMemoryError) {
            if (extra >= 64) throw e
            extra *= 2
        }
    }

    private fun showVideo(frame: FrameLayout, id: String) {
        val r = try {
            val k = Vault.keyCopy()
            try { VaultCrypto.EncryptedReader(k, "$id/bin", Vault.mediaFile(id)) } finally { k.fill(0) }
        } catch (_: Exception) {
            return fail("This video is missing or damaged.")
        }
        reader = r
        val sv = SurfaceView(this).also { surface = it }
        sv.setSecure(true) // explicit, not only inherited from the FLAG_SECURE window
        frame.addView(sv, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, Gravity.CENTER))
        val mc = MediaController(this).also { controller = it }
        val p = MediaPlayer().also { player = it }
        try {
            p.setDataSource(object : MediaDataSource() {
                override fun readAt(position: Long, buffer: ByteArray, offset: Int, size: Int) =
                    r.readAt(position, buffer, offset, size)
                override fun getSize() = r.size
                override fun close() {}
            })
        } catch (_: Exception) {
            return fail("This video cannot be played on this device.")
        }
        val cb = object : SurfaceHolder.Callback {
            override fun surfaceCreated(h: SurfaceHolder) { mp(Unit) { it.setDisplay(h) } }
            override fun surfaceChanged(h: SurfaceHolder, f: Int, w: Int, ht: Int) {}
            // Reads the field: after onDestroy it is null, so a released player is never touched.
            override fun surfaceDestroyed(h: SurfaceHolder) { mp(Unit) { it.setDisplay(null) } }
        }.also { surfaceCb = it }
        sv.holder.addCallback(cb)
        // Refit after rotation, split-screen resize or inset changes: the new size is only known after layout.
        frame.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> frame.post { fit(frame) } }
        p.setOnPreparedListener {
            if (player == null) return@setOnPreparedListener
            videoW = it.videoWidth; videoH = it.videoHeight
            fit(frame)
            mc.setMediaPlayer(object : MediaController.MediaPlayerControl {
                override fun start() = mp(Unit) { m -> m.start() }
                override fun pause() = mp(Unit) { m -> m.pause() }
                override fun getDuration() = mp(0) { m -> m.duration }
                override fun getCurrentPosition() = mp(0) { m -> m.currentPosition }
                override fun seekTo(pos: Int) = mp(Unit) { m -> m.seekTo(pos) }
                override fun isPlaying() = mp(false) { m -> m.isPlaying }
                override fun getBufferPercentage() = 100
                override fun canPause() = true
                override fun canSeekBackward() = true
                override fun canSeekForward() = true
                override fun getAudioSessionId() = mp(0) { m -> m.audioSessionId }
            })
            mc.setAnchorView(frame)
            if (visible) { mp(Unit) { m -> m.start() }; mc.show() }
        }
        p.setOnErrorListener { _, _, _ -> fail("This video cannot be played on this device."); true }
        frame.setOnClickListener { if (mc.isShowing) mc.hide() else if (visible) mc.show() }
        try { p.prepareAsync() } catch (_: IllegalStateException) { fail("This video cannot be played on this device.") }
    }

    private fun fit(frame: FrameLayout) {
        val sv = surface ?: return
        val w = frame.width; val h = frame.height
        if (videoW <= 0 || videoH <= 0 || w <= 0 || h <= 0) return
        val scale = minOf(w.toFloat() / videoW, h.toFloat() / videoH)
        val nw = (videoW * scale).toInt(); val nh = (videoH * scale).toInt()
        val lp = sv.layoutParams
        if (lp.width != nw || lp.height != nh) sv.layoutParams = FrameLayout.LayoutParams(nw, nh, Gravity.CENTER)
    }

    override fun onDestroy() {
        super.onDestroy()
        ui.removeCallbacksAndMessages(null)
        controller?.hide(); controller = null
        surfaceCb?.let { surface?.holder?.removeCallback(it) }
        val p = player
        player = null // from here every wrapper and callback sees "no player"
        p?.release()
        reader?.close(); reader = null
        image?.setImageDrawable(null)
        io.shutdownNow()
    }
}
