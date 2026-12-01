#!/usr/bin/env node
// Which of Mission Control's tapes air when: the tapes whose slots meet each window of time, by the page's own
// feed schedule (src/index.template.html), which places every tape by the clock alone. tools/build.py asks for
// the weeks a page will play, so the page carries only the levels of the tapes it can play (each tape's levels
// hold its pauses and dead air, about 300 bytes; all 384 tapes' would add over 100 KB to every page).
//
//   echo '{"catalog": {...}, "windows": [[t0, t1], ...]}' | node tools/feed_airing.js
//     t0, t1: seconds from EPOCH (the Monday the schedule counts from). Prints [[["item", "file"], ...], ...],
//     one list per window.
const fs = require('fs'), path = require('path');

function engine(CAT) {
  const html = fs.readFileSync(path.join(__dirname, '..', 'src', 'index.template.html'), 'utf8');
  const code = html.split('// ==ENGINE==')[1].split('// ==/ENGINE==')[0];
  return new Function('CAT', code + '\nreturn { parseCatalog, feedSlots };')(CAT);
}

// catalog: the stations' catalogs as a snapshot holds them; windows: [[t0, t1], ...] in seconds from EPOCH
function airing(catalog, windows) {
  const api = engine(catalog), P = api.parseCatalog(catalog), tapes = P.tapes || [];
  if (!tapes.length) return windows.map(() => []);
  const slots = api.feedSlots(P), cycle = slots.reduce((a, b) => a + b, 0), at = [];
  slots.reduce((t, L, j) => ((at[j] = t), t + L), 0);
  return windows.map(([t0, t1]) => {
    const got = new Set();
    for (let c = Math.floor(t0 / cycle) - 1; c * cycle < t1; c++)
      slots.forEach((L, j) => { const s = c * cycle + at[j]; if (s < t1 && s + L > t0) got.add(j); });
    return [...got].sort((a, b) => a - b).map((j) => [tapes[j].id, tapes[j].f]);
  });
}

module.exports = { airing };

if (require.main === module) {
  const { catalog, windows } = JSON.parse(fs.readFileSync(0, 'utf8'));
  process.stdout.write(JSON.stringify(airing(catalog, windows)));
}
