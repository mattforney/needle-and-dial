// SPDX-License-Identifier: MPL-2.0
// Offline tests for the Archive check: a fake archive.org stands in for every kind of answer the
// real one gives (checked against live responses on 25 Nov 2026), so no network is needed.
//   node tools/test_archive_check.js
'use strict';
const { seconds, loadCatalog, checkAll, report } = require('./archive_check.js');

let fail = 0;
const eq = (got, want, what) => { if (JSON.stringify(got) !== JSON.stringify(want)) { fail++; console.log(`FAIL ${what}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`); } };
const ok = (cond, what) => { if (!cond) { fail++; console.log('FAIL ' + what); } };

// Lengths come as seconds or clock time.
eq([seconds('06:21'), seconds('1758.29'), seconds('1:02:03'), seconds('1773'), seconds(''), seconds('abc'), seconds(null)], [381, 1758.29, 3723, 1773, null, null, null], 'seconds()');

const mk = (id, f, d) => ({ key: id + '/' + f, id, f, d, t: f.replace('.mp3', ''), a: '', pool: 'test', stations: new Set(['WTST']), url: `https://archive.org/download/${encodeURIComponent(id)}/${encodeURIComponent(f)}`, catalog: 'catalog/test.json' });
const files = [
  mk('good', 'a.mp3', 100), mk('good', 'b.mp3', 100),
  mk('gone', 'x.mp3', 50), mk('dark', 'y.mp3', 50),
  mk('partial', 'here.mp3', 60), mk('partial', 'missing.mp3', 60), mk('partial', 'priv.mp3', 60),
  mk('longer', 'l.mp3', 100), mk('close', 'c.mp3', 100),
  mk('restricted', 'r.mp3', 200), mk('approved', 'p.mp3', 200),
  mk('dl', 'f403.mp3', 10), mk('dl', 'f404.mp3', 10), mk('dl', 'f503.mp3', 10), mk('dl', 'f500once.mp3', 10),
  mk('meta503', 'm.mp3', 10), mk('metathrow', 'n.mp3', 10), mk('pipe', 'a|b.mp3', 10),
];
const META = {
  good: { metadata: {}, files: [{ name: 'a.mp3', length: '100' }, { name: 'b.mp3', length: '01:40' }] },
  gone: {}, // what the metadata API returns for an item that doesn't exist
  dark: { is_dark: true },
  partial: { metadata: {}, files: [{ name: 'here.mp3', length: '60' }, { name: 'priv.mp3', length: '60', private: 'true' }] },
  longer: { metadata: {}, files: [{ name: 'l.mp3', length: '130' }] },
  close: { metadata: {}, files: [{ name: 'c.mp3', length: '101.5' }] },
  restricted: { metadata: { 'access-restricted-item': 'true', title: 'A Concert | Live' }, files: [{ name: 'r.mp3', length: '03:20' }] },
  approved: { metadata: { 'access-restricted-item': 'true' }, files: [{ name: 'p.mp3', length: '200' }] },
  dl: { metadata: {}, files: ['f403.mp3', 'f404.mp3', 'f503.mp3', 'f500once.mp3'].map((name) => ({ name, length: '10' })) },
  pipe: { metadata: {}, files: [] }, // a missing file whose name needs escaping in the report
};
const resp = (status, body, headers = {}) => ({ status, ok: status >= 200 && status < 300, headers: { get: (k) => headers[k.toLowerCase()] ?? null }, json: async () => body });
function fakeArchive() {
  const calls = [];
  let once = 0;
  const fetch = async (url, init) => {
    calls.push(init.method + ' ' + url);
    if (!String(init.headers['User-Agent']).startsWith('NeedleAndDial-ArchiveCheck/')) throw new Error('request without our user agent');
    const m = /^https:\/\/archive\.org\/metadata\/(.+)$/.exec(url);
    if (m) {
      const id = decodeURIComponent(m[1]);
      if (id === 'meta503') return resp(503, null);
      if (id === 'metathrow') { const e = new TypeError('fetch failed'); e.cause = { code: 'ECONNRESET' }; throw e; }
      return resp(200, META[id]);
    }
    const f = decodeURIComponent(url.split('/').pop());
    if (f === 'f403.mp3') return resp(403);
    if (f === 'f404.mp3') return resp(404);
    if (f === 'f503.mp3') return resp(503);
    if (f === 'f500once.mp3') return resp(once++ ? 200 : 500);
    return resp(200);
  };
  return { fetch, calls };
}

