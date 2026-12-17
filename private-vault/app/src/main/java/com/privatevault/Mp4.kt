package com.privatevault

import java.io.BufferedInputStream
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.util.PriorityQueue

/*
 * Fragmented MP4 (H.264 + AAC) without any plaintext file: the camera's MPEG-2 TS stream is turned into
 * fMP4 as it flows through memory (TsToMp4 -> Fmp4Writer), and the viewer gives MediaPlayer a seek index
 * for such files (SeekableFmp4). Pure Kotlin, no Android classes, so it is tested on the JVM.
 */

/** Big-endian box builder. */
internal class Bw : ByteArrayOutputStream() {
    fun u8(v: Int) = apply { write(v) }
    fun u16(v: Int) = apply { write(v ushr 8); write(v) }
    fun u32(v: Long) = apply { for (s in 24 downTo 0 step 8) write((v ushr s).toInt()) }
    fun u32(v: Int) = u32(v.toLong() and 0xffffffffL)
    fun u64(v: Long) = apply { for (s in 56 downTo 0 step 8) write((v ushr s).toInt()) }
    fun bytes(b: ByteArray) = apply { write(b) }
    fun zeros(n: Int) = apply { repeat(n) { write(0) } }
    fun str(s: String) = bytes(s.toByteArray(Charsets.US_ASCII))
    fun box(type: String, body: Bw.() -> Unit) = apply {
        val b = Bw().apply(body)
        u32(b.size() + 8); str(type); b.writeTo(this)
    }
    fun full(type: String, version: Int, flags: Int, body: Bw.() -> Unit) = box(type) { u32((version shl 24) or flags); body() }
    /** Copies up to [len] buffered bytes starting at [from] into [b]. */
    fun drainTo(b: ByteArray, off: Int, len: Int, from: Int): Int {
        val n = minOf(len, count - from)
        System.arraycopy(buf, from, b, off, n)
        return n
    }
}

private val MATRIX = intArrayOf(0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000)

/**
 * Streams a fragmented MP4: ftyp + moov (empty sample tables, mvex/trex), then moof+mdat fragments of at
 * most [FRAG] (a new one at every video keyframe), and on [finish] an mfra index of the keyframe
 * fragments. Nothing is ever rewritten, so it can go straight into the encrypted vault stream and a
 * stream cut anywhere stays playable up to its last complete fragment. tkhd keeps the identity matrix:
 * the display rotation stays the item's stored `rot`. Video times are 90 kHz, audio times in samples.
 */
class Fmp4Writer(private val out: OutputStream, private val video: Video, private val audio: Audio?) {
    class Video(val sps: ByteArray, val pps: ByteArray, val width: Int, val height: Int)
    /** [config] = AudioSpecificConfig. */
    class Audio(val config: ByteArray, val sampleRate: Int, val channels: Int)
    private class Sample(val data: ByteArray, val dts: Long, var duration: Int, val cto: Int, val key: Boolean)
    private class Frag(val offset: Long, val vTime: Long, val aTime: Long, val vKey: Boolean)

    private var pos = 0L
    private var seq = 0
    private val vq = ArrayList<Sample>()
    private val aq = ArrayList<Sample>()
    private var pending: Sample? = null
    private var lastDur = 3000
    private val frags = ArrayList<Frag>()

    init { emit(Bw().apply { ftyp(); moov() }) }

    private fun emit(b: Bw) { b.writeTo(out); pos += b.size() }

    private fun Bw.ftyp() = box("ftyp") { str("isom"); u32(0x200); str("isom"); str("iso6"); str("avc1"); str("mp41") }

    private fun Bw.moov() = box("moov") {
        full("mvhd", 0, 0) {
            u32(0); u32(0); u32(1000); u32(0); u32(0x10000); u16(0x100); zeros(10)
            MATRIX.forEach { u32(it) }; zeros(24); u32(if (audio != null) 3 else 2)
        }
        trak(1, 90000, "vide", video.width, video.height) {
            box("avc1") {
                zeros(6); u16(1); zeros(16); u16(video.width); u16(video.height)
                u32(0x480000); u32(0x480000); u32(0); u16(1); zeros(32); u16(0x18); u16(0xffff)
                box("avcC") {
                    val s = video.sps
                    u8(1); u8(s[1].toInt() and 0xff); u8(s[2].toInt() and 0xff); u8(s[3].toInt() and 0xff)
                    u8(0xff); u8(0xe1); u16(s.size); bytes(s); u8(1); u16(video.pps.size); bytes(video.pps)
                }
            }
        }
        audio?.let { a ->
            trak(2, a.sampleRate, "soun", 0, 0) {
                box("mp4a") {
                    zeros(6); u16(1); zeros(8); u16(a.channels); u16(16); u32(0); u32(a.sampleRate.toLong() shl 16)
                    full("esds", 0, 0) {
                        val c = a.config
                        u8(3); u8(23 + c.size); u16(0); u8(0)
                        u8(4); u8(15 + c.size); u8(0x40); u8(0x15); zeros(3); u32(0); u32(0)
                        u8(5); u8(c.size); bytes(c)
                        u8(6); u8(1); u8(2)
                    }
                }
            }
        }
        box("mvex") {
            for (id in if (audio != null) 1..2 else 1..1) full("trex", 0, 0) { u32(id); u32(1); u32(0); u32(0); u32(0) }
        }
    }

