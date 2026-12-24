#!/usr/bin/env node
// SPDX-License-Identifier: MPL-2.0
// Weekly Archive check. Confirms that every file the stations play still exists on the
// Internet Archive, still downloads, hasn't turned stream-only, still has the length the
// catalog expects, and is still the file that was measured: the Archive's SHA-1 for it against
// the one kept when it was measured (catalog/measurements.json), or, for a file measured before
// those were kept, its size (audit S7). It only reports: nothing in the catalog changes.
//
//   node tools/archive_check.js [--items id1,id2] [--limit N] [--concurrency 6] [--delay 250] [--budget 50]
//
// Needs dist/catalog.json (python3 tools/build.py first) and network access to archive.org.
// Writes dist/archive-check.json and dist/archive-check.md. Exit code 0 when the check ran,
// whatever it found; 2 when too much of the Archive couldn't be reached to trust the result.
//
// Per item: one request to the metadata API (does the item exist, is it stream-only, is each
// file still listed, private, how long, its size and SHA-1). Per file: one HEAD request on the download URL,
// the one the radio plays, following the Archive's redirect to the server that holds it.
//
// Several items at once (--concurrency), but the requests of all of them together start at most one per --delay ms,
// four a second by default, so the Archive sees the same few a second however many wait on slow replies (audit P3).
// After --budget minutes no new item starts, so the measuring and drafting after it still fit in the job's 90: what
// is left is listed as couldn't check, and the report says how many files weren't reached, and what to do if that keeps
// happening.
'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.resolve(__dirname, '..');
const UA = 'NeedleAndDial-ArchiveCheck/1.0 (+https://github.com/mattforney/needle-and-dial)';
const APPROVALS = 'catalog/review/stream-only.json';
const UNHEALTHY = 0.25; // more than this share unchecked: the run can't be trusted

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// The Archive gives lengths as seconds ("1758.29") or clock time ("06:21", "1:02:03").
function seconds(v) {
  if (v == null || v === '') return null;
  const s = String(v).trim();
  if (s.includes(':')) { const n = s.split(':').reduce((a, p) => a * 60 + parseFloat(p), 0); return Number.isFinite(n) ? n : null; }
  const n = parseFloat(s);
  return Number.isFinite(n) ? n : null;
}
const clock = (sec) => { const s = Math.round(sec), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, r = String(s % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${r}` : `${m}:${r}`; };
const lengthOff = (meta, cat) => Math.abs(meta - cat) > Math.max(3, cat * 0.02);

// Every distinct file in the catalog, with who plays it and where it is listed.
function loadCatalog(root = ROOT) {
  const api = require(path.join(root, 'src/engine.js')); // the page's schedule engine (audit M2)
  const CAT = JSON.parse(fs.readFileSync(path.join(root, 'dist/catalog.json'), 'utf8'));
  const P = api.parseCatalog(CAT);
  const files = new Map(), seen = new Set();
  const walk = (o, pool, series) => {
    if (!o || typeof o !== 'object' || seen.has(o)) return;
    seen.add(o);
    if (Array.isArray(o)) { o.forEach((x) => walk(x, pool, series)); return; }
    if (typeof o.series === 'string') series = o.series;
    if (typeof o.id === 'string' && typeof o.f === 'string') {
      const key = o.id + '/' + o.f;
      if (!files.has(key)) files.set(key, { key, id: o.id, f: o.f, d: o.d, t: o.t || o.f, a: o.a || series || '', pool, stations: new Set(), url: api.ia(o.id, o.f) });
    }
    for (const v of Object.values(o)) walk(v, pool, series);
  };
  for (const [pool, v] of Object.entries(P)) walk(v, pool, '');
  // Who plays what: five weeks of every station's schedule, this one (ND_NOW for a test) and the four from the
  // catalog's, which is next week's. They were the first four weeks (23 Nov to 20 Dec 2026), which in the week of 7 Dec
  // left Christmas Day's poems on no station.
  const byPool = {}, k0 = api.weekAt((process.env.ND_NOW ? Date.parse(process.env.ND_NOW) : Date.now()) / 1000);
  for (const S of api.STATIONS) for (let w = k0; w < k0 + 5; w++) for (const g of api.buildStation(S, w, P)) {
    const x = g.f && files.get(g.id + '/' + g.f);
    if (!x) continue;
    x.stations.add(S.call); (byPool[x.pool] = byPool[x.pool] || new Set()).add(S.call);
    if (!x.a && g.a) x.a = g.a;
  }
  // A pool none of the five weeks plays, that a station names as its own: that station's (the Gramophone's Sunday-hour
  // records, which every week carries and only the weeks of the program blocks play).
  for (const S of api.STATIONS) for (const k of ['songs', 'blockSongs']) if (S[k] && !byPool[S[k]]) byPool[S[k]] = new Set([S.call]);
  for (const x of files.values()) if (!x.stations.size && byPool[x.pool]) x.stations = new Set(byPool[x.pool]);
  const sources = fs.readdirSync(path.join(root, 'catalog')).filter((n) => n.endsWith('.json')).map((n) => [n, fs.readFileSync(path.join(root, 'catalog', n), 'utf8')]);
  // An identifier sits in a catalog as a JSON string of its own or at the start of a '|'-separated entry.
  for (const x of files.values()) { const hit = sources.find(([, text]) => text.includes(`"${x.id}"`) || text.includes(`"${x.id}|`)); x.catalog = hit ? 'catalog/' + hit[0] : ''; }
  return [...files.values()];
}

// What was measured of each file (catalog/measurements.json): its SHA-1, kept since audit S7, and its size.
function loadMeasured(root = ROOT) {
  const p = path.join(root, 'catalog/measurements.json');
  if (!fs.existsSync(p)) return new Map();
  return new Map(JSON.parse(fs.readFileSync(p, 'utf8')).files.filter((x) => !x.error).map((x) => [x.id + '/' + x.f, { sha1: x.sha1 || '', bytes: x.bytes || 0 }]));
}

// One request start at a time, at most one per o.delay ms across every worker (audit P3). hold(ms) keeps them all
// back, for an Archive that says it is busy (429 or 503) rather than only the worker that heard it: a worker that
// wakes for its turn looks again, so one that was waiting when the hold came waits it out too. It counts a sleep as
// having lasted as long as it asked, so a test's instant sleep can't leave it spinning on the real clock.
function pacer(o) {
  let next = 0;
  const turn = async () => {
    let t = o.now();
    while (t < next) { const until = next; await o.sleep(until - t); t = Math.max(o.now(), until); }
    next = t + o.delay;
  };
  turn.hold = (ms) => { next = Math.max(next, o.now() + ms); };
  return turn;
}

// GET or HEAD with retries for the Archive's transient failures (timeouts, 429, 5xx).
// Returns the Response, or { transient: true, why } after the last try.
async function request(url, method, o) {
  let why = '', wait = 0, busy = false;
  for (let i = 0; i < o.tries; i++) {
    if (i) { const ms = wait || o.backoff[Math.min(i - 1, o.backoff.length - 1)]; if (busy && o.turn) o.turn.hold(ms); await o.sleep(ms); }
    wait = 0; busy = false;
    if (o.turn) await o.turn();
    o.requests = (o.requests || 0) + 1;
    try {
      const r = await o.fetch(url, { method, redirect: 'follow', headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(o.timeout) });
      if (r.status === 429 || r.status >= 500) { why = 'HTTP ' + r.status; busy = r.status === 429 || r.status === 503; const ra = +(r.headers.get('retry-after') || 0); if (ra > 0) wait = Math.min(ra, 120) * 1000; continue; }
      return r;
    } catch (e) { why = e && e.name === 'TimeoutError' ? 'timed out' : String((e && e.cause && e.cause.code) || (e && e.message) || e); }
  }
  return { transient: true, why };
}

// One item: its metadata, then a download probe for each of its files the catalog uses.
async function checkItem(id, files, o) {
  const out = { id, restricted: false, results: [] };
  const res = (x, status, note, now) => out.results.push({ key: x.key, status, note, ...now });
  const r = await request('https://archive.org/metadata/' + encodeURIComponent(id), 'GET', o);
  if (r.transient) { files.forEach((x) => res(x, 'unchecked', 'metadata: ' + r.why)); return out; }
  let meta = null;
  try { meta = r.ok ? await r.json() : null; } catch (e) { meta = null; }
  if (!r.ok) { files.forEach((x) => res(x, 'failed', `metadata: HTTP ${r.status}`)); return out; }
  if (!meta || !meta.metadata || !Array.isArray(meta.files)) { files.forEach((x) => res(x, 'gone', meta && meta.is_dark ? 'item withdrawn (dark)' : 'item no longer exists')); return out; }
  out.restricted = String(meta.metadata['access-restricted-item']).toLowerCase() === 'true';
  out.title = String(meta.metadata.title || '');
  const byName = new Map(meta.files.map((m) => [String(m.name).normalize('NFC'), m]));
  for (const x of files) {
    const m = byName.get(x.f.normalize('NFC'));
    if (!m) { res(x, 'missing', 'file no longer in the item'); continue; }
    if (String(m.private).toLowerCase() === 'true') { res(x, 'refused', 'file is private'); continue; }
    const h = await request(x.url, 'HEAD', o);
    if (h.transient) { res(x, 'unchecked', 'download: ' + h.why); continue; }
    if (h.status === 403 || h.status === 401) { res(x, 'refused', `download refused (HTTP ${h.status})`); continue; }
    if (h.status === 404 || h.status === 410) { res(x, 'missing', `download not found (HTTP ${h.status})`); continue; }
    if (!h.ok) { res(x, 'failed', `download: HTTP ${h.status}`); continue; }
    const len = seconds(m.length), now = { sha1: String(m.sha1 || ''), size: +m.size || 0 }, was = o.measured && o.measured.get(x.key);
    if (len != null && x.d && lengthOff(len, x.d)) { res(x, 'length', `${clock(len)} on the Archive, ${clock(x.d)} in the catalog`, now); continue; }
    // A file swapped for another of the same length (audit S7): its SHA-1 isn't the measured one's, or, measured
    // before SHA-1s were kept, its size isn't the measured size.
    if (was && was.sha1 && now.sha1 && now.sha1 !== was.sha1) { res(x, 'changed', `SHA-1 ${now.sha1.slice(0, 10)}…, ${was.sha1.slice(0, 10)}… when measured`, now); continue; }
    if (was && !was.sha1 && was.bytes && now.size && now.size !== was.bytes) { res(x, 'changed', `${now.size.toLocaleString('en-US')} bytes, ${was.bytes.toLocaleString('en-US')} when measured`, now); continue; }
    res(x, 'ok', '', now);
  }
  return out;
}

async function checkAll(files, opts = {}) {
  const o = { fetch: globalThis.fetch, sleep, now: Date.now, concurrency: 6, delay: 250, budget: 50, tries: 3, backoff: [5000, 20000], timeout: 30000, ...opts };
  o.turn = pacer(o);
  o.requests = 0;
  const byItem = new Map();
  for (const x of files) { if (!byItem.has(x.id)) byItem.set(x.id, []); byItem.get(x.id).push(x); }
  // The biggest items first (a Mission Control tape box holds hundreds of files), so none runs on alone at the end.
  const ids = [...byItem.keys()].sort((p, q) => byItem.get(q).length - byItem.get(p).length), items = [];
  const t0 = o.now(), stop = t0 + o.budget * 60000;
  let next = 0;
  const worker = async () => { while (next < ids.length && o.now() < stop) { const id = ids[next++]; items.push(await checkItem(id, byItem.get(id), o)); if (o.progress) o.progress(items.length, ids.length); } };
  await Promise.all(Array.from({ length: Math.min(o.concurrency, ids.length) }, worker));
  // Out of time: the items no worker reached are listed as couldn't check, so the run reports what it found instead of
  // being cut off at the job's limit with nothing (audit P3).
  const late = ids.slice(next);
  for (const id of late) items.push({ id, restricted: false, results: byItem.get(id).map((x) => ({ key: x.key, status: 'unchecked', note: 'out of time' })) });
  const s = summarize(files, items, o.approvals || {});
  return Object.assign(s, { items, late: late.reduce((n, id) => n + byItem.get(id).length, 0), requests: o.requests, minutes: (o.now() - t0) / 60000, budget: o.budget });
}

// The check split across machines (audit P3; Matt's call of 6 Dec 2026, when 10,286 files outran one machine's 50
// minutes by 737): part i of n takes its share of the Archive items, the biggest first, each to the part with the
// fewest requests so far (an item's files and its metadata), so the parts take about as long, and every machine works
// out the same split from the same catalog. Each part keeps the check's own pace, so n parts ask the Archive n times as
// fast between them, and all wait when it says it's busy.
function partOf(files, n) {
  const by = new Map();
  for (const x of files) by.set(x.id, (by.get(x.id) || 0) + 1);
  const ids = [...by.keys()].sort((p, q) => by.get(q) - by.get(p) || (p < q ? -1 : p > q ? 1 : 0)), load = Array(n).fill(0), part = new Map();
  for (const id of ids) {
    let i = 0;
    for (let j = 1; j < n; j++) if (load[j] < load[i]) i = j;
    part.set(id, i);
    load[i] += by.get(id) + 1;
  }
  return part;
}
// The parts' items as one check's: what each part found (its items, as checkAll returned them), and for a part that
// didn't finish (null), each of its files couldn't be checked.
function joinParts(files, parts, approvals = {}) {
  const part = partOf(files, parts.length), items = [];
  let late = 0, requests = 0, minutes = 0, budget = 0;
  parts.forEach((p, i) => {
    if (p) { items.push(...p.items); late += p.late; requests += p.requests; minutes = Math.max(minutes, p.minutes); budget = p.budget; return; }
    const mine = new Map();
    for (const x of files) if (part.get(x.id) === i) { if (!mine.has(x.id)) mine.set(x.id, []); mine.get(x.id).push(x); }
    for (const [id, fs] of mine) items.push({ id, restricted: false, results: fs.map((x) => ({ key: x.key, status: 'unchecked', note: `part ${i + 1} of ${parts.length} didn't finish` })) });
  });
  return Object.assign(summarize(files, items, approvals), { items, late, requests, minutes, budget, parts: parts.length });
}

const PROBLEM = new Set(['gone', 'missing', 'refused', 'failed', 'length', 'changed']);
// More files changed since they were measured than this, in one week, is the Archive re-making files (a collection
// derived again), not someone swapping them: they stay on the air, measured again, rather than all held at once.
// The measured sizes matched the Archive's for all 4,337 files the surveys had recorded (3 Dec), so a mismatch is real.
const holdLimit = (files) => Math.max(25, Math.round(files * 0.01));
function summarize(files, items, approvals) {
  const fileByKey = new Map(files.map((x) => [x.key, x]));
  const results = items.flatMap((it) => it.results.map((r) => ({ ...r, file: fileByKey.get(r.key) })));
  const count = (s) => results.filter((r) => r.status === s).length;
  const streamOnly = items.filter((it) => it.restricted).map((it) => ({ id: it.id, title: it.title || it.id, approved: approvals[it.id] || '', files: files.filter((x) => x.id === it.id) }));
  const pending = streamOnly.filter((s) => !s.approved);
  const problems = results.filter((r) => PROBLEM.has(r.status)), holdChanged = count('changed') <= holdLimit(files.length);
  const keys = [...problems.map((r) => r.status + ' ' + r.key), ...pending.map((s) => 'stream-only ' + s.id)].sort();
  return {
    files: files.length, items: items.length, ok: count('ok'), unchecked: count('unchecked'),
    broken: problems.filter((r) => r.status !== 'length' && r.status !== 'changed').length, lengthChanged: count('length'), contentChanged: count('changed'), holdChanged,
    problems: problems.length + pending.length,
    hash: crypto.createHash('sha1').update(keys.join('\n')).digest('hex').slice(0, 12),
    results, streamOnly, pending,
  };
}

// ---- report
const esc = (s) => String(s).replace(/\|/g, '\\|').replace(/</g, '&lt;').replace(/\n/g, ' ');
const who = (x) => { const s = [...x.stations].sort(); return s.length > 3 ? `${s.length} stations` : s.join(', ') || x.pool; };
const label = (x) => esc(x.a && !x.t.startsWith(x.a) ? `${x.a}: ${x.t}` : x.t);
const link = (x) => `[${esc(x.f.split('/').pop())}](https://archive.org/details/${encodeURIComponent(x.id)})`;
const plural = (n, one, many = one + 's') => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
function table(rows, head, cells, cap = 60) {
  const sorted = rows.slice().sort((p, q) => who(p.file).localeCompare(who(q.file)) || label(p.file).localeCompare(label(q.file)));
  const lines = [`| ${head.join(' | ')} |`, `|${head.map(() => '---').join('|')}|`, ...sorted.slice(0, cap).map((r) => `| ${cells(r).join(' | ')} |`)];
  if (sorted.length > cap) lines.push('', `…and ${sorted.length - cap} more; the run's log lists every one.`);
  return lines.join('\n');
}
function report(s, when = new Date(), run = '') {
  const day = when.toLocaleDateString('en-US', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'America/New_York' }); // the schedule's time zone (audit C4)
  const out = [`## Archive check, ${day}`, ''];
  const parts = [`${s.ok.toLocaleString('en-US')} fine`];
  if (s.broken) parts.push(`${s.broken} ${s.broken === 1 ? 'needs' : 'need'} fixing`);
  if (s.lengthChanged) parts.push(`${s.lengthChanged} changed length`);
  if (s.contentChanged) parts.push(`${s.contentChanged} changed since measured`);
  if (s.unchecked) parts.push(`${s.unchecked} couldn't be checked`);
  // How many items: summarize's count, which checkAll and joinParts replace with the items themselves (the parts' files
  // carry them to the join), so count those. Printed as they were, an array of 3,557 read "[object Object]" 3,557
  // times: 57 KB of the issue's 65,536 characters (12 Dec 2026).
  const items = Array.isArray(s.items) ? s.items.length : s.items;
  out.push(`Checked ${plural(s.files, 'file')} in ${plural(items, 'Archive item')}: ${parts.join(', ')}.` + (s.pending.length ? ` ${plural(s.pending.length, 'item needs', 'items need')} your stream-only review.` : ''));
  const broken = s.results.filter((r) => PROBLEM.has(r.status) && r.status !== 'length' && r.status !== 'changed');
  if (broken.length) out.push('', '### Needs fixing', '', 'The radio fills these slots with the interval signal and a "technical difficulties" notice. Replace or remove each entry in the catalog file named.', '',
    table(broken, ['Station', 'Title', 'File', 'Problem', 'Catalog'], (r) => [who(r.file), label(r.file), link(r.file), r.note, '`' + r.file.catalog + '`']));
  const len = s.results.filter((r) => r.status === 'length');
  if (len.length) out.push('', '### Length changed', '', "The schedule uses the catalog's length, so these end early (the interval signal fills the rest) or get cut off. Update the length in the catalog, or check the new file.", '',
    table(len, ['Station', 'Title', 'File', 'Lengths'], (r) => [who(r.file), label(r.file), link(r.file), r.note]));
  const changed = s.results.filter((r) => r.status === 'changed');
  if (changed.length) out.push('', '### Changed since it was measured', '', "The Archive's copy of each of these isn't the file that was measured: its SHA-1 (or, for one measured before SHA-1s were kept, its size) is different, so it may not be what was screened. "
    + (s.holdChanged ? "Each is held off next week's schedule and measured again, and comes back the week after unless you hold it: listen first, and if it isn't what it should be, add it to `catalog/review/held.json`."
      : `That's more than the ${holdLimit(s.files)} the check holds at once, which looks like the Archive making the files again rather than anyone swapping them, so they stay on the air and are measured again. Listen to a few, and hold any that isn't what it should be in \`catalog/review/held.json\`.`), '',
    table(changed, ['Station', 'Title', 'File', 'What changed'], (r) => [who(r.file), label(r.file), link(r.file), r.note]));
  if (s.pending.length) out.push('', '### Stream-only, waiting for your review', '', `The Archive streams these items but offers no download. To keep one, add its identifier to \`${APPROVALS}\` with a one-line reason; otherwise replace it.`, '',
    ['| Station | Item | Files |', '|---|---|---|', ...s.pending.map((p) => `| ${who({ stations: new Set(p.files.flatMap((x) => [...x.stations])), pool: p.files[0].pool })} | [${esc(p.title)}](https://archive.org/details/${encodeURIComponent(p.id)}) | ${p.files.length} |`)].join('\n'));
  const approved = s.streamOnly.filter((x) => x.approved);
  if (approved.length) out.push('', `Stream-only items you approved: ${approved.map((x) => `\`${x.id}\``).join(', ')}.`);
  const unchecked = s.results.filter((r) => r.status === 'unchecked');
  if (unchecked.length) out.push('', "### Couldn't check this week", '', 'Archive errors or timeouts, not necessarily broken files. They are checked again next week.', '',
    table(unchecked, ['Station', 'Title', 'File', 'Error'], (r) => [who(r.file), label(r.file), link(r.file), esc(r.note)], 20));
  // Out of time. The check has been split across machines since 6 Dec (audit P3), so the advice is another part, not
  // a split; and a slow week at the Archive runs it out of time as surely as a bigger catalog does (19 Dec 2026: 1,411
  // files not reached, the catalog no bigger than the week before's, which finished in 33 minutes).
  const machines = (s.parts || 1) > 1 ? `the ${s.parts} machines it's split across` : 'the one machine it runs on';
  if (s.late) out.push('', `**Out of time.** ${(s.parts || 1) > 1 ? `Each of the check's ${s.parts} parts` : 'The check'} starts no new item after ${s.budget} minutes, so the measuring and drafting after it fit in the run, and ${plural(s.late, 'file')} weren't reached: they are among those it couldn't check, and a run started by hand with their Archive identifiers checks them now. A slow week at the Archive does this; if it happens week after week, the catalog has outgrown ${machines}: give the check another part (the check-part job's matrix in \`.github/workflows/archive-check.yml\`, and its \`--part\` and \`--join\`; \`docs/runbook.md\`).`);
  if (!s.problems && !s.unchecked) out.push('', 'Every file is where the catalog expects it.');
  const pace = s.requests ? ` · ${plural(s.requests, 'request')} in ${plural(Math.max(1, Math.round(s.minutes)), 'minute')}` : '';
  out.push('', `<sub>Weekly Archive check${pace}${run ? ` · [run log](${run})` : ''}</sub>`, `<!-- archive-check:${s.hash} -->`);
  return out.join('\n');
}

