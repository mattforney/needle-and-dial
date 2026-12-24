#!/usr/bin/env node
// SPDX-License-Identifier: MPL-2.0
// Checks of the Christmas and New Year's schedule (catalog/holiday.json; Matt's calls, 1 Dec 2026), by the page's
// engine, on the weeks the holiday covers as tools/snapshot.py would draft them (14, 21 and 28 Dec), and the week
// after it (4 Jan):
//   - holiday programs only on the holiday's days, Christmas ones to 30 Dec and New Year's on the 31st and the 1st
//   - each at most once a day on a station; a few a day before Christmas, the most on Christmas Eve and Day
//   - Christmas fills (78s, poems) between programs from noon on Christmas Eve to the end of Christmas Day
//   - WJBX: its Christmas records only on Christmas Eve and Christmas Day, every one of them each day
//   - Story Hour: A Christmas Carol whole and in order from 6 PM on Christmas Eve
//   - The Taper's Section: a New Year's Eve concert with the track that has midnight in it starting just before, no
//     soft legal ID over it (the band's countdown), the hour's ID in the break after it
//   - KAPO: Apollo 8's Christmas Eve tape at 7:11 PM Eastern on the 24th (6:11 PM Central, when it began in 1968),
//     the missions resuming where they stopped
//   - Rocket: its two Christmas countdown serials (Matt's call, 5 Dec), a chapter a day at their hours, each on the
//     month and day it first aired, two a day while they catch up from 7 Dec, the last on Christmas Eve
//   - every station's weeks whole: segments end to end from Monday 00:00 Eastern to the next
// The days and hours are Eastern time, the schedule's from 7 Dec 2026 (audit C4).
//     node tools/test_holiday.js
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const ROOT = path.join(__dirname, '..');
if (!fs.existsSync(path.join(ROOT, 'catalog', 'holiday.json'))) { console.log('no catalog/holiday.json: nothing to check'); process.exit(0); }

const api = require(path.join(ROOT, 'src', 'engine.js')); // the page's schedule engine (audit M2)
const W = [2, 3, 4, 5, 6]; // the weeks of 7, 14, 21 and 28 Dec 2026 (the countdown serials' from the 7th), and of 4 Jan 2027
const raw = JSON.parse(execFileSync('python3', ['-c', `
import json, sys
sys.path.insert(0, 'tools')
import ndlib
out = []
for k in ${JSON.stringify(W)}:
    cat = ndlib.head_catalog(k)
    out.append({'from': ndlib.week_date(k), 'exclude': ndlib.held(), 'gap': ndlib.GAP, 'brk': ndlib.break_for(k), 'catalog': cat, 'levels': ndlib.catalog_levels(cat)})
json.dump(out, sys.stdout)`], { cwd: ROOT, maxBuffer: 1 << 28 }).toString());
const snaps = api.loadSnapshots(raw), SCH = api.schedulerFor(snaps), H = JSON.parse(fs.readFileSync(path.join(ROOT, 'catalog', 'holiday.json'), 'utf8'));
let fail = 0;
const bad = (m) => { fail++; console.log('FAIL ' + m); };
const ok = (m) => console.log('ok   ' + m);
// Eastern Standard Time, UTC−5: the weeks checked are all in winter, and each starts at Monday 00:00 by it.
const day = (t) => new Date((t - 5 * 3600) * 1000).toISOString().slice(0, 10), clock = (t) => new Date((t - 5 * 3600) * 1000).toISOString().slice(11, 19);
for (const w of W) if (clock(api.weekStart(w)) !== '00:00:00' || new Date((api.weekStart(w) - 5 * 3600) * 1000).getUTCDay() !== 1) bad(`the week of ${api.weekStart(w)} doesn't start at Monday 00:00 Eastern Standard Time`);
const inWin = (d) => d >= H.from && d <= H.to, kindOf = (d) => (d.slice(5) === '12-31' || d.slice(5) === '01-01' ? 'ny' : 'xm');
const S = (key) => api.STATIONS.find((x) => x.key === key);
// every segment of a station in the weeks, with its time
const all = (st) => W.flatMap((w) => SCH.forWeek(st, w).map((g) => Object.assign({}, g, { at: api.weekStart(w) + g.s })));

