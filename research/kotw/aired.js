// SPDX-License-Identifier: MPL-2.0
// 840 as a listener gets it: the page as published, the real Archive and a real browser. Matt found KOTW's first clips
// wrong by ear (23 Dec 2026), some of them because a browser doesn't put a second of an MP3 where a measurement does, so
// a new page of clips is checked this way before he's asked to hear it. Run it once the preview it's on is published:
// library-survey.yml's parts aired_1 (Chrome), aired_2 (Firefox), aired_3 (WebKit, Safari's engine, on a Mac) and aired_4
// (WebKit on Linux, which plays through other code).
//
//   node research/kotw/aired.js chromium|firefox|webkit [https://needleanddial.com/preview/dial-840/] [--clips wemp]
//
// --clips wemp: WEMP's page of clips instead of KOTW's, and the radio's WEMP alone (the parts aired_5 to aired_8).
// - The page of clips (listen/kotw.html): each half of every clip comes by its bytes, is as long as it should be, has
//   sound in it and plays; and Play goes from one to the next by itself.
// - The radio, a few moments of the next days of each of 840's two stations: a show's return from a break, a stretch tuned
//   in to partway and a stretch's end, each on the schedule and played by its bytes.
// It says what it finds of each, and fails if one is wrong.
'use strict';
const fs = require('fs'), path = require('path'), pw = require('playwright-core');
const ARGS = process.argv.slice(2), CLIPS = ARGS.includes('--clips') ? ARGS.splice(ARGS.indexOf('--clips'), 2)[1] : 'kotw'; // whose page of clips
const RADIO = CLIPS === 'kotw' ? [['kotw', 4], ['wemp', 2]] : [[CLIPS, 6]]; // and of which stations how many moments of each kind
const [engine = 'chromium', SITE = 'https://needleanddial.com/preview/dial-840/'] = ARGS;
const LAUNCH = { chromium: { args: ['--autoplay-policy=no-user-gesture-required'] }, firefox: { firefoxUserPrefs: { 'media.autoplay.default': 0 } }, webkit: {} };
const LOADING = fs.readFileSync(path.join(__dirname, '../../src/page/08-bytes.js'), 'utf8').split("// ---- the radio's own part")[0]; // the page of clips' own
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
const wrong = [];
const say = (good, line) => { console.log(`${good ? 'ok  ' : 'FAIL'} ${line}`); if (!good) wrong.push(line); };

// Every half of every clip, four at a time, with the loading the page has. Runs in the page.
const HALVES = `(async () => {
  ${LOADING}
  const S = JSON.parse(document.getElementById('data').textContent), out = [], wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const jobs = S.flatMap((x) => [[x, x.a, x.p, 'stop'], [x, x.b, x.q, 'return']]).filter((j) => j[1]);
  const one = async ([x, [from, to], by, which]) => {
    const r = { what: x.n + ', ' + x.w + ', ' + which }; out.push(r);
    try {
      const L = loadBytes(x.u, by, from, to), t0 = performance.now();
      while (!L.done) { if (!tendBytes(L) || performance.now() - t0 > 60000) throw new Error('its bytes: ' + (L.failed || 'not here after a minute')); await wait(200); }
      const c = cutBytes(L, from, to); if (!c) throw new Error('no sound found in its bytes');
      Object.assign(r, { took: performance.now() - t0, off: Math.max(Math.abs(c.from - from), Math.abs(c.to - to)), secs: c.to - c.from });
      const a = new Audio(c.url); a.muted = true;
      await a.play(); await wait(700); r.at = a.currentTime; a.pause();
      try {
        const p = frameAt(L, from).p, q = frameAt(L, to).p, d = await new OfflineAudioContext(1, 44100, 44100).decodeAudioData(L.buf.slice(p, q).buffer), v = d.getChannelData(0);
        let e = 0; for (const s of v) e += s * s; Object.assign(r, { long: d.duration, db: 10 * Math.log10(e / v.length + 1e-12) });
      } catch (e) { r.long = r.db = null; } // this browser won't decode it apart from a player
      URL.revokeObjectURL(c.url);
    } catch (e) { r.error = e.message || String(e); }
  };
  await Promise.all([0, 1, 2, 3].map(async () => { for (let j; (j = jobs.shift());) await one(j); }));
  return out;
})()`;
async function clips(browser) {
  const page = await browser.newPage();
  await page.goto(new URL(`listen/${CLIPS}.html`, SITE).href, { waitUntil: 'load' });
  const all = await page.evaluate(HALVES), bad = all.filter((r) => r.error || !(r.off < 0.03) || !(r.at > 0.15) || (r.db != null && (r.db < -55 || Math.abs(r.long - r.secs) > 0.12)));
  for (const r of bad) console.log('     ', JSON.stringify(r));
  const took = all.map((r) => r.took || 0).sort((x, y) => x - y);
  say(all.length > 0 && !bad.length, `the page of clips: ${all.length - bad.length} of its ${all.length} halves come, last as long as they should, have sound in them and play; half of them were here within ${(took[took.length >> 1] / 1000).toFixed(1)} s, the slowest in ${(took[took.length - 1] / 1000).toFixed(1)}`);
  // Play, once: the first clip's halves, then the next clip's, without another press
  await page.reload({ waitUntil: 'load' });
  await page.evaluate(() => { window.heard = []; const a = document.getElementById('a'); a.addEventListener('playing', () => { if (window.heard[window.heard.length - 1] !== a.src) window.heard.push(a.src); }); });
  await page.click('button:text-is("Play")');
  await sleep(50000);
  const heard = await page.evaluate(() => window.heard);
  say(heard.length >= 3 && heard.every((u) => u.startsWith('blob:')), `the page of clips: one press of Play had ${heard.length} halves on in 50 s`);
  await page.close();
}

