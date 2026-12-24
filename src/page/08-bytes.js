// src/page/08-bytes.js, part of the page's own script (audit M9): a stretch of a recording, loaded by its bytes.
// SPDX-License-Identifier: MPL-2.0
/* 840's shows stop for the station's own breaks and go on after them, so its recordings start at a second in their middle
   many times a day. A browser finds that second in an MP3 by a rough table at its head, or by its size, and in many of
   these recordings lands seconds off, up to a minute, without knowing it: shows came back in the middle of a sentence, or
   of a commercial (Matt's notes on KOTW's clips, 23 Dec 2026). So the catalog says which byte each half minute of such a
   stretch starts at (by, from tools/mp3_marks.py). The page asks the Archive for the stretch's own bytes during the break
   before it, finds the frame its second is in, and plays them from there to its last, as a file of their own: on its
   second in every browser, with nothing after its end. Tuned in to partway, it starts once enough has come to last until
   the rest has. What can't be had this way plays from the recording itself, as other stations' do.
   What's above the line below is the loading alone, and KOTW's page of clips has it too (research/kotw/clips.py). */
const MARK = 30; // seconds between two marks
const SLACK = 2048; // bytes asked for either side: an even recording's marks are within a frame of the true ones
const KBPS = [[0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]]; // MPEG 1's, and MPEG 2's and 2.5's
// The frame of an MP3 whose header is at byte p of b: how many bytes it has, and how long it lasts; or null.
function mp3Frame(b, p) {
  if (p < 0 || p + 4 > b.length || b[p] !== 0xff || (b[p + 1] & 0xe6) !== 0xe2) return null;
  const v = (b[p + 1] >> 3) & 3, k = b[p + 2] >> 4, h = (b[p + 2] >> 2) & 3; // v: 3 is MPEG 1, 2 MPEG 2, 0 MPEG 2.5
  if (v === 1 || !k || k === 15 || h === 3) return null;
  const hz = [44100, 48000, 32000][h] / (v === 3 ? 1 : v === 2 ? 2 : 4), n = v === 3 ? 1152 : 576;
  return { n: Math.floor(n / 8 * KBPS[v === 3 ? 0 : 1][k] * 1000 / hz) + ((b[p + 2] >> 1) & 1), secs: n / hz };
}
// A stretch's marks, from by: [the first one's number, its byte, how many bytes on each next one is], or, where they're
// even, [its number, its byte, minus how many more there are, the bytes they span].
function marksOf(by) {
  const at = [by[1]];
  if (by[2] < 0) for (let k = 1; k <= -by[2]; k++) at.push(by[1] + Math.round(by[3] * k / -by[2]));
  else for (const d of by.slice(2)) at.push(at[at.length - 1] + d);
  return { n: by[0], at };
}
// The bytes from second a to second b of the recording at url, on their way: from its first mark, the n-th, in buf, whose
// first is the recording's byte from; got of them have come.
function loadBytes(url, by, a, b) {
  const m = marksOf(by), last = m.at.length - 1, k0 = Math.max(0, Math.min(Math.floor((a - 0.5) / MARK) - m.n, last - 1));
  let k1 = k0 + 1; while (k1 < last && (m.n + k1) * MARK < b) k1++;
  const from = Math.max(0, m.at[k0] - SLACK);
  const L = { url, n: m.n + k0, at: m.at.slice(k0, k1 + 1), from, buf: new Uint8Array(m.at[k1] + SLACK - from), got: 0, done: false, ac: null, failed: '', tries: 0, heard: 0, first: 0 };
  askBytes(L);
  return L;
}
// Asks for those that haven't come.
function askBytes(L) {
  const ac = L.ac = new AbortController(), g0 = L.got;
  L.heard = performance.now(); L.tries++; L.failed = '';
  fetch(L.url, { headers: { Range: `bytes=${L.from + L.got}-${L.from + L.buf.length - 1}` }, credentials: 'omit', signal: ac.signal }).then(async (r) => {
    if (r.status !== 206) { ac.abort(); throw new Error(r.status === 200 ? 'the whole file came' : 'HTTP ' + r.status); }
    const body = r.body.getReader();
    for (;;) {
      const { done, value } = await body.read();
      if (L.ac !== ac) return; // stopped, or asked for again
      if (done) break;
      const x = value.subarray(0, L.buf.length - L.got);
      L.buf.set(x, L.got); L.got += x.length; L.heard = performance.now(); L.first = L.first || L.heard;
      if (L.got - g0 > 262144) L.tries = 0; // it's coming
    }
    if (L.buf.length - L.got > 2 * SLACK) { // the end of the recording may come a little sooner
      if (L.got > g0 && L.tries < 3) return askBytes(L); // a part of them: on to the rest
      throw new Error(`it stopped ${L.buf.length - L.got} bytes short`);
    }
    L.done = true; L.ac = null;
  }).catch((e) => { if (L.ac === ac) { L.ac = null; L.failed = (e && e.message) || String(e); } });
}
function stopBytes(L) { if (L && L.ac) { const ac = L.ac; L.ac = null; L.failed = ''; L.tries = 0; ac.abort(); } }
// Now and then while they're wanted: asks again where a request failed or nothing has come for 8 s. False once three have.
function tendBytes(L) {
  if (L.done) return true;
  const quiet = performance.now() - L.heard;
  if (L.ac && quiet > 8000) { const ac = L.ac; L.ac = null; L.failed = 'nothing came for 8 s'; ac.abort(); }
  if (!L.ac) { if (L.tries >= 3) return false; if (!L.failed || quiet > 1500) askBytes(L); }
  return true;
}
// The second they've come to, about. The last mark can be the recording's end, less than half a minute after the one before
// it: by as much as there are fewer bytes between them than in the half minute before.
function bytesTill(L) {
  const g = L.from + L.got, end = L.at.length - 1, size = (i) => L.at[i + 1] - L.at[i]; let k = 0;
  while (k < end && L.at[k + 1] <= g) k++;
  const secs = k && k === end - 1 ? MARK * Math.min(1, size(k) / size(k - 1)) : MARK;
  return (L.n + k) * MARK + (k < end ? secs * Math.max(0, g - L.at[k]) / size(k) : 0);
}
// The frame that starts nearest to byte p, or (on) the first from it on: one with two more like it right behind it.
function frameNear(L, p, on) {
  const good = (q) => { for (let i = 0, f, g; i < 3; i++, g = f, q += f.n) { if (i && q >= L.got - 4) return true; f = q < L.got ? mp3Frame(L.buf, q) : null; if (!f || (g && f.secs !== g.secs)) return false; } return true; };
  for (let d = 0; d < (on ? L.got - p : SLACK); d++) { if (good(p + d)) return p + d; if (!on && good(p - d)) return p - d; }
  return L.got;
}
// The frame second t is nearest the start of: its place in buf (p) and its own second (s); or the end of what's come.
function frameAt(L, t) {
  const k = Math.max(0, Math.min(Math.floor(t / MARK) - L.n, L.at.length - 2));
  let p = frameNear(L, L.at[k] - L.from), s = (L.n + k) * MARK;
  while (p < L.got) {
    const f = mp3Frame(L.buf, p);
    if (!f) { p = frameNear(L, p, true); continue; } // something other than sound between two frames
    if (p + f.n > L.got || s + f.secs / 2 > t) break;
    p += f.n; s += f.secs;
  }
  return { p, s };
}
// Its sound from second a to second b, or as far as it has come, as a file of its own: its address, and the seconds it
// starts and ends at; or null.
function cutBytes(L, a, b) {
  const x = frameAt(L, a), y = frameAt(L, b);
  return y.p > x.p ? { url: URL.createObjectURL(new Blob([L.buf.subarray(x.p, y.p)], { type: 'audio/mpeg' })), from: x.s, to: y.s } : null;
}
// ---- the radio's own part

