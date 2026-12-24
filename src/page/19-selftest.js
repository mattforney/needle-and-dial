// src/page/19-selftest.js, part of the page's own script (audit M9): the self-test (?selftest=1).
// SPDX-License-Identifier: MPL-2.0
/* ---------- Self-test: ?selftest=1 ---------- */
// The audio chain's measurements in this browser, rendered offline: the limiter (level unchanged below it,
// a tone over it held, clicks kept under full scale, music back right after a click), the 20 Hz high-pass
// (a DC offset taken out, 1 kHz untouched) and the fade (no thump where a recording off zero starts or
// stops). tools/test_playback.js runs them in Chrome on every build; a person can open the page in another
// browser to run them there.
async function selftest() {
  const L = LIMITER, back = Math.pow(10, -makeupDb(L) / 20), sr = 48000, lag = Math.round(0.006 * sr), dB = (v) => 20 * Math.log10(v), out = [];
  const z = (x, d) => (Math.abs(x) < 0.5 * Math.pow(10, -d) ? 0 : x).toFixed(d); // no -0.000
  const add = (ok, name, value, want) => out.push({ ok: !!ok, name, value, want });
  const Ctx = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  if (!Ctx) { add(false, 'Web Audio rendering', 'not available', 'OfflineAudioContext'); return { checks: out }; }
  const offline = (n) => new Ctx(1, n, sr);
  const render = async (secs, fill) => {
    const n = Math.round(secs * sr), ctx = offline(n), b = ctx.createBuffer(1, n, sr), x = new Float32Array(n); fill(x); b.copyToChannel(x, 0); // x stays ours: a browser may take over the buffer once it plays (Firefox does, as the spec says)
    const s = ctx.createBufferSource(), l = ctx.createDynamicsCompressor(), g = ctx.createGain(); s.buffer = b; for (const k of Object.keys(L)) l[k].value = L[k]; g.gain.value = back;
    s.connect(l); l.connect(g); g.connect(ctx.destination); s.start();
    return { x, y: (await ctx.startRendering()).getChannelData(0) };
  };
  const tone = (a, f = 1000) => (x) => { for (let i = 0; i < x.length; i++) x[i] = a(i) * Math.sin(2 * Math.PI * f * i / sr); };
  const peak = (y, from) => { let p = 0; for (let i = from; i < y.length; i++) p = Math.max(p, Math.abs(y[i])); return dB(p); };
  const a = await render(2, tone(() => 0.1)); let ex = 0, ey = 0; for (let i = sr; i < 1.9 * sr; i++) { ex += a.x[i - lag] ** 2; ey += a.y[i] ** 2; }
  const unity = 10 * Math.log10(ey / ex);
  add(Math.abs(unity) < 0.02, 'below the limiter, a recording plays at its own level', `${z(unity, 3)} dB`, 'within 0.02 dB of 0');
  const b = await render(3, tone((i) => (i < sr ? 0.01 : Math.pow(10, (L.threshold + 6) / 20)))), held = peak(b.y, sr);
  add(held < L.threshold + 0.6, 'a tone 6 dB over the limiter is held down', `${held.toFixed(2)} dBFS`, `under ${(L.threshold + 0.6).toFixed(1)} dBFS`);
  const click = Math.pow(10, (L.threshold + 7) / 20), every = Math.round(0.77 * sr);
  const c = await render(4, (x) => { tone(() => 0.1, 440)(x); for (let k0 = sr; k0 < x.length - 100; k0 += every) for (let k = 0; k < 48; k++) x[k0 + k] += click * Math.sin(Math.PI * (k + 0.5) / 48) * (k % 2 ? 1 : -1); });
  const clicks = peak(c.y, sr); add(clicks < -0.1, 'clicks 7 dB over the limiter stay under full scale', `${clicks.toFixed(2)} dBFS`, 'under -0.1 dBFS');
  const at = sr + every + lag + Math.round(0.2 * sr), n = Math.round(0.02 * sr); let e = 0; for (let i = at; i < at + n; i++) e += c.y[i] ** 2;
  const bed = dB(Math.sqrt(e / n) / (0.1 / Math.SQRT2)); add(bed > -0.5, 'music 200 ms after a click is back to its level', `${z(bed, 2)} dB`, 'within 0.5 dB');
  { // the dip itself: the deepest 5 ms window from 10 ms after the click, and how long the music stays more than 1 dB down
    const w = Math.round(0.005 * sr), from = sr + every + lag; let deep = 0, down = 0;
    for (let k = 2; k < 40; k++) { let ew = 0; for (let i = from + k * w; i < from + (k + 1) * w; i++) ew += c.y[i] ** 2; const v = dB(Math.sqrt(ew / w) / (0.1 / Math.SQRT2)); deep = Math.min(deep, v); if (v < -1) down = (k + 1) * 5; }
    add(deep > -12 && down <= 150, 'the music under a click dips briefly', `${z(deep, 1)} dB at most, back within 1 dB after ${down} ms`, 'no deeper than 12 dB, back within 150 ms');
  }
  let hpOk = true; try { const [ff, fb] = hpCoeffs(sr); offline(128).createIIRFilter(ff, fb); } catch (err) { hpOk = false; }
  if (!hpOk) { add(false, 'the 20 Hz high-pass', 'this browser has no IIR filter, so the page plays without it', 'an IIR filter'); }
  else {
    const hpRender = async (fill, gain) => {
      const n2 = 2 * sr, ctx = offline(n2), b2 = ctx.createBuffer(1, n2, sr), x = b2.getChannelData(0); fill(x);
      const s = ctx.createBufferSource(), [ff, fb] = hpCoeffs(sr), hp = ctx.createIIRFilter(ff, fb), g = ctx.createGain(), l = ctx.createDynamicsCompressor(), back2 = ctx.createGain();
      s.buffer = b2; g.gain.value = gain; for (const k of Object.keys(L)) l[k].value = L[k]; back2.gain.value = back; s.connect(hp); hp.connect(g); g.connect(l); l.connect(back2); back2.connect(ctx.destination); s.start();
      return (await ctx.startRendering()).getChannelData(0);
    };
    const yd = await hpRender((x) => { for (let i = 0; i < x.length; i++) x[i] = -0.33 + 0.1 * Math.sin(2 * Math.PI * 440 * i / sr); }, 2);
    let mean = 0, pd = 0; for (let i = sr; i < 2 * sr; i++) { mean += yd[i]; pd = Math.max(pd, Math.abs(yd[i])); } mean /= sr;
    add(Math.abs(mean) < 0.002 && Math.abs(dB(pd) - dB(0.2)) < 0.3, 'a recording a third of full scale off zero, turned up 6 dB, comes out centred and unlimited', `average ${z(mean, 4)}, peaks ${dB(pd).toFixed(2)} dBFS`, `average 0, peaks ${dB(0.2).toFixed(2)} dBFS`);
    const yk = await hpRender((x) => { for (let i = 0; i < x.length; i++) x[i] = 0.1 * Math.sin(2 * Math.PI * 1000 * i / sr); }, 1);
    let ek = 0; for (let i = sr; i < 2 * sr; i++) ek += yk[i] ** 2; const hpUnity = 10 * Math.log10(ek / sr / (0.01 / 2));
    add(Math.abs(hpUnity) < 0.02, 'the high-pass leaves 1 kHz alone', `${z(hpUnity, 3)} dB`, 'within 0.02 dB of 0');
    // Beauty and the Beast: a third of full scale off zero, starting at 0.5 s and stopping at 1.5 s, at +7.8 dB
    const thump = async (fade) => {
      const n2 = 2 * sr, ctx = offline(n2), b2 = ctx.createBuffer(1, n2, sr), x = b2.getChannelData(0);
      for (let i = Math.round(0.5 * sr); i < Math.round(1.5 * sr); i++) x[i] = -0.314;
      const s = ctx.createBufferSource(), pre = ctx.createGain(), [ff, fb] = hpCoeffs(sr), hp = ctx.createIIRFilter(ff, fb), g = ctx.createGain();
      s.buffer = b2; g.gain.value = Math.pow(10, 7.8 / 20); s.connect(pre); pre.connect(hp); hp.connect(g); g.connect(ctx.destination);
      if (fade) { pre.gain.setValueAtTime(0, 0.5); pre.gain.setTargetAtTime(1, 0.5, FADE); pre.gain.setValueAtTime(1, 1.1); pre.gain.setTargetAtTime(0, 1.15, FADE); }
      s.start(); const y = (await ctx.startRendering()).getChannelData(0); let pk = 0; for (const v of y) pk = Math.max(pk, Math.abs(v)); return dB(pk);
    };
    const raw = await thump(false), faded = await thump(true);
    add(raw > -5 && faded < -20, 'the fade takes out the thump where a recording off zero starts and stops', `${raw.toFixed(1)} dBFS without the fade, ${faded.toFixed(1)} with it`, 'under -20 dBFS with the fade');
  }
  // Station breaks in the stations' recorded voices, readied as the page readies them, by this browser's own
  // decoder: a legal ID with the chime after it, and every jingle within the shortest break it should fit
  // (8 s, a station of shows' top of the hour until 7 Dec). A decoder that left an MP3's padding on would
  // lengthen a jingle, and one too long for its break would play straight from its file instead.
  if (STATIONS.some((S) => ANN[S.key])) {
    const ready = (S, c, room) => new Promise((ok) => { const e = annPrep(S, c, room), t0 = performance.now(); (function poll() { if (e.ready || e.failed || performance.now() - t0 > 20000) ok(e); else setTimeout(poll, 50); })(); });
    const LS = STATIONS.find((S) => ((ANN[S.key] || {}).legal || []).length), lc = LS && ANN[LS.key].legal[0];
    if (lc) {
      const e = await ready(LS, lc, ID);
      add(e.ready && e.chime && e.used <= ID + 0.05, 'a recorded legal ID readies, with the chime after it', e.ready ? `${LS.call} ${lc.id}: ${e.used.toFixed(2)} s of a ${ID} s break, ${e.chime ? 'the chime after the voice' : 'no chime'}` : `${LS.call} ${lc.id}: not ready`, `ready, the chime after the voice, within ${ID} s`);
    }
    let n = 0, over = 0, tight = null; const bad = [];
    for (const S of STATIONS) for (const j of ((ANN[S.key] || {}).top || []).filter((x) => x.jingle)) {
      const room = [8, ID].find((r) => annFits(j, r));
      if (!room) continue;
      const e = await ready(S, j, room); n++;
      if (!e.ready) { bad.push(`${S.call} ${j.id} not ready`); continue; }
      over = Math.max(over, e.used - j.end);
      const spare = room + 0.05 - e.used;
      if (!tight || spare < tight.spare) tight = { spare, what: `${S.call} ${j.id} in ${room} s` };
      if (spare < 0 || e.chime) bad.push(`${S.call} ${j.id}: ${e.used.toFixed(3)} s in ${room} s${e.chime ? ', with the chime' : ''}`);
    }
    if (n) add(!bad.length, 'every jingle readies whole within its shortest break, with no chime', bad.length ? bad.join('; ') : `${n} jingles, decoding added ${Math.round(over * 1000)} ms at most; the tightest, ${tight.what}, has ${tight.spare.toFixed(3)} s to spare`, 'each ready, within its break');
  }
  return { checks: out };
}
function runSelftest() {
  const box = document.createElement('section'); box.className = 'selftest'; box.id = 'selftest';
  box.innerHTML = '<h2>Audio self-test</h2><p id="stRun">Measuring the audio chain in this browser…</p>';
  document.body.prepend(box);
  selftest().then((r) => {
    const n = r.checks.filter((c) => c.ok).length, all = n === r.checks.length;
    const head = `Needle & Dial audio self-test · build ${BUILD} · ${navigator.userAgent}`;
    const text = [head, ...r.checks.map((c) => `${c.ok ? 'PASS' : 'FAIL'}  ${c.name}: ${c.value}${c.ok ? '' : ` (wanted ${c.want})`}`), all ? `All ${n} passed.` : `${r.checks.length - n} of ${r.checks.length} failed.`].join('\n');
    $('#stRun').textContent = (all ? `All ${n} checks passed in this browser.` : `${r.checks.length - n} of ${r.checks.length} checks failed in this browser.`) + (ROUTE ? '' : ' (This browser plays the radio straight, without this chain; the measurements show what it would do.)');
    const ul = document.createElement('ul');
    for (const c of r.checks) { const li = document.createElement('li'); li.className = c.ok ? 'pass' : 'fail'; const b = document.createElement('b'); b.textContent = c.ok ? 'PASS' : 'FAIL'; const t = document.createElement('span'); t.textContent = `${c.name}: ${c.value}${c.ok ? '' : ` (wanted ${c.want})`}`; li.append(b, t); ul.append(li); }
    const btn = document.createElement('button'); btn.type = 'button'; btn.textContent = 'Copy results';
    const ta = document.createElement('textarea'); ta.rows = 8; ta.readOnly = true; ta.value = text;
    const note = document.createElement('p'); note.setAttribute('aria-live', 'polite');
    btn.addEventListener('click', () => { const shown = () => { ta.style.display = 'block'; ta.select(); note.textContent = 'Select the text above and copy it.'; }; try { navigator.clipboard.writeText(text).then(() => { note.textContent = 'Copied.'; }, shown); } catch (err) { shown(); } });
    box.append(ul, btn, ta, note);
    dlog('self-test: ' + (all ? `all ${n} passed` : `${r.checks.length - n} failed: ` + r.checks.filter((c) => !c.ok).map((c) => c.name).join('; ')));
  }).catch((err) => { $('#stRun').textContent = 'The self-test could not run in this browser: ' + (err && err.message || err); });
}
