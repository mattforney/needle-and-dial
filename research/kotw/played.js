// What a browser really plays of the page of clips (listen/kotw.html), recorded and set against the recordings
// themselves. aired.js finds that each half comes, is as long as it should be and has sound in it; this finds which seconds
// of the recording are heard, to a hundredth of a second: whether a clip stops on the second it was given, comes back on
// its own, and has nothing missing in between (Matt's marks of 24 Dec 2026: half of 27 clips cut off "a second or two early").
//
//   node research/kotw/played.js chromium|firefox|webkit|msedge|chrome [https://needleanddial.com/preview/dial-840/] [--out DIR]
//
// It presses Play as a listener does, several pages at a time each with a run of the clips, and records what goes to the
// speakers and what the player gives it before the page's fades (Web Audio, no microphone and no speakers needed). Then it
// decodes the same stretch from the Archive's bytes, a little more of it either side, and finds the one in the other.
// --out keeps each half as heard (WAV, 16,000 samples a second), for listen.py to say what words are in it.
'use strict';
const fs = require('fs'), path = require('path'), pw = require('playwright-core');
const args = process.argv.slice(2), out = args.includes('--out') ? args.splice(args.indexOf('--out'), 2)[1] : '';
const [engine = 'chromium', SITE = 'https://needleanddial.com/preview/dial-840/'] = args;
const PAGES = 3, RATE = 16000, LATE = 0.03, ALIKE = 0.5; // pages at a time; samples a second compared; seconds an edge may be off; and how alike the sound must be to say where it is, if it isn't where it should be
const NEAR = 0.3, SLIP = 0.1; // seconds either side of where it should be that it's looked for first; and seconds that may go missing in a half: a machine with no sound card drops a few hundredths
const LOADING = fs.readFileSync(path.join(__dirname, '../../src/page/08-bytes.js'), 'utf8').split("// ---- the radio's own part")[0]; // the page of clips' own
const LAUNCH = { firefox: { firefoxUserPrefs: { 'media.autoplay.default': 0 } }, webkit: {} }[engine] || { args: ['--autoplay-policy=no-user-gesture-required'], ...(engine === 'chromium' ? {} : { channel: engine }) };

