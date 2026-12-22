import Foundation
import CryptoKit
import UIKit
import ImageIO
import AVFoundation
import UniformTypeIdentifiers

struct VaultItem {
    let id: String
    /// Uniform Type Identifier of the stored media, e.g. "public.heic" or "com.apple.quicktime-movie".
    let uti: String
    let isVideo: Bool
    let added: Double
    /// Original file name; display-only.
    let name: String
    /// Clockwise degrees (0, 90, 180, 270) to turn the decoded media for upright display.
    /// Non-zero only for items received with a share-package "rot".
    let rotation: Int

    /// Video formats other vaults may send that AVFoundation cannot play: MPEG-TS (older Android
    /// recordings) and WebM / Matroska (older PC recordings).
    static let unplayableVideoMimes: Set<String> = ["video/mp2t", "video/webm", "video/x-matroska"]

    /// True for a video this iPhone cannot play. The name's extension also catches WebM items received
    /// before their type was kept (they were stored as MPEG-4).
    var cannotPlayOnIPhone: Bool {
        guard isVideo else { return false }
        let mime = UTType(uti)?.preferredMIMEType?.lowercased().split(separator: ";").first.map(String.init) ?? ""
        let ext = (name as NSString).pathExtension.lowercased()
        return VaultItem.unplayableVideoMimes.contains(mime) || ["ts", "webm", "mkv"].contains(ext)
    }
}

private struct ItemMeta: Codable {
    let uti: String
    let video: Bool
    let added: Double
    let name: String
    /// Absent in records written before display rotation existed, and when 0.
    var rot: Int? = nil
}

enum VaultError: Error {
    case locked
    case cancelled
}

/// One item being written piece by piece (camera recording, received package).
/// Made by `Vault.beginItem`, ended by `Vault.commit` or `Vault.abort`. Use it from one queue.
final class VaultItemWriter {
    let id: String
    fileprivate let key: SymmetricKey
    fileprivate let epoch: Int
    fileprivate let media: EncryptedWriter

    fileprivate init(id: String, key: SymmetricKey, epoch: Int, media: EncryptedWriter) {
        self.id = id
        self.key = key
        self.epoch = epoch
        self.media = media
    }

