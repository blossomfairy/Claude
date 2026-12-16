import Foundation
import CryptoKit
import UIKit
import ImageIO
import AVFoundation

struct VaultItem {
    let id: String
    /// Uniform Type Identifier of the stored media, e.g. "public.heic" or "com.apple.quicktime-movie".
    let uti: String
    let isVideo: Bool
    let added: Double
}

private struct ItemMeta: Codable {
    let uti: String
    let video: Bool
    let added: Double
    let name: String
}

enum VaultError: Error {
    case locked
    case cancelled
}

/// Encrypted on-device store. Everything lives in Application Support inside the app sandbox,
/// with complete file protection and excluded from backups. Thread-safe.
final class Vault {
    static let shared = Vault()

    private let lock = NSLock()
    /// Held for the whole of one item's import and for the whole wipe, so a wipe never interleaves
    /// with an import that is still writing.
    private let importLock = NSLock()
    private var key: SymmetricKey?
    private let root: URL
    private let itemsDir: URL

    static let protectedAttributes: [FileAttributeKey: Any] = [.protectionKey: FileProtectionType.complete]

    var wrappedKeyURL: URL { root.appendingPathComponent("key.bin") }

    private init() {
        let fm = FileManager.default
        let base = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        root = base.appendingPathComponent("vault", isDirectory: true)
        itemsDir = root.appendingPathComponent("items", isDirectory: true)
        prepareDirectories()
        // Clear half-written files from an interrupted import.
        if let names = try? fm.contentsOfDirectory(atPath: itemsDir.path) {
            for name in names where name.hasSuffix(".tmp") {
                try? fm.removeItem(at: itemsDir.appendingPathComponent(name))
            }
        }
        // Clear plaintext picker copies left in tmp by an import that was killed half-way.
        Vault.purgeTemporaryFiles()
    }

    /// Deletes everything in the app's tmp folder. The app itself never writes there; the only
    /// content is the plaintext copy the system photo picker makes during an import, so call this
    /// only while no import is running.
    static func purgeTemporaryFiles() {
        let fm = FileManager.default
        let tmp = fm.temporaryDirectory
        guard let entries = try? fm.contentsOfDirectory(at: tmp, includingPropertiesForKeys: nil, options: []) else {
            return
        }
        for entry in entries {
            try? fm.removeItem(at: entry)
        }
    }

    private func prepareDirectories() {
        let fm = FileManager.default
        for dir in [root, itemsDir] {
            try? fm.createDirectory(at: dir, withIntermediateDirectories: true,
                                    attributes: Vault.protectedAttributes)
            try? fm.setAttributes(Vault.protectedAttributes, ofItemAtPath: dir.path)
            var url = dir
            var values = URLResourceValues()
            values.isExcludedFromBackup = true
            try? url.setResourceValues(values)
        }
    }

    // MARK: Key

    var isUnlocked: Bool {
        lock.lock()
        defer { lock.unlock() }
        return key != nil
    }

    func unlock(_ dataKey: SymmetricKey) {
        lock.lock()
        key = dataKey
        lock.unlock()
    }

    /// Drops the data key from memory (CryptoKit zeroes the key storage when it is released).
    func lockVault() {
        lock.lock()
        key = nil
        lock.unlock()
    }

    func currentKey() throws -> SymmetricKey {
        lock.lock()
        defer { lock.unlock() }
        guard let k = key else { throw VaultError.locked }
        return k
    }

    // MARK: Files

    func mediaURL(_ id: String) -> URL { itemsDir.appendingPathComponent(id + ".bin") }
    private func thumbURL(_ id: String) -> URL { itemsDir.appendingPathComponent(id + ".thm") }
    private func metaURL(_ id: String) -> URL { itemsDir.appendingPathComponent(id + ".meta") }

    func list() throws -> [VaultItem] {
        let k = try currentKey()
        let names = (try? FileManager.default.contentsOfDirectory(atPath: itemsDir.path)) ?? []
        var out: [VaultItem] = []
        let decoder = JSONDecoder()
        for name in names where name.hasSuffix(".meta") {
            let id = String(name.dropLast(".meta".count))
            guard let data = try? VaultCrypto.decryptAll(key: k, id: id + "/meta", url: metaURL(id)),
                  let meta = try? decoder.decode(ItemMeta.self, from: data) else { continue }
            out.append(VaultItem(id: id, uti: meta.uti, isVideo: meta.video, added: meta.added))
        }
        out.sort { $0.added > $1.added }
        return out
    }

    func thumbnail(_ id: String) -> UIImage? {
        guard let k = try? currentKey(),
              let data = try? VaultCrypto.decryptAll(key: k, id: id + "/thm", url: thumbURL(id)) else { return nil }
        return UIImage(data: data)
    }

