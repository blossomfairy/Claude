package com.privatevault

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.File
import java.io.IOException

/**
 * fixtures: rec.ts = 3 s 200x120 30 fps H.264 Constrained Baseline (keyframe every 30) + mono 44.1 kHz AAC,
 * as MediaRecorder writes it; mute.ts = 1 s 160x96 H.264 High with B-frames, no audio. Both made by ffmpeg.
 */
class Mp4Test {
    private fun res(n: String) = javaClass.getResourceAsStream("/$n")!!.readBytes()
    private fun convert(n: String) = TsToMp4(ByteArrayInputStream(res(n))).use { it.readBytes() }

    private class B(val type: String, val start: Int, val end: Int, val body: Int)
    private fun be(b: ByteArray, i: Int, n: Int): Long { var v = 0L; for (k in 0 until n) v = (v shl 8) or (b[i + k].toLong() and 0xff); return v }
    private fun boxes(b: ByteArray, from: Int = 0, to: Int = b.size): List<B> {
        val out = ArrayList<B>(); var i = from
        while (i < to) {
            val sz = be(b, i, 4).toInt()
            assertTrue("box size at $i", sz >= 8 && i + sz <= to)
            out += B(String(b, i + 4, 4, Charsets.US_ASCII), i, i + sz, i + 8); i += sz
        }
        return out
    }
    private fun kids(b: ByteArray, x: B, skip: Int = 0) = boxes(b, x.body + skip, x.end)
    private fun find(b: ByteArray, x: B, vararg path: String): B? {
        var cur = x
        for (t in path) cur = kids(b, cur, if (cur.type == "stsd") 8 else if (cur.type in setOf("avc1")) 78 else if (cur.type == "mp4a") 28 else 0)
            .firstOrNull { it.type == t } ?: return null
        return cur
    }

    /** Per track: (sample count, total duration, first-sample-of-fragment key flags, cto values). */
    private class Track(var n: Int = 0, var dur: Long = 0, val keys: MutableList<Boolean> = ArrayList(), val cto: MutableList<Long> = ArrayList(), val tfdt: MutableList<Long> = ArrayList())
    private fun tracks(b: ByteArray): Map<Long, Track> {
        val m = HashMap<Long, Track>()
        for (moof in boxes(b).filter { it.type == "moof" }) for (traf in kids(b, moof).filter { it.type == "traf" }) {
            val k = kids(b, traf)
            val id = be(b, k.first { it.type == "tfhd" }.body + 4, 4)
            val t = m.getOrPut(id) { Track() }
            val tfdt = k.first { it.type == "tfdt" }
            t.tfdt += be(b, tfdt.body + 4, 8)
            assertEquals("tfdt continues where the last fragment ended", t.tfdt.first() + t.dur, t.tfdt.last())
            val trun = k.first { it.type == "trun" }
            val f = be(b, trun.body, 4).toInt() and 0xffffff
            val n = be(b, trun.body + 4, 4).toInt()
            var i = trun.body + 12
            val data = moof.start + be(b, trun.body + 8, 4).toInt()
            var dataEnd = data
            repeat(n) { s ->
                t.dur += be(b, i, 4); dataEnd += be(b, i + 4, 4).toInt(); i += 8
                if (f and 0x400 != 0) { if (s == 0) t.keys += be(b, i, 4) == 0x02000000L; i += 4 }
                if (f and 0x800 != 0) { t.cto += be(b, i, 4); i += 4 }
            }
            val mdat = boxes(b).first { it.start == moof.end }
            assertEquals("mdat", mdat.type)
            assertTrue("samples inside mdat", data >= mdat.body && dataEnd <= mdat.end)
            t.n += n
        }
        return m
    }

