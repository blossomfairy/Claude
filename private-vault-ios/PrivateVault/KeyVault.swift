import Foundation
import CryptoKit
import Security
import LocalAuthentication

enum KeyVaultError: Error, LocalizedError {
    case noSecureEnclave
    case passcodeNotSet
    case hardwareKeyMissing
    case keyCreationFailed(String)
    case wrapFailed(String)
    case unlockFailed(String)

    var errorDescription: String? {
        switch self {
        case .noSecureEnclave:
            return "This device (or the Simulator) has no usable Secure Enclave. Private Vault refuses to run with weaker key protection."
        case .passcodeNotSet:
            return "Set a device passcode first (Settings > Face ID & Passcode). The vault key can only exist while a passcode is set."
        case .hardwareKeyMissing:
            return "The hardware key for this vault no longer exists (the passcode was removed, or the device was restored). The stored items cannot be decrypted. Use Wipe to start over."
        case .keyCreationFailed(let m):
            return "Could not create the Secure Enclave key: \(m)"
        case .wrapFailed(let m):
            return "Could not protect the data key: \(m)"
        case .unlockFailed(let m):
            return "Unlock failed or was cancelled. \(m)"
        }
    }
}

/// Envelope encryption: a Secure Enclave P-256 key (never leaves the chip, needs Face ID / Touch ID /
/// passcode for every private-key operation) wraps the random 256-bit data key with ECIES.
enum KeyVault {
    private static let tag = Data("com.privatevault.wrapkey".utf8)
    private static let algorithm = SecKeyAlgorithm.eciesEncryptionCofactorVariableIVX963SHA256AESGCM

    private static func message(_ error: Unmanaged<CFError>?) -> String {
        guard let e = error?.takeRetainedValue() else { return "unknown error" }
        return (e as Error).localizedDescription
    }

    /// Throws `hardwareKeyMissing` only when the keychain really has no such key; any other status
    /// (device just locked, keychain busy, ...) is a retryable `unlockFailed`.
    private static func loadPrivateKey(context: LAContext?) throws -> SecKey {
        var query: [String: Any] = [
            kSecClass as String: kSecClassKey,
            kSecAttrKeyClass as String: kSecAttrKeyClassPrivate,
            kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrApplicationTag as String: tag,
            kSecReturnRef as String: true
        ]
        if let context = context {
            query[kSecUseAuthenticationContext as String] = context
        }
        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        if status == errSecItemNotFound {
            throw KeyVaultError.hardwareKeyMissing
        }
        guard status == errSecSuccess, let found = item else {
            let text = (SecCopyErrorMessageString(status, nil) as String?) ?? "status \(status)"
            throw KeyVaultError.unlockFailed("The hardware key could not be read (\(text)). Nothing was changed; try again.")
        }
        return (found as! SecKey)
    }

    private static func createPrivateKey() throws -> SecKey {
        var error: Unmanaged<CFError>?
        guard let access = SecAccessControlCreateWithFlags(
            kCFAllocatorDefault,
            kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly,
            [.privateKeyUsage, .userPresence],
            &error) else {
            throw KeyVaultError.keyCreationFailed(message(error))
        }
        let privateAttrs: [String: Any] = [
            kSecAttrIsPermanent as String: true,
            kSecAttrApplicationTag as String: tag,
            kSecAttrAccessControl as String: access
        ]
        let attrs: [String: Any] = [
            kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrKeySizeInBits as String: 256,
            kSecAttrTokenID as String: kSecAttrTokenIDSecureEnclave,
            kSecPrivateKeyAttrs as String: privateAttrs
        ]
        guard let key = SecKeyCreateRandomKey(attrs as CFDictionary, &error) else {
            // Most common causes: no passcode set, or no Secure Enclave.
            if !LAContext().canEvaluatePolicy(.deviceOwnerAuthentication, error: nil) {
                _ = error?.takeRetainedValue()
                throw KeyVaultError.passcodeNotSet
            }
            throw KeyVaultError.keyCreationFailed(message(error))
        }
        return key
    }

    /// Destroys the Secure Enclave key. Everything encrypted under it becomes unrecoverable.
    static func deleteKey() {
        let query: [String: Any] = [
            kSecClass as String: kSecClassKey,
            kSecAttrApplicationTag as String: tag
        ]
        _ = SecItemDelete(query as CFDictionary)
    }

    /// Creates the hardware key and a wrapped random data key on first run. No authentication happens
    /// here (encrypting to the public key needs none); the data key is discarded and must be obtained
    /// through `unlock`, which always authenticates.
    private static func createWrappedKey(at wrappedURL: URL) throws {
        deleteKey() // a stale key from a previous install is useless without its wrapped file
        let priv = try createPrivateKey()
        guard let pub = SecKeyCopyPublicKey(priv) else {
            deleteKey()
            throw KeyVaultError.wrapFailed("no public key")
        }
        guard SecKeyIsAlgorithmSupported(pub, .encrypt, algorithm) else {
            deleteKey()
            throw KeyVaultError.wrapFailed("ECIES is not supported by this key")
        }
        var raw = SymmetricKey(size: .bits256).withUnsafeBytes { Data($0) }
        defer { raw.resetBytes(in: 0..<raw.count) }
        var error: Unmanaged<CFError>?
        guard let wrapped = SecKeyCreateEncryptedData(pub, algorithm, raw as CFData, &error) else {
            deleteKey()
            throw KeyVaultError.wrapFailed(message(error))
        }
        do {
            try (wrapped as Data).write(to: wrappedURL, options: [.atomic, .completeFileProtection])
        } catch {
            deleteKey()
            throw KeyVaultError.wrapFailed(error.localizedDescription)
        }
    }

    /// Blocks while the system shows Face ID / Touch ID / passcode. Call off the main thread.
    /// Returns the in-memory data key.
    static func unlock(wrappedURL: URL) throws -> SymmetricKey {
        #if targetEnvironment(simulator)
        throw KeyVaultError.noSecureEnclave
        #else
        let fm = FileManager.default
        if !fm.fileExists(atPath: wrappedURL.path) {
            try createWrappedKey(at: wrappedURL)
        }
        let context = LAContext()
        context.localizedReason = "Unlock Private Vault"
        let priv = try loadPrivateKey(context: context)
        let wrapped = try Data(contentsOf: wrappedURL)
        var error: Unmanaged<CFError>?
        guard let plainRef = SecKeyCreateDecryptedData(priv, algorithm, wrapped as CFData, &error) else {
            throw KeyVaultError.unlockFailed(message(error))
        }
        var plain = plainRef as Data
        defer { plain.resetBytes(in: 0..<plain.count) }
        guard plain.count == 32 else {
            throw KeyVaultError.unlockFailed("Corrupt key file.")
        }
        return SymmetricKey(data: plain)
        #endif
    }
}
