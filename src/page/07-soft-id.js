// src/page/07-soft-id.js, part of the page's own script (audit M9): the soft legal ID over a program of music, the limiter switch, shortwave's static.
// SPDX-License-Identifier: MPL-2.0
/* The soft legal ID (src/engine.js softWeek; Matt's idea and call, 30 Nov). Where a program of music runs through the
   top of the hour, the recording playing then carries the moment (sid), and the station's plain legal ID is read over
   it at :00 (annSoft), the voice alone, while the program plays on. Through Web Audio the voice is mixed into the
   program, which dips SOFT_DIP dB under it from the take's start (its voice begins about 0.4 s in) until the voice
   ends, then comes back up: the take is fetched and decoded in the minute before, and voice and dip are set on the
   audio clock up to SOFT_AHEAD seconds ahead, so they come on time with the screen locked too. Played straight (an
   iPhone, where Web Audio stops when the screen locks and Safari won't let a page set a player's volume), the voice
   comes from a player of its own that the power tap started, as it does the keep-alive, over the music undipped;
   ?audio=direct does the same anywhere. Tuned in after :00, the voice joins where it has got to if a second and a
   half of it is left; tuned away, paused, or the power off, it stops. */
const SOFT_DIP = -10, SOFT_DOWN = 0.08, SOFT_UP = 0.3, SOFT_AHEAD = 8; // dB; the dip's time constants, down and back up (s); how far ahead it's set (s)
const SOFT = { on: null, last: '', told: '', dip: null, bufs: new Map() }; // on: the ID being read; last: the last one started
// The tuned station's soft legal ID under way, or due within the minute: its moment (at) and its place in the week (n).
function softNext(S, c, now) {
  for (let j = Math.max(0, c.i - 1); j < Math.min(c.segs.length, c.i + 4); j++) {
    const g = c.segs[j];
    if (g.sid) for (const [off, n] of g.sid) { const at = c.base + g.s + off; if (at > now + 60) return null; if (at + 8 > now) return { at, n, key: S.key + ':' + c.week + ':' + n, title: g.t || '' }; }
  }
  return null;
}
// A take decoded for the mix, fetched the first time it's asked for; one that failed, again after a minute.
function softBuf(S, take) {
  let e = SOFT.bufs.get(take.file);
  if (e && !(e.failed && performance.now() - e.failed > 60000)) return e;
  e = { buf: null, failed: 0 }; SOFT.bufs.set(take.file, e);
  fetch(take.file).then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
    .then((b) => new Promise((ok, no) => { try { const p = A.ctx.decodeAudioData(b, ok, no); if (p && p.catch) p.catch(no); } catch (err) { no(err); } }))
    .then((buf) => { e.buf = buf; }, (err) => { e.failed = performance.now(); dlog(`couldn't ready ${S.call} ${take.id} for the soft ID: ${(err && err.message) || err}`); });
  return e;
}
// Where the dip is at audio time t, worked out from what was set (SOFT.dip), as fadeNow does for the fades.
function dipNow(t) {
  const d = SOFT.dip; if (!d) return 1; if (t < d.t0) return d.v0;
  const v1 = d.lo + (d.v0 - d.lo) * Math.exp(-(Math.min(t, d.t1) - d.t0) / d.down);
  return t < d.t1 ? v1 : 1 + (v1 - 1) * Math.exp(-(t - d.t1) / d.up);
}
// The program down to lo from t0 and back up from t1, on the audio clock.
function dip(lo, t0, t1) {
  const p = A.duck.gain, now = A.ctx.currentTime, v0 = dipNow(now);
  t0 = Math.max(now, t0); t1 = Math.max(t0, t1);
  p.cancelScheduledValues(now); p.setValueAtTime(v0, now); p.setTargetAtTime(lo, t0, SOFT_DOWN); p.setTargetAtTime(1, t1, SOFT_UP);
  SOFT.dip = { v0, t0, lo, down: SOFT_DOWN, t1, up: SOFT_UP };
}
function softStart(S, x, take, buf, late) {
  SOFT.last = x.key;
  const joined = late > 0.3 ? `, joined ${late.toFixed(1)} s in` : '';
  if (buf) {
    const ctx = A.ctx, t0 = ctx.currentTime + Math.max(0, -late), skip = Math.max(0, late), src = ctx.createBufferSource();
    src.buffer = buf; src.connect(A.vg);
    src.onended = () => { try { src.disconnect(); } catch (e) {} if (SOFT.on && SOFT.on.src === src) SOFT.on = null; };
    src.start(t0, skip);
    dip(Math.pow(10, SOFT_DIP / 20), t0, t0 + Math.max(0, take.end - skip) + 0.1);
    SOFT.on = { key: x.key, S, take, at: x.at, end: x.at + take.end, src };
    dlog(`soft ID: ${S.call} ${take.id} over “${x.title}”${late < -0.05 ? `, in ${(-late).toFixed(1)} s` : joined}, the music ${-SOFT_DIP} dB under it`);
    return;
  }
  const v = A.voice;
  if (A.voiceFile !== take.file) { v.src = take.file; A.voiceFile = take.file; }
  SOFT.on = { key: x.key, S, take, at: x.at, end: x.at + take.end, el: v };
  const go = () => {
    if (!SOFT.on || SOFT.on.key !== x.key) return; // stopped meanwhile
    const l = nowS() - x.at; if (l > 0.3) { try { v.currentTime = l; } catch (e) {} }
    let p; try { p = v.play(); } catch (e) { p = Promise.reject(e); }
    if (p && p.then) p.then(null, (e) => { if (e && e.name === 'AbortError') return; dlog(`soft ID refused (its player): ${(e && e.name) || ''} ${(e && e.message) || ''}`.trim()); if (SOFT.on && SOFT.on.key === x.key) SOFT.on = null; });
  };
  if (late > 0.3 && v.readyState < 1) v.addEventListener('loadedmetadata', go, { once: true }); else go();
  dlog(`soft ID: ${S.call} ${take.id} over “${x.title}”${joined}, from a player of its own, the music undipped`);
}
function softStop(why) {
  const x = SOFT.on; SOFT.on = null; SOFT.last = ''; // back on the station while it's still being read, it joins again
  if (!x) return;
  if (x.src) {
    try { x.src.stop(); } catch (e) {}
    const p = A.duck.gain, now = A.ctx.currentTime, v0 = dipNow(now); // the music back up at once
    p.cancelScheduledValues(now); p.setValueAtTime(v0, now); p.setTargetAtTime(1, now, 0.05); SOFT.dip = { v0, t0: now, lo: v0, down: 1, t1: now, up: 0.05 };
  }
  if (x.el && !x.el.paused) x.el.pause();
  dlog('soft ID stopped: ' + why);
}
function softTick(S, c, now) {
  if (SOFT.on && SOFT.on.S !== S) softStop('tuned away');
  else if (SOFT.on && now > SOFT.on.end + 1) SOFT.on = null; // read
  if (A.held || A.blocked) { if (SOFT.on) softStop('paused'); return; }
  const x = softNext(S, c, now);
  if (!x || SOFT.last === x.key || (SOFT.on && SOFT.on.key === x.key)) return;
  const take = annSoft(ANN[S.key] || {}, x.n), late = now - x.at;
  if (!take) { if (SOFT.told !== x.key) { SOFT.told = x.key; dlog(`soft ID: ${S.call} has no plain legal ID on this page`); } return; }
  if (take.end - late < 1.5) return; // too little of the voice left to join
  if (A.duck) {
    const e = softBuf(S, take);
    if (late < -SOFT_AHEAD) return;
    if (!e.buf) { if (late >= 0 && SOFT.told !== x.key) { SOFT.told = x.key; dlog(`soft ID: ${S.call} ${take.id} not ready at the top of the hour; it joins when it is`); } return; }
    softStart(S, x, take, e.buf, late);
  } else if (A.voice) {
    if (A.voiceFile !== take.file && A.voice.paused) { A.voice.src = take.file; A.voiceFile = take.file; } // the minute before: loading
    if (late >= -0.05) softStart(S, x, take, null, late);
  }
}

