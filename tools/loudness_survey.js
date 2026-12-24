// SPDX-License-Identifier: MPL-2.0
// Loudness survey: how loud each sampled catalog file is (EBU R128) and how much quiet sits at each
// end, to scope level matching and trims before building them (roadmap: "Loudness and trims").
//
//   node tools/loudness_survey.js pick              writes research/loudness/sample.json (needs dist/catalog.json)
//   node tools/loudness_survey.js pick all [OUT]    every file in the catalog (default research/loudness/all.json)
//   node tools/loudness_survey.js selftest          measures synthetic files whose answers are known
//   node tools/loudness_survey.js measure LIST OUT [--max N] [--retry-errors] [--redo-from CHECK.json] [--redo-tapes] [--shard i/n]
//   node tools/loudness_survey.js merge OUT PART...  joins shards' results into OUT
//       downloads each listed file once, one at a time, and measures it; files already in OUT are skipped,
//       so it resumes. --retry-errors measures again the ones that failed; --redo-from, the ones an Archive
//       check (dist/archive-check.json) found changed in length or since they were measured; --redo-tapes, tapes
//       measured by an earlier rule (TAPE_V). OUT is rewritten only if something changed. Each record keeps the
//       SHA-1 of the file it measured, which the weekly check compares with the Archive's (audit S7); a record from
//       before takes the Archive's, from the check named by --redo-from, if the size still matches.
//   node tools/loudness_survey.js plan LIST OUT [--retry-errors] [--redo-tapes]
//       says what measure would measure, and on how many machines; for the measuring workflow (measure.yml)
//   node tools/loudness_survey.js report OUT        prints a summary by pool, as Markdown
//
// archive.org can't be reached from every machine, so the weekly Archive check workflow runs measure on
// GitHub's servers, into catalog/measurements.json. Needs ffmpeg (with libmp3lame for the self-test).
//
// Every measurement is of the audio as the page plays it: through a 20 Hz high-pass (second order,
// Butterworth, as the page's), which takes out any DC offset or rumble below hearing. Without it, a
// recording sitting off zero shows peaks it doesn't play and no silence at its ends (hp: 20 in a record).
// Per file: integrated loudness (LUFS), loudness range (LU) and true peak (dBTP) from ffmpeg's ebur128
// filter; then, from the audio in 100 ms blocks (48 kHz, full bandwidth; the average power of its one or
// two channels as RMS in dBFS, so a full-scale sine is -3 dB), the quiet stretch at each end, two ways:
//   silent: blocks below -50 dBFS (digital silence, quiet tape hiss)
//   quiet:  blocks more than 25 dB below the file's program level (the median of its blocks above
//           -50 dBFS), or silent, whichever threshold is higher; this also catches needle noise and
//           room tone well above -50 dBFS
// A stretch ends where at least 3 of 5 blocks in a row are louder, so a lone click doesn't end it.
// Also the longest silent stretch between the two ends (dead air in the middle).
'use strict';
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawn, execFileSync } = require('child_process');
const { Readable } = require('stream');
const { pipeline } = require('stream/promises');

const ROOT = path.join(__dirname, '..');
const RATE = 48000, HP = 20;
const SILENT = -50, QUIET = 25;
const UA = 'needle-and-dial loudness survey (+https://github.com/mattforney/needle-and-dial)';
const ia = (id, file) => 'https://archive.org/download/' + encodeURIComponent(id) + '/' + file.split('/').map(encodeURIComponent).join('/');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const r1 = (x) => (x == null || !isFinite(x) ? null : Math.round(x * 10) / 10);

