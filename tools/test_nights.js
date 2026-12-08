// Program blocks in the engine (src/engine.js nightTargets): every episode a block week's snapshot gives a station's
// nights and marathons is placed, in its window (or no later than the latest a crowded night may run), a fixed one on
// its mark, and once: the rotation doesn't play it again that week; and the rotation leaves no dead air round them.
// The Gramophone's Sunday-morning hour holds its sacred records alone, and they play nowhere else; Story Hour's children's
// hour has only children's poems between its stories.
// Run by tools/test_blocks.py, which writes the week's snapshot:
//
//   node tools/test_nights.js SNAPSHOT.json     ({from, brk, gap, catalog, levels})
'use strict';
const fs = require('fs');
const api = require('../src/engine.js');

const snap = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const monday = snap.from;
const [S0] = api.loadSnapshots([{ from: monday, gap: snap.gap, brk: snap.brk, catalog: snap.catalog, levels: snap.levels }]);
const P = S0.P, w = S0.week, ws = api.weekStart(w);
const dayOf = (s) => ({ Mon: 0, Tue: 1, Wed: 2, Thu: 3, Fri: 4, Sat: 5, Sun: 6 })[new Date((ws + s) * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short' })];
let fail = 0;
const twice = [];
const bad = (m) => { fail++; if (fail <= 40) console.log('FAIL', m); };
for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'storytime']) {
  const S = api.STATIONS.find((x) => x.key === key), nights = P['night_' + key] || [];
  if (!nights.length) { bad(`${key}: no nights in the week of ${monday}`); continue; }
  const segs = api.buildStation(S, w, P);
  const at = new Map();
  for (const g of segs) if (g.k === 'prog' && g.pi === 0) { const k = g.id + '/' + g.f; at.set(k, (at.get(k) || []).concat([g])); }
  const day = (s) => ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][dayOf(s)] + ' ' + new Date((ws + s) * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hour12: false });
  // no dead air: the rotation fills round the nights' exact times (over a minute of interval signal is a gap no fill took)
  for (const g of segs) if (g.k === 'interval' && g.d > 60) bad(`${key} ${monday}: ${Math.round(g.d)} s of interval signal at ${day(g.s)}`);
  for (const nt of nights) {
    for (const it of nt.items) {
      const all = at.get(it.id + '/' + it.f) || [], g = all.find((x) => x.gr && x.s >= nt.a - 60 && x.s <= nt.x);
      if (!g) { bad(`${key} ${monday}: ${it.a} (${it.y || 'undated'}) not placed in ${day(nt.a)} to ${day(nt.x)}` + (all.length ? `; it plays ${all.map((x) => day(x.s)).join(', ')}` : '')); continue; }
      if (it.fx != null && Math.abs(g.s - it.fx) > 60) bad(`${key} ${monday}: ${it.a} (${it.y}) at ${day(g.s)}, not on its mark ${day(it.fx)}`);
      if (all.length > 1) twice.push(`${key}: ${it.a} (${it.y || 'undated'}) at ${all.map((x) => day(x.s)).join(' and ')}`);
    }
  }
}
// The Gramophone's Sunday-morning hour (its blockSongs, in the hours the snapshot names): only its sacred records in
// the hour, none of them outside it, and one version of a title.
{
  const S = api.STATIONS.find((x) => x.key === 'gramophone'), BH = (P.blockHours && P.blockHours.gramophone) || [];
  const sacred = new Set((P.g78_sacred || []).map((x) => x.id + '/' + x.f));
  const when = (s) => new Date((ws + s) * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
  if (sacred.size) {
    if (!BH.length) bad(`gramophone ${monday}: no Sunday-morning hour`);
    for (const [a, e] of BH) if (when(a) !== 'Sun 08:00' || e - a !== 3600) bad(`gramophone ${monday}: its sacred hour is ${when(a)} for ${(e - a) / 60} minutes, not Sunday 8 to 9 AM Eastern`);
    let n = 0;
    const marks = new Map((P.g78_sacred || []).filter((x) => x.g).map((x) => [x.id + '/' + x.f, x.g])), heard = new Set();
    for (const g of api.buildStation(S, w, P)) {
      if (g.k !== 'music') continue;
      const key = g.id + '/' + g.f, inHour = BH.some(([a, e]) => g.s >= a && g.s < e);
      if (inHour) { n++; if (!sacred.has(key)) bad(`gramophone ${monday}: ${g.t} in the sacred hour, not one of its sacred records`); }
      else if (sacred.has(key)) bad(`gramophone ${monday}: the sacred record ${g.t} at ${when(g.s)}, outside its hour`);
      // a title's versions (Matt's call of 7 Dec): one a week
      if (marks.has(key)) { if (heard.has(marks.get(key))) bad(`gramophone ${monday}: two versions of ${g.t} in a week`); heard.add(marks.get(key)); }
    }
    if (BH.length && n < 10) bad(`gramophone ${monday}: ${n} records in its Sunday-morning hour`);
  }
}
// Story Hour's children's hour (Matt's call of 7 Dec 2026): between its stories only the poems the catalog lists as
// children's (pk), and some of them.
const kidsLine = (() => {
  const S = api.STATIONS.find((x) => x.key === 'storytime'), kids = P.kidPoems || new Set();
  const nights = (P.night_storytime || []).filter((nt) => nt.g === 'kids');
  const when = (s) => new Date((ws + s) * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
  if (!kids.size) bad('storytime: no children\'s poems in the catalog (its pk)');
  if (!nights.length) bad(`storytime ${monday}: no children's hour`);
  let n = 0;
  const heard = new Set();
  for (const g of api.buildStation(S, w, P)) {
    if (g.k !== 'poem' || !nights.some((nt) => g.s >= nt.a && g.s < nt.x)) continue;
    n++; heard.add(g.id + '/' + g.f);
    if (!kids.has(g.id + '/' + g.f)) bad(`storytime ${monday}: ${g.t} (${g.a}) at ${when(g.s)}, in the children's hour but not a children's poem`);
  }
  if (nights.length && !n) bad(`storytime ${monday}: no poems in its children's hours`);
  return `; ${n} poems in the children's hours, ${heard.size} different, all children's`;
})();
for (const t of twice) bad('plays twice in the week: ' + t);
if (fail) { console.log(`${fail} problems`); process.exit(1); }
console.log(`nights ${monday}: every episode placed on its night${kidsLine}`);