const AHEAD = 180; // seconds before its slot that a stretch is asked for
// It starts this long before its first second, unheard: the sound of a frame can lie in part in the few before it.
const PRE = ROUTE ? 0.15 : 0;
const BYTES = { on: null, next: null, bad: new Set() }; // the stretch on the air, the one after the break, and those that couldn't be had
const pieceKey = (seg) => [seg.id, seg.f, seg.skip, seg.out].join('|');
const byBytes = (seg) => !!(seg && seg.f && seg.by && !BYTES.bad.has(pieceKey(seg)));
const here = () => A.el.currentTime + A.off; // the second of its recording the player is at
const loadSeg = (seg, from) => Object.assign(loadBytes(ia(seg.id, seg.f), seg.by, from - PRE, seg.out), { key: pieceKey(seg) });
function dropBytes() { stopBytes(BYTES.on); stopBytes(BYTES.next); BYTES.on = BYTES.next = null; }
// Where the schedule is in the stretch on the air.
const wantIn = (seg) => seg.skip + nowS() - PLAY.start - (seg.lead || 0);
// The stretch on the air (PLAY.seg) starts; what and cont are carry's.
function startBytes(what, cont) {
  const seg = PLAY.seg, key = pieceKey(seg), u = ia(seg.id, seg.f), from = Math.max(seg.skip, wantIn(seg));
  if (A.piece && A.piece.key === key && A.src === u && !A.el.ended && !A.el.error) return carry(u, 'media', PLAY.start, 0, false, what, seg, cont, A.piece); // tuned away and back: it played on
  let L = [BYTES.next, BYTES.on].find((x) => x && x.key === key && x.n * MARK <= from);
  if (!L) L = loadSeg(seg, from); else if (L.got) L.tries = 0; // one that nothing ever came of isn't waited for again
  if (BYTES.on && BYTES.on !== L) stopBytes(BYTES.on);
  if (BYTES.next === L) BYTES.next = null;
  BYTES.on = Object.assign(L, { what, cont: !!cont, since: performance.now(), upTo: null });
  playBytes();
}
// Plays what's here of the stretch on the air, from where the schedule is, or from its start or where the last of it ended
// (upTo) if that's no more than 4 s back; or waits in silence for enough (maintain calls it again).
function playBytes() {
  const L = BYTES.on, seg = PLAY.seg, now = nowS(), want = wantIn(seg);
  const wait = () => { if (A.kind === 'loading' && A.waits === L) return; const k = clip('silence'); A.waits = L; carry(k.url, 'loading', now, k.len, true, 'silence until its bytes are here'); };
  if (L.cont && L.upTo == null && now < PLAY.start + (seg.lead || 0) / 2) return wait(); // half its load gap goes before it, half after
  if (!tendBytes(L)) { BYTES.bad.add(L.key); BYTES.on = null; PLAY.key = ''; return dlog(`its bytes couldn't be had (${L.failed}): the recording itself instead`); }
  const back = L.upTo != null ? L.upTo : L.cont ? seg.skip : -1e9, a = want - back <= 4 ? back : Math.max(seg.skip, want + 0.1), till = L.done ? Infinity : bytesTill(L) - 1;
  if (a > seg.out - 0.3) { const k = clip('silence'); return carry(k.url, 'silence', now, k.len, true, 'silence: the stretch is over'); }
  // Enough: all of it, or as much as lasts until the rest has come, at the speed it's coming, with a margin; or 10 s of it after 8 s
  const t = (performance.now() - L.first) / 1000, left = (L.buf.length - L.got) / Math.max(1, L.got) * t;
  if (till < seg.out && !(L.first && t > 0.4 && till - a > 3 + 1.5 * left) && !(till - a > 10 && performance.now() - L.since > 8000)) return wait();
  const piece = cutBytes(L, a - PRE, Math.min(seg.out, till));
  if (!piece || piece.to < a) { BYTES.bad.add(L.key); BYTES.on = null; PLAY.key = ''; return dlog('no sound found in its bytes: the recording itself instead'); }
  Object.assign(piece, { key: L.key, at: a, last: L.done || piece.to > seg.out - 0.05 }); // by the frames that are here: till is a guess
  carry(ia(seg.id, seg.f), 'media', PLAY.start, 0, false, L.what, seg, L.cont, piece);
  if (!L.cont && L.upTo == null) A.seekAt = L.since; // for the log: how long tuning in took
}
// The bytes came, but the player wouldn't have them: again, cut afresh, as WebKit on Linux refuses one such file in seven
// or so for no reason and takes it when it's asked again (24 Dec 2026); after five times, the recording itself instead.
function pieceRefused() {
  const L = BYTES.on;
  if (L && L.key === A.piece.key && (L.refused = (L.refused || 0) + 1) <= 5) { dlog("its bytes wouldn't play: again"); return playBytes(); }
  BYTES.bad.add(A.piece.key); BYTES.on = null; PLAY.key = ''; dlog("its bytes won't play: the recording itself instead");
}
// The piece playing has ended, or is well off the schedule (again): on from where it ended, or from where the schedule is.
function moreBytes(again) { const L = BYTES.on; L.upTo = again ? null : A.piece.to; if (again) L.cont = false; L.since = performance.now(); playBytes(); }
// Each tick (maintain): the stretch on the air, waiting for its bytes or still getting them, and the next one, asked for
// ahead of its slot.
function bytesTick(c) {
  const L = BYTES.on;
  if (L && A.kind === 'loading') { playBytes(); if (!BYTES.on) return; } else if (L && !L.done) tendBytes(L);
  if (L && !L.done) return; // that one first
  for (let j = c.i + 1, t = c.start + c.seg.d; j < c.segs.length && t - nowS() < AHEAD; t += c.segs[j++].d) {
    const nx = c.segs[j]; if (!byBytes(nx)) continue;
    if (BYTES.next && BYTES.next.key === pieceKey(nx)) return void tendBytes(BYTES.next);
    stopBytes(BYTES.next); BYTES.next = loadSeg(nx, nx.skip);
    return dlog(`loading the next stretch ahead, ${(BYTES.next.buf.length / 1048576).toFixed(1)} MB: ${nx.t || nx.f}`);
  }
  stopBytes(BYTES.next); BYTES.next = null; // none due: that was another station's
}
