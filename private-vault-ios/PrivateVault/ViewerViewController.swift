import UIKit
import AVFoundation
import UniformTypeIdentifiers

/// A view hosting an AVPlayerLayer, turned clockwise by `rotation` degrees (0, 90, 180, 270) and
/// sized so the turned video still fits the view.
final class PlayerView: UIView {
    let playerLayer = AVPlayerLayer()

    var rotation = 0 {
        didSet { setNeedsLayout() }
    }

    override init(frame: CGRect) {
        super.init(frame: frame)
        layer.addSublayer(playerLayer)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        let sideways = rotation == 90 || rotation == 270
        let size = bounds.size
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        playerLayer.setAffineTransform(.identity)
        playerLayer.bounds = CGRect(x: 0, y: 0, width: sideways ? size.height : size.width,
                                    height: sideways ? size.width : size.height)
        playerLayer.position = CGPoint(x: bounds.midX, y: bounds.midY)
        // UIKit layer geometry is y-down: a positive angle turns clockwise.
        playerLayer.setAffineTransform(CGAffineTransform(rotationAngle: CGFloat(rotation) * .pi / 180))
        CATransaction.commit()
    }
}

/// Shows one item. Decrypts in memory only; there is no share, export, open-in, copy or AirPlay action.
final class ViewerViewController: UIViewController, UIScrollViewDelegate, VaultLockable {
    private let item: VaultItem
    private let secure = SecureContainerView(frame: .zero)
    private let messageLabel = UILabel()

    // Image
    private let scrollView = UIScrollView()
    private let imageView = UIImageView()

    // Video
    private let playerView = PlayerView()
    private let controls = UIStackView()
    private let playButton = UIButton(type: .system)
    private let slider = UISlider()
    private let timeLabel = UILabel()
    private var player: AVPlayer?
    private var loader: EncryptedAssetLoader?
    private var timeObserver: Any?
    private var lockedDown = false

