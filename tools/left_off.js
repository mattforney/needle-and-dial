// SPDX-License-Identifier: MPL-2.0
// node tools/left_off.js WEEK [DIR]: where each old-time radio station's series left off in week WEEK (a week number,
// as src/engine.js counts them), the week as the page plays it from the committed snapshots (or DIR's, for a test):
// for each station whose week came from a crate, each series' next episode, as JSON (src/engine.js crateLeftOff).
// tools/ndlib.py otr_crate starts each series' share of the week after there, so a series picks up where it stopped.
const fs = require('fs');
const path = require('path');
const E = require('../src/engine.js');

const week = Number(process.argv[2]), dir = process.argv[3] || path.join(__dirname, '..', 'snapshots');
if (!Number.isInteger(week)) throw new Error('usage: node tools/left_off.js WEEK [DIR]');
const raw = fs.existsSync(dir) ? fs.readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort().map((n) => JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8'))) : [];
process.stdout.write(JSON.stringify(raw.length ? E.crateLeftOff(E.loadSnapshots(raw), week) : {}));