    @Test fun recordingBecomesFragmentedMp4() {
        val b = convert("rec.ts")
        val top = boxes(b)
        assertEquals(listOf("ftyp", "moov"), top.take(2).map { it.type })
        assertEquals("mfra", top.last().type)
        assertTrue(top.drop(2).dropLast(1).map { it.type }.chunked(2).all { it == listOf("moof", "mdat") })
        val moov = top[1]
        val traks = kids(b, moov).filter { it.type == "trak" }
        assertEquals(2, traks.size)
        assertEquals(2, kids(b, find(b, moov, "mvex")!!).count { it.type == "trex" })
        val tkhd = find(b, traks[0], "tkhd")!!
        assertEquals(200L shl 16, be(b, tkhd.end - 8, 4))
        assertEquals(120L shl 16, be(b, tkhd.end - 4, 4))
        // Identity matrix: the display rotation stays the item's stored rot.
        assertEquals(listOf(0x10000L, 0, 0, 0, 0x10000L, 0, 0, 0, 0x40000000L), (0 until 9).map { be(b, tkhd.end - 44 + it * 4, 4) })
        val avcC = find(b, traks[0], "mdia", "minf", "stbl", "stsd", "avc1", "avcC")!!
        assertEquals(0x67, b[avcC.body + 8].toInt() and 0xff) // SPS NAL header
        val esds = find(b, traks[1], "mdia", "minf", "stbl", "stsd", "mp4a", "esds")!!
        // AudioSpecificConfig: AAC LC, 44.1 kHz, mono.
        assertArrayEquals(byteArrayOf(0x12, 0x08), b.copyOfRange(esds.body + 4 + 22, esds.body + 4 + 24))

        val t = tracks(b)
        assertEquals(90, t[1]!!.n)
        assertEquals(90 * 3000L, t[1]!!.dur)
        assertTrue("first video fragment starts with a keyframe", t[1]!!.keys.first())
        assertEquals(3, t[1]!!.keys.count { it })
        assertTrue("fragments of about 250 ms", t[1]!!.tfdt.zipWithNext().all { (a, c) -> c - a <= Fmp4Writer.FRAG + 3000 })
        assertTrue("audio frames before the first picture are dropped", t[2]!!.n in 125..130)
        assertEquals(t[2]!!.n * 1024L, t[2]!!.dur)
        val shown = videoTimes(b).first().second * 44100 / 90000
        assertTrue("audio starts with the picture", t[2]!!.tfdt.first() - shown in -512 until 512)
        save(b, "android-fmp4-sample.mp4")
    }

    @Test fun bFramesWithoutAudio() {
        val b = convert("mute.ts")
        val moov = boxes(b)[1]
        assertEquals(1, kids(b, moov).count { it.type == "trak" })
        val t = tracks(b)[1]!!
        assertEquals(30, t.n)
        assertTrue("composition offsets carried over", t.cto.any { it > 0 })
        val tkhd = find(b, kids(b, moov).first { it.type == "trak" }, "tkhd")!!
        assertEquals(160L shl 16, be(b, tkhd.end - 8, 4))
        assertEquals(96L shl 16, be(b, tkhd.end - 4, 4))
    }

    /** Per video sample in decode order: (decode time, presentation time). */
    private fun videoTimes(b: ByteArray): List<Pair<Long, Long>> {
        val out = ArrayList<Pair<Long, Long>>()
        for (moof in boxes(b).filter { it.type == "moof" }) for (traf in kids(b, moof).filter { it.type == "traf" }) {
            val k = kids(b, traf)
            if (be(b, k.first { it.type == "tfhd" }.body + 4, 4) != 1L) continue
            var t = be(b, k.first { it.type == "tfdt" }.body + 4, 8)
            val trun = k.first { it.type == "trun" }
            var i = trun.body + 12
            repeat(be(b, trun.body + 4, 4).toInt()) { out += Pair(t, t + be(b, i + 12, 4)); t += be(b, i, 4); i += 16 }
        }
        return out
    }

    /** Offsets of the TS packets that start a video PES. */
    private fun videoPesStarts(ts: ByteArray) = (ts.indices step 188).mapNotNull { i ->
        var o = i + 4
        if ((ts[i + 3].toInt() shr 4) and 2 != 0) o += 1 + (ts[o].toInt() and 0xff)
        if (ts[i + 1].toInt() and 0x40 != 0 && ts[o].toInt() == 0 && ts[o + 1].toInt() == 0 && ts[o + 2].toInt() == 1 && ts[o + 3].toInt() and 0xf0 == 0xe0) o else null
    }

    /** mute.ts as MediaRecorder's TS muxer writes it: a PTS but no DTS, B-frames included (DTS bytes become stuffing). */
    private fun muteWithoutDts(): ByteArray {
        val ts = res("mute.ts")
        val starts = videoPesStarts(ts)
        assertEquals(30, starts.size)
        for (o in starts) { assertEquals(0xc0, ts[o + 7].toInt() and 0xff); ts[o + 7] = 0x80.toByte(); for (j in 14 until 19) ts[o + j] = 0xff.toByte() }
        return ts
    }

    @Test fun bFramesWithoutDts() {
        val withDts = videoTimes(convert("mute.ts"))
        val v = videoTimes(TsToMp4(ByteArrayInputStream(muteWithoutDts())).use { it.readBytes() })
        assertEquals(30, v.size)
        assertTrue("decode times rise", v.zipWithNext().all { (a, c) -> c.first > a.first })
        assertTrue("decoded before shown", v.all { it.second >= it.first })
        val shift = v[0].second - withDts[0].second
        assertEquals("same pictures at the same times, in the same order", withDts.map { it.second + shift }, v.map { it.second })
    }

