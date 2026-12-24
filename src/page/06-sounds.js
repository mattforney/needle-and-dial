// src/page/06-sounds.js, part of the page's own script (audit M9): the audio elements, the station's own sounds, its breaks in its own voice, promos, the next break readied.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Audio ---------- */
// One <audio> element, the carrier, plays everything a station sends: programs, station IDs,
// interval signals, even silence. Between segments it changes source; it never stops. Phone
// browsers can refuse to start a player while the screen is locked (Brave on Android did, at
// the end of a program), but a player that is already going may move on to its next source.
// A second element loops silence underneath, so the page is never without a playing player,
// even mid-swap. The carrier runs through Web Audio for the tone switch and signal fading,
// except on iPhone and iPad, where Web Audio stops when the screen locks.
const IOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const PHONE = IOS || /Android/.test(navigator.userAgent); // or a tablet: a device whose screen locks over the page
const ROUTE = QS.get('audio') === 'direct' ? false : QS.get('audio') === 'webaudio' ? true : !IOS;
const A = { ctx: null, el: null, keep: null, g: null, src: '', kind: '', piece: null, off: 0, t0: 0, len: 0, loop: false, fade: 1, skip: 0, lead: 0, cont: false, over: false, pre: null, fadedOut: false, it: null, lvl: 1, held: false, blocked: false, swapAt: 0, nudgeAt: 0, aim: 0, seekAt: 0, sought: false, dur: 0, waitAt: 0, progAt: 0, stalls: {}, retryAt: 0, retryKey: '', retries: {} };

// With the debug log on (at the top), ?debug=1&days=n or &at=… plays the schedule from another moment (TEST_SHIFT).
CLOCK.shift = TEST_SHIFT;

/* Station sounds: synthesized once per station into WAV files the carrier plays like any other. */
const SR = 16000;
function wavURL(pcm, sr) {
  const n = pcm.length, v = new DataView(new ArrayBuffer(44 + n * 2));
  const tag = (o, s) => { for (let i = 0; i < 4; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  tag(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); tag(8, 'WAVE'); tag(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); tag(36, 'data'); v.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, pcm[i])) * 32767, true);
  return URL.createObjectURL(new Blob([v.buffer], { type: 'audio/wav' }));
}
// notes: [start s, Hz, length s, triangle?, peak]. A 12 ms attack, then an exponential fall to silence.
function synth(sec, notes, sr = SR) {
  const out = new Float32Array(Math.round(sec * sr));
  for (const [t, hz, dur, tri, peak] of notes) {
    const i0 = Math.round(t * sr), n = Math.min(out.length - i0, Math.round(dur * sr)), att = Math.round(0.012 * sr), fall = Math.pow(1e-4, 1 / Math.max(1, n - att)), w = 2 * Math.PI * hz / sr;
    let env = peak;
    for (let k = 0; k < n; k++) { const e = k < att ? peak * k / att : (env *= fall), s = Math.sin(w * k); out[i0 + k] += 0.55 * e * (tri ? 2 / Math.PI * Math.asin(s) : s); }
  }
  return out;
}
// The page's own sounds play at the loudness the levels give the programs (-20 LUFS): as synthesized, the
// chime measures about -26 LUFS and the interval tune about -35, so they're raised by these many dB
// (tools/test_engine.js measures every station's). Built into the sound, so it holds on iPhone too.
const SOUND_DB = { id: 6, interval: 15.2 };
const louder = (pcm, db) => { const k = Math.pow(10, db / 20); for (let i = 0; i < pcm.length; i++) pcm[i] *= k; return pcm; };
// The station's chime: its three notes, sounding for CHIME_LEN. As a clip of its own it runs ID + 2 s. A Quindar
// station's is the two tones with an open line between, as when CAPCOM keyed the mike and said nothing.
const idPCM = (S, sec = ID + 2, sr = SR) => (S.quindar ? quindar(new Float32Array(Math.round(sec * sr)), sr, [[0.05, 2525], [1.6, 2475]])
  : S.cw ? morse(new Float32Array(Math.round(sec * sr)), sr, S.cw)
  : louder(synth(sec, S.motif.flatMap((hz, i) => [[0.05 + i * 0.33, hz, 1.5, 0, 0.3], [0.05 + i * 0.33, hz * 2, 0.5, 0, 0.05]]), sr), SOUND_DB.id));