// ---- one file
function probe(file) {
  const s = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=codec_name,channels,sample_rate,bit_rate', '-of', 'json', file]).toString()).streams[0] || {};
  return { codec: s.codec_name || null, channels: +s.channels || null, rate: +s.sample_rate || null, kbps: s.bit_rate ? Math.round(s.bit_rate / 1000) : null };
}
// opt.hp: a file the page plays through its hum filter (a fourth-order high-pass at that many Hz, as two
// biquads) is measured through the same filter. opt.cm: a long recording the schedule may stop for a station
// break, whose pauses in the talk are listed (pauses()).
function measure(file, opt = {}) {
  return new Promise((resolve, reject) => {
    const info = probe(file), CH = info.channels === 1 ? 1 : 2, BLOCK = (RATE / 10) * CH; // mono stays mono: ffmpeg's upmix would lower each channel 3 dB
    const hp = opt.hp > HP ? opt.hp : HP, filt = hp > HP ? `highpass=f=${hp}:poles=2:width_type=q:width=0.5412,highpass=f=${hp}:poles=2:width_type=q:width=1.3066` : `highpass=f=${HP}:poles=2`;
    const ff = spawn('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-filter_complex', `[0:a:0]${filt},asplit=2[a][b];[a]ebur128=peak=true:framelog=quiet[x]`,
      '-map', '[x]', '-f', 'null', '-', '-map', '[b]', '-ac', String(CH), '-ar', String(RATE), '-f', 's16le', 'pipe:1'], { stdio: ['ignore', 'pipe', 'pipe'] });
    const ms = []; let acc = 0, n = 0, carry = null, err = '';
    ff.stdout.on('data', (buf) => {
      if (carry) { buf = Buffer.concat([carry, buf]); carry = null; }
      const even = buf.length & ~1;
      if (even < buf.length) carry = buf.subarray(even);
      for (let i = 0; i < even; i += 2) { const s = buf.readInt16LE(i); acc += s * s; if (++n === BLOCK) { ms.push(acc / BLOCK); acc = 0; n = 0; } }
    });
    ff.stderr.on('data', (d) => { err += d; if (err.length > 2e6) err = err.slice(-2e5); });
    ff.on('error', reject);
    ff.on('close', (code) => {
      const at = err.lastIndexOf('Summary:');
      if (code !== 0 || at < 0) return reject(new Error('ffmpeg: ' + err.trim().split('\n').slice(-2).join(' ').slice(0, 300)));
      if (n >= BLOCK / 2) ms.push(acc / n);
      const sum = err.slice(at), num = (re) => { const m = re.exec(sum); return m && m[1] !== '-inf' ? +m[1] : null; };
      const db = ms.map((x) => (x > 0 ? 10 * Math.log10(x / 32768 / 32768) : -120));
      const e = ends(db), gp = opt.cm === 'grid' ? gaps(db, e.prog) : null;
      resolve(Object.assign(info, { I: num(/\bI:\s+(-inf|-?[\d.]+) LUFS/), LRA: num(/\bLRA:\s+(-inf|-?[\d.]+) LU\b/), TP: num(/\bPeak:\s+(-inf|-?[\d.]+) dBFS/) }, e, { hp }, opt.cm ? { pz: pauses(db, opt.cm, gp) } : {}, gp ? { gaps: gp, tv: TAPE_V } : {}));
    });
  });
}

// Dead air in a long recording (Mission Control's tapes, where the feed goes quiet for minutes at a time):
// stretches of at least GAP_MIN seconds in which every 100 ms block is quiet, as quiet is at the ends below
// (QUIET dB under the file's program level, never stricter than silent). A click of up to 0.2 s inside one
// doesn't end it. [start, end] in seconds into the file.
const GAP_MIN = 5;
function gaps(db, prog) {
  const th = prog == null ? SILENT : Math.max(SILENT, prog - QUIET), out = [];
  for (let i = 0; i < db.length; ) {
    if (db[i] > th) { i++; continue; }
    let j = i, last = i;
    while (j < db.length) {
      if (db[j] <= th) { last = ++j; continue; }
      if (j - last < 2) { j++; continue; }
      break;
    }
    if (last - i >= GAP_MIN * 10) out.push([r1(i / 10), r1(last / 10)]);
    i = Math.max(last, i + 1);
  }
  return out;
}

