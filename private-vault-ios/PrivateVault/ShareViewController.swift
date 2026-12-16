import UIKit
import CoreImage
import UniformTypeIdentifiers

/// Vault-to-vault sharing: this vault's code (QR / text / .pvid), contacts (add only after the
/// safety code was compared, list, delete) and receiving a .pvshare package.
/// Nothing here can export media: the only outgoing data is the identity string (public keys).
final class ShareViewController: UIViewController, UITableViewDataSource, UITableViewDelegate,
                                 UIDocumentPickerDelegate, VaultLockable {
    weak var host: RootViewController?
    /// Called on the main queue after an item was received into the vault.
    var onVaultChanged: (() -> Void)?

    private enum Pick {
        case none
        case identity
        case package
    }

    private let io = DispatchQueue(label: "com.privatevault.share")
    private let table = UITableView(frame: .zero, style: .insetGrouped)
    private let qrView = UIImageView()
    private let nameLabel = UILabel()
    private var card: PVShare.Identity?
    private var contacts: [ShareContact] = []
    private var pick = Pick.none
    private var job = CancelToken()
    private var busy = false
    private var lockedDown = false

    private static let ownRows = ["Send my code as a .pvid file", "Copy my code as text", "Rename this vault"]
    private static let addRows = ["Scan their QR code", "Paste their code", "Open their .pvid file"]

    // MARK: View

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemGroupedBackground

        let close = UIButton(type: .system)
        close.setTitle("Close", for: .normal)
        close.titleLabel?.font = UIFont.boldSystemFont(ofSize: 17)
        close.addTarget(self, action: #selector(closeTapped), for: .touchUpInside)
        close.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(close)

        let title = UILabel()
        title.text = "Share between vaults"
        title.font = UIFont.boldSystemFont(ofSize: 17)
        title.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(title)

        table.dataSource = self
        table.delegate = self
        table.register(UITableViewCell.self, forCellReuseIdentifier: "cell")
        table.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(table)

        // Header: this vault's code as a QR image on white, so it scans in dark mode too.
        let header = UIView(frame: CGRect(x: 0, y: 0, width: 320, height: 300))
        let plate = UIView()
        plate.backgroundColor = .white
        plate.translatesAutoresizingMaskIntoConstraints = false
        header.addSubview(plate)
        qrView.contentMode = .scaleAspectFit
        qrView.layer.magnificationFilter = .nearest
        qrView.translatesAutoresizingMaskIntoConstraints = false
        plate.addSubview(qrView)
        nameLabel.font = UIFont.systemFont(ofSize: 13)
        nameLabel.textColor = .secondaryLabel
        nameLabel.textAlignment = .center
        nameLabel.numberOfLines = 2
        nameLabel.text = "Loading..."
        nameLabel.translatesAutoresizingMaskIntoConstraints = false
        header.addSubview(nameLabel)
        table.tableHeaderView = header

        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            close.topAnchor.constraint(equalTo: safe.topAnchor, constant: 8),
            close.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 16),
            title.centerYAnchor.constraint(equalTo: close.centerYAnchor),
            title.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            table.topAnchor.constraint(equalTo: close.bottomAnchor, constant: 8),
            table.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            table.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            table.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            plate.topAnchor.constraint(equalTo: header.topAnchor, constant: 12),
            plate.centerXAnchor.constraint(equalTo: header.centerXAnchor),
            plate.widthAnchor.constraint(equalToConstant: 244),
            plate.heightAnchor.constraint(equalToConstant: 244),
            qrView.topAnchor.constraint(equalTo: plate.topAnchor, constant: 12),
            qrView.bottomAnchor.constraint(equalTo: plate.bottomAnchor, constant: -12),
            qrView.leadingAnchor.constraint(equalTo: plate.leadingAnchor, constant: 12),
            qrView.trailingAnchor.constraint(equalTo: plate.trailingAnchor, constant: -12),
            nameLabel.topAnchor.constraint(equalTo: plate.bottomAnchor, constant: 8),
            nameLabel.leadingAnchor.constraint(equalTo: header.leadingAnchor, constant: 16),
            nameLabel.trailingAnchor.constraint(equalTo: header.trailingAnchor, constant: -16)
        ])
        loadData()
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        if lockedDown || !Vault.shared.isUnlocked {
            lockDown()
            dismiss(animated: false, completion: nil)
        }
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        // Closed (not just covered by the scanner or a picker): a receive still running would
        // otherwise go on after a later lock, out of reach of lockNow.
        if isBeingDismissed || presentingViewController == nil {
            job.cancel()
        }
    }

    /// Called on lock: stop any running receive and forget names and codes.
    func lockDown() {
        lockedDown = true
        job.cancel()
        card = nil
        contacts = []
        guard isViewLoaded else { return }
        qrView.image = nil
        nameLabel.text = nil
        table.reloadData()
    }

    @objc private func closeTapped() {
        guard busy else {
            dismiss(animated: true, completion: nil)
            return
        }
        let alert = UIAlertController(title: "Stop receiving?",
                                      message: "Closing this screen stops the package being received. Nothing will be added.",
                                      preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Keep receiving", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Stop and close", style: .destructive, handler: { _ in
            self.job.cancel()
            // From the presenter: on self this could target the alert that is still closing.
            self.presentingViewController?.dismiss(animated: true, completion: nil)
        }))
        present(alert, animated: true, completion: nil)
    }

    /// Presents once nothing else is on top (a file picker or the scanner may still be closing).
    private func show(_ controller: UIViewController, attempt: Int = 0) {
        guard !lockedDown else { return }
        if presentedViewController != nil && attempt < 10 {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) {
                self.show(controller, attempt: attempt + 1)
            }
            return
        }
        present(controller, animated: true, completion: nil)
    }

    private func showMessage(_ text: String, title: String? = nil) {
        let alert = UIAlertController(title: title, message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default, handler: nil))
        show(alert)
    }

    private static func describe(_ error: Error) -> String {
        if let e = error as? VaultError, case .locked = e { return "The vault is locked." }
        if error is VaultCryptoError { return "The data could not be read or written." }
        return error.localizedDescription
    }

    private static func qrImage(_ text: String) -> UIImage? {
        guard let filter = CIFilter(name: "CIQRCodeGenerator") else { return nil }
        filter.setValue(Data(text.utf8), forKey: "inputMessage")
        filter.setValue("M", forKey: "inputCorrectionLevel")
        guard let output = filter.outputImage, output.extent.width > 0 else { return nil }
        // Scale by a whole number so the modules stay sharp.
        let scale = max(1, (660 / output.extent.width).rounded(.down))
        let scaled = output.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
        guard let cg = CIContext().createCGImage(scaled, from: scaled.extent) else { return nil }
        return UIImage(cgImage: cg)
    }

    // MARK: Data

    /// Loads (on first use: creates) the identity and the contact list.
    private func loadData() {
        io.async {
            let result = Result { () -> (PVShare.Identity, [ShareContact]) in
                (try ShareStore.identity().card(), try ShareStore.contacts())
            }
            DispatchQueue.main.async {
                guard !self.lockedDown, Vault.shared.isUnlocked else { return }
                switch result {
                case .success(let loaded):
                    self.card = loaded.0
                    self.contacts = loaded.1.sorted { $0.name.lowercased() < $1.name.lowercased() }
                    self.qrView.image = ShareViewController.qrImage(loaded.0.string)
                    self.nameLabel.text = "This vault: \(loaded.0.name)\nLet the other vault scan this code."
                case .failure(let error):
                    self.nameLabel.text = "Sharing is not available: " + ShareViewController.describe(error)
                }
                self.table.reloadData()
            }
        }
    }

    private func displayName(_ contact: ShareContact) -> String {
        return contact.name.isEmpty ? "Unnamed vault" : contact.name
    }

    // MARK: Table

    func numberOfSections(in tableView: UITableView) -> Int {
        return 4
    }

    func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        switch section {
        case 0: return "This vault's code"
        case 1: return "Add a contact"
        case 2: return "Contacts"
        default: return "Receive"
        }
    }

    func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        switch section {
        case 0: return "The code holds public keys only. It is safe to show or send."
        case 1: return "After reading their code you compare a safety code with the other person, in person or on a voice call. Only then is the contact saved."
        case 2: return "To send: long-press an item in the vault and choose Send to contact. Only the chosen contact's vault can open the package."
        default: return "A sent item cannot be taken back, and the recipient can still photograph their screen."
        }
    }

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        switch section {
        case 0: return ShareViewController.ownRows.count
        case 1: return ShareViewController.addRows.count
        case 2: return max(1, contacts.count)
        default: return 1
        }
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = tableView.dequeueReusableCell(withIdentifier: "cell", for: indexPath)
        var text = ""
        var enabled = true
        switch indexPath.section {
        case 0: text = ShareViewController.ownRows[indexPath.row]
        case 1: text = ShareViewController.addRows[indexPath.row]
        case 2:
            if contacts.isEmpty {
                text = "No contacts yet"
                enabled = false
            } else if indexPath.row < contacts.count {
                text = displayName(contacts[indexPath.row])
            }
        default: text = busy ? "Receiving..." : "Open a .pvshare package"
        }
        cell.textLabel?.text = text
        cell.textLabel?.textColor = enabled ? .label : .secondaryLabel
        cell.selectionStyle = enabled ? .default : .none
        return cell
    }

    func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        guard !lockedDown, Vault.shared.isUnlocked, let mine = card else { return }
        switch (indexPath.section, indexPath.row) {
        case (0, 0): sendCode(mine)
        case (0, 1):
            ShareSheet.copy(mine)
            showMessage("Your vault code was copied. Paste it into a message to the other person.")
        case (0, 2): rename(mine)
        case (1, 0): scan()
        case (1, 1): pasteCode()
        case (1, 2): openPicker(.identity)
        case (2, _):
            if indexPath.row < contacts.count {
                showContact(contacts[indexPath.row], mine: mine)
            }
        case (3, _):
            if !busy {
                openPicker(.package)
            }
        default: break
        }
    }

    // MARK: This vault's code

    private func sendCode(_ mine: PVShare.Identity) {
        guard let file = try? OutgoingFile.identityFile(mine) else {
            showMessage("The code file could not be written.")
            return
        }
        ShareSheet.present(file, from: self, host: host, done: {})
    }

    private func rename(_ mine: PVShare.Identity) {
        let alert = UIAlertController(title: "Name of this vault",
                                      message: "Shown to people who add your code. Up to 64 bytes.",
                                      preferredStyle: .alert)
        alert.addTextField { field in
            field.text = mine.name
        }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Save", style: .default, handler: { [weak alert] _ in
            let name = alert?.textFields?.first?.text ?? ""
            self.io.async {
                let result = Result { try ShareStore.rename(name) }
                DispatchQueue.main.async {
                    if case .failure(let error) = result {
                        self.showMessage(ShareViewController.describe(error))
                    }
                    self.loadData()
                }
            }
        }))
        present(alert, animated: true, completion: nil)
    }

    // MARK: Contacts

    private func scan() {
        let scanner = QRScannerViewController()
        scanner.host = host
        scanner.modalPresentationStyle = .fullScreen
        scanner.onCode = { [weak self] text in
            self?.handleCode(text)
        }
        present(scanner, animated: true, completion: nil)
    }

    private func pasteCode() {
        let alert = UIAlertController(title: "Paste their code",
                                      message: "The text starts with PVID1:",
                                      preferredStyle: .alert)
        alert.addTextField { field in
            field.placeholder = "PVID1:..."
            field.autocorrectionType = .no
            field.autocapitalizationType = .none
        }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Continue", style: .default, handler: { [weak alert] _ in
            self.handleCode(alert?.textFields?.first?.text ?? "")
        }))
        present(alert, animated: true, completion: nil)
    }

    private static func twoLines(_ code: String) -> String {
        let groups = code.split(separator: " ")
        guard groups.count == 6 else { return code }
        return groups[0..<3].joined(separator: " ") + "\n" + groups[3..<6].joined(separator: " ")
    }

    /// Decodes a scanned / pasted / opened code and asks the user to compare the safety code.
    /// The contact is only stored after the user confirms the match.
    private func handleCode(_ text: String) {
        guard !lockedDown, Vault.shared.isUnlocked, let mine = card else { return }
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let theirs = try? PVShare.Identity.decode(trimmed) else {
            showMessage("That is not a valid vault code.")
            return
        }
        guard theirs.id != mine.id else {
            showMessage("That is this vault's own code.")
            return
        }
        let code = ShareViewController.twoLines(PVShare.safetyCode(mine.id, theirs.id))
        let alert = UIAlertController(
            title: "Compare the safety code",
            message: "\(code)\n\nThe other vault shows a safety code when it adds your code. "
                + "Compare all six groups with the other person, in person or on a voice call "
                + "(not by message). If anything differs, cancel: someone may have swapped the code.\n\n"
                + "Name for this contact:",
            preferredStyle: .alert)
        alert.addTextField { field in
            field.text = ShareStore.cleanName(theirs.name)
            field.placeholder = "Name"
        }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "The codes match - add contact", style: .default,
                                      handler: { [weak alert] _ in
            let name = alert?.textFields?.first?.text ?? ""
            self.io.async {
                let result = Result { try ShareStore.addConfirmedContact(theirs, name: name) }
                DispatchQueue.main.async {
                    if case .failure(let error) = result {
                        self.showMessage(ShareViewController.describe(error))
                    }
                    self.loadData()
                }
            }
        }))
        show(alert)
    }

    private func showContact(_ contact: ShareContact, mine: PVShare.Identity) {
        let code = ShareViewController.twoLines(PVShare.safetyCode(mine.id, contact.id))
        let alert = UIAlertController(title: displayName(contact), message: "Safety code:\n\(code)",
                                      preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Close", style: .cancel, handler: nil))
        alert.addAction(UIAlertAction(title: "Delete contact", style: .destructive, handler: { _ in
            let id = contact.id
            self.io.async {
                let result = Result { try ShareStore.removeContact(id: id) }
                DispatchQueue.main.async {
                    if case .failure(let error) = result {
                        self.showMessage(ShareViewController.describe(error))
                    }
                    self.loadData()
                }
            }
        }))
        present(alert, animated: true, completion: nil)
    }

    // MARK: Opening files (.pvid, .pvshare)

    private func openPicker(_ purpose: Pick) {
        pick = purpose
        // asCopy: the system copies the chosen file (ciphertext or public keys) into this app's tmp
        // folder; it is removed right after use and by the next tmp purge.
        let picker = UIDocumentPickerViewController(forOpeningContentTypes: [UTType.item], asCopy: true)
        picker.allowsMultipleSelection = false
        picker.delegate = self
        host?.suppressAutoLock = true
        present(picker, animated: true, completion: nil)
    }

    func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
        host?.suppressAutoLock = false
        pick = .none
    }

    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        host?.suppressAutoLock = false
        let purpose = pick
        pick = .none
        guard let url = urls.first, !lockedDown, Vault.shared.isUnlocked else { return }
        switch purpose {
        case .identity:
            var text = ""
            if let handle = try? FileHandle(forReadingFrom: url) {
                // An identity string is at most a few hundred bytes.
                let data = try? handle.read(upToCount: 4096)
                try? handle.close()
                text = String(decoding: data ?? Data(), as: UTF8.self)
            }
            try? FileManager.default.removeItem(at: url)
            handleCode(text)
        case .package:
            receive(url)
        case .none:
            try? FileManager.default.removeItem(at: url)
        }
    }

    private func receive(_ url: URL) {
        busy = true
        table.reloadData()
        let token = CancelToken()
        job = token
        io.async {
            let result = Result { try ShareStore.receive(fileURL: url, shouldContinue: { !token.isCancelled }) }
            try? FileManager.default.removeItem(at: url) // the picker's copy of the package
            DispatchQueue.main.async {
                self.busy = false
                if case .success = result {
                    self.onVaultChanged?()
                }
                // Locked, or the screen was closed meanwhile: no alert from an off-screen controller.
                guard !self.lockedDown, !token.isCancelled, self.view.window != nil else { return }
                self.table.reloadData()
                switch result {
                case .success(let item):
                    let kind = item.isVideo ? "video" : "photo"
                    self.showMessage("A \(kind) from \(item.senderName) is now in your vault.\n\n"
                        + "It was signed by that contact and could only be opened by this vault.",
                                     title: "Received")
                case .failure(let error):
                    self.showMessage(ShareViewController.describe(error) + "\n\nNothing was added to the vault.",
                                     title: "Not received")
                }
            }
        }
    }
}
