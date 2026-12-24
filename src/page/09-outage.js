// src/page/09-outage.js, part of the page's own script (audit M9): the Archive out of reach, please stand by, a recording that won't load, a seek that doesn't take.
// SPDX-License-Identifier: MPL-2.0
// The Archive out of reach. A recording that won't load may be one bad file, or the Archive (or this device's
// connection) being down: three different recordings failing within three minutes with none loading in between, a
// quick check that can't reach the Archive, or the device being offline all mean the latter. Then the card says so,
// the station's own sounds carry on, and the radio tries the program again every 30 s (and as soon as the device is
// back online) instead of giving up on the file, until one loads.
const OUTAGE = { fails: [], since: 0, why: '', probing: false, said: 0 }; // said: when the station last asked listeners to stand by
const archiveDown = () => OUTAGE.since > 0;
const fromArchive = (src) => /^https:\/\/archive\.org\//.test(src || '');
function outage(why) { if (OUTAGE.since) return; OUTAGE.since = nowS(); OUTAGE.why = why; dlog('the Archive looks out of reach: ' + why); render(); }
function archiveFailed(src) {
  if (!fromArchive(src)) return;
  if (navigator.onLine === false) return outage('this device is offline');
  const now = nowS(); OUTAGE.fails = OUTAGE.fails.filter((x) => now - x.at < 180 && x.src !== src).concat({ src, at: now });
  if (OUTAGE.fails.length >= 3) return outage('3 recordings failed within 3 minutes');
  if (OUTAGE.probing) return;
  OUTAGE.probing = true; const ac = new AbortController(), t = setTimeout(() => ac.abort(), 8000);
  // An opaque request: it fails only if the Archive can't be reached at all, whatever it answers.
  fetch('https://archive.org/metadata/' + src.split('/')[4] + '/metadata/identifier', { mode: 'no-cors', cache: 'no-store', signal: ac.signal })
    .then(() => {}, () => outage('a check could not reach the Archive'))
    .finally(() => { clearTimeout(t); OUTAGE.probing = false; });
}
function archiveAnswered(src) {
  if (!fromArchive(src)) return;
  OUTAGE.fails = [];
  if (OUTAGE.since) { OUTAGE.since = 0; OUTAGE.said = 0; BAD.clear(); BYTES.bad.clear(); dlog('the Archive is answering again'); render(); } // files that failed meanwhile weren't bad
}
// Please stand by (Matt's call of 10 Dec 2026). Once the Archive has been out of reach for a minute, the station's
// announcer says its name and dial and "We're experiencing technical difficulties. Please stand by." (its trouble
// take), and the interval signal carries on between; again every three minutes until the Archive answers. The take
// comes from this site, not the Archive, and the tuned station's is kept in memory, readied a few seconds after it's
// tuned in, since by the time it's needed the device may be off the network. Mission Control's is between its
// Quindar tones, as its other breaks are.
const STANDBY_AFTER = 60, STANDBY_EVERY = 180, STANDBY_READY = 5; // seconds
const STANDBY = { key: '', url: '', len: 0, tried: 0, want: '', wantAt: 0 };
const standbyTake = (S) => ((ANN[S.key] || {}).trouble || [])[0];
function standbyPrep(S) {
  const c = standbyTake(S);
  if (!c || (STANDBY.key === S.key && (STANDBY.url || performance.now() - STANDBY.tried < 60000))) return; // one that failed: again after a minute
  if (STANDBY.url) URL.revokeObjectURL(STANDBY.url);
  Object.assign(STANDBY, { key: S.key, url: '', len: 0, tried: performance.now() });
  fetch(c.file).then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); }).then(annDecode).then((b) => {
    const x = b.getChannelData(0), sr = b.sampleRate, pre = c.q ? Q_PRE : 0, end = Math.min(c.end, x.length / sr);
    const out = new Float32Array(Math.round((pre + end + (c.q ? Q_POST : ANN_TAIL)) * sr));
    out.set(x.subarray(0, Math.min(x.length, Math.round((end + ANN_TAIL) * sr), out.length - Math.round(pre * sr))), Math.round(pre * sr));
    if (c.q) quindar(out, sr, [[0, 2525], [pre + end + Q_POST - Q_LEN, 2475]]);
    if (STANDBY.key !== S.key) return; // tuned elsewhere meanwhile
    STANDBY.url = wavURL(out, sr); STANDBY.len = out.length / sr;
  }).catch((err) => dlog(`couldn't ready ${S.call}'s please stand by: ${(err && err.message) || err}`));
}
function standbyTick(now) {
  if (!TUNED) return;
  if (STANDBY.key !== TUNED.key || !STANDBY.url) {
    if (STANDBY.want !== TUNED.key) { STANDBY.want = TUNED.key; STANDBY.wantAt = now; }
    if (now - STANDBY.wantAt >= STANDBY_READY || archiveDown()) standbyPrep(TUNED);
  }
  if (!archiveDown() || A.kind !== 'interval' || now - OUTAGE.since < STANDBY_AFTER || now - OUTAGE.said < STANDBY_EVERY) return;
  if (STANDBY.key !== TUNED.key || !STANDBY.url) return;
  OUTAGE.said = now;
  carry(STANDBY.url, 'standby', now, STANDBY.len, false, `${TUNED.call} please stand by, after ${Math.round(now - OUTAGE.since)} s without the Archive`);
}
window.addEventListener('online', () => { if (archiveDown() && R.on && PLAY.key) { dlog('back online: trying the recording again'); PLAY.key = ''; } });
// What the page says while a recording that wouldn't load (titled t) gets filler in the slot of seg: until the
// next record or program starts, past any later parts of a record in parts on a music station, which get filler
// too.
function troubleFor(S, seg, t) {
  const nx = SCH.upcoming(S, nowS(), 1 + (S.type === 'music' && seg.part ? seg.part[1] - seg.part[0] : 0)).pop();
  return `${t ? '“' + t + '”' : 'This recording'} wouldn’t load, so here’s something else${nx ? ' until ' + fmtTime(nx.at) : ''}.`;
}
function onError() {
  const err = A.el.error;
  if (!R.on || !err) return;
  dlog(`load error ${err.code}${err.message ? ': ' + err.message : ''} (${A.kind})`);
  if (A.kind === 'silence' || A.kind === 'loading') return;
  if (A.piece) return pieceRefused();
  if (A.kind === 'standby') return bridge();
  if (A.kind === 'media') archiveFailed(A.src);
  if (A.kind === 'media' && archiveDown()) { A.retryKey = PLAY.key; A.retryAt = nowS() + 30; FILL = null; return bridge(); } // not this file's fault: try again in 30 s
  if ((A.kind === 'id' || A.kind === 'imaging') && PLAY.S) { const k = clip('id', PLAY.S); if (A.src !== k.url) return carry(k.url, A.kind, nowS(), k.len, false, `${PLAY.S.call} ${A.kind}: the chime instead`); } // a recording that won't load
  if (A.kind === 'news' && PLAY.seg && PLAY.seg.k === 'news') { const f = 'audio/news/' + PLAY.seg.nf; if (A.src !== f) return carry(f, 'news', PLAY.start, 0, false, `${PLAY.S.call} news: its day's file straight, the joined newscast wouldn't play`); } // then the interval signal
  if (filling() && A.src === ia(FILL.cur.it.id, FILL.cur.it.f)) { BAD.add(A.src); return startFiller(FILL.why, FILL.done); } // plan the rest again without it
  if (A.kind === 'media' && isMedia(PLAY.seg) && A.src === ia(PLAY.seg.id, PLAY.seg.f)) {
    const n = A.retries[PLAY.key] = (A.retries[PLAY.key] || 0) + 1;
    A.retryKey = PLAY.key; A.retryAt = n <= 2 ? nowS() + 8 : 0;
    if (n > 2) {
      TROUBLE = troubleFor(PLAY.S, PLAY.seg, PLAY.seg.t);
      BAD.add(A.src); return startFiller('it would not load');
    }
    TROUBLE = 'Technical difficulties: this recording would not load. Please stand by.';
  }
  bridge();
}

