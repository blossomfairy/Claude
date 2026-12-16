import UIKit
import CryptoKit

/// A presented screen that must drop everything decrypted (and stop any camera use) the moment the
/// vault locks, whether or not the dismissal that follows succeeds.
protocol VaultLockable: AnyObject {
    func lockDown()
}

/// Thread-safe "stop now" flag for a background sharing job; cancelled on lock.
final class CancelToken {
    private let lock = NSLock()
    private var cancelled = false

    func cancel() {
        lock.lock()
        cancelled = true
        lock.unlock()
    }

    var isCancelled: Bool {
        lock.lock()
        defer { lock.unlock() }
        return cancelled
    }
}

/// Owns the lock screen, the privacy cover, authentication and the auto-lock rules.
final class RootViewController: UIViewController {
    private let lockView = UIView()
    private let statusLabel = UILabel()
    private let coverView = UIView()
    private let coverLabel = UILabel()
    private let grid = GridViewController()

    private var appActive = false
    private var authInProgress = false
    /// Unlock automatically on launch and when returning from the background (not after a mere
    /// interruption, so a cancelled Face ID sheet does not immediately pop up again).
    private var autoAuthPending = true
    /// True while this app is showing a system picker (photos, files), the share sheet for an
    /// outgoing package, or a permission / deletion dialog (Photos, camera, microphone).
    var suppressAutoLock = false

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        buildLockView()
        buildCover()

        grid.host = self
        addChild(grid)
        grid.view.frame = view.bounds
        grid.view.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        view.addSubview(grid.view)
        grid.didMove(toParent: self)
        showLocked()

