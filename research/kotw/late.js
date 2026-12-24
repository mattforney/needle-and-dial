// SPDX-License-Identifier: MPL-2.0
// How far behind its player's clock a recording's sound comes out of Web Audio, in Safari itself and in the other browsers.
// The radio fades a recording out, and moves on, by what the player says (currentTime, ended). Where the sound comes later
// than that, as in Safari's engine on a Mac (played.js, 24 Dec 2026), every recording loses that much of its ending, unless
// the page takes it into account (LATE, src/page/06-sounds.js): this says how much.
//
//   node research/kotw/late.js safari|webkit|chromium|firefox|msedge|chrome
//
// It plays noise of its own making at several sample rates, and one of the announcer's MP3s, with a player like the radio's
// (one for all of them), from the start, after a jump, after a pause, and to the end. An AudioWorklet notes what comes out,
// sample by sample, and the page finds in the noise the second that's heard while the player says another. Safari is driven
// by its own safaridriver (a Mac's; `sudo safaridriver --enable` once), the others by Playwright.
'use strict';
const fs = require('fs'), path = require('path'), http = require('http'), { spawn } = require('child_process');
const engine = process.argv[2] || 'chromium', MP3 = path.join(__dirname, '../../audio/jingles/whodunit/jingle-2.mp3');
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));

// In the page, from a press: everything measured, as [[what, seconds late, …], …]
const MEASURE = async () => {
  const wait = (ms) => new Promise((ok) => setTimeout(ok, ms)), ctx = new AudioContext(), el = new Audio(), out = [], RATES = [8000, 32000, 44100, 48000], LONG = 11;
  ctx.resume(); el.crossOrigin = 'anonymous';
  // Noise, the same every time, as a WAV: no stretch of it is like another
  const noise = (sr) => { const n = LONG * sr, v = new DataView(new ArrayBuffer(44 + n * 2)), tag = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); }; let r = 1; const next = () => { r = (r + 0x6d2b79f5) | 0; let t = Math.imul(r ^ (r >>> 15), 1 | r); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; tag(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); tag(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); tag(36, 'data'); v.setUint32(40, n * 2, true); for (let i = 0; i < n; i++) v.setInt16(44 + i * 2, (next() - 0.5) * 6000, true); return new Blob([v.buffer], { type: 'audio/wav' }); };
  const files = RATES.map((sr) => [sr + ' a second, its own WAV', noise(sr), sr]).concat([['24000 a second, an MP3', await (await fetch('x.mp3')).blob(), 24000], ['24000 a second, an MP3 from its address', 'x.mp3', 24000]]);
  // The first has to be asked for in the press itself; then the player is the page's to use
  el.src = URL.createObjectURL(files[0][1]); const first = el.play();
  const code = "registerProcessor('tap', class extends AudioWorkletProcessor { constructor() { super(); this.n = 0; this.b = new Float32Array(1024); } process(i) { if (!this.n) this.f = currentFrame; if (i[0][0]) this.b.set(i[0][0], this.n); this.n += 128; if (this.n === 1024) { this.port.postMessage([this.f, this.b]); this.b = new Float32Array(1024); this.n = 0; } return true; } })";
  await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([code], { type: 'text/javascript' })));
  const tap = new AudioWorkletNode(ctx, 'tap', { channelCount: 1, channelCountMode: 'explicit' }), quiet = ctx.createGain(); quiet.gain.value = 0;
  let heard = [], clock = [], says = []; tap.port.onmessage = (e) => heard.push(e.data);
  ctx.createMediaElementSource(el).connect(tap); tap.connect(quiet); quiet.connect(ctx.destination);
  for (const k of ['playing', 'pause', 'seeked', 'waiting', 'ended']) el.addEventListener(k, () => says.push([k, ctx.currentTime, el.currentTime]));
  setInterval(() => clock.push([ctx.currentTime, el.currentTime]), 10); await first; const fs = ctx.sampleRate;
  const said = (t) => { let k = clock.findIndex((c) => c[0] > t); if (k < 1) return NaN; const [a, b] = [clock[k - 1], clock[k]]; return a[1] + (b[1] - a[1]) * (t - a[0]) / Math.max(1e-6, b[0] - a[0]); };
  for (const [what, file, sr] of files) {
    const blob = typeof file === 'string' ? await (await fetch(file)).blob() : file, x = (await ctx.decodeAudioData(await blob.arrayBuffer())).getChannelData(0), long = x.length / fs;
    heard = []; clock = []; says = []; el.src = typeof file === 'string' ? file : URL.createObjectURL(file); await el.play();
    const marks = [['from the start', ctx.currentTime]]; await wait(2200);
    el.currentTime = long * 0.4; await wait(100); marks.push(['after a jump', ctx.currentTime]); await wait(1800);
    el.pause(); await wait(700); await el.play(); marks.push(['after a pause', ctx.currentTime]); await wait(1600);
    if (long - el.currentTime > 2.2) { el.currentTime = long - 2; await wait(100); marks.push(['near the end', ctx.currentTime]); }
    for (let i = 0; i < 100 && !el.ended; i++) await wait(50); marks.push(['', ctx.currentTime]); await wait(1500);
    // What's heard over a block, found in the recording between two seconds behind the player's clock and a third of one ahead
    const lateAt = ([f, b]) => { const s = said(f / fs); let e = 0; for (const v of b) e += v * v; if (!(s >= 0) || e < 1e-4) return null; let best = [0, 0]; for (let p = Math.max(0, Math.round((s - 2.2) * fs)); p < Math.min(x.length - 1024, (s + 0.35) * fs); p++) { let xy = 0, xx = 1e-9; for (let i = 0; i < 1024; i += 4) { xy += b[i] * x[p + i]; xx += x[p + i] * x[p + i]; } const r = xy / Math.sqrt(xx); if (r > best[1]) best = [p, r]; } let ee = 0; for (let i = 0; i < 1024; i += 4) ee += b[i] * b[i]; return best[1] / Math.sqrt(ee) > 0.6 ? s - best[0] / fs : null; };
    const at = {}; for (let k = 0; k + 1 < marks.length; k++) { const blocks = heard.filter((h) => h[0] / fs > marks[k][1] + 0.75 && h[0] / fs < marks[k + 1][1] - 0.4), found = []; for (let j = 0; j < 4 && blocks.length; j++) { const l = lateAt(blocks[Math.floor((j + 0.5) * blocks.length / 4)]); if (l != null) found.push(+l.toFixed(3)); } at[marks[k][0]] = found; }
    const loud = heard.filter((h) => h[1].some((v) => Math.abs(v) > 1e-4)), end = says.find((s) => s[0] === 'ended'), play = says.find((s) => s[0] === 'playing');
    out.push({ what, sr, long: +long.toFixed(3), at, first: loud.length && play ? +(loud[0][0] / fs - play[1]).toFixed(3) : null, last: loud.length && end ? +((loud[loud.length - 1][0] + 1024) / fs - end[1]).toFixed(3) : null });
  }
  return { rate: fs, agent: navigator.userAgent, vendor: navigator.vendor, out };
};
const PAGE = `<!doctype html><title>late</title><button id="go">Go</button><script>const MEASURE = ${MEASURE};document.getElementById('go').onclick = () => { MEASURE().then((r) => { window.result = r; }, (e) => { window.result = { error: String(e && e.stack || e) }; }); };</script>`;

