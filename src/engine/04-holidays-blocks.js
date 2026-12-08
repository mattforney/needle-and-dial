// src/engine/04-holidays-blocks.js, part of the schedule engine (src/engine.js): Christmas and New Year's, the countdown serials, the program blocks and the nights (holTargets).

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

