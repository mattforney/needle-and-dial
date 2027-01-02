// SPDX-License-Identifier: MPL-2.0
// Playback test: does the radio keep going across program changes with the screen locked?
//
// It drives the built page in headless Chrome and imitates a phone browser that is strict
// about background audio (the Brave-on-Android failure): a player may only start if a tap
// started it before, and with the screen locked nothing new may start unless something is
// already playing. Archive.org audio is replaced by generated WAV files of the right length,
// and the page clock is moved to just before a change of record on the Gramophone.
//
//   node tools/test_playback.js [path/to/index.html]
//   ND_LOG=1 prints each page's debug log; ND_QS=audio=direct adds to the page's query string;
//   ND_ONLY=<part of a check's name> runs just the checks that match; ND_PAR=n runs n at a time (6);
//   ND_SLOW=ms makes each page take that much longer to open, as a slow machine does (GitHub's Mac, audit T18);
//   ND_DAYS=n runs them n days on, against the week the page schedules then; ND_DAYS=turn, 25 minutes before the
//   next week's turn (the nightly sweep through the week, .github/workflows/playback-sweep.yml, audit T12).
//
// The checks keep real time, so a crowded machine can make a page miss a mark by a second. A check that fails runs
// once more, alone, after the rest (audit T8, 3 Dec): it passes only if that run passes on its own, and then says
// it passed on the second run, so a check that fails now and then still shows.
//
// Needs Chrome (CHROME_PATH, or /usr/bin/google-chrome) and playwright-core. ND_BROWSER=firefox or webkit runs the
// checks in Playwright's own build of that engine instead (npx playwright-core install firefox webkit; audit T4):
// .github/workflows/playback-firefox.yml and playback-mac.yml do, every night. A check that needs Chrome's own tools
// (its accessibility tree, its style counter) says so there, and runs what it can without them.
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }
const noPopups = require('./no_popups.js');

const htmlPath = process.argv.slice(2).find((x) => !x.startsWith('--')) || path.join(__dirname, '..', 'dist', 'index.html');
const ENGINE = (process.env.ND_BROWSER || 'chromium').toLowerCase(), CHROME = ENGINE === 'chromium';
// Firefox gives an AudioParam's value as the last one set by .value, not where its automation has got to, so a gain
// can't be read there: the checks read it in Chrome and WebKit, and in Firefox go by what the page logs it chose.
const PARAMS = ENGINE !== 'firefox', NOPARAMS = PARAMS ? '' : ' · gains as logged (Firefox)';
// WebKit reports a request of the page's own to the site that a reload cut off ("Fetch API cannot load
// http://nd.test/… due to access control checks") as an error of the page's, though the page caught it: not one.
const pageError = (list) => (e) => { if (!(ENGINE === 'webkit' && /Fetch API cannot load http:[\s/]*nd\.test\/\S* due to access control checks/.test(String(e)))) list.push(String(e)); };
// What can't pass in another engine, or passes only now and then, and why (audit T4): such a check still runs, and its
// problems are printed, but it doesn't fail the run; one that passes says so, for the list to be looked at again.
// Found on the Mac's WebKit, 4 Dec 2026, by each check's whole name.
const KNOWN = {
  webkit: {
    'levels: skip point and gain': "WebKit on the Mac runner starts the next record 2 to 4 s past its slot's load gap, so it plays behind; one for a real iPhone to confirm",
    'preset saved over another: Undo and Ctrl+Z': "Playwright's WebKit on the Mac often never sees the reloaded page's load event, so the reload times out",
  },
};
const knownWhy = (name) => (KNOWN[ENGINE] || {})[name.replace(/ · passed on its second run, alone$/, '')] || '';
// One step of a check that can't pass in an engine, by the check's name and the step's words (your call, 4 Dec 2026):
// the step is printed when it fails, but doesn't fail the check, and every other step of the check still counts.
const KNOWN_STEPS = {
  webkit: {
    'load gap: start points, late loads, the gap': {
      'a file ending in the gap should wait in silence': 'WebKit on the Mac runner plays audio 5 to 16% slower than real time, slower the busier the machine, so the record meant to end in the 2 s gap often has not ended when the next begins (10 s records passed 2 of 4 runs, 6 s records 1 of 3)',
    },
  },
};
if (!['chromium', 'firefox', 'webkit'].includes(ENGINE)) throw new Error(`ND_BROWSER=${ENGINE}: chromium, firefox or webkit`);
const HTML = fs.readFileSync(htmlPath, 'utf8');
// ND_DAYS=n runs every check n days on, against the schedule the page has for then (a drafted week, say); ND_DAYS=turn
// runs them 25 minutes before the next week's turn (set below, once the weeks are known).
let SHIFT = (+process.env.ND_DAYS || 0) * 86400;
const tnow = () => Date.now() / 1000 + SHIFT;
const code = HTML.split('// ==ENGINE==')[1].split('// ==/ENGINE==')[0];
// The page's weeks (audit A3): a built page carries each week's Monday and the name of its file beside the page
// (dist/weeks/), which it fetches as it starts; a check's own page (inlined) carries them written in. The checks
// schedule from them whole, as the page does once they're in.
const OWN = JSON.parse(HTML.split('<script id="catalog" type="application/json">')[1].split('</script>')[0]);
const FILES = Array.isArray(OWN) ? OWN.filter((s) => s && s.src).map((s) => s.src) : [];
const snapshotted = Array.isArray(OWN); // pages built before weekly snapshots inline one catalog
const api = new Function('CAT', code + `\nreturn { STATIONS, parseCatalog, makeScheduler, ia${/function introTake/.test(code) ? ', introTake' : ''}${/function assembleWeek/.test(code) ? ', assembleWeek' : ''}${snapshotted ? ', loadSnapshots, schedulerFor, EPOCH, WEEK, weekOf' : ''}${/function weekStart/.test(code) ? ', weekStart, weekAt' : ''}${/function annPick/.test(code) ? ', annPick, annChime' : ''}${/const annChoose/.test(code) ? ', annChoose' : ''}${/function annSoft/.test(code) ? ', annSoft, softWeek' : ''} };`)(null);
// The weeks as the page has them once its files are in: each week's file, its stations' records from their own files
// (dist/parts/, audit P5), put together as the page puts them (tools/page_weeks.js). The checks schedule from them.
const INLINE = snapshotted ? require('./page_weeks.js').pageWeeks(htmlPath, api).weeks : OWN;
const PARTS = snapshotted ? [...new Set(OWN.flatMap((s) => (s && s.parts) || []))] : [];
// The stations' recorded announcements the page carries (tools/build.py), served from beside it.
const ANN = HTML.includes('<script id="announcements"') ? JSON.parse(HTML.split('<script id="announcements" type="application/json">')[1].split('</script>')[0]) : null;
// The Jukebox's records come in files beside the page (dist/jukebox/), which the page fetches once it's up: the
// checks schedule with them in, as the page does once they've arrived.
const withCrates = (snaps) => snaps.map((s) => {
  const jb = s.catalog && s.catalog.jukebox, f = jb && jb.src && path.join(path.dirname(htmlPath), jb.src);
  if (!f || !fs.existsSync(f)) return s;
  const d = JSON.parse(fs.readFileSync(f, 'utf8'));
  return Object.assign({}, s, { catalog: Object.assign({}, s.catalog, { jukebox: { k: 'jukebox', y: d.y, e: d.e } }), levels: Object.assign({}, s.levels, d.levels) });
});
// The weeks: Monday 00:00 Eastern from 7 Dec 2026, some 167 or 169 hours long (audit C4); a page built before then
// counted 168-hour weeks from EPOCH.
const weekAt = api.weekAt || ((t) => Math.floor((t - api.EPOCH) / api.WEEK)), weekStart = api.weekStart || ((k) => api.EPOCH + k * api.WEEK);
// ND_DAYS=turn: 25 minutes before the next week begins, or the one after if that's under 10 minutes off. The checks
// that meet the break opening a week, or a station's week ending, met them only in the hour before a turn (audit T12).
if (process.env.ND_DAYS === 'turn') {
  const now = Date.now() / 1000;
  let k = weekAt(now) + 1;
  if (weekStart(k) - 25 * 60 < now + 600) k++;
  SHIFT = weekStart(k) - 25 * 60 - now;
}
const SCH = snapshotted ? api.schedulerFor(api.loadSnapshots(withCrates(INLINE))) : api.makeScheduler(api.parseCatalog(INLINE));
const S = api.STATIONS.find((s) => s.key === 'gramophone');
const CALL = Object.fromEntries(api.STATIONS.map((x) => [x.key, x.call])); // tests name stations by key, so call letters can change
// This week's snapshot on its own and whole (the page carries this week's and later weeks' drafts, the
// later ones partial), with the levels or gap a check sets: such a check tests the same thing whichever
// week it runs in, with or without the load gap that weeks from 30 Nov have.
function thisWeek(extra) {
  const w = weekAt(tnow());
  let cat = INLINE[0].catalog, ex = INLINE[0].exclude || [];
  for (const s of INLINE.slice(1)) { if (api.weekOf(s.from) > w) break; cat = s.partial ? Object.assign({}, cat, s.catalog) : s.catalog; ex = s.exclude || ex; }
  return [Object.assign({ from: new Date(weekStart(w) * 1000).toISOString().slice(0, 10), exclude: ex, catalog: JSON.parse(JSON.stringify(cat)) }, extra)];
}
// The FM presets as they come: 87.9 has the fourth key from the first week it's on the dial (4 January 2027), 94.5 the
// fifth (11 January) and 107.9 the sixth; until then those keys hold no station.
const FM_LATE = ['fm879', 'fm945', 'shoppers'];
const FM_BANK = [CALL.nocturne, CALL.freeform, CALL.tapers, ...FM_LATE.map((k, i) => (((thisWeek()[0].catalog[k] || {}).sl || []).length ? CALL[k] : 4 + i))];
// A check's own page: the built page with these weeks written in.
const inlined = (snaps) => HTML.split('<script id="catalog" type="application/json">')[0] + '<script id="catalog" type="application/json">' + JSON.stringify(snaps).replace(/</g, '\\u003c') + '</script>' + HTML.split('<script id="catalog" type="application/json">')[1].split('</script>').slice(1).join('</script>');
// The page's weeks, from beside it (dist/weeks/). The first `fails` requests for each file get that status (a 503,
// as a hiccup at GitHub Pages would give), or every one does with fails: Infinity; each request is noted, with when
// it came. After the page's own route, so it comes first.
async function serveWeeks(ctx, opt = {}) {
  const asked = [];
  // A station's records (dist/parts/, audit P5): served as they are, after opt.partDelay(path) ms if it gives one.
  await ctx.route('http://nd.test/parts/**', async (r) => {
    const u = new URL(r.request().url()).pathname, f = path.join(path.dirname(htmlPath), decodeURIComponent(u)), n = asked.filter((x) => x.u === u).length + 1;
    asked.push({ u, n, at: performance.now() });
    const ms = opt.partDelay ? opt.partDelay(u) : 0;
    if (ms) await sleep(ms);
    return fs.existsSync(f) ? r.fulfill({ status: 200, contentType: 'application/json', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: 'not found' });
  });
  await ctx.route('http://nd.test/weeks/**', (r) => {
    const u = new URL(r.request().url()).pathname, f = path.join(path.dirname(htmlPath), decodeURIComponent(u)), n = asked.filter((x) => x.u === u).length + 1;
    asked.push({ u, n, at: performance.now() });
    if (n <= (opt.fails || 0)) return r.fulfill({ status: opt.status || 503, body: 'unavailable' });
    return fs.existsSync(f) ? r.fulfill({ status: 200, contentType: 'application/json', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: 'not found' });
  });
  return asked;
}
const url = (seg) => api.ia(seg.id, seg.f);

// ---- the moments to test
const next = (c) => SCH.at(S, c.start + c.seg.d + 0.01);
function find(from, pred) {
  let c = SCH.at(S, from);
  for (let k = 0; k < 5000; k++) { const n1 = next(c), n2 = next(n1); if (pred(c, n1, n2)) return { c, n1, n2 }; c = n1; }
  throw new Error('pattern not found');
}
const media = (x) => !!x.seg.f;
const end = (x) => x.start + x.seg.d;
const from = tnow() + 300;
const a = find(from, (c, n1) => media(c) && !c.seg.cut && c.seg.d > 60 && media(n1) && n1.seg.d > 60);
const b = find(from, (c, n1, n2) => media(c) && n1.seg.k === 'id' && media(n2) && n2.seg.d > 40);
// The same at the turn of the week, whichever day the checks run: the week's last record, the next week's legal ID at
// midnight Monday, then its first record. The page readied a coming break only from the week on the air, so the one
// that opens a week played straight from its file, unreadied (14 Dec 2026). The first turn on that shape, of the next four.
const tw = (() => {
  for (let w = weekAt(tnow()) + 1; w <= weekAt(tnow()) + 4; w++) {
    const t = weekStart(w), c = SCH.at(S, t - 0.01), n1 = next(c), n2 = next(n1);
    if (media(c) && Math.abs(end(c) - t) < 0.01 && n1.seg.k === 'id' && media(n2) && n2.seg.d > 40) return { c, n1, n2 };
  }
  return null;
})();
const f = find(from, (c, n1) => media(c) && !c.seg.cut && c.seg.d > 40 && media(n1) && n1.seg.d > 150);
const isClip = (p) => p.src.startsWith('blob:');
const playingUrl = (u, minT = 1) => (ps) => ps.some((p) => p.src === u && p.t > minT) || 'expected ' + decodeURIComponent(u.split('/').pop()).slice(0, 40) + ' to be playing';
const playingLoop = (ps) => ps.some((p) => isClip(p) && p.loop && p.carrier) || 'expected the carrier on a looping clip';
const playingFiller = (bad) => (ps) => ps.some((p) => p.carrier && !isClip(p) && p.src !== bad && p.t > 1) || 'expected filler on the carrier';

const SCEN = [
  { name: 'record to record', at: end(a.c), first: a.c, checks: [[a.n1.start + 5, playingUrl(url(a.n1.seg))]] },
  { name: 'record, station ID, record', at: end(b.c), first: b.c, log: ANN ? new RegExp(`→ ${S.call} id at 0 of ${b.n1.seg.d} s: (jingle-\\d|legal-\\d( and the chime)?)\\n`) : null,
    checks: [[b.n1.start + 4, (ps) => ps.some((p) => p.carrier && isClip(p) && !p.loop) || 'expected the ID clip on the carrier'], [b.n2.start + 5, playingUrl(url(b.n2.seg))]] },
  tw ? { name: 'record, station ID, record at the turn of the week', at: end(tw.c), first: tw.c, log: ANN ? new RegExp(`→ ${S.call} id at 0 of ${tw.n1.seg.d} s: (jingle-\\d|legal-\\d( and the chime)?)\\n`) : null,
    checks: [[tw.n1.start + 4, (ps) => ps.some((p) => p.carrier && isClip(p) && !p.loop) || 'expected the ID clip on the carrier'], [tw.n2.start + 5, playingUrl(url(tw.n2.seg))]] }
    : { name: 'record, station ID, record at the turn of the week', at: end(b.c), first: b.c, checks: [[b.c.start + 1, () => `no turn of the week in the next four with a record, ${S.call}'s legal ID and a record`]] },
  { name: 'record shorter than its slot', at: end(a.c), first: a.c, len: { [url(a.c.seg)]: a.c.seg.d - 6 }, not: /loading it again/, // it has come to its own end
    checks: [[end(a.c) - 3, playingLoop], [a.n1.start + 5, playingUrl(url(a.n1.seg))]] },
  // after two retries, eight seconds apart, the station's own filler takes the rest of the slot
  { name: 'next record never loads', at: end(f.c), first: f.c, failAlways: [url(f.n1.seg)],
    checks: [[f.n1.start + 5, playingLoop], [f.n1.start + 30, playingFiller(url(f.n1.seg))], [f.n1.start + 60, playingFiller(url(f.n1.seg))]] },
  { name: 'next record fails to load once', at: end(a.c), first: a.c, failOnce: [url(a.n1.seg)],
    checks: [[a.n1.start + 4, playingLoop], [a.n1.start + 14, playingUrl(url(a.n1.seg), 8)]] },
];

// ---- fake archive.org: a quiet tone of the right length for each file
const WAVS = new Map();
function wavFor(sc, u) {
  const sec = (sc.len && sc.len[u]) || [a.c, a.n1, b.c, b.n2, f.c, f.n1, ...(tw ? [tw.c, tw.n2] : [])].filter((x) => url(x.seg) === u).map((x) => x.seg.nd || x.seg.d)[0] || 240;
  if (WAVS.has(u + '|' + sec)) return WAVS.get(u + '|' + sec);
  const sr = 8000, n = Math.round(sec * sr), buf = Buffer.alloc(44 + n);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + n, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20); buf.writeUInt16LE(1, 22); buf.writeUInt32LE(sr, 24); buf.writeUInt32LE(sr, 28);
  buf.writeUInt16LE(1, 32); buf.writeUInt16LE(8, 34); buf.write('data', 36); buf.writeUInt32LE(n, 40);
  for (let i = 0; i < n; i++) buf[44 + i] = 128 + Math.round(20 * Math.sin(2 * Math.PI * 440 * i / sr));
  WAVS.set(u + '|' + sec, buf);
  return buf;
}

// ---- runs in the page before its own scripts
function init({ offset, strict, timers, unmute, storage, fast }) {
  const realNow = Date.now.bind(Date), BACK = 'nd-test-back';
  // What the opening took too long comes off the clock (T.back, which open() calls just before Power), through a reload too.
  let back = 0;
  try { back = +sessionStorage.getItem(BACK) || 0; } catch (e) {} // a blank page has nowhere to keep it
  Date.now = () => realNow() + offset - back;
  // Saved settings to start from (the check of damaged ones), written before the page's own scripts read them.
  if (storage && location.protocol === 'http:') for (const [k, v] of Object.entries(storage)) localStorage.setItem(k, v);
  // Waits of half a minute or more pass a hundred times faster (the check of the Jukebox's tries, five minutes
  // apart): no other wait on the page that long is a setTimeout.
  if (fast) { const ST = window.setTimeout.bind(window); window.setTimeout = (fn, ms, ...args) => ST(fn, ms >= 30000 ? ms / 100 : ms, ...args); }
  window.__SKY_TEST_MUTE__ = !unmute; // the browser itself is muted (--mute-audio) either way
  let hidden = false;
  Object.defineProperty(Document.prototype, 'hidden', { configurable: true, get: () => hidden });
  Object.defineProperty(Document.prototype, 'visibilityState', { configurable: true, get: () => (hidden ? 'hidden' : 'visible') });
  window.__lock = (h = true) => { hidden = h; document.dispatchEvent(new Event('visibilitychange')); };
  // Background timers: 'slow' fires at most once a second (what Chrome does), 'off' never fires.
  const SI = window.setInterval.bind(window);
  window.setInterval = (fn, ms, ...args) => { let last = 0; return SI(() => { if (hidden) { const t = performance.now(); if (timers === 'off' || t - last < 1000) return; last = t; } fn(...args); }, ms); };
  const T = (window.__T = { players: new Set(), refused: [], csp: [], back: (ms) => { back += ms; sessionStorage.setItem(BACK, back); } });
  // Anything the page's content policy refuses (audit S4): every check fails on one, so every check is a run with
  // the policy on.
  addEventListener('securitypolicyviolation', (e) => T.csp.push(`${e.effectiveDirective} ${e.blockedURI || ''}${e.sample ? ' “' + e.sample.slice(0, 40) + '”' : ''}`.trim()), true);
  // The bytes behind a blob: URL the page made (a station break's clip), for a check to read: the policy keeps even a
  // check's fetch() from blob: URLs, which the page itself never fetches.
  const blobs = new Map(), mkURL = URL.createObjectURL.bind(URL);
  URL.createObjectURL = (o) => { const u = mkURL(o); if (o instanceof Blob) blobs.set(u, o); return u; };
  T.bytes = (u) => { const o = blobs.get(u); if (!o) throw new Error('not a blob this page made: ' + String(u).slice(0, 60)); return o.arrayBuffer(); };
  let tapUntil = 0;
  const started = new WeakSet();
  for (const ev of ['pointerdown', 'keydown', 'click']) addEventListener(ev, (e) => { if (e.isTrusted) tapUntil = performance.now() + 5000; }, true);
  const playing = () => [...T.players].some((m) => !m.paused && !m.ended);
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    T.players.add(this);
    const tap = performance.now() < tapUntil;
    let why = '';
    if (strict && !tap && !started.has(this)) why = 'this player was never started by a tap';
    else if (strict && !tap && hidden && !playing()) why = 'screen locked and nothing else playing';
    if (why) { T.refused.push({ why, src: (this.currentSrc || this.src).slice(-70), at: Date.now() / 1000 }); return Promise.reject(new DOMException('simulated: ' + why, 'NotAllowedError')); }
    if (tap) started.add(this);
    return play.call(this);
  };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const pageNow = (page) => page.evaluate(() => Date.now() / 1000);
async function until(page, t) { for (;;) { if ((await pageNow(page)) >= t) return; await sleep(200); } }
const players = (page) => page.evaluate(() => [...window.__T.players].filter((m) => !m.paused && !m.ended).map((m) => ({ src: m.currentSrc, t: m.currentTime, loop: m.loop, carrier: !!(window.SKY && window.SKY.A && window.SKY.A.el === m) })));

// How long a page may take to open before the wait comes off its clock, and how long its first record then has to start (ms).
// A check says how long before its moment its page opens (sc.lead). GitHub's Mac takes 5 s and more to open one, and 40 for
// a page with every week written into it, so the record the page was to open in had ended before Power was pressed: 13 of
// the 14 times its checks failed in the week to 29 December 2026 (audit T18).
const OPENING = 3000, FIRST = ENGINE === 'webkit' ? 15000 : 8000;
async function open(browser, sc, opt) {
  const ctx = await browser.newContext(opt.ua ? { userAgent: opt.ua } : {});
  const failed = new Set(), slowed = new Set(), stalled = new Set(), crates = [], asked = new Map();
  await ctx.route(/fonts\.(googleapis|gstatic)\.com/, (r) => r.abort());
  await ctx.route('http://nd.test/**', async (r) => { if (process.env.ND_SLOW && r.request().resourceType() === 'document') await sleep(+process.env.ND_SLOW); return r.fulfill({ status: 200, contentType: 'text/html', body: sc.html || HTML }); });
  await ctx.route('https://archive.org/download/**', async (route) => {
    const ru = route.request().url();
    // A slow network keeps the file loading: its first request waits 2.5 s, or sc.slowFor ms. Only the first, so a load takes
    // about as long however many range requests the browser makes for it (two or three, as it chooses).
    if (sc.slow && route.request().method() === 'GET' && !slowed.has(ru) && (sc.slow instanceof Set ? sc.slow.has(ru) : sc.slow.test(ru))) { slowed.add(ru); await sleep(sc.slowFor || 2500); }
    const req = route.request(), u = req.url(), h = { 'content-type': 'audio/wav', 'accept-ranges': 'bytes', 'access-control-allow-origin': '*' };
    if (sc.failAll || (sc.failAlways && sc.failAlways.includes(u))) return route.fulfill({ status: 404, headers: { 'access-control-allow-origin': '*' }, body: 'not found' });
    if (req.method() === 'GET' && sc.failOnce && sc.failOnce.includes(u) && !failed.has(u)) { failed.add(u); return route.fulfill({ status: 404, headers: { 'access-control-allow-origin': '*' }, body: 'not found' }); }
    // A stalled connection: the file's first request gets no answer at all (until the check is over).
    if (req.method() === 'GET' && sc.stallFirst && sc.stallFirst.includes(u) && !stalled.has(u)) { stalled.add(u); await sleep(60000); try { await route.abort(); } catch (e) {} return; }
    const mp3 = sc.mp3 && sc.mp3[u], buf = mp3 || wavFor(sc, u); // a made-up MP3 of the check's own
    if (mp3) h['content-type'] = 'audio/mpeg';
    const own = sc.onRange && (await sc.onRange(u, req.headers()['range'] || '', req.resourceType() === 'fetch')); // a check's own answer: a status, or how many bytes at most
    if (own && own < 1000) return route.fulfill({ status: own, headers: { ...h }, body: own === 200 ? buf : '' });
    if (req.method() === 'HEAD') return route.fulfill({ status: 200, headers: { ...h, 'content-length': String(buf.length) }, body: '' });
    // A server that answers a range request with the whole file (audit A14): no seek into it takes.
    if (sc.noRanges && sc.noRanges.has(u)) return route.fulfill({ status: 200, headers: { ...h, 'accept-ranges': 'none' }, body: buf });
    const m = /bytes=(\d*)-(\d*)/.exec(req.headers()['range'] || '');
    if (!m) return route.fulfill({ status: 200, headers: h, body: buf });
    // At most 512 KB an answer, as some servers do: the player asks again as it needs more. Sending whole
    // files through the test browser's control channel slowed every other check down.
    const s = m[1] ? +m[1] : 0, e = Math.min(m[2] ? +m[2] : Infinity, buf.length - 1, s + (own || 524288) - 1);
    return route.fulfill({ status: 206, headers: { ...h, 'content-range': `bytes ${s}-${e}/${buf.length}` }, body: buf.subarray(s, e + 1) });
  });
  // The page's check that the Archive can be reached at all, when a recording won't load: it can, unless the
  // check has the whole Archive down.
  await ctx.route('https://archive.org/metadata/**', (r) => (sc.failAll ? r.abort('connectionrefused') : r.fulfill({ status: 200, contentType: 'application/json', body: '{}' })));
  // The stations' announcements, from the build beside the page (dist/audio/announcements), or, for a check
  // of a recording that won't load, not found. After the page's own route, so it comes first.
  await ctx.route('http://nd.test/audio/**', (r) => {
    const f = path.join(path.dirname(htmlPath), decodeURIComponent(new URL(r.request().url()).pathname));
    if (sc.news && /\/audio\/news\//.test(r.request().url())) return r.fulfill({ status: 200, contentType: 'audio/wav', body: sc.news }); // a news recording of the check's own
    if (sc.annFail || !fs.existsSync(f)) return r.fulfill({ status: 404, body: 'not found' });
    return r.fulfill({ status: 200, contentType: 'audio/mpeg', body: fs.readFileSync(f) });
  });
  // The Jukebox's weekly records, from beside the page (dist/jukebox/). The first sc.crateFails requests for each
  // file get an error, as a hiccup at GitHub Pages would give; each request is noted (crates), with when it came.
  await ctx.route('http://nd.test/jukebox/**', (r) => {
    const u = new URL(r.request().url()).pathname, f = path.join(path.dirname(htmlPath), decodeURIComponent(u)), n = (asked.get(u) || 0) + 1;
    asked.set(u, n); crates.push({ u, n, at: performance.now() });
    if (n <= (sc.crateFails || 0)) return r.fulfill({ status: 503, body: 'unavailable' });
    return fs.existsSync(f) ? r.fulfill({ status: 200, contentType: 'application/json', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: 'not found' });
  });
  await serveWeeks(ctx);
  const t0 = Date.now(); // the page's clock says sc.lead before sc.at from here
  await ctx.addInitScript(init, { offset: Math.round((sc.at - (sc.lead || 14)) * 1000 - t0), strict: opt.strict, timers: opt.timers, unmute: !!sc.unmute, storage: sc.storage || null, fast: !!sc.fast });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', pageError(errors));
  await page.goto('http://nd.test/?debug=1' + (sc.qs ? '&' + sc.qs : '') + (process.env.ND_QS ? '&' + process.env.ND_QS : ''));
  // The preset key with the station's call letters on it: the keys are drawn again when a station comes on the
  // dial after the page is up (WJBX, once its week's records are in), which moves the stations' places in the list.
  // With the set off a key only moves the pointer (power first), so Power, a tap, turns it on there once it's moved.
  await page.click(`#presets button[data-key="${S.key}"]`);
  await page.waitForFunction((f) => Math.abs(window.SKY.R.f[window.SKY.R.band] - f) < 0.01, S.f, { timeout: 5000 }).catch(() => {});
  const over = Date.now() - t0 - OPENING;
  if (over > 0) await page.evaluate((ms) => window.__T.back(ms), over);
  await page.click('#power');
  if (sc.tune) await page.evaluate(([b, f]) => window.SKY.sweepTo(b, f, 1), sc.tune); // then over to the station the check is about
  const firstUrl = url(sc.first.seg), t1 = Date.now();
  let started = false;
  while (!started && Date.now() - t1 < FIRST) { started = (await players(page)).some((p) => p.src === firstUrl && p.t > 0.2); if (!started) await sleep(200); }
  return { ctx, page, errors, started, crates };
}
async function finish(t, name, problems) {
  const res = await t.page.evaluate(() => ({ refused: window.__T.refused, csp: window.__T.csp, log: window.SKY && window.SKY.log ? window.SKY.log() : '' }));
  await t.ctx.close();
  if (!t.started) problems.unshift('first record never started');
  for (const x of res.refused) problems.push(`refused: ${x.why} (${x.src})`);
  for (const x of res.csp) problems.push(`the content policy refused: ${x}`);
  for (const e of t.errors) problems.push('page error: ' + e);
  const steps = (KNOWN_STEPS[ENGINE] || {})[name] || {}, known = problems.filter((x) => steps[x]).map((x) => `${x} (known in ${ENGINE}: ${steps[x]})`);
  problems = problems.filter((x) => !steps[x]);
  return { name, ok: !problems.length, problems, known, log: res.log };
}

async function run(browser, sc, opt) {
  const t = await open(browser, sc, opt);
  if (opt.lock) await t.page.evaluate(() => window.__lock());
  const problems = [];
  for (const [at, check] of sc.checks) { await until(t.page, at); const r = check(await players(t.page)); if (r !== true) problems.push(`at ${(at - sc.at).toFixed(0)} s: ${r}`); }
  if (sc.log && !sc.log.test(await t.page.evaluate(() => window.SKY.log()))) problems.push('the log should have ' + sc.log);
  if (sc.not && sc.not.test(await t.page.evaluate(() => window.SKY.log()))) problems.push("the log shouldn't have " + sc.not);
  return finish(t, `${sc.name} · ${opt.label}`, problems);
}

// Things a listener does with the screen on: tune away and back, get paused by the phone, power off and on.
async function handling(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40 };
  const t = await open(browser, sc, { strict: true, timers: 'slow' });
  const { page } = t, problems = [];
  const state = () => page.evaluate(() => { const A = window.SKY.A; return { src: A.el.currentSrc, t: A.el.currentTime, paused: A.el.paused, held: A.held, card: document.querySelector('#card').textContent }; });
  await page.evaluate(() => { window.__emptied = 0; window.SKY.A.el.addEventListener('emptied', () => window.__emptied++); });
  const s0 = await state();
  await page.evaluate(() => window.SKY.sweepTo('AM', 1300, 1));
  await sleep(2500);
  await page.evaluate(() => window.SKY.sweepTo('AM', 1340, 1));
  await sleep(1200);
  const s1 = await state();
  if (s1.src !== s0.src || s1.t < s0.t + 2 || (await page.evaluate(() => window.__emptied))) problems.push('tuning away and back reloaded the record');
  await page.evaluate(() => window.SKY.A.el.pause()); // what a phone call or the notification does
  await sleep(700);
  const s2 = await state();
  if (!s2.held || !/Tap anywhere/.test(s2.card)) problems.push('an outside pause was not shown as paused');
  await page.mouse.click(10, 10);
  await sleep(800);
  const s3 = await state();
  if (s3.paused || s3.held) problems.push('a tap did not resume after an outside pause');
  await page.click('#power'); await sleep(400);
  if (!(await state()).paused) problems.push('power off did not stop the carrier');
  await page.click('#power'); await sleep(2500);
  const s4 = await state();
  if (s4.paused || s4.src !== s0.src) problems.push('power on did not return to the record');
  return finish(t, 'tune away and back, outside pause, power off and on', problems);
}