// Quiet at each end of a file, from its 100 ms block levels in dBFS.
function ends(db) {
  const dur = db.length / 10, loud = db.filter((x) => x > SILENT).sort((a, b) => a - b);
  const prog = loud.length ? loud[Math.floor(loud.length / 2)] : null;
  const span = (th) => {
    const on = db.map((x) => x > th), count = (i, j) => { let k = 0; for (let x = Math.max(0, i); x < Math.min(on.length, j); x++) k += on[x]; return k; };
    let a = 0; while (a < on.length && !(on[a] && count(a, a + 5) >= 3)) a++;
    let b = on.length - 1; while (b >= 0 && !(on[b] && count(b - 4, b + 1) >= 3)) b--;
    return a > b ? null : [a, b];
  };
  const s = span(SILENT), q = prog == null ? null : span(Math.max(SILENT, prog - QUIET)); // never stricter than silent
  let gap = 0;
  if (s) for (let i = s[0], run = 0; i <= s[1]; i++) { run = db[i] > SILENT ? 0 : run + 1; gap = Math.max(gap, run); }
  // Between its ends, the level of its voice (the 95th percentile of the blocks) and of its floor, the quiet between
  // phrases (the 10th): how far the one stands above the other is how clean a recording is, which chooses among
  // readings of one story (research/library/build.py, Matt's call of 5 Dec).
  const body = s ? db.slice(s[0], s[1] + 1).sort((a, b) => a - b) : [], at = (p) => body[Math.min(body.length - 1, Math.round(p * (body.length - 1)))];
  return {
    dur: r1(dur), prog: r1(prog), voice: body.length ? r1(at(0.95)) : null, floor: body.length ? r1(at(0.1)) : null,
    lead_silent: s ? r1(s[0] / 10) : r1(dur), tail_silent: s ? r1(dur - (s[1] + 1) / 10) : 0,
    lead_quiet: q ? r1(q[0] / 10) : r1(dur), tail_quiet: q ? r1(dur - (q[1] + 1) / 10) : 0,
    gap_silent: r1(gap / 10),
  };
}

// Pauses in the talk, where a station break can stop a long recording (Mission Control's tapes and programs):
// from the 100 ms block levels, the quietest stretches of PAUSE_MIN blocks, 0.4 s (the ones whose loudest block is
// lowest), as the time of each stretch's middle in seconds. The quietest, not those under some threshold: on a
// hissing, talk-dense control-room tape a full second's silence is rare, but there is always a gap between
// sentences somewhere near the hour, and that is where a break should go. 'grid' (a tape, which always starts
// on the hour or half hour) keeps the three quietest within 5.5 minutes of each half hour into the tape as it
// plays, where the tops of the hour fall: the page closes up its long dead air (gaps, below), so the half hours
// are counted on the blocks that play, not the file's. 'spread' (a program, which can start anywhere) keeps the
// quietest in each 90 seconds.
const PAUSE_MIN = 4;
// The closing up of a tape's dead air, as the page does it (CLOSE_MIN, CLOSE_KEEP in src/engine.js;
// tools/test_engine.js checks the two agree): of a stretch longer than CLOSE_MIN only CLOSE_KEEP at each end plays.
// TAPE_V: the rule a tape was measured by, in its record; 2 from 1 Dec 2026, when the grid moved onto the
// blocks that play. --redo-tapes measures again any tape measured by an earlier one.
// Two such stretches with less than CLOSE_RUN of sound between them close up as one (shutOf, as the page's). The
// tapes measured before CLOSE_RUN (1 Dec 2026) have their half hours a little off, by 56 s at most (Apollo 8's
// 008-AAA; 4 tapes over half a minute): the grid's 5.5 minutes either side take that up, so TAPE_V stays.
const CLOSE_MIN = 15, CLOSE_KEEP = 1, CLOSE_RUN = 1, TAPE_V = 2;
function shutOf(gaps) {
  const out = [];
  for (const [a, b] of gaps || []) {
    if (b - a <= CLOSE_MIN) continue;
    const p = out[out.length - 1];
    if (p && a - p[1] < CLOSE_RUN) p[1] = b; else out.push([a, b]);
  }
  return out;
}
function pauses(db, cm, gp) {
  const W = PAUSE_MIN, keep = []; // keep: the blocks that play, in order
  const shut = cm === 'grid' ? shutOf(gp).map(([a, b]) => [Math.round((a + CLOSE_KEEP) * 10), Math.round((b - CLOSE_KEEP) * 10)]) : [];
  for (let i = 0, g = 0; i < db.length; i++) { while (g < shut.length && i >= shut[g][1]) g++; if (!(g < shut.length && i >= shut[g][0])) keep.push(i); }
  const peak = [];
  for (let i = 0; i + W <= keep.length; i++) { let m = -Infinity; for (let k = i; k < i + W; k++) if (db[keep[k]] > m) m = db[keep[k]]; peak.push(m); }
  const quietest = (a, b, count) => {
    const idx = []; for (let i = Math.max(0, a); i < Math.min(peak.length, b); i++) idx.push(i);
    idx.sort((x, y) => peak[x] - peak[y]);
    const got = []; for (const i of idx) { if (got.every((j) => Math.abs(j - i) >= 2 * W)) got.push(i); if (got.length === count) break; }
    return got.map((i) => r1(keep[i + W / 2] / 10)); // the middle of the stretch, in the file
  };
  const out = [], dur = keep.length / 10;
  if (cm === 'grid') for (let k = 1; k * 1800 < dur; k++) out.push(...quietest((k * 1800 - 330) * 10, (k * 1800 + 330) * 10, 3));
  else for (let w = 0; w * 90 < dur; w++) out.push(...quietest(w * 900, (w + 1) * 900, 1));
  return [...new Set(out)].sort((x, y) => x - y);
}

