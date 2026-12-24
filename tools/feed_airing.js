#!/usr/bin/env node
// SPDX-License-Identifier: MPL-2.0
// Which of Mission Control's tapes air when: the tapes whose slots meet each window of time, by the page's own
// feed schedule (src/engine.js), which places every tape by the clock alone (and its breaks for a tape at
// its own hour, FEED_BREAKS). tools/build.py asks for
// the weeks a page will play, so the page carries only the levels of the tapes it can play (each tape's levels
// hold its pauses and dead air, about 300 bytes; all 384 tapes' would add over 100 KB to every page).
//
//   echo '{"catalog": {...}, "windows": [[t0, t1], ...]}' | node tools/feed_airing.js
//     t0, t1: seconds from EPOCH (the Monday the schedule counts from). Prints [[["item", "file"], ...], ...],
//     one list per window.
//   echo '{"catalog": {...}, "levels": {...}, "gap": 2, "brk": 12, "ends": true}' | node tools/feed_airing.js
//     Prints where each tape ends in its slot, as the snapshot plays it with every tape's levels (src/engine.js
//     feedEndsOf; audit A11, 8 Dec 2026), for tools/build.py to carry in a page's week beside the levels it keeps.
const fs = require('fs'), path = require('path');

// The page's own schedule engine (src/engine.js, audit M2).
function engine() {
  return require(path.join(__dirname, '..', 'src', 'engine.js'));
}

// catalog: the stations' catalogs as a snapshot holds them; windows: [[t0, t1], ...] in seconds from EPOCH
function airing(catalog, windows) {
  const api = engine(), P = api.parseCatalog(catalog), tapes = P.tapes || [];
  if (!tapes.length) return windows.map(() => []);
  const slots = api.feedSlots(P), cycle = slots.reduce((a, b) => a + b, 0), at = [];
  slots.reduce((t, L, j) => ((at[j] = t), t + L), 0);
  const feed = (t0, t1, got) => {
    for (let c = Math.floor(t0 / cycle) - 1; c * cycle < t1; c++)
      slots.forEach((L, j) => { const s = c * cycle + at[j]; if (s < t1 && s + L > t0) got.add(j); });
  };
  return windows.map(([t0, t1]) => {
    // Real time to feed time around the feed's breaks for a tape at its own hour (FEED_BREAKS), as buildFeed does.
    const got = new Set();
    let shift = 0, a = t0;
    for (const ev of api.FEED_BREAKS) {
      if (ev.at + ev.d <= t0) { shift += ev.d; continue; }
      if (ev.at >= t1) break;
      if (ev.at > a) feed(a - shift, ev.at - shift, got);
      const j = tapes.findIndex((x) => x.id === ev.m && x.f === ev.f);
      if (j >= 0) got.add(j);
      a = Math.min(ev.at + ev.d, t1); shift += ev.d;
    }
    if (a < t1) feed(a - shift, t1 - shift, got);
    return [...got].sort((a, b) => a - b).map((j) => [tapes[j].id, tapes[j].f]);
  });
}

// Where each tape ends in its slot, [[to, done] on the hour, [to, done] on the half hour], as a snapshot with every
// tape's levels plays it.
function ends(catalog, levels, gap, brk) {
  const api = engine(), P = api.withBreak(api.applyGap(api.applyLevels(api.parseCatalog(catalog), levels || {}), gap || 0), brk || 0);
  return api.feedEndsOf(api.STATIONS.find((S) => S.type === 'feed'), P);
}

module.exports = { airing, ends };

if (require.main === module) {
  const q = JSON.parse(fs.readFileSync(0, 'utf8'));
  process.stdout.write(JSON.stringify(q.ends ? ends(q.catalog, q.levels, q.gap, q.brk) : airing(q.catalog, q.windows)));
}