        let nc = NotificationCenter.default
        nc.addObserver(self, selector: #selector(willResignActive),
                       name: UIApplication.willResignActiveNotification, object: nil)
        nc.addObserver(self, selector: #selector(didBecomeActive),
                       name: UIApplication.didBecomeActiveNotification, object: nil)
        nc.addObserver(self, selector: #selector(didEnterBackground),
                       name: UIApplication.didEnterBackgroundNotification, object: nil)
        nc.addObserver(self, selector: #selector(captureChanged),
                       name: UIScreen.capturedDidChangeNotification, object: nil)
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        // The app may already be active before this controller started observing.
        if UIApplication.shared.applicationState == .active && !appActive {
            didBecomeActive()
        } else {
            updateCover()
        }
    }

    // MARK: UI

    private func buildLockView() {
        lockView.backgroundColor = .systemBackground
        lockView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(lockView)

        let title = UILabel()
        title.text = "Private Vault"
        title.font = UIFont.boldSystemFont(ofSize: 28)
        title.textAlignment = .center

        let unlock = UIButton(type: .system)
        unlock.setTitle("Unlock", for: .normal)
        unlock.titleLabel?.font = UIFont.systemFont(ofSize: 20)
        unlock.addTarget(self, action: #selector(unlockTapped), for: .touchUpInside)

        statusLabel.numberOfLines = 0
        statusLabel.textAlignment = .center
        statusLabel.font = UIFont.systemFont(ofSize: 14)
        statusLabel.textColor = .secondaryLabel

        let wipe = UIButton(type: .system)
        wipe.setTitle("Wipe vault", for: .normal)
        wipe.setTitleColor(.systemRed, for: .normal)
        wipe.addTarget(self, action: #selector(wipeTapped), for: .touchUpInside)

        let stack = UIStackView(arrangedSubviews: [title, unlock, statusLabel, wipe])
        stack.axis = .vertical
        stack.spacing = 20
        stack.alignment = .fill
        stack.translatesAutoresizingMaskIntoConstraints = false
        lockView.addSubview(stack)

        NSLayoutConstraint.activate([
            lockView.topAnchor.constraint(equalTo: view.topAnchor),
            lockView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            lockView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            lockView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            stack.centerYAnchor.constraint(equalTo: lockView.centerYAnchor),
            stack.leadingAnchor.constraint(equalTo: lockView.leadingAnchor, constant: 32),
            stack.trailingAnchor.constraint(equalTo: lockView.trailingAnchor, constant: -32)
        ])
    }

    private func buildCover() {
        coverView.backgroundColor = .black
        coverView.isOpaque = true
        coverLabel.textColor = .white
        coverLabel.numberOfLines = 0
        coverLabel.textAlignment = .center
        coverLabel.font = UIFont.boldSystemFont(ofSize: 22)
        coverLabel.translatesAutoresizingMaskIntoConstraints = false
        coverView.addSubview(coverLabel)
        NSLayoutConstraint.activate([
            coverLabel.centerYAnchor.constraint(equalTo: coverView.centerYAnchor),
            coverLabel.leadingAnchor.constraint(equalTo: coverView.leadingAnchor, constant: 24),
            coverLabel.trailingAnchor.constraint(equalTo: coverView.trailingAnchor, constant: -24)
        ])
    }

    /// Opaque cover over the whole window (above any presented screen) while the app is not active
    /// (so the app-switcher snapshot shows nothing) or while the screen is recorded / mirrored.
    private func updateCover() {
        let captured = UIScreen.main.isCaptured
        if appActive && !captured {
            coverView.removeFromSuperview()
            return
        }
        coverLabel.text = captured
            ? "Screen recording or mirroring is on.\nContent is hidden."
            : "Private Vault"
        var hostView: UIView = view
        if let window = view.window {
            hostView = window
        }
        coverView.frame = hostView.bounds
        coverView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        hostView.addSubview(coverView) // also moves it to the front if already attached
    }

    private func showLocked() {
        lockView.isHidden = false
        grid.view.isHidden = true
    }

    private func showUnlocked() {
        statusLabel.text = nil
        lockView.isHidden = true
        grid.view.isHidden = false
        grid.reload()
    }

    func showStatus(_ text: String) {
        statusLabel.text = text
    }

    // MARK: Lifecycle

    @objc private func willResignActive() {
        appActive = false
        updateCover()
        if !authInProgress && !suppressAutoLock {
            lockNow()
        }
    }

    @objc private func didEnterBackground() {
        // Really left the app: always lock, whatever was on screen.
        suppressAutoLock = false
        autoAuthPending = true
        lockNow()
    }

    @objc private func didBecomeActive() {
        appActive = true
        updateCover()
        if !Vault.shared.isUnlocked {
            // A dismissal requested during a presentation transition can be dropped: ask again.
            dismissPresented()
            showLocked()
            if autoAuthPending {
                autoAuthPending = false
                authenticate()
            }
        }
    }

    @objc private func captureChanged() {
        updateCover()
    }

    /// Drops the data key and every decoded image, closes anything presented, shows the lock screen.
    func lockNow() {
        Vault.shared.lockVault()
        // Blank every open screen first (viewer, camera, sharing), so nothing stays decrypted and
        // no camera keeps running even if the dismissal is dropped.
        var shown = presentedViewController
        while let controller = shown {
            (controller as? VaultLockable)?.lockDown()
            shown = controller.presentedViewController
        }
        dismissPresented()
        grid.clear()
        showLocked()
    }

    private func dismissPresented() {
        if presentedViewController != nil {
            dismiss(animated: false, completion: nil)
        }
    }

    // MARK: Authentication

    @objc private func unlockTapped() {
        authenticate()
    }

    private func authenticate() {
        if authInProgress || Vault.shared.isUnlocked { return }
        authInProgress = true
        statusLabel.text = nil
        let url = Vault.shared.wrappedKeyURL
        DispatchQueue.global(qos: .userInitiated).async {
            // Blocks while the system Face ID / Touch ID / passcode sheet is up.
            let result: Result<SymmetricKey, Error> = Result(catching: { try KeyVault.unlock(wrappedURL: url) })
            DispatchQueue.main.async {
                self.authFinished(result)
            }
        }
    }

    private func authFinished(_ result: Result<SymmetricKey, Error>) {
        authInProgress = false
        switch result {
        case .success(let key):
            if UIApplication.shared.applicationState == .background {
                return // left the app meanwhile: stay locked
            }
            Vault.shared.unlock(key)
            showUnlocked()
        case .failure(let error):
            statusLabel.text = error.localizedDescription
            showLocked()
        }
    }

    // MARK: Panic wipe

    @objc private func wipeTapped() {
        confirmWipe()
    }

    func confirmWipe() {
        let alert = UIAlertController(
            title: "Wipe entire vault?",
            message: "Destroys the encryption key and every file. Nothing can be recovered.",
            preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Wipe everything", style: .destructive, handler: { _ in
            self.lockNow()
            // Stop a running import for good before the key and files go; it must report nothing.
            self.grid.cancelImport(discard: true)
            DispatchQueue.global(qos: .userInitiated).async {
                Vault.shared.wipeAll()
                DispatchQueue.main.async {
                    self.showStatus("Vault wiped.")
                }
            }
        }))
        present(alert, animated: true, completion: nil)
    }
}