    /// Decrypts an image fully in memory and decodes it downsampled to `maxPixel` on its longest side.
    func image(_ id: String, maxPixel: CGFloat) -> UIImage? {
        guard let k = try? currentKey(),
              let data = try? VaultCrypto.decryptAll(key: k, id: id + "/bin", url: mediaURL(id)) else { return nil }
        let sourceOptions: [CFString: Any] = [kCGImageSourceShouldCache: false]
        guard let source = CGImageSourceCreateWithData(data as CFData, sourceOptions as CFDictionary) else { return nil }
        guard let cg = Vault.downsample(source, maxPixel: maxPixel) else { return nil }
        return UIImage(cgImage: cg)
    }

    func reader(_ id: String) throws -> EncryptedReader {
        return try EncryptedReader(key: try currentKey(), id: id + "/bin", url: mediaURL(id))
    }

    /// Orientation is applied (kCGImageSourceCreateThumbnailWithTransform), so the result is upright.
    private static func downsample(_ source: CGImageSource, maxPixel: CGFloat) -> CGImage? {
        let options: [CFString: Any] = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceShouldCacheImmediately: true,
            kCGImageSourceThumbnailMaxPixelSize: Int(maxPixel)
        ]
        return CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary)
    }

    private static func makeThumbnail(fileURL: URL, isVideo: Bool) -> Data? {
        var cg: CGImage?
        if isVideo {
            let generator = AVAssetImageGenerator(asset: AVURLAsset(url: fileURL))
            generator.appliesPreferredTrackTransform = true
            generator.maximumSize = CGSize(width: 320, height: 320)
            cg = try? generator.copyCGImage(at: CMTime(seconds: 1, preferredTimescale: 600), actualTime: nil)
            if cg == nil {
                cg = try? generator.copyCGImage(at: CMTime.zero, actualTime: nil)
            }
        } else if let source = CGImageSourceCreateWithURL(fileURL as CFURL, nil) {
            cg = downsample(source, maxPixel: 320)
        }
        guard let image = cg else { return nil }
        return UIImage(cgImage: image).jpegData(compressionQuality: 0.8)
    }

    /// Imports one file by streaming it straight into an encrypted file. The plaintext is only ever
    /// read from `fileURL` (the temporary copy the system picker hands over); nothing unencrypted is written.
    /// `shouldContinue` is asked before every read; once it returns false the import throws
    /// `VaultError.cancelled` and the partly written item is removed.
    func importFile(at fileURL: URL, uti: String, isVideo: Bool, name: String, key k: SymmetricKey,
                    shouldContinue: () -> Bool) throws {
        importLock.lock()
        defer { importLock.unlock() }
        guard shouldContinue() else { throw VaultError.cancelled }
        let id = UUID().uuidString
        let attrs = Vault.protectedAttributes
        do {
            let input = try FileHandle(forReadingFrom: fileURL)
            defer { try? input.close() }
            try VaultCrypto.encrypt(key: k, id: id + "/bin", to: mediaURL(id), attributes: attrs) { n in
                guard shouldContinue() else { throw VaultError.cancelled }
                return try input.read(upToCount: n) ?? Data()
            }
            guard shouldContinue() else { throw VaultError.cancelled }
            if let thumb = Vault.makeThumbnail(fileURL: fileURL, isVideo: isVideo) {
                try VaultCrypto.encrypt(key: k, id: id + "/thm", data: thumb, to: thumbURL(id), attributes: attrs)
            }
            let meta = ItemMeta(uti: uti, video: isVideo, added: Date().timeIntervalSince1970, name: name)
            // Meta is written last: an item only appears once it is fully stored.
            try VaultCrypto.encrypt(key: k, id: id + "/meta", data: try JSONEncoder().encode(meta),
                                    to: metaURL(id), attributes: attrs)
        } catch {
            delete(id)
            throw error
        }
    }

    func delete(_ id: String) {
        let fm = FileManager.default
        for url in [metaURL(id), mediaURL(id), thumbURL(id)] {
            try? fm.removeItem(at: url)
            try? fm.removeItem(at: url.appendingPathExtension("tmp"))
        }
    }

    /// Destroys the Secure Enclave key first (crypto-erase), then every file. Irreversible.
    /// Cancel any running import first; this then waits for the item it is writing to stop.
    func wipeAll() {
        importLock.lock()
        defer { importLock.unlock() }
        lockVault()
        KeyVault.deleteKey()
        try? FileManager.default.removeItem(at: root)
        Vault.purgeTemporaryFiles()
        prepareDirectories()
    }
}
