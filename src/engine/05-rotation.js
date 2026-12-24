// SPDX-License-Identifier: MPL-2.0
// src/engine/05-rotation.js, part of the schedule engine (src/engine.js): The stations and their rotations: each station's week, program by program and record by record (buildWeek).

const STATIONS = TABLE.stations; // src/stations.json, one station a line
STATIONS.forEach(S => { S.fLabel = S.band === 'AM' ? String(S.f) + ' AM' : S.band === 'SW' ? (S.f / 1000).toFixed(3) + ' MHz' : S.f.toFixed(1) + ' FM'; });
// A station named for its frequency (6925) has no call letters of its own to show beside it: where the page would
// give call letters and a name, it gives the name and what kind of station it is (tag).
const nameOf = (S) => (S.name === S.call ? S.tag : S.name);
// Whether a week's catalog gives a station anything to play: Mission Control's tapes, a music station's records,
// 6925's shows (pool); the old-time radio stations always have theirs.
const onAir = (S, P) => (S.type === 'feed' ? (P.tapes || []).length : S.type === 'talk' ? talkSlots(S, P).length || (S.sun === 'day' ? (P['signon_' + S.key] || []).length : 0) : S.songs ? (P[S.songs] || []).length : S.pool ? (P[S.pool] || []).length : 1) > 0;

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
function buildStation(S, week, P, soft, before) {
  const w = promoPass(S, week, P, S.type === 'feed' ? buildFeed(S, week, P) : S.type === 'talk' ? buildTalk(S, week, P) : buildWeek(S, week, P, soft, before));
  return S.sun === 'day' ? frameDaytimer(S, week, P, w) : w; // the daytimer: on the air from sunrise to sunset (06-sun.js)
}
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
  // a week with classics at set times (HOL_SET), and those classics
  const setWeek = hq.some((h) => h.set), setKeys = new Set(hq.filter((h) => h.set).map((h) => holKey(h.pg.items[0])));
  const wins = blockWindows(S, week, P); // the block's hours (blockTargets fills them), out of bounds to the rest
  const nightsOn = !!(P['night_' + S.key] && P['night_' + S.key].length); // a week of program blocks' nights (from 4 Jan 2027)
  // From noon on Christmas Eve to the end of Christmas Day the fills between programs are Christmas ones where the
  // station has them (78s, poems). A classic at a set time is none of them in its week: taken out of the pool once the
  // pool is drawn, so the others come in the order they would have.
  const xpool = (name, max) => { const pl = poolOf('hol_' + name, max, 48); if (setKeys.size) { pl.pool.a = pl.pool.a.filter((x) => !setKeys.has(holKey(x))); pl.long = pl.pool.a.reduce((m, x) => Math.max(m, x.d), 0); } return pl; };
  const xfill = S.fill.some(([name]) => P['hol_' + name] && P['hol_' + name].length) ? S.fill.map(([name, max], i) => (P['hol_' + name] && P['hol_' + name].length ? xpool(name, max) : pools[i])) : null;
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
    // In a week of program blocks, or one with classics at set times, a pick that would run into the next program with
    // an exact time (a night's, a classic's) gives way to the cheapest of the others waiting that ends before it, where
    // one does, rather than leave the air until then to the fill (Story Hour's 7 PM hour, between its genre hours, would
    // go to poems behind a story of an hour and a half).
    if ((nightsOn || setWeek) && pick >= 0) {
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
      // So too, in a week with classics at set times, a holiday program due next that would run into one: another of
      // the day's goes first, the first that ends before it, where one does (on Christmas Eve and Day every hour is the
      // holiday's).
      if (setWeek && ex && next && nextE > exB) {
        const endAt = (h) => { const hd = span(h), hpb = breakFor(S, hd, PB); return holStart(h, hd, hpb) + hpb + hd; };
        const alt = hq.find((x) => x !== next && !x.exact && x.end === ex.end && endAt(x) <= exB);
        if (alt) { next = alt; nextE = endAt(alt); }
      }
      if (ex && nextE > exB) { hq.splice(hq.indexOf(ex), 1); b = { pg: ex.pg, d: span(ex), passed: 0, at: ex.at, top: ex.top }; }
      else if (next) { hq.splice(hq.indexOf(next), 1); b = { pg: next.pg, d: span(next), passed: 0, at: null }; }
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

