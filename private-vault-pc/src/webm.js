'use strict';
// Streaming WebM fix-up for MediaRecorder output. No Electron imports.
// MediaRecorder writes a live WebM: Segment and Clusters of unknown size, no Duration, no Cues. Chromium then
// reports duration = Infinity and an empty seekable range, so the player cannot seek. This filter inserts a
// Duration element (placeholder 0) into the Segment Info as the bytes stream through, and scans cluster and
// block timecodes to learn the real duration. After the stream ends, the caller writes `duration()` into the
// 8 bytes at `durationOffset` of the output (which is always inside the first 1 MiB).
// Anything unexpected (a SeekHead whose offsets would shift, a Duration already present, a header bigger than
// the limit) turns the filter into a pass-through: the file is stored unchanged, just without a duration.

const ID = { EBML: 0x1a45dfa3, Segment: 0x18538067, Info: 0x1549a966, SeekHead: 0x114d9b74, TimecodeScale: 0x2ad7b1,
  Duration: 0x4489, Cluster: 0x1f43b675, Timecode: 0xe7, SimpleBlock: 0xa3, BlockGroup: 0xa0, Block: 0xa1 };
const HEAD_LIMIT = 256 * 1024;

/** Reads an EBML variable-length integer at p. Returns { len, value, unknown } or null if more bytes are needed. */
function vint(b, p, keepMarker) {
  if (p >= b.length) return null;
  const first = b[p];
  if (first === 0) return { len: 0 }; // invalid (longer than 8 bytes)
  let len = 1;
  while (!(first & (0x80 >> (len - 1)))) len++;
  if (p + len > b.length) return null;
  let value = keepMarker ? first : first & (0xff >> len);
  let allOnes = value === (0xff >> len);
  for (let i = 1; i < len; i++) { value = value * 256 + b[p + i]; if (b[p + i] !== 0xff) allOnes = false; }
  return { len, value, unknown: !keepMarker && allOnes };
}
function readHeader(b, p) {
  const id = vint(b, p, true);
  if (!id) return null;
  if (!id.len) return { bad: true };
  const size = vint(b, p + id.len, false);
  if (!size) return null;
  if (!size.len) return { bad: true };
  return { id: id.value, size: size.unknown ? -1 : size.value, hlen: id.len + size.len };
}
function readUint(b) { let v = 0; for (const x of b) v = v * 256 + x; return v; }
function sizeVint8(n) { const out = Buffer.alloc(8); out[0] = 0x01; let v = n; for (let i = 7; i >= 1; i--) { out[i] = v % 256; v = Math.floor(v / 256); } return out; }

class WebmFixer {
  constructor() {
    this.phase = 'head';      // head -> scan | pass
    this.head = Buffer.alloc(0);
    this.out = 0;             // bytes emitted so far
    this.durationOffset = null;
    this.timecodeScale = 1000000;
    // scanner state (works across arbitrary chunk boundaries)
    this.buf = Buffer.alloc(0);
    this.skip = 0;
    this.clusterTc = 0;
    this.maxTc = -1;
    this.firstTc = null;
  }

  /** Feed input bytes; returns the bytes to store (possibly empty). */
  push(chunk) {
    let outBuf;
    if (this.phase === 'head') {
      this.head = Buffer.concat([this.head, chunk]);
      outBuf = this.tryHead(false);
    } else {
      if (this.phase === 'scan') this.scan(chunk);
      outBuf = chunk;
    }
    this.out += outBuf.length;
    return outBuf;
  }

  /** End of input: returns whatever is still held back. */
  end() {
    if (this.phase !== 'head') return Buffer.alloc(0);
    const rest = this.tryHead(true);
    this.out += rest.length;
    return rest;
  }

  giveUp() {
    this.phase = 'pass';
    const h = this.head;
    this.head = Buffer.alloc(0);
    return h;
  }

