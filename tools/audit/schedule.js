// SPDX-License-Identifier: MPL-2.0
// Does every listener get the same schedule? The page's engine builds each station's week from the snapshot alone:
// no clock but the week's start, no time zone, no locale, no randomness. This builds every station's schedule for
// every week a built page carries, under six time zones and two locales, and compares a hash of each; it also times
// the engine. On 2 Dec, 119,614 segments over five weeks hashed alike everywhere. Each week is built as the page
// builds it, with its scheduler (schedulerFor): the spacing record the page's first week carries, and the Jukebox's
// records from the file beside the page (audit T10, 8 Dec 2026).
//
//   node tools/audit/schedule.js [page]      (default dist/index.html; build first with tools/build.py)
//
// For later weeks, point it at a page that carries them: tools/build.py --next or --preview, or a page built from
// drafted snapshots (tools/snapshot.py --week). Exits 1 if any schedule differs.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { execFileSync } = require('child_process');
const { DIST } = require('./lib');

const ZONES = ['UTC', 'America/New_York', 'America/Los_Angeles', 'Asia/Kolkata', 'Australia/Lord_Howe', 'Pacific/Chatham'];
const LOCALES = ['en_US.UTF-8', 'de_DE.UTF-8'];

function hashes(page) {
  const html = fs.readFileSync(page, 'utf8');
  const code = html.split('// ==ENGINE==')[1].split('// ==/ENGINE==')[0];
  const api = new Function('CAT', code + '\nreturn { STATIONS, loadSnapshots, onAir, schedulerFor, jukeItems, applyLevels, applyGap, excludeFiles' + (/function assembleWeek/.test(code) ? ', assembleWeek' : '') + ' };')(null);
  // The page's weeks: since audit A3 each is a file beside the page (dist/weeks/), which the page lists with its Monday.
  // Each week's file, with its stations' records from their own files since audit P5 (tools/page_weeks.js).
  const raw = require('../page_weeks.js').pageWeeks(page, api).weeks;
  let t = process.hrtime.bigint();
  const snaps = api.loadSnapshots(raw);
  // The Jukebox's records, from the file beside the page each week names, as the page loads them (loadCrate).
  for (const s of snaps) if (s.juke) {
    const d = JSON.parse(fs.readFileSync(path.join(path.dirname(page), s.juke.src), 'utf8')), mini = { juke: api.jukeItems(d.e) };
    api.excludeFiles(api.applyGap(api.applyLevels(mini, d.levels || {}), s.gap), s.exclude); s.P.juke = mini.juke;
  }
  // Each week as the page builds it: its scheduler, with the spacing record the page's first week carries (audit T10).
  const sch = api.schedulerFor(snaps);
  const load = Number(process.hrtime.bigint() - t) / 1e6;
  const out = {}, slow = [];
  let segs = 0, build = 0;
  for (const s of snaps) {
    const h = crypto.createHash('sha1');
    for (const S of api.STATIONS) {
      if (!api.onAir(S, s.P)) continue;
      t = process.hrtime.bigint();
      const g = sch.forWeek(S, s.week);
      const ms = Number(process.hrtime.bigint() - t) / 1e6;
      build += ms; segs += g.length; slow.push([ms, S.call, s.from]);
      h.update(S.key + JSON.stringify(g.map((x) => [x.k, x.id || '', x.f || '', Math.round(x.s * 1000), Math.round(x.d * 1000), x.t || ''].concat(x.sid ? [x.sid.map(([o, n]) => [Math.round(o * 1000), n])] : []))));
    }
    out[s.from] = h.digest('hex').slice(0, 12);
  }
  slow.sort((a, b) => b[0] - a[0]);
  return { weeks: out, segs, loadMs: Math.round(load), buildMs: Math.round(build), slowest: slow.slice(0, 3).map(([ms, call, from]) => `${call} ${from} ${Math.round(ms)} ms`) };
}

if (process.argv[2] === '--child') {
  process.stdout.write(JSON.stringify(hashes(process.argv[3])));
} else {
  const page = path.resolve(process.argv[2] || path.join(DIST, 'index.html'));
  const runs = [];
  for (const tz of ZONES) for (const lang of LOCALES) {
    const r = JSON.parse(execFileSync(process.execPath, [__filename, '--child', page], { env: { ...process.env, TZ: tz, LANG: lang, LC_ALL: lang } }));
    runs.push({ tz, lang, ...r });
  }
  const first = JSON.stringify(runs[0].weeks), differ = runs.filter((r) => JSON.stringify(r.weeks) !== first);
  console.log(`${Object.keys(runs[0].weeks).length} weeks (${Object.keys(runs[0].weeks).join(', ')}), ${runs[0].segs} segments, under ${ZONES.length} time zones and ${LOCALES.length} locales`);
  for (const r of runs) console.log(`  ${r.tz.padEnd(20)} ${r.lang.padEnd(12)} ${Object.values(r.weeks).join(' ')}`);
  console.log(`the engine: snapshots read in ${runs[0].loadMs} ms, every station's week built in ${runs[0].buildMs} ms; slowest ${runs[0].slowest.join(', ')}`);
  console.log(differ.length ? `${differ.length} of ${runs.length} runs differ from the first` : 'every run built the same schedules');
  process.exitCode = differ.length ? 1 : 0;
}