// Whole weeks, end to end.
for (const st of api.STATIONS) for (const w of W) {
  const segs = SCH.forWeek(st, w);
  let t = 0, broken = null;
  for (const g of segs) { if (Math.abs(g.s - t) > 0.01 || !(g.d > 0)) { broken = `${clock(api.weekStart(w) + g.s)} (${g.k}, ${g.d} s)`; break; } t = g.s + g.d; }
  if (broken || Math.abs(t - api.weekLen(w)) > 0.01) bad(`${st.call} week of ${day(api.weekStart(w))}: segments not end to end at ${broken || 'the end'}`);
}
ok('every station\'s weeks run end to end');

// Holiday programs by station and day.
const PLAN = { whodunit: 'prog', midnight: 'prog', saddle: 'prog', laugh: 'prog', storytime: 'prog', gramophone: 'music', jukebox: 'music', tapers: 'prog', numbers: 'prog' };
const SET = new Set(Object.values(api.HOL_SET).flatMap((rows) => rows.map((r) => r[2]))); // the classics at set times, by item and file
const per = {};
for (const [key, kind] of Object.entries(PLAN)) {
  const st = S(key), days = (per[key] = {});
  for (const g of all(st)) {
    if (!g.hk) continue;
    const start = kind === 'music' ? g.k === 'music' : g.k === 'prog' && !g.pi;
    if (!start) continue;
    const d = day(g.at), r = days[d] || (days[d] = { n: 0, ids: new Set(), dup: [], kinds: new Set(), first: g.at });
    const id = g.id + '/' + g.f;
    if (r.ids.has(id)) r.dup.push(g.t); r.ids.add(id); r.kinds.add(g.hk);
    if (!SET.has(id)) r.n++; // a day's count is its holiday programs beside the classics at set times (checked below)
  }
  for (const [d, r] of Object.entries(days)) {
    if (!inWin(d)) bad(`${st.call} ${d}: ${r.n} holiday programs outside the holiday`);
    if (r.dup.length) bad(`${st.call} ${d}: played twice in a day: ${r.dup.slice(0, 3).join('; ')}`);
    if ([...r.kinds].some((k) => k !== kindOf(d))) bad(`${st.call} ${d}: ${[...r.kinds].join('+')} programs on a ${kindOf(d)} day`);
  }
}
const n = (key, d) => (per[key][d] ? per[key][d].n : 0);
ok('holiday programs only in the holiday, each at most once a day, Christmas ones to the 30th and New Year\'s on the 31st and the 1st');
for (const key of ['whodunit', 'midnight', 'saddle', 'laugh', 'storytime', 'gramophone', 'numbers']) {
  const st = S(key), lim = st.type === 'music' ? 12 : 3;
  for (const d of ['2026-12-14', '2026-12-18', '2026-12-22', '2026-12-28']) if (n(key, d) < 1 || n(key, d) > lim) bad(`${st.call} ${d}: ${n(key, d)} holiday programs, not 1 to ${lim}`);
  if (!(n(key, '2026-12-25') > n(key, '2026-12-22') && n(key, '2026-12-24') > n(key, '2026-12-22'))) bad(`${st.call}: Christmas Eve ${n(key, '2026-12-24')} and Day ${n(key, '2026-12-25')} not the most (22nd: ${n(key, '2026-12-22')})`);
}
if (n('laugh', '2026-12-25') < 25) bad(`WHAH Christmas Day: ${n('laugh', '2026-12-25')} holiday programs, under 25`);
if (n('gramophone', '2026-12-24') < 150) bad(`WGPN Christmas Eve: ${n('gramophone', '2026-12-24')} Christmas records, under 150`);
if (n('laugh', '2026-12-31') < 5 || n('laugh', '2027-01-01') < 10) bad(`WHAH New Year's: ${n('laugh', '2026-12-31')} on the Eve, ${n('laugh', '2027-01-01')} on the Day`);
ok('a few a day before Christmas, the most on Christmas Eve and Christmas Day');

// WJBX: every Christmas record on the 24th and on the 25th, none other days.
const jx = H.jukebox.e.length;
for (const [d, r] of Object.entries(per.jukebox)) if (!['2026-12-24', '2026-12-25'].includes(d)) bad(`WJBX ${d}: ${r.n} Christmas records`);
for (const d of ['2026-12-24', '2026-12-25']) if (n('jukebox', d) !== jx) bad(`WJBX ${d}: ${n('jukebox', d)} of its ${jx} Christmas records`);
ok(`WJBX: its ${jx} Christmas records on Christmas Eve and on Christmas Day, none on other days`);