// Presets: a bank of six per band. The AM bank leaves out WPGE; a press tunes, a hold or Shift with
// a number saves the dial's frequency, and saved presets survive a reload.
async function presetBanks(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40 };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  const bank = () => page.evaluate(() => [...document.querySelectorAll('#presets button')].map((b) => b.querySelector('b').textContent));
  const am = await bank();
  if (am.join() !== ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'gramophone'].map((k) => CALL[k]).join()) problems.push('AM bank is ' + am.join());
  await page.click('#presets button[data-slot="2"]'); await sleep(1500);
  if ((await page.evaluate(() => window.SKY.TUNED && window.SKY.TUNED.call)) !== CALL.rocket) problems.push('preset 3 did not tune ' + CALL.rocket);
  await page.click('#bFM'); await sleep(800);
  const fm = await bank();
  if (fm.join() !== FM_BANK.join()) problems.push('FM bank is ' + fm.join());
  await page.click('#presets button[data-slot="1"]'); await sleep(1500); // the band switch left the pointer where it was: on to Free Form
  // The hold is a real press at the button's spot on screen: bring the bank to the top, above the debug
  // panel pinned to the bottom of the window (whether it covered the button depended on the card's height).
  await page.evaluate(() => document.querySelector('#presets').scrollIntoView({ block: 'start', behavior: 'instant' })); await sleep(100);
  const box = await page.locator('#presets button[data-slot="3"]').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2;
  const under = await page.evaluate(([x, y]) => { const e = document.elementFromPoint(x, y); return e && e.closest('#presets button[data-slot="3"]') ? '' : (e ? e.id || e.className || e.tagName : 'nothing'); }, [cx, cy]);
  if (under) problems.push('something covers preset 4: ' + under);
  await page.mouse.move(cx, cy); await page.mouse.down(); await sleep(900); await page.mouse.up(); await sleep(200);
  await page.keyboard.press('Shift+Digit5'); await sleep(200);
  const saved = await bank();
  if (saved[3] !== CALL.freeform || saved[4] !== CALL.freeform) problems.push('hold and Shift+5 did not save ' + CALL.freeform + ': ' + saved.join());
  if ((await page.evaluate(() => window.SKY.TUNED && window.SKY.TUNED.call)) !== CALL.freeform) problems.push('the hold also tuned');
  await page.reload(); await sleep(600);
  const after = await bank();
  if (after.join() !== [CALL.nocturne, CALL.freeform, CALL.tapers, CALL.freeform, CALL.freeform, 6].join()) problems.push('after a reload the FM bank is ' + after.join());
  return finish(t, 'preset banks: press, hold, keys, reload', problems);
}

// Holding a key that held another station saves over it; Undo under the keys, or Ctrl+Z, puts it back.
async function presetUndo(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40 };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  const bank = () => page.evaluate(() => [...document.querySelectorAll('#presets button')].map((b) => b.querySelector('b').textContent));
  const hold = async (slot) => {
    await page.evaluate(() => document.querySelector('#presets').scrollIntoView({ block: 'start', behavior: 'instant' })); await sleep(100);
    const box = await page.locator(`#presets button[data-slot="${slot}"]`).boundingBox();
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await page.mouse.down(); await sleep(900); await page.mouse.up(); await sleep(250);
  };
  const before = await bank();
  await hold(1);
  const saved = await bank(), say = await page.evaluate(() => ({ shown: !document.querySelector('.undo-box').hidden, text: document.querySelector('#undoSay').textContent, sr: document.querySelector('#sr').textContent }));
  if (saved[1] !== CALL.gramophone) problems.push('holding key 2 saved ' + saved[1]);
  if (!say.shown || !say.text.includes(CALL.gramophone)) problems.push(`no Undo offered after saving over key 2 (“${say.text}”)`);
  if (!say.sr.includes(before[1])) problems.push('the announcement does not say what key 2 held: ' + say.sr);
  await page.click('#undo'); await sleep(250);
  const after = await bank(), st = await page.evaluate(() => ({ sr: document.querySelector('#sr').textContent, hidden: document.querySelector('.undo-box').hidden }));
  if (after[1] !== before[1]) problems.push('Undo left key 2 as ' + after[1]);
  if (!st.hidden) problems.push('the Undo offer stayed after it was used');
  if (!/again/.test(st.sr)) problems.push('Undo was not announced: ' + st.sr);
  await hold(2); await page.keyboard.press('Control+z'); await sleep(250);
  if ((await bank())[2] !== before[2]) problems.push('Ctrl+Z did not undo the save over key 3');
  await sleep(1600); await page.click('#presets button[data-slot="0"]'); await sleep(1500); // a press after a hold tunes
  if ((await page.evaluate(() => window.SKY.TUNED && window.SKY.TUNED.call)) !== before[0]) problems.push('a press after a hold did not tune key 1');
  await page.reload(); await sleep(600);
  const reloaded = await bank();
  if (reloaded.join() !== before.join()) problems.push('after a reload the bank is ' + reloaded.join());
  return finish(t, 'preset saved over another: Undo and Ctrl+Z', problems);
}

// One pointer, power first (4 Dec 2026): with the set off a key moves the pointer and the set stays quiet until Power;
// the band switch, from the button or B, leaves the pointer where it stands and reads the other scale there.
async function onePointer(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40 };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  const st = () => page.evaluate(() => { const R = window.SKY.R; return { on: R.on, band: R.band, f: R.f[R.band], x: parseFloat(document.querySelector('#needle').style.left), sr: document.querySelector('#sr').textContent, playing: (window.SKY.A.el && !window.SKY.A.el.paused) || false }; });
  await page.click('#power'); await sleep(500);
  const W = api.STATIONS.find((x) => x.key === 'whodunit');
  await page.click(`#presets button[data-key="${W.key}"]`); await sleep(1200);
  const off = await st();
  if (off.on || off.playing) problems.push('a preset pressed with the set off turned it on');
  if (Math.abs(off.f - W.f) > 0.01) problems.push(`with the set off, the key moved the pointer to ${off.f}, not ${W.f}`);
  if (!/Power/.test(off.sr)) problems.push('pressing a key with the set off did not say Power turns it on: ' + off.sr);
  await page.click('#power');
  for (let i = 0; i < 30 && (await page.evaluate(() => window.SKY.TUNED && window.SKY.TUNED.call)) !== CALL.whodunit; i++) await sleep(200);
  if ((await page.evaluate(() => window.SKY.TUNED && window.SKY.TUNED.call)) !== CALL.whodunit) problems.push('Power did not come on where the key left the pointer');
  const at = await st(), pos = await page.evaluate(([b, f]) => window.SKY.posOf(b, f), [at.band, at.f]);
  for (const [how, b] of [['#bFM', 'FM'], ['#bSW', 'SW'], ['b', 'AM']]) {
    if (how === 'b') { await page.evaluate(() => document.activeElement.blur()); await page.keyboard.press('b'); } else await page.click(how);
    await sleep(300);
    const s2 = await st(), want = await page.evaluate(([bb, x]) => window.SKY.fAt(bb, x), [b, pos]);
    if (s2.band !== b) problems.push(`${how} did not switch to ${b}`);
    if (Math.abs(s2.x - at.x) > 1) problems.push(`switching to ${b} moved the pointer from ${at.x} to ${s2.x} px`);
    if (Math.abs(s2.f - want) > 0.01) problems.push(`on ${b} the pointer reads ${s2.f}, not ${want.toFixed(2)}`);
    if (!s2.sr.length) problems.push(`switching to ${b} said nothing`);
  }
  return finish(t, 'one pointer, power first: a key with the set off, the band switch', problems);
}

// Reset and Share, under the keys once a bank differs from the one it came with: Reset puts it back, with Undo, and
// Share gives a link (#FM=89.5,…) that offers its bank where it's opened, Use or Keep mine; a link that isn't one is left alone.
async function bankTools(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40 };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  const bank = () => page.evaluate(() => [...document.querySelectorAll('#presets button')].map((b) => b.querySelector('b').textContent).join(','));
  const shown = (sel) => page.evaluate((x) => { const e = document.querySelector(x); return !!e && !e.closest('[hidden]') && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0; }, sel);
  if (await shown('#presetReset')) problems.push('Reset shows while the AM bank is the one it came with');
  await page.click('#bFM'); await sleep(300); await page.click('#presets button[data-slot="1"]'); await sleep(1500);
  await page.keyboard.press('Shift+Digit6'); await sleep(300); // a key that comes empty: a station saved over puts Undo where Reset and Share go, for 10 s
  const custom = await bank();
  if (custom !== [...FM_BANK.slice(0, 5), CALL.freeform].join()) problems.push('Shift+6 saved the FM bank as ' + custom);
  if (!(await shown('#presetReset')) || !(await shown('#presetShare'))) problems.push('Reset and Share do not show once the FM bank is changed');
  const names = await page.evaluate(() => ['#presetReset', '#presetShare'].map((x) => document.querySelector(x).getAttribute('aria-label')));
  if (names.join() !== 'Reset the FM presets,Share the FM presets') problems.push('Reset and Share are named ' + names.join(' / '));
  const link = await page.evaluate(() => window.SKY.bankLink('FM')), fq = (k) => api.STATIONS.find((x) => x.key === k).f.toFixed(1);
  if (!link.endsWith(`#FM=${[...['nocturne', 'freeform', 'tapers', ...FM_LATE.slice(0, 2)].map((k, i) => (FM_BANK[i] === CALL[k] ? fq(k) : '')), fq('freeform')]}`)) problems.push('the FM link is ' + link);
  await page.click('#presetShare'); await sleep(400);
  const heard = () => page.evaluate(() => document.querySelector('#sr').textContent);
  if (!/Link copied|address bar/.test(await heard())) problems.push('Share did not say where the link went');
  // pressed as the dial comes to rest, before the station there has been named: its name, a moment later, stays unsaid
  await page.click('#presets button[data-slot="0"]'); await sleep(700); await page.click('#presetShare'); await sleep(2500);
  if (!/Link copied|address bar/.test(await heard())) problems.push('the station’s name took the place of what Share said: ' + (await heard()));
  await page.click('#presetReset'); await sleep(300);
  const reset = await bank(), r = await page.evaluate(() => ({ undo: !document.querySelector('.undo-box').hidden, focus: document.activeElement.id }));
  if (reset !== FM_BANK.join()) problems.push('Reset left the FM bank as ' + reset);
  if (!r.undo || r.focus !== 'undo') problems.push(`after Reset, Undo is ${r.undo ? '' : 'not '}offered and the focus is on #${r.focus}`);
  await page.keyboard.press('Control+z'); await sleep(300);
  if ((await bank()) !== custom) problems.push('Ctrl+Z after Reset left the FM bank as ' + (await bank()));
  // the link, opened (audit S8): the dial shows AM and a line at the top asks, Use them or Keep mine, with the keys as
  // they were until then and the address dropping the link. Use: the AM keys take its frequencies, with Undo. Keep
  // mine: nothing changes, then or after a reload.
  const am = (k) => String(api.STATIONS.find((x) => x.key === k).f), mine = ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'gramophone'].map((k) => CALL[k]).join();
  const asked = () => page.evaluate(() => ({ band: window.SKY.R.band, ask: !document.querySelector('.link-box').hidden, say: document.querySelector('#linkSay').textContent, undo: !document.querySelector('.undo-box').hidden, hash: location.hash }));
  await page.goto(`http://nd.test/?debug=1&link=1#AM=${am('gramophone')},,${am('whodunit')}`); await sleep(1500);
  let got = await asked();
  if (got.band !== 'AM' || !got.ask || !/Use the AM presets in this link/.test(got.say) || got.undo || got.hash) problems.push('after the link: ' + JSON.stringify(got));
  if ((await bank()) !== mine) problems.push('the link changed the AM keys before Use: ' + (await bank()));
  await page.click('#linkUse'); await sleep(300);
  got = await asked();
  if ((await bank()) !== [CALL.gramophone, 2, CALL.whodunit, 4, 5, 6].join()) problems.push('Use set the AM bank as ' + (await bank()));
  if (got.ask || !got.undo) problems.push('after Use: ' + JSON.stringify(got));
  await page.click('#undo'); await sleep(300);
  if ((await bank()) !== mine) problems.push('Undo after Use left the AM bank as ' + (await bank()));
  await page.goto(`http://nd.test/?debug=1&link=3#AM=${am('gramophone')},,${am('whodunit')}`); await sleep(1500);
  await page.click('#linkKeep'); await sleep(300);
  got = await asked();
  if (got.ask || got.undo || (await bank()) !== mine) problems.push(`Keep mine: the line ${got.ask ? 'stayed' : 'went'}, and the AM bank is ${await bank()}`);
  await page.goto('http://nd.test/?debug=1&link=4'); await sleep(1500);
  if ((await bank()) !== mine) problems.push('after Keep mine and a reload, the AM bank is ' + (await bank()));
  await page.goto('http://nd.test/?debug=1&link=2#AM=99999,640'); await sleep(1500);
  if (await page.evaluate(() => !document.querySelector('.undo-box').hidden || !document.querySelector('.link-box').hidden || location.hash !== '')) problems.push('a link with a frequency off the dial was offered, or stayed in the address');
  t.started = true; // the check is about the keys, and the page it ends on is a fresh one, off
  return finish(t, 'presets: Reset, Share, and a bank from a link', problems);
}

// The whole Archive out of reach: the card says so instead of blaming one file after another, and a station that
// loads again clears it.
async function archiveOutage(browser) {
  // After the outage the check tunes the first preset, WHOX, wherever its program is, so its items around then get
  // stand-ins at their own length. A 240 s stand-in for a program 23 minutes in reads as a file ending early, and with
  // under a minute of the slot left the page bridges it with the interval signal, so nothing plays within the check's
  // 20 s: it failed so on 4 Dec 2026, in Chrome and WebKit alike, whenever WHOX was in a program's last minute.
  const W = api.STATIONS.find((x) => x.key === 'whodunit'), len = {};
  for (let c = SCH.at(W, end(a.c) - 40); c.start < end(a.c) + 60; c = SCH.at(W, c.start + c.seg.d + 0.01)) if (c.seg.f) len[url(c.seg)] = c.seg.nd || c.seg.d;
  const sc = { at: end(a.c), first: a.c, lead: 40, failAll: true, len };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  t.started = true; // nothing can start: that is the point
  const { page } = t, problems = [], card = () => page.evaluate(() => document.querySelector('#card').textContent);
  let saw = false;
  for (let i = 0; i < 40 && !saw; i++) { saw = /Internet Archive isn’t answering/.test(await card()); if (!saw) await sleep(500); }
  if (!saw) problems.push('no outage message after 20 s of failures: ' + (await card()).slice(0, 120));
  sc.failAll = false;
  await page.click('#presets button[data-slot="0"]');
  let clear = false;
  for (let i = 0; i < 40 && !clear; i++) { await sleep(500); clear = !/Internet Archive isn’t answering/.test(await card()) && (await players(page)).some((p) => p.carrier && !isClip(p) && p.t > 0.5); }
  if (!clear) problems.push('the outage message stayed, or nothing played, after a station loaded again');
  return finish(t, 'the Archive out of reach: said so, then cleared', problems);
}

// Please stand by (the owner's call of 10 Dec 2026): once the Archive has been out of reach for a minute, the tuned station
// says so in its own voice (its trouble take), the interval signal carries on between, and it's said again three
// minutes on, not at every retry. The tuned station's own take (approved 11 Dec), else one of its legal IDs in its
// place; the minute and the three minutes are moved back rather than waited out.
async function standbyPlay(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40, failAll: true };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  t.started = true; // nothing from the Archive can start: that is the point
  const { page } = t, problems = [];
  const state = () => page.evaluate(() => ({ kind: window.SKY.A.kind, since: window.SKY.OUTAGE.since, ready: !!window.SKY.STANDBY.url, key: window.SKY.STANDBY.key }));
  const times = () => page.evaluate(() => (window.SKY.log().match(/→ \S+ please stand by/g) || []).length);
  const given = await page.evaluate(() => {
    const S = window.SKY.TUNED, a = window.SKY.ANN[S.key] || {}, L = (a.legal || a.sweeper || [])[0];
    if ((a.trouble || []).length) return S.key;
    if (!L) return '';
    a.trouble = [{ id: 'trouble', file: L.file, end: L.end }];
    window.SKY.ANN[S.key] = a;
    return S.key;
  });
  if (!given) problems.push('the tuned station has no recording to stand in for its take');
  let down = false;
  for (let i = 0; i < 40 && !down; i++) { down = (await state()).since > 0; if (!down) await sleep(500); }
  if (!down) problems.push('the Archive never looked out of reach');
  await sleep(2500);
  const early = await state();
  if (early.kind === 'standby') problems.push('said before the minute was up');
  if (!early.ready || early.key !== given) problems.push(`the take wasn't readied once the outage began: ${JSON.stringify(early)}`);
  await page.evaluate(() => { window.SKY.OUTAGE.since -= 61; });
  let said = false;
  for (let i = 0; i < 40 && !said; i++) { said = (await state()).kind === 'standby'; if (!said) await sleep(200); }
  if (!said) problems.push('not said a minute into the outage: ' + JSON.stringify(await state()));
  let back = false;
  for (let i = 0; i < 80 && !back; i++) { await sleep(250); back = (await state()).kind === 'interval'; }
  if (!back) problems.push('the interval signal did not come back after it: ' + (await state()).kind);
  await sleep(3000);
  if ((await times()) !== 1) problems.push(`said ${await times()} times within three minutes`);
  await page.evaluate(() => { window.SKY.OUTAGE.said -= 181; });
  said = false;
  for (let i = 0; i < 40 && !said; i++) { said = (await state()).kind === 'standby'; if (!said) await sleep(200); }
  if (!said || (await times()) !== 2) problems.push(`not said again three minutes on (${await times()} in all)`);
  return finish(t, 'the Archive out of reach for a minute: please stand by, again three minutes on', problems);
}

// A recording whose first request hangs, as on 30 Nov when one took 15.2 s to start: the browser reports the
// stall, the page asks for the file again about 6 s after it began waiting, and the record plays, once.
async function stallRetry(browser) {
  const u = url(a.c.seg), sc = { at: end(a.c), first: a.c, lead: 40, stallFirst: [u] };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  // Its position says nothing while it waits (it reads the seek target), so: the log, then the clock moving.
  let log = '';
  for (let i = 0; i < 80; i++) { log = await page.evaluate(() => window.SKY.log()); if (/retry 1:[\s\S]*playing media/.test(log)) break; await sleep(250); }
  const at = async () => ((await players(page)).find((p) => p.src === u) || { t: -1 }).t, t1 = await at();
  await sleep(1500);
  const playing = (await at()) > t1 + 1;
  t.started = playing;
  const m = /retry 1: stalled (\d+\.\d) s/.exec(log);
  if (!m) problems.push('no retry in the log');
  else if (+m[1] < 5.9 || +m[1] > 9) problems.push(`asked again after ${m[1]} s of waiting, not about 6`);
  if (!/network stalled/.test(log)) problems.push("the browser's stall wasn't logged");
  if (/retry 2:/.test(log)) problems.push('asked a second time, though the first retry answered');
  if (!playing) problems.push('the record never played after the retry');
  return finish(t, 'a stalled first request: asked again after 6 s, then played', problems);
}

// For 1.2 s after power-on the card and the tab's title say the set is warming up, and they're drawn twice a second, so
// a check that reads them waits for the station's own (1.2 s from here was too soon in Firefox, 24 Dec 2026).
const cardUp = (page) => page.waitForFunction(() => document.querySelector('#card').dataset.state === 'tuned', null, { timeout: 5000 }).catch(() => {});

// What assistive technology and the browser tab are told: the tab's title, the tuning knob's value, and the
// station rows' names and descriptions.
async function labelsCheck(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40 };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await sleep(1200); await cardUp(page);
  const st = await page.evaluate(() => ({
    title: document.title, dial: document.querySelector('#tuneDial').getAttribute('aria-valuetext'),
    knob: document.querySelector('#tuneKnob').getAttribute('aria-valuetext'), knobNow: document.querySelector('#tuneKnob').getAttribute('aria-valuenow'),
    rows: [...document.querySelectorAll('#rows .row')].map((r) => ({ cur: r.getAttribute('aria-current') })),
  }));
  // A row is named from its own text, so its name and description are read as Chrome gives them to assistive
  // technology: in Chrome only, whose accessibility tree the check reads.
  if (CHROME) {
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('DOM.enable'); await cdp.send('Accessibility.enable');
    const { root } = await cdp.send('DOM.getDocument', { depth: 0 });
    const { nodeIds } = await cdp.send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: '#rows .row' });
    for (const [i, nodeId] of nodeIds.entries()) {
      const n = (await cdp.send('Accessibility.getPartialAXTree', { nodeId, fetchRelatives: false })).nodes[0];
      Object.assign(st.rows[i], { name: n.name ? n.name.value : '', desc: n.description ? n.description.value : '' });
    }
  }
  st.title = st.title.replace(/^Preview · /, ''); // a preview copy (build.py --preview or --next) says so first
  if (!st.title.startsWith(CALL.gramophone + ' · ') || !/ — Needle & Dial$/.test(st.title)) problems.push('the tab title while tuned: ' + st.title);
  if (!st.knobNow || st.knob !== st.dial || !st.knob.includes(CALL.gramophone)) problems.push(`the tuning knob says “${st.knob}”, the dial “${st.dial}”`);
  if (CHROME) {
    const long = st.rows.filter((r) => !r.name || r.name.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length > 8);
    if (long.length) problems.push(`${long.length} station rows with a long or missing name: ${long.map((r) => r.name).join('; ')}`);
    const bare = st.rows.filter((r) => !/On now|Now playing/.test(r.desc));
    if (bare.length) problems.push(`${bare.length} station rows without what's on in their description`);
  }
  if (st.rows.filter((r) => r.cur === 'true').length !== 1) problems.push('station rows marked current: ' + st.rows.filter((r) => r.cur === 'true').length);
  // The lock screen and the media controls: the station, and its picture (icons/stations, drawn by tools/icons.js).
  const ms = await page.evaluate(() => { const m = navigator.mediaSession && navigator.mediaSession.metadata; return m ? { artist: m.artist, art: [...(m.artwork || [])].map((x) => [x.src, x.sizes, x.type]) } : null; });
  if (!ms || !ms.artist.includes(CALL.gramophone)) problems.push(`the lock screen's station: ${ms ? ms.artist : 'nothing set'}`);
  else if (ms.art.length !== 1 || !/^http:\/\/nd\.test\/icons\/stations\/gramophone\.jpg$/.test(ms.art[0][0]) || ms.art[0][1] !== '512x512' || ms.art[0][2] !== 'image/jpeg') problems.push(`the lock screen's picture: ${JSON.stringify(ms.art)}`);
  await page.click('#power'); await sleep(600);
  const off = (await page.evaluate(() => document.title)).replace(/^Preview · /, '');
  if (!/^Needle & Dial — /.test(off)) problems.push('the tab title with the radio off: ' + off);
  return finish(t, 'labels: tab title, tuning knob value, station rows, lock screen', problems);
}

// A recording under a Creative Commons license names it on its card, with its creator's credit, and links the
// license (audit C3, 3 Dec): a Free Form track, its license from the Archive (catalog/rights.json, inlined in the
// page) or, failing that, from its album in the catalog.
const RIGHTS = JSON.parse((HTML.split('<script id="rights" type="application/json">')[1] || '{}</script>').split('</script>')[0]);
async function licenseCard(browser) {
  const KF = api.STATIONS.find((x) => x.key === 'freeform');
  let c = SCH.at(KF, tnow() + 300);
  for (let k = 0; k < 400 && !(media(c) && !c.seg.cut && c.seg.d > 120); k++) c = SCH.at(KF, c.start + c.seg.d + 0.01);
  const sc = { at: c.start + 60, first: c, lead: 40, tune: ['FM', KF.f] };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await sleep(1200); await cardUp(page);
  const card = await page.evaluate(() => { const r = document.querySelector('#card .prights'), l = r && r.querySelector('.plic');
    return { rights: r ? r.textContent : '', lic: l ? l.textContent : '', shown: l ? l.getBoundingClientRect().right <= r.getBoundingClientRect().right + 0.5 : false,
      links: [...document.querySelectorAll('#card .prights a')].map((a) => ({ href: a.href, rel: a.rel })) }; });
  const r = (RIGHTS.items || {})[c.seg.id], L = r && RIGHTS.licences[r[0]], name = L ? L[0] : c.seg.l;
  if (!name) problems.push(`no license known for ${c.seg.id}: Free Form's catalog gives every album one`);
  else if (card.lic !== name || !card.shown) problems.push(`the card's rights line should end with “${name}”, in view: “${card.rights}”`);
  if (L && !(card.links.length === 1 && card.links[0].href === L[1] && /license/.test(card.links[0].rel))) problems.push(`the card should link ${L[1]} as its license: ${JSON.stringify(card.links)}`);
  if (!L && card.links.length) problems.push('a license link with no link to give');
  return finish(t, 'the card names the license and links it: a Free Form track', problems);
}

// A page left open learns of a new build (audit A2, 3 Dec): back in the foreground it asks for version.json, and with
// a newer build out, a radio that's off loads it at once; one that's playing shows the update line instead, and loads
// the newer build when it's turned off.
// The fade's level is worked out from what was set, not read back from the gain, since Firefox's gain doesn't say where
// a fade has got to (audit T4). Where the gain does say (Chrome, WebKit), the two agree through a fade out and back in.
async function fadeModel(browser) {
  const name = "the fade's level, worked out, agrees with the gain's own";
  if (!PARAMS) return { name: name + ' (not in Firefox, whose gain says nothing of a fade)', ok: true, problems: [], log: '' };
  const t = await open(browser, { at: end(a.c), first: a.c }, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await sleep(1500);
  const r = await page.evaluate(async () => {
    const K = window.SKY, A = K.A;
    if (!A.pre || !A.ctx) return { none: true };
    const out = [], nap = (ms) => new Promise((ok) => setTimeout(ok, ms));
    for (const v of [0, 1]) { K.fadeTo(v); for (let i = 0; i < 12; i++) { await nap(12); out.push([A.pre.gain.value, K.fadeNow(A.ctx.currentTime)]); } }
    return { out };
  });
  if (r.none) problems.push('no fade to check: the page played without Web Audio');
  else {
    const worst = Math.max(...r.out.map(([g, f]) => Math.abs(g - f))), low = Math.min(...r.out.slice(0, 12).map(([g]) => g)), high = r.out[r.out.length - 1][0];
    if (worst > 0.08) problems.push(`the worked-out fade is ${worst.toFixed(3)} from the gain's own`);
    if (low > 0.2 || high < 0.9) problems.push(`the fade went down to ${low.toFixed(2)} and back up to ${high.toFixed(2)}`);
  }
  return finish(t, name, problems);
}

// The page's weeks come in files beside it (audit A3, 4 Dec), which its head asks for. A context for checking how
// they load: the page, its weeks (serveWeeks, opt), and the Archive and fonts refused, as nothing here plays.
async function weeksPage(browser, opt, qs = '') {
  const ctx = await browser.newContext(), errors = [], t = { ctx, errors, loads: 0, versions: 0 };
  await ctx.route(/fonts\.(googleapis|gstatic)\.com|archive\.org/, (r) => r.abort());
  await ctx.route('http://nd.test/**', (r) => { if (r.request().resourceType() === 'document') t.docs = (t.docs || 0) + 1; return r.fulfill({ status: 200, contentType: 'text/html', body: HTML }); });
  t.asked = await serveWeeks(ctx, opt);
  await ctx.route('http://nd.test/version.json*', (r) => { t.versions++; return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ build: 'newer than this page' }) }); });
  t.page = await ctx.newPage();
  t.page.on('pageerror', pageError(errors));
  t.page.on('load', () => t.loads++);
  await t.page.goto('http://nd.test/?debug=1' + qs);
  return t;
}
const started = (page, ms) => page.waitForFunction(() => window.SKY, null, { timeout: ms }).then(() => true, () => false);
const waitLine = (page) => page.evaluate(() => (document.getElementById('wait').hidden ? '' : document.getElementById('waitNote').textContent));

// The page asks for each of the weeks it starts with once (its head asks, and its script takes the request over), and
// the radio starts from them: the weeks it carries to the one on the air, and the next if its Monday is under six
// hours off (audit P5), its stations on the dial, no line saying it's waiting. A later week isn't asked for yet.
async function weeksLoad(browser) {
  const name = "the page's weeks: each file it starts with asked for once, by the head, and the radio starts from them";
  if (!FILES.length) return { name: name + ' (this page has its weeks written in)', ok: true, problems: [], log: '' };
  const t = await weeksPage(browser, {}), { page } = t, problems = [];
  const now = Date.now() / 1000, due = OWN.filter((s, i) => !i || !api.weekOf || weekStart(api.weekOf(s.from)) - 6 * 3600 <= now).map((s) => s.from);
  if (!(await started(page, 15000))) problems.push('the radio never started');
  else {
    const dueParts = new Set(OWN.filter((x) => due.includes(x.from)).flatMap((x) => x.parts || []));
    for (const w of OWN.filter((x) => x.src)) {
      const n = t.asked.filter((x) => x.u === '/' + w.src).length, want = due.includes(w.from) ? 1 : 0;
      if (n !== want) problems.push(`${w.src}: asked for ${n} times, not ${want ? 'once' : 'yet'}`);
      for (const src of w.parts || []) { const m = t.asked.filter((x) => x.u === '/' + src).length, wp = dueParts.has(src) ? 1 : 0; if (m !== wp) problems.push(`${src} (the week of ${w.from}): asked for ${m} times, not ${wp ? 'once' : 'yet'}`); }
    }
    await page.waitForFunction((n) => window.SKY.parts.length >= n, dueParts.size, { timeout: 10000 }).catch(() => {});
    const st = await page.evaluate(() => ({ weeks: window.SKY.snapshots, later: window.SKY.later, parts: window.SKY.parts, rows: document.querySelectorAll('#rows .row').length, log: window.SKY.log() }));
    if (st.parts.length !== dueParts.size) problems.push(`${st.parts.length} of the ${dueParts.size} stations' files are in`);
    if (JSON.stringify(st.weeks) !== JSON.stringify(due)) problems.push(`the radio has the weeks ${st.weeks.join(', ')}; it should start with ${due.join(', ')}`);
    if (JSON.stringify(st.later) !== JSON.stringify(OWN.map((s) => s.from).filter((f) => !due.includes(f)))) problems.push(`the weeks waiting: ${st.later.join(', ') || 'none'}`);
    if (!st.rows) problems.push('no station on the dial');
    if (await waitLine(page)) problems.push('the line saying the radio is waiting for its schedule shows, with the schedule in');
    if (!/the schedule: the week of [\d-]+(, the week of [\d-]+)*, in \d+ ms/.test(st.log)) problems.push('no line in the log for the weeks coming in');
  }
  const log = await page.evaluate(() => (window.SKY ? window.SKY.log() : ''));
  for (const e of t.errors) problems.push('page error: ' + e);
  await t.ctx.close();
  return { name, ok: !problems.length, problems, log };
}

