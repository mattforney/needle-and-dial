// SPDX-License-Identifier: MPL-2.0
// KOTW's drafted weeks played through the schedule engine: what tools/kotw_week.py laid out is what 840 airs.
//
// The drafter works out, second by second, where each show stops for KOTW's news, weather and commercials; the engine
// (src/engine/06-talk.js) puts the breaks between. This plays each week with news of made-up lengths for every day, as
// long as its slots allow or a little less, and holds what airs to the draft:
//   - the week is whole, each segment after the last;
//   - every stretch of a show sounds at the second the draft gives it, and stops where the draft stops it (a ball game
//     stops for the legal ID alone; sign-on joins a show in progress), within the bytes it's loaded by, where it has them;
//   - the break before a show from another town introduces it, by its town and the year it aired;
//   - KOTW News airs once at each of its times the sun is up for, or up to eight minutes later where that's the show's next
//     break (LATE), Monday to Friday, but for one in a game;
//   - no stretch of a day goes more than QUIET seconds on the interval signal, what the breaks have when nothing fits.
//
//   node tools/test_kotw_air.js [CATALOG [MONDAY ...]]
//
// CATALOG is catalog/kotw.json and the weeks all of its weeks, unless named. tools/test_kotw_week.py runs it on days it
// drafts, so it has something to play before KOTW has a week of its own.
'use strict';
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..');
const { parseCatalog, buildStation, weekStart, weekLen, weekOf, HOUR, DAY, centralOffset, applyLevels, applyGap, withBreak, SKELETON } = require(path.join(ROOT, 'src', 'engine.js'));
const GAP = 2, PB = 12, QUIET = 45, LATE = 480, MARK = 30; // MARK: seconds between two of a stretch's marks (tools/mp3_marks.py)
const TIMES = ['06:45', '07:45', '08:45', '12:15', '16:00', '17:00']; // KOTW News (Matt's calls of 11 Dec 2026)
let fail = 0;
const bad = (m) => { fail++; if (fail <= 30) console.log('FAIL', m); };