    private fun Bw.trak(id: Int, timescale: Int, handler: String, w: Int, h: Int, entry: Bw.() -> Unit) = box("trak") {
        full("tkhd", 0, 3) {
            u32(0); u32(0); u32(id); u32(0); u32(0); zeros(8); u16(0); u16(0)
            u16(if (handler == "soun") 0x100 else 0); u16(0)
            MATRIX.forEach { u32(it) }; u32(w shl 16); u32(h shl 16)
        }
        box("mdia") {
            full("mdhd", 0, 0) { u32(0); u32(0); u32(timescale); u32(0); u16(0x55c4); u16(0) }
            full("hdlr", 0, 0) { u32(0); str(handler); zeros(12); str(if (handler == "vide") "VideoHandler" else "SoundHandler"); u8(0) }
            box("minf") {
                if (handler == "vide") full("vmhd", 0, 1) { zeros(8) } else full("smhd", 0, 0) { zeros(4) }
                box("dinf") { full("dref", 0, 0) { u32(1); full("url ", 0, 1) {} } }
                box("stbl") {
                    full("stsd", 0, 0) { u32(1); entry() }
                    full("stts", 0, 0) { u32(0) }
                    full("stsc", 0, 0) { u32(0) }
                    full("stsz", 0, 0) { u32(0); u32(0) }
                    full("stco", 0, 0) { u32(0) }
                }
            }
        }
    }

    /** One H.264 access unit, NAL units with 4-byte length prefixes (no SPS/PPS/AUD). [dts] in 90 kHz. */
    fun video(data: ByteArray, dts: Long, cto: Int, key: Boolean) {
        pending?.let { p ->
            val d = dts - p.dts
            p.duration = if (d in 1..90000L) d.toInt() else lastDur
            lastDur = p.duration
            vq += p
            if (key || vq.sumOf { it.duration.toLong() } >= FRAG) flush()
        }
        pending = Sample(data, dts, 0, maxOf(cto, 0), key)
    }

    /** One raw AAC frame (1024 samples); [time] in samples. */
    fun audio(data: ByteArray, time: Long) {
        if (audio == null) return
        aq += Sample(data, time, 1024, 0, true)
        if (aq.size * 1024L >= audio.sampleRate * 2L) flush() // video stalled: do not hold audio back
    }

    /** Writes everything still held and the mfra index. Call once, at the end. */
    fun finish() {
        pending?.let { it.duration = lastDur; vq += it }
        pending = null
        flush()
        val tfra = Bw().apply {
            full("tfra", 1, 0) {
                val keys = frags.filter { it.vTime >= 0 && it.vKey }
                u32(1); u32(0); u32(keys.size)
                keys.forEach { u64(it.vTime); u64(it.offset); u8(1); u8(1); u8(1) }
            }
            if (audio != null) full("tfra", 1, 0) {
                val withAudio = frags.filter { it.aTime >= 0 }
                u32(2); u32(0); u32(withAudio.size)
                withAudio.forEach { u64(it.aTime); u64(it.offset); u8(if (it.vTime >= 0) 2 else 1); u8(1); u8(1) }
            }
        }
        emit(Bw().box("mfra") { tfra.writeTo(this); full("mfro", 0, 0) { u32(tfra.size() + 24) } })
        out.flush()
    }

    private fun flush() {
        if (vq.isEmpty() && aq.isEmpty()) return
        val vBytes = vq.sumOf { it.data.size }
        val aBytes = aq.sumOf { it.data.size }
        fun moof(dataStart: Int) = Bw().box("moof") {
            full("mfhd", 0, 0) { u32(++seq) }
            if (vq.isNotEmpty()) traf(1, vq, dataStart, true)
            if (aq.isNotEmpty()) traf(2, aq, dataStart + vBytes, false)
        }
        val size = moof(0).size(); seq--
        val m = moof(size + 8) // same size, now with the real data offsets
        frags += Frag(pos, vq.firstOrNull()?.dts ?: -1, aq.firstOrNull()?.dts ?: -1, vq.firstOrNull()?.key == true)
        m.u32(8L + vBytes + aBytes); m.str("mdat")
        emit(m)
        for (s in vq) out.write(s.data)
        for (s in aq) out.write(s.data)
        pos += vBytes + aBytes
        vq.clear(); aq.clear()
    }

