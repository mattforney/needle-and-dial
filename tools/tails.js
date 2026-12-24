// SPDX-License-Identifier: MPL-2.0
// node tools/tails.js FIRST LAST [--fresh] [--dir DIR]: for each week from FIRST to LAST (week numbers, as src/engine.js counts
// them), what each program station started in the last hours of the week before (spacingBefore), from the committed
// snapshots, as JSON keyed by each week's Monday. tools/build.py writes it on the page's first week, so a program that
// started late on a Sunday isn't played again early the Monday after (the spacing, src/stations.json
// schedule.spacing). A week's snapshot keeps its own, from when it was drafted (audit P7, 15 Dec 2026); --fresh
// works those weeks' out again from the weeks before them, as tools/snapshot.py does when it drafts one, and as
// tools/pins.js does to check what a snapshot keeps. --dir names another snapshots folder (tools/test_snapshot.py).
const fs = require('fs');
const path = require('path');
const E = require('../src/engine.js');

const args = process.argv.slice(2), fresh = args.includes('--fresh'), at = args.indexOf('--dir');
const dir = at >= 0 ? path.resolve(args[at + 1]) : path.join(__dirname, '..', 'snapshots');
const [first, last] = args.filter((a, i) => a !== '--fresh' && !(at >= 0 && (i === at || i === at + 1))).map(Number);
if (!(Number.isInteger(first) && Number.isInteger(last) && first <= last)) throw new Error('usage: node tools/tails.js FIRST LAST [--fresh] [--dir DIR]');
const raw = fs.existsSync(dir) ? fs.readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort().map((n) => JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8'))) : [];
const out = {};
if (raw.length) {
  const snaps = E.loadSnapshots(raw);
  if (fresh) for (let w = first; w <= last; w++) delete snaps.before[w];
  const all = E.spacingBefore(snaps, last);
  for (let w = first; w <= last; w++) if (all[w]) out[new Date(E.weekStart(w) * 1000).toISOString().slice(0, 10)] = all[w];
}
process.stdout.write(JSON.stringify(out));
