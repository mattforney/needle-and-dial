// SPDX-License-Identifier: MPL-2.0
// What a browser really plays of the page of clips (listen/kotw.html), recorded and set against the recordings
// themselves. aired.js finds that each half comes, is as long as it should be and has sound in it; this finds which seconds
// of the recording are heard, to a hundredth of a second: whether a clip stops on the second it was given, comes back on
// its own, and has nothing missing in between (Matt's marks of 24 Dec 2026: half of 27 clips cut off "a second or two early").
//
//   node research/kotw/played.js chromium|firefox|webkit|msedge|chrome [https://needleanddial.com/preview/dial-840/] [--out DIR] [--clips wemp] [--radio [--ahead] | --others]
//
// It presses Play as a listener does, several pages at a time each with a run of the clips, and records what goes to the
// speakers and what the player gives it before the page's fades (Web Audio, no microphone and no speakers needed). Then it
// decodes the same stretch from the Archive's bytes, a little more of it either side, and finds the one in the other.
// Then the radio itself, the same way: a few of the next days' stops and returns on 840, each played as it airs, and a few
// short shows played whole, to hear each to its last second.
// --out keeps each half as heard (WAV, 16,000 samples a second), for listen.py to say what words are in it. --radio is
// the radio alone, without the page of clips. --others is the other stations instead: a dozen of the next two days'
// recordings that have no quiet after them, half of them played whole and half tuned in to 25 s before their end, to hear
// each to its last second. --clips wemp is WEMP's page of clips instead of KOTW's, and the radio's WEMP alone. --ahead takes
// the radio's moments from the last week the page has drafted instead of the days to come: a week heard before it airs.
'use strict';
const fs = require('fs'), path = require('path'), pw = require('playwright-core'), { radio, pick } = require('./aired.js'), { weekOf, weekStart } = require('../../src/engine.js');
const args = process.argv.slice(2), clips = args.includes('--clips') ? args.splice(args.indexOf('--clips'), 2)[1] : 'kotw', out = args.includes('--out') ? args.splice(args.indexOf('--out'), 2)[1] : '', others = args.includes('--others') && !!args.splice(args.indexOf('--others'), 1), ahead = args.includes('--ahead') && !!args.splice(args.indexOf('--ahead'), 1), alone = (args.includes('--radio') && !!args.splice(args.indexOf('--radio'), 1)) || others;
const [engine = 'chromium', SITE = 'https://needleanddial.com/preview/dial-840/'] = args;
const PAGES = 3, RATE = 16000, LATE = 0.03, ALIKE = 0.5; // pages at a time; samples a second compared; seconds an edge may be off; and how alike the sound must be to say where it is, if it isn't where it should be
const NEAR = 0.3, SLIP = 0.1; // seconds either side of where it should be that it's looked for first; and seconds that may go missing in a half: a machine with no sound card drops a few hundredths
const LOADING = fs.readFileSync(path.join(__dirname, '../../src/page/08-bytes.js'), 'utf8').split("// ---- the radio's own part")[0]; // the page of clips' own
const LAUNCH = { firefox: { firefoxUserPrefs: { 'media.autoplay.default': 0 } }, webkit: {} }[engine] || { args: ['--autoplay-policy=no-user-gesture-required'], ...(engine === 'chromium' ? {} : { channel: engine }) };