// A station that signs in Morse (6925, as a pirate or a numbers station might): its name keyed on a 750 Hz tone at 33
// words a minute, which fits the chime's time (CHIME_LEN), each element with 4 ms ramps so it doesn't click.
const MORSE = { 0: '-----', 1: '.----', 2: '..---', 3: '...--', 4: '....-', 5: '.....', 6: '-....', 7: '--...', 8: '---..', 9: '----.' };
const CW_AMP = Math.pow(10, -16.5 / 20) * Math.SQRT2;
function morse(pcm, sr, text, hz = 750, unit = 0.036) {
  let t = 0.05;
  const r = Math.round(0.004 * sr);
  for (const ch of String(text)) {
    for (const el of MORSE[ch] || '') {
      const i0 = Math.round(t * sr), n = Math.round((el === '-' ? 3 : 1) * unit * sr);
      for (let k = 0; k < n && i0 + k < pcm.length; k++) { const e = k < r ? 0.5 - 0.5 * Math.cos(Math.PI * k / r) : k >= n - r ? 0.5 - 0.5 * Math.cos(Math.PI * (n - 1 - k) / r) : 1; pcm[i0 + k] += CW_AMP * e * Math.sin(2 * Math.PI * hz * k / sr); }
      t += (el === '-' ? 3 : 1) * unit + unit;
    }
    t += 2 * unit;
  }
  return pcm;
}
// Quindar tones into pcm: [start s, Hz] each, a quarter second of sine at -27 dBFS RMS (the voice's takes sit at
// -20 LUFS), with 5 ms ramps so they start and stop without a click.
const Q_AMP = Math.pow(10, -27 / 20) * Math.SQRT2;
function quindar(pcm, sr, tones) {
  const n = Math.round(Q_LEN * sr), r = Math.round(0.005 * sr);
  for (const [at, hz] of tones) { const i0 = Math.round(at * sr); for (let k = 0; k < n && i0 + k < pcm.length; k++) { const e = k < r ? 0.5 - 0.5 * Math.cos(Math.PI * k / r) : k >= n - r ? 0.5 - 0.5 * Math.cos(Math.PI * (n - 1 - k) / r) : 1; pcm[i0 + k] += Q_AMP * e * Math.sin(2 * Math.PI * hz * k / sr); } }
  return pcm;
}
// The interval tune repeats to at least 6 s: phones treat very short sounds as one-off effects, not playback.
function intervalPCM(S) { if (S.quindar) { const len = 6, pcm = quindar(new Float32Array(len * SR), SR, [[0.4, 2525], [1.9, 2475], [3.4, 2525], [4.9, 2475]]); return { pcm, len }; } const step = 0.4, loop = S.tune.length * step + 0.6, reps = Math.ceil(6 / loop), notes = []; for (let r = 0; r < reps; r++) S.tune.forEach((hz, i) => { if (hz) notes.push([r * loop + 0.1 + i * step, hz, 0.9, 1, 0.16]); }); return { pcm: louder(synth(reps * loop, notes), SOUND_DB.interval), len: reps * loop }; }
const CLIPS = {};
function clip(kind, S) {
  const key = kind + (S ? ':' + S.key : '');
  if (!CLIPS[key]) {
    if (kind === 'silence') CLIPS[key] = { url: wavURL(new Float32Array(8 * 8000), 8000), len: 8 };
    else if (kind === 'id') CLIPS[key] = { url: wavURL(idPCM(S), SR), len: ID + 2 };
    else { const x = intervalPCM(S); CLIPS[key] = { url: wavURL(x.pcm, SR), len: x.len }; }
  }
  return CLIPS[key];
}