// ---- the sample: about ten files a pool, spread over the pool's Archive items, the same every time
const PER = { ads: 8, g78: 12, poems: 6, chopin: 6, shows: 11, vault: 11 };
function pick(all, dest) {
  const api = require(path.join(ROOT, 'src/engine.js')); // the page's schedule engine (audit M2)
  const CAT = JSON.parse(fs.readFileSync(path.join(ROOT, 'dist/catalog.json'), 'utf8'));
  const P = api.parseCatalog(CAT), rand = api.rng(20261126), files = [], pools = {};
  const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  for (const pool of Object.keys(P).sort()) {
    const seen = new Map(), vis = new Set();
    const walk = (o) => { if (!o || typeof o !== 'object' || vis.has(o)) return; vis.add(o); if (Array.isArray(o)) return o.forEach(walk); if (typeof o.id === 'string' && typeof o.f === 'string' && !seen.has(o.id + '/' + o.f)) seen.set(o.id + '/' + o.f, o); Object.values(o).forEach(walk); };
    walk(P[pool]);
    const byItem = new Map();
    for (const o of [...seen.values()].sort((x, y) => (x.id + '/' + x.f < y.id + '/' + y.f ? -1 : 1))) { if (!byItem.has(o.id)) byItem.set(o.id, []); byItem.get(o.id).push(o); }
    if (all) { // every file, once, under the first pool it appears in
      let n = 0;
      for (const o of [...byItem.values()].flat()) if (!files.some((x) => x.id === o.id && x.f === o.f)) { files.push(Object.assign({ pool, id: o.id, f: o.f, d: o.d, t: o.t || '' }, o.hp ? { hp: o.hp } : {}, o.cm ? { cm: o.cm } : {})); n++; }
      pools[pool] = { files: seen.size, items: byItem.size, listed: n };
      continue;
    }
    const items = shuffle([...byItem.keys()]).map((id) => shuffle(byItem.get(id).slice()));
    const want = Math.min(PER[pool] || 10, seen.size), got = [];
    for (let k = 0; got.length < want; k++) { const list = items[k % items.length]; if (list.length) got.push(list.pop()); }
    for (const o of got) files.push({ pool, id: o.id, f: o.f, d: o.d, t: o.t || '' });
    pools[pool] = { files: seen.size, items: byItem.size, sampled: got.length };
  }
  const out = dest ? path.resolve(dest) : path.join(ROOT, all ? 'research/loudness/all.json' : 'research/loudness/sample.json');
  fs.writeFileSync(out, JSON.stringify({ made: new Date().toISOString().slice(0, 10), seed: 20261126, pools, files }, null, 1) + '\n');
  console.log(`${files.length} files from ${Object.keys(pools).length} pools, ${Math.round(files.reduce((s, x) => s + (x.d || 0), 0) / 3600)} hours of audio → ${path.relative(ROOT, out)}`);
}

// ---- download, one at a time
async function download(url, to) {
  for (let attempt = 1; ; attempt++) {
    try {
      const res = await fetch(url, { headers: { 'user-agent': UA }, redirect: 'follow', signal: AbortSignal.timeout(300000) });
      if (!res.ok) { const e = new Error('HTTP ' + res.status); e.status = res.status; throw e; }
      await pipeline(Readable.fromWeb(res.body), fs.createWriteStream(to));
      return fs.statSync(to).size;
    } catch (e) {
      if (attempt >= 3 || (e.status && e.status < 500 && e.status !== 429)) throw e;
      await sleep(attempt * 15000);
    }
  }
}

