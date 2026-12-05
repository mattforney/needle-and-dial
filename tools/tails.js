// node tools/tails.js FIRST LAST: for each week from FIRST to LAST (week numbers, as src/engine.js counts them), what
// each program station started in the last hours of the week before (spacingBefore), from the committed snapshots,
// as JSON keyed by each week's Monday. tools/build.py writes it on the page's first week, so a program that started
// late on a Sunday isn't played again early the Monday after (the spacing, src/stations.json schedule.spacing).
const fs = require('fs');
const path = require('path');
const E = require('../src/engine.js');

const dir = path.join(__dirname, '..', 'snapshots');
const [first, last] = process.argv.slice(2).map(Number);
if (!(Number.isInteger(first) && Number.isInteger(last) && first <= last)) throw new Error('usage: node tools/tails.js FIRST LAST');
const raw = fs.existsSync(dir) ? fs.readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort().map((n) => JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8'))) : [];
const out = {};
if (raw.length) {
  const all = E.spacingBefore(E.loadSnapshots(raw), last);
  for (let w = first; w <= last; w++) if (all[w]) out[new Date(E.weekStart(w) * 1000).toISOString().slice(0, 10)] = all[w];
}
process.stdout.write(JSON.stringify(out));