// In the page before its own script: the sound of the player and of the page, sample by sample, each with its moment.
const TAP = () => {
  const T = window.tap = { blocks: [], events: [], rate: 0, ctx: null }, connect = AudioNode.prototype.connect, made = AudioContext.prototype.createMediaElementSource;
  let source = null;
  AudioContext.prototype.createMediaElementSource = function (el) { source = made.call(this, el); T.el = el; for (const k of ['playing', 'waiting', 'stalled', 'ended', 'pause']) el.addEventListener(k, () => T.events.push([k, this.currentTime, el.currentTime])); return source; };
  AudioNode.prototype.connect = function (to, ...more) {
    if (to instanceof AudioDestinationNode && source && this !== T.end && !T.ctx) {
      const c = T.ctx = this.context, both = c.createChannelMerger(2), rec = T.end = c.createScriptProcessor(4096, 2, 1), mono = () => { const g = c.createGain(); g.channelCount = 1; g.channelCountMode = 'explicit'; return g; }, before = mono(), after = mono();
      T.rate = c.sampleRate; connect.call(source, before); connect.call(before, both, 0, 0); connect.call(this, after); connect.call(after, both, 0, 1); connect.call(both, rec);
      rec.onaudioprocess = (e) => { T.blocks.push([e.playbackTime, new Float32Array(e.inputBuffer.getChannelData(0)), new Float32Array(e.inputBuffer.getChannelData(1))]); };
      connect.call(rec, c.destination);
    }
    return connect.call(this, to, ...more);
  };
};
// A run of clips from the i-th on, played by themselves after one press, until `halves` of them have ended
const RUN = async (halves) => {
  const T = window.tap, wait = (ms) => new Promise((ok) => setTimeout(ok, ms)), t0 = performance.now(), ends = () => T.events.filter((e) => e[0] === 'ended').length;
  while (ends() < halves && performance.now() - t0 < halves * 25000 + 60000) await wait(200);
  await wait(600); if (!document.getElementById('a').paused) document.getElementById('pause').click();
  const b64 = (x) => { const v = new Uint8Array(Int16Array.from(x, (s) => Math.max(-1, Math.min(1, s)) * 32767).buffer); let s = ''; for (let k = 0; k < v.length; k += 32768) s += String.fromCharCode(...v.subarray(k, k + 32768)); return btoa(s); };
  const join = (k) => { const x = new Float32Array(T.blocks.length * 4096); T.blocks.forEach((b, n) => x.set(b[k], n * 4096)); return x; };
  return { rate: T.rate, events: T.events, at: T.blocks.map((b) => b[0]), before: b64(join(1)), after: b64(join(2)) };
};
// The same half from its bytes, up to 2 s more either side, as samples; runs in the page
const REAL = `(async ([u, by, from, to, rate]) => {
  ${LOADING}
  const L = loadBytes(u, by, from, to); while (!L.done) { if (!tendBytes(L)) return { error: L.failed }; await new Promise((ok) => setTimeout(ok, 100)); }
  const x = frameAt(L, Math.max(L.n * MARK, from - 2)), y = frameAt(L, to + 2), d = await new OfflineAudioContext(1, 1, rate).decodeAudioData(L.buf.slice(x.p, y.p).buffer);
  const m = new Float32Array(d.length); for (let c = 0; c < d.numberOfChannels; c++) d.getChannelData(c).forEach((s, k) => { m[k] += s / d.numberOfChannels; });
  const v = new Uint8Array(Int16Array.from(m, (s) => Math.max(-1, Math.min(1, s)) * 32767).buffer); let s = ''; for (let k = 0; k < v.length; k += 32768) s += String.fromCharCode(...v.subarray(k, k + 32768));
  return { from: x.s, to: y.s, pcm: btoa(s) };
})`;
const pcm = (b) => { const v = Buffer.from(b, 'base64'); return Float32Array.from(new Int16Array(v.buffer, v.byteOffset, v.length >> 1), (s) => s / 32768); };
// Fewer samples a second, each the mean of those it stands for
const slower = (x, rate) => { const n = Math.floor(x.length * RATE / rate), y = new Float32Array(n); for (let k = 0; k < n; k++) { const a = Math.floor(k * rate / RATE), b = Math.max(a + 1, Math.floor((k + 1) * rate / RATE)); let s = 0; for (let j = a; j < b; j++) s += x[j]; y[k] = s / (b - a); } return y; };
// Where in x the samples y lie: [how many samples in, how alike they are, 0 to 1]. Where they should be (near), if they're
// about as alike there as anywhere: a tune plays the same bar again
function find(y, x, near) {
  let best = [0, -1], close = [0, -1], yy = 0; for (const s of y) yy += s * s;
  const step = 4, at = (k, j) => { let xy = 0, xx = 0; for (let i = 0; i < y.length; i += j) { xy += y[i] * x[k + i]; xx += x[k + i] * x[k + i]; } return xy / Math.sqrt(xx * yy / j + 1e-12); };
  for (let k = 0; k + y.length <= x.length; k += 1) { const r = at(k, step); if (r > best[1]) best = [k, r]; if (Math.abs(k - near) < NEAR * RATE && r > close[1]) close = [k, r]; }
  const k = close[1] > 0.8 * best[1] ? close[0] : best[0]; return [k, at(k, 1)];
}
// Whether x has nothing to hear from sample a to sample b
const still = (x, a, b) => { const w = RATE / 200; for (let k = a; k < b; k += w) if (level(x, k, k + w) > 4e-4) return false; return true; };
const level = (x, a, b) => { let e = 0; for (let k = Math.max(0, a); k < Math.min(b, x.length); k++) e += x[k] * x[k]; return Math.sqrt(e / Math.max(1, b - a)); };
const wav = (x) => { const h = Buffer.alloc(44); h.write('RIFF'); h.writeUInt32LE(36 + x.length * 2, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(RATE, 24); h.writeUInt32LE(RATE * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(x.length * 2, 40); return Buffer.concat([h, Buffer.from(Int16Array.from(x, (s) => Math.max(-1, Math.min(1, s)) * 32767).buffer)]); };

(async () => {
  const browser = await pw[engine in pw ? engine : 'chromium'].launch(LAUNCH), open = async () => { const c = await browser.newContext({ bypassCSP: true }), p = await c.newPage(); await p.addInitScript(TAP); await p.goto(new URL('listen/kotw.html', SITE).href, { waitUntil: 'load' }); return p; };
  console.log(engine, browser.version(), SITE);
  const first = await open(), S = await first.evaluate(() => JSON.parse(document.getElementById('data').textContent)), each = Math.ceil(S.length / PAGES), rows = [];
  if (out) fs.mkdirSync(out, { recursive: true });
  await Promise.all(Array.from({ length: Math.ceil(S.length / each) }, async (_, n) => {
    const mine = S.slice(n * each, (n + 1) * each), halves = mine.flatMap((x, k) => [['stop', x.a, x.p], ['return', x.b, x.q]].filter((h) => h[1]).map((h) => ({ x, i: n * each + k, which: h[0], span: h[1], by: h[2] })));
    const page = await open(); await page.click(`[data-p="${n * each}"]`); // a press like a listener's: no browser lets a page make a sound without one
    const R = await page.evaluate(RUN, halves.length), before = slower(pcm(R.before), R.rate), after = slower(pcm(R.after), R.rate);
    const gap = R.at.slice(1).findIndex((t, k) => Math.abs(t - R.at[k] - 4096 / R.rate) > 0.002), zero = R.at[0], starts = R.events.filter((e) => e[0] === 'playing'), ends = R.events.filter((e) => e[0] === 'ended'), idx = (t) => Math.round((t - zero) * RATE);
    if (gap >= 0) console.log(`page ${n + 1}: the recording of it has a gap of ${(R.at[gap + 1] - R.at[gap] - 4096 / R.rate).toFixed(3)} s, ${(R.at[gap] - zero).toFixed(1)} s in`);
    for (const [k, h] of halves.entries()) {
      const row = { i: h.i, what: `${h.x.n}, ${h.x.w}, ${h.which}` }; rows.push(row);
      if (!ends[k]) { row.error = 'it never ended'; continue; }
      if (!R.rate || ends[k][1] === 0) { row.error = 'nothing of it could be recorded'; continue; }
      const s = starts.filter((e) => e[1] < ends[k][1] && (!k || e[1] > ends[k - 1][1])), a = idx(s[0][1]) - RATE / 2, b = idx(ends[k][1]) + RATE / 2, B = before.subarray(Math.max(0, a), b), A = after.subarray(Math.max(0, a), b);
      const real = await first.evaluate(`${REAL}(${JSON.stringify([h.x.u, h.by, ...h.span, RATE])})`); if (real.error) { row.error = real.error; continue; }
      const X = pcm(real.pcm), want = h.span[1] - h.span[0];
      // The player's sound, a second and a half of it near each end, in the recording's
      const loud = (from, dir) => { let best = from; for (let j = 0; j < 8; j++) { const p = from + dir * j * RATE / 4; if (p >= 0 && p + 1.5 * RATE <= B.length && level(B, p, p + 1.5 * RATE) > 0.004) return p; best = p; } return Math.max(0, best); };
      let on = 0; while (on < B.length && Math.abs(B[on]) < 1e-4) on++; let off = B.length; while (off > 0 && Math.abs(B[off - 1]) < 1e-4) off--;
      const pa = loud(on + 0.3 * RATE | 0, 1), pb = loud(Math.max(0, off - 1.7 * RATE | 0), -1), place = (s) => Math.round((s - real.from) * RATE), [fa, ra] = find(B.subarray(pa, pa + 1.5 * RATE), X, place(h.span[0] - 0.15) + pa - on), [fb, rb] = find(B.subarray(pb, pb + 1.5 * RATE), X, place(h.span[1]) + pb - off);
      const sec = (p, f, q) => real.from + (f - p + q) / RATE; // the recording's second at sample q of the half as heard
      // The page's sound against the player's: where it comes up to half, and goes under half
      const ratio = (q) => { const w = RATE / 200, x = level(B, q - w, q + w); return x < 2e-4 ? NaN : level(A, q - w, q + w) / x; };
      let up = NaN, down = NaN, met = false; for (let q = on; q < off; q += RATE / 200) { const r = ratio(q); if (isNaN(r)) continue; if (isNaN(up) && r > 0.5) up = met ? q : on; met = true; if (r > 0.5) down = q; } // up from the start, where the recording has nothing to hear there
      const heardFrom = sec(pa, fa, up), heardTo = sec(pb, fb, down);
      Object.assign(row, { from: h.span[0], to: h.span[1], starts: heardFrom, ends: heardTo, quiet: [still(X, place(h.span[0]), place(heardFrom)), still(X, place(heardTo), place(h.span[1] - 0.06))], alike: [ra, rb], slip: (fb - pb) / RATE - (fa - pa) / RATE, last: sec(pb, fb, off), stalls: R.events.filter((e) => (e[0] === 'waiting' || e[0] === 'stalled') && e[1] > s[0][1] && e[1] < ends[k][1]).length, heard: (ends[k][1] - s[0][1]) - want });
      if (out) fs.writeFileSync(path.join(out, `${String(h.i).padStart(2, '0')}_${h.which}.wav`), wav(A));
    }
    await page.context().close();
  }));
  await browser.close();
  rows.sort((x, y) => x.i - y.i);
  let wrong = 0;
  for (const r of rows) {
    if (r.error) { wrong++; console.log(`FAIL ${r.what}: ${r.error}`); continue; }
    const a = r.starts - r.from, b = r.ends - r.to, good = Math.abs(r.slip) < SLIP && (Math.abs(a) < LATE + 0.05 || (a > 0 && r.quiet[0])) && b < LATE && (b > -0.06 - LATE || r.quiet[1]), unsure = !good && Math.min(...r.alike) < ALIKE; if (!good && !unsure) wrong++;
    console.log(`${good ? 'ok  ' : unsure ? 'WHAT' : 'FAIL'} ${r.what}: heard from ${a >= 0 ? '+' : ''}${a.toFixed(3)} s to ${b >= 0 ? '+' : ''}${b.toFixed(3)} s of what it was given; alike ${r.alike.map((x) => x.toFixed(3)).join(' and ')}, slipped ${r.slip.toFixed(3)} s in between; the player's own sound ends at ${(r.last - r.to).toFixed(3)}; stalls ${r.stalls}`);
  }
  console.log(wrong ? `${wrong} of ${rows.length} WRONG` : `all ${rows.length} halves are heard on their seconds`);
  process.exit(wrong ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