// A later week (audit P5, 8 Dec 2026): the page starts without a week whose Monday is more than six hours off, Sunday
// morning too, and asks for it when the Radio Log shows a day of it; a page whose clock is under six hours from that Monday asks for
// it as it starts, and one left open asks within 15 seconds of its clock passing that mark. The week here is a
// stand-in two weeks after the page's last, its catalog unchanged, served from beside the page; the page's clock
// moved to it (?debug=1&at=…). On the page left open it is one station's first week too (audit A17): the page's own
// weeks are served without 6925, which is off the dial until the later week starts, and then on it.
async function weeksLater(browser) {
  const name = 'a later week: asked for when the Radio Log or the clock needs it, not as the page starts, and a new station with it';
  if (!FILES.length || !api.weekOf) return { name: name + ' (this page has its weeks written in)', ok: true, problems: [], log: '' };
  const W1 = new Date(Date.parse(OWN[OWN.length - 1].from + 'T12:00:00Z') + 14 * 864e5).toISOString().slice(0, 10), src = 'weeks/later-week-stand-in.json';
  const last = OWN[OWN.length - 1], lastFile = JSON.parse(fs.readFileSync(path.join(path.dirname(htmlPath), last.src), 'utf8'));
  // The stand-in is the last week's file, holiday programs and all, naming its stations' files anew, as a later week
  // does (each week's are its own): so they're still on their way when it comes in. Put together before they were in,
  // a station whose record a holiday program named had none to play, and its week didn't build (11 Dec 2026).
  const rename = (p) => p.replace(/^parts\//, 'parts/later-'), standIn = JSON.parse(JSON.stringify(Object.assign({}, lastFile, { from: W1 })));
  const NEW = 'numbers', NEW_CALL = api.STATIONS.find((s) => s.key === NEW).call, ownFiles = OWN.map((w) => ({ src: w.src, body: JSON.parse(fs.readFileSync(path.join(path.dirname(htmlPath), w.src), 'utf8')) }));
  standIn.catalog[NEW] = JSON.parse(JSON.stringify(ownFiles.map((x) => x.body.catalog[NEW]).filter(Boolean).pop()));
  for (const v of Object.values(standIn.catalog || {})) if (v && typeof v.src === 'string') v.src = rename(v.src);
  const list = OWN.concat([Object.assign({ from: W1, src }, last.parts ? { parts: last.parts.map(rename) } : {})]), html = HTML.replace(/(<script id="catalog" type="application\/json">)[^<]*(<\/script>)/, (m, a, b) => a + JSON.stringify(list) + b);
  const start = weekStart(api.weekOf(W1)), problems = [], logs = [];
  const open = async (at, without) => { // without: a station the page's own weeks leave out
    const ctx = await browser.newContext({ timezoneId: 'America/New_York' }), t = { ctx, errors: [], later: [] }; // the schedule's own time, whatever the machine's
    // (a page west of Eastern lists Sunday to past the turn of the week, so its Radio Log asks for the week on Sunday)
    await ctx.route(/fonts\.(googleapis|gstatic)\.com|archive\.org/, (r) => r.abort());
    await ctx.route('http://nd.test/**', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: html }));
    await serveWeeks(ctx);
    for (const x of without ? ownFiles : []) { const body = JSON.stringify(Object.assign({}, x.body, { catalog: Object.fromEntries(Object.entries(x.body.catalog).filter(([k]) => k !== without)) })); await ctx.route('http://nd.test/' + x.src, (r) => r.fulfill({ status: 200, contentType: 'application/json', body })); }
    await ctx.route('http://nd.test/' + src, (r) => { t.later.push(performance.now()); return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(standIn) }); });
    await ctx.route('http://nd.test/parts/later-*', (r) => { const f = path.join(path.dirname(htmlPath), 'parts', new URL(r.request().url()).pathname.replace('/parts/later-', '')); return r.fulfill({ status: 200, contentType: 'application/json', body: fs.readFileSync(f) }); });
    await ctx.route('http://nd.test/version.json*', (r) => r.fulfill({ status: 404, body: 'not found' }));
    t.page = await ctx.newPage();
    t.page.on('pageerror', pageError(t.errors));
    await t.page.goto('http://nd.test/?debug=1&at=' + encodeURIComponent(new Date(at * 1000).toISOString()));
    t.ok = await started(t.page, 15000);
    t.t0 = performance.now();
    return t;
  };
  const has = (t) => t.page.evaluate((w) => window.SKY.snapshots.includes(w) && !window.SKY.later.length, W1);
  const close = async (t, label) => { logs.push(`--- ${label}\n` + (await t.page.evaluate(() => (window.SKY ? window.SKY.log() : '')))); for (const e of t.errors) problems.push(`${label}: page error: ${e}`); await t.ctx.close(); };
  // Friday before it: not asked for; then Monday in the Radio Log asks.
  let t = await open(start - 3 * 86400 + 12 * 3600);
  if (!t.ok) problems.push('three days before the later week: the radio never started');
  else {
    if (t.later.length || (await has(t))) problems.push(`three days before the later week, the page asked for it as it started (${t.later.length} times)`);
    await t.page.evaluate(() => document.querySelector('#rlDays button[data-day="3"]').click());
    for (let i = 0; i < 50 && !(await has(t)); i++) await sleep(100);
    if (!(await has(t))) problems.push(`Monday in the Radio Log: the later week isn't in (asked for ${t.later.length} times)`);
    else if (t.later.length !== 1) problems.push(`Monday in the Radio Log: the later week asked for ${t.later.length} times, not once`);
    const log = await t.page.evaluate(() => window.SKY.log());
    if (!new RegExp(`the week of ${W1}: in, asked for as the clock or the Radio Log needed it`).test(log)) problems.push('no line in the log for the later week coming in');
    if (new RegExp(`the week of ${W1} didn't load`).test(log)) problems.push('the later week failed to come in at first: ' + (log.match(new RegExp(`the week of ${W1} didn't load[^\\n]*`)) || [''])[0]);
    const weeks = await t.page.evaluate(() => window.SKY.snapshots);
    if (weeks.filter((x) => x === W1).length !== 1) problems.push(`the radio has the weeks ${weeks.join(', ')}: the later week more than once`);
  }
  await close(t, 'three days before');
  // Sunday morning before it, nine hours before the six: KOTW on the air, its next two its sign-off and Monday's sign-on
  // (840's daytimer), which the rows list only once the week's in. Not asked for as the page starts (13 Dec 2026: CI
  // failed on Sunday afternoons, the rows asking for the week from Sunday morning on).
  t = await open(start - 15 * 3600);
  if (!t.ok) problems.push('Sunday morning before the later week: the radio never started');
  else {
    await sleep(1500);
    if (t.later.length || (await has(t))) problems.push(`Sunday morning before the later week, the page asked for it as it started (${t.later.length} times)`);
  }
  await close(t, 'Sunday morning before');
  // Two hours before it: asked for as the page starts.
  t = await open(start - 2 * 3600);
  if (!t.ok) problems.push('two hours before the later week: the radio never started');
  else if (t.later.length !== 1 || !(await has(t))) problems.push(`two hours before the later week, the page started without it (asked for ${t.later.length} times)`);
  await close(t, 'two hours before');
  // Left open from Friday, its clock moved on to six hours before the week: asked for within 15 s or so, by the clock
  // (or sooner, by a station's next two programs reaching into the week, as Tapers' can 6.5 hours on).
  t = await open(start - 3 * 86400 + 12 * 3600, NEW);
  const moveTo = (at) => t.page.evaluate((to) => { window.SKY.clock.shift += to * 1000 - Date.now() - window.SKY.clock.off - window.SKY.clock.shift; }, at);
  if (!t.ok) problems.push('left open: the radio never started');
  else {
    await sleep(1000);
    if ((await dialCalls(t.page)).includes(NEW_CALL)) problems.push(`${NEW_CALL} is on the dial before the first week that has it`);
    if (t.later.length) problems.push('three days before the later week, left open, the page asked for it with nothing needing it');
    await moveTo(start - 6 * 3600 + 2);
    for (let i = 0; i < 220 && !(await has(t)); i++) await sleep(100);
    if (!(await has(t))) problems.push('its clock six hours before the later week, the page left open didn\'t ask for it within 22 s');
    else {
      if ((await dialCalls(t.page)).includes(NEW_CALL)) problems.push(`${NEW_CALL} came on the dial with its first week's file, not on its Monday`);
      await moveTo(start + 30);
      for (let i = 0; i < 180 && !(await dialCalls(t.page)).includes(NEW_CALL); i++) await sleep(100);
      if (!(await dialCalls(t.page)).includes(NEW_CALL)) problems.push(`its first week begun, ${NEW_CALL} isn't on the dial of a page left open within 18 s`);
    }
  }
  await close(t, 'left open, the clock moved on');
  return { name, ok: !problems.length, problems, log: logs.join('\n') };
}

// The Radio Log and a week not drafted yet (audit A13, 14 Dec 2026). On a page that carries only this week, the log
// lists this week's days, and a day of next week says when its programs come instead of listing them from this week's
// catalog, as it did; the page whose next week is drafted lists that day. In Central time, Sunday's listings stop at
// the week's turn, at 11 PM, and the day says the rest comes with next week's.
async function radioLogUndrafted(browser) {
  const name = "the Radio Log: a week not drafted yet isn't listed, and its days say when it will be";
  const problems = [], logs = [];
  if (!FILES.length || !api.weekOf) return { name: name + ' (this page has its weeks written in)', ok: true, problems, log: '' };
  const only = HTML.replace(/(<script id="catalog" type="application\/json">)[^<]*(<\/script>)/, (m, a, b) => a + JSON.stringify(OWN.slice(0, 1)) + b);
  const mon = weekStart(api.weekOf(OWN[0].from)), turn = weekStart(api.weekOf(OWN[0].from) + 1), tuesday = mon + 36 * 3600; // Tuesday noon, Eastern
  const open = async (html, timezoneId) => {
    const ctx = await browser.newContext({ timezoneId }), t = { ctx, errors: [] };
    await ctx.route(/fonts\.(googleapis|gstatic)\.com|archive\.org/, (r) => r.abort());
    await ctx.route('http://nd.test/**', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: html }));
    await serveWeeks(ctx);
    await ctx.route('http://nd.test/version.json*', (r) => r.fulfill({ status: 404, body: 'not found' }));
    t.page = await ctx.newPage();
    t.page.on('pageerror', pageError(t.errors));
    await t.page.goto('http://nd.test/?debug=1&at=' + encodeURIComponent(new Date(tuesday * 1000).toISOString()));
    t.ok = await started(t.page, 15000);
    return t;
  };
  const day = (t, k) => t.page.evaluate((k) => {
    document.querySelector(`#rlDays button[data-day="${k}"]`).click();
    const body = document.querySelector('#rlBody'), hour = [...body.querySelectorAll('.rl-hour')].find((e) => e.getClientRects().length); // every hour's listings, the folded ones hidden
    // Safari used to print the first hour's top a second time, over the line above the columns.
    const twice = !!hour && hour.getClientRects()[0].top < body.firstElementChild.getBoundingClientRect().bottom;
    return { at: [...body.querySelectorAll('li')].map((li) => +li.dataset.at), text: body.textContent, twice };
  }, k);
  const close = async (t, label) => { logs.push(`--- ${label}\n` + (await t.page.evaluate(() => (window.SKY ? window.SKY.log() : '')))); for (const e of t.errors) problems.push(`${label}: page error: ${e}`); await t.ctx.close(); };
  const SOON = 'Next week’s programs are posted on Saturday.';
  let t = await open(only, 'America/New_York');
  if (!t.ok) problems.push('this week only, Eastern: the radio never started');
  else {
    const today = await day(t, 0), sunday = await day(t, 5), monday = await day(t, 6);
    if (!today.at.length) problems.push('this week only: Tuesday lists nothing');
    if (today.twice || sunday.twice) problems.push('the Radio Log prints its first hour over the line above it');
    if (!sunday.at.length || sunday.text.includes(SOON)) problems.push(`this week only: Sunday lists ${sunday.at.length} programs${sunday.text.includes(SOON) ? ' and says next week\'s come on Saturday' : ''}`);
    if (monday.at.length || !monday.text.includes(SOON)) problems.push(`this week only: next Monday lists ${monday.at.length} programs, and says ${JSON.stringify(monday.text.slice(0, 80))}`);
  }
  await close(t, 'this week only, Eastern');
  t = await open(only, 'America/Chicago');
  if (!t.ok) problems.push('this week only, Central: the radio never started');
  else {
    const sunday = await day(t, 5);
    if (!sunday.at.length) problems.push('this week only, Central: Sunday lists nothing');
    if (sunday.at.some((at) => at >= turn)) problems.push(`this week only, Central: Sunday lists ${sunday.at.filter((at) => at >= turn).length} programs from the week's turn on, next week's`);
    if (!sunday.text.includes(SOON)) problems.push('this week only, Central: Sunday doesn\'t say the rest of it comes with next week\'s');
  }
  await close(t, 'this week only, Central');
  if (OWN.length > 1 && api.weekOf(OWN[1].from) === api.weekOf(OWN[0].from) + 1) {
    t = await open(HTML, 'America/New_York');
    if (!t.ok) problems.push('next week drafted: the radio never started');
    else {
      const monday = await day(t, 6);
      if (!monday.at.length || monday.text.includes(SOON)) problems.push(`next week drafted: next Monday lists ${monday.at.length} programs${monday.text.includes(SOON) ? ' and says they come on Saturday' : ''}`);
    }
    await close(t, 'next week drafted');
  }
  return { name, ok: !problems.length, problems, log: logs.join('\n') };
}

// Each station's records in a file of their own (audit P5, 8 Dec 2026): the Gramophone's held back seven seconds, the
// radio starts without it after PART_WAIT, every other station on the dial, the needle on its frequency saying it's
// tuning in; then it comes in and goes on the dial in its place.
async function partsLate(browser) {
  const name = "a station's file late: the radio starts with the others, and it comes on the dial when its file is in";
  if (!PARTS.length) return { name: name + ' (this page has its stations written in)', ok: true, problems: [], log: '' };
  const gp = OWN[0].parts.find((src) => JSON.parse(fs.readFileSync(path.join(path.dirname(htmlPath), src), 'utf8')).k === 'gramophone');
  const t = await weeksPage(browser, { partDelay: (u) => (u === '/' + gp ? 7000 : 0) }), { page } = t, problems = [];
  const rows = () => page.evaluate(() => [...document.querySelectorAll('#rows .row')].map((el) => el.dataset.key));
  if (!(await started(page, 4000))) problems.push('the radio waited for the late file: it should start after 2.5 s with the others');
  else {
    const before = await rows();
    if (before.includes('gramophone')) problems.push('the Gramophone is on the dial before its file is in');
    // Every other station with something to play this week: not a talk station before its first week, whose file has no
    // lineup, nor the one of 840's two that hasn't the frequency now.
    const plays = OWN[0].parts.map((src) => JSON.parse(fs.readFileSync(path.join(path.dirname(htmlPath), src), 'utf8'))).filter((d) => d.k !== 'gramophone' && !(d.c.sh && !(d.c.sl || []).length)).map((d) => d.k);
    const off = await page.evaluate(() => window.SKY.STATIONS_ALL.filter((S) => S.sun && !window.SKY.holds(S, Date.now() / 1000)).map((S) => S.key)), want = plays.filter((k) => !off.includes(k));
    if (before.slice().sort().join() !== want.slice().sort().join()) problems.push(`on the dial before the Gramophone's file is in: ${before.join(', ')}; expected every other station with something to play (the Jukebox's records aren't served here): ${want.join(', ')}`);
    const card = await page.evaluate(() => { window.SKY.power(true); return new Promise((ok) => setTimeout(() => { window.SKY.sweepTo('AM', 1340, 1); setTimeout(() => ok(document.querySelector('#card').textContent), 600); }, 1500)); }); // past the warm-up
    if (!/WGPN 1340 AM: tuning in/.test(card)) problems.push(`the needle on 1340 AM before the Gramophone's file is in: “${card.slice(0, 120)}”`);
    await page.waitForFunction(() => [...document.querySelectorAll('#rows .row')].some((el) => el.dataset.key === 'gramophone'), null, { timeout: 12000 }).catch(() => {});
    const after = await rows();
    if (!after.includes('gramophone')) problems.push("the Gramophone isn't on the dial once its file is in");
    const log = await page.evaluate(() => window.SKY.log());
    if (!/the stations' records: \d+ of \d+ files in, in \d+ ms; the rest come on the dial as they arrive/.test(log)) problems.push('no line in the log for the radio starting without a station');
    if (!/WGPN is on the dial/.test(log)) problems.push('no line in the log for the Gramophone coming on the dial');
  }
  const log = await page.evaluate(() => (window.SKY ? window.SKY.log() : ''));
  for (const e of t.errors) problems.push('page error: ' + e);
  await t.ctx.close();
  return { name, ok: !problems.length, problems, log };
}

// A story read in parts plays as one program on Story Hour (the owner's report of 8 Dec 2026: A Christmas Carol showed as
// "Preface and Stave 1" through its every stave; and his ask that the library's stories in parts be named the same
// way): during its second part, the dial's row and the Radio Log name the story, not its first part, and the card
// names the story with the part now playing. The first such second part in the page's weeks, a library story's if
// there is one (from a week drafted since its parts carry its name), else a Christmas serial's, the page's clock moved
// to it; none, no check.
async function storyInParts(browser) {
  const name = 'a story in parts: the dial and the Radio Log name the story, the card the story and its part';
  const S = snapshotted && api.STATIONS.find((x) => x.key === 'storytime');
  const pick = (want) => {
    for (let w = weekAt(tnow()); w < weekAt(tnow()) + 4; w++) {
      const base = weekStart(w), segs = SCH.forWeek(S, w), g = segs.find((x) => x.k === 'prog' && x.pi === 1 && x.bk && want(x) && base + x.s > tnow() + 60);
      if (g) return { at: base + g.s + 90, seg: g, head: segs.filter((x) => x.s < g.s && x.pi === 0).pop() };
    }
    return null;
  };
  const found = S && (pick((x) => !x.hk) || pick((x) => !!x.hk));
  if (!found) return { name: name + ' (no story in parts on the page)', ok: true, problems: [], log: '' };
  const story = found.seg.bk;
  const t = await weeksPage(browser, {}, '&at=' + encodeURIComponent(new Date(found.at * 1000).toISOString())), { page } = t, problems = [];
  if (!(await started(page, 15000))) problems.push('the radio never started');
  else {
    await page.evaluate(() => [...document.querySelectorAll('#rows .row')].find((el) => el.dataset.key === 'storytime').click());
    await sleep(2500);
    const r = await page.evaluate(() => ({ row: document.querySelector('#rows .row[data-key="storytime"]').textContent.replace(/\s+/g, ' '),
      kick: (document.querySelector('#card .kicker') || {}).textContent || '', title: (document.querySelector('#card .ptitle') || {}).textContent || '',
      log: [...document.querySelectorAll('#rlBody li')].map((li) => li.textContent.replace(/\s+/g, ' ')).filter((x) => /WPGE/.test(x)) }));
    if (!r.row.includes(story + ' (')) problems.push(`the dial's row for Story Hour during ${found.seg.t}: “${r.row.trim().slice(0, 160)}”; it should name ${story}`);
    if (found.head && found.head.t !== story && r.row.includes(found.head.t)) problems.push(`the row still names the first part, ${found.head.t}`);
    if (r.title.trim() !== story) problems.push(`the card's title is “${r.title.trim()}”, not ${story}`);
    if (!/^Story · ./.test(r.kick.trim())) problems.push(`the card's kicker is “${r.kick.trim()}”: it should give the part`);
    if (!r.log.some((x) => x.includes(story + ' ('))) problems.push(`the Radio Log doesn't name ${story} on Story Hour`);
  }
  const log = await page.evaluate(() => (window.SKY ? window.SKY.log() : ''));
  for (const e of t.errors) problems.push('page error: ' + e);
  await t.ctx.close();
  return { name: `${name} (${story}, during ${found.seg.t})`, ok: !problems.length, problems, log };
}

// A 78 in parts on the Gramophone, during a later side: the card's top line and the dial's row say which side is
// on, since a record's sides can share a title (The "Daily Dozen").
async function recordSides(browser) {
  const name = "a record in parts: the card and the dial's row give the side";
  const S = snapshotted && api.STATIONS.find((x) => x.key === 'gramophone');
  let found = null;
  for (let w = weekAt(tnow()); S && !found && w < weekAt(tnow()) + 4; w++) {
    const base = weekStart(w), g = SCH.forWeek(S, w).find((x) => x.k === 'music' && x.part && x.part[0] > 1 && x.d > 60 && base + x.s > tnow() + 60);
    if (g) found = { at: base + g.s + 30, seg: g };
  }
  if (!found) return { name: name + ' (no record in parts on the page)', ok: true, problems: [], log: '' };
  const side = `side ${found.seg.part[0]} of ${found.seg.part[1]}`;
  const t = await weeksPage(browser, {}, '&at=' + encodeURIComponent(new Date(found.at * 1000).toISOString())), { page } = t, problems = [];
  if (!(await started(page, 15000))) problems.push('the radio never started');
  else {
    await page.evaluate(() => [...document.querySelectorAll('#rows .row')].find((el) => el.dataset.key === 'gramophone').click());
    await sleep(2500);
    const r = await page.evaluate(() => ({ row: document.querySelector('#rows .row[data-key="gramophone"]').textContent.replace(/\s+/g, ' '),
      kick: (document.querySelector('#card .kicker') || {}).textContent || '', title: (document.querySelector('#card .ptitle') || {}).textContent || '' }));
    if (!r.kick.includes(side)) problems.push(`the card's kicker is “${r.kick.trim()}”: it should say ${side}`);
    if (r.title.trim() !== found.seg.t) problems.push(`the card's title is “${r.title.trim()}”, not ${found.seg.t}`);
    if (!r.row.includes(`(${side})`)) problems.push(`the dial's row for the Gramophone: “${r.row.trim().slice(0, 160)}”; it should say (${side})`);
  }
  const log = await page.evaluate(() => (window.SKY ? window.SKY.log() : ''));
  for (const e of t.errors) problems.push('page error: ' + e);
  await t.ctx.close();
  return { name: `${name} (${found.seg.t}, ${side})`, ok: !problems.length, problems, log };
}

// A week's file fails twice (GitHub Pages having a moment): the page says it's waiting, asks again 2 and 10 seconds
// on, and on the third try the radio starts and the line goes.
async function weeksRetry(browser) {
  const name = "the page's weeks fail twice: it says it's waiting, asks again 2 and 10 s on, then starts";
  if (!FILES.length) return { name: name + ' (this page has its weeks written in)', ok: true, problems: [], log: '' };
  const t0 = Date.now() / 1000, t = await weeksPage(browser, { fails: 2 }), { page } = t, problems = [];
  await sleep(1000);
  if (!/didn’t load/.test(await waitLine(page))) problems.push(`a second after the first try failed, the line at the top says: ${JSON.stringify(await waitLine(page))}`);
  if (await page.evaluate(() => !!window.SKY)) problems.push('the radio started without its weeks');
  if (!(await started(page, 20000))) problems.push(`the radio never started; asked ${t.asked.length} times`);
  else {
    // A later week (audit P5) isn't asked for as the page starts: only the weeks it starts with are tried again.
    const due = new Set(OWN.filter((s, i) => !i || !api.weekOf || weekStart(api.weekOf(s.from)) - 6 * 3600 <= t0).map((s) => s.src));
    for (const f of FILES) {
      const got = t.asked.filter((x) => x.u === '/' + f), gaps = got.slice(1).map((x, i) => (x.at - got[i].at) / 1000);
      if (!due.has(f)) { if (got.length) problems.push(`${f}: a later week, asked for ${got.length} times as the page started`); continue; }
      if (got.length !== 3) problems.push(`${f}: asked for ${got.length} times; expected 3`);
      [2, 10].forEach((w, i) => { if (gaps[i] != null && gaps[i] < w * 0.8) problems.push(`${f}: try ${i + 2} came ${gaps[i].toFixed(1)} s after the last; it should wait ${w} s`); });
    }
    if (await waitLine(page)) problems.push('the waiting line still shows, with the schedule in');
    const log = await page.evaluate(() => window.SKY.log());
    if (!/the week of [\d-]+ didn't load: HTTP 503; trying again in 2 s/.test(log) || !/the week of [\d-]+ didn't load: HTTP 503; trying again in 10 s/.test(log)) problems.push("no lines in the log for the weeks not loading, and when they'd be asked for again");
    if (!/the week of [\d-]+: in on try 3/.test(log)) problems.push('no line in the log for the weeks coming in on the third try');
  }
  const log = await page.evaluate(() => (window.SKY ? window.SKY.log() : ''));
  for (const e of t.errors) problems.push('page error: ' + e);
  await t.ctx.close();
  return { name, ok: !problems.length, problems, log };
}

// The page's weeks aren't there at all, and a newer build is out: this is a browser's copy of the page from before
// a republish replaced its weeks, so the page loads the newer build, once. The copy that comes back is the same
// here, so it doesn't load again: it says it's waiting, and keeps asking for its weeks.
async function weeksStale(browser) {
  const name = "a page whose weeks are gone, with a newer build out: it loads that once, not over and over";
  if (!FILES.length) return { name: name + ' (this page has its weeks written in)', ok: true, problems: [], log: '' };
  const t = await weeksPage(browser, { fails: Infinity, status: 404 }), { page } = t, problems = [];
  // the page's loads, counted by the page asked for (a load event counts differently in Firefox)
  for (let i = 0; i < 50 && (t.docs || 0) < 2; i++) await sleep(100);
  if ((t.docs || 0) < 2) problems.push(t.versions ? 'its weeks gone and a newer build out, the page did not load it' : 'its weeks gone, the page did not ask for version.json');
  await sleep(3500); // past the reloaded copy's first and second tries
  if (t.docs > 2) problems.push(`the page loaded ${t.docs - 1} times: once, then it should wait`);
  if (t.versions > 2) problems.push(`it asked for version.json ${t.versions} times: once a page`);
  if (!/didn’t load/.test(await waitLine(page))) problems.push(`the line at the top says: ${JSON.stringify(await waitLine(page))}`);
  for (const e of t.errors) problems.push('page error: ' + e);
  await t.ctx.close();
  return { name, ok: !problems.length, problems, log: '' };
}

async function newBuild(browser) {
  const name = 'a newer build: loaded at once with the radio off, and on power-off while playing';
  const ctx = await browser.newContext(), problems = [], errors = [];
  let asked = 0, loads = 0;
  await ctx.route('http://nd.test/**', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: HTML }));
  await ctx.route('http://nd.test/jukebox/**', (r) => {
    const f = path.join(path.dirname(htmlPath), decodeURIComponent(new URL(r.request().url()).pathname));
    return fs.existsSync(f) ? r.fulfill({ status: 200, contentType: 'application/json', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: 'not found' });
  });
  await ctx.route('https://archive.org/**', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await ctx.route('http://nd.test/version.json*', (r) => { asked++; return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ build: 'newer than this page' }) }); });
  await serveWeeks(ctx);
  const page = await ctx.newPage();
  page.on('pageerror', pageError(errors));
  page.on('load', () => loads++);
  const back = () => page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  const reloads = async (from) => { for (let i = 0; i < 30 && loads === from; i++) await sleep(100); return loads > from; };
  await page.goto('http://nd.test/');
  await sleep(1000);
  let n = loads;
  await back();
  if (!(await reloads(n))) problems.push(asked ? 'with the radio off, the page did not load the newer build' : 'back in the foreground, the page did not ask for version.json');
  await sleep(1000);
  await page.click('#power');
  await sleep(1500);
  n = loads;
  await back();
  await sleep(1500);
  if (loads !== n) problems.push('while playing, the page reloaded instead of saying a newer build is out');
  else if (await page.evaluate(() => document.getElementById('upd').hidden)) problems.push('while playing, the update line did not show');
  n = loads;
  await page.click('#power');
  if (!(await reloads(n))) problems.push('turned off, the page did not load the newer build');
  for (const e of errors) problems.push('page error: ' + e);
  await ctx.close();
  return { name, ok: !problems.length, problems, log: '' };
}
// A page with its posters, its graphics chip under the name given, and a count of how often its poster is drawn and of
// the fades its root starts. HIDDEN is a browser with no chip that keeps that from the page, as Brave does: it gives WebGL
// under a name of its own, but none to a page that won't have a slow one. Any other gives it, whatever this machine has.
const HIDDEN = 'Brave';
async function withPosters(ctx, chip) {
  const file = (r) => { const f = path.join(path.dirname(htmlPath), decodeURIComponent(new URL(r.request().url()).pathname)); return fs.existsSync(f) ? r.fulfill({ path: f }) : r.fulfill({ status: 404, body: 'not found' }); };
  await ctx.route('http://nd.test/**', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: HTML }));
  for (const d of ['jukebox', 'posters']) await ctx.route(`http://nd.test/${d}/**`, file);
  await ctx.route('https://archive.org/**', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await serveWeeks(ctx);
  await ctx.addInitScript(([name, none]) => {
    window.__prints = window.__fades = 0; addEventListener('transitionrun', (e) => { if (e.target === document.documentElement) window.__fades++; });
    const G = window.WebGLRenderingContext && WebGLRenderingContext.prototype; if (!G) return; const { drawArrays, getParameter } = G;
    G.drawArrays = function (...a) { window.__prints++; return drawArrays.apply(this, a); };
    G.getParameter = function (k) { const v = getParameter.call(this, k); return k === 0x9246 || (k === this.RENDERER && v !== 'WebKit WebGL') ? name : v; }; // 0x9246: the chip's own name, from the extension Chrome gives it by
    const C = HTMLCanvasElement.prototype, { getContext } = C;
    C.getContext = function (type, how) { return type !== 'webgl' ? getContext.call(this, type, how) : none && how && how.failIfMajorPerformanceCaveat ? null : getContext.call(this, type, { ...how, failIfMajorPerformanceCaveat: false }); };
  }, [chip, chip === HIDDEN]);
}
// The poster is drawn live where a graphics chip does the drawing. Where there's none it's the one printed beforehand:
// drawn on the processor, the live one took the time the radio needs, and the sound came in late (GitHub's own machines,
// 27 Dec 2026). And the page's inks change at once: a fade of them restyles all of the page at every frame.
async function posterWays(browser) {
  let name = 'the poster: drawn live with a graphics chip, printed beforehand without one'; const problems = [], errors = [];
  for (const chip of ['A Graphics Chip', 'SwiftShader', HIDDEN]) {
    const ctx = await browser.newContext(), live = chip === 'A Graphics Chip'; await withPosters(ctx, chip);
    const page = await ctx.newPage(); page.on('pageerror', pageError(errors)); await page.goto('http://nd.test/');
    const now = () => page.evaluate(() => ({ prints: window.__prints, fades: window.__fades, flat: document.querySelector('#radio').classList.contains('nogl'), art: document.querySelector('#art').style.backgroundImage, call: document.querySelector('#room').style.maskImage }));
    await sleep(1500); const one = await now(); await page.keyboard.press('2'); await sleep(1500); const two = await now();
    if (live && !(await page.evaluate(() => !!document.createElement('canvas').getContext('webgl')))) name += ' (no WebGL here, so only the printed one)';
    else if (live && (one.flat || two.flat || !one.prints || two.prints <= one.prints)) problems.push(`with a chip, the poster isn't drawn live: ${JSON.stringify([one, two])}`);
    else if (!live && !(one.flat && two.flat && !two.prints && /posters\/\w+\.webp/.test(one.art) && /posters\/\w+-call\.svg/.test(one.call) && one.art !== two.art && one.call !== two.call)) problems.push(`with no chip${chip === HIDDEN ? ', and its name hidden' : ''}, the poster isn't the printed one: ${JSON.stringify([one, two])}`);
    if (two.fades) problems.push("the page's inks fade as the station changes: every frame of that restyles the whole page");
    await ctx.close();
  }
  for (const e of errors) problems.push('page error: ' + e);
  return { name, ok: !problems.length, problems, log: '' };
}
// With the radio off, the page should rest (audit P1, 2 Dec): nothing on it moves, so its style is worked out again only
// for its own clock, guide and Radio Log, a few times a second, where a glow on the Power key once made it 60; and its
// poster, once it's printed, isn't printed again.
async function idleRestyle(browser) {
  const name = 'an idle page restyles a few times a second, not every frame, and leaves its poster alone';
  const ctx = await browser.newContext(), problems = [], errors = []; await withPosters(ctx, 'A Graphics Chip');
  const page = await ctx.newPage();
  page.on('pageerror', pageError(errors));
  await page.goto('http://nd.test/');
  await sleep(2500);
  const moving = () => page.evaluate(() => ({ prints: window.__prints, names: document.getAnimations().filter((a) => a.playState === 'running').map((a) => a.animationName || a.transitionProperty || 'something') }));
  const first = await moving();
  // Chrome's own count of style recalculations: outside Chrome, the page standing still is all this checks.
  let n = 'not counted outside Chrome';
  if (CHROME) {
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Performance.enable');
    const restyles = async () => (await cdp.send('Performance.getMetrics')).metrics.find((m) => m.name === 'RecalcStyleCount').value;
    const before = await restyles();
    await sleep(10000);
    n = (await restyles()) - before;
    if (n > 200) problems.push(`${n} style recalculations in 10 s with the radio off: something animates on the main thread every frame`);
  } else await sleep(3000);
  const last = await moving();
  if (first.names.length || last.names.length) problems.push(`with the radio off, something moves: ${[...first.names, ...last.names].join(', ')}`);
  if (last.prints > first.prints + 1) problems.push(`with the radio off, the poster was printed ${last.prints - first.prints} times more after it settled`);
  for (const e of errors) problems.push('page error: ' + e);
  await ctx.close();
  return { name: name + (CHROME ? ` (${n} in 10 s)` : ` (${n})`), ok: !problems.length, problems, log: '' };
}

