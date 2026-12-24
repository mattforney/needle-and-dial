// SPDX-License-Identifier: MPL-2.0
// Made-up MP3s for the tests of a stretch loaded by its bytes (src/page/08-bytes.js): silence, each frame with its number
// in it, so a test can tell which it was given.
'use strict';

// An MP3 of so many seconds, a frame at a time: the bitrates it takes in turn (their numbers in the header), MPEG 1 at
// 44,100 Hz or MPEG 2 at 22,050, its number in each frame's sound; a tag for its first frame; bytes that are no sound at at.
// late: the bitrates of its second half, and a tag without its hundred marks (toc: false), so that a browser that seeks to a
// second goes by the file's size alone, and lands seconds away.
const LOW = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], HALF = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160];
function made(secs, { rates, late = rates, half, tag, toc = true, junk, id3 }) {
  const hz = half ? 22050 : 44100, long = (half ? 576 : 1152) / hz, frames = Math.floor(secs / long), out = [], at = [];
  const frame = (r, pad) => { const b = Buffer.alloc(Math.floor((half ? 72 : 144) * (half ? HALF : LOW)[r] * 1000 / hz) + pad); b[0] = 0xff; b[1] = half ? 0xf3 : 0xfb; b[2] = (r << 4) | (pad << 1); b[3] = 0xc0; return b; };
  let p = 0; const put = (b) => { out.push(b); p += b.length; };
  if (id3) { const b = Buffer.alloc(10 + 3000, 1); b.write('ID3'); b[5] = 0; b[6] = 0; b[7] = 0; b[8] = 23; b[9] = 56; put(b); }
  const head = p; if (tag) put(frame(tag === 'Xing' ? 9 : rates[0], 0));
  for (let i = 0, x = 7; i < frames; i++) {
    if (junk && i === junk) put(Buffer.alloc(5000, 0xff));
    x = (x * 1103515245 + 12345) % 2147483648;
    const now = i < frames / 2 ? rates : late, b = frame(now[x % now.length], i % 3 ? 0 : 1); // each frame's number, in five sevenths of a byte
    for (let k = 0; k < 5; k++) b[24 + k] = Math.floor(i / 128 ** k) % 128;
    at.push(p); put(b);
  }
  const all = Buffer.concat(out);
  if (tag) { // the tag, a hundred marks to the nearest 256th of the file
    const u = head + (half ? 13 : 21); all.write(tag, u); all.writeUInt32BE(toc ? 7 : 3, u + 4); all.writeUInt32BE(frames, u + 8); all.writeUInt32BE(all.length - head, u + 12);
    if (toc) for (let k = 0; k < 100; k++) all[u + 16 + k] = Math.min(255, Math.floor((at[Math.floor(frames * k / 100)] - head) / (all.length - head) * 256));
  }
  return { all, at, long, secs: frames * long };
}
const numbered = (b, p) => [0, 1, 2, 3, 4].reduce((n, k) => n + b[p + 24 + k] * 128 ** k, 0);
// A stretch's marks from second a to second b, as the catalog gives them (by: tools/mp3_marks.py by_bytes).
function byOf(f, a, b) {
  const nearest = (x) => (x % 1 === 0.5 ? 2 * Math.round(x / 2) : Math.round(x)); // a half to the even one, as Python has it
  const mark = (k) => (k * 30 >= f.secs - f.long ? f.all.length : f.at[nearest(k * 30 / f.long)]), n = Math.floor(Math.max(0, a - 0.3) / 30), by = [n, mark(n)];
  for (let k = n; k * 30 < Math.min(b, f.secs); k++) by.push(mark(k + 1) - mark(k));
  return by;
}
module.exports = { made, numbered, byOf };
