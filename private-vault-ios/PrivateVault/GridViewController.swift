import UIKit
import CryptoKit
import Photos
import PhotosUI

final class ThumbCell: UICollectionViewCell {
    static let reuseId = "ThumbCell"
    let imageView = UIImageView()
    let badge = UILabel()
    var itemId: String?

    override init(frame: CGRect) {
        super.init(frame: frame)
        contentView.backgroundColor = .darkGray
        imageView.contentMode = .scaleAspectFill
        imageView.clipsToBounds = true
        imageView.frame = contentView.bounds
        imageView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        contentView.addSubview(imageView)
        badge.text = "\u{25B6}"
        badge.textColor = .white
        badge.font = UIFont.systemFont(ofSize: 22)
        badge.textAlignment = .center
        badge.frame = contentView.bounds
        badge.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        contentView.addSubview(badge)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    /// Cells waiting in the reuse pool never keep a decoded thumbnail.
    func forget() {
        imageView.image = nil
        itemId = nil
    }

    override func prepareForReuse() {
        super.prepareForReuse()
        forget()
    }
}

/// Thumbnail grid plus Import / Camera / Share / Lock / Wipe. There is deliberately no export, copy or
/// drag action for media. The one thing that can leave is a sealed .pvshare package for a confirmed
/// contact (see OutgoingFile), offered by long-pressing an item.
final class GridViewController: UIViewController, UICollectionViewDataSource, UICollectionViewDelegateFlowLayout,
                                PHPickerViewControllerDelegate {
    weak var host: RootViewController?

    private let io = DispatchQueue(label: "com.privatevault.io")
    private let thumbs = NSCache<NSString, UIImage>()
    private var items: [VaultItem] = []
    private var importJob: ImportJob?
    /// Result of an import that ended while the vault was locked; shown after the next unlock.
    private var pendingImport: (imported: Int, total: Int, assetIds: [String], stopped: Bool)?
    /// The package being sealed for a contact, if any; cancelled on lock.
    private var sealJob: CancelToken?

    private let secure = SecureContainerView(frame: .zero)
    private let emptyLabel = UILabel()
    private let busyLabel = UILabel()
    private var collectionView: UICollectionView!

    private static let spacing: CGFloat = 3

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        thumbs.countLimit = 300

        let importButton = makeButton("Import", #selector(importTapped))
        let cameraButton = makeButton("Camera", #selector(cameraTapped))
        let shareButton = makeButton("Share", #selector(shareTapped))
        let lockButton = makeButton("Lock", #selector(lockTapped))
        let wipeButton = makeButton("Wipe", #selector(wipeTapped))
        wipeButton.setTitleColor(.systemRed, for: .normal)
        let bar = UIStackView(arrangedSubviews: [importButton, cameraButton, shareButton, lockButton, wipeButton])
        bar.axis = .horizontal
        bar.distribution = .fillEqually
        bar.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(bar)

        busyLabel.font = UIFont.systemFont(ofSize: 13)
        busyLabel.textColor = .secondaryLabel
        busyLabel.textAlignment = .center
        busyLabel.numberOfLines = 0
        busyLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(busyLabel)

        secure.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(secure)

        let layout = UICollectionViewFlowLayout()
        layout.minimumInteritemSpacing = GridViewController.spacing
        layout.minimumLineSpacing = GridViewController.spacing
        let cv = UICollectionView(frame: secure.contentView.bounds, collectionViewLayout: layout)
        cv.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        cv.backgroundColor = .systemBackground
        cv.alwaysBounceVertical = true
        cv.dragInteractionEnabled = false
        cv.register(ThumbCell.self, forCellWithReuseIdentifier: ThumbCell.reuseId)
        cv.dataSource = self
        cv.delegate = self
        cv.addGestureRecognizer(UILongPressGestureRecognizer(target: self, action: #selector(longPressed(_:))))
        secure.contentView.addSubview(cv)
        collectionView = cv

        emptyLabel.text = "Vault is empty.\nTap Import or Camera to add photos and videos."
        emptyLabel.numberOfLines = 0
        emptyLabel.textAlignment = .center
        emptyLabel.textColor = .secondaryLabel
        emptyLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(emptyLabel)

        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            bar.topAnchor.constraint(equalTo: safe.topAnchor),
            bar.leadingAnchor.constraint(equalTo: safe.leadingAnchor),
            bar.trailingAnchor.constraint(equalTo: safe.trailingAnchor),
            bar.heightAnchor.constraint(equalToConstant: 44),
            busyLabel.topAnchor.constraint(equalTo: bar.bottomAnchor),
            busyLabel.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 12),
            busyLabel.trailingAnchor.constraint(equalTo: safe.trailingAnchor, constant: -12),
            secure.topAnchor.constraint(equalTo: busyLabel.bottomAnchor, constant: 4),
            secure.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            secure.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            secure.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            emptyLabel.centerYAnchor.constraint(equalTo: secure.centerYAnchor),
            emptyLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            emptyLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24)
        ])

        if !secure.isSecured {
            busyLabel.text = "Warning: screenshot protection is not available on this iOS version."
        }
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        collectionView.collectionViewLayout.invalidateLayout()
    }

    private func makeButton(_ title: String, _ action: Selector) -> UIButton {
        let b = UIButton(type: .system)
        b.setTitle(title, for: .normal)
        b.titleLabel?.font = UIFont.systemFont(ofSize: 15)
        b.addTarget(self, action: action, for: .touchUpInside)
        return b
    }

    /// Topmost controller that can present (the root, or whatever is currently presented over it).
    private func presenter() -> UIViewController {
        var top: UIViewController = self
        if let host = host { top = host }
        while let next = top.presentedViewController, !next.isBeingDismissed {
            top = next
        }
        return top
    }

    private func showMessage(_ text: String) {
        let alert = UIAlertController(title: nil, message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default, handler: nil))
        presenter().present(alert, animated: true, completion: nil)
    }

    // MARK: Data

    func reload() {
        io.async {
            let list = (try? Vault.shared.list()) ?? []
            DispatchQueue.main.async {
                guard Vault.shared.isUnlocked else { return }
                self.items = list
                self.emptyLabel.isHidden = !list.isEmpty
                self.collectionView.reloadData()
                if let pending = self.pendingImport {
                    self.pendingImport = nil
                    self.showImportResult(imported: pending.imported, total: pending.total,
                                          assetIds: pending.assetIds, stopped: pending.stopped)
                }
            }
        }
    }

    /// Called on lock: forget every decoded image and item, and stop a running import.
    func clear() {
        if let job = sealJob {
            job.cancel()
            sealJob = nil
            if isViewLoaded && importJob == nil {
                busyLabel.text = idleBusyText()
            }
        }
        if importJob != nil {
            cancelImport(discard: false)
        } else {
            // No import is running, so anything left in tmp is a stale plaintext picker copy.
            Vault.purgeTemporaryFiles()
        }
        thumbs.removeAllObjects()
        items = []
        if isViewLoaded {
            emptyLabel.isHidden = true
            for case let cell as ThumbCell in collectionView.visibleCells {
                cell.forget()
            }
            collectionView.reloadData()
        }
    }

    /// Drops the running import's copy of the data key and stops it. With `discard` (panic wipe)
    /// the job reports nothing at all, so no original is ever offered for removal.
    func cancelImport(discard: Bool) {
        importJob?.cancel(discard: discard)
        if discard {
            importJob = nil
            pendingImport = nil
            if isViewLoaded {
                busyLabel.text = idleBusyText()
            }
        }
    }

    private func idleBusyText() -> String? {
        return secure.isSecured ? nil : "Warning: screenshot protection is not available on this iOS version."
    }

    func collectionView(_ collectionView: UICollectionView, didEndDisplaying cell: UICollectionViewCell,
                        forItemAt indexPath: IndexPath) {
        (cell as? ThumbCell)?.forget()
    }

    func collectionView(_ collectionView: UICollectionView, numberOfItemsInSection section: Int) -> Int {
        return items.count
    }

    func collectionView(_ collectionView: UICollectionView,
                        cellForItemAt indexPath: IndexPath) -> UICollectionViewCell {
        let cell = collectionView.dequeueReusableCell(withReuseIdentifier: ThumbCell.reuseId, for: indexPath)
        guard let thumbCell = cell as? ThumbCell, indexPath.item < items.count else { return cell }
        let item = items[indexPath.item]
        let id = item.id
        thumbCell.itemId = id
        thumbCell.badge.isHidden = !item.isVideo
        let unplayable = item.cannotPlayOnIPhone
        thumbCell.badge.text = unplayable ? "Can't play\non iPhone" : "\u{25B6}"
        thumbCell.badge.font = UIFont.systemFont(ofSize: unplayable ? 12 : 22)
        thumbCell.badge.numberOfLines = unplayable ? 0 : 1
        if let cached = thumbs.object(forKey: id as NSString) {
            thumbCell.imageView.image = cached
        } else {
            thumbCell.imageView.image = nil
            io.async {
                let image = Vault.shared.thumbnail(id)
                DispatchQueue.main.async { [weak self, weak thumbCell] in
                    guard let self = self, let image = image, Vault.shared.isUnlocked else { return }
                    self.thumbs.setObject(image, forKey: id as NSString)
                    if let c = thumbCell, c.itemId == id {
                        c.imageView.image = image
                    }
                }
            }
        }
        return thumbCell
    }

    func collectionView(_ collectionView: UICollectionView, layout collectionViewLayout: UICollectionViewLayout,
                        sizeForItemAt indexPath: IndexPath) -> CGSize {
        let width = collectionView.bounds.width
        if width <= 0 { return CGSize(width: 100, height: 100) }
        let columns = max(3, Int(width / 120))
        let total = GridViewController.spacing * CGFloat(columns - 1)
        let side = ((width - total) / CGFloat(columns)).rounded(.down)
        return CGSize(width: side, height: side)
    }

    func collectionView(_ collectionView: UICollectionView, didSelectItemAt indexPath: IndexPath) {
        guard indexPath.item < items.count, Vault.shared.isUnlocked else { return }
        let viewer = ViewerViewController(item: items[indexPath.item])
        viewer.modalPresentationStyle = .fullScreen
        presenter().present(viewer, animated: true, completion: nil)
    }

    // MARK: One item: send to a contact, delete

    @objc private func longPressed(_ recognizer: UILongPressGestureRecognizer) {
        guard recognizer.state == .began else { return }
        let point = recognizer.location(in: collectionView)
        guard let indexPath = collectionView.indexPathForItem(at: point), indexPath.item < items.count else { return }
        let item = items[indexPath.item]
        let alert = UIAlertController(title: nil, message: "This item", preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Send to contact...", style: .default, handler: { _ in
            self.chooseContact(for: item)
        }))
        alert.addAction(UIAlertAction(title: "Delete...", style: .destructive, handler: { _ in
            self.confirmDelete(item.id)
        }))
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
        presenter().present(alert, animated: true, completion: nil)
    }

