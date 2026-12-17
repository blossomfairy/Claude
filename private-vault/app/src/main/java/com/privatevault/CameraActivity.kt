package com.privatevault

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.ImageFormat
import android.graphics.SurfaceTexture
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureRequest
import android.media.ImageReader
import android.media.MediaRecorder
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.HandlerThread
import android.os.Looper
import android.os.ParcelFileDescriptor
import android.util.Size
import android.view.Gravity
import android.view.OrientationEventListener
import android.view.Surface
import android.view.TextureView
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowManager
import android.widget.Button
import android.widget.CheckBox
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import com.google.zxing.BinaryBitmap
import com.google.zxing.DecodeHintType
import com.google.zxing.PlanarYUVLuminanceSource
import com.google.zxing.common.HybridBinarizer
import com.google.zxing.qrcode.QRCodeReader
import java.util.concurrent.Executors

/**
 * In-app camera. Photos arrive as JPEG bytes in memory and are encrypted from there. Video is recorded
 * by MediaRecorder as MPEG-2 TS into a pipe; the other end is turned into fragmented MP4 in memory
 * ([TsToMp4]) and encrypted as it is read, so no plaintext file ever exists; nothing is handed to the
 * system gallery. With the extra "scan" the activity only
 * reads a vault code (QR) from preview frames and returns its text.
 *
 * Not internal-API, but untested on hardware: see README "Check on a real phone".
 */
class CameraActivity : Activity() {
    private val ui = Handler(Looper.getMainLooper())
    private val store = Executors.newSingleThreadExecutor()
    private var camThread: HandlerThread? = null
    private var device: CameraDevice? = null
    private var session: CameraCaptureSession? = null
    private var previewSurface: Surface? = null
    private var jpegReader: ImageReader? = null
    private var yuvReader: ImageReader? = null
    private var recorder: MediaRecorder? = null
    private var pipeWrite: ParcelFileDescriptor? = null
    private var recording = false
    private var opening = false
    private var resumed = false
    private var askedCamera = false
    private var scan = false
    private var videoMode = false
    private var front = false
    @Volatile private var found = false
    private var sensorOrientation = 90
    private var physical = 0
    private var preview = Size(1280, 720)
    private var videoSize = Size(1280, 720)
    private var photoPreview = Size(1280, 960)
    private var videoPreview = Size(1280, 720)
    /** Only the callbacks of the newest capture session may act. */
    private var sessionGen = 0

    private lateinit var texture: TextureView
    private lateinit var frame: FrameLayout
    private lateinit var shutter: Button
    private lateinit var modeBtn: Button
    private lateinit var flipBtn: Button
    private lateinit var sound: CheckBox
    private lateinit var status: TextView
    private var orientation: OrientationEventListener? = null