const cat = JSON.parse(fs.readFileSync(process.argv[2] || path.join(ROOT, 'catalog', 'kotw.json'), 'utf8'));
const table = JSON.parse(fs.readFileSync(path.join(ROOT, 'src', 'stations.json'), 'utf8')), line = (table.stations || table).find((s) => s.key === 'kotw');
const S = Object.assign({ news: 'kotwnews', newsAt: TIMES }, line);
const mondays = process.argv.length > 3 ? process.argv.slice(3) : Object.keys(cat.weeks || {}).sort();
let pieces = 0, newscasts = 0, longest = 0, introduced = 0;
for (const monday of mondays) {
  const week = weekOf(monday), base = weekStart(week), L = weekLen(week), slots = cat.weeks[monday];
  const central = (x) => new Date((base + x + centralOffset(base + x) * 60) * 1000), dayOf = (x) => central(x).toISOString().slice(0, 10);
  const clock = (x) => `${central(x).toUTCString().slice(0, 3)} ${central(x).toISOString().slice(11, 19)}`;
  const news = {};
  for (let i = -1; i < 9; i++) { // made-up newscasts, up to their slots' lengths: 2:00, 3:00 and 1:00
    const d = new Date((base + i * DAY + 12 * HOUR) * 1000), secs = (most, k) => (most - ((i + 3) * k) % 120 / 10).toFixed(1);
    news[d.toISOString().slice(0, 10)] = { src: '1999-01-01', p: Object.assign({ 'nnd-top': `n.mp3|50|${secs(120, 7919)}`, [`${S.news}-wx`]: `w.mp3|50|${secs(60, 104729)}` }, d.getUTCDay() % 6 ? { [`${S.news}-day`]: `d.mp3|50|${secs(180, 1299709)}` } : {}) };
  }
  const C = Object.assign({ ads: { e: [] } }, SKELETON, { kotw: { k: cat.k, sh: cat.sh, sl: slots, fl: cat.fl, so: cat.so, sf: cat.sf }, news: { d: news } });
  const segs = buildStation(S, week, withBreak(applyGap(applyLevels(parseCatalog(C), {}), GAP), PB));
  let t = 0;
  for (const g of segs) { if (g.s !== t || !(g.d > 0)) { bad(`${clock(g.s)}: a segment where the last ended at ${clock(t)}`); break; } t = g.s + g.d; }
  if (t !== L) bad(`the week of ${monday} ends at ${t} s, not ${L}`);
  const plays = segs.filter((g) => g.k === 'prog'), games = [];
  for (const g of plays) if (g.by && !(g.by[0] * MARK <= Math.max(0, g.skip - 0.15) && (g.by[0] + (g.by[2] < 0 ? -g.by[2] : g.by.length - 2)) * MARK > g.out - MARK)) bad(`${clock(g.s)}: ${g.skip} to ${g.out} s of ${g.f}, past the bytes it has: ${g.by}`);
  for (const s of slots) {
    const show = cat.sh[s.sh] || {};
    if (show.nn) games.push([s.a, s.e]);
    for (const p of s.p) {
      const [f, , , from, to] = p.e.split('|'), at = s.a + p.due, mine = plays.filter((g) => g.id === p.i && g.f === f), of = `${clock(at)} ${s.sh}`;
      pieces++;
      const same = mine.filter((x) => Math.abs((x.skip || 0) - from) < 0.05), late = mine.find((x) => x.joined && Math.abs(x.skip - from - (x.s + (x.lead || 0) - at)) < 2); // where it had got to
      const g = same.find((x) => x.s + (x.lead || 0) === at) || same[0];
      if (!g && !late) { bad(`${of}: not played`); continue; }
      if (g && g.s + (g.lead || 0) !== at) bad(`${of}: sounds at ${clock(g.s + (g.lead || 0))}`);
      if (!show.nn && Math.abs((g || late).out - to) > 0.05) bad(`${of}: stops at ${(g || late).out} s of its recording, not ${to}`);
    }
    const first = segs.findIndex((g) => g.k === 'prog' && g.id === s.p[0].i && g.s + g.d > s.a && g.s < s.e), liner = segs[first - 1] || {}; // the break its first sound follows
    const said = JSON.stringify(liner.fr || null), want = JSON.stringify(show.fr ? [show.fr, (s.dt || '').slice(0, 4), show.af || ''] : null);
    if (liner.k !== 'imaging' || said !== want) bad(`${clock(s.a)} ${s.sh}: introduced as ${said} (${liner.k}), not ${want}`);
    introduced += show.fr ? 1 : 0;
  }
  const own = segs.filter((g) => g.k === 'news' && g.nw === `${S.news}-day`).map((g) => g.s);
  for (let i = 0; i < 7; i++) {
    const noon = i * DAY + 13 * HOUR, day = segs.filter((g) => g.k !== 'off' && dayOf(g.s) === dayOf(noon)); // by its noon: a day the clocks change on has done so
    if (central(noon).getUTCDay() % 6 === 0 || !day.length) continue;
    const zero = noon - (central(noon).getTime() / 1000) % DAY, last = day[day.length - 1];
    for (const x of TIMES) {
      const at = zero + (+x.slice(0, 2) * 60 + +x.slice(3)) * 60;
      if (at < day[0].s + 120 || at + 200 > last.s || games.some(([p, q]) => at >= p && at < q)) continue;
      const n = own.filter((s) => s >= at && s <= at + LATE).length;
      if (n !== 1) bad(`${clock(at)}: KOTW News airs ${n} times`);
      newscasts += n;
    }
  }
  let run = 0;
  for (const g of segs) {
    run = g.k === 'interval' ? run + g.d : 0;
    longest = Math.max(longest, run);
    if (run > QUIET) bad(`${clock(g.s)}: ${run} s of the interval signal`);
  }
}
console.log(fail ? `${fail} failures` : mondays.length ? `KOTW on the air: ${mondays.length} week${mondays.length > 1 ? 's' : ''}, ${pieces} stretches of its shows each at its second, ${introduced} of its programs introduced, ${newscasts} newscasts, at most ${longest} s of the interval signal at once: all held` : 'KOTW on the air: no week is drafted yet');
process.exit(fail ? 1 : 0);
