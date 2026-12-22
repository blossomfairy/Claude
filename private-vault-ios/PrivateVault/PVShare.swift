import Foundation
import CryptoKit

/// Vault-to-vault sharing format PVS1 / PVID1 (see ../private-vault-spec/SHARE_FORMAT.md).
/// Foundation + CryptoKit only (no UIKit) so it is unit-testable against the shared test vectors.
enum PVShareError: Error, LocalizedError {
    case badIdentity
    case notAPackage
    case malformed
    case notForThisVault
    case unknownSender
    case badSignature
    case truncated
    case unsupportedType
    case tooLong
    case cancelled

    var errorDescription: String? {
        switch self {
        case .badIdentity: return "This is not a valid vault code."
        case .notAPackage: return "This is not a Private Vault package."
        case .malformed: return "The package is malformed."
        case .notForThisVault: return "This package was not made for this vault."
        case .unknownSender: return "The sender is not one of your confirmed contacts. Add and verify the contact first."
        case .badSignature: return "The package signature is wrong. It was not made by that contact, or it was altered."
        case .truncated: return "The package is incomplete or was altered."
        case .unsupportedType: return "The package does not contain a photo or a video."
        case .tooLong: return "The name or description is too long."
        case .cancelled: return "Stopped."
        }
    }
}

enum PVShare {
    static let chunkSize = 1 << 20
    static let nonceSize = 12
    static let tagSize = 16
    static let recordSize = nonceSize + chunkSize + tagSize
    static let publicKeySize = 65
    static let headerLength = 4 + 65 + 65 + 32 + 32
    static let maxMetaLength = 65536
    static let maxNameLength = 64
    static let identityPrefix = "PVID1:"
    static let magic = Data("PVS1".utf8)

    // MARK: Small helpers

    /// Copies `count` bytes starting `offset` bytes into `data`, whatever the slice's own indices are.
    private static func bytes(_ data: Data, _ offset: Int, _ count: Int) -> Data {
        let start = data.startIndex + offset
        return Data(data[start..<(start + count)])
    }

    private static func base64urlEncode(_ data: Data) -> String {
        return data.base64EncodedString()
            .replacingOccurrences(of: "+", with: "-")
            .replacingOccurrences(of: "/", with: "_")
            .replacingOccurrences(of: "=", with: "")
    }

    private static func base64urlDecode(_ text: String) -> Data? {
        if text.isEmpty { return nil }
        for u in text.unicodeScalars {
            let v = u.value
            let ok = (v >= 65 && v <= 90) || (v >= 97 && v <= 122) || (v >= 48 && v <= 57) || v == 45 || v == 95
            if !ok { return nil }
        }
        var s = text.replacingOccurrences(of: "-", with: "+").replacingOccurrences(of: "_", with: "/")
        while s.count % 4 != 0 { s += "=" }
        return Data(base64Encoded: s)
    }

    /// True for a 65-byte uncompressed X9.63 encoding of a point that is on P-256.
    static func isValidPublicKey(_ pub: Data) -> Bool {
        guard pub.count == publicKeySize, pub.first == 4 else { return false }
        return (try? P256.KeyAgreement.PublicKey(x963Representation: pub)) != nil
    }

    // MARK: Identity (section 1)

    struct Identity: Equatable {
        let agreePub: Data
        let signPub: Data
        /// Display-only and untrusted.
        let name: String

        /// agreePub || signPub (130 bytes).
        var id: Data {
            var d = Data(agreePub)
            d.append(signPub)
            return d
        }

        init(agreePub: Data, signPub: Data, name: String) throws {
            guard PVShare.isValidPublicKey(agreePub), PVShare.isValidPublicKey(signPub) else {
                throw PVShareError.badIdentity
            }
            guard name.utf8.count <= PVShare.maxNameLength else { throw PVShareError.tooLong }
            self.agreePub = Data(agreePub)
            self.signPub = Data(signPub)
            self.name = name
        }

        /// "PVID1:" || base64url_nopad( id || u8 nameLen || name_utf8 )
        var string: String {
            let nameBytes = Data(name.utf8)
            var d = id
            d.append(UInt8(nameBytes.count))
            d.append(nameBytes)
            return PVShare.identityPrefix + PVShare.base64urlEncode(d)
        }

