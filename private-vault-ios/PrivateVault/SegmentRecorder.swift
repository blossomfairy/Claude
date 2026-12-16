import UIKit
import AVFoundation
import CryptoKit
import UniformTypeIdentifiers

/// Records camera video straight into the vault with no plaintext file.
///
/// AVAssetWriter is created without an output URL (`init(contentType:)`). In that mode it hands
/// fragmented-MP4 segments (one initialization segment, then media segments) to its delegate as
/// in-memory `Data`. Each segment is appended, in order, to the item's encrypted file. The stored
/// plaintext is therefore `init segment || media segment 1 || media segment 2 ...`, which is an
/// ordinary fragmented MP4 file.
///
/// `append`, `finish` and `cancel` must all be called on the capture queue.
final class SegmentRecorder: NSObject, AVAssetWriterDelegate {
    /// Encrypts segments in arrival order. Owns `item` and `failed`.
    private let storeQueue = DispatchQueue(label: "com.privatevault.recorder.store")
    /// Holds this recording's own copy of the data key; released when the recording ends.
    private var item: VaultItemWriter?
    private var failed = false
    private var reported = false

    /// Called at most once, on an arbitrary queue, when the recording fails while it is running
    /// (segment could not be stored, the writer could not start or failed). Not called for a
    /// failure that `finish`'s completion reports, nor after `expire`. Set before the first `append`.
    var onFailure: (() -> Void)?

    // Capture-queue state.
    private let wantsAudio: Bool
    private var writer: AVAssetWriter?
    private var videoInput: AVAssetWriterInput?
    private var audioInput: AVAssetWriterInput?
    private var startTime = CMTime.invalid
    private var thumbnail: Data?
    private var ended = false

    init(key: SymmetricKey, wantsAudio: Bool) throws {
        self.wantsAudio = wantsAudio
        self.item = try Vault.shared.beginItem(key: key)
        super.init()
    }

    // MARK: Input (capture queue)

    func append(_ sample: CMSampleBuffer, isVideo: Bool) {
        guard !ended, CMSampleBufferDataIsReady(sample) else { return }
        let pts = CMSampleBufferGetPresentationTimeStamp(sample)
        guard pts.isValid else { return }
        if writer == nil {
            // The writer is set up on the first video frame, which gives the frame size.
            guard isVideo, let pixels = CMSampleBufferGetImageBuffer(sample) else { return }
            guard startWriter(width: CVPixelBufferGetWidth(pixels), height: CVPixelBufferGetHeight(pixels)) else {
                cancel()
                return
            }
            startTime = pts
            thumbnail = SegmentRecorder.thumbnail(of: pixels)
        }
        guard let writer = writer else { return }
        if writer.status == .failed {
            cancel()
            return
        }
        guard writer.status == .writing else { return }
        guard CMTimeCompare(pts, startTime) >= 0 else { return } // audio from before the first frame
        guard let input = isVideo ? videoInput : audioInput, input.isReadyForMoreMediaData,
              let shifted = SegmentRecorder.retimed(sample, by: startTime) else { return }
        _ = input.append(shifted)
    }

    private func startWriter(width: Int, height: Int) -> Bool {
        let w = AVAssetWriter(contentType: UTType.mpeg4Movie)
        w.outputFileTypeProfile = .mpeg4AppleHLS
        w.preferredOutputSegmentInterval = CMTime(seconds: 2, preferredTimescale: 600)
        w.initialSegmentStartTime = CMTime.zero
        w.delegate = self

        let compression: [String: Any] = [
            AVVideoAverageBitRateKey: max(1_000_000, width * height * 4),
            AVVideoMaxKeyFrameIntervalDurationKey: 1.0
        ]
        let videoSettings: [String: Any] = [
            AVVideoCodecKey: AVVideoCodecType.h264,
            AVVideoWidthKey: width,
            AVVideoHeightKey: height,
            AVVideoCompressionPropertiesKey: compression
        ]
        guard w.canApply(outputSettings: videoSettings, forMediaType: .video) else { return false }
        let video = AVAssetWriterInput(mediaType: .video, outputSettings: videoSettings)
        video.expectsMediaDataInRealTime = true
        guard w.canAdd(video) else { return false }
        w.add(video)

        var audio: AVAssetWriterInput?
        if wantsAudio {
            let audioSettings: [String: Any] = [
                AVFormatIDKey: kAudioFormatMPEG4AAC,
                AVSampleRateKey: 44100,
                AVNumberOfChannelsKey: 1,
                AVEncoderBitRateKey: 64000
            ]
            if w.canApply(outputSettings: audioSettings, forMediaType: .audio) {
                let a = AVAssetWriterInput(mediaType: .audio, outputSettings: audioSettings)
                a.expectsMediaDataInRealTime = true
                if w.canAdd(a) {
                    w.add(a)
                    audio = a
                }
            }
        }
        guard w.startWriting() else { return false }
        // Samples are shifted so the recording starts at time zero (see `retimed`).
        w.startSession(atSourceTime: CMTime.zero)
        writer = w
        videoInput = video
        audioInput = audio
        return true
    }

