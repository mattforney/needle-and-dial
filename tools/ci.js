// Everything CI runs, in CI's order (audit T7). CI's one step runs npm run ci, and npm run ci runs this list, so a
// pass here is a pass there. npm test runs the same list without the three checks that need Chrome (the report
// form, the playback checks and Gate C). Before either: npm ci, and Ruff (tools/lint.js says how).
//
//   npm run ci                         (node tools/ci.js)
//   npm test                           (node tools/ci.js --quick)
//   node tools/ci.js --from Playback   starts at the first check whose name holds those words
//
// It stops at the first check that fails, as CI's steps did. In GitHub Actions each check is a group in the log and
// a failure is an annotation. On the weekly Archive check's run (workflow_dispatch) the catalog builders' check
// only warns, as before: a file measured for the first time, or again, can change what the 6925 and Jukebox
// builders make, and the publish shouldn't wait for that. Rebuild and commit. On a push to main the next-week
// rehearsal only warns too.
const { spawnSync } = require('child_process');
const path = require('path');

const CHECKS = [
  ['Build', 'python3 tools/build.py --preview'],
  ['Schedule checks', 'node tools/test_engine.js'],
  ["Christmas and New Year's schedule", 'node tools/test_holiday.js'],
  ['Program blocks: prime time, weekend marathons and Story Hour\'s evenings', 'python3 tools/test_blocks.py'],
  ['Promos: when each line may air, and its recordings', 'python3 tools/test_promos.py'],
  ['Archive check logic', 'node tools/test_archive_check.js'],
  ['Snapshot tool', 'python3 tools/test_snapshot.py'],
  // On main a failure here only warns: a publish, a takedown's say, never waits for next week's fault. A pull request
  // fails on it, and the weekend job won't commit a draft that fails it.
  ['Next week, drafted as the weekend job will draft it: its schedule checks', 'python3 tools/test_next_week.py',
    { warnOnly: 'push', why: "next week's draft fails its checks: fix it before the weekend job drafts it, which won't commit a draft that fails" }],
  ["The catalog builders' slur screens fail closed", 'python3 tools/test_screens.py'],
  ['No e-mail address in the repository', 'python3 tools/test_privacy.py'],
  ['The repository stays small', 'python3 tools/test_repo.py'],
  ['Licenses and credits for the cards', 'python3 tools/test_rights.py'],
  ['The pages beside the radio: About, Updates, Credits and What doesn\'t air', 'python3 tools/test_site_pages.py'],
  ['The Archive requests the station scripts make', 'python3 tools/test_archive_lib.py'],
  ["What the build writes into the page's scripts", 'python3 tools/test_page_data.py'],
  ['The review pages build', 'python3 tools/test_review.py'],
  ['The voice model is pinned', 'python3 tools/test_voice_model.py'],
  ["The catalog builders make what is committed, and 6925's rules hold", 'python3 tools/test_builders.py', { warnOnly: 'workflow_dispatch' }],
  ['The live-site check', 'python3 tools/test_site_check.py'],
  ['Branch previews', 'python3 tools/test_pages.py'],
  ['Log checker', 'node tools/test_check_log.js'],
  ['Levels rules', 'node tools/test_levels.js'],
  ['Lint: ESLint and Ruff', 'node tools/lint.js'],
  ['Report form', 'node tools/test_report_form.js', { chrome: true }],
  ['Playback checks', 'node tools/test_playback.js', { chrome: true }],
  ['Keyboard and screen-reader checks (Gate C)', 'node tools/gate_c.js', { chrome: true }],
];

const argv = process.argv.slice(2), quick = argv.includes('--quick');
const from = argv.includes('--from') ? (argv[argv.indexOf('--from') + 1] || '').toLowerCase() : '';
const GHA = process.env.GITHUB_ACTIONS === 'true', event = process.env.GITHUB_EVENT_NAME || '';
let list = CHECKS.filter(([, , o = {}]) => !(quick && o.chrome));
if (from) {
  const i = list.findIndex(([name]) => name.toLowerCase().includes(from));
  if (i < 0) { console.error(`no check's name holds "${from}"`); process.exit(2); }
  list = list.slice(i);
}

const done = [];
for (const [name, cmd, o = {}] of list) {
  console.log(GHA ? `::group::${name}` : `\n=== ${name}: ${cmd}`);
  const t0 = Date.now(), r = spawnSync(cmd, { cwd: path.join(__dirname, '..'), shell: true, stdio: 'inherit' });
  const secs = Math.round((Date.now() - t0) / 1000), ok = r.status === 0 && !r.error;
  if (GHA) console.log('::endgroup::');
  if (ok) { done.push(['pass', name, secs]); continue; }
  if ([].concat(o.warnOnly || []).includes(event)) {
    console.log(GHA ? `::warning title=${name}::${o.why || `failed on this ${event} run, which doesn't hold back the publish: rebuild and commit`}` : `${name}: failed, a warning only on a ${event} run`);
    done.push(['warn', name, secs]);
    continue;
  }
  if (GHA) console.log(`::error title=${name}::${name} failed (${cmd})`);
  done.push(['FAIL', name, secs]);
  break;
}

const failed = done.some(([s]) => s === 'FAIL'), warned = done.filter(([s]) => s === 'warn').length;
console.log('\n' + done.map(([s, name, secs]) => `${s.padEnd(4)}  ${name}  (${secs} s)`).join('\n'));
const left = list.length - done.length;
console.log(failed ? `stopped at a failure${left ? `; ${left} not run` : ''}` : `all ${done.length} passed${warned ? `, ${warned} with a warning only` : ''}${quick ? ' (without the three that need Chrome: npm run ci runs them)' : ''}`);
process.exitCode = failed ? 1 : 0;