// Records to measure again: failed ones (retryErrors), files whose Archive copy changed length (redo, a
// Set of "item/file") and tapes measured by an earlier rule than TAPE_V (tapes, a Set of "item/file": the
// files with pauses on the hour grid). Within one run a file that fails stays failed: no endless retries.
// A failed file that isn't on this run's list (list, a Set of "item/file") keeps its record: the Jukebox and
// 6925 builders leave out a file that failed, so it isn't on the weekly list, and without the record the next
// build would put it back (on 3 Dec the weekly check dropped three, one a Jukebox side that wouldn't play).
// A file the list wants the voice and floor of (vo: Story Hour's, which choose among readings of a story), measured
// before they were kept, is measured again.
function prune(out, { retryErrors, redo, tapes, list, voice } = {}) {
  const before = out.files.length, key = (x) => x.id + '/' + x.f;
  out.files = out.files.filter((x) => !(retryErrors && x.error && (!list || list.has(key(x)))) && !(redo && redo.has(key(x))) && !(tapes && !x.error && (x.tv || 1) < TAPE_V && tapes.has(key(x))) && !(voice && !x.error && x.voice === undefined && voice.has(key(x))));
  return before - out.files.length;
}
const wantsVoice = (sample) => new Set(sample.files.filter((s) => s.vo).map((s) => s.id + '/' + s.f));
const changedLength = (checkPath) => new Set(JSON.parse(fs.readFileSync(checkPath, 'utf8')).results.filter((r) => r.status === 'length' || r.status === 'changed').map((r) => r.id + '/' + r.f));
// The SHA-1 of a downloaded file, read as it streams (a Mission Control tape runs to hundreds of MB).
const sha1Of = (file) => new Promise((ok, no) => { const h = crypto.createHash('sha1'); fs.createReadStream(file).on('data', (d) => h.update(d)).on('end', () => ok(h.digest('hex'))).on('error', no); });
// A record measured before SHA-1s were kept takes the Archive's from the latest check, where the Archive's copy is
// still the size that was measured (the same file, as far as its size tells). Returns how many took one.
function adoptSha1(out, checkPath) {
  const now = new Map(JSON.parse(fs.readFileSync(checkPath, 'utf8')).results.filter((r) => r.status === 'ok' && r.sha1).map((r) => [r.id + '/' + r.f, r]));
  let n = 0;
  for (const x of out.files) { const r = now.get(x.id + '/' + x.f); if (r && !x.sha1 && !x.error && x.bytes && r.size === x.bytes) { x.sha1 = r.sha1; n++; } }
  return n;
}
// A record of measurements as the files keep them (catalog/measurements.json, a shard's part): the record's own
// fields, then each file's on a line of its own (Matt's call, 5 Dec 2026). Pretty-printed, a field a line, it came to
// 23 MB against its 25 MB budget (tools/test_repo.py); so it's 17.6 MB, and a week's change is still a few lines,
// which git keeps as a few KB, where a gzipped file would cost a whole new copy, 3.5 MB, every time it changed.
function dumpRecord(out) {
  const field = ([k, v]) => JSON.stringify(k) + ':' + (k === 'files' ? '[\n' + v.map((x) => JSON.stringify(x)).join(',\n') + '\n]' : JSON.stringify(v));
  return '{' + Object.entries(out).filter(([, v]) => v !== undefined).map(field).join(',') + '}\n';
}
// shard "i/n": of the files still to measure, every nth from the ith, so n machines can share them (merge joins
// their results after).
// What a measuring run would measure, worked out as survey() works it out but measuring nothing (audit M4): the list's
// files OUT holds no record of, once those to measure again are set aside. And how many machines to share them over,
// one for every ten hours of sound and twenty at most: a machine measures many times that in its five and a half
// hours, so a run of a few new files doesn't wait for twenty machines to start.
function plan(samplePath, outPath, { retryErrors = false, redoTapes = false } = {}) {
  const sample = JSON.parse(fs.readFileSync(samplePath, 'utf8')), out = fs.existsSync(outPath) ? JSON.parse(fs.readFileSync(outPath, 'utf8')) : { files: [] };
  const tapes = redoTapes ? new Set(sample.files.filter((s) => s.cm === 'grid').map((s) => s.id + '/' + s.f)) : null;
  prune(out, { retryErrors, tapes, list: new Set(sample.files.map((s) => s.id + '/' + s.f)), voice: wantsVoice(sample) });
  const done = new Set(out.files.map((x) => x.id + '/' + x.f)), todo = sample.files.filter((s) => !done.has(s.id + '/' + s.f));
  const hours = todo.reduce((h, s) => h + (s.d || 0), 0) / 3600;
  return { files: sample.files.length, todo: todo.length, hours, machines: todo.length ? Math.min(20, Math.max(1, Math.ceil(hours / 10))) : 0 };
}

