// SPDX-License-Identifier: MPL-2.0
// Ottumwa's sun (src/engine/06-sun.js): when KOTW signs on and off, and when 840 is WEMP's (Matt's calls of 9 Dec 2026).
//   - Matt's figures: 21 June 2026, up about 5:37 AM and down about 8:45 PM; 21 December, up about 7:31 AM. (His 4:41 PM
//     for December's sunset is the year's earliest, about 8 December; the 21st's is 4:44.)
//   - Published tables for Ottumwa, within two minutes, since they differ among themselves by that much (each takes its
//     own coordinates and refraction): sunrisesunset.io's 27 July 2026 (6:01 AM, 8:32 PM) and shortest day (21 December,
//     9 h 13 min), its earliest sunrise (5:38 AM, 15 June) and latest sunset (8:47 PM, 27 June), and time.now's (5:37 AM,
//     8 June; 8:45 PM, 23 June).
//   - The year's turns: the earliest sunset in early December, the latest sunrise of standard time in early January, the
//     longest day at June's solstice and the shortest at December's.
//   - KOTW's day, every day for five years: on at the first whole minute at or after sunrise, off at the last at or
//     before sunset; 840 the daytimer's from the one to the other and the night station's otherwise, through every change
//     of the clocks.
//   - Central time as the time-zone database has it (America/Chicago), for 30 years.
//   node tools/test_sun.js
'use strict';
const { sunAt, centralOffset, ottumwaDay, daytimerDay, daytimerOn, holds, frameDaytimer, weekStart, weekLen, weekOf, DAY } = require('../src/engine.js');
let fail = 0;
const bad = (m) => { fail++; console.log('FAIL', m); };
const dayOf = (y, m, d) => Date.UTC(y, m - 1, d) / 1000 / DAY;
const local = (t) => (((t + centralOffset(t) * 60) % DAY) + DAY) % DAY; // seconds after Ottumwa's midnight
const clock = (s) => `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const ymd = (D) => new Date(D * DAY * 1000).toISOString().slice(0, 10);
// A moment within tol minutes of h:m local (a table's minute is rounded, so half a minute more).
const near = (label, t, h, m, tol) => { const got = local(t), want = h * 3600 + m * 60; if (Math.abs(got - want) > tol * 60 + 30) bad(`${label}: ${clock(got)}, not within ${tol} min of ${h}:${String(m).padStart(2, '0')}`); };
near('21 June 2026, sunrise (Matt)', sunAt(dayOf(2026, 6, 21), true), 5, 37, 1);
near('21 June 2026, sunset (Matt)', sunAt(dayOf(2026, 6, 21), false), 20, 45, 1);
near('21 December 2026, sunrise (Matt)', sunAt(dayOf(2026, 12, 21), true), 7, 31, 1);
near('27 July 2026, sunrise (sunrisesunset.io)', sunAt(dayOf(2026, 7, 27), true), 6, 1, 2);
near('27 July 2026, sunset (sunrisesunset.io)', sunAt(dayOf(2026, 7, 27), false), 20, 32, 2);
{
  const D = dayOf(2026, 12, 21), len = sunAt(D, false) - sunAt(D, true);
  if (Math.abs(len - (9 * 3600 + 13 * 60)) > 150) bad(`21 December 2026: ${clock(len)} of daylight, not about 9:13`);
}
// The year's turns, 2026 and into 2027.
{
  const days = [];
  for (let D = dayOf(2026, 1, 1); D < dayOf(2027, 3, 1); D++) { const rt = sunAt(D, true), st = sunAt(D, false); days.push({ D, rt, st, r: local(rt), s: local(st), len: st - rt, cst: centralOffset(rt) === -360 }); }
  const y26 = days.filter((x) => x.D < dayOf(2027, 1, 1)), pick = (xs, f, most) => xs.reduce((a, x) => ((most ? f(x) > f(a) : f(x) < f(a)) ? x : a));
  const between = (label, x, from, to) => { if (x.D < from || x.D > to) bad(`${label} on ${ymd(x.D)}, not between ${ymd(from)} and ${ymd(to)}`); };
  const er = pick(y26, (x) => x.r, false), ls = pick(y26, (x) => x.s, true), es = pick(y26, (x) => x.s, false);
  const lr = pick(days.filter((x) => x.cst && x.D >= dayOf(2026, 12, 1)), (x) => x.r, true);
  between('the earliest sunrise', er, dayOf(2026, 6, 7), dayOf(2026, 6, 16));
  near('the earliest sunrise (sunrisesunset.io, time.now)', er.rt, 5, 37, 2);
  between('the latest sunset', ls, dayOf(2026, 6, 22), dayOf(2026, 6, 28));
  near('the latest sunset (sunrisesunset.io, time.now)', ls.st, 20, 46, 2);
  between('the earliest sunset', es, dayOf(2026, 12, 4), dayOf(2026, 12, 12));
  near('the earliest sunset (Matt)', es.st, 16, 41, 1);
  between('the latest sunrise of standard time', lr, dayOf(2027, 1, 1), dayOf(2027, 1, 10));
  between('the longest day', pick(y26, (x) => x.len, true), dayOf(2026, 6, 19), dayOf(2026, 6, 23));
  between('the shortest day', pick(y26, (x) => x.len, false), dayOf(2026, 12, 19), dayOf(2026, 12, 23));
}
// KOTW's day, every day for five years, and who has 840 either side of each sign-on and sign-off.
for (let D = dayOf(2026, 1, 1); D < dayOf(2031, 1, 1); D++) {
  const [on, off] = daytimerDay(D), up = sunAt(D, true), down = sunAt(D, false), at = ymd(D);
  if (on % 60 || off % 60) bad(`${at}: sign-on ${on} or sign-off ${off} not on a whole minute`);
  if (on < up || on - up >= 60) bad(`${at}: signs on ${(on - up).toFixed(1)} s after sunrise`);
  if (off > down || down - off >= 60) bad(`${at}: signs off ${(down - off).toFixed(1)} s before sunset`);
  if (ottumwaDay(on) !== D || ottumwaDay(off) !== D) bad(`${at}: its day on the air isn't that day in Ottumwa`);
  if (daytimerOn(on - 1) || !daytimerOn(on) || !daytimerOn(off - 1) || daytimerOn(off)) bad(`${at}: 840 changes hands somewhere other than ${clock(local(on))} and ${clock(local(off))}`);
  if (fail > 20) break;
}
// Central time, held to the time-zone database for 30 years: every day at noon UTC, and a second either side of each change.
{
  const fmt = new Intl.DateTimeFormat('en-US', { timeZone: 'America/Chicago', timeZoneName: 'longOffset' });
  const tz = (t) => { const m = /GMT([+-])(\d\d):(\d\d)/.exec(fmt.format(new Date(t * 1000))); return m ? (m[1] === '-' ? -1 : 1) * (+m[2] * 60 + +m[3]) : 0; };
  let n = 0;
  for (let D = dayOf(2026, 1, 1); D < dayOf(2056, 1, 1); D++) {
    const t = D * DAY + 43200;
    if (centralOffset(t) !== tz(t)) { if (n++ < 3) bad(`${ymd(D)}: Central is ${centralOffset(t)} min from UTC here, ${tz(t)} in the time-zone database`); }
  }
  for (let y = 2026; y < 2056; y++) {
    for (let t = Date.UTC(y, 0, 1) / 1000; t < Date.UTC(y + 1, 0, 1) / 1000; t += 3600) {
      if (tz(t) === tz(t + 3600)) continue;
      for (const x of [t + 3599, t + 3600]) if (centralOffset(x) !== tz(x)) { if (n++ < 6) bad(`${new Date(x * 1000).toISOString()}: Central's change of the clocks is off by a second`); }
    }
  }
}
// Who has 840: the daytimer from its sign-on to its sign-off, the night station the rest, any other station always.
{
  const D = dayOf(2026, 12, 14), [on, off] = daytimerDay(D), day = { sun: 'day' }, night = { sun: 'night' }, other = {};
  for (const t of [on - 1, on, off - 1, off]) {
    if (holds(day, t) === holds(night, t)) bad(`${clock(local(t))}: both stations, or neither, have 840`);
    if (!holds(other, t)) bad('a station off the sun-shared frequency is off the air');
  }
  if (!holds(day, on) || holds(day, off) || holds(night, on) || !holds(night, off)) bad('840 changes hands the wrong way round');
}
// The daytimer's week as heard: off the air outside its days; each day its sign-on from the minute it may sign on, its
// own week between, cut to fit, its sign-off ending on the minute it must be off; a recording cut at its start plays
// on from where it would be by then. Weeks on standard time and on daylight time, and the week the clocks go back.
for (const monday of ['2026-12-14', '2027-06-21', '2027-11-01']) {
  const week = weekOf(monday), base = weekStart(week), L = weekLen(week);
  const so = [{ k: 'prog', id: 'so', f: 'announce.mp3', d: 40 }, { k: 'prog', id: 'so', f: 'anthem.mp3', d: 75 }];
  const sf = [{ k: 'prog', id: 'sf', f: 'announce-off.mp3', d: 35 }, { k: 'prog', id: 'sf', f: 'anthem.mp3', d: 75 }];
  // the station's own week: an hour-long recording each hour, starting 2 s into it after a 2 s load gap
  const own = [];
  for (let s = 0; s < L; s += 3600) own.push({ k: 'prog', id: 'show', f: `hour-${s / 3600}.mp3`, s, d: Math.min(3600, L - s), skip: 2, out: 3600, lead: 2 });
  const P = { signon_kotw: so, signoff_kotw: sf }, segs = frameDaytimer({ key: 'kotw', sun: 'day' }, week, P, own);
  let t = 0, days = 0;
  for (const g of segs) { if (g.s !== t || !(g.d > 0)) { bad(`${monday}: the week breaks at ${g.s} (want ${t})`); break; } t = g.s + g.d; }
  if (t !== L) bad(`${monday}: the week ends at ${t}, not ${L}`);
  for (let D = Math.floor(base / DAY) - 1; D * DAY < base + L; D++) {
    const [on, off] = daytimerDay(D).map((x) => x - base);
    if (off <= 0 || on >= L) continue;
    days++;
    const at = (x) => segs.find((g) => g.s <= x && x < g.s + g.d);
    if (at(on - 1).k !== 'off' || at(off).k !== 'off' && off < L) bad(`${ymd(D)}: on the air outside its sign-on and sign-off`);
    const first = segs.find((g) => g.s === on), last = segs.find((g) => g.s + g.d === off);
    if (!first || first.k !== 'signon' || first.f !== 'announce.mp3') bad(`${ymd(D)}: the day doesn't open with its sign-on at ${clock(local(on + base))}`);
    if (!last || last.k !== 'signoff' || last.f !== 'anthem.mp3') bad(`${ymd(D)}: the day doesn't end with the sign-off's anthem at ${clock(local(off + base))}`);
    const inner = segs.filter((g) => g.s >= on + 115 && g.s + g.d <= off - 110);
    if (inner.some((g) => g.k !== 'prog' || g.id !== 'show')) bad(`${ymd(D)}: something other than its own week between sign-on and sign-off`);
    const cut = inner[0];
    if (cut) { const o = own.find((g) => g.f === cut.f), want = o.skip + Math.max(0, cut.s - o.s - o.lead); if (Math.abs(cut.skip - want) > 1e-6 || cut.lead) bad(`${ymd(D)}: the recording cut at sign-on picks up at ${cut.skip}, not ${want}`); }
    const end = inner[inner.length - 1];
    if (end && end.out != null && end.out - end.skip > end.d + 1e-6) bad(`${ymd(D)}: the recording cut at sign-off runs past its stretch`);
  }
  if (days !== 7) bad(`${monday}: ${days} days on the air`);
}
console.log(fail ? `${fail} failures` : `sun: Ottumwa's sunrise and sunset, KOTW's sign-on and sign-off every day for five years, Central time for 30, who has 840, the daytimer's framed week: all held`);
process.exit(fail ? 1 : 0);
