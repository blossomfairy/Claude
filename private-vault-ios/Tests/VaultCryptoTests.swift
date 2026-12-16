import XCTest
import CryptoKit
@testable import PrivateVault

/// Tests for the chunk format. They need no Secure Enclave, so they run in the Simulator.
final class VaultCryptoTests: XCTestCase {
    private let key = SymmetricKey(size: .bits256)

    private func tempURL() -> URL {
        return FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".bin")
    }

    private func randomData(_ count: Int) -> Data {
        var bytes = [UInt8](repeating: 0, count: count)
        for i in 0..<count {
            bytes[i] = UInt8.random(in: 0...255)
        }
        return Data(bytes)
    }

    private func roundTrip(_ n: Int) throws {
        let data = randomData(n)
        let url = tempURL()
        defer { try? FileManager.default.removeItem(at: url) }
        try VaultCrypto.encrypt(key: key, id: "id", data: data, to: url)
        XCTAssertEqual(try VaultCrypto.decryptAll(key: key, id: "id", url: url), data)

        let reader = try EncryptedReader(key: key, id: "id", url: url)
        defer { reader.close() }
        XCTAssertEqual(reader.size, UInt64(n))
        if n > 0 {
            for _ in 0..<30 {
                let pos = Int.random(in: 0..<n)
                let len = Int.random(in: 1..<300_000)
                let got = try reader.read(at: UInt64(pos), length: len)
                let expected = min(len, n - pos)
                XCTAssertEqual(got.count, expected)
                XCTAssertEqual(got, data.subdata(in: pos..<(pos + expected)))
            }
        }
        XCTAssertTrue(try reader.read(at: UInt64(n), length: 1).isEmpty)
    }

    func testSizes() throws {
        let c = VaultCrypto.chunkSize
        for n in [0, 1, 1000, c - 1, c, c + 1, 2 * c, 3 * c + 12345] {
            try roundTrip(n)
        }
    }

    func testFileLayout() throws {
        let url = tempURL()
        defer { try? FileManager.default.removeItem(at: url) }
        try VaultCrypto.encrypt(key: key, id: "id", data: randomData(VaultCrypto.chunkSize + 5), to: url)
        let raw = try Data(contentsOf: url)
        XCTAssertEqual([UInt8](raw.prefix(4)), VaultCrypto.magic)
        XCTAssertEqual(raw.count, 4 + VaultCrypto.recordSize + VaultCrypto.nonceSize + 5 + VaultCrypto.tagSize)
    }

    func testTamperDetected() throws {
        let url = tempURL()
        defer { try? FileManager.default.removeItem(at: url) }
        try VaultCrypto.encrypt(key: key, id: "id", data: randomData(5000), to: url)
        var raw = try Data(contentsOf: url)
        raw[100] = raw[100] ^ 1
        try raw.write(to: url)
        XCTAssertThrowsError(try VaultCrypto.decryptAll(key: key, id: "id", url: url))
    }

    func testTruncationDetected() throws {
        let url = tempURL()
        defer { try? FileManager.default.removeItem(at: url) }
        try VaultCrypto.encrypt(key: key, id: "id", data: randomData(2 * VaultCrypto.chunkSize + 10), to: url)
        let raw = try Data(contentsOf: url)
        try raw.prefix(4 + VaultCrypto.recordSize).write(to: url) // drop the final chunks
        XCTAssertThrowsError(try VaultCrypto.decryptAll(key: key, id: "id", url: url))
    }

    func testWrongIdOrKeyRejected() throws {
        let url = tempURL()
        defer { try? FileManager.default.removeItem(at: url) }
        try VaultCrypto.encrypt(key: key, id: "id", data: randomData(100), to: url)
        XCTAssertThrowsError(try VaultCrypto.decryptAll(key: key, id: "other", url: url))
        XCTAssertThrowsError(try VaultCrypto.decryptAll(key: SymmetricKey(size: .bits256), id: "id", url: url))
    }
}
