// SPDX-License-Identifier: MPL-2.0
// What Chrome plays when it's asked to jump to a second of a recording (research/kotw/jumps.py, which says where that is).
//
//   node research/kotw/jumps.js JOB.json      {file, ask: [seconds], rate, secs, out}: writes out/0.pcm, out/1.pcm ...
//
// The recording is served from this machine as the Archive serves it, by ranges, and played through an audio element, as
// the radio plays it; what's heard goes to a file as 32-bit samples at `rate`. Needs playwright-core and Chrome
// (CHROME_PATH, or /usr/bin/google-chrome).
'use strict';
const fs = require('fs');
const http = require('http');
const path = require('path');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), size = fs.statSync(job.file).size;
const server = http.createServer((q, r) => {
  if (q.url === '/') { r.setHeader('Content-Type', 'text/html'); r.end('<!DOCTYPE html><title>jumps</title>'); return; }
  const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''), a = m ? +m[1] : 0, z = m && m[2] ? Math.min(+m[2], size - 1) : size - 1;
  r.writeHead(m ? 206 : 200, { 'Content-Type': 'audio/mpeg', 'Accept-Ranges': 'bytes', 'Content-Length': z - a + 1, ...(m ? { 'Content-Range': `bytes ${a}-${z}/${size}` } : {}) });
  const s = fs.createReadStream(job.file, { start: a, end: z });
  s.on('error', () => r.destroy()); r.on('close', () => s.destroy()); s.pipe(r);
});
(async () => {
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  const browser = await pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] });
  const page = await browser.newPage();
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  const heard = await page.evaluate(({ ask, rate, secs }) => Promise.all(ask.map(async (t) => {
    const a = new Audio('/a.mp3'), ctx = new AudioContext({ sampleRate: rate }), node = ctx.createScriptProcessor(1024, 1, 1), got = [];
    let from = -1;
    ctx.createMediaElementSource(a).connect(node); node.connect(ctx.destination); await ctx.resume();
    await new Promise((ok, no) => { a.addEventListener('loadedmetadata', ok, { once: true }); a.addEventListener('error', () => no(new Error('not loaded')), { once: true }); });
    a.currentTime = t;
    await new Promise((ok) => a.addEventListener('seeked', ok, { once: true }));
    await a.play();
    return new Promise((ok) => {
      node.onaudioprocess = (e) => {
        const x = e.inputBuffer.getChannelData(0);
        if (from < 0) { if (!x.some((v) => Math.abs(v) > 1e-4)) return; from = a.currentTime; }
        got.push(...x);
        if (got.length >= secs * rate) { node.onaudioprocess = null; a.pause(); ok({ late: from - t, got }); }
      };
      setTimeout(() => ok({ late: 0, got }), 30000);
    });
  })), job);
  // late: the recording's own clock when the first sound was heard, past the second asked for
  heard.forEach((h, k) => { const x = new Float32Array(h.got); fs.writeFileSync(path.join(job.out, `${k}.pcm`), Buffer.from(x.buffer)); fs.writeFileSync(path.join(job.out, `${k}.late`), String(h.late)); });
  await browser.close(); server.close();
})().catch((e) => { console.error(e); process.exit(1); });