// Fills: Christmas ones from noon on the 24th to the end of the 25th on a station of shows, none otherwise.
for (const key of ['whodunit', 'laugh']) {
  const st = S(key);
  for (const g of all(st)) {
    if (g.k !== 'music' && g.k !== 'poem') continue;
    const d = day(g.at), xmas = d === '2026-12-25' || (d === '2026-12-24' && clock(g.at) >= '12:00:00');
    if (xmas && !g.hk && g.k === 'music') { bad(`${st.call} ${d} ${clock(g.at)}: a fill that isn't a Christmas one: ${g.t}`); break; }
    if (!xmas && g.hk) { bad(`${st.call} ${d} ${clock(g.at)}: a Christmas fill outside Christmas Eve and Day: ${g.t}`); break; }
  }
}
ok('Christmas fills between programs from noon on Christmas Eve to the end of Christmas Day');

// Story Hour: A Christmas Carol whole and in order from 6 PM on Christmas Eve.
const carol = all(S('storytime')).filter((g) => g.k === 'prog' && g.id === 'A_Christmas_Carol');
const eve = carol.filter((g) => day(g.at) === '2026-12-24');
if (eve.length !== 5 || eve.some((g, i) => g.n !== i + 1) || !(clock(eve[0].at) >= '18:00:00' && clock(eve[0].at) <= '18:00:30')) bad(`WPGE: A Christmas Carol on Christmas Eve: ${eve.map((g) => clock(g.at) + ' ' + g.n).join(', ')}`);
if (carol.length !== eve.length) bad(`WPGE: A Christmas Carol's parts on other days: ${carol.filter((g) => day(g.at) !== '2026-12-24').length}`);
ok(`WPGE: A Christmas Carol, its five parts in order from ${eve[0] ? clock(eve[0].at) : '?'} on Christmas Eve`);

// A few classics at set times (Matt's call of 15 Dec 2026; HOL_SET): each on its day at its minute, Eastern, one on
// the hour right after the legal ID at :00, one off it heard from its minute; a program of its own, once in the season
// and never as a fill.
{
  const problems = [];
  let n = 0;
  for (const [key, rows] of Object.entries(api.HOL_SET)) {
    const st = S(key), segs = all(st);
    for (const [md, hm, file] of rows) {
      n++;
      const mark = Date.parse(`2026-${md}T${hm}:00-05:00`) / 1000, top = mark % 3600 === 0, plays = segs.filter((g) => g.id + '/' + g.f === file);
      const g = plays.find((x) => Math.abs(x.at + (x.lead || 0) - mark) < 60), before = g ? segs[segs.indexOf(g) - 1] : null;
      if (!g) problems.push(`${st.call} ${md} ${hm}: ${file} isn't on at its time (${plays.map((x) => day(x.at) + ' ' + clock(x.at)).join(', ') || 'never'})`);
      else if (top ? !(before && before.k === 'id' && Math.abs(before.at - mark) < 0.01 && Math.abs(before.at + before.d - g.at) < 0.01) : Math.abs(g.at + (g.lead || 0) - mark) > 1) problems.push(`${st.call} ${md} ${hm}: ${g.t} heard from ${clock(g.at + (g.lead || 0))}${top ? ', not right after the legal ID on the hour' : ''}`);
      if (g && g.pi !== 0) problems.push(`${st.call} ${md} ${hm}: ${g.t} isn't a program of its own`);
      if (plays.length !== 1) problems.push(`${st.call}: ${plays.length ? plays[0].t : file} plays ${plays.length} times in the season, not once`);
    }
  }
  if (problems.length) for (const m of problems.slice(0, 8)) bad(m);
  else ok(`classics at set times: ${n}, each at its minute, a program of its own, once in the season`);
}

// Story Hour: each Christmas reading by its own author, as the Archive tags its file (Matt's report of 8 Dec 2026:
// "Christmas Crackers (Various)", "The Conscience Pudding ()"): a story by its writer ("Various" only for a set of
// hymns), a poem by its poet or, where the Archive names none, by no one.
{
  const xm = all(S('storytime')).filter((g) => g.hk && (g.k === 'prog' || g.k === 'poem')), tales = xm.filter((g) => g.k === 'prog'), poems = xm.filter((g) => g.k === 'poem');
  const named = (gs) => [...new Set(gs.map((g) => `${g.t} (${g.a || 'no one'})`))].slice(0, 4).join('; ');
  const noWriter = tales.filter((g) => !g.a || (g.a === 'Various' && !/\bhymns\b/i.test(g.t)));
  if (noWriter.length) bad(`WPGE: ${noWriter.length} Christmas stories without their writer: ${named(noWriter)}`);
  const poemsOdd = poems.filter((g) => g.a === 'Various' || g.a === 'Unknown');
  if (poemsOdd.length) bad(`WPGE: ${poemsOdd.length} Christmas poems by "Various" or "Unknown": ${named(poemsOdd)}`);
  ok(`WPGE: every Christmas story by its writer (${tales.length} on the air), and ${poems.filter((g) => g.a).length} of ${poems.length} Christmas poems by their poets`);
}