    private fun Bw.traf(id: Int, q: List<Sample>, dataOffset: Int, isVideo: Boolean) = box("traf") {
        full("tfhd", 0, 0x20000) { u32(id) } // default-base-is-moof
        full("tfdt", 1, 0) { u64(q[0].dts) }
        full("trun", 0, if (isVideo) 0xf01 else 0x301) {
            u32(q.size); u32(dataOffset)
            for (s in q) {
                u32(s.duration); u32(s.data.size)
                if (isVideo) { u32(if (s.key) 0x02000000 else 0x01010000); u32(s.cto) }
            }
        }
    }

    companion object {
        /** Longest fragment, 90 kHz: what a crash can lose on top of the vault's unfinished chunk. */
        const val FRAG = 22500L
    }
}

/**
 * Reads an MPEG-2 TS stream with H.264 video (and optionally AAC/ADTS audio), as Android's MediaRecorder
 * writes it, and yields the same samples as a fragmented MP4 ([Fmp4Writer]). Everything stays in memory.
 * Lenient by default: if the stream cannot be converted, [failed] is set and the output ends cleanly
 * with what was converted so far; if that is nothing (no first fragment within [RAW_LIMIT] bytes, or a
 * failure before it), the TS itself passes through unchanged, as [mime] then says. With [strict] a
 * failure throws instead (sharing must not truncate).
 */
class TsToMp4(src: InputStream, private val strict: Boolean = false) : InputStream() {
    private val src = BufferedInputStream(src, 1 shl 16)
    var failed = false
        private set
    /** The PMT named a stream this class cannot carry over (not H.264 / AAC). */
    var unsupported = false
        private set
    private val outq = Bw()
    private var outPos = 0
    private var done = false
    private val pkt = ByteArray(188)
    private var pmtPid = -1
    private var videoPid = -1
    private var audioPid = -1
    private val pes = HashMap<Int, ByteArrayOutputStream>()

    private var writer: Fmp4Writer? = null
    private var sps: ByteArray? = null
    private var pps: ByteArray? = null
    private var asc: ByteArray? = null
    private var sampleRate = 0
    private var channels = 0
    private var origin = NONE // 90 kHz DTS of the first keyframe
    private var shown = 0L // and its PTS
    private var lastVideo = Long.MIN_VALUE
    private var lastAudio = Long.MIN_VALUE
    private var audioCount = -1L
    private class Ev(val time: Long, val video: Boolean, val data: ByteArray, val cto: Int, val key: Boolean)
    private val early = ArrayList<Ev>()
    /** Lenient mode, until the first fragment: the TS read so far, kept in case it has to pass through as it is. */
    private var raw: Bw? = if (strict) null else Bw()
    private var passthrough = false
    // A TS muxer that writes no DTS (MediaRecorder's) leaves the decode times of reordered (B-) frames to be rebuilt.
    private val ptsHeap = PriorityQueue<Long>()
    private var rebuilt = 0
    private var firstPts = 0L

    override fun read(): Int {
        val b = ByteArray(1)
        return if (read(b, 0, 1) < 0) -1 else b[0].toInt() and 0xff
    }

    override fun read(b: ByteArray, off: Int, len: Int): Int {
        if (len == 0) return 0
        if (!fill()) return -1
        val n = outq.drainTo(b, off, len, outPos)
        outPos += n
        return n
    }

    /** "video/mp4", or "video/mp2t" if the stream passes through unconverted. Reads ahead until that is known. */
    fun mime(): String { fill(); return if (passthrough) "video/mp2t" else "video/mp4" }

    /** Converts until there is output; false at the end. */
    private fun fill(): Boolean {
        while (outPos >= outq.size() && !done) {
            outq.reset(); outPos = 0
            try {
                step()
            } catch (e: IOException) {
                throw e
            } catch (e: RuntimeException) {
                if (strict) throw IOException("This video could not be converted", e)
                if (!toRaw()) {
                    // Ends with the fragments already handed on; a half-built one is dropped.
                    failed = true
                    outq.reset()
                    done = true
                }
            }
        }
        return outPos < outq.size()
    }

    /** Nothing converted yet: from here on the TS passes through as it is. False if that is not possible. */
    private fun toRaw(): Boolean {
        val r = raw ?: return false
        if (writer != null || videoPid < 0) return false
        raw = null; passthrough = true
        early.clear(); pes.clear()
        outq.reset(); outPos = 0
        r.writeTo(outq)
        return true
    }

    override fun close() = src.close()

