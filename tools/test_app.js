// SPDX-License-Identifier: MPL-2.0
// The site as an app (docs/app.md): node tools/test_app.js, on the built site (dist/; build first with tools/build.py)
//
// In headless Chrome, over a server on this machine that can go slow, fail, go down or put up a new build: that Chrome
// finds the app's details good, installs it and opens it in a window of its own, which comes to the front as it is when
// it's opened again; that the site's other pages lie over the radio there, which plays on, and every way back from them;
// that only the app keeps a copy of the site, and the copy is whole; that nothing the radio plays, or
// asks for as it plays, goes through the worker that keeps it, or waits for one that's asleep, as a phone's is with the
// app in the background; that the app opens from the copy with the site down, slow or failing, and from the site
// otherwise; that a new build brings only the files that changed, and one that's only half up leaves the old copy be;
// that a preview's app and the site's keep to themselves; that the switch in src/site.json takes it all back; and that
// a browser which can't be told what to leave alone keeps no copy.
//
// Archive audio is answered with silence, so it runs offline. Needs Chrome (CHROME_PATH, or /usr/bin/google-chrome) and
// playwright-core. ND_LOG=1 prints each page's own log, and ND_ONLY=pages runs that part alone (they're named at the
// end). It prints each check and exits 1 if any fails.
const { execFileSync } = require('child_process');
const crypto = require('crypto');
const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }
const noPopups = require('./no_popups.js');
const { TYPES, fileAt } = require('./serve.js');

const ROOT = path.join(__dirname, '..'), DIST = path.join(ROOT, 'dist'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'nd-app-'));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(what, f, ms = 20000) {
  for (const t0 = Date.now(); ;) { const v = await f(); if (v) return v; if (Date.now() - t0 > ms) throw new Error(`waited ${ms / 1000} s for ${what}`); await sleep(100); }
}
const results = [], errors = [];
const check = (name, ok, detail = '') => { results.push(!!ok); console.log(`${ok ? 'ok  ' : 'FAIL'}  ${name}${ok || !detail ? '' : ': ' + (typeof detail === 'string' ? detail : JSON.stringify(detail))}`); };

// A site, as GitHub Pages gives it out (ten minutes in the browser's cache, then by its tag), from the folder root.
// down: nothing answers; slow and status: a path's delay in ms, and its status; put: a file in place of the folder's.
// Each request goes in log.
async function serve(root) {
  const site = { root, down: false, slow: {}, status: {}, put: {}, log: [] };
  const server = http.createServer(async (req, res) => {
    const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    if (site.down) return req.socket.destroy();
    const note = { path: p, method: req.method, copying: req.headers['cache-control'] === 'max-age=0' && req.headers['sec-fetch-dest'] === 'empty', status: 200 }; // copying: the worker's asking, for the copy
    site.log.push(note);
    if (site.slow[p]) await sleep(site.slow[p]);
    const f = fileAt(site.root, p), body = site.put[p] || (f ? fs.readFileSync(f) : null), etag = body && `"${crypto.createHash('md5').update(body).digest('hex')}"`;
    note.status = site.status[p] || (!body ? 404 : req.headers['if-none-match'] === etag ? 304 : 200);
    res.writeHead(note.status, { 'content-type': TYPES[path.extname(p) || '.html'] || 'application/octet-stream', 'cache-control': 'max-age=600', ...(etag ? { etag } : {}) });
    res.end(note.status === 200 && req.method !== 'HEAD' ? body : undefined);
  });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  return Object.assign(site, { url: `http://localhost:${server.address().port}/`, close: () => { server.closeAllConnections(); server.close(); } });
}

// A build like dist/, in a folder of its own: its files are dist's (links to them), but those changed, {path: what of
// it}; its worker and the app's details are written by tools/app.py for it, with the switch as given (offline, which its
// page says too), and for a preview's folder (slug).
function build(name, changed = {}, { offline = true, slug = '' } = {}) {
  const dir = path.join(TMP, name);
  fs.mkdirSync(dir);
  for (const f of fs.readdirSync(DIST)) if (!['sw.js', 'app.webmanifest'].includes(f)) fs.symlinkSync(path.join(DIST, f), path.join(dir, f));
  for (const [f, how] of Object.entries(changed)) {
    const sub = path.dirname(f);
    if (sub !== '.' && fs.lstatSync(path.join(dir, sub)).isSymbolicLink()) { fs.unlinkSync(path.join(dir, sub)); fs.cpSync(path.join(DIST, sub), path.join(dir, sub), { recursive: true }); }
    fs.rmSync(path.join(dir, f)); fs.writeFileSync(path.join(dir, f), how(fs.readFileSync(path.join(DIST, f))));
  }
  execFileSync('python3', ['-c', `import json, pathlib, re, sys
sys.path.insert(0, 'tools')
import app, ndlib
dist = pathlib.Path(sys.argv[1])
page = (dist / 'index.html').read_text(encoding='utf-8')
if sys.argv[2] == 'false':
    page = ndlib.with_policy(re.sub('<meta http-equiv="Content-Security-Policy"[^>]*>\\n', '', page).replace('const KEEP = true;', 'const KEEP = false;'))
    (dist / 'index.html').write_text(page, encoding='utf-8')
block = lambda name: json.loads(page.split(f'<script id="{name}" type="application/json">')[1].split('</script>')[0])
app.SITE['offline'] = sys.argv[2] == 'true'
app.write_app(dist, block('catalog'), block('announcements'), sys.argv[3])`, dir, String(offline), slug], { cwd: ROOT, stdio: 'inherit' });
  return dir;
}
const signed = (name) => ({ 'index.html': (b) => Buffer.from(b.toString('utf8').replace('<html lang="en">', `<html lang="en" data-build="${name}">`)) });
const copyOf = (dir) => JSON.parse(/^const COPY = (\{.*?\});/m.exec(fs.readFileSync(path.join(dir, 'sw.js'), 'utf8'))[1]);