// The record written whole or not at all: a run stopped while it writes (a step's time limit) keeps the one before.
const writeWhole = (p, text) => { fs.writeFileSync(p + '.part', text); fs.renameSync(p + '.part', p); };

async function survey(samplePath, outPath, { max = Infinity, retryErrors = false, redoFrom = null, redoTapes = false, shard = null } = {}) {
  const sample = JSON.parse(fs.readFileSync(samplePath, 'utf8')), existed = fs.existsSync(outPath);
  const out = existed ? JSON.parse(fs.readFileSync(outPath, 'utf8'))
    : { started: new Date().toISOString(), ffmpeg: execFileSync('ffmpeg', ['-version']).toString().split('\n')[0], method: { block_ms: 100, rate: RATE, silent_dbfs: SILENT, quiet_db_below_program: QUIET, highpass_hz: HP }, files: [] };
  const tapes = redoTapes ? new Set(sample.files.filter((s) => s.cm === 'grid').map((s) => s.id + '/' + s.f)) : null;
  const dropped = prune(out, { retryErrors, redo: redoFrom ? changedLength(redoFrom) : null, tapes, list: new Set(sample.files.map((s) => s.id + '/' + s.f)), voice: wantsVoice(sample) });
  if (dropped) console.log(`measuring ${dropped} again`);
  const adopted = redoFrom ? adoptSha1(out, redoFrom) : 0;
  if (adopted) console.log(`${adopted} measured before SHA-1s were kept take the Archive's`);
  const done = new Set(out.files.map((x) => x.id + '/' + x.f));
  if (shard) { const [i, n] = shard.split('/').map(Number), todo = sample.files.filter((s) => !done.has(s.id + '/' + s.f)); sample.files = todo.filter((_, k) => k % n === i); console.log(`shard ${i} of ${n}: ${sample.files.length} of the ${todo.length} files still to measure`); }
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'nd-loud-'));
  let k = 0, n = 0;
  for (const s of sample.files) {
    k++;
    if (done.has(s.id + '/' + s.f)) continue;
    if (n++ >= max) break;
    const file = path.join(tmp, 'a' + (path.extname(s.f).toLowerCase() || '.mp3')), rec = { pool: s.pool, id: s.id, f: s.f, d: s.d }, t0 = Date.now();
    try {
      rec.bytes = await download(ia(s.id, s.f), file);
      rec.secs_download = r1((Date.now() - t0) / 1000);
      rec.sha1 = await sha1Of(file); // what was measured, for the weekly check to compare (audit S7)
      Object.assign(rec, await measure(file, { hp: s.hp, cm: s.cm }));
    } catch (e) { rec.error = String((e && e.message) || e).slice(0, 300); }
    fs.rmSync(file, { force: true });
    out.files.push(rec);
    writeWhole(outPath, dumpRecord(out));
    console.log(`${String(k).padStart(3)}/${sample.files.length} ${s.pool.padEnd(9)} ${rec.error ? 'ERROR ' + rec.error : `${rec.I} LUFS, lead ${rec.lead_quiet} s, tail ${rec.tail_quiet} s`}  ${s.f.slice(0, 60)}`);
    await sleep(1000);
  }
  const have = new Set(out.files.map((x) => x.id + '/' + x.f)), left = sample.files.filter((s) => !have.has(s.id + '/' + s.f)).length;
  if (n || dropped || adopted || !existed) { if (!left) out.finished = new Date().toISOString(); writeWhole(outPath, dumpRecord(out)); }
  console.log(`${Math.min(n, sample.files.length)} measured this run; ${out.files.length} in all (${out.files.filter((x) => x.error).length} failed), ${left} left`);
}

