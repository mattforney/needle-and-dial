// SPDX-License-Identifier: MPL-2.0
// src/engine/03-catalog.js, part of the schedule engine (src/engine.js): A week's catalog, parsed: every station's lists from the snapshot (parseCatalog), the Jukebox's records.

// The Jukebox's records: "Archive item|file|seconds|year|title|performer", as The Gramophone's. The page gets a week's
// in a file of their own (see loadCrates); the tools read them in the week's catalog.
// A side of a record in parts ends its line with its place in the set and the set's key, its first side's identifier
// (research/jukebox/catalog.py part_sets: each Library of Congress side is its own item): see joinParts.
const jukeItems = (e) => (e || []).map((x) => { const [id, f, d, y, t, a, pt, ps] = x.split('|'); return Object.assign({ k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record' }, pt ? { part: pt.split('/').map(Number), ps } : {}); });
const OTR = ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']; // the old-time radio stations, each a crate a week
// The mark the Gramophone's sermons share (the owner's call of 27 Dec 2026: one a week, holidays included). Each week's crate of
// its sacred records carries one (tools/ndlib.py sacred_crate), which buildWeek plays halfway through their hour, unless
// the week's season has its own, of which holTargets plays one a week. It's due SERMON_LEAD s before the half hour, the
// record before it running up to four minutes past that, and the hour's sweepers and weather coming in as well.
const SERMON = 'sermon', SERMON_LEAD = 180;
function parseCatalog(C) {
  const P = { pw: C.pw || null }; // the week's promo windows (tools/promos.py; promoPass)
  const sp = (e) => e.split('|');
  // Commercials and announcements for a station's breaks (fl), in runs from an item i: commercials, ad, and public service
  // announcements, psa, by their kind k, each "file|seconds|title|year", or "file|seconds|title|year|from|to" for a stretch of
  // its file (past the slate it opens with, say); its title opens with whose it is, then a colon, and g keeps two of one
  // sponsor's out of a stretch of them (not two of a pirate's own, or of a shop's: free); a run's w is the days it airs, its
  // first and last, "MM-DD": Christmas commercials.
  const spotsOf = (fl, free) => (fl || []).flatMap((g) => g.e.map((e) => {
    const [f, d, t, y, r0, r1] = sp(e), n = t || adName(f), o = { k: g.k || 'ad', id: g.i, f, d: +d, t: n, y: y || '', g: free ? n : n.split(': ')[0], ...(Array.isArray(g.w) && { days: g.w }) };
    return +r1 > +r0 ? Object.assign(o, { rng: [+r0, +r1], skip: +r0, out: +r1, d: Math.ceil(r1 - r0) }) : o;
  }));
  // The old-time commercials (catalog/ads.json). Its first ones (e), "file|seconds|title", or "file|seconds" in a week drafted
  // before they had titles, play in WEMP's breaks too. The 1940s to 60s ones the survey found (fl, research/spots/picks_otr.json;
  // the owner's call of 10 Dec 2026) are for the old-time radio stations' alone, which draw on them all (otrads): a week drafted before
  // those came has the first ones by themselves, and plays as it did.
  P.ads = C.ads.e.map((e) => { const [f, d, t] = sp(e); return Object.assign({ k: 'ad', id: C.ads.i, f, d: +d, t: t || adName(f) }, t ? { g: t.split(': ')[0] } : {}); });
  P.otrads = P.ads.concat(spotsOf(C.ads.fl));
  // A record in parts ends its line with its place in the set ("1/2", "2/2"): see joinParts.
  P.g78 = C.gramophone.e.map(e => { const [id, f, d, y, t, a, pt] = sp(e); return Object.assign({ k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record' }, pt ? { part: pt.split('/').map(Number) } : {}); });
  // The Gramophone's sacred records (s: its hymns, sacred songs and spirituals, the owner's call of 6 Dec 2026), which play
  // only in its Sunday-morning hour: the hours (w, seconds into the week, as tools/blocks.py works them out in Eastern
  // time) come in a week of program blocks, from the week of 4 Jan 2027. Out of the way of what walks the lists, as brk is.
  // Its Sunday-hour records (s): a line's eighth field marks a title's versions (g), or a sermon (SERMON), and a week's
  // from a crate ('o', tools/ndlib.py sacred_crate, from the week of 14 Dec 2026) are marked so (crate), for crateLeftOff.
  P.g78_sacred = (C.gramophone.s || []).map(e => { const [id, f, d, y, t, a, pt, g] = sp(e); return Object.assign({ k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record' }, pt ? { part: pt.split('/').map(Number) } : {}, g ? { g } : {}, C.gramophone.o != null ? { crate: 1 } : {}); });
  Object.defineProperty(P, 'blockHours', { value: { gramophone: C.gramophone.w || [] }, enumerable: false });
  // An old-time radio station's week from a crate ('o', tools/ndlib.py otr_crate, from the week of 7 Dec 2026): each
  // series' episodes as the crate gives them, the next in air-date order, and played in that order. A series in several
  // Archive sets (the Jack Benny Program, a set a season) comes as runs of each set's episodes, in that order, and plays
  // as one series. Each series carries the week its crate is for ('crate'), so holding out a file (excludeFiles) keeps it.
  for (const key of OTR) {
    const o = C[key].o != null, out = [], by = new Map();
    for (const s of C[key].s) {
      const eps = s.e.map(e => { const [f, d, t, y] = sp(e); return Object.assign({ k: 'prog', id: s.i, f, d: +d, t, a: s.n, y }, s.n === 'Planet Man' ? { sr: 1 } : {}); });
      if (o && by.has(s.n)) { by.get(s.n).eps.push(...eps); continue; }
      const x = Object.assign({ series: s.n, serial: o || s.n === 'Planet Man', eps }, o ? { crate: C[key].o } : {}, s.b ? { blk: s.b } : {});
      out.push(x);
      if (o) by.set(s.n, x);
    }
    // A block's series (Rocket's nonfiction, 'b' in its catalog): apart, for the block's hours alone (blockTargets).
    P[key] = out.filter((x) => !x.blk);
    P['blk_' + key] = out.filter((x) => x.blk);
    // Program blocks (tools/blocks.py; the owner's calls of 6 Dec 2026, from the week of 4 Jan 2027): the week's prime time,
    // a night a window of the evening ('n': its start a, its end e and how late it may run x, seconds into the week)
    // with its episodes in order, a known original slot's with its mark (at), and the weekend marathons the same
    // way. Each is marked (gr), so it's no part of the rotation's crate (crateLeftOff). nightTargets plays them.
    P['night_' + key] = (C[key].n || []).map((nt) => ({ a: nt.a, e: nt.e, x: nt.x, items: nt.p.map((q) => { const [f, d, t, y] = sp(q.e); return Object.assign({ k: 'prog', id: q.i, f, d: +d, t, a: q.n, y, gr: 1 }, q.at != null ? { fx: q.at } : {}); }) }));
  }
  // Story Hour's stories, each a program: a story, or a story read in parts (its files marked n/of after the writer,
  // research/library/build.py), its parts in order, back to back, and none of it if a part is held out ('whole'). A
  // part carries its story's name after the mark (bk), which the page gives the whole program (the owner's report of 8 Dec
  // 2026: A Christmas Carol showed as its first part); a week drafted before the name was there has none.
  // From a crate ('o', tools/ndlib.py story_crate, from the week of 7 Dec 2026) they play in the crate's order, each
  // story marked ('crate') so holding out a file keeps it.
  P.stories = [];
  for (const s of C.storytime.s) {
    let open = null; // a story in parts still taking its parts
    for (const e of s.e) {
      const [f, d, t, a, pt, bk] = sp(e), [n, of] = pt ? pt.split('/').map(Number) : [1, 1], it = Object.assign({ k: 'prog', id: s.i, f, d: +d, t, a, x: 'LibriVox' }, bk ? { bk } : {});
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
  // Its children's poems (research/library/build.py CHILDREN_POEMS, the owner's call of 7 Dec 2026), for its children's hour.
  Object.defineProperty(P, 'kidPoems', { value: new Set(C.storytime.pk || []), enumerable: false }); // out of the way of what walks the lists, as brk is
  // And the hours themselves, [start, end]: a week whose Easter stories leave one no room for its own has it all the same.
  Object.defineProperty(P, 'kidHours', { value: (C.storytime.n || []).filter((nt) => nt.g === 'kids').map((nt) => [nt.a, nt.x]), enumerable: false });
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
  // A news and talk station's week (type 'talk', src/engine/06-talk.js), a catalog of its own under its key: its shows
  // (sh: each one's name n, host a and clock c, and the lines that introduce another town's, fr and af, 02-breaks.js), its grid's slots (sl: each a show sh from a to e, seconds into the week,
  // the night's episode p, its recordings in order, "file|seconds|title" from item i, or "file|seconds|title|from|to" for a
  // stretch of one, each due seconds after the slot's start where the show takes its own breaks, and the date it aired,
  // dt, or a recording's own, where it isn't the slot's), and its fill for the breaks (fl, as spotsOf reads it). A slot's recordings go under items, so its levels apply to
  // them; one held out takes the night's episode with it (whole).
  for (const [key, T] of Object.entries(C)) {
    if (!T || !Array.isArray(T.sl)) continue;
    const shows = T.sh || {};
    // A recording may play only a stretch of its file, "file|seconds|title|from|to" (rng, kept by applyLevels): the
    // first hour of a night's show again at its end, as Coast to Coast AM's clock repeated its first hour.
    P['talk_' + key] = T.sl.map((x) => {
      const sh = shows[x.sh] || {}, items = (x.p || []).map((q) => {
        const [f, d, t, r0, r1] = sp(q.e), o = { k: 'prog', id: q.i, f, d: +d, t: t || sh.n || '', a: sh.a || sh.n || '', x: sh.n || '', y: q.dt || x.dt || '' };
        if (Number.isFinite(q.due) && q.due >= 0) o.due = q.due; // a show on its own points: when its sound is due (06-talk.js)
        if (Array.isArray(q.by)) o.by = q.by; // which byte each half minute of its stretch starts at (tools/mp3_marks.py, src/page/08-bytes.js)
        if (q.cut) o.cm = 'spread'; // its slot is over before it is, on a pirate station: measured with its pauses, to stop at one
        if (sh.w) o.did = sh.w; // a shop's tape: what it did on its date, for the card ("Played in stores")
        if (Array.isArray(q.ids)) Object.defineProperty(o, 'ids', { value: q.ids, enumerable: false }); // and the seconds of its file where the station's legal ID is read over it (06-talk.js freeSlot), out of the segment
        return +r1 > +r0 ? Object.assign(o, { rng: [+r0, +r1], skip: +r0, out: +r1 }) : o;
      });
      return { a: x.a, e: x.e, sh: x.sh, dt: x.dt || '', items, whole: items.length };
    });
    const st = TABLE.stations.find((x) => x.key === key) || {};
    P['talkfill_' + key] = spotsOf(T.fl, st.free || st.tapes);
    // A daytimer's sign-on and sign-off (so, sf: its announcement, then the anthem), each "file|seconds|title" from item
    // i, n naming who reads or plays it.
    for (const [k, list] of [['signon_', T.so], ['signoff_', T.sf]]) if (Array.isArray(list)) P[k + key] = list.flatMap((g) => g.e.map((e) => { const [f, d, t] = sp(e); return { k: 'prog', id: g.i, f, d: +d, t: t || '', a: g.n || '' }; }));
    Object.defineProperty(P, 'talkshows_' + key, { value: shows, enumerable: false }); // out of the way of what walks the lists
  }
  // 6925: pirate radio, each recording "file|seconds|station|line" (line: when and where it was heard), by group g:
  // n North American pirates off the air, s pirates' studio tapes, o the pirates' own recordings of their shows (u, in the
  // weeks before 4 January 2027: the 1960s British offshore stations, since then on 558). Between the shows, numbers
  // stations (nums) and other signals on the band (odds), "file|seconds|title|line".
  const N = C.numbers || { p: [], f: [] };
  P.pirates = N.p.flatMap((p) => p.e.map((e) => { const [f, d, a, x] = sp(e); return { k: 'prog', id: p.i, f, d: +d, t: a, a, x, g: p.g }; }));
  const fillsOf = (k) => N.f.filter((x) => x.k === k).flatMap((x) => x.e.map((e) => { const [f, d, t, l] = sp(e); return { k, id: x.i, f, d: +d, t, x: l }; }));
  P.nums = fillsOf('num'); P.odds = fillsOf('odd'); // a gap takes up to two numbers stations first, then one other signal
  // Its Christmas and New Year's shows (h, kind k: xm or ny), in the weeks of the holiday: holTargets says when they play.
  if (N.h && N.h.length) P.hol_numbers = N.h.flatMap((p) => p.e.map((e) => { const [f, d, a, x] = sp(e); return { k: 'prog', id: p.i, f, d: +d, t: a, a, x, g: p.g, hk: p.k }; }));
  // Christmas and New Year's (catalog/holiday.json) or Easter (catalog/easter.json, tools/ndlib.py season), in the
  // snapshots of the weeks each covers: each station's holiday programs in its own pools' form, hk the kind: xm
  // Christmas, ny New Year's, or a season's own (its catalog's k: ea Easter). holTargets says when they play.
  const Hc = C.holiday;
  if (Hc) {
    const K = Hc.k || 'xm';
    for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']) if (Hc[key]) P['hol_' + key] = (Hc[key].s || []).flatMap((s) => s.e.map((e) => { const [f, d, t, y, k] = sp(e); return { k: 'prog', id: s.i, f, d: +d, t, a: s.n, y, hk: k === 'ny' ? 'ny' : K }; }));
    // A station's countdown serials (c: Rocket's two, the owner's call of 5 Dec 2026), a chapter a day to Christmas Eve: cdTargets.
    for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']) if (Hc[key] && Hc[key].c) P['cd_' + key] = Hc[key].c.map((c) => ({ series: c.n, at: c.at, from: c.from, eps: c.e.map((e, i) => { const [f, d, t, y] = sp(e); return { k: 'prog', id: c.i, f, d: +d, t, a: c.n, y, hk: 'xm', cd: 1, n: i + 1, of: c.e.length }; }) }));
    if (Hc.storytime) {
      // A story read in parts (ser: A Christmas Carol) plays whole and in order, on Christmas Eve; each part carries the
      // book's name (bk), which the page shows for the whole program, its parts' own titles being the staves'.
      P.hol_stories = Hc.storytime.s.flatMap((s) => s.e.map((e, i) => { const [f, d, t, a] = sp(e); return Object.assign({ k: 'prog', id: s.i, f, d: +d, t, a: a || s.a || '', x: 'LibriVox', hk: K }, s.serial ? { ser: s.i, n: i + 1, of: s.e.length, bk: s.n || '' } : {}); }));
      P.hol_poems = Hc.storytime.p.flatMap((s) => s.e.map((e) => { const [f, d, t, a] = sp(e); return { k: 'poem', id: s.i, f, d: +d, t, a, hk: K }; }));
    }
    // Its records, in their stations' own lines (a record in parts marked as there), with a kind of day of their own, if
    // they have one, in a field after (Palm Sunday's, pa, beside Easter's), and a sermon's mark (g) in one after that.
    if (Hc.gramophone) P.hol_g78 = Hc.gramophone.e.map((e) => { const [id, f, d, y, t, a, pt, k, g] = sp(e); return Object.assign({ k: 'music', id, f, d: +d, y, t, a, x: '78 rpm record', hk: k || K }, pt ? { part: pt.split('/').map(Number) } : {}, g ? { g } : {}); });
    if (Hc.jukebox) P.hol_juke = jukeItems(Hc.jukebox.e).map((x, i) => Object.assign(x, { hk: sp(Hc.jukebox.e[i])[8] || K }));
    // Nocturne's works of the season (the owner's call of 5 Dec 2026), each a program of its movements: holTargets plays a
    // work whole, as the regular rotation does.
    if (Hc.nocturne && C.nocturne) P.hol_nocturne = Hc.nocturne.w.map((w) => Object.assign(workOf(w, K), { hk: K, d: w.t.reduce((a, e) => a + +sp(e)[1], 0) }));
    if (Hc.tapers) P.hol_shows = Hc.tapers.s.map((s) => ({ meta: { a: s.a, y: s.d, v: s.v, c: s.c, id: s.i }, nye: s.nye, hk: Hc.k || 'ny', items: s.t.map((e, i) => { const [f, d, t] = sp(e); return { k: 'prog', id: s.i, f, d: +d, t, a: s.a, y: s.d, x: s.v + (s.c ? ', ' + s.c : ''), n: i + 1, of: s.t.length, hk: Hc.k || 'ny' }; }) }));
    // 6925's shows of a season whose catalog holds them (Easter's; its Christmas ones are in its own, h above).
    if (Hc.numbers) P.hol_numbers = Hc.numbers.p.flatMap((p) => p.e.map((e) => { const [f, d, a, x] = sp(e); return { k: 'prog', id: p.i, f, d: +d, t: a, a, x, g: p.g, hk: K }; }));
    // The season's days, and the tables of its own it carries (04-holidays-blocks.js: Easter's, a movable feast's), out
    // of the way of what walks the lists.
    Object.defineProperty(P, 'holWin', { value: { from: Hc.from, to: Hc.to, k: K, days: Hc.days, only: Hc.only, set: Hc.set, fill: Hc.fill }, enumerable: false });
    // What each station's holiday days before the season's one order played, in the order they aired (aired: "item/file"
    // by station): the order puts them last (holLists). Recorded, not drawn again, since a week whose programs differ
    // (one held out, one taken off) would draw those days otherwise.
    Object.defineProperty(P, 'holAired', { value: Hc.aired || null, enumerable: false });
  }
  // The news (src/engine/06-talk.js newsBlock): the week's days with newscasts, by the Eastern date they air (d), each
  // with the date its news is as of (src) and its pieces (p: "file|seconds|length" under the piece's key: the seconds
  // where its voice ends, and the time the piece takes in the break, its open and close with it), from catalog/news.json
  // (tools/ndlib.py news_week). Out of the way of what walks the lists, as brk is: a piece is the station's own
  // recording, played from the site, not an Archive item.
  if (C.news && C.news.d) {
    const days = {};
    for (const [dy, x] of Object.entries(C.news.d)) days[dy] = Object.assign({ src: x.src || '' }, Object.fromEntries(Object.entries(x.p || {}).map(([k, e]) => { const [f, d, l] = sp(e); return [k, { nf: f, end: +d, len: +l || 0 }]; })));
    Object.defineProperty(P, 'news', { value: days, enumerable: false });
  }
  // The stations' weather (05-weather.js): under each day it airs in a station's own city, a report a station,
  // "file|seconds|date": its recording, the seconds where its voice ends, and the date it's about, from
  // catalog/weather.json (tools/ndlib.py weather_week). By station here, then by day; out of the way as the news is.
  if (C.weather && C.weather.d) {
    const by = {};
    for (const [dy, x] of Object.entries(C.weather.d)) for (const [key, e] of Object.entries(x)) { const [f, end, as] = sp(e); (by[key] = by[key] || {})[dy] = { nf: f, end: +end, as: as || '' }; }
    Object.defineProperty(P, 'weather', { value: by, enumerable: false });
  }
  return P;
}

