// SPDX-License-Identifier: MPL-2.0
// Program blocks in the engine (src/engine.js nightTargets): every episode a block week's snapshot gives a station's
// nights and marathons is placed, in its window (or no later than the latest a crowded night may run), a fixed one on
// its mark, and once: the rotation doesn't play it again that week; and the rotation leaves no dead air round them.
// The Gramophone's Sunday-morning hour holds its sacred records alone, and they play nowhere else; Story Hour's children's
// hour has only children's poems between its stories. And every station's schedule ends when its week does: a Sunday
// night that ran past midnight would have failed the schedule checks from 28 Dec 2026, and in the weeks of 1, 8 and 22
// March 2027 (audit O16 and T15, 21 Dec 2026).
// Run by tools/test_blocks.py, which writes a year of weeks:
//
//   node tools/test_nights.js WEEK.json ...     (each {from, brk, gap, catalog}; the levels are catalog/levels.json's)
'use strict';
const fs = require('fs');
const api = require('../src/engine.js');

const LV = JSON.parse(fs.readFileSync(__dirname + '/../catalog/levels.json', 'utf8')).items;
let fail = 0, kidsPoems = 0;
const bad = (m) => { fail++; if (fail <= 40) console.log('FAIL', m); };

function checkWeek(snap) {
  const monday = snap.from;
  const [S0] = api.loadSnapshots([{ from: monday, gap: snap.gap, brk: snap.brk, catalog: snap.catalog, levels: LV }]);
  const P = S0.P, w = S0.week, ws = api.weekStart(w), L = api.weekLen(w);
  const when = (s) => new Date((ws + s) * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
  const segsOf = new Map(api.STATIONS.map((S) => [S.key, api.buildStation(S, w, P)]));
  const twice = [];
  for (const [key, segs] of segsOf) {
    const last = segs[segs.length - 1], over = last.s + last.d - L;
    if (Math.abs(over) > 1e-6) bad(`${key} ${monday}: its schedule ends ${Math.abs(over).toFixed(1)} s ${over > 0 ? 'after' : 'before'} its week does`);
  }
  for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'storytime']) {
    const nights = P['night_' + key] || [];
    if (!nights.length) { bad(`${key}: no nights in the week of ${monday}`); continue; }
    const segs = segsOf.get(key), at = new Map();
    for (const g of segs) if (g.k === 'prog' && g.pi === 0) { const k = g.id + '/' + g.f; at.set(k, (at.get(k) || []).concat([g])); }
    // no dead air: the rotation fills round the nights' exact times (over a minute of interval signal is a gap no fill took)
    for (const g of segs) if (g.k === 'interval' && g.d > 60) bad(`${key} ${monday}: ${Math.round(g.d)} s of interval signal at ${when(g.s)}`);
    for (const nt of nights) {
      for (const it of nt.items) {
        const all = at.get(it.id + '/' + it.f) || [], g = all.find((x) => x.gr && x.s >= nt.a - 60 && x.s <= nt.x);
        if (!g) { bad(`${key} ${monday}: ${it.a} (${it.y || 'undated'}) not placed in ${when(nt.a)} to ${when(nt.x)}` + (all.length ? `; it plays ${all.map((x) => when(x.s)).join(', ')}` : '')); continue; }
        if (it.fx != null && Math.abs(g.s - it.fx) > 60) bad(`${key} ${monday}: ${it.a} (${it.y}) at ${when(g.s)}, not on its mark ${when(it.fx)}`);
        if (all.length > 1) twice.push(`${key} ${monday}: ${it.a} (${it.y || 'undated'}) at ${all.map((x) => when(x.s)).join(' and ')}`);
      }
    }
  }
  for (const t of twice) bad('plays twice in the week: ' + t);
  // The Gramophone's Sunday-morning hour (its blockSongs, in the hours the snapshot names): only its sacred records in
  // the hour, none of them outside it, and one version of a title.
  const sacred = new Set((P.g78_sacred || []).map((x) => x.id + '/' + x.f)), BH = (P.blockHours && P.blockHours.gramophone) || [];
  if (sacred.size) {
    if (!BH.length) bad(`gramophone ${monday}: no Sunday-morning hour`);
    for (const [a, e] of BH) if (when(a) !== 'Sun 08:00' || e - a !== 3600) bad(`gramophone ${monday}: its sacred hour is ${when(a)} for ${(e - a) / 60} minutes, not Sunday 8 to 9 AM Eastern`);
    let n = 0;
    const marks = new Map((P.g78_sacred || []).filter((x) => x.g).map((x) => [x.id + '/' + x.f, x.g])), heard = new Set();
    for (const g of segsOf.get('gramophone')) {
      if (g.k !== 'music') continue;
      const key = g.id + '/' + g.f, inHour = BH.some(([a, e]) => g.s >= a && g.s < e);
      if (inHour) { n++; if (!sacred.has(key)) bad(`gramophone ${monday}: ${g.t} in the sacred hour, not one of its sacred records`); }
      else if (sacred.has(key)) bad(`gramophone ${monday}: the sacred record ${g.t} at ${when(g.s)}, outside its hour`);
      // a title's versions (Matt's call of 7 Dec): one a week
      if (marks.has(key)) { if (heard.has(marks.get(key))) bad(`gramophone ${monday}: two versions of ${g.t} in a week`); heard.add(marks.get(key)); }
    }
    if (BH.length && n < 10) bad(`gramophone ${monday}: ${n} records in its Sunday-morning hour`);
  }
  // Story Hour's children's hour (Matt's call of 7 Dec 2026): between its stories only the poems the catalog lists as
  // children's (pk), and some of them.
  const kids = P.kidPoems || new Set(), hours = (P.night_storytime || []).filter((nt) => nt.g === 'kids');
  if (!kids.size) bad(`storytime ${monday}: no children's poems in the catalog (its pk)`);
  if (!hours.length) bad(`storytime ${monday}: no children's hour`);
  let n = 0;
  for (const g of segsOf.get('storytime')) {
    if (g.k !== 'poem' || !hours.some((nt) => g.s >= nt.a && g.s < nt.x)) continue;
    n++;
    if (!kids.has(g.id + '/' + g.f)) bad(`storytime ${monday}: ${g.t} (${g.a}) at ${when(g.s)}, in the children's hour but not a children's poem`);
  }
  if (hours.length && !n) bad(`storytime ${monday}: no poems in its children's hours`);
  kidsPoems += n;
}

const files = process.argv.slice(2);
for (const f of files) checkWeek(JSON.parse(fs.readFileSync(f, 'utf8')));
if (!files.length) bad('no weeks given: node tools/test_nights.js WEEK.json ...');
if (fail) { console.log(`${fail} problems`); process.exit(1); }
console.log(`nights: ${files.length} weeks, every episode placed on its night, every station's week ending on time; ${kidsPoems} poems in the children's hours, all children's`);
