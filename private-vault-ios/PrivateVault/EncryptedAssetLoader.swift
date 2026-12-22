import Foundation
import AVFoundation

/// Feeds AVPlayer decrypted byte ranges straight from the encrypted file. Plaintext only exists in
/// memory; no temporary file is written. All work happens on one serial queue.
final class EncryptedAssetLoader: NSObject, AVAssetResourceLoaderDelegate {
    private static let scheme = "pvault"
    private static let pieceSize = 256 * 1024

    private let reader: EncryptedReader
    private let contentType: String
    private let queue = DispatchQueue(label: "com.privatevault.loader")

    /// `contentType` is a Uniform Type Identifier such as "public.mpeg-4".
    init(reader: EncryptedReader, contentType: String) {
        self.reader = reader
        self.contentType = contentType
        super.init()
    }

    /// The asset keeps only a weak reference to this loader: the caller must retain the loader.
    func makeAsset(fileExtension: String) -> AVURLAsset? {
        let ext = fileExtension.isEmpty ? "mov" : fileExtension
        guard let url = URL(string: EncryptedAssetLoader.scheme + "://vault/media." + ext) else { return nil }
        let asset = AVURLAsset(url: url)
        asset.resourceLoader.setDelegate(self, queue: queue)
        return asset
    }

    func close() {
        reader.close()
    }

    func resourceLoader(_ resourceLoader: AVAssetResourceLoader,
                        shouldWaitForLoadingOfRequestedResource loadingRequest: AVAssetResourceLoadingRequest) -> Bool {
        guard loadingRequest.request.url?.scheme == EncryptedAssetLoader.scheme else { return false }
        if let info = loadingRequest.contentInformationRequest {
            info.contentType = contentType
            info.contentLength = Int64(reader.size)
            info.isByteRangeAccessSupported = true
        }
        queue.async { [weak self] in
            self?.pump(loadingRequest)
        }
        return true
    }

    func resourceLoader(_ resourceLoader: AVAssetResourceLoader,
                        didCancel loadingRequest: AVAssetResourceLoadingRequest) {
        // Nothing to do: pump() checks isCancelled before every piece.
    }

    /// Serves one piece, then re-queues itself so cancellations can interleave on the serial queue.
    private func pump(_ request: AVAssetResourceLoadingRequest) {
        if request.isCancelled || request.isFinished { return }
        guard let dataRequest = request.dataRequest else {
            request.finishLoading()
            return
        }
        let size = Int64(reader.size)
        let start = dataRequest.currentOffset
        var end = size
        if !dataRequest.requestsAllDataToEndOfResource {
            end = min(size, dataRequest.requestedOffset + Int64(dataRequest.requestedLength))
        }
        if start < 0 || start >= end {
            request.finishLoading()
            return
        }
        let count = Int(min(Int64(EncryptedAssetLoader.pieceSize), end - start))
        do {
            let data = try reader.read(at: UInt64(start), length: count)
            if data.isEmpty {
                request.finishLoading()
                return
            }
            dataRequest.respond(with: data)
        } catch {
            request.finishLoading(with: error)
            return
        }
        if dataRequest.currentOffset >= end {
            request.finishLoading()
        } else {
            queue.async { [weak self] in
                self?.pump(request)
            }
        }
    }
}
