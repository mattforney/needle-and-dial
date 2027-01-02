// SPDX-License-Identifier: MPL-2.0
// src/engine/02-breaks.js, part of the schedule engine (src/engine.js): Station breaks: the recorded voices, chimes, jingles and Quindar tones; the promos and their windows; where a
// program may start after a break.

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
// So does the break before another town's show (seg.fr, 06-talk.js), with its introduction (introTake).
const annChoose = (a, seg, room, zone) => (seg.k === 'id' ? annPick(a.top || [], seg, room) || annPick(a.legal || [], seg, room)
  : ((x) => (x && annFits(x, room) ? x : null))(annOwn(a, seg, zone)) || annPick((a.sweeper || []).filter((c) => !c.yr || c.yr === seg.yr), seg, room));
// The take a break has of its own, if the station has every recording it needs: its show's introduction, or its promo.
const annOwn = (a, seg, zone) => (seg.fr ? introTake(a, seg) : seg.pr ? promoTake(a, seg, zone) : null);
// Promos (the owner's calls of 7 Dec 2026, in the doc "Sweepers for the program blocks: scripts"). tools/promos.py works out,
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
  return parts.length === 1 ? take : annJoined(parts);
}
// Recordings said one after another as one pick, whose parts the page joins (their at: seconds into the pick), each voice
// starting its gap after the one before it: PROMO_JOIN, or gaps[i] before part i.
function annJoined(parts, gaps = []) {
  let at = 0;
  const placed = parts.map((c, i) => { const o = i ? at + (gaps[i] || PROMO_JOIN) - (c.v0 || 0) : 0; at = o + c.end; return Object.assign({}, c, { at: Math.max(0, o) }); });
  return { id: parts.map((c) => c.id).join('+'), parts: placed, end: at };
}
// Introductions (the owner's call of 22 Dec 2026, in the doc "KOTW's daytime lineup"): a show from another town is introduced
// every time by its town and the year it aired, as those shows say their own call letters and run their own stations' local
// commercials: "From WKAC in Athens, Alabama," "as it aired in 2011." seg.fr is [town, year, after]: the town's
// recording (from), the year's (aired), INTRO_JOIN after it, or for a show with no date "by way of the Internet Archive"
// (aired's archive); and what the show asks for after them (after: the swap shop's, not to call). Null if the station
// lacks any of them. A pirate's, whose every recording is another station's (06-talk.js freeSlot), marks it with a fourth,
// for its own name first ("Five fifty-eight. From Radio Caroline, as it aired in 1973."): its plain IDs in turn, where the
// break (seg.d) has room for one.
const INTRO_JOIN = 0.2;
function introTake(a, seg) {
  const [town, year, after, named] = seg.fr, find = (list, nm) => (a[list] || []).find((c) => c.nm === nm);
  const parts = [find('from', town), find('aired', year || 'archive'), ...(after ? [find('after', after)] : [])];
  if (!parts.every(Boolean)) return null;
  const id = named ? annSoft(a, seg.n) : null, led = id && annJoined([id, ...parts], [0, PROMO_JOIN, INTRO_JOIN]);
  return led && annFits(led, seg.d) ? led : annJoined(parts, [0, INTRO_JOIN]);
}
// Gives every other sweeper break in a station's week (segs, built) to the line that aired longest ago among those whose
// windows hold its moment (P.pw for week `week`), none again within PROMO_SPACE: the break's pr is [line, name, opener].
function promoPass(S, week, P, segs) {
  const W = P.pw && P.pw.s && weekOf(P.pw.from) === week ? P.pw.s[S.key] : null;
  if (!W || !W.length) return segs;
  const last = new Map();
  let k = 0;
  for (const g of segs) {
    if (g.k !== 'imaging' || (S.tapes && g.fr) || k++ % 2 === 0) continue; // a shop's introductions aren't sweepers: one goes before each of its tapes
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
// late: whether the program may start a little after a mark that has just gone by, right behind the one before (lateStart).
function startFor(S, b, t, least, pb = ID, soft = false, wins = null, late = false) {
  const bad = (g) => g > 60 && g < least, first = Math.ceil(t / 300) * 300;
  const ends = (B) => { // whether it can end where it would: clear of the block hours, and of a gap before the top of the hour that nothing fills
    const E = endOf(B, b.pg.items, pb, soft);
    return !(wins && wins.some(([a, e]) => B < e && E > a)) && !bad(Math.ceil(E / HOUR) * HOUR - E);
  };
  if (late && lateStart(b.d, Math.ceil(t), pb) && ends(Math.ceil(t))) return Math.ceil(t);
  for (let B = first; B < first + 12 * HOUR; B += 300) {
    if (!canStart(S, b.d, B, pb) || bad(B - t)) continue;
    if (S.free) return B; // no top of the hour to reach
    if (!soft && idFirst(B, b.pg.items, pb)) continue;
    if (ends(B)) return B;
  }
  let B = first; while (!canStart(S, b.d, B, pb)) B += 300; return B; // none avoids it: the audit will say so
}
const NO_FILL = /intro|tuning|tunin|break|crowd|outro|dead air|fade|improv|happy birthday|tease/i;