let TUNED = null, PEND = null, DETUNE = 0, PLAY = { key: '' }, TROUBLE = '', FILL = null;
const BAD = new Set(); // files that wouldn't load this visit
const segKey = (S, c) => S.key + ':' + c.week + ':' + c.i;
const isMedia = (seg) => seg && !!seg.f;
function startSeg(S, c, cont) {
  const seg = c.seg; TROUBLE = '';
  PLAY = { key: segKey(S, c), seg, S, start: c.start, warm: false, week: c.week }; FILL = null;
  A.fade = 1;
  const L = seg.lead || 0, what = `${S.call} ${seg.k}${seg.t ? ' “' + seg.t + '”' : ''} at ${Math.round(Math.max(0, c.off - L))} of ${Math.round(seg.d - L)} s`;
  // A later part of a record whose part before it wouldn't load gets the station's filler too (joinParts).
  const lost = isMedia(seg) ? lostPart(c.segs, c.i, BAD) : null;
  if (BYTES.on && !(byBytes(seg) && BYTES.on.key === pieceKey(seg))) { stopBytes(BYTES.on); BYTES.on = null; }
  if (lost) TROUBLE = troubleFor(S, seg, lost.t);
  else if (byBytes(seg)) startBytes(what, cont);
  else if (isMedia(seg)) carry(ia(seg.id, seg.f), 'media', c.start, 0, false, what, seg, cont);
  else if (seg.k === 'id' || seg.k === 'imaging') annStart(S, seg, c, cont && c.off > 0.5, what); // after a recording that ran late, from the start
  else if (seg.k === 'news') newsStart(S, seg, c, what);
  else { const k = clip('interval', S); carry(k.url, 'interval', c.start, k.len, true, what); }
  clip('id', S); clip('interval', S); annAhead(S, c);
  setMediaSession(S, seg);
  if (!justTold()) $('#sr').textContent = S.call + ' ' + S.fLabel + ': ' + describe(S, seg).title;
  if (lost) { dlog(`${S.call}: “${seg.t}” follows a part that wouldn’t load`); startFiller('the part before it would not load'); }
}
function warmNext(c) {
  for (let j = c.i + 1; j < Math.min(c.segs.length, c.i + 4); j++) {
    const nx = c.segs[j];
    // Warm the connection (and archive.org's redirect) for the next file, the way the carrier will ask for it.
    if (byBytes(nx)) return; // on its way already (bytesTick)
    if (isMedia(nx)) { const u = ia(nx.id, nx.f); if (u !== A.warmed) { A.warmed = u; try { fetch(u, { method: 'HEAD', mode: 'no-cors', credentials: ROUTE ? 'omit' : 'include' }).catch(() => {}); } catch (e) {} } return; }
  }
}
// A seek that doesn't take (audit A14, 14 Dec 2026): a server that answers a range request with the whole file, as a
// proxy or a carrier stripping ranges would, leaves the position where it was, and the page used to seek again five
// times a second for the rest of the slot (300 times a minute, its log full in three). A seek missed is one that, under
// three seconds on, finds the position nearer where it was than where it was sent; after three, the file plays on from
// where it is, said once in the log, and isn't sought in again.
const SEEK_MISSES = 3;
function resync(el, want) {
  if (A.noSeek) return;
  const now = performance.now(), s = A.seek, dt = s ? (now - s.at) / 1000 : 0;
  A.seekMiss = s && dt < 3 && Math.abs(el.currentTime - (s.from + dt)) < Math.abs(el.currentTime - (s.to + dt)) ? A.seekMiss + 1 : 0;
  if (A.seekMiss >= SEEK_MISSES) { A.noSeek = true; dlog(`seeking doesn't take in this file (${SEEK_MISSES} tries): playing it on from ${el.currentTime.toFixed(1)} s, ${sched(el.currentTime)}`); return; }
  dlog(`resync ${el.currentTime.toFixed(1)} → ${want.toFixed(1)} s`);
  A.seek = { at: now, from: el.currentTime, to: want }; A.sought = true;
  try { el.currentTime = want; } catch (e) {}
}
function maintain(S, c) {
  const seg = c.seg, el = A.el, left = seg.d - c.off;
  if (A.kind === 'media' && !A.held) {
    const want = wantPos(), off = here() - want;
    if (el.readyState >= 3 && !el.seeking && Math.abs(off) > 4) { if (A.piece) { dlog(`${sched(here())}: on from where it is`); if (BYTES.on) moreBytes(true); else PLAY.key = ''; return; } resync(el, want); }
    if (seg.cut && left < 5) A.fade = 0;
    fadeOutNearEnd(left);
    // Move on before the file runs out: a player sitting at its end is a stopped player. But a piece (its length is a guess,
    // where a browser gives one) and a recording whose sound goes on to its file's last moment (toLast) run out by
    // themselves (onEnded); the radio left the last half second off every one until 24 Dec 2026. With a phone's screen locked,
    // a recording is still left half a second early, unless it's one of 840's shows, which can say its last word in it.
    if (!A.piece && !(A.it && (A.it.rng || (toLast(A.it) && !(PHONE && document.hidden)))) && el.duration > 0 && isFinite(el.duration) && !el.paused && el.duration - el.currentTime < 0.5 && left > 1) { if (filling()) nextFiller(); else if (inGap()) { dlog('file ended in the gap before the next item'); bridge(); } else { dlog('file is shorter than its slot'); endedEarly(); } }
    else if (filling() && nowS() > FILL.cur.at + FILL.cur.it.d + 1) nextFiller(); // past its listed length: keep to the plan
  }
  if (el.paused && !A.held && !A.blocked && !el.ended) restartCarrier();
  if (left < 25 && !PLAY.warm) { PLAY.warm = true; warmNext(c); }
  bytesTick(c);
}
// The skywave (Matt's call of 10 Dec 2026): WEMP reaches the dial at night off the ionosphere from New York, so its
// signal swells and sinks over seconds, and a little static comes up as it sinks: slow sums of sines, from full
// strength to about 7 dB down, the same moment for every listener. The recordings themselves are clean. Web Audio only.
const skyFade = (t) => { const x = 0.5 * Math.sin(t * 0.37 + 1.3) + 0.3 * Math.sin(t * 0.153 + 0.4) + 0.2 * Math.sin(t * 0.061 + 2.1); return 0.45 + 0.55 * (0.5 + 0.5 * x); };
function levels(S, s) {
  const am = R.band === 'AM', sw = R.band === 'SW', locked = !!(TUNED && S === TUNED), on = locked ? Math.pow(s, 1.5) : 0;
  const skyOn = !!(locked && S.sky && A.g), sky = skyOn ? skyFade(nowS()) : 1, sunk = skyOn ? 1 - sky : 0; // sunk: how far it has faded, 0 to 0.55
  if (A.g) { ramp(A.sig.gain, on * sky, skyOn ? 0.25 : 0.05); ramp(A.g.gain, A.fade * A.lvl, A.fade ? 0.05 : 1.2); }
  else {
    const v = MUTE ? 0 : Math.min(1, on * A.fade * A.lvl * R.vol * R.vol * sleepGain()), mu = MUTE || !locked; if (Math.abs(A.el.volume - v) > 0.005) A.el.volume = v; if (A.el.muted !== mu) A.el.muted = mu;
    const vv = MUTE ? 0 : Math.min(1, on * R.vol * R.vol * sleepGain()); if (A.voice) { if (Math.abs(A.voice.volume - vv) > 0.005) A.voice.volume = vv; if (A.voice.muted !== mu) A.voice.muted = mu; } // the soft ID's player
  }
  const n = (am ? (R.tone === 'am' ? 0.035 : 0) : 0) + (am ? 0.4 : sw ? 0.3 : 0.28) * Math.pow(1 - s, 1.7) + (skyOn ? (0.015 + 0.06 * sunk) * on : 0);
  ramp(A.ng.gain, n, 0.05);
  // Off a station's frequency, its whistle: higher the further off, loudest halfway in. Shortwave's crashes die away as it comes in.
  if ((am || sw) && S && s > 0.03 && s < 0.97) { ramp(A.wo.frequency, am ? 140 + Math.abs(R.f.AM - S.f) * 150 : 180 + Math.abs(R.f.SW - S.f) * 110, 0.05); ramp(A.wg.gain, (sw ? 0.08 : 0.1) * s * (1 - s), 0.05); } else ramp(A.wg.gain, 0, 0.05);
  A.swAmt = sw ? 0.55 * Math.pow(1 - s, 1.5) : skyOn ? (0.03 + 0.1 * sunk) * on : 0; swCrashes();
  ramp(A.master.gain, MUTE ? 0 : R.vol * R.vol * sleepGain(), 0.08);
}
// The stations on a band's dial now: on 840, KOTW from its sign-on to its sign-off and WEMP the rest of the time
// (holds, src/engine/06-sun.js), so the dial, seek, the presets and tuning hand 840 over at sunrise and sunset.
function bandStations(b) { const t = nowS(); return STATIONS.filter((S) => S.band === b && holds(S, t)); }
// When 840 changes hands, the dial's call letters, the presets and the rows on the dial follow (focus stays on 840's
// row if it was there); the tuning follows on its own (tick), and the Radio Log lists each station's own hours.
let HOLDERS = '';
function holdersCheck() {
  const t = nowS(), k = STATIONS.filter((S) => S.sun && holds(S, t)).map((S) => S.key).join();
  if (k === HOLDERS) return;
  const was = HOLDERS; HOLDERS = k;
  if (!was) return;
  dlog(`840 changes hands: now ${k}`);
  const box = $('#rows'), el = document.activeElement, had = el && box.contains(el) ? STATIONS.find((S) => S.key === el.dataset.key) : null;
  box.innerHTML = '';
  drawDial(); renderPresets(); renderLog(); render();
  if (had) { const S = had.sun ? STATIONS.find((x) => x.sun && x.f === had.f && x.band === had.band && holds(x, t)) : had, row = S && box.querySelector(`.row[data-key="${S.key}"]`); if (row) row.focus(); }
}
setInterval(holdersCheck, 2000);
function signalOf(S, f) { const W = S.band === 'AM' ? 14 : S.band === 'SW' ? 25 : 0.32; const x = Math.abs(f - S.f) / W; return x >= 1 ? 0 : 1 - x * x; }
function strongest() { const f = R.f[R.band]; let best = null, s = 0; for (const S of bandStations(R.band)) { const v = signalOf(S, f); if (v > s) { s = v; best = S; } } return { S: best, s }; }
