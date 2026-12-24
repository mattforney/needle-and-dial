// SPDX-License-Identifier: MPL-2.0
// src/engine/06-feed.js, part of the schedule engine (src/engine.js): Mission Control: the feed's tapes in their slots, the fill between them, the breaks from the missions' order.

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

