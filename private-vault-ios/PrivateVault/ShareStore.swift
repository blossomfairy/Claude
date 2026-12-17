import Foundation
import CryptoKit
import UniformTypeIdentifiers

/// This vault's sharing identity: two P-256 key pairs. The private keys exist only inside the
/// vault's encrypted storage (and in memory while a sharing operation runs).
struct ShareIdentity {
    let agree: P256.KeyAgreement.PrivateKey
    let sign: P256.Signing.PrivateKey
    let name: String

    /// The public half, as shown in the QR code. Throws only if the name is too long.
    func card() throws -> PVShare.Identity {
        return try PVShare.Identity(agreePub: agree.publicKey.x963Representation,
                                    signPub: sign.publicKey.x963Representation, name: name)
    }
}

/// A vault whose safety code the user confirmed.
struct ShareContact: Codable, Equatable {
    /// agreePub(65) || signPub(65)
    let id: Data
    var name: String
    let added: Double

    var agreePub: Data { return Data(id.prefix(PVShare.publicKeySize)) }
    var signPub: Data { return Data(id.suffix(PVShare.publicKeySize)) }
}

struct ReceivedItem {
    let senderName: String
    let isVideo: Bool
}

enum ShareStoreError: Error, LocalizedError {
    case ownCode
    case noIdentity

    var errorDescription: String? {
        switch self {
        case .ownCode: return "That is this vault's own code."
        case .noIdentity: return "This vault has no sharing identity yet, so nothing can have been sent to it."
        }
    }
}

/// Identity and contacts, both stored as records encrypted under the vault data key (so they are
/// only readable while unlocked and are destroyed by a wipe), plus receiving a package.
/// Call off the main thread.
enum ShareStore {
    private static let identityRecord = "share-identity"
    private static let contactsRecord = "share-contacts"
    private static let lock = NSLock()

    private struct StoredIdentity: Codable {
        let agree: Data
        let sign: Data
        let name: String
    }

    static func cleanName(_ text: String) -> String {
        var name = text.trimmingCharacters(in: .whitespacesAndNewlines)
        while name.utf8.count > PVShare.maxNameLength {
            name.removeLast()
        }
        return name
    }

    // MARK: Identity

    private static func loadIdentity() throws -> ShareIdentity? {
        guard let data = try Vault.shared.readBlob(identityRecord) else { return nil }
        let stored = try JSONDecoder().decode(StoredIdentity.self, from: data)
        return ShareIdentity(agree: try P256.KeyAgreement.PrivateKey(rawRepresentation: stored.agree),
                             sign: try P256.Signing.PrivateKey(rawRepresentation: stored.sign),
                             name: stored.name)
    }

    private static func save(_ identity: ShareIdentity) throws {
        let stored = StoredIdentity(agree: identity.agree.rawRepresentation, sign: identity.sign.rawRepresentation,
                                    name: identity.name)
        try Vault.shared.writeBlob(identityRecord, data: try JSONEncoder().encode(stored))
    }

    /// The identity, or nil if sharing was never used.
    static func existingIdentity() throws -> ShareIdentity? {
        lock.lock()
        defer { lock.unlock() }
        return try loadIdentity()
    }

    /// The identity; both key pairs are created on first use.
    static func identity() throws -> ShareIdentity {
        lock.lock()
        defer { lock.unlock() }
        if let existing = try loadIdentity() { return existing }
        let created = ShareIdentity(agree: P256.KeyAgreement.PrivateKey(), sign: P256.Signing.PrivateKey(),
                                    name: "iPhone")
        try save(created)
        return created
    }

    static func rename(_ newName: String) throws {
        let name = cleanName(newName)
        lock.lock()
        defer { lock.unlock() }
        guard let current = try loadIdentity() else { return }
        try save(ShareIdentity(agree: current.agree, sign: current.sign, name: name))
    }

    // MARK: Contacts

    private static func loadContacts() throws -> [ShareContact] {
        guard let data = try Vault.shared.readBlob(contactsRecord) else { return [] }
        return try JSONDecoder().decode([ShareContact].self, from: data)
    }