// iPhone pauses a station that is still loading when the screen locks (seen 25 and 26 Nov). With
// the keep-alive still playing, the page should start it again by itself, without an unlock.
const WHODUNIT = api.STATIONS.find((s) => s.key === 'whodunit');
// The iPhone from the 26 Nov tests: the page should pick direct audio and the keep-alive by itself.
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.2 Mobile/15E148 Safari/604.1';
async function lockWhileLoading(browser, ua) {
  const name = 'paused while loading at lock time, restarted' + (ua ? ' · iPhone' : '');
  // A moment when Whodunit plays from a file through the whole stretch this check can tune it in: in a station
  // break or a load gap it loads nothing, and the check failed when CI's moment fell in one (2 Dec). And from one
  // file: where one ends and the next begins, the page played on into the next while the check waited for the first
  // (the nightly sweep, at 9:49 PM Eastern on Saturday 19 Dec: "Ride of the Valkyries" at 262 of 262 s; audit T12).
  const w = find(from, (c) => {
    if (!(media(c) && c.seg.d > 60)) return false;
    const span = Array.from({ length: 51 }, (_, i) => SCH.at(WHODUNIT, end(c) - 45 + i));
    return span.every((x) => media(x) && x.start === span[0].start);
  });
  const sc = { at: end(w.c), first: w.c, lead: 40, len: {} };
  for (let t = sc.at - 45; t < sc.at + 5; t++) { const c = SCH.at(WHODUNIT, t); if (media(c)) sc.len[url(c.seg)] = c.seg.nd || c.seg.d; }
  sc.slow = new Set(Object.keys(sc.len)); // whatever Whodunit is playing then, program or filler, loads slowly
  const t = await open(browser, sc, { strict: true, timers: 'slow', ua });
  const { page } = t, problems = [];
  await page.evaluate(() => window.SKY.sweepTo('AM', 640, 1)); // tune to Whodunit with the screen on
  let u = '';
  for (let i = 0; i < 30 && !u; i++) { await sleep(100); u = await page.evaluate((c) => (window.SKY.A.kind === 'media' && window.SKY.TUNED && window.SKY.TUNED.call === c ? window.SKY.A.src : ''), WHODUNIT.call); }
  if (!u) { problems.push(WHODUNIT.call + ' never started loading'); return finish(t, name, problems); }
  await sleep(800);
  // lock, and pause the station the way iOS does when the file hasn't started playing yet
  const loading = await page.evaluate(() => { const el = window.SKY.A.el, r = el.readyState; window.__lock(); el.pause(); return r < 3; });
  if (!loading) problems.push('the file had already loaded, so this checked nothing');
  let ok = false;
  for (let i = 0; i < 60 && !ok; i++) { await sleep(200); ok = await page.evaluate((u) => { const A = window.SKY.A; return A.src === u && A.shown === u && !A.el.paused && A.el.readyState >= 3; }, u); }
  const s = await page.evaluate(() => ({ held: window.SKY.A.held, log: window.SKY.log() }));
  if (!ok) problems.push(WHODUNIT.call + ' did not start playing again with the screen locked');
  if (s.held) problems.push('the page gave up and held the station');
  if (!/paused as the screen locked while loading; restarting/.test(s.log)) problems.push('no restart in the log');
  if (ua && !/audio direct, with keep-alive/.test(s.log)) problems.push('expected direct audio with the keep-alive on iPhone');
  // On iPhone the volume dial stays, fixed at its default: turning it changes nothing, and a tap says why.
  const knob = await page.evaluate(() => { const k = document.querySelector('#volKnob'), before = window.SKY.R.vol; k.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true })); k.scrollIntoView({ block: 'start', behavior: 'instant' }); return { fixed: k.classList.contains('fixed') && k.getAttribute('aria-disabled') === 'true', before, after: window.SKY.R.vol }; });
  await page.click('#volKnob', { timeout: 5000, force: true }); // a real tap, above the debug panel (force: Playwright won't tap what's marked disabled)
  knob.label = await page.evaluate(() => document.querySelector('#volKnob').nextElementSibling.textContent);
  if (ua && !(knob.fixed && knob.before === 0.75 && knob.after === 0.75 && /Phone buttons/.test(knob.label))) problems.push('on iPhone the volume dial should stay at its default and point to the phone’s buttons: ' + JSON.stringify(knob));
  if (!ua && (knob.fixed || knob.after === knob.before)) problems.push('the volume dial should turn: ' + JSON.stringify(knob));
  return finish(t, name, problems);
}

// Tuning in seeks into the middle of a file, and the player starts as far behind the schedule as the
// seek took to load. Once one tune-in has been timed, the next should start within a second of the
// schedule. Both stations' files load slowly here (the first request for each waits 2.5 s).
const MIDNIGHT = api.STATIONS.find((s) => s.key === 'midnight');
async function tuneInLead(browser) {
  // The page opens when both are well into a recording and stay in it: one that has just begun plays from its start point, with
  // nothing to aim at.
  const amid = (S2, t) => { const c = SCH.at(S2, t); return media(c) && t - c.start > 10 && SCH.at(S2, t + 12).start === c.start; };
  const lead = [60, 52, 44, 36, 28, 20].find((s) => amid(WHODUNIT, end(a.c) - s) && amid(MIDNIGHT, end(a.c) - s)) || 60;
  const sc = { at: end(a.c), first: a.c, lead, len: {} };
  for (const S2 of [WHODUNIT, MIDNIGHT]) for (let t = sc.at - 65; t < sc.at + 5; t++) { const c = SCH.at(S2, t); if (media(c)) sc.len[url(c.seg)] = c.seg.nd || c.seg.d; }
  sc.slow = new Set(Object.keys(sc.len));
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], lags = [];
  for (const [f, call] of [[640, WHODUNIT.call], [760, MIDNIGHT.call]]) {
    await page.evaluate((f) => window.SKY.sweepTo('AM', f, 1), f);
    let r = null;
    for (let i = 0; i < 80 && !r; i++) {
      await sleep(100);
      r = await page.evaluate((call) => { const A = window.SKY.A, T = window.SKY.TUNED; return T && T.call === call && A.kind === 'media' && A.shown === A.src && !A.el.paused ? Date.now() / 1000 - A.t0 - A.el.currentTime : null; }, call);
    }
    if (r === null) { problems.push(call + ' never started playing'); break; }
    lags.push(r);
  }
  const log = await page.evaluate(() => window.SKY.log());
  if (lags.length === 2) {
    if (Math.abs(lags[1]) > 1.5) problems.push(`second tune-in started ${Math.abs(lags[1]).toFixed(1)} s ${lags[1] > 0 ? 'behind' : 'ahead of'} the schedule (first: ${lags[0].toFixed(1)} s behind)`);
    if (!new RegExp(MIDNIGHT.call + ' \\w+ .*aiming \\d+\\.\\d s ahead').test(log)) problems.push('no aimed seek in the log');
  }
  return finish(t, 'tuning in starts in step with the schedule', problems);
}

// A server that answers a range request with the whole file (audit A14, 14 Dec 2026): tuned in well into a record, the
// page's seeks to its spot don't take. It used to seek again five times a second for the rest of the slot, 300 lines a
// minute in its log; now, after three seeks that leave the position where it was, it plays on from there and says so
// once. A browser that buffers the whole file and can seek in it after all needs no more than the three.
async function seekIgnored(browser) {
  const name = 'a server that ignores ranges: three seeks, then on from where it is';
  let c = SCH.at(S, tnow() + 120);
  for (let k = 0; k < 400 && !(media(c) && c.seg.d >= 150); k++) c = SCH.at(S, end(c) + 0.01);
  const into = Math.min(90, c.seg.d - 40), sc = { at: c.start + into + 14, first: c, len: { [url(c.seg)]: (c.seg.skip || 0) + c.seg.d + 5 }, noRanges: new Set([url(c.seg)]) };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await until(page, sc.at + 12);
  const log = await page.evaluate(() => window.SKY.log()), lines = log.split('\n');
  const from = lines.findIndex((l) => l.includes('“' + c.seg.t + '”') || l.includes(c.seg.f)), mine = from < 0 ? lines : lines.slice(from);
  const resyncs = mine.filter((l) => / resync \d/.test(l)).length, said = mine.filter((l) => /seeking doesn't take in this file/.test(l)).length;
  if (resyncs > 3) problems.push(`${resyncs} resyncs in 26 s; expected no more than three`);
  if (said > 1) problems.push(`said ${said} times that seeking doesn't take`);
  if (resyncs === 3 && said !== 1) problems.push("three seeks that didn't take, and no line saying it plays on from there");
  if (mine.length > 60) problems.push(`${mine.length} log lines in 26 s`);
  const p = await page.evaluate(() => { const el = window.SKY.A.el; return { paused: el.paused, t: el.currentTime, src: el.currentSrc }; });
  if (p.paused || p.src !== url(c.seg)) problems.push('not playing the record: ' + JSON.stringify(p));
  return finish(t, name, problems);
}

// A false end: Safari once fired 'ended' the moment a file began playing after a seek into its middle.
// The page should load the file again, once, at the right spot; a second end in the same slot stands.
async function falseEnd(browser) {
  const name = 'a file reported ended early is loaded again, once';
  const sc = { at: end(a.c), first: a.c, lead: 40, len: { [url(a.c.seg)]: a.c.seg.d } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], u = url(a.c.seg);
  const playing = () => page.evaluate((u) => { const A = window.SKY.A; return A.src === u && A.shown === u && !A.el.paused && A.el.readyState >= 3; }, u);
  let ok = false;
  for (let i = 0; i < 60 && !ok; i++) { await sleep(150); ok = await playing(); }
  if (!ok) { problems.push('the record never started'); return finish(t, name, problems); }
  await sleep(1000);
  await page.evaluate(() => window.SKY.A.el.dispatchEvent(new Event('ended')));
  await sleep(300);
  ok = false;
  for (let i = 0; i < 60 && !ok; i++) { await sleep(150); ok = await playing(); }
  const s = await page.evaluate(() => { const A = window.SKY.A; return { kind: A.kind, t: A.el.currentTime, now: Date.now() / 1000, log: window.SKY.log() }; });
  if (!/file reported ended at \d+\.\d of \d+ s; loading it again/.test(s.log)) problems.push('no reload in the log');
  if (/file ended before its slot/.test(s.log)) problems.push('the slot was filled on the first false end');
  if (!ok) problems.push(`the record did not play again (playing ${s.kind})`);
  else { const want = (a.c.seg.skip || 0) + Math.max(0, s.now - a.c.start - (a.c.seg.lead || 0)); if (!(s.t - want > -1.5 && s.t - want < 4.5)) problems.push(`played again at ${s.t.toFixed(1)} s, the schedule is at ${want.toFixed(1)} s`); }
  await page.evaluate(() => window.SKY.A.el.dispatchEvent(new Event('ended')));
  await sleep(500);
  const s2 = await page.evaluate(() => ({ kind: window.SKY.A.kind, log: window.SKY.log() }));
  if (!/file ended before its slot/.test(s2.log)) problems.push('a second end in the slot was retried again');
  if (s2.kind === 'media') problems.push('still playing the record after a second end');
  return finish(t, name, problems);
}

// The Report link: it should write an email to reports@ (7 Dec 2026) with what's playing when it's pressed (not when
// the card was drawn), below a line asking what's wrong, and be gone between stations.
const BUILD = (/const BUILD = '([^']*)'/.exec(HTML) || [])[1];
const secs = (m) => m.split(':').reduce((s, x) => s * 60 + +x, 0);
function lastRec(St, t) { for (let k = 0; k < 8; k++) { const p = SCH.at(St, t - 0.5); if (media(p)) return p; t = p.start; } return null; }
function checkReport(St, href, now, problems) {
  const who = St.call + ': ', m = /^mailto:([^?]+)\?subject=([^&]*)&body=(.*)$/.exec(href || '');
  if (!m || m[1] !== 'reports@needleanddial.com') { problems.push(who + 'not an email to reports@: ' + String(href).slice(0, 90)); return NaN; }
  const title = decodeURIComponent(m[2]), body = decodeURIComponent(m[3]).split('\r\n'), lines = {};
  for (const l of body) { const x = /^([A-Z][\w ]+): (.*)$/.exec(l); if (x) lines[x[1]] = x[2]; }
  const q = { station: lines.Station, build: lines['Site version'], aired: lines.Aired, recording: lines.Recording, position: lines['Time in the recording'], before: lines['Just before'] };
  if (!body[0].startsWith('What’s wrong?') || body.indexOf('— Filled in by the radio —') < 1) problems.push(who + 'the email does not ask what is wrong above what the radio filled in');
  if (!title.startsWith('Report: ' + St.call + ' · ')) problems.push(who + 'subject is ' + title);
  if (q.station !== `${St.call} ${St.fLabel} · ${St.name}`) problems.push(who + 'station is ' + q.station);
  if (q.build !== BUILD) problems.push(`${who}build is ${q.build}, page is ${BUILD}`);
  const c = SCH.at(St, now), aired = Date.parse((/(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)$/.exec(q.aired || '') || [])[1]) / 1000;
  if (!(Math.abs(aired - now) <= 1.5)) problems.push(`${who}aired "${q.aired}", ${(aired - now).toFixed(1)} s from the page's time`);
  if (q.recording !== (media(c) ? url(c.seg) : 'None: a station sound the page makes itself')) problems.push(`${who}recording ${q.recording}, playing ${media(c) ? url(c.seg) : c.seg.k}`);
  const pos = /^(\d+(?::\d\d)+) of (\d+(?::\d\d)+)$/.exec(q.position || ''), sk = c.seg.skip || 0;
  const ld = c.seg.lead || 0, inF = sk + Math.max(0, now - c.start - ld), ofF = sk + c.seg.d - ld; // in weeks with a load gap, past the lead
  if (!pos || Math.abs(secs(pos[1]) - inF) > 1.5 || Math.abs(secs(pos[2]) - ofF) > 1) problems.push(`${who}position "${q.position}", expected ${inF.toFixed(0)} s of ${ofF.toFixed(0)}`);
  const p = lastRec(St, c.start), recent = p && now - (p.start + p.seg.d) < 600;
  if (recent ? !(q.before || '').endsWith(' · ' + url(p.seg)) : q.before) problems.push(`${who}before is "${(q.before || '').slice(0, 80)}"`);
  return pos ? secs(pos[1]) : NaN;
}
async function reportLink(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40, len: {} };
  for (let t = sc.at - 45; t < sc.at + 5; t++) { const c = SCH.at(WHODUNIT, t); if (media(c)) sc.len[url(c.seg)] = c.seg.nd || c.seg.d; }
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], name = 'report link: what is playing when pressed';
  const press = () => page.evaluate(() => { const l = document.querySelector('#card a.report'); if (!l) return null; l.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); return { href: l.href, now: Date.now() / 1000 }; });
  // the Gramophone, a record (the card shows "Warming up" for a moment after power on)
  for (let i = 0; i < 20 && !(await page.evaluate(() => !!document.querySelector('#card a.report'))); i++) await sleep(150);
  const r1 = await press();
  if (!r1) { problems.push('no Report link on the card'); return finish(t, name, problems); }
  const p1 = checkReport(S, r1.href, r1.now, problems);
  await sleep(3000);
  const r2 = await press(), p2 = checkReport(S, r2.href, r2.now, problems);
  if (!(p2 - p1 >= 2 && p2 - p1 <= 4.5)) problems.push(`pressed 3 s later, the time into the record went from ${p1} to ${p2} s`);
  // a real click writes the email with what's playing at the click (the test keeps the mail app from opening: its
  // listener runs after the page's, which fills the link in as the click comes)
  await page.evaluate(() => document.addEventListener('click', (e) => { const a = e.target.closest && e.target.closest('a.report'); if (a) { window.__mailto = a.href; e.preventDefault(); } }));
  await page.click('#card a.report');
  const at = await pageNow(page);
  checkReport(S, await page.evaluate(() => window.__mailto), at, problems);
  // Whodunit, a program station
  await page.evaluate(() => window.SKY.sweepTo('AM', 640, 1));
  let r3 = null;
  for (let i = 0; i < 40 && !r3; i++) { await sleep(150); r3 = await page.evaluate((c) => (window.SKY.TUNED && window.SKY.TUNED.call === c && document.querySelector('#card .call').textContent.includes(c) ? true : null), WHODUNIT.call); }
  if (!r3) problems.push('never tuned ' + WHODUNIT.call);
  else { const r = await press(); checkReport(WHODUNIT, r.href, r.now, problems); }
  // between stations, nothing to report
  await page.evaluate(() => window.SKY.sweepTo('AM', 700, 1));
  await sleep(2200);
  if (await page.evaluate(() => !!document.querySelector('#card a.report'))) problems.push('a Report link between stations');
  return finish(t, name, problems);
}

// The sleep timer (the owner's calls of 9 Dec 2026): at night, an hour after the last touch (counted from 10 PM at the
// earliest), the sound fades and the radio turns off, and the card says so; a touch while it fades keeps it playing;
// in the day only Always turns it off, and Off never does; the setting is kept, and a bad stored one is Night only.
// The page's clock is set with &at= (a local time) and the hour and the fade are shortened through window.SKY.
async function sleepTimer(browser) {
  const name = 'sleep timer: at night it fades and turns the radio off; a touch keeps it on; Always, Off, the setting kept';
  const problems = [], logs = [];
  const day = new Date(), ymd = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
  const pageAt = async (hm) => { const t = await weeksPage(browser, {}, '&at=' + ymd + 'T' + hm); if (!(await started(t.page, 15000))) problems.push(`at ${hm}: the radio never started`); return t; };
  const state = (page) => page.evaluate(() => ({ on: window.SKY.R.on, from: window.SKY.SLEEP.from, card: document.querySelector('#card').textContent.replace(/\s+/g, ' '),
    level: window.SKY.sleepGain(), gain: window.SKY.A.master ? window.SKY.A.master.gain.value : null, full: window.SKY.R.vol * window.SKY.R.vol }));
  // The fade's level, and in Chromium the master gain it sets: Firefox reads an AudioParam as the last value set, not
  // where its automation has got to (fadeNow in the page), so there only the level is read.
  const untouched = (page, s, fade) => page.evaluate(([s, fade]) => { const S = window.SKY.SLEEP; S.fade = fade; S.touched = (Date.now() + window.SKY.clock.off + window.SKY.clock.shift) / 1000 - s; }, [s, fade]);
  const close = async (t) => { logs.push(await t.page.evaluate(() => window.SKY.log())); for (const e of t.errors) problems.push('page error: ' + e); await t.ctx.close(); };

  // 11:30 PM: an hour without a touch, then a fade of 3 s and the power off
  let t = await pageAt('23:30'), { page } = t;
  await page.click('#power'); await sleep(1500);
  await untouched(page, 3599, 3); await sleep(2000);
  let st = await state(page);
  if (!st.on || !st.from) problems.push(`at 11:30 PM, an hour after the last touch: ${st.on ? 'not fading' : 'already off'}`);
  else if (!(st.level < 0.85) || (CHROME && !(st.gain < 0.85 * st.full))) problems.push(`at 11:30 PM, fading: the level is ${st.level.toFixed(2)}, the volume ${st.gain === null ? 'not in Web Audio' : st.gain.toFixed(3)} of ${st.full.toFixed(3)}`);
  await sleep(2500); st = await state(page);
  if (st.on) problems.push('at 11:30 PM: the radio is still on after the fade');
  if (!/The sleep timer turned the radio off at /.test(st.card)) problems.push(`the card, off by the timer: “${st.card.slice(0, 160)}”`);
  await page.click('#power'); await sleep(1500); st = await state(page);
  if (!st.on || /sleep timer/.test(st.card)) problems.push(`power pressed after the timer: ${st.on ? 'the card still names the timer' : 'the radio is off'}`);
  // a touch (a key) while it fades: it plays on, at its volume
  await untouched(page, 3599, 4); await sleep(2000);
  if (!(await state(page)).from) problems.push('at 11:30 PM, an hour after the last touch (again): not fading');
  await page.keyboard.press('Shift'); await sleep(3500); st = await state(page);
  if (!st.on || st.from) problems.push(`a touch while fading: ${st.on ? 'still fading' : 'the radio went off'}`);
  else if (st.level !== 1 || (CHROME && (st.gain === null || Math.abs(st.gain - st.full) > 0.02))) problems.push(`a touch while fading: the level is ${st.level}, the volume ${st.gain === null ? 'not in Web Audio' : st.gain.toFixed(3)}, not back to ${st.full.toFixed(3)}`);
  // the rule's hours: from 10 PM at the earliest; none in the day; Always counts from the touch; Off never
  const rule = await page.evaluate(() => {
    const K = window.SKY, at = (h, m = 0, dd = 0) => { const d = new Date((Date.now() + K.clock.off + K.clock.shift)); d.setDate(d.getDate() + dd); d.setHours(h, m, 0, 0); return d.getTime() / 1000; };
    const keep = [K.R.sleep, K.SLEEP.touched], out = [];
    const want = (mode, touched, when, expect, what) => { K.R.sleep = mode; K.SLEEP.touched = touched; const got = K.sleepAt(when); if (got !== expect) out.push(`${what}: ${got ? new Date(got * 1000).toString().slice(0, 24) : 'never'}`); };
    want('night', at(21, 30), at(22, 30), at(23), 'touched at 9:30 PM, at 10:30 PM it should be due at 11 PM');
    want('night', at(23, 10), at(23, 30), at(0, 10, 1), 'touched at 11:10 PM, due at 12:10 AM');
    want('night', at(5), at(5, 30, 1), at(23), 'touched at 5 AM, untouched through the day: that night it counts from 10 PM, due at 11 PM');
    want('night', at(5, 0, 1), at(5, 30, 1), at(6, 0, 1), 'touched at 5 AM, due at 6 AM');
    want('night', at(5, 0, 1), at(6, 0, 1), 0, 'at 6 AM, in the day, not due');
    want('night', at(12), at(14), 0, 'in the afternoon, not due');
    want('always', at(12), at(14), at(13), 'Always: an hour after noon');
    want('off', at(21), at(23, 30), 0, 'Off');
    K.R.sleep = keep[0]; K.SLEEP.touched = keep[1];
    return out;
  });
  for (const x of rule) problems.push('the timer’s hours: ' + x);
  await close(t);

  // 2 PM: Night only doesn't, Always does, Off doesn't
  t = await pageAt('14:00'); page = t.page;
  await page.click('#power'); await sleep(1500);
  await untouched(page, 7200, 2); await sleep(2500);
  st = await state(page);
  if (!st.on || st.from) problems.push(`at 2 PM, Night only, two hours untouched: ${st.on ? 'fading' : 'turned off'}`);
  await page.click('#sleepSet button[data-sleep="always"]'); await untouched(page, 3600, 2); await sleep(3500);
  if ((await state(page)).on) problems.push('at 2 PM, Always, an hour untouched: still on');
  await page.click('#power'); await sleep(1200);
  await page.click('#sleepSet button[data-sleep="off"]'); await untouched(page, 99999, 2); await sleep(2500);
  st = await state(page);
  if (!st.on || st.from) problems.push(`Off: ${st.on ? 'fading' : 'turned off'}`);
  // the setting is kept, its button pressed; a bad stored one is Night only
  const kept = async () => page.evaluate(() => ({ mode: window.SKY.R.sleep, pressed: [...document.querySelectorAll('#sleepSet button[aria-pressed="true"]')].map((b) => b.dataset.sleep).join(','), stored: JSON.parse(localStorage.getItem('needle-dial.v1') || '{}').sleep }));
  let k = await kept();
  if (k.stored !== 'off') problems.push(`stored after choosing Off: ${k.stored}`);
  await page.reload(); await started(page, 15000); k = await kept();
  if (k.mode !== 'off' || k.pressed !== 'off') problems.push(`after a reload: ${k.mode}, pressed ${k.pressed || 'none'}`);
  await page.evaluate(() => { const s = JSON.parse(localStorage.getItem('needle-dial.v1')); s.sleep = 'sometimes'; localStorage.setItem('needle-dial.v1', JSON.stringify(s)); });
  await page.reload(); await started(page, 15000); k = await kept();
  if (k.mode !== 'night' || k.pressed !== 'night') problems.push(`a stored setting of “sometimes”: ${k.mode}, pressed ${k.pressed || 'none'}`);
  await close(t);
  return { name, ok: !problems.length, problems, log: logs.join('\n') };
}