    /** Reads up to the first PMT (at most [limit] bytes): true if everything in it can be converted. */
    fun probe(limit: Int = 1 shl 20): Boolean {
        var n = 0
        while (videoPid < 0 && !unsupported && n < limit && readPacket()) { n += 188; packet(probeOnly = true) }
        return videoPid >= 0 && !unsupported
    }

    private fun step() {
        if (passthrough) {
            val n = src.read(pkt)
            if (n < 0) done = true else outq.write(pkt, 0, n)
            return
        }
        if (readPacket()) {
            raw?.write(pkt)
            packet(false)
            if (writer != null) raw = null else if ((raw?.size() ?: 0) > RAW_LIMIT) toRaw()
            return
        }
        for (pid in listOf(videoPid, audioPid)) pes.remove(pid)?.let { onPes(pid, it.toByteArray()) }
        if (writer == null && origin != NONE) start()
        if (writer == null && toRaw()) return
        done = true
        val w = writer ?: if (strict) throw IOException("No video in this stream") else { failed = true; return }
        w.finish()
    }

    private fun readPacket(): Boolean {
        var c = src.read()
        while (c >= 0 && c != 0x47) c = src.read() // (re)synchronise
        if (c < 0) return false
        pkt[0] = 0x47
        var n = 1
        while (n < 188) { val r = src.read(pkt, n, 188 - n); if (r < 0) return false; n += r }
        return true
    }

    private fun u(i: Int) = pkt[i].toInt() and 0xff

    private fun packet(probeOnly: Boolean) {
        val pusi = u(1) and 0x40 != 0
        val pid = ((u(1) and 0x1f) shl 8) or u(2)
        val afc = (u(3) shr 4) and 3
        var p = 4
        if (afc and 2 != 0) p += 1 + u(4)
        if (afc and 1 == 0 || p >= 188) return
        when (pid) {
            0 -> if (pusi && pmtPid < 0) section(p) { s, e ->
                for (i in s until e - 3 step 4) if (((u(i) shl 8) or u(i + 1)) != 0) { pmtPid = ((u(i + 2) and 0x1f) shl 8) or u(i + 3); break }
            }
            pmtPid -> if (pusi && videoPid < 0) section(p) { s, e ->
                var i = s + 4 + (((u(s + 2) and 0xf) shl 8) or u(s + 3)) // after PCR PID and program info
                while (i + 5 <= e) {
                    val type = u(i); val esPid = ((u(i + 1) and 0x1f) shl 8) or u(i + 2)
                    when {
                        type == 0x1b && videoPid < 0 -> videoPid = esPid
                        type == 0x0f && audioPid < 0 -> audioPid = esPid
                        else -> unsupported = true
                    }
                    i += 5 + (((u(i + 3) and 0xf) shl 8) or u(i + 4))
                }
                if (videoPid < 0) unsupported = true
            }
            else -> if (!probeOnly && (pid == videoPid || pid == audioPid)) {
                if (pusi) pes.remove(pid)?.let { onPes(pid, it.toByteArray()) }
                val b = if (pusi) ByteArrayOutputStream().also { pes[pid] = it } else pes[pid] ?: return
                b.write(pkt, p, 188 - p)
            }
        }
    }

    /** PSI section whose pointer field is at [p] (MediaRecorder's PAT/PMT fit in one packet): [body] gets the range after the 8-byte header, CRC excluded. */
    private inline fun section(p: Int, body: (Int, Int) -> Unit) {
        val s = p + 1 + u(p)
        if (s + 12 > 188) return
        body(s + 8, minOf(s + 3 + (((u(s + 1) and 0xf) shl 8) or u(s + 2)) - 4, 188))
    }

    private fun ts(b: ByteArray, i: Int): Long =
        (((b[i].toLong() shr 1) and 7) shl 30) or ((b[i + 1].toLong() and 0xff) shl 22) or
            (((b[i + 2].toLong() and 0xff) shr 1) shl 15) or ((b[i + 3].toLong() and 0xff) shl 7) or ((b[i + 4].toLong() and 0xff) shr 1)

    /** 33-bit timestamps wrap after 26.5 h. */
    private fun unwrap(t: Long, ref: Long): Long {
        if (ref == Long.MIN_VALUE) return t
        var v = t + (ref - Math.floorMod(ref, WRAP))
        if (v < ref - WRAP / 2) v += WRAP
        if (v > ref + WRAP / 2) v -= WRAP
        return v
    }

    private fun onPes(pid: Int, b: ByteArray) {
        if (b.size < 9 || b[0].toInt() != 0 || b[1].toInt() != 0 || b[2].toInt() != 1) return
        val flags = b[7].toInt() and 0xff
        val start = 9 + (b[8].toInt() and 0xff)
        if (start > b.size) return
        val pts = if (flags and 0x80 != 0) ts(b, 9) else null
        val dts = if (flags and 0xc0 == 0xc0) ts(b, 14) else null
        if (pid == videoPid) onVideo(b, start, pts, dts) else onAudio(b, start, pts)
    }

