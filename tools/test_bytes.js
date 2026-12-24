// SPDX-License-Identifier: MPL-2.0
// A stretch of a recording loaded by its bytes (src/page/08-bytes.js, tools/mp3_marks.py; Matt's notes on KOTW's clips, 23
// Dec 2026: shows came back in the middle of a sentence, or of a commercial): on made-up MP3s whose every frame carries its
// number, of a varying bitrate with a table at the head or none, of a steady one, and with something other than sound
// between two frames, the marks are where each half minute starts, and a stretch cut by them starts on its second's frame
// and ends on its last's, whole or in two as it comes. What doesn't come is asked for again, from where it stopped, three
// times and no more; a server that sends the whole file isn't listened to.
//   node tools/test_bytes.js
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const { made, numbered, byOf } = require('./made_mp3.js');
let fail = 0;
const check = (ok, what) => { if (!ok) { fail++; console.log('FAIL', what); } };
const CODE = fs.readFileSync(path.join(__dirname, '..', 'src', 'page', '08-bytes.js'), 'utf8').split("// ---- the radio's own part")[0];

const FILES = {
  'varying, with a table': made(700, { rates: [1, 3, 5, 9], tag: 'Xing', id3: true }),
  'varying, with none': made(700, { rates: [2, 4, 7], half: true }),
  'steady': made(900, { rates: [5], tag: 'Info' }),
  'with something else in it': made(700, { rates: [3, 6], junk: 9000 }),
  'a few thousandths of a second over 27 half minutes': made(810.01, { rates: [1, 5, 9] }), // a mark there would be its end
};
const SPANS = [[0, 200.5], [61.4, 300.2], [312.9, 600], [89.99, 90.8], [29.9, 31.2], [640.2, 700]];

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'bytes-'));
const BY = {}; let useless;
try {
  for (const [name, f] of Object.entries(FILES)) {
    fs.writeFileSync(path.join(dir, 'a.mp3'), f.all);
    BY[name] = JSON.parse(execFileSync('python3', ['-c', `
import json, sys
sys.path.insert(0, sys.argv[1])
import mp3_marks as M
b = open(sys.argv[2], 'rb').read()
at, off = M.marks(b)
kept = M.packed(at, max(M.frame(b, p)[0] for p in at[:-1]))
print(json.dumps({'at': at, 'off': off, 'kept': kept, 'by': [M.by_bytes(kept, x, y) for x, y in json.loads(sys.argv[3])]}))`, __dirname, path.join(dir, 'a.mp3'), JSON.stringify(SPANS)]).toString());
  }
  // What's no MP3, or has no sound in it: measured all the same, so its marks mustn't stop the measuring
  useless = [Buffer.alloc(0), Buffer.from('<html>Not found</html>'), made(0.03, { rates: [5], tag: 'Info' }).all.subarray(0, 400)].map((b) => {
    fs.writeFileSync(path.join(dir, 'a.mp3'), b);
    return JSON.parse(execFileSync('python3', ['-c', 'import json, sys\nsys.path.insert(0, sys.argv[1])\nimport mp3_marks as M\nprint(json.dumps(M.marked(sys.argv[2])))', __dirname, path.join(dir, 'a.mp3')]).toString());
  });
} finally { fs.rmSync(dir, { recursive: true }); }

// The page's loading, with a server of its own: answer(from, to, times asked) says what a request gets.
function core(file, answer) {
  const made = [], asked = [], time = { now: 0 };
  const fetch = async (u, o) => {
    const [a, b] = /^bytes=(\d+)-(\d+)$/.exec(o.headers.Range).slice(1).map(Number), x = Object.assign({ status: 206, body: file.subarray(a, b + 1), step: 40000 }, answer && answer(a, b, asked.length));
    asked.push([a, b]);
    if (x.fails) throw new Error(x.fails);
    let k = 0;
    return { status: x.status, body: { getReader: () => ({ read: async () => {
      if (o.signal.aborted) throw new Error('aborted');
      if (x.hangs != null && k >= x.hangs) await new Promise((ok, no) => o.signal.addEventListener('abort', () => no(new Error('aborted'))));
      if (k >= x.body.length) return { done: true };
      const value = new Uint8Array(x.body.subarray(k, k + x.step)); k += value.length; time.now += 10; return { done: false, value };
    } }) } };
  };
  const api = new Function('URL', 'Blob', 'fetch', 'performance', CODE + '\nreturn { loadBytes, cutBytes, bytesTill, tendBytes, stopBytes };')(
    { createObjectURL: (b) => { made.push(b); return 'blob:' + made.length; } }, class { constructor(parts, o) { this.b = Buffer.concat(parts.map((x) => Buffer.from(x))); this.type = o.type; } }, fetch, { now: () => time.now });
  return { ...api, made, asked, time };
}
const rest = () => new Promise((ok) => setImmediate(() => setImmediate(ok)));
const settled = async (ok) => { for (let i = 0; i < 2000 && !ok(); i++) await rest(); return ok(); };