        /// Rejects a wrong prefix, wrong length, trailing bytes, and keys that are not points on P-256.
        static func decode(_ text: String) throws -> Identity {
            guard text.hasPrefix(PVShare.identityPrefix),
                  let raw = PVShare.base64urlDecode(String(text.dropFirst(PVShare.identityPrefix.count))) else {
                throw PVShareError.badIdentity
            }
            let b = Data(raw)
            let idLength = 2 * PVShare.publicKeySize
            guard b.count >= idLength + 1 else { throw PVShareError.badIdentity }
            let nameLength = Int(b[idLength])
            guard nameLength <= PVShare.maxNameLength, b.count == idLength + 1 + nameLength else {
                throw PVShareError.badIdentity
            }
            let agree = PVShare.bytes(b, 0, PVShare.publicKeySize)
            let sign = PVShare.bytes(b, PVShare.publicKeySize, PVShare.publicKeySize)
            guard PVShare.isValidPublicKey(agree), PVShare.isValidPublicKey(sign) else {
                throw PVShareError.badIdentity
            }
            let name = String(decoding: PVShare.bytes(b, idLength + 1, nameLength), as: UTF8.self)
            // Not through init: a name with invalid UTF-8 can grow past 64 bytes when repaired.
            return Identity(checkedAgreePub: agree, signPub: sign, name: name)
        }

        private init(checkedAgreePub: Data, signPub: Data, name: String) {
            self.agreePub = checkedAgreePub
            self.signPub = signPub
            self.name = name
        }
    }

    // MARK: Safety code (section 2)

    /// Six groups of five digits. Same value whichever side computes it.
    static func safetyCode(_ idA: Data, _ idB: Data) -> String {
        let a = Data(idA)
        let b = Data(idB)
        let swap = b.lexicographicallyPrecedes(a)
        var hasher = SHA256()
        hasher.update(data: Data("PVSAFETY1".utf8))
        hasher.update(data: swap ? b : a)
        hasher.update(data: swap ? a : b)
        let d = Array(hasher.finalize())
        var groups: [String] = []
        for i in 0..<6 {
            let v = (UInt32(d[4 * i]) << 24) | (UInt32(d[4 * i + 1]) << 16) | (UInt32(d[4 * i + 2]) << 8) | UInt32(d[4 * i + 3])
            let digits = String(v % 100000)
            groups.append(String(repeating: "0", count: 5 - digits.count) + digits)
        }
        return groups.joined(separator: " ")
    }

    // MARK: Package crypto (section 3)

    /// "PVS1" || u64 index || u8 last
    static func aad(index: UInt64, last: Bool) -> Data {
        var d = Data(magic)
        var shift = 56
        while shift >= 0 {
            d.append(UInt8((index >> UInt64(shift)) & 0xFF))
            shift -= 8
        }
        d.append(last ? 1 : 0)
        return d
    }

    /// HKDF-SHA256(ikm = shared, salt, info = "PVS1-KEY" || ephPub || recipientAgreePub || senderSignPub, 32).
    /// `shared` is the raw 32-byte ECDH X coordinate.
    static func deriveKey(shared: Data, salt: Data, ephPub: Data, recipientAgreePub: Data,
                          senderSignPub: Data) -> SymmetricKey {
        var info = Data("PVS1-KEY".utf8)
        info.append(ephPub)
        info.append(recipientAgreePub)
        info.append(senderSignPub)
        return HKDF<SHA256>.deriveKey(inputKeyMaterial: SymmetricKey(data: shared), salt: salt, info: info,
                                      outputByteCount: 32)
    }

    private static func sharedSecret(_ priv: P256.KeyAgreement.PrivateKey, _ peerPub: Data) throws -> Data {
        let peer = try P256.KeyAgreement.PublicKey(x963Representation: peerPub)
        let secret = try priv.sharedSecretFromKeyAgreement(with: peer)
        return secret.withUnsafeBytes { Data($0) }
    }