    private fun onVideo(b: ByteArray, start: Int, pts0: Long?, dts0: Long?) {
        if (pts0 == null) return
        var dts = if (dts0 != null) unwrap(dts0, lastVideo) else 0L
        val pts = if (dts0 != null) unwrap(pts0, dts) else unwrap(pts0, lastVideo)
        lastVideo = if (dts0 != null) dts else pts
        val out = ByteArrayOutputStream(b.size)
        var key = false
        // Annex B -> 4-byte lengths; parameter sets go to the sample entry, AUDs are dropped.
        var i = start
        var nal = -1
        fun end(e: Int) {
            if (nal < 0) return
            var t = e
            while (t > nal && b[t - 1].toInt() == 0) t--
            if (t <= nal) return
            when (b[nal].toInt() and 0x1f) {
                7 -> if (sps == null) sps = b.copyOfRange(nal, t)
                8 -> if (pps == null) pps = b.copyOfRange(nal, t)
                9 -> {}
                else -> {
                    if (b[nal].toInt() and 0x1f == 5) key = true
                    val n = t - nal
                    out.write(n ushr 24); out.write(n ushr 16); out.write(n ushr 8); out.write(n)
                    out.write(b, nal, n)
                }
            }
        }
        while (i + 2 < b.size) {
            if (b[i].toInt() == 0 && b[i + 1].toInt() == 0 && b[i + 2].toInt() == 1) { end(i); i += 3; nal = i } else i++
        }
        end(b.size)
        if (out.size() == 0) return
        if (origin == NONE && (!key || sps == null || pps == null)) return // a fragment must start with a decodable picture
        if (dts0 == null) dts = rebuildDts(pts)
        if (origin == NONE) { origin = dts; shown = pts }
        ev(Ev(dts, true, out.toByteArray(), (pts - dts).toInt(), key))
    }

    /**
     * Decode time of the next picture from presentation times alone: the [REORDER]-th earlier of the sorted
     * PTS, which rises with every picture and is never after the picture's own PTS as long as no picture is
     * shown more than [REORDER] places before it is decoded. The PTS (what is seen, and when) stay exact.
     */
    private fun rebuildDts(pts: Long): Long {
        if (rebuilt == 0) firstPts = pts
        ptsHeap += pts
        return if (rebuilt++ < REORDER) firstPts - (REORDER - rebuilt + 1) * 3000L else ptsHeap.poll()
    }

    private fun onAudio(b: ByteArray, start: Int, pts0: Long?) {
        var t = pts0?.let { unwrap(it, lastAudio).also { v -> lastAudio = v } }
        var i = start
        while (i + 7 <= b.size) {
            if (b[i].toInt() and 0xff != 0xff || b[i + 1].toInt() and 0xf0 != 0xf0) { i++; continue }
            val len = ((b[i + 3].toInt() and 3) shl 11) or ((b[i + 4].toInt() and 0xff) shl 3) or ((b[i + 5].toInt() and 0xff) shr 5)
            val hdr = if (b[i + 1].toInt() and 1 == 0) 9 else 7
            if (len <= hdr || i + len > b.size) break
            val sfi = (b[i + 2].toInt() shr 2) and 0xf
            val rate = RATES.getOrElse(sfi) { 0 }
            if (rate == 0) break
            if (asc == null) {
                val obj = ((b[i + 2].toInt() shr 6) and 3) + 1
                val ch = ((b[i + 2].toInt() and 1) shl 2) or ((b[i + 3].toInt() shr 6) and 3)
                asc = byteArrayOf(((obj shl 3) or (sfi shr 1)).toByte(), (((sfi and 1) shl 7) or (ch shl 3)).toByte())
                sampleRate = rate; channels = ch
            }
            if (t != null) ev(Ev(t, false, b.copyOfRange(i + hdr, i + len), 0, true))
            t = t?.plus(1024L * 90000 / rate)
            i += len
        }
    }

    private fun ev(e: Ev) {
        val w = writer
        if (w == null) {
            early += e
            val ready = origin != NONE && (audioPid < 0 || asc != null || e.time - origin > 180000)
            if (ready) start()
            return
        }
        if (e.video) w.video(e.data, e.time - origin, e.cto, e.key) else audioOut(w, e)
    }

    private fun audioOut(w: Fmp4Writer, e: Ev) {
        if (audioCount < 0) {
            if (e.time + 45000L * 1024 / sampleRate < shown) return // sound starts with the first picture
            audioCount = maxOf(0, (e.time - origin) * sampleRate / 90000)
        }
        w.audio(e.data, audioCount)
        audioCount += 1024
    }

