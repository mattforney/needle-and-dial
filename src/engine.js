// The schedule engine: each station's week, the same for every listener, built from the week's catalog snapshot.
// The page carries it whole (tools/build.py writes it into the page where src/index.template.html keeps its place),
// and the tools load this same file in Node with require('../src/engine.js') (audit M2, 3 Dec 2026).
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
// Archive item) goes into a rotation as one record, its parts in `set`, which plays them back to back, in
// order (push and fillerFor). With a part missing (held out that week, or skipped as unplayable) none of it
// plays. Matt's call, 3 Dec: the two parts of Edna Bailey's Story of Midsummer Night's Dream always play
// together.
function joinParts(list) {
  if (!list.some((x) => x.part)) return list;
  const out = [], sets = new Map();
  for (const x of list) {
    if (!x.part) { out.push(x); continue; }
    if (!sets.has(x.id)) { sets.set(x.id, []); out.push(sets.get(x.id)); }
    sets.get(x.id).push(x);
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
  for (let j = Math.max(0, i - g.part[0] + 1); j < i; j++) if (segs[j].id === g.id && segs[j].part && bad.has(ia(segs[j].id, segs[j].f))) return segs[j];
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
const SOFT_DAY = Date.parse(TABLE.schedule.softId.from + 'T00:00:00Z') / 1000 / DAY;
const softWeek = (k) => EPOCH_DAY + 7 * k >= SOFT_DAY;
// Spacing (Matt's call, 4 Dec 2026): from the Monday TABLE.schedule.spacing.from, a program doesn't start again
// within SPACE (12 hours) of its last start on its station, where the station has another to play instead
// (buildStation's pick, programStream's rounds). The libraries are small for now, and without it a work on Nocturne
// could come back within the hour.
const SPACE_DAY = Date.parse(TABLE.schedule.spacing.from + 'T00:00:00Z') / 1000 / DAY, SPACE = TABLE.schedule.spacing.hours * HOUR;
const spaceWeek = (k) => EPOCH_DAY + 7 * k >= SPACE_DAY;
const SEGUE = />\s*$/; // a live track that runs straight into the next
const HUM = 150; // Hz: the hum filter's cutoff, for raw control-room recordings (Mission Control's tapes carry 60 Hz mains hum)
// Station breaks are read in the station's own recorded voice (audio/announcements): a legal ID at each
// top of the hour, a sweeper (name and dial) at every other break. A recording fits a break when its voice
// ends (end: seconds into its file) ANN_TAIL before the break does, and the station's chime follows it,
// CHIME_GAP after the voice, when the break has room for all of the chime (CHIME_LEN) too. A station with
// jingles (audio/jingles: its legal IDs over a music bed) takes its top of the hour from top instead: each
// legal ID in turn as its jingle, or as the voice alone where the line has none (too long for its bed, or
// awaiting approval). A jingle is music to its last chord, so it needs its whole length (end), and no chime
// follows it. Each break takes the station's recordings of its kind in turn, by its place in the week's run
// of them (n), from the first that fits.
const ANN_TAIL = 0.3, CHIME_GAP = 0.35, CHIME_LEN = 2.25;
// Mission Control frames its voice with the Quindar tones instead of a chime after it: CAPCOM's key-down tone
// (2,525 Hz) before the voice and the release tone (2,475 Hz) after, a quarter second each, as on NASA's feed.
// A take marked q needs room for both: Q_PRE from the break's start to the voice, Q_POST from the voice's end
// to the end of the release tone.
const Q_LEN = 0.25, Q_PRE = 0.5, Q_POST = 0.55;
const annFits = (c, room) => (c.q ? Q_PRE + c.end + Q_POST : c.jingle ? c.end : c.end + ANN_TAIL) <= room;
const annChime = (c, room) => !c.jingle && !c.q && c.end + CHIME_GAP + CHIME_LEN <= room;
function annPick(list, seg, room) { for (let j = 0; j < list.length; j++) { const c = list[((seg.n || 0) + j) % list.length]; if (annFits(c, room)) return c; } return null; }
// For a break: a, the station's recordings by kind (legal, sweeper, and top where it has jingles).
// A sweeper for one year only (the Jukebox names each week's year) airs only in a week of that year (seg.yr).
// A break the week gave a promo (seg.pr, promoPass) plays it, in the listener's zone's take (zone, promoZone), where
// the station has every recording it needs and they fit; otherwise the station's sweeper, as before.
const annChoose = (a, seg, room, zone) => (seg.k === 'id' ? annPick(a.top || [], seg, room) || annPick(a.legal || [], seg, room)
  : (seg.pr && ((x) => x && annFits(x, room) ? x : null)(promoTake(a, seg, zone))) || annPick((a.sweeper || []).filter((c) => !c.yr || c.yr === seg.yr), seg, room));
// Promos (Matt's calls of 7 Dec 2026, in the doc "Sweepers for the program blocks: scripts"). tools/promos.py works out,
// from each week's snapshot, when each of a station's lines may air (the catalog's pw: [start, end, line, name, opener],
// seconds into the week): Christmas's until their moments, a "tonight" line on the days its block plays, until it
// starts, a marathon's until its start, with the week's series. promoPass gives every other break that would carry a
// sweeper to a line whose window holds it, the one that aired longest ago (or never), none again within PROMO_SPACE on
// the station: the same for every listener. The page plays the listener's own zone's take (promoTake): a line that
// names a time was recorded for each mainland zone, Eastern's saying "Eastern", and the zone is the one whose offset
// from Eastern the listener's clock has at that moment, so Arizona hears Mountain's in winter and Pacific's in summer,
// and everyone outside the four hears Eastern's. An opener goes before a line that needs one ("Starting January
// fourth."), and a name after a line that ends in a colon ("three hours of Suspense"), PROMO_JOIN apart.
const PROMO_SPACE = 4 * HOUR, PROMO_JOIN = 0.35, ZONES = ['et', 'ct', 'mt', 'pt'];
function easternOffset(t) { // minutes east of UTC in New York at moment t: daylight time from 2 AM on March's 2nd Sunday to 2 AM on November's 1st
  const y = new Date(t * 1000).getUTCFullYear();
  return t >= Date.UTC(y, 2, nthSunday(y, 2, 2), 7) / 1000 && t < Date.UTC(y, 10, nthSunday(y, 10, 1), 6) / 1000 ? -240 : -300;
}
// The zone take for a listener whose clock is `local` minutes east of UTC at moment t (the page: -getTimezoneOffset()).
const promoZone = (t, local) => ZONES[(easternOffset(t) - local) / 60] || 'et';
// The recording a promo break plays in zone z: its line's take for the zone (Eastern's, where the line has none for it,
// or its only one), with the opener before it and the name after it where the break says so, as one pick whose parts
// the page joins (their at: seconds into the pick); null if the station lacks any of them.
function promoTake(a, seg, z) {
  const [line, name, opener] = seg.pr, find = (list, f) => (a[list] || []).find(f);
  const take = find('promo', (c) => c.p === line && c.z === (z || 'et')) || find('promo', (c) => c.p === line && c.z === 'et') || find('promo', (c) => c.p === line && !c.z);
  const pre = opener ? find('opener', () => true) : null, post = name ? find('names', (c) => c.nm === name) : null;
  if (!take || (opener && !pre) || (name && !post)) return null;
  const parts = [pre, take, post].filter(Boolean);
  if (parts.length === 1) return take;
  let at = 0;
  const placed = parts.map((c, i) => { const o = i ? at + PROMO_JOIN - (c.v0 || 0) : 0; at = o + c.end; return Object.assign({}, c, { at: Math.max(0, o) }); });
  return { id: parts.map((c) => c.id).join('+'), parts: placed, end: at };
}
// Gives every other sweeper break in a station's week (segs, built) to the line that aired longest ago among those whose
// windows hold its moment (P.pw for week `week`), none again within PROMO_SPACE: the break's pr is [line, name, opener].
function promoPass(S, week, P, segs) {
  const W = P.pw && P.pw.s && weekOf(P.pw.from) === week ? P.pw.s[S.key] : null;
  if (!W || !W.length) return segs;
  const last = new Map();
  let k = 0;
  for (const g of segs) {
    if (g.k !== 'imaging' || k++ % 2 === 0) continue;
    let best = null;
    for (const w of W) {
      if (g.s < w[0] || g.s >= w[1]) continue;
      const t = last.has(w[2]) ? last.get(w[2]) : -Infinity;
      if (g.s - t < PROMO_SPACE) continue;
      if (!best || t < best.t) best = { w, t };
    }
    if (!best) continue;
    g.pr = [best.w[2], best.w[3] || '', best.w[4] ? 1 : 0];
    last.set(best.w[2], g.s);
  }
  return segs;
}
// The soft legal ID's take, by its place in the week's run of legal IDs (n): the station's two plain legal IDs
// in turn, call letters and city, name and frequency, in either order. They're its two shortest; the third adds
// a slogan ("Mics up, levels set, here we go"). The voice alone, never a jingle: its bed would be music over music.
function annSoft(a, n) {
  const list = a.legal || [], two = new Set(list.slice().sort((x, y) => x.end - y.end).slice(0, 2)), plain = list.filter((c) => two.has(c));
  return plain.length ? plain[(n || 0) % plain.length] : null;
}
// The first allowed break at or after t for program b. A gap too long for interval signal (a minute)
// and too short for the station's shortest filler (`least`) can't be filled, so skip a break that
// would leave one before it, or a program end that would leave one before the top of the hour.
// wins: a station's block hours (blockWindows), which nothing else may start in or run into.
// Whether a program whose break is at B would have its first legal ID before its first item: that item runs through
// the next top of the hour, nearer its start than its end, so the ID's natural break is the program's start, a second
// break after the station break. In a week without the soft legal ID such a program waits for a later mark instead
// (6 Dec 2026: Nocturne's second round brought works whose first movement outlasts a quarter hour, Mahler's Ninth's
// 27 minutes; the soft legal ID reads over them, from the week of 7 Dec).
function idFirst(B, items, pb = ID) {
  const t = B + pb - (items[0].lead || 0), top = (Math.floor(t / HOUR) + 1) * HOUR, end = t + items[0].d;
  return end > top && top - t <= end - top;
}
function startFor(S, b, t, least, pb = ID, soft = false, wins = null) {
  const bad = (g) => g > 60 && g < least, first = Math.ceil(t / 300) * 300;
  for (let B = first; B < first + 12 * HOUR; B += 300) {
    if (!canStart(S, b.d, B, pb) || bad(B - t)) continue;
    if (S.free) return B; // no top of the hour to reach
    if (!soft && idFirst(B, b.pg.items, pb)) continue;
    const E = endOf(B, b.pg.items, pb, soft);
    if (wins && wins.some(([a, e]) => B < e && E > a)) continue;
    if (!bad(Math.ceil(E / HOUR) * HOUR - E)) return B;
  }
  let B = first; while (!canStart(S, b.d, B, pb)) B += 300; return B; // none avoids it: the audit will say so
}
const NO_FILL = /intro|tuning|tunin|break|crowd|outro|dead air|fade|improv|happy birthday|tease/i;

// The Jukebox's records: "Archive item|file|seconds|year|title|performer", as The Gramophone's. The page gets a week's
// in a file of their own (see loadCrates); the tools read them in the week's catalog.
const jukeItems = (e) => (e || []).map((x) => { const [id, f, d, y, t, a] = x.split('|'); return { k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record' }; });
const OTR = ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']; // the old-time radio stations, each a crate a week
function parseCatalog(C) {
  const P = { pw: C.pw || null }; // the week's promo windows (tools/promos.py; promoPass)
  const sp = (e) => e.split('|');
  P.ads = C.ads.e.map(e => { const [f, d] = sp(e); return { k: 'ad', id: C.ads.i, f, d: +d, t: adName(f) }; });
  // A record in parts ends its line with its place in the set ("1/2", "2/2"): see joinParts.
  P.g78 = C.gramophone.e.map(e => { const [id, f, d, y, t, a, pt] = sp(e); return Object.assign({ k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record' }, pt ? { part: pt.split('/').map(Number) } : {}); });
  // The Gramophone's sacred records (s: its hymns, sacred songs and spirituals, Matt's call of 6 Dec 2026), which play
  // only in its Sunday-morning hour: the hours (w, seconds into the week, as tools/blocks.py works them out in Eastern
  // time) come in a week of program blocks, from the week of 4 Jan 2027. Out of the way of what walks the lists, as brk is.
  // Its Sunday-hour records (s): a line's eighth field marks a title's versions (g), and a week's from a crate ('o',
  // tools/ndlib.py sacred_crate, from the week of 14 Dec 2026) are marked so (crate), for crateLeftOff.
  P.g78_sacred = (C.gramophone.s || []).map(e => { const [id, f, d, y, t, a, pt, g] = sp(e); return Object.assign({ k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record' }, pt ? { part: pt.split('/').map(Number) } : {}, g ? { g } : {}, C.gramophone.o != null ? { crate: 1 } : {}); });
  Object.defineProperty(P, 'blockHours', { value: { gramophone: C.gramophone.w || [] }, enumerable: false });
  // An old-time radio station's week from a crate ('o', tools/ndlib.py otr_crate, from the week of 7 Dec 2026): each
  // series' episodes as the crate gives them, the next in air-date order, and played in that order. A series in several
  // Archive sets (the Jack Benny Program, a set a season) comes as runs of each set's episodes, in that order, and plays
  // as one series. Each series carries the mark ('crate'), so holding out a file (excludeFiles) keeps it.
  for (const key of OTR) {
    const o = C[key].o != null, out = [], by = new Map();
    for (const s of C[key].s) {
      const eps = s.e.map(e => { const [f, d, t, y] = sp(e); return Object.assign({ k: 'prog', id: s.i, f, d: +d, t, a: s.n, y }, s.n === 'Planet Man' ? { sr: 1 } : {}); });
      if (o && by.has(s.n)) { by.get(s.n).eps.push(...eps); continue; }
      const x = Object.assign({ series: s.n, serial: o || s.n === 'Planet Man', eps }, o ? { crate: 1 } : {}, s.b ? { blk: s.b } : {});
      out.push(x);
      if (o) by.set(s.n, x);
    }
    // A block's series (Rocket's nonfiction, 'b' in its catalog): apart, for the block's hours alone (blockTargets).
    P[key] = out.filter((x) => !x.blk);
    P['blk_' + key] = out.filter((x) => x.blk);
    // Program blocks (tools/blocks.py; Matt's calls of 6 Dec 2026, from the week of 4 Jan 2027): the week's prime time,
    // a night a window of the evening ('n': its start a, its end e and how late it may run x, seconds into the week)
    // with its episodes in order, a known original slot's with its mark (at), and the weekend marathons the same
    // way. Each is marked (gr), so it's no part of the rotation's crate (crateLeftOff). nightTargets plays them.
    P['night_' + key] = (C[key].n || []).map((nt) => ({ a: nt.a, e: nt.e, x: nt.x, items: nt.p.map((q) => { const [f, d, t, y] = sp(q.e); return Object.assign({ k: 'prog', id: q.i, f, d: +d, t, a: q.n, y, gr: 1 }, q.at != null ? { fx: q.at } : {}); }) }));
  }
  // Story Hour's stories, each a program: a story, or a story read in parts (its files marked n/of after the writer,
  // research/library/build.py), its parts in order, back to back, and none of it if a part is held out ('whole').
  // From a crate ('o', tools/ndlib.py story_crate, from the week of 7 Dec 2026) they play in the crate's order, each
  // story marked ('crate') so holding out a file keeps it.
  P.stories = [];
  for (const s of C.storytime.s) {
    let open = null; // a story in parts still taking its parts
    for (const e of s.e) {
      const [f, d, t, a, pt] = sp(e), [n, of] = pt ? pt.split('/').map(Number) : [1, 1], it = { k: 'prog', id: s.i, f, d: +d, t, a, x: 'LibriVox' };
      if (open && n === open.items.length + 1 && of === open.whole) open.items.push(it);
      else P.stories.push((open = Object.assign({ items: [it], meta: null }, of > 1 ? { whole: of } : {}, C.storytime.o != null ? { crate: 1 } : {})));
      if (!open.whole || open.items.length === open.whole) open = null;
    }
  }
  // Story Hour's genre hours and author hour (tools/blocks.py story_nights, from the week of 4 Jan 2027), as the old-time
  // radio stations' nights come: each window's stories in order, a story read in parts as its parts, each on the mark
  // the schedule gives its break (fx: nightTargets plays it there; the rotation fills the air between).
  P.night_storytime = (C.storytime.n || []).map((nt) => ({ a: nt.a, e: nt.e, x: nt.x, g: nt.g, items: nt.p.map((q) => { const [f, d, t, a] = sp(q.e); return { k: 'prog', id: q.i, f, d: +d, t, a: a || q.n || '', x: 'LibriVox', gr: 1, fx: q.s }; }) }));
  P.poems = C.storytime.p.flatMap(s => s.e.map(e => { const [f, d, t, a] = sp(e); return { k: 'poem', id: s.i, f, d: +d, t, a }; }));
  // Its children's poems (research/library/build.py CHILDREN_POEMS, Matt's call of 7 Dec 2026), for its children's hour.
  Object.defineProperty(P, 'kidPoems', { value: new Set(C.storytime.pk || []), enumerable: false }); // out of the way of what walks the lists, as brk is
  P.shows = C.tapers.s.map(s => ({ meta: { a: s.a, y: s.d, v: s.v, c: s.c, id: s.i }, items: s.t.map((e, i) => { const [f, d, t] = sp(e); return { k: 'prog', id: s.i, f, d: +d, t, a: s.a, y: s.d, x: s.v + (s.c ? ', ' + s.c : ''), n: i + 1, of: s.t.length }; }) }));
  P.vault = P.shows.flatMap(s => s.items.filter(t => t.d >= 150 && t.d <= 660 && !NO_FILL.test(t.t)).map(t => Object.assign({}, t, { k: 'music', vault: true })));
  // Nocturne's works, each from the catalog's upload (i) or, since its second round (5 Dec 2026), its own (w.i).
  const workOf = (w, hk) => ({ meta: { w: w.n, a: w.c, p: w.p }, items: w.t.map((e, i) => { const [f, d, mv] = sp(e); return Object.assign({ k: 'prog', id: w.i || C.nocturne.i, f, d: +d, t: mv, w: w.n, a: w.c, x: w.p, n: i + 1, of: w.t.length }, hk ? { hk } : {}); }) });
  P.works = C.nocturne.w.map((w) => workOf(w));
  P.chopin = C.nocturne.f.map(e => { const [f, d, t, p] = sp(e); return { k: 'music', id: C.nocturne.fi, f, d: +d, t, a: 'Frédéric Chopin', x: p || 'Musopen' }; });
  P.free = C.freeform.s.flatMap(al => al.t.map(e => { const [f, d, t, ta] = sp(e); return { k: 'music', id: al.i, f, d: +d, t, a: ta || al.a, al: al.al, l: al.l }; }));
  // The Jukebox: the week's records from the Library of Congress's National Jukebox. It plays a year a week, so a
  // week's snapshot carries that year's records (e) and the year as the station bills it (y, "1916").
  const J = C.jukebox || {};
  P.juke = jukeItems(J.e);
  Object.defineProperty(P, 'jukeYear', { value: J.y || '', enumerable: false }); // out of the way of what walks the lists, as brk is
  // Mission Control: each mission's commentary tapes in order (mission time at each end, from NASA's tape log),
  // and the programs and short pieces that go between them. d0: a tape's length in the catalog, which sizes its
  // slot (buildFeed); cm: how its pauses are measured (tools/loudness_survey.js); hp: the hum filter, for raw
  // control-room recordings.
  const M = C.mission || { m: [], p: [], s: [] }, H = new Set(M.h || []), hum = (id) => (H.has(id) ? { hp: HUM } : {});
  P.tapes = M.m.flatMap((m) => m.t.map((e, i) => { const [f, d, ms, me, t] = sp(e); return Object.assign({ k: 'prog', id: m.i, f, d: +d, d0: +d, t, m: m.n, L: m.L, ms: +ms, me: +me, n: i + 1, of: m.t.length, tape: true, cm: 'grid' }, hum(m.i)); })).map((x, gi) => Object.assign(x, { gi })); // gi: its place among all the missions' tapes
  const pieces = (gs, k, cm) => gs.flatMap((g) => g.e.map((e) => { const [f, d, t, y] = sp(e); return Object.assign({ k, id: g.i, f, d: +d, t, y, x: g.x || '' }, cm ? { cm } : {}, hum(g.i)); }));
  P.mprog = pieces(M.p, 'prog', 'spread'); P.mshort = pieces(M.s, 'clip');
  // Where each tape ends in its slot, as its week's snapshot plays it with every tape's levels (tools/build.py,
  // feedEnds; audit A11, 8 Dec 2026): [to, done] from the slot's start, in a pass starting on the hour and in one
  // starting on the half hour. A page carries only the levels of the tapes that air in its weeks, and a tape's
  // levels set how long it plays, so the fill after it, and everything after that in the pass; with these, a tape
  // the page hasn't the levels of still ends where the snapshot's does, and the page's week is the snapshot's.
  // Each tape keeps its own, out of the way of what copies a tape into a segment, so holding a tape out keeps the rest's.
  if (M.ends && M.ends.length === P.tapes.length) P.tapes.forEach((x, j) => Object.defineProperty(x, 'ends', { value: M.ends[j], enumerable: false }));
  // 6925: pirate radio, each recording "file|seconds|station|line" (line: when and where it was heard), by group g:
  // n North American pirates off the air, s pirates' studio tapes, o the pirates' own recordings of their shows, u the
  // 1960s British offshore stations. Between
  // the shows, numbers stations (nums) and other signals on the band (odds), "file|seconds|title|line".
  const N = C.numbers || { p: [], f: [] };
  P.pirates = N.p.flatMap((p) => p.e.map((e) => { const [f, d, a, x] = sp(e); return { k: 'prog', id: p.i, f, d: +d, t: a, a, x, g: p.g }; }));
  const fillsOf = (k) => N.f.filter((x) => x.k === k).flatMap((x) => x.e.map((e) => { const [f, d, t, l] = sp(e); return { k, id: x.i, f, d: +d, t, x: l }; }));
  P.nums = fillsOf('num'); P.odds = fillsOf('odd'); // a gap takes up to two numbers stations first, then one other signal
  // Its Christmas and New Year's shows (h, kind k: xm or ny), in the weeks of the holiday: holTargets says when they play.
  if (N.h && N.h.length) P.hol_numbers = N.h.flatMap((p) => p.e.map((e) => { const [f, d, a, x] = sp(e); return { k: 'prog', id: p.i, f, d: +d, t: a, a, x, g: p.g, hk: p.k }; }));
  // Christmas and New Year's (catalog/holiday.json, in the snapshots of the weeks it covers): each station's holiday
  // programs in its own pools' form, hk the kind: xm Christmas, ny New Year's. holTargets says when they play.
  const Hc = C.holiday;
  if (Hc) {
    for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']) if (Hc[key]) P['hol_' + key] = (Hc[key].s || []).flatMap((s) => s.e.map((e) => { const [f, d, t, y, k] = sp(e); return { k: 'prog', id: s.i, f, d: +d, t, a: s.n, y, hk: k === 'ny' ? 'ny' : 'xm' }; }));
    // A station's countdown serials (c: Rocket's two, Matt's call of 5 Dec 2026), a chapter a day to Christmas Eve: cdTargets.
    for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']) if (Hc[key] && Hc[key].c) P['cd_' + key] = Hc[key].c.map((c) => ({ series: c.n, at: c.at, from: c.from, eps: c.e.map((e, i) => { const [f, d, t, y] = sp(e); return { k: 'prog', id: c.i, f, d: +d, t, a: c.n, y, hk: 'xm', cd: 1, n: i + 1, of: c.e.length }; }) }));
    if (Hc.storytime) {
      // A story read in parts (ser: A Christmas Carol) plays whole and in order, on Christmas Eve.
      P.hol_stories = Hc.storytime.s.flatMap((s) => s.e.map((e, i) => { const [f, d, t, a] = sp(e); return Object.assign({ k: 'prog', id: s.i, f, d: +d, t, a: a || s.a || '', x: 'LibriVox', hk: 'xm' }, s.serial ? { ser: s.i, n: i + 1, of: s.e.length } : {}); }));
      P.hol_poems = Hc.storytime.p.flatMap((s) => s.e.map((e) => { const [f, d, t, a] = sp(e); return { k: 'poem', id: s.i, f, d: +d, t, a, hk: 'xm' }; }));
    }
    if (Hc.gramophone) P.hol_g78 = Hc.gramophone.e.map((e) => { const [id, f, d, y, t, a] = sp(e); return { k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record', hk: 'xm' }; });
    if (Hc.jukebox) P.hol_juke = jukeItems(Hc.jukebox.e).map((x) => Object.assign(x, { hk: 'xm' }));
    // Nocturne's works of the season (Matt's call of 5 Dec 2026), each a program of its movements: holTargets plays a
    // work whole, as the regular rotation does.
    if (Hc.nocturne && C.nocturne) P.hol_nocturne = Hc.nocturne.w.map((w) => Object.assign(workOf(w, 'xm'), { hk: 'xm', d: w.t.reduce((a, e) => a + +sp(e)[1], 0) }));
    if (Hc.tapers) P.hol_shows = Hc.tapers.s.map((s) => ({ meta: { a: s.a, y: s.d, v: s.v, c: s.c, id: s.i }, nye: s.nye, hk: 'ny', items: s.t.map((e, i) => { const [f, d, t] = sp(e); return { k: 'prog', id: s.i, f, d: +d, t, a: s.a, y: s.d, x: s.v + (s.c ? ', ' + s.c : ''), n: i + 1, of: s.t.length, hk: 'ny' }; }) }));
    Object.defineProperty(P, 'holWin', { value: { from: Hc.from, to: Hc.to }, enumerable: false }); // out of the way of what walks the lists
  }
  return P;
}

// Christmas and New Year's (Matt's calls, 1 Dec 2026). From the holiday's first day to its last (holWin), a station
// with holiday programs plays some each day, more in the days before Christmas, and on Christmas Eve from noon and
// all Christmas Day as many as fit, each at most once a day; New Year's ones from 6 PM on New Year's Eve and through
// New Year's Day. A day's row: its first and last date (MM-DD), the kind it plays, how many at most (0: as many as fit
// in its hours, each once) and the hours, Eastern, they're spread over. A music station plays four records for each
// program, a record being short. The Jukebox keeps to its year a week but on Christmas Eve and Christmas Day, when
// its Christmas records from every year are mixed in all day.
const HOL_DAYS = [['12-14', '12-20', 'xm', 2, 17, 23], ['12-21', '12-23', 'xm', 3, 16, 23], ['12-24', '12-24', 'xm', 0, 12, 24], ['12-25', '12-25', 'xm', 0, 6, 24],
  ['12-26', '12-30', 'xm', 2, 17, 23], ['12-31', '12-31', 'ny', 0, 18, 24], ['01-01', '01-01', 'ny', 0, 9, 24]];
const HOL_ONLY = { jukebox: [['12-24', '12-25', 'xm', 0, 0, 24]] };
const holPoolOf = (S, P) => (S.key === 'storytime' ? P.hol_stories : S.key === 'gramophone' ? P.hol_g78 : S.key === 'jukebox' ? P.hol_juke : S.key === 'tapers' ? P.hol_shows : P['hol_' + S.key]);
const dayOf = (week, d) => new Date((weekStart(week) + d * DAY) * 1000).toISOString().slice(0, 10); // a schedule day starts at midnight Eastern (Central before 7 Dec 2026), 04:00 to 06:00 UTC: its UTC date is its date
function holDay(S, P, ymd) {
  const W = P.holWin;
  if (!W || ymd < W.from || ymd > W.to) return null;
  const md = ymd.slice(5), row = (HOL_ONLY[S.key] || HOL_DAYS).find(([a, b]) => md >= a && md <= b);
  return row ? { k: row[2], n: row[3], h0: row[4], h1: row[5] } : null;
}
// Countdown serials (catalog/holiday.json c; Rocket's two, Matt's call of 5 Dec 2026): a chapter a day at the serial's
// own hour, Eastern, each on the month and day it first aired, the last on Christmas Eve. From its first day this
// season (from), the chapters whose day has passed play CD_PER_DAY a day until it has caught up, in order.
const CD_PER_DAY = 2;
const nextDay = (ymd) => new Date((Date.parse(ymd + 'T00:00:00Z') / 1000 + DAY) * 1000).toISOString().slice(0, 10);
function cdChapters(c, ymd) { // the chapters [a, b) a countdown serial plays on the day ymd
  if (ymd < c.from) return [0, 0];
  const year = c.from.slice(0, 4), due = (day) => c.eps.filter((e) => e.y && year + e.y.slice(4) <= day).length;
  let a = 0, b = 0;
  for (let day = c.from; day <= ymd; day = nextDay(day)) { a = b; b = Math.min(due(day), b + CD_PER_DAY); }
  return [a, b];
}
function cdTargets(S, week, P) {
  const out = [];
  for (const c of P['cd_' + S.key] || []) {
    const [h, m] = c.at.split(':').map(Number);
    for (let d = 0; d < 7; d++) {
      const [a, b] = cdChapters(c, dayOf(week, d));
      if (b > a) out.push({ at: d * DAY + h * HOUR + m * 60, pg: { items: c.eps.slice(a, b), meta: null }, exact: true, top: !m, end: (d + 1) * DAY });
    }
  }
  return out;
}
// A station's holiday programs in a week: when each is due (seconds into the week) and what it is (item, or pg for
// a concert), exact when it starts at that time to the minute. The day's choice and order are the same for every
// listener: they come from the station and the date. Its countdown serials' chapters too (cdTargets).
// A station's blocks (Matt's call of 5 Dec 2026: Rocket's nonfiction in an hour of its own every evening, the fiction
// around it): `blocks` on its line in src/stations.json, each {name, at: the hour it starts, hours}, every day of the
// week, where the week's catalog has series marked with its name ('b', research/library/more.json). Those series play
// there alone, and nothing else may start in a block's hours or run into them (startFor's wins).
function blockWindows(S, week, P) {
  const out = [], L = weekLen(week), mine = P['blk_' + S.key] || [];
  for (const blk of S.blocks || []) {
    if (!mine.some((x) => x.blk === blk.name)) continue;
    for (let d = 0; d < 7; d++) { const a = d * DAY + blk.at * HOUR, e = a + blk.hours * HOUR; if (e <= L) out.push([a, e, blk.name]); }
  }
  return out;
}
// A station's nights and weekend marathons (program blocks, tools/blocks.py), each episode a program at an exact time.
// A night's known original slots go on their marks first; after one of a quarter hour (Johnny Dollar's serial), the
// night's first other quarter-hour show in the quarter hour after it; then its other episodes in order, each in the
// first slot from the night's start in which it fits before the night's latest end (x), clear of the station's block
// hours (Rocket's hour of science), of what's placed and of a gap no fill can take. tools/blocks.py placed them the same
// way and left out what wouldn't fit. A night's empty slots are the rotation's.
function nightTargets(S, week, P) {
  const nights = P['night_' + S.key];
  if (!nights || !nights.length) return [];
  const out = [], PB = P.brk || ID, wins = blockWindows(S, week, P);
  // What fills a gap: the station's fill, or Story Hour's poems.
  const pools = S.fill ? S.fill.map(([name]) => P[name] || []) : S.key === 'storytime' ? [P.poems || []] : [];
  const least = Math.min(...pools.map((pool) => { const a = pool.map((x) => x.d).sort((x, y) => x - y); return a.length ? a[Math.floor(a.length / 5)] : Infinity; }));
  const bad = (g) => g > 60 && g < least;
  for (const nt of nights) {
    const taken = wins.map(([a, e]) => [a, e]), done = new Set();
    const clear = (B, E) => !taken.some(([a, e]) => B < e && E > a) && !taken.some(([a, e]) => (e <= B && bad(B - e)) || (a >= E && bad(a - E)));
    const fits = (it, B) => { const span = it.d - (it.lead || 0), pb = breakFor(S, span, PB); return B + pb + span <= nt.x && canStart(S, span, B, pb) && clear(B, B + pb + span) ? [pb, span] : null; };
    const put = (it, B, [pb, span]) => { out.push({ at: B % HOUR ? B + pb : B, top: B % HOUR === 0, pg: { items: [it], meta: null }, exact: true, end: B + 120 }); taken.push([B, B + pb + span]); done.add(it); };
    for (const it of nt.items) { const f = it.fx != null && fits(it, it.fx); if (f) put(it, it.fx, f); }
    for (const fx of nt.items.filter((it) => done.has(it) && stepFor(it.d - (it.lead || 0), breakFor(S, it.d - (it.lead || 0), PB)) === QH)) {
      const q = nt.items.find((it) => !done.has(it) && it.fx == null && stepFor(it.d - (it.lead || 0), breakFor(S, it.d - (it.lead || 0), PB)) === QH);
      const f = q && fits(q, fx.fx + QH);
      if (f) put(q, fx.fx + QH, f);
    }
    for (const it of nt.items) {
      if (done.has(it) || it.fx != null) continue;
      for (let B = Math.ceil(nt.a / 60) * 60; B < nt.x; B += 60) { const f = fits(it, B); if (f) { put(it, B, f); break; } }
    }
  }
  return out;
}
// The block's episodes, each a program with an exact time: in the crate's order, each series' next, the series drawn
// by how many each has left and not the last one's where another has some, as a crate's series are drawn
// (programStream). Of the next six, the one that can start soonest after the one before ends, on the station's clock
// (a quarter hour's show on a quarter hour, a half hour's on a half hour; on the hour the first, its break the legal
// ID), goes in, and the block takes as many as end within its hours. A series' episodes keep their order; what the
// hour has left over, the station's fill takes; what a block doesn't reach waits for the next.
function blockTargets(S, week, P) {
  const wins = blockWindows(S, week, P), out = [];
  if (!wins.length) return out;
  const PB = P.brk || ID, streams = new Map();
  const least = Math.min(...S.fill.map(([name]) => { const a = (P[name] || []).map((x) => x.d).sort((x, y) => x - y); return a.length ? a[Math.floor(a.length / 5)] : Infinity; }));
  const bad = (g) => g > 60 && g < least;
  for (const [a, e, name] of wins) {
    if (!streams.has(name)) { const mine = P['blk_' + S.key].filter((x) => x.blk === name); streams.set(name, { qs: mine.map((x) => x.eps.slice()), last: -1, r: rng(hash(S.key + ':' + name) ^ Math.imul(week + 7, 2654435761)), waiting: [] }); }
    const st = streams.get(name);
    const draw = () => {
      const n = st.qs.reduce((m, q) => m + q.length, 0), live = st.qs.filter((q) => q.length).length;
      if (!n) return null;
      let pick = -1;
      for (let tries = 0; tries < 4 && (pick < 0 || (pick === st.last && live > 1)); tries++) { let x = st.r() * n; pick = st.qs.findIndex((q) => (x -= q.length) < 0); }
      if (pick === st.last && live > 1) pick = st.qs.findIndex((q, i) => q.length && i !== st.last);
      st.last = pick;
      return st.qs[pick].shift();
    };
    for (let t = a; ; ) {
      while (st.waiting.length < 6) { const x = draw(); if (!x) break; st.waiting.push(x); }
      let best = null;
      st.waiting.forEach((it, i) => {
        if (st.waiting.findIndex((x) => x.a === it.a) !== i) return; // a series' episodes in their order
        const span = it.d - (it.lead || 0), pb = breakFor(S, span, PB);
        let B = Math.ceil(t / 60) * 60;
        while (B < e && (!canStart(S, span, B, pb) || (B > t && bad(B - t)))) B += 60;
        if (B + pb + span > e || bad(e - (B + pb + span))) return;
        if (!best || B < best.B) best = { i, B, pb, span };
      });
      if (!best) break;
      const { i, B, pb, span } = best;
      out.push({ at: B % HOUR ? B + pb : B, top: B % HOUR === 0, pg: { items: [st.waiting[i]], meta: null }, exact: true, end: B + 120 });
      st.waiting.splice(i, 1);
      t = B + pb + span;
    }
  }
  return out;
}

function holTargets(S, week, P) {
  const pool = holPoolOf(S, P), out = cdTargets(S, week, P).concat(blockTargets(S, week, P), nightTargets(S, week, P)), music = S.type === 'music';
  if (!pool || !pool.length) return out.sort((a, b) => a.at - b.at);
  for (let d = 0; d < 7; d++) {
    const ymd = dayOf(week, d), day = holDay(S, P, ymd);
    if (!day) continue;
    const r = rng(hash(S.key + ymd)), D = d * 86400, md = ymd.slice(5);
    if (S.key === 'tapers') { // a New Year's Eve concert: on the 31st, timed so the track with midnight in it starts a minute before
      const show = shuffle(pool.filter((x) => x.hk === day.k && (md !== '12-31' || x.nye != null)), r)[0];
      if (!show) continue;
      const before = show.nye != null ? show.items.slice(0, show.nye).reduce((a, x) => a + x.d, 0) : null;
      const at = md === '12-31' ? (before != null ? D + 24 * HOUR - before - 60 : D + 21.5 * HOUR) : D + 20 * HOUR;
      // clear: the midnight track, the countdown, which no soft legal ID talks over (buildStation)
      // one on the hour (New Year's Day's, at 8 PM) has its station break there, the legal ID, as a program starting at
      // :00 does (top), not 12 s before the hour (audit T9's rehearsal, 8 Dec 2026)
      const t0 = Math.round(at / 60) * 60;
      out.push(Object.assign({ at: t0, pg: Object.assign({ meta: show.meta, items: show.items }, md === '12-31' && show.nye != null ? { clear: show.nye } : {}), exact: true, end: D + 30 * HOUR }, t0 % HOUR === 0 ? { top: true } : {}));
      continue;
    }
    const end = D + day.h1 * HOUR; // a program that can't start by the end of its day's hours waits for another day
    if (md === '12-24') { // a story read in parts: one program, its parts in order, from 6 PM on the dot
      const parts = pool.filter((x) => x.ser).sort((a, b) => (a.ser < b.ser ? -1 : a.ser > b.ser ? 1 : a.n - b.n));
      if (parts.length) out.push({ at: D + 18 * HOUR, pg: { items: parts, meta: null }, exact: true, top: true, end }); // its legal ID at 6 PM
    }
    // As many as fit in the day's hours, each with a station break and a fill beside it (a record, with less).
    const list = shuffle(pool.filter((x) => x.hk === day.k && !x.ser), r), span = (day.h1 - day.h0) * HOUR, extra = music ? 20 : 150;
    let n = day.n ? Math.min(day.n * (music ? 4 : 1), Math.max(1, Math.floor(list.length / 3))) : list.length, fit = 0;
    for (let i = 0, s = 0; i < list.length && (s += list[i].d + extra) <= span; i++) fit = i + 1;
    n = Math.min(n, Math.max(1, fit));
    for (let i = 0; i < n && i < list.length; i++) {
      const at = D + day.h0 * HOUR + Math.floor((i * span) / n), x = list[i];
      out.push(x.items ? { at, pg: { meta: x.meta, items: x.items }, end } : { at, item: x, end }); // a work: its movements, one program
    }
  }
  return out.sort((a, b) => a.at - b.at);
}

const STATIONS = TABLE.stations; // src/stations.json, one station a line
STATIONS.forEach(S => { S.fLabel = S.band === 'AM' ? String(S.f) + ' AM' : S.band === 'SW' ? (S.f / 1000).toFixed(3) + ' MHz' : S.f.toFixed(1) + ' FM'; });
// A station named for its frequency (6925) has no call letters of its own to show beside it: where the page would
// give call letters and a name, it gives the name and what kind of station it is (tag).
const nameOf = (S) => (S.name === S.call ? S.tag : S.name);
// Whether a week's catalog gives a station anything to play: Mission Control's tapes, a music station's records,
// 6925's shows (pool); the old-time radio stations always have theirs.
const onAir = (S, P) => (S.type === 'feed' ? (P.tapes || []).length : S.songs ? (P[S.songs] || []).length : S.pool ? (P[S.pool] || []).length : 1) > 0;

// spaced (spaceWeek): each new round of a station's programs starts with half of them that weren't among the last
// round's final half, so none comes back sooner than half a round on (an old-time radio series' episodes, within
// their series); buildStation's pick then holds them apart in time.
function programStream(S, P, r, spaced, recent = []) {
  let q = [];
  const drawn = [], take = () => { const x = q.shift(); drawn.push(x); return x; };
  if (recent.length) { // the week before's last programs (buildStation's before), as if drawn just now, oldest first
    const all = S.key === 'tapers' ? P.shows : S.key === 'nocturne' ? P.works : S.key === 'storytime' ? P.stories : S.key === 'numbers' ? P.pirates : (P[S.key] || []).flatMap((x) => x.eps);
    const by = new Map(all.map((x) => [progKey(x.items ? x.items[0] : x), x]));
    for (const k of recent) if (by.has(k)) drawn.push(by.get(k));
  }
  const round = (all) => {
    const fresh = shuffle(all, r);
    if (!spaced) return fresh;
    const half = Math.floor(all.length / 2), recent = new Set(drawn.slice(-half)), head = new Set(fresh.filter((x) => !recent.has(x)).slice(0, half));
    return [...head, ...fresh.filter((x) => !head.has(x))];
  };
  if (S.key === 'tapers') return () => { if (!q.length) q = round(P.shows); return take(); };
  if (S.key === 'nocturne') return () => { if (!q.length) q = round(P.works); return take(); };
  if (S.key === 'storytime') return () => { if (!q.length) q = P.stories.length && P.stories[0].crate ? P.stories.slice() : round(P.stories); return take(); };
  if (S.key === 'numbers') return () => { if (!q.length) q = round(P.pirates); return { items: [take()], meta: null }; };
  const series = P[S.key]; let last = -1;
  // A series' episodes for the next round: a serial's in order; another's shuffled, spaced as a station's rounds are.
  const order = (s) => {
    if (s.serial) return s.eps.slice();
    const fresh = shuffle(s.eps, r);
    if (!spaced) return fresh;
    const half = Math.floor(s.eps.length / 2), mine = new Set(s.eps), recent = new Set(drawn.filter((x) => mine.has(x)).slice(-half)), head = new Set(fresh.filter((x) => !recent.has(x)).slice(0, half));
    return [...head, ...fresh.filter((x) => !head.has(x))];
  };
  const refill = series.length && series[0].crate ? () => { // a crate's series spread through the week: each next episode from a series drawn by how many it has left, not the last one's where another is left
    const qs = series.map(order), out = [];
    for (let n = qs.reduce((a, q) => a + q.length, 0); n > 0; n--) {
      const live = qs.filter((q) => q.length).length;
      let pick = -1;
      for (let tries = 0; tries < 4 && (pick < 0 || (pick === last && live > 1)); tries++) { let x = r() * n; pick = qs.findIndex((q) => (x -= q.length) < 0); }
      if (pick === last && live > 1) pick = qs.findIndex((q, i) => q.length && i !== last);
      out.push(qs[pick].shift()); last = pick;
    }
    return out;
  } : () => { const qs = series.map(order); const out = []; while (qs.some(x => x.length)) { const order = shuffle(qs.map((x, i) => i).filter(i => qs[i].length), r); if (order.length > 1 && order[0] === last) order.push(order.shift()); for (const i of order) { out.push(qs[i].shift()); last = i; } } return out; };
  return () => { if (!q.length) q = refill(); return { items: [take()], meta: null }; };
}

// soft: whether a program running through the top of the hour has its legal ID read over it, on a station marked
// softId (softWeek); true or false whatever the week's date, or left out for the week's own. before: what the station
// started late in the week before (spacingBefore), which the spacing keeps from coming back too soon after the boundary.
function buildStation(S, week, P, soft, before) { return promoPass(S, week, P, S.type === 'feed' ? buildFeed(S, week, P) : buildWeek(S, week, P, soft, before)); }
function buildWeek(S, week, P, soft, before) {
  const L = weekLen(week); // 168 hours, or 167 or 169 in a week the clocks change
  soft = !!S.softId && (soft == null ? softWeek(week) : !!soft);
  if (!onAir(S, P)) return [{ k: 'interval', s: 0, d: L }];
  const r = rng(hash(S.key) ^ Math.imul(week + 7, 2654435761));
  const segs = []; let t = 0;
  const push = (o, d) => { if (o.set && d === undefined) return o.set.forEach((x) => push(x)); const dur = d === undefined ? o.d : d; segs.push(Object.assign({}, o, { s: t, d: dur })); t += dur; }; // a record in parts: its parts, in order
  // Each legal ID and each station break carries its place in the week's run of them (n), so the page
  // plays the station's recorded IDs and sweepers in turn, the same one for every listener.
  const PB = P.brk || ID, ann = { id: 0, imaging: 0 }, yr = S.songs && P[S.songs + 'Year'] ? { yr: P[S.songs + 'Year'] } : {};
  const brk = (k, d, o) => push(Object.assign({ k, n: ann[k]++ }, yr, o), d); // yr: the Jukebox's year this week, for its line naming it
  // Fill up to T from the pools in order, each up to its count: whatever is next in rotation while
  // there's room, then the closest fit of one or two items for the last stretch, so nothing has to be
  // cut short to make the break. Whatever can't be filled plays the interval signal.
  const packTo = (T, pools) => {
    const used = new Set();
    const from = (pl, max, wide) => { // wide: the whole pool, not just the next pl.look in rotation
      for (let n = 0; T - t >= 15 && n < max; ) {
        if (T - t > 2 * pl.long) { const it = pl.pool.take(T - t, 1e9, used); if (!it) return; used.add(tkey(it)); push(it); n++; }
        else {
          const R = T - t, pool = pl.pool;
          const idx = pool.closest(R, wide ? pool.a.length : pl.look, used);
          if (!idx.length) return;
          pool.use(idx).forEach((it) => { used.add(tkey(it)); push(it); }); n += idx.length;
        }
      }
    };
    pools.forEach((pl) => from(pl, pl.max)); pools.forEach((pl) => from(pl, pl.max));
    // Rarely, every item next in rotation is too long for what's left (the short ones were used lately).
    // Rather than over a minute of interval signal, look through the whole pool. A week that never gets
    // here schedules exactly as before.
    if (T - t > 60) pools.forEach((pl) => from(pl, pl.max, true));
    if (T - t > 0) push({ k: 'interval' }, T - t);
  };
  const poolOf = (name, max, look, keep) => { const pool = new Pool(Array.isArray(name) ? name : P[name], r, keep); return { pool, max, look, long: pool.a.reduce((m, x) => Math.max(m, x.d), 0) }; };
  if (S.type === 'music') {
    const songs = [poolOf(S.songs, 1e9, 90)], hol = holTargets(S, week, P);
    // A block of the station's own records (blockSongs: the Gramophone's sacred records, Sundays 8 to 9 AM Eastern from
    // the week of 4 Jan 2027): an hour the week's snapshot names (P.blockHours) plays them, not the rotation.
    // From a crate (the week's, tools/ndlib.py sacred_crate) they play in the crate's order.
    const BH = (P.blockHours && P.blockHours[S.key]) || [], blockPool = S.blockSongs && BH.length && (P[S.blockSongs] || []).length ? [poolOf(S.blockSongs, 1e9, 90, !!P[S.blockSongs][0].crate)] : null;
    const poolFor = (h) => (blockPool && BH.some(([a, e]) => h * HOUR >= a && h * HOUR < e) ? blockPool : songs);
    let hi = 0;
    // Holiday records (holTargets) due before `end`, each at its time between records; one with no room left in
    // the hour waits for the next. One that would leave the hour more than a minute that none of the station's records
    // fills (less than its shortest, with half a minute to spare) gives way to one of the next due that leaves less
    // than a minute, or room enough; failing that, it waits, and the station's own records fill the hour (audit T9's
    // rehearsal, 8 Dec 2026: on Christmas Eve and Christmas Day the Gramophone and the Jukebox played 61 to 94 s of
    // interval signal before some hours, their records being none shorter than 103 s).
    const shortest = Math.min(...(P[S.songs] || []).map((x) => x.d)), dead = (R) => Number.isFinite(shortest) && R > 60 && R < shortest + 30;
    const roomy = (x, end) => t < x.end && t + x.item.d <= end - 30 && !dead(end - t - x.item.d);
    const holHour = (end) => {
      while (hi < hol.length && hol[hi].at < end) {
        let x = hol[hi];
        if (t >= x.end) { hi++; continue; } // its day is over
        if (t + x.item.d > end - 30) return;
        if (!dead(end - t - x.item.d)) while (t < x.at) { const s = songs[0].pool.take(Math.min(x.at - t + 240, end - t - x.item.d - 30), 90); if (!s) break; push(s); }
        if (dead(end - t - x.item.d)) {
          let j = hi + 1;
          while (j < hol.length && j <= hi + 12 && hol[j].at < end && !roomy(hol[j], end)) j++;
          if (!(j < hol.length && j <= hi + 12 && hol[j].at < end)) return;
          hol.splice(hi, 0, hol.splice(j, 1)[0]); x = hol[hi];
        }
        hi++;
        if (t + x.item.d <= end) push(x.item);
      }
    };
    // In a week with its own break (brk), a music station also airs a sweeper between records about every
    // quarter hour: before the first record to start at or after :15, :30 and :45. The hour is packed
    // short by their length, so it still ends on the hour; a sweeper gets the break less the next
    // record's load gap, as a program's does.
    const lead = (P[S.songs][0] && P[S.songs][0].lead) || 0, sweep = P.brk ? PB - lead : 0;
    for (let h = 0; h < L / HOUR; h++) {
      brk('id', ID);
      const pool = poolFor(h);
      if (!sweep) { if (pool === songs) holHour((h + 1) * HOUR); packTo((h + 1) * HOUR, pool); continue; }
      const i0 = segs.length, t0 = t;
      if (pool === songs) holHour((h + 1) * HOUR - 3 * sweep);
      packTo((h + 1) * HOUR - 3 * sweep, pool);
      const hour = segs.splice(i0); t = t0;
      let q = 1;
      for (const g of hour) {
        if (q <= 3 && g.k === 'music' && !(g.part && g.part[0] > 1) && t >= h * HOUR + q * QH) { brk('imaging', sweep); q++; while (q <= 3 && t >= h * HOUR + q * QH + QH / 2) q++; } // never between a record's parts
        push(g, g.d);
      }
      if (q <= 3) push({ k: 'interval' }, (4 - q) * sweep); // too few records to carry them all: interval signal, as for any short hour
    }
    return segs;
  }
  const pools = S.fill.map(([name, max]) => poolOf(name, max, 48));
  // A program doesn't start again within GAP of its last start where another can (spaceWeek); aired: when each last
  // started, by its first recording, the week before's last ones too (before).
  const spaced = spaceWeek(week), GAP = spaced ? SPACE : 0, keyOf = (b) => progKey(b.pg.items[0]);
  const aired = new Map(spaced && before ? before.map(([k, ago]) => [k, -ago]) : []);
  const next = programStream(S, P, r, spaced, spaced && before ? before.map(([k]) => k) : []), who = (b) => b.pg.items[0].a, waiting = [];
  const hq = holTargets(S, week, P).map((h) => (h.pg ? h : { at: h.at, end: h.end, pg: { items: [h.item], meta: null }, exact: h.exact }));
  const wins = blockWindows(S, week, P); // the block's hours (blockTargets fills them), out of bounds to the rest
  const nightsOn = !!(P['night_' + S.key] && P['night_' + S.key].length); // a week of program blocks' nights (from 4 Jan 2027)
  // From noon on Christmas Eve to the end of Christmas Day the fills between programs are Christmas ones where the
  // station has them (78s, poems).
  const xfill = S.fill.some(([name]) => P['hol_' + name] && P['hol_' + name].length) ? S.fill.map(([name, max], i) => (P['hol_' + name] && P['hol_' + name].length ? poolOf('hol_' + name, max, 48) : pools[i])) : null;
  // Story Hour's children's hour (its nights of children's stories, from the week of 4 Jan 2027) has only children's
  // poems between its stories (Matt, 7 Dec 2026): the poems the catalog lists as its children's (P.kidPoems), and only in
  // a week that has such a night, so no other week's draws change.
  const kidsNights = S.key === 'storytime' && P.kidPoems && P.kidPoems.size ? (P['night_' + S.key] || []).filter((nt) => nt.g === 'kids') : [];
  const kidsList = kidsNights.length ? (P.poems || []).filter((x) => P.kidPoems.has(x.id + '/' + x.f)) : [];
  const kfill = kidsList.length ? S.fill.map(([name, max], i) => (name === 'poems' ? poolOf(kidsList, max, 48) : pools[i])) : null;
  const holFill = (x) => { if (!xfill) return null; const d = Math.floor(x / 86400), ymd = dayOf(week, d), md = ymd.slice(5); return holDay(S, P, ymd) && (md === '12-25' || (md === '12-24' && x - d * 86400 >= 12 * HOUR)) ? xfill : null; };
  const fillsAt = (x) => holFill(x) || (kfill && kidsNights.some((nt) => x >= nt.a && x < nt.x) ? kfill : pools);
  // the shortest gap a fill can count on: the 20th-percentile item of its finest pool
  const least = Math.min(...pools.map((pl) => pl.pool.a.map((x) => x.d).sort((x, y) => x - y)[Math.floor(pl.pool.a.length / 5)]));
  let last = null;
  for (;;) {
    while (waiting.length < 6) { const pg = next(); waiting.push({ pg, d: pg.items.reduce((a, x) => a + x.d, 0) - (pg.items[0].lead || 0), passed: 0 }); } // d: the program, from its first sound
    // Of the next six programs, the one that can start soonest. Each series stays in order, the same
    // one doesn't run back to back unless that saves ten minutes of filler (a serial's next chapter
    // may), and every time a program is passed over it gains two minutes on the others. One that
    // started within GAP waits, unless all of them did: then the one that started longest ago.
    let pick = -1, best = Infinity, stale = -1, ago = -1;
    waiting.forEach((b, i) => {
      if (waiting.findIndex((x) => who(x) === who(b)) !== i) return;
      const pb = breakFor(S, b.d, PB), B = startFor(S, b, t, least, pb, soft, wins);
      if (B + pb + b.d + ID * (Math.ceil((b.d + pb) / HOUR) + 1) > L) return;
      const cost = B - t + (who(b) === last && !b.pg.items[0].sr ? 600 : 0) - 120 * b.passed;
      const since = aired.has(keyOf(b)) ? B - aired.get(keyOf(b)) : Infinity;
      if (since >= GAP) { if (cost < best) { best = cost; pick = i; } } else if (since > ago) { ago = since; stale = i; }
    });
    if (pick < 0) pick = stale;
    // A holiday program that's due goes next instead, once the regular pick would start within 15 minutes of its time
    // or end 15 after; and one with an exact time (a concert timed to midnight, the first part of a story read in
    // parts) goes in at that time to the minute whenever the next would run into it, fills taking the air until then.
    // One that would start after the end of its day's hours waits for another day.
    let b = null;
    const span = (h) => h.pg.items.reduce((a, x) => a + x.d, 0) - (h.pg.items[0].lead || 0);
    // (one on the hour, top: a countdown serial's chapter, has its station break there, the legal ID, as a program
    // starting at :00 does)
    const holStart = (h, hd, hpb) => (h.exact ? Math.max(Math.ceil(t), h.top ? h.at : h.at - hpb) : startFor(S, { pg: h.pg, d: hd }, t, least, hpb, soft, wins));
    for (let i = 0; i < hq.length; ) { const h = hq[i], hd = span(h); if (holStart(h, hd, breakFor(S, hd, PB)) < h.end) i++; else hq.splice(i, 1); }
    // In a week of program blocks, a pick that would run into the next program with an exact time (a night's) gives way
    // to the cheapest of the others waiting that ends before it, where one does, rather than leave the air until then
    // to the fill (Story Hour's 7 PM hour, between its genre hours, would go to poems behind a story of an hour and a half).
    if (nightsOn && pick >= 0) {
      const ex = hq.find((x) => x.exact);
      const endOf = (w) => { const wpb = breakFor(S, w.d, PB); return startFor(S, w, t, least, wpb, soft, wins) + wpb + w.d; };
      const exB = ex ? (ex.top ? ex.at : ex.at - breakFor(S, span(ex), PB)) : Infinity;
      if (ex && endOf(waiting[pick]) > exB) {
        let alt = -1, cheapest = Infinity;
        waiting.forEach((w, i) => {
          if (waiting.findIndex((x) => who(x) === who(w)) !== i || endOf(w) > exB) return;
          const B = startFor(S, w, t, least, breakFor(S, w.d, PB), soft, wins);
          const cost = B - t + (who(w) === last && !w.pg.items[0].sr ? 600 : 0) - 120 * w.passed;
          if ((aired.has(keyOf(w)) ? B - aired.get(keyOf(w)) : Infinity) >= GAP && cost < cheapest) { cheapest = cost; alt = i; }
        });
        if (alt >= 0) pick = alt;
      }
    }
    if (hq.length) {
      const ex = hq.find((x) => x.exact), exB = ex ? (ex.top ? ex.at : ex.at - breakFor(S, span(ex), PB)) : Infinity;
      let next = null, nextE = Infinity; // what plays next by the other rules, and when it would end
      if (!hq[0].exact) {
        const h = hq[0], hd = span(h), hpb = breakFor(S, hd, PB), hB = holStart(h, hd, hpb);
        let due;
        if (pick < 0) due = hB + hpb + hd + ID * (Math.ceil((hd + hpb) / HOUR) + 1) <= L;
        else { const w = waiting[pick], wpb = breakFor(S, w.d, PB), WB = startFor(S, w, t, least, wpb, soft, wins), WE = WB + wpb + w.d; due = WB >= h.at - 900 || WE > h.at + 900; if (!due) nextE = WE; }
        if (due) { next = h; nextE = hB + hpb + hd; }
      } else if (pick >= 0) { const w = waiting[pick], wpb = breakFor(S, w.d, PB); nextE = startFor(S, w, t, least, wpb, soft, wins) + wpb + w.d; }
      if (ex && nextE > exB) { hq.splice(hq.indexOf(ex), 1); b = { pg: ex.pg, d: span(ex), passed: 0, at: ex.at, top: ex.top }; }
      else if (next) { hq.shift(); b = { pg: next.pg, d: span(next), passed: 0, at: null }; }
      else if (pick < 0) hq.length = 0; // none of the rest fit before the week ends
    }
    if (!b && pick < 0) { // nothing fits before the week ends: filler, hour by hour
      if (t < L && t % HOUR === 0) brk('id', ID);
      for (let top = (Math.floor(t / HOUR) + 1) * HOUR; top <= L; top += HOUR) { packTo(top, fillsAt(top - 1)); if (top < L) brk('id', ID); }
      break;
    }
    if (!b) { b = waiting.splice(pick, 1)[0]; waiting.forEach((x) => x.passed++); }
    const pb = breakFor(S, b.d, PB), B = b.at != null ? Math.max(Math.ceil(t), b.top ? b.at : b.at - pb) : startFor(S, b, t, least, pb, soft, wins);
    aired.set(keyOf(b), B);
    const pl = fillsAt(t), mixed = S.mix && pl.length > 1 && r() < S.mix ? [pl[1], pl[0], ...pl.slice(2)] : pl; // mix: the share of gaps that open with the second pool
    // Filler that runs through a top of the hour stops for the legal ID on it, as the week's last hours do (the
    // spacing can put the next program past the next :00).
    if (!S.free && B > t) { if (t > 0 && t % HOUR === 0 && !(segs.length && segs[segs.length - 1].k === 'id')) brk('id', ID); for (let top = (Math.floor(t / HOUR) + 1) * HOUR; top < B; top += HOUR) { packTo(top, mixed); brk('id', ID); } }
    packTo(B, mixed);
    brk(B % HOUR ? 'imaging' : 'id', pb - (b.pg.items[0].lead || 0));
    // Through each top of the hour, the legal ID goes into the nearest natural break: between two
    // items, but not where one track runs straight into the next (a '>' after its title).
    const items = b.pg.items, flows = (i) => SEGUE.test(items[i].t || '');
    // (A pirate keeps no clock and gives no legal ID: 6925 identifies itself only in the breaks that fall on the hour.)
    let top = S.free ? Infinity : (Math.floor(t / HOUR) + 1) * HOUR, owed = false;
    if (soft) { // read over the program at each top of the hour in it, no stop; the hour kept clear, in the next natural break
      items.forEach((it, i) => {
        if (owed && (i === 0 || !flows(i - 1))) { brk('id', ID, { pi: -1 }); owed = false; }
        const o = Object.assign({}, it, { p: b.pg.meta, pi: i });
        for (; top < t + it.d; top += HOUR) if (i === b.pg.clear) owed = true; else (o.sid = o.sid || []).push([top - t, ann.id++]);
        push(o);
      });
    } else items.forEach((it, i) => {
      const natural = i === 0 || !flows(i - 1);
      if (owed && natural) { brk('id', ID, { pi: -1 }); owed = false; }
      // A run of tracks that segue is weighed at its first: the ID goes before the run or after it, whichever is
      // nearer the hour the run goes through (5 Dec: Furthur's 92-minute run took its ID after it, 47 minutes past
      // the hour, when the break before it was 46 minutes before).
      let j = i, end = t + it.d; if (natural) while (j < items.length - 1 && flows(j)) end += items[++j].d;
      if (!owed && end > top) {
        if (natural && top - t <= end - top) brk('id', ID, { pi: -1 }); else owed = true;
        top += HOUR;
      }
      push(Object.assign({}, it, { p: b.pg.meta, pi: i }));
    });
    if (owed) brk('id', ID, { pi: -1 });
    last = who(b);
  }
  return segs;
}

// Mission Control (type 'feed'): NASA's commentary tapes back to back, a mission at a time, in mission order.
// Each tape has a slot of its own, a whole number of half hours: its catalog length, a margin for the breaks
// inside it, and at least FEED_REST for programs after it. The cycle of slots has a fixed length from EPOCH, so
// where it stands is a matter of the clock alone and no week depends on the one before: a slot that runs over
// a week's end is built the same way by both weeks, each keeping its own part. A slot opens with a station
// break (the legal ID on the hour). The tape plays through, stopping for the legal ID at each top of the hour
// where it is quietest nearest the hour (below), and picking up where it stopped, its load gap after the break;
// its long dead air is closed up. A sweeper follows the tape, then programs and
// short pieces fill the slot, with the legal ID at each top of the hour between them. They come in rotation
// through each pass of the cycle, so a program airs again only once most of the others have.
const FEED_REST = 25 * 60, FEED_PAD = 300, FEED_CUT = 600;
// A tape's dead air (its gaps, measured with its levels): a stretch longer than CLOSE_MIN plays only CLOSE_KEEP
// at each end, so with the load gap of the jump between them the listener hears about four seconds of quiet
// where the feed went quiet for minutes, and doesn't take it for a fault (Matt's call, 30 Nov). Two such stretches
// with less than CLOSE_RUN of sound between them close up as one, so the page doesn't load the file again for a
// click or a burst of static: Apollo 8's tapes, which ran through the crew's sleep, are full of them. Of the 333
// such bits of sound under 10 s in all the tapes (1 Dec), 186 are under a second, most of them 0.3 s; the rest
// spread evenly from 1 to 10 s, where a word or a radio check could be, so those still play. Measuring lays the
// tapes' pauses on the same rule (tools/loudness_survey.js).
const CLOSE_MIN = 15, CLOSE_KEEP = 1, CLOSE_RUN = 1;
// The dead air a tape closes up, [from, to] in its file: the stretches over CLOSE_MIN, joined across short sound.
function shutOf(gaps) {
  const out = [];
  for (const [a, b] of gaps || []) {
    if (b - a <= CLOSE_MIN) continue;
    const p = out[out.length - 1];
    if (p && a - p[1] < CLOSE_RUN) p[1] = b; else out.push([a, b]);
  }
  return out;
}
const feedSlots = (P) => P.tapes.map((x) => Math.ceil((x.d0 + FEED_PAD + FEED_REST) / (2 * QH)) * 2 * QH);
function feedSlot(S, P, it, T, L, pools, end, trace) {
  const segs = [], PB = P.brk || ID, gap = it.lead || 0, used = new Set();
  let t = T, done = Math.floor(T / HOUR) * HOUR; // done: the last top of the hour that has had its legal ID (the slot before saw to any before T)
  const push = (o, d) => { segs.push(Object.assign({}, o, { s: t, d })); t += d; };
  const brk = (k, d, o) => push(Object.assign({ k }, o), d);
  const owed = () => done + HOUR; // the next top of the hour due its ID: they come in order, none skipped
  // A recording that may run through the top of the hour, in pieces: each a stretch of the file with its load
  // gap before it, and the legal ID between them where the recording is quietest nearest the hour. A pause
  // before the hour gives the ID early, and the hour is then done: the recording plays on through it, and
  // whatever follows doesn't give that hour a second ID. A tape's long dead air is closed up: it plays in runs,
  // each stretch of dead air longer than CLOSE_MIN cut to CLOSE_KEEP at each end, and the jump over the rest is
  // a piece of its own (jump: the page loads the file again from there), its load gap in the quiet. A jump near
  // the hour is where the ID goes, in the dead air; failing that, the pause in the talk nearest the hour (pz,
  // measured with its levels on the tape as it plays); failing both, the hour itself.
  const through = (x) => {
    const lead = x.lead || 0, end = x.out != null ? x.out : (x.skip || 0) + x.d - lead, s0 = x.skip || 0; // s0, e0: the whole recording, for the card
    const runs = [];
    let a0 = s0, e1 = end;
    for (const [a, b] of shutOf(x.gaps)) {
      if (a <= a0 + CLOSE_KEEP) { a0 = Math.max(a0, b - CLOSE_KEEP); continue; } // dead air it opens with: it starts after it
      if (b >= e1 - CLOSE_KEEP) { e1 = a + CLOSE_KEEP; break; } // dead air it ends with: it ends in it
      runs.push([a0, a + CLOSE_KEEP]); a0 = b - CLOSE_KEEP;
    }
    runs.push([a0, e1]);
    const last = runs.length - 1;
    let r = 0, from = runs[0][0], pi = 0, jump = false; // where it stands: run r, from file position `from`; jump: the next piece follows the last with no break between
    const start = (k) => (k === r ? from : runs[k][0]);
    const when = (k, p) => { let w = t; for (let j = r; j < k; j++) w += lead + Math.ceil(runs[j][1] - start(j)); return w + lead + (p - start(k)); }; // when position p of run k plays, if nothing stops before it
    const piece = (b) => { push(Object.assign({}, x, { skip: from, out: b, lead, pi: pi++, s0: runs[0][0], e0: e1 }, jump ? { jump: true } : {}), lead + Math.ceil(b - from)); jump = true; };
    const emit = (k, p) => { // play on to position p of run k
      while (r < k) { piece(runs[r][1]); r++; from = runs[r][0]; }
      piece(p);
      if (p === runs[r][1] && r < last) { r++; from = runs[r][0]; } else from = p;
    };
    for (;;) {
      const top = owed();
      if (when(last, e1) - top < 60) { emit(last, e1); if (t > top) { brk('id', ID); done = top; } return; } // all of it before the hour, or the hour turning in its last minute: the ID right after
      let best = null;
      const consider = (k, p) => { const d = Math.abs(when(k, p) - top); if (d <= FEED_CUT && (!best || d < best.d)) best = { k, p, d }; };
      for (let k = r; k <= last && when(k, start(k)) - top <= FEED_CUT; k++) {
        const a = start(k), b = runs[k][1];
        for (const y of x.pz || []) if (y > a + 60 && y < b - 60) consider(k, y);
        if (k < last && b - a >= 5) consider(k, b);
      }
      if (!best) { // nowhere quiet near it: the hour itself, in the run it falls in, clear of the run's ends (a short run: its end, the jump)
        let k = r; while (k < last && when(k, runs[k][1]) <= top) k++;
        const a = start(k), b = runs[k][1], m = Math.min(60, (b - a) / 2);
        best = { k, p: b - a < 120 && k < last ? b : Math.min(b - m, Math.max(a + m, a + (top - when(k, a)))) };
      }
      emit(best.k, best.p);
      brk('id', ID, { pi: -1 }); done = top; jump = false;
    }
  };
  if (T % HOUR) brk('imaging', PB - gap); else { brk('id', PB - gap); done = T; }
  // A tape whose levels the page hasn't (it doesn't air in the page's weeks), with its end from the snapshot: one
  // piece to there, the hour's legal IDs inside it as the snapshot gives them taken as done.
  if (end && it.out == null && T + end[0] > t) { push(Object.assign({}, it, { pi: 0 }), T + end[0] - t); done = T + end[1]; } else through(it);
  if (trace) Object.assign(trace, { to: t - T, done: done - T }); // where the tape ended (feedEndsOf)
  // The rest of the slot: a sweeper, then programs while there's room for one (10 minutes), each the best fit
  // among the next few in their rotation, or when none of those fits, the one that has waited longest of any
  // that does, playing through the hour as the tape does; then short pieces, as close to each break as they
  // come, the legal ID at each top of the hour between them; then the interval signal for what's left.
  const E = T + L, [pg, sh] = pools, room = () => E - t - ID - gap - 1; // a program may need one ID inside it, and its two pieces round up to whole seconds
  if (E - t > PB + 60) { if (owed() < t + PB - gap) { brk('id', PB - gap); done = owed(); } else brk('imaging', PB - gap); } // the hour turning in the sweeper: the legal ID in its place
  for (let k = 0; k < 6 && room() >= 600; k++) {
    const idx = pg.pool.fit(room(), pg.look, used);
    const xs = idx.length ? pg.pool.use(idx) : [pg.pool.take(room(), pg.pool.a.length, used)].filter(Boolean);
    if (!xs.length) break;
    for (const x of xs) { used.add(x.t); through(x); }
  }
  const shorts = (U) => {
    for (let k = 0; k < 3 && U - t >= 15; k++) {
      const idx = sh.pool.closest(U - t, sh.pool.a.length, used);
      if (!idx.length) break;
      sh.pool.use(idx).forEach((x) => { used.add(x.t); push(x, x.d); });
    }
    if (U - t > 0) push({ k: 'interval' }, U - t);
  };
  for (let top = owed(); top < E; top = owed()) { shorts(top); brk('id', ID); done = top; }
  shorts(E);
  return segs;
}
// Pass c of the cycle, slot by slot, its programs and short pieces in a rotation of their own (a short look
// ahead in it, so the rotation and not the best fit decides). Kept for the few passes a page asks about.
const FEED = new WeakMap();
function feedPass(S, P, c) {
  let m = FEED.get(P); if (!m) FEED.set(P, (m = new Map()));
  if (m.has(c)) return m.get(c);
  const slots = feedSlots(P), cycle = slots.reduce((a, b) => a + b, 0), r = rng(hash('mission') ^ Math.imul(c + 1, 2654435761));
  const pools = S.fill.map(([name], i) => ({ pool: new Pool(P[name] || [], r), look: i ? 16 : 8 }));
  const out = []; let T = c * cycle;
  const half = (T) => (T % HOUR ? 1 : 0); // a slot starting on the hour, or on the half hour
  slots.forEach((L, j) => { const x = P.tapes[j]; out.push(feedSlot(S, P, x, T, L, pools, x.ends ? x.ends[half(T)] : null)); T += L; });
  m.set(c, out); if (m.size > 6) m.delete(m.keys().next().value);
  return out;
}
// Where each tape ends in its slot, [to, done] from the slot's start, for a slot starting on the hour and for one on
// the half hour (feedEnds in parseCatalog): what tools/build.py carries in a page's week, from the snapshot's levels.
function feedEndsOf(S, P) {
  return (P.tapes || []).map((it) => [0, 1800].map((T0) => {
    const trace = {};
    feedSlot(S, P, it, 4 * WEEK + T0, 400 * HOUR, S.fill.map(() => ({ pool: new Pool([], rng(1)), look: 1 })), null, trace);
    return [trace.to, trace.done];
  }));
}
// Times the feed breaks from the missions' order for a tape at its own hour (seconds since EPOCH), and how long it
// keeps the air (whole hours, so the feed's tops of the hour stay on the hour): the missions then pick up where they
// left off, that much later, from then on. Christmas Eve 2026 (Matt's call, 1 Dec): Apollo 8's tape of 24 Dec 1968
// from 7:11 PM Eastern (6:11 PM in Houston), when it began, through the broadcast from lunar orbit at about 9:30.
const FEED_BREAKS = [{ at: Date.UTC(2026, 11, 25, 0, 11) / 1000 - EPOCH, m: 'Apollo8', f: '027-AAA.mp3', d: 4 * HOUR }];
// The feed's segments in feed time [A, B): each slot overlapping it, whole.
function feedRange(S, P, A, B) {
  const slots = feedSlots(P), N = slots.length, cycle = slots.reduce((a, b) => a + b, 0), at = [];
  slots.reduce((a, d) => (at.push(a), a + d), 0);
  let c = Math.floor(A / cycle), j = 0;
  while (j + 1 < N && c * cycle + at[j + 1] <= A) j++;
  const out = [];
  for (let T = c * cycle + at[j]; T < B; ) {
    out.push(...feedPass(S, P, c)[j]);
    T += slots[j];
    if (++j === N) { j = 0; c++; }
  }
  return out;
}
function buildFeed(S, week, P) {
  if (!P.tapes || !P.tapes.length) return [{ k: 'interval', s: 0, d: weekLen(week) }];
  const W0 = weekStart(week) - EPOCH, W1 = W0 + weekLen(week), out = [], ann = { id: 0, imaging: 0 }; // the week, in seconds since EPOCH
  // The week in pieces of real time: the feed, shifted by the breaks before it, and any break's own slot.
  const pieces = [];
  let shift = 0, a = W0;
  for (const ev of FEED_BREAKS) {
    if (ev.at + ev.d <= W0) { shift += ev.d; continue; }
    if (ev.at >= W1) break;
    if (ev.at > a) pieces.push({ from: a, to: ev.at, shift, cut: true }); // cut: a recording running into the break stops there
    pieces.push({ ev, from: Math.max(ev.at, W0), to: Math.min(ev.at + ev.d, W1), shift: 0 });
    a = Math.min(ev.at + ev.d, W1); shift += ev.d;
  }
  if (a < W1) pieces.push({ from: a, to: W1, shift });
  for (const pc of pieces) {
    let segs;
    if (pc.ev) {
      const tape = P.tapes.find((x) => x.id === pc.ev.m && x.f === pc.ev.f), r = rng(hash('mission') ^ Math.imul(pc.ev.at, 2654435761));
      const pools = S.fill.map(([name], i) => ({ pool: new Pool(P[name] || [], r), look: i ? 16 : 8 }));
      segs = tape ? feedSlot(S, P, tape, pc.ev.at, pc.ev.d, pools) : [{ k: 'interval', s: pc.ev.at, d: pc.ev.d }];
    } else segs = feedRange(S, P, pc.from - pc.shift, pc.to - pc.shift);
    for (const g0 of segs) {
      const g = pc.shift ? Object.assign({}, g0, { s: g0.s + pc.shift }) : g0;
      const s0 = Math.max(g.s, pc.from), s1 = Math.min(g.s + g.d, pc.to);
      if (s1 <= s0) continue;
      const x = Object.assign({}, g, { s: s0 - W0, d: s1 - s0 }), into = s0 - g.s;
      if (into > 0 && g.f) { const lead = g.lead || 0; if (into <= lead) x.lead = lead - into; else { x.lead = 0; x.skip = (g.skip || 0) + into - lead; } }
      if (pc.cut && s1 < g.s + g.d && g.f && g.out != null) x.out = (x.skip || 0) + x.d - (x.lead || 0); // where the feed picks it up after the break
      if (x.k === 'id' || x.k === 'imaging') x.n = ann[x.k]++;
      out.push(x);
    }
  }
  return out;
}

// Weekly snapshots: each week schedules from a frozen copy of the catalog (snapshots/ in the
// repo). A snapshot names the Monday it starts and any files to hold out of it.
const weekOf = (ymd) => (Date.parse(ymd + 'T00:00:00Z') / 1000 / DAY - EPOCH_DAY) / 7; // the week a Monday starts
function excludeFiles(P, ex) {
  if (!ex || !ex.length) return P;
  const out = new Set(ex), keep = (x) => !(x && typeof x.id === 'string' && typeof x.f === 'string' && out.has(x.id + '/' + x.f));
  for (const k of Object.keys(P)) if (Array.isArray(P[k])) P[k] = P[k].filter(keep).map(o => { for (const c of ['eps', 'items']) if (Array.isArray(o[c])) o = Object.assign({}, o, { [c]: o[c].filter(keep) }); return o; }).filter(o => !(Array.isArray(o.eps) && !o.eps.length) && !(Array.isArray(o.items) && (!o.items.length || o.items.length < (o.whole || 0))));
  return P;
}
// Per-file levels a snapshot carries (catalog/levels.json, from tools/levels.js), by Archive item:
// [gain dB toward one loudness, seconds of silence to skip at the start, where the file ends on air], and for
// a long recording that takes station breaks inside it, the gain without the limiter and the pauses in its
// talk (seconds into the file), where a break can go.
// The schedule uses the trimmed length, rounded up to a whole second; the player starts each file at
// its skip point and applies the gain. A file with no entry plays whole, as before.
// Each recording in a parsed catalog, once, in the order applyLevels meets it: f(recording).
function eachRecording(P, f) {
  const vis = new Set();
  const walk = (o) => {
    if (!o || typeof o !== 'object' || vis.has(o)) return; vis.add(o);
    if (Array.isArray(o)) return o.forEach(walk);
    if (typeof o.id === 'string' && typeof o.f === 'string') return f(o);
    for (const k of ['eps', 'items']) if (o[k]) walk(o[k]);
  };
  for (const k of Object.keys(P)) walk(P[k]);
}
// A page's week sends each item's levels as a list, not keyed by file name (tools/pack_levels.js; audit P5, 8 Dec
// 2026): the names are in the catalog already, and were most of the levels' bytes. The order is the item's files in
// the week's catalog, each once, sorted: id -> Map(file -> place in the list), from the catalog as parsed, before
// anything is held out or added.
function levelOrder(P) {
  const files = new Map(), out = new Map();
  eachRecording(P, (o) => { let s = files.get(o.id); if (!s) files.set(o.id, (s = new Set())); s.add(o.f); });
  for (const [id, s] of files) out.set(id, new Map([...s].sort().map((f, i) => [f, i])));
  return out;
}
function applyLevels(P, LV) {
  if (!LV) return P;
  const vis = new Set(), order = Object.values(LV).some(Array.isArray) ? levelOrder(P) : null;
  const at = (id, f) => { const L = LV[id]; return !L ? null : Array.isArray(L) ? L[order.get(id) ? order.get(id).get(f) : -1] : L[f]; };
  const walk = (o) => {
    if (!o || typeof o !== 'object' || vis.has(o)) return; vis.add(o);
    if (Array.isArray(o)) return o.forEach(walk);
    if (typeof o.id === 'string' && typeof o.f === 'string') { const v = at(o.id, o.f); if (v && v[2] > v[1]) Object.assign(o, { gain: v[0], gain0: v.length > 3 ? v[3] : v[0], skip: v[1], out: v[2], d: Math.max(1, Math.ceil(v[2] - v[1])) }, Array.isArray(v[4]) ? { pz: v[4] } : {}, Array.isArray(v[5]) ? { gaps: v[5] } : {}); return; }
    for (const k of ['eps', 'items']) if (o[k]) walk(o[k]);
  };
  for (const k of Object.keys(P)) walk(P[k]);
  return P;
}
// A week's load gap (a snapshot's gap, whole seconds; from the week of 30 Nov 2026): each recording's
// slot opens with that much quiet before the recording, its lead. A phone takes a second or more to load
// a file, more on an iPhone; it loads in the lead, so the recording starts from its skip point on time
// instead of jumping ahead into its opening to keep the schedule. The slot's length d includes the lead.
function applyGap(P, gap) {
  if (!gap) return P;
  const vis = new Set();
  const walk = (o) => {
    if (!o || typeof o !== 'object' || vis.has(o)) return; vis.add(o);
    if (Array.isArray(o)) return o.forEach(walk);
    if (typeof o.id === 'string' && typeof o.f === 'string') { o.lead = gap; o.d += gap; return; }
    for (const k of ['eps', 'items']) if (o[k]) walk(o[k]);
  };
  for (const k of Object.keys(P)) walk(P[k]);
  return P;
}
// The week's station break goes with its catalog, out of the way of anything that walks the catalog's lists.
const withBreak = (P, brk) => (brk ? Object.defineProperty(P, 'brk', { value: brk, enumerable: false }) : P);
// The page carries this week's snapshot whole; later ones list only the stations, and the items' levels, that change,
// and null for a station's catalog the week before had and this one hasn't (tools/build.py changed_catalog).
const dropped = (cat) => { for (const k of Object.keys(cat)) if (cat[k] === null) delete cat[k]; return cat; };
function loadSnapshots(raw) {
  let prev = {}, prevLv = {}, prevGap = 0, prevBrk = 0;
  // before (spacingBefore), on the page's first week: what each program station started late in the week before
  // each week, by Monday; the scheduler takes it from here (schedulerFor).
  const before = {};
  for (const s of raw) for (const [d, v] of Object.entries(s.before || {})) before[weekOf(d)] = v;
  const out = raw.map(s => {
    const cat = s.partial ? dropped(Object.assign({}, prev, s.catalog)) : s.catalog, lv = s.partial ? Object.assign({}, prevLv, s.levels) : (s.levels || {});
    const gap = s.gap != null ? s.gap : s.partial ? prevGap : 0, brk = s.brk != null ? s.brk : s.partial ? prevBrk : 0;
    prev = cat; prevLv = lv; prevGap = gap; prevBrk = brk;
    const jb = cat.jukebox && cat.jukebox.src ? { src: cat.jukebox.src, y: cat.jukebox.y, n: cat.jukebox.n || 0 } : null; // fetched after the page loads
    return { from: s.from, week: weekOf(s.from), gap, brk, exclude: s.exclude || [], juke: jb, P: withBreak(excludeFiles(applyGap(applyLevels(parseCatalog(cat), lv), gap), s.exclude), brk) };
  }).sort((a, b) => a.week - b.week);
  out.before = before;
  return out;
}
const schedulerFor = (snaps, opt) => makeScheduler((w) => snaps.reduce((p, s) => (s.week <= w ? s.P : p), snaps[0].P), Object.assign({ before: snaps.before }, opt));
// Spacing across the week boundary: for weeks from spacing's first to `upto`, what each program station started in the
// last SPACE of the week before (its key, progKey, and how many seconds before the week's start), from that
// week as built with its own, back to the week before spacing's first. snaps: loadSnapshots of every week from then.
// tools/build.py writes it on the page's first week, where loadSnapshots finds it; each week's schedule is then the
// same whichever page builds it.
function spacingBefore(snaps, upto) {
  const Pfor = (w) => snaps.reduce((p, s) => (s.week <= w ? s.P : p), snaps[0].P), first = weekOf(TABLE.schedule.spacing.from), out = {};
  for (const S of STATIONS) {
    if (S.type !== 'prog') continue;
    let prev;
    for (let w = first - 1; w < upto; w++) {
      const P = Pfor(w), L = weekLen(w);
      if (!onAir(S, P)) { prev = undefined; continue; }
      const segs = buildStation(S, w, P, undefined, prev);
      prev = segs.filter((g) => g.k === 'prog' && g.pi === 0 && g.s >= L - SPACE).map((g) => [progKey(g), Math.round(L - g.s)]);
      (out[w + 1] = out[w + 1] || {})[S.key] = prev;
    }
  }
  return out;
}
// Where each old-time radio station's series left off in week w, for the next week's crate (tools/left_off.js, then
// tools/ndlib.py otr_crate): the week as the page plays it, its spacing chained from spacing's first week, and for each
// station whose week came from a crate, each series' next episode: after the last of its crate episodes the week
// played ['after', item/file, air date], or, where it played none, at the first of them ['at', ...]. A Christmas or
// New Year's program (hk) isn't the crate's, whatever it plays.
//
// And Story Hour's, where its week came from a crate: the crate's stories in order (each by its first file) and those
// the week played, so the next week's crate starts with those it didn't play (tools/ndlib.py story_crate).
function crateLeftOff(snaps, w) {
  const P = snaps.reduce((p, s) => (s.week <= w ? s.P : p), snaps[0].P), out = {};
  const todo = OTR.filter((key) => P[key] && P[key].length && P[key][0].crate), stories = P.stories && P.stories.length && P.stories[0].crate;
  const sacred = P.g78_sacred && P.g78_sacred.length && P.g78_sacred[0].crate;
  if (!todo.length && !stories && !sacred) return out;
  const sch = schedulerFor(snaps, { before: spacingBefore(snaps, w) });
  if (stories) {
    const crate = P.stories.map((x) => x.items[0].id + '/' + x.items[0].f), mine = new Set(crate), aired = new Set();
    for (const g of sch.forWeek(STATIONS.find((x) => x.key === 'storytime'), w)) if (g.k === 'prog' && g.pi === 0 && !g.hk && mine.has(g.id + '/' + g.f)) aired.add(g.id + '/' + g.f);
    out.storytime = { crate, aired: crate.filter((x) => aired.has(x)) };
  }
  if (sacred) { // the Gramophone's Sunday-hour records: its crate, by line, and those its hours played
    const crate = P.g78_sacred.map((x) => x.id + '/' + x.f), mine = new Set(crate), aired = new Set();
    for (const g of sch.forWeek(STATIONS.find((x) => x.key === 'gramophone'), w)) if (g.k === 'music' && mine.has(g.id + '/' + g.f)) aired.add(g.id + '/' + g.f);
    out.gramophone = { crate, aired: crate.filter((x) => aired.has(x)) };
  }
  for (const key of todo) {
    const of = new Map(), left = {};
    for (const s of P[key].concat(P['blk_' + key] || [])) { // a block's series too (blockTargets)
      for (const e of s.eps) of.set(e.id + '/' + e.f, [s.series, e.y || '']);
      left[s.series] = ['at', s.eps[0].id + '/' + s.eps[0].f, s.eps[0].y || ''];
    }
    for (const g of sch.forWeek(STATIONS.find((x) => x.key === key), w)) {
      const hit = g.k === 'prog' && g.pi === 0 && !g.hk && !g.gr && of.get(g.id + '/' + g.f); // not a holiday program's play, nor a block's
      if (hit) left[hit[0]] = ['after', g.id + '/' + g.f, hit[1]];
    }
    out[key] = left;
  }
  return out;
}
// Filler for the rest of a slot whose recording can't play (it won't load, or it ends early): the
// station's own filler, packed like a scheduled gap, without the files in `skip` (URLs), and the same
// choice for the same seed.
function fillerFor(S, P, secs, seed, skip) {
  const names = S.type === 'music' ? [S.songs] : S.fill.map(([name]) => name);
  const items = names.flatMap((n) => P[n] || []).filter((x) => !(skip && skip.has(ia(x.id, x.f))));
  const pool = new Pool(items, rng(seed)), long = pool.a.reduce((m, x) => Math.max(m, x.d), 0), used = new Set(), out = [];
  const add = (it) => { out.push(...(it.set || [it])); used.add(it.t); left -= it.d; }; // a record in parts: its parts, in order
  let left = secs;
  while (left >= 15) {
    if (left > 2 * long) { const it = pool.take(left, 1e9, used); if (!it) break; add(it); continue; }
    let idx = pool.closest(left, 48, used);
    // Nothing among the next 48 fits what's left (a short gap, and the short items used lately): the closest
    // fit from the whole pool, as packTo does, rather than the interval signal.
    if (!idx.length) idx = pool.fit(left, pool.a.length, used);
    if (!idx.length) break;
    pool.use(idx).forEach(add);
  }
  return out;
}
// P is one parsed catalog, or a function from week number to the catalog that week uses.
// opt.soft: buildStation's, for every week (the page's ?softid=1 or 0); opt.before: spacingBefore's, by week.
// opt.wants(week): true when the page has that week, or one before it, still to fetch (audit P5, 8 Dec 2026), which
// it asks for then: the schedule built for the week meanwhile, from the catalog before it, isn't kept.
function makeScheduler(P, opt = {}) {
  const cache = new Map(), Pfor = typeof P === 'function' ? P : () => P;
  const forWeek = (S, week) => { const k = S.key + ':' + week; let s = cache.get(k); if (!s) { s = buildStation(S, week, Pfor(week), opt.soft, opt.before && opt.before[week] && opt.before[week][S.key]); if (!(opt.wants && opt.wants(week))) { cache.set(k, s); if (cache.size > 40) cache.delete(cache.keys().next().value); } } return s; };
  const at = (S, now) => { const week = weekAt(now), base = weekStart(week), off = now - base; const segs = forWeek(S, week); let lo = 0, hi = segs.length - 1; while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (segs[mid].s <= off) lo = mid; else hi = mid - 1; } return { segs, i: lo, seg: segs[lo], off: off - segs[lo].s, week, base, start: base + segs[lo].s }; };
  const isStart = (S, g) => S.type === 'music' ? (g.k === 'music') : (g.k === 'prog' && !g.pi);
  const upcoming = (S, now, n) => { const out = []; const c = at(S, now); let segs = c.segs, i = c.i + 1, base = c.base, week = c.week, guard = 0; while (out.length < n && guard++ < 60000) { if (i >= segs.length) { week++; base = weekStart(week); segs = forWeek(S, week); i = 0; } const g = segs[i]; if (isStart(S, g)) out.push({ at: base + g.s, seg: g }); i++; } return out; };
  const current = (S, now) => { const c = at(S, now); if (S.type === 'music' || c.seg.k === 'prog') { let j = c.i; while (j > 0 && c.segs[j].pi) j--; const g = c.segs[j]; return { seg: c.seg, head: g, at: c.base + g.s, inProg: c.seg.k === 'prog' }; } return { seg: c.seg, head: null, at: c.start, inProg: false }; };
  // Every start upcoming() would list in [from, to), each with the time its program ends.
  const between = (S, from, to) => {
    const out = []; let { segs, i, base, week } = at(S, from), cur = null;
    if (base + segs[i].s < from) i++;
    for (let guard = 0; guard < 200000; guard++, i++) {
      if (i >= segs.length) { week++; base = weekStart(week); segs = forWeek(S, week); i = 0; }
      const g = segs[i], t = base + g.s;
      if (cur && (g.pi > 0 || g.pi === -1)) { cur.end = t + g.d; continue; } // the same program goes on
      if (t >= to) break;
      cur = null; if (isStart(S, g)) out.push(cur = { at: t, seg: g, end: t + g.d });
    }
    return out;
  };
  const forget = (S) => { for (const k of [...cache.keys()]) if (k.startsWith(S.key + ':')) cache.delete(k); }; // its records came in: build its weeks again
  return { at, upcoming, current, between, forWeek, forget, catalog: Pfor };
}

// In Node (the tools), what they use, for require(); the page has these as its script's own names.
if (typeof module === 'object' && module && module.exports) {
  module.exports = { holTargets, feedEndsOf, jukeItems, levelOrder, TABLE, WEEK, EPOCH, DAY, weekStart, weekLen, weekAt, STATIONS, nameOf, onAir, parseCatalog, buildStation, makeScheduler, schedulerFor, ia, details, rng, hash, ID, QH, HOUR, canStart, fillerFor, joinParts, lostPart, weekOf, excludeFiles, loadSnapshots, applyLevels, applyGap, withBreak, breakFor, annPick, annFits, annChime, annChoose, annSoft, promoTake, promoPass, promoZone, easternOffset, PROMO_SPACE, PROMO_JOIN, softWeek, spaceWeek, SPACE, spacingBefore, crateLeftOff, OTR, cdChapters, CD_PER_DAY, ANN_TAIL, CHIME_GAP, CHIME_LEN, FEED_CUT, FEED_BREAKS, feedSlots, CLOSE_MIN, CLOSE_KEEP, CLOSE_RUN, shutOf, Q_PRE, Q_POST, Q_LEN };
}
