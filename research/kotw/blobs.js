// Which stretches Safari's engine will play as a file of their own (src/page/08-bytes.js), by how big they are and how
// soon they're asked for: of 18 moments of 840's preview, WebKit refused three (24 Dec 2026). For one look, on GitHub.
'use strict';
const fs = require('fs'), path = require('path'), pw = require('playwright-core');
const LOADING = fs.readFileSync(path.join(__dirname, '../../src/page/08-bytes.js'), 'utf8').split("// ---- the radio's own part")[0];
const LOOK = `(async () => {
  ${LOADING}
  const out = [], wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
  for (const [id, file, at] of [['RockinInRhythm', 'ksav-cummings-122718.mp3', 40e6], ['TheSwingMuseumWithJanEberle', 'ChristmasShowAiring122311.mp3', 3e6]]) {
    const r = await fetch('https://archive.org/download/' + id + '/' + encodeURIComponent(file), { headers: { Range: 'bytes=' + at + '-' + (at + 25.5e6) } }), u = new Uint8Array(await r.arrayBuffer());
    const L = { buf: u, got: u.length, at: [0], n: 0, from: 0 }, p = frameNear(L, 0, true); out.push(file + ' ' + r.status + ' ' + u.length + ' bytes, first frame ' + p);
    const one = async (mb, how) => {
      const q = Math.min(frameNear(L, p + Math.round(mb * 1048576), true), u.length), a = new Audio(); a.crossOrigin = 'anonymous'; a.muted = true;
      const url = URL.createObjectURL(new Blob([u.subarray(p, q)], { type: 'audio/mpeg' })); if (how === 'later') await wait(1000);
      const go = () => new Promise((ok) => { const t = performance.now(), end = (s) => ok(s + ' ' + Math.round(performance.now() - t) + ' ms'); a.onplaying = () => end('plays'); a.onerror = () => end('error ' + a.error.code + ' ' + a.error.message); setTimeout(() => end('nothing'), 12000); a.src = url; a.play().catch(() => {}); });
      let s = await go(); if (s.startsWith('error')) { await wait(300); s += ', again: ' + await go(); }
      a.pause(); a.removeAttribute('src'); a.load(); URL.revokeObjectURL(url); return s;
    };
    for (const how of ['at once', 'later']) for (const mb of [0.5, 2, 4, 6, 8, 10, 12, 16, 20, 24]) { const s = []; for (let k = 0; k < 3; k++) s.push(await one(mb, how)); out.push(how + ', ' + mb + ' MB: ' + s.join(' | ')); }
  }
  return out;
})()`;
(async () => {
  const browser = await pw.webkit.launch(), page = await browser.newPage();
  console.log('webkit', browser.version(), process.platform);
  await page.goto('https://needleanddial.com/preview/dial-840/listen/kotw.html', { waitUntil: 'load' });
  for (const l of await page.evaluate(LOOK)) console.log(l);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