    private fun start() {
        val s = sps ?: return
        val p = pps ?: return
        val (w, h) = spsSize(s)
        val a = asc?.let { Fmp4Writer.Audio(it, sampleRate, channels) }
        val wr = Fmp4Writer(outq, Fmp4Writer.Video(s, p, w, h), a)
        writer = wr
        early.sortBy { it.time }
        for (e in early) if (e.video) { if (e.time >= origin) wr.video(e.data, e.time - origin, e.cto, e.key) } else if (a != null) audioOut(wr, e)
        early.clear()
    }

    companion object {
        private const val WRAP = 1L shl 33
        private const val NONE = Long.MIN_VALUE
        /** Pictures a decode time may lag its rebuilt position by (covers B-frame pyramids of up to 7). */
        private const val REORDER = 3
        /** Lenient read-ahead before giving up on converting (about 8 s at the camera's highest bit rate). */
        const val RAW_LIMIT = 8 shl 20
        private val RATES = intArrayOf(96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350)

        /** Display width and height from an H.264 SPS NAL unit (with its header byte). */
        fun spsSize(nal: ByteArray): Pair<Int, Int> {
            val raw = ByteArrayOutputStream()
            var zeros = 0
            for (i in 1 until nal.size) {
                val v = nal[i].toInt() and 0xff
                if (zeros >= 2 && v == 3) { zeros = 0; continue } // emulation prevention
                raw.write(v); zeros = if (v == 0) zeros + 1 else 0
            }
            val d = raw.toByteArray()
            var bit = 0
            fun b(): Int = ((d[bit shr 3].toInt() shr (7 - (bit and 7))) and 1).also { bit++ }
            fun bits(n: Int): Int { var v = 0; repeat(n) { v = (v shl 1) or b() }; return v }
            fun ue(): Int { var z = 0; while (b() == 0) z++; return (1 shl z) - 1 + bits(z) }
            fun se(): Int { val k = ue(); return if (k and 1 == 1) (k + 1) / 2 else -(k / 2) }
            val profile = bits(8); bits(16); ue()
            var chroma = 1
            if (profile in intArrayOf(100, 110, 122, 244, 44, 83, 86, 118, 128, 138, 139, 134, 135)) {
                chroma = ue(); if (chroma == 3) b()
                ue(); ue(); b()
                if (b() == 1) for (i in 0 until if (chroma == 3) 12 else 8) if (b() == 1) {
                    var last = 8; var next = 8
                    repeat(if (i < 6) 16 else 64) { if (next != 0) next = (last + se() + 256) % 256; if (next != 0) last = next }
                }
            }
            ue()
            when (ue()) {
                0 -> ue()
                1 -> { b(); se(); se(); repeat(ue()) { se() } }
            }
            ue(); b()
            val wMbs = ue() + 1; val hUnits = ue() + 1
            val frameMbsOnly = b()
            if (frameMbsOnly == 0) b()
            b()
            var cl = 0; var cr = 0; var ct = 0; var cb = 0
            if (b() == 1) { cl = ue(); cr = ue(); ct = ue(); cb = ue() }
            val cx = if (chroma == 1 || chroma == 2) 2 else 1
            val cy = (if (chroma == 1) 2 else 1) * (2 - frameMbsOnly)
            return Pair(wMbs * 16 - (cl + cr) * cx, (2 - frameMbsOnly) * hUnits * 16 - (ct + cb) * cy)
        }
    }
}

/**
 * Read-only view of a fragmented MP4 for Android's MediaPlayer, whose MP4 reader takes the duration of a
 * fragmented file, and seeks in it, only from a `sidx` box in front of the first moof. A file written as a
 * stream (in-app recordings, iPhone recordings) cannot have one, so this view inserts one after moov,
 * built from the trailing mfra index or, without it (a recording cut short by a crash), by walking the
 * fragments; it also ends at the last complete fragment. Anything else passes through unchanged.
 */
class SeekableFmp4(private val size: Long, private val read: (Long, ByteArray, Int, Int) -> Int) {
    private class Layout(val at: Long, val sidx: ByteArray, val end: Long, val indexed: Boolean)
    private class Frag(val has: Boolean, val base: Long?, val dur: Long, val key: Boolean)
    private val layout: Layout? by lazy { try { build() } catch (_: Exception) { null } }
    val virtualSize: Long get() = layout?.let { it.end + it.sidx.size } ?: size
    /** The stored file up to its last complete fragment if it was cut short (no mfra), else all of it. */
    val completeSize: Long get() = layout?.let { if (it.indexed) size else it.end } ?: size

