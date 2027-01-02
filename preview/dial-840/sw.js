// SPDX-License-Identifier: MPL-2.0
// The app's copy of the site (docs/app.md): the service worker that lets Needle & Dial, put on a phone or a computer as
// an app, open with no connection, or with one too slow to wait for. Only the installed app asks for it
// (src/page/02-app.js), so someone listening in a browser has no worker and no copy. tools/app.py writes the build's
// list of files in where it says COPY, and the whole beside the page, as sw.js.
//
// It must never come between the radio and its sound. A phone puts a worker to sleep once its app is in the background,
// and what the page asks for through a sleeping worker doesn't come until the app is opened again. So, as it's installed,
// it hands the browser rules for what to fetch without it (static routes): everything the radio plays, and everything it
// asks for while it plays. A browser that takes no such rules gets no worker, and its app needs a connection to open.
if (!self.InstallEvent || !InstallEvent.prototype.addRoutes) throw new Error('this browser has no static routes'); // Safari before 27 has neither

const COPY = {"name":"needle-dial:/preview/dial-840/:9269a74d8113d688","files":[["./","8e4b6bbfd0707bbd"],["about","1fd8e581b3d1a034"],["updates","98de2be04b21f447"],["stations","5d1f9bb01d62f650"],["app","fd0ceff764923524"],["privacy","3016419f7826d775"],["terms-of-use","8c1cda8ef7c19a1a"],["press","baadb67eade67be7"],["weeks/0ca63b624ed3228d.json","0ca63b624ed3228d"],["parts/4ff19eddb297a053.json","4ff19eddb297a053"],["parts/e42488363c8a7ea6.json","e42488363c8a7ea6"],["parts/ea638dc00a4990df.json","ea638dc00a4990df"],["parts/8844ba3dbecfe955.json","8844ba3dbecfe955"],["parts/716c5497d2496837.json","716c5497d2496837"],["parts/ca8b774e962168df.json","ca8b774e962168df"],["parts/b203e71c355bdedf.json","b203e71c355bdedf"],["parts/dfe0ad0765dfbbb3.json","dfe0ad0765dfbbb3"],["parts/77104903165615e5.json","77104903165615e5"],["parts/5ebdd37a09fb521b.json","5ebdd37a09fb521b"],["parts/c0cf7aba76fd878d.json","c0cf7aba76fd878d"],["parts/1f6533f22925092e.json","1f6533f22925092e"],["parts/73a88dd6a6e69420.json","73a88dd6a6e69420"],["parts/68e7328f887f6bf1.json","68e7328f887f6bf1"],["jukebox/f2611b10fbf14912.json","f2611b10fbf14912"],["weeks/0be470b63d8d7610.json","0be470b63d8d7610"],["parts/444574b67c5f7ae1.json","444574b67c5f7ae1"],["parts/45efaf2234e63fe2.json","45efaf2234e63fe2"],["parts/d5c5a8a281c599b4.json","d5c5a8a281c599b4"],["parts/b6c4f6c39bbc180a.json","b6c4f6c39bbc180a"],["parts/9ee887048ed19c3c.json","9ee887048ed19c3c"],["parts/28707c961e643c58.json","28707c961e643c58"],["parts/28773218c726b756.json","28773218c726b756"],["parts/c00de479e244a396.json","c00de479e244a396"],["parts/6315a044cc0c4e19.json","6315a044cc0c4e19"],["parts/090703b2d42e03d1.json","090703b2d42e03d1"],["parts/c0b38145a0078e10.json","c0b38145a0078e10"],["parts/5960ebb7696b64bd.json","5960ebb7696b64bd"],["parts/a554c305622e157b.json","a554c305622e157b"],["parts/b596af6ae85e7310.json","b596af6ae85e7310"],["parts/0b1b0dd0e8508d8a.json","0b1b0dd0e8508d8a"],["parts/69f15b0ef539c85a.json","69f15b0ef539c85a"],["jukebox/bf6310e698aec061.json","bf6310e698aec061"],["fonts/archivo-italic-latin.woff2","c80a638b882b1ae7"],["fonts/archivo-latin-ext.woff2","752cb1531bcca40a"],["fonts/archivo-latin.woff2","df27a96da8fb46b9"],["posters/am1562-call.svg","cd1d0a88845d7bfe"],["posters/am1562-night.webp","3d7e07d42c1ec890"],["posters/am1562-plates.webp","3bdb3854747c2cbb"],["posters/am1562-stamp-night.webp","782a18b17a37b3a5"],["posters/am1562-stamp.webp","4cf353a7e9c11c5a"],["posters/am1562.webp","5e2255430f6f6c81"],["posters/am558-call.svg","e95101b8ebed3c9c"],["posters/am558-night.webp","7d7c88c4e9cd02c5"],["posters/am558-plates.webp","4f5ec500fa8f4a73"],["posters/am558-stamp-night.webp","e81e3543dcd034a0"],["posters/am558-stamp.webp","aee4e089ef803d48"],["posters/am558.webp","5c5e0d402cb7edc0"],["posters/fm879-call.svg","45d3cc1f93f2bfee"],["posters/fm879-night.webp","dba57687cff5e538"],["posters/fm879-plates.webp","760fe7291eb1e2ac"],["posters/fm879-stamp-night.webp","e90398394ee4200c"],["posters/fm879-stamp.webp","9869ed9bbeee2881"],["posters/fm879.webp","df621ee5da61eee4"],["posters/fm945-call.svg","0d650680861e7349"],["posters/fm945-night.webp","38e362ab3a16866e"],["posters/fm945-plates.webp","caa2bd5a724f3493"],["posters/fm945-stamp-night.webp","9c3a0ed474fe35e2"],["posters/fm945-stamp.webp","e3a01fd8b856d28f"],["posters/fm945.webp","42e0548770a54bf2"],["posters/freeform-call.svg","8206e60d84650995"],["posters/freeform-night.webp","d2c3fe6f21da4e34"],["posters/freeform-plates.webp","60ec1292343138d1"],["posters/freeform-stamp-night.webp","7a9071ce4655ef7d"],["posters/freeform-stamp.webp","b13b010837865bcf"],["posters/freeform.webp","1350beb560c8df35"],["posters/grain.webp","4d401d14a8ca4a18"],["posters/gramophone-call.svg","fc3c87237ae0b523"],["posters/gramophone-night.webp","64bb302aae5e6183"],["posters/gramophone-plates.webp","c78dc2efb3e5edc8"],["posters/gramophone-stamp-night.webp","4780e254f83a54d5"],["posters/gramophone-stamp.webp","62d1c9f6009d4803"],["posters/gramophone.webp","405a9fc9d9664c78"],["posters/jukebox-call.svg","cd1b1df546a96782"],["posters/jukebox-night.webp","eb08591df0c73920"],["posters/jukebox-plates.webp","5b0b7a587c069e29"],["posters/jukebox-stamp-night.webp","78b97823be425f3b"],["posters/jukebox-stamp.webp","0231efcf38d4998b"],["posters/jukebox.webp","088362964f1713e3"],["posters/kotw-call.svg","3498c5d1b423ab58"],["posters/kotw-night.webp","f766bd5bf7e5dedd"],["posters/kotw-plates.webp","29500b34f4d1626b"],["posters/kotw-stamp-night.webp","31977b74833a380b"],["posters/kotw-stamp.webp","1565ff6d16356dc7"],["posters/kotw.webp","3db90248057afcfa"],["posters/laugh-call.svg","25c75df090a0f212"],["posters/laugh-night.webp","a4b1ba9b4d7e1bd4"],["posters/laugh-plates.webp","e937e726c412d2a3"],["posters/laugh-stamp-night.webp","dab8823b621a7758"],["posters/laugh-stamp.webp","315aea5bf6b0cb79"],["posters/laugh.webp","704d061abbe5a36a"],["posters/mark-night.webp","4f3e34366f2a9283"],["posters/mark.webp","f89aed2d37ae0fcc"],["posters/midnight-call.svg","2761e4a5e1eaf864"],["posters/midnight-night.webp","13900634cd26bed5"],["posters/midnight-plates.webp","b9d65490f120a933"],["posters/midnight-stamp-night.webp","d0ed60c3854dd4b7"],["posters/midnight-stamp.webp","4bb24a96e7659ea0"],["posters/midnight.webp","bf79b12e50821d15"],["posters/mission-call.svg","3faf03046a056d81"],["posters/mission-night.webp","f8077aaca2ea5fce"],["posters/mission-plates.webp","e7e89a1bb849edf5"],["posters/mission-stamp-night.webp","5177b5d1f1eab362"],["posters/mission-stamp.webp","251faec59c7e9de7"],["posters/mission.webp","ea01427da49d4829"],["posters/nocturne-call.svg","4156b30280e9bcb7"],["posters/nocturne-night.webp","64c026167bf1b88b"],["posters/nocturne-plates.webp","5577feb8137ecc5b"],["posters/nocturne-stamp-night.webp","6fcc32094d917920"],["posters/nocturne-stamp.webp","87b20f891c5638d0"],["posters/nocturne.webp","329cebd93abe9a81"],["posters/numbers-call.svg","b392046d96d1692b"],["posters/numbers-night.webp","2c7156b68a9617f1"],["posters/numbers-plates.webp","4be783145bb338e2"],["posters/numbers-stamp-night.webp","84d2a265e93809f1"],["posters/numbers-stamp.webp","00d9ecb1bb8f317f"],["posters/numbers.webp","82f8f1e3bfa4aaa2"],["posters/page-about-night.webp","dcd310cb3200df6b"],["posters/page-about.webp","e8b7874ca9a6097c"],["posters/page-app-night.webp","52f1fcfcc748f765"],["posters/page-app.webp","f289d5949702347e"],["posters/page-lost-night.webp","11155f15eef6b908"],["posters/page-lost.webp","17483339e6ef6dbd"],["posters/page-press-night.webp","4f2b8d9e2f9cee1e"],["posters/page-press.webp","d46dd20694cf5486"],["posters/page-privacy-night.webp","219c329ac4f89f22"],["posters/page-privacy.webp","243b549ab2aa4f24"],["posters/page-stations-night.webp","0e2e209336941480"],["posters/page-stations.webp","bcf743aeccf6ff4b"],["posters/page-terms-of-use-night.webp","e6702d92448f1141"],["posters/page-terms-of-use.webp","4631702694e85186"],["posters/page-updates-night.webp","1cab440629747ede"],["posters/page-updates.webp","c47423203eccfe42"],["posters/plain-plates.webp","0801a913a01ec4b7"],["posters/rocket-call.svg","7419d25d92b17dd3"],["posters/rocket-night.webp","ebffd6389fdde17b"],["posters/rocket-plates.webp","9c039df1236b3396"],["posters/rocket-stamp-night.webp","97b12372871c695a"],["posters/rocket-stamp.webp","408b031b73a911e3"],["posters/rocket.webp","356e8bd45a077836"],["posters/saddle-call.svg","db6f382c1cf71d58"],["posters/saddle-night.webp","b1a7dc2e64bca287"],["posters/saddle-plates.webp","e73650680bf0d9f3"],["posters/saddle-stamp-night.webp","6e3f9555d6a94156"],["posters/saddle-stamp.webp","c73825e7f0e5e545"],["posters/saddle.webp","1a2d01d219827121"],["posters/storytime-call.svg","d1e21225dc12cca5"],["posters/storytime-night.webp","c09233fae411a8db"],["posters/storytime-plates.webp","e936a895158b8044"],["posters/storytime-stamp-night.webp","0def39d9cd0ae7a2"],["posters/storytime-stamp.webp","21de93a42c516c60"],["posters/storytime.webp","73f5864e879c7bb2"],["posters/tapers-call.svg","d1645b4653c90637"],["posters/tapers-night.webp","d28995bdf2c9042b"],["posters/tapers-plates.webp","6867ca02ee1e9ed2"],["posters/tapers-stamp-night.webp","9195c91574157e2e"],["posters/tapers-stamp.webp","9d0097bc27192646"],["posters/tapers.webp","4126cd9e35b2e407"],["posters/wemp-call.svg","15668b33a076d919"],["posters/wemp-night.webp","476b40c6a8f18a13"],["posters/wemp-plates.webp","941d90fde7880cfe"],["posters/wemp-stamp-night.webp","ceb75074a6662f68"],["posters/wemp-stamp.webp","a03dd73e9458b8f8"],["posters/wemp.webp","ec8cd50e07ab8902"],["posters/whodunit-call.svg","5de3fcd6cc04d293"],["posters/whodunit-night.webp","c086da0ba68c5b13"],["posters/whodunit-plates.webp","602adc40d937e36b"],["posters/whodunit-stamp-night.webp","bc309252533c8363"],["posters/whodunit-stamp.webp","2d3c530a21f78ce2"],["posters/whodunit.webp","4f7a40078005ab42"],["audio/announcements/whodunit/trouble.mp3?v=07168bcde7","07168bcde715f8e8"],["audio/announcements/midnight/trouble.mp3?v=16a03af937","16a03af93731f9e7"],["audio/announcements/rocket/trouble.mp3?v=75301fe3b3","75301fe3b3cc9fd6"],["audio/announcements/saddle/trouble.mp3?v=0970c3c1b1","0970c3c1b121269b"],["audio/announcements/laugh/trouble.mp3?v=d61a72cbd2","d61a72cbd22938f4"],["audio/announcements/gramophone/trouble.mp3?v=5f3eebc749","5f3eebc7496917d6"],["audio/announcements/storytime/trouble.mp3?v=5e0c556b67","5e0c556b678afd86"],["audio/announcements/nocturne/trouble.mp3?v=c560e6ca30","c560e6ca30011361"],["audio/announcements/freeform/trouble.mp3?v=feaeebf296","feaeebf296aaea60"],["audio/announcements/tapers/trouble.mp3?v=7242aaedf3","7242aaedf310161b"],["audio/announcements/mission/trouble.mp3?v=c1724d4b9c","c1724d4b9c458c5a"],["audio/announcements/jukebox/trouble.mp3?v=3c650b2b56","3c650b2b56b9f440"],["audio/announcements/numbers/trouble.mp3?v=77f6b66a3b","77f6b66a3bcd7491"],["audio/announcements/wemp/trouble.mp3?v=9539f615d0","9539f615d04656bb"],["audio/announcements/kotw/trouble.mp3?v=5d74ce34c8","5d74ce34c83c9e79"],["audio/announcements/am558/trouble.mp3?v=35643a6608","35643a6608f3bc90"],["audio/announcements/fm879/trouble.mp3?v=11453a410b","11453a410be21945"],["audio/announcements/fm945/trouble.mp3?v=a1b8e46446","a1b8e46446d4204d"],["audio/announcements/am1562/trouble.mp3?v=d8291e6187","d8291e61871b421a"]]}; // its name, and its files, each with the first 16 digits of its SHA-256; no files where the copy is switched off (offline, in src/site.json)
const HOME = new URL('./', location.href), OURS = COPY.name.slice(0, COPY.name.lastIndexOf(':') + 1); // this folder's copies, a preview's apart from the site's
const WAIT = 4000, RELOAD_WAIT = 15000; // ms

