// Program blocks in the engine (src/engine.js nightTargets): every episode a block week's snapshot gives a station's
// nights and marathons is placed, in its window (or no later than the latest a crowded night may run), a fixed one on
// its mark, and once: the rotation doesn't play it again that week; and the rotation leaves no dead air round them.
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
for (const t of twice) bad('plays twice in the week: ' + t);
if (fail) { console.log(`${fail} problems`); process.exit(1); }
console.log(`nights ${monday}: every episode placed on its night`);