function satCurve() { const n = 1024, c = new Float32Array(n); for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1; c[i] = Math.tanh(1.8 * x) / Math.tanh(1.8); } return c; }
function noiseBuffer(ctx) { const len = ctx.sampleRate * 3, b = ctx.createBuffer(1, len, ctx.sampleRate), d = b.getChannelData(0); let pink = 0; for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; pink = 0.97 * pink + 0.03 * w; d[i] = w * 0.5 + pink * 2.4; if (Math.random() < 0.00015) { const amp = (0.3 + Math.random() * 0.9) * (Math.random() < 0.5 ? -1 : 1); for (let k = 0; k < 50 && i + k < len; k++) d[i + k] += amp * Math.exp(-k / 7); } } return b; }
function initAudio() {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination);
  const sig = ctx.createGain(); sig.gain.value = 0; sig.connect(master);
  const toneIn = ctx.createGain();
  const hifi = ctx.createGain(); toneIn.connect(hifi); hifi.connect(sig);
  const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 300;
  const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 3300; lp.Q.value = 0.9;
  const sh = ctx.createWaveShaper(); sh.curve = satCurve();
  const am = ctx.createGain(); toneIn.connect(hp); hp.connect(lp); lp.connect(sh); sh.connect(am); am.connect(sig);
  const ns = ctx.createBufferSource(); ns.buffer = noiseBuffer(ctx); ns.loop = true;
  const nf = ctx.createBiquadFilter(); nf.type = 'bandpass'; nf.frequency.value = 1400; nf.Q.value = 0.5;
  const ng = ctx.createGain(); ng.gain.value = 0; ns.connect(nf); nf.connect(ng); ng.connect(master); ns.start();
  const wo = ctx.createOscillator(); wo.frequency.value = 600; const wg = ctx.createGain(); wg.gain.value = 0; wo.connect(wg); wg.connect(master); wo.start();
  const cs = ctx.createBufferSource(); cs.buffer = ns.buffer; cs.loop = true; cs.loopStart = 0.37; // shortwave's crashes: the same noise, from another point
  const cf = ctx.createBiquadFilter(); cf.type = 'bandpass'; cf.frequency.value = 900; cf.Q.value = 0.6;
  const cg = ctx.createGain(); cg.gain.value = 0; cs.connect(cf); cf.connect(cg); cg.connect(master); cs.start(0, 0.37);
  const el = new Audio(); el.preload = 'auto';
  let g = null, lim = null, wet = null, dry = null, dcb = null, pre = null, hum = null, duck = null, vg = null;
  if (ROUTE) {
    el.crossOrigin = 'anonymous'; g = ctx.createGain(); pre = ctx.createGain();
    const media = ctx.createMediaElementSource(el); media.connect(pre);
    hum = [0.5412, 1.3066].map((q) => { const f = ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 10; f.Q.value = q; return f; }); hum[0].connect(hum[1]); hum[1].connect(g);
    try { const [b, a] = hpCoeffs(ctx.sampleRate); dcb = ctx.createIIRFilter(b, a); pre.connect(dcb); dcb.connect(hum[0]); } catch (e) { dcb = null; pre.connect(hum[0]); }
    lim = ctx.createDynamicsCompressor(); for (const k of Object.keys(LIMITER)) lim[k].value = LIMITER[k];
    wet = ctx.createGain(); dry = ctx.createGain();
    // The soft legal ID (softTick): the program dips under the voice (duck), and the voice (vg) joins it past the
    // recording's own level and fades, where a station break would be, ahead of the limiter and the band's sound.
    duck = ctx.createGain(); vg = ctx.createGain();
    g.connect(duck); duck.connect(lim); lim.connect(wet); wet.connect(toneIn); duck.connect(dry); dry.connect(toneIn); vg.connect(lim); vg.connect(dry);
    wet.gain.value = LIM.on ? Math.pow(10, -makeupDb(LIMITER) / 20) : 0; dry.gain.value = LIM.on ? 0 : 1;
  }
  const keep = QS.get('keepalive') === '0' ? null : new Audio(); // on everywhere since 26 Nov; ?keepalive=0 turns it off for testing
  if (keep) { keep.loop = true; keep.preload = 'auto'; keep.addEventListener('timeupdate', () => { if (document.hidden) tick('media'); }); keep.addEventListener('pause', () => { if (R.on) dlog('keep-alive paused from outside'); }); }
  // Playing straight (an iPhone), the soft legal ID's voice has a player of its own, started by the power tap as the
  // keep-alive is (softTick).
  const voice = ROUTE ? null : new Audio();
  if (voice) { voice.preload = 'auto'; voice.addEventListener('ended', () => { if (SOFT.on && SOFT.on.el === voice) SOFT.on = null; }); voice.addEventListener('error', () => { if (SOFT.on && SOFT.on.el === voice) { dlog(`soft ID: ${SOFT.on.S.call} ${SOFT.on.take.id} wouldn't load on its player`); SOFT.on = null; } }); }
  Object.assign(A, { ctx, master, sig, toneIn, hifi, am, nf, ng, wo, wg, cg, el, g, dcb, pre, hum, lim, wet, dry, keep, duck, vg, voice });
  el.addEventListener('timeupdate', () => { if (document.hidden) tick('media'); });
  el.addEventListener('loadedmetadata', onMeta);
  el.addEventListener('playing', () => {
    A.lockRetry = 0;
    let note = '';
    if (A.seekAt) { const s = (performance.now() - A.seekAt) / 1000, lag = wantPos() - here(); A.seekAt = 0; if (!A.piece) noteLoad(s); note = ` after ${s.toFixed(1)} s, ${Math.abs(lag).toFixed(1)} s ${lag >= 0 ? 'behind' : 'ahead of'} the schedule`; }
    else if (A.kind === 'media' && A.shown !== A.src) note = ` from ${here().toFixed(1)} s (start point ${A.skip.toFixed(1)} s), ${sched(here())}`;
    if (A.kind === 'media' && A.shown !== A.src) { fadeIn(); archiveAnswered(A.src); }
    if (A.shown !== A.src) { A.shown = A.src; dlog('playing ' + A.kind + note); }
    else if (A.waitAt) dlog(`back after ${((performance.now() - A.waitAt) / 1000).toFixed(1)} s of buffering`); // for tools/check_log.js
    A.waitAt = 0;
  });
  el.addEventListener('waiting', () => { if (A.kind === 'media') { dlog('buffering'); A.waitAt = performance.now(); } });
  el.addEventListener('stalled', () => dlog('network stalled'));
  el.addEventListener('progress', () => { A.progAt = performance.now(); }); // data came: see stallCheck()
  el.addEventListener('ended', onEnded);
  el.addEventListener('error', onError);
  el.addEventListener('pause', onPause);
  el.addEventListener('play', () => { if (A.held) { A.held = false; setPlaybackState(); dlog('resumed'); render(); } });
  ctx.onstatechange = () => dlog('audio engine ' + ctx.state);
  if (IOS && navigator.audioSession) { try { navigator.audioSession.type = 'playback'; } catch (e) {} }
  applyTone();
  dlog('audio ' + (ROUTE ? 'through Web Audio' + (LIM.on ? ', limiter on' : ', limiter off') : 'direct') + (keep ? ', with keep-alive' : ''));
}
// Limiter on or off while playing, for comparing: the recording's gain changes with it (see LIMITER).
function setLimiter(on) {
  LIM.on = !!on && ROUTE;
  if (!A.g) return;
  ramp(A.wet.gain, LIM.on ? Math.pow(10, -makeupDb(LIMITER) / 20) : 0, 0.01); ramp(A.dry.gain, LIM.on ? 0 : 1, 0.01);
  A.lvl = gainOf(A.it); ramp(A.g.gain, A.fade * A.lvl, 0.01);
  dlog('limiter ' + (LIM.on ? 'on' : 'off') + (A.it && dbOf(A.it) ? `: ${dbOf(A.it) > 0 ? '+' : ''}${dbOf(A.it)} dB` : ''));
}
const ramp = (param, v, tc = 0.06) => param.setTargetAtTime(v, A.ctx.currentTime, tc);
function wake() { try { const p = A.ctx && A.ctx.state !== 'running' && A.ctx.resume(); if (p && p.catch) p.catch(() => {}); } catch (e) {} }
function applyTone() { if (!A.ctx) return; ramp(A.hifi.gain, R.tone === 'hifi' ? 1 : 0, 0.05); ramp(A.am.gain, R.tone === 'hifi' ? 0 : 1.3, 0.05); }
function applyBandNoise() { if (!A.ctx) return; if (R.band === 'AM') { A.nf.type = 'bandpass'; A.nf.frequency.value = 1400; A.nf.Q.value = 0.5; } else if (R.band === 'SW') { A.nf.type = 'bandpass'; A.nf.frequency.value = 1700; A.nf.Q.value = 0.3; } else { A.nf.type = 'highpass'; A.nf.frequency.value = 1800; A.nf.Q.value = 0.4; } }
// Shortwave's static: crashes of noise at random, a few a second, some longer, between stations and dying away as
// one comes in (A.swAmt, set by levels). Nothing is laid over a station tuned in: the recordings, made off the air,
// carry their own. Scheduled up to a second ahead on the crash gain.
function swCrashes() {
  if (!A.cg) return;
  const t = A.ctx.currentTime, amt = R.on && (R.band === 'SW' || (TUNED && TUNED.sky)) ? A.swAmt || 0 : 0; // and the skywave's crackle
  if (amt < 0.02) { if (A.cNext > t + 0.05) { A.cg.gain.cancelScheduledValues(t); A.cg.gain.setTargetAtTime(0, t, 0.02); } A.cNext = t; return; }
  if (!(A.cNext > t)) A.cNext = t + 0.05;
  while (A.cNext < t + 1) {
    const at = A.cNext, long = Math.random() < 0.15, len = long ? 0.25 + Math.random() * 0.4 : 0.015 + Math.random() * 0.1, p = amt * (0.3 + 0.7 * Math.random()) * (long ? 0.6 : 1);
    A.cg.gain.setValueAtTime(0.0001, at); A.cg.gain.exponentialRampToValueAtTime(p, at + 0.004); A.cg.gain.exponentialRampToValueAtTime(0.0001, at + len);
    A.cNext = at + len + 0.05 - Math.log(1 - Math.random()) * 0.55;
  }
}