// Levels: the same page with a levels table for every 78 (start 3 s in, -6 dB), as a snapshot would carry
// it. A tune-in lands at the skip point plus the time into the slot, the next record starts at its skip
// point, the gain reaches the carrier, and the page schedules the trimmed lengths the engine says.
const SKIP = 3, GAIN = -6;
const INLINE_LV = snapshotted ? thisWeek({ gap: 0 }) : null;
if (snapshotted) {
  const g78 = api.parseCatalog(INLINE_LV[0].catalog).g78, LV = {};
  for (const x of g78) (LV[x.id] = LV[x.id] || {})[x.f] = [GAIN, SKIP, SKIP + x.d - 4];
  INLINE_LV[0].levels = LV;
}
const HTML_LV = snapshotted ? inlined(INLINE_LV) : HTML;
const SCH_LV = snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_LV)) : null;
// The load gap (weeks from 30 Nov): this week with a 2 s gap and every 78 cut to 20 s of sound from 3 s
// in (GAP_SOUND), so each record's slot is 22 s. A record that follows on loads in its lead and starts from its skip
// point, ahead of the schedule; one whose file ends in the gap waits in silence, not the interval signal;
// one that loads slower than the gap starts late from its skip point without jumping into it, finishes
// past its slot, and the next one, loading quickly, is on time again.
// In WebKit on GitHub's Mac runner a recording plays 5 to 8% slower than the page's clock, so over 20 s of sound it
// falls a second or more behind, and the file that should end in the 2 s gap sometimes ran past it (4 Dec 2026). There
// each 78 is cut to 10 s, which keeps that drift well inside the gap (to about 12% slow); the check is the same.
const GAP_SOUND = ENGINE === 'webkit' ? 10 : 20;
const GAP_LEAD = ENGINE === 'webkit' ? GAP_SOUND - 1 : GAP_SOUND / 2 + 2; // how long before its end a page opens in one: early in WebKit's short ones, so it has time to start (audit T18)
const INLINE_GAP = snapshotted ? thisWeek({ gap: 2 }) : null;
if (snapshotted) {
  const g78 = api.parseCatalog(INLINE_GAP[0].catalog).g78, LV = {};
  for (const x of g78) (LV[x.id] = LV[x.id] || {})[x.f] = [0, SKIP, SKIP + GAP_SOUND];
  INLINE_GAP[0].levels = LV;
}
const HTML_GAP = snapshotted ? inlined(INLINE_GAP) : HTML;
const SCH_GAP = snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_GAP)) : null;
// A promo with an opener or a name (src/engine.js promoTake) is two recordings the page joins into one break (annJoin):
// each voice where promoTake placed it, quiet between them, the chime after (two of Whodunit's sweepers stand in).
async function promoJoin(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40, len: {} };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], name = 'promo: an opener and its line, joined into one break';
  const w = await page.evaluate(async () => {
    const K = window.SKY, S = K.STATIONS.find((s) => s.key === 'whodunit'), sw = (K.ANN.whodunit || {}).sweeper || [];
    if (sw.length < 2) return { err: 'Whodunit has fewer than two sweepers' };
    const at2 = sw[0].end + 0.35, pick = { id: 'test-joined', parts: [Object.assign({}, sw[0], { at: 0 }), Object.assign({}, sw[1], { at: at2 })], end: at2 + sw[1].end };
    const e = K.annPrep(S, pick, 20);
    for (let i = 0; i < 150 && !e.ready && !e.failed; i++) await new Promise((r) => setTimeout(r, 100));
    if (!e.ready) return { err: 'the joined break was never ready' };
    const b = new DataView(await window.__T.bytes(e.url)), sr = b.getUint32(24, true), n = (b.byteLength - 44) / 2;
    const peak = (t0, t1) => { let m = 0; for (let i = Math.max(0, Math.round(t0 * sr)); i < Math.min(n, Math.round(t1 * sr)); i++) m = Math.max(m, Math.abs(b.getInt16(44 + 2 * i, true)) / 32768); return m; };
    return { len: n / sr, one: peak(0.4, sw[0].end - 0.3), gap: peak(sw[0].end + 0.05, at2 + 0.2), two: peak(at2 + 0.6, pick.end - 0.3), used: e.used, end: pick.end, chime: e.chime };
  }).catch((e) => ({ err: String(e) }));
  if (w.err) problems.push(w.err);
  else {
    if (Math.abs(w.len - 22) > 0.01) problems.push(`the break's recording runs ${w.len.toFixed(2)} s; expected 22`);
    if (!(w.one > 0.1) || !(w.two > 0.1)) problems.push(`a voice missing: peaks ${w.one.toFixed(3)} and ${w.two.toFixed(3)}`);
    if (!(w.gap < 0.01)) problems.push(`no quiet between the two: peak ${w.gap.toFixed(3)}`);
    if (!w.chime || Math.abs(w.used - (w.end + 0.35 + 2.25)) > 0.3) problems.push(`the chime after the second voice: used ${w.used.toFixed(2)} s for a pick ending at ${w.end.toFixed(2)}`);
  }
  return finish(t, name, problems);
}
// The news (src/engine/06-talk.js newsBlock, src/page/06-sounds.js newsPick): WEMP News' newscast is the day's file
// with the takes that give the time around it, joined into one recording as a promo's parts are: the open for :02,
// the stories, the close for :04, quiet after it (no chime after the news); the weather between its open and its close
// for :34 at the half hour; the network's between its own open and close; one whose takes aren't all there, the day's
// file alone. Whodunit's sweepers stand in for the takes, and a tone for the day's file. The card marks each as written
// for the site (audit C9).
// A tone in stereo for a news recording of so many seconds, as the anchors' recordings are read at 24000.
function newsTone(secs) {
  const sr = 24000, n = Math.round(secs * sr), body = Buffer.alloc(44 + 2 * n);
  body.write('RIFF', 0); body.writeUInt32LE(36 + 2 * n, 4); body.write('WAVEfmt ', 8); body.writeUInt32LE(16, 16); body.writeUInt16LE(1, 20); body.writeUInt16LE(1, 22);
  body.writeUInt32LE(sr, 24); body.writeUInt32LE(2 * sr, 28); body.writeUInt16LE(2, 32); body.writeUInt16LE(16, 34); body.write('data', 36); body.writeUInt32LE(2 * n, 40);
  for (let i = 0; i < n; i++) body.writeInt16LE(Math.round(9000 * Math.sin(2 * Math.PI * 330 * i / sr)), 44 + 2 * i);
  return body;
}
async function newsJoin(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40, len: {} };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], name = 'news: each newscast between its open and close, WEMP News’ timed for the half hour';
  const BODY = 20, body = newsTone(BODY);
  await t.ctx.route('http://nd.test/audio/news/**', (r) => r.fulfill({ status: 200, contentType: 'audio/wav', body }));
  const w = await page.evaluate(async (BODY) => {
    const K = window.SKY, S = K.STATIONS_ALL.find((s) => s.key === 'wemp'), sw = (K.ANN.whodunit || {}).sweeper || [];
    if (!S || !S.news) return { err: 'WEMP has no newscast of its own in the station table (news)' };
    if (sw.length < 3) return { err: 'Whodunit has fewer than three sweepers' };
    const take = (id, x) => ({ id, file: x.file, end: x.end, v0: 0 });
    K.ANN[S.news] = { news: [take('wxopen', sw[0]), take('open-702', sw[0]), take('close-704', sw[1]), take('wxclose-706', sw[2]), take('open-731', sw[0]), take('close-732', sw[1]), take('wxclose-734', sw[2]), take('open-802', sw[0])] };
    K.ANN.nnd = { news: [take('open', sw[1]), take('close', sw[2])] };
    const seg = (nw, h, hr) => ({ k: 'news', nw, nf: 'test-day.wav', ne: BODY, h, hr, d: 120, dy: '2027-01-11', ns: '1999-01-11' });
    const ids = (p) => (p.parts ? p.parts.map((x) => x.id) : [p.id]).join(' + ');
    const top = K.newsPick(S, seg(S.news + '-top', 'top', 7));
    const picks = { top: ids(top), wx: ids(K.newsPick(S, seg(S.news + '-wx', 'bottom', 7))), net: ids(K.newsPick(S, seg('nnd-top', 'top', 7))), none: ids(K.newsPick(S, seg(S.news + '-top', 'top', 8))) };
    const e = K.annPrep(S, top, 120);
    for (let i = 0; i < 200 && !e.ready && !e.failed; i++) await new Promise((r) => setTimeout(r, 100));
    if (!e.ready) return { err: 'the joined newscast was never ready', picks };
    const b = new DataView(await window.__T.bytes(e.url)), rate = b.getUint32(24, true), len = (b.byteLength - 44) / 2;
    const peak = (t0, t1) => { let m = 0; for (let i = Math.max(0, Math.round(t0 * rate)); i < Math.min(len, Math.round(t1 * rate)); i++) m = Math.max(m, Math.abs(b.getInt16(44 + 2 * i, true)) / 32768); return m; };
    const [o, d, c] = top.parts;
    K.newsStart(S, seg(S.news + '-top', 'top', 7), { start: Date.now() / 1000 }, 'WEMP news at 0 of 120 s');
    const marks = ['nnd-top', S.news + '-bottom', S.news + '-wx'].map((nw) => (K.describe(S, seg(nw, 'top', 7)).lic || {}).name);
    return { marks, picks, len: len / rate, rate, at: top.parts.map((x) => x.at), end: top.end, open: peak(0.4, o.end - 0.3), gap: peak(o.end + 0.05, d.at - 0.05), day: peak(d.at + 0.5, d.at + BODY - 0.5),
      gap2: peak(d.at + BODY + 0.05, c.at - 0.05), close: peak(c.at + 0.4, c.at + c.end - 0.3), after: peak(top.end + 0.35, len / rate), chime: e.chime, playing: K.A.src === e.url, log: K.log() };
  }, BODY).catch((e) => ({ err: String(e) }));
  if (w.err) problems.push(w.err + (w.picks ? ' ' + JSON.stringify(w.picks) : ''));
  else {
    const want = { top: 'open-702 + news/test-day.wav + close-704', wx: 'wxopen + news/test-day.wav + wxclose-734', net: 'open + news/test-day.wav + close', none: 'news/test-day.wav' };
    for (const [k, v] of Object.entries(want)) if (w.picks[k] !== v) problems.push(`${k}: ${w.picks[k]}, not ${v}`);
    if (Math.abs(w.len - 122) > 0.01 || w.rate !== 24000) problems.push(`the newscast's recording runs ${w.len.toFixed(2)} s at ${w.rate} Hz; expected 122 s, its slot and 2 s, at 24000`);
    if (!(w.open > 0.1) || !(w.day > 0.1) || !(w.close > 0.1)) problems.push(`a part missing: open ${w.open.toFixed(3)}, the day's news ${w.day.toFixed(3)}, close ${w.close.toFixed(3)}`);
    if (!(w.gap < 0.01) || !(w.gap2 < 0.01)) problems.push(`no quiet between the parts: ${w.gap.toFixed(3)}, ${w.gap2.toFixed(3)}`);
    if (w.chime || !(w.after < 0.002)) problems.push(`sound after the close (a chime?): peak ${w.after.toFixed(4)}`);
    if (w.marks.some((x) => x !== 'Written for Needle & Dial')) problems.push('a newscast the card doesn’t mark as written for the site: ' + JSON.stringify(w.marks));
    if (!w.playing || !/→ WEMP news at 0 of 120 s: open-702\+news\/test-day\.wav\+close-704/.test(w.log)) problems.push('the readied newscast should play, and the log say so: ' + (w.log.split('\n').filter((l) => /WEMP news/.test(l)).join(' | ') || 'no line for it'));
  }
  return finish(t, name, problems);
}
// The stations' period weather (src/engine/05-weather.js): this week with a report for each day, and the next, which a
// check run just before the week's turn reaches into; a tone stands in for the voice, 1.2 s short of its slot. With the
// screen locked, a show on Whodunit, then its station's report as one readied clip, then what's next; the card gives the
// station, and the date the forecast is as of. Mission Control's report sits between the Quindar tones. And on the
// Gramophone, a record that loads late and runs over into the report: the report starts then, from its first word, and
// plays to its last, past its own slot, before the sweeper. So does the show's on a machine that plays slower than real
// time, as WebKit on the Mac runner does, where the show runs over too, and the page may stop the report 4 s past its slot.
const WX_BODY = 16.3, WX_KEYS = ['whodunit', 'gramophone', 'mission'];
const withWeather = (snaps) => {
  const c = snaps[0].catalog, d = {};
  for (let i = -1; i < 14; i++) { const day = new Date(Date.parse(snaps[0].from) + i * 86400000).toISOString().slice(0, 10); d[day] = Object.fromEntries(WX_KEYS.map((k) => [k, `test-${k}.wav|${WX_BODY}|1954${day.slice(4)}`])); }
  c.weather = { d };
  return snaps;
};
const INLINE_WX = snapshotted ? withWeather(thisWeek({ gap: 2, brk: 12 })) : null;
if (snapshotted) INLINE_WX[0].levels = INLINE_GAP[0].levels; // the Gramophone's 78s cut to GAP_SOUND, as the load gap's check has them
const HTML_WX = snapshotted ? inlined(INLINE_WX) : HTML;
const SCH_WX = snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_WX)) : null;
async function weatherPlay(browser, late) {
  const name = late ? "the weather: a record that ran over, then the station's report from its first word to its last" : "the weather: a station's report after a show, with the screen locked, and Mission Control's between its tones";
  const K = late ? S : api.STATIONS.find((x) => x.key === 'whodunit'), nx = (c) => SCH_WX.at(K, c.start + c.seg.d + 0.01);
  let c = SCH_WX.at(K, tnow() + 90), n1 = nx(c), n2 = nx(n1);
  const rec = (x) => x.seg.k === 'music' && x.seg.lead === 2 && Math.abs(x.seg.d - (GAP_SOUND + 2)) < 0.05;
  let before = null; // late: the record before the slow one, which the page opens in
  for (let k = 0; k < 9000 && !(n1.seg.k === 'news' && media(c) && (late ? before && rec(before) && rec(c) && n2.seg.k === 'imaging' : c.seg.d > 60)); k++) { before = c; c = n1; n1 = n2; n2 = nx(n2); }
  if (n1.seg.k !== 'news') return { name, ok: false, problems: [`no report on ${K.call} within reach`], log: '' };
  const first = late ? before : c, sound = (x) => (x.seg.skip || 0) + x.seg.d - (x.seg.lead || 0);
  const sc = { at: end(first), first, lead: late ? GAP_LEAD : 30, html: HTML_WX, tune: late ? null : ['AM', K.f], news: newsTone(WX_BODY), len: { [url(first.seg)]: sound(first) + 3, [url(c.seg)]: sound(c) + 3 } };
  if (late) { sc.slow = new Set([url(c.seg)]); sc.slowFor = 3600; }
  const t = await open(browser, sc, { strict: true, timers: 'slow' });
  const { page } = t, problems = [];
  if (!late) await page.evaluate(() => window.__lock());
  // The report as it plays: when it was first seen, how far into it that was, and the furthest it got.
  await until(page, n1.start - 0.5);
  let from = null, far = 0, when = 0;
  for (const stop = end(n1) + 5; (await pageNow(page)) < stop; await sleep(150)) {
    const x = await page.evaluate(() => { const A = window.SKY.A; return { kind: A.kind, at: A.el ? A.el.currentTime : 0, on: !!A.el && !A.el.paused, blob: A.src.startsWith('blob:'), now: Date.now() / 1000 }; });
    if (x.kind !== 'news') { if (from) break; continue; }
    if (!x.blob) { problems.push('the report should play as readied, not straight from its file'); break; }
    if (x.on && x.at > 0) { from = from || x; far = Math.max(far, x.at); when = x.now; }
  }
  if (!from) problems.push('the report never played');
  else {
    const lag = from.now - from.at - n1.start, over = late || /letting it finish/.test((await page.evaluate(() => window.SKY.log())).split(`→ ${K.call} news at `)[0]);
    if (over ? !(lag > (late ? 0.5 : -1) && lag < 4.5) : !(Math.abs(lag) < 1)) problems.push(`the report started ${lag.toFixed(1)} s after its slot opened${over ? '; the recording before it ran over by 4 s at most' : ''}`);
    if (!(far > WX_BODY - 0.35 || when > end(n1) + 3.5)) problems.push(`the report was cut ${far.toFixed(1)} s in, its voice ${WX_BODY} s`);
    if (late && lag > n1.seg.d - WX_BODY && !(when > end(n1))) problems.push('a report that starts that late should run past its slot');
  }
  await until(page, n2.start + (late ? 6 : 4));
  const log = await page.evaluate(() => window.SKY.log()), after = log.slice(log.search(new RegExp(`→ ${K.call} news at `)));
  if (!new RegExp(`→ ${K.call} news at \\d+ of ${n1.seg.d} s: news/test-${K.key}\\.wav\\n`).test(log)) problems.push(`no line for ${K.call}'s report of ${n1.seg.d} s: ${(/.* news at .*/.exec(log) || ['none for any'])[0]}`);
  if (!new RegExp(`→ ${K.call} ${n2.seg.k === 'id' || n2.seg.k === 'imaging' ? n2.seg.k : n2.seg.k === 'interval' ? '.*interval' : '\\S+'}`).test(after.slice(after.indexOf('\n')))) problems.push('nothing after the report: ' + after.split('\n').slice(0, 4).join(' | '));
  // Where it opens, on the Gramophone, a slow machine is for a moment before it's tuned here, and if a report is on there it's
  // tuned in to partway: that one plays straight from its file, and should.
  const odd = new RegExp(`.*(?:couldn't ready|→ ${K.call} news at .*, straight from its file).*`).exec(log);
  if (odd) problems.push('unexpected: ' + odd[0]);
  if (!late) {
    const w = await page.evaluate(async ([seg, BODY]) => {
      const K = window.SKY, W = K.STATIONS_ALL.find((s) => s.key === 'whodunit'), M = K.STATIONS_ALL.find((s) => s.key === 'mission'), d = K.describe(W, seg);
      const g = Object.assign({}, seg, { nw: 'mission-wx', nf: 'test-mission.wav', d: 19 }), pick = K.newsPick(M, g), e = K.annPrep(M, pick, g.d);
      for (let i = 0; i < 100 && !e.ready && !e.failed; i++) await new Promise((r) => setTimeout(r, 100));
      if (!e.ready) return { err: "Mission Control's report was never ready" };
      const b = new DataView(await window.__T.bytes(e.url)), sr = b.getUint32(24, true), n = (b.byteLength - 44) / 2;
      const peak = (t0, t1) => { let m = 0; for (let i = Math.max(0, Math.round(t0 * sr)); i < Math.min(n, Math.round(t1 * sr)); i++) m = Math.max(m, Math.abs(b.getInt16(44 + 2 * i, true)) / 32768); return m; };
      return { card: [d.kick, d.title, d.line, d.lic && d.lic.name].join(' / '), q: pick.q, down: peak(0.02, 0.23), hush: peak(0.27, 0.48), voice: peak(0.6, BODY), open: peak(BODY + 0.55, BODY + 0.78), up: peak(BODY + 0.82, BODY + 1.03), after: peak(BODY + 1.12, n / sr) };
    }, [n1.seg, WX_BODY]).catch((e) => ({ err: String(e) }));
    if (w.err) problems.push(w.err);
    else {
      const asOf = new Date(n1.seg.ns + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric' });
      if (w.card !== `Weather / ${K.call} weather / The forecast as of ${asOf} / Written for Needle & Dial`) problems.push('the card: ' + w.card);
      if (!w.q || !(w.down > 0.02) || !(w.hush < 0.01) || !(w.voice > 0.1) || !(w.open < 0.01) || !(w.up > 0.02) || !(w.after < 0.002)) problems.push("Mission Control's report should sit between the Quindar tones: " + JSON.stringify(w));
    }
  }
  return finish(t, name, problems);
}
// A promo whose take doesn't fit what's left of its break, a record having run into it (a friend's iPhone, 9 Dec 2026:
// KRCT's serials promo gave way at 10:30 PM, its voice 9.2 s of the 10 s break): the page says so in its log, which
// tools/check_log.js reads, and a sweeper takes the break.
async function promoGiveWay(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40, len: {} };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], name = 'promo: one that doesn’t fit what’s left of a late break gives way, and says so';
  const r = await page.evaluate(() => {
    const K = window.SKY, S = K.STATIONS.find((s) => s.key === 'rocket'), takes = ((K.ANN.rocket || {}).promo || []).filter((c) => c.p === 'serials');
    if (!S || !takes.length) return { err: 'KRCT has no serials promo on this page' };
    // The break that much late: too little left for the shortest of its takes (each zone has its own), the voice and
    // the 0.3 s after it (src/engine.js ANN_TAIL); a sweeper still fits.
    const off = Math.ceil(10 - Math.min(...takes.map((c) => c.end)) - 0.3 + 0.05), seg = { k: 'imaging', d: 10, n: 0, pr: ['serials', '', 0] };
    K.annStart(S, seg, { start: Date.now() / 1000 - off, off }, true, `KRCT imaging at ${off} of 10 s`);
    return { log: K.log(), off };
  }).catch((e) => ({ err: String(e) }));
  if (r.err) problems.push(r.err);
  else {
    const said = new RegExp(`KRCT imaging at ${r.off} of 10 s: promo-serials-(et|ct|mt|pt) doesn't fit the ${(10 - r.off).toFixed(1)} s left\n.*→ KRCT imaging at ${r.off} of 10 s: sweeper-`);
    if (!said.test(r.log)) problems.push(`no line saying the promo doesn't fit, then a sweeper: ${r.log.split('\n').filter((l) => /KRCT imaging/.test(l)).join(' | ') || 'nothing for KRCT'}`);
  }
  return finish(t, name, problems);
}
// The break before another town's show plays its introduction (src/engine.js introTake): its town and its year, two
// recordings joined, the chime after them; not ready in time, the station's sweeper. KOTW, whose own takes may not be
// approved yet, with Whodunit's sweepers standing in for them.
async function introPlay(browser) {
  const sc = { at: end(a.c), first: a.c, lead: 40, len: {} };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], name = 'introduction: a show from another town, by its town and year; a sweeper when it isn’t ready';
  const sw = await page.evaluate(() => (window.SKY.ANN.whodunit || {}).sweeper || []);
  const ann = { sweeper: sw.slice(0, 1), from: [Object.assign({}, sw[1], { id: 'from-wkac', nm: 'wkac' })], aired: [Object.assign({}, sw[2], { id: 'aired-2011', nm: '2011' })] };
  const seg = { k: 'imaging', d: 30, n: 0, fr: ['wkac', '2011', ''] }, pick = sw.length > 2 && api.introTake(ann, seg);
  const r = !pick ? { err: 'no introduction from Whodunit’s sweepers' } : await page.evaluate(async ([ann, seg, pick]) => {
    const K = window.SKY, S = K.STATIONS_ALL.find((s) => s.key === 'kotw');
    if (!S) return { err: 'KOTW isn’t in the station table' };
    K.ANN.kotw = ann;
    const start = () => K.annStart(S, seg, { start: Date.now() / 1000 }, false, 'KOTW imaging at 0 of 30 s');
    start();
    const e = K.annPrep(S, pick, seg.d);
    for (let i = 0; i < 150 && !e.ready && !e.failed; i++) await new Promise((r) => setTimeout(r, 100));
    if (!e.ready) return { err: 'the introduction was never ready' };
    start();
    return { playing: K.A.src === e.url, log: K.log(), sweeper: ann.sweeper[0].id };
  }, [ann, seg, pick]).catch((e) => ({ err: String(e) }));
  if (r.err) problems.push(r.err);
  else {
    const said = r.log.split('\n').filter((l) => /KOTW imaging/.test(l)), at = (re) => said.findIndex((l) => re.test(l));
    const late = at(/from-wkac\+aired-2011 wasn't ready, a sweeper instead/), instead = at(new RegExp(`→ KOTW imaging at 0 of 30 s: ${r.sweeper}`)), ready = at(/→ KOTW imaging at 0 of 30 s: from-wkac\+aired-2011 and the chime/);
    if (late < 0 || instead < late) problems.push('not ready yet, a sweeper should take the break, and the log say so: ' + (said.join(' | ') || 'nothing for KOTW'));
    if (ready < instead || ready < 0 || !r.playing) problems.push('once ready, the introduction should play, and the log say so: ' + (said.join(' | ') || 'nothing for KOTW'));
  }
  return finish(t, name, problems);
}
async function gapPlay(browser) {
  const name = 'load gap: start points, late loads, the gap';
  if (!SCH_GAP) return { name, ok: true, problems: [], log: '' };
  // Four of the week's 78s, each cut to GAP_SOUND: a Christmas record isn't (it isn't among them), and its file, served
  // at a cut one's length, ran out before its slot, so the page played the interval signal (24 and 25 Dec; audit T12).
  const nx = (c) => SCH_GAP.at(S, c.start + c.seg.d + 0.01), rec = (c) => c.seg.k === 'music' && c.seg.lead === 2 && Math.abs(c.seg.d - (GAP_SOUND + 2)) < 0.05;
  let c = SCH_GAP.at(S, tnow() + 90), n1 = nx(c), n2 = nx(n1), n3 = nx(n2);
  for (let k = 0; k < 2000 && !(rec(c) && rec(n1) && rec(n2) && rec(n3)); k++) { c = n1; n1 = n2; n2 = n3; n3 = nx(n3); }
  const sc = { at: n1.start, first: c, lead: GAP_LEAD, html: HTML_GAP, slow: new Set([url(n2.seg)]), // the page opens mid-record
    len: { [url(c.seg)]: SKIP + GAP_SOUND + 3, [url(n1.seg)]: SKIP + GAP_SOUND + 0.5, [url(n2.seg)]: SKIP + GAP_SOUND + 3, [url(n3.seg)]: SKIP + GAP_SOUND + 3 } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  // the fade before the high-pass: up once the first record plays, down by the end of its sound
  await until(page, n1.start + 1);
  const up = await page.evaluate((params) => { const K = window.SKY, A = K.A; return !A.pre ? 1 : params ? A.pre.gain.value : K.fadeNow(A.ctx.currentTime); }, PARAMS);
  if (!(up > 0.9)) problems.push(`the fade-in had reached ${up.toFixed(2)} a second into the record`);
  // and down where its sound ends, before the file runs out (where the page last faded out, read after the fact)
  await until(page, n2.start + 1);
  const lf = await page.evaluate(() => window.SKY.A.lastFade || null), out = SKIP + GAP_SOUND;
  if (!lf || lf.src !== url(n1.seg)) problems.push('the first record never faded out: ' + JSON.stringify(lf));
  else if (!(lf.at > out - 0.25 && lf.at < out + 0.1)) problems.push(`the first record faded out at ${lf.at.toFixed(2)} s, its sound ends at ${out} s`);
  await until(page, n3.start + 5);
  const log = await page.evaluate(() => window.SKY.log());
  const starts = [...log.matchAll(/playing media from ([\d.]+) s \(start point ([\d.]+) s\), ([\d.]+) s (behind|ahead of) the schedule/g)].map((m) => ({ from: +m[1], sp: +m[2], lag: (m[4] === 'behind' ? 1 : -1) * +m[3] }));
  if (starts.length !== 3) problems.push(`${starts.length} records started at their slots, expected 3`);
  else {
    if (starts.some((x) => x.sp !== SKIP || Math.abs(x.from - SKIP) > 0.2)) problems.push('a record did not start from its skip point: ' + JSON.stringify(starts));
    if (!(starts[0].lag < -1 && starts[0].lag > -2.1)) problems.push(`the first record, loading quickly, started ${starts[0].lag.toFixed(1)} s from the schedule; expected 1–2 s ahead`);
    if (!(starts[1].lag > 0.1 && starts[1].lag < 1.5)) problems.push(`the slow record started ${starts[1].lag.toFixed(1)} s from the schedule; expected a little behind`);
    // WebKit on the Mac runner plays audio 5 to 16% slow, so the slow record finishes up to a second later than
    // elsewhere (its allowance below), and the one after it starts that much behind: 0.6 s in the nightly run of 15 Dec.
    if (!(starts[2].lag < (ENGINE === 'webkit' ? 1.0 : 0.5))) problems.push(`the record after it started ${starts[2].lag.toFixed(1)} s behind the schedule`);
  }
  if (!new RegExp('file ended in the gap before the next item\\n[^\\n]*→ silence').test(log)) problems.push('a file ending in the gap should wait in silence');
  const fin = /letting it finish: ([\d.]+) s to go/.exec(log);
  if (!fin || !(+fin[1] > 0.1 && +fin[1] < (ENGINE === 'webkit' ? 2.5 : 1.5))) problems.push('the slow record should finish past its slot: ' + (fin ? fin[0] : 'no line')); // WebKit starts a slow file about half a second later
  if (/^.* cut .* unplayed/m.test(log)) problems.push('a record was cut: ' + /^.* cut .* unplayed/m.exec(log)[0]);
  if (/resync|interval signal/.test(log)) problems.push('unexpected: ' + /.*(resync|interval signal).*/.exec(log)[0]);
  if (!new RegExp('→ ' + S.call + ' music .* at 0 of ' + GAP_SOUND + ' s, from ' + SKIP.toFixed(1) + ' s').test(log)) problems.push('the record lines should give the time in the recording, without the lead');
  if (!/schedule: this week has a 2 s load gap/.test(log)) problems.push('no load gap line in the log');
  return finish(t, name, problems);
}
// A record in parts (the owner's call, 3 Dec: the two parts of Midsummer Night's Dream always back to back): when its first
// part won't load, the second doesn't play on its own, and its slot gets the station's filler too. This week with
// the Gramophone's latest catalog (it has a record in parts), every 78 cut to 30 s of sound from 3 s in, and the
// parts to 80 s each, so the second part's slot has room for filler.
// Every file is served at the length it plays (3 s more), not the 240 s a file of unknown length gets: the filler
// that check plays is several files, and long ones crowd the other checks running beside it.
const INLINE_PT = snapshotted ? thisWeek({ gap: 0 }) : null, LEN_PT = {};
if (snapshotted) {
  const latest = INLINE.slice().reverse().find((s) => s.catalog && s.catalog.gramophone);
  if (latest) INLINE_PT[0].catalog.gramophone = JSON.parse(JSON.stringify(latest.catalog.gramophone));
  const g78 = api.parseCatalog(INLINE_PT[0].catalog).g78, LV = {};
  for (const x of g78) { const sec = x.part ? 80 : 30; (LV[x.id] = LV[x.id] || {})[x.f] = [0, SKIP, SKIP + sec]; LEN_PT[url(x)] = SKIP + sec + 3; }
  INLINE_PT[0].levels = LV;
}
const HTML_PT = snapshotted ? inlined(INLINE_PT) : HTML;
const SCH_PT = snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_PT)) : null;
async function partsPlay(browser) {
  const name = 'a record in parts: no second part when the first won’t load';
  if (!SCH_PT) return { name, ok: true, problems: [], log: '' };
  const nx = (c) => SCH_PT.at(S, c.start + c.seg.d + 0.01);
  let c = SCH_PT.at(S, tnow() + 90), n1 = nx(c), n2 = nx(n1);
  for (let k = 0; k < 8000 && !(c.seg.f && n1.seg.part && n1.seg.part[0] === 1); k++) { c = n1; n1 = n2; n2 = nx(n2); }
  if (!(c.seg.f && n1.seg.part && n2.seg.part && n2.seg.part[0] === 2 && n2.seg.id === n1.seg.id)) return { name, ok: false, problems: ["no record in parts in the Gramophone's schedule"], log: '' };
  const sc = { at: end(c), first: c, lead: 12, html: HTML_PT, failAlways: [url(n1.seg)], len: LEN_PT };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  for (const at of [n2.start + 8, n2.start + 40]) { await until(page, at); const r = playingFiller(url(n2.seg))(await players(page)); if (r !== true) problems.push(`${Math.round(at - n2.start)} s into the second part's slot: ${r}`); }
  const log = await page.evaluate(() => window.SKY.log());
  // The second part's slot starts at the line that says it follows a part that wouldn't load; what plays from there on
  // is the second part's, by its title. Before it, the first part's own try is logged, and a record whose parts share a
  // title (The "Daily Dozen", the Gramophone's from 8 Dec) would read as its second part played.
  const slot = log.indexOf('follows a part that wouldn’t load');
  if (slot < 0) problems.push('no line for the second part following a part that wouldn’t load');
  else if (log.slice(slot).includes(`music “${n2.seg.t}” at`)) problems.push('the second part played');
  return finish(t, name, problems);
}
// Station breaks in the station's voice, with the longer break that weeks from 7 Dec have (and with it a
// sweeper about every quarter hour on the music stations): this week with a 12 s break. A record, then the
// sweeper next in turn, readied while the record played and played as one clip, with the chime after the
// voice when there's room for it, then the next record. And a recording that won't load: the chime instead.
// A break the week gave a promo (from the week of 14 Dec, the season's lines) is the promo checks' to look at, so
// these take the first break after it that has none: on one, they looked for a sweeper and found the promo.
const INLINE_BRK = snapshotted ? thisWeek({ gap: 2, brk: 12 }) : null;
const HTML_BRK = snapshotted ? inlined(INLINE_BRK) : HTML;
const SCH_BRK = snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_BRK)) : null;
// kind 'id': the legal ID at the top of the hour instead, which on a station with jingles is a jingle: the
// voice over music to its last chord, and no chime after it.
async function annPlay(browser, fail, qs, kind = 'imaging', attempt = 1) {
  const name = (kind === 'id' ? 'legal ID at the top of the hour' : 'station break in the station’s voice') + (fail ? ': a recording that won’t load' : '') + (qs ? ' · ' + qs : '');
  if (!SCH_BRK || !ANN || !api.annPick || (kind === 'id' && !api.annChoose)) return { name, ok: !snapshotted, problems: snapshotted ? ['the page carries no announcements'] : [], log: '' };
  const nx = (c) => SCH_BRK.at(S, c.start + c.seg.d + 0.01);
  let c = SCH_BRK.at(S, tnow() + 120), n1 = nx(c), n2 = nx(n1);
  for (let k = 0; k < 5000 && !(media(c) && c.seg.d > 60 && n1.seg.k === kind && !n1.seg.pr && media(n2)); k++) { c = n1; n1 = n2; n2 = nx(n2); }
  if (n1.seg.k !== kind) return { name, ok: false, problems: [`no ${kind} on ${S.call} within reach`], log: '' };
  const pick = kind === 'id' ? api.annChoose(ANN[S.key], n1.seg, n1.seg.d) : api.annPick(ANN[S.key].sweeper, n1.seg, n1.seg.d), chime = api.annChime(pick, n1.seg.d), sound = (x) => x.seg.d - (x.seg.lead || 0);
  const sc = { at: end(c), first: c, lead: 30, html: HTML_BRK, qs, annFail: !!fail, unmute: qs === 'audio=direct', len: { [url(c.seg)]: sound(c), [url(n2.seg)]: sound(n2) } };
  const t = await open(browser, sc, { strict: true, timers: 'slow' });
  const { page } = t, problems = [];
  await until(page, n1.start + 2);
  const ps = await players(page);
  // A crowded machine can get round to looking only once the break is over: that look shows nothing about it, so the
  // check runs again, once.
  if ((await pageNow(page)) > n1.start + n1.seg.d - 0.5 && attempt < 2) { await t.ctx.close(); return annPlay(browser, fail, qs, kind, attempt + 1); }
  if (!ps.some((p) => p.carrier && isClip(p) && !p.loop)) problems.push('expected one clip on the carrier for the break: ' + JSON.stringify(ps.map((p) => p.src.slice(-40))));
  if (!fail && pick.jingle) {
    // the clip: the jingle, its music still sounding into its last second, then quiet to past the break's end
    const w = await page.evaluate(async (e) => {
      const b = new DataView(await window.__T.bytes(window.SKY.A.src)), sr = b.getUint32(24, true), n = (b.byteLength - 44) / 2;
      const peak = (t0, t1) => { let m = 0; for (let i = Math.max(0, Math.round(t0 * sr)); i < Math.min(n, Math.round(t1 * sr)); i++) m = Math.max(m, Math.abs(b.getInt16(44 + 2 * i, true)) / 32768); return m; };
      return { sr, len: n / sr, voice: peak(0.5, e - 2.5), last: peak(e - 1.5, e - 0.2), after: peak(e + 0.1, n / sr) };
    }, pick.end).catch((e) => ({ err: String(e) }));
    if (w.err) problems.push('could not read the clip: ' + w.err);
    else {
      if (Math.abs(w.len - (n1.seg.d + 2)) > 0.01 || w.sr !== 24000) problems.push(`the clip runs ${w.len.toFixed(2)} s at ${w.sr} Hz; expected ${n1.seg.d + 2} s at 24000`);
      if (!(w.voice > 0.1)) problems.push('no voice in the jingle: peak ' + w.voice.toFixed(3));
      if (!(w.last > 0.02)) problems.push(`no music in the jingle's last second and a half: peak ${w.last.toFixed(3)}`);
      if (!(w.after < 0.002)) problems.push(`sound after the jingle (a chime?): peak ${w.after.toFixed(4)}`);
    }
  } else if (!fail) {
    // the clip: the voice, a moment's quiet, the chime (when there's room), then quiet to past the break's end
    const w = await page.evaluate(async ([e, ch]) => {
      const b = new DataView(await window.__T.bytes(window.SKY.A.src)), sr = b.getUint32(24, true), n = (b.byteLength - 44) / 2;
      const peak = (t0, t1) => { let m = 0; for (let i = Math.max(0, Math.round(t0 * sr)); i < Math.min(n, Math.round(t1 * sr)); i++) m = Math.max(m, Math.abs(b.getInt16(44 + 2 * i, true)) / 32768); return m; };
      return { sr, len: n / sr, voice: peak(0, e), gap: peak(e + 0.05, e + 0.34), chime: peak(e + 0.36, e + 1.2), after: peak(e + (ch ? 2.75 : 0.35), n / sr) };
    }, [pick.end, chime]).catch((e) => ({ err: String(e) }));
    if (w.err) problems.push('could not read the clip: ' + w.err);
    else {
      if (Math.abs(w.len - (n1.seg.d + 2)) > 0.01 || w.sr !== 24000) problems.push(`the clip runs ${w.len.toFixed(2)} s at ${w.sr} Hz; expected ${n1.seg.d + 2} s at 24000`);
      if (!(w.voice > 0.1)) problems.push('no voice in the clip: peak ' + w.voice.toFixed(3));
      if (!(w.gap < 0.01)) problems.push(`no quiet after the voice: peak ${w.gap.toFixed(3)}`);
      if (chime ? !(w.chime > 0.1) : !(w.chime < 0.01)) problems.push(`${chime ? 'no' : 'a'} chime after the voice: peak ${w.chime.toFixed(3)}`);
      if (!(w.after < 0.002)) problems.push(`sound after the ${chime ? 'chime' : 'voice'}: peak ${w.after.toFixed(4)}`);
    }
  }
  await until(page, n2.start + 4);
  const r = playingUrl(url(n2.seg))(await players(page));
  const log = await page.evaluate(() => window.SKY.log());
  // The check's stand-in for archive.org can itself stall under load (CI, 3 Dec: the record after the break asked
  // for, then "network stalled" for 3 s): that shows nothing about the page, so the check runs again, once.
  if (r !== true && attempt < 2 && new RegExp(`→ ${S.call} music “${n2.seg.t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}”[^\\n]*\\n[^\\n]*buffering\\n[^\\n]*network stalled`).test(log)) { await t.ctx.close(); return annPlay(browser, fail, qs, kind, attempt + 1); }
  if (r !== true) problems.push('after the break: ' + r);
  const line = new RegExp(`→ ${S.call} ${kind} at 0 of ${n1.seg.d} s: (.*)`).exec(log);
  if (!fail && (!line || line[1] !== pick.id + (chime ? ' and the chime' : ''))) problems.push(`the break should be ${pick.id}${chime ? ' and the chime' : ''}: ${line ? line[0] : 'no line for it'}`);
  if (fail && !(new RegExp(`couldn't ready ${S.call} ${pick.id} for its break: HTTP 404`).test(log) && new RegExp(`→ ${S.call} ${kind}: the chime instead`).test(log))) problems.push("a recording that won't load should leave the chime: " + (line ? line[0] : 'no line for the break'));
  if (!fail && /couldn't ready|straight from its file|interval signal/.test(log)) problems.push('unexpected: ' + /.*(couldn't ready|straight from its file|interval signal).*/.exec(log)[0]);
  return finish(t, name, problems);
}
async function levelsPlay(browser, qs) {
  const name = 'levels: skip point and gain' + (qs ? ' · direct audio' : NOPARAMS);
  if (!SCH_LV) return { name, ok: true, problems: [], log: '' };
  const nx = (c) => SCH_LV.at(S, c.start + c.seg.d + 0.01);
  let c = SCH_LV.at(S, tnow() + 300), n1 = nx(c);
  for (let k = 0; k < 5000 && !(media(c) && media(n1) && c.seg.d > 60 && n1.seg.d > 60 && c.seg.skip === SKIP && n1.seg.skip === SKIP); k++) { c = n1; n1 = nx(c); }
  const sc = { at: c.start + c.seg.d, first: c, lead: 40, html: HTML_LV, qs, unmute: !!qs, len: { [url(c.seg)]: SKIP + c.seg.d + 3, [url(n1.seg)]: SKIP + n1.seg.d + 3 } }; // direct audio's volume is the thing to read
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  const st = () => page.evaluate(() => { const A = window.SKY.A; return { src: A.src, t: A.el.currentTime, now: Date.now() / 1000, gain: A.g ? A.g.gain.value : null, vol: A.el.volume, rvol: window.SKY.R.vol, lvl: A.lvl, skip: A.skip }; });
  await sleep(1500);
  const s1 = await st(), want1 = SKIP + s1.now - c.start;
  if (s1.skip !== SKIP) problems.push(`tuned in with skip ${s1.skip}, expected ${SKIP}`);
  if (!(s1.t - want1 > -1.5 && s1.t - want1 < 4.5)) problems.push(`tuned in at ${s1.t.toFixed(1)} s into the file, expected about ${want1.toFixed(1)} (${SKIP} s skip + ${(s1.now - c.start).toFixed(1)} s into the slot)`);
  const g = Math.pow(10, GAIN / 20);
  if (qs) { if (!(Math.abs(s1.vol / (s1.rvol * s1.rvol) - g) < 0.06)) problems.push(`direct audio volume ${s1.vol.toFixed(3)}, expected about ${(g * s1.rvol * s1.rvol).toFixed(3)}`); }
  else if (PARAMS && !(Math.abs(s1.gain - g) < 0.05)) problems.push(`carrier gain ${s1.gain && s1.gain.toFixed(3)}, expected ${g.toFixed(3)} (${GAIN} dB)`);
  const sched = await page.evaluate((at) => { const x = window.SKY.SCH.at(window.SKY.STATIONS.find((y) => y.key === 'gramophone'), at).seg; return { d: x.d, skip: x.skip, gain: x.gain }; }, n1.start + 1);
  if (sched.d !== n1.seg.d || sched.skip !== SKIP || sched.gain !== GAIN) problems.push(`the page schedules ${JSON.stringify(sched)}, the engine ${JSON.stringify({ d: n1.seg.d, skip: SKIP, gain: GAIN })}`);
  await until(page, n1.start + 3);
  const s2 = await st(), into = s2.now - n1.start;
  if (s2.src !== url(n1.seg)) problems.push('the next record did not start');
  else if (!(s2.t - into > SKIP - 1.5 && s2.t - into < SKIP + 0.5)) problems.push(`the next record is at ${s2.t.toFixed(1)} s, ${into.toFixed(1)} s into its slot: expected about ${(SKIP + into).toFixed(1)}`);
  await page.evaluate(() => window.SKY.beat());
  const log = await page.evaluate(() => window.SKY.log());
  if (!new RegExp('→ ' + S.call + ' music .*, from ' + SKIP.toFixed(1) + ' s, ' + GAIN + ' dB').test(log)) problems.push('no skip point and gain in the log');
  // the record that started at its slot says where it started, against its start point (tools/check_log.js)
  const sp = [...log.matchAll(/playing media from ([\d.]+) s \(start point ([\d.]+) s\), ([\d.]+) s (behind|ahead of) the schedule/g)].pop();
  if (!sp) problems.push('no start position for the record that started at its slot');
  else if (+sp[2] !== SKIP || !(+sp[1] >= SKIP - 0.2 && +sp[1] <= SKIP + 1.5) || +sp[3] > 1.5) problems.push('start position: ' + sp[0]);
  const hb = /still here: media at [\d.]+ s, ([\d.]+) s (behind|ahead of) the schedule, playing, ready [34]/.exec(log.split('\n').pop());
  if (!hb || +hb[1] > 1) problems.push('heartbeat: ' + log.split('\n').pop());
  return finish(t, name, problems);
}