// In the page before its own script: the sound of the player and of the page, sample by sample, each with its moment. The
// page of clips is listened to at its speakers; the radio, which has static and more there, at its fades (T.listen(A.pre)).
const TAP = () => {
  const T = window.tap = { blocks: [], events: [], rate: 0, ctx: null }, connect = AudioNode.prototype.connect, made = AudioContext.prototype.createMediaElementSource;
  let source = null;
  T.listen = (node) => {
    const c = T.ctx = node.context, both = c.createChannelMerger(2), rec = T.end = c.createScriptProcessor(4096, 2, 1), mono = () => { const g = c.createGain(); g.channelCount = 1; g.channelCountMode = 'explicit'; return g; }, before = mono(), after = mono();
    T.rate = c.sampleRate; connect.call(source, before); connect.call(before, both, 0, 0); connect.call(node, after); connect.call(after, both, 0, 1); connect.call(both, rec);
    rec.onaudioprocess = (e) => { T.blocks.push([e.playbackTime, new Float32Array(e.inputBuffer.getChannelData(0)), new Float32Array(e.inputBuffer.getChannelData(1))]); };
    connect.call(rec, c.destination);
  };
  // What was recorded, before the page's fades and after them
  T.all = () => {
    const b64 = (x) => { const v = new Uint8Array(Int16Array.from(x, (s) => Math.max(-1, Math.min(1, s)) * 32767).buffer); let s = ''; for (let k = 0; k < v.length; k += 32768) s += String.fromCharCode(...v.subarray(k, k + 32768)); return btoa(s); };
    // A block that a busy machine never handed over leaves silence. Each is placed by its own time once it's more than 0.01 s
    // from where the ones before it put it: counting only the gaps longer than that, a slow machine's many short ones added up
    // over a page's 12 clips, and the last few seemed to stop at the wrong moment (24 Dec 2026).
    let n = 0; const at = T.blocks.map((b, k) => { const want = Math.round((b[0] - T.blocks[0][0]) * T.rate); n = k ? n + 4096 : 0; if (want - n > 0.01 * T.rate) n = want; return n; });
    const join = (k) => { const x = new Float32Array(n + 4096); T.blocks.forEach((b, j) => x.set(b[k], at[j])); return x; };
    return { rate: T.rate, events: T.events, at: T.blocks.map((b) => b[0]), before: b64(join(1)), after: b64(join(2)) };
  };
  AudioContext.prototype.createMediaElementSource = function (el) { source = made.call(this, el); T.el = el; for (const k of ['playing', 'waiting', 'stalled', 'ended', 'pause', 'emptied']) el.addEventListener(k, () => T.events.push([k, this.currentTime, el.currentTime, el.src])); return source; };
  AudioNode.prototype.connect = function (to, ...more) { if (to instanceof AudioDestinationNode && source && this !== T.end && !T.ctx) T.listen(this); return connect.call(this, to, ...more); };
};
// A run of clips from the i-th on, played by themselves after one press, until `halves` of them have ended
const RUN = async (halves) => {
  const T = window.tap, wait = (ms) => new Promise((ok) => setTimeout(ok, ms)), t0 = performance.now(), ends = () => T.events.filter((e) => e[0] === 'ended').length;
  while (ends() < halves && performance.now() - t0 < halves * 25000 + 60000) await wait(200);
  await wait(600); if (!document.getElementById('a').paused) document.getElementById('pause').click();
  return T.all();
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
// The end of a short recording the radio plays whole, which has no bytes given: all of it decoded, so that each sample's
// second is known, whatever the last one it was given
const ALL = async (page, u, to, rate) => {
  let b = null, why = ''; for (let k = 0; k < 4 && !b; k++) { // the Archive lets a request go now and then
    if (k) await new Promise((ok) => setTimeout(ok, 5000));
    try { const r = await fetch(u, { headers: { 'user-agent': 'radio-program-survey/1.0' } }); if (r.ok) b = Buffer.from(await r.arrayBuffer()).toString('base64'); else why = `it answered ${r.status}`; } catch (e) { why = [e.message, e.cause && (e.cause.code || e.cause.message)].filter(Boolean).join(': '); }
  }
  if (!b) return { error: `the recording didn't come: ${why}` };
  const got = await page.evaluate(`(async ([b, to, rate]) => {
    const d = await new OfflineAudioContext(1, 1, rate).decodeAudioData(Uint8Array.from(atob(b), (c) => c.charCodeAt(0)).buffer), at = Math.max(0, Math.round((to - 10) * rate)), m = new Float32Array(Math.max(0, d.length - at)); for (let c = 0; c < d.numberOfChannels; c++) d.getChannelData(c).subarray(at).forEach((s, k) => { m[k] += s / d.numberOfChannels; });
    const v = new Uint8Array(Int16Array.from(m, (s) => Math.max(-1, Math.min(1, s)) * 32767).buffer); let s = ''; for (let k = 0; k < v.length; k += 32768) s += String.fromCharCode(...v.subarray(k, k + 32768));
    return { from: at / rate, to: d.length / rate, pcm: btoa(s) };
  })(${JSON.stringify([b, to, rate])})`);
  return { ...got, x: slower(pcm(got.pcm), rate) }; // at the page's own rate, then made slower the way the sound recorded is
};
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

// What was heard, against the recording: B is the player's own sound and A what the page let out of it, real the
// recording's from its bytes, and from and to the seconds of it that they should start and end at; over: the sample of B
// at which the player ended it or went on to something else, whose sound may be in B too
function against(B, A, real, [from, to], over = 0) {
  const X = real.x || pcm(real.pcm), place = (s) => Math.round((s - real.from) * RATE);
  // The player's sound, a second and a half of it near each end, in the recording's
  const loud = (at, dir) => { let best = at; for (let j = 0; j < 8; j++) { const p = at + dir * j * RATE / 4; if (p >= 0 && p + 1.5 * RATE <= B.length && level(B, p, p + 1.5 * RATE) > 0.004) return p; best = p; } return Math.max(0, best); };
  let on = 0; while (on < B.length && Math.abs(B[on]) < 1e-4) on++; let off = B.length;
  if (over) { // it's over where the longest stretch of nothing at all starts: between two sounds the player always has some
    let most = 0; for (let q = Math.max(0, over - 0.35 * RATE | 0), n = 0; q <= B.length; q++) { if (B[q] === 0) { n++; continue; } if (n > most) { most = n; off = q - n; } n = 0; }
  }
  while (off > 0 && Math.abs(B[off - 1]) < 1e-4) off--;
  const pa = loud(on + 0.3 * RATE | 0, 1), pb = loud(Math.max(0, off - 1.7 * RATE | 0), -1), [fa, ra] = find(B.subarray(pa, pa + 1.5 * RATE), X, place(from - 0.15) + pa - on), [fb, rb] = find(B.subarray(pb, pb + 1.5 * RATE), X, place(to) + pb - off);
  const sec = (p, f, q) => real.from + (f - p + q) / RATE; // the recording's second at sample q of what was heard
  // The page's sound against the player's: where it comes up to half, and goes under half
  const ratio = (q) => { const w = RATE / 200, x = level(B, q - w, q + w); return x < 2e-4 ? NaN : level(A, q - w, q + w) / x; };
  let up = NaN, down = NaN, met = false; for (let q = on; q < off; q += RATE / 200) { const r = ratio(q); if (isNaN(r)) continue; if (isNaN(up) && r > 0.5) up = met ? q : on; met = true; if (r > 0.5) down = q; } // up from the start, where the recording has nothing to hear there
  const starts = sec(pa, fa, up), ends = sec(pb, fb, down);
  return { from, to, starts, ends, quiet: [still(X, place(from), place(starts - 0.01)), still(X, place(ends + 0.01), place(to - 0.06))], alike: [ra, rb], slip: (fb - pb) / RATE - (fa - pa) / RATE, last: sec(pb, fb, off) };
}
// What a page's tap has, at RATE, with where in it a moment of its clock is
const taken = (R) => ({ ...R, before: slower(pcm(R.before), R.rate), after: slower(pcm(R.after), R.rate), idx: (t) => Math.round((t - R.at[0]) * RATE), lost: (a, b) => R.at.slice(1).reduce((n, t, k) => { const g = t - R.at[k] - 4096 / R.rate, q = (R.at[k] - R.at[0]) * RATE; return n + (g > 0.002 && q > a - RATE / 4 && q < b ? g : 0); }, 0) }); // lost: the seconds of it that weren't recorded, from sample a to b

// The other stations' recordings for --others: two each from the next two days of these, with nothing under -50 dBFS after
// them (catalog/measurements.json), and short: one that plays from its start, as for someone who has the station on, and one
// tuned in to partway, when a browser's clock can be seconds from the sound (docs/playback.md).
const OTHERS = ['gramophone', 'whodunit', 'storytime', 'freeform', 'saddle', 'tapers'];
const airing = ({ now, key }) => {
  const { SCH, STATIONS } = window.SKY, S = STATIONS.find((x) => x.key === key), c = SCH.at(S, now), all = []; let t = c.start - c.segs.slice(0, c.i).reduce((s, g) => s + g.d, 0);
  for (const g of c.segs) { if (g.f && !g.by && !g.rng && g.d > 25 && g.d < 260 && t > now + 60 && t < now + 172800) all.push({ key, band: S.band, dial: S.f, t, d: g.d, lead: g.lead || 0, skip: g.skip || 0, out: g.out, id: g.id, f: g.f, what: 'over' }); t += g.d; }
  return all;
};
const noQuiet = () => { const m = new Map(JSON.parse(fs.readFileSync(path.join(__dirname, '../../catalog/measurements.json'), 'utf8')).files.map((x) => [`${x.id}/${x.f}`, x])); return (x) => { const y = m.get(`${x.id}/${x.f}`); return !!y && y.tail_silent < 0.02 && x.out > y.dur - 0.06; }; };

// The radio at one of its stops or returns (aired.js's pick), or through a short show, recorded as it airs, on a page of its own
async function onAir(browser, x, real, first) {
  const partway = x.what === 'partway', whole = partway || x.what === 'over', stop = whole || x.what === 'end', day = new Date(x.t * 1000).toLocaleString('en-US', { timeZone: 'America/Chicago', weekday: 'short', hour: 'numeric', minute: '2-digit' }), row = { radio: true, which: stop ? 'stop' : 'return', what: `the radio, ${x.key} ${day}, ${partway ? 'tuned in to partway, its end' : whole ? 'whole, its end' : stop ? 'stop' : 'return'}, ${x.f}`, slack: whole ? 0.05 : 0 }; // a whole one's end is measured to a tenth of a second
  const { page, close } = await radio(browser, stop && (partway || !whole) ? x.t + x.d - 25 : x.t - 15, { site: SITE, before: TAP, key: x.key }), until = async (t) => { const now = await page.evaluate(() => (Date.now() + window.SKY.clock.shift) / 1000); await new Promise((ok) => setTimeout(ok, Math.max(0, t - now) * 1000)); };
  try {
    await page.click('#power'); await page.evaluate(([band, dial]) => { window.SKY.sweepTo(band, dial, 1); window.tap.listen(window.SKY.A.pre); }, [x.band || 'AM', x.dial || 840]);
    await until(stop ? x.t + x.d - 3 : x.t + x.lead + 8.5);
    const on = await page.evaluate(() => { const A = window.SKY.A; return { u: A.src, piece: A.piece && { url: A.piece.url, last: A.piece.last } }; });
    if (stop) await until(x.t + x.d + (whole ? 5 : 2)); // a show that came late is let finish, up to 4 s past its slot (finishing, src/page/10-tick.js)
    if (!on.piece && !whole) throw new Error('not by its bytes');
    // Its events, and the first of what the player has after it, which can follow at once: a jingle's sound is in the page
    const R = taken(await page.evaluate(() => window.tap.all())), plain = (s) => { try { return decodeURIComponent(s); } catch { return s; } }, mine = R.events.filter((v) => (whole ? plain(v[3]).endsWith(`/${x.f}`) : plain(v[3]) === plain(on.piece.url))), e = stop ? mine.find((v) => v[0] === 'ended') : mine.find((v) => v[0] === 'playing'), next = R.events[R.events.lastIndexOf(mine[mine.length - 1]) + 1];
    if (!mine.length || (stop ? !(whole || on.piece.last) || !(e || next) : !e)) throw new Error(`its stretch ${stop ? 'never ended' : 'never played'}: ${R.events.slice(-6).map((v) => `${v[0]} at ${v[2].toFixed(2)} s of ${plain(v[3]).split('/').pop().slice(0, 40)}`).join(', ') || 'nothing came from the player'}`);
    const z = R.idx((e || next)[1]), [a, b] = stop ? [Math.max(0, z - 8 * RATE), z + RATE / 2] : [Math.max(0, z - RATE / 2), z + 7 * RATE], span = stop ? [x.out - 7.85, x.out] : [x.skip, x.skip + 6.85], B = R.before.slice(a, b), A = R.after.slice(a, b), rate = R.rate;
    row.lost = R.lost(a, b);
    row.compare = async () => { // once every recording has been taken: seconds of work, which would hold up the others
      const got = whole ? await ALL(first, mine[0][3], x.out, rate) : await real(on.u, x.by, span);
      Object.assign(row, got.error ? { error: got.error } : against(B, A, got, span, stop ? z - a : 0));
    };
  } catch (e) { row.error = e.message.split('\n')[0]; }
  row.log = (await page.evaluate(() => window.SKY.log()).catch(() => '')).split('\n').slice(-20); // shown if it's wrong
  await close();
  return row;
}

(async () => {
  const browser = await pw[engine in pw ? engine : 'chromium'].launch(LAUNCH), open = async () => { const c = await browser.newContext({ bypassCSP: true }), p = await c.newPage(); await p.addInitScript(TAP); await p.goto(new URL(others ? 'about.html' : `listen/${clips}.html`, SITE).href, { waitUntil: 'load' }); return p; };
  console.log(engine, browser.version(), SITE);
  const first = await open(), S = alone ? [] : await first.evaluate(() => JSON.parse(document.getElementById('data').textContent)), each = Math.ceil(S.length / PAGES), rows = [], real = (u, by, span) => first.evaluate(`${REAL}(${JSON.stringify([u, by, ...span, RATE])})`);
  if (out) fs.mkdirSync(out, { recursive: true });
  await Promise.all(Array.from({ length: Math.ceil(S.length / each) }, async (_, n) => {
    const mine = S.slice(n * each, (n + 1) * each), halves = mine.flatMap((x, k) => [['stop', x.a, x.p], ['return', x.b, x.q]].filter((h) => h[1]).map((h) => ({ x, i: n * each + k, which: h[0], span: h[1], by: h[2] })));
    const page = await open(); await page.click(`[data-p="${n * each}"]`); // a press like a listener's: no browser lets a page make a sound without one
    const R = taken(await page.evaluate(RUN, halves.length)), starts = R.events.filter((e) => e[0] === 'playing'), ends = R.events.filter((e) => e[0] === 'ended');
    for (const [k, h] of halves.entries()) {
      const row = { i: h.i, what: `${h.x.n}, ${h.x.w}, ${h.which}` }; rows.push(row);
      if (!ends[k]) { row.error = 'it never ended'; continue; }
      if (!R.rate || ends[k][1] === 0) { row.error = 'nothing of it could be recorded'; continue; }
      const s = starts.filter((e) => e[1] < ends[k][1] && (!k || e[1] > ends[k - 1][1])), a = Math.max(0, R.idx(s[0][1]) - RATE / 2), b = R.idx(ends[k][1]) + RATE / 2, A = R.after.subarray(a, b);
      const got = await real(h.x.u, h.by, h.span); if (got.error) { row.error = got.error; continue; }
      Object.assign(row, against(R.before.subarray(a, b), A, got, h.span), { lost: R.lost(a, b), stalls: R.events.filter((e) => (e[0] === 'waiting' || e[0] === 'stalled') && e[1] > s[0][1] && e[1] < ends[k][1]).length });
      if (out) fs.writeFileSync(path.join(out, `${String(h.i).padStart(2, '0')}_${h.which}.wav`), wav(A));
    }
    await page.context().close();
  }));
  rows.sort((x, y) => x.i - y.i);
  let now = Date.now() / 1000; const jobs = [], tight = others && noQuiet();
  if (ahead) { const { page, close } = await radio(browser, now, { site: SITE }), weeks = await page.evaluate(() => [...window.SKY.snapshots, ...window.SKY.later]); await close(); console.log('the week of', weeks.sort().at(-1)); now = weekStart(weekOf(weeks.at(-1))) + 1; }
  for (const [key, many, whole] of others ? OTHERS.map((k) => [k]) : clips === 'kotw' ? [['kotw', 4, 4], ['wemp', 2, 0]] : [[clips, 6, 0]]) {
    const start = await radio(browser, now, { site: SITE, key }), got = others ? (await start.page.evaluate(airing, { now, key })).filter(tight) : (await start.page.evaluate(pick, { key, now, many, whole })).filter((x) => x.what !== 'partway');
    const some = (list, k, what) => (list.length ? [{ ...list[Math.floor(k * list.length)], what }] : []);
    jobs.push(...(others ? [...some(got.filter((x) => x.d < 110), 0.3, 'over'), ...some(got.filter((x) => x.d > 60), 0.7, 'partway')] : got)); await start.close();
  }
  await Promise.all([0, 1, 2].map(async () => { for (let j; (j = jobs.shift());) rows.push(await onAir(browser, j, real, first)); }));
  for (const r of rows) if (r.compare) await r.compare();
  await browser.close();
  let wrong = 0;
  for (const r of rows) {
    if (r.error) { wrong++; console.log(`FAIL ${r.what}: ${r.error}`); for (const l of r.log || []) console.log('      ' + l); continue; }
    const a = r.starts - r.from, b = r.ends - r.to, sign = (s) => (s >= 0 ? '+' : '') + s.toFixed(3) + ' s', from = Math.abs(a) < LATE + 0.05 || (a > 0 && r.quiet[0]), slack = r.slack || 0, to = b < LATE + slack && (b > -0.06 - LATE - slack || r.quiet[1]);
    const good = r.radio ? (r.which === 'stop' ? to : from) : Math.abs(r.slip) < SLIP && from && to, unsure = !good && Math.min(...r.alike) < ALIKE; if (!good && !unsure) wrong++;
    console.log(`${good ? 'ok  ' : unsure ? 'WHAT' : 'FAIL'} ${r.what}: heard ${r.radio ? (r.which === 'stop' ? 'to ' + sign(b) : 'from ' + sign(a)) : `from ${sign(a)} to ${sign(b)}`} of what it was given; alike ${r.alike.map((x) => x.toFixed(3)).join(' and ')}, slipped ${r.slip.toFixed(3)} s in between; the player's own sound ends at ${(r.last - r.to).toFixed(3)}${r.radio ? '' : `; stalls ${r.stalls}`}${r.lost > 0.01 ? `; ${r.lost.toFixed(2)} s of it weren't recorded` : ''}`);
    if (!good) for (const l of r.log || []) console.log('      ' + l);
  }
  console.log(wrong ? `${wrong} of ${rows.length} WRONG` : `all ${rows.length} are heard on their seconds`);
  process.exit(wrong ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