const at = (path) => new URLPattern({ protocol: HOME.protocol.slice(0, -1), hostname: HOME.hostname, port: HOME.port, pathname: HOME.pathname + path });
const site = (urlPattern) => ({ condition: { urlPattern }, source: 'network' });
const copy = (path) => ({ condition: { urlPattern: at(path) }, source: { cacheName: COPY.name } }); // and from the site what the copy hasn't got
const ROUTES = [ // the first that fits counts
  site(new URLPattern({ hostname: '{*.}?archive.org' })), // the recordings
  site(new URLPattern({ hostname: '{*.}?cloudflareinsights.com' })), // the visit counter (src/count.js), whose last word comes as the app goes to the background
  { condition: { requestMethod: 'HEAD' }, source: 'network' }, // the clock's look at the site's time
  ...['weeks/*', 'parts/*', 'jukebox/*'].map(copy), // the schedule: each file is named by what's in it, so the copy's is the site's
  copy('audio/announcements/*/trouble.mp3'), // each station's "please stand by", for when nothing else will play
  ...['audio/*', 'version.json', 'icons/*', 'preview/*'].map((path) => site(at(path))),
  { condition: { requestMode: 'navigate' }, source: 'fetch-event' }, // a page: the worker's to answer, below
];

const sha = async (body) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', body))].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 16);