/* Station breaks in the station's own voice. The page decodes the break's recording and adds the chime
   after it into one WAV, played as the chime alone was: one source for the whole break, so a locked phone
   has nothing new to start in the middle of it. Each break is readied while what comes before it plays.
   One that isn't ready yet (tuned in just before it) plays its recording straight from its file, without
   the chime; a station with no recording that fits plays the chime alone. */
const ANN = JSON.parse(document.getElementById('announcements').textContent); // tools/build.py: approved takes and jingles, by station and kind
// Licences and credits (tools/rights.py, audit C3): a recording under a Creative Commons licence names its creator
// and its license on the card, with a link to the license. Free Form's albums carry their license in the catalog too.
const RIGHTS = (() => { try { return JSON.parse(document.getElementById('rights').textContent); } catch (e) { return { licences: {}, items: {} }; } })();
function rightsOf(seg) {
  const r = seg && seg.id && RIGHTS.items[seg.id], L = r && RIGHTS.licences[r[0]];
  if (L) return { name: L[0], url: L[1], credit: r[1] || '' };
  return seg && seg.l ? { name: seg.l, url: '', credit: '' } : null;
}
for (const S of STATIONS) if (S.quindar && ANN[S.key]) for (const list of Object.values(ANN[S.key])) for (const c of list) c.q = true; // framed by the Quindar tones
const ANN_SR = 24000; // the recordings' own rate
const ANNS = new Map(); // readied breaks, by station, recording and break length, newest last
let ANN_CTX = null;
const annHas = (S, seg) => { const a = ANN[S.key] || {}; return (seg.k === 'id' ? (a.top || []).length + (a.legal || []).length : (a.sweeper || []).length) > 0; };
const annKey = (S, c, room) => S.key + '/' + c.id + '/' + room.toFixed(1);
function annDecode(buf) {
  const OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  if (!OAC) return Promise.reject(new Error('no OfflineAudioContext'));
  if (!ANN_CTX) ANN_CTX = new OAC(1, ANN_SR, ANN_SR);
  return new Promise((ok, no) => { try { const p = ANN_CTX.decodeAudioData(buf, ok, no); if (p && p.catch) p.catch(no); } catch (e) { no(e); } });
}
// A promo's parts (src/engine.js promoTake: an opener, the line, a name), or an introduction's (introTake: a town, a year,
// what's said after them), decoded, as one recording: each at its place.
function annJoin(bs, parts) {
  const sr = bs[0].sampleRate, len = Math.max(...bs.map((b, i) => Math.round(parts[i].at * sr) + b.length)), out = new Float32Array(len);
  bs.forEach((b, i) => { const x = b.getChannelData(0), o = Math.round(parts[i].at * sr); for (let j = 0; j < x.length && o + j < len; j++) out[o + j] += x[j]; });
  return { sampleRate: sr, getChannelData: () => out };
}
// The take for a listener's clock at moment t (seconds): its offset from Eastern then (src/engine.js promoZone).
const zoneAt = (t) => promoZone(t, -new Date(t * 1000).getTimezoneOffset());
function annPrep(S, c, room) {
  const key = annKey(S, c, room);
  let e = ANNS.get(key);
  if (e && !(e.failed && performance.now() - e.failed > 60000)) { ANNS.delete(key); ANNS.set(key, e); return e; } // one that failed: again after a minute
  e = { url: '', len: room + 2, chime: false, used: 0, ready: false, failed: 0 };
  ANNS.set(key, e);
  for (const [k, x] of ANNS) { if (ANNS.size <= 4) break; if (x.url && x.url === A.src) continue; ANNS.delete(k); if (x.url) URL.revokeObjectURL(x.url); }
  const take = (f) => fetch(f).then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); }).then(annDecode);
  (c.parts ? Promise.all(c.parts.map((p) => take(p.file))).then((bs) => annJoin(bs, c.parts)) : take(c.file)).then((b) => {
    const x = b.getChannelData(0), sr = b.sampleRate;
    let last = x.length - 1; while (last > 0 && Math.abs(x[last]) < 0.00316) last--; // -50 dBFS: where the voice ends in this decoding
    const end = Math.max(c.end, (last + 1) / sr), out = new Float32Array(Math.round(e.len * sr));
    if (c.q) { // between the Quindar tones: the key-down tone, the voice from Q_PRE, the release tone after it
      out.set(x.subarray(0, Math.min(x.length, Math.round((end + ANN_TAIL) * sr), out.length - Math.round(Q_PRE * sr))), Math.round(Q_PRE * sr));
      quindar(out, sr, [[0, 2525], [Q_PRE + end + Q_POST - Q_LEN, 2475]]);
      e.chime = true; e.used = Q_PRE + end + Q_POST;
      if (ANNS.get(key) !== e) return;
      e.url = wavURL(out, sr); e.ready = true; return;
    }
    out.set(x.subarray(0, Math.min(x.length, out.length, Math.round((end + ANN_TAIL) * sr))));
    e.chime = !c.news && annChime({ end, jingle: c.jingle }, room); // no chime after the news
    if (e.chime) { const k = idPCM(S, CHIME_LEN + 0.05, sr), at = Math.round((end + CHIME_GAP) * sr); for (let i = 0; i < k.length && at + i < out.length; i++) out[at + i] += k[i]; }
    e.used = e.chime ? end + CHIME_GAP + CHIME_LEN : end + (c.jingle ? 0 : ANN_TAIL);
    if (ANNS.get(key) !== e) return; // put aside meanwhile
    e.url = wavURL(out, sr); e.ready = true;
  }).catch((err) => { e.failed = performance.now(); dlog(`couldn't ready ${S.call} ${c.id} for its break: ${(err && err.message) || err}`); });
  return e;
}
// The station's next break, among what's coming up, readied for its slot: past the week's end, among the next week's
// first pieces, once the page has that week (not one still in LATER, whose schedule is only drafted till it's in).
// Looking only in the week on the air, the break that opens a week played straight from its file (14 Dec 2026).
// The station's next newscast too (a break's news follows its legal ID by seconds): each a minute or two, so readied
// while what's on before it plays.
function annAhead(S, c) {
  let segs = c.segs, base = c.base, j = c.i + 1, ann = false, news = false;
  for (let n = 0; n < 15 && !(ann && news); n++, j++) {
    if (j >= segs.length) {
      const w = c.week + 1;
      if (segs !== c.segs || (LATER.length && weekOf(LATER[0].from) <= w)) return;
      segs = SCH.forWeek(S, w); base = weekStart(w); j = 0;
      if (!segs.length) return;
    }
    const g = segs[j];
    if (g.k === 'news') { if (!news) annPrep(S, newsPick(S, g), g.d); news = true; continue; }
    if ((g.k !== 'id' && g.k !== 'imaging') || ann) continue;
    ann = true;
    const pick = annChoose(ANN[S.key] || {}, g, g.d, zoneAt(base + g.s));
    if (pick) annPrep(S, pick, g.d);
  }
}
// The news (src/engine/06-talk.js newsBlock): a piece is the day's stories in their file (audio/news/, named by its
// content), with its service's takes around them, from its anchor's recordings (ANN[service], by id: the network's,
// nnd, and the station's own, S.news): the open before the stories and the close after them, and the weather's open
// and close around the forecast. WEMP News gives the time in its takes, so they are the ones for the half hour the
// piece airs in: the open for :02 or :31, the close for :04 or :32, the weather's close for :06 or :34; NND News
// Radio's are the same every hour. Joined a breath apart as a promo's parts are. Without all of its takes (not
// recorded or approved yet), a piece is the stories alone.
function newsPick(S, seg) {
  const body = { id: 'news/' + seg.nf, file: 'audio/news/' + seg.nf, end: seg.ne, news: true };
  const a = (ANN[seg.nw.slice(0, seg.nw.lastIndexOf('-'))] || {}).news || [], wx = /-wx$/.test(seg.nw), at = (top, half) => seg.hr + (seg.h === 'top' ? top : half);
  const take = (...ids) => ids.map((id) => a.find((x) => x.id === id)).find(Boolean);
  const pre = wx ? take('wxopen') : take('open-' + at('02', '31'), 'open'), post = wx ? take('wxclose-' + at('06', '34'), 'wxclose') : take('close-' + at('04', '32'), 'close');
  if (!pre || !post) return body;
  let end = 0;
  const parts = [pre, body, post].map((x, i) => { const o = i ? end + PROMO_JOIN - (x.v0 || 0) : 0; end = o + x.end; return Object.assign({}, x, { at: Math.max(0, o) }); });
  return { id: parts.map((x) => x.id).join('+'), parts, end, news: true };
}
// A newscast plays as readied, joined to its takes; not ready in time, its day's file straight, the stories alone.
function newsStart(S, seg, c, what) {
  const pick = newsPick(S, seg), e = ANNS.get(annKey(S, pick, seg.d));
  if (e && e.ready) { carry(e.url, 'news', c.start, e.len, false, `${what}: ${pick.id}`); return; }
  carry('audio/news/' + seg.nf, 'news', c.start, 0, false, `${what}: news/${seg.nf}, straight from its file`);
  annPrep(S, pick, seg.d);
}
// late: a recording that ran into the break finished just now, so the break starts here, that much shorter.
function annStart(S, seg, c, late, what) {
  const room = late ? seg.d - c.off : seg.d, t0 = late ? nowS() : c.start;
  let pick = annChoose(ANN[S.key] || {}, seg, room, zoneAt(c.start));
  // A break with a take of its own, a promo or a show's introduction, that doesn't fit what's left of the break (a record
  // ran into it): said in the log, which then shows what played instead, so a tester's log tells one that gave way
  // (tools/check_log.js).
  const want = annOwn(ANN[S.key] || {}, seg, zoneAt(c.start));
  if (want && (!pick || pick.id !== want.id)) dlog(`${what}: ${want.id} doesn't fit the ${room.toFixed(1)} s left`);
  if (!pick) { const k = clip('id', S); carry(k.url, seg.k, t0, k.len, false, what + (annHas(S, seg) ? ': no recording fits, the chime' : ': the chime')); return; }
  let e = ANNS.get(annKey(S, pick, seg.d));
  // A promo with an opener or a name is two recordings joined, and an introduction two or three, so it plays only as
  // readied; not ready in time, the station's sweeper takes the break.
  if (pick.parts && !(e && e.ready && e.used <= room + 0.05)) {
    dlog(`${what}: ${pick.id} wasn't ready, a sweeper instead`);
    pick = annChoose(ANN[S.key] || {}, Object.assign({}, seg, { pr: null, fr: null }), room);
    if (!pick) { const k = clip('id', S); carry(k.url, seg.k, t0, k.len, false, what + ': the chime'); return; }
    e = ANNS.get(annKey(S, pick, seg.d));
  }
  if (e && e.ready && e.used <= room + 0.05) carry(e.url, seg.k, t0, e.len, false, `${what}: ${pick.id}${e.chime ? (pick.q ? ' between the Quindar tones' : ' and the chime') : ''}`);
  else { carry(pick.file, seg.k, t0, 0, false, `${what}: ${pick.id}, straight from its file`); annPrep(S, pick, seg.d); }
}

