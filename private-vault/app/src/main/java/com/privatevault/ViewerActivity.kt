package com.privatevault

import android.app.Activity
import android.graphics.BitmapFactory
import android.graphics.Color
import android.media.MediaDataSource
import android.media.MediaPlayer
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.MediaController
import java.util.concurrent.Executors

/** Displays one item. Decrypts in memory only; no share, export, open-with, or copy actions exist. */
class ViewerActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private val ui = Handler(Looper.getMainLooper())
    private var player: MediaPlayer? = null
    private var reader: VaultCrypto.EncryptedReader? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val id = intent.getStringExtra("id")
        if (!Vault.isUnlocked || id == null) { finish(); return }
        val root = FrameLayout(this).apply { setBackgroundColor(Color.BLACK) }
        setContentView(root)
        if (intent.getStringExtra("mime").orEmpty().startsWith("video/")) showVideo(root, id) else showImage(root, id)
    }

    override fun onResume() {
        super.onResume()
        if (!Vault.isUnlocked) finish()
    }

    override fun onStop() {
        super.onStop()
        player?.pause()
        if (!Vault.isUnlocked) finish()
    }

    private fun showImage(root: FrameLayout, id: String) {
        val iv = ImageView(this).apply { scaleType = ImageView.ScaleType.FIT_CENTER }
        root.addView(iv, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        val dm = resources.displayMetrics
        io.execute {
            val bmp = runCatching {
                val bytes = VaultCrypto.decryptAll(Vault.requireKey(), "$id/bin", Vault.mediaFile(id))
                val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size, o)
                var s = 1
                while (o.outWidth / (s * 2) >= dm.widthPixels && o.outHeight / (s * 2) >= dm.heightPixels) s *= 2
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = s })
                    .also { bytes.fill(0) }
            }.getOrNull()
            ui.post { if (bmp != null) iv.setImageBitmap(bmp) else finish() }
        }
    }

    private fun showVideo(root: FrameLayout, id: String) {
        val r = VaultCrypto.EncryptedReader(Vault.requireKey(), "$id/bin", Vault.mediaFile(id)).also { reader = it }
        val surface = SurfaceView(this)
        root.addView(surface, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, Gravity.CENTER))
        val mp = MediaPlayer().also { player = it }
        val controller = MediaController(this)
        mp.setDataSource(object : MediaDataSource() {
            override fun readAt(position: Long, buffer: ByteArray, offset: Int, size: Int) =
                r.readAt(position, buffer, offset, size)
            override fun getSize() = r.size
            override fun close() {}
        })
        surface.holder.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(h: SurfaceHolder) { mp.setDisplay(h) }
            override fun surfaceChanged(h: SurfaceHolder, f: Int, w: Int, ht: Int) {}
            override fun surfaceDestroyed(h: SurfaceHolder) { mp.setDisplay(null) }
        })
        mp.setOnPreparedListener {
            val vw = it.videoWidth; val vh = it.videoHeight
            if (vw > 0 && vh > 0) {
                val sw = root.width.toFloat(); val sh = root.height.toFloat()
                val scale = minOf(sw / vw, sh / vh)
                surface.layoutParams = FrameLayout.LayoutParams((vw * scale).toInt(), (vh * scale).toInt(), Gravity.CENTER)
            }
            controller.setMediaPlayer(object : MediaController.MediaPlayerControl {
                override fun start() = mp.start()
                override fun pause() = mp.pause()
                override fun getDuration() = mp.duration
                override fun getCurrentPosition() = mp.currentPosition
                override fun seekTo(pos: Int) = mp.seekTo(pos)
                override fun isPlaying() = mp.isPlaying
                override fun getBufferPercentage() = 100
                override fun canPause() = true
                override fun canSeekBackward() = true
                override fun canSeekForward() = true
                override fun getAudioSessionId() = mp.audioSessionId
            })
            controller.setAnchorView(root)
            it.start(); controller.show()
        }
        mp.setOnErrorListener { _, _, _ -> finish(); true }
        root.setOnClickListener { if (controller.isShowing) controller.hide() else controller.show() }
        mp.prepareAsync()
    }

    override fun onDestroy() {
        super.onDestroy()
        player?.release(); player = null
        reader?.close(); reader = null
        io.shutdownNow()
    }
}
