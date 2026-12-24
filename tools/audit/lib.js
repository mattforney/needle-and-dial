// SPDX-License-Identifier: MPL-2.0
// What the audit's browser scripts share (tools/audit/): a server for the built site, Chrome, and the Archive
// answered offline, so a run needs no network and measures the page, not the Archive.
const http = require('http');
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }

const ROOT = path.resolve(__dirname, '..', '..');
const DIST = path.join(ROOT, 'dist');
const TYPES = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.txt': 'text/plain' };

// Serves a folder the way GitHub Pages does: text gzipped when the browser asks for it, the rest as it is, and
// range requests answered. Resolves to { base, close }.
function serve(root = DIST) {
  root = path.resolve(root);
  const server = http.createServer((req, res) => {
    const p = decodeURIComponent(new URL(req.url, 'http://x').pathname), f = path.join(root, p === '/' ? 'index.html' : p);
    if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
    const type = TYPES[path.extname(f)] || 'application/octet-stream', buf = fs.readFileSync(f);
    const h = { 'content-type': type, 'cache-control': 'max-age=600', 'accept-ranges': 'bytes' };
    const range = /bytes=(\d*)-(\d*)/.exec(req.headers.range || '');
    if (range && !/html|json/.test(type)) {
      const s = range[1] ? +range[1] : 0, e = Math.min(range[2] ? +range[2] : buf.length - 1, buf.length - 1);
      res.writeHead(206, { ...h, 'content-range': `bytes ${s}-${e}/${buf.length}`, 'content-length': e - s + 1 });
      return res.end(buf.subarray(s, e + 1));
    }
    if (/html|json|text/.test(type) && /gzip/.test(req.headers['accept-encoding'] || '')) {
      const z = zlib.gzipSync(buf, { level: 6 });
      res.writeHead(200, { ...h, 'content-encoding': 'gzip', 'content-length': z.length });
      return res.end(req.method === 'HEAD' ? undefined : z);
    }
    res.writeHead(200, { ...h, 'content-length': buf.length });
    res.end(req.method === 'HEAD' ? undefined : buf);
  });
  return new Promise((resolve) => server.listen(0, () => resolve({ base: `http://localhost:${server.address().port}/`, close: () => server.close() })));
}

const launch = () => pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] });

// Silence as a WAV file, `secs` long (8 kHz, 8-bit, mono: 8 KB a second).
function silence(secs) {
  const n = Math.round(8000 * secs), b = Buffer.alloc(44 + n, 0x80);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22); b.writeUInt32LE(8000, 24); b.writeUInt32LE(8000, 28); b.writeUInt16LE(1, 32); b.writeUInt16LE(8, 34);
  b.write('data', 36); b.writeUInt32LE(n, 40);
  return b;
}

// Every Archive request answered offline: a reachability check gets an empty record, and every recording the same
// silence, long enough (25 minutes) to tune into the middle of a program.
const LONG = silence(1500);
async function offline(ctx, audio = LONG) {
  await ctx.route(/archive\.org\/metadata/, (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
  await ctx.route(/archive\.org\/download/, (r) => r.fulfill({ status: 200, contentType: 'audio/wav', headers: { 'accept-ranges': 'none', 'access-control-allow-origin': '*' }, body: audio }));
}

// Turns the radio on and tunes the second preset key of a band (FM's is Free Form: short records, changing often).
async function playSomething(page, band = '#bFM', key = 1) {
  await page.click('#power'); await page.waitForTimeout(600);
  await page.click(band); await page.waitForTimeout(400);
  await page.click(`#presets button[data-slot="${key}"]`); await page.waitForTimeout(4000);
}

module.exports = { ROOT, DIST, pw, serve, launch, silence, offline, playSomething };