function args(argv) {
  const a = { items: '', limit: 0, concurrency: 6, delay: 250, budget: 50, part: '', join: 0 };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i].replace(/^--/, ''), v = argv[i + 1];
    if (k in a) { a[k] = typeof a[k] === 'number' ? +v : String(v || ''); i++; }
  }
  return a;
}

async function main() {
  const a = args(process.argv.slice(2));
  let files = loadCatalog();
  const only = a.items.split(',').map((x) => x.trim()).filter(Boolean);
  if (only.length) files = files.filter((x) => only.includes(x.id));
  if (a.limit) { const keep = new Set([...new Set(files.map((x) => x.id))].slice(0, a.limit)); files = files.filter((x) => keep.has(x.id)); }
  if (!files.length) throw new Error('nothing to check');
  let approvals = {};
  try { approvals = JSON.parse(fs.readFileSync(path.join(ROOT, APPROVALS), 'utf8')); } catch (e) {}
  const t0 = Date.now(), opts = { concurrency: a.concurrency, delay: a.delay, budget: a.budget, approvals, measured: loadMeasured(), progress: (n, of) => { if (n % 20 === 0 || n === of) console.log(`  ${n}/${of} items`); } };
  fs.mkdirSync(path.join(ROOT, 'dist'), { recursive: true });
  // --part i/n: this machine's share, written for the join (dist/archive-check-part-i.json) and nothing else.
  if (a.part) {
    const [i, n] = a.part.split('/').map(Number);
    if (!(n > 1 && i >= 0 && i < n)) throw new Error(`--part wants i/n, as 0/2: ${a.part}`);
    const part = partOf(files, n), mine = files.filter((x) => part.get(x.id) === i);
    console.log(`Part ${i + 1} of ${n}: checking ${mine.length} of ${files.length} files, in ${new Set(mine.map((x) => x.id)).size} Archive items…`);
    const p = await checkAll(mine, opts);
    fs.writeFileSync(path.join(ROOT, `dist/archive-check-part-${i}.json`), JSON.stringify({ part: i, of: n, items: p.items, late: p.late, requests: p.requests, minutes: p.minutes, budget: p.budget }));
    console.log(`Part ${i + 1} of ${n} done in ${Math.round((Date.now() - t0) / 1000)} s, ${p.requests} requests: ${p.ok} ok, ${p.unchecked} unchecked${p.late ? ` (${p.late} out of time)` : ''}.`);
    return;
  }
  // --join n: the parts' findings as one check's, a part whose file isn't there as couldn't check.
  let s;
  if (a.join) {
    const parts = Array.from({ length: a.join }, (_, i) => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, `dist/archive-check-part-${i}.json`), 'utf8')); } catch (e) { console.log(`part ${i + 1} of ${a.join}: no results (${e.code || e.message})`); return null; } });
    console.log(`Joining ${parts.filter(Boolean).length} of ${a.join} parts: ${files.length} files in ${new Set(files.map((x) => x.id)).size} Archive items`);
    s = joinParts(files, parts, approvals);
  } else {
    console.log(`Checking ${files.length} files in ${new Set(files.map((x) => x.id)).size} Archive items…`);
    s = await checkAll(files, opts);
  }
  const env = process.env, run = env.GITHUB_RUN_ID ? `${env.GITHUB_SERVER_URL}/${env.GITHUB_REPOSITORY}/actions/runs/${env.GITHUB_RUN_ID}` : '';
  const md = report(s, new Date(), run);
  fs.writeFileSync(path.join(ROOT, 'dist/archive-check.md'), md + '\n');
  const found = Object.fromEntries(Object.entries(s).filter(([k]) => k !== 'items')); // the raw items stay out: the results carry what they found
  fs.writeFileSync(path.join(ROOT, 'dist/archive-check.json'), JSON.stringify({ ...found, results: s.results.map((r) => ({ status: r.status, note: r.note, id: r.file.id, f: r.file.f, stations: [...r.file.stations], catalog: r.file.catalog, ...(r.sha1 ? { sha1: r.sha1, size: r.size } : {}) })), streamOnly: s.streamOnly.map((x) => ({ id: x.id, approved: x.approved, files: x.files.length })), pending: s.pending.map((x) => x.id) }, null, 1));
  for (const r of s.results) if (r.status !== 'ok') console.log(`  ${r.status.padEnd(9)} ${r.file.id}/${r.file.f}: ${r.note}`);
  console.log(`Done in ${a.join ? `${Math.round(s.minutes * 60)} s on the slowest of ${a.join} machines` : `${Math.round((Date.now() - t0) / 1000)} s`}, ${s.requests} requests: ${s.ok} ok, ${s.broken} broken, ${s.lengthChanged} length changed, ${s.contentChanged} changed since measured, ${s.pending.length} stream-only to review, ${s.unchecked} unchecked${s.late ? ` (${s.late} out of time)` : ''}.`);
  const title = s.problems ? `Archive check: ${plural(s.problems, 'thing', 'things')} to look at` : 'Archive check: all clear';
  if (env.GITHUB_OUTPUT) fs.appendFileSync(env.GITHUB_OUTPUT, `problems=${s.problems}\nhash=${s.hash}\nfiles=${s.files.toLocaleString('en-US')}\ntitle=${title}\n`);
  if (env.GITHUB_STEP_SUMMARY) fs.appendFileSync(env.GITHUB_STEP_SUMMARY, md + '\n');
  if (s.unchecked > s.files * UNHEALTHY) { console.error(`${s.unchecked} of ${s.files} files couldn't be checked; ${s.late > s.files * UNHEALTHY / 2 ? `${s.late} for want of time: give the check another part (archive-check.yml, check-part; audit P3)` : 'the Archive may be down'}. Not reporting.`); process.exitCode = 2; }
}

module.exports = { seconds, lengthOff, loadCatalog, loadMeasured, checkItem, checkAll, summarize, report, holdLimit, partOf, joinParts, UA };
if (require.main === module) main().catch((e) => { console.error(e); process.exitCode = 1; });
