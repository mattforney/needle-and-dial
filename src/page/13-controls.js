// src/page/13-controls.js, part of the page's own script (audit M9): the controls: power, the band switch, tuning, seek.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Controls ---------- */
function setBand(b, force) { if (R.band === b && !force) return; if (R.band !== b) R.f[b] = fAt(b, posOf(R.band, R.f[R.band])); R.band = b; for (const x of BANDS) $('#b' + x).setAttribute('aria-pressed', b === x); applyBandNoise(); drawDial(); save(); renderPresets(); }
function setTone(t) { R.tone = t; $('#tHi').setAttribute('aria-pressed', t === 'hifi'); $('#tAm').setAttribute('aria-pressed', t === 'am'); applyTone(); save(); }
let SWEEP = 0;
const CALM = matchMedia('(prefers-reduced-motion: reduce)'); // asked for less motion
// A station reached from a button (a preset, seek, a list, the band switch, power) is announced with what's on, for
// screen readers; on the dial or the knob their value already says where they are.
let TUNE_SAY = 0;
function sayTuned(S, now) { if (performance.now() - TUNE_SAY > 4000 || justTold()) return; TUNE_SAY = 0; const d = describe(S, SCH.at(S, now).seg); $('#sr').textContent = `${S.call} ${S.fLabel}, ${nameOf(S)}. ${d.kick ? d.kick + ': ' : ''}${d.title}`; }
// What a listener has just done to the presets is said at once, and stands a few seconds: the station they tuned a moment
// before, naming itself or its program then, would take its place.
let TOLD = -Infinity;
function tell(text) { TOLD = performance.now(); $('#sr').textContent = text; }
const justTold = () => performance.now() - TOLD < 3000;
function sweepTo(band, f, ms) { TUNE_SAY = performance.now(); setBand(band); cancelAnimationFrame(SWEEP); const f0 = R.f[band], t0 = performance.now(); ms = CALM.matches ? 1 : ms || 650; const step = (t) => { const k = Math.min(1, (t - t0) / ms), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2; R.f[band] = f0 + (f - f0) * e; drawNeedle(); if (k < 1) SWEEP = requestAnimationFrame(step); else { save(); renderPresets(); } }; SWEEP = requestAnimationFrame(step); }
function seek(dir) { const list = bandStations(R.band).sort((a, b) => a.f - b.f), f = R.f[R.band]; const tgt = dir > 0 ? (list.find(S => S.f > f + 0.05) || list[0]) : ([...list].reverse().find(S => S.f < f - 0.05) || list[list.length - 1]); sweepTo(R.band, tgt.f, 500 + Math.min(1100, Math.abs(tgt.f - f) / (RANGE[R.band][1] - RANGE[R.band][0]) * 2400)); }
// The band switch, and the B key, change the scale under the pointer, and say where it stands there.
function switchBand(b) { if (b === R.band) return; cancelAnimationFrame(SWEEP); TUNE_SAY = performance.now(); setBand(b); $('#sr').textContent = dialText(b, R.f[b]); }
function nudge(df) { cancelAnimationFrame(SWEEP); R.f[R.band] = clampF(R.band, R.f[R.band] + df); drawNeedle(); renderPresets(); }
function afc() { const { S, s } = strongest(); if (S && s > 0.3) sweepTo(R.band, S.f, 220); else save(); }
let warmT = 0;
function power(on) {
  on = on === undefined ? !R.on : on;
  if (on && !A.ctx) { try { initAudio(); } catch (e) { $('#card').innerHTML = '<div class="trouble">This browser could not start audio.</div>'; dlog('audio failed to start: ' + e); return; } }
  R.on = on; $('#radio').dataset.on = on; $('#power').setAttribute('aria-pressed', on);
  if (on) {
    SLEEP.touched = nowS(); SLEEP.from = SLEEP.offAt = 0;
    wake(); applyBandNoise(); warmT = nowS(); TUNE_SAY = performance.now() + 1200; TUNED = null; PEND = null; PLAY = { key: '' }; A.held = A.blocked = false;
    // Both players start inside the tap. Browsers that are strict about background audio
    // remember which players a tap started, and later let only those carry on.
    const k = clip('silence'); carry(k.url, 'silence', nowS(), k.len, true, 'silence (power on)');
    if (A.keep) { if (!A.keep.src) A.keep.src = k.url; A.keep.play().catch((e) => dlog('keep-alive refused: ' + e.name)); }
    if (A.voice) { A.voice.src = k.url; A.voiceFile = ''; const v = A.voice.play(); if (v && v.then) v.then(() => { if (!SOFT.on) A.voice.pause(); }, (e) => { if (e.name !== 'AbortError') dlog('soft ID player refused: ' + e.name); }); } // the soft ID's own (softTick); AbortError: an ID took it over at once
    clearInterval(power.iv); power.iv = setInterval(() => tick('timer'), 200);
    dlog('power on');
  } else {
    clearInterval(power.iv); softStop('the power off'); SLEEP.from = 0;
    if (A.ctx) { A.el.pause(); if (A.keep) A.keep.pause(); ramp(A.master.gain, 0, 0.05); setTimeout(() => { if (!R.on) A.ctx.suspend(); }, 300); }
    TUNED = null; PLAY = { key: '' }; FILL = null; A.retryAt = 0; dropBytes(); dlog('power off');
    if (UPDATE.build) { dlog('loading the newer build'); setTimeout(() => { if (!R.on) location.reload(); }, 400); } // checkBuild
  }
  setPlaybackState(); drawDial(); drawEye(0); render();
}
function knobDrag(el, onDelta) { let y0 = 0, x0 = 0, dragging = false; el.addEventListener('pointerdown', e => { dragging = true; y0 = e.clientY; x0 = e.clientX; el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing'; }); el.addEventListener('pointermove', e => { if (!dragging) return; const d = (y0 - e.clientY) + (e.clientX - x0); y0 = e.clientY; x0 = e.clientX; onDelta(d); }); const end = () => { if (dragging) { dragging = false; el.style.cursor = ''; onDelta(0, true); } }; el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end); el.addEventListener('lostpointercapture', end); window.addEventListener('blur', end); }
// On iPhone and iPad the carrier plays directly (Web Audio stops there when the screen locks), and a page
// can't set the volume of audio played that way: the phone's buttons do. The dial stays, at its default
// (which also sets the static between stations), dimmed; a tap says to use the phone's buttons.
const FIXED_VOL = IOS && !ROUTE;
function setVol(v) { if (FIXED_VOL) v = 0.75; R.vol = Math.min(1, Math.max(0, v)); $('#volKnob .ind').style.transform = `rotate(${-135 + R.vol * 270}deg)`; $('#volKnob').setAttribute('aria-valuenow', Math.round(R.vol * 100)); if (!FIXED_VOL) $('#volKnob').setAttribute('aria-valuetext', `${Math.round(R.vol * 100)} percent`); save(); } // a phone's own buttons: its words stay (below)
const tuneStep = () => R.band === 'AM' ? 1 : R.band === 'SW' ? 5 : 0.025;

