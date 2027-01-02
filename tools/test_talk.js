// SPDX-License-Identifier: MPL-2.0
// The night station's week (type 'talk', src/engine/06-talk.js): each show in its slot of the grid, on its own program
// clock (the owner's calls of 9 Dec 2026). A week built from a catalog made here, with recordings of known lengths and
// pauses, held to the clock's rules:
//   - the week is whole, each segment after the last, and the legal ID is at every top of the hour, at :00 exactly,
//     once, and nowhere else;
//   - each piece has the date its show aired, or its recording's own where the catalog gives it one;
//   - a show plays its recordings in order, each piece where the last stopped, the first piece its start (pi 0) and the
//     breaks between them the show's (pi -1), so the schedule's lists give it as one program from its start to its end;
//   - the top of the hour's break runs from :00 to its length's end on every clock, one that names it or not;
//   - a hard break stops the show within TALK_HARD of its mark and the show comes back at the mark plus its length; a
//     floating break stops it within TALK_FLOAT after its mark and runs its length; each stop is at a pause, or at the
//     end of a recording, or at the mark itself where the talk has no pause near it;
//   - a clock with no break near :30 (The Other Side of Midnight's) has none there;
//   - a show that runs long stops before its slot's end; one that runs short leaves fill to it, the ID at each hour;
//   - the bytes a recording is loaded by (tools/mp3_marks.py) go with every piece of it, which has its own first and last
//     second, for the page to load it by (src/page/08-bytes.js);
//   - no stretch of commercials and announcements plays two of one sponsor's, and one that opens with a slate starts
//     past it, to its end;
//   - the same catalog gives the same week.
//   - a show on its own points (pieces due at seconds after its slot's start, where its own breaks were): each piece's
//     sound starts at its due where the show got there in time, else after the liner alone; nothing of a station's
//     recording is lost between its cuts; a piece that would run into a top of the hour stops at its pause nearest
//     before :00 and goes on after the legal ID and the liner; the slot's end stops the show at a pause before it, but one
//     that's over right as its slot is plays whole;
//   - the news, on the night station and in the daytimer's own order (below);
//   - a recording that won't play is stood in for by the station's own commercials and announcements.
//   node tools/test_talk.js
'use strict';
const api = require('../src/engine.js');
const { parseCatalog, applyLevels, applyGap, withBreak, buildStation, fillerFor, makeScheduler, weekStart, weekLen, weekOf, HOUR, TALK_HARD, TALK_FREE, TALK_FLOAT, TALK_EDGE, TALK_TOP, TALK_FILL_MAX, talkClock, SKELETON } = api;
let fail = 0;
const bad = (m) => { fail++; console.log('FAIL', m); };
const DAY = 86400;
// Coast to Coast AM's clock (Premiere Networks, effective 12 Oct 2011, the owner's upload of 9 Dec 2026): the local break at
// :00 to :06, a network break of two minutes floating from :08, a fixed one at :29:50 (the 10-second liner and four
// minutes), another floating from :38, and a fixed one at :57:50 to the top of the hour.
const C2C = [[0, 360, 'top'], [480, 120, 'float'], [1790, 250, 'hard'], [2280, 120, 'float'], [3470, 130, 'hard']];
// A show with no break at the bottom of the hour, as The Other Side of Midnight (WABC) takes none.
const NO_HALF = [[0, 360, 'top'], [960, 180, 'float'], [2400, 240, 'float']];
// A clock that doesn't name the top of the hour's break: it gets TALK_TOP anyway.
const NO_TOP = [[1500, 120, 'float']];
const week = weekOf('2026-12-14'), L = weekLen(week);
let seed = 12345;
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
// An episode of secs seconds in n files, its pauses about every 70 seconds; none at all when quiet is false.
const LV = {};
function episode(id, secs, n = 1, quiet = true) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const f = `${id}-${i + 1}.mp3`, d = Math.round(secs / n), skip = 0.4, end = d - 0.6, pz = [];
    if (quiet) for (let x = skip + 40 + rnd() * 40; x < end - 20; x += 50 + rnd() * 40) pz.push(Math.round(x * 10) / 10);
    (LV[id] = LV[id] || {})[f] = [-1.5, skip, end, -1.5, pz];
    out.push({ i: id, e: `${f}|${d}|Night ${id}, part ${i + 1}` });
  }
  return out;
}
const at = (day, h) => day * DAY + h * HOUR; // seconds into the week: day 0 is Monday, the hour Eastern
const slots = [
  { a: at(0, 1), e: at(0, 5), sh: 'bell', dt: '1998-12-14', p: episode('bell-mon', 2.7 * HOUR).map((x) => Object.assign(x, { by: [0, 0, -324, 155520000] })) }, // fits: about 3 h 43 min of air; it's loaded by its bytes
  { a: at(1, 1), e: at(1, 5), sh: 'bell', dt: '1998-12-15', p: episode('bell-tue', 4.2 * HOUR) }, // runs long
  { a: at(2, 1), e: at(2, 5), sh: 'bell', dt: '1998-12-16', p: episode('bell-wed', 1.4 * HOUR) }, // runs short
  { a: at(3, 1), e: at(3, 5), sh: 'bell', dt: '1998-12-17', p: episode('bell-thu', 2.8 * HOUR, 3) }, // three files, an hour's each
  { a: at(4, 1), e: at(4, 5), sh: 'bell', dt: '1998-12-18', p: episode('bell-fri', 2.6 * HOUR, 1, false) }, // no pauses measured
  // a five-hour block, 1 to 6 AM, the night's show then its first hour again, as Coast to Coast AM's clock repeated it
  { a: at(5, 1), e: at(5, 6), sh: 'bell', dt: '1998-12-19', p: ((ep) => ep.concat([{ i: ep[0].i, e: ep[0].e.replace(/\|[^|]*$/, '|Night bell-sat, its first hour again|0|3600') }]))(episode('bell-sat', 2.7 * HOUR)) },
  { a: at(5, 22), e: at(6, 2), sh: 'half', dt: '2016-12-17', p: episode('half-sat', 3 * HOUR) },
  { a: at(6, 20), e: at(6, 22), sh: 'notop', dt: '2001-12-19', p: episode('notop-sun', 1.6 * HOUR) },
];
// A recording of secs seconds for a show on its own points, its pauses about every minute: its file name.
function recording(id, f, secs) {
  const pz = [];
  for (let x = 30 + rnd() * 20; x < secs - 20; x += 45 + rnd() * 30) pz.push(Math.round(x * 10) / 10);
  (LV[id] = LV[id] || {})[f] = [-1.5, 0, secs, -1.5, pz];
  return f;
}
// A station's recording kept on its own time (Imus as KCAA carried it): its stretches between the station's breaks,
// each due where it was in the recording; the tops of the hour fall in the cuts (0 to 372, 3420 to 3980, 7150 on).
const kcaa = recording('own-kcaa', 'kcaa.mp3', 7500);
const KEPT = [[372, 1050], [1300, 1800], [1990, 2900], [3150, 3420], [3980, 4650], [4900, 5600], [5800, 6500], [6700, 7150]];
// A podcast's hours (breaks taken out), each stretch due where the drafter put it: the second runs into the top of the
// hour, the third is due before the second can end, and the last runs past the slot's end.
const pod = [1, 2, 3].map((n) => recording('own-pod', `pod-${n}.mp3`, 2200));
const POD = [[pod[0], 0, 700, 360], [pod[0], 700, 2200, 1300], [pod[1], 0, 900, 3200], [pod[1], 900, 1500, 3900], [pod[2], 0, 2200, 5400]];
// A night's show cut short by its week's end (a short week clips its slot): its second hour is due after it
const cut = recording('own-cut', 'cut.mp3', 3000);
// A short show that's over right as its slot is, its last second tight to its host's last word
const fit = recording('own-fit', 'fit.mp3', 1491.6);
slots.push(
  { a: at(0, 6), e: at(0, 8), sh: 'own', dt: '2010-12-13', p: KEPT.map(([r0, r1]) => ({ i: 'own-kcaa', e: `${kcaa}|7500|A station's morning|${r0}|${r1}`, due: r0 })) },
  { a: at(1, 15), e: at(1, 17), sh: 'own', dt: '2009-12-15', p: POD.map(([f, r0, r1, due]) => ({ i: 'own-pod', e: `${f}|2200|An hour of a podcast|${r0}|${r1}`, due })) },
  { a: at(2, 15), e: at(2, 15.5), sh: 'own', dt: '2011-12-16', p: [{ i: 'own-fit', e: `${fit}|1492|A show that fits its slot|0|1491.6`, due: 308 }] },
  { a: at(3, 15), e: at(3, 16), sh: 'own', dt: '1998-04-09', p: [{ i: 'own-two', e: `${recording('own-two', 'show.mp3', 1500)}|1500|A show|0|1500`, due: 360 }, { i: 'own-two', e: `${recording('own-two', 'clip.mp3', 400)}|400|A clip from another day|0|400`, due: 2100, dt: '1998-04-00' }] },
  { a: L - HOUR, e: L, sh: 'own', dt: '2015-12-08', p: [[0, 1500, 360], [1500, 3000, 3960]].map(([r0, r1, due]) => ({ i: 'own-cut', e: `${cut}|3000|A night cut short|${r0}|${r1}`, due })) },
);
const spots = [];
for (let i = 0; i < 80; i++) spots.push(`spot-${i}.mp3|${[30, 60, 60, 30, 15, 120][i % 6]}|Spot ${i}|199${i % 10}`);
// Spots that open with a slate of 5.2 seconds ("Episode 134, Dreadnought"), which the catalog cuts off, half of them
// measured, the sound of one starting past the cut; and a dozen of one sponsor's.
const SLATE = [5.2, 37], slates = [], cola = [];
for (let i = 0; i < 6; i++) slates.push(`slate-${i}.mp3|37|Show ${i}: its next episode|1999|${SLATE[0]}|${SLATE[1]}`);
LV.slates = { 'slate-0.mp3': [-1.5, 0.3, 36.4, -1.5], 'slate-1.mp3': [-1.5, 5.9, 35.2, -1.5], 'slate-2.mp3': [-1.5, 0, 37, -1.5] };
for (let i = 0; i < 12; i++) cola.push(`cola-${i}.mp3|60|Cola: a song, number ${i}|1960s`);
const C = Object.assign({ ads: { e: [] } }, SKELETON, {
  clear: {
    sh: { bell: { n: 'Coast to Coast AM', a: 'Art Bell', c: C2C }, half: { n: 'The Other Side of Midnight', a: 'Frank Morano', c: NO_HALF }, notop: { n: 'A show', a: 'A host', c: NO_TOP }, own: { n: 'A show on its own points', a: 'A host', c: C2C } },
    sl: slots,
    // commercials, and public service announcements
    fl: [{ i: 'spots', k: 'ad', e: spots.slice(0, 40) }, { i: 'psas', k: 'psa', e: spots.slice(40) }, { i: 'slates', k: 'ad', e: slates }, { i: 'colas', k: 'ad', e: cola }],
  },
});
const isSpot = (g) => g.k === 'ad' || g.k === 'psa';
const GAP = 2, PB = 12;
const P = withBreak(applyGap(applyLevels(parseCatalog(C), LV), GAP), PB);
const S = { key: 'clear', type: 'talk', call: 'WXXX', name: 'The night station', fill: [] };
const segs = buildStation(S, week, P);
const fmt = (s) => `${'MTWTFSS'[Math.floor(s / DAY)]} ${String(Math.floor((s % DAY) / HOUR)).padStart(2, '0')}:${String(Math.floor((s % HOUR) / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;

// The week whole, in order, in whole seconds.
{
  let t = 0;
  for (const g of segs) {
    if (g.s !== t) { bad(`a segment at ${fmt(g.s)} where the last ended at ${fmt(t)}`); break; }
    if (!(g.d > 0) || g.d !== Math.round(g.d)) { bad(`a segment of ${g.d} s at ${fmt(g.s)}`); break; }
    t = g.s + g.d;
  }
  if (t !== L) bad(`the week ends at ${t} s, not ${L}`);
}
// The legal ID at each top of the hour, at :00 exactly, once, and nowhere else.
{
  const ids = segs.filter((g) => g.k === 'id').map((g) => g.s), want = [];
  for (let h = 0; h < L; h += HOUR) want.push(h);
  const off = ids.filter((s) => s % HOUR), missing = want.filter((h) => !ids.includes(h));
  if (off.length) bad(`legal IDs away from :00: ${off.slice(0, 3).map(fmt).join(', ')}`);
  if (missing.length) bad(`tops of the hour with no legal ID: ${missing.slice(0, 3).map(fmt).join(', ')}`);
  if (ids.length !== want.length) bad(`${ids.length} legal IDs for ${want.length} hours`);
}
// Each slot's show: in order, piece after piece, one program; its breaks on its clock.
const pausesOf = (g) => (LV[g.id] && LV[g.id][g.f] ? LV[g.id][g.f][4] : []);
for (const sl of P.talk_clear) {
  const clock = talkClock(P.talkshows_clear[sl.sh]), inSlot = segs.filter((g) => g.s >= sl.a && g.s < sl.e), pieces = inSlot.filter((g) => g.k === 'prog');
  const label = `${fmt(sl.a)} ${sl.sh} (${sl.items[0].id})`;
  if (!pieces.length) { bad(`${label}: nothing of the show plays`); continue; }
  // in order, each piece where the last stopped
  let k = 0, pos = sl.items[0].skip;
  pieces.forEach((g, i) => {
    if (g.pi !== i) bad(`${label}: piece ${i} has pi ${g.pi}`);
    // the piece goes on with the recording that was playing, or starts the next (a stretch of a file played again included)
    if (!(sl.items[k].f === g.f && Math.abs(g.skip - pos) <= 1e-6)) {
      k++;
      while (k < sl.items.length && sl.items[k].f !== g.f) k++;
      if (k === sl.items.length) return bad(`${label}: ${g.f} out of order`);
      pos = sl.items[k].skip;
    }
    if (Math.abs(g.skip - pos) > 1e-6) bad(`${label}: ${g.f} picks up at ${g.skip}, not where it stopped (${pos})`);
    if (g.d !== GAP + Math.ceil(g.out - g.skip)) bad(`${label}: a piece of ${g.d} s for ${(g.out - g.skip).toFixed(1)} s of its file and its load gap`);
    pos = g.out;
  });
  for (const g of pieces) if (sl.items[0].by && !(g.by === sl.items[0].by && g.skip >= 0 && g.out > g.skip)) bad(`${label}: the piece at ${fmt(g.s)}, ${g.skip} to ${g.out} s, without its recording's bytes`);
  // between the first piece and the last, nothing but the show's own breaks
  const first = inSlot.indexOf(pieces[0]), last = inSlot.indexOf(pieces[pieces.length - 1]);
  for (const g of inSlot.slice(first, last + 1)) if (g.k !== 'prog' && g.pi !== -1) bad(`${label}: a ${g.k} at ${fmt(g.s)} inside the show isn't marked the show's (pi -1)`);
  // no piece in a top of the hour's break (on a clock), nor past the slot's end
  const top = clock.find((b) => b[2] === 'top'), own = sl.items.some((x) => x.due != null);
  for (const g of pieces) {
    const h = Math.floor(g.s / HOUR) * HOUR;
    if (!own && g.s < h + top[1] && g.s >= h) bad(`${label}: the show plays at ${fmt(g.s)}, inside the top of the hour's break`);
    if (g.s + g.d > sl.e) bad(`${label}: the show runs past its slot's end, to ${fmt(g.s + g.d)}`);
    if (Math.floor((g.s + g.d - 1) / HOUR) > Math.floor(g.s / HOUR)) bad(`${label}: a piece at ${fmt(g.s)} runs through the top of the hour`);
  }
  // each stop for a break: in its window, at a pause, a recording's end or the mark; each return where the clock says
  for (let i = 0; i + 1 < pieces.length && !own; i++) {
    const g = pieces[i], stop = g.s + g.d, next = pieces[i + 1], h = Math.floor(stop / HOUR) * HOUR, into = stop - h;
    if (g.f !== next.f || next.skip < g.out - 1e-6) continue; // a recording's end, played straight into the next (or into a stretch of it again)
    const marks = clock.map(([a0, len, kind]) => ({ M: h + a0, len, kind })).concat(clock.map(([a0, len, kind]) => ({ M: h + HOUR + a0, len, kind })));
    const m = marks.find((x) => (x.kind === 'float' ? stop >= x.M && stop <= x.M + TALK_FLOAT + 1 : x.kind === 'hard' ? Math.abs(stop - x.M) <= TALK_HARD + 1 : stop <= x.M && stop >= x.M - TALK_HARD - 1));
    if (!m) { bad(`${label}: the show stops at ${fmt(stop)} (:${String(Math.floor(into / 60)).padStart(2, '0')}), in no break's window`); continue; }
    const pz = pausesOf(g), atPause = pz.some((y) => Math.abs(y - g.out) < 1e-6), atEnd = Math.abs(g.out - g.e0) < 1e-6;
    // the best place in the window: the pause nearest the mark (a hard break, the top of the hour), the first after it (a floating one)
    const lead = g.lead || 0, cand = pz.filter((y) => y > g.skip + TALK_EDGE && y < g.e0 - TALK_EDGE).concat([g.e0]).map((y) => g.s + lead + (y - g.skip));
    const inWin = cand.filter((c) => (m.kind === 'float' ? c >= m.M && c <= m.M + TALK_FLOAT : m.kind === 'top' ? c <= m.M - 1 && c >= m.M - TALK_HARD : Math.abs(c - m.M) <= TALK_HARD));
    // at the mark itself only where the window holds no pause (nor the recording's end)
    const atMark = !inWin.length && Math.abs(stop - m.M) <= 1 + (m.kind === 'top' ? 1 : 0);
    if (!atPause && !atEnd && !atMark) bad(`${label}: the show stops at ${g.out.toFixed(1)} s into ${g.f} (${fmt(stop)}), not at a pause`);
    if (inWin.length && m.kind === 'float' && stop > Math.min(...inWin) + 1.01) bad(`${label}: the floating break at ${fmt(m.M)} waits to ${fmt(stop)}, past a pause at ${fmt(Math.ceil(Math.min(...inWin)))}`);
    if (inWin.length && m.kind !== 'float' && Math.abs(stop - m.M) > Math.min(...inWin.map((c) => Math.abs(c - m.M))) + 1.01) bad(`${label}: the break at ${fmt(m.M)} stops the show at ${fmt(stop)}, not at the pause nearest it`);
    const back = next.s;
    if (m.kind === 'hard' && m.M + m.len < h + HOUR && back !== m.M + m.len && back < sl.e) bad(`${label}: back at ${fmt(back)} from the hard break at ${fmt(m.M)}, not at ${fmt(m.M + m.len)}`);
    if (m.kind === 'float' && back !== stop + m.len) bad(`${label}: back at ${fmt(back)} from a floating break of ${m.len} s that began at ${fmt(stop)}`);
  }
}
// The shows on their own points.
{
  const lead = GAP;
  for (const sl of P.talk_clear.filter((x) => x.items.some((y) => y.due != null))) {
    const label = `${fmt(sl.a)} on its own points (${sl.items[0].id})`, mine = segs.filter((g) => g.s >= sl.a && g.s < sl.e), pieces = mine.filter((g) => g.k === 'prog');
    // each planned stretch: where its first piece starts, and all of it played, in pieces that pick up where the last stopped
    let j = 0;
    const itemOf = [];
    sl.items.forEach((x, k) => {
      if (sl.a + x.due >= sl.e) return; // due past the slot's end: it doesn't air
      const first = pieces[j], due = sl.a + x.due - lead;
      if (!first || first.f !== x.f || Math.abs(first.skip - x.skip) > 1e-6) return bad(`${label}: stretch ${k} (${x.skip} to ${x.out} of ${x.f}) doesn't start where it should: ${first ? `${first.f} at ${first.skip}` : 'nothing'}`);
      const before = mine[mine.indexOf(first) - 1], prevEnd = j ? pieces[j - 1].s + pieces[j - 1].d : sl.a;
      if (prevEnd + PB <= due && first.s !== due) bad(`${label}: stretch ${k} starts at ${fmt(first.s)}, not when it's due (${fmt(due)})`);
      if (prevEnd + PB > due && !(before && before.k === 'imaging' && first.s === prevEnd + (mine.indexOf(first) - mine.indexOf(pieces[j - 1]) > 2 ? first.s - prevEnd : PB))) {
        if (!(before && (before.k === 'imaging' || before.k === 'id'))) bad(`${label}: stretch ${k}, late on its due, comes in without the liner`);
      }
      let pos = x.skip, end = first.s;
      while (pieces[j] && pieces[j].f === x.f && Math.abs(pieces[j].skip - pos) < 1e-6 && pos < x.out - 0.5) { pos = pieces[j].out; end = pieces[j].s + pieces[j].d; itemOf[j++] = k; }
      if (pos < x.out - 1 && end < sl.e - TALK_HARD - lead - 1) bad(`${label}: stretch ${k} stops at ${pos.toFixed(1)} of ${x.out}, ${fmt(end)}, before the slot's end`);
    });
    if (j !== pieces.length) bad(`${label}: ${pieces.length - j} pieces play that no stretch planned`);
    // a stretch split for a top of the hour: at a pause within TALK_HARD before :00; the ID at :00 and the liner, and the same stretch goes on
    pieces.forEach((g, i) => {
      const next = pieces[i + 1], stop = g.s + g.d, h = Math.ceil(stop / HOUR) * HOUR;
      if (!next || itemOf[i] !== itemOf[i + 1]) return;
      if (stop > h - 1 || stop < h - TALK_HARD - 1) bad(`${label}: a stretch stops at ${fmt(stop)} for the top of the hour, not within ${TALK_HARD} s before it`);
      const pz = pausesOf(g), atPause = pz.some((y) => Math.abs(y - g.out) < 1e-6);
      const can = pz.filter((y) => y > g.skip + TALK_EDGE && y < g.e0 - TALK_EDGE && g.s + lead + Math.ceil(y - g.skip) <= h - 1 && g.s + lead + Math.ceil(y - g.skip) >= h - TALK_HARD);
      if (can.length && !atPause) bad(`${label}: a stretch stops at ${g.out.toFixed(1)} of ${g.f} for the top of the hour, not at a pause`);
      const ins = mine.slice(mine.indexOf(g) + 1, mine.indexOf(next));
      if (!ins.some((x) => x.k === 'id' && x.s === h) || ins[ins.length - 1].k !== 'imaging') bad(`${label}: around the top of the hour at ${fmt(h)}, ${ins.map((x) => x.k).join(', ')}`);
    });
    // nothing past the slot's end, nor past a second before it where that cuts the show short
    const last = pieces[pieces.length - 1];
    if (last.s + last.d > sl.e - (last.out < last.e0 ? 1 : 0)) bad(`${label}: the show runs to ${fmt(last.s + last.d)}, past ${last.out < last.e0 ? "a second before its slot's end" : "its slot's end"}`);
  }
  // the station's recording: every second of its stretches plays, each where it was (its cuts the breaks)
  const st = P.talk_clear.find((x) => x.items[0].id === 'own-kcaa'), got = segs.filter((g) => g.k === 'prog' && g.id === 'own-kcaa');
  const played = got.reduce((a, g) => a + (g.out - g.skip), 0), planned = KEPT.reduce((a, [r0, r1]) => a + (r1 - r0), 0);
  if (Math.abs(played - planned) > 1) bad(`the station's recording plays ${played.toFixed(1)} s of its ${planned} s between its cuts`);
  for (const [r0] of KEPT) { const g = got.find((x) => Math.abs(x.skip - r0) < 1e-6); if (!g || g.s + lead !== st.a + r0) bad(`the station's recording from ${r0} s plays at ${g ? fmt(g.s + lead) : 'no time'}, not ${fmt(st.a + r0)}`); }
  // the podcast: its second stretch runs into 16:00 and goes on after it; its third, due before the second ends, comes in late; its last stops before 17:00
  const pd = segs.filter((g) => g.k === 'prog' && g.id === 'own-pod');
  if (!pd.some((g, i) => pd[i + 1] && g.f === pod[1] && pd[i + 1].f === pod[1] && pd[i + 1].skip === g.out && pd[i + 1].skip < 900)) bad("the podcast's stretch that runs into the top of the hour isn't split there");
  const third = pd.find((g) => g.f === pod[1] && g.skip === 900), sl2 = P.talk_clear.find((x) => x.items[0].id === 'own-pod');
  if (!third || third.s <= sl2.a + 3900 - lead) bad(`the podcast's late stretch plays at ${third ? fmt(third.s) : 'no time'}, not after the stretch before it`);
  if (!pd.some((g) => g.f === pod[2] && g.out < 2200 - 1)) bad("the podcast's last stretch isn't cut short by its slot's end");
  // the show that's over right as its slot is: to its last second
  const ft = segs.filter((g) => g.k === 'prog' && g.id === 'own-fit'), sl4 = P.talk_clear.find((x) => x.items[0].id === 'own-fit');
  if (ft.length !== 1 || ft[0].out !== 1491.6 || ft[0].s + ft[0].d !== sl4.e) bad(`the show that fits its slot plays ${ft.map((g) => `${g.skip}-${g.out} until ${fmt(g.s + g.d)}`).join(', ') || 'nothing'}, not 0-1491.6 until ${fmt(sl4.e)}`);
  // the night cut short: its first hour plays, its second (due past the slot's end) doesn't, and nothing of it runs past the slot
  const ct = segs.filter((g) => g.id === 'own-cut'), sl3 = P.talk_clear.find((x) => x.items[0].id === 'own-cut');
  if (ct.length !== 1 || ct[0].out !== 1500) bad(`the night cut short plays ${ct.map((g) => `${g.skip}-${g.out}`).join(', ') || 'nothing'}, not its first hour alone`);
  if (segs.some((g) => g.s < sl3.e && g.s + g.d > sl3.e)) bad('a segment runs across the end of the night cut short');
}
// The Other Side of Midnight's clock: no break near :30.
{
  const sl = P.talk_clear.find((x) => x.sh === 'half'), pieces = segs.filter((g) => g.k === 'prog' && g.s >= sl.a && g.s < sl.e);
  for (const g of pieces) { const into = (g.s + g.d) % HOUR; if (g.s + g.d < sl.e && into > 1700 && into < 1900) bad(`the show without a bottom-of-the-hour break stops at ${fmt(g.s + g.d)}`); }
}
// The clock that doesn't name the top of the hour's break gets it.
if (JSON.stringify(talkClock({ c: NO_TOP })[0]) !== JSON.stringify(TALK_TOP)) bad(`a clock without a top of the hour's break: ${JSON.stringify(talkClock({ c: NO_TOP }))}`);
// The long night stops before its slot's end, and its next hour opens with the legal ID; the short night's slot is
// fill after it, no stretch of it longer than TALK_FILL_MAX before the interval signal.
{
  const tue = P.talk_clear[1], after = segs.find((g) => g.s === tue.e);
  if (!after || after.k !== 'id') bad(`the long night's slot isn't followed by the legal ID at ${fmt(tue.e)}`);
  const played = segs.filter((g) => g.k === 'prog' && g.id === 'bell-tue').reduce((a, g) => a + (g.out - g.skip), 0);
  if (played > 4 * (HOUR - 360 - 120 - 250 - 120) + 120) bad(`the long night played ${(played / 3600).toFixed(2)} h of its 4.2, more than its slot holds`);
  const wed = P.talk_clear[2], end = Math.max(...segs.filter((g) => g.k === 'prog' && g.id === 'bell-wed').map((g) => g.s + g.d));
  let run = 0;
  for (const g of segs.filter((x) => x.s >= end && x.s < wed.e)) {
    if (isSpot(g)) { run += g.d; if (run > TALK_FILL_MAX) { bad(`after the short night ends, ${run} s of fill in a row at ${fmt(g.s)}`); break; } } else run = 0;
  }
}
// The block's show runs its first hour again after it: the stretch from the start of its sound to 3,600 s of its file,
// within those bounds, picking up where the show ends; the block ends in the show's last break, not in fill.
{
  const sl = P.talk_clear.find((x) => x.dt === '1998-12-19'), rep = sl.items[1], pieces = segs.filter((g) => g.k === 'prog' && g.id === 'bell-sat');
  const again = pieces.filter((g, i) => i > 0 && g.skip < pieces[i - 1].out - 1e-6), k0 = pieces.indexOf(again[0]);
  if (!rep.rng || rep.skip !== Math.max(LV['bell-sat'][rep.f][1], 0) || rep.out !== 3600) bad(`the repeat's stretch is ${rep.skip} to ${rep.out}, not its sound's start to 3,600 s`);
  if (again.length !== 1) bad(`the show goes back to the start of its file ${again.length} times, not once`);
  else {
    const first = pieces.slice(0, k0), repeat = pieces.slice(k0);
    if (Math.abs(first[first.length - 1].out - first[first.length - 1].e0) > 1e-6) bad('the show goes back to its first hour before its own end');
    if (Math.abs(repeat[0].skip - rep.skip) > 1e-6) bad(`the first hour again starts at ${repeat[0].skip} s, not ${rep.skip}`);
    if (repeat.some((g) => g.skip < rep.skip - 1e-6 || g.out > 3600 + 1e-6)) bad('the first hour again plays outside its stretch');
  }
  const last = pieces[pieces.length - 1], tail = segs.filter((g) => g.s >= last.s + last.d && g.s < sl.e && isSpot(g)).reduce((a, g) => a + g.d, 0);
  if (tail > 400) bad(`after the first hour again, ${tail} s of fill before the block ends at ${fmt(sl.e)}`);
}
// Each piece's date: its show's, or its recording's own.
{
  const own = segs.filter((g) => g.id === 'own-two'), wrong = segs.filter((g) => g.k === 'prog' && g.id !== 'own-two' && g.y !== P.talk_clear.find((x) => g.s >= x.a && g.s < x.e).dt);
  if (own.map((g) => `${g.f} ${g.y}`).join() !== 'show.mp3 1998-04-09,clip.mp3 1998-04-00') bad(`a slot with a recording from another day: ${own.map((g) => `${g.f} ${g.y}`).join()}`);
  if (wrong.length) bad(`${wrong.length} pieces without their show's date, ${wrong[0].f} ${wrong[0].y}`);
}
// The night with no pauses measured stops at the marks themselves.
{
  const pieces = segs.filter((g) => g.k === 'prog' && g.id === 'bell-fri');
  const stops = pieces.slice(0, -1).map((g) => (g.s + g.d) % HOUR), want = [480, 1790, 2280, 3469];
  const off = stops.filter((x) => !want.some((w) => Math.abs(x - w) <= 1));
  if (off.length) bad(`the night without pauses stops away from the marks: ${off.slice(0, 4).join(', ')} s into the hour`);
}
// The spots: one sponsor's once in a stretch of them, and past the slate where one opens with it.
{
  let run = [], twice = 0;
  for (const g of segs) {
    if (!isSpot(g)) { run = []; continue; }
    const whose = g.t.split(': ')[0];
    if (run.includes(whose) && !twice++) bad(`two of ${whose}'s in one stretch of spots at ${fmt(g.s)}`);
    run.push(whose);
  }
  const heard = segs.filter((g) => g.id === 'slates');
  if (new Set(heard.map((g) => g.f)).size !== slates.length || !segs.some((g) => g.id === 'colas')) bad(`the week plays ${heard.length} spots cut off a slate`);
  for (const g of heard) {
    const lv = LV.slates[g.f] || [0, 0, SLATE[1]], from = Math.max(SLATE[0], lv[1]), to = Math.min(SLATE[1], lv[2]);
    if (g.skip !== from || g.out !== to || g.d !== Math.ceil(to - from) + GAP) { bad(`${g.f} plays from ${g.skip} to ${g.out} s in ${g.d} s, not from ${from} to ${to}`); break; }
  }
}
// One program a slot, in the schedule's lists, from its first piece to its last.
{
  const sch = makeScheduler(P), base = weekStart(week), list = sch.between(S, base, base + L);
  const progs = list.filter((x) => x.seg.k === 'prog');
  if (progs.length !== P.talk_clear.length) bad(`the schedule lists ${progs.length} programs for ${P.talk_clear.length} slots`);
  for (const x of progs) {
    const sl = P.talk_clear.find((y) => y.items.some((it) => it.id === x.seg.id)), mine = segs.filter((g) => g.k === 'prog' && g.id === x.seg.id);
    const last = mine[mine.length - 1];
    if (x.end - base < last.s + last.d) bad(`${sl.sh} ${sl.dt}: listed as ending at ${fmt(x.end - base)}, before its last piece ends at ${fmt(last.s + last.d)}`);
    // listed from its slot's start, the top of the hour, its opening break with it (a newspaper's radio column's 1:00)
    if (x.at - base !== sl.a) bad(`${sl.sh} ${sl.dt}: listed from ${fmt(x.at - base)}, not its slot's start ${fmt(sl.a)}`);
    // on now from the slot's start to its last piece's end: in its opening break, its pieces and its own breaks
    for (const t of [sl.a + 1, sl.a + 200, ...segs.filter((g) => g.pi === -1 && g.s > sl.a && g.s < last.s).slice(0, 3).map((g) => g.s + 1), last.s + last.d - 1]) {
      const c = sch.current(S, base + t);
      if (!c.inProg || !c.head || c.head.id !== x.seg.id || c.at !== base + sl.a) bad(`${sl.sh} ${sl.dt}: at ${fmt(t)}, not on now from ${fmt(sl.a)} (${c.inProg ? 'on now from ' + fmt(c.at - base) : 'between programs'})`);
    }
    const up = sch.upcoming(S, base + sl.a + 1, 1)[0];
    if (up && up.seg.id === x.seg.id && up.at === x.at) bad(`${sl.sh} ${sl.dt}: still listed as next once it has started`);
  }
}
// What's next, up to a bound: only the starts before it, and no later week asked for unless the bound reaches into it
// (the page's card and rows list what's next a day ahead at most, since they give its time alone, and fetch a later
// week only when the clock or the Radio Log needs it).
{
  const spy = () => { const asked = []; return { asked, sch: makeScheduler(P, { wants: (w) => { asked.push(w); return false; } }) }; };
  const base = weekStart(week), t = base + P.talk_clear[0].a + 60, all = makeScheduler(P).upcoming(S, t, 3);
  const got = makeScheduler(P).upcoming(S, t, 3, all[1].at);
  if (got.length !== 1 || got[0].at !== all[0].at) bad(`what's next before the second start: ${got.map((x) => fmt(x.at - base)).join(', ') || 'none'}`);
  const end = weekStart(week + 1), a = spy();
  a.sch.upcoming(S, end - 3600, 2, end - 60);
  if (a.asked.some((w) => w > week)) bad(`what's next to a bound inside the week asked for week ${a.asked.join(', ')}`);
  const b = spy();
  b.sch.upcoming(S, end - 3600, 2, end + 2 * DAY);
  if (!b.asked.includes(week + 1)) bad("what's next to a bound in the next week didn't ask for it");
  // the next week still to come (opt.waiting): what's next to a bound stops at the turn of the week, asking for nothing;
  // with no bound (the clock's own wants) it still asks
  const asked = [], waiting = (w) => w > week, sch = makeScheduler(P, { waiting, wants: (w) => { asked.push(w); return w > week; } });
  const c = sch.upcoming(S, end - 3600, 2, end + 2 * DAY), d = makeScheduler(P).upcoming(S, end - 3600, 2, end + 2 * DAY).filter((x) => x.at < end);
  if (asked.some((w) => w > week) || c.some((x) => x.at >= end) || c.length !== d.length) bad(`what's next to a bound, the next week still to come: asked for ${asked.join(', ') || 'none'}, listed ${c.map((x) => fmt(x.at - base)).join(', ')}`);
  const e = []; makeScheduler(P, { waiting, wants: (w) => { e.push(w); return false; } }).upcoming(S, end - 3600, 2);
  if (!e.includes(week + 1)) bad("what's next with no bound, the next week still to come, didn't ask for it");
  // the Radio Log's day to the turn of the week lists nothing of the next and doesn't ask for it; a day past the turn does
  const f = spy(), g = spy();
  f.sch.between(S, end - 3 * 3600, end);
  g.sch.between(S, end - 3 * 3600, end + 3600);
  if (f.asked.some((w) => w > week) || !g.asked.includes(week + 1)) bad(`the Radio Log's day to the turn of the week asked for ${f.asked.join(', ') || 'none'}; past it, ${g.asked.join(', ') || 'none'}`);
}
// The same catalog, the same week.
if (JSON.stringify(buildStation(S, week, withBreak(applyGap(applyLevels(parseCatalog(C), LV), GAP), PB))) !== JSON.stringify(segs)) bad('the same catalog gives a different week');
// What the breaks hold: the fill, the liner where the show comes back, little interval signal.
{
  const inShow = segs.filter((g) => g.pi === -1), interval = inShow.filter((g) => g.k === 'interval').reduce((a, g) => a + g.d, 0), all = inShow.reduce((a, g) => a + g.d, 0);
  if (interval > 0.05 * all) bad(`${interval} s of the shows' ${all} s of breaks is the interval signal`);
  const liners = segs.filter((g, i) => g.k === 'imaging' && segs[i + 1] && segs[i + 1].k === 'prog').length, returns = segs.filter((g, i) => g.k === 'prog' && g.pi > 0 && segs[i - 1].k !== 'prog').length;
  if (liners < returns) bad(`${returns} returns from a break, ${liners} with the liner before them`);
}
// The news (newsBlock): the same week with each day's newscasts but Wednesday's, on a station whose line names its own
// newscast. The shows play exactly as they did without it: the news takes the place of fill alone. At each top of the
// hour whose break runs at least 5:20 past :00, right after the legal ID: the network's 2:00, the station's 2:00, the
// commercials, its weather 1:00, then the fill or the liner; at the half hour, in a break that holds it from :29:50 (or
// its own start, up to :31:00): the network's 1:00, the station's 1:00, the commercials, the weather 1:00. Every other
// day's pieces run short of those (their recordings' lengths, as tools/news/record.py lists them): each takes its own
// length, the commercials the rest, and the weather ends where it does on a day whose pieces fill their slots. Every
// piece on the day it airs, Eastern, and the times its takes say within 90 seconds of when they're said; none on a day
// without news, none at the half hour on a clock with no break there, none on a station whose line names no newscast.
let newsSegs = 0;
const NEWS_KEYS = ['nnd-top', 'nnd-bottom', 'wx1-top', 'wx1-bottom', 'wx1-wx'];
// The Eastern wall clock at moment T, from the platform's own time zone data (not the engine's arithmetic).
const ET = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
const wall = (T) => { const p = Object.fromEntries(ET.formatToParts(new Date(T * 1000)).map((x) => [x.type, x.value])); return { dy: `${p.year}-${p.month}-${p.day}`, h: +p.hour, m: +p.minute, s: +p.second }; };
function newsWeek(wk, label) {
  const base = weekStart(wk), Lw = weekLen(wk), d = {};
  for (let i = -1; i <= 8; i++) {
    const dy = wall(base + i * DAY + 12 * HOUR).dy;
    // every other day's pieces shorter than their slots: 107.3 s at the top, 51 and 47.2 at the half hour and the weather
    const short = i % 2 === 0, took = (k) => (k.endsWith('top') ? '|107.3' : k.endsWith('wx') ? '|47.2' : '|51');
    if (i !== 2) d[dy] = { src: dy.replace(/^\d{4}/, '1999'), p: Object.fromEntries(NEWS_KEYS.filter((k) => i !== 3 || k !== 'wx1-wx').map((k) => [k, `${dy}/${k}.mp3|${k.endsWith('top') ? 104 : 44}${short ? took(k) : ''}`])) };
  }
  const full = (dy) => !!d[dy] && NEWS_KEYS.every((k) => d[dy].p[k]); // Thursday's without its weather: no news either
  const lenOf = (g, most) => { const l = +d[g.dy].p[g.nw].split('|')[2]; return l ? Math.min(most, Math.ceil(l)) : most; };
  const withNews = (days) => withBreak(applyGap(applyLevels(parseCatalog(Object.assign({}, C, { news: { d: days } })), LV), GAP), PB);
  const PN = withNews(d), filled = JSON.parse(JSON.stringify(d).replace(/(\.mp3\|\d+)\|[\d.]+/g, '$1')); // every piece its slot
  const SN = Object.assign({}, S, { news: 'wx1' }), plain = buildStation(S, wk, withBreak(applyGap(applyLevels(parseCatalog(C), LV), GAP), PB));
  const got = buildStation(SN, wk, PN), fmtW = (s) => { const w = wall(base + s); return `${w.dy} ${String(w.h).padStart(2, '0')}:${String(w.m).padStart(2, '0')}:${String(w.s).padStart(2, '0')}`; };
  // the weather ends where it does on days whose pieces fill their slots: the commercials before it take up the rest
  const wxEnds = (list) => list.filter((g) => g.nw === 'wx1-wx').map((g) => g.s + g.d);
  if (JSON.stringify(wxEnds(got)) !== JSON.stringify(wxEnds(buildStation(SN, wk, withNews(filled))))) bad(`${label}: a short piece moves the weather's end`);
  if (!got.some((g) => g.k === 'news' && g.d % 60)) bad(`${label}: no piece shorter than its slot`);
  if (buildStation(S, wk, PN).some((g) => g.k === 'news')) bad(`${label}: news on a station whose line names no newscast`);
  // the week whole, the legal ID at every top of the hour
  let t = 0;
  for (const g of got) { if (g.s !== t) { bad(`${label}: a segment at ${fmtW(g.s)} where the last ended at ${fmtW(t)}`); break; } t = g.s + g.d; }
  if (t !== Lw) bad(`${label}: the week ends at ${t} s, not ${Lw}`);
  const ids = got.filter((g) => g.k === 'id');
  if (ids.length !== Lw / HOUR || ids.some((g) => g.s % HOUR)) bad(`${label}: ${ids.length} legal IDs, not one at each of ${Lw / HOUR} tops of the hour`);
  // the shows as they were
  const progs = (list) => JSON.stringify(list.filter((g) => g.k === 'prog').map((g) => [g.s, g.d, g.f, g.skip, g.out]));
  if (progs(got) !== progs(plain)) bad(`${label}: the news moves the shows`);
  const isFill = (g) => isSpot(g) || g.k === 'interval';
  got.forEach((g, i) => {
    if (g.k !== 'news') return;
    newsSegs++;
    const w = wall(base + g.s), hr = w.h % 12 || 12;
    if (g.dy !== w.dy || g.hr !== hr) bad(`${label}: ${g.nw} at ${fmtW(g.s)} says it's the news of ${g.dy} at ${g.hr} o'clock`);
    if (!full(g.dy)) bad(`${label}: ${g.nw} at ${fmtW(g.s)} on a day without all its news`);
    if (!['nnd-top', 'nnd-bottom'].includes(g.nw)) return;
    // the block: network, station, commercials, weather
    const top = g.nw === 'nnd-top', len = top ? 120 : 60, own = got[i + 1];
    if (g.d !== lenOf(g, len) || !own || own.k !== 'news' || own.nw !== (top ? 'wx1-top' : 'wx1-bottom') || own.d !== lenOf(own, len)) return bad(`${label}: at ${fmtW(g.s)}, ${g.nw} (${g.d} s) then ${own ? own.nw || own.k : 'nothing'}`);
    let j = i + 2; while (got[j] && isFill(got[j])) j++;
    const wx = got[j];
    if (!wx || wx.nw !== 'wx1-wx' || wx.d !== lenOf(wx, 60) || wx.h !== g.h) return bad(`${label}: the ${g.h} of the hour's news at ${fmtW(g.s)} ends without its weather (${wx ? wx.nw || wx.k : 'nothing'})`);
    const slack = 2 * len + 60 - (g.d + own.d + wx.d); // what the pieces leave of their slots, for the commercials
    if (got[j - 1] && isFill(got[j - 1]) && wx.s - (own.s + own.d) > 60 + slack) bad(`${label}: ${wx.s - (own.s + own.d)} s of commercials before the weather at ${fmtW(wx.s)}`);
    // where it starts: right after the legal ID at :00, or in the half hour's window
    const start = wall(base + g.s), into = start.m * 60 + start.s;
    if (top && !(got[i - 1].k === 'id' && into === PB)) bad(`${label}: the top of the hour's news at ${fmtW(g.s)}, not right after the legal ID`);
    if (!top && (into < 1790 || into > 1860)) bad(`${label}: the half hour's news at ${fmtW(g.s)}`);
    // what comes before it at the half hour: nothing of the show since the break began
    if (!top && !(isFill(got[i - 1]) || got[i - 1].k === 'prog')) bad(`${label}: the half hour's news at ${fmtW(g.s)} after a ${got[i - 1].k}`);
    // the times the station's takes say: the open as it starts, the close as it ends, the weather's close as it ends
    const said = (mm, T) => { const w2 = wall(base + T), at = (w2.m * 60 + w2.s) - mm * 60; return Math.abs(at) <= 90; };
    if (!said(top ? 2 : 31, own.s) || !said(top ? 4 : 32, own.s + own.d) || !said(top ? 6 : 34, wx.s + wx.d)) bad(`${label}: the ${g.h} of the hour's takes at ${fmtW(own.s)} to ${fmtW(wx.s + wx.d)} say :${top ? '02, :04 and :06' : '31, :32 and :34'}`);
    // after the weather: the liner and the show, or the fill
    const after = got[j + 1];
    if (after && !(after.k === 'imaging' || isFill(after) || after.k === 'id')) bad(`${label}: a ${after.k} right after the weather at ${fmtW(wx.s)}`);
  });
  // a top of the hour on a day with news, its break long enough, has its news; one too short, or on a day without, has none
  for (const g of ids) {
    const i = got.indexOf(g), w = wall(base + g.s), next = got.findIndex((x, k) => k > i && (x.k === 'prog' || x.k === 'id'));
    const back = next < 0 ? Lw : got[next].s, liner = next > 0 && got[next].k === 'prog' && got[next - 1].k === 'imaging' ? PB : 0;
    const room = back - liner - (g.s + g.d), has = got[i + 1] && got[i + 1].nw === 'nnd-top';
    if (full(w.dy) && room >= 300 && !has) bad(`${label}: no news at ${fmtW(g.s)}, its break ${room} s past the ID`);
    if ((!full(w.dy) || room < 300) && has) bad(`${label}: news at ${fmtW(g.s)}, ${full(w.dy) ? `its break ${room} s past the ID` : 'a day without all its news'}`);
  }
  // the half hour: the clock with no break there has no news there; a clock with one has it on each day with news
  const slotsOf = (sh) => P.talk_clear.filter((x) => x.sh === sh && x.e <= Lw);
  for (const sl of slotsOf('half')) if (got.some((g) => g.nw === 'nnd-bottom' && g.s >= sl.a && g.s < sl.e)) bad(`${label}: news at the half hour in ${sl.sh}, whose clock has no break there`);
  const fri = P.talk_clear.find((x) => x.dt === '1998-12-18'); // no pauses: it stops at the marks themselves, :29:50 its break
  if (fri.e <= Lw && full(wall(base + fri.a).dy) && got.filter((g) => g.nw === 'nnd-bottom' && g.s >= fri.a && g.s < fri.e).length < 3) bad(`${label}: Friday's night, on its marks, hasn't the half hour's news in its hours`);
  return got;
}
const newsDec = newsWeek(week, 'the news');
if (!newsDec.some((g) => g.nw === 'nnd-top') || !newsDec.some((g) => g.nw === 'nnd-bottom')) bad('the news: no top or no half hour of the hour news in the week');
// the week the clocks change (Sunday 14 March 2027, 2 AM Eastern): 167 hours, the hours after it an hour on
newsWeek(weekOf('2027-03-08'), 'the news, the week the clocks change');
// The daytimer's news (dayNews, the owner's calls for KOTW): a station whose line gives its newscast's times too (newsAt,
// Central, Monday to Friday). At each top of the hour whose break holds it, right after the legal ID: the network's 2:00,
// 30 to 66 seconds of commercials, the station's own 3:00 where the hour is one of its times, its weather 1:00. At each
// of its other times a break holds, its own newscast, from the time to eight minutes past it, once; none on a weekend.
// None at all in a game (nn), only the legal ID on the hour, and again once it's over. A day airs what it has: one
// without the weather has the rest. The shows play exactly as they do without it.
{
  const wkD = weekOf('2027-04-26'), base = weekStart(wkD), Lw = weekLen(wkD), ct = (day, h, m = 0) => day * DAY + (h + 1) * HOUR + m * 60; // Central, an hour behind Eastern
  const CT = new Intl.DateTimeFormat('en-US', { timeZone: 'America/Chicago', weekday: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
  const central = (x) => { const p = Object.fromEntries(CT.formatToParts(new Date((base + x) * 1000)).map((y) => [y.type, y.value])); return { wd: p.weekday, m: +p.hour * 60 + +p.minute, s: +p.second, at: `${p.weekday} ${p.hour}:${p.minute}:${p.second}` }; };
  const morning = recording('day-morning', 'morning.mp3', 3 * HOUR), noon = recording('day-noon', 'noon.mp3', 1500), long = recording('day-game', 'game.mp3', 9400), short = recording('day-game', 'short.mp3', 7800);
  const own = (i, f, d, cuts) => cuts.map(([r0, r1, due]) => ({ i, e: `${f}|${d}|A recording|${r0}|${r1}`, due }));
  const sl = [];
  for (let d = 0; d < 5; d++) sl.push({ a: ct(d, 6), e: ct(d, 9), sh: 'morning', dt: `2014-04-2${8 + d % 2}`, p: own('day-morning', morning, 3 * HOUR, [0, 1, 2].flatMap((h) => [[h * HOUR + 300, h * HOUR + 2670, h * HOUR + 300], [h * HOUR + 2900, h * HOUR + 3540, h * HOUR + 2900]])) });
  sl.push({ a: ct(0, 9), e: ct(0, 11), sh: 'talk', dt: '2011-04-25', p: episode('day-talk', 6400) }); // on its clock, no break at :15 or :45
  sl.push({ a: ct(1, 12), e: ct(1, 13), sh: 'morning', dt: '2011-04-26', p: own('day-noon', noon, 1500, [[0, 540, 330], [540, 1500, 1150]]) }); // its break from :14:32 to :19:10
  sl.push({ a: ct(1, 18), e: ct(1, 21), sh: 'game', dt: '2012-04-26', p: own('day-game', long, 9400, [[0, 9400, 300]]) });
  sl.push({ a: ct(5, 13), e: ct(5, 17), sh: 'game', dt: '2012-04-28', p: own('day-game', short, 7800, [[0, 7800, 300]]) }); // over at 3:15, an hour and three quarters before its slot
  const CD = Object.assign({ ads: { e: [] } }, SKELETON, { day: { sh: { morning: { n: 'A morning show', a: 'Two hosts', c: [[0, 300, 'top']] }, talk: { n: 'A talk hour', a: 'A host', c: [[0, 300, 'top']] }, game: { n: 'A game', a: 'KXXX Sports', nn: 1 } }, sl, fl: C.clear.fl } });
  const KEYS = ['nnd-top', 'loc-day', 'loc-wx'], days = {};
  for (let i = 0; i < 7; i++) days[wall(base + i * DAY + 12 * HOUR).dy] = { src: '1999-04-26', p: Object.fromEntries(KEYS.filter((k) => (k !== 'loc-day' || i < 5) && !(i === 3 && k === 'loc-wx')).map((k) => [k, `${i}/${k}.mp3|50${i % 2 ? '|' + { 'nnd-top': 111.2, 'loc-day': 171.8, 'loc-wx': 52.1 }[k] : ''}`])) };
  const SD = { key: 'day', type: 'talk', call: 'KXXX', name: 'The daytimer', fill: [], news: 'loc', newsAt: ['06:45', '07:45', '08:45', '12:15', '16:00', '17:00'] };
  const parts = (cat) => withBreak(applyGap(applyLevels(parseCatalog(cat), LV), GAP), PB), got = buildStation(SD, wkD, parts(Object.assign({}, CD, { news: { d: days } }))), plain = buildStation(SD, wkD, parts(CD));
  const progs = (list) => JSON.stringify(list.filter((g) => g.k === 'prog').map((g) => [g.s, g.d, g.f, g.skip, g.out]));
  if (progs(got) !== progs(plain)) bad('the daytimer: its news moves its shows');
  if (plain.some((g) => g.k === 'news')) bad('the daytimer: news in a week without any');
  let t = 0;
  for (const g of got) { if (g.s !== t || !(g.d > 0)) { bad(`the daytimer: a segment at ${central(g.s).at} where the last ended at ${central(t).at}`); break; } t = g.s + g.d; }
  if (t !== Lw) bad(`the daytimer: the week ends at ${t} s, not ${Lw}`);
  const took = (g) => Math.ceil(+(days[g.dy].p[g.nw].split('|')[2] || { 'nnd-top': 120, 'loc-day': 180, 'loc-wx': 60 }[g.nw]));
  const inGame = (x) => sl.filter((y) => y.sh === 'game').some((y) => { const ps = got.filter((g) => g.k === 'prog' && g.s >= y.a && g.s < y.e); return x >= y.a && x < ps[ps.length - 1].s + ps[ps.length - 1].d; });
  let tops = 0, owns = 0;
  got.forEach((g, i) => {
    if (g.k === 'news') {
      newsSegs++;
      if (g.d !== took(g)) bad(`the daytimer: ${g.nw} at ${central(g.s).at} takes ${g.d} s, not ${took(g)}`);
      if (inGame(g.s)) bad(`the daytimer: ${g.nw} at ${central(g.s).at}, in a game`);
      if (g.nw === 'loc-day') {
        const w = central(g.s), want = SD.newsAt.map((x) => +x.slice(0, 2) * 60 + +x.slice(3)).find((m) => { const late = w.m * 60 + w.s - m * 60; return late >= 0 && late <= (m % 60 ? 480 : 12 + 120 + 68); });
        owns++;
        if (want == null || /Sat|Sun/.test(w.wd)) bad(`the daytimer: its own news at ${w.at}`);
      }
    }
    if (g.k !== 'id' || inGame(g.s)) return;
    const w = central(g.s), dy = wall(base + g.s).dy, next = got.findIndex((x, k) => k > i && (x.k === 'prog' || x.k === 'id')), back = next < 0 ? Lw : got[next].s - (got[next].k === 'prog' ? PB : 0);
    const own = !/Sat|Sun/.test(w.wd) && [960, 1020].includes(w.m), want = KEYS.filter((k) => days[dy].p[k] && (k !== 'loc-day' || own)), need = want.reduce((a, k) => a + { 'nnd-top': 120, 'loc-day': 180, 'loc-wx': 60 }[k], 60);
    if (back - (g.s + g.d) < need) return;
    tops++;
    if (got[i + 1].nw !== 'nnd-top') { bad(`the daytimer: ${w.at}, the network's news not right after the legal ID`); return; }
    let j = i + 2, ads = 0; const seen = ['nnd-top'];
    while (got[j] && isSpot(got[j]) && ads + got[j].d <= 66) ads += got[j++].d;
    while (got[j] && got[j].k === 'news') seen.push(got[j++].nw);
    if (seen.join() !== want.join()) bad(`the daytimer: at ${w.at}, ${seen.join(', ')}, not ${want.join(', ')}`);
    if (ads < 30) bad(`the daytimer: ${ads} s of commercials after the network's news at ${w.at}`);
  });
  // its own news: 6:45, 7:45 and 8:45 in the morning show's breaks, 12:15 in Tuesday's and in the empty noons, 4 and 5 PM
  if (owns !== 5 * 6) bad(`the daytimer: ${owns} of its own newscasts in the week, not 30`);
  if (tops < 7 * 24 - 8) bad(`the daytimer: news at ${tops} tops of the hour`);
}
// A pirate (a station marked free: 87.9 and 558, the owner's calls of 27 Dec 2026): a slot is its station break and then its
// recordings straight through, over any top of the hour, the first at its slot's start plus the break, one program to the
// schedule's lists. The break introduces a recording of another station's, the pirate's own name first (fr, its fourth
// part); before its own it's the ID on the hour and a sweeper off it. A recording longer than its slot stops at the last
// pause near the slot's end. What a slot leaves is a sweeper, where there's room, and the station's short pieces.
{
  const wkP = weekOf('2027-01-04'), Lw = weekLen(wkP), h = (day, x) => day * DAY + Math.round(x * HOUR);
  const rec = (f, d) => ({ i: 'pirates', e: `${recording('pirates', f, d)}|${d}|Who's on` });
  const sl = [
    { a: 0, e: h(0, 3), sh: 'ship', dt: '1973-01-07', p: [rec('three-hours.mp3', 10780)] },
    { a: h(0, 3), e: h(0, 5), sh: 'own', dt: '2011-01-03', p: [rec('too-long.mp3', 7190)] },
    { a: h(0, 5), e: h(0, 6.5), sh: 'ship', dt: '1966', p: [rec('side-a.mp3', 1800), rec('side-b.mp3', 2400)] },
    { a: h(0, 6.5), e: h(0, 7), sh: 'own', dt: '', p: [rec('half-past.mp3', 1770)] },
    { a: h(0, 9.25), e: h(0, 11), sh: 'ship', dt: '', p: [rec('no-date.mp3', 5000)] },
  ];
  const CP = Object.assign({ ads: { e: [] } }, SKELETON, { free: { sh: { ship: { n: 'Radio Caroline', a: 'aboard the Mi Amigo', fr: 'caroline' }, own: { n: 'Pirate Cat Radio', a: 'San Francisco' } }, sl, fl: [{ i: 'drops', k: 'ad', e: spots.slice(0, 30) }] } });
  const PP = withBreak(applyGap(applyLevels(parseCatalog(CP), LV), GAP), PB), SP = { key: 'free', type: 'talk', call: '558', name: '558', free: true, fill: [] }, got = buildStation(SP, wkP, PP);
  let t = 0;
  for (const g of got) { if (g.s !== t || !(g.d > 0) || g.d !== Math.round(g.d)) { bad(`the pirate: a segment of ${g.d} s at ${fmt(g.s)} where the last ended at ${fmt(t)}`); break; } t = g.s + g.d; }
  if (t !== Lw) bad(`the pirate: the week ends at ${t} s, not ${Lw}`);
  const ids = got.filter((g) => g.k === 'id').map((g) => g.s);
  if (ids.join() !== String(h(0, 3))) bad(`the pirate: its ID at ${ids.map(fmt).join(', ') || 'no time'}, not before its own show on the hour alone`);
  for (const x of sl) {
    const i = got.findIndex((g) => g.s === x.a), br = got[i], pieces = got.filter((g) => g.k === 'prog' && g.s >= x.a && g.s < x.e), label = `the pirate, ${fmt(x.a)}`, ship = x.sh === 'ship';
    if (!br || br.d !== PB || br.k !== (!ship && x.a % HOUR === 0 ? 'id' : 'imaging')) { bad(`${label}: its slot opens with ${br ? `${br.d} s of ${br.k}` : 'nothing'}`); continue; }
    if (JSON.stringify(br.fr || null) !== JSON.stringify(ship ? ['caroline', x.dt.slice(0, 4), '', 1] : null)) bad(`${label}: its break introduces ${JSON.stringify(br.fr)}`);
    if (pieces.length !== x.p.length || pieces[0].s !== x.a + PB || pieces[0].at0 !== x.a || pieces.some((g, k) => g.pi !== k || (k && g.s !== pieces[k - 1].s + pieces[k - 1].d))) bad(`${label}: ${pieces.map((g) => `${g.f} at ${fmt(g.s)} (${g.pi})`).join(', ')}`);
    pieces.forEach((g, k) => {
      const d = +x.p[k].e.split('|')[1], cut = PB + GAP + d > x.e - x.a;
      if (!cut && (g.skip !== 0 || g.out !== d)) bad(`${label}: ${g.f} plays ${g.skip} to ${g.out} of its ${d} s`);
      if (cut && !(LV.pirates[g.f][4].includes(g.out) && x.e - (g.s + g.d) >= 1 && x.e - (g.s + g.d) <= TALK_FREE)) bad(`${label}: ${g.f}, too long for its slot, stops at ${g.out}, ${x.e - (g.s + g.d)} s before the slot's end`);
    });
    const last = pieces[pieces.length - 1], left = got.filter((g) => g.s >= last.s + last.d && g.s < x.e), room = x.e - last.s - last.d;
    if (left.some((g) => !isSpot(g) && g.k !== 'imaging' && g.k !== 'interval') || (left[0] && (left[0].k === 'imaging') !== (room >= 2 * PB))) bad(`${label}: the ${room} s it leaves are ${left.map((g) => g.k).join(', ')}`);
    if (room > 300 && !left.some(isSpot)) bad(`${label}: ${room} s left, and none of the station's short pieces`);
  }
}
// Shops' tapes (a station marked tapes: 107.9, the owner's call of 2 Jan 2027) play straight through as a pirate's do, but it has
// a license: the break introduces every tape with the station's name first, and each second its week gives for a legal ID
// (ids, by the tape's own time) is carried softly where it falls in what's played, counted on through the week.
{
  const wkS = weekOf('2027-01-18'), Lw = weekLen(wkS);
  const rec = (f, d, cut, ids) => ({ i: 'shops', e: `${recording('shops', f, d)}|${d}|The October tape${cut ? '|' + cut.join('|') : ''}`, ids });
  const sl = [
    { a: 0, e: 5600, sh: 'kmart', dt: '1992-02-02', p: [rec('tape.mp3', 5400, null, [3588.4, 5395])] }, // the second would outlast the tape
    { a: 5600, e: 11000, sh: 'kresge', dt: '1960s', p: [rec('reel.mp3', 7000, [100, 2100], [50, 1650.2]), rec('reel.mp3', 7000, [2200, 5300], [5100])] },
    { a: 11000, e: Lw, sh: 'kmart', dt: '', p: [rec('no-date.mp3', 5000)] },
  ];
  const CS = Object.assign({ ads: { e: [] } }, SKELETON, { shops: { sh: { kmart: { n: 'Kmart', a: 'Troy, Michigan', fr: 'kmart', w: 'Played in stores' }, kresge: { n: 'Kresge', a: 'Detroit', fr: 'kresge' } }, sl, fl: [{ i: 'aisles', k: 'ad', e: spots.slice(0, 30) }] }, pw: { from: '2027-01-18', s: { shops: [[0, Lw, 'kmart', '', 0]] } } });
  const PS = withBreak(applyGap(applyLevels(parseCatalog(CS), LV), GAP), PB), SS = { key: 'shops', type: 'talk', call: 'WXXX', name: 'Aisle Seven', tapes: true, fill: [] }, got = buildStation(SS, wkS, PS);
  let t = 0;
  for (const g of got) { if (g.s !== t || !(g.d > 0) || g.d !== Math.round(g.d)) { bad(`the shops: a segment of ${g.d} s at ${fmt(g.s)} where the last ended at ${fmt(t)}`); break; } t = g.s + g.d; }
  if (t !== Lw) bad(`the shops: the week ends at ${t} s, not ${Lw}`);
  const intros = got.filter((g) => g.fr).map((g) => [g.s, g.k, ...g.fr]);
  if (JSON.stringify(intros) !== JSON.stringify([[0, 'imaging', 'kmart', '1992', '', 1], [5600, 'imaging', 'kresge', '1960s', '', 1], [11000, 'imaging', 'kmart', '', '', 1]])) bad(`the shops: the tapes are introduced by ${JSON.stringify(intros)}`);
  const named = got.filter((g) => g.k === 'imaging' && !g.fr);
  if (got.filter((g) => g.fr).some((g, i) => g.n !== i) || named.length !== 3 || named.some((g, i) => g.n !== i)) bad("the shops: the introductions' legal IDs and the sweepers don't each keep their turns");
  if (got.filter((g) => g.pr).map((g) => [g.n, g.fr].join()).join(' ') !== '1,') bad(`the shops: every other sweeper, not counting the introductions, can be a promo: ${JSON.stringify(got.filter((g) => g.pr).map((g) => [g.s, g.n, g.fr]))}`);
  const soft = got.filter((g) => g.sid).map((g) => [g.f, g.skip, JSON.stringify(g.sid)]), want = [['tape.mp3', 0, `[[${GAP + 3588},0]]`], ['reel.mp3', 100, `[[${GAP + 1550},1]]`], ['reel.mp3', 2200, `[[${GAP + 2900},2]]`]];
  if (JSON.stringify(soft) !== JSON.stringify(want)) bad(`the shops: legal IDs over the tapes at ${JSON.stringify(soft)}`);
  if (got.some((g) => 'ids' in g)) bad('the shops: a tape takes its list of legal IDs into the schedule');
  if (got.some((g) => g.k === 'prog' && g.did !== (g.x === 'Kmart' ? 'Played in stores' : undefined))) bad("the shops: a tape's card doesn't say what it did on its date");
  if (got.some((g) => g.k === 'id') || !got.some((g, i) => isSpot(g) && got[i - 1].k === 'imaging')) bad('the shops: between two tapes, no name and announcements');
}
// A run of spots with days of its own (w, a Christmas commercial's) airs on them alone, every one of them, soon after
// they begin; the week's other spots air as they would, and nothing of the shows moves.
{
  const wkX = weekOf('2026-12-21'), xmas = [0, 1, 2].map((i) => `xmas-${i}.mp3|30|Store ${i}: Christmas|1999`), eve = ['eve.mp3|30|Hotel: New Year’s Eve|1999'];
  const CX = Object.assign({}, C, { clear: Object.assign({}, C.clear, { fl: C.clear.fl.concat({ i: 'xmas', k: 'ad', w: ['11-20', '12-24'], e: xmas }, { i: 'eve', k: 'ad', w: ['12-26', '12-31'], e: eve }) }) });
  const got = buildStation(S, wkX, withBreak(applyGap(applyLevels(parseCatalog(CX), LV), GAP), PB)), base = weekStart(wkX);
  const days = (id) => got.filter((g) => g.id === id).map((g) => ({ f: g.f, dy: wall(base + g.s).dy.slice(5) })), x = days('xmas'), e = days('eve');
  if (x.some((g) => g.dy > '12-24') || new Set(x.map((g) => g.f)).size !== 3) bad(`the Christmas spots air on ${[...new Set(x.map((g) => g.dy))].join(', ')}, ${new Set(x.map((g) => g.f)).size} of 3`);
  if (!e.length || e.some((g) => g.dy < '12-26') || e[0].dy !== '12-26') bad(`the New Year's Eve spot airs on ${e.map((g) => g.dy).join(', ') || 'no day'}, not from 26 December`);
  const shows = (list) => JSON.stringify(list.filter((g) => g.k === 'prog').map((g) => [g.s, g.f, g.skip, g.out]));
  if (shows(got) !== shows(buildStation(S, wkX, P))) bad('spots with days of their own move the shows');
  // What stands in for a recording that won't play (fillerFor) is what the breaks draw on, close to the gap's length, a
  // slate cut off as in a break; none of those with days of their own, as it isn't told the day.
  const PX = applyLevels(parseCatalog(CX), LV), SA = Object.assign({}, S, { fill: [['ads', 2]] }), PA = Object.assign(Object.create(PX), { ads: [{ k: 'ad', id: 'old', f: 'old.mp3', d: 61, t: 'An old commercial' }] });
  for (const secs of [90, 300, 900, 1700]) {
    const a = fillerFor(S, PX, secs, 7), total = a.reduce((x, g) => x + g.d, 0);
    if (total > secs || secs - total > 60) bad(`a stand-in for ${secs} s runs ${total} s`);
    if (a.some((g) => !isSpot(g) || g.days || (g.id === 'slates' && g.skip < SLATE[0]))) bad(`a stand-in for ${secs} s: ${a.filter((g) => !isSpot(g) || g.days || g.id === 'slates').map((g) => g.f).join(', ')}`);
  }
  if (![...Array(400).keys()].some((i) => fillerFor(SA, PA, 1700, i).some((g) => g.id === 'old')) || !fillerFor(SA, PA, 1700, 7).some((g) => g.id !== 'old')) bad("a stand-in leaves out the station's own commercials, or the pools its line names");
}
const n = segs.filter((g) => g.k === 'prog').length;
console.log(fail ? `${fail} failures` : `talk: ${P.talk_clear.length} nights on their clocks or own points, ${n} pieces, ${segs.filter((g) => g.k === 'id').length} legal IDs, ${newsSegs} newscasts: all held`);
process.exit(fail ? 1 : 0);
