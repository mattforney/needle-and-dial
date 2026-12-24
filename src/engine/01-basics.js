// SPDX-License-Identifier: MPL-2.0
// src/engine/01-basics.js, the first part of the schedule engine (src/engine.js): the week's clock, the Archive's
// addresses, the seeded shuffles, the pool a rotation draws from, where a break falls and what fits before it, and
// every feature's first week (FIRST).
//
// The stations and the schedule's settings are src/stations.json, one place for each (audit M5): for the page the
// build writes the table in where require() stands below; in Node, require() reads the file.
const TABLE = require('./stations.json');
const WEEK = 604800, EPOCH = Date.parse(TABLE.schedule.epoch.at) / 1000; // the first week's start: TABLE.schedule.epoch
// The weeks (audit C4, 4 Dec 2026). From the Monday TABLE.schedule.eastern.from, a week starts at Monday 00:00 Eastern
// time and follows daylight saving time, as US networks do: Eastern Standard Time (UTC−5) in winter, Eastern Daylight
// Time (UTC−4) from the second Sunday in March to the first Sunday in November. So the week with the second Sunday in
// March runs 167 hours, its Sunday's 2 AM hour skipped, and the week with the first Sunday in November 169, its 1 AM
// hour twice. The weeks before it started at Monday 00:00 Central Standard Time, 06:00 UTC, and the last of them ran
// 167 hours, to 11 PM Sunday Central. Either way a week starts on a whole hour of UTC, so the hour stays the
// schedule's unit: programs start on the hour, and the legal ID is at :00. Each week is built to its own length.
// The rules are written here rather than read from the browser's time-zone data, so that every browser counts the
// weeks alike, whatever its data's age; tools/test_engine.js holds them to the time-zone database for 30 years, where
// a change in the law would show.
//   weekStart(k): when week k starts, in seconds since 1970; weekLen(k): how long it runs; weekAt(t): the week a
//   moment falls in. tools/ndlib.py counts the weeks the same way, and tools/test_engine.js holds the two together.
const DAY = 86400, EPOCH_DAY = Math.floor(EPOCH / DAY), EASTERN_DAY = Date.parse(TABLE.schedule.eastern.from + 'T00:00:00Z') / 1000 / DAY;
// Every feature's first week, by week number, in one table (audit M7, 8 Dec 2026): each the Monday src/stations.json
// gives it, the schedule's features by their "from" (eastern, break, softId, feedEnds, spacing, blocks) and the
// stations that come on the air a week of their own by their "start" (the Jukebox, 6925). A feature's rules ask
// FIRST, not each a sum of its own; tools/test_engine.js holds the table to the file.
const FIRST = Object.freeze(Object.fromEntries([
  ...Object.entries(TABLE.schedule).filter(([, v]) => v && /^\d{4}-\d{2}-\d{2}$/.test(v.from)).map(([k, v]) => [k, v.from]),
  ...TABLE.stations.filter((S) => S.start).map((S) => [S.key, S.start]),
].map(([k, ymd]) => [k, (Date.parse(ymd + 'T00:00:00Z') / 1000 / DAY - EPOCH_DAY) / 7])));
const nthSunday = (y, m, n) => 1 + ((7 - new Date(Date.UTC(y, m, 1)).getUTCDay()) % 7) + 7 * (n - 1); // its day of the month
const onDaylightTime = (day) => { // a Monday (days since 1970) on Eastern Daylight Time: after March's 2nd Sunday, before November's 1st
  const d = new Date(day * DAY * 1000), y = d.getUTCFullYear(), m = d.getUTCMonth(), dd = d.getUTCDate();
  return m > 2 && m < 10 ? true : m === 2 ? dd > nthSunday(y, 2, 2) : m === 10 ? dd < nthSunday(y, 10, 1) : false;
};
function weekStart(k) {
  const day = EPOCH_DAY + 7 * k; // the week's Monday
  return day < EASTERN_DAY ? EPOCH + k * WEEK : day * DAY + (onDaylightTime(day) ? 4 : 5) * 3600;
}
const weekLen = (k) => weekStart(k + 1) - weekStart(k);
function weekAt(t) { let k = Math.floor((t - EPOCH) / WEEK); while (weekStart(k) > t) k--; while (weekStart(k + 1) <= t) k++; return k; }
const ia = (id, file) => 'https://archive.org/download/' + encodeURIComponent(id) + '/' + file.split('/').map(encodeURIComponent).join('/');
const details = (id) => 'https://archive.org/details/' + encodeURIComponent(id);
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
// A program's key, from its first recording: short, for the spacing's record of what played (spacingBefore).
const progKey = (it) => hash(it.id + '/' + it.f).toString(36);
function shuffle(a, r) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); const x = a[i]; a[i] = a[j]; a[j] = x; } return a; }
// A record in parts (each part's catalog line ends with its place in the set: "1/2", "2/2"; one set to an
// Archive item on the Gramophone, a set's key on its lines on the Jukebox, whose sides are each an item: setOf)
// goes into a rotation as one record, its parts in `set`, which plays them back to back, in order (push and
// fillerFor). With a part missing (held out that week, or skipped as unplayable) none of it plays. Matt's call,
// 3 Dec: the two parts of Edna Bailey's Story of Midsummer Night's Dream always play together.
const setOf = (x) => x.ps || x.id;
function joinParts(list) {
  if (!list.some((x) => x.part)) return list;
  const out = [], sets = new Map();
  for (const x of list) {
    if (!x.part) { out.push(x); continue; }
    const k = setOf(x);
    if (!sets.has(k)) { sets.set(k, []); out.push(sets.get(k)); }
    sets.get(k).push(x);
  }
  return out.flatMap((x) => {
    if (!Array.isArray(x)) return [x];
    const ps = x.slice().sort((p, q) => p.part[0] - q.part[0]);
    if (ps.length !== ps[0].part[1] || ps.some((p, i) => p.part[0] !== i + 1 || p.part[1] !== ps.length)) return [];
    return [Object.assign({}, ps[0], { d: ps.reduce((s, p) => s + p.d, 0), set: ps })];
  });
}
// When segs[i] is a later part of a record in parts, the part before it that wouldn't load (its file in bad), if
// one didn't: then this part doesn't play on its own either.
function lostPart(segs, i, bad) {
  const g = segs[i];
  if (!(g && g.part && g.part[0] > 1)) return null;
  for (let j = Math.max(0, i - g.part[0] + 1); j < i; j++) if (setOf(segs[j]) === setOf(g) && segs[j].part && bad.has(ia(segs[j].id, segs[j].f))) return segs[j];
  return null;
}
const tkey = (x) => x.g || x.t;
class Pool {
  // keep: in the order given (a crate's), not shuffled. A record's title for keeping two apart (avoid, a pair): its
  // versions' mark (g: the Gramophone's Sunday-hour records), or its title.
  constructor(items, r, keep) { this.a = keep ? joinParts(items).slice() : shuffle(joinParts(items), r); }
  take(max, look = 48, avoid) { const n = Math.min(look, this.a.length); for (let j = 0; j < n; j++) if (this.a[j].d <= max && !(avoid && avoid.has(tkey(this.a[j])))) { const it = this.a.splice(j, 1)[0]; this.a.push(it); return it; } return null; }
  // The one or two items, among the next `look` in rotation, that come closest to filling max (their
  // places in the pool; use() takes them).
  fit(max, look = 48, avoid) {
    const n = Math.min(look, this.a.length), ok = [];
    for (let j = 0; j < n; j++) if (this.a[j].d <= max && !(avoid && avoid.has(tkey(this.a[j])))) ok.push(j);
    let best = [], most = 0;
    for (let i = 0; i < ok.length; i++) {
      const di = this.a[ok[i]].d;
      if (di > most) { most = di; best = [ok[i]]; }
      for (let k = i + 1; k < ok.length; k++) { const s = di + this.a[ok[k]].d; if (s <= max && s > most && tkey(this.a[ok[k]]) !== tkey(this.a[ok[i]])) { most = s; best = [ok[i], ok[k]]; } }
    }
    return best;
  }
  // Any number of them, as close to max as they can get (subset sum to the second); slower, so it's
  // only asked when one or two won't do.
  most(max, look = 48, avoid) {
    const n = Math.min(look, this.a.length), R = Math.floor(max), by = new Int16Array(R + 1).fill(-1), seen = new Set();
    by[0] = n;
    for (let j = 0; j < n; j++) {
      const x = this.a[j], d = Math.ceil(x.d);
      if (d > R || seen.has(tkey(x)) || (avoid && avoid.has(tkey(x)))) continue;
      seen.add(tkey(x));
      for (let s = R; s >= d; s--) if (by[s] < 0 && by[s - d] >= 0) by[s] = j;
    }
    let s = R; while (s > 0 && by[s] < 0) s--;
    const idx = []; while (s > 0) { const j = by[s]; idx.push(j); s -= Math.ceil(this.a[j].d); }
    return idx.sort((x, y) => x - y);
  }
  span(idx) { return idx.reduce((x, j) => x + this.a[j].d, 0); }
  // The closest fit among the next w: one or two items (fit), or any number when those leave more than 20 s (most).
  fill(max, w, avoid) { let idx = this.fit(max, w, avoid); if (max - this.span(idx) > 20) { const more = this.most(max, w, avoid); if (this.span(more) >= this.span(idx)) idx = more; } return idx; }
  // The closest fit among the next `look`, taken from as near the front of the rotation as gives the same fill:
  // the next 12 first, then 24, 48 and so on (audit A6, 3 Dec). Across the whole window at once, a long item
  // fills a long stretch best, so the longest pieces kept jumping the queue: Free Form's longest aired 296 times
  // in four weeks against a median of 84. Now each item airs within a few plays of the median, and the hours
  // end closer to the second.
  closest(max, look = 48, avoid) {
    const n = Math.min(look, this.a.length), best = this.fill(max, n, avoid), goal = this.span(best);
    for (let w = Math.min(12, n); w < n; w *= 2) { const idx = this.fill(max, w, avoid); if (idx.length && this.span(idx) >= goal) return idx; }
    return best;
  }
  // Take the items at those places, in order, to the back of the rotation.
  use(idx) { const items = idx.map((j) => this.a[j]); idx.slice().sort((x, y) => y - x).forEach((j) => this.a.splice(j, 1)); this.a.push(...items); return items; }
}
const adName = (f) => f.replace(/^OldRadio_Adv--/, '').replace(/\.mp3$/, '').replace(/_/g, ' ').replace(/(?<=[a-z])[A-Z0-9]$/, '').replace(/(?<=\S)\d+(?=\s|$)/g, '').replace(/([a-z])([A-Z])/g, '$1 $2').trim();
const ID = 10, QH = 900, HOUR = 3600;
// Hour clocks: every hour opens at :00 with the legal ID, and every other program start gets a 10 s
// station break (imaging). On stations of shows, a program up to 14:50 long starts on a quarter hour,
// up to 29:50 on :00 or :30, up to 59:50 on :00, so it ends before the next top of the hour. Stories
// and complete works start on any five-minute mark from which they end before the hour, and concerts
// on :00 or :30. Anything that runs through a top of the hour gets the legal ID in the break between
// tracks or movements nearest it, the natural break the FCC rule asks for; from the week of 7 Dec 2026,
// read over it at :00 instead (the soft legal ID, below).
// pb: the station break before a program, from its mark to the program's first sound, the load gap
// included: ID (10 s), or a week's snapshot's own (brk; 12 s from the week of 7 Dec 2026, so every
// recorded ID and sweeper fits it). IDs inside a program and at the top of the hour on music stations
// stay ID, with the next recording's load gap after them.
const stepFor = (d, pb = ID) => (d <= QH - pb ? QH : d <= 2 * QH - pb ? 2 * QH : d <= HOUR - pb ? HOUR : 2 * QH);
// The break before a program of length d in a week whose break is pb: pb, unless the seconds it adds to ID
// would cost the program its slot on a station of shows' clock (with 12 s before it, a 29:49 episode would
// need a whole hour, not a half); then ID, as always, and a shorter recording in it.
const breakFor = (S, d, pb) => (pb > ID && !S.clock && !S.longForm && stepFor(d, pb) !== stepFor(d, ID) ? ID : pb);
// Whether a program of length d may have its station break at B. Stations of shows keep that classic
// clock; a station whose clock is a number of minutes (stories, complete works) starts a piece on any
// such mark from which it ends before the top of the hour.
function canStart(S, d, B, pb = ID) {
  if (S.longForm) return B % (2 * QH) === 0; // concerts: on the hour or half hour, through the hour if need be
  // Story Hour's story in parts that runs over the hour: on the hour, its legal ID the break before it, and the next in
  // the break between two parts nearest the next top of the hour (buildStation)
  if (S.key === 'storytime' && d > HOUR - pb) return B % HOUR === 0;
  if (S.free) return B % (S.clock * 60) === 0; // a pirate keeps no clock: any five-minute mark, through the hour if need be
  if (!S.clock) return B % QH === 0 && B % stepFor(d, pb) === 0;
  return B % (S.clock * 60) === 0 && (d > HOUR - pb || B + pb + d <= (Math.floor(B / HOUR) + 1) * HOUR);
}
// When a program whose break is at B ends: a legal ID joins it for each top of the hour it runs through,
// unless the ID is read over it (soft). In a week with a load gap the program's first recording takes its
// lead out of the break before it, so the program itself starts where it always would, 10 s after its
// break, and keeps to the same clock.
function endOf(B, items, pb = ID, soft = false) { let t = B + pb - (items[0].lead || 0), top = (Math.floor(t / HOUR) + 1) * HOUR; for (const it of items) { if (t + it.d > top) { if (!soft) t += ID; top += HOUR; } t += it.d; } return t; }
// The soft legal ID (Matt's idea and call, 30 Nov; built 4 Dec 2026). From the Monday TABLE.schedule.softId.from,
// on a station of music marked softId (the Taper's Section, Nocturne), a program that runs through the top of
// the hour no longer stops in a break between its tracks for the legal ID: the ID is read over it at :00, the
// American way, and the program plays straight through. Spoken word keeps its break (Story Hour's long readings,
// A Christmas Carol on Christmas Eve): a voice over a voice would be heard as neither. The recording
// that has a top of the hour in it carries the moment (sid: [seconds into its slot, n], n its place in the
// week's run of legal IDs, as a break's is), and the page reads one of the station's plain legal IDs over it
// there (annSoft), the voice alone, the music dipped under it where the page plays through Web Audio. Programs
// end sooner by the IDs they no longer stop for, so the schedule from that week on differs, the same for every
// listener. The one hour kept clear is midnight on New Year's Eve, when the Taper's Section's concert plays the
// band's countdown (holTargets: clear): that hour's ID goes in the break after the track, as before.
// buildStation's soft: true or false builds a week with or without it whatever its date (the page's ?softid=1
// or 0, to hear it before then, or the old way after).
const softWeek = (k) => k >= FIRST.softId;
// Spacing (Matt's call, 4 Dec 2026): from the Monday TABLE.schedule.spacing.from, a program doesn't start again
// within SPACE (12 hours) of its last start on its station, where the station has another to play instead
// (buildStation's pick, programStream's rounds). The libraries are small for now, and without it a work on Nocturne
// could come back within the hour.
const SPACE = TABLE.schedule.spacing.hours * HOUR;
const spaceWeek = (k) => k >= FIRST.spacing;
const SEGUE = />\s*$/; // a live track that runs straight into the next
const HUM = 150; // Hz: the hum filter's cutoff, for raw control-room recordings (Mission Control's tapes carry 60 Hz mains hum)