  tryHead(final) {
    const b = this.head;
    const more = () => (final || b.length > HEAD_LIMIT ? this.giveUp() : Buffer.alloc(0));
    const ebml = readHeader(b, 0);
    if (!ebml) return more();
    if (ebml.bad || ebml.id !== ID.EBML || ebml.size < 0) return this.giveUp();
    let p = ebml.hlen + ebml.size;
    const seg = readHeader(b, p);
    if (!seg) return more();
    if (seg.bad || seg.id !== ID.Segment) return this.giveUp();
    p += seg.hlen;
    for (;;) {
      const h = readHeader(b, p);
      if (!h) return more();
      if (h.bad || h.size < 0 || h.id === ID.SeekHead || h.id === ID.Cluster) return this.giveUp(); // offsets would move / no Info first
      if (p + h.hlen + h.size > b.length) return more();
      if (h.id !== ID.Info) { p += h.hlen + h.size; continue; }
      // parse Info children
      const body = b.subarray(p + h.hlen, p + h.hlen + h.size);
      for (let q = 0; q < body.length;) {
        const c = readHeader(body, q);
        if (!c || c.bad || c.size < 0 || q + c.hlen + c.size > body.length) return this.giveUp();
        if (c.id === ID.Duration) return this.giveUp(); // already has one
        if (c.id === ID.TimecodeScale) this.timecodeScale = readUint(body.subarray(q + c.hlen, q + c.hlen + c.size)) || 1000000;
        q += c.hlen + c.size;
      }
      const dur = Buffer.from([0x44, 0x89, 0x88, 0, 0, 0, 0, 0, 0, 0, 0]); // Duration, float64, placeholder 0
      const newInfo = Buffer.concat([b.subarray(p, p + vint(b, p, true).len), sizeVint8(h.size + dur.length), body, dur]);
      const before = b.subarray(0, p);
      const after = b.subarray(p + h.hlen + h.size);
      this.durationOffset = this.out + before.length + newInfo.length - 8;
      this.head = Buffer.alloc(0);
      this.phase = 'scan';
      this.scan(after);
      return Buffer.concat([before, newInfo, after]);
    }
  }

  // Flat scan of everything after Info: enters Segment/Cluster/BlockGroup, reads Cluster Timecode and the
  // relative timecode of each (Simple)Block, skips all other elements by size.
  scan(chunk) {
    let c = chunk;
    if (this.skip) {
      const n = Math.min(this.skip, c.length);
      this.skip -= n;
      c = c.subarray(n);
      if (!c.length) return;
    }
    let b = this.buf.length ? Buffer.concat([this.buf, c]) : c;
    let p = 0;
    for (;;) {
      const h = readHeader(b, p);
      if (!h) break;
      if (h.bad) { this.phase = 'pass'; this.buf = Buffer.alloc(0); return; }
      if (h.id === ID.Segment || h.id === ID.Cluster || h.id === ID.BlockGroup) { p += h.hlen; continue; }
      if (h.size < 0) { this.phase = 'pass'; this.buf = Buffer.alloc(0); return; } // unknown size on a leaf: stop scanning, keep the data
      if (h.id === ID.Timecode || h.id === ID.SimpleBlock || h.id === ID.Block) {
        const need = h.id === ID.Timecode ? h.size : Math.min(h.size, 11);
        if (p + h.hlen + need > b.length) break; // wait for more
        const d = b.subarray(p + h.hlen, p + h.hlen + need);
        if (h.id === ID.Timecode) this.clusterTc = readUint(d);
        else {
          const track = vint(d, 0, false);
          if (track && track.len && d.length >= track.len + 2) {
            const tc = this.clusterTc + d.readInt16BE(track.len);
            if (this.firstTc === null) this.firstTc = tc;
            if (tc > this.maxTc) this.maxTc = tc;
          }
        }
      }
      const total = h.hlen + h.size;
      if (p + total <= b.length) { p += total; continue; }
      this.skip = p + total - b.length;
      p = b.length;
      break;
    }
    this.buf = Buffer.from(b.subarray(p));
    if (this.buf.length > 64) { this.phase = 'pass'; this.buf = Buffer.alloc(0); } // headers are tiny; something is off
  }

  /** Duration in TimecodeScale units (milliseconds for MediaRecorder), or null if unknown. */
  duration(fallbackMs) {
    if (this.maxTc >= 0) {
      const frame = 33 * 1000000 / this.timecodeScale; // about one frame, so the last frame is inside the duration
      return Math.max(0, this.maxTc - Math.min(this.firstTc || 0, 0)) + frame;
    }
    if (Number.isFinite(fallbackMs) && fallbackMs > 0) return fallbackMs * 1000000 / this.timecodeScale;
    return null;
  }
}

module.exports = { WebmFixer, readHeader, vint, ID };
