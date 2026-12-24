// Whether a page of needleanddial.com can load a stretch of an Archive recording by its bytes, in each browser: for the
// recordings no browser jumps to the exact second of (research/kotw/jumps.py) and the Archive has no exact copy of.
//
//   node research/kotw/ranges.js chromium firefox webkit
//
// It asks for a megabyte from the middle, as a page would (CORS and all), and plays it from its first frame. Needs
// playwright-core and the browsers (npx playwright-core install --with-deps).
'use strict';
const pw = require('playwright-core');
const RECORDINGS = [
  ['whai-aaron-mintz-1-12-97-1-unscoped', 'WHAI Aaron MIntz 1-12-97-1 Unscoped.mp3', 40e6],
  ['clay-county-country-bluegrass-09-20-17', '2013/WNOI Bluegrass 01-02-13.mp3', 20e6],
  ['12-17-22-kdth-coach-show', '12-17-22KDTH COACH SHOW.mp3', 20e6],
  ['chuck-mackin-wlng-fm-sag-harbor-ny-february-16-2015-unscoped', 'Chuck Mackin, WLNG-FM Sag Harbor, NY February 16, 2015 Pt.1 (Unscoped).mp3', 20e6],
];
const look = async (recordings) => {
  const said = [];
  for (const [id, file, at] of recordings) {
    const url = 'https://archive.org/download/' + encodeURIComponent(id) + '/' + file.split('/').map(encodeURIComponent).join('/'), x = { file }, t = performance.now();
    said.push(x);
    try {
      const r = await fetch(url, { headers: { Range: `bytes=${at}-${at + 999999}` } });
      Object.assign(x, { status: r.status, from: new URL(r.url).host, range: r.headers.get('content-range'), answered: Math.round(performance.now() - t) });
      const bytes = await r.arrayBuffer(), u = new Uint8Array(bytes);
      Object.assign(x, { bytes: bytes.byteLength, loaded: Math.round(performance.now() - t) });
      let k = 0; while (k < u.length - 1 && !(u[k] === 0xff && (u[k + 1] & 0xe6) === 0xe2)) k++; // the first frame of layer III
      const a = new Audio(URL.createObjectURL(new Blob([u.subarray(k)], { type: 'audio/mpeg' })));
      a.muted = true; await a.play(); await new Promise((ok) => setTimeout(ok, 2000));
      Object.assign(x, { frame: k, played: +a.currentTime.toFixed(2), length: a.duration });
      a.pause();
    } catch (e) { x.error = `${e.name}: ${e.message}`; }
  }
  return said;
};
(async () => {
  for (const engine of process.argv.slice(2)) {
    const browser = await pw[engine].launch(engine === 'chromium' ? { args: ['--autoplay-policy=no-user-gesture-required'] } : engine === 'firefox' ? { firefoxUserPrefs: { 'media.autoplay.default': 0 } } : {});
    try {
      const page = await browser.newPage();
      page.on('console', (m) => { if (m.type() === 'error') console.log(`${engine} console: ${m.text().slice(0, 300)}`); });
      await page.goto('https://needleanddial.com/', { waitUntil: 'domcontentloaded' });
      for (const x of await page.evaluate(look, RECORDINGS)) console.log(engine, browser.version(), JSON.stringify(x));
    } catch (e) { console.log(engine, `failed: ${e.message}`); }
    await browser.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