    /** A recording that cannot be converted from its start is stored as the TS it is, as before MP4. */
    @Test fun unconvertibleRecordingPassesThroughAsTs() {
        val rec = res("rec.ts")
        val videoPid = rec.let { ts -> videoPesStarts(ts).first().let { o -> val i = o - o % 188; ((ts[i + 1].toInt() and 0x1f) shl 8) or (ts[i + 2].toInt() and 0xff) } }
        // No pictures at all (only PAT, PMT and sound), and an SPS this class cannot read.
        val noVideo = (rec.indices step 188).filter { i -> (((rec[i + 1].toInt() and 0x1f) shl 8) or (rec[i + 2].toInt() and 0xff)) != videoPid }
            .flatMap { rec.copyOfRange(it, it + 188).asList() }.toByteArray()
        val badSps = rec.copyOf().also { ts ->
            var n = 0
            for (i in 0 until ts.size - 4) if (ts[i].toInt() == 0 && ts[i + 1].toInt() == 0 && ts[i + 2].toInt() == 1 && ts[i + 3].toInt() == 0x67) {
                var j = i + 4
                while (!(ts[j].toInt() == 0 && ts[j + 1].toInt() == 0 && (ts[j + 2].toInt() == 1 || ts[j + 2].toInt() == 0 && ts[j + 3].toInt() == 1))) ts[j++] = 0
                n++
            }
            assertTrue(n > 0)
        }
        // Never a keyframe within the read-ahead limit.
        val long = ByteArray(TsToMp4.RAW_LIMIT + noVideo.size * 2).also { for (i in it.indices step noVideo.size) System.arraycopy(noVideo, 0, it, i, minOf(noVideo.size, it.size - i)) }
        for (ts in listOf(noVideo, badSps, long)) {
            val src = ByteArrayInputStream(ts)
            val c = TsToMp4(src)
            assertEquals("video/mp2t", c.mime())
            if (ts === long) assertTrue("decided before the end", src.available() > 0)
            assertArrayEquals(ts, c.readBytes())
            assertFalse(c.failed)
            try {
                TsToMp4(ByteArrayInputStream(ts), strict = true).readBytes()
                throw AssertionError("strict conversion must fail")
            } catch (_: IOException) {}
        }
        val ok = TsToMp4(ByteArrayInputStream(rec))
        assertEquals("video/mp4", ok.mime())
        assertArrayEquals(convert("rec.ts"), ok.readBytes())
    }

    @Test fun probeAndGarbage() {
        assertTrue(TsToMp4(ByteArrayInputStream(res("rec.ts"))).probe())
        assertFalse(TsToMp4(ByteArrayInputStream(ByteArray(5000) { 0x47 })).probe())
        val bad = TsToMp4(ByteArrayInputStream(ByteArray(20000) { (it * 7919).toByte() }))
        assertEquals(0, bad.readBytes().size)
        assertTrue(bad.failed)
        try {
            TsToMp4(ByteArrayInputStream(ByteArray(2000)), strict = true).readBytes()
            throw AssertionError("strict conversion of nothing must fail")
        } catch (_: IOException) {}
    }

    private fun view(b: ByteArray): Pair<SeekableFmp4, ByteArray> {
        val v = SeekableFmp4(b.size.toLong()) { p, buf, o, n ->
            if (p >= b.size) -1 else minOf(n.toLong(), b.size - p).toInt().also { System.arraycopy(b, p.toInt(), buf, o, it) }
        }
        val out = ByteArray(v.virtualSize.toInt())
        var p = 0
        while (p < out.size) { val n = v.readAt(p.toLong(), out, p, minOf(777, out.size - p)); assertTrue(n > 0); p += n }
        assertEquals(-1, v.readAt(out.size.toLong(), ByteArray(4), 0, 4))
        return Pair(v, out)
    }

    /** sidx after moov whose subsegments cover the moofs exactly and add up to the whole video. */
    private fun checkSidx(v: ByteArray, end: Int) {
        val top = boxes(v)
        assertEquals(listOf("ftyp", "moov", "sidx", "moof"), top.take(4).map { it.type })
        val s = top[2]
        val count = be(v, s.body + 30, 2).toInt()
        var off = s.end.toLong(); var dur = 0L
        val moofs = top.filter { it.type == "moof" }.map { it.start.toLong() }.toSet()
        for (i in 0 until count) {
            assertTrue("subsegment $i starts at a moof", off in moofs)
            off += be(v, s.body + 32 + i * 12, 4); dur += be(v, s.body + 36 + i * 12, 4)
        }
        assertEquals(v.size.toLong(), off)
        assertEquals(end + s.end - s.start, v.size)
        assertEquals("sidx duration = video up to the last complete fragment", tracks(v)[1]!!.dur, dur)
        assertTrue(dur <= 90 * 3000L)
    }