// Safari, by its own driver (WebDriver's few requests that this needs)
async function safari(url) {
  const port = 4445, driver = spawn('safaridriver', ['-p', String(port)], { stdio: 'inherit' });
  const call = async (method, where, body) => { const r = await fetch(`http://localhost:${port}${where}`, { method, headers: { 'content-type': 'application/json' }, body: body && JSON.stringify(body) }), v = (await r.json()).value; if (v && v.error) throw new Error(`${v.error}: ${v.message}`); return v; };
  for (let i = 0; i < 50; i++) { try { await call('GET', '/status'); break; } catch (e) { await wait(200); } }
  const s = await call('POST', '/session', { capabilities: { alwaysMatch: { browserName: 'safari' } } }), at = `/session/${s.sessionId}`;
  await call('POST', at + '/url', { url }); const b = await call('POST', at + '/element', { using: 'css selector', value: '#go' }); await call('POST', `${at}/element/${Object.values(b)[0]}/click`, {});
  return { version: `${s.capabilities.browserVersion} on ${s.capabilities.platformName} ${s.capabilities['safari:platformVersion'] || ''}`, read: () => call('POST', at + '/execute/sync', { script: 'return window.result || null;', args: [] }), close: async () => { await call('DELETE', at); driver.kill(); } };
}
async function other(url) {
  const pw = require('playwright-core'), browser = await pw[engine in pw ? engine : 'chromium'].launch(engine === 'firefox' ? { firefoxUserPrefs: { 'media.autoplay.default': 0 } } : engine in pw ? {} : { channel: engine }), page = await browser.newPage();
  await page.goto(url); await page.click('#go');
  return { version: browser.version(), read: () => page.evaluate(() => window.result || null), close: () => browser.close() };
}

(async () => {
  const mp3 = fs.readFileSync(MP3), server = http.createServer((q, r) => {
    if (q.url !== '/x.mp3') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end(PAGE); }
    const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''), a = m ? +m[1] : 0, z = m && m[2] ? Math.min(+m[2], mp3.length - 1) : mp3.length - 1;
    r.writeHead(m ? 206 : 200, { 'content-type': 'audio/mpeg', 'accept-ranges': 'bytes', 'content-length': z - a + 1, ...(m ? { 'content-range': `bytes ${a}-${z}/${mp3.length}` } : {}) }); r.end(mp3.subarray(a, z + 1));
  });
  await new Promise((ok) => server.listen(8766, ok));
  const b = await (engine === 'safari' ? safari : other)('http://localhost:8766/'); console.log(engine, b.version);
  let R = null; for (let i = 0; i < 300 && !R; i++) { await wait(1000); R = await b.read(); }
  await b.close(); server.close();
  if (!R || R.error) throw new Error(R ? R.error : 'it never finished');
  console.log(R.agent, '|', R.vendor, '| Web Audio at', R.rate);
  for (const x of R.out) {
    console.log(`${x.what}, ${x.long} s: first heard ${x.first} s after "playing", last ${x.last} s after "ended"`);
    for (const [k, l] of Object.entries(x.at)) console.log(`    ${k}: ${l.length ? l.map((s) => `${s} s (${Math.round(s * x.sr)} samples)`).join(', ') : 'not found'}`);
  }
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