(async () => {
  const A = fakeArchive();
  const s = await checkAll(files, { fetch: A.fetch, sleep: async () => {}, delay: 0, approvals: { approved: 'kept for the test' } });
  const st = Object.fromEntries(s.results.map((r) => [r.key, r.status]).sort());
  eq(st, Object.fromEntries(Object.entries({
    'good/a.mp3': 'ok', 'good/b.mp3': 'ok', 'gone/x.mp3': 'gone', 'dark/y.mp3': 'gone',
    'partial/here.mp3': 'ok', 'partial/missing.mp3': 'missing', 'partial/priv.mp3': 'refused',
    'longer/l.mp3': 'length', 'close/c.mp3': 'ok', 'restricted/r.mp3': 'ok', 'approved/p.mp3': 'ok',
    'dl/f403.mp3': 'refused', 'dl/f404.mp3': 'missing', 'dl/f503.mp3': 'unchecked', 'dl/f500once.mp3': 'ok',
    'meta503/m.mp3': 'unchecked', 'metathrow/n.mp3': 'unchecked', 'pipe/a|b.mp3': 'missing',
  }).sort()), 'status of every file');
  const note = (k) => s.results.find((r) => r.key === k).note;
  ok(/dark/.test(note('dark/y.mp3')), 'a dark item says so');
  ok(/1:40 on the Archive|2:10 on the Archive/.test(note('longer/l.mp3')), 'length note gives both lengths: ' + note('longer/l.mp3'));
  ok(/ECONNRESET/.test(note('metathrow/n.mp3')), 'network errors keep their code');
  eq([s.files, s.ok, s.broken, s.lengthChanged, s.unchecked, s.problems], [18, 7, 7, 1, 3, 9], 'totals: files, ok, broken, length, unchecked, problems');
  eq(s.pending.map((x) => x.id), ['restricted'], 'unapproved stream-only items wait for review');
  eq(s.streamOnly.filter((x) => x.approved).map((x) => x.id), ['approved'], 'approved stream-only items are not problems');
  // Requests: no download probe for files the metadata already rules out; retries for transient errors.
  const n = (re) => A.calls.filter((c) => re.test(c)).length;
  eq([n(/HEAD .*missing\.mp3$/), n(/HEAD .*priv\.mp3$/), n(/HEAD .*\/gone\//), n(/HEAD .*\/dark\//)], [0, 0, 0, 0], 'no download probe after a metadata verdict');
  eq([n(/HEAD .*f503\.mp3$/), n(/HEAD .*f500once\.mp3$/), n(/GET .*meta503$/), n(/GET .*metathrow$/)], [3, 2, 3, 3], 'tries per transient failure');
  // The fingerprint follows the problem list, not the run: same problems, same hash; approve one, new hash.
  const again = await checkAll(files, { fetch: fakeArchive().fetch, sleep: async () => {}, delay: 0, approvals: { approved: 'kept for the test' } });
  eq(again.hash, s.hash, 'hash is stable across runs');
  const moved = await checkAll(files, { fetch: fakeArchive().fetch, sleep: async () => {}, delay: 0, approvals: { approved: 'x', restricted: 'y' } });
  ok(moved.hash !== s.hash && moved.pending.length === 0, 'approving an item changes the hash and clears it from review');
  const md = report(s, new Date(Date.UTC(2026, 10, 29, 14, 30)), 'https://example.test/run');
  for (const h of ['## Archive check, Sun, Nov 29, 2026', '### Needs fixing', '### Length changed', '### Stream-only, waiting for your review', "### Couldn't check this week", `<!-- archive-check:${s.hash} -->`, '[run log](https://example.test/run)', 'a\\|b.mp3', '[A Concert \\| Live](https://archive.org/details/restricted)'])
    ok(md.includes(h), 'report has ' + JSON.stringify(h));
  const nItems = new Set(files.map((x) => x.id)).size;
  ok(md.includes(` in ${nItems.toLocaleString('en-US')} Archive item${nItems === 1 ? '' : 's'}:`) && !md.includes('[object Object]'), `the report counts the Archive items (${nItems}), not prints them`);
  const clean = report(await checkAll(files.slice(0, 2), { fetch: fakeArchive().fetch, sleep: async () => {}, delay: 0 }));
  ok(clean.includes('Every file is where the catalog expects it.') && !clean.includes('###'), 'a clean run says so and has no sections');

  // Changed since it was measured (audit S7): the Archive's SHA-1 against the one kept when the file was measured, or,
  // for a file measured before those were kept, its size. A changed length still says so first.
  const SHA = (c) => c.repeat(40);
  META.swap = { metadata: {}, files: [{ name: 'same.mp3', length: '100', sha1: SHA('a'), size: '1000' }, { name: 'other.mp3', length: '100', sha1: SHA('b'), size: '1000' },
    { name: 'unmeasured.mp3', length: '100', sha1: SHA('c'), size: '1000' }, { name: 'longer.mp3', length: '130', sha1: SHA('d'), size: '1300' }] };
  META.old = { metadata: {}, files: [{ name: 'samesize.mp3', length: '100', sha1: SHA('e'), size: '2000' }, { name: 'resized.mp3', length: '100', sha1: SHA('f'), size: '2500' }] };
  const measured = new Map([['swap/same.mp3', { sha1: SHA('a'), bytes: 1000 }], ['swap/other.mp3', { sha1: SHA('9'), bytes: 1000 }], ['swap/longer.mp3', { sha1: SHA('8'), bytes: 1000 }],
    ['old/samesize.mp3', { sha1: '', bytes: 2000 }], ['old/resized.mp3', { sha1: '', bytes: 2400 }]]);
  const S7 = [mk('swap', 'same.mp3', 100), mk('swap', 'other.mp3', 100), mk('swap', 'unmeasured.mp3', 100), mk('swap', 'longer.mp3', 100), mk('old', 'samesize.mp3', 100), mk('old', 'resized.mp3', 100)];
  const s7 = await checkAll(S7, { fetch: fakeArchive().fetch, sleep: async () => {}, delay: 0, measured });
  eq(Object.fromEntries(s7.results.map((r) => [r.key, r.status]).sort()), { 'old/resized.mp3': 'changed', 'old/samesize.mp3': 'ok', 'swap/longer.mp3': 'length', 'swap/other.mp3': 'changed', 'swap/same.mp3': 'ok', 'swap/unmeasured.mp3': 'ok' },
    'changed since measured: by SHA-1, by size for a file measured before SHA-1s, a new length first');
  const note7 = (k) => s7.results.find((r) => r.key === k).note;
  ok(note7('swap/other.mp3') === 'SHA-1 bbbbbbbbbb…, 9999999999… when measured', 'a SHA-1 note gives both: ' + note7('swap/other.mp3'));
  ok(note7('old/resized.mp3') === '2,500 bytes, 2,400 when measured', 'a size note gives both: ' + note7('old/resized.mp3'));
  eq([s7.contentChanged, s7.broken, s7.lengthChanged, s7.problems], [2, 0, 1, 3], 'totals: changed since measured, broken, length, problems');
  ok(s7.results.every((r) => r.sha1 && r.size), "every file checked carries the Archive's SHA-1 and size, for the measurements to take up");
  // Too many at once is the Archive making files again: none held, all measured again.
  const { summarize, holdLimit } = require('./archive_check.js');
  const many = Array.from({ length: 30 }, (_, i) => mk('remade', i + '.mp3', 100));
  const sm = summarize(many, [{ id: 'remade', results: many.map((x) => ({ key: x.key, status: 'changed', note: '' })) }], {});
  eq([holdLimit(30), sm.contentChanged, sm.holdChanged, s7.holdChanged], [25, 30, false, true], 'a hold for a few changed files, none for thirty');
  ok(report(sm).includes("stay on the air and are measured again"), 'the report says why too many changed files stay on the air');
  const md7 = report(s7);
  ok(md7.includes('### Changed since it was measured') && md7.includes('catalog/review/held.json') && md7.includes('2 changed since measured'), 'the report has the section, says how to hold one, and counts them');
  // The measuring tool takes it from there: those files measured again, and a record from before SHA-1s were kept
  // takes the Archive's where the size still matches; its own downloads get theirs as they're read.
  const fs = require('fs'), os = require('os'), path = require('path'), crypto = require('crypto'), ls = require('./loudness_survey.js');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'nd-s7-')), checkPath = path.join(tmp, 'check.json');
  fs.writeFileSync(checkPath, JSON.stringify({ results: s7.results.map((r) => ({ status: r.status, id: r.file.id, f: r.file.f, sha1: r.sha1, size: r.size })) }));
  eq([...ls.changedLength(checkPath)].sort(), ['old/resized.mp3', 'swap/longer.mp3', 'swap/other.mp3'], 'measured again: a new length, or changed since measured');
  const store = { files: [{ id: 'old', f: 'samesize.mp3', bytes: 2000 }, { id: 'old', f: 'resized.mp3', bytes: 2400 }, { id: 'swap', f: 'unmeasured.mp3', bytes: 999 },
    { id: 'swap', f: 'same.mp3', bytes: 1000, sha1: SHA('a') }, { id: 'old', f: 'gone.mp3', error: 'HTTP 404' }] };
  eq([ls.adoptSha1(store, checkPath), store.files.map((x) => x.sha1 || '')], [1, [SHA('e'), '', '', SHA('a'), '']], "a record from before takes the Archive's SHA-1 only where the size still matches");
  fs.writeFileSync(path.join(tmp, 'a.bin'), 'needle');
  eq(await ls.sha1Of(path.join(tmp, 'a.bin')), crypto.createHash('sha1').update('needle').digest('hex'), "sha1Of reads a file's SHA-1");
  fs.rmSync(tmp, { recursive: true, force: true });

  // Several items at once, but one request start per 250 ms across all of them, the biggest item first; a 429 holds
  // every worker back; and after the budget no new item starts (audit P3). A fake clock: sleep() waits on it, and
  // drive() moves it on to the next wake-up whenever nothing else can run.
  function fakeTime() {
    let T = 0;
    const timers = [];
    const sleep = (ms) => new Promise((res) => timers.push({ at: T + Math.max(0, ms), res }));
    const drive = async (work) => {
      let done = false;
      work.then(() => { done = true; }, () => { done = true; });
      for (let guard = 0; !done && guard < 100000; guard++) {
        await new Promise((r) => setImmediate(r));
        if (done || !timers.length) continue;
        timers.sort((p, q) => p.at - q.at);
        const t = timers.shift();
        T = Math.max(T, t.at);
        t.res();
      }
      return work;
    };
    return { now: () => T, sleep, drive };
  }
  const paced = (opts, each) => {
    const ft = fakeTime(), starts = [], busy = [];
    const fetch = async (url) => {
      starts.push({ t: ft.now(), url });
      await ft.sleep(1000); // every answer takes a second
      const r = each && each(url, ft.now());
      if (r) { if (r.status === 429) busy.push(ft.now()); return r; }
      const m = /metadata\/(.+)$/.exec(url);
      return m ? resp(200, { metadata: {}, files: P3.filter((x) => x.id === decodeURIComponent(m[1])).map((x) => ({ name: x.f, length: '100' })) }) : resp(200);
    };
    return ft.drive(checkAll(opts.files || P3, { fetch, sleep: ft.sleep, now: ft.now, ...opts })).then((s) => ({ s, starts, busy }));
  };
  const P3 = [...Array.from({ length: 11 }, (_, i) => mk('small' + i, 'a.mp3', 100)), ...['1', '2', '3', '4', '5'].map((n) => mk('big', n + '.mp3', 100))];
  const run3 = await paced({});
  const gaps = run3.starts.map((x, i) => (i ? x.t - run3.starts[i - 1].t : 250));
  eq([run3.s.ok, run3.s.requests, run3.starts.length], [16, 28, 28], 'every file checked, one metadata request an item and one probe a file');
  ok(gaps.every((g) => g >= 250), 'requests start at least 250 ms apart across every worker: ' + gaps.join(','));
  ok(run3.s.minutes * 60 < 9, `several at once: 28 one-second requests in ${(run3.s.minutes * 60).toFixed(1)} s, not 28`);
  ok(/metadata\/big$/.test(run3.starts[0].url), 'the biggest item first: ' + run3.starts[0].url);
  ok(report(run3.s).includes('28 requests in 1 minute'), 'the report says how many requests the check took, and how long');
  let told = 0;
  const run429 = await paced({}, (url) => (/metadata\/small3$/.test(url) && !told++ ? resp(429, null, { 'retry-after': '3' }) : null));
  const R = run429.busy[0];
  eq([run429.busy.length, run429.s.ok], [1, 16], 'a 429, then the item checked once it may');
  ok(run429.starts.every((x) => x.t <= R || x.t >= R + 3000), `no request starts in the 3 s a 429 asked for: ${run429.starts.map((x) => x.t).join(',')} (429 at ${R})`);
  const late = await paced({ concurrency: 1, delay: 0, budget: 0.11 });
  eq([late.s.ok, late.s.late, late.s.unchecked], [6, 10, 10], 'out of time after 6.6 s: the big item and one more checked, ten files not reached');
  ok(late.s.results.filter((r) => r.status === 'unchecked').every((r) => r.note === 'out of time'), 'the files not reached say why');
  ok(report(late.s).includes('**Out of time.**') && report(late.s).includes('The check starts no new item after') && report(late.s).includes('outgrown the one machine it runs on: give the check another part'),
    'the report says the check ran out of time, and what to do if it keeps happening');
  const split = report({ ...late.s, parts: 2 });
  ok(split.includes("Each of the check's 2 parts starts no new item") && split.includes("outgrown the 2 machines it's split across") && !split.includes('split the check across machines'),
    'split across two machines, the report says another part, not a split');

  // The real catalog: every file found, placed on a station and in a catalog file.
  const real = loadCatalog();
  const items = new Set(real.map((x) => x.id)).size;
  ok(real.length > 1000 && items > 150, `real catalog enumerates (${real.length} files, ${items} items)`);
  eq(real.filter((x) => !x.stations.size).map((x) => x.key), [], 'every file is on some station');
  eq(real.filter((x) => !x.catalog).map((x) => x.key), [], 'every file is found in a catalog file');
  eq(real.filter((x) => !(x.d > 0)).map((x) => x.key), [], 'every file has a length');
  console.log(`${real.length} files in ${items} items; first: ${real[0].url}`);

  // The check split across machines (partOf, joinParts): every item in one part, the parts within one item's
  // requests of each other, the same split each time; the parts joined report what one machine's run does; and a part
  // whose machine didn't finish leaves its files as couldn't check, not as fine.
  {
    const { partOf, joinParts } = require('./archive_check.js');
    const many = real.slice(0, 3000), part = partOf(many, 2), part2 = partOf(many.slice().reverse(), 2);
    eq([...new Set(many.map((x) => x.id))].filter((id) => !part.has(id)), [], 'split: every item in a part');
    ok([...part].every(([id, i]) => part2.get(id) === i), 'split: the same whatever order the files come in');
    const load = [0, 1].map((i) => many.filter((x) => part.get(x.id) === i).length + [...part.values()].filter((v) => v === i).length);
    const biggest = Math.max(...[...new Set(many.map((x) => x.id))].map((id) => many.filter((x) => x.id === id).length + 1));
    ok(Math.abs(load[0] - load[1]) <= biggest, `split: the parts' requests within one item's of each other (${load.join(' and ')})`);
    const opts = { fetch: fakeArchive().fetch, sleep: async () => {}, delay: 0, approvals: { approved: 'kept for the test' } };
    const whole = await checkAll(files, opts), halves = partOf(files, 2), parts = [];
    for (const i of [0, 1]) { const p = await checkAll(files.filter((x) => halves.get(x.id) === i), { ...opts, fetch: fakeArchive().fetch }); parts.push({ items: p.items, late: p.late, requests: p.requests, minutes: p.minutes, budget: p.budget }); }
    const joined = joinParts(files, parts, opts.approvals), pick = (x) => [x.ok, x.unchecked, x.broken, x.lengthChanged, x.contentChanged, x.problems, x.hash, x.pending.map((y) => y.id).sort().join()];
    eq(pick(joined), pick(whole), 'join: the parts report what one run does');
    const line = (x) => report(x).split('\n')[2]; // "Checked … files in … Archive items: …"
    ok(line(joined) === line(whole) && !report(joined).includes('[object Object]'), `join: the report's count is one run's (${line(joined)})`);
    eq(Object.fromEntries(joined.results.map((r) => [r.key, r.status]).sort()), Object.fromEntries(whole.results.map((r) => [r.key, r.status]).sort()), 'join: every file the same status');
    const lost = joinParts(files, [parts[0], null], opts.approvals), gone = files.filter((x) => halves.get(x.id) === 1);
    ok(gone.length > 0 && gone.every((x) => lost.results.find((r) => r.key === x.key).status === 'unchecked'), "join: a part that didn't finish leaves its files unchecked");
  }

  console.log(fail ? `${fail} FAILURES` : 'ALL ARCHIVE-CHECK TESTS PASSED');
  process.exitCode = fail ? 1 : 0;
})().catch((e) => { console.error(e); process.exitCode = 1; });
