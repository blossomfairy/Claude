import Foundation
import CryptoKit

/// Chunked authenticated file encryption. Foundation + CryptoKit only (no UIKit) so it is unit-testable.
///
/// Layout (same as the Android app's VaultCrypto.kt):
///   magic "PVL1" | record* ; record = nonce(12) | ciphertext(<= 1 MiB) | tag(16)
/// AAD per chunk = utf8(id) | chunk index (8 bytes, big endian) | last-chunk flag (1 byte),
/// so chunks cannot be swapped, reordered, moved between files, or truncated.
enum VaultCryptoError: Error {
    case notAVaultFile
    case truncated
    case io
}

enum VaultCrypto {
    static let chunkSize = 1 << 20
    static let nonceSize = 12
    static let tagSize = 16
    static let recordSize = nonceSize + chunkSize + tagSize
    static let magic: [UInt8] = [0x50, 0x56, 0x4C, 0x31] // "PVL1"

    static func aad(id: String, index: UInt64, last: Bool) -> Data {
        var d = Data(id.utf8)
        var shift = 56
        while shift >= 0 {
            d.append(UInt8((index >> UInt64(shift)) & 0xFF))
            shift -= 8
        }
        d.append(last ? 1 : 0)
        return d
    }

    /// Calls `source` until `count` bytes are collected or it returns empty data (end of input).
    private static func readFull(_ source: (Int) throws -> Data, _ count: Int) throws -> Data {
        var out = Data()
        while out.count < count {
            let part = try source(count - out.count)
            if part.isEmpty { break }
            out.append(part)
        }
        return out
    }

    /// Streams `source` into an encrypted file at `url`. `source(n)` returns up to n bytes, empty at end.
    /// Written to "<url>.tmp" first and renamed, so a half-written file is never mistaken for a real one.
    static func encrypt(key: SymmetricKey, id: String, to url: URL,
                        attributes: [FileAttributeKey: Any]? = nil,
                        source: (Int) throws -> Data) throws {
        let fm = FileManager.default
        let tmp = url.appendingPathExtension("tmp")
        try? fm.removeItem(at: tmp)
        guard fm.createFile(atPath: tmp.path, contents: nil, attributes: attributes) else {
            throw VaultCryptoError.io
        }
        let out = try FileHandle(forWritingTo: tmp)
        do {
            try out.write(contentsOf: Data(magic))
            var cur = try readFull(source, chunkSize)
            var index: UInt64 = 0
            var done = false
            while !done {
                done = try autoreleasepool { () -> Bool in
                    var next = Data()
                    if cur.count == chunkSize {
                        next = try readFull(source, chunkSize)
                    }
                    let last = next.isEmpty
                    let sealed = try AES.GCM.seal(cur, using: key, nonce: AES.GCM.Nonce(),
                                                  authenticating: aad(id: id, index: index, last: last))
                    guard let combined = sealed.combined else { throw VaultCryptoError.io }
                    try out.write(contentsOf: combined)
                    cur = next
                    index += 1
                    return last
                }
            }
            try out.synchronize()
            try out.close()
        } catch {
            try? out.close()
            try? fm.removeItem(at: tmp)
            throw error
        }
        try moveIntoPlace(tmp, url)
    }

    /// rename(2): atomically replaces `url` with `tmp` (same directory). There is never a moment in
    /// which neither the old nor the new file exists, so a crash cannot lose an existing record.
    static func moveIntoPlace(_ tmp: URL, _ url: URL) throws {
        guard rename(tmp.path, url.path) == 0 else { throw VaultCryptoError.io }
    }

    static func encrypt(key: SymmetricKey, id: String, data: Data, to url: URL,
                        attributes: [FileAttributeKey: Any]? = nil) throws {
        let bytes = Data(data) // re-base so indices start at 0
        var pos = 0
        try encrypt(key: key, id: id, to: url, attributes: attributes) { n in
            let take = min(n, bytes.count - pos)
            if take <= 0 { return Data() }
            let part = bytes.subdata(in: pos..<(pos + take))
            pos += take
            return part
        }
    }

    static func decryptAll(key: SymmetricKey, id: String, url: URL) throws -> Data {
        let reader = try EncryptedReader(key: key, id: id, url: url)
        defer { reader.close() }
        var out = Data()
        out.reserveCapacity(Int(reader.size))
        var i: UInt64 = 0
        while i < reader.chunkCount {
            out.append(try reader.chunk(i))
            i += 1
        }
        return out
    }
}

/// Random-access decrypting reader (used for video seeking). Thread-safe.
final class EncryptedReader {
    private let key: SymmetricKey
    private let id: String
    private let handle: FileHandle
    private let fileLength: UInt64
    private let lock = NSLock()
    private var cachedIndex: UInt64?
    private var cached = Data()
    private var closed = false

    let chunkCount: UInt64
    /// Plaintext size in bytes.
    let size: UInt64

    init(key: SymmetricKey, id: String, url: URL) throws {
        let h = try FileHandle(forReadingFrom: url)
        let magicLen = UInt64(VaultCrypto.magic.count)
        let overhead = UInt64(VaultCrypto.nonceSize + VaultCrypto.tagSize)
        let rec = UInt64(VaultCrypto.recordSize)
        var end: UInt64 = 0
        var head = Data()
        do {
            end = try h.seekToEnd()
            try h.seek(toOffset: 0)
            head = try h.read(upToCount: VaultCrypto.magic.count) ?? Data()
        } catch {
            try? h.close()
            throw error
        }
        guard head.count == VaultCrypto.magic.count, [UInt8](head) == VaultCrypto.magic else {
            try? h.close()
            throw VaultCryptoError.notAVaultFile
        }
        guard end >= magicLen + overhead else {
            try? h.close()
            throw VaultCryptoError.truncated
        }
        let body = end - magicLen
        let count = max(1, (body + rec - 1) / rec)
        let lastRec = body - (count - 1) * rec
        guard lastRec >= overhead else {
            try? h.close()
            throw VaultCryptoError.truncated
        }
        self.key = key
        self.id = id
        self.handle = h
        self.fileLength = end
        self.chunkCount = count
        self.size = (count - 1) * UInt64(VaultCrypto.chunkSize) + (lastRec - overhead)
    }

