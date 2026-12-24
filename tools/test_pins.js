// SPDX-License-Identifier: MPL-2.0
// Tests for tools/pins.js (audit T10, 8 Dec 2026), on copies of the committed snapshots: a pinned week passes; a
// station whose week differs fails, on the air and before it; a snapshot that has changed since sets its pin aside;
// a week gone by is left alone; and then the pins committed in snapshots/pins/ hold today.
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');
const { hashOf, write, check } = require('./pins');
const E = require('../src/engine.js');
const { weekOf } = E;

let fail = 0;
const expect = (name, cond, more) => { if (!cond) { fail++; console.log('FAIL', name); if (more) console.log('     | ' + JSON.stringify(more)); } };
const SNAPSHOTS = path.join(__dirname, '..', 'snapshots'), at = (iso) => Date.parse(iso) / 1000;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pins-'));
const names = fs.readdirSync(SNAPSHOTS).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort();
for (const n of names) fs.copyFileSync(path.join(SNAPSHOTS, n), path.join(dir, n));
const last = names[names.length - 1].slice(0, 10), pinFile = path.join(dir, 'pins', last + '.json');
const plus = (ymd, days) => new Date(Date.parse(ymd + 'T00:00:00Z') + days * 864e5).toISOString().slice(0, 10);
const onAir = at(plus(last, 2) + 'T18:00:00Z'), before = at(plus(last, -2) + 'T18:00:00Z'), after = at(plus(last, 9) + 'T18:00:00Z');

// What the hash leaves out: the program a segment belongs to, and anything finer than a millisecond.
expect('the hash leaves out p and rounds to the millisecond', hashOf([{ s: 1.0000001, d: 2, p: { t: 'x' } }]) === hashOf([{ s: 1, d: 2 }]));
expect('the hash sees a start a millisecond later', hashOf([{ s: 1.001, d: 2 }]) !== hashOf([{ s: 1, d: 2 }]));
expect('the hash ends with how many segments', / 2$/.test(hashOf([{ s: 0 }, { s: 1 }])));