// The page at a moment, its clock set to it (?debug=1&at=), once the station (key) has its week; before: what to run in it
// ahead of its own script.
async function radio(browser, at, { site = SITE, before = null, key = 'kotw' } = {}) {
  const ctx = await browser.newContext(), page = await ctx.newPage(); if (before) await page.addInitScript(before); page.on('pageerror', (e) => say(false, 'an error in the page: ' + e.message));
  await page.goto(`${site}?debug=1&at=${new Date(at * 1000).toISOString()}`, { waitUntil: 'load' });
  await page.waitForFunction(([key, t]) => { try { return !!window.SKY.SCH.at(window.SKY.STATIONS.find((S) => S.key === key), t); } catch (e) { return false; } }, [key, at], { timeout: 30000 });
  return { page, close: () => ctx.close() };
}
// What to look at: of the station's stretches from now on in the week, a few returns from a break, a few long enough to be
// tuned in to partway, and a few ends that a break follows; and so many (whole) of the short shows played whole, for how
// each is over. Only while the station has the frequency (on): a stretch runs on in its own week after 840 has gone to the
// other station at a sunrise or a sunset, and what's heard then is the other's.
const pick = ({ key, now, many, whole = 0 }) => {
  const { SCH, STATIONS, holds } = window.SKY, S = STATIONS.find((x) => x.key === key), c = SCH.at(S, now), all = [], short = [], on = (a, b) => holds(S, a) && holds(S, b); let t = c.start - c.segs.slice(0, c.i).reduce((s, g) => s + g.d, 0);
  c.segs.forEach((g, i) => { if (g.by && t > now + 60) all.push({ key, t, d: g.d, lead: g.lead || 0, skip: g.skip, out: g.out, f: g.f, by: g.by, back: g.skip > 1 && i > 0 && c.segs[i - 1].k !== 'prog', ends: !!c.segs[i + 1] && c.segs[i + 1].k !== 'prog' }); if (g.rng && !g.by && !g.skip && g.d < 160 && t > now + 60) short.push({ key, t, d: g.d, lead: g.lead || 0, skip: 0, out: g.out, f: g.f }); t += g.d; });
  const some = (list, what, n = Math.min(many, list.length)) => Array.from({ length: n }, (_, k) => ({ ...list[Math.floor((k + 0.5) * list.length / n)], what }));
  const back = all.filter((x) => x.back && on(x.t - 25, x.t + 20)), long = all.filter((x) => x.d > 240 && on(x.t + 90, x.t + 120)), ends = all.filter((x) => x.ends && x.d > 60 && on(x.t + x.d - 25, x.t + x.d + 5)), over = short.filter((x) => on(x.t - 5, x.t + x.d + 5));
  return [...some(back, 'return'), ...some(long, 'partway'), ...some(ends, 'end'), ...some(over, 'over', Math.min(whole, over.length))];
};
const state = () => {
  const K = window.SKY, A = K.A, now = (Date.now() + K.clock.shift) / 1000;
  return { now, kind: A.kind, piece: A.piece && { from: A.piece.from, to: A.piece.to, at: A.piece.at, last: A.piece.last }, here: A.el.currentTime + (A.off || 0), want: now - A.t0, paused: A.el.paused, src: A.src, faded: A.lastFade || null };
};
async function moment(browser, x) {
  const from = { return: x.t - 25, partway: x.t + 90, end: x.t + x.d - 25 }[x.what], { page, close } = await radio(browser, from);
  const until = async (t) => { const now = await page.evaluate(() => (Date.now() + window.SKY.clock.shift) / 1000); await sleep(Math.max(0, t - now) * 1000); };
  const day = new Date(x.t * 1000).toLocaleString('en-US', { timeZone: 'America/Chicago', weekday: 'short', hour: 'numeric', minute: '2-digit' }), what = `${x.key} ${day}, ${x.what}, ${x.f}`;
  try {
    await page.click('#power');
    await page.evaluate(() => window.SKY.sweepTo('AM', 840, 1));
    const name = encodeURIComponent(x.f.split('/').pop()), ours = (s) => decodeURIComponent(s.src).endsWith(decodeURIComponent(name));
    if (x.what === 'end') await page.evaluate(() => { const A = window.SKY.A; window.out = []; A.el.addEventListener('ended', () => window.out.push({ src: A.src, at: A.piece ? A.piece.to : A.el.currentTime }), true); }); // where a file ran out
    if (x.what === 'return') await until(x.t + x.lead + 6); else await sleep(18000);
    const p = await page.evaluate(state), off = p.here - p.want;
    let good = p.kind === 'media' && !!p.piece && !p.paused && ours(p) && Math.abs(off) < 2 && (x.what !== 'return' || Math.abs(p.piece.at - x.skip) < 0.03), line = `${what}: ${p.kind}${p.piece ? `, by its bytes from ${p.piece.at.toFixed(2)} s` : ', not by its bytes'}, ${off.toFixed(1)} s from the schedule`;
    if (x.what === 'end') {
      await until(x.t + x.d + 1.5);
      // The last it was heard: faded out by the page, or run out, where the page had no moment to in its last 0.6 s
      const q = await page.evaluate(state), ran = (await page.evaluate(() => window.out)).filter(ours).pop(), faded = q.faded && ours(q.faded) ? q.faded : null, stop = (faded || ran || { at: NaN }).at - x.out;
      good = good && !(q.kind === 'media' && ours(q)) && Math.abs(stop) < 0.15; line += `; ${faded ? 'faded' : 'ran out'} ${stop.toFixed(2)} s from its last second, then ${q.kind}`;
    }
    say(good, line);
    if (!good) { console.log('     ', JSON.stringify(p)); console.log((await page.evaluate(() => window.SKY.log())).split('\n').slice(-25).map((l) => '      ' + l).join('\n')); }
  } catch (e) { say(false, `${what}: ${e.message.split('\n')[0]}`); }
  await close();
}

if (require.main !== module) module.exports = { radio, pick }; // for played.js, which records it
else (async () => {
  const browser = await pw[engine].launch(LAUNCH[engine]);
  console.log(engine, browser.version(), SITE);
  const now = Date.now() / 1000, { page, close } = await radio(browser, now), jobs = [];
  for (const [key, many] of RADIO) jobs.push(...await page.evaluate(pick, { key, now, many }));
  await close();
  await Promise.all([clips(browser), ...[0, 1, 2].map(async () => { for (let j; (j = jobs.shift());) await moment(browser, j); })]);
  await browser.close();
  console.log(wrong.length ? `${wrong.length} WRONG` : 'all as it should be');
  process.exit(wrong.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
