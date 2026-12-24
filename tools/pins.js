// SPDX-License-Identifier: MPL-2.0
// A week on the air is fixed (audit T10, 8 Dec 2026). When the weekend job saves a week's snapshot it writes, beside
// it, that week's pin: a short hash of every station's week as the snapshots give it (snapshots/pins/<Monday>.json).
// CI then checks that the engine still gives each station the week pinned for it (tools/test_pins.js), so a change
// that would redraw a week under its listeners, or the week drafted and rehearsed for the weekend, fails in the pull
// request that makes it. The page plays the snapshots' own weeks: tools/test_engine.js compares the two, every
// station, the spacing record chained from spacing's first week as the page's first week carries it.
//
//   node tools/pins.js write 2026-12-14 [2026-12-21 ...]   pin these weeks, or pin them again
//   node tools/pins.js check [--now 2026-12-15T12:00:00Z]  every pin of this week or a later one
//
// (--dir names another snapshots folder, for the tests.) A pin names the snapshot it was taken from, with its
// SHA-256. Where that snapshot has changed since (a redraft, or an edit to a week on the air: docs/runbook.md, Redraw
// a week), the pin no longer applies, and the check asks for it to be written again rather than failing. Where the
// snapshot hasn't changed, a station whose week differs fails the check, on the air or before: if the change is
// meant, pin the week again in the same pull request and say why there. Pins of weeks gone by stay as a record of
// what played; the check leaves them.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { STATIONS, loadSnapshots, spacingBefore, schedulerFor, onAir, weekOf, weekAt } = require('../src/engine.js');

const SNAPSHOTS = path.join(__dirname, '..', 'snapshots');
const DATED = /^\d{4}-\d{2}-\d{2}\.json$/;
const dated = (dir) => (fs.existsSync(dir) ? fs.readdirSync(dir).filter((n) => DATED.test(n)).sort() : []);
const sha256 = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
// The snapshot a week plays from: its own, or the latest before it (a week without one keeps the one before).
const inEffect = (names, ymd) => names.filter((n) => n.slice(0, 10) <= ymd).pop();

// A station's week: its segments as JSON, each number to the millisecond, the program a segment belongs to (p, the
// whole of it) left out, as its id, file and title are in the segment; the hash's first 12 hex digits, then how
// many segments.
const hashOf = (segs) => crypto.createHash('sha256')
  .update(JSON.stringify(segs, (k, v) => (k === 'p' ? undefined : typeof v === 'number' ? Math.round(v * 1000) / 1000 : v)))
  .digest('hex').slice(0, 12) + ' ' + segs.length;