// The limiter: here every 78 leans on it, +4 dB with it and +1 dB without. The page should play the
// first gain through the limiter and the second around it when it is off, whether by ?limiter=0 or by
// switching it while playing; direct audio has no limiter, so it takes the second gain (as far as the
// element's volume, at most 1, allows).
const LIM_G = 4, LIM_G0 = 1;
const INLINE_LIM = snapshotted ? thisWeek({ gap: 0 }) : null;
if (snapshotted) {
  const g78 = api.parseCatalog(INLINE_LIM[0].catalog).g78, LV = {};
  for (const x of g78) (LV[x.id] = LV[x.id] || {})[x.f] = [LIM_G, SKIP, SKIP + x.d - 4, LIM_G0];
  INLINE_LIM[0].levels = LV;
}
const HTML_LIM = snapshotted ? inlined(INLINE_LIM) : HTML;
const SCH_LIM = snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_LIM)) : null;
async function limiterPlay(browser, qs) {
  const name = 'limiter: the gain with it and without' + (qs ? ' · ' + qs : '') + (qs === 'audio=direct' ? '' : NOPARAMS);
  if (!SCH_LIM) return { name, ok: true, problems: [], log: '' };
  const nx = (c) => SCH_LIM.at(S, c.start + c.seg.d + 0.01);
  let c = SCH_LIM.at(S, tnow() + 300);
  for (let k = 0; k < 5000 && !(media(c) && c.seg.d > 60 && c.seg.skip === SKIP); k++) c = nx(c);
  const direct = qs === 'audio=direct', sc = { at: c.start + c.seg.d, first: c, lead: 40, html: HTML_LIM, qs, unmute: direct, len: { [url(c.seg)]: SKIP + c.seg.d + 3 } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [], dB = (x) => Math.pow(10, x / 20), near = (a, b, tol = 0.02) => a != null && Math.abs(a - b) < tol;
  const st = () => page.evaluate(() => { const K = window.SKY, A = K.A; return { on: K.LIM.on, lim: !!A.lim, dcb: !!A.dcb, g: A.g ? A.g.gain.value : null, wet: A.wet ? A.wet.gain.value : null, dry: A.dry ? A.dry.gain.value : null, vol: A.el.volume, rvol: K.R.vol, back: dB(-K.makeupDb(K.LIMITER)) }; function dB(x) { return Math.pow(10, x / 20); } });
  const expect = (s, on, when) => {
    if (direct) { if (s.on || s.lim) problems.push(`${when}: direct audio has no limiter`); if (!near(s.vol, Math.min(1, dB(LIM_G0) * s.rvol * s.rvol))) problems.push(`${when}: direct audio volume ${s.vol.toFixed(3)}, expected the gain without the limiter: ${Math.min(1, dB(LIM_G0) * s.rvol * s.rvol).toFixed(3)}`); return; }
    if (s.on !== on) problems.push(`${when}: limiter ${s.on ? 'on' : 'off'}, expected ${on ? 'on' : 'off'}`);
    if (!s.dcb) problems.push(`${when}: no high-pass before the gain`);
    if (PARAMS && !near(s.g, dB(on ? LIM_G : LIM_G0))) problems.push(`${when}: recording gain ${s.g && s.g.toFixed(3)}, expected ${dB(on ? LIM_G : LIM_G0).toFixed(3)} (${on ? LIM_G : LIM_G0} dB)`);
    if (PARAMS && (!near(s.wet, on ? s.back : 0) || !near(s.dry, on ? 0 : 1))) problems.push(`${when}: through the limiter ${s.wet && s.wet.toFixed(3)}, around it ${s.dry && s.dry.toFixed(3)}; expected ${on ? s.back.toFixed(3) + ' and 0' : '0 and 1'}`);
  };
  await sleep(1500);
  expect(await st(), !qs, 'tuned in');
  if (!qs) {
    await page.evaluate(() => window.SKY.setLimiter(false)); await sleep(400); expect(await st(), false, 'switched off');
    await page.evaluate(() => window.SKY.setLimiter(true)); await sleep(400); expect(await st(), true, 'switched back on');
  }
  const log = await page.evaluate(() => window.SKY.log());
  const want = direct ? /audio direct/ : qs ? new RegExp('limiter off[\\s\\S]*→ ' + S.call + ' music .*, \\+' + LIM_G0 + ' dB$', 'm') : new RegExp('→ ' + S.call + ' music .*, \\+' + LIM_G + ' dB with the limiter[\\s\\S]*limiter off: \\+' + LIM_G0 + ' dB[\\s\\S]*limiter on: \\+' + LIM_G + ' dB');
  if (!want.test(log)) problems.push('the log does not show the gains: wanted ' + want);
  return finish(t, name, problems);
}
// The limiter's settings, in this browser's own limiter (offline): unity under the threshold; a tone 6 dB
// over it held near it; clicks 7 dB over it (as far over as the levels allow: 6 dB past -1 dBTP) held
// under full scale; and the music under them back to its level within 200 ms. And the high-pass before the
// gain: a tone riding a DC offset a third of full scale (as one LibriVox reading does), turned up 6 dB,
// comes through centred and untouched by the limiter, and 1 kHz passes at unity.
async function limiterSettings(browser) {
  const name = "limiter: its settings in this browser's limiter";
  const ctx = await browser.newContext();
  await ctx.route(/fonts\.(googleapis|gstatic)\.com|archive\.org/, (r) => r.abort());
  await ctx.route('http://nd.test/**', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: HTML }));
  await ctx.route('http://nd.test/audio/**', (r) => {
    const f = path.join(path.dirname(htmlPath), decodeURIComponent(new URL(r.request().url()).pathname));
    return fs.existsSync(f) ? r.fulfill({ status: 200, contentType: 'audio/mpeg', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: 'not found' });
  });
  await serveWeeks(ctx);
  const page = await ctx.newPage();
  await page.goto('http://nd.test/');
  await page.waitForFunction(() => window.SKY); // the radio starts once its weeks are in (audit A3)
  // The page's own self-test (?selftest=1 shows it): the limiter, the high-pass and the fade, rendered offline,
  // and station breaks readied from the stations' recordings by the browser's decoder.
  const r = await page.evaluate(() => window.SKY.selftest());
  await ctx.close();
  const problems = r.checks.filter((c) => !c.ok).map((c) => `${c.name}: ${c.value} (wanted ${c.want})`);
  if (r.checks.length < 7) problems.push(`only ${r.checks.length} measurements ran`);
  return { name, ok: !problems.length, problems, log: r.checks.map((c) => `${c.name}: ${c.value}`).join('; ') };
}

