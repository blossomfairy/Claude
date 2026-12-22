import Foundation
import CryptoKit
import PhotosUI
import UniformTypeIdentifiers

/// Imports picker results one after another. Each file is streamed from the temporary copy the
/// picker provides straight into the encrypted store, and that temporary copy is deleted right after.
/// `cancel` (called on lock and on wipe) drops the job's copy of the data key and stops the import.
final class ImportJob {
    private let results: [PHPickerResult]
    /// (imported count, total count, Photos asset identifiers of the fully imported items,
    ///  true when the job was cancelled before it reached the last item). Called on the main queue.
    private let completion: (Int, Int, [String], Bool) -> Void
    private var imported = 0
    private var importedAssetIds: [String] = []

    private let stateLock = NSLock()
    private var key: SymmetricKey?
    private var cancelled = false
    private var discarded = false

    init(results: [PHPickerResult], key: SymmetricKey, completion: @escaping (Int, Int, [String], Bool) -> Void) {
        self.results = results
        self.key = key
        self.completion = completion
    }

    func start() {
        step(0)
    }

    /// Drops the data key and stops after the chunk being written. Safe to call more than once.
    /// With `discard` (panic wipe) the completion is never called, so nothing is reported and no
    /// original is ever offered for removal.
    func cancel(discard: Bool) {
        stateLock.lock()
        cancelled = true
        key = nil
        if discard { discarded = true }
        stateLock.unlock()
    }

    private var isCancelled: Bool {
        stateLock.lock()
        defer { stateLock.unlock() }
        return cancelled
    }

    private var isDiscarded: Bool {
        stateLock.lock()
        defer { stateLock.unlock() }
        return discarded
    }

    private func currentKey() -> SymmetricKey? {
        stateLock.lock()
        defer { stateLock.unlock() }
        return key
    }

    private func step(_ index: Int) {
        if index >= results.count || isCancelled {
            let done = completion
            let count = imported
            let total = results.count
            let ids = importedAssetIds
            let stopped = index < results.count
            DispatchQueue.main.async {
                if self.isDiscarded { return }
                done(count, total, ids, stopped)
            }
            return
        }
        let result = results[index]
        let provider = result.itemProvider
        let types = provider.registeredTypeIdentifiers
        var movieType: String?
        var imageType: String?
        for t in types {
            guard let ut = UTType(t) else { continue }
            if movieType == nil && ut.conforms(to: .movie) { movieType = t }
            if imageType == nil && ut.conforms(to: .image) { imageType = t }
        }
        let isVideo = (movieType != nil)
        guard let typeId = movieType ?? imageType else {
            step(index + 1)
            return
        }
        let name = provider.suggestedName ?? ""
        let assetId = result.assetIdentifier
        _ = provider.loadFileRepresentation(forTypeIdentifier: typeId) { url, _ in
            // The URL is only valid inside this handler, so encrypt synchronously here.
            var success = false
            if let url = url {
                // The system wrote this plaintext copy with its default protection class; tighten it.
                try? FileManager.default.setAttributes(Vault.protectedAttributes, ofItemAtPath: url.path)
                // The key is fetched only now, so a job cancelled during the copy never encrypts.
                if let dataKey = self.currentKey() {
                    do {
                        try Vault.shared.importFile(at: url, uti: typeId, isVideo: isVideo, name: name, key: dataKey,
                                                    shouldContinue: { !self.isCancelled })
                        success = true
                    } catch {
                        success = false
                    }
                }
                // Remove the system's temporary plaintext copy immediately.
                try? FileManager.default.removeItem(at: url)
            }
            self.finishStep(index: index, success: success, assetId: assetId)
        }
    }

    private func finishStep(index: Int, success: Bool, assetId: String?) {
        if success {
            imported += 1
            // Only fully imported items may ever be offered for removal from Photos.
            if let assetId = assetId {
                importedAssetIds.append(assetId)
            }
        }
        step(index + 1)
    }
}