    fun readAt(pos: Long, b: ByteArray, off: Int, len: Int): Int {
        val l = layout ?: return read(pos, b, off, len)
        if (len == 0) return 0
        val total = virtualSize
        var done = 0
        while (done < len && pos + done < total) {
            val p = pos + done
            val want = minOf((len - done).toLong(), total - p).toInt()
            val n = when {
                p < l.at -> read(p, b, off + done, minOf(want.toLong(), l.at - p).toInt())
                p < l.at + l.sidx.size -> {
                    val i = (p - l.at).toInt()
                    minOf(want, l.sidx.size - i).also { System.arraycopy(l.sidx, i, b, off + done, it) }
                }
                else -> read(p - l.sidx.size, b, off + done, want)
            }
            if (n <= 0) break
            done += n
        }
        return if (done == 0) -1 else done
    }

    private fun bytes(pos: Long, n: Int) = ByteArray(n).also { if (n > 0 && read(pos, it, 0, n) != n) throw IOException("Short read") }
    private fun be(b: ByteArray, i: Int, n: Int): Long { var v = 0L; for (k in 0 until n) v = (v shl 8) or (b[i + k].toLong() and 0xff); return v }
    private fun type(b: ByteArray, i: Int) = String(b, i, 4, Charsets.US_ASCII)

    /** Top-level box at [pos]: type and total size; null if its header is not inside [limit]. */
    private fun header(pos: Long, limit: Long): Pair<String, Long>? {
        if (pos + 8 > limit) return null
        val h = bytes(pos, 8)
        var sz = be(h, 0, 4)
        if (sz == 1L) { if (pos + 16 > limit) return null; sz = be(bytes(pos + 8, 8), 0, 8) } else if (sz == 0L) sz = size - pos
        if (sz < 8) throw IOException("Bad box")
        return Pair(type(h, 4), sz)
    }

    private inline fun children(b: ByteArray, from: Int, to: Int, f: (String, Int, Int) -> Unit) {
        var i = from
        while (i + 8 <= to) {
            val sz = be(b, i, 4).toInt()
            if (sz < 8 || i + sz > to) return
            f(type(b, i + 4), i + 8, i + sz)
            i += sz
        }
    }

    private fun build(): Layout? {
        var pos = 0L
        var moov: ByteArray? = null
        var at = -1L
        while (true) {
            val (t, sz) = header(pos, size) ?: return null
            when (t) {
                "moov" -> { if (sz > 8L shl 20) return null; moov = bytes(pos, sz.toInt()); at = pos + sz }
                "sidx", "mdat" -> return null // already indexed, or not fragmented
                "moof" -> break
            }
            pos += sz
        }
        val firstMoof = pos
        val mv = moov ?: return null
        // The track the index is timed by: the first video track, else the first track.
        var track = -1L; var timescale = 0L; var isVideo = false
        val trex = HashMap<Long, LongArray>()
        children(mv, 8, mv.size) { t, s, e ->
            if (t == "trak") {
                var id = -1L; var ts = 0L; var vide = false
                children(mv, s, e) { t2, s2, e2 ->
                    if (t2 == "tkhd") id = be(mv, s2 + if (mv[s2].toInt() == 1) 20 else 12, 4)
                    if (t2 == "mdia") children(mv, s2, e2) { t3, s3, _ ->
                        if (t3 == "mdhd") ts = be(mv, s3 + if (mv[s3].toInt() == 1) 20 else 12, 4)
                        if (t3 == "hdlr") vide = type(mv, s3 + 8) == "vide"
                    }
                }
                if (track < 0 || (vide && !isVideo)) { track = id; timescale = ts; isVideo = vide }
            }
            if (t == "mvex") children(mv, s, e) { t2, s2, _ ->
                if (t2 == "trex") trex[be(mv, s2 + 4, 4)] = longArrayOf(be(mv, s2 + 12, 4), be(mv, s2 + 20, 4))
            }
        }
        if (track < 0 || timescale <= 0) return null
        val defaults = trex[track] ?: longArrayOf(0, 0)

        val starts = ArrayList<LongArray>() // keyframe fragments: [moof offset, time]
        var limit = size
        val tail = if (size - firstMoof >= 16) bytes(size - 16, 16) else null
        if (tail != null && type(tail, 4) == "mfro") {
            val ms = be(tail, 12, 4)
            val m = if (ms in 16..minOf(size - firstMoof, 16L shl 20)) bytes(size - ms, ms.toInt()) else null
            if (m != null && type(m, 4) == "mfra") {
                limit = size - ms
                children(m, 8, m.size) { t, s, e ->
                    if (t == "tfra" && be(m, s + 4, 4) == track) {
                        val w = if (m[s].toInt() == 1) 8 else 4
                        val lens = be(m, s + 8, 4).toInt()
                        val step = 2 * w + ((lens shr 4) and 3) + ((lens shr 2) and 3) + (lens and 3) + 3
                        var i = s + 16
                        repeat(be(m, s + 12, 4).toInt()) {
                            if (i + step <= e) starts += longArrayOf(be(m, i + w, w), be(m, i, w))
                            i += step
                        }
                    }
                }
            }
        }
        for (i in starts.indices) {
            val ok = starts[i][0] in firstMoof until limit && (i == 0 || (starts[i][0] > starts[i - 1][0] && starts[i][1] > starts[i - 1][1]))
            if (!ok) { starts.clear(); break }
        }
        // Walk the fragments the index does not cover (all of them without mfra), from the last indexed one.
        var p = if (starts.isEmpty()) firstMoof else starts.removeAt(starts.size - 1)[0]
        var time = 0L
        var endTime = -1L
        var end = firstMoof
        var frag: Frag? = null
        var fragAt = 0L
        while (true) {
            val (t, sz) = header(p, limit) ?: break
            if (p + sz > limit) break // cut short: ends at the last complete fragment
            if (t == "moof") { if (sz > 1L shl 20) return null; frag = traf(bytes(p, sz.toInt()), track, defaults); fragAt = p }
            if (t == "mdat") frag?.let { f ->
                if (f.has) {
                    val base = f.base ?: time
                    if (f.key) starts += longArrayOf(fragAt, base)
                    time = base + f.dur; endTime = time
                }
                end = p + sz
                frag = null
            }
            p += sz
        }
        if (end <= firstMoof || endTime < 0) return null
        if (starts.isEmpty() || starts[0][0] != firstMoof) {
            if (starts.isNotEmpty() && starts[0][1] <= 0) return null
            starts.add(0, longArrayOf(firstMoof, 0))
        }
        if (starts.size > 0xffff) return null
        val refs = starts.indices.map { i ->
            val next = starts.getOrNull(i + 1)
            val size = (next?.get(0) ?: end) - starts[i][0]
            val dur = (next?.get(1) ?: endTime) - starts[i][1]
            if (size !in 1 until (1L shl 31) || dur !in 1 until (1L shl 32)) return null
            longArrayOf(size, dur)
        }
        val sidx = Bw().full("sidx", 1, 0) {
            u32(track); u32(timescale); u64(starts[0][1]); u64(firstMoof - at); u16(0); u16(refs.size)
            for (r in refs) { u32(r[0]); u32(r[1]); u32(0x90000000L) } // each starts with a sync sample (SAP type 1)
        }.toByteArray()
        return Layout(at, sidx, end, limit < size)
    }