// The preview build (tools/build.py --preview, beside dist/index.html): its banner, its limiter switch,
// and the levels it applies, which are catalog/levels.json's for every week on the page.
const PV_PATH = path.join(path.dirname(htmlPath), 'preview.html');
const HTML_PV = fs.existsSync(PV_PATH) ? fs.readFileSync(PV_PATH, 'utf8') : null;
const INLINE_PV = HTML_PV && JSON.parse(HTML_PV.split('<script id="catalog" type="application/json">')[1].split('</script>')[0]);
const SCH_PV = INLINE_PV && snapshotted ? api.schedulerFor(api.loadSnapshots(INLINE_PV)) : null;
async function previewPlay(browser) {
  const name = 'preview: the banner and the limiter switch';
  if (!SCH_PV) return { name, ok: !snapshotted, problems: snapshotted ? ['no dist/preview.html: build with tools/build.py --preview'] : [], log: '' };
  const problems = [];
  if (!INLINE_PV[0].levels || !Object.keys(INLINE_PV[0].levels).length) problems.push("the preview's first week carries no levels");
  const nx = (c) => SCH_PV.at(S, c.start + c.seg.d + 0.01);
  let c = SCH_PV.at(S, tnow() + 300);
  for (let k = 0; k < 5000 && !(media(c) && c.seg.d > 60 && c.seg.gain0 != null && c.seg.gain0 !== c.seg.gain); k++) c = nx(c);
  if (!(c.seg.gain0 != null && c.seg.gain0 !== c.seg.gain)) return { name, ok: false, problems: [...problems, 'no ' + S.call + ' record leaning on the limiter within reach'], log: '' };
  const sc = { at: c.start + c.seg.d, first: c, lead: 40, html: HTML_PV, len: { [url(c.seg)]: (c.seg.skip || 0) + c.seg.d + 3 } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' }), { page } = t, f = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(1) + ' dB';
  const st = () => page.evaluate(() => ({ hidden: document.getElementById('pv').hidden, note: document.getElementById('pvNote').textContent, now: document.getElementById('pvNow').textContent, on: window.SKY.LIM.on, pressed: [...document.querySelectorAll('#pv [data-lim]')].map((b) => b.getAttribute('aria-pressed')), g: window.SKY.A.g.gain.value, title: document.title }));
  const want = (s, on, when) => {
    const g = on ? c.seg.gain : c.seg.gain0, other = on ? c.seg.gain0 : c.seg.gain;
    if (s.on !== on || s.pressed.join() !== (on ? 'true,false' : 'false,true')) problems.push(`${when}: limiter ${s.on ? 'on' : 'off'}, buttons pressed ${s.pressed.join('/')}`);
    if (PARAMS && Math.abs(s.g - Math.pow(10, g / 20)) > 0.02) problems.push(`${when}: recording gain ${s.g.toFixed(3)}, expected ${Math.pow(10, g / 20).toFixed(3)} (${g} dB)`);
    if (!s.now.includes(`plays at ${f(g)} (${f(other)} with the limiter ${on ? 'off' : 'on'})`)) problems.push(`${when}: the banner says “${s.now}”`);
  };
  await sleep(1500);
  const s0 = await st();
  if (s0.hidden || !/^The new levels/.test(s0.note) || !/^Preview · /.test(s0.title)) problems.push(`the banner: hidden ${s0.hidden}, note “${s0.note.slice(0, 60)}…”, title “${s0.title}”`);
  want(s0, true, 'tuned in');
  await page.click('#pv [data-lim="0"]'); await sleep(400); want(await st(), false, 'switched off');
  await page.click('#pv [data-lim="1"]'); await sleep(400); want(await st(), true, 'switched back on');
  return finish(t, name, problems);
}

// Clock sync: the page should adopt the server's time when the device is clearly off, and not otherwise.
// slowMs holds the page's time check that long before the server stamps its answer: a slow uplink, or a busy server.
// Mission Control (a 'feed': on a page whose snapshots carry it, as tools/build.py --next makes before its first
// week). Tuned in to a tape with the screen locked on a strict browser: at the hour the tape stops in its pause
// for the legal ID between the Quindar tones (CAPCOM's key-down tone, 2525 Hz, before the voice; the release
// tone, 2475 Hz, after it; nothing after that), then picks up where it stopped.
// The Jukebox: its week's records come in a file beside the page, fetched once the page is up; WJBX comes on the
// dial when they're in, and plays the record its schedule has, with its year on the card.
async function jukeboxPlay(browser) {
  const name = 'the Jukebox: its records arrive after the page, then WJBX plays from them';
  const J = api.STATIONS.find((x) => x.key === 'jukebox');
  const c0 = J && SCH.at(J, tnow() + 120);
  if (!c0 || !c0.segs.some((g) => g.k === 'music')) return { name: name + ' (not on this page)', ok: true, problems: [], log: '' };
  const nx = (c) => SCH.at(J, c.start + c.seg.d + 0.01);
  let c = c0;
  for (let k = 0; k < 500 && !(media(c) && c.seg.d > 90); k++) c = nx(c);
  const sc = { at: c.start + 40, first: c, lead: 30, tune: ['AM', J.f], len: { [url(c.seg)]: (c.seg.skip || 0) + c.seg.d + 3 } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await sleep(1500);
  const st = await page.evaluate(() => ({ log: window.SKY.log(), card: (document.querySelector('#card .st-fmt') || {}).textContent || '', calls: window.SKY.STATIONS.map((x) => x.call) }));
  if (!/the Jukebox's records for the week of \d{4}-\d\d-\d\d: \d+/.test(st.log)) problems.push('no line in the log for its records arriving');
  if (!/WJBX is on the dial/.test(st.log) || !st.calls.includes('WJBX')) problems.push('WJBX never came on the dial: ' + st.calls.join(' '));
  if (!/this week, \d{4}/.test(st.card)) problems.push(`the card's format line says “${st.card}”, with no year`);
  return finish(t, name, problems);
}
// The Jukebox's records come in a file for each week (dist/jukebox/). The checks of their arrival run in the first
// week on the page that has such a file, this one or a drafted one (the Jukebox's first week is 7 Dec), on a
// Gramophone record playing from the moment the page opens: the file the page asks for, and when that week starts.
function crateWeek() {
  const w0 = weekAt(tnow());
  let jb = null;
  for (let i = 0; i < INLINE.length; i++) {
    const s = INLINE[i], w = api.weekOf(s.from), until = INLINE[i + 1] ? api.weekOf(INLINE[i + 1].from) : Infinity;
    jb = s.partial ? ('jukebox' in s.catalog ? s.catalog.jukebox : jb) : s.catalog.jukebox || null;
    if (jb && jb.src && until > w0) {
      let c = SCH.at(S, Math.max(tnow() + 120, weekStart(w) + 3 * 3600));
      for (let k = 0; k < 500 && !(media(c) && c.seg.d > 90); k++) c = next(c);
      return { src: '/' + jb.src, c, from: s.from };
    }
  }
  return null;
}
const recordOpen = (c, extra) => Object.assign({ at: c.start + 40, first: c, lead: 30, len: { [url(c.seg)]: (c.seg.skip || 0) + c.seg.d + 3 } }, extra);
const dialCalls = (page) => page.evaluate(() => window.SKY.STATIONS.map((x) => x.call));

// GitHub Pages fails the Jukebox's file past the four tries the page used to give up after (audit A5): the page
// keeps asking, 2, 10 and 60 seconds on and then every five minutes (here a hundred times faster past half a
// minute), and when the file comes WJBX comes on the dial.
async function crateRetry(browser) {
  const name = "the Jukebox: its week's records fail six times, past the four tries it used to give up after, then come";
  const cw = crateWeek();
  if (!cw) return { name: name + ' (no records file on this page)', ok: true, problems: [], log: '' };
  const FAILS = 6, t = await open(browser, recordOpen(cw.c, { crateFails: FAILS, fast: true }), { strict: false, timers: 'slow' });
  const { page } = t, problems = [], mine = () => t.crates.filter((x) => x.u === cw.src);
  let calls = [];
  for (let i = 0; i < 90 && !calls.includes('WJBX'); i++) { await sleep(500); calls = await dialCalls(page); }
  const log = await page.evaluate(() => window.SKY.log()), got = mine();
  if (!calls.includes('WJBX')) problems.push(`WJBX never came on the dial; asked for the file ${got.length} times`);
  if (got.length !== FAILS + 1) problems.push(`asked for the file ${got.length} times; expected ${FAILS + 1}`);
  const want = [2, 10, 0.6, 3, 3, 3], gaps = got.slice(1).map((x, i) => (x.at - got[i].at) / 1000);
  gaps.forEach((g, i) => { if (i < want.length && g < want[i] * 0.8) problems.push(`try ${i + 2} came ${g.toFixed(1)} s after the last; it should wait ${want[i]} s`); });
  // Its own week's lines: a page with a later week drafted carries that week's records too, and logs them the same way.
  if ((log.match(new RegExp(`the Jukebox's records for the week of ${cw.from} didn't load: HTTP 503; trying again every 5 minutes`, 'g')) || []).length !== 1) problems.push(`the log should say once that the records for the week of ${cw.from} didn't load, and that it keeps trying`);
  if (!new RegExp(`the Jukebox's records for the week of ${cw.from}: \\d+, [^(\\n]+ \\(try ${FAILS + 1}\\)`).test(log)) problems.push(`no line in the log for the records of the week of ${cw.from} arriving on try ${FAILS + 1}`);
  if (!/WJBX is on the dial/.test(log)) problems.push('no line in the log for WJBX coming on the dial');
  return finish(t, name, problems);
}

// The page comes back into view, or back online, while the Jukebox's file is waiting to be tried again: it's
// tried at once, if the last try is 10 seconds past (audit A5). The waits here run in real time.
async function crateWake(browser) {
  const name = 'the Jukebox: back in view or back online, the page asks for its records again at once';
  const cw = crateWeek();
  if (!cw) return { name: name + ' (no records file on this page)', ok: true, problems: [], log: '' };
  const t = await open(browser, recordOpen(cw.c, { crateFails: 4 }), { strict: false, timers: 'slow' });
  const { page } = t, problems = [], mine = () => t.crates.filter((x) => x.u === cw.src);
  const tries = async (n, ms) => { for (let i = 0; i < ms / 100 && mine().length < n; i++) await sleep(100); return mine().length >= n; };
  const back = () => page.evaluate(() => { window.__lock(true); window.__lock(false); });
  if (!(await tries(3, 20000))) problems.push(`three tries in the first 20 s: ${mine().length}`);
  else {
    await sleep(Math.max(0, mine()[2].at + 11500 - performance.now())); // in the minute's wait after the third
    await back();
    if (!(await tries(4, 3000))) problems.push('back in view in the wait after the third try: not tried again at once');
    else {
      await sleep(1500); await back(); // back in view again, under 10 s on: not yet
      if (await tries(5, 3000)) problems.push('tried again on coming back into view under 10 s after the last try');
      await sleep(Math.max(0, mine()[3].at + 11500 - performance.now()));
      await page.evaluate(() => window.dispatchEvent(new Event('online')));
      if (!(await tries(5, 3000))) problems.push("back online in the five minutes' wait: not tried again at once");
    }
  }
  let calls = [];
  for (let i = 0; i < 20 && !calls.includes('WJBX'); i++) { await sleep(250); calls = await dialCalls(page); }
  if (mine().length >= 5 && !calls.includes('WJBX')) problems.push('the fifth try brought the file, but WJBX never came on the dial');
  return finish(t, name, problems);
}

// The page's own failures go into its debug log (audit T3): an error nothing caught, a promise that failed with
// nothing to catch it, each with where it came from, and the same failure many times over written only a few times.
async function crashLog(browser) {
  const name = "the page's own failures go into its debug log: thrown, rejected, and one over and over";
  // One failure in a script of the page's own, as the page's are: a few lines added at its end, and its hash to the
  // page's content policy, as the build would add it.
  const own = "setTimeout(function pageThrow() { throw new Error('a test failure in the page'); }, 0);";
  const html = HTML.replace("script-src 'sha256-", `script-src 'sha256-${crypto.createHash('sha256').update(own, 'utf8').digest('base64')}' 'sha256-`).replace('</body>', `<script>${own}</script></body>`);
  const t = await open(browser, { at: end(a.c), first: a.c, html }, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await page.evaluate(() => {
    setTimeout(() => { throw new TypeError('a test failure, thrown'); }, 0);
    Promise.reject(new RangeError('a test failure, rejected'));
    for (let i = 0; i < 12; i++) setTimeout(() => { throw new Error('the same test failure'); }, 20);
    dispatchEvent(new ErrorEvent('error', { message: 'Uncaught ReferenceError: x is not defined', filename: 'chrome-extension://abcdefgh/inject.js?v=2', lineno: 3, colno: 10 }));
  });
  await sleep(800);
  const log = await page.evaluate(() => window.SKY.log());
  for (const re of [/page error: TypeError: a test failure, thrown/, /unhandled rejection: RangeError: a test failure, rejected/, /page error: Error: a test failure in the page \(line \d+:\d+ in pageThrow\)/,
    /page error: ReferenceError: x is not defined \(not the page's own script: chrome-extension\)/]) if (!re.test(log)) problems.push('the log should have ' + re);
  if (/abcdefgh/.test(log)) problems.push("the log has the other script's address");
  const same = log.split('\n').filter((l) => /page error: Error: the same test failure/.test(l));
  if (same.length !== 4 || !/, 10 times now$/.test(same[3] || '')) problems.push(`the same failure 12 times: ${same.length} lines for it; expected 4, the last at its 10th`);
  t.errors.splice(0, t.errors.length, ...t.errors.filter((e) => !/test failure/.test(e)));
  return finish(t, name, problems);
}

// Saved settings damaged, or edited by hand (audit S6): a band that isn't one, a frequency that's a word, a volume
// that isn't a number, a tone that isn't one of the two, a debug log that isn't a list, load times that aren't
// numbers, presets that aren't lists. The page starts as if they weren't there, saves them again as they should
// be, and plays on.
async function savedDamaged(browser) {
  const name = "saved settings damaged: the page starts as if they weren't there, and plays on";
  const storage = {
    'needle-dial.v1': JSON.stringify({ band: 'LW', f: { AM: '640', FM: 1e9, SW: null }, vol: 'loud', tone: 'bass', on: true }),
    'needle-dial.debug': JSON.stringify({ not: 'a list' }),
    'needle-dial.loads': JSON.stringify(['5', {}, null, 3, 99]),
    'needle-dial.presets': JSON.stringify({ AM: 'nope', FM: [1, 2] }),
  };
  const t = await open(browser, { at: end(a.c), first: a.c, storage }, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  await until(page, a.n1.start + 5);
  const r = playingUrl(url(a.n1.seg))(await players(page));
  if (r !== true) problems.push('after the first record: ' + r);
  const st = await page.evaluate(() => ({ R: window.SKY.R, vol: window.SKY.A.el.volume, saved: localStorage.getItem('needle-dial.v1'), loads: localStorage.getItem('needle-dial.loads'), log: window.SKY.log() }));
  if (st.R.vol !== 0.75 || st.R.tone !== 'hifi' || !['AM', 'FM', 'SW'].includes(st.R.band) || st.R.f.FM !== 93.3 || st.R.f.SW !== 6925) problems.push('the radio started as ' + JSON.stringify({ band: st.R.band, f: st.R.f, vol: st.R.vol, tone: st.R.tone }));
  if (!Number.isFinite(st.vol)) problems.push('the player\'s volume is ' + st.vol);
  const saved = JSON.parse(st.saved || 'null') || {};
  if (saved.vol !== 0.75 || saved.tone !== 'hifi' || 'on' in saved) problems.push('saved again as ' + st.saved);
  const loads = JSON.parse(st.loads || 'null');
  if (!Array.isArray(loads) || !loads.length || !loads.every((x) => typeof x === 'number' && x > 0 && x < 15)) problems.push('load times saved again as ' + st.loads);
  if (!/^\d\d:\d\d:\d\d\.\d{3} /.test(st.log) || /a list|\[object/.test(st.log)) problems.push('the debug log starts: ' + st.log.slice(0, 80));
  return finish(t, name, problems);
}

// The page's content policy (audit S4) at work: markup that gets onto the page (the hole a missed esc() would open)
// can't run a script, inline or from elsewhere, and the page loads nothing from a site it doesn't name. Everything
// the page does itself the other checks cover, each failing on anything the policy refuses.
async function policyRefuses(browser) {
  const name = 'the content policy: injected markup runs no script, and nothing loads from elsewhere';
  const t = await open(browser, { at: end(a.c), first: a.c }, { strict: false, timers: 'slow' });
  const { page } = t, problems = [];
  const r = await page.evaluate(async () => {
    const box = document.createElement('div'); document.body.append(box);
    box.innerHTML = '<img src="nowhere.png" onerror="window.__ran = (window.__ran || 0) + 1"><a href="javascript:window.__ran=9">x</a>';
    const s = document.createElement('script'); s.textContent = 'window.__ran = (window.__ran || 0) + 10'; document.body.append(s);
    const e = document.createElement('script'); e.src = 'https://example.com/x.js'; document.body.append(e);
    box.querySelector('a').click();
    let blocked = '';
    try { await fetch('https://example.com/beacon'); } catch (err) { blocked = err.name; }
    await new Promise((ok) => setTimeout(ok, 600));
    const seen = window.__T.csp.splice(0); // read, and cleared: these are the ones the check meant to cause
    return { ran: window.__ran, blocked, seen };
  });
  if (r.ran) problems.push(`injected script ran (${r.ran})`);
  if (r.blocked !== 'TypeError') problems.push(`a fetch to another site wasn't stopped (${r.blocked || 'it went through'})`);
  for (const d of ['script-src-attr', 'script-src-elem', 'connect-src']) if (!r.seen.some((x) => x.startsWith(d))) problems.push(`no ${d} refusal: ${r.seen.join(' · ')}`);
  if (!r.seen.some((x) => /example\.com\/x\.js/.test(x))) problems.push('the script from another site was not refused');
  return finish(t, name, problems);
}

// A record whose title holds markup, and the sequence that once could swallow the rest of the page ('<!--' then
// '<script'), written into the catalog as the build writes it, every '<' as \u003c (audit S5): the page starts,
// plays the record, and its card shows the title as written. The record is the one the checks play (a): one of the
// station's own, or in the season one of its Christmas records, which the holiday catalog's line for the station holds
// (Silent Night, Hallowed Night on 15 Dec 2026, when the check looked only in the station's own).
async function markupTitle(browser) {
  const name = "a record's title holds markup and <!--<script: the page plays it and shows the title as written";
  const TITLE = '<!--<script>window.__ran = 1</script> “Mary” & <i class="nd-test">Argyle</i>';
  const snaps = JSON.parse(JSON.stringify(INLINE)), [id, file] = [a.c.seg.id, a.c.seg.f];
  const lists = (cat) => [...Object.values(cat || {}), ...Object.values((cat && cat.holiday) || {})].filter((st) => st && Array.isArray(st.e));
  let hits = 0;
  for (const s of snaps) for (const st of lists(s.catalog)) st.e = st.e.map((x) => { const p = typeof x === 'string' ? x.split('|') : null; if (!p || p[0] !== id || p[1] !== file) return x; hits++; p[4] = TITLE; return p.join('|'); });
  if (!hits) return { name, ok: false, problems: [`no catalog entry for ${id}|${file}`], log: '' };
  const t = await open(browser, { at: end(a.c), first: a.c, lead: 40, html: inlined(snaps) }, { strict: false, timers: 'slow' }); // GitHub's Mac can take 12 s to start the page: the record has to be on still
  const { page } = t, problems = [];
  let st; // the card is drawn a few times a second: it may not show the record yet
  for (let i = 0; i < 25 && !(st && st.card.includes('Argyle')); i++) { if (st) await sleep(200); st = await page.evaluate(() => ({ card: document.querySelector('#card').textContent, ran: window.__ran, el: !!document.querySelector('.nd-test') })); }
  if (!st.card.includes('“Mary” & <i class="nd-test">Argyle</i>')) problems.push(`the card doesn't show the title as written: ${st.card.slice(0, 160)}`);
  if (st.ran || st.el) problems.push('markup in the title ran, or became an element');
  return finish(t, name, problems);
}

async function feedPlay(browser) {
  const name = 'Mission Control: a tape stops for the legal ID between the Quindar tones, then picks up where it stopped';
  const K = api.STATIONS.find((x) => x.key === 'mission'), nx = (c) => SCH.at(K, c.start + c.seg.d + 0.01);
  let c = K ? SCH.at(K, tnow() + 120) : null, n1 = c && nx(c), n2 = n1 && nx(n1);
  const fits = () => c.seg.tape && c.seg.d > 90 && n1.seg.k === 'id' && n2.seg.f === c.seg.f && n2.seg.pi === c.seg.pi + 1;
  for (let k = 0; c && k < 3000 && !fits(); k++) { c = n1; n1 = n2; n2 = nx(n2); }
  if (!c || !fits()) return { name: name + ' (not on this page)', ok: true, problems: [], log: '' };
  const takes = JSON.parse(JSON.stringify((ANN && ANN.mission) || {}));
  for (const list of Object.values(takes)) for (const x of list) x.q = true; // as the page marks them
  const pick = api.annChoose(takes, n1.seg, n1.seg.d);
  if (!pick) return { name, ok: false, problems: ['no take of KAPO\'s fits its legal ID'], log: '' };
  const sc = { at: end(c), first: c, lead: 30, tune: ['AM', K.f], len: { [url(c.seg)]: c.seg.e0 + 5 } };
  wavFor(sc, url(c.seg)); // the tape's stand-in runs hours: made now, so the fake server isn't slow with its first answer
  const t = await open(browser, sc, { strict: true, timers: 'slow' });
  const { page } = t, problems = [];
  await page.evaluate(() => window.__lock());
  await until(page, n1.start + 2);
  const ps = await players(page);
  if (!ps.some((p) => p.carrier && isClip(p) && !p.loop)) problems.push('expected the ID clip on the carrier: ' + JSON.stringify(ps.map((p) => p.src.slice(-40))));
  else {
    const w = await page.evaluate(async ([Q_LEN, Q_PRE, Q_POST, e]) => {
      const b = new DataView(await window.__T.bytes(window.SKY.A.src)), sr = b.getUint32(24, true), n = (b.byteLength - 44) / 2, x = (i) => b.getInt16(44 + 2 * i, true) / 32768;
      const span = (t0, t1) => [Math.max(0, Math.round(t0 * sr)), Math.min(n, Math.round(t1 * sr))];
      const peak = (t0, t1) => { const [a, z] = span(t0, t1); let m = 0; for (let i = a; i < z; i++) m = Math.max(m, Math.abs(x(i))); return m; };
      const rms = (t0, t1) => { const [a, z] = span(t0, t1); let s = 0; for (let i = a; i < z; i++) s += x(i) * x(i); return 10 * Math.log10(s / Math.max(1, z - a) + 1e-12); };
      const tone = (t0, t1) => { const [a, z] = span(t0, t1), pow = (hz) => { const w = 2 * Math.cos((2 * Math.PI * hz) / sr); let s1 = 0, s2 = 0; for (let i = a; i < z; i++) { const s0 = x(i) + w * s1 - s2; s2 = s1; s1 = s0; } return s1 * s1 + s2 * s2 - w * s1 * s2; }; return pow(2525) > pow(2475) ? 2525 : 2475; };
      // The release tone is the last sound in the clip: it ends at its last sample over -50 dBFS (its 5 ms ramp
      // goes below that only in its final millisecond), so it starts Q_LEN before. Before it, the open line.
      let last = n - 1; while (last > 0 && Math.abs(x(last)) < 0.00316) last--;
      const rel = (last + 1) / sr - Q_LEN;
      return { sr, len: n / sr, k: [tone(0.02, Q_LEN - 0.02), rms(0.02, Q_LEN - 0.02)], hush: peak(Q_LEN + 0.02, Q_PRE - 0.02), voice: peak(Q_PRE, Q_PRE + e), gap: rel - (Q_PRE + e), open: peak(rel - (Q_POST - Q_LEN) + 0.02, rel - 0.01), r: [tone(rel + 0.02, rel + Q_LEN - 0.02), rms(rel + 0.02, rel + Q_LEN - 0.02)] };
    }, [0.25, 0.5, 0.55, pick.end]).catch((e) => ({ err: String(e) }));
    if (w.err) problems.push('could not read the clip: ' + w.err);
    else {
      if (Math.abs(w.len - (n1.seg.d + 2)) > 0.01) problems.push(`the clip runs ${w.len.toFixed(2)} s; expected ${n1.seg.d + 2}`);
      if (w.k[0] !== 2525 || Math.abs(w.k[1] + 27) > 1.5) problems.push(`the key-down tone: ${w.k[0]} Hz at ${w.k[1].toFixed(1)} dBFS RMS; expected 2525 Hz at -27`);
      if (!(w.hush < 0.01)) problems.push(`sound between the key-down tone and the voice: peak ${w.hush.toFixed(3)}`);
      if (!(w.voice > 0.1)) problems.push('no voice after the key-down tone: peak ' + w.voice.toFixed(3));
      if (w.r[0] !== 2475 || Math.abs(w.r[1] + 27) > 1.5) problems.push(`the last sound, the release tone: ${w.r[0]} Hz at ${w.r[1].toFixed(1)} dBFS RMS; expected 2475 Hz at -27`);
      if (!(w.gap > 0.28 && w.gap < 0.8)) problems.push(`the release tone ${w.gap.toFixed(2)} s after the voice's end; expected ${(0.55 - 0.25).toFixed(2)} s, a little more where the voice runs on in this decoding`);
      if (!(w.open < 0.01)) problems.push(`sound just before the release tone: peak ${w.open.toFixed(3)}`);
    }
  }
  await until(page, n2.start + 6);
  const after = await players(page), want = n2.seg.skip + Math.max(0, 6 - (n2.seg.lead || 0)), tp = after.find((p) => p.carrier && p.src === url(n2.seg));
  if (!tp) problems.push('after the ID: expected the tape again: ' + JSON.stringify(after.map((p) => p.src.slice(-40))));
  else if (!(tp.t - want > -1.5 && tp.t - want < 4.5)) problems.push(`the tape picked up at ${tp.t.toFixed(1)} s; it stopped at ${n2.seg.skip} s, so ${want.toFixed(1)} s now`);
  const log = await page.evaluate(() => window.SKY.log());
  const line = new RegExp(`→ ${K.call} id at 0 of ${n1.seg.d} s: (.*)`).exec(log);
  if (!line || line[1] !== pick.id + ' between the Quindar tones') problems.push(`the ID should be ${pick.id} between the Quindar tones: ${line ? line[0] : 'no line for it'}`);
  if (/couldn't ready|straight from its file|interval signal/.test(log)) problems.push('unexpected: ' + /.*(couldn't ready|straight from its file|interval signal).*/.exec(log)[0]);
  return finish(t, name, problems);
}

// The soft legal ID (src/engine.js softWeek, from the week of 7 Dec; ?softid=1 here, whatever the week): a concert on
// the Taper's Section running through the top of the hour plays straight through it, and at :00 the station's plain
// legal ID is read over it, with the screen locked. Through Web Audio the voice is mixed in (no player of its own) and
// the music dips SOFT_DIP dB under it, then comes back up; on an iPhone, which plays straight, the voice comes from a
// player of its own, started by the power tap, over the music undipped. late: off the station from ten seconds before
// :00, back on it a second after, so the voice joins where it has got to; then over to Free Form while it's still
// being read, so it stops and the music comes back up.
const KTPA = api.STATIONS.find((x) => x.key === 'tapers');
const SCH_SOFT = snapshotted && api.softWeek && KTPA ? api.schedulerFor(api.loadSnapshots(withCrates(INLINE)), { soft: true }) : null;
async function softPlay(browser, ua, late) {
  const name = 'soft legal ID read over a concert at the top of the hour' + (late ? ': tuned in after :00, then away' : '') + (ua ? ' · iPhone' : PARAMS ? '' : NOPARAMS);
  if (!SCH_SOFT || !ANN || !ANN.tapers) return { name, ok: !snapshotted || !api.softWeek, problems: snapshotted && api.softWeek ? ['the page carries no announcements for KTPA'] : [], log: '' };
  // A recording of a concert with a top of the hour in it, at least 30 s in and 15 s from its end.
  const nx = (c) => SCH_SOFT.at(KTPA, c.start + c.seg.d + 0.01);
  let c = SCH_SOFT.at(KTPA, tnow() + 120), mark = null;
  for (let k = 0; k < 20000 && !mark; k++) { const m = c.seg.f && c.seg.sid && c.seg.sid.find(([off]) => off >= 30 && off <= c.seg.d - 15); if (m) mark = m; else c = nx(c); }
  if (!mark) return { name, ok: false, problems: ['no top of the hour inside a KTPA recording within reach'], log: '' };
  const T = c.start + mark[0], take = api.annSoft(ANN.tapers, mark[1]), file = take.file.split('?')[0];
  const sc = { at: T, first: c, lead: 20, qs: 'softid=1', tune: ['FM', KTPA.f], len: { [url(c.seg)]: (c.seg.skip || 0) + c.seg.d - (c.seg.lead || 0) + 5 } };
  wavFor(sc, url(c.seg)); // a long stand-in, made now, so the fake server isn't slow with its first answer
  const t = await open(browser, sc, { strict: true, timers: 'slow', ua });
  const { page } = t, problems = [];
  await page.evaluate(() => window.__lock());
  const st = () => page.evaluate((f) => { const A = window.SKY.A; return { duck: A.duck ? A.duck.gain.value : null, src: A.el.currentSrc, t: A.el.currentTime, paused: A.el.paused, voice: [...window.__T.players].filter((m) => m !== A.el && !m.paused && !m.ended && (m.currentSrc || '').includes(f)).map((m) => m.currentTime) }; }, file);
  const lo = Math.pow(10, -10 / 20);
  if (late) {
    await until(page, T - 10);
    await page.evaluate(() => window.SKY.sweepTo('FM', 99.1, 1)); // off the station before :00
    await until(page, T + 1);
    await page.evaluate((f) => window.SKY.sweepTo('FM', f, 1), KTPA.f); // and back on it after the ID began, with the screen locked
    await until(page, T + 2.6);
    const s1 = await st();
    if (ua ? !s1.voice.length : PARAMS && !(Math.abs(s1.duck - lo) < 0.06)) problems.push(ua ? 'tuned in after :00, the voice should join on its player' : `tuned in after :00, the music should be ${(20 * Math.log10(lo)).toFixed(0)} dB under the voice: the dip is at ${s1.duck && s1.duck.toFixed(3)}`);
    await page.evaluate((f) => window.SKY.sweepTo('FM', f, 1), api.STATIONS.find((x) => x.key === 'freeform').f); // over to Free Form, while it's still being read
    await sleep(1500);
    const s2 = await st();
    if (s2.voice.length) problems.push('tuned away, the voice should stop');
    if (PARAMS && s2.duck != null && !(s2.duck > 0.97)) problems.push(`tuned away, the music should come back up: the dip is at ${s2.duck.toFixed(3)}`);
  } else {
    await until(page, T + 1.5);
    const s1 = await st();
    if (s1.src !== url(c.seg) || s1.paused) problems.push(`at :00 the concert should play on: the carrier has ${s1.paused ? 'stopped on ' : ''}${decodeURIComponent(s1.src.split('/').pop()).slice(0, 50)}`);
    if (ua) { if (!s1.voice.length) problems.push(`at :00, ${take.id} should play from a player of its own`); }
    else if (s1.voice.length) problems.push('through Web Audio the voice should be mixed in, not played from a player of its own');
    if (!ua && PARAMS && !(Math.abs(s1.duck - lo) < 0.06)) problems.push(`at :00 the music should be ${(20 * Math.log10(lo)).toFixed(0)} dB under the voice: the dip is at ${s1.duck.toFixed(3)}`);
    await until(page, T + take.end + 2);
    const s2 = await st();
    if (s2.src !== url(c.seg) || s2.paused || !(s2.t > s1.t + 2)) problems.push(`after the ID the concert should still be playing: ${decodeURIComponent(s2.src.split('/').pop()).slice(0, 50)} at ${s2.t.toFixed(1)} s, from ${s1.t.toFixed(1)} s`);
    if (s2.voice.length) problems.push('the voice should be over');
    if (!ua && PARAMS && !(s2.duck > 0.97)) problems.push(`after the voice the music should come back up: the dip is at ${s2.duck.toFixed(3)}`);
  }
  const log = await page.evaluate(() => window.SKY.log()), esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const line = new RegExp(`soft ID: ${KTPA.call} (\\S+) over “${esc(c.seg.t || '')}”(.*)`).exec(log);
  const how = ua ? /, from a player of its own, the music undipped$/ : /, the music 10 dB under it$/;
  if (!line) problems.push('no line in the log for the soft ID');
  else {
    if (line[1] !== take.id) problems.push(`the soft ID should be ${take.id}, the station's plain legal IDs in turn: ${line[0]}`);
    if (!how.test(line[2]) || (late && !/, joined \d+\.\d s in/.test(line[2]))) problems.push('the soft ID line: ' + line[0]);
  }
  if (late && !/soft ID stopped: tuned away/.test(log)) problems.push('the log should say the soft ID stopped as the station was tuned away');
  if (new RegExp(`→ ${KTPA.call} id\\b`).test(log)) problems.push('the concert stopped for a legal ID: ' + new RegExp(`→ ${KTPA.call} id.*`).exec(log)[0]);
  if (/soft ID refused|couldn't ready|not ready at the top of the hour|soft ID player refused/.test(log)) problems.push('unexpected: ' + /.*(soft ID refused|couldn't ready|not ready at the top of the hour|soft ID player refused).*/.exec(log)[0]);
  return finish(t, name, problems);
}

// An emergency alert (src/page/07-alerts.js, docs/alerts.md) breaks into a record, with the screen locked. The program is
// silent under it and runs on, so that afterwards it's where it would have been; the card, the tab, the lock screen, a
// screen reader and a report say what the alert is and the year it's from. Through Web Audio it's mixed in; on an iPhone
// it plays from the second player, the record's muted. late: tuned in after it began, it's joined partway, and tuned away
// from, it stops. gone: its recording won't load, and the record is never silenced. long: its recording isn't through at
// its time, as when its player began late, so the page stops it a second after, and that's told as any other end is. The
// alert is made up, on the Gramophone, in the words of one of KOTW's takes, so the check runs in any week.
async function alertPlay(browser, ua, how) {
  const name = 'emergency alert over a record: ' + ({ late: 'tuned in partway, then away', gone: 'its recording won’t load', long: 'its recording isn’t through at its time' }[how] || 'from its first word to its last') + (ua ? ' · iPhone' : PARAMS ? '' : NOPARAMS);
  const take = ANN && ANN.kotw && ANN.kotw.legal[2];
  if (!take || !HTML.includes('<script id="alerts"')) return { name, ok: false, problems: ['the page has no alerts, or no take of KOTW’s to make one with'], log: '' };
  const { c } = find(tnow() + 60, (x) => media(x) && x.seg.d - (x.seg.lead || 0) > 60), T = Math.ceil(c.start + 30), rec = url(c.seg);
  const file = how === 'gone' ? 'audio/alerts/none.mp3' : take.file, end = how === 'long' ? 4 : take.end, al = { at: T, end, f: file, t: 'Tornado warning of 1999, Some County, Iowa', d: 'April 8, 1999', s: 'Emergency Alert System', l: 'Not a warning for today. It’s from that day.', u: 'https://mesonet.agron.iastate.edu/wx/afos/' };
  const sc = { at: T, first: c, lead: 14, unmute: true, len: { [rec]: (c.seg.skip || 0) + c.seg.d + 5 } }; // unmuted: the check looks at what the page itself mutes
  wavFor(sc, rec);
  const t = await open(browser, sc, { strict: true, timers: 'slow', ua });
  const { page } = t, problems = [], bad = (m) => problems.push(m);
  await page.evaluate((x) => { window.SKY.ALERTS.gramophone = [x]; }, al);
  await page.evaluate(() => window.__lock());
  const st = () => page.evaluate((f) => {
    const { A, SCH, STATIONS } = window.SKY, el = A.el, now = Date.now() / 1000, c = SCH.at(STATIONS.find((x) => x.key === 'gramophone'), now), q = (s) => (document.querySelector('#card ' + s) || {}).textContent || '';
    const voices = [...window.__T.players].filter((m) => m !== el && !m.paused && !m.ended && (m.currentSrc || '').includes(f)).map((m) => m.currentTime), md = navigator.mediaSession && navigator.mediaSession.metadata;
    return { duck: A.duck ? A.duck.gain.value : null, muted: el.muted, src: el.currentSrc, paused: el.paused, late: (c.seg.skip || 0) + c.off - (c.seg.lead || 0) - el.currentTime, voices, on: !!window.SKY.alert,
      kick: q('.kicker'), title: q('.ptitle'), line: q('.pline'), links: q('.links'), len: q('.prog span:last-child'), tab: document.title, lock: md ? md.title + ' | ' + md.album : '', sr: document.querySelector('#sr').textContent, mail: decodeURIComponent((document.querySelector('#card .report') || {}).href || '') };
  }, file.split('?')[0]);
  const silent = (s) => (ua ? s.muted : !PARAMS || s.duck < 0.02), back = (s) => (ua ? !s.muted : !PARAMS || s.duck > 0.97);
  const told = (s) => s.on && s.title === al.t && s.kick === al.d + ' · ' + al.s && /^Not a warning for today/.test(s.line) && s.links.includes('The 1999 bulletin') && s.tab.includes('of 1999') && /of 1999.*Not a warning for today/.test(s.lock) && /1999.*Not a warning for today/.test(s.sr);
  const onTime = (s, when) => { if (s.src !== rec || s.paused || Math.abs(s.late) > 4) bad(`${when}, the record should be playing where the schedule has it: ${s.paused ? 'stopped, ' : ''}${s.late.toFixed(1)} s behind, ${decodeURIComponent(s.src.split('/').pop()).slice(0, 50)}`); };
  if (how === 'late') { // off the station before it begins, back on it 2 s in, over to Free Form while it's still heard
    await until(page, T - 6);
    await page.evaluate(() => window.SKY.sweepTo('FM', 99.1, 1));
    await until(page, T + 1);
    await page.evaluate(([b, f]) => window.SKY.sweepTo(b, f, 1), [S.band, S.f]);
    await until(page, T + 4);
    const s1 = await st();
    if (!silent(s1) || !told(s1) || (ua && !s1.voices.length)) bad(`tuned in partway, the alert should be heard, and the record not: ${JSON.stringify(s1)}`);
    await page.evaluate((f) => window.SKY.sweepTo('FM', f, 1), api.STATIONS.find((x) => x.key === 'freeform').f);
    await sleep(1500);
    const s2 = await st();
    if (s2.voices.length || s2.on || !back(s2) || s2.tab.includes('1999')) bad(`tuned away, the alert should stop, and the next station be heard: ${JSON.stringify(s2)}`);
  } else {
    await until(page, T - 2);
    const s0 = await st();
    if (s0.on || !back(s0)) bad(`before its minute the record should be heard: ${JSON.stringify(s0)}`);
    await until(page, T + 3);
    const s1 = await st();
    onTime(s1, 'during the alert');
    if (how === 'gone') { if (s1.on || !back(s1) || s1.title === al.t) bad(`with no recording to play, the record should be heard and nothing said: ${JSON.stringify(s1)}`); }
    else {
      if (!silent(s1)) bad(`the record should be silent under the alert: ${ua ? 'its player isn’t muted' : 'its gain is ' + s1.duck.toFixed(3)}`);
      if (ua ? s1.voices.length !== 1 : s1.voices.length) bad(ua ? 'the alert should play from the second player' : 'through Web Audio the alert should be mixed in, not played from a player of its own');
      if (!told(s1)) bad(`the card, the tab, the lock screen and the screen reader should say what it is and its year: ${JSON.stringify(s1)}`);
      if (!/Playing: April 8, 1999 · Emergency Alert System/.test(s1.mail) || !s1.mail.includes('http://nd.test/' + file)) bad('a report should name the alert and its recording: ' + s1.mail.slice(0, 300));
    }
    await until(page, T + end + 2);
    const s2 = await st();
    onTime(s2, 'after the alert');
    if (s2.on || !back(s2) || s2.voices.length || s2.title === al.t || /1999/.test(s2.lock) || /1999/.test(s2.sr)) bad(`after the alert the record should be heard again, and the card be its own: ${JSON.stringify(s2)}`);
  }
  const log = await page.evaluate(() => window.SKY.log()), line = [...log.matchAll(/alert: \S+ “Tornado warning of 1999, Some County, Iowa”(.*, (?:from a player|the program).*)/g)].pop();
  if (how === 'gone' ? line || !/couldn't ready \S+ alert for its minute/.test(log) : !line || !(ua ? /, from a player of its own, the program muted$/ : /, the program silent under it$/).test(line[1]) || (how === 'late') !== /, joined \d+\.\d s in/.test(line[1])) bad('the alert’s line in the log: ' + (line ? line[0] : 'none'));
  if (how === 'late' && !/alert stopped: tuned away/.test(log)) bad('the log should say the alert stopped as the station was tuned away');
  if (how === 'long' && !/alert stopped: past its time/.test(log)) bad('the log should say the alert stopped past its time');
  return finish(t, name, problems);
}

// Mission Control closes up a tape's long dead air: a piece that ends a second into it is followed, with no
// break between, by the same file from a second before the talk resumes (jump). Tuned in with the screen
// locked on a strict browser, the page loads the file again from there and plays on, on time.
async function feedJump(browser) {
  const name = 'Mission Control: a tape jumps over its dead air, loading its file again from where the talk resumes';
  const K = api.STATIONS.find((x) => x.key === 'mission'), nx = (c) => SCH.at(K, c.start + c.seg.d + 0.01);
  let c = K ? SCH.at(K, tnow() + 120) : null, n1 = c && nx(c);
  const fits = () => c.seg.tape && c.seg.d > 60 && n1.seg.jump && n1.seg.f === c.seg.f && n1.seg.d > 30;
  for (let k = 0; c && k < 5000 && !fits(); k++) { c = n1; n1 = nx(n1); }
  if (!c || !fits()) return { name: name + ' (not on this page)', ok: true, problems: [], log: '' };
  const sc = { at: end(c), first: c, lead: 25, tune: ['AM', K.f], len: { [url(c.seg)]: c.seg.e0 + 5 } };
  wavFor(sc, url(c.seg));
  const t = await open(browser, sc, { strict: true, timers: 'slow' });
  const { page } = t, problems = [];
  await page.evaluate(() => window.__lock());
  await until(page, n1.start + 7);
  const ps = await players(page), want = n1.seg.skip + Math.max(0, 7 - (n1.seg.lead || 0)), tp = ps.find((p) => p.carrier && p.src === url(n1.seg));
  if (!tp) problems.push('after the jump: expected the tape: ' + JSON.stringify(ps.map((p) => p.src.slice(-40))));
  else if (!(tp.t - want > -1.5 && tp.t - want < 4.5)) problems.push(`after the jump the tape is at ${tp.t.toFixed(1)} s; it should have picked up at ${n1.seg.skip} s, so ${want.toFixed(1)} s now (it stopped at ${c.seg.out} s)`);
  const log = await page.evaluate(() => window.SKY.log());
  if (!log.includes(`, from ${n1.seg.skip.toFixed(1)} s`)) problems.push(`no load of the tape from ${n1.seg.skip.toFixed(1)} s in the log`);
  if (/→ KAPO (id|imaging)/.test(log)) problems.push('a station break at the jump: ' + /.*→ KAPO (id|imaging).*/.exec(log)[0]);
  if (/couldn't ready|interval signal|file is shorter|ended before its slot/.test(log)) problems.push('unexpected: ' + /.*(couldn't ready|interval signal|file is shorter|ended before its slot).*/.exec(log)[0]);
  return finish(t, name, problems);
}

// A stretch of a recording played by its bytes (src/page/08-bytes.js; the owner's notes on KOTW's clips, 23 Dec 2026: 840's
// shows came back from a break in the middle of a sentence, or of a commercial). A made-up hour on the Gramophone's
// place on the dial: a record, a stretch of a tape, a record for the break, the tape's next stretch, a record. The tape's
// frames carry their numbers, so the check knows which it was given.
const { made, numbered, byOf } = require('./made_mp3.js');
const TAPE = made(1500, { rates: [1, 3, 5, 9], tag: 'Xing' }), TAPE_ID = 'made-up-tape', TAPE_FILE = 'A tape.mp3', TAPE_URL = api.ia(TAPE_ID, TAPE_FILE);
const SPAN = (a, b) => ({ k: 'prog', id: TAPE_ID, f: TAPE_FILE, t: 'A tape', a: 'A host', d: 2 + Math.ceil(b - a), lead: 2, skip: a, out: b, rng: [a, b], by: byOf(TAPE, a, b), gain: -3 });
// Puts the made-up programs on, the first at t0: the page's schedule for the Gramophone is these from then on.
const putOn = (page, segs, t0) => page.evaluate(([segs, t0]) => {
  const { SCH, STATIONS } = window.SKY, S = STATIONS.find((x) => x.key === 'gramophone'), at = SCH.at.bind(SCH), starts = [];
  let t = t0; for (const x of segs) { starts.push(t); t += x.d; }
  SCH.at = (X, now) => { if (X !== S || now < t0 || now >= t) return at(X, now); let i = 0; while (i < segs.length - 1 && now >= starts[i + 1]) i++; return { seg: segs[i], segs, i, start: starts[i], off: now - starts[i], week: at(X, now).week }; };
}, [segs, t0]);
const pieceNow = (page) => page.evaluate(async () => {
  const K = window.SKY, A = K.A, P = A.piece, b = P ? new Uint8Array(await window.__T.bytes(P.url)) : null;
  return { kind: A.kind, piece: P && { from: P.from, to: P.to, at: P.at, last: P.last }, head: b ? [...b.subarray(0, 40)] : null, bytes: b ? b.length : 0, here: A.el.currentTime + A.off, want: Date.now() / 1000 - A.t0, paused: A.el.paused, blob: A.el.currentSrc.startsWith('blob:'), src: A.src, gain: A.pre ? A.pre.gain.value : 1, faded: A.lastFade || null, card: document.querySelector('#card').textContent, log: K.log() };
});
async function bytesPlay(browser, ua) {
  const name = 'a stretch of a tape: loaded ahead by its bytes, on its second, and nothing after its end' + (ua ? ' · iPhone' : '');
  const asked = [], rec = (n) => { const x = [a.n1, b.c, b.n2][n - 1]; return Object.assign({}, x.seg, { d: 14 + n, lead: 0, skip: 0, out: undefined }); };
  const segs = [rec(1), SPAN(412.9, 432.4), rec(2), SPAN(640.2, 652.7), rec(3)], sc = { at: end(a.c), first: a.c, lead: 30, mp3: { [TAPE_URL]: TAPE.all }, onRange: (u, r) => { if (u === TAPE_URL) asked.push(r); return 0; } };
  const t = await open(browser, sc, { strict: !!ua, timers: 'slow', ua }), { page } = t, problems = [];
  const t0 = (await pageNow(page)) + 1, starts = []; let at = t0; for (const x of segs) { starts.push(at); at += x.d; }
  await putOn(page, segs, t0);
  await until(page, starts[1] - 1);
  if (!asked.length) problems.push('the stretch was not asked for ahead of its slot');
  for (const [k, seg] of [[1, segs[1]], [3, segs[3]]]) {
    await until(page, starts[k] + 5);
    const p = await pieceNow(page), first = p.head ? numbered(p.head, 0) * TAPE.long : -1;
    if (!p.piece || !p.blob || p.paused) { problems.push(`stretch ${(k + 1) / 2}: not playing by its bytes: ${JSON.stringify({ kind: p.kind, piece: p.piece, blob: p.blob, paused: p.paused })}`); continue; }
    if (Math.abs(first - seg.skip) > (ua ? 0.03 : 0.2) || Math.abs(first - p.piece.from) > 0.03) problems.push(`stretch ${(k + 1) / 2}: its first frame is ${first.toFixed(3)} s; it starts at ${seg.skip} s (said ${p.piece.from.toFixed(3)})`);
    if (!p.piece.last || Math.abs(p.piece.to - seg.out) > 0.03) problems.push(`stretch ${(k + 1) / 2}: it should go to ${seg.out} s, and does to ${p.piece.to.toFixed(3)}`);
    if (!(p.here - p.want > -0.6 && p.here - p.want < 1.6)) problems.push(`stretch ${(k + 1) / 2}: at ${p.here.toFixed(2)} s, ${(p.here - p.want).toFixed(2)} s ahead of the schedule; expected up to a second, half its load gap`);
    if (PARAMS && !(p.gain > 0.95)) problems.push(`stretch ${(k + 1) / 2}: faded in to ${p.gain.toFixed(2)}`);
    await until(page, starts[k + 1] + 3);
    const q = await pieceNow(page);
    if (q.piece || q.src === TAPE_URL) problems.push(`after stretch ${(k + 1) / 2} the tape was still on`);
    if (!ua && !(q.faded && q.faded.src === TAPE_URL && q.faded.at > seg.out - 0.12 && q.faded.at <= seg.out)) problems.push(`stretch ${(k + 1) / 2} should fade in its last tenth of a second, before ${seg.out} s: ${JSON.stringify(q.faded)}`);
  }
  const log = await page.evaluate(() => window.SKY.log());
  if (asked.length !== 2) problems.push(`the tape's two stretches should take a request each, not ${asked.length}: ${asked.join(', ')}`);
  if (asked.length && !asked.every((r) => { const [x, y] = /(\d+)-(\d+)/.exec(r).slice(1).map(Number); return y - x < TAPE.all.length / 8; })) problems.push('a request for more than the stretch: ' + asked.join(', '));
  if (!/file ended in the gap before the next item\n[^\n]*→ silence/.test(log)) problems.push('its end, in the gap before the next item, should be followed by silence');
  if (/resync|interval signal|file is shorter|couldn't be had|instead/.test(log)) problems.push('unexpected: ' + /.*(resync|interval signal|file is shorter|couldn't be had|instead).*/.exec(log)[0]);
  return finish(t, name, problems);
}
// A recording whose sound goes on to its file's last moment, as a quarter of them do (24 Dec 2026: the radio left up to half
// a second off every one, and the last word off nearly every show of KOTW's): the page's own fade waits for its end, and the
// player goes on to it, though its slot has most of a second to spare after that. One of 840's shows, which its catalog
// gives its last second (rng), and any other station's recording. With a phone's screen locked, another station's is left
// just before its file runs out, so the player never stops. Tuned in to partway, in a file whose second half has fewer
// bytes to a second than its first, Chrome's clock is some 2.8 s ahead of the sound: it runs out by itself then.
async function wholePlay(browser, how, ua) {
  const name = { show: 'a whole show of 840\'s: to its last second', rec: 'a recording with no quiet after it: to its last second', locked: 'a recording with no quiet after it, the screen locked: left just before its file runs out', partway: 'a recording with no quiet after it, tuned in to partway: to its last second, whatever the player\'s clock says', 'partway, locked': 'a recording with no quiet after it, tuned in to partway, the screen locked: left by the player\'s clock' }[how] + (ua ? ' · iPhone' : '');
  const partway = how.startsWith('partway'), locked = how.endsWith('locked'), show = partway ? made(90, { rates: [9], late: [7], tag: 'Xing', toc: false }) : made(20.2, { rates: [9], tag: 'Info' }), file = 'A whole show.mp3', url = api.ia(TAPE_ID, file), out = partway ? 90 : 20.2;
  const rec = (n) => Object.assign({}, [a.n1, b.c][n - 1].seg, { d: 14 + n, lead: 0, skip: 0, out: undefined });
  const segs = [rec(1), Object.assign({ k: 'prog', id: TAPE_ID, f: file, t: 'A whole show', a: 'A host', d: 2 + Math.ceil(out), lead: 2, skip: 0, out, gain: -3 }, how === 'show' ? { rng: [0, out] } : {}), rec(2)];
  const t = await open(browser, { at: end(a.c), first: a.c, lead: 30, mp3: { [url]: show.all } }, { strict: !!ua, timers: 'slow', ua }), { page } = t, problems = [];
  const t0 = (await pageNow(page)) + 1 - (partway ? segs[0].d + segs[1].d - 18 : 0), starts = t0 + segs[0].d; // partway: 17 s before its slot is over
  await putOn(page, segs, t0);
  await page.evaluate(() => { const A = window.SKY.A, s = window.__at = {}; window.__over = []; A.el.addEventListener('ended', () => window.__over.push([A.src, A.el.currentTime]), true); const at = () => { if (A.kind === 'media' && !A.el.seeking) s[A.src] = A.el.currentTime; }; setInterval(at, 20); A.el.addEventListener('timeupdate', at); }); // where each recording was left: a locked screen slows the timer down, not the event
  if (how === 'partway') await page.evaluate(() => { const A = window.SKY.A, was = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'ended').get; Object.defineProperty(A.el, 'ended', { get() { return was.call(this) || (A.dur > 0 && this.currentTime >= A.dur); } }); }); // over by the clock, as WebKit has it
  await until(page, partway ? starts + segs[1].d - 8 : starts + 8);
  if (locked) await page.evaluate(() => window.__lock());
  const p = await pieceNow(page);
  if (p.src !== url || p.paused || p.piece) problems.push(`the recording isn't playing whole: ${JSON.stringify({ kind: p.kind, src: p.src, paused: p.paused, piece: p.piece })}`);
  await until(page, starts + segs[1].d + (!partway ? 3 : locked ? 2.4 : 6)); // Chrome's clock is 2.8 s ahead of its sound here
  const q = await pieceNow(page), over = (await page.evaluate(() => window.__over)).find((x) => x[0] === url), last = await page.evaluate((u) => window.__at[u], url);
  if (locked) {
    if (over && !partway) problems.push(`the file ran out, at ${over[1].toFixed(2)} s, with the screen locked`);
    if (!(last > show.secs - 1.2)) problems.push(`the recording, ${show.secs.toFixed(2)} s long, was left at ${last && last.toFixed(2)} s`);
  } else if (!over || (!partway && over[1] < show.secs - 0.1)) problems.push(`the recording, ${show.secs.toFixed(2)} s long, ${over ? `was over at ${over[1].toFixed(2)} s` : `was left at ${last && last.toFixed(2)} s`}`);
  if (how === 'partway' && q.faded && q.faded.src === url) problems.push(`it was faded out by the player's clock: ${JSON.stringify(q.faded)}`);
  if (!ua && !partway && !(q.faded && q.faded.src === url && q.faded.at > out - 0.12 && q.faded.at <= out)) problems.push(`it should fade in its last tenth of a second, before ${out} s: ${JSON.stringify(q.faded)}`);
  if (q.src === url) problems.push('the recording was still on after its slot');
  return finish(t, name, problems);
}
// Tuned in partway through a stretch, on a line that takes its time: it starts once enough has come, on the schedule, and
// goes on from the same frame with the rest. Paused by the phone a while and started again, it goes on from where the
// schedule is. A server that answers with the whole file, or not at all: the recording itself plays, as it did before. A
// player that won't have its sound, twice, as WebKit on Linux now and then won't: it's asked again.
async function bytesTuneIn(browser, how) {
  const name = 'a stretch of a tape, tuned in to partway' + { slow: ', on a slow line: from where the schedule is, then the rest', whole: ', from a server that ignores ranges: the recording itself', gone: ', its bytes refused: the recording itself', twice: ', the player refusing its sound twice: asked again' }[how];
  const seg = SPAN(312.9, how === 'slow' ? 572.9 : 1212.9); let n = 0;
  const sc = { at: end(a.c), first: a.c, lead: 30, mp3: { [TAPE_URL]: TAPE.all }, onRange: async (u, r, own) => { // own: the page's own request for the stretch's bytes, not the player's for the file
    if (u !== TAPE_URL) return 0;
    if (how === 'whole' && own) return 200;
    if (how === 'gone' && own) return 403;
    if (how === 'slow') { n++; await sleep(n > 1 ? 4000 : 300); return n > 1 ? 0 : 200000; } // some 20 s of it, then the rest
    return 0;
  } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' }), { page } = t, problems = [];
  if (how === 'twice') await page.evaluate(() => { const make = URL.createObjectURL.bind(URL); let n = 0; URL.createObjectURL = (b) => { const u = make(b); if (b.type === 'audio/mpeg' && n++ < 2) URL.revokeObjectURL(u); return u; }; }); // its first two files aren't there to play
  const now = await pageNow(page);
  await putOn(page, [seg, Object.assign({}, a.c.seg, { d: 60, lead: 0, skip: 0 })], now - 200);
  await sleep(how === 'slow' ? 3500 : 9000);
  const p = await pieceNow(page);
  if (how === 'slow') {
    if (!p.piece || p.piece.last) problems.push('it should start with what has come: ' + JSON.stringify(p.piece));
    else {
      if (Math.abs(p.here - p.want) > 0.8) problems.push(`tuned in ${(p.here - p.want).toFixed(2)} s off the schedule`);
      const to = p.piece.to; await sleep((to - p.here + 2.5) * 1000);
      const q = await pieceNow(page);
      if (!q.piece || !q.piece.last || Math.abs(numbered(q.head, 0) * TAPE.long - to) > 0.2 || Math.abs(q.piece.at - to) > 0.03) problems.push(`it should go on from ${to.toFixed(2)} s with all the rest: ${JSON.stringify(q.piece)}`);
      // The Mac runner's WebKit plays slow (GAP_SOUND, above): it was 1.4 s behind after 50 s of it, 24 Dec 2026.
      if (Math.abs(q.here - q.want) > (ENGINE === 'webkit' ? 3 : 1)) problems.push(`going on, it's ${(q.here - q.want).toFixed(2)} s off the schedule`);
    }
  } else if (how === 'twice') {
    if (!p.piece || !p.piece.last || !p.blob || p.paused || Math.abs(p.here - p.want) > 1) problems.push('its bytes should be playing, on the schedule: ' + JSON.stringify({ kind: p.kind, piece: p.piece, blob: p.blob, here: p.here, want: p.want, paused: p.paused }));
  } else if (p.piece || p.src !== TAPE_URL || p.blob || p.paused) problems.push('the recording itself should be playing: ' + JSON.stringify({ kind: p.kind, piece: p.piece, blob: p.blob, paused: p.paused }));
  if (how === 'slow') {
    await page.evaluate(() => window.SKY.A.el.pause()); await sleep(6500); await page.evaluate(() => window.SKY.A.el.play()); await sleep(2500);
    const q = await pieceNow(page);
    if (!q.piece || Math.abs(q.here - q.want) > 0.8 || q.paused) problems.push(`after a pause it should go on from where the schedule is: ${JSON.stringify({ kind: q.kind, piece: q.piece, here: q.here, want: q.want, paused: q.paused })}`);
  } else if (how === 'twice') { const n = (p.log.match(/its bytes wouldn't play: again/g) || []).length; if (n !== 2 || /the recording itself instead/.test(p.log)) problems.push(`the log should say twice that it was asked again, not ${n} times`); }
  else if (!/couldn't be had \((the whole file came|HTTP 403)\): the recording itself instead/.test(p.log)) problems.push('the log should say why: ' + p.log.split('\n').slice(-6).join(' | '));
  return finish(t, name, problems);
}
// Tuned in to as a tape ends, while its bytes are still coming: it goes on to its last second. The tape's last mark is its
// end, 7 s after the one before it, and the page took them for 30 s, so it called what had come the whole of the rest and
// left the last second or more off (24 Dec 2026).
async function bytesEnding(browser) {
  const name = 'a stretch of a tape, tuned in to as it ends, its bytes still coming: to its last second', out = 186.8;
  const tape = made(187, { rates: [1, 3, 5, 9], tag: 'Xing' }), file = 'A tape that ends.mp3', url = api.ia(TAPE_ID, file), half = Math.round((tape.at[Math.round(180 / tape.long)] + tape.all.length) / 2); let n = 0;
  const sc = { at: end(a.c), first: a.c, lead: 30, mp3: { [url]: tape.all }, onRange: async (u, r, own) => { // half of its last 7 s, then the rest
    if (u !== url || !own) return 0;
    if (n++) { await sleep(1500); return 0; }
    return half - +/(\d+)-/.exec(r)[1];
  } };
  const t = await open(browser, sc, { strict: false, timers: 'slow' }), { page } = t, problems = [];
  const seg = Object.assign(SPAN(60, out), { f: file, by: byOf(tape, 60, out) }), t0 = (await pageNow(page)) - seg.d + 18;
  await putOn(page, [seg, Object.assign({}, a.c.seg, { d: 60, lead: 0, skip: 0 })], t0);
  await sleep(4000);
  const p = await pieceNow(page);
  if (!p.piece || p.piece.last || p.src !== url || p.paused || !(p.piece.to > 181 && p.piece.to < 185)) problems.push('it should start with what has come, and know that it isn\'t all: ' + JSON.stringify({ kind: p.kind, piece: p.piece, src: p.src, paused: p.paused }));
  await until(page, t0 + seg.d + 2);
  const q = await pieceNow(page), f = q.faded;
  if (!(f && f.src === url && f.at > out - 0.12 && f.at <= out)) problems.push(`it should go on to its last tenth of a second, before ${out} s, and fade there: ${JSON.stringify(f)}`);
  if (q.src === url) problems.push('the tape was still on after its slot');
  return finish(t, name, problems);
}

async function clockSync(browser, skewMs, slowMs = 0) {
  const ctx = await browser.newContext();
  await ctx.route(/fonts\.(googleapis|gstatic)\.com|archive\.org/, (r) => r.abort());
  await ctx.route('http://nd.test/**', async (r) => {
    if (slowMs && r.request().method() === 'HEAD') await sleep(slowMs);
    return r.fulfill({ status: 200, contentType: 'text/html', headers: { date: new Date(Date.now() + skewMs).toUTCString() }, body: HTML });
  });
  await serveWeeks(ctx);
  const page = await ctx.newPage();
  await page.goto('http://nd.test/?debug=1');
  let c = null;
  for (let i = 0; i < 20 + slowMs / 150 && !c; i++) { await sleep(150); c = await page.evaluate(() => (window.SKY && window.SKY.clock.checked ? { off: window.SKY.clock.off, rtt: window.SKY.clock.rtt } : null)); }
  await ctx.close();
  // The page's estimate is good to within 0.5 s plus half the round trip it measured.
  const want = Math.abs(skewMs) > 2000;
  const ok = !!c && (want ? Math.abs(c.off - skewMs) <= 501 + c.rtt / 2 : c.off === 0);
  return { name: `clock sync, server ${skewMs / 1000} s from the device${slowMs ? ', slow round trip' : ''}`, ok, problems: ok ? [] : [c ? `clock offset ${c.off} ms (round trip ${c.rtt} ms)` : 'no clock check'], log: '' };
}

(async () => {
  // Chrome as installed, muted and playing without a tap; or Playwright's Firefox or WebKit, Firefox likewise.
  const browser = noPopups(await (CHROME ? pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] })
    : ENGINE === 'firefox' ? pw.firefox.launch({ firefoxUserPrefs: { 'media.autoplay.default': 0, 'media.autoplay.blocking_policy': 0, 'media.volume_scale': '0.0' } })
      : pw.webkit.launch()));
  console.log(`${ENGINE} ${browser.version()}`);
  if (SHIFT) console.log(`the checks' clock: ${new Date(tnow() * 1000).toISOString()} (ND_DAYS=${process.env.ND_DAYS}, ${(SHIFT / 86400).toFixed(4)} days on)`);
  const OPTS = [
    { label: 'unlocked', lock: false, strict: false, timers: 'slow' },
    { label: 'locked, strict browser', lock: true, strict: true, timers: 'slow' },
    { label: 'locked, strict browser, no timers', lock: true, strict: true, timers: 'off' },
  ];
  const jobs = [], only = (process.env.ND_ONLY || '').toLowerCase(), want = (n) => n.toLowerCase().includes(only);
  for (const sc of SCEN) for (const opt of OPTS) if ((opt.lock || sc === SCEN[0] || sc === SCEN[1]) && want(sc.name + ' · ' + opt.label)) jobs.push([sc.name + ' · ' + opt.label, () => run(browser, sc, opt)]);
  const extra = [['tune away and back, outside pause, power off and on', () => handling(browser)], ['paused while loading at lock time, restarted', () => lockWhileLoading(browser)], ['paused while loading at lock time, restarted · iPhone', () => lockWhileLoading(browser, IPHONE)], ['tuning in starts in step with the schedule', () => tuneInLead(browser)], ['load gap: start points, late loads, the gap', () => gapPlay(browser)], ['a record in parts: no second part when the first won’t load', () => partsPlay(browser)], ['station break in the station’s voice', () => annPlay(browser)], ['station break in the station’s voice · audio=direct', () => annPlay(browser, false, 'audio=direct')], ['station break in the station’s voice: a recording that won’t load', () => annPlay(browser, true)], ['legal ID at the top of the hour', () => annPlay(browser, false, '', 'id')], ['a file reported ended early is loaded again, once', () => falseEnd(browser)], ['preset banks: press, hold, keys, reload', () => presetBanks(browser)], ['preset saved over another: Undo and Ctrl+Z', () => presetUndo(browser)], ['one pointer, power first: a key with the set off, the band switch', () => onePointer(browser)], ['presets: Reset, Share, and a bank from a link', () => bankTools(browser)], ['the Archive out of reach: said so, then cleared', () => archiveOutage(browser)], ['the Archive out of reach for a minute: please stand by, again three minutes on', () => standbyPlay(browser)], ['a stalled first request: asked again after 6 s, then played', () => stallRetry(browser)], ['a server that ignores ranges: three seeks, then on from where it is', () => seekIgnored(browser)], ['labels: tab title, tuning knob value, station rows, lock screen', () => labelsCheck(browser)], ['the card names the license and links it: a Free Form track', () => licenseCard(browser)], ['report link: what is playing when pressed', () => reportLink(browser)], ['promo: an opener and its line, joined into one break', () => promoJoin(browser)], ['promo: one that doesn’t fit what’s left of a late break gives way, and says so', () => promoGiveWay(browser)],
    ['introduction: a show from another town, by its town and year; a sweeper when it isn’t ready', () => introPlay(browser)], ['news: each newscast between its open and close, WEMP News’ timed for the half hour', () => newsJoin(browser)],
    ["the weather: a station's report after a show, with the screen locked, and Mission Control's between its tones", () => weatherPlay(browser)], ["the weather: a record that ran over, then the station's report from its first word to its last", () => weatherPlay(browser, true)],
    ['levels: skip point and gain', () => levelsPlay(browser)], ['levels: skip point and gain · direct audio', () => levelsPlay(browser, 'audio=direct')], ['limiter: the gain with it and without', () => limiterPlay(browser)], ['limiter: the gain with it and without · limiter=0', () => limiterPlay(browser, 'limiter=0')], ['limiter: the gain with it and without · audio=direct', () => limiterPlay(browser, 'audio=direct')], ["limiter: its settings in this browser's limiter", () => limiterSettings(browser)], ['preview: the banner and the limiter switch', () => previewPlay(browser)],
    ['Mission Control: a tape stops for the legal ID between the Quindar tones', () => feedPlay(browser)],
    ['soft legal ID read over a concert at the top of the hour', () => softPlay(browser)], ['soft legal ID read over a concert at the top of the hour · iPhone', () => softPlay(browser, IPHONE)],
    ['soft legal ID read over a concert at the top of the hour: tuned in after :00, then away', () => softPlay(browser, null, true)], ['soft legal ID read over a concert at the top of the hour: tuned in after :00, then away · iPhone', () => softPlay(browser, IPHONE, true)],
    ['emergency alert over a record: from its first word to its last', () => alertPlay(browser)], ['emergency alert over a record: from its first word to its last · iPhone', () => alertPlay(browser, IPHONE)],
    ['emergency alert over a record: tuned in partway, then away', () => alertPlay(browser, null, 'late')], ['emergency alert over a record: tuned in partway, then away · iPhone', () => alertPlay(browser, IPHONE, 'late')],
    ['emergency alert over a record: its recording won’t load', () => alertPlay(browser, null, 'gone')], ['emergency alert over a record: its recording won’t load · iPhone', () => alertPlay(browser, IPHONE, 'gone')],
    ['emergency alert over a record: its recording isn’t through at its time', () => alertPlay(browser, null, 'long')], ['emergency alert over a record: its recording isn’t through at its time · iPhone', () => alertPlay(browser, IPHONE, 'long')],
    ['the Jukebox: its records arrive after the page, then WJBX plays from them', () => jukeboxPlay(browser)],
    ["the Jukebox: its week's records fail six times, past the four tries it used to give up after, then come", () => crateRetry(browser)],
    ['the Jukebox: back in view or back online, the page asks for its records again at once', () => crateWake(browser)],
    ["the page's own failures go into its debug log: thrown, rejected, and one over and over", () => crashLog(browser)],
    ["saved settings damaged: the page starts as if they weren't there, and plays on", () => savedDamaged(browser)],
    ["a record's title holds markup and <!--<script: the page plays it and shows the title as written", () => markupTitle(browser)],
    ['the content policy: injected markup runs no script, and nothing loads from elsewhere', () => policyRefuses(browser)],
    ['the poster: drawn live with a graphics chip, printed beforehand without one', () => posterWays(browser)],
    ['an idle page restyles a few times a second, not every frame', () => idleRestyle(browser)],
    ['a newer build: loaded at once with the radio off, and on power-off while playing', () => newBuild(browser)],
    ["the fade's level, worked out, agrees with the gain's own", () => fadeModel(browser)],
    ["the page's weeks: each file asked for once, by the head, and the radio starts from them", () => weeksLoad(browser)],
    ["the page's weeks fail twice: it says it's waiting, asks again 2 and 10 s on, then starts", () => weeksRetry(browser)],
    ['a page whose weeks are gone, with a newer build out: it loads that once, not over and over', () => weeksStale(browser)],
    ['a later week: asked for when the Radio Log or the clock needs it, not as the page starts, and a new station with it', () => weeksLater(browser)],
    ["the Radio Log: a week not drafted yet isn't listed, and its days say when it will be", () => radioLogUndrafted(browser)],
    ["a station's file late: the radio starts with the others, and it comes on the dial when its file is in", () => partsLate(browser)],
    ['a story in parts: the dial and the Radio Log name the story, the card the story and its part', () => storyInParts(browser)],
    ["a record in parts: the card and the dial's row give the side", () => recordSides(browser)],
    ['Mission Control: a tape jumps over its dead air', () => feedJump(browser)],
    ["a whole show of 840's: to its last second", () => wholePlay(browser, 'show')], ["a whole show of 840's: to its last second · iPhone", () => wholePlay(browser, 'show', IPHONE)],
    ['a recording with no quiet after it: to its last second', () => wholePlay(browser, 'rec')], ['a recording with no quiet after it: to its last second · iPhone', () => wholePlay(browser, 'rec', IPHONE)],
    ['a recording with no quiet after it, the screen locked · iPhone', () => wholePlay(browser, 'locked', IPHONE)], ['a recording with no quiet after it, tuned in to partway', () => wholePlay(browser, 'partway')], ['a recording with no quiet after it, tuned in to partway, the screen locked · iPhone', () => wholePlay(browser, 'partway, locked', IPHONE)],
    ['a stretch of a tape: loaded ahead by its bytes', () => bytesPlay(browser)], ['a stretch of a tape: loaded ahead by its bytes · iPhone', () => bytesPlay(browser, IPHONE)],
    ['a stretch of a tape, tuned in to as it ends', () => bytesEnding(browser)], ['a stretch of a tape, tuned in to partway, on a slow line', () => bytesTuneIn(browser, 'slow')], ['a stretch of a tape, tuned in to partway, from a server that ignores ranges', () => bytesTuneIn(browser, 'whole')], ['a stretch of a tape, tuned in to partway, its bytes refused', () => bytesTuneIn(browser, 'gone')], ['a stretch of a tape, tuned in to partway, its sound refused twice', () => bytesTuneIn(browser, 'twice')],
    ['sleep timer: at night it fades and turns the radio off; a touch keeps it on; Always, Off, the setting kept', () => sleepTimer(browser)],
    ['clock sync, server 90 s', () => clockSync(browser, 90000)], ['clock sync, server -45 s', () => clockSync(browser, -45000)], ['clock sync, server 0.8 s', () => clockSync(browser, 800)], ['clock sync, server 0.8 s from the device, slow round trip', () => clockSync(browser, 800, 4000)]];
  if (!process.argv.includes('--old')) for (const [n, f] of extra) if (want(n)) jobs.push([n, f]);
  // A check that stops on an error (a page too broken for one of its steps) or runs past ten minutes fails, and the
  // rest go on: before, it left the run waiting for good.
  const go = ([n, f]) => {
    let t;
    const late = new Promise((ok) => { t = setTimeout(ok, 600000, { name: n, ok: false, problems: ['still running after ten minutes'], log: '' }); });
    return Promise.race([f(), late]).catch((e) => ({ name: n, ok: false, problems: ['the check stopped: ' + String((e && e.message) || e).split('\n')[0]], log: '' })).finally(() => clearTimeout(t));
  };
  // A few checks at a time: they keep real time, and a crowded machine makes players start late.
  const results = new Array(jobs.length); let next = 0;
  await Promise.all(Array.from({ length: Math.min(+process.env.ND_PAR || 6, jobs.length) }, async () => { while (next < jobs.length) { const k = next++; results[k] = await go(jobs[k]); } }));
  // A check that failed runs once more, alone (above): the second run must pass on its own.
  let again = 0;
  for (let k = 0; k < jobs.length; k++) {
    if (results[k].ok) continue;
    const r2 = await go(jobs[k]); again++;
    results[k] = r2.ok ? { ...r2, name: r2.name + ' · passed on its second run, alone', first: results[k].problems }
      : { ...results[k], problems: [...results[k].problems, 'and again, run alone:', ...r2.problems.map((x) => '  ' + x)], log: r2.log || results[k].log };
  }
  await browser.close();
  let fail = 0, known = 0;
  for (const r of results) {
    const why = knownWhy(r.name);
    if (!r.ok && why) known++; else if (!r.ok) fail++;
    console.log(`${r.ok ? 'PASS' : why ? 'KNOWN' : 'FAIL'}  ${r.name}${why ? (r.ok ? ` (listed as known to fail in ${ENGINE}, and passed this time)` : ` (in ${ENGINE}: ${why})`) : ''}`);
    for (const p of r.first || []) console.log('      first run: ' + p);
    for (const p of r.problems) console.log('      ' + p);
    for (const p of r.known || []) console.log('      ' + p);
    if ((process.env.ND_LOG || !r.ok) && r.log) console.log(r.log.split('\n').slice(process.env.ND_LOG ? 0 : -20).map((l) => '      | ' + l).join('\n'));
  }
  const twice = results.filter((r) => r.first).length, steps = results.filter((r) => r.known && r.known.length).length;
  console.log((fail ? `${fail} of ${results.length} playback checks failed` : `all ${results.length - known} playback checks passed`) + (known ? `, and ${known} known not to pass in ${ENGINE}` : '') + (steps ? `; ${steps} passed but for a step known not to pass in ${ENGINE}` : '') + (again ? `; ${again} ran a second time, ${twice} passing then` : ''));
  process.exitCode = fail ? 1 : 0;
})().catch((e) => { console.error(e); process.exit(1); });