(async () => {
  check(useless.every(([m, said]) => m === null && /^no marks: /.test(said)), `no MP3, no marks, and no error: ${JSON.stringify(useless)}`);
  for (const [name, f] of Object.entries(FILES)) {
    const M = BY[name], n = f.at.length;
    check(name === 'steady' || SPANS.every(([a, b], j) => JSON.stringify(byOf(f, a, b)) === JSON.stringify(M.by[j])), `${name}: the marks as made_mp3.js gives them to the playback test`);
    // The marks: each half minute's own frame, and the end
    check(M.at.length === Math.ceil((f.secs - f.long) / 30) + 1 && M.at.slice(0, -1).every((p, k) => Math.abs(f.at.indexOf(p) - k * 30 / f.long) <= 0.5) && M.at[M.at.length - 1] === f.all.length, `${name}: each half minute's mark is its frame`);
    check(name === 'steady' ? M.off <= 0.1 && M.kept.length === 4 && M.kept[1] < 0 : M.kept.length === M.at.length && M.off > 0.3, `${name}: ${M.kept.length} numbers kept, a browser's jump off by up to ${M.off} s`);
    for (const [j, [a, b]] of SPANS.entries()) {
      const c = core(f.all), L = c.loadBytes('x', M.by[j], a, b);
      if (!(await settled(() => L.done))) { check(false, `${name}: ${a} to ${b} s never came: ${L.failed}`); continue; }
      check(c.asked.length === 1 && L.buf.length < (Math.min(b, f.secs) - a + 62) * f.all.length / f.secs * 1.5 + 5000, `${name}: ${a} to ${b} s asks once, for no more than it needs (${c.asked.length}, ${L.buf.length} bytes)`);
      const x = c.cutBytes(L, a, b), piece = c.made[0].b, first = numbered(piece, 0), size = f.at.findIndex((p) => p === f.at[first]);
      check(c.made[0].type === 'audio/mpeg' && size === first && Math.abs(first * f.long - a) <= f.long && Math.abs(x.from - first * f.long) <= f.long, `${name}: ${a} s starts on its frame: ${(first * f.long).toFixed(3)} s, said ${x.from.toFixed(3)}`);
      const end = f.at.findIndex((p) => p >= f.at[first] + piece.length), last = end < 0 ? n : end;
      check(Math.abs(last * f.long - Math.min(b, f.secs)) <= f.long * 1.01 && Math.abs(x.to - last * f.long) <= f.long, `${name}: ${b} s ends on its frame: ${(last * f.long).toFixed(3)} s, said ${x.to.toFixed(3)}`);
      if (b - a < 60) continue;
      // In two, as it comes: the second goes on from the first's last frame
      const mid = c.cutBytes(L, a, (a + b) / 2), more = c.cutBytes(L, mid.to, b);
      check(c.made[1].b.length + c.made[2].b.length === piece.length && mid.to === more.from, `${name}: ${a} to ${b} s in two is the same sound, none twice and none left out`);
      // How far it has come, while it's coming
      const s = core(f.all, () => ({ hangs: 200000 })), P = s.loadBytes('x', M.by[j], a, b);
      await settled(() => P.got >= 200000);
      const till = s.bytesTill(P), true_ = f.at.filter((p) => p < P.from + P.got).length * f.long;
      check(Math.abs(till - true_) < 4, `${name}: ${P.got} bytes in, it has come to ${true_.toFixed(1)} s, said ${till.toFixed(1)}`);
    }
    // And in the last bytes of a recording that ends well before the next half minute (24 Dec 2026: they were taken for one)
    if (f.secs > 701) continue;
    const [a, b] = SPANS[5], half = (f.at[Math.round(690 / f.long)] + f.all.length) / 2, s = core(f.all, (x) => ({ hangs: half - x, step: 5000 })), P = s.loadBytes('x', M.by[5], a, b);
    await settled(() => P.from + P.got >= half);
    const till = s.bytesTill(P), true_ = f.at.filter((p) => p < P.from + P.got).length * f.long;
    check(Math.abs(till - true_) < 4, `${name}: halfway through its last ${(f.secs - 690).toFixed(0)} s, it has come to ${true_.toFixed(1)} s, said ${till.toFixed(1)}`);
  }
  const f = FILES['varying, with a table'], by = BY['varying, with a table'].by[1], [a, b] = SPANS[1];
  // Stops short, then fails, then comes: asked for again from where it stopped, and the same sound in the end
  {
    const c = core(f.all, (x, y, n) => (n === 0 ? { body: f.all.subarray(x, x + 100000) } : n === 1 ? { fails: 'offline' } : {})), L = c.loadBytes('x', by, a, b);
    await settled(() => L.failed); check(c.tendBytes(L) && c.asked.length === 2 && L.failed === 'offline', `the rest asked for at once, and not again right after that failed: ${c.asked.length}, ${L.failed}`);
    c.time.now += 2000; c.tendBytes(L); await settled(() => L.done);
    check(L.done && c.asked.length === 3 && c.asked[2][0] === c.asked[0][0] + 100000 && c.asked[2][1] === c.asked[0][1], `asked for again from where it stopped: ${JSON.stringify(c.asked)}`);
    c.cutBytes(L, a, b); const whole = core(f.all), W = whole.loadBytes('x', by, a, b); await settled(() => W.done); whole.cutBytes(W, a, b);
    check(c.made[0].b.equals(whole.made[0].b), 'the same sound as in one go');
  }
  // Nothing at all, three times: no more
  {
    const c = core(f.all, () => ({ status: 404, body: Buffer.alloc(0) })), L = c.loadBytes('x', by, a, b); let more = true;
    for (let i = 0; i < 6; i++) { await settled(() => L.failed); c.time.now += 2000; more = c.tendBytes(L); }
    check(!more && c.asked.length === 3 && L.failed === 'HTTP 404', `three tries and no more: ${c.asked.length}, ${L.failed}`);
  }
  // A server that sends the whole file, and one that says nothing for 8 s
  {
    const c = core(f.all, () => ({ status: 200, body: f.all })), L = c.loadBytes('x', by, a, b);
    await settled(() => L.failed); check(!L.got && L.failed === 'the whole file came', `the whole file isn't taken for the stretch: ${L.failed}, ${L.got} bytes`);
    const h = core(f.all, (x, y, n) => (n ? {} : { hangs: 50000 })), H = h.loadBytes('x', by, a, b);
    await settled(() => H.got >= 50000); h.time.now += 7000; h.tendBytes(H); check(h.asked.length === 1, 'given 8 s');
    h.time.now += 2000; h.tendBytes(H);
    check((await settled(() => H.done)) && h.asked.length === 2 && h.asked[1][0] === h.asked[0][0] + 80000, `then asked for again from there: ${JSON.stringify(h.asked)}`);
    // Stopped (tuned away), then wanted again
    const s = core(f.all, (x, y, n) => (n ? {} : { hangs: 50000 })), S = s.loadBytes('x', by, a, b);
    await settled(() => S.got >= 50000); s.stopBytes(S); await rest(); check(!S.failed && !S.ac, 'stopped isn’t failed');
    s.tendBytes(S); check((await settled(() => S.done)) && s.asked.length === 2, 'wanted again, it goes on from there');
  }
  console.log(fail ? `${fail} failed` : `bytes: ${Object.keys(FILES).length} made-up recordings, ${SPANS.length} stretches of each: every one starts and ends on its frame, and what doesn't come is asked for again`);
  process.exit(fail ? 1 : 0);
})();