    init(item: VaultItem) {
        self.item = item
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black

        secure.frame = view.bounds
        secure.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        view.addSubview(secure)

        messageLabel.textColor = .white
        messageLabel.numberOfLines = 0
        messageLabel.textAlignment = .center
        messageLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(messageLabel)

        let close = UIButton(type: .system)
        close.setTitle("Close", for: .normal)
        close.setTitleColor(.white, for: .normal)
        close.titleLabel?.font = UIFont.boldSystemFont(ofSize: 17)
        close.addTarget(self, action: #selector(closeTapped), for: .touchUpInside)
        close.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(close)

        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            close.topAnchor.constraint(equalTo: safe.topAnchor, constant: 8),
            close.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 16),
            messageLabel.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            messageLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            messageLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24)
        ])

        NotificationCenter.default.addObserver(self, selector: #selector(captureChanged),
                                               name: UIScreen.capturedDidChangeNotification, object: nil)

        if item.cannotPlayOnIPhone {
            messageLabel.text = "This video format can't be played on iPhone.\n\n(\(item.name.isEmpty ? "This item" : item.name), "
                + "\(UTType(item.uti)?.preferredMIMEType ?? item.uti). It plays in the vault app it came from.)"
        } else if item.isVideo {
            setUpVideo()
        } else {
            setUpImage()
        }
        captureChanged()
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
        tearDown()
    }

    /// Called on lock: releases everything decrypted and blanks the content, whether or not the
    /// dismissal that follows succeeds.
    func lockDown() {
        lockedDown = true
        guard isViewLoaded else { return }
        tearDown()
        secure.isHidden = true
    }

    @objc private func closeTapped() {
        dismiss(animated: true, completion: nil)
    }

    /// Hide everything while the screen is recorded or mirrored (AirPlay, cable, QuickTime).
    @objc private func captureChanged() {
        let captured = UIScreen.main.isCaptured
        secure.isHidden = captured || lockedDown
        if captured {
            player?.pause()
            updatePlayButton()
        }
    }

    /// Releases the decoded image, the player and the decrypting reader.
    private func tearDown() {
        imageView.image = nil
        if let observer = timeObserver {
            player?.removeTimeObserver(observer)
            timeObserver = nil
        }
        player?.pause()
        player?.replaceCurrentItem(with: nil)
        playerView.playerLayer.player = nil
        player = nil
        loader?.close()
        loader = nil
    }

    // MARK: Image

    private func setUpImage() {
        let content = secure.contentView
        scrollView.frame = content.bounds
        scrollView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        scrollView.minimumZoomScale = 1
        scrollView.maximumZoomScale = 4
        scrollView.showsVerticalScrollIndicator = false
        scrollView.showsHorizontalScrollIndicator = false
        scrollView.contentInsetAdjustmentBehavior = .never
        scrollView.delegate = self
        content.addSubview(scrollView)

        imageView.contentMode = .scaleAspectFit
        imageView.frame = scrollView.bounds
        imageView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        scrollView.addSubview(imageView)

        let screen = UIScreen.main
        let maxPixel = max(screen.bounds.width, screen.bounds.height) * screen.scale
        let id = item.id
        let rotation = item.rotation
        DispatchQueue.global(qos: .userInitiated).async {
            let image = Vault.shared.image(id, maxPixel: maxPixel, rotation: rotation)
            DispatchQueue.main.async { [weak self] in
                guard let self = self, self.isViewLoaded, !self.lockedDown, Vault.shared.isUnlocked else { return }
                if let image = image {
                    self.imageView.image = image
                } else {
                    self.messageLabel.text = "This item cannot be opened."
                }
            }
        }
    }

    func viewForZooming(in scrollView: UIScrollView) -> UIView? {
        return imageView
    }

    // MARK: Video

    private func setUpVideo() {
        let content = secure.contentView
        playerView.frame = content.bounds
        playerView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        playerView.backgroundColor = .black
        playerView.playerLayer.videoGravity = .resizeAspect
        playerView.rotation = item.rotation
        content.addSubview(playerView)
        playerView.addGestureRecognizer(UITapGestureRecognizer(target: self, action: #selector(playTapped)))

        playButton.setTitleColor(.white, for: .normal)
        playButton.titleLabel?.font = UIFont.boldSystemFont(ofSize: 17)
        playButton.addTarget(self, action: #selector(playTapped), for: .touchUpInside)
        playButton.setContentHuggingPriority(.required, for: .horizontal)
        slider.minimumValue = 0
        slider.maximumValue = 1
        slider.addTarget(self, action: #selector(sliderChanged), for: .valueChanged)
        timeLabel.textColor = .white
        timeLabel.font = UIFont.monospacedDigitSystemFont(ofSize: 13, weight: .regular)
        timeLabel.text = "0:00"
        timeLabel.setContentHuggingPriority(.required, for: .horizontal)

        controls.axis = .horizontal
        controls.spacing = 12
        controls.alignment = .center
        controls.addArrangedSubview(playButton)
        controls.addArrangedSubview(slider)
        controls.addArrangedSubview(timeLabel)
        controls.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(controls)
        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            controls.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 16),
            controls.trailingAnchor.constraint(equalTo: safe.trailingAnchor, constant: -16),
            controls.bottomAnchor.constraint(equalTo: safe.bottomAnchor, constant: -8),
            controls.heightAnchor.constraint(equalToConstant: 44)
        ])

        let fileExtension = UTType(item.uti)?.preferredFilenameExtension ?? "mov"
        guard let reader = try? Vault.shared.reader(item.id) else {
            messageLabel.text = "This item cannot be opened."
            return
        }
        let assetLoader = EncryptedAssetLoader(reader: reader, contentType: item.uti)
        guard let asset = assetLoader.makeAsset(fileExtension: fileExtension) else {
            assetLoader.close()
            messageLabel.text = "This item cannot be opened."
            return
        }
        loader = assetLoader

        let playerItem = AVPlayerItem(asset: asset)
        let avPlayer = AVPlayer(playerItem: playerItem)
        // Never send video to AirPlay / external screens.
        avPlayer.allowsExternalPlayback = false
        avPlayer.usesExternalPlaybackWhileExternalScreenIsActive = false
        playerView.playerLayer.player = avPlayer
        player = avPlayer

        NotificationCenter.default.addObserver(self, selector: #selector(playedToEnd),
                                               name: .AVPlayerItemDidPlayToEndTime, object: playerItem)
        timeObserver = avPlayer.addPeriodicTimeObserver(
            forInterval: CMTime(seconds: 0.5, preferredTimescale: 600), queue: DispatchQueue.main) { [weak self] _ in
            DispatchQueue.main.async {
                self?.tick()
            }
        }
        if !UIScreen.main.isCaptured {
            avPlayer.play()
        }
        updatePlayButton()
    }

    private func durationSeconds() -> Double {
        guard let duration = player?.currentItem?.duration else { return 0 }
        let seconds = CMTimeGetSeconds(duration)
        if seconds.isFinite && seconds > 0 { return seconds }
        return 0
    }

    private func format(_ seconds: Double) -> String {
        let total = Int(max(0, seconds))
        let m = total / 60
        let s = total % 60
        return "\(m):" + (s < 10 ? "0\(s)" : "\(s)")
    }

    private func tick() {
        guard let player = player else { return }
        if player.currentItem?.status == .failed {
            messageLabel.text = "This video cannot be played."
        }
        let current = CMTimeGetSeconds(player.currentTime())
        let duration = durationSeconds()
        if current.isFinite {
            timeLabel.text = format(current)
            if duration > 0 && !slider.isTracking {
                slider.value = Float(current / duration)
            }
        }
        updatePlayButton()
    }

    private func updatePlayButton() {
        let playing = (player?.rate ?? 0) != 0
        playButton.setTitle(playing ? "Pause" : "Play", for: .normal)
    }

    @objc private func playTapped() {
        guard let player = player else { return }
        if player.rate != 0 {
            player.pause()
        } else if !UIScreen.main.isCaptured {
            player.play()
        }
        updatePlayButton()
    }

    @objc private func sliderChanged() {
        guard let player = player else { return }
        let duration = durationSeconds()
        if duration <= 0 { return }
        let target = CMTime(seconds: Double(slider.value) * duration, preferredTimescale: 600)
        player.seek(to: target)
    }

    @objc private func playedToEnd() {
        player?.seek(to: CMTime.zero)
        updatePlayButton()
    }
}