    /// Copy of `sample` with all its timestamps moved back by `offset`.
    private static func retimed(_ sample: CMSampleBuffer, by offset: CMTime) -> CMSampleBuffer? {
        var count: CMItemCount = 0
        CMSampleBufferGetSampleTimingInfoArray(sample, entryCount: 0, arrayToFill: nil, entriesNeededOut: &count)
        guard count > 0 else { return nil }
        var timing = [CMSampleTimingInfo](repeating: CMSampleTimingInfo(), count: count)
        guard CMSampleBufferGetSampleTimingInfoArray(sample, entryCount: count, arrayToFill: &timing,
                                                     entriesNeededOut: &count) == noErr else { return nil }
        for i in 0..<count {
            timing[i].presentationTimeStamp = CMTimeSubtract(timing[i].presentationTimeStamp, offset)
            if timing[i].decodeTimeStamp.isValid {
                timing[i].decodeTimeStamp = CMTimeSubtract(timing[i].decodeTimeStamp, offset)
            }
        }
        var out: CMSampleBuffer?
        let status = CMSampleBufferCreateCopyWithNewTiming(allocator: kCFAllocatorDefault, sampleBuffer: sample,
                                                           sampleTimingEntryCount: count, sampleTimingArray: &timing,
                                                           sampleBufferOut: &out)
        return status == noErr ? out : nil
    }

    /// JPEG thumbnail made in memory from the first frame.
    private static func thumbnail(of pixels: CVPixelBuffer) -> Data? {
        let image = CIImage(cvPixelBuffer: pixels)
        let longest = max(image.extent.width, image.extent.height)
        guard longest > 0 else { return nil }
        let scale = min(1, 320 / longest)
        let scaled = image.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
        guard let cg = CIContext().createCGImage(scaled, from: scaled.extent) else { return nil }
        return UIImage(cgImage: cg).jpegData(compressionQuality: 0.8)
    }

    // MARK: Segments (called by AVAssetWriter)

    func assetWriter(_ writer: AVAssetWriter, didOutputSegmentData segmentData: Data,
                     segmentType: AVAssetSegmentType, segmentReport: AVAssetSegmentReport?) {
        storeQueue.async {
            guard !self.failed, let item = self.item else { return }
            do {
                try item.write(segmentData)
            } catch {
                self.failOnStoreQueue(report: true)
            }
        }
    }

    private func failOnStoreQueue(report: Bool) {
        failed = true
        if let item = item {
            Vault.shared.abort(item)
        }
        item = nil
        if report && !reported {
            onFailure?()
        }
        reported = true
    }

    /// Thread-safe. Deletes the unfinished item and drops this recording's key copy right now.
    /// Used when iOS is about to suspend the app before `finish` is through.
    func expire() {
        storeQueue.sync {
            self.failOnStoreQueue(report: false)
        }
    }

    // MARK: Ending (capture queue)

    /// Finalizes the movie, encrypts the last segments, and writes the thumbnail and meta records.
    /// This is also what happens when the vault locks mid-recording: the recording keeps its own
    /// copy of the data key just long enough to finish (the caller wraps this in a background task
    /// and calls `expire()` if iOS ends that task first).
    /// `completion(true)` (on an arbitrary queue) means the video is in the vault.
    func finish(completion: @escaping (Bool) -> Void) {
        if ended {
            completion(false)
            return
        }
        ended = true
        guard let w = writer, w.status == .writing else {
            // Nothing was recorded, or the writer failed.
            storeQueue.async {
                self.failOnStoreQueue(report: false)
                completion(false)
            }
            return
        }
        videoInput?.markAsFinished()
        audioInput?.markAsFinished()
        let thumb = thumbnail
        w.finishWriting {
            let completed = (w.status == .completed)
            // Queued behind every segment the writer delivered.
            self.storeQueue.async {
                var stored = false
                if let item = self.item {
                    if completed && !self.failed {
                        stored = (try? Vault.shared.commit(item, uti: UTType.mpeg4Movie.identifier, isVideo: true,
                                                           name: "", added: Date().timeIntervalSince1970,
                                                           thumbnail: thumb)) != nil
                    } else {
                        Vault.shared.abort(item)
                    }
                }
                self.item = nil // drops the key copy
                completion(stored)
            }
        }
    }

    /// Stops and discards the recording; reports it through `onFailure` unless already reported.
    func cancel() {
        ended = true
        if let w = writer, w.status == .writing {
            w.cancelWriting()
        }
        storeQueue.async {
            self.failOnStoreQueue(report: true)
        }
    }
}
