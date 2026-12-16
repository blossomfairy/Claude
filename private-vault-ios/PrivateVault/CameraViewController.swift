import UIKit
import AVFoundation
import CryptoKit
import UniformTypeIdentifiers

/// A view backed by an AVCaptureVideoPreviewLayer.
final class CameraPreviewView: UIView {
    override class var layerClass: AnyClass {
        return AVCaptureVideoPreviewLayer.self
    }

    var previewLayer: AVCaptureVideoPreviewLayer {
        return layer as! AVCaptureVideoPreviewLayer
    }
}

enum CameraAccess {
    /// Asks for camera (and optionally microphone) access. The system alerts make the app inactive,
    /// so auto-lock is suspended exactly while they can be on screen. `completion(camera, microphone)`
    /// runs on the main queue.
    static func request(host: RootViewController?, audio: Bool, completion: @escaping (Bool, Bool) -> Void) {
        host?.suppressAutoLock = true
        let finish: (Bool, Bool) -> Void = { [weak host] camera, microphone in
            DispatchQueue.main.async {
                host?.suppressAutoLock = false
                completion(camera, microphone)
            }
        }
        AVCaptureDevice.requestAccess(for: .video) { camera in
            if camera && audio {
                AVCaptureDevice.requestAccess(for: .audio) { microphone in
                    finish(true, microphone)
                }
            } else {
                finish(camera, false)
            }
        }
    }

    /// Asks for microphone access only (first Record tap). `completion` runs on the main queue.
    static func requestMicrophone(host: RootViewController?, completion: @escaping (Bool) -> Void) {
        switch AVCaptureDevice.authorizationStatus(for: .audio) {
        case .authorized:
            completion(true)
        case .notDetermined:
            host?.suppressAutoLock = true
            AVCaptureDevice.requestAccess(for: .audio) { [weak host] granted in
                DispatchQueue.main.async {
                    host?.suppressAutoLock = false
                    completion(granted)
                }
            }
        default:
            completion(false)
        }
    }

    static func orientation(of view: UIView) -> AVCaptureVideoOrientation {
        switch view.window?.windowScene?.interfaceOrientation ?? .portrait {
        case .landscapeLeft: return .landscapeLeft
        case .landscapeRight: return .landscapeRight
        case .portraitUpsideDown: return .portraitUpsideDown
        default: return .portrait
        }
    }
}