    private func chooseContact(for item: VaultItem) {
        guard sealJob == nil else {
            showMessage("A package is still being prepared.")
            return
        }
        // One long job at a time: an import and a package both hold a copy of the data key.
        guard importJob == nil else {
            showMessage("An import is still running. Send the item when it has finished.")
            return
        }
        io.async {
            let contacts = (try? ShareStore.contacts()) ?? []
            DispatchQueue.main.async {
                guard Vault.shared.isUnlocked else { return }
                if contacts.isEmpty {
                    self.showMessage("No contacts yet. Open Share, add the other vault's code and compare the safety code first.")
                    return
                }
                let alert = UIAlertController(
                    title: "Send to",
                    message: "Only that contact's vault can open the package. Once sent it cannot be taken back.",
                    preferredStyle: .alert)
                for contact in contacts.sorted(by: { $0.name.lowercased() < $1.name.lowercased() }) {
                    let title = contact.name.isEmpty ? "Unnamed vault" : contact.name
                    alert.addAction(UIAlertAction(title: title, style: .default, handler: { _ in
                        self.send(item, to: contact)
                    }))
                }
                alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
                self.presenter().present(alert, animated: true, completion: nil)
            }
        }
    }

    /// Seals the item into a .pvshare package for one contact, then hands exactly that ciphertext
    /// file to the system share sheet. `ShareSheet.present` only accepts an `OutgoingFile`.
    private func send(_ item: VaultItem, to contact: ShareContact) {
        guard sealJob == nil, importJob == nil, Vault.shared.isUnlocked else { return }
        let token = CancelToken()
        sealJob = token
        busyLabel.text = "Encrypting a package for this contact..."
        DispatchQueue.global(qos: .userInitiated).async {
            let result = Result { try OutgoingFile.sealedPackage(item: item, for: contact,
                                                                 shouldContinue: { !token.isCancelled }) }
            DispatchQueue.main.async {
                if self.sealJob === token {
                    self.sealJob = nil
                    self.busyLabel.text = self.idleBusyText()
                }
                switch result {
                case .success(let file):
                    // Locked meanwhile: tmp was (or will be) emptied; never show a sheet over the lock screen.
                    guard !token.isCancelled, Vault.shared.isUnlocked,
                          FileManager.default.fileExists(atPath: file.url.path) else {
                        file.remove()
                        return
                    }
                    ShareSheet.present(file, from: self.presenter(), host: self.host, done: {})
                case .failure(let error):
                    if !token.isCancelled {
                        self.showMessage("The package could not be made. " + error.localizedDescription)
                    }
                }
            }
        }
    }