// The pins of these weeks (Mondays, YYYY-MM-DD), from the snapshots in dir as they are now.
function pinsOf(dir, weeks) {
  const names = dated(dir);
  for (const ymd of weeks) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(ymd) || new Date(ymd + 'T00:00:00Z').getUTCDay() !== 1) throw new Error(`${ymd} isn't a Monday (YYYY-MM-DD)`);
    if (!inEffect(names, ymd)) throw new Error(`no snapshot for the week of ${ymd}, nor any before it`);
  }
  const snaps = loadSnapshots(names.map((n) => JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8'))));
  snaps.before = spacingBefore(snaps, Math.max(...weeks.map(weekOf)));
  const sch = schedulerFor(snaps);
  return weeks.map((ymd) => {
    const k = weekOf(ymd), from = inEffect(names, ymd), P = snaps.reduce((p, s) => (s.week <= k ? s.P : p), snaps[0].P), stations = {};
    for (const S of STATIONS) if (onAir(S, P)) stations[S.call] = hashOf(sch.forWeek(S, k));
    return { week: ymd, snapshot: { from: from.slice(0, 10), sha256: sha256(path.join(dir, from)) }, stations };
  });
}

function write(dir, weeks) {
  const out = path.join(dir, 'pins');
  fs.mkdirSync(out, { recursive: true });
  return pinsOf(dir, weeks).map((pin) => {
    fs.writeFileSync(path.join(out, pin.week + '.json'), JSON.stringify(pin, null, 2) + '\n');
    return `pinned the week of ${pin.week}: ${Object.keys(pin.stations).length} stations, from snapshots/${pin.snapshot.from}.json`;
  });
}

// What a snapshot of the week at `now` or a later one keeps of the week before it (its tail: what each program station
// started in that week's last hours, audit P7), where it isn't what the week before now leaves: a problem a line.
function tails(dir, now) {
  const names = dated(dir), cur = weekAt(now), out = [];
  if (!names.length) return out;
  const snaps = loadSnapshots(names.map((n) => JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8'))));
  for (const n of names) {
    const w = weekOf(n.slice(0, 10)), kept = snaps.before[w];
    if (w < cur || !kept || w - 1 < snaps[0].week) continue; // the week before's snapshot gone: the tail is all there is
    const others = Object.fromEntries(Object.entries(snaps.before).filter(([k]) => +k !== w));
    const fresh = spacingBefore(Object.assign(snaps.slice(), { before: others }), w)[w] || {};
    const off = [...new Set([...Object.keys(kept), ...Object.keys(fresh)])].filter((key) => JSON.stringify(kept[key]) !== JSON.stringify(fresh[key]));
    if (off.length) out.push(`snapshots/${n} keeps what came into its week as the week before no longer leaves it (${off.map((key) => (STATIONS.find((S) => S.key === key) || { call: key }).call).join(', ')}). Work it out again, then pin the week again: python3 tools/snapshot.py --tail ${n.slice(0, 10)} && node tools/pins.js write ${n.slice(0, 10)}`);
  }
  return out;
}

// { fail: [...], note: [...], ok: [...] } for every pin of the week at `now` (seconds) or a later week, and every
// snapshot's tail from then on (tails).
function check(dir, now) {
  const pdir = path.join(dir, 'pins'), names = dated(dir), cur = weekAt(now), out = { fail: tails(dir, now), note: [], ok: [] };
  const pins = dated(pdir).map((n) => JSON.parse(fs.readFileSync(path.join(pdir, n), 'utf8'))).filter((p) => weekOf(p.week) >= cur);
  const live = pins.filter((p) => {
    const from = inEffect(names, p.week);
    if (from && from.slice(0, 10) === p.snapshot.from && sha256(path.join(dir, from)) === p.snapshot.sha256) return true;
    out.note.push(`the week of ${p.week}: ${from ? `snapshots/${from}` : 'its snapshot'} isn't the snapshot it was pinned from (snapshots/${p.snapshot.from}.json as it was), so its pin no longer applies. Pin it again: node tools/pins.js write ${p.week}`);
    return false;
  });
  if (!live.length) return out;
  pinsOf(dir, live.map((p) => p.week)).forEach((got, i) => {
    const p = live[i], onNow = weekOf(p.week) === cur, bad = [];
    for (const call of new Set([...Object.keys(p.stations), ...Object.keys(got.stations)])) {
      if (p.stations[call] === got.stations[call]) continue;
      bad.push(call);
      out.fail.push(`${call}: the week of ${p.week}${onNow ? ', on the air now,' : ', drafted for the weekend,'} isn't the week pinned for it (pinned ${p.stations[call] || 'off the air'}, now ${got.stations[call] || 'off the air'}). ` +
        (onNow ? 'A week on the air stays as its listeners have it: find what redraws it. If the change must reach them this week, ' : 'If the change is meant, ') +
        `pin the week again in the same pull request: node tools/pins.js write ${p.week}`);
    }
    if (!bad.length) out.ok.push(`the week of ${p.week}${onNow ? ' (on the air)' : ''}: all ${Object.keys(p.stations).length} stations as pinned`);
  });
  return out;
}

module.exports = { hashOf, pinsOf, write, check, tails };

if (require.main === module) {
  const args = process.argv.slice(2), opt = (name) => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1]; };
  const dir = path.resolve(opt('--dir') || SNAPSHOTS), at = opt('--now'), now = at ? Date.parse(at) / 1000 : Date.now() / 1000;
  const [cmd, ...weeks] = args, GHA = !!process.env.GITHUB_ACTIONS;
  if (cmd === 'write' && weeks.length) {
    for (const line of write(dir, weeks)) console.log(line);
  } else if (cmd === 'check' && !weeks.length && !Number.isNaN(now)) {
    const r = check(dir, now);
    for (const line of r.ok) console.log(line);
    for (const line of r.note) console.log(GHA ? `::warning title=A pin no longer applies::${line}` : `NOTE ${line}`);
    for (const line of r.fail) console.log(`FAIL ${line}`);
    if (!r.ok.length && !r.fail.length && !r.note.length) console.log('no pin for this week or a later one');
    process.exitCode = r.fail.length ? 1 : 0;
  } else {
    console.error('usage: node tools/pins.js write <Monday> [...] | check [--now <ISO time>] [--dir <snapshots folder>]');
    process.exitCode = 2;
  }
}