// Rocket: its Christmas countdown serials, each chapter once and in order, never before the month and day it first
// aired, at most CD_PER_DAY a day, the day's first on its hour right after the legal ID, the last on Christmas Eve.
const rocket = all(S('rocket'));
for (const c of (H.rocket && H.rocket.c) || []) {
  const got = rocket.filter((g) => g.cd && g.id === c.i), byDay = {}, why = [];
  got.forEach((g, i) => {
    const d = day(g.at), first = '2026' + g.y.slice(4);
    if (g.n !== i + 1) why.push(`chapter ${g.n} ${i + 1}th`);
    if (d < first) why.push(`chapter ${g.n} on ${d}, before ${first}`);
    if (d < c.from) why.push(`chapter ${g.n} on ${d}, before the serial's first day ${c.from}`);
    (byDay[d] = byDay[d] || []).push(g);
  });
  for (const [d, gs] of Object.entries(byDay)) {
    if (gs.length > api.CD_PER_DAY) why.push(`${gs.length} chapters on ${d}`);
    const i = rocket.indexOf(gs[0]), prev = rocket[i - 1];
    if (!(clock(gs[0].at) >= c.at + ':00' && clock(gs[0].at) <= c.at + ':30') || !prev || prev.k !== 'id') why.push(`${d}: chapter ${gs[0].n} at ${clock(gs[0].at)} after ${prev ? prev.k : 'nothing'}`);
  }
  if (got.length !== c.e.length) why.push(`${got.length} of ${c.e.length} chapters played`);
  if (!got.length || day(got[got.length - 1].at) !== '2026-12-24') why.push(`the last chapter on ${got.length ? day(got[got.length - 1].at) : 'no day'}`);
  if (why.length) bad(`${S('rocket').call} ${c.n}: ${why.slice(0, 4).join('; ')}`);
  ok(`${S('rocket').call}: ${c.n}, ${c.e.length} chapters from ${c.from} at ${c.at}, in order, the last on Christmas Eve`);
}

// The Taper's Section: New Year's Eve, the track with midnight in it starting in the two minutes before.
const show = H.tapers.s, ktpa = all(S('tapers'));
const mid = ktpa.find((g) => g.hk === 'ny' && day(g.at) === '2026-12-31' && show.some((s) => s.i === g.id && s.nye != null && g.n === s.nye + 1));
if (!mid || !(clock(mid.at) >= '23:58:00' && clock(mid.at) <= '23:59:59')) bad(`KTPA: New Year's Eve's midnight track starts ${mid ? clock(mid.at) : 'nowhere'}`);
// With the soft legal ID (from the week of 7 Dec), the concert's other hours have it read over them at :00; midnight's,
// over the countdown, goes in the break after the track instead (engine: clear).
if (mid && api.softWeek(api.weekAt(mid.at))) {
  const i = ktpa.indexOf(mid), after = ktpa[i + 1], over = ktpa.filter((g) => g.hk === 'ny' && g.id === mid.id && day(g.at) === '2026-12-31' && g.sid);
  if (mid.sid) bad("KTPA: a soft legal ID over New Year's Eve's countdown");
  if (!after || after.k !== 'id' || after.pi !== -1) bad(`KTPA: after New Year's Eve's midnight track, ${after ? after.k : 'nothing'} rather than the legal ID`);
  if (!over.length || over.some((g) => g.sid.some(([off]) => clock(g.at + off).slice(3) !== '00:00'))) bad(`KTPA: the concert's other hours on New Year's Eve should have the soft legal ID at :00: ${over.length} marked`);
}
if (!ktpa.some((g) => g.hk === 'ny' && day(g.at) === '2027-01-01' && g.n === 1)) bad('KTPA: no New Year\'s Eve concert on New Year\'s Day');
ok(`KTPA: New Year's Eve concert, "${mid ? mid.t : '?'}" from ${mid ? clock(mid.at) : '?'}, the hour's legal ID after it${mid && ktpa[ktpa.indexOf(mid) + 1] ? ' at ' + clock(ktpa[ktpa.indexOf(mid) + 1].at) : ''}`);