    @Test fun viewerIndexFromMfraFromWalkAndCut() {
        val b = convert("rec.ts")
        val mfra = boxes(b).last()
        // With mfra (normal end).
        val (s1, v1) = view(b)
        assertEquals(b.size.toLong(), s1.completeSize)
        checkSidx(v1, mfra.start)
        assertEquals(90 * 3000L, tracks(v1)[1]!!.dur)
        // Without mfra (recording cut by a crash exactly after a fragment).
        val noTail = b.copyOf(mfra.start)
        val (_, v2) = view(noTail)
        checkSidx(v2, noTail.size)
        assertArrayEquals(v1, v2)
        // Cut inside the last fragment: the view ends at the last complete one.
        val lastMoof = boxes(noTail).last { it.type == "moof" }
        val torn = noTail.copyOf(lastMoof.start + 200)
        val (s3, v3) = view(torn)
        assertEquals("a share leaves out the torn fragment", lastMoof.start.toLong(), s3.completeSize)
        checkSidx(v3, lastMoof.start)
        save(v1, "android-fmp4-sidx-view.mp4"); save(torn, "android-fmp4-torn.mp4"); save(v3, "android-fmp4-torn-view.mp4")
        // Not a fragmented MP4: unchanged.
        val ts = res("rec.ts")
        val (pv, same) = view(ts)
        assertEquals(ts.size.toLong(), pv.virtualSize)
        assertArrayEquals(ts, same)
    }

    @Test fun ffmpegDecodesWithoutErrors() {
        val ff = File("/usr/bin/ffmpeg"); val probe = File("/usr/bin/ffprobe")
        assumeTrue("ffmpeg is not installed", ff.canExecute() && probe.canExecute())
        fun run(vararg a: String): Pair<Int, String> {
            val p = ProcessBuilder(*a).redirectErrorStream(true).start()
            val out = p.inputStream.readBytes().toString(Charsets.UTF_8)
            return Pair(p.waitFor(), out)
        }
        val b = convert("rec.ts")
        val (_, v) = view(b)
        // ffmpeg's own fragmenting writes absolute base data offsets (tfhd flag 1): the viewer must pass such a file through.
        val src = File.createTempFile("fmp4", "rec.mp4").apply { deleteOnExit(); writeBytes(b) }
        val abs = File.createTempFile("fmp4", "abs.mp4").apply { deleteOnExit() }
        assertEquals(0, run(ff.path, "-v", "error", "-y", "-i", src.path, "-c", "copy", "-movflags", "frag_keyframe+empty_moov", abs.path).first)
        val a = abs.readBytes()
        val tfhd = find(a, boxes(a).first { it.type == "moof" }, "traf", "tfhd")!!
        assertTrue("absolute base data offset", be(a, tfhd.body, 4) and 1 != 0L)
        val (pa, va) = view(a)
        assertEquals(a.size.toLong(), pa.virtualSize)
        assertArrayEquals(a, va)
        val muteNoDts = TsToMp4(ByteArrayInputStream(muteWithoutDts())).use { it.readBytes() }
        for ((name, data) in listOf("rec.mp4" to b, "rec-view.mp4" to v, "mute.mp4" to convert("mute.ts"), "mute-nodts.mp4" to muteNoDts, "abs-view.mp4" to va)) {
            val f = File.createTempFile("fmp4", name).apply { deleteOnExit(); writeBytes(data) }
            val (code, err) = run(ff.path, "-v", "error", "-i", f.path, "-f", "null", "-")
            assertEquals("ffmpeg on $name said: $err", Pair(0, ""), Pair(code, err.trim()))
            val (c2, frames) = run(probe.path, "-v", "error", "-count_frames", "-show_entries", "stream=codec_name,nb_read_frames", "-of", "csv=p=0", f.path)
            assertEquals(0, c2)
            val expect = if (name.startsWith("mute")) "h264,30" else "h264,90\naac,${tracks(b)[2]!!.n}"
            assertEquals(name, expect, frames.trim())
        }
    }

    private fun save(b: ByteArray, name: String) {
        val d = File("build/fmp4-test").apply { mkdirs() }
        File(d, name).writeBytes(b)
    }
}