    deinit {
        if !closed { try? handle.close() }
    }

    /// Decrypts and authenticates chunk `i`.
    func chunk(_ i: UInt64) throws -> Data {
        lock.lock()
        defer { lock.unlock() }
        return try chunkLocked(i)
    }

    private func chunkLocked(_ i: UInt64) throws -> Data {
        if closed { throw VaultCryptoError.io }
        if let c = cachedIndex, c == i { return cached }
        guard i < chunkCount else { throw VaultCryptoError.truncated }
        let off = UInt64(VaultCrypto.magic.count) + i * UInt64(VaultCrypto.recordSize)
        let len = Int(min(UInt64(VaultCrypto.recordSize), fileLength - off))
        try handle.seek(toOffset: off)
        var rec = Data()
        while rec.count < len {
            guard let part = try handle.read(upToCount: len - rec.count), !part.isEmpty else { break }
            rec.append(part)
        }
        guard rec.count == len else { throw VaultCryptoError.truncated }
        let box = try AES.GCM.SealedBox(combined: rec)
        let plain = try AES.GCM.open(box, using: key,
                                     authenticating: VaultCrypto.aad(id: id, index: i, last: i == chunkCount - 1))
        cached = plain
        cachedIndex = i
        return plain
    }

    /// Returns up to `length` plaintext bytes starting at `position` (empty at or past the end).
    func read(at position: UInt64, length: Int) throws -> Data {
        lock.lock()
        defer { lock.unlock() }
        if position >= size || length <= 0 { return Data() }
        var remaining = Int(min(UInt64(length), size - position))
        var pos = position
        var out = Data()
        out.reserveCapacity(remaining)
        let chunkLen = UInt64(VaultCrypto.chunkSize)
        while remaining > 0 {
            let data = try chunkLocked(pos / chunkLen)
            let within = Int(pos % chunkLen)
            let n = min(remaining, data.count - within)
            if n <= 0 { throw VaultCryptoError.truncated }
            out.append(data.subdata(in: within..<(within + n)))
            pos += UInt64(n)
            remaining -= n
        }
        return out
    }

    func close() {
        lock.lock()
        defer { lock.unlock() }
        if closed { return }
        closed = true
        cached = Data()
        cachedIndex = nil
        try? handle.close()
    }
}

/// Push-style counterpart of `VaultCrypto.encrypt` for sources that deliver data when they like
/// (camera segments, a package being received). Same file layout. Written to "<url>.tmp" and only
/// renamed by `finish()`. Not thread-safe: use it from one queue.
final class EncryptedWriter {
    private let key: SymmetricKey
    private let id: String
    private let url: URL
    private let tmp: URL
    private var handle: FileHandle?
    private var buffer = Data()
    private var index: UInt64 = 0

    init(key: SymmetricKey, id: String, url: URL, attributes: [FileAttributeKey: Any]? = nil) throws {
        let fm = FileManager.default
        let tmpURL = url.appendingPathExtension("tmp")
        try? fm.removeItem(at: tmpURL)
        guard fm.createFile(atPath: tmpURL.path, contents: nil, attributes: attributes) else {
            throw VaultCryptoError.io
        }
        let h = try FileHandle(forWritingTo: tmpURL)
        do {
            try h.write(contentsOf: Data(VaultCrypto.magic))
        } catch {
            try? h.close()
            try? fm.removeItem(at: tmpURL)
            throw error
        }
        self.key = key
        self.id = id
        self.url = url
        self.tmp = tmpURL
        self.handle = h
    }

    deinit {
        abort()
    }

    private func seal(_ chunk: Data, last: Bool, to h: FileHandle) throws {
        let sealed = try AES.GCM.seal(chunk, using: key, nonce: AES.GCM.Nonce(),
                                      authenticating: VaultCrypto.aad(id: id, index: index, last: last))
        guard let combined = sealed.combined else { throw VaultCryptoError.io }
        try h.write(contentsOf: combined)
        index += 1
    }

    func write(_ data: Data) throws {
        guard let h = handle else { throw VaultCryptoError.io }
        buffer.append(data)
        // Strictly more than one chunk: the final chunk (flagged last) is only known at finish().
        while buffer.count > VaultCrypto.chunkSize {
            try autoreleasepool {
                try seal(Data(buffer.prefix(VaultCrypto.chunkSize)), last: false, to: h)
                buffer = Data(buffer.dropFirst(VaultCrypto.chunkSize))
            }
        }
    }

    /// Writes the final chunk and moves the finished file into place.
    func finish() throws {
        guard let h = handle else { throw VaultCryptoError.io }
        do {
            try seal(buffer, last: true, to: h)
            try h.synchronize()
            try h.close()
        } catch {
            abort()
            throw error
        }
        handle = nil
        buffer = Data()
        try VaultCrypto.moveIntoPlace(tmp, url)
    }

    /// Discards the partly written file. Harmless after `finish()`.
    func abort() {
        if let h = handle {
            try? h.close()
            handle = nil
        }
        buffer = Data()
        try? FileManager.default.removeItem(at: tmp)
    }
}
