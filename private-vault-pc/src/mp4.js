'use strict';
// Streaming fix-up for MediaRecorder's fragmented MP4. No Electron imports.
// Chromium writes ftyp, moov, then moof+mdat pairs. Its moov already holds durations covering the first fragment
// only (tkhd at the movie timescale, mdhd at the media timescale, so they also disagree) and no mehd. A player
// that trusts them shows a clip of about a second. This filter zeroes the mvhd, tkhd and mdhd durations in place,
// as the iPhone app's own init segment has them, so every player takes the length from the fragments. Sizes and
// offsets never change. Anything unexpected (no ftyp/moov at the start, a box that does not parse, a header bigger
// than the limit) turns the filter into a pass-through: the file is stored exactly as it arrived.

const HEAD_LIMIT = 1024 * 1024;
const CONTAINERS = new Set(['moov', 'trak', 'mdia']);
// duration field offset from the box start for version 0 / version 1 (FullBox: 8 header + 4 version/flags)
const DUR = { mvhd: [24, 32], tkhd: [28, 36], mdhd: [24, 32] };

/** Zeroes the durations inside b[start, end). Returns false (b untouched) if any box there does not parse. */
function zeroDurations(b, start, end) {
  const edits = [];
  const walk = (p, e) => {
    while (p < e) {
      if (p + 8 > e) return false;
      const size = b.readUInt32BE(p);
      const type = b.toString('latin1', p + 4, p + 8);
      if (size < 8 || p + size > e) return false;
      if (CONTAINERS.has(type)) { if (!walk(p + 8, p + size)) return false; }
      else if (DUR[type]) {
        const v = b[p + 8];
        if (v > 1) return false;
        const off = DUR[type][v];
        if (off + (v ? 8 : 4) > size) return false;
        edits.push([p + off, v ? 8 : 4]);
      }
      p += size;
    }
    return true;
  };
  if (!walk(start, end)) return false;
  for (const [o, n] of edits) b.fill(0, o, o + n);
  return true;
}

class Mp4Fixer {
  constructor() { this.head = Buffer.alloc(0); this.pass = false; }

  /** Takes the next piece of the recording; returns the bytes to store now (maybe empty). */
  push(buf) {
    if (this.pass) return buf;
    this.head = Buffer.concat([this.head, buf]);
    let p = 0;
    for (const want of ['ftyp', 'moov']) {
      if (p + 8 > this.head.length) return this.wait();
      const size = this.head.readUInt32BE(p);
      if (this.head.toString('latin1', p + 4, p + 8) !== want || size < 8) return this.done();
      if (p + size > this.head.length) return this.wait();
      if (want === 'moov') zeroDurations(this.head, p + 8, p + size);
      p += size;
    }
    return this.done();
  }

  wait() { return this.head.length > HEAD_LIMIT ? this.done() : Buffer.alloc(0); }
  done() { this.pass = true; const out = this.head; this.head = Buffer.alloc(0); return out; }
  /** The stream ended: returns whatever is still held back (stored unchanged). */
  end() { return this.done(); }
}

module.exports = { Mp4Fixer, zeroDurations };