// One file into the copy: from the build's before if it hasn't changed, or else from the site. Only the very file the
// build listed counts: while a new build goes up, the site can still be giving out one of the old one's.
async function keep(cache, olds, path, want) {
  if (await cache.match(path)) return; // there since a try that was cut short
  for (const from of [...olds.map((old) => () => old.match(path)), () => fetch(path, { cache: 'no-cache' })]) {
    const r = await from(), body = r && r.ok ? await r.arrayBuffer() : null;
    if (body && await sha(body) === want) return cache.put(path, new Response(body, { headers: { 'Content-Type': r.headers.get('Content-Type') || '' } }));
  }
  throw new Error(`${path} didn't come, or isn't this build's`);
}

self.addEventListener('install', (e) => {
  const rules = COPY.files.length ? e.addRoutes(ROUTES) : null;
  e.waitUntil((async () => {
    await rules; // no rules, no worker
    if (COPY.files.length) {
      const olds = await Promise.all((await caches.keys()).filter((name) => name.startsWith(OURS) && name !== COPY.name).map((name) => caches.open(name)));
      const cache = await caches.open(COPY.name);
      for (const [path, want] of COPY.files) await keep(cache, olds, path, want); // one at a time: the radio may be playing
    }
    await self.skipWaiting(); // the build before's worker goes at once; the page on the screen needs nothing of it
  })());
});