    static func contacts() throws -> [ShareContact] {
        lock.lock()
        defer { lock.unlock() }
        return try loadContacts()
    }

    /// Call only after the user confirmed that the safety codes match on both screens.
    static func addConfirmedContact(_ card: PVShare.Identity, name: String) throws {
        let mine = try identity()
        guard try mine.card().id != card.id else { throw ShareStoreError.ownCode }
        lock.lock()
        defer { lock.unlock() }
        var list = try loadContacts()
        list.removeAll { $0.id == card.id }
        list.append(ShareContact(id: card.id, name: cleanName(name), added: Date().timeIntervalSince1970))
        try Vault.shared.writeBlob(contactsRecord, data: try JSONEncoder().encode(list))
    }

    static func removeContact(id: Data) throws {
        lock.lock()
        defer { lock.unlock() }
        var list = try loadContacts()
        list.removeAll { $0.id == id }
        try Vault.shared.writeBlob(contactsRecord, data: try JSONEncoder().encode(list))
    }

    // MARK: Receiving

    /// Opens a .pvshare file, runs every check of SHARE_FORMAT.md section 4 in order, and decrypts
    /// chunk by chunk straight into the vault's own encrypted storage. Plaintext is never written
    /// to disk and at most about two chunks are in memory. Any failure deletes the partial item.
    static func receive(fileURL: URL, shouldContinue: @escaping () -> Bool) throws -> ReceivedItem {
        let vault = Vault.shared
        let k = try vault.currentKey()
        guard let mine = try existingIdentity() else { throw ShareStoreError.noIdentity }
        let known = try contacts()

        let handle = try FileHandle(forReadingFrom: fileURL)
        defer { try? handle.close() }
        let length = try handle.seekToEnd()
        try handle.seek(toOffset: 0)

        let reader = try PVShare.PackageReader(
            length: length,
            source: { n in try handle.read(upToCount: n) ?? Data() },
            recipientAgree: mine.agree,
            isTrustedSender: { pub in known.contains { $0.signPub == pub } })
        let meta = try reader.readMeta()

        let isVideo = meta.isVideo
        let fallback = isVideo ? UTType.mpeg4Movie : UTType.jpeg
        let type = UTType(mimeType: meta.mime) ?? fallback
        // A video type AVFoundation cannot play keeps its own type (possibly a dynamic one), so the
        // grid and viewer can say so and a re-share still carries the right mime.
        let bareMime = meta.mime.split(separator: ";").first.map { $0.trimmingCharacters(in: .whitespaces).lowercased() } ?? ""
        let keep = type.conforms(to: isVideo ? UTType.movie : UTType.image)
            || (isVideo && VaultItem.unplayableVideoMimes.contains(bareMime))
        let uti = keep ? type.identifier : fallback.identifier
        let added = meta.added > 0 ? Double(meta.added) / 1000 : Date().timeIntervalSince1970

        let writer = try vault.beginItem(key: k)
        do {
            var more = true
            while more {
                more = try autoreleasepool { () -> Bool in
                    guard shouldContinue() else { throw PVShareError.cancelled }
                    let part = try reader.read(PVShare.chunkSize)
                    // Empty: every record, including the one flagged last, has authenticated.
                    if part.isEmpty { return false }
                    try writer.write(part)
                    return true
                }
            }
        } catch {
            vault.abort(writer)
            throw error
        }
        guard shouldContinue() else {
            vault.abort(writer)
            throw PVShareError.cancelled
        }
        // The name is display-only: it is stored inside the encrypted meta record, never used as a path.
        try vault.commit(writer, uti: uti, isVideo: isVideo, name: meta.name, added: added,
                         thumbnail: nil, deriveThumbnail: true, rotation: meta.rot)
        let sender = known.first { $0.signPub == reader.senderSignPub }
        return ReceivedItem(senderName: sender?.name ?? "a confirmed contact", isVideo: isVideo)
    }
}