// ---- join the results of shards into OUT, the record they all started from: a part's record that differs
// from OUT's was measured again (or for the first time) and replaces it, unless it failed where OUT's didn't
function merge(outPath, parts) {
  const out = JSON.parse(fs.readFileSync(outPath, 'utf8')), have = new Map(out.files.map((x, k) => [x.id + '/' + x.f, k]));
  const base = new Map(out.files.map((x) => [x.id + '/' + x.f, JSON.stringify(x)]));
  let added = 0;
  for (const p of parts) for (const x of JSON.parse(fs.readFileSync(p, 'utf8')).files) {
    const key = x.id + '/' + x.f, k = have.get(key);
    if (k == null) { have.set(key, out.files.length); out.files.push(x); added++; }
    else if (JSON.stringify(x) !== base.get(key) && !(x.error && !out.files[k].error)) { out.files[k] = x; added++; }
  }
  if (added) fs.writeFileSync(outPath, dumpRecord(out));
  console.log(`merged ${parts.length} parts: ${added} records new or mended, ${out.files.length} in all`);
}

// ---- summary by pool
const q = (a, p) => { if (!a.length) return null; const s = a.slice().sort((x, y) => x - y), i = (s.length - 1) * p, lo = Math.floor(i); return s[lo] + (s[Math.ceil(i)] - s[lo]) * (i - lo); };
function report(outPath) {
  const res = JSON.parse(fs.readFileSync(outPath, 'utf8')), ok = res.files.filter((x) => !x.error && x.I != null);
  const pools = [...new Set(res.files.map((x) => x.pool))].sort();
  const f = (x) => (x == null ? '–' : x.toFixed(1));
  const lines = ['| Pool | Files | Median LUFS | Middle half | Lowest to highest | Quiet lead-in over 2 s | Quiet tail over 2 s | Longest lead-in / tail (s) | Highest true peak |', '|---|---|---|---|---|---|---|---|---|'];
  for (const p of pools) {
    const r = ok.filter((x) => x.pool === p), I = r.map((x) => x.I);
    lines.push(`| ${p} | ${r.length}${res.files.some((x) => x.pool === p && x.error) ? ' (' + res.files.filter((x) => x.pool === p && x.error).length + ' failed)' : ''} | ${f(q(I, 0.5))} | ${f(q(I, 0.25))} to ${f(q(I, 0.75))} | ${f(Math.min(...I))} to ${f(Math.max(...I))} | ${r.filter((x) => x.lead_quiet > 2).length} | ${r.filter((x) => x.tail_quiet > 2).length} | ${f(Math.max(...r.map((x) => x.lead_quiet)))} / ${f(Math.max(...r.map((x) => x.tail_quiet)))} | ${f(Math.max(...r.map((x) => x.TP)))} |`);
  }
  const I = ok.map((x) => x.I);
  lines.push('', `${ok.length} files measured, ${res.files.length - ok.length} failed. All files: median ${f(q(I, 0.5))} LUFS, middle half ${f(q(I, 0.25))} to ${f(q(I, 0.75))}, lowest ${f(Math.min(...I))}, highest ${f(Math.max(...I))}.`);
  console.log(lines.join('\n'));
}

