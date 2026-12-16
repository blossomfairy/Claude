import UIKit
import AVFoundation

/// Scans another vault's "PVID1:" QR code with the camera. Frames are only analysed for QR codes
/// in memory; nothing is recorded or stored.
final class QRScannerViewController: UIViewController, AVCaptureMetadataOutputObjectsDelegate, VaultLockable {
    weak var host: RootViewController?
    /// Called on the main queue, after this screen was dismissed, with the scanned text.
    var onCode: ((String) -> Void)?

    private let session = AVCaptureSession()
    private let sessionQueue = DispatchQueue(label: "com.privatevault.scanner")
    private let previewView = CameraPreviewView()
    private let messageLabel = UILabel()
    private var delivered = false
    private var lockedDown = false

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black

        previewView.frame = view.bounds
        previewView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        previewView.previewLayer.videoGravity = .resizeAspectFill
        view.addSubview(previewView)

        messageLabel.text = "Point the camera at the other vault's code."
        messageLabel.textColor = .white
        messageLabel.numberOfLines = 0
        messageLabel.textAlignment = .center
        messageLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(messageLabel)

        let close = UIButton(type: .system)
        close.setTitle("Cancel", for: .normal)
        close.setTitleColor(.white, for: .normal)
        close.titleLabel?.font = UIFont.boldSystemFont(ofSize: 17)
        close.addTarget(self, action: #selector(closeTapped), for: .touchUpInside)
        close.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(close)

        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            close.topAnchor.constraint(equalTo: safe.topAnchor, constant: 8),
            close.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 16),
            messageLabel.bottomAnchor.constraint(equalTo: safe.bottomAnchor, constant: -24),
            messageLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            messageLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24)
        ])

        CameraAccess.request(host: host, audio: false) { [weak self] camera, _ in
            self?.accessDecided(camera)
        }
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        if let connection = previewView.previewLayer.connection, connection.isVideoOrientationSupported {
            connection.videoOrientation = CameraAccess.orientation(of: view)
        }
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        stopSession()
    }

    func lockDown() {
        lockedDown = true
        stopSession()
    }

    @objc private func closeTapped() {
        dismiss(animated: true, completion: nil)
    }

    private func accessDecided(_ camera: Bool) {
        guard !lockedDown else { return }
        guard camera else {
            messageLabel.text = "Camera access is off. Allow it in Settings > Private Vault > Camera, "
                + "or use \"Paste their code\" instead."
            return
        }
        previewView.previewLayer.session = session
        sessionQueue.async {
            guard let device = AVCaptureDevice.default(for: .video),
                  let input = try? AVCaptureDeviceInput(device: device) else { return }
            let output = AVCaptureMetadataOutput()
            guard self.session.canAddInput(input), self.session.canAddOutput(output) else { return }
            self.session.addInput(input)
            self.session.addOutput(output)
            output.setMetadataObjectsDelegate(self, queue: DispatchQueue.main)
            // Only valid after the output was added to a session that has a camera input.
            if output.availableMetadataObjectTypes.contains(.qr) {
                output.metadataObjectTypes = [.qr]
            }
            self.session.startRunning()
            DispatchQueue.main.async {
                if self.lockedDown {
                    self.stopSession()
                } else {
                    self.view.setNeedsLayout() // apply the preview orientation
                }
            }
        }
    }

    private func stopSession() {
        sessionQueue.async {
            if self.session.isRunning {
                self.session.stopRunning()
            }
        }
    }

    func metadataOutput(_ output: AVCaptureMetadataOutput, didOutput metadataObjects: [AVMetadataObject],
                        from connection: AVCaptureConnection) {
        guard !delivered, !lockedDown else { return }
        for object in metadataObjects {
            guard let code = object as? AVMetadataMachineReadableCodeObject, let text = code.stringValue,
                  text.hasPrefix(PVShare.identityPrefix) else { continue }
            delivered = true
            stopSession()
            let handler = onCode
            dismiss(animated: true) {
                handler?(text)
            }
            return
        }
    }
}