// Write a pin, then check it, on the air.
write(dir, [last]);
const pin = JSON.parse(fs.readFileSync(pinFile, 'utf8'));
expect('a pin names its week and its snapshot', pin.week === last && pin.snapshot.from === last && /^[0-9a-f]{64}$/.test(pin.snapshot.sha256), pin.snapshot);
const lastP = E.loadSnapshots(names.map((n) => JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8')))).reduce((p, s) => (s.week <= E.weekOf(last) ? s.P : p), null);
const airing = E.STATIONS.filter((S) => E.onAir(S, lastP)).map((S) => S.call); // the table's stations that week's snapshot carries
expect('a pin has every station on the air', airing.length >= 13 && Object.keys(pin.stations).sort().join() === airing.sort().join() && Object.values(pin.stations).every((h) => /^[0-9a-f]{12} \d+$/.test(h)), Object.keys(pin.stations));
let r = check(dir, onAir);
expect('a week as pinned passes', !r.fail.length && r.ok.length === 1 && /on the air/.test(r.ok[0]), r);
write(dir, [last]);
expect('pinning again writes the same pin', fs.readFileSync(pinFile, 'utf8') === JSON.stringify(pin, null, 2) + '\n');

// A station whose week differs fails, on the air and before; the station named, and the way to pin it again.
fs.writeFileSync(pinFile, JSON.stringify(Object.assign({}, pin, { stations: Object.assign({}, pin.stations, { KAPO: '000000000000 1' }) }), null, 2));
r = check(dir, onAir);
expect('a station that differs fails on the air', r.fail.length === 1 && /^KAPO: .*on the air now.*node tools\/pins\.js write /.test(r.fail[0]), r.fail);
r = check(dir, before);
expect('a station that differs fails before its week', r.fail.length === 1 && /drafted for the weekend.*If the change is meant/.test(r.fail[0]), r.fail);
r = check(dir, after);
expect('a week gone by is left alone', !r.fail.length && !r.ok.length && !r.note.length, r);
const cli = spawnSync(process.execPath, [path.join(__dirname, 'pins.js'), 'check', '--dir', dir, '--now', new Date(onAir * 1000).toISOString()], { encoding: 'utf8' });
expect('the check exits 1 on a failure', cli.status === 1 && /FAIL KAPO/.test(cli.stdout), cli.stdout + cli.stderr);

// A station gone off the air, or come on, is a difference too.
const fewer = Object.assign({}, pin.stations); delete fewer.KFRF;
fs.writeFileSync(pinFile, JSON.stringify(Object.assign({}, pin, { stations: fewer }), null, 2));
r = check(dir, onAir);
expect('a station not in the pin fails', r.fail.length === 1 && /^KFRF: .*pinned off the air/.test(r.fail[0]), r.fail);

// The snapshot changed since its pin (a redraft, or an edit to a week on the air): the pin no longer applies.
fs.writeFileSync(pinFile, JSON.stringify(pin, null, 2));
fs.appendFileSync(path.join(dir, last + '.json'), '\n');
r = check(dir, onAir);
expect('a changed snapshot sets its pin aside', !r.fail.length && !r.ok.length && r.note.length === 1 && r.note[0].includes('no longer applies') && r.note[0].includes(`write ${last}`), r);
fs.copyFileSync(path.join(SNAPSHOTS, last + '.json'), path.join(dir, last + '.json'));

// A week without a snapshot of its own is pinned from the one before; a snapshot of its own, later, sets that aside.
const next = plus(last, 7);
write(dir, [next]);
expect('a week without its own snapshot is pinned from the one before', JSON.parse(fs.readFileSync(path.join(dir, 'pins', next + '.json'), 'utf8')).snapshot.from === last);
fs.writeFileSync(path.join(dir, next + '.json'), JSON.stringify(Object.assign(JSON.parse(fs.readFileSync(path.join(dir, last + '.json'), 'utf8')), { from: next })));
r = check(dir, onAir);
expect('a new snapshot for a pinned week sets its pin aside', r.note.length === 1 && r.note[0].includes(`the week of ${next}`) && r.ok.length === 1, r);

// What a snapshot keeps of the week before it (its tail, audit P7) lets the snapshots before it leave the tree: with
// only the last two that are pinned (a branch preview's later draft has no pin), their weeks are as pinned. And a tail
// that isn't what the week before leaves fails, with the way to work it out again.
const pinnedTwo = names.filter((n) => fs.existsSync(path.join(SNAPSHOTS, 'pins', n))).slice(-2);
if (pinnedTwo.length === 2) {
  const d2 = fs.mkdtempSync(path.join(os.tmpdir(), 'pins-tails-')), keep = pinnedTwo, first = keep[0].slice(0, 10), w = keep[1].slice(0, 10);
  fs.mkdirSync(path.join(d2, 'pins'));
  for (const n of keep) {
    fs.copyFileSync(path.join(SNAPSHOTS, n), path.join(d2, n));
    if (fs.existsSync(path.join(SNAPSHOTS, 'pins', n))) fs.copyFileSync(path.join(SNAPSHOTS, 'pins', n), path.join(d2, 'pins', n));
  }
  const pinned = fs.readdirSync(path.join(d2, 'pins')).length, onFirst = at(plus(first, 2) + 'T18:00:00Z');
  let q = check(d2, onFirst);
  expect('with the snapshots before them gone, the last two weeks are as pinned', pinned === 2 && !q.fail.length && !q.note.length && q.ok.length === 2, q);
  const snap = JSON.parse(fs.readFileSync(path.join(d2, keep[1]), 'utf8')), key = Object.keys((snap.before || {})[w] || {})[0];
  expect('a snapshot keeps what came into its week', !!key, Object.keys(snap));
  if (key) {
    snap.before[w][key] = snap.before[w][key].slice(1);
    fs.writeFileSync(path.join(d2, keep[1]), JSON.stringify(snap));
    q = check(d2, onFirst);
    expect("a tail that isn't what the week before leaves fails, with the way to work it out again", q.fail.length === 1 && q.fail[0].startsWith(`snapshots/${keep[1]} keeps`) && q.fail[0].includes(`--tail ${w}`), q.fail);
    // tools/tails.js gives what the snapshot keeps, and with --fresh what the week before leaves (tools/snapshot.py)
    const tails = (...a) => JSON.parse(spawnSync(process.execPath, [path.join(__dirname, 'tails.js'), String(weekOf(w)), String(weekOf(w)), ...a, '--dir', d2], { encoding: 'utf8' }).stdout || '{}')[w] || {};
    const was = JSON.parse(fs.readFileSync(path.join(SNAPSHOTS, keep[1]), 'utf8')).before[w];
    expect('tails.js: the kept tail, and with --fresh the one the week before leaves', JSON.stringify(tails()[key]) === JSON.stringify(snap.before[w][key]) && JSON.stringify(tails('--fresh')) === JSON.stringify(was), { kept: tails()[key], fresh: tails('--fresh')[key], was: was[key] });
  }
  fs.rmSync(d2, { recursive: true, force: true });
}

let threw = '';
try { write(dir, [plus(last, 1)]); } catch (e) { threw = e.message; }
expect('only a Monday is pinned', /isn't a Monday/.test(threw), threw);
for (const n of fs.readdirSync(path.join(dir, 'pins'))) fs.unlinkSync(path.join(dir, 'pins', n));
fs.rmdirSync(path.join(dir, 'pins'));
for (const n of fs.readdirSync(dir)) fs.unlinkSync(path.join(dir, n));
fs.rmdirSync(dir);

// The pins committed: every station's week, for this week and any later week pinned, as it was pinned.
r = check(SNAPSHOTS, Date.now() / 1000);
for (const line of r.ok) console.log(line);
for (const line of r.note) console.log(process.env.GITHUB_ACTIONS ? `::warning title=A pin no longer applies::${line}` : `NOTE ${line}`);
for (const line of r.fail) { fail++; console.log('FAIL', line); }

console.log(fail ? `${fail} PIN TESTS FAILED` : 'ALL PIN TESTS PASSED');
process.exitCode = fail ? 1 : 0;
