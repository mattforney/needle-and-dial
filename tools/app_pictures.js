// SPDX-License-Identifier: MPL-2.0
// Pictures of the radio's own page, taken in headless Chrome and kept in icons/. Those of the app a phone or a computer shows
// before it installs it (docs/app.md; screenshots, in tools/app.py):
//
//   app-phone.webp      a station on the air, on a phone
//   app-stations.webp   the stations, on a phone
//   app-computer.webp   a station on the air, on a computer
//
// And the ones the press page has for a writer to save (PICTURES, in tools/site_pages.py), each as a big JPEG,
// press/needle-and-dial-NAME.jpg, and a small copy for the page to show, press/NAME.webp:
//
//   computer, night, phone      a station on the air, on a computer by day and by night, and on a phone
//   static                      the radio between two stations
//   stations, log               On the dial's AM band, and the Radio Log
//
//   python3 tools/build.py && node tools/app_pictures.js [app | press]     (when the page's look has changed; then build again)
//
// They're of the Monday evening of the week the page is on, or of another moment in it (AT=2027-01-13T20:12:00-05:00, which
// the press page's are), with silence for the Archive's recordings. Look at each before it goes in: what was on then is on it.
// python3 has to have Pillow, which makes the files (PYTHON=… names another).
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }
const noPopups = require('./no_popups.js');

const ROOT = path.join(__dirname, '..'), DIST = path.join(ROOT, 'dist'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'pictures-'));
const phone = (width, height, deviceScaleFactor) => ({ viewport: { width, height }, deviceScaleFactor, hasTouch: true, isMobile: true });
const PHONE = phone(393, 830, 2), COMPUTER = { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 };
const BIG = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 };
// Each: its file; on what; the station that's on; and a place to scroll to, a frequency to turn to, or the night's print.
const SETS = {
  app: [['app-phone', PHONE, 'whodunit'], ['app-stations', PHONE, 'whodunit', { at: '#logh' }], ['app-computer', COMPUTER, 'rocket']],
  press: [['press/computer', BIG, 'rocket'], ['press/night', BIG, 'midnight', { night: true }], ['press/phone', phone(393, 786, 3), 'laugh'],
    ['press/static', BIG, 'storytime', { to: 1464 }], ['press/stations', BIG, 'saddle', { at: '#dial h3', above: 20 }], ['press/log', BIG, 'nocturne', { at: '#rlh' }]],
};
const PICTURES = Object.entries(SETS).flatMap(([set, rows]) => (!process.argv[2] || process.argv[2] === set ? rows : []));
const SILENCE = (() => { const n = 8000 * 60, b = Buffer.alloc(44 + n * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(8000, 24); b.writeUInt32LE(16000, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); return b; })();
const TYPES = { '.html': 'text/html', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.mp3': 'audio/mpeg' };
// What becomes of each: one of the app's, a WebP; one of the press page's, its JPEG (its colours whole, or the dots' edges would
// smear), and a copy 1,200 px across, or a phone's 600, on which the dots of a print are still dots.
const FILES = `import pathlib, sys
from PIL import Image
for p in sorted(pathlib.Path(sys.argv[1]).rglob("*.png")):
    im, out = Image.open(p).convert("RGB"), pathlib.Path(sys.argv[2]) / p.relative_to(sys.argv[1]).with_suffix(".webp")
    made = [out]
    if out.parent.name == "press":
        made.append(out.with_name(f"needle-and-dial-{p.stem}.jpg"))
        im.save(made[1], quality=90, subsampling=0, optimize=True, progressive=True)
        across = 1200 if im.width > im.height else 600
        small = im.resize((across, round(im.height * across / im.width)), Image.LANCZOS)
    (small if made[1:] else im).save(out, quality=78 if made[1:] else 82, method=6)
    print(", ".join(f"{f.relative_to(sys.argv[2])}: {f.stat().st_size} bytes" for f in made), im.size)`;

(async () => {
  const week = JSON.parse(fs.readFileSync(path.join(DIST, 'index.html'), 'utf8').split('<script id="catalog" type="application/json">')[1].split('</script>')[0])[0].from;
  const browser = noPopups(await pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--autoplay-policy=no-user-gesture-required', '--enable-unsafe-swiftshader', '--mute-audio'] }));
  const take = async ([name, device, key, { at, above = 24, to, night } = {}]) => {
    const ctx = await browser.newContext({ ...device, timezoneId: 'America/New_York', colorScheme: night ? 'dark' : 'light' });
    // The poster is the live one, as on a computer with a graphics chip: the page is kept from seeing that this one has none.
    await ctx.addInitScript(() => { const C = HTMLCanvasElement.prototype, give = C.getContext; C.getContext = function (type, how) { return give.call(this, type, type === 'webgl' ? { ...how, failIfMajorPerformanceCaveat: false } : how); }; });
    await ctx.addInitScript(() => { for (const G of [WebGLRenderingContext, WebGL2RenderingContext]) { const ask = G.prototype.getParameter; G.prototype.getParameter = function (x) { const v = ask.call(this, x); return typeof v === 'string' ? v.replace(/SwiftShader/g, 'graphics') : v; }; } });
    await ctx.route('http://nd.test/**', (r) => { const p = new URL(r.request().url()).pathname, f = path.join(DIST, p === '/' ? 'index.html' : p); return fs.existsSync(f) ? r.fulfill({ status: 200, contentType: TYPES[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: '' }); });
    await ctx.route(/^https:\/\/archive\.org\//, (r) => r.fulfill(/\/download\//.test(r.request().url()) ? { status: 200, contentType: 'audio/wav', body: SILENCE } : { status: 200, body: '{}' }));
    const page = await ctx.newPage();
    await page.goto(`http://nd.test/?debug=1&at=${process.env.AT || `${week}T20:12:00-05:00`}`);
    await page.waitForFunction(() => window.SKY);
    await page.evaluate((k) => { document.querySelector('#dbg').remove(); document.body.classList.remove('has-dbg'); const S = window.SKY.STATIONS.find((x) => x.key === k); window.SKY.power(true); window.SKY.sweepTo(S.band, S.f, 1); }, key);
    await page.waitForFunction(() => { const { textContent: says } = document.querySelector('#card'); return says && !/tuning in/.test(says); });
    if (to) await page.evaluate((f) => window.SKY.sweepTo('AM', f, 1), to);
    if (at) await page.evaluate(([s, px]) => window.scrollTo({ top: document.querySelector(s).getBoundingClientRect().top + scrollY - px, behavior: 'instant' }), [at, above]);
    // The press moves on by a twentieth of a second a frame at the most (pressStep, src/page/12-press.js), so by now its inks have landed
    await page.evaluate(() => new Promise((done) => { let n = 60; const next = () => { if (n--) requestAnimationFrame(next); else done(); }; next(); }));
    await page.screenshot({ path: path.join(TMP, name + '.png') });
    await ctx.close();
  };
  await Promise.all([0, 1, 2].map(async (n) => { for (let i = n; i < PICTURES.length; i += 3) await take(PICTURES[i]); }));
  await browser.close();
  fs.mkdirSync(path.join(ROOT, 'icons', 'press'), { recursive: true });
  execFileSync(process.env.PYTHON || 'python3', ['-c', FILES, TMP, path.join(ROOT, 'icons')], { stdio: 'inherit' });
  fs.rmSync(TMP, { recursive: true });
})().catch((e) => { console.error(e); process.exit(1); });