// KAPO: Apollo 8's Christmas Eve tape from 7:11 PM Eastern, when it began (6:11 PM Central; 00:11 UTC on the 25th), and
// the tape it broke into resuming where it stopped.
const kapo = all(S('mission')), at = Date.UTC(2026, 11, 25, 0, 11) / 1000;
const before = kapo.filter((g) => g.f && g.at < at && g.at + g.d > at - 2).pop(), first = kapo.find((g) => g.at >= at - 1 && g.f);
const after = kapo.find((g) => g.at >= at + 4 * api.HOUR - 2 && g.f && before && g.id === before.id && g.f === before.f);
if (!first || first.id !== 'Apollo8' || first.f !== '027-AAA.mp3' || Math.abs(first.at - at) > 30) bad(`KAPO: at 7:11 PM Eastern on the 24th: ${first ? first.id + ' ' + first.f + ' at ' + clock(first.at) : 'nothing'}`);
const stop = before ? (before.skip || 0) + (at - before.at) - (before.lead || 0) : null;
if (!after || Math.abs((after.skip || 0) - stop) > 5) bad(`KAPO: the tape it broke into (${before ? before.f : '?'}, stopped at ${stop}) resumes ${after ? 'at ' + after.skip + ' from ' + clock(after.at) : 'never'}`);
ok(`KAPO: Apollo 8's Christmas Eve tape from ${first ? clock(first.at) : '?'}; ${before ? before.id + ' ' + before.f : '?'} picks up at ${after ? clock(after.at) : '?'} where it stopped`);