/// In-app camera. Photos and videos go straight into the vault, encrypted; nothing is written to
/// the Photos library and no plaintext file is created:
///  - a photo is taken as in-memory data (`fileDataRepresentation()`) and encrypted from memory;
///  - a video is encoded by `SegmentRecorder` into in-memory segments that are encrypted in order.
final class CameraViewController: UIViewController, VaultLockable, AVCapturePhotoCaptureDelegate,
                                  AVCaptureVideoDataOutputSampleBufferDelegate,
                                  AVCaptureAudioDataOutputSampleBufferDelegate {
    weak var host: RootViewController?
    /// Called on the main queue after something was added to the vault.
    var onVaultChanged: (() -> Void)?

    private let secure = SecureContainerView(frame: .zero)
    private let previewView = CameraPreviewView()
    private let messageLabel = UILabel()
    private let statusLabel = UILabel()
    private let photoButton = UIButton(type: .system)
    private let recordButton = UIButton(type: .system)
    private let flipButton = UIButton(type: .system)

    private let session = AVCaptureSession()
    /// Session configuration, start and stop.
    private let sessionQueue = DispatchQueue(label: "com.privatevault.camera.session")
    /// Video and audio sample buffers, and every call into the recorder.
    private let sampleQueue = DispatchQueue(label: "com.privatevault.camera.samples")
    private let stillOutput = AVCapturePhotoOutput()
    private let videoOutput = AVCaptureVideoDataOutput()
    private let audioOutput = AVCaptureAudioDataOutput()
    private var videoInput: AVCaptureDeviceInput? // sessionQueue only

    private let recorderLock = NSLock()
    private var recorderStorage: SegmentRecorder?

    // Main queue only.
    private var ready = false
    private var hasAudio = false
    /// The microphone is asked for, and added to the session, only on the first Record tap.
    private var audioDecided = false
    private var preparingAudio = false
    private var recording = false
    private var lockedDown = false
    private var recordStart = Date()
    private var timer: Timer?

    // MARK: View

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black

        secure.frame = view.bounds
        secure.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        view.addSubview(secure)
        previewView.frame = secure.contentView.bounds
        previewView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        previewView.backgroundColor = .black
        previewView.previewLayer.videoGravity = .resizeAspect
        secure.contentView.addSubview(previewView)

        messageLabel.textColor = .white
        messageLabel.numberOfLines = 0
        messageLabel.textAlignment = .center
        messageLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(messageLabel)

        statusLabel.textColor = .white
        statusLabel.font = UIFont.monospacedDigitSystemFont(ofSize: 14, weight: .regular)
        statusLabel.textAlignment = .right
        statusLabel.numberOfLines = 2
        statusLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(statusLabel)

        let close = UIButton(type: .system)
        configure(close, "Close", #selector(closeTapped))
        close.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(close)

        configure(flipButton, "Flip", #selector(flipTapped))
        configure(photoButton, "Photo", #selector(photoTapped))
        configure(recordButton, "Record", #selector(recordTapped))
        let bar = UIStackView(arrangedSubviews: [flipButton, photoButton, recordButton])
        bar.axis = .horizontal
        bar.distribution = .fillEqually
        bar.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(bar)

        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            close.topAnchor.constraint(equalTo: safe.topAnchor, constant: 8),
            close.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 16),
            statusLabel.centerYAnchor.constraint(equalTo: close.centerYAnchor),
            statusLabel.trailingAnchor.constraint(equalTo: safe.trailingAnchor, constant: -16),
            statusLabel.leadingAnchor.constraint(greaterThanOrEqualTo: close.trailingAnchor, constant: 12),
            messageLabel.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            messageLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            messageLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24),
            bar.leadingAnchor.constraint(equalTo: safe.leadingAnchor),
            bar.trailingAnchor.constraint(equalTo: safe.trailingAnchor),
            bar.bottomAnchor.constraint(equalTo: safe.bottomAnchor, constant: -8),
            bar.heightAnchor.constraint(equalToConstant: 52)
        ])
        setControlsEnabled(false)

        NotificationCenter.default.addObserver(self, selector: #selector(captureChanged),
                                               name: UIScreen.capturedDidChangeNotification, object: nil)
        captureChanged()

        // Camera only: the microphone is asked for when a video is first recorded.
        CameraAccess.request(host: host, audio: false) { [weak self] camera, _ in
            self?.accessDecided(camera: camera)
        }
    }

    private func configure(_ button: UIButton, _ title: String, _ action: Selector) {
        button.setTitle(title, for: .normal)
        button.setTitleColor(.white, for: .normal)
        button.setTitleColor(.gray, for: .disabled)
        button.titleLabel?.font = UIFont.boldSystemFont(ofSize: 17)
        button.addTarget(self, action: action, for: .touchUpInside)
    }

    private func setControlsEnabled(_ enabled: Bool) {
        photoButton.isEnabled = enabled
        recordButton.isEnabled = enabled && !preparingAudio
        flipButton.isEnabled = enabled && !recording && !preparingAudio
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        applyOrientation()
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        if !Vault.shared.isUnlocked {
            lockDown()
        }
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        // Locked while the present animation was running: a dismissal requested then can be dropped.
        if lockedDown || !Vault.shared.isUnlocked {
            lockDown()
            dismiss(animated: false, completion: nil)
        }
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        stopRecording()
        stopSession()
    }

    /// Called on lock: finish the recording cleanly, stop the camera, blank the preview.
    func lockDown() {
        lockedDown = true
        guard isViewLoaded else { return }
        stopRecording()
        stopSession()
        setControlsEnabled(false)
        secure.isHidden = true
    }

    @objc private func closeTapped() {
        dismiss(animated: true, completion: nil)
    }

    @objc private func captureChanged() {
        secure.isHidden = UIScreen.main.isCaptured || lockedDown
    }

    // MARK: Session

    private func accessDecided(camera: Bool) {
        guard !lockedDown, Vault.shared.isUnlocked else { return }
        guard camera else {
            messageLabel.text = "Camera access is off.\nAllow it in Settings > Private Vault > Camera."
            return
        }
        previewView.previewLayer.session = session
        sessionQueue.async {
            let ok = self.configureSession()
            if ok {
                // After commitConfiguration, when the preset has picked the device's active format.
                if let device = self.videoInput?.device {
                    self.useLargestPhotoSize(of: device)
                }
                self.session.startRunning()
            }
            DispatchQueue.main.async {
                if !ok {
                    self.messageLabel.text = "The camera could not be started."
                    return
                }
                if self.lockedDown {
                    self.stopSession()
                    return
                }
                self.ready = true
                self.setControlsEnabled(true)
                self.applyOrientation()
            }
        }
    }

    /// sessionQueue.
    private func configureSession() -> Bool {
        session.beginConfiguration()
        defer { session.commitConfiguration() }
        session.sessionPreset = .high
        let camera = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .back)
            ?? AVCaptureDevice.default(for: .video)
        guard let device = camera, let input = try? AVCaptureDeviceInput(device: device),
              session.canAddInput(input) else { return false }
        session.addInput(input)
        videoInput = input
        guard session.canAddOutput(stillOutput), session.canAddOutput(videoOutput) else { return false }
        session.addOutput(stillOutput)
        videoOutput.setSampleBufferDelegate(self, queue: sampleQueue)
        session.addOutput(videoOutput)
        return true
    }

    /// sessionQueue, after the configuration was committed. The .high preset is a video format; without this,
    /// stills come out at video size. Uses the largest still size the active format offers (on
    /// many iPhones the full sensor; on some formats it stays at video size).
    private func useLargestPhotoSize(of device: AVCaptureDevice) {
        let sizes = device.activeFormat.supportedMaxPhotoDimensions
        if let largest = sizes.max(by: { Int($0.width) * Int($0.height) < Int($1.width) * Int($1.height) }) {
            stillOutput.maxPhotoDimensions = largest
        }
    }

    /// sessionQueue. Adds the microphone and the audio output. Returns whether sound is recorded.
    private func addAudio() -> Bool {
        session.beginConfiguration()
        defer { session.commitConfiguration() }
        guard let microphone = AVCaptureDevice.default(for: .audio),
              let audioInput = try? AVCaptureDeviceInput(device: microphone),
              session.canAddInput(audioInput) else { return false }
        session.addInput(audioInput)
        guard session.canAddOutput(audioOutput) else {
            session.removeInput(audioInput)
            return false
        }
        audioOutput.setSampleBufferDelegate(self, queue: sampleQueue)
        session.addOutput(audioOutput)
        return true
    }

    private func stopSession() {
        sessionQueue.async {
            if self.session.isRunning {
                self.session.stopRunning()
            }
        }
    }

    /// Frames are delivered already rotated to the interface orientation, so the recorded size and
    /// the preview match what is on screen. Not changed while recording.
    private func applyOrientation() {
        guard ready, !recording else { return }
        let orientation = CameraAccess.orientation(of: view)
        if let connection = previewView.previewLayer.connection, connection.isVideoOrientationSupported {
            connection.videoOrientation = orientation
        }
        sessionQueue.async {
            for output in [self.videoOutput, self.stillOutput] as [AVCaptureOutput] {
                if let connection = output.connection(with: .video), connection.isVideoOrientationSupported {
                    connection.videoOrientation = orientation
                }
            }
        }
    }

    @objc private func flipTapped() {
        guard ready, !recording, !lockedDown else { return }
        sessionQueue.async {
            guard let current = self.videoInput else { return }
            let position: AVCaptureDevice.Position = (current.device.position == .back) ? .front : .back
            guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: position),
                  let input = try? AVCaptureDeviceInput(device: device) else { return }
            self.session.beginConfiguration()
            self.session.removeInput(current)
            if self.session.canAddInput(input) {
                self.session.addInput(input)
                self.videoInput = input
            } else {
                self.session.addInput(current)
            }
            self.session.commitConfiguration()
            self.useLargestPhotoSize(of: self.videoInput?.device ?? current.device)
            DispatchQueue.main.async {
                self.applyOrientation() // the connections were rebuilt
            }
        }
    }

    // MARK: Photo

    @objc private func photoTapped() {
        guard ready, !lockedDown, Vault.shared.isUnlocked else { return }
        sessionQueue.async {
            guard self.session.isRunning else { return }
            let settings = AVCapturePhotoSettings(format: [AVVideoCodecKey: AVVideoCodecType.jpeg])
            settings.maxPhotoDimensions = self.stillOutput.maxPhotoDimensions
            self.stillOutput.capturePhoto(with: settings, delegate: self)
        }
    }

    func photoOutput(_ output: AVCapturePhotoOutput, didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
        // The encoded photo only ever exists as this in-memory Data.
        guard error == nil, let data = photo.fileDataRepresentation(), let key = try? Vault.shared.currentKey() else {
            DispatchQueue.main.async {
                self.photoStored(false)
            }
            return
        }
        DispatchQueue.global(qos: .userInitiated).async {
            let stored = (try? Vault.shared.storeImage(data, uti: UTType.jpeg.identifier, key: key)) != nil
            DispatchQueue.main.async {
                self.photoStored(stored)
            }
        }
    }

    private func photoStored(_ stored: Bool) {
        if !recording {
            statusLabel.text = stored ? "Photo saved to the vault." : "The photo was not saved."
        }
        if stored {
            onVaultChanged?()
        }
    }

    // MARK: Video

    private func currentRecorder() -> SegmentRecorder? {
        recorderLock.lock()
        defer { recorderLock.unlock() }
        return recorderStorage
    }

    /// Returns the previous recorder.
    private func swapRecorder(_ new: SegmentRecorder?) -> SegmentRecorder? {
        recorderLock.lock()
        defer { recorderLock.unlock() }
        let old = recorderStorage
        recorderStorage = new
        return old
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        // sampleQueue. Frames are only looked at while a recording is running.
        guard let recorder = currentRecorder() else { return }
        recorder.append(sampleBuffer, isVideo: output === videoOutput)
    }

    @objc private func recordTapped() {
        if recording {
            stopRecording()
            return
        }
        guard ready, !lockedDown, !preparingAudio, Vault.shared.isUnlocked else { return }
        if audioDecided {
            startRecording()
            return
        }
        // First recording: ask for the microphone now, then add it to the running session.
        preparingAudio = true
        setControlsEnabled(true)
        CameraAccess.requestMicrophone(host: host) { [weak self] granted in
            guard let self = self else { return }
            guard granted else {
                self.audioReady(false)
                return
            }
            self.sessionQueue.async {
                let added = self.addAudio()
                DispatchQueue.main.async {
                    self.audioReady(added)
                }
            }
        }
    }

    private func audioReady(_ added: Bool) {
        preparingAudio = false
        audioDecided = true
        hasAudio = added
        guard !lockedDown, Vault.shared.isUnlocked else { return }
        setControlsEnabled(ready)
        startRecording() // without sound if !added; the REC label then says so
    }

    private func startRecording() {
        guard ready, !recording, !lockedDown, let key = try? Vault.shared.currentKey() else { return }
        guard let recorder = try? SegmentRecorder(key: key, wantsAudio: hasAudio) else {
            statusLabel.text = "Recording could not start."
            return
        }
        recorder.onFailure = { [weak self, weak recorder] in
            DispatchQueue.main.async {
                self?.recordingFailed(recorder)
            }
        }
        _ = swapRecorder(recorder)
        recording = true
        // A recording with nobody touching the screen must not be cut short by Auto-Lock.
        UIApplication.shared.isIdleTimerDisabled = true
        recordStart = Date()
        recordButton.setTitle("Stop", for: .normal)
        flipButton.isEnabled = false
        tick()
        timer = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in
            self?.tick()
        }
    }

    private func tick() {
        guard recording else { return }
        let total = Int(Date().timeIntervalSince(recordStart))
        let seconds = total % 60
        statusLabel.text = "REC \(total / 60):" + (seconds < 10 ? "0\(seconds)" : "\(seconds)")
            + (hasAudio ? "" : "\nno sound")
    }

    /// Ends the recording and stores it. Also called on lock and when the screen goes away; the
    /// recorder then finishes with its own copy of the data key inside a background task. If iOS
    /// ends that task first, the unfinished video is deleted and the key copy dropped.
    private func stopRecording() {
        guard let recorder = endRecordingUI() else { return }
        statusLabel.text = "Saving video..."

        let app = UIApplication.shared
        var task = UIBackgroundTaskIdentifier.invalid
        task = app.beginBackgroundTask(withName: "PrivateVault.finishRecording") {
            recorder.expire()
            if task != .invalid {
                app.endBackgroundTask(task)
                task = .invalid
            }
        }
        if task == .invalid && (app.applicationState != .active || !Vault.shared.isUnlocked) {
            // iOS gave no background time: the app may be suspended before finishing, still holding
            // the key copy. Drop the key copy and the unfinished video now instead.
            recorder.expire()
            sampleQueue.async {
                recorder.cancel()
            }
            recordingEnded(false)
            return
        }
        sampleQueue.async {
            recorder.finish { stored in
                DispatchQueue.main.async {
                    if task != .invalid {
                        app.endBackgroundTask(task)
                        task = .invalid
                    }
                    self.recordingEnded(stored)
                }
            }
        }
    }

    /// Resets the recording controls and takes the recorder out of the capture path.
    /// Returns nil when no recording was running.
    private func endRecordingUI() -> SegmentRecorder? {
        guard recording else { return nil }
        recording = false
        UIApplication.shared.isIdleTimerDisabled = false
        timer?.invalidate()
        timer = nil
        recordButton.setTitle("Record", for: .normal)
        flipButton.isEnabled = ready && !lockedDown
        return swapRecorder(nil)
    }

    /// The recorder reported a failure while recording: it has already deleted the partial video.
    private func recordingFailed(_ recorder: SegmentRecorder?) {
        guard let failed = recorder, recording, currentRecorder() === failed,
              let removed = endRecordingUI() else { return }
        sampleQueue.async {
            removed.cancel() // stops the writer if it is still running; reports nothing again
        }
        statusLabel.text = "Recording stopped:\nthe video could not be saved."
    }

    private func recordingEnded(_ stored: Bool) {
        if !recording {
            statusLabel.text = stored ? "Video saved to the vault." : "The video was not saved."
        }
        if stored {
            onVaultChanged?()
        }
    }
}