    /** Time, duration and first-sample sync flag of [track] in one moof ([trex] = default duration, flags). */
    private fun traf(m: ByteArray, track: Long, trex: LongArray): Frag {
        var res = Frag(false, null, 0, false)
        children(m, 8, m.size) { t, s, e ->
            if (t != "traf") return@children
            var id = -1L; var dDur = trex[0]; var dFlags = trex[1]
            var base: Long? = null; var dur = 0L; var key: Boolean? = null
            children(m, s, e) { t2, s2, e2 ->
                val f = be(m, s2, 4).toInt() and 0xffffff
                when (t2) {
                    "tfhd" -> {
                        id = be(m, s2 + 4, 4)
                        // An absolute base data offset would point past the inserted sidx: leave such a file as it is.
                        if (f and 1 != 0) throw IOException("Absolute base data offset")
                        var i = s2 + 8
                        if (f and 2 != 0) i += 4
                        if (f and 8 != 0) { dDur = be(m, i, 4); i += 4 }
                        if (f and 0x10 != 0) i += 4
                        if (f and 0x20 != 0) dFlags = be(m, i, 4)
                    }
                    "tfdt" -> base = be(m, s2 + 4, if (m[s2].toInt() == 1) 8 else 4)
                    "trun" -> {
                        val n = be(m, s2 + 4, 4)
                        var i = s2 + 8
                        if (f and 1 != 0) i += 4
                        val first = if (f and 4 != 0) be(m, i, 4).also { i += 4 } else null
                        for (k in 0 until n) {
                            if (i + 4 * Integer.bitCount(f and 0xf00) > e2) throw IOException("Bad trun")
                            var sd = dDur
                            var sf = dFlags
                            if (f and 0x100 != 0) { sd = be(m, i, 4); i += 4 }
                            if (f and 0x200 != 0) i += 4
                            if (f and 0x400 != 0) { sf = be(m, i, 4); i += 4 }
                            if (f and 0x800 != 0) i += 4
                            if (k == 0L && first != null) sf = first
                            dur += sd
                            if (key == null) key = sf and 0x10000 == 0L
                        }
                    }
                }
            }
            if (id == track) res = Frag(true, base, dur, key == true)
        }
        return res
    }
}