// A second of silence, for every recording the page asks the Archive for.
const SILENCE = (() => { const n = 8000, b = Buffer.alloc(44 + n * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(n, 24); b.writeUInt32LE(n * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); return b; })();
// A Chrome of its own (a profile's folder, which a later run can take up again), whose installed apps stay in that
// folder too. The page waits ten seconds before it asks for the worker: here, a fifth of one.
async function chrome(name, ...args) {
  const home = path.join(TMP, 'chrome-' + name);
  const ctx = await pw.chromium.launchPersistentContext(path.join(home, 'profile'), { executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true, viewport: null, env: { ...process.env, HOME: home, XDG_DATA_HOME: path.join(home, 'data'), XDG_CONFIG_HOME: path.join(home, 'config') },
    args: ['--enable-devtools-pwa-handler', '--bypass-app-banner-engagement-checks', '--autoplay-policy=no-user-gesture-required', '--mute-audio', ...args] });
  await noPopups.in(ctx);
  await ctx.addInitScript(() => { const wait = window.setTimeout; window.setTimeout = (f, ms, ...a) => wait(f, ms === 10000 ? 200 : ms, ...a); });
  const known = (page) => page.on('pageerror', (e) => errors.push(String(e)));
  ctx.pages().forEach(known); ctx.on('page', known);
  return ctx;
}
const ready = (page) => page.waitForFunction(() => window.SKY, null, { timeout: 20000 });
const go = async (page, url) => { const t0 = Date.now(); await page.goto(url); await ready(page); return Date.now() - t0; };
const log = async (page) => { const l = await page.evaluate(() => window.SKY.log()); if (process.env.ND_LOG) console.log(l); return l; };
const buildOn = (page) => page.evaluate(() => document.documentElement.dataset.build || 'first');
const shown = (page) => page.evaluate(() => ['.app-out', '.app-in'].filter((s) => [...document.querySelectorAll(s)].some((e) => e.getClientRects().length)).join(' and '));
const workers = (page) => page.evaluate(async () => (await navigator.serviceWorker.getRegistrations()).map((r) => new URL(r.scope).pathname + ' ' + (r.active ? r.active.state : 'waiting')).sort());
// The names of the copies on the device, and what one holds. Opening a copy that has just been taken off puts it back, empty,
// so while the workers are at it, only their names are asked for.
const copies = (page) => page.evaluate(async () => (await caches.keys()).sort());
const holds = (page, name) => page.evaluate(async (n) => (await (await caches.open(n)).keys()).map((r) => r.url), name);
const taken = (page, name) => until(`the copy ${name}`, async () => (await workers(page)).some((w) => / activated$/.test(w)) && (await copies(page)).includes(name) && !(await page.evaluate(async () => (await navigator.serviceWorker.getRegistration()).installing)));
// The page that lies over the radio, by its title, or what's said where it should be; '' for none. And the bar over it.
const over = (page) => page.evaluate(() => { const o = document.querySelector('#over'), f = o.querySelector('iframe.in'); return { page: !o.open ? '' : f && f.contentDocument ? f.contentDocument.title.split(' · ')[0] : o.querySelector('#overNote').textContent, bar: o.querySelector('.pv').textContent, steps: history.length }; });
const forget = async (ctx, page) => { const c = await ctx.newCDPSession(page); await c.send('Network.clearBrowserCache'); await c.detach(); }; // the browser's own cache

// ---- A visitor in a browser, and the app installed from there.
async function installing() {
  const site = await serve(DIST), ctx = await chrome('tab'), tab = ctx.pages()[0], cdp = await ctx.newCDPSession(tab);
  await go(tab, site.url);
  const { errors: wrong, data } = await cdp.send('Page.getAppManifest'), { installabilityErrors: cannot } = await cdp.send('Page.getInstallabilityErrors'), m = JSON.parse(data);
  check("Chrome finds nothing wrong in the app's details, and could install it", !wrong.length && !cannot.length, [wrong, cannot]);
  const off = await tab.evaluate((xs) => Promise.all(xs.map(async ({ src, sizes, purpose }) => {
    const im = new Image(); im.src = src; await im.decode();
    const c = document.createElement('canvas'), g = c.getContext('2d'), size = `${im.naturalWidth}x${im.naturalHeight}`; g.drawImage(im, 0, 0);
    return size !== sizes ? `${src} is ${size}, not ${sizes}` : purpose === 'maskable' && g.getImageData(0, 0, 1, 1).data[3] !== 255 ? `${src} doesn't fill its square` : '';
  })), [...m.icons, ...m.screenshots]);
  check(`its ${m.icons.length} icons and ${m.screenshots.length} pictures are the sizes it says`, m.icons.length && off.every((x) => !x), off);
  const pages = ['index.html', ...copyOf(DIST).files.map(([f]) => f).filter((f) => /^[\w-]+$/.test(f)).map((f) => `${f}.html`)];
  const without = pages.filter((f) => { const h = fs.readFileSync(path.join(DIST, f), 'utf8'); return !h.includes('<link rel="manifest" href="app.webmanifest">') || !/Content-Security-Policy" content="[^"]*manifest-src 'self'/.test(h); });
  check(`each of the site's ${pages.length} pages names it, and may load it`, pages.length === 8 && !without.length, [pages, without]);
  await sleep(1200);
  check('someone listening in a browser gets no worker and no copy, and is told of the app', !(await workers(tab)).length && !(await copies(tab)).length && await shown(tab) === '.app-out', [await workers(tab), await copies(tab), await shown(tab)]);

  // How to install it is a page of its own (the_app, in tools/site_pages.py), with a button where the browser offers to.
  const page = () => tab.evaluate(() => ({ button: !document.querySelector('#get').hidden, says: document.querySelector('#say').textContent, steps: !document.querySelector('.text').hidden }));
  await tab.click('.app-out a[href="app"]'); await tab.waitForURL(site.url + 'app');
  await until("the browser's offer to install it", async () => (await page()).button);
  const press = await tab.evaluate(async () => {
    let asked = 0;
    const e = Object.assign(new Event('beforeinstallprompt', { cancelable: true }), { prompt: async () => { asked++; }, userChoice: Promise.resolve({ outcome: 'dismissed' }) }), b = document.querySelector('#get');
    dispatchEvent(e); b.click(); b.click(); await new Promise((r) => setTimeout(r, 50));
    return { asked, held: e.defaultPrevented, gone: b.hidden };
  });
  check('the install button comes with the offer, and a press takes it up, once', press.asked === 1 && press.held && press.gone, press);
  await tab.evaluate(() => dispatchEvent(new Event('appinstalled'))); const done = await page();
  check('once the app is installed, its page says so instead of how to', !done.button && !done.steps && /is installed/.test(done.says), done);

  await cdp.send('PWA.install', { manifestId: site.url, installUrlOrBundleUrl: site.url });
  await cdp.send('PWA.openCurrentPageInApp', { manifestId: site.url });
  await until('the page to move into the app', () => shown(tab).catch(() => '').then((s) => s === '.app-in')).catch(() => {}); // it's another page by then: the look can fall between the two
  check("its page, moved into the app's window, gives way to the radio, which says how the app works", await shown(tab) === '.app-in' && tab.url() === site.url, [await shown(tab), tab.url()]);
  const launch = (url) => cdp.send('PWA.launch', { manifestId: site.url, ...(url ? { url } : {}) });
  await launch();
  const app = await until("the app's window", () => ctx.pages().find((p) => p !== tab && p.url() === site.url));
  await ready(app);
  await app.evaluate(() => { window.MARK = 1; });
  await launch(site.url + '#AM=640,1110,900');
  await until("the link's question", () => app.evaluate(() => !document.querySelector('.link-box').hidden)).catch(() => {});
  const asks = await app.evaluate(() => [window.MARK, document.querySelector('.link-box').hidden, location.href]);
  check('opened again by a link to a set of presets, it stays as it is and asks whether to use them', asks[0] === 1 && !asks[1] && asks[2] === site.url && ctx.pages().length === 2, asks);
  const dial = () => app.evaluate(() => [window.MARK, window.SKY.R.band, Math.round(window.SKY.R.f[window.SKY.R.band] * 10) / 10, location.href]).then(String);
  for (const [link, want] of [['1240', 'AM,1240'], ['#93.3', 'FM,93.3'], ['640/', 'AM,640']]) {
    await launch(site.url + link);
    await until('the needle to get there', async () => await dial() === `1,${want},${site.url}`, 5000).catch(() => {});
    check(`and by a station's address, ${link}, it tunes there as it is`, await dial() === `1,${want},${site.url}` && ctx.pages().length === 2, await dial());
  }
  for (const [link, title] of [['about', 'About'], ['updates.html', 'Updates']]) { // the second as links had it until 31 Dec 2026
    await launch(site.url + link);
    await until('the page the link names', async () => (await over(app)).page === title).catch(() => {});
    const named = [await over(app), await app.evaluate(() => window.MARK), app.url()];
    check(`and by a link to another of the site's pages, ${link}, it has that over the radio`, named[0].page === title && named[1] === 1 && named[2] === site.url, named);
  }
  await ctx.close(); site.close();
}

// ---- The site's other pages, over the radio in the app (src/page/02-pages.js), and each way back to it.
async function pages() {
  const site = await serve(DIST), base = site.url; site.status['/sw.js'] = 404; // with no copy of the site, a page that can't be had can be tried
  const ctx = await chrome('pages', '--app=' + base), app = ctx.pages()[0];
  await ctx.route(/^https:\/\/archive\.org\//, (r) => (/\/download\//.test(r.request().url()) ? r.fulfill({ status: 200, contentType: 'audio/wav', body: SILENCE }) : r.fulfill({ status: 200, body: '{}' })));
  // This window's page is loaded before anything can be said to it (tools/no_popups.js), so a pop-up over it is closed here.
  await ready(app); await app.evaluate(() => { document.querySelector('#pop').close(); window.MARK = 1; window.SKY.power(true); }); await until('a station', () => app.evaluate(() => !!window.SKY.TUNED));
  const radio = () => app.evaluate(() => ({ plays: window.MARK === 1 && window.SKY.R.on, y: Math.round(scrollY), dial: window.SKY.R.f.AM, focus: document.activeElement.getAttribute('href') || document.activeElement.id, left: !!(history.state || document.querySelector('#over iframe')) }));
  const comes = async (name) => { await until(name, async () => (await over(app)).page === name).catch(() => {}); return over(app); }, goes = async () => { await comes(''); await until('the radio', async () => !(await radio()).left).catch(() => {}); await sleep(300); return radio(); };
  const frame = () => app.frames().find((f) => f.parentFrame()), foot = (page) => app.click(`footer nav a[href="${page}"]`);

  await app.click('.parts a[href="about"]');
  const call = await app.evaluate(() => window.SKY.TUNED.call); await comes('About'); await until('the bar', async () => (await over(app)).bar.startsWith(call)).catch(() => {});
  const about = await over(app), under = await radio();
  check("in the app, About opens over the radio, which plays on, under a bar with the station's name", about.page === 'About' && about.bar.startsWith(call) && under.plays, [about, under]);
  // A page is shown as it begins to come (look, in src/page/02-pages.js), when there may be too little of it to scroll: the
  // keys wait for the rest. Pressed before that, on a busy machine, they did nothing (CI, 29 Dec 2026).
  await until('the whole page', () => frame().evaluate(() => document.readyState === 'complete'));
  await app.keyboard.press('PageDown'); await app.keyboard.press('ArrowRight'); await until('it to scroll', () => frame().evaluate(() => scrollY > 100)).catch(() => {});
  const read = [await frame().evaluate(() => scrollY), (await radio()).dial];
  check('the keyboard scrolls it, and leaves the dial alone', read[0] > 100 && read[1] === under.dial, [read, under]);
  await app.keyboard.press('Escape');
  const back = [await goes()];
  await foot('stations'); await comes('Stations'); const from = (await radio()).y;
  await app.click('#overShut'); back.push(await goes());
  await foot('stations'); await comes('Stations'); await app.goBack(); back.push(await goes());
  check('Escape, Close and the phone\'s Back each go back to the radio as it was, and leave nothing behind', back.every((r) => r.plays && !r.left) && back[0].focus === 'about' && from > 1000 && Math.abs(back[1].y - from) < 3 && Math.abs(back[2].y - from) < 3, [from, back]);

  await foot('stations'); const first = await comes('Stations');
  await frame().click('nav a[href="updates"]'); const next = await comes('Updates');
  await frame().click('nav a[href="./#radio"]'); const top = await goes();
  await foot('about'); await comes('About'); await frame().click('main a[href="./#dial"]'); const wall = await goes(), at = await app.evaluate(() => Math.round(document.getElementById('dial').getBoundingClientRect().top));
  check('its links to the other pages open in its place, as one step in the history', next.page === 'Updates' && next.steps === first.steps, [first, next]);
  check('those to the radio, and to a place on its page, go there', top.plays && !top.left && top.y < 5 && wall.plays && !wall.left && Math.abs(at) < 5, [top, wall, at]);
  // The fine print, linked in the radio's own foot: two pages, and a part of About. And Press, after it.
  const print = [];
  for (const [href, title, id] of [['privacy', 'Privacy policy'], ['terms-of-use', 'Terms of use'], ['about#takedown', 'About', 'takedown'], ['press', 'Press']]) {
    await app.click(`footer a[href="${href}"]`); const { page } = await comes(title); let y = 0;
    if (id) await until('the place on it', async () => { y = await frame().evaluate((i) => (document.readyState === 'complete' ? Math.round(document.getElementById(i).getBoundingClientRect().top) : 1e9), id); return y >= 0 && y < 60; }).catch(() => {});
    await app.click('#overShut'); const left = await goes(); print.push([page, y, left.plays && !left.left]);
  }
  check("the fine print and Press in the radio's foot open over it too, and Takedown requests at its place on About", print.map(([p]) => p).join() === 'Privacy policy,Terms of use,About,Press' && print.every(([, y, ok]) => ok && y >= 0 && y < 60), print);
  // What Press gives a writer to save is a file, not a page: it comes down by its own name, and the radio plays on under the page.
  const open = ctx.pages().length; await app.click('footer a[href="press"]'); await comes('Press');
  const [file] = await Promise.all([app.waitForEvent('download', { timeout: 8000 }).catch(() => null), frame().click('.shots .save')]);
  check('a picture on Press is saved by its own name, with the page and the radio left as they are', file && file.suggestedFilename() === 'needle-and-dial-computer.jpg' && (await over(app)).page === 'Press' && (await radio()).plays && ctx.pages().length === open, file && file.suggestedFilename());
  await app.click('#overShut'); await goes(); await foot('about'); await comes('About');
  const [away] = await Promise.all([ctx.waitForEvent('page', { timeout: 5000 }).catch(() => null), frame().click('footer a[href="https://archive.org/donate"]')]);
  check('and those off the site take a window of their own', away && (await over(app)).page === 'About' && (await radio()).plays, away && away.url());
  // The RSS feed, which a browser shows as a page (tools/feed.py), from the radio's own footer and from a page over it.
  await app.click('#overShut'); await goes(); const windows = ctx.pages().length;
  await app.click('footer .follow a[href="feed.xml"]'); const feed = await comes('Follow by RSS'), playing = await radio();
  await frame().click('a[href="updates"]'); const posts = await comes('Updates');
  await frame().click('.rss a'); const again = await comes('Follow by RSS');
  await frame().click('a[href="./#radio"]'); const home = await goes();
  check('the RSS feed lies over it too, with its ways to Updates and back, and the radio plays on', [feed, again].every((f) => f.page === 'Follow by RSS') && playing.plays && posts.page === 'Updates' && posts.steps === feed.steps && home.plays && !home.left && ctx.pages().length === windows, [feed, playing, posts, again, home]);
  // A new station's post on Updates ends with a ticket to it (tools/site_pages.py). A press on one goes back to the radio, at the
  // top of its page, on and at that station. The posts wait for their days, so one is brought out here, for Laugh Line.
  await foot('updates'); await comes('Updates'); await until('the whole page', () => frame().evaluate(() => document.readyState === 'complete')); await app.evaluate(() => window.SKY.power(false));
  await frame().evaluate(() => { const a = document.querySelector('.tune'); a.closest('article').hidden = false; a.setAttribute('href', './#1240'); }); await frame().click('.tune');
  const there = await goes(); await until('the needle to get there', async () => (await radio()).dial === 1240, 5000).catch(() => {}); const tuned = await radio();
  check('a ticket on Updates goes back to the radio, on and at its station', !there.left && tuned.plays && tuned.dial === 1240 && tuned.y < 60 && ctx.pages().length === windows, [there, tuned]);
  // So does Tune in on Stations. The pages leave the way to the app's own page out of their top here, where it's installed.
  await foot('stations'); await comes('Stations'); const ways = await frame().evaluate(() => [...document.querySelectorAll('.top li')].filter((x) => x.checkVisibility()).map((x) => x.textContent).join(', '));
  await frame().click('[data-key="whodunit"] .to'); const then = await goes(); await until('the needle to get there', async () => (await radio()).dial === 640, 5000).catch(() => {}); const at640 = await radio();
  check('Tune in on Stations does too, and the pages\' top has no App', !then.left && at640.plays && at640.dial === 640 && at640.y < 60 && ctx.pages().length === windows && ways === 'Radio, About, Updates, Stations', [then, at640, ways]);
  await foot('about'); await comes('About');

  // A recording just told to play says that it does a moment later, and the radio takes that for a press on the phone's own
  // play button: a pause that came in between was undone by it (CI, 2 Jan 2027). So it's paused at each look until the bar says so.
  await app.evaluate(() => { window.SKY.SLEEP.touched -= 3600; }); const pause = () => app.evaluate(() => { window.SKY.A.held = true; window.SKY.A.el.pause(); });
  await until('the bar to say so', async () => /Paused/.test((await over(app)).bar) || (await pause(), false)).catch(() => {}); const { bar } = await over(app);
  // Each recording here is a second long, and at its end the player stands paused until the next one starts, a moment
  // later: a look in that moment took the radio for a paused one (CI, 30 Dec 2026). So it's looked at again until it plays.
  let woke; const plays = async () => { woke = await app.evaluate(() => ({ since: Date.now() / 1000 - window.SKY.SLEEP.touched, held: window.SKY.A.held, paused: window.SKY.A.el.paused })); return !woke.held && !woke.paused; };
  await frame().click('h1'); await sleep(300); await until('the radio to play', plays, 3000).catch(() => {});
  check('a press on it counts as one on the radio, for the sleep timer and for a radio the phone paused', /Paused/.test(bar) && woke.since < 60 && !woke.held && !woke.paused, [bar, woke]);
  site.down = true; await frame().click('nav a[href="stations"]');
  await until('it to say so', async () => /didn’t come/.test((await over(app)).page)).catch(() => {}); const lost = await over(app);
  site.down = false; await app.click('#overShut'); await goes();
  check("one that can't come says so, and the radio plays on", /didn’t come/.test(lost.page) && (await radio()).plays, lost);

  // Off, with a newer build out: it loads once the page is closed, not from under someone reading.
  await foot('updates'); await comes('Updates'); await app.evaluate(() => window.SKY.power(false));
  site.put['/version.json'] = Buffer.from('{"build": "newer"}');
  await app.evaluate(() => document.dispatchEvent(new Event('visibilitychange'))); await sleep(1200);
  const reading = [(await over(app)).page, await app.evaluate(() => window.MARK)];
  await app.click('#overShut'); await app.waitForFunction(() => !window.MARK && window.SKY, null, { timeout: 20000 }).catch(() => {});
  check('a newer build waits until the page is closed', reading.join() === 'Updates,1' && await app.evaluate(() => !window.MARK), reading);
  delete site.put['/version.json'];
  await app.goto(base + 'updates'); await ready(app); const alone = await comes('Updates'), url = app.url();
  await frame().click('nav a[href="./#radio"]'); await comes('');
  check('opened on one of the pages, by a link from elsewhere, the app has it over the radio, in the one window', alone.page === 'Updates' && url === base && (await over(app)).page === '' && ctx.pages().filter((p) => p.url().startsWith(base)).length === 1, [alone, url, ctx.pages().map((p) => p.url())]);
  await ctx.close(); site.close();
}

// ---- A browser that can't be told what to leave alone; and a tab the app has just been installed from.
async function tabs() {
  const site = await serve(DIST), ctx = await chrome('other'), tab = ctx.pages()[0];
  const installed = () => tab.evaluate(() => { dispatchEvent(new Event('appinstalled')); });
  site.put['/sw.js'] = Buffer.concat([Buffer.from('delete self.InstallEvent;\n'), fs.readFileSync(path.join(DIST, 'sw.js'))]);
  await go(tab, site.url);
  await installed();
  await until('the log to say so', async () => /the app keeps no copy of the site here/.test(await log(tab))).catch(() => {});
  check('a browser with no static routes gets no worker and keeps no copy, and the log says so', /the app keeps no copy of the site here/.test(await log(tab)) && !(await workers(tab)).length && !(await copies(tab)).length, [await workers(tab), await copies(tab)]);
  delete site.put['/sw.js'];
  await go(tab, site.url); await installed(); await taken(tab, copyOf(DIST).name);
  check('once the app is installed, a tab with the radio has the copy taken for it', /installed as an app/.test(await log(tab)));
  await ctx.close(); site.close();
}

// ---- The app and its copy.
async function keeping() {
  const site = await serve(DIST), COPY = copyOf(DIST), base = site.url;
  // the worker, and two lines ahead of it: one lists what comes to it, and one puts it to sleep for as many ms as it's told
  const witness = (dir) => Buffer.concat([Buffer.from(`const SEEN = []; self.addEventListener('fetch', (e) => SEEN.push(e.request.method + ' ' + e.request.url));
self.addEventListener('message', (e) => { if (e.data) for (const t = Date.now(); Date.now() - t < e.data;); else e.ports[0].postMessage(SEEN); });\n`), fs.readFileSync(path.join(dir, 'sw.js'))]);
  const seen = (page) => page.evaluate(() => new Promise((ok) => { const c = new MessageChannel(); c.port1.onmessage = (e) => ok(e.data); navigator.serviceWorker.controller.postMessage(0, [c.port2]); }));
  site.put['/sw.js'] = witness(DIST);
  let ctx = await chrome('app', '--app=' + base), app = ctx.pages()[0];
  await ready(app); await taken(app, COPY.name);
  const has = (await holds(app, COPY.name)).map((u) => u.slice(base.length) || './').sort();
  check(`the app keeps a copy of the site, whole: ${COPY.files.length} files`, has.join() === COPY.files.map(([f]) => f).sort().join(), has.length);

  // Listening, with the worker there: two stations, the second tuned in with the worker asleep, and then by hand each kind
  // of thing the page asks for as it plays, and a poster, which does wait for the worker. The Archive is stood in for only
  // here, as a route turns the browser's own cache off for the page.
  await ctx.route(/^https:\/\/archive\.org\//, (r) => (/\/download\//.test(r.request().url()) ? r.fulfill({ status: 200, contentType: 'audio/wav', body: SILENCE }) : r.fulfill({ status: 200, body: '{}' })));
  await ctx.route('https://cloudflareinsights.com/**', (r) => r.fulfill({ status: 204 })); // where the live site's pages send a visit (src/count.js)
  await go(app, base);
  await app.evaluate(() => { window.SKY.power(true); });
  await sleep(2000);
  const how = await app.evaluate(async ([takes, part]) => {
    const records = () => performance.getEntriesByType('resource').filter((r) => r.name.startsWith('https://archive.org/download/') && r.initiatorType === 'audio').length, before = records();
    // The second has a recording on with ten seconds or more of it to go: at the top of the hour most read their call letters
    // first, and ask the Archive for nothing until they have (CI, 2 Jan 2027). One cut from a longer tape comes by its bytes.
    const { SCH, STATIONS, clock, TUNED } = window.SKY, on = (x) => { const t = (Date.now() + clock.off + clock.shift) / 1000, c = SCH.at(x, t); return x !== TUNED && !!c.seg.f && !c.seg.cut && c.start + c.seg.d > t + 10; };
    let S; for (const t = performance.now(); !(S = STATIONS.find(on)) && performance.now() - t < 20000;) await new Promise((r) => setTimeout(r, 250));
    navigator.serviceWorker.controller.postMessage(6000);
    const t0 = performance.now(), out = []; window.SKY.sweepTo(S.band, S.f, 1);
    const ask = async (url, opt) => { try { return (await fetch(url, opt)).status; } catch (e) { return 'failed'; } };
    for (const [url, opt] of [['./?t=1', { method: 'HEAD' }], ['version.json?t=1', { cache: 'no-store' }], [takes[0]], [takes[1]], [part], ['icons/stations/whodunit.jpg'], ['https://archive.org/download/a/b.mp3', { mode: 'no-cors' }], ['https://cloudflareinsights.com/cdn-cgi/rum', { method: 'POST', mode: 'no-cors' }]]) out.push(await ask(url, opt));
    while (records() === before && performance.now() - t0 < 5000) await new Promise((r) => setTimeout(r, 50));
    const asleep = { heard: records() - before, ms: Math.round(performance.now() - t0) };
    asleep.poster = await ask('posters/plain-plates.webp'); asleep.then = Math.round(performance.now() - t0);
    const by = {}; for (const r of performance.getEntriesByType('resource')) { const k = r.name.replace(location.origin, '').split('/').slice(0, 2).join('/').split('?')[0]; by[k] = [...new Set([...(by[k] || []), r.workerFinalSourceType || ''])].sort(); }
    return { out, by, asleep };
  }, [[COPY.files.find(([f]) => /trouble/.test(f))[0], 'audio/announcements/whodunit/' + fs.readdirSync(path.join(DIST, 'audio', 'announcements', 'whodunit')).find((f) => /^legal/.test(f))], COPY.files.find(([f]) => /^parts/.test(f))[0]]);
  const came = (await seen(app)).map((x) => x.replace(base, '/')), odd = came.filter((x) => !/^GET \/($|app\.webmanifest$|(fonts|posters)\/)/.test(x));
  check(`with the radio on, nothing it plays or asks for as it plays goes through the worker (${came.length} requests did, all pages, type and posters)`, came.length > 3 && !odd.length && how.out.join() === '200,200,200,200,200,200,0,0', [odd, how.out]);
  check('nor waits for a worker that is asleep: a station tuned in then plays', how.asleep.heard > 0 && how.asleep.ms < 4500 && how.asleep.then > 5500, how.asleep);
  check("the schedule comes from the copy", ['weeks', 'parts'].every((k) => how.by['/' + k].join() === 'cache'), how.by);

  // The site down: the radio opens from the copy, in its type, with its posters, and so do the pages beside it.
  const opens = async (page) => {
    await until('the posters', () => page.evaluate(() => performance.getEntriesByType('resource').some((r) => /posters\/.*\.webp/.test(r.name)))).catch(() => {});
    return page.evaluate(async () => { await document.fonts.ready; return { type: [...document.fonts].some((f) => f.status === 'loaded'), stations: window.SKY.STATIONS.length, poster: await new Promise((ok) => { const im = new Image(); im.onload = () => ok(true); im.onerror = () => ok(false); im.src = 'posters/whodunit.webp'; }), take: (await fetch(JSON.parse(document.getElementById('announcements').textContent).whodunit.trouble[0].file)).status }; });
  };
  const whole = (o) => o.type && o.stations > 10 && o.poster && o.take === 200;
  await ctx.close(); site.down = true;
  ctx = await chrome('app', '--app=' + base); app = ctx.pages()[0];
  await ready(app);
  const cold = await opens(app);
  check('started with the site down, the app opens from its copy: its type, posters, stations and "please stand by"', whole(cold), cold);
  for (const [link, title] of [['stations', 'Stations'], ['about.html', 'About']]) {
    await app.goto(base + link); await ready(app);
    await until(title, async () => (await over(app)).page === title).catch(() => {});
    check(`and so do the site's other pages, over the radio, by ${link}`, (await over(app)).page === title && app.url() === base, [await over(app), app.url()]);
  }
  await ctx.setOffline(true); await go(app, base);
  const card = await app.evaluate(() => document.querySelector('#card .ptitle').textContent);
  check('with the device offline, the card says so', card === 'This device is offline.', card);
  await ctx.setOffline(false);

  // The site back, with a page that isn't the copy's: a good answer in time is what counts.
  const now = build('now', signed('now'));
  Object.assign(site, { down: false, root: now });
  site.put['/sw.js'] = witness(DIST);
  const from = async (f) => { await forget(ctx, app); await f(); await ready(app); return buildOn(app); };
  const plain = () => app.goto(base), again = () => app.reload();
  const good = await from(plain);
  site.slow['/'] = 6000;
  const slow = await from(plain), reload = await from(again);
  delete site.slow['/']; site.status['/'] = 503;
  const failing = await from(plain);
  delete site.status['/'];
  check("the site's own page is shown when it comes; the copy's when it's slow or failing", good === 'now' && slow === 'first' && failing === 'first', { good, slow, failing });
  check('a reload waits longer for the site', reload === 'now', reload);

  await ctx.close(); site.close();
}

// ---- From one build to the next: a new one, one half up, a preview's beside it, and the switch turned off.
async function renewing() {
  const site = await serve(DIST), base = site.url, ctx = await chrome('renewed', '--app=' + base), app = ctx.pages()[0], FIRST = copyOf(DIST);
  const told = async () => (await log(app)).split('\n').flatMap((l) => /the app [^:]*copy.*/.exec(l) || []); // what the log says of the copy
  await ready(app); await taken(app, FIRST.name); await until('the log to say so', async () => (await told()).some((l) => /has its new copy/.test(l))).catch(() => {});
  const first = await told();
  // A new build, with a page, a poster and the page beside it changed: opened, the app shows it at once, and takes those.
  const two = build('two', { ...signed('two'), 'about.html': (b) => Buffer.concat([b, Buffer.from('\n')]), 'posters/whodunit.webp': (b) => Buffer.concat([b, Buffer.from('\0')]) }), TWO = copyOf(two);
  const open = async () => { await forget(ctx, app); await go(app, base); return buildOn(app); };
  Object.assign(site, { root: two, log: [] });
  const shows = await open();
  await taken(app, TWO.name); await until('the old copy to go', async () => (await copies(app)).length === 1).catch(() => {});
  const fetched = site.log.filter((x) => x.copying && x.status === 200).map((x) => x.path).sort(), left = await copies(app);
  const said = (await told()).slice(-3);
  check('a new build is shown as the app opens, and its copy fetches only what changed', shows === 'two' && fetched.every((p) => ['/', '/about', '/posters/whodunit.webp'].includes(p)) && fetched.includes('/about') && left.join() === TWO.name, { shows, fetched, left });
  check('and the log says so, as it did of the first, each thing once', first.join() === 'the app is taking a copy of the site,the app has its new copy of the site' && said.join() === `the app has its copy of the site,${first.join()}`, [first, said]);
  site.down = true;
  check('with the site down after it, the app opens as the new build', await open() === 'two');
  site.down = false;

  // The next build half up: its list of files is there, and its page isn't yet.
  const three = build('three', signed('three')), THREE = copyOf(three);
  Object.assign(site, { root: three, put: { '/': fs.readFileSync(path.join(two, 'index.html')) } });
  const half = await open();
  await until('the log to say the copy came short', async () => /the copy of the site didn’t come whole/.test(await log(app))).catch(() => {});
  site.down = true;
  const kept = await open();
  Object.assign(site, { down: false, put: {} });
  check('a build only half up is left for later, and the copy before it stays whole', half === 'two' && kept === 'two' && (await copies(app)).includes(TWO.name), [half, kept, await copies(app)]);
  const then = await open();
  await taken(app, THREE.name); await until('the old copy to go', async () => (await copies(app)).length === 1).catch(() => {});
  check('once it is all up, the app takes it', then === 'three' && (await copies(app)).join() === THREE.name, [then, await copies(app)]);

  // A branch's preview, under the site: an app of its own, that keeps a copy of its own and leaves the site's be.
  const four = build('four', signed('four')), other = build('other', signed('other'), { slug: 'a-branch' }), FOUR = copyOf(four), OTHER = copyOf(other), its = JSON.parse(fs.readFileSync(path.join(other, 'app.webmanifest'), 'utf8'));
  fs.mkdirSync(path.join(four, 'preview')); fs.symlinkSync(other, path.join(four, 'preview', 'a-branch'));
  Object.assign(site, { root: four });
  await go(app, base + 'preview/a-branch/'); await taken(app, OTHER.name);
  const both = await copies(app), who = await buildOn(app);
  await open(); await taken(app, FOUR.name); await until('the old copy to go', async () => !(await copies(app)).includes(THREE.name)).catch(() => {});
  const after = await copies(app), w = await workers(app);
  check("a branch's preview is an app of its own, with a copy of its own, and neither touches the other's", its.id === '/preview/a-branch/' && /preview/.test(its.name) && who === 'other' && both.join() === [OTHER.name, THREE.name].sort().join() && after.join() === [FOUR.name, OTHER.name].sort().join() && w.length === 2, [its.id, its.name, who, both, after, w]);

  // offline: false in src/site.json; and then the build before's page, from a browser's cache say, still asking for a copy.
  const five = build('five', signed('five'), { offline: false }), gone = async () => (await copies(app)).join() === OTHER.name && (await workers(app)).join() === '/preview/a-branch/ activated';
  fs.mkdirSync(path.join(five, 'preview')); fs.symlinkSync(other, path.join(five, 'preview', 'a-branch'));
  Object.assign(site, { root: five });
  const off = [await open()];
  await until('the copy and its worker to go', gone).catch(() => {});
  off.push(await gone(), await copies(app), await workers(app));
  site.put['/'] = fs.readFileSync(path.join(four, 'index.html'));
  off.push(await open());
  await until('the worker it asks for to come and go', async () => /has its new copy|didn’t come whole/.test(await log(app))).catch(() => {}); await until('nothing to be left of it', gone).catch(() => {});
  off.push(await gone(), await copies(app), await workers(app));
  check("the switch in src/site.json takes the site's copy and its worker off again, and leaves a preview's", off[0] === 'five' && off[1] && off[4] === 'four' && off[5], off);
  await ctx.close(); site.close();
}

(async () => {
  const t0 = Date.now(), parts = [installing, pages, tabs, keeping, renewing], all = await Promise.allSettled(parts.filter((f) => !process.env.ND_ONLY || process.env.ND_ONLY.split(' ').includes(f.name)).map((f) => f()));
  for (const r of all) if (r.status === 'rejected') check('it ran to its end', false, r.reason.stack || String(r.reason));
  check('no page failed along the way', !errors.length, errors);
  fs.rmSync(TMP, { recursive: true, force: true });
  const bad = results.filter((ok) => !ok).length;
  console.log(`${bad ? `${bad} of ${results.length} failed` : `all ${results.length} passed`} in ${Math.round((Date.now() - t0) / 1000)} s`);
  process.exit(bad ? 1 : 0);
})();