self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const name of await caches.keys()) if (name.startsWith(OURS) && (name !== COPY.name || !COPY.files.length)) await caches.delete(name);
  if (!COPY.files.length) await self.registration.unregister();
  else if (self.registration.navigationPreload) await self.registration.navigationPreload.enable(); // so a page is asked for while the worker is still waking
})()));

// What's left for the worker: the site's pages, their typeface and their posters, by their addresses without any query, nor
// the .html that an older link to a page has.
// Each comes from the site, and from the copy if the site can't be reached, has none to give or takes too long; a page
// from the copy takes the rest of what it needs from there too, without waiting. A reload waits longer: the listener, or
// the page (checkBuild), has asked for the newest.
const PATHS = new Set(COPY.files.map(([path]) => new URL(path, HOME).pathname));
let away = false; // the page on the screen came from the copy
self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url), path = url.pathname.replace(/\.html$/, '');
  if (e.request.method === 'GET' && url.origin === HOME.origin && PATHS.has(path)) e.respondWith(answer(e, path));
});
async function answer(e, path) {
  const page = e.request.mode === 'navigate', kept = async () => (await caches.open(COPY.name)).match(path);
  if (away && !page) { const r = await kept(); if (r) return r; }
  const asked = (async () => (await e.preloadResponse) || fetch(e.request))();
  e.waitUntil(asked.catch(() => {}));
  const late = new Promise((ok) => setTimeout(ok, page && e.request.cache !== 'default' ? RELOAD_WAIT : WAIT));
  const r = await Promise.race([asked.catch(() => null), late]);
  if (r && (r.ok || r.type === 'opaqueredirect')) { if (page) away = false; return r; }
  const k = await kept();
  if (k && page) away = true;
  return k || asked;
}