    private val idle = Runnable { onIdle() }
    private val onLock = Runnable { if (!Vault.isUnlocked) finish() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (!Vault.isUnlocked) { finish(); return }
        scan = intent.getBooleanExtra(EXTRA_SCAN, false)
        videoMode = savedInstanceState?.getBoolean("video") ?: false
        front = savedInstanceState?.getBoolean("front") ?: false
        Vault.addLockListener(onLock)

        texture = TextureView(this)
        frame = FrameLayout(this).apply {
            addView(texture, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, Gravity.CENTER))
            addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> post { fit() } }
        }
        status = TextView(this).apply {
            setTextColor(Color.WHITE); gravity = Gravity.CENTER
            text = if (scan) "Point the camera at the other vault's code (QR)." else ""
        }
        shutter = Button(this).apply { setOnClickListener { onShutter() } }
        modeBtn = Button(this).apply { setOnClickListener { if (recorder == null) { videoMode = !videoMode; labels(); restartSession() } } }
        flipBtn = Button(this).apply { text = "Flip"; setOnClickListener { if (recorder == null) { front = !front; closeCamera(); openCamera() } } }
        sound = CheckBox(this).apply { text = "Sound"; setTextColor(Color.WHITE); isChecked = true }
        val bar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER
            if (scan) addView(Button(context).apply { text = "Cancel"; setOnClickListener { finish() } })
            else { addView(modeBtn); addView(shutter); addView(flipBtn); addView(sound) }
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.BLACK)
            setOnApplyWindowInsetsListener { v, i ->
                val b = i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                v.setPadding(b.left, b.top, b.right, b.bottom)
                i
            }
            addView(frame, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
            addView(status); addView(bar)
        })
        labels()

        texture.surfaceTextureListener = object : TextureView.SurfaceTextureListener {
            override fun onSurfaceTextureAvailable(st: SurfaceTexture, w: Int, h: Int) { if (resumed) openCamera() }
            override fun onSurfaceTextureSizeChanged(st: SurfaceTexture, w: Int, h: Int) {}
            override fun onSurfaceTextureDestroyed(st: SurfaceTexture): Boolean { closeCamera(); return true }
            override fun onSurfaceTextureUpdated(st: SurfaceTexture) {}
        }
        orientation = object : OrientationEventListener(this) {
            override fun onOrientationChanged(o: Int) {
                if (o != ORIENTATION_UNKNOWN) physical = ((o + 45) / 90 * 90) % 360
            }
        }
    }

    override fun onSaveInstanceState(out: Bundle) {
        super.onSaveInstanceState(out)
        out.putBoolean("video", videoMode); out.putBoolean("front", front)
    }

    override fun onResume() {
        super.onResume()
        if (!Vault.isUnlocked) { finish(); return }
        resumed = true
        armIdle()
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            // Asked only here, when the camera is actually opened.
            if (!askedCamera) { askedCamera = true; requestPermissions(arrayOf(Manifest.permission.CAMERA), REQ_CAMERA) }
            return
        }
        orientation?.enable()
        openCamera()
    }

    override fun onPause() {
        // Leaving the screen ends a recording; what was recorded so far is finished into the vault.
        resumed = false
        ui.removeCallbacks(idle)
        orientation?.disable()
        stopRecording()
        closeCamera()
        super.onPause()
    }

    override fun onDestroy() {
        super.onDestroy()
        Vault.removeLockListener(onLock)
        ui.removeCallbacksAndMessages(null)
        store.shutdown() // photos already taken are still stored
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        val ok = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
        if (requestCode == REQ_CAMERA && !ok) { toast("Without the camera permission nothing can be captured."); finish() }
        if (requestCode == REQ_AUDIO && !ok) {
            sound.isChecked = false
            toast("No microphone permission: videos will be recorded without sound.")
        }
        // onResume normally follows and opens the camera; if the dialog did not pause this screen, open it now.
        if (requestCode == REQ_CAMERA && ok && resumed) { orientation?.enable(); openCamera() }
    }

    override fun onUserInteraction() = armIdle()

    private fun armIdle() {
        ui.removeCallbacks(idle)
        if (resumed) ui.postDelayed(idle, VaultApp.IDLE_MS)
    }

    private fun onIdle() {
        if (recording || Importer.running) return armIdle()
        Vault.lock() // the lock listener closes this screen
        finish()
    }

    private fun toast(s: String) = Toast.makeText(applicationContext, s, Toast.LENGTH_LONG).show()

    private fun labels() {
        // Busy from Record until the recorder is released, not only once it runs: a mode change or flip while
        // the record session is being configured would leave a recorder that never starts.
        val busy = recorder != null
        shutter.text = if (!videoMode) "Take photo" else if (busy) "Stop" else "Record"
        modeBtn.text = if (videoMode) "Photo mode" else "Video mode"
        modeBtn.isEnabled = !busy; flipBtn.isEnabled = !busy; sound.isEnabled = !busy
        sound.visibility = if (videoMode) View.VISIBLE else View.GONE
        if (!scan) status.text = if (recording) "● Recording. Encrypted as it is recorded; leaving this screen stops it." else ""
        if (recording) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }

    // ---------- Camera ----------

    private fun area(s: Size) = s.width.toLong() * s.height

    /** Largest size with the wanted aspect ratio inside the limit; else largest inside the limit; else the smallest. */
    private fun pick(sizes: Array<Size>?, rw: Int, rh: Int, maxW: Int, maxH: Int): Size? {
        val all = sizes?.filter { it.width >= it.height }.orEmpty()
        val fits = all.filter { it.width <= maxW && it.height <= maxH }
        return fits.filter { it.width * rh == it.height * rw }.maxByOrNull(::area) ?: fits.maxByOrNull(::area) ?: all.minByOrNull(::area)
    }

    private fun openCamera() {
        if (!resumed || device != null || opening || !texture.isAvailable || isFinishing) return
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) return
        val mgr = getSystemService(CameraManager::class.java)
        try {
            val want = if (front) CameraCharacteristics.LENS_FACING_FRONT else CameraCharacteristics.LENS_FACING_BACK
            val ids = mgr.cameraIdList
            val id = ids.firstOrNull { mgr.getCameraCharacteristics(it).get(CameraCharacteristics.LENS_FACING) == want }
                ?: ids.firstOrNull() ?: return fail("This device has no usable camera.")
            val ch = mgr.getCameraCharacteristics(id)
            front = ch.get(CameraCharacteristics.LENS_FACING) == CameraCharacteristics.LENS_FACING_FRONT
            sensorOrientation = ch.get(CameraCharacteristics.SENSOR_ORIENTATION) ?: 90
            val map = ch.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP) ?: return fail("This camera cannot be used.")
            val tex = map.getOutputSizes(SurfaceTexture::class.java)
            jpegReader?.close(); jpegReader = null
            yuvReader?.close(); yuvReader = null
            if (scan) {
                val y = pick(map.getOutputSizes(ImageFormat.YUV_420_888), 16, 9, 1280, 720) ?: return fail("This camera cannot be used.")
                preview = pick(tex, y.width, y.height, 1280, 720) ?: return fail("This camera cannot be used.")
                val t = HandlerThread("qr").also { it.start(); camThread = it }
                yuvReader = ImageReader.newInstance(y.width, y.height, ImageFormat.YUV_420_888, 2).apply {
                    setOnImageAvailableListener({ r -> decodeFrame(r) }, Handler(t.looper))
                }
            } else {
                val j = pick(map.getOutputSizes(ImageFormat.JPEG), 4, 3, 6000, 4500) ?: return fail("This camera cannot be used.")
                videoSize = pick(map.getOutputSizes(MediaRecorder::class.java), 16, 9, 1920, 1080) ?: return fail("This camera cannot be used.")
                photoPreview = pick(tex, j.width, j.height, 1920, 1440) ?: return fail("This camera cannot be used.")
                videoPreview = pick(tex, videoSize.width, videoSize.height, 1920, 1080) ?: photoPreview
                // The photo bytes exist only in this process's memory until they are encrypted.
                jpegReader = ImageReader.newInstance(j.width, j.height, ImageFormat.JPEG, 2).apply {
                    setOnImageAvailableListener({ r -> onJpeg(r) }, ui)
                }
            }
            opening = true
            mgr.openCamera(id, object : CameraDevice.StateCallback() {
                override fun onOpened(d: CameraDevice) {
                    opening = false
                    if (!resumed) { d.close(); return }
                    device = d
                    startSession(null)
                }
                override fun onDisconnected(d: CameraDevice) { opening = false; d.close(); if (device === d) { device = null; stopRecording() } }
                override fun onError(d: CameraDevice, e: Int) {
                    opening = false; d.close()
                    if (device === d || device == null) { device = null; stopRecording(); fail("The camera reported an error ($e).") }
                }
            }, ui)
        } catch (e: Exception) { // CameraAccessException, SecurityException, IllegalArgumentException
            opening = false
            fail("The camera could not be opened (${e.javaClass.simpleName}).")
        }
    }

    private fun fail(msg: String) {
        if (isFinishing || isDestroyed) return
        toast(msg)
        finish()
    }

    private fun closeCamera() {
        runCatching { session?.close() }; session = null
        runCatching { device?.close() }; device = null
        previewSurface?.release(); previewSurface = null
        jpegReader?.close(); jpegReader = null
        yuvReader?.close(); yuvReader = null
        camThread?.quitSafely(); camThread = null
    }

    private fun restartSession() { if (device != null && recorder == null) startSession(null) }

    /** Preview alone, or preview plus the recorder's input surface while recording. */
    @Suppress("DEPRECATION") // createCaptureSession(List, ...) works on every supported API level (30+)
    private fun startSession(recSurface: Surface?) {
        val dev = device ?: return
        val st = texture.surfaceTexture ?: return
        if (!scan) preview = if (videoMode) videoPreview else photoPreview
        st.setDefaultBufferSize(preview.width, preview.height)
        fit()
        runCatching { session?.close() }; session = null
        // One Surface per SurfaceTexture, reused across sessions and released when the camera closes.
        val ps = previewSurface ?: Surface(st).also { previewSurface = it }
        val extra = recSurface ?: (if (scan) yuvReader?.surface else if (!videoMode) jpegReader?.surface else null)
        val gen = ++sessionGen
        val owner = if (recSurface != null) recorder else null
        // A stale record session must release its recorder (pipe, reader thread, key copy), or Record stays dead.
        fun dropStale() { if (owner != null && recorder === owner && !recording) stopRecording() }
        try {
            dev.createCaptureSession(listOfNotNull(ps, extra), object : CameraCaptureSession.StateCallback() {
                override fun onConfigured(s: CameraCaptureSession) {
                    val rec = recorder
                    if (gen != sessionGen || device !== dev || !resumed || (recSurface != null && rec == null)) { runCatching { s.close() }; dropStale(); return }
                    session = s
                    try {
                        val req = dev.createCaptureRequest(if (recSurface != null) CameraDevice.TEMPLATE_RECORD else CameraDevice.TEMPLATE_PREVIEW)
                        req.addTarget(ps)
                        if (recSurface != null) req.addTarget(recSurface)
                        if (scan) yuvReader?.surface?.let { req.addTarget(it) }
                        s.setRepeatingRequest(req.build(), null, ui)
                        if (recSurface != null && rec != null) {
                            rec.start()
                            recording = true
                            labels()
                        }
                    } catch (e: Exception) {
                        stopRecording()
                        toast("The camera could not start (${e.javaClass.simpleName}).")
                    }
                }
                override fun onConfigureFailed(s: CameraCaptureSession) {
                    if (gen != sessionGen) { dropStale(); return }
                    stopRecording()
                    toast("The camera could not be configured.")
                }
            }, ui)
        } catch (e: Exception) {
            stopRecording()
            toast("The camera could not start (${e.javaClass.simpleName}).")
        }
    }

    /** The activity is portrait-only: the preview buffer (landscape numbers) is shown turned upright. */
    private fun fit() {
        val w = frame.width; val h = frame.height
        if (w <= 0 || h <= 0) return
        val scale = minOf(w.toFloat() / preview.height, h.toFloat() / preview.width)
        val nw = (preview.height * scale).toInt(); val nh = (preview.width * scale).toInt()
        val lp = texture.layoutParams
        if (lp.width != nw || lp.height != nh) texture.layoutParams = FrameLayout.LayoutParams(nw, nh, Gravity.CENTER)
    }

    /** Clockwise degrees the sensor image must be turned so it is upright the way the phone is held now. */
    private fun rotation(): Int = (sensorOrientation + (if (front) -physical else physical) + 360) % 360

    private fun onShutter() {
        if (!videoMode) takePhoto() else if (recorder != null) stopRecording() else startRecording()
    }

    // ---------- Photo ----------

    private fun takePhoto() {
        val dev = device ?: return
        val s = session ?: return
        val target = jpegReader?.surface ?: return
        try {
            val req = dev.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE)
            req.addTarget(target)
            req.set(CaptureRequest.JPEG_ORIENTATION, rotation())
            req.set(CaptureRequest.JPEG_QUALITY, 95.toByte())
            s.capture(req.build(), null, ui)
        } catch (e: Exception) { toast("The photo could not be taken (${e.javaClass.simpleName}).") }
    }

    private fun onJpeg(r: ImageReader) {
        val bytes = try {
            (r.acquireNextImage() ?: return).use { img ->
                val buf = img.planes[0].buffer
                ByteArray(buf.remaining()).also { buf.get(it) }
            }
        } catch (e: Exception) { return }
        val k = try { Vault.keyCopy() } catch (_: IllegalStateException) { bytes.fill(0); return }
        store.execute {
            val ok = try { Vault.addCaptured(k, "image/jpeg", bytes.inputStream()); true } catch (_: Throwable) { false }
                finally { k.fill(0); bytes.fill(0) }
            ui.post { toast(if (ok) "Photo stored in the vault." else "The photo could NOT be stored (no space?).") }
        }
    }

    // ---------- Video: MediaRecorder -> MPEG-2 TS -> pipe -> fragmented MP4 in memory -> encrypted vault file. No plaintext file. ----------

    private fun startRecording() {
        if (device == null || recorder != null) return
        val withSound = sound.isChecked
        if (withSound && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            // Asked only for a video with sound. Tap Record again afterwards.
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), REQ_AUDIO)
            return
        }
        if (Vault.captureSpace() < MIN_FREE) { toast("Not enough free storage to record a video."); return }
        val k = try { Vault.keyCopy() } catch (_: IllegalStateException) { finish(); return }
        val pipe = try { ParcelFileDescriptor.createPipe() } catch (e: Exception) { k.fill(0); toast("Recording could not start."); return }
        val rot = rotation()
        @Suppress("DEPRECATION")
        val rec = if (Build.VERSION.SDK_INT >= 31) MediaRecorder(this) else MediaRecorder()
        try {
            if (withSound) rec.setAudioSource(MediaRecorder.AudioSource.CAMCORDER)
            rec.setVideoSource(MediaRecorder.VideoSource.SURFACE)
            // The only container MediaRecorder can write to something that cannot seek, such as a pipe. It is
            // rewritten as fragmented MP4 on the way into the vault, which iPhone and PC play too.
            rec.setOutputFormat(MediaRecorder.OutputFormat.MPEG_2_TS)
            rec.setOutputFile(pipe[1].fileDescriptor)
            rec.setVideoEncoder(MediaRecorder.VideoEncoder.H264)
            rec.setVideoSize(videoSize.width, videoSize.height)
            rec.setVideoFrameRate(30)
            rec.setVideoEncodingBitRate(if (area(videoSize) > 1280L * 720) 8_000_000 else 4_000_000)
            if (withSound) {
                rec.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                rec.setAudioSamplingRate(44100)
                rec.setAudioEncodingBitRate(128_000)
            }
            rec.prepare()
        } catch (e: Exception) {
            runCatching { rec.release() }
            runCatching { pipe[0].close() }; runCatching { pipe[1].close() }
            k.fill(0)
            toast("Recording could not start (${e.javaClass.simpleName}).")
            return
        }
        recorder = rec
        pipeWrite = pipe[1]
        labels()
        val app = applicationContext
        Thread({
            // Reads what the recorder writes and encrypts it chunk by chunk. Uses its own key copy, so a
            // recording that ends because the app left the screen (which locks the vault) is still finished.
            val input = ParcelFileDescriptor.AutoCloseInputStream(pipe[0])
            val mp4 = TsToMp4(input)
            var ok = true
            var full = false
            try {
                // MP4, or the TS as it is if it cannot be converted from its start (decided before anything is stored).
                if (Vault.addCaptured(k, mp4.mime(), mp4, rot) || mp4.failed) {
                    // Storage full, a write failed or the stream could not be converted: what was recorded is
                    // saved; stop and drain the rest.
                    full = true
                    ui.post { stopRecording() }
                    runCatching { val b = ByteArray(1 shl 16); while (input.read(b) >= 0) { /* discard */ } }
                }
            } catch (t: Throwable) {
                ok = false
                ui.post { stopRecording() }
                // Keep draining: the recorder must never write into a pipe nobody reads.
                runCatching { val b = ByteArray(1 shl 16); while (input.read(b) >= 0) { /* discard */ } }
            } finally {
                k.fill(0)
                runCatching { input.close() }
            }
            ui.post {
                Toast.makeText(app, if (full) "Storage is full (or writing failed): the recording was stopped. What was recorded up to then is stored in the vault."
                    else if (ok) "Video stored in the vault." else "The recording was NOT stored (nothing recorded, or no space).", Toast.LENGTH_LONG).show()
            }
        }, "vault-recorder").start()
        startSession(rec.surface)
    }

    /** Safe to call at any time. Ends the stream; the reader thread then finishes or discards the item. */
    private fun stopRecording() {
        val rec = recorder ?: return
        recorder = null
        val was = recording
        recording = false
        if (was) runCatching { session?.stopRepeating() }
        if (was) try { rec.stop() } catch (_: RuntimeException) { /* stopped before any frame: nothing recorded */ }
        runCatching { rec.release() }
        runCatching { pipeWrite?.close() }; pipeWrite = null
        labels()
        if (resumed && device != null) startSession(null)
    }

    // ---------- Scan a vault code ----------

    private fun decodeFrame(r: ImageReader) {
        val img = try { r.acquireLatestImage() } catch (e: Exception) { null } ?: return
        val text = try {
            if (found) return
            val p = img.planes[0] // luminance
            val buf = p.buffer
            val data = ByteArray(buf.remaining()).also { buf.get(it) }
            val src = PlanarYUVLuminanceSource(data, p.rowStride, img.height, 0, 0, img.width, img.height, false)
            QRCodeReader().decode(BinaryBitmap(HybridBinarizer(src)), mapOf(DecodeHintType.TRY_HARDER to true)).text
        } catch (e: Exception) { null } finally { img.close() } // no code in this frame
        if (text != null && text.startsWith("PVID1:") && !found) {
            found = true
            ui.post {
                // Only public keys. The caller still shows the safety code and asks before trusting it.
                setResult(RESULT_OK, Intent().putExtra(EXTRA_CODE, text))
                finish()
            }
        }
    }

    companion object {
        const val EXTRA_SCAN = "scan"
        const val EXTRA_CODE = "code"
        private const val REQ_CAMERA = 1
        private const val REQ_AUDIO = 2
        /** Below this (after the vault's reserve) a recording would stop within seconds. */
        private const val MIN_FREE = 50L shl 20
    }
}