    private static func signedMessage(_ header: Data) -> Data {
        var d = Data("PVS1-SIG".utf8)
        d.append(header)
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

    struct Meta: Equatable {
        let mime: String
        /// Display-only; never used as a path.
        let name: String
        /// Milliseconds since 1970.
        let added: Int64
        /// Display-only: clockwise degrees (0, 90, 180, 270) to turn the decoded media upright.
        var rot: Int = 0

        var isVideo: Bool { return mime.hasPrefix("video/") }

        private struct Wire: Encodable {
            let mime: String
            let name: String
            let added: Int64
            /// nil is left out of the JSON: "rot" is only sent when non-zero.
            let rot: Int?
        }

        func json() throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.withoutEscapingSlashes]
            let r = [90, 180, 270].contains(rot) ? rot : 0
            return try encoder.encode(Wire(mime: mime, name: name, added: added, rot: r == 0 ? nil : r))
        }
    }

    /// The effective display rotation of a meta "rot" value: a JSON number whose value is exactly
    /// 0, 90, 180 or 270 (so 90, 90.0 and 9e1 all give 90, as in the reference and other apps);
    /// anything else (missing, string, bool, other or fractional value) is 0, never an error.
    static func displayRotation(_ value: Any?) -> Int {
        guard let number = value as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID() else { return 0 }
        let d = number.doubleValue
        return [0, 90, 180, 270].first { Double($0) == d } ?? 0
    }

    /// Stream-encrypts one media item for one recipient. `media(n)` returns up to n bytes, empty at
    /// the end; `sink` receives the package bytes in order. A fresh ephemeral key pair and salt are
    /// made here and the ephemeral private key is dropped on return.
    static func seal(senderSign: P256.Signing.PrivateKey, recipientAgreePub: Data, meta: Meta,
                     media: (Int) throws -> Data, sink: (Data) throws -> Void) throws {
        guard isValidPublicKey(recipientAgreePub) else { throw PVShareError.badIdentity }
        guard meta.mime.hasPrefix("image/") || meta.mime.hasPrefix("video/") else {
            throw PVShareError.unsupportedType
        }
        let metaBytes = try meta.json()
        guard metaBytes.count <= maxMetaLength else { throw PVShareError.tooLong }

        let ephemeral = P256.KeyAgreement.PrivateKey()
        let ephPub = ephemeral.publicKey.x963Representation
        let senderSignPub = senderSign.publicKey.x963Representation
        let salt = SymmetricKey(size: .bits256).withUnsafeBytes { Data($0) }

        var header = Data(magic)
        header.append(ephPub)
        header.append(senderSignPub)
        header.append(Data(SHA256.hash(data: recipientAgreePub)))
        header.append(salt)
        let signature = try senderSign.signature(for: signedMessage(header)).derRepresentation
        guard signature.count >= 8, signature.count <= 80 else { throw PVShareError.malformed }

        let key = deriveKey(shared: try sharedSecret(ephemeral, recipientAgreePub), salt: salt, ephPub: ephPub,
                            recipientAgreePub: recipientAgreePub, senderSignPub: senderSignPub)

        try sink(header)
        try sink(Data([UInt8(signature.count >> 8), UInt8(signature.count & 0xFF)]))
        try sink(Data(signature))

        // plaintext = u32 metaLen || meta || media
        let n = metaBytes.count
        var prefix = Data([UInt8((n >> 24) & 0xFF), UInt8((n >> 16) & 0xFF), UInt8((n >> 8) & 0xFF), UInt8(n & 0xFF)])
        prefix.append(metaBytes)
        var prefixPos = 0
        // A local function (not a closure value) so it may use the non-escaping `media`.
        func plain(_ want: Int) throws -> Data {
            if prefixPos < prefix.count {
                let take = min(want, prefix.count - prefixPos)
                let part = bytes(prefix, prefixPos, take)
                prefixPos += take
                return part
            }
            return try media(want)
        }

        var cur = try readFull(plain, chunkSize)
        var index: UInt64 = 0
        var done = false
        while !done {
            done = try autoreleasepool { () -> Bool in
                var next = Data()
                if cur.count == chunkSize {
                    next = try readFull(plain, chunkSize)
                }
                // The final chunk may be full; it is the one after which no plaintext is left.
                let last = next.isEmpty
                let sealed = try AES.GCM.seal(cur, using: key, nonce: AES.GCM.Nonce(),
                                              authenticating: aad(index: index, last: last))
                guard let combined = sealed.combined else { throw PVShareError.malformed }
                try sink(combined) // nonce(12) || ciphertext || tag(16)
                cur = next
                index += 1
                return last
            }
        }
    }

    // MARK: Receiving (section 4)

    /// Runs checks 1-4 of section 4 in order when created, then hands out the authenticated plaintext
    /// one chunk at a time (check 5), so a large package is never held in memory.
    /// Nothing may be kept by the caller unless the stream was read to its end without an error.
    final class PackageReader {
        let senderSignPub: Data
        private let source: (Int) throws -> Data
        private let key: SymmetricKey
        private var remaining: UInt64
        private var index: UInt64 = 0
        private var chunk = Data()
        private var chunkPos = 0

        /// `length` is the total package size; `source(n)` returns up to n bytes in file order.
        /// `isTrustedSender` is the confirmed-contact lookup (never auto-trust).
        init(length: UInt64, source: @escaping (Int) throws -> Data,
             recipientAgree: P256.KeyAgreement.PrivateKey, isTrustedSender: (Data) -> Bool) throws {
            let headerLength = PVShare.headerLength
            // 1. Magic, length, sigLen.
            guard length >= UInt64(headerLength + 2) else { throw PVShareError.notAPackage }
            let head = try PVShare.readFull(source, headerLength + 2)
            guard head.count == headerLength + 2, PVShare.bytes(head, 0, 4) == PVShare.magic else {
                throw PVShareError.notAPackage
            }
            let header = PVShare.bytes(head, 0, headerLength)
            let ephPub = PVShare.bytes(header, 4, 65)
            let senderPub = PVShare.bytes(header, 69, 65)
            let recipFp = PVShare.bytes(header, 134, 32)
            let salt = PVShare.bytes(header, 166, 32)
            let sigLen = (Int(head[headerLength]) << 8) | Int(head[headerLength + 1])
            let bodyStart = UInt64(headerLength + 2 + sigLen)
            guard sigLen >= 8, sigLen <= 80,
                  length >= bodyStart + UInt64(PVShare.nonceSize + PVShare.tagSize) else {
                throw PVShareError.malformed
            }
            // 2. Addressed to this vault.
            let myAgreePub = recipientAgree.publicKey.x963Representation
            guard Data(SHA256.hash(data: myAgreePub)) == recipFp else { throw PVShareError.notForThisVault }
            // 3. Sender is a confirmed contact.
            guard isTrustedSender(senderPub) else { throw PVShareError.unknownSender }
            // 4. Signature.
            let sig = try PVShare.readFull(source, sigLen)
            guard sig.count == sigLen else { throw PVShareError.truncated }
            guard let verifyKey = try? P256.Signing.PublicKey(x963Representation: senderPub),
                  let signature = try? P256.Signing.ECDSASignature(derRepresentation: sig),
                  verifyKey.isValidSignature(signature, for: PVShare.signedMessage(header)) else {
                throw PVShareError.badSignature
            }
            guard let shared = try? PVShare.sharedSecret(recipientAgree, ephPub) else {
                throw PVShareError.malformed
            }
            self.key = PVShare.deriveKey(shared: shared, salt: salt, ephPub: ephPub,
                                         recipientAgreePub: myAgreePub, senderSignPub: senderPub)
            self.senderSignPub = senderPub
            self.source = source
            self.remaining = length - bodyStart
        }

        /// 5. Authenticates the next record with its index and last flag. A record is the last one
        /// iff it ends exactly at the end of the file, so truncation and trailing bytes both fail.
        private func nextChunk() throws -> Bool {
            if remaining == 0 { return false }
            let full = UInt64(PVShare.recordSize)
            let length = Int(min(full, remaining))
            guard length >= PVShare.nonceSize + PVShare.tagSize else { throw PVShareError.truncated }
            let last = remaining <= full
            let record = try PVShare.readFull(source, length)
            guard record.count == length else { throw PVShareError.truncated }
            do {
                let box = try AES.GCM.SealedBox(combined: record)
                chunk = try AES.GCM.open(box, using: key, authenticating: PVShare.aad(index: index, last: last))
            } catch {
                throw PVShareError.truncated
            }
            chunkPos = 0
            index += 1
            remaining -= UInt64(length)
            return true
        }

        /// Returns up to `count` authenticated plaintext bytes, empty once the whole package was read.
        func read(_ count: Int) throws -> Data {
            while chunkPos >= chunk.count {
                if try !nextChunk() { return Data() }
            }
            let take = min(count, chunk.count - chunkPos)
            let part = PVShare.bytes(chunk, chunkPos, take)
            chunkPos += take
            return part
        }

        /// Reads `u32 metaLen || meta` from the start of the plaintext and applies check 6.
        /// Call once, before `read`.
        func readMeta() throws -> Meta {
            let lengthBytes = try PVShare.readFull({ try self.read($0) }, 4)
            guard lengthBytes.count == 4 else { throw PVShareError.malformed }
            let b = [UInt8](lengthBytes)
            let metaLength = (Int(b[0]) << 24) | (Int(b[1]) << 16) | (Int(b[2]) << 8) | Int(b[3])
            guard metaLength <= PVShare.maxMetaLength else { throw PVShareError.malformed }
            let json = try PVShare.readFull({ try self.read($0) }, metaLength)
            guard json.count == metaLength,
                  let object = try? JSONSerialization.jsonObject(with: json, options: []),
                  let dict = object as? [String: Any] else {
                throw PVShareError.malformed
            }
            // 6. Only photos and videos.
            guard let mime = dict["mime"] as? String, mime.hasPrefix("image/") || mime.hasPrefix("video/") else {
                throw PVShareError.unsupportedType
            }
            let name = (dict["name"] as? String) ?? ""
            let added = (dict["added"] as? NSNumber)?.int64Value ?? 0
            return Meta(mime: mime, name: name, added: added, rot: PVShare.displayRotation(dict["rot"]))
        }
    }
}