    private func confirmDelete(_ id: String) {
        let alert = UIAlertController(title: nil, message: "Permanently delete this item from the vault?",
                                      preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Delete", style: .destructive, handler: { _ in
            self.thumbs.removeObject(forKey: id as NSString)
            self.io.async {
                Vault.shared.delete(id)
                DispatchQueue.main.async {
                    self.reload()
                }
            }
        }))
        presenter().present(alert, animated: true, completion: nil)
    }

    // MARK: Camera / sharing screens

    @objc private func cameraTapped() {
        guard Vault.shared.isUnlocked else { return }
        let camera = CameraViewController()
        camera.host = host
        camera.onVaultChanged = { [weak self] in
            self?.reload()
        }
        camera.modalPresentationStyle = .fullScreen
        presenter().present(camera, animated: true, completion: nil)
    }

    @objc private func shareTapped() {
        guard Vault.shared.isUnlocked else { return }
        let share = ShareViewController()
        share.host = host
        share.onVaultChanged = { [weak self] in
            self?.reload()
        }
        share.modalPresentationStyle = .fullScreen
        presenter().present(share, animated: true, completion: nil)
    }

    // MARK: Lock / wipe

    @objc private func lockTapped() {
        host?.lockNow()
    }

    @objc private func wipeTapped() {
        host?.confirmWipe()
    }

    // MARK: Import

    @objc private func importTapped() {
        guard importJob == nil else {
            showMessage("An import is still running.")
            return
        }
        guard sealJob == nil else {
            showMessage("A package is still being prepared.")
            return
        }
        var config = PHPickerConfiguration(photoLibrary: PHPhotoLibrary.shared())
        config.filter = PHPickerFilter.any(of: [PHPickerFilter.images, PHPickerFilter.videos])
        config.selectionLimit = 0
        config.preferredAssetRepresentationMode = .current
        let picker = PHPickerViewController(configuration: config)
        picker.delegate = self
        host?.suppressAutoLock = true
        presenter().present(picker, animated: true, completion: nil)
    }

    func picker(_ picker: PHPickerViewController, didFinishPicking results: [PHPickerResult]) {
        host?.suppressAutoLock = false
        picker.dismiss(animated: true, completion: nil)
        guard !results.isEmpty, let key = try? Vault.shared.currentKey() else { return }
        busyLabel.text = "Encrypting \(results.count) item(s). Keep the app open; leaving stops the import."
        let job = ImportJob(results: results, key: key) { [weak self] imported, total, assetIds, stopped in
            self?.importFinished(imported: imported, total: total, assetIds: assetIds, stopped: stopped)
        }
        importJob = job
        job.start()
    }

    private func importFinished(imported: Int, total: Int, assetIds: [String], stopped: Bool) {
        importJob = nil
        busyLabel.text = idleBusyText()
        // The job removed each picker copy itself. tmp is only emptied here when the vault locked
        // during the import (the lock skipped the purge then); while unlocked, tmp may hold a .pvid
        // the share sheet is reading or a .pvshare waiting to be received.
        if !Vault.shared.isUnlocked {
            Vault.purgeTemporaryFiles()
        }
        guard Vault.shared.isUnlocked else {
            // Locked meanwhile: an alert would be dismissed by the lock. Keep it for the next unlock.
            pendingImport = (imported: imported, total: total, assetIds: assetIds, stopped: stopped)
            return
        }
        reload()
        showImportResult(imported: imported, total: total, assetIds: assetIds, stopped: stopped)
    }

    private func showImportResult(imported: Int, total: Int, assetIds: [String], stopped: Bool) {
        var summary = "Secured \(imported) of \(total)."
        if stopped {
            summary += " The import stopped when the vault locked; import the rest again."
        }
        if assetIds.isEmpty {
            let note = imported > 0
                ? "\nThe originals are still in the Photos library. Delete them there, then empty Recently Deleted."
                : ""
            showMessage(summary + note)
            return
        }
        let alert = UIAlertController(
            title: summary,
            message: "Remove the \(assetIds.count) imported original(s) from the Photos library?\n\n"
                + "They move to Recently Deleted and stay there (and in iCloud Photos) for up to 30 days. "
                + "Open Photos > Recently Deleted and delete them there to erase them for good.",
            preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Keep originals", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Remove originals", style: .destructive, handler: { _ in
            self.removeOriginals(assetIds)
        }))
        presenter().present(alert, animated: true, completion: nil)
    }

    /// Only ever called with identifiers of items whose import fully succeeded.
    private func removeOriginals(_ assetIds: [String]) {
        host?.suppressAutoLock = true // system permission and confirmation dialogs make the app inactive
        PHPhotoLibrary.requestAuthorization(for: .readWrite) { status in
            DispatchQueue.main.async {
                self.deleteAssets(assetIds, status: status)
            }
        }
    }

    private func deleteAssets(_ assetIds: [String], status: PHAuthorizationStatus) {
        guard status == .authorized || status == .limited else {
            host?.suppressAutoLock = false
            showMessage("No access to the Photos library, so the originals were not removed. Delete them in Photos, then empty Recently Deleted.")
            return
        }
        let assets = PHAsset.fetchAssets(withLocalIdentifiers: assetIds, options: nil)
        let found = assets.count
        if found == 0 {
            host?.suppressAutoLock = false
            showMessage("The originals could not be found with the access granted. Delete them in Photos, then empty Recently Deleted.")
            return
        }
        PHPhotoLibrary.shared().performChanges({
            PHAssetChangeRequest.deleteAssets(assets as NSFastEnumeration)
        }, completionHandler: { success, _ in
            DispatchQueue.main.async {
                self.host?.suppressAutoLock = false
                if success {
                    let missing = assetIds.count - found
                    var text = "Removed \(found) original(s). Now open Photos > Recently Deleted and delete them there too."
                    if missing > 0 {
                        text += "\n\(missing) could not be found; delete those in Photos manually."
                    }
                    self.showMessage(text)
                } else {
                    self.showMessage("The originals were not removed. Delete them in Photos, then empty Recently Deleted.")
                }
            }
        })
    }
}