    func write(_ data: Data) throws {
        try media.write(data)
    }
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
    /// Bumped by every wipe, so an item that was being written across a wipe is never completed.
    private var epoch = 0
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
            // Meta is always written last, so media or a thumbnail without meta is an item whose
            // writing was cut off (app killed between finishing the media and writing meta).
            let metas = Set(names.filter { $0.hasSuffix(".meta") }.map { String($0.dropLast(".meta".count)) })
            for name in names where name.hasSuffix(".bin") || name.hasSuffix(".thm") {
                if !metas.contains(String(name.dropLast(4))) {
                    try? fm.removeItem(at: itemsDir.appendingPathComponent(name))
                }
            }
        }
        // Clear plaintext picker copies left in tmp by an import that was killed half-way.
        Vault.purgeTemporaryFiles()
    }

    /// Deletes everything in the app's tmp folder. Its only contents are the plaintext copy the
    /// system photo picker makes during an import, the copy the system file picker makes of a
    /// .pvshare / .pvid file being opened, and outgoing .pvshare / .pvid files (ciphertext and public
    /// keys only; see OutgoingFile). Call this only while no import is running.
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
            let rotation = [90, 180, 270].contains(meta.rot ?? 0) ? (meta.rot ?? 0) : 0
            out.append(VaultItem(id: id, uti: meta.uti, isVideo: meta.video, added: meta.added, name: meta.name,
                                 rotation: rotation))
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
    /// `rotation` (clockwise degrees) is applied as the image's orientation.
    func image(_ id: String, maxPixel: CGFloat, rotation: Int = 0) -> UIImage? {
        guard let k = try? currentKey(),
              let data = try? VaultCrypto.decryptAll(key: k, id: id + "/bin", url: mediaURL(id)) else { return nil }
        let sourceOptions: [CFString: Any] = [kCGImageSourceShouldCache: false]
        guard let source = CGImageSourceCreateWithData(data as CFData, sourceOptions as CFDictionary) else { return nil }
        guard let cg = Vault.downsample(source, maxPixel: maxPixel) else { return nil }
        let orientation: UIImage.Orientation
        switch rotation {
        case 90: orientation = .right
        case 180: orientation = .down
        case 270: orientation = .left
        default: orientation = .up
        }
        return UIImage(cgImage: cg, scale: 1, orientation: orientation)
    }

    /// `image` turned clockwise by `degrees` (90, 180 or 270); anything else returns it unchanged.
    /// Pixels are redrawn in memory, so the result carries no orientation flag.
    private static func rotated(_ image: CGImage, degrees: Int) -> CGImage? {
        guard [90, 180, 270].contains(degrees) else { return image }
        let w = image.width
        let h = image.height
        let sideways = degrees != 180
        let outW = sideways ? h : w
        let outH = sideways ? w : h
        let info = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
        guard let ctx = CGContext(data: nil, width: outW, height: outH, bitsPerComponent: 8, bytesPerRow: 0,
                                  space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: info) else { return nil }
        // Core Graphics is y-up: a negative angle turns clockwise.
        ctx.translateBy(x: CGFloat(outW) / 2, y: CGFloat(outH) / 2)
        ctx.rotate(by: -CGFloat(degrees) * .pi / 180)
        ctx.draw(image, in: CGRect(x: -CGFloat(w) / 2, y: -CGFloat(h) / 2, width: CGFloat(w), height: CGFloat(h)))
        return ctx.makeImage()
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

    private static func videoFrame(_ asset: AVAsset) -> CGImage? {
        let generator = AVAssetImageGenerator(asset: asset)
        generator.appliesPreferredTrackTransform = true
        generator.maximumSize = CGSize(width: 320, height: 320)
        if let cg = try? generator.copyCGImage(at: CMTime(seconds: 1, preferredTimescale: 600), actualTime: nil) {
            return cg
        }
        return try? generator.copyCGImage(at: CMTime.zero, actualTime: nil)
    }

    private static func jpeg(_ cg: CGImage?) -> Data? {
        guard let image = cg else { return nil }
        return UIImage(cgImage: image).jpegData(compressionQuality: 0.8)
    }

    private static func makeThumbnail(fileURL: URL, isVideo: Bool) -> Data? {
        if isVideo {
            return jpeg(videoFrame(AVURLAsset(url: fileURL)))
        }
        guard let source = CGImageSourceCreateWithURL(fileURL as CFURL, nil) else { return nil }
        return jpeg(downsample(source, maxPixel: 320))
    }

    /// Thumbnail of an encoded image held in memory (in-app camera photo).
    static func makeThumbnail(imageData: Data) -> Data? {
        guard let source = CGImageSourceCreateWithData(imageData as CFData, nil) else { return nil }
        return jpeg(downsample(source, maxPixel: 320))
    }

    /// Thumbnail of an item whose media is already stored encrypted (received package). Decrypts in
    /// memory only: an image is decoded from memory, a video frame is read through the same
    /// resource loader the player uses. Call off the main thread.
    private func storedThumbnail(id: String, key k: SymmetricKey, isVideo: Bool, uti: String) -> Data? {
        guard let reader = try? EncryptedReader(key: k, id: id + "/bin", url: mediaURL(id)) else { return nil }
        if isVideo {
            let loader = EncryptedAssetLoader(reader: reader, contentType: uti)
            defer { loader.close() }
            let ext = UTType(uti)?.preferredFilenameExtension ?? "mp4"
            guard let asset = loader.makeAsset(fileExtension: ext) else { return nil }
            return Vault.jpeg(Vault.videoFrame(asset))
        }
        defer { reader.close() }
        // An image is decoded whole; refuse absurd sizes rather than exhaust memory.
        guard reader.size <= 256 * 1024 * 1024 else { return nil }
        var data = Data()
        var i: UInt64 = 0
        while i < reader.chunkCount {
            guard let part = try? reader.chunk(i) else { return nil }
            data.append(part)
            i += 1
        }
        return Vault.makeThumbnail(imageData: data)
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

    // MARK: Items written piece by piece (in-app camera, received packages)

    /// Starts a new item. Nothing is listed until `commit` succeeds.
    func beginItem(key k: SymmetricKey) throws -> VaultItemWriter {
        lock.lock()
        let current = epoch
        lock.unlock()
        let id = UUID().uuidString
        let media = try EncryptedWriter(key: k, id: id + "/bin", url: mediaURL(id),
                                        attributes: Vault.protectedAttributes)
        return VaultItemWriter(id: id, key: k, epoch: current, media: media)
    }

    /// Runs `body` unless the vault was wiped since the item was started; a wipe waits for it.
    private func unlessWiped(_ writer: VaultItemWriter, _ body: () throws -> Void) throws {
        importLock.lock()
        defer { importLock.unlock() }
        lock.lock()
        let current = epoch
        lock.unlock()
        guard current == writer.epoch else { throw VaultError.cancelled }
        try body()
    }

    /// Finishes the media file, then writes the thumbnail and (last) the meta file. With
    /// `deriveThumbnail` and no `thumbnail`, one is made from the stored media. On any failure the
    /// whole item is deleted.
    /// `rotation` (clockwise degrees, 0/90/180/270) is stored with the item and baked into the thumbnail.
    func commit(_ writer: VaultItemWriter, uti: String, isVideo: Bool, name: String, added: Double,
                thumbnail: Data?, deriveThumbnail: Bool = false, rotation: Int = 0) throws {
        let rotation = [90, 180, 270].contains(rotation) ? rotation : 0
        let id = writer.id
        let k = writer.key
        let attrs = Vault.protectedAttributes
        do {
            try unlessWiped(writer) { try writer.media.finish() }
            var thumb = thumbnail
            if thumb == nil && deriveThumbnail {
                thumb = storedThumbnail(id: id, key: k, isVideo: isVideo, uti: uti)
            }
            if rotation != 0, let t = thumb, let source = CGImageSourceCreateWithData(t as CFData, nil),
               let cg = CGImageSourceCreateImageAtIndex(source, 0, nil) {
                thumb = Vault.jpeg(Vault.rotated(cg, degrees: rotation)) ?? t
            }
            try unlessWiped(writer) {
                if let thumb = thumb {
                    try VaultCrypto.encrypt(key: k, id: id + "/thm", data: thumb, to: thumbURL(id), attributes: attrs)
                }
                let meta = ItemMeta(uti: uti, video: isVideo, added: added, name: name,
                                    rot: rotation == 0 ? nil : rotation)
                try VaultCrypto.encrypt(key: k, id: id + "/meta", data: try JSONEncoder().encode(meta),
                                        to: metaURL(id), attributes: attrs)
            }
        } catch {
            abort(writer)
            throw error
        }
    }

    func abort(_ writer: VaultItemWriter) {
        writer.media.abort()
        delete(writer.id)
    }

    /// Stores one encoded image that only exists in memory (in-app camera photo).
    func storeImage(_ data: Data, uti: String, key k: SymmetricKey) throws {
        let writer = try beginItem(key: k)
        do {
            try writer.write(data)
        } catch {
            abort(writer)
            throw error
        }
        try commit(writer, uti: uti, isVideo: false, name: "", added: Date().timeIntervalSince1970,
                   thumbnail: Vault.makeThumbnail(imageData: data))
    }

    // MARK: Small encrypted records (sharing identity, contacts)

    private func blobURL(_ name: String) -> URL { root.appendingPathComponent(name + ".bin") }

    /// Returns nil when the record does not exist yet. Throws when locked or unreadable.
    func readBlob(_ name: String) throws -> Data? {
        let k = try currentKey()
        let url = blobURL(name)
        guard FileManager.default.fileExists(atPath: url.path) else { return nil }
        return try VaultCrypto.decryptAll(key: k, id: "blob/" + name, url: url)
    }

    /// Encrypted under the vault data key like every other vault file; removed by wipe.
    func writeBlob(_ name: String, data: Data) throws {
        importLock.lock()
        defer { importLock.unlock() }
        // Fetched under the lock a wipe holds: a wipe drops the key, so nothing is written after it.
        let k = try currentKey()
        try VaultCrypto.encrypt(key: k, id: "blob/" + name, data: data, to: blobURL(name),
                                attributes: Vault.protectedAttributes)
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
        lock.lock()
        key = nil
        epoch += 1
        lock.unlock()
        KeyVault.deleteKey()
        try? FileManager.default.removeItem(at: root)
        Vault.purgeTemporaryFiles()
        prepareDirectories()
    }
}
