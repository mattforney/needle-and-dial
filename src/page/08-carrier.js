// src/page/08-carrier.js, part of the page's own script (audit M9): the carrier: a recording into its slot, the gain, the limiter, the high-pass, the fades, a slot's end.
// SPDX-License-Identifier: MPL-2.0
/* The carrier */
const wantPos = () => { const p = nowS() - A.t0; return A.loop && A.len ? ((p % A.len) + A.len) % A.len : Math.max(0, p); };
// Tuning in seeks into the middle of a file, and the player starts as far behind the schedule as that
// seek took to load: about 3 s on a phone (26 Nov). So the seek aims ahead by the median of this
// device's last five such loads (3 s until it has one). Starting a little ahead costs nothing in
// mid-program; starting behind cuts off the end of the program when the next item starts on time.
const LOADS = (() => { try { const v = JSON.parse(localStorage.getItem('needle-dial.loads') || '[]'); return Array.isArray(v) ? v.filter((s) => typeof s === 'number' && s > 0 && s < 15).slice(-5) : []; } catch (e) { return []; } })();
function loadLead() { const l = LOADS.slice().sort((x, y) => x - y); return l.length ? Math.min(6, l[l.length >> 1]) : 3; }
function noteLoad(s) { if (!(s > 0 && s < 15)) return; LOADS.push(s); if (LOADS.length > 5) LOADS.shift(); try { localStorage.setItem('needle-dial.loads', JSON.stringify(LOADS.map((x) => +x.toFixed(2)))); } catch (e) {} }
const aimPos = () => Math.max(wantPos(), A.aim); // while a seek is loading, the spot it aimed at
// Line the player up when it is behind, or well ahead (a seek that loaded faster than expected
// leaves it a little ahead, which is fine, and pulling it back would repeat what was just heard).
// A recording that follows on at its slot in a week with a load gap (A.cont) loads in its lead and starts
// from its skip point: it jumps ahead only past 4 s behind, as the resync would, and never before its skip point.
function onMeta() { if (!A.dur) A.dur = A.el.duration; const el = A.el, want = aimPos(), d = el.currentTime - want, behind = A.cont ? 4 : 1.2; if (A.noSeek || A.piece) return; if ((want > 0.5 && (d < -behind || d > 4 + (A.cont ? A.lead : 0))) || (A.skip > 0 && el.currentTime < A.skip - 0.05)) { A.sought = true; try { el.currentTime = Math.max(A.skip, want); } catch (e) {} } }
// Point the carrier at a source and keep it playing. t0 is the moment the slot starts; it, for a
// recording, the catalog item, whose skip point (silence cut from the start) lines up with t0 and
// whose gain the carrier applies.
// The limiter, after each recording's gain: it lets a recording whose loudest clicks or consonants
// stand far above the rest come up to the stations' loudness anyway, taking up to 6 dB off those
// peaks. tools/levels.js gives such a recording a second, lower gain (gain0) for when the limiter is
// off: ?limiter=0, or direct audio, which has none. The browser's limiter looks 6 ms ahead, reacts in
// 1 ms (its quickest) and lets go over 100 ms; it lets the sharpest clicks through about 1.5 dB past
// its threshold, hence -2 dBFS, 1 dB under the -1 dBTP the gains otherwise keep to. It adds makeup
// gain of its own, which the Web Audio spec sets at its curve's value at full scale to the -0.6th
// power; the gain after it takes that back out, so below the threshold it changes nothing.
const LIMITER = { threshold: -2, knee: 0, ratio: 20, attack: 0.001, release: 0.1 };
const LIM = { on: ROUTE && QS.get('limiter') !== '0' };
const makeupDb = (L) => -0.6 * (L.threshold - L.threshold / L.ratio); // the curve at 0 dBFS, with no knee: threshold + (0 - threshold) / ratio
// Before the gain, a high-pass at 20 Hz (second order, Butterworth): some recordings sit well off zero (one
// LibriVox reading a third of full scale below it) or carry rumble below hearing, and the gain and the
// limiter, moving, would turn that into thumps. [feedforward, feedback] for an IIR filter at rate fs.
const HIGHPASS = 20;
function hpCoeffs(fs, fc = HIGHPASS) { const w = 2 * Math.PI * fc / fs, c = Math.cos(w), a = Math.sin(w) / Math.SQRT2, a0 = 1 + a; return [[(1 + c) / 2 / a0, -(1 + c) / a0, (1 + c) / 2 / a0], [1, -2 * c / a0, (1 - a) / a0]]; }
// A recording that sits off zero steps from silence to that offset where it starts and back where it
// stops, and the high-pass rings with the step: a thump as loud as the recording's peaks (Beauty and the
// Beast, a third of full scale off zero). A gain before the high-pass fades each recording in as it starts
// and out just before it stops, with a 50 ms time constant (FADE), inside the 0.3 s of quiet the levels
// leave at each end, which takes the thump down by 24 dB to a bump below 20 Hz. Web Audio only: on an
// iPhone the page plays the file straight, as any player would.
// A stretch of a recording that ends in its middle, at its own break (src/page/08-bytes.js), has no such quiet, only the
// moment itself: it comes in over the last hundredths of a second before its first, and goes out over those before its last.
// So does a recording whose sound goes on to its file's last moment (toLast): a song cut tight, a concert's track that runs
// on into the next, a talk show that ends on its host's last word.
const FADE = 0.05, QUICK = 0.015;
// Where the fade is at time t, worked out from what was last set (A.fadeAt), not read from the gain: Firefox gives an
// AudioParam's value as the last one set by .value, not where its automation has got to, so a fade-in starting from
// that started at full volume, with a click (found running the checks in Firefox, audit T4).
const fadeNow = (t) => { const f = A.fadeAt; return !f ? 1 : f.to + (f.from - f.to) * Math.exp(-Math.max(0, t - f.at) / f.tc); };
function fadeTo(v, wait = 0, tc = FADE) { if (!A.pre) return; const p = A.pre.gain, t = A.ctx.currentTime, from = fadeNow(t); p.cancelScheduledValues(t); p.setValueAtTime(from, t); p.setTargetAtTime(v, t + wait, tc); A.fadeAt = { from, to: v, at: t + wait, tc }; A.fadedOut = v === 0; if (!v) A.lastFade = { src: A.src, at: here() + wait }; }
const fadeIn = () => (A.piece ? fadeTo(1, Math.max(0, A.piece.at - 2 * QUICK - here()), QUICK) : fadeTo(1));
// Fade out by the moment the recording's sound ends, or its slot does in a week without a load gap: set once that is less
// than 0.6 s away (the ticks come every 0.2 s or so, more slowly in the background), to be down by then and no sooner.
function fadeOutNearEnd(left) {
  const it = A.it; if (!A.pre || A.fadedOut || A.kind !== 'media' || !it || A.el.paused) return;
  const to = Math.min(byItself(it) ? Infinity : fileEnd(it, A.skip) - here(), it.lead ? Infinity : left), tc = toLast(it) ? QUICK : FADE;
  if (to < 0.6) fadeTo(0, Math.max(0, to - 4 * tc), tc);
}
const dbOf = (it) => (!it ? 0 : LIM.on || it.gain0 == null ? it.gain || 0 : it.gain0);
const gainOf = (it) => (dbOf(it) ? Math.pow(10, dbOf(it) / 20) : 1);
// Where a recording's sound ends in its file: the levels' end point, or its slot's length past the skip point.
const fileEnd = (it, skip) => (it.out != null ? it.out : skip + it.d - (it.lead || 0));
// Whether its sound goes on to its file's last moment, or near it: the levels keep 0.3 s of the quiet after a recording
// (tools/levels.js), so one they end where its file does, or a moment before, has about that or less. More than a quarter
// of what airs in a week has next to none (24 Dec 2026). A stretch of a recording, and a show whose last second its catalog
// gives (840's rng), end on their moment too. The file's length is as its head gives it (A.dur, from onMeta): Chrome works it
// out again when it comes to the end of a file it has sought in.
const atFileEnd = (it) => A.dur > 0 && isFinite(A.dur) && fileEnd(it, A.skip) > A.dur - 0.3;
const toLast = (it) => !!(it.by || it.rng) || atFileEnd(it);
// Whether such a recording is left to run out by itself, whatever the player says it's at: once it has sought to a second in
// an MP3, as it does when the listener tunes in partway, its clock can be a second or more from the sound (docs/playback.md,
// A stretch out of a recording), and a fade by it took the end off (24 Dec 2026). Not with a phone's screen locked, where a
// player that has stopped may not start again.
const byItself = (it) => A.sought && !A.piece && atFileEnd(it) && !(PHONE && document.hidden);
// cont: the next item of the station being heard, started at its slot, in a week with a load gap. piece: the sound of the
// recording from its second piece.from to piece.to, a file of its own (src/page/08-bytes.js), which plays in its place.
function carry(src, kind, t0, len, loop, label, it, cont, piece) {
  const el = A.el, was = A.piece, fresh = piece ? piece !== was : src !== A.src || !!was || !!el.error || !!(it && it.jump && it !== A.it), skip = (it && it.skip) || 0, lead = (it && it.lead) || 0; // a jump over a tape's dead air loads its file again from there
  Object.assign(A, { src, kind, t0: t0 + lead - skip, len: len || 0, loop: !!loop, skip, lead, cont: !!(cont && lead), it: it || null, lvl: gainOf(it), piece: piece || null, off: piece ? piece.from : 0 });
  el.loop = !!loop;
  if (fresh) {
    A.swapAt = performance.now(); A.lockRetry = 0; A.lockTries = 0; A.aim = 0; A.seekAt = 0; A.over = false; A.waitAt = 0; A.progAt = 0; A.seek = null; A.seekMiss = 0; A.noSeek = false; A.dur = 0;
    if (A.pre) { const p = A.pre.gain, t = A.ctx.currentTime, v = kind === 'media' ? 0 : 1; p.cancelScheduledValues(t); p.setValueAtTime(v, t); A.fadeAt = { from: v, to: v, at: t, tc: FADE }; A.fadedOut = false; }
    A.shown = ''; // not started yet, even when it is the same file loaded again
    if (A.g) ramp(A.g.gain, A.fade * A.lvl, 0.03);
    if (A.hum) { const f = (it && it.hp) || 10; for (const b of A.hum) b.frequency.setValueAtTime(f, A.ctx.currentTime); } // HUM for raw control-room tapes, out of the way otherwise
    el.src = piece ? piece.url : src;
    if (was && was !== piece) URL.revokeObjectURL(was.url);
    const want = wantPos(), into = want - skip; // into: how far into the recording (below 0 in its lead)
    if (into > 0.5 && kind === 'media' && !A.cont && !piece) { A.aim = Math.max(want, Math.min(want + loadLead(), it ? fileEnd(it, skip) - 1 : Infinity)); A.seekAt = A.swapAt; }
    const pos = A.cont ? skip : Math.max(skip, want, A.aim);
    A.sought = !piece && (pos > 0.5 || skip > 0);
    if (A.sought) { try { el.currentTime = pos; } catch (e) {} }
    dlog('→ ' + label + (A.aim > want + 0.05 ? `, aiming ${(A.aim - want).toFixed(1)} s ahead` : '') + (piece ? `, its bytes from ${piece.at.toFixed(1)} s${piece.last ? '' : ' to ' + piece.to.toFixed(1)}` : skip ? `, from ${skip.toFixed(1)} s` : '') + (dbOf(it) ? `, ${dbOf(it) > 0 ? '+' : ''}${dbOf(it)} dB` + (LIM.on && it.gain0 != null && it.gain0 !== it.gain ? ' with the limiter' : '') : ''));
  } else onMeta();
  playCarrier(kind);
}
function playCarrier(why) {
  if (!R.on || A.held) return;
  const src = A.src;
  let p; try { p = A.el.play(); } catch (e) { p = Promise.reject(e); }
  if (p && p.then) p.then(() => { if (A.blocked) { A.blocked = false; dlog('playing again'); render(); } }, (e) => {
    if (A.src !== src || (e && e.name === 'AbortError')) return; // a newer source took over
    dlog(`play refused (${why}): ${e && e.name} ${(e && e.message) || ''}`.trim());
    if (e && e.name === 'NotAllowedError') { A.blocked = true; render(); }
  });
}
function resume(why) {
  if (!R.on || !A.ctx) return;
  A.held = false; A.blocked = false; A.seekAt = 0; wake(); // a wait for the listener isn't a load time
  if (A.keep && A.keep.paused) A.keep.play().catch(() => {});
  dlog('resume (' + why + ')'); playCarrier(why); setPlaybackState(); render();
}
function restartCarrier() {
  const t = performance.now();
  if (A.lockRetry && t > A.lockRetry) { A.lockRetry = 0; A.held = true; setPlaybackState(); dlog("couldn't restart it with the screen locked; press play on the lock screen, or unlock"); render(); return; }
  if (t - A.nudgeAt < (A.lockRetry ? 2000 : 5000)) return;
  A.nudgeAt = t; dlog('carrier was stopped; restarting it'); playCarrier('restart');
}
// Fill the rest of a slot when its file runs out early or will not load.
function bridge() {
  const S = PLAY.S, left = PLAY.seg ? PLAY.start + PLAY.seg.d - nowS() : 0;
  if (TUNED && S === TUNED && left > 2 + ((PLAY.seg && PLAY.seg.lead) || 0)) { const k = clip('interval', S); carry(k.url, 'interval', nowS(), k.len, true, 'interval signal for ' + Math.round(left) + ' s'); }
  else { const k = clip('silence'); carry(k.url, 'silence', nowS(), k.len, true, 'silence'); }
}
// Safari once reported a file ended the moment it began playing, after a seek into its middle (an
// iPhone, 26 Nov: the CBS ad, 33.7 s long, "ended" at 9 s). The page knows each file's length, so an
// end well before it is loaded again, once per slot, before the slot is filled; a second one stands. A file that's shorter
// than it's listed at has come to its own end, which its head gave (A.dur).
function onEnded() {
  if (!R.on) return; if (filling()) return nextFiller();
  if (A.kind === 'id' || A.kind === 'imaging' || A.kind === 'news') { const k = clip('silence'); return carry(k.url, 'silence', nowS(), k.len, true, A.kind === 'news' ? 'silence to the end of the newscast' : 'silence to the end of the break'); }
  if (A.kind === 'standby') return bridge(); // the interval signal again, until the Archive answers
  if (A.piece && !A.piece.last && BYTES.on && A.piece.key === BYTES.on.key && A.it === PLAY.seg) return moreBytes(); // the rest of it
  const it = A.it, at = here(), len = it ? Math.min(fileEnd(it, A.skip), (!A.piece && A.dur) || Infinity) : 0, left = PLAY.seg ? PLAY.start + PLAY.seg.d - nowS() : 0;
  if (A.kind === 'media' && it && it === PLAY.seg && at < len - 3 && left > 3 && A.endRetry !== PLAY.key) {
    A.endRetry = PLAY.key; const src = A.src;
    dlog(`file reported ended at ${at.toFixed(1)} of ${Math.round(len)} s; loading it again`);
    A.src = ''; carry(src, 'media', PLAY.start, 0, false, `${PLAY.S.call} ${it.k}${it.t ? ' “' + it.t + '”' : ''} again, at ${Math.round(nowS() - PLAY.start)} of ${Math.round(it.d)} s`, it);
    return;
  }
  if (inGap()) { dlog('file ended in the gap before the next item'); return bridge(); }
  dlog('file ended before its slot'); endedEarly();
}
// Whether what's left of the slot is just the load gap: a recording that started on time ends that much
// before its slot does, in a week with a load gap, and the page waits in silence for the next item.
const inGap = () => { const it = A.it, left = PLAY.seg ? PLAY.start + PLAY.seg.d - nowS() : 0; return !!(it && it.lead && it === PLAY.seg && left <= it.lead + 1.5); };
function endedEarly() { const left = PLAY.seg ? PLAY.start + PLAY.seg.d - nowS() : 0; if (left > 60 && A.kind === 'media') startFiller('it ended early'); else bridge(); }
// When a slot's recording can't play (it won't load, or it ends a minute or more early), the station
// fills the rest of the slot with its own filler (fillerFor) instead of the interval signal: one
// item after another, each from its start, skipping any that won't load either.
const filling = () => !!(FILL && FILL.key === PLAY.key && FILL.cur);
function startFiller(why, skip) {
  const S = PLAY.S, left = PLAY.seg ? PLAY.start + PLAY.seg.d - nowS() : 0;
  if (!TUNED || S !== TUNED || left < 60) { FILL = null; return bridge(); }
  const items = fillerFor(S, SCH.catalog(PLAY.week), left - 3, hash(PLAY.key), new Set([...BAD, ...(skip || [])]));
  if (!items.length) { FILL = null; return bridge(); }
  FILL = { key: PLAY.key, items, i: 0, why, cur: null, done: new Set(skip || []) };
  dlog(`filling ${Math.round(left)} s with ${items.length} item${items.length > 1 ? 's' : ''} (${why})`);
  nextFiller();
}
function nextFiller() {
  const it = FILL && FILL.items[FILL.i++];
  if (!it) { if (FILL) FILL.cur = null; return bridge(); }
  const u = ia(it.id, it.f), now = nowS();
  FILL.cur = { it, at: now }; FILL.done.add(u);
  carry(u, 'media', now, 0, false, `${PLAY.S.call} filler ${it.k}${it.t ? ' “' + it.t + '”' : ''}, ${Math.round(it.d)} s`, it);
  setMediaSession(PLAY.S, it);
}
function onPause() {
  if (!R.on || A.el.ended || performance.now() - A.swapAt < 400) return;
  // iPhone pauses a station that is still loading when the screen locks, even with the keep-alive
  // playing. If the keep-alive is still going, it wasn't a call or another app taking over the audio,
  // so start the station again, retrying for up to 20 s before giving up. On iPhone this brought the
  // sound back in about 2 s with the screen locked (26 Nov).
  if (document.hidden && A.keep && !A.keep.paused && performance.now() - A.swapAt < 10000 && ++A.lockTries <= 3) {
    A.lockRetry = performance.now() + 20000; A.nudgeAt = performance.now();
    dlog('paused as the screen locked while loading; restarting'); playCarrier('after lock'); return;
  }
  A.held = true; A.seekAt = 0; setPlaybackState(); dlog('paused by the phone or browser'); render();
}
