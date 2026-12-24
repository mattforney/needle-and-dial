// SPDX-License-Identifier: MPL-2.0
// src/engine/07-weeks.js, part of the schedule engine (src/engine.js): The weeks: snapshots, levels, the load gap and breaks, the scheduler the page and the tools ask, and the
// engine's names for the tools.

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
    if (typeof o.id === 'string' && typeof o.f === 'string') {
      const v = at(o.id, o.f);
      if (v && v[2] > v[1]) {
        Object.assign(o, { gain: v[0], gain0: v.length > 3 ? v[3] : v[0], skip: v[1], out: v[2], d: Math.max(1, Math.ceil(v[2] - v[1])) }, Array.isArray(v[4]) ? { pz: v[4] } : {}, Array.isArray(v[5]) ? { gaps: v[5] } : {});
        // a stretch of the file (a talk slot's rng): its sound within the stretch
        if (o.rng) Object.assign(o, { skip: Math.max(v[1], o.rng[0]), out: Math.min(v[2], o.rng[1]) }, { d: Math.max(1, Math.ceil(Math.min(v[2], o.rng[1]) - Math.max(v[1], o.rng[0]))) });
      }
      return;
    }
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
// A page's week in files (audit P5, 8 Dec 2026, Matt's call): the week's file holds what the stations share (the
// promo windows, the ads, Christmas and New Year's, the Jukebox's stub) and each station's records come in a file of
// their own beside it (PART_KEYS, tools/build.py parts_out), so a station plays once its own file is in, not after
// all of them. parseCatalog reads every station's lists, so one whose file isn't in yet stands in empty (SKELETON;
// Mission Control's and 6925's are left out, as before their first weeks) and isn't on the air until it is.
const PART_KEYS = OTR.concat(['gramophone', 'storytime', 'tapers', 'nocturne', 'freeform', 'mission', 'numbers']);
const SKELETON = Object.assign(Object.fromEntries(OTR.map((k) => [k, { s: [] }])), { gramophone: { e: [] }, storytime: { s: [], p: [] }, tapers: { s: [] }, nocturne: { w: [], f: [] }, freeform: { s: [] } });
// A part read alone, for its levels (k '' is the week's file, its shared lists): the same reading for the build that
// packs its levels and the page that unpacks them, so each item's list is in the same order on both.
const partAlone = (k, c) => parseCatalog(k ? Object.assign({ ads: { e: [] } }, SKELETON, { [k]: c }) : Object.assign({}, SKELETON, c));
const coreOf = (cat) => Object.fromEntries(Object.entries(cat).filter(([k]) => !PART_KEYS.includes(k)));
// Its levels packed: each item's as a list in levelOrder's order, 0 for a file without; an item none of whose files
// has levels left out. And back, to the table by file name the snapshots keep.
function packPart(k, c, LV) {
  const out = {};
  for (const [id, files] of [...levelOrder(partAlone(k, c))].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))) {
    const L = LV[id];
    if (!L || typeof L !== 'object' || Array.isArray(L)) continue;
    const list = new Array(files.size).fill(0);
    for (const [f, i] of files) if (Array.isArray(L[f])) list[i] = L[f];
    if (list.some((v) => v)) out[id] = list;
  }
  return out;
}
function unpackPart(k, c, packed) {
  const out = {};
  for (const [id, files] of levelOrder(partAlone(k, c))) {
    const L = packed && packed[id];
    if (Array.isArray(L)) for (const [f, i] of files) if (Array.isArray(L[i])) (out[id] = out[id] || {})[f] = L[i];
  }
  return out;
}
// A page's week whole again, for loadSnapshots: its file's catalog with each station's records from its part where
// that's in (parts: src -> {k, c, lv}), standing in empty where it isn't, and the levels of them all, by file name.
// A week without parts (one written into the page, or a page built before them) is as it was.
function assembleWeek(week, parts) {
  const cat = Object.assign({}, week.catalog), refs = PART_KEYS.filter((k) => cat[k] && typeof cat[k].src === 'string');
  if (!refs.length) return week;
  const lv = {}, add = (d) => { for (const [id, fs] of Object.entries(d)) lv[id] = Object.assign(lv[id] || {}, fs); };
  add(unpackPart('', coreOf(cat), week.levels));
  for (const k of refs) {
    const p = parts[cat[k].src];
    if (!p) { if (SKELETON[k]) cat[k] = SKELETON[k]; else delete cat[k]; continue; }
    if (!p.dict) Object.defineProperty(p, 'dict', { value: unpackPart(k, p.c, p.lv), enumerable: false });
    cat[k] = p.c; add(p.dict);
  }
  return Object.assign({}, week, { catalog: cat, levels: lv });
}
// The parts a week names that aren't in yet.
const partsMissing = (week, parts) => PART_KEYS.filter((k) => week.catalog && week.catalog[k] && typeof week.catalog[k].src === 'string' && !parts[week.catalog[k].src]).map((k) => week.catalog[k].src);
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
// last SPACE of the week before (its key, progKey, and how many seconds before the week's start). A week's snapshot
// keeps what came into it, from when it was drafted (audit P7, 15 Dec 2026; snaps.before, as loadSnapshots reads it);
// for a week whose snapshot doesn't, it is the week before as built with its own, back to the week before spacing's
// first, or to the first week the snapshots have. So no week needs a snapshot older than its own, and old ones can
// leave the tree. tools/build.py writes it on the page's first week, where loadSnapshots finds it; each week's
// schedule is then the same whichever page builds it.
function spacingBefore(snaps, upto) {
  const Pfor = (w) => snaps.reduce((p, s) => (s.week <= w ? s.P : p), snaps[0].P), kept = snaps.before || {}, out = {};
  const from = Math.max(FIRST.spacing - 1, snaps[0].week);
  for (const S of STATIONS) {
    if (S.type !== 'prog') continue;
    const own = (w) => kept[w] && kept[w][S.key]; // what came into week w, as its snapshot keeps it
    let prev = own(from);
    if (prev) (out[from] = out[from] || {})[S.key] = prev;
    for (let w = from; w < upto; w++) {
      if (own(w + 1)) { prev = own(w + 1); (out[w + 1] = out[w + 1] || {})[S.key] = prev; continue; }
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
// choice for the same seed. A talk station's is what its breaks draw on, but for what airs on days of its own (days: a
// Christmas commercial).
function fillerFor(S, P, secs, seed, skip) {
  const pools = S.type === 'music' ? P[S.songs] || [] : S.type === 'talk' ? talkFill(S, P).filter((x) => !x.days) : S.fill.flatMap(([name]) => P[name] || []);
  const items = pools.filter((x) => !(skip && skip.has(ia(x.id, x.f))));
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
// it asks for then: the schedule built for the week meanwhile, from the catalog before it, isn't kept. opt.waiting(week):
// the same, without asking for it: what's next, to a bound, stops at the turn of a week still to come (upcoming).
function makeScheduler(P, opt = {}) {
  const cache = new Map(), Pfor = typeof P === 'function' ? P : () => P;
  const forWeek = (S, week) => { const k = S.key + ':' + week; let s = cache.get(k); if (!s) { s = buildStation(S, week, Pfor(week), opt.soft, opt.before && opt.before[week] && opt.before[week][S.key]); if (!(opt.wants && opt.wants(week))) { cache.set(k, s); if (cache.size > 40) cache.delete(cache.keys().next().value); } } return s; };
  const at = (S, now) => { const week = weekAt(now), base = weekStart(week), off = now - base; const segs = forWeek(S, week); let lo = 0, hi = segs.length - 1; while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (segs[mid].s <= off) lo = mid; else hi = mid - 1; } return { segs, i: lo, seg: segs[lo], off: off - segs[lo].s, week, base, start: base + segs[lo].s }; };
  // A listing's start: a record on a music station; elsewhere a program's first piece, or the piece a daytimer's sign-on
  // joins it at (joined), and the first recording of a sign-on or a sign-off (06-sun.js). goesOn: a later piece of
  // the listing before it, or a break inside it.
  const isStart = (S, g) => S.type === 'music' ? (g.k === 'music') : (g.k === 'prog' && (!g.pi || !!g.joined)) || ((g.k === 'signon' || g.k === 'signoff') && !g.n);
  const goesOn = (g) => (g.pi > 0 && !g.joined) || g.pi === -1 || ((g.k === 'signon' || g.k === 'signoff') && g.n > 0);
  // A listing's time: a talk show's from its slot's start, its opening break with it (at0, 06-talk.js); else its start.
  const listAt = (g) => (g.at0 != null && !g.joined ? g.at0 : g.s);
  // In a talk show's opening break: the show it opens, which is on now.
  const opening = (c) => { for (let j = c.i + 1; j < c.segs.length && j <= c.i + 80; j++) { const g = c.segs[j]; if (g.k === 'prog') return !g.pi && g.at0 != null && !g.joined && g.at0 <= c.segs[c.i].s ? g : null; } return null; };
  // The next n program starts after now, before until if given: a list of what's next that names only a time stops a day
  // on, and doesn't ask for a later week to say that a station has nothing till then (WEMP, empty from Friday's last show).
  // Nor, to a bound, does it reach into a week the page is still to fetch (opt.waiting): on a Sunday KOTW's next two are
  // its sign-off and Monday's sign-on, and the rows asked for the next week from Sunday morning on, not six hours before
  // its Monday (13 Dec 2026); the week comes in then, and the list goes on into it.
  const upcoming = (S, now, n, until = Infinity) => { const out = []; const c = at(S, now); let segs = c.segs, i = c.i + 1, base = c.base, week = c.week, guard = 0; while (out.length < n && guard++ < 60000) { if (i >= segs.length) { week++; base = weekStart(week); if (base >= until || (until < Infinity && opt.waiting && opt.waiting(week))) break; segs = forWeek(S, week); i = 0; } const g = segs[i]; if (base + listAt(g) >= until && base + g.s >= until) break; if (isStart(S, g) && base + listAt(g) > now) out.push({ at: base + listAt(g), seg: g }); i++; } return out; };
  // What's on now: the program a piece or (on a talk station) a break inside it belongs to, and when it's listed from.
  const current = (S, now) => { const c = at(S, now), mid = S.type === 'talk' && c.seg.pi === -1; if (S.type === 'music' || c.seg.k === 'prog' || mid) { let j = c.i; while (j > 0 && c.segs[j].pi && !c.segs[j].joined) j--; const g = c.segs[j]; return { seg: c.seg, head: g, at: c.base + listAt(g), inProg: c.seg.k === 'prog' || mid }; } const h = opening(c); if (h) return { seg: c.seg, head: h, at: c.base + h.at0, inProg: true }; return { seg: c.seg, head: null, at: c.start, inProg: false }; };
  // Every start upcoming() would list in [from, to), each with the time its program ends. A week that starts at to or
  // after it lists nothing before to, so it isn't asked for: the Radio Log's Sunday, to midnight Eastern, doesn't fetch
  // the next week (13 Dec 2026); a day that runs past the turn of the week, west of Eastern, does.
  const between = (S, from, to) => {
    const out = []; let { segs, i, base, week } = at(S, from), cur = null;
    if (base + segs[i].s < from) i++;
    for (let guard = 0; guard < 200000; guard++, i++) {
      if (i >= segs.length) { week++; base = weekStart(week); if (base >= to) break; segs = forWeek(S, week); i = 0; }
      const g = segs[i], t = base + g.s;
      if (cur && goesOn(g)) { cur.end = t + g.d; continue; } // the same program goes on
      if (t >= to + HOUR) break; // a talk show's listing may start before its first piece (listAt)
      cur = null; if (isStart(S, g)) { const L = base + listAt(g); if (L >= from && L < to) out.push(cur = { at: L, seg: g, end: t + g.d }); }
    }
    return out;
  };
  const forget = (S) => { for (const k of [...cache.keys()]) if (k.startsWith(S.key + ':')) cache.delete(k); }; // its records came in: build its weeks again
  return { at, upcoming, current, between, forWeek, forget, catalog: Pfor };
}

// In Node (the tools), what they use, for require(); the page has these as its script's own names.
if (typeof module === 'object' && module && module.exports) {
  module.exports = { PART_KEYS, SKELETON, packPart, unpackPart, assembleWeek, partsMissing, FIRST, holTargets, holLists, holDay, HOL_ONE_ORDER, HOL_SET, holSet, feedEndsOf, jukeItems, levelOrder, TABLE, WEEK, EPOCH, DAY, weekStart, weekLen, weekAt, STATIONS, nameOf, onAir, parseCatalog, buildStation, makeScheduler, schedulerFor, ia, details, rng, hash, ID, QH, HOUR, canStart, fillerFor, joinParts, lostPart, weekOf, excludeFiles, loadSnapshots, applyLevels, applyGap, withBreak, breakFor, annPick, annFits, annChime, annChoose, annSoft, annOwn, introTake, INTRO_JOIN, promoTake, promoPass, promoZone, easternOffset, PROMO_SPACE, PROMO_JOIN, softWeek, spaceWeek, SPACE, spacingBefore, crateLeftOff, OTR, cdChapters, CD_PER_DAY, ANN_TAIL, CHIME_GAP, CHIME_LEN, FEED_CUT, FEED_BREAKS, feedSlots, CLOSE_MIN, CLOSE_KEEP, CLOSE_RUN, shutOf, Q_PRE, Q_POST, Q_LEN, buildTalk, talkClock, talkSlots, TALK_HARD, TALK_FLOAT, TALK_EDGE, TALK_TOP, TALK_FILL_MAX, NEWS_TOP, NEWS_BOTTOM, NEWS_WX, NEWS_ADS, NEWS_HALF, NEWS_NET, OTTUMWA, sunAt, centralOffset, ottumwaDay, daytimerDay, daytimerOn, holds, frameDaytimer };
}