// One order for the season (Matt's call of 15 Dec 2026; holLists): the days before HOL_ONE_ORDER keep the draws they
// aired with; from it a station's programs of a kind come in one order, each day the next ones on from where the day
// before stopped (across the weeks too), none twice before all have come round, what the days before played last.
{
  const poolOf = (st, P) => ({ storytime: P.hol_stories, gramophone: P.hol_g78, jukebox: P.hol_juke, tapers: P.hol_shows })[st.key] || P['hol_' + st.key];
  const shuf = (a, r) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); const x = a[i]; a[i] = a[j]; a[j] = x; } return a; };
  const key = (x) => (x.f ? x.id + '/' + x.f : x.items[0].id + '/' + x.items[0].f);
  const Pw = (w) => snaps.reduce((p, s) => (s.week <= w ? s.P : p), snaps[0].P);
  const gate = api.HOL_ONE_ORDER, problems = [];
  if (!(gate >= '2026-12-16' && gate <= '2026-12-23')) problems.push(`HOL_ONE_ORDER ${gate}: the 14th and 15th aired with their own draws, and keep them; the order starts before Christmas Eve`);
  let stations = 0, days = 0;
  for (const st of api.STATIONS) {
    if (!W.some((w) => (poolOf(st, Pw(w)) || []).length)) continue;
    stations++;
    const kinds = {}, before = {}; // per kind: the dealt programs from the gate, in order, and the order's length; what the days before it played
    for (const w of W) {
      const P = Pw(w), pool = poolOf(st, P);
      if (!pool || !pool.length) continue;
      const lists = api.holLists(st, P, pool, day(api.weekStart(w) + 6 * 86400 + 3600));
      const targets = api.holTargets(st, w, P).filter((h) => (!h.pg || !h.pg.items[0].cd) && !h.set); // not the classics at set times
      for (let d = 0; d < 7; d++) {
        const ymd = day(api.weekStart(w) + d * 86400 + 3600), hd = api.holDay(st, P, ymd);
        if (!hd) continue;
        days++;
        const list = lists.get(ymd) || [], md = ymd.slice(5);
        const ok = (x) => x.hk === hd.k && !x.ser && (st.key !== 'tapers' || md !== '12-31' || x.nye != null);
        // what holTargets put on the day, from the season's programs (not the countdown serials, nor A Christmas Carol's parts)
        const put = targets.filter((h) => day(api.weekStart(w) + h.at) === ymd).map((h) => (h.item && pool.includes(h.item) ? h.item : pool.find((x) => x.items && h.pg && x.items[0] === h.pg.items[0]))).filter(Boolean);
        if (ymd < gate) {
          const rec = P.holAired && P.holAired[st.key]; // what aired, as recorded; else as drawn here
          for (const x of rec ? pool.filter((y) => y.hk === hd.k && rec.includes(key(y))) : put) (before[hd.k] || (before[hd.k] = new Set())).add(key(x));
          const drawn = shuf(pool.filter(ok), api.rng(api.hash(st.key + ymd)));
          if (list.map(key).join() !== (st.key === 'tapers' ? drawn.slice(0, 1) : drawn).map(key).join()) problems.push(`${st.call} ${ymd}: not the day's own draw`);
          continue;
        }
        if (!pool.some((x) => x.hk === hd.k && !x.ser)) { if (list.length || put.length) problems.push(`${st.call} ${ymd}: programs of a kind it has none of`); continue; }
        const held = new Set(api.holSet(st, P).map((x) => x.x)); // the classics at set times: in no day's order from the gate
        const k = kinds[hd.k] || (kinds[hd.k] = { dealt: [], order: null, size: pool.filter((x) => x.hk === hd.k && !x.ser && !held.has(x)).length });
        if (list.some((x) => held.has(x))) problems.push(`${st.call} ${ymd}: a classic at a set time in the day's order`);
        if (st.key === 'tapers') { // its one concert a day: the 31st's with midnight in it, none twice
          if (list.length !== 1 || !ok(list[0]) || put.length !== 1 || put[0] !== list[0]) problems.push(`${st.call} ${ymd}: not one concert, the next in the order`);
          k.dealt.push(...put.map(key));
          continue;
        }
        if (!k.order) k.order = list.map(key);
        const at = k.order.indexOf(list.length ? key(list[0]) : '');
        const rot = at < 0 ? null : k.order.slice(at).concat(k.order.slice(0, at));
        if (!rot || rot.join() !== list.map(key).join()) problems.push(`${st.call} ${ymd}: its list isn't the season's order from where it starts`);
        if (put.map(key).join() !== list.slice(0, put.length).map(key).join()) problems.push(`${st.call} ${ymd}: the day's programs aren't the next ones in the order`);
        if (k.next != null && list.length && key(list[0]) !== k.next) problems.push(`${st.call} ${ymd}: starts at ${key(list[0])}, not where the day before stopped (${k.next})`);
        k.next = rot && rot.length ? rot[put.length % rot.length] : null;
        k.dealt.push(...put.map(key));
      }
    }
    for (const [kind, k] of Object.entries(kinds)) {
      const first = k.dealt.slice(0, k.size);
      if (new Set(first).size !== first.length) problems.push(`${st.call} ${kind}: a program again before all ${k.size} had come round (${first.length - new Set(first).size} of the first ${first.length})`);
      const early = first.slice(0, k.size - (before[kind] ? before[kind].size : 0)).filter((x) => before[kind] && before[kind].has(x));
      if (early.length) problems.push(`${st.call} ${kind}: ${early.length} the days before ${gate} played came round again before the rest (${early[0]})`);
    }
  }
  // What aired before the order (catalog/holiday.json aired) is what the live week of 14 Dec drew on those days, from
  // its own snapshot: the record the order puts last.
  const live = path.join(ROOT, 'snapshots', '2026-12-14.json');
  let recorded = 0;
  if (fs.existsSync(live) && H.aired) {
    const ls = api.loadSnapshots([JSON.parse(fs.readFileSync(live, 'utf8'))]), w14 = ls[0].week, P14 = ls[0].P;
    for (const st of api.STATIONS) {
      const pool = poolOf(st, P14);
      if (!pool || !pool.length) continue;
      const drew = api.holTargets(st, w14, P14).filter((h) => day(api.weekStart(w14) + h.at) < gate)
        .map((h) => (h.item && pool.includes(h.item) ? h.item : pool.find((x) => x.items && h.pg && x.items[0] === h.pg.items[0]))).filter(Boolean).map(key);
      recorded += drew.length;
      if (drew.join() !== (H.aired[st.key] || []).join()) problems.push(`${st.call}: catalog/holiday.json's aired isn't what 14 Dec's snapshot drew before ${gate} (${drew.length} drawn, ${(H.aired[st.key] || []).length} recorded)`);
    }
  }
  if (problems.length) for (const m of problems.slice(0, 12)) bad(m);
  else ok(`one order for the season: ${stations} stations, ${days} holiday days, the days before ${gate} as drawn (${recorded} programs, as recorded), from it each day the next in the order, none twice before all had come round`);
}

console.log(fail ? `${fail} HOLIDAY CHECKS FAILED` : 'ALL HOLIDAY CHECKS PASSED');
process.exitCode = fail ? 1 : 0;