// ---- self-test: synthetic files with known answers, through MP3 as the catalog mostly is
async function selftest() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'nd-loud-test-'));
  const tone = (a) => `${a}*sin(2*PI*997*t)`, noise = (rms) => `${(rms * Math.sqrt(3)).toFixed(6)}*(2*random(0)-1)`; // uniform noise: RMS = amplitude / √3
  const cases = [ // [name, expression, seconds, expected values with tolerances, codec]
    ['steady tone at -20 dBFS peak', tone(0.1), 20, { I: [-23.0, 0.2], prog: [-23.0, 0.2], lead_silent: [0, 0.05], tail_silent: [0, 0.05], gap_silent: [0, 0.05] }],
    ['digital silence at both ends', `if(between(t,3,13),${tone(0.1)},0)`, 18, { lead_silent: [3, 0.1], tail_silent: [5, 0.1], lead_quiet: [3, 0.1], tail_quiet: [5, 0.1] }],
    ['hiss below -50 dBFS at both ends', `if(between(t,4,14),${tone(0.1)},${noise(0.001)})`, 16, { lead_silent: [4, 0.1], tail_silent: [2, 0.1] }],
    ['needle noise above -50 dBFS but far below the program', `if(between(t,4,14),${tone(0.5)},${noise(0.0056)})`, 17, { lead_silent: [0, 0.05], tail_silent: [0, 0.05], gap_silent: [0, 0.05], lead_quiet: [4, 0.1], tail_quiet: [3, 0.1] }],
    ['a click in a silent lead-in', `if(between(t,1.5,1.51),0.5,if(gte(t,3),${tone(0.1)},0))`, 10, { lead_silent: [3, 0.1] }],
    ['eight seconds of dead air in the middle', `if(between(t,5,13),0,${tone(0.1)})`, 18, { gap_silent: [8, 0.1], lead_silent: [0, 0.05], tail_silent: [0, 0.05] }],
    ['steady tone in stereo', tone(0.1), 10, { I: [-20.0, 0.2], prog: [-23.0, 0.2], lead_silent: [0, 0.05] }, 'stereo'],
    ['silence at both ends, through MP3', `if(between(t,3,13),${tone(0.1)},0)`, 18, { I: [-23.6, 0.6], lead_silent: [3, 0.15], tail_silent: [5, 0.25] }, 'mp3'],
    // A third of full scale below zero (faded in over 1 s, so the high-pass makes no click), then a tone: the
    // peak, the program level and the silent lead-in are the tone's and the lead-in's, not the offset's.
    ['a tone riding a DC offset', `-0.33*min(t,1)+if(gte(t,4),${tone(0.1)},0)`, 14, { TP: [-20.0, 0.3], prog: [-23.0, 0.3], lead_silent: [4, 0.15] }],
    // A tape's dead air: eight seconds of it, seven with a click inside (one stretch, not two), and three
    // (too short to count).
    ['dead air on a tape', `if(between(t,5,13)+between(t,20,27)*not(between(t,23,23.05))+between(t,31,34),0,${tone(0.1)})`, 38, { gaps: [[[5, 13], [20, 27]], 0.15] }, null, { cm: 'grid' }],
  ];
  let bad = 0;
  const near = (a, b, tol) => (Array.isArray(b) ? Array.isArray(a) && a.length === b.length && b.every((x, i) => near(a[i], x, tol)) : Math.abs(a - b) <= tol);
  for (const [name, expr, d, want, codec, mopt] of cases) {
    const file = path.join(tmp, codec === 'mp3' ? 'case.mp3' : 'case.wav'), src = codec === 'stereo' ? `${expr}|${expr}` : expr;
    execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', `aevalsrc='${src}':s=44100:d=${d}`, ...(codec === 'mp3' ? ['-c:a', 'libmp3lame', '-b:a', '128k'] : ['-c:a', 'pcm_s16le']), file]);
    const r = await measure(file, mopt), miss = Object.entries(want).filter(([k, [v, tol]]) => !near(r[k], v, tol));
    if (miss.length) bad++;
    console.log(`${miss.length ? 'FAIL' : 'PASS'}  ${name}${miss.length ? ': ' + miss.map(([k, [v]]) => `${k} ${JSON.stringify(r[k])}, expected ${JSON.stringify(v)}`).join('; ') : ''}`);
  }
  console.log(bad ? `${bad} of ${cases.length} self-tests failed` : `all ${cases.length} self-tests passed`);
  process.exitCode = bad ? 1 : 0;
}

module.exports = { measure, ends, pauses, gaps, shutOf, ia, prune, plan, merge, download, adoptSha1, sha1Of, changedLength, dumpRecord, CLOSE_MIN, CLOSE_KEEP, CLOSE_RUN, TAPE_V };
if (require.main !== module) return;
const [cmd, ...args] = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : null; };
const run = { pick: () => pick(args[0] === 'all', args[0] === 'all' ? args[1] : args[0]), selftest: () => selftest(), report: () => report(args[0]),
  measure: () => survey(args[0], args[1], { max: opt('--max') ? +opt('--max') : Infinity, retryErrors: args.includes('--retry-errors'), redoFrom: opt('--redo-from'), redoTapes: args.includes('--redo-tapes'), shard: opt('--shard') }),
  merge: () => merge(args[0], args.slice(1)),
  plan: () => {
    const p = plan(args[0], args[1], { retryErrors: args.includes('--retry-errors'), redoTapes: args.includes('--redo-tapes') });
    console.log(`${p.todo} of ${p.files} files to measure, ${Math.round(p.hours)} hours of sound, on ${p.machines} machine${p.machines === 1 ? '' : 's'}`);
    if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `todo=${p.todo}\nshards=${JSON.stringify([...Array(p.machines).keys()])}\n`);
  } }[cmd];
if (!run) { console.error('usage: node tools/loudness_survey.js pick | selftest | measure SAMPLE OUT | plan SAMPLE OUT | report OUT'); process.exitCode = 2; }
else Promise.resolve(run()).catch((e) => { console.error(e); process.exitCode = 1; });
