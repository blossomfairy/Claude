import UIKit
import UniformTypeIdentifiers

/// The only two things that may ever leave the app: a sealed .pvshare package (ciphertext that only
/// one confirmed contact's vault can open) and a .pvid identity file (public keys).
///
/// The initializer is private, so an `OutgoingFile` can only come from the two factories below, and
/// `ShareSheet.present` / `ShareSheet.copy` (the only code that talks to the share sheet or the
/// pasteboard) accept nothing else. There is no way to hand them plaintext media or a vault file.
struct OutgoingFile {
    let url: URL

    private init(url: URL) {
        self.url = url
    }

    /// A fresh path in tmp/outgoing. tmp is emptied on every lock, at launch and by a wipe.
    private static func newURL(fileExtension: String) throws -> URL {
        let fm = FileManager.default
        let dir = fm.temporaryDirectory.appendingPathComponent("outgoing", isDirectory: true)
        try fm.createDirectory(at: dir, withIntermediateDirectories: true, attributes: Vault.protectedAttributes)
        // Random name: the item's real name stays inside the encrypted package.
        let name = "PrivateVault-" + String(UUID().uuidString.prefix(8)) + "." + fileExtension
        return dir.appendingPathComponent(name)
    }

    /// Stream-encrypts one vault item for one contact (PVS1). The item is decrypted chunk by chunk in
    /// memory and re-encrypted straight into the package; only ciphertext is written.
    /// Call off the main thread. `shouldContinue` is asked before every read.
    static func sealedPackage(item: VaultItem, for contact: ShareContact,
                              shouldContinue: () -> Bool) throws -> OutgoingFile {
        let identity = try ShareStore.identity()
        let reader = try Vault.shared.reader(item.id)
        defer { reader.close() }

        let fallback = item.isVideo ? "video/mp4" : "image/jpeg"
        var mime = UTType(item.uti)?.preferredMIMEType ?? fallback
        if !mime.hasPrefix(item.isVideo ? "video/" : "image/") {
            mime = fallback
        }
        // A received item's display rotation goes along (included in the package only when non-zero).
        let meta = PVShare.Meta(mime: mime, name: item.name, added: Int64(item.added * 1000), rot: item.rotation)

        let fm = FileManager.default
        let url = try newURL(fileExtension: "pvshare")
        guard fm.createFile(atPath: url.path, contents: nil, attributes: Vault.protectedAttributes) else {
            throw VaultCryptoError.io
        }
        do {
            let out = try FileHandle(forWritingTo: url)
            defer { try? out.close() }
            var position: UInt64 = 0
            try PVShare.seal(
                senderSign: identity.sign, recipientAgreePub: contact.agreePub, meta: meta,
                media: { n in
                    guard shouldContinue() else { throw PVShareError.cancelled }
                    let part = try reader.read(at: position, length: n)
                    position += UInt64(part.count)
                    return part
                },
                sink: { data in
                    try out.write(contentsOf: data)
                })
            try out.synchronize()
        } catch {
            try? fm.removeItem(at: url)
            throw error
        }
        return OutgoingFile(url: url)
    }

    /// The identity string (public keys and display name) as a .pvid text file.
    static func identityFile(_ card: PVShare.Identity) throws -> OutgoingFile {
        let url = try newURL(fileExtension: "pvid")
        try Data(card.string.utf8).write(to: url, options: [.atomic, .completeFileProtection])
        return OutgoingFile(url: url)
    }

    func remove() {
        try? FileManager.default.removeItem(at: url)
    }
}

enum ShareSheet {
    /// The single place in the app that hands a file to the system share sheet.
    static func present(_ file: OutgoingFile, from presenter: UIViewController, host: RootViewController?,
                        done: @escaping () -> Void) {
        let sheet = UIActivityViewController(activityItems: [file.url], applicationActivities: nil)
        host?.suppressAutoLock = true // the sheet's own screens can make the app inactive
        sheet.completionWithItemsHandler = { [weak host] activity, completed, _, _ in
            // When in doubt, auto-lock is switched back on.
            host?.suppressAutoLock = false
            if completed || activity == nil {
                file.remove()
                done()
            }
            // Otherwise an activity was cancelled and the sheet may still be open: the file stays
            // until the next lock empties tmp.
        }
        presenter.present(sheet, animated: true, completion: nil)
    }

    /// The single place in the app that writes to the pasteboard: an identity string only.
    static func copy(_ card: PVShare.Identity) {
        UIPasteboard.general.string = card.string
    }
}
