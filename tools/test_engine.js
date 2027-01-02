// SPDX-License-Identifier: MPL-2.0
const fs = require('fs');
// The page's schedule engine, the file the build writes into the page (audit M2), and the built page itself, for the
// checks of the page's script as a whole (python3 tools/build.py first, as for dist/catalog.json).
const api = require('../src/engine.js');
const html = fs.readFileSync(__dirname + '/../dist/index.html', 'utf8');
const CAT = JSON.parse(fs.readFileSync(__dirname + '/../dist/catalog.json', 'utf8'));
const { schedulerFor, WEEK, EPOCH, DAY, TABLE, weekStart, weekLen, weekAt, STATIONS, onAir, parseCatalog, buildStation, makeScheduler, ia, ID, QH, HOUR, canStart, fillerFor, joinParts, lostPart, weekOf, excludeFiles, loadSnapshots, applyLevels, applyGap, withBreak, breakFor, annPick, annFits, annChime, annChoose, annSoft, softWeek, spaceWeek, SPACE, spacingBefore, ANN_TAIL } = api;
const P = parseCatalog(CAT);
// A week runs 168 hours, but 167 or 169 in one the clocks change in, and the last Central week ran 167, to 11 PM
// Sunday Central (audit C4). The checks build each schedule with build(), which notes the week it's for, so each is
// held to its own week's length (lenOf).
const builtFor = new WeakMap();
const build = (S, w, Px) => { const segs = buildStation(S, w, Px); builtFor.set(segs, w); return segs; };
const lenOf = (segs) => { if (!builtFor.has(segs)) throw new Error('a schedule not built with build()'); return weekLen(builtFor.get(segs)); };
// A station whose records this catalog doesn't carry (the Jukebox before its first week; 840's two before theirs are
// drafted, tools/ndlib.py talk_week) is off the dial, as on the page. tools/test_talk.js and tools/test_sun.js hold a
// talk station's clocks and a daytimer's days to catalogs of their own, on the air or not.
for (let i = STATIONS.length - 1; i >= 0; i--) if (!onAir(STATIONS[i], P)) STATIONS.splice(i, 1);
let fail = 0; const bad = (m) => { fail++; console.log('FAIL', m); };
// The page script runs in sloppy mode, where a second function with the same name silently replaces
// the first. Parsing it as strict code turns that, and other strict-mode slips, into a failure.
const page = html.split('<script>').pop().split('</script>')[0];
try { new Function('"use strict";\n' + page); } catch (e) { bad('page script: ' + e.message); }
// The page carries this engine as it stands, its parts joined (src/engine/; api.SOURCE) and its comments left out (audit
// P10), with its station table written in (audit M2, M7): a page built before a change to the engine or src/stations.json
// fails here, as does a build that writes them in any other way.
{
  const inPage = (html.split('// ==ENGINE==\n')[1] || '').split('// ==/ENGINE==')[0];
  const table = JSON.stringify(JSON.parse(fs.readFileSync(__dirname + '/../src/stations.json', 'utf8'))).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
  if (inPage !== require('./page_source').bare(api.SOURCE).replace("require('./stations.json')", () => table)) bad('dist/index.html does not carry src/engine/ and src/stations.json as they stand (python3 tools/build.py)');
}
// What the build writes into the page's script elements (audit S5): its data blocks hold no '<' at all (each one is
// written as \u003c), and no script element holds '<!--' or '<script', which would keep the browser from ending it at
// its '</script>'. So the page has the script elements the template has, each ending where the template ends it, and the
// visit counter's (src/count.js) where the site has one.
{
  const tpl = require('./page_source').template(), opens = (h) => (h.match(/<script\b/gi) || []).length, counter = JSON.parse(fs.readFileSync(__dirname + '/../src/site.json', 'utf8')).analytics ? 1 : 0;
  if (opens(html) !== opens(tpl) + counter) bad(`the page has ${opens(html)} script elements; the template, ${opens(tpl)}, and ${counter} for the visit counter`);
  for (const [, attrs, body] of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script/gi)) {
    const what = (/id="([^"]+)"/.exec(attrs) || [])[1] || 'the page script';
    if (/<!--|<script/i.test(body)) bad(`${what}: holds <!-- or <script`);
    if (/application\/json/.test(attrs) && body.includes('<')) bad(`${what}: a '<' in its data (python3 tools/build.py writes each as \\u003c)`);
  }
}
// The page's weeks (audit A3, 4 Dec): each a file beside the page (dist/weeks/), named by the first 16 hex digits of
// its content's SHA-256, so a browser's copy of an older week is never taken for it; and holding the week the page
// says it does. The page lists just each week's Monday and its file, this week's first and whole, in its head, where
// a script asks for the files as the head is read (audit T4: no preload, which WebKit fetched twice). Since audit P5
// (8 Dec 2026) each station's records are a file of their own beside it too (dist/parts/), named the same way, which
// the week's file names and the page lists after the week's (parts): a week holds just what the stations share. And
// (14 Dec 2026) the draft each week came from, by its snapshot file's hash (snap), for the live-site check (audit O11).
{
  const list = JSON.parse(html.split('<script id="catalog" type="application/json">')[1].split('</script>')[0]);
  const head = html.split('</head>')[0], early = head.indexOf('window.EARLY_WEEKS');
  const named = (src, dir) => new RegExp(`^${dir}/[0-9a-f]{16}\\.json$`).test(src || '');
  if (!Array.isArray(list) || !list.length || list.some((s) => !s || typeof s.from !== 'string' || !named(s.src, 'weeks') || !Array.isArray(s.parts) || !s.parts.every((p) => named(p, 'parts')) || (s.snap !== undefined && !/^[0-9a-f]{16}$/.test(s.snap)) || Object.keys(s).length !== (s.snap === undefined ? 3 : 4))) bad(`the page's weeks should be each one's Monday, its file and its draft: ${JSON.stringify(list).slice(0, 160)}`);
  else {
    list.forEach((s, i) => {
      const f = __dirname + '/../dist/' + s.src;
      if (!fs.existsSync(f)) return bad(`${s.src} isn't beside the page`);
      const body = fs.readFileSync(f);
      if (require('crypto').createHash('sha256').update(body).digest('hex').slice(0, 16) !== s.src.slice(6, 22)) bad(`${s.src} isn't named by its content`);
      let w = null;
      try { w = JSON.parse(body); } catch (e) {}
      if (!w || w.from !== s.from || !w.catalog) bad(`${s.src} doesn't hold the week of ${s.from}`);
      else if (w.partial) bad(`${s.src} is partial: every week's file is whole, its stations' records in their parts`);
      else {
        const refs = api.PART_KEYS.filter((k) => w.catalog[k]).map((k) => w.catalog[k].src);
        if (JSON.stringify(refs) !== JSON.stringify(s.parts)) bad(`the week of ${s.from}: the page lists the parts ${s.parts.join(', ')}; its file names ${refs.join(', ')}`);
        for (const src of s.parts) {
          const pf = __dirname + '/../dist/' + src;
          if (!fs.existsSync(pf)) { bad(`${src} isn't beside the page`); continue; }
          const pb = fs.readFileSync(pf), pd = JSON.parse(pb);
          if (require('crypto').createHash('sha256').update(pb).digest('hex').slice(0, 16) !== src.slice(6, 22)) bad(`${src} isn't named by its content`);
          if (!api.PART_KEYS.includes(pd.k) || w.catalog[pd.k].src !== src) bad(`${src} isn't the part its week names it for (${pd.k})`);
        }
      }
    });
    if (!head.includes('<script id="catalog"') || early < 0 || early < head.indexOf('<script id="catalog"')) bad("the page's list of weeks and the script that asks for them aren't in its head, the list first");
    // Spacing across the week boundary (src/engine.js spacingBefore, tools/tails.js): the page's first week carries, by
    // Monday, what each program station started late in the week before each week it may build, as the committed
    // snapshots give it, so its schedules for those weeks are the snapshots' own, the same programs at the same times.
    const dir = __dirname + '/../snapshots', { weeks, raw, parts } = require('./page_weeks.js').pageWeeks(__dirname + '/../dist/index.html', api);
    const repo = loadSnapshots(fs.readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort().map((n) => JSON.parse(fs.readFileSync(dir + '/' + n, 'utf8'))));
    // A station whose file is slow is off the air until it's in, whichever station it is: the page starts with the others, and
    // one that counted as on the air with nothing to play stopped the page there (onAir, 1 January 2027).
    raw.forEach((w, i) => {
      for (const src of list[i].parts) {
        const S = STATIONS.find((x) => x.key === parts[src].k), others = Object.assign({}, parts, { [src]: null });
        if (S && onAir(S, loadSnapshots([api.assembleWeek(w, others)])[0].P)) bad(`${S.key} counts as on the air in the week of ${w.from} before its own file is in`);
      }
    });
    const mine = loadSnapshots(weeks), on = Object.keys(mine.before).map(Number), want = on.length ? spacingBefore(repo, Math.max(...on)) : {};
    // (A later week drafted brings its own too, kept in its snapshot: audit P7.)
    const k0 = mine[0].week, need = [k0, k0 + 1, k0 + 2].filter((w) => w >= api.FIRST.spacing);
    if (!need.every((w) => on.includes(w))) bad(`the page's first week should carry the spacing's record for this week and the next two, from spacing's first: ${on.join(', ') || 'none'}`);
    // The Jukebox's records, from the file beside the page each week names, as the page loads them (loadCrate).
    for (const s of mine) if (s.juke) {
      const d = JSON.parse(fs.readFileSync(__dirname + '/../dist/' + s.juke.src, 'utf8')), mini = { juke: api.jukeItems(d.e) };
      excludeFiles(applyGap(applyLevels(mini, d.levels || {}), s.gap), s.exclude); s.P.juke = mini.juke;
    }
    // Every station's week, not only the program stations' (audit T10, 8 Dec 2026). Mission Control's week of 7 Dec
    // is the one it was published with, its tapes' levels for three weeks from its Monday (tools/build.py
    // airing_only), and so is any week the page plays from it; from the week of 14 Dec its weeks carry where each tape
    // ends (schedule.feedEnds), so they are the snapshots' own too (audit A11).
    const Pof = (w) => repo.reduce((p, s) => (s.week <= w ? s.P : p), repo[0].P), sch = schedulerFor(mine), cut = (g) => [g.k, g.id, g.f, g.s, g.d];
    const known = (S, w) => S.type === 'feed' && mine.reduce((p, s) => (s.week <= w ? s : p), mine[0]).week < weekOf(TABLE.schedule.feedEnds.from); // the page's week in effect then has no tape ends
    for (const w of on) {
      if (JSON.stringify(mine.before[w]) !== JSON.stringify(want[w])) bad(`the page's spacing record for week ${w} isn't the snapshots' (python3 tools/build.py)`);
      for (const S of STATIONS) if (!known(S, w) && JSON.stringify(sch.forWeek(S, w).map(cut)) !== JSON.stringify(buildStation(S, w, Pof(w), undefined, want[w] && want[w][S.key]).map(cut))) bad(`${S.call}: the page's week ${w} isn't the one the snapshots give`);
    }
    // Each of the page's weeks carries the levels of every recording it plays, the snapshots' own (tools/build.py
    // named_only leaves out only the files a week doesn't name): its gain and its trims, for every station. Mission
    // Control's tapes aside, which carry theirs only for the weeks they air (airing_only).
    const levelsOf = (P) => {
      const m = new Map(), seen = new Set();
      const walk = (o) => { if (!o || typeof o !== 'object' || seen.has(o)) return; seen.add(o); if (Array.isArray(o)) return o.forEach(walk); if (typeof o.id === 'string' && typeof o.f === 'string') { if (!o.tape) m.set(o.id + '/' + o.f, [o.gain, o.skip, o.out].join(',')); return; } Object.values(o).forEach(walk); };
      walk(P);
      return m;
    };
    for (const s of mine) {
      const want = levelsOf(Pof(s.week));
      let n = 0;
      for (const [k, v] of levelsOf(s.P)) if (want.has(k) && want.get(k) !== v && n++ < 5) bad(`the page's week of ${s.from}: ${k} hasn't the snapshots' levels (${v || 'none'}, not ${want.get(k)})`);
    }
    if (/<link rel="preload" href="weeks\//.test(head)) bad('a preload of a week: WebKit fetches it twice, beside the head script');
  }
}
// Every slider in the page's markup carries its range and a starting value (audit C6): a screen reader, or the HTML
// checker, has them before the page's script runs, and the volume its value in words.
for (const [tag] of html.matchAll(/<[a-z]+\b[^>]*role="slider"[^>]*>/g)) {
  const id = (/id="([^"]+)"/.exec(tag) || [])[1] || tag.slice(0, 40);
  for (const a of ['aria-valuemin', 'aria-valuemax', 'aria-valuenow']) if (!new RegExp(`\\b${a}="[^"]+"`).test(tag)) bad(`#${id}: no ${a} in the markup`);
  if (id === 'volKnob' && !/aria-valuetext="\d+ percent"/.test(tag)) bad('#volKnob: no value in words in the markup');
}
// How the site shows itself (audit C5): a description, a colour, icons that are beside the page, and what a shared
// link shows, with whole addresses from src/site.json; and a noindex tag until that file says the site is listed.
{
  const site = JSON.parse(fs.readFileSync(__dirname + '/../src/site.json', 'utf8')), head = html.split('</head>')[0];
  const meta = (attr, name) => (new RegExp(`<meta ${attr}="${name}" content="([^"]*)"`).exec(head) || [])[1];
  if (!meta('name', 'description')) bad('no description in the head');
  if (!meta('name', 'theme-color')) bad('no theme colour in the head');
  for (const p of ['og:type', 'og:site_name', 'og:title', 'og:description', 'og:image:alt']) if (!meta('property', p)) bad(`no ${p} in the head`);
  if (meta('property', 'og:url') !== site.url || meta('property', 'og:image') !== site.url + 'icons/share.jpg') bad(`og:url and og:image should be src/site.json's address: ${meta('property', 'og:url')}`);
  if (/<meta name="robots" content="noindex">/.test(head) === !!site.listed) bad(site.listed ? 'a noindex tag, though src/site.json lists the site' : 'no noindex tag, though src/site.json says the site is not listed yet');
  const icons = [...head.matchAll(/<link rel="(?:icon|apple-touch-icon)" href="([^"]+)"/g)].map((m) => m[1]);
  if (icons.length < 3) bad(`icons in the head: ${icons.join(', ')}`);
  // Each icon, and the app's (tools/app.py), under an address that ends in what's in it: a new one under the old address wouldn't show (docs/app.md).
  for (const href of [...icons, ...JSON.parse(fs.readFileSync(__dirname + '/../dist/app.webmanifest', 'utf8')).icons.map((i) => i.src)]) {
    const [f, v] = href.split('?v='), at = __dirname + '/../dist/' + f;
    if (!fs.existsSync(at)) bad(`the icon ${href} isn't beside the page`);
    else if (require('crypto').createHash('sha256').update(fs.readFileSync(at)).digest('hex').slice(0, 10) !== v) bad(`the icon ${href} isn't named by what's in it`);
  }
  const jpegSize = (b) => { for (let i = 2; i + 9 < b.length;) { if (b[i] !== 0xff) return null; const m = b[i + 1], n = b.readUInt16BE(i + 2); if (m >= 0xc0 && m <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)]; i += 2 + n; } return null; };
  // The picture a shared link shows: beside the page, the size the head says, and light enough for the apps that show none over 300 KB.
  const share = fs.existsSync(__dirname + '/../dist/icons/share.jpg') ? fs.readFileSync(__dirname + '/../dist/icons/share.jpg') : null, big = share && jpegSize(share);
  if (!big || big.join() !== [meta('property', 'og:image:width'), meta('property', 'og:image:height')].join() || share.length > 300e3) bad(`dist/icons/share.jpg should be a JPEG of the size the head says, 300 KB at most: ${share ? `${big && big.join(' × ')}, ${share.length} bytes` : 'missing'} (node tools/icons.js)`);
  // Each station's picture for the lock screen (setMediaSession): beside the page, a 512 × 512 JPEG.
  for (const S of JSON.parse(fs.readFileSync(__dirname + '/../src/stations.json', 'utf8')).stations) {
    const f = __dirname + '/../dist/icons/stations/' + S.key + '.jpg', b = fs.existsSync(f) ? fs.readFileSync(f) : null, wh = b && b[0] === 0xff && b[1] === 0xd8 ? jpegSize(b) : null;
    if (!wh || wh[0] !== 512 || wh[1] !== 512) bad(`dist/icons/stations/${S.key}.jpg should be ${S.call}'s picture, a 512 × 512 JPEG: ${b ? (wh ? wh.join(' × ') : 'not a JPEG') : 'missing'} (node tools/icons.js)`);
  }
}
// The page's content policy (audit S4): ahead of everything it governs; scripts and style only by the hashes of the
// page's own (an inline script the build didn't hash won't run), and the one script from elsewhere that the visit counter
// loads, if the site has one (analytics, in src/site.json); a connection to where its listeners are counted, if they are
// (listeners, in the same file), and to where it reports a failure (faults, there too); no unsafe-inline, no eval, no data:,
// no wildcard but the Archive's hosts; nothing by default.
{
  const m = /<meta http-equiv="Content-Security-Policy" content="([^"]+)">/.exec(html);
  if (!m) bad('no content policy in the page');
  else {
    const pol = Object.fromEntries(m[1].split(';').map((d) => d.trim().split(/\s+/)).map(([k, ...v]) => [k, v]));
    const sha = (t) => `'sha256-${require('crypto').createHash('sha256').update(t, 'utf8').digest('base64')}'`;
    const scripts = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/g)].filter((x) => !/json/.test(x[1])).map((x) => sha(x[2]));
    const styles = [...html.matchAll(/<style>([\s\S]*?)<\/style>/g)].map((x) => sha(x[1]));
    if ((pol['default-src'] || []).join(' ') !== "'none'") bad(`default-src is ${pol['default-src']}, not 'none'`);
    const site = JSON.parse(fs.readFileSync(__dirname + '/../src/site.json', 'utf8')), counts = site.analytics ? ['https://static.cloudflareinsights.com/beacon.min.js', 'https://cloudflareinsights.com'] : [];
    if ((pol['script-src'] || []).join(' ') !== [...scripts, ...counts.slice(0, 1)].join(' ')) bad("script-src isn't the hashes of the page's own scripts, and the visit counter's address (python3 tools/build.py)");
    if ((pol['connect-src'] || []).join(' ') !== ["'self'", 'https://archive.org', 'https://*.archive.org', ...counts.slice(1), ...(site.listeners ? [site.listeners.replace(/\/$/, '')] : []), ...(site.faults ? [site.faults] : [])].join(' ')) bad(`connect-src is ${pol['connect-src']}: the site, the Archive, where the visit counter sends a visit, where the listeners are counted and where a failure is reported, no more`);
    if ((pol['style-src'] || []).join(' ') !== styles.join(' ')) bad("style-src isn't the hash of the page's style");
    if (/unsafe-|data:|(^|\s)\*(\s|;|$)|\*\.(?!archive\.org)/.test(m[1])) bad('unsafe-inline, unsafe-eval, data: or a wildcard in the policy: ' + m[1]);
    for (const k of ['img-src', 'font-src', 'media-src', 'connect-src', 'base-uri', 'form-action']) if (!pol[k]) bad(`no ${k} in the policy`);
    if ((pol['frame-src'] || []).join(' ') !== "'self'") bad(`frame-src is ${pol['frame-src']}, not 'self': in the app the site's other pages lie over the radio in a frame`);
    if (!(pol['connect-src'] || []).includes("'self'")) bad("connect-src without 'self': the page couldn't fetch its weeks (audit A3)");
    if (html.indexOf(m[0]) > Math.min(html.indexOf('<link'), html.indexOf('<style>'), html.indexOf('<script'))) bad('the policy comes after something it governs');
  }
}
const t0 = Date.now();
const all = {};
for (const S of STATIONS) all[S.key] = build(S, 0, P);
console.log('build all stations (week 0):', Date.now() - t0, 'ms');
for (const S of STATIONS) {
  const segs = all[S.key];
  if (segs[0].s !== 0) bad(S.key + ' first seg not at 0');
  for (let i = 0; i < segs.length; i++) {
    const g = segs[i];
    if (!(g.d > 0)) bad(`${S.key} seg ${i} non-positive d=${g.d}`);
    if (i && Math.abs(segs[i - 1].s + segs[i - 1].d - g.s) > 1e-6) bad(`${S.key} gap/overlap at ${i}`);
    if (g.f && !g.id) bad(`${S.key} media seg without id`);
  }
  const last = segs[segs.length - 1];
  if (Math.abs(last.s + last.d - lenOf(segs)) > 1e-6) bad(`${S.key} does not end at its week's end: ${last.s + last.d}`);
  // stats
  const by = {}; let maxInt = 0, progs = 0, cuts = 0; const titles = new Map();
  for (const g of segs) { by[g.k] = (by[g.k] || 0) + g.d; if (g.k === 'interval') maxInt = Math.max(maxInt, g.d); if (g.k === 'prog' && !g.pi) { progs++; const k = g.f; titles.set(k, (titles.get(k) || 0) + 1); } if (g.cut) cuts++; }
  const pct = (k) => ((by[k] || 0) / lenOf(segs) * 100).toFixed(1) + '%';
  const reps = [...titles.values()]; const maxRep = reps.length ? Math.max(...reps) : 0;
  console.log(`${S.call} ${S.key.padEnd(10)} segs=${String(segs.length).padStart(5)} prog=${pct('prog')} music=${pct('music')} ad=${pct('ad')} psa=${pct('psa')} poem=${pct('poem')} id=${pct('id')} interval=${pct('interval')} maxInterval=${Math.round(maxInt)}s programs/wk=${progs} uniquePrograms=${titles.size} maxRepeats=${maxRep} cuts=${cuts}`);
}
// Hour clocks, the schedule half of Gate B. Every top of the hour has the legal ID, at :00 exactly
// or, inside a program longer than an hour, in the break between its items nearest the hour, or read
// over it at :00 exactly (the soft legal ID: a mark on the recording playing then, sid, from the week of
// 7 Dec 2026 on a station marked softId), and there are no legal IDs anywhere else. Every program starts right after a station break on a
// minute its station's clock allows for its length (canStart), or, on a station marked late, right behind
// a program that ran up to two minutes past that minute (lateStart), and only programs longer than an
// hour run through a top of the hour. Nothing is faded out to make a break. pb: the week's station
// break before a program (ID, or a snapshot's brk), its load gap included; a program its extra seconds
// would push out of its clock slot keeps ID (breakFor).
// Each legal ID and station break carries its place in the week's run of them (n), the soft legal IDs (sid) among the
// legal IDs in time order: the page takes the station's recordings in turn by it.
function runOrder(label, segs) {
  const n = { id: 0, imaging: 0 };
  for (const g of segs) {
    if ((g.k === 'id' || g.k === 'imaging') && g.n !== n[g.k]++) { bad(`${label}: ${g.k} at ${fmtT(g.s)} is number ${g.n} in the week, not ${n[g.k] - 1}`); return false; }
    for (const [off, k] of g.sid || []) if (k !== n.id++) { bad(`${label}: the soft legal ID at ${fmtT(g.s + off)} is number ${k} in the week's legal IDs, not ${n.id - 1}`); return false; }
  }
  return true;
}
// Stations still being built (840, the owner's calls of 9 and 10 Dec 2026): a talk station whose grid has hours with no
// program yet plays its fill, then the interval signal, in them (src/engine/06-talk.js), so the interval signal's
// minute (MAX_FILLER) doesn't hold for it, and a stretch of hours may list nothing. Each comes off once its grid is full.
const BUILDING = { wemp: 'its weeknights, weekdays and weekends drafted, fill between them', kotw: 'its weeks drafted one at a time, fill between their programs' };
const fmtT = (s) => { const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60), x = Math.round(s % 60); return `${'MTWTFSS'[d]} ${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(x).padStart(2, '0')}`; };
// A news and talk station (src/engine/06-talk.js) keeps each show's own clock, which tools/test_talk.js holds it to: here,
// the legal ID at :00 exactly each hour it's on the air, none anywhere else, and no recording running past the end of
// its stretch. A daytimer (sun 'day') is off the air from sunset to sunrise, and its sign-on and sign-off stand for the
// hour's ID when they take its top (tools/test_sun.js frames its days). A pirate (S.free: 87.9, 558) owes no legal ID, and
// a recording runs over any top of the hour. So does a shop's tape (S.tapes: 107.9), but its station has a license: the
// legal ID is near every hour, in an introduction or over the tape (sid), within the five minutes research/shoppers/build.py
// looks for a pause in.
const TAPE_ID = 300 + 15;
function talkAudit(label, S, segs, stats) {
  const fails = [], L = lenOf(segs), at = (x) => segs.find((g) => g.s <= x && x < g.s + g.d);
  const onAir = (x) => { const g = at(Math.min(Math.max(x, 0), L - 1)); return !!g && !['off', 'signon', 'signoff'].includes(g.k); };
  const soft = S.tapes ? segs.flatMap((g) => (g.fr ? [g.s] : []).concat((g.sid || []).map(([off]) => g.s + off))) : [];
  const last = S.free ? 0 : S.tapes ? Math.max(0, ...segs.filter((g) => g.k === 'prog').map((g) => g.s + g.d)) : L; // a week of tapes in November's long one ends an hour early (laidTo)
  for (let H = 0; H < last; H += HOUR) if (onAir(H - 1) && onAir(H) && !(S.tapes ? soft.some((x) => Math.abs(x - H) <= TAPE_ID) : segs.some((g) => g.k === 'id' && g.s === H))) fails.push(`no legal ID at ${fmtT(H)}`);
  segs.forEach((g) => {
    if (g.k === 'id' && g.s % HOUR) fails.push(`legal ID away from the top of the hour at ${fmtT(g.s)}`);
    if (g.f && g.out != null && Math.ceil(g.out - (g.skip || 0) + (g.lead || 0)) < g.d - 1) fails.push(`${g.f} at ${fmtT(g.s)} is given ${g.d} s for ${Math.round(g.out - (g.skip || 0))} s of sound`);
  });
  if (stats) {
    let run = 0, longest = 0, filler = 0;
    for (const g of segs) { if (g.k === 'ad' || g.k === 'psa' || g.k === 'interval') { run += g.d; filler += g.d; longest = Math.max(longest, run); } else if (g.k === 'prog') run = 0; }
    const ints = segs.filter((g) => g.k === 'interval').map((g) => g.d);
    Object.assign(stats, { programs: segs.filter((g) => g.k === 'prog' && (!g.pi || g.joined)).length, long: 0, filler: filler / L, longest, worstID: { dev: 0, at: 0 }, intervals: ints.length, maxInterval: Math.max(0, ...ints), imaging: segs.filter((g) => g.k === 'imaging').length, soft: soft.length });
  }
  for (const f of fails.slice(0, 5)) bad(`${label}: ${f}`);
  if (fails.length > 5) bad(`${label}: ${fails.length - 5} more`);
  return fails.length;
}
// prev: for a feed, the week before's schedule (the hour a week opens with may have had its ID just before it)
// opt.exact: the times of the week's holiday programs with an exact time (holTargets), which keep to it, not the clock:
// the Taper's Section's New Year's Eve concert starts so the track with midnight in it starts a minute before. opt.set:
// those with a minute of their own (Easter's, Christmas's classics). One of these starts within its minute, late where
// another runs past it, and may run through the top of the hour, whose legal ID is then in the break right after it
// (NBC's hour of Easter Sunday 1948 on Laugh Line). opt.week: the feed's week, for its breaks (FEED_BREAKS).
function clockAudit(label, S, segs, stats, pb = ID, prev = null, opt = {}) {
  if (S.type === 'feed') return feedAudit(label, S, segs, stats, prev, opt.week);
  if (S.type === 'talk') return talkAudit(label, S, segs, stats);
  const fails = [], progs = [];
  for (let i = 0; i < segs.length; i++) {
    if (segs[i].k !== 'prog' || segs[i].pi !== 0) continue;
    const lead = segs[i].lead || 0, p = { i0: i, start: segs[i].s + lead, d: -lead, lead, ids: [], bounds: [] }; // a load gap's lead comes out of the break
    let j = i;
    let prev = null; // natural breaks: between items, but not after a track that runs into the next
    for (; j < segs.length && (j === i || segs[j].pi > 0 || segs[j].pi === -1); j++) { if (segs[j].pi === -1) p.ids.push(j); else { p.d += segs[j].d; if (j > i && !/>\s*$/.test(prev.t || '')) p.bounds.push(segs[j].s); prev = segs[j]; } }
    p.i1 = j; p.end = segs[j - 1].s + segs[j - 1].d; p.long = p.d > HOUR - breakFor(S, p.d, pb) || !!S.longForm; p.through = Math.floor((p.start - breakFor(S, p.d, pb)) / HOUR) !== Math.floor((p.end - 1) / HOUR); progs.push(p); i = j - 1;
  }
  // A pirate (6925, S.free) keeps no clock: a program may run through any top of the hour, and it gives no legal ID
  // but in a break that falls on the hour. Every other rule holds.
  const inLong = (s) => progs.find((p) => (p.long || S.free) && p.start < s && s < p.end);
  const timed = (p) => (opt.set || []).some((a) => p.start >= a - 3 && p.start < a + 60), inTimed = (s) => progs.find((p) => timed(p) && p.start < s && s < p.end);
  // Right behind a program that ran past a mark this one could have started on, not a top of the hour, by two minutes at
  // most, and over before the next such mark: from the week of 4 Jan 2027, on a station marked late.
  const late = (p, B, bp) => {
    if (!S.late || !api.lateWeek(builtFor.get(segs)) || (segs[p.i0 - 2] || {}).k !== 'prog') return false;
    let mark = Math.floor(B / QH) * QH, next = mark + QH;
    while (!canStart(S, p.d, mark, bp)) mark -= QH;
    while (!canStart(S, p.d, next, bp)) next += QH;
    return mark % HOUR !== 0 && B - mark <= 120 && p.end <= next;
  };
  const legal = new Set(), worst = { dev: 0, at: 0 }, softs = [];
  segs.forEach((g, i) => { for (const [off, n] of g.sid || []) softs.push({ x: g.s + off, n, i }); });
  if (S.free) segs.forEach((g, i) => { if (g.k === 'id' && g.s % HOUR === 0) legal.add(i); });
  for (let h = 0; h < (S.free ? 0 : lenOf(segs) / HOUR); h++) {
    const H = h * HOUR, exact = segs.findIndex((g) => g.k === 'id' && g.s === H);
    if (exact >= 0) { legal.add(exact); continue; }
    const over = softs.find((m) => Math.abs(m.x - H) < 1e-6);
    if (over) { over.used = true; continue; }
    const p = inLong(H), q = p ? null : inTimed(H), after = q ? q.ids.find((i) => segs[i].s >= H) : undefined;
    if (after != null) { legal.add(after); continue; }
    if (!p) { fails.push(`no legal ID at ${fmtT(H)}`); continue; }
    const j = p.ids.reduce((b, k) => (b < 0 || Math.abs(segs[k].s - H) < Math.abs(segs[b].s - H) ? k : b), -1);
    if (j < 0) { fails.push(`no legal ID in the program running through ${fmtT(H)}`); continue; }
    // The Taper's Section's New Year's Eve concert (holTargets: clear): the track with midnight in it, the band's
    // countdown, plays through with no ID over it, and the hour's ID goes in the break after it, whatever break came
    // before (the order of 15 Dec gives the 31st moe.'s 1999 show, whose countdown follows a break, not a segue).
    const x = segs[j].s, dev = Math.abs(x - H), last = segs[j - 1];
    const countdown = S.key === 'tapers' && last && last.hk === 'ny' && last.s < H && last.s + last.d > H && last.s + last.d <= x + 1e-6;
    const closer = countdown ? [] : p.bounds.filter((b) => b !== x && b !== x + ID && Math.abs(b - H) + ID < dev);
    const before = segs[j - 1]; if (before && before.pi > 0 && /\s*>\s*$/.test(before.t || '') && segs[j + 1] && segs[j + 1].pi > 0) fails.push(`legal ID at ${fmtT(x)} cuts into a segue`);
    if (closer.length) fails.push(`legal ID for ${fmtT(H)} at ${fmtT(x)}, but a break at ${fmtT(closer[0])} is nearer`);
    legal.add(j); if (dev > worst.dev) Object.assign(worst, { dev, at: H });
  }
  segs.forEach((g, i) => { if (g.k === 'id' && !legal.has(i)) fails.push(`legal ID away from the top of the hour at ${fmtT(g.s)}`); });
  for (const m of softs) {
    if (!m.used) fails.push(`soft legal ID at ${fmtT(m.x)}: not a top of the hour, or one that has its ID already`);
    if (!S.softId) fails.push(`soft legal ID at ${fmtT(m.x)}, on a station not marked for it`);
    if (!(segs[m.i].k === 'prog' && segs[m.i].pi >= 0 && inLong(m.x))) fails.push(`soft legal ID at ${fmtT(m.x)}, outside a program that runs through the hour`);
  }
  for (const p of progs) {
    const br = segs[p.i0 - 1], bp = breakFor(S, p.d, pb);
    if (!br || (br.k !== 'id' && br.k !== 'imaging') || br.d !== bp - p.lead) fails.push(`program at ${fmtT(p.start)} has no station break before it`);
    if (!canStart(S, p.d, p.start - bp, bp) && !(opt.exact || []).some((a) => Math.abs(p.start - a) <= bp + 3) && !timed(p) && !late(p, p.start - bp, bp)) fails.push(`${Math.round(p.d / 60)}-minute program starts at ${fmtT(p.start)}`);
    if (!p.long && !S.free && !timed(p) && Math.floor((p.start - bp) / HOUR) !== Math.floor((p.end - 1) / HOUR)) fails.push(`program at ${fmtT(p.start)} runs through the top of the hour`);
    if (bp < pb && stats) stats.kept = (stats.kept || 0) + 1;
  }
  segs.forEach((g, i) => {
    if (g.k === 'imaging' && !(segs[i + 1] && (S.type === 'music' ? segs[i + 1].k === 'music' : segs[i + 1].pi === 0))) fails.push(`station break at ${fmtT(g.s)} without a ${S.type === 'music' ? 'record' : 'program'} after it`);
    if (g.cut) fails.push(`faded out at ${fmtT(g.s)}`);
    if (g.f && Math.floor(g.s / HOUR) !== Math.floor((g.s + g.d - 1e-6) / HOUR) && !inLong(g.s + g.d / 2) && !inTimed(g.s + g.d / 2)) fails.push(`${g.k} at ${fmtT(g.s)} runs through the top of the hour`);
  });
  if (stats) {
    // the longest run of filler between two programs, and how much of the week is filler
    let run = 0, longest = 0, filler = 0;
    for (const g of segs) { const f = g.k === 'ad' || g.k === 'psa' || g.k === 'poem' || g.k === 'interval' || (g.k === 'music' && S.type !== 'music'); if (f) { run += g.d; filler += g.d; longest = Math.max(longest, run); } else if (g.k === 'prog' || g.k === 'music') run = 0; }
    const ints = segs.filter((g) => g.k === 'interval').map((g) => g.d);
    Object.assign(stats, { programs: progs.length, long: progs.filter((p) => p.through).length, filler: filler / lenOf(segs), longest, worstID: worst, intervals: ints.length, maxInterval: Math.max(0, ...ints), imaging: segs.filter((g) => g.k === 'imaging').length, soft: softs.length });
  }
  for (const f of fails.slice(0, 5)) bad(`${label}: ${f}`);
  if (fails.length > 5) bad(`${label}: ${fails.length - 5} more`);
  return fails.length;
}
// Mission Control's clock (a 'feed'): every top of the hour has one legal ID, at :00 exactly or, inside a tape or
// a program, in the pause nearest the hour (within FEED_CUT of it), and there are none anywhere else; a
// recording runs through the hour only beside that hour's ID (stopped for it in a pause just before the hour,
// or after, or the hour turning in its last minute); every tape starts after a station break, its pieces meet
// where it stopped, and the tapes come in order.
// A tape's dead air that the page closes up: the stretch it jumps over, [from, to] in the file.
const shut = (g) => api.shutOf(g.gaps).map(([a, b]) => [a + api.CLOSE_KEEP, b - api.CLOSE_KEEP]);
function feedAudit(label, S, segs, stats, prev, week) {
  // A break (FEED_BREAKS: Apollo 8's Christmas Eve tape) takes the air at its own time, out of the missions' order, and
  // the tape it cut into picks up where it stopped once the break is over.
  const W0 = week != null ? weekStart(week) - EPOCH : null, inBreak = (g) => W0 != null && api.FEED_BREAKS.some((e) => e.m === g.id && e.f === g.f && g.s >= e.at - W0 - 1 && g.s < e.at - W0 + e.d);
  const fails = [], W = api.FEED_CUT + 60, near = (x) => Math.abs(x - Math.round(x / HOUR) * HOUR) <= W;
  const Lp = prev ? lenOf(prev) : 0, last = prev && prev[prev.length - 1], astride = last && last.k === 'id' && last.s + last.d > Lp - 1e-6 && segs[0] && segs[0].k === 'id' && segs[0].s === 0;
  const ids = segs.filter((g, i) => g.k === 'id' && !(i === 0 && astride)).map((g) => g.s).concat((prev || []).filter((g) => g.k === 'id' && g.s > Lp - W).map((g) => g.s - Lp)); // an ID astride the week's start counts once, from the week before
  for (let h = 0; h < lenOf(segs) / HOUR; h++) { const k = ids.filter((x) => Math.abs(x - h * HOUR) <= W).length; if (k !== 1) fails.push(k ? `${k} legal IDs near ${fmtT(h * HOUR)}` : `no legal ID near ${fmtT(h * HOUR)}`); }
  segs.forEach((g, i) => {
    if (g.k === 'id' && !near(g.s)) fails.push(`legal ID away from the top of the hour at ${fmtT(g.s)}`);
    // beside the hour's ID: the segment before the recording's run of pieces (a jump over dead air is no break), or after
    const beside = (j, step) => { while (segs[j] && segs[j].f === g.f && (step < 0 ? segs[j + 1].jump : segs[j].jump)) j += step; return segs[j]; };
    if (g.f || g.k === 'imaging') for (let h = Math.floor(g.s / HOUR) + 1; h * HOUR < g.s + g.d - 1e-6; h++) if (!(g.f && [beside(i - 1, -1), beside(i + 1, 1)].some((x) => x && x.k === 'id' && Math.abs(x.s - h * HOUR) <= W))) fails.push(`${g.k} at ${fmtT(g.s)} runs through the top of the hour`);
    if (g.tape && g.pi === 0 && i > 0 && !['id', 'imaging'].includes(segs[i - 1].k)) fails.push(`tape at ${fmtT(g.s)} has no station break before it`);
    if (g.pi > 0) {
      let j = i - 1; while (j >= 0 && segs[j].pi === -1) j--; const prev = segs[j];
      const across = j >= 0 && shut(g).some(([a, b]) => Math.abs(prev.out - a) < 1e-6 && Math.abs(g.skip - b) < 1e-6); // over dead air, closed up
      let k = i - 1; while (W0 != null && k >= 0 && segs[k].f !== g.f) k--; // after a break, the same tape's last piece before it
      const after = k >= 0 && k < j && segs.slice(k + 1, i).some(inBreak) && (segs[k].pi === g.pi || segs[k].pi === g.pi - 1) && Math.abs(segs[k].out - g.skip) < 1e-6; // the piece it cut, or the one before
      if (j >= 0 && !after && !(prev.f === g.f && prev.pi === g.pi - 1 && (Math.abs(prev.out - g.skip) < 1e-6 || across))) fails.push(`${g.f} at ${fmtT(g.s)} doesn't pick up where it stopped`);
      if (across && segs[i - 1].pi !== -1 && !g.jump) fails.push(`${g.f} at ${fmtT(g.s)} jumps over dead air without loading its file again`);
    }
    const was = i ? segs[i - 1] : last; // the week's first piece comes after the last of the week before, or is the rest of it
    if (g.jump && !(was && was.f === g.f && was.pi === g.pi - 1)) fails.push(`${g.f} at ${fmtT(g.s)} loads its file again for no jump`);
    if (g.tape) for (const [a, b] of shut(g)) if (g.skip < b - 0.05 && g.out > a + 0.05) fails.push(`${g.f} at ${fmtT(g.s)} plays ${Math.round(Math.min(g.out, b) - Math.max(g.skip, a))} s of dead air it should close up (${a}–${b} s)`);
  });
  const starts = segs.filter((g) => g.tape && g.pi === 0 && !inBreak(g)), all = P.tapes.length; // each mission's tapes in order, the missions in order, round again
  starts.forEach((g, i) => { if (i && g.gi !== (starts[i - 1].gi + 1) % all) fails.push(`${g.m} tape ${g.n} follows ${starts[i - 1].m} tape ${starts[i - 1].n}`); });
  if (stats) Object.assign(stats, { programs: segs.filter((g) => g.k === 'prog' && !g.pi).length, long: starts.length, filler: segs.filter((g) => g.k === 'clip' || g.k === 'interval').reduce((a, g) => a + g.d, 0) / lenOf(segs), longest: 0, worstID: { dev: Math.max(0, ...segs.filter((g) => g.k === 'id').map((g) => Math.abs(g.s - Math.round(g.s / HOUR) * HOUR))) }, intervals: 0, maxInterval: 0, imaging: 0 });
  for (const f of fails.slice(0, 5)) bad(`${label}: ${f}`);
  if (fails.length > 5) bad(`${label}: ${fails.length - 5} more`);
  return fails.length;
}
for (const S of STATIONS) {
  const st = {};
  clockAudit(`${S.key} week 0`, S, all[S.key], st);
  clockAudit(`${S.key} week 1`, S, build(S, 1, P), undefined, ID, all[S.key]);
  console.log(`clock ${S.call}: ${String(st.programs).padStart(4)} programs${st.long ? ` (${st.long} through the hour; legal ID at most ${Math.round(st.worstID.dev / 60)} min from the hour)` : ''}, filler ${(st.filler * 100).toFixed(1)}% of the week, longest filler run ${Math.round(st.longest / 60)} min, ${st.imaging} station breaks, interval signal ${st.intervals}× (longest ${Math.round(st.maxInterval)} s)`);
}
// The page carries the levels of only the tapes that air in its weeks (tools/feed_airing.js, for tools/build.py):
// every tape the schedule plays in a week is among them, and few others are.
{
  const { airing } = require('./feed_airing.js'), K = STATIONS.find((x) => x.key === 'mission');
  if (K && P.tapes.length) for (const w of [0, 1, 5]) {
    const [got] = airing(CAT, [[weekStart(w) - EPOCH, weekStart(w + 1) - EPOCH]]), keep = new Set(got.map(([i, f]) => i + '/' + f));
    const played = new Set(build(K, w, P).filter((g) => g.tape).map((g) => g.id + '/' + g.f));
    const missing = [...played].filter((x) => !keep.has(x));
    if (missing.length) bad(`feed_airing week ${w}: ${missing.length} tapes play without their levels on the page: ${missing.slice(0, 3).join(', ')}`);
    if (keep.size > played.size + 2) bad(`feed_airing week ${w}: ${keep.size} tapes kept for ${played.size} that play`);
  }
}
// No filler runs past a minute: the interval signal is a station's dead air. A station still being built (BUILDING) is
// let off, and says so; once it has none past a minute, the test says to take it off the list.
// A pirate (S.free: 87.9, 558) has each week laid out to its own length, and so have the shops' tapes (S.tapes), so a week's
// lineup played in November's long one, as the checks below do, leaves its last hour empty (laidTo): what comes before that counts.
const MAX_FILLER = 60;
const OWN_LEN = weekLen(weekAt((process.env.ND_NOW ? Date.parse(process.env.ND_NOW) : Date.now()) / 1000) + 1); // the length of the week the catalog's lineups are for: next week's, by the clock
const laidTo = (S, segs) => ((S.free || S.tapes) && lenOf(segs) > OWN_LEN ? Math.max(0, ...segs.filter((g) => g.k === 'prog').map((g) => g.s + g.d)) : Infinity);
for (const S of STATIONS) {
  const long = [0, 1].flatMap((w) => { const segs = w ? build(S, 1, P) : all[S.key]; return segs.filter((g) => g.k === 'interval' && g.d > MAX_FILLER && g.s < laidTo(S, segs)).map((g) => ({ w, g })); });
  if (BUILDING[S.key]) { if (long.length) console.log(`NOTE ${S.call}: still being built (${BUILDING[S.key]}), so the interval signal takes the hours its grid leaves empty`); else bad(`${S.call} has no interval signal past a minute now: take it off BUILDING`); continue; }
  for (const { w, g } of long) bad(`${S.key} week ${w}: ${Math.round(g.d)} s of interval signal at ${Math.round(g.s)} s (limit ${MAX_FILLER} s)`);
}
// determinism
for (const S of STATIONS) { const a = JSON.stringify(build(S, 0, P)), b = JSON.stringify(all[S.key]); if (a !== b) bad(S.key + ' not deterministic'); }
// week-to-week variety
const laidOut = (S) => (S.free || S.tapes) && S.type === 'talk'; // 558, 87.9, 94.5 and 1562, and 107.9; 6925's programs go by turns
for (const S of STATIONS) { if (laidOut(S)) continue; const w1 = build(S, 1, P); const same = w1.length === all[S.key].length && w1.every((g, i) => g.f === all[S.key][i].f); if (same) bad(S.key + ' week 1 identical to week 0'); }
// Theirs is in the lineups themselves, of which this catalog has one each: played in both weeks above, it's the same tapes, and
// where they leave nothing to fill, the same to the last piece (94.5's of 15 March 2027). So they're held to their whole year, by
// how much of each week's time the week before had too: one of 1562's tapes can be a day of programs, on in different weeks.
// But the shops' Christmas tapes come round every few days from Thanksgiving on, as they did in the stores.
const SHOPS_CHRISTMAS = (S, w) => S.tapes && w.slice(5) > '11-22' && w.slice(5) <= '12-27';
for (const S of STATIONS.filter(laidOut)) {
  const { weeks } = JSON.parse(fs.readFileSync(`${__dirname}/../catalog/${S.key}.json`, 'utf8')), mondays = Object.keys(weeks).sort();
  const airs = (w) => weeks[w].flatMap((sl) => sl.p.map((p) => { const [f, secs, , from, to] = p.e.split('|'); return { f: p.i + '/' + f, a: +(from || 0), z: +(to || secs) }; }));
  const both = (was, x) => was.reduce((n, y) => n + (y.f === x.f ? Math.max(0, Math.min(x.z, y.z) - Math.max(x.a, y.a)) : 0), 0);
  const again = mondays.slice(1).map((w, i) => { const was = airs(mondays[i]), on = airs(w); return [w, on.reduce((n, x) => n + both(was, x), 0) / on.reduce((n, x) => n + x.z - x.a, 0)]; }).filter(([w, part]) => part > 1 / 20 && !SHOPS_CHRISTMAS(S, w));
  if (mondays.length < 2 || again.length) bad(`${S.key}: ${mondays.length} weeks laid out, and the week before had a part of these too: ${again.map(([w, part]) => `${Math.round(part * 100)}% of the week of ${w}`).join(', ')}`);
}
// scheduler API at a few instants
const SCH = makeScheduler(P);
const now = Date.UTC(2026, 10, 25, 5, 40) / 1000;
for (const S of STATIONS) { const c = SCH.at(S, now); const up = SCH.upcoming(S, now, 3); const cur = SCH.current(S, now); if (!(c.off >= 0 && c.off < c.seg.d)) bad(S.key + ' bad offset'); if (!(cur.at <= now && cur.seg === c.seg)) bad(S.key + ' current() is not what is on now'); if (up.length !== 3 || up.some((u, i) => i && u.at <= up[i - 1].at)) bad(S.key + ' upcoming not increasing'); console.log(`${S.call}: now=[${c.seg.k}] ${c.seg.t || ''} (+${Math.round(c.off)}s/${Math.round(c.seg.d)}s); next ${up.map(u => new Date(u.at * 1000).toISOString().slice(11, 16) + 'Z ' + (u.seg.t || '')).join(' | ')}`); }
// between(): every start in a stretch, in order, across a week boundary, each with its program's end: just the starts
// the two weeks' schedules have in it. The boundaries: into the short last Central week, into the first Eastern one
// (7 Dec 2026), and into and out of the weeks the clocks change in, March's (167 hours) and November's (169).
const BOUNDS = [1, 2, 15, 16, 49, 50];
// Its time: a talk show's its slot's start; a program's its own, or the minute it's heard from, the load gap ahead of it over.
const listed = (g) => { if (g.at0 != null && !g.joined) return g.at0; const m = Math.ceil(g.s / 60) * 60; return g.k === 'prog' && g.s + (g.lead || 0) >= m ? m : g.s; };
for (const k of BOUNDS) for (const S of STATIONS) {
  const b = weekStart(k), from = b - 3 * 3600, to = b + 3 * 3600, list = SCH.between(S, from, to);
  const want = [k - 1, k].flatMap((w) => SCH.forWeek(S, w).filter((g) => (S.type === 'music' ? g.k === 'music' : (g.k === 'prog' && (!g.pi || g.joined)) || ((g.k === 'signon' || g.k === 'signoff') && !g.n))).map((g) => weekStart(w) + listed(g))).filter((t) => t >= from && t < to);
  if (!list.length && !BUILDING[S.key]) bad(S.key + ' between: nothing listed'); // a station still being built may have nothing in a stretch
  if (list.some((u, i) => u.at < from || u.at >= to || !(u.end > u.at) || (i && u.at < list[i - 1].end - 1e-6))) bad(`${S.key} between, at week ${k}: out of order, out of range, or overlapping`);
  if (list.map((u) => u.at).join() !== want.join()) bad(`${S.key} between, at week ${k}: lists ${list.length} starts, where its two weeks have ${want.length}`);
  // upcoming() lists what starts after its moment, between() what starts in [from, to): a program starting at from
  // exactly (WEMP's Sunday Dreamland does, in the week the clocks go back) is between's and not upcoming's
  const up = SCH.upcoming(S, from, 3).filter((u) => u.at < to), after = list.filter((u) => u.at > from);
  if (up.some((u, i) => !after[i] || Math.abs(u.at - after[i].at) > 1e-6)) bad(S.key + ' between: disagrees with upcoming');
}
// week boundary continuity
for (const k of BOUNDS) for (const S of STATIONS) { const b = weekStart(k); const c1 = SCH.at(S, b - 0.5), c2 = SCH.at(S, b + 0.5), z = c1.segs[c1.segs.length - 1]; if (c1.week !== k - 1 || c2.week !== k || c2.seg.s !== 0 || c1.base + z.s + z.d !== b) bad(`${S.key} week boundary into week ${k}`); }
// Snapshots: every frozen week builds a clean schedule for that week.
const audit = (label, S, segs) => {
  if (segs[0].s !== 0) bad(label + ' first seg not at 0');
  for (let i = 0; i < segs.length; i++) { const g = segs[i]; if (!(g.d > 0)) bad(`${label} seg ${i} non-positive d`); if (i && Math.abs(segs[i - 1].s + segs[i - 1].d - g.s) > 1e-6) bad(`${label} gap/overlap at ${i}`); if (g.k === 'interval' && g.d > MAX_FILLER && g.s < laidTo(S, segs) && !BUILDING[S.key]) bad(`${label}: ${Math.round(g.d)} s of interval signal`); }
  const last = segs[segs.length - 1]; if (Math.abs(last.s + last.d - lenOf(segs)) > 1e-6) bad(`${label} does not end at its week's end, ${lenOf(segs) / HOUR} hours`);
};
// The soft legal ID (src/stations.json schedule.softId: from the week of 7 Dec 2026, on the Taper's Section and
// Nocturne). Built with it (buildStation's soft) for this catalog's weeks 0 and 1, each such station's week audits
// clean, a program never stops for the legal ID, every top of the hour inside one has it read over it at :00 exactly
// (clockAudit), its place in the week's run of legal IDs among the others (runOrder), and the takes are the station's
// two plain legal IDs in turn, the same words in either order, never the third with its slogan; its programs end
// sooner by the stops they no longer make. Every other station's week is the same with it as without it.
{
  const first = weekOf(TABLE.schedule.softId.from);
  if (first !== 2) bad(`the soft legal ID starts in week ${first}, not 2 (7 Dec 2026)`);
  if (softWeek(first - 1) || !softWeek(first) || !softWeek(first + 60)) bad('softWeek: off before the week of 7 Dec 2026, on from it');
  const marked = STATIONS.filter((S) => S.softId).map((S) => S.call).join(' ');
  if (marked !== 'WNOT KTPA') bad(`the stations marked for the soft legal ID: ${marked || 'none'}; expected WNOT KTPA`);
  const MAN = JSON.parse(fs.readFileSync(__dirname + '/../audio/announcements/manifest.json', 'utf8'));
  const words = (c) => c.text.toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').trim().split(/\s+/).sort().join(' ');
  for (const S of STATIONS) for (const w of [0, 1]) {
    const hard = build(S, w, P), soft = buildStation(S, w, P, true), label = `soft ID ${S.key} week ${w}`;
    builtFor.set(soft, w);
    if (!S.softId) { if (JSON.stringify(soft) !== JSON.stringify(hard)) bad(`${label}: its week changed with the soft legal ID, which isn't for it`); continue; }
    const st = {}; audit(label, S, soft); clockAudit(label, S, soft, st); runOrder(label, soft);
    if (soft.some((g) => g.k === 'id' && g.pi === -1)) bad(`${label}: a program stops for a legal ID`);
    const marks = soft.flatMap((g) => (g.sid || []).map(([off, n]) => ({ at: g.s + off, n })));
    if (!marks.length) { bad(`${label}: no program runs through the top of the hour, so nothing to read the ID over`); continue; }
    const legal = MAN.stations.find((x) => x.key === S.key).clips.filter((x) => x.kind === 'legal' && x.approved).map((x) => ({ id: x.id, end: x.voice[1], text: x.text }));
    const used = marks.map((m) => annSoft({ legal }, m.n)), ids = [...new Set(used.map((c) => c.id))].sort();
    if (ids.join() !== 'legal-1,legal-2' || used.some((c, i) => i && c === used[i - 1] && marks[i].n === marks[i - 1].n + 1)) bad(`${label}: the soft legal IDs take ${ids.join(', ')}; expected the plain ones, legal-1 and legal-2, in turn`);
    const plain = legal.filter((c) => ids.includes(c.id)), third = legal.find((c) => !ids.includes(c.id));
    if (plain.length === 2 && words(plain[0]) !== words(plain[1])) bad(`${label}: its two plain legal IDs should say the same words in either order: “${plain[0].text}”, “${plain[1].text}”`);
    if (third && !(third.end > Math.max(...plain.map((c) => c.end)))) bad(`${label}: the legal ID with a slogan (${third.id}) should be the longest`);
    const stops = hard.filter((g) => g.k === 'id' && g.pi === -1).length;
    if (w === 0) console.log(`soft ID ${S.call}: ${marks.length} legal IDs read over its programs at :00 in week 0, where it stops ${stops} times without it; ${st.programs} programs, filler ${(st.filler * 100).toFixed(1)}% of the week`);
  }
}
// Spacing (src/stations.json schedule.spacing: from the week of 7 Dec 2026, the owner's call, 4 Dec): a program doesn't start
// again within 12 hours of its last start on its station where another could start instead, across the week boundary
// too, each week taking what the week before started late in it (spacingBefore). Over nine weeks from spacing's first,
// or from the oldest week in the tree once those before it have moved to their branch (audit P8), chained as the page's
// weeks are, from the committed snapshots: none comes back within six hours, and the few within twelve are where every
// program the station could start had played within them. Before 7 Dec a week is as it was.
{
  if (weekOf(TABLE.schedule.spacing.from) !== 2 || spaceWeek(1) || !spaceWeek(2) || SPACE !== 12 * HOUR) bad('spacing: twelve hours, from the week of 7 Dec 2026');
  const dir = __dirname + '/../snapshots', repo = loadSnapshots(fs.readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort().map((n) => JSON.parse(fs.readFileSync(dir + '/' + n, 'utf8'))));
  const w0 = Math.max(api.FIRST.spacing, repo[0].week), end = w0 + 8, before = spacingBefore(repo, end), sch = schedulerFor(repo, { before }), report = [];
  if (Object.keys(before).map(Number).join() !== Array.from({ length: 9 }, (_, i) => w0 + i).join()) bad(`spacingBefore: weeks ${Object.keys(before).join(', ')}, not ${w0} to ${end}`);
  const key = (g) => api.hash(g.id + '/' + g.f).toString(36); // as a week's tail names a program (progKey)
  for (const S of STATIONS) {
    if (S.type !== 'prog') continue;
    // The week before the first as its own schedule has it, or, with its snapshot gone, as the first week's tail does.
    const from = repo[0].week < w0 ? w0 - 1 : w0, last = new Map(from < w0 ? [] : ((before[w0] || {})[S.key] || []).map(([k, s]) => [k, weekStart(w0) - s]));
    let in12 = 0, closest = Infinity;
    for (let w = from; w <= end; w++) for (const g of sch.forWeek(S, w)) {
      if (g.k !== 'prog' || g.pi !== 0) continue;
      const k = key(g), t = weekStart(w) + g.s;
      if (w >= w0 && last.has(k)) { const gap = (t - last.get(k)) / HOUR; if (gap < 6) bad(`spacing: ${S.call} starts “${g.t}” again ${gap.toFixed(1)} hours on, in week ${w}`); if (gap < 12) in12++; closest = Math.min(closest, gap); }
      last.set(k, t);
    }
    report.push(`${S.call} ${in12 ? in12 + ' within 12 h, ' : ''}closest ${closest === Infinity ? 'never' : closest.toFixed(1) + ' h'}`);
  }
  const on = (w) => new Date(weekStart(w) * 1000).toISOString().slice(0, 10);
  console.log(`spacing, the nine weeks of ${on(w0)} to ${on(end)} with their boundaries: ${report.join('; ')}`);
}
// Late starts (src/stations.json schedule.late: from the week of 4 Jan 2027, on the five old-time radio stations): a
// program goes right behind one that ran up to two minutes past its half hour, so less of the week is fill. Before then
// the week is as it was.
{
  const first = weekOf(TABLE.schedule.late.from), marked = STATIONS.filter((S) => S.late), otr = 'whodunit,midnight,rocket,saddle,laugh';
  if (first !== 6 || api.lateWeek(5) || !api.lateWeek(6) || api.LATE_BY !== 120) bad('late starts: up to two minutes, from the week of 4 Jan 2027');
  if (marked.map((x) => x.key).join() !== otr) bad(`the stations marked for late starts: ${marked.map((x) => x.key).join() || 'none'}; expected ${otr}`);
  for (const [d, B, want, what] of [[1760, 1830, true, 'a half hour that ends on the hour'], [1761, 1830, false, 'one that would end after it'], [1700, 1921, false, 'one over two minutes late'],
    [1700, 3630, false, 'one at the top of the hour'], [850, 920, true, 'a quarter hour'], [3000, 5500, false, 'an hour, which starts on the hour alone']]) if (api.lateStart(d, B) !== want) bad(`late starts: ${what} (${d} s at ${B}) should${want ? '' : "n't"} start late`);
  const fillOf = (segs) => segs.filter((g) => g.k === 'music').reduce((a, g) => a + g.d, 0) / HOUR;
  for (const S of marked) {
    const label = `late starts ${S.key} week ${first}`, plain = { ...S, late: false };
    if (JSON.stringify(build(S, first - 1, P)) !== JSON.stringify(build(plain, first - 1, P))) bad(`late starts ${S.key}: the week before their first has some`);
    const segs = build(S, first, P), was = build(plain, first, P), behind = segs.filter((g) => g.k === 'imaging' && g.s % QH);
    audit(label, S, segs); clockAudit(label, S, segs); runOrder(label, segs);
    if (!behind.length || !(fillOf(segs) < fillOf(was))) bad(`${label}: ${behind.length} programs start late, and ${fillOf(segs).toFixed(1)} hours of records fill it, ${fillOf(was).toFixed(1)} without them`);
    console.log(`late starts ${S.call}: ${behind.length} in week ${first}, whose fill is ${fillOf(segs).toFixed(1)} hours of records, not ${fillOf(was).toFixed(1)}`);
  }
  // Rocket's science hour too (blockTargets): behind a show that ran 46 seconds past the half hour, a quarter hour's starts
  // at once, and there's time for another; in the week before, and on a station without late starts, it waits for its mark.
  const S = STATIONS.find((x) => x.key === 'rocket'), [{ name, at }] = S.blocks, eps = [1836, 840, 840].map((d, i) => ({ k: 'prog', id: 'made-up', f: `${i}.mp3`, d, t: '', a: 'made up', y: '' }));
  const PB = Object.assign(Object.create(P), { blk_rocket: [{ series: 'made up', blk: name, eps }] });
  const monday = (St, k) => build(St, k, PB).filter((g) => g.id === 'made-up' && g.s < DAY).map((g) => g.s - at * HOUR).join();
  const got = [monday(S, first), monday({ ...S, late: false }, first), monday(S, first - 1)], want = ['10,1856,2710', '10,2710', '10,2710'];
  if (got.join() !== want.join()) bad(`late starts in Rocket's block: its hour's shows start at ${got.join('; ')}; expected ${want.join('; ')}`);
}
// The weeks (audit C4). Before 7 Dec 2026 a week starts at Monday 00:00 Central Standard Time, 06:00 UTC; from it, at
// Monday 00:00 Eastern time as the time-zone database has it (America/New_York), daylight saving time and all, for
// the next 30 years. weekAt finds the week of any moment, and the Python tools (tools/ndlib.py) count them the same way.
{
  const tz = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', weekday: 'short', hour: '2-digit', minute: '2-digit' });
  const east = (t) => tz.format(new Date(t * 1000)), first = weekOf(TABLE.schedule.eastern.from), long = {};
  if (first !== 2) bad(`the first Eastern week is week ${first}, not 2 (7 Dec 2026)`);
  for (let k = -3; k < first; k++) if (weekStart(k) !== EPOCH + k * WEEK) bad(`week ${k} should start at Monday 00:00 Central Standard Time`);
  if (weekLen(first - 1) !== 167 * HOUR) bad(`the last Central week runs ${weekLen(first - 1) / HOUR} hours, not 167`);
  for (let k = first; weekStart(k) < Date.UTC(2057, 0, 1) / 1000; k++) {
    const t = weekStart(k), L = weekLen(k), y = new Date(t * 1000).getUTCFullYear();
    if (east(t) !== 'Mon 00:00') bad(`week ${k} starts at ${east(t)} Eastern`);
    if (t % HOUR) bad(`week ${k} starts off the hour`);
    if (weekOf(new Date(t * 1000).toISOString().slice(0, 10)) !== k) bad(`weekOf disagrees with weekStart for week ${k}`);
    if (weekAt(t) !== k || weekAt(t - 0.5) !== k - 1 || weekAt(t + L - 0.5) !== k) bad(`weekAt is wrong around the start of week ${k}`);
    if (L !== WEEK) (long[y] = long[y] || []).push(L / HOUR);
  }
  const years = Object.keys(long);
  if (years.length !== 30 || years.some((y) => long[y].join() !== '167,169')) bad(`each year from 2027 should have one week of 167 hours and one of 169, in that order: ${JSON.stringify(long).slice(0, 200)}`);
  const py = JSON.parse(require('child_process').execFileSync('python3', ['-c', 'import json, sys; sys.path.insert(0, "tools"); import ndlib; print(json.dumps([int(ndlib.week_start(k).timestamp()) for k in range(-3, 1600)]))'], { cwd: __dirname + '/..', encoding: 'utf8' }));
  const differ = py.findIndex((t, i) => t !== weekStart(i - 3));
  if (py.length !== 1603 || differ >= 0) bad(`tools/ndlib.py starts week ${differ - 3} at ${py[differ]}, the engine at ${weekStart(differ - 3)}`);
  // The weeks the clocks change in build as cleanly as any: each ends at its own length, with the legal ID at each of
  // its tops of the hour.
  for (const k of [15, 49]) for (const S of STATIONS) {
    const segs = build(S, k, P), label = `week ${k} (${weekLen(k) / HOUR} hours) ${S.key}`;
    audit(label, S, segs); clockAudit(label, S, segs, undefined, ID, S.type === 'feed' ? build(S, k - 1, P) : null);
  }
  // A program running through the clock change, at 2 AM Eastern on the second Sunday of March and the first of
  // November (the owner's ask, 4 Dec 2026), plays on in real time: every recording of it once, in order, back to back but
  // for its legal IDs, as long on the air as its recordings run, neither cut off by the hour the clock skips nor
  // played again in the hour it repeats. The schedule runs on real time from each week's start, so it can't do either;
  // this holds it to that. The legal IDs,
  // stopped or read over the music, land on the clock's tops of the hour on both sides of the change. Only the
  // stations of long programs can have one running through it: the Taper's Section, Nocturne, Story Hour.
  const wall = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit', second: '2-digit', hour12: true, timeZoneName: 'short' });
  const at = (t) => wall.format(new Date(t * 1000));
  for (const [k, change] of [[15, Date.UTC(2027, 2, 14, 7) / 1000], [49, Date.UTC(2027, 10, 7, 6) / 1000]]) {
    const through = [];
    for (const S of STATIONS.filter((x) => ['tapers', 'nocturne', 'storytime'].includes(x.key))) {
      const segs = build(S, k, P), base = weekStart(k), label = `week ${k}, the clock change, ${S.call}`;
      for (let i = 0; i < segs.length; i++) {
        if (segs[i].k !== 'prog' || segs[i].pi !== 0) continue;
        let j = i + 1; while (j < segs.length && segs[j].pi) j++; // its recordings, with any legal ID stopped between them
        const run = segs.slice(i, j), items = run.filter((g) => g.pi >= 0), whole = segs[i].p ? [...P.shows, ...P.works].find((x) => x.meta === segs[i].p) : null; // a story is one recording
        const from = base + run[0].s, to = base + run[run.length - 1].s + run[run.length - 1].d;
        if (!(from < change && change < to)) continue;
        through.push(`${S.call}, ${at(from)} to ${at(to)}, ${((to - from) / 60).toFixed(0)} min, ${items.length} recordings`);
        if (items.some((g, n) => g.pi !== n)) bad(`${label}: the program running through it plays its recordings out of order or not once each`);
        if (whole && items.length !== whole.items.length) bad(`${label}: the program running through it plays ${items.length} of its ${whole.items.length} recordings`);
        if (Math.abs(to - from - run.reduce((x, g) => x + g.d, 0)) > 1e-6) bad(`${label}: the program running through it doesn't run back to back in real time`);
      }
      // (but for the ID Story Hour stops for between two parts of a story that runs through the hour: it goes in the
      // break between parts nearest the top of the hour, a voice over a voice being heard as neither, and clockAudit
      // holds it to that)
      for (const g of segs) {
        for (const x of [...(g.k === 'id' && !(S.key === 'storytime' && g.pi === -1) ? [g.s] : []), ...(g.sid || []).map(([off]) => g.s + off)]) {
          const t = Math.round(base + x), m = at(t);
          if (!/:00:00 /.test(m)) bad(`${label}: a legal ID at ${m}, off the clock's top of the hour`);
        }
      }
    }
    if (!through.length) console.log(`week ${k}: no long program runs through the clock change in this catalog`);
    else console.log(`week ${k}, the clocks ${k === 15 ? 'go forward' : 'go back'} at 2 AM: ${through.join('; ')}, all of it, once`);
  }
  console.log(`the weeks: Monday 00:00 Central to ${new Date(weekStart(first) * 1000).toISOString().slice(0, 16)}Z, the last ${weekLen(first - 1) / HOUR} hours; then Monday 00:00 Eastern, checked for ${years.length} years against the time-zone database and tools/ndlib.py`);
}
const snapDir = __dirname + '/../snapshots';
const snaps = fs.existsSync(snapDir) ? fs.readdirSync(snapDir).filter((n) => n.endsWith('.json')).sort() : [];
for (const n of snaps) {
  const s = JSON.parse(fs.readFileSync(snapDir + '/' + n, 'utf8'));
  const w = weekOf(s.from);
  if (n !== s.from + '.json') bad(`${n} says it starts ${s.from}`);
  if (!Number.isInteger(w)) { bad(`${n}: ${s.from} is not a schedule Monday`); continue; }
  const Ps = withBreak(excludeFiles(applyGap(applyLevels(parseCatalog(s.catalog), s.levels || {}), s.gap || 0), s.exclude), s.brk || 0);
  for (const S of STATIONS) { if (!onAir(S, Ps)) continue; const segs = build(S, w, Ps), at = (k) => api.holTargets(S, w, Ps).filter((h) => h[k]).map((h) => h.at); audit(`${n} ${S.key}`, S, segs); clockAudit(`${n} ${S.key}`, S, segs, null, s.brk || ID, S.type === 'feed' && w ? build(S, w - 1, Ps) : null, { week: w, exact: at('exact'), set: at('set') }); } // a feed or a music station with no records that week isn't on the air
  console.log(`snapshot ${s.from} (week ${w}): ${s.exclude.length} files held out, levels for ${Object.values(s.levels || {}).reduce((k, o) => k + Object.keys(o || {}).length, 0)} files, ${s.gap ? s.gap + ' s load gap' : 'no load gap'}, ${s.brk ? s.brk + ' s station breaks' : 'station breaks of ' + ID + ' s'}`);
}
// The old-time commercials (catalog/ads.json; the owner's call of 10 Dec 2026): its first ones (e) are WEMP's too, and those the
// survey found since (fl) are the old-time radio stations' alone. A week drafted before those came plays as it did; each
// of them airs its own stretch of its file, under its title, also where a file has several; no gap plays two of one
// sponsor's; and with this many, none comes round on a station far more often than the rest.
{
  const A = CAT.ads, bare = { k: A.k, i: A.i, e: A.e.map((e) => e.split('|').slice(0, 2).join('|')) }, before = parseCatalog(Object.assign({}, CAT, { ads: bare }));
  if (before.otrads.length !== A.e.length || before.otrads.some((x, i) => x !== before.ads[i] || x.g !== undefined)) bad(`a week drafted before the survey's commercials should have the first ${A.e.length} alone: ${before.otrads.length}`);
  const two = parseCatalog(Object.assign({}, CAT, { ads: Object.assign({}, bare, { fl: [{ i: 'x', k: 'ad', e: ['a.mp3|140|Ajax: the foaming cleanser|1950|5|64.5', 'a.mp3|140|Duz: does everything|1950|70|131', 'b.mp3|61|Lux: a star|'] }] }) }));
  const [cut, deep, whole] = applyLevels(two, { x: { 'a.mp3': [0.7, 6, 135] } }).otrads.slice(-3);
  if (cut.skip !== 6 || cut.out !== 64.5 || cut.d !== 59 || cut.g !== 'Ajax' || cut.y !== '1950' || deep.skip !== 70 || deep.out !== 131 || deep.d !== 61 || deep.g !== 'Duz' || whole.rng || whole.d !== 61 || whole.g !== 'Lux') bad(`a commercial's stretch, its length, its sponsor and its year: ${JSON.stringify([cut, deep, whole])}`);
  const old = ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh'], draws = (S) => (S.fill || []).map(([n]) => n), of = TABLE.stations;
  if (of.some((S) => old.includes(S.key) !== draws(S).includes('otrads')) || of.some((S) => draws(S).includes('ads') !== (S.key === 'wemp'))) bad('the old-time radio stations draw on all the commercials, WEMP on the first ones, and no other station on either');
  const Px = withBreak(applyGap(applyLevels(parseCatalog(CAT), JSON.parse(fs.readFileSync(__dirname + '/../catalog/levels.json', 'utf8')).items), 2), 12), most = [];
  for (const S of STATIONS.filter((x) => old.includes(x.key))) {
    const n = new Map(Px.otrads.map((x) => [x.t, 0])), segs = build(S, 1, Px);
    let gap = new Set();
    for (const g of segs) {
      if (g.k === 'prog' || g.k === 'id') gap = new Set();
      if (g.k !== 'ad' && g.k !== 'psa') continue;
      if (gap.has(g.g)) bad(`${S.key}: two of ${g.g}'s commercials in the gap at ${Math.round(g.s)} s`);
      gap.add(g.g); n.set(g.t, n.get(g.t) + 1);
    }
    const v = [...n.values()].sort((x, y) => x - y), mid = v[v.length >> 1], top = v[v.length - 1];
    if (top > 2 * mid + 4) bad(`${S.key}: one commercial airs ${top} times in a week, where the middle one airs ${mid}`);
    most.push(`${S.key} ${mid} (${top})`);
  }
  console.log(`the old-time stations' ${Px.otrads.length} commercials: the times a week the middle one airs, and the most any does: ${most.join(', ')}`);
}
// The load gap: every recording's slot opens with it (lead), its length grows by it, station sounds and
// the program objects themselves don't, and a partial snapshot keeps the gap of the one before it.
{
  const PG = applyGap(applyLevels(parseCatalog(CAT), {}), 2), P0 = parseCatalog(CAT);
  const ep = PG.whodunit[0].eps[0], ep0 = P0.whodunit[0].eps[0], tr = PG.shows[0].items[0], tr0 = P0.shows[0].items[0];
  if (ep.lead !== 2 || ep.d !== ep0.d + 2) bad(`applyGap: an episode should get a 2 s lead and 2 s more slot, got lead ${ep.lead}, d ${ep.d} from ${ep0.d}`);
  if (tr.lead !== 2 || tr.d !== tr0.d + 2) bad('applyGap: a concert track should get the lead');
  if (PG.g78[0].lead !== 2 || PG.ads[0].lead !== 2 || PG.vault[0].lead !== 2) bad('applyGap: records, ads and vault copies should all get the lead');
  if (PG.whodunit[0].lead !== undefined || PG.shows[0].lead !== undefined) bad('applyGap: a series or a show is not a recording');
  if (applyGap(parseCatalog(CAT), 0).g78[0].lead !== undefined) bad('applyGap: no gap, no lead');
  const [a, b, c] = api.loadSnapshots([{ from: '2026-11-23', exclude: [], catalog: CAT }, { from: '2026-11-30', exclude: [], gap: 2, catalog: CAT }, { from: '2026-12-07', exclude: [], partial: true, catalog: {} }]);
  if (a.gap !== 0 || b.gap !== 2 || c.gap !== 2) bad(`loadSnapshots: gaps ${a.gap}, ${b.gap}, ${c.gap}; expected 0, 2 and 2`);
  // A later week that drops a station's catalog (null: tools/build.py changed_catalog) hasn't it; the week before keeps it.
  const [d0, d1] = api.loadSnapshots([{ from: '2026-11-23', exclude: [], catalog: CAT }, { from: '2026-11-30', exclude: [], partial: true, catalog: { numbers: null } }]);
  const N6925 = STATIONS.find((x) => x.key === 'numbers');
  if (!onAir(N6925, d0.P) || onAir(N6925, d1.P)) bad('loadSnapshots: a station\'s catalog sent as null in a later week should drop it from that week, and only from that week');
  if (a.P.g78[0].lead !== undefined || b.P.g78[0].lead !== 2 || c.P.g78[0].lead !== 2) bad('loadSnapshots: the lead should follow each week\'s gap');
  // In a week with the gap, a recording never starts less than its lead after the slot before it ends: the scheduler packs whole slots.
  for (const S of STATIONS) { const segs = build(S, 1, b.P); for (let i = 1; i < segs.length; i++) { const g = segs[i]; if (g.f && g.lead !== 2) { bad(`gap week: ${S.key} plays ${g.f} with lead ${g.lead}`); break; } } }
}
// Holding files out: they never air, emptied series and shows drop away, and the week stays whole.
{
  const P2 = parseCatalog(CAT), gone = P2.whodunit[0].eps.map((e) => e.id + '/' + e.f).concat(P2.shows[0].items.slice(0, 2).map((x) => x.id + '/' + x.f));
  excludeFiles(P2, gone);
  if (P2.whodunit.length !== P.whodunit.length - 1) bad('excludeFiles: a series with every episode held out should drop away');
  if (P2.shows[0].items.length !== P.shows[0].items.length - 2) bad('excludeFiles: held-out tracks should leave the rest of the show');
  if (P2.vault.some((x) => gone.includes(x.id + '/' + x.f))) bad('excludeFiles: held-out tracks still in the vault pool');
  for (const S of STATIONS) { const segs = build(S, 0, P2); audit('excluded ' + S.key, S, segs); clockAudit('excluded ' + S.key, S, segs); if (segs.some((g) => g.f && gone.includes(g.id + '/' + g.f))) bad(`excludeFiles: ${S.key} still plays a held-out file`); }
  const two = makeScheduler((w) => (w < 1 ? P : P2)), t1 = weekStart(1) + 3600;
  const W = STATIONS.find((x) => x.key === 'whodunit');
  if (JSON.stringify(two.forWeek(W, 0)) !== JSON.stringify(all.whodunit)) bad('makeScheduler: week 0 should use its own catalog');
  if (two.forWeek(W, 1).some((g) => g.f && gone.includes(g.id + '/' + g.f))) bad('makeScheduler: week 1 should use the later catalog');
  if (!two.at(W, t1).seg) bad('makeScheduler over two catalogs: no segment');
}
// The page's form: a later snapshot listing only changed stations takes the rest from the one before.
{
  const full = { from: '2026-11-23', exclude: [], catalog: CAT }, later = { from: '2026-11-30', exclude: [], partial: true, catalog: { tapers: { k: 'tapers', s: CAT.tapers.s.slice(1) } } };
  const [a, b] = api.loadSnapshots([full, later]);
  if (a.week !== 0 || b.week !== 1) bad('loadSnapshots: weeks');
  if (b.P.shows.length !== a.P.shows.length - 1 || b.P.whodunit.length !== a.P.whodunit.length) bad('loadSnapshots: a partial snapshot should change only the stations it lists');
}
// Levels (catalog/levels.json): a file with an entry is scheduled for its trimmed length, rounded up to a
// whole second, and carries its skip point and gain; one without plays whole; a bad entry is ignored.
{
  const P3 = parseCatalog(CAT), ep = P3.whodunit[0].eps[0], other = P3.whodunit[0].eps[1], tr = P3.shows[0].items.find((t) => P3.vault.some((v) => v.f === t.f));
  const ep3 = P3.whodunit[0].eps[3];
  const LV = {}; for (const [x, v] of [[ep, [-3.5, 1.2, 1700.4]], [other, [2, 9, 9]], [ep3, [7.5, 0, 1000, 2.5]], [tr, [1.5, 0.4, 200]]]) (LV[x.id] = LV[x.id] || {})[x.f] = v; // each under its own Archive item: a series' episodes come from several
  const d0 = other.d;
  applyLevels(P3, LV);
  if (ep.d !== 1700 || ep.skip !== 1.2 || ep.gain !== -3.5 || ep.gain0 !== -3.5) bad(`applyLevels: expected d 1700, skip 1.2, gain -3.5 with or without the limiter, got ${ep.d}, ${ep.skip}, ${ep.gain}, ${ep.gain0}`);
  if (ep3.gain !== 7.5 || ep3.gain0 !== 2.5) bad(`applyLevels: a fourth number is the gain without the limiter: expected 7.5 and 2.5, got ${ep3.gain} and ${ep3.gain0}`);
  if (other.d !== d0 || other.skip !== undefined) bad('applyLevels: an entry that ends before it starts should be ignored');
  if (P3.whodunit[0].eps[2].skip !== undefined) bad('applyLevels: a file with no entry should play whole');
  const v = P3.vault.find((x) => x.f === tr.f);
  if (tr.d !== 200 || v.d !== 200 || v.gain !== 1.5) bad('applyLevels: a concert track and its vault copy should both take the levels');
  // On the page: a later snapshot lists only the items whose levels change, and null for levels that went away.
  const [a, b, c] = api.loadSnapshots([{ from: '2026-11-23', exclude: [], catalog: CAT, levels: LV }, { from: '2026-11-30', exclude: [], partial: true, catalog: {}, levels: { [tr.id]: null } }, { from: '2026-12-07', exclude: [], partial: true, catalog: {} }]);
  const find = (Px) => Px.whodunit[0].eps.find((x) => x.f === ep.f), tfind = (Px) => Px.shows[0].items.find((x) => x.f === tr.f);
  if (find(a.P).skip !== 1.2 || find(b.P).skip !== 1.2 || find(c.P).skip !== 1.2) bad('loadSnapshots: levels should carry into later partial snapshots');
  if (tfind(a.P).skip !== 0.4 || tfind(b.P).skip !== undefined || tfind(c.P).skip !== undefined) bad('loadSnapshots: levels set to null should go away, and stay gone');
  // The real table: every station, several weeks, audits clean with its trimmed lengths.
  const lvPath = __dirname + '/../catalog/levels.json';
  if (fs.existsSync(lvPath)) {
    const T = JSON.parse(fs.readFileSync(lvPath, 'utf8')), PL = applyLevels(parseCatalog(CAT), T.items);
    let n = 0;
    const before = (S, w, Px) => (S.type === 'feed' && w ? build(S, w - 1, Px) : null);
    for (const S of STATIONS) for (const w of [0, 1, 2]) { const segs = build(S, w, PL); audit(`levels ${S.key} week ${w}`, S, segs); clockAudit(`levels ${S.key} week ${w}`, S, segs, undefined, ID, before(S, w, PL)); }
    // and with the load gap, as weeks from 30 Nov have it
    const PG = applyGap(applyLevels(parseCatalog(CAT), T.items), 2);
    for (const S of STATIONS) for (const w of [0, 1, 2, 3]) { const segs = build(S, w, PG); audit(`levels and gap ${S.key} week ${w}`, S, segs); clockAudit(`levels and gap ${S.key} week ${w}`, S, segs, undefined, ID, before(S, w, PG)); }
    // Mission Control with its levels: a year of weeks, each going on from the one before (from 1 Feb 2027 some start in
    // a stretch after closed-up dead air), how much dead air the tapes lose, and where the hourly IDs go.
    const K = STATIONS.find((x) => x.key === 'mission');
    if (K) for (let w = 4, prev = build(K, 3, PG); w < 60; w++) { const segs = build(K, w, PG); clockAudit(`levels and gap ${K.key} week ${w}`, K, segs, undefined, ID, prev, { week: w }); prev = segs; }
    if (K && PG.tapes.some((x) => x.gaps)) {
      const ls = require('./loudness_survey.js');
      if (ls.CLOSE_MIN !== api.CLOSE_MIN || ls.CLOSE_KEEP !== api.CLOSE_KEEP || ls.CLOSE_RUN !== api.CLOSE_RUN) bad(`the page closes up dead air over ${api.CLOSE_MIN} s to ${api.CLOSE_KEEP} s at each end, joined across ${api.CLOSE_RUN} s; the measuring lays the pauses for ${ls.CLOSE_MIN}, ${ls.CLOSE_KEEP} and ${ls.CLOSE_RUN} s`);
      for (const gp of [[[0, 20], [25, 50], [70, 71], [75, 99], [100, 101], [105, 130]], [[3, 30]], []]) if (JSON.stringify(ls.shutOf(gp)) !== JSON.stringify(api.shutOf(gp))) bad(`the page and the measuring close up ${JSON.stringify(gp)} differently: ${JSON.stringify(api.shutOf(gp))} and ${JSON.stringify(ls.shutOf(gp))}`);
      let jumps = 0, saved = 0, tapeIDs = 0, inQuiet = 0; const dev = [];
      for (const w of [0, 1, 2, 3]) {
        const segs = build(K, w, PG);
        segs.forEach((g, i) => {
          if (g.jump) { jumps++; saved += g.skip - segs[i - 1].out; }
          if (g.k !== 'id') return;
          const a = segs[i - 1], b = segs[i + 1];
          if (a && b && a.tape && b.f === a.f) { tapeIDs++; dev.push(Math.abs(g.s - Math.round(g.s / HOUR) * HOUR)); if (shut(a).some(([x]) => Math.abs(a.out - x) < 1e-6)) inQuiet++; }
        });
      }
      dev.sort((x, y) => x - y);
      console.log(`KAPO dead air, four weeks with levels: ${jumps} stretches over ${api.CLOSE_MIN} s closed up (${Math.round(saved / 60)} min the listener doesn't sit through); ${tapeIDs} IDs inside tapes, ${inQuiet} of them in dead air, a median ${Math.round(dev[dev.length >> 1] || 0)} s from the hour (at most ${Math.round(dev[dev.length - 1] || 0)} s)`);
    }
    const vis = new Set(), seen = new Set(); const walk = (o) => { if (!o || typeof o !== 'object' || vis.has(o)) return; vis.add(o); if (Array.isArray(o)) return o.forEach(walk); if (o.f && o.skip !== undefined && !seen.has(o.id + '/' + o.f)) { seen.add(o.id + '/' + o.f); n++; } for (const k of ['eps', 'items']) if (o[k]) walk(o[k]); };
    Object.values(PL).forEach(walk);
    console.log(`levels: ${T.files} files in catalog/levels.json, ${n} in this catalog; every station audits clean over weeks 0–2`);
  }
}
// The longer station break (a snapshot's brk, 12 s from the week of 7 Dec): every station audits clean
// with it, every break before a program, legal ID and sweeper is long enough for each of the station's
// recordings of its kind (audio/announcements), music stations air a sweeper about every quarter hour,
// and each break carries its place in the week's run of them (n). A week without it schedules as before.
{
  const lvPath = __dirname + '/../catalog/levels.json', T = fs.existsSync(lvPath) ? JSON.parse(fs.readFileSync(lvPath, 'utf8')).items : {};
  const PB = 12, PG = applyGap(applyLevels(parseCatalog(CAT), T), 2), PB12 = withBreak(applyGap(applyLevels(parseCatalog(CAT), T), 2), PB);
  if (Object.keys(PB12).includes('brk') || PB12.brk !== PB || withBreak(parseCatalog(CAT), 0).brk !== undefined) bad('withBreak: the break should go with the catalog, out of sight of its lists');
  const [a, b, c, d] = loadSnapshots([{ from: '2026-11-23', exclude: [], catalog: CAT }, { from: '2026-11-30', exclude: [], gap: 2, catalog: CAT }, { from: '2026-12-07', exclude: [], partial: true, brk: PB, catalog: {} }, { from: '2026-12-14', exclude: [], partial: true, catalog: {} }]);
  if (a.brk || b.brk || c.brk !== PB || d.brk !== PB || a.P.brk || b.P.brk || c.P.brk !== PB || d.P.brk !== PB || d.gap !== 2) bad(`loadSnapshots: breaks ${a.brk}, ${b.brk}, ${c.brk}, ${d.brk}; expected none, none, ${PB} and ${PB}, a partial snapshot keeping the one before's`);
  const MAN = JSON.parse(fs.readFileSync(__dirname + '/../audio/announcements/manifest.json', 'utf8'));
  const recs = Object.fromEntries(MAN.stations.map((st) => [st.key, { legal: st.clips.filter((x) => x.kind === 'legal').map((x) => ({ id: x.id, end: x.voice[1] })), sweeper: st.clips.filter((x) => x.kind !== 'legal').map((x) => Object.assign({ id: x.id, end: x.voice[1] }, x.year ? { yr: x.year } : {})) }]));
  // The Jukebox names its week's year among its sweepers, and no other year: each break carries the week's year.
  { const J = STATIONS.find((x) => x.key === 'jukebox');
    if (J && recs.jukebox) {
      const segs = build(J, 2, PB12), yr = PB12.jukeYear, brks = segs.filter((g) => g.k === 'imaging'), picks = brks.map((g) => annChoose(recs.jukebox, g, g.d)).filter(Boolean);
      const years = new Set(picks.filter((c) => c.yr).map((c) => c.yr));
      if (!yr || !brks.length || brks.some((g) => g.yr !== yr)) bad(`jukebox: its breaks should carry the week's year (${yr})`);
      else if (years.size !== 1 || !years.has(yr)) bad(`jukebox: the year lines its breaks play: ${[...years].join(', ') || 'none'}; expected ${yr} alone`);
      else console.log(`the Jukebox's week of ${yr}: ${picks.filter((c) => c.yr).length} of its ${picks.length} sweepers name the year`);
    } }
  // and the jingles, every take, approved or not: each must fit too. The top of the hour takes the legal IDs
  // in turn, each as its jingle, or as the voice alone for a line without one (as tools/build.py lays it out)
  const JMAN = JSON.parse(fs.readFileSync(__dirname + '/../audio/jingles/manifest.json', 'utf8'));
  for (const st of JMAN.stations) {
    const jg = Object.fromEntries(st.clips.map((x) => [x.legal, { id: x.id, end: x.seconds, jingle: true }]));
    recs[st.key].top = recs[st.key].legal.map((x) => jg[x.id] || x);
    for (const v of st.voice_only || []) if (jg[v.legal] || !recs[st.key].legal.some((x) => x.id === v.legal)) bad(`${st.call} ${v.legal}: listed as voice only, so it should be one of its legal IDs, without a jingle`);
    for (const x of st.clips) if (!(x.seconds > x.voice[1] && x.voice[0] > 0 && x.legal === 'legal-' + x.id.split('-')[1])) bad(`${st.call} ${x.id}: its voice (${JSON.stringify(x.voice)}) should end inside its ${x.seconds} s, and it should be ${'legal-' + x.id.split('-')[1]} over the bed`);
  }
  for (const st of MAN.stations) for (const x of st.clips) if (!(Array.isArray(x.voice) && x.voice[0] > 0 && x.voice[0] < x.voice[1] && x.voice[1] <= x.seconds + 0.1)) bad(`${st.call} ${x.id}: where its voice is (${JSON.stringify(x.voice)}) should lie inside its ${x.seconds} s`);
  // A new station waits for its announcer: until its takes are approved its breaks play its own sound (Mission
  // Control's, the Quindar tones alone). Once it has takes it comes off this list, or the test says so.
  const AWAITING = {};
  for (const S of STATIONS) {
    const has = !!(recs[S.key] && recs[S.key].legal.length && recs[S.key].sweeper.length);
    if (AWAITING[S.key]) { if (has) bad(`${S.call} has recorded announcements now: take it off AWAITING`); else console.log(`NOTE ${S.call}: no recorded announcements yet (${AWAITING[S.key]}), so its breaks play its own sound`); }
    else if (!has) bad(`${S.call}: no recorded legal IDs or sweepers in audio/announcements`);
  }
  // A Quindar station's takes go between the tones, as the page has them (it marks them q when it loads).
  for (const S of STATIONS) if (S.quindar && recs[S.key]) for (const list of Object.values(recs[S.key])) for (const c of list) c.q = true;
  const fitStats = (S, segs) => {
    const st = { breaks: 0, chime: 0, jingle: 0, none: 0, skipped: 0, tight: Infinity }, a = recs[S.key];
    for (const g of segs) {
      if (g.k !== 'id' && g.k !== 'imaging') continue;
      const list = g.k === 'imaging' ? a.sweeper.filter((c) => !c.yr || c.yr === g.yr) : a.top && a.top.length ? a.top : a.legal, pick = annChoose(a, g, g.d); // a year's line only in its week (the Jukebox)
      st.breaks++;
      if (!pick) { st.none++; continue; }
      if (pick !== list[g.n % list.length]) st.skipped++;
      if (pick.jingle) st.jingle++;
      if (annChime(pick, g.d)) st.chime++;
      st.tight = Math.min(st.tight, ...list.map((x) => g.d - x.end - (x.q ? api.Q_PRE + api.Q_POST : x.jingle ? 0 : ANN_TAIL)));
    }
    return st;
  };
  // A talk station's lineup in the catalog is one week's, the next by the clock (tools/ndlib.py head_catalog), so it's
  // checked in that week. In another, KOTW's sun sets at another time and a stop can be cut to a second, as it never is on
  // the air: with the weeks of 18 January and 8 February 2027 that would have failed here, the week before each.
  const next = weekAt((process.env.ND_NOW ? Date.parse(process.env.ND_NOW) : Date.now()) / 1000) + 1, weeksOf = (S) => (S.type === 'talk' ? [next] : [0, 1, 2, 3]);
  const sweeps = Object.fromEntries(STATIONS.filter((x) => x.type === 'music').map((x) => [x.key, []]));
  for (const S of STATIONS) for (const w of weeksOf(S)) {
    const segs = build(S, w, PB12), label = `${PB} s breaks ${S.key} week ${w}`;
    const ck = {}; audit(label, S, segs); clockAudit(label, S, segs, ck, PB, S.type === 'feed' && w ? build(S, w - 1, PB12) : null);
    runOrder(label, segs);
    for (let i = 0; i < segs.length; i++) {
      const g = segs[i], nx = segs[i + 1];
      if (g.k !== 'id' && g.k !== 'imaging') continue;
      if (S.type === 'talk') break; // a talk station's breaks keep its shows' clocks (tools/test_talk.js)
      if ((i === 0 && g.s === 0) || g.s + g.d > lenOf(segs) - 1e-6) continue; // astride the week's start or end: the week keeps its own part
      // a legal ID inside a program or atop a music station's hour: ID; a break before a program or a record: the
      // week's, less the load gap after it (or ID's, where clockAudit finds the program needed it: breakFor)
      const lead = (nx && nx.lead) || 0, want = g.pi === -1 || (S.type === 'music' && g.k === 'id') ? [ID] : [PB - lead, ID - lead];
      if (!want.includes(g.d)) { bad(`${label}: ${g.k} at ${fmtT(g.s)} lasts ${g.d} s, not ${want.join(' or ')}`); break; }
    }
    if (!recs[S.key]) continue; // waiting for its announcer
    const st = fitStats(S, segs);
    if (st.none) bad(`${label}: ${st.none} breaks too short for any recording`);
    if (st.skipped && w === weeksOf(S)[0]) console.log(`${PB} s breaks ${S.call}: ${st.skipped} of ${st.breaks} breaks too short for the recording next in turn, so the next one that fits`);
    if (w === weeksOf(S)[0]) console.log(`${PB} s breaks ${S.call}: ${st.breaks} breaks, ${st.tight >= 0 ? `every recording fits every one of its kind (${st.tight.toFixed(2)} s to spare at the tightest${S.quindar ? ', between the Quindar tones' : ''})` : 'some too short for a recording'}, the chime after ${Math.round(st.chime / st.breaks * 100)}%${st.jingle ? `, a jingle at ${st.jingle}` : ''}${ck.kept ? `; ${ck.kept} programs keep their slot with ${ID} s` : ''}`);
    if (S.type === 'music') {
      // one sweeper before the first record at or after :15, :30 and :45, the k-th never before k quarter hours
      const per = new Map();
      segs.forEach((g, i) => {
        if (g.k !== 'imaging') return;
        if (!segs[i + 1] || segs[i + 1].k !== 'music' || (segs[i - 1] && segs[i - 1].k === 'imaging')) bad(`${label}: sweeper at ${fmtT(g.s)} isn't between records`);
        const h = Math.floor(g.s / HOUR); if (!per.has(h)) per.set(h, []); per.get(h).push(g.s - h * HOUR);
      });
      for (const [h, offs] of per) {
        if (offs.length > 3) bad(`${label}: ${offs.length} sweepers in the hour from ${fmtT(h * HOUR)}`);
        offs.forEach((o, k) => { if (o < (k + 1) * QH) bad(`${label}: sweeper ${k + 1} of the hour from ${fmtT(h * HOUR)} at ${Math.floor(o / 60)}:${String(Math.round(o % 60)).padStart(2, '0')}`); else sweeps[S.key].push(o - (k + 1) * QH); });
      }
      for (let h = 0; h < lenOf(segs) / HOUR; h++) if (!per.has(h)) sweeps[S.key].push(null);
      // an hour that couldn't carry all three makes the difference up in interval signal, as any short hour
      const hours = lenOf(segs) / HOUR, got = [...per.values()].reduce((x, o) => x + o.length, 0);
      if (got < 3 * hours * 0.97) bad(`${label}: only ${got} sweepers of ${3 * hours}`);
    }
  }
  for (const k of Object.keys(sweeps)) {
    const late = sweeps[k].filter((x) => x != null).sort((x, y) => x - y), S = STATIONS.find((x) => x.key === k);
    console.log(`${PB} s breaks ${S.call}: ${late.length} sweepers in four weeks, of ${3 * [0, 1, 2, 3].reduce((a, w) => a + weekLen(w), 0) / HOUR}; after their quarter hour by a median ${Math.round(late[late.length >> 1])} s, at most ${(late[late.length - 1] / 60).toFixed(1)} min`);
  }
  // A week without brk: no sweepers on the music stations, and the program break as before.
  for (const S of STATIONS.filter((x) => x.type === 'music')) if (build(S, 1, PG).some((g) => g.k === 'imaging')) bad(`${S.key}: sweepers in a week without the longer break`);
  for (const S of STATIONS) {
    if (!recs[S.key]) continue; // waiting for its announcer
    const st = fitStats(S, build(S, 1, PG));
    if (st.none) bad(`${S.key} week 1, breaks of ${ID} s: ${st.none} breaks with no recording that fits`);
    console.log(`${ID} s breaks ${S.call}: the chime after ${Math.round(st.chime / st.breaks * 100)}%` + (st.skipped ? `; ${st.skipped} of ${st.breaks} breaks too short for the recording next in turn, so the next one that fits` : ''));
  }
  // Taking turns: from the one next in turn, the first that fits.
  const L = [{ id: 'a', end: 9 }, { id: 'b', end: 4 }, { id: 'c', end: 6 }];
  const pk = (n, room) => (annPick(L, { n }, room) || {}).id;
  if (pk(0, 10) !== 'a' || pk(1, 10) !== 'b' || pk(5, 10) !== 'c' || pk(0, 8) !== 'b' || pk(2, 6.2) !== 'b' || pk(0, 4) !== undefined || annPick([], { n: 0 }, 10) !== null) bad('annPick: should take each in turn, from the next that fits');
  if (!annFits({ end: 7.7 }, 8) || annFits({ end: 7.71 }, 8) || !annChime({ end: 7.4 }, 10) || annChime({ end: 7.41 }, 10)) bad('annFits, annChime: the margins moved');
  // A take between the Quindar tones (Mission Control's) needs room for both, and takes no chime after.
  if (!annFits({ end: 8.95, q: true }, 10) || annFits({ end: 8.96, q: true }, 10) || annChime({ end: 3, q: true }, 10) || Math.abs(api.Q_PRE + api.Q_POST - 1.05) > 1e-9) bad('annFits, annChime: a take between the Quindar tones should fit with room for both, and take no chime');
  // A jingle needs its whole length and takes no chime; a legal ID takes the top-of-hour line next in turn that fits (a
  // jingle, or the voice of a line without one), else the spoken one.
  if (!annFits({ end: 10, jingle: true }, 10) || annFits({ end: 10.01, jingle: true }, 10) || annChime({ end: 3, jingle: true }, 10)) bad('annFits, annChime: a jingle should fit by its whole length, with no chime');
  const J = { legal: [{ id: 'legal-1', end: 3 }, { id: 'legal-2', end: 3 }], top: [{ id: 'jingle-1', end: 6, jingle: true }, { id: 'jingle-2', end: 9, jingle: true }], sweeper: [{ id: 'sweeper-1', end: 3 }] };
  const ch = (k, n, room) => (annChoose(J, { k, n }, room) || {}).id;
  if (ch('id', 1, 10) !== 'jingle-2' || ch('id', 1, 8) !== 'jingle-1' || ch('id', 0, 5) !== 'legal-1' || ch('id', 1, 5) !== 'legal-2' || ch('imaging', 4, 10) !== 'sweeper-1' || ch('id', 0, 3) !== undefined || annChoose({}, { k: 'id', n: 0 }, 10) !== null) bad('annChoose: a jingle in turn if one fits, else the spoken legal ID in turn');
  const V = { legal: [{ id: 'legal-1', end: 3 }, { id: 'legal-2', end: 9 }], top: [{ id: 'jingle-1', end: 6, jingle: true }, { id: 'legal-2', end: 9 }] };
  if ((annChoose(V, { k: 'id', n: 1 }, 10) || {}).id !== 'legal-2' || (annChoose(V, { k: 'id', n: 1 }, 9) || {}).id !== 'jingle-1' || (annChoose(V, { k: 'id', n: 2 }, 10) || {}).id !== 'jingle-1') bad('annChoose: a line without a jingle should air as its voice in its turn at the top of the hour');
}
// The page's own sounds (the ID chime, the interval tune) play at the programs' loudness, -20 LUFS, for
// every station but Mission Control (its Quindar tones), without clipping. The meter (tools/lufs.js) first checks itself against BS.1770's
// reference: a 997 Hz tone at -20 dBFS peak in one channel reads -23.0 LUFS.
{
  const { lufs } = require('./lufs.js');
  const ref = new Float64Array(48000 * 10).map((_, i) => 0.1 * Math.sin(2 * Math.PI * 997 * i / 48000));
  if (Math.abs(lufs(ref, 48000).I + 23.0) > 0.1) bad(`loudness meter: the reference tone reads ${lufs(ref, 48000).I.toFixed(2)} LUFS, not -23.0`);
  const snd = html.slice(html.indexOf('const SR = 16000;'), html.indexOf('const CLIPS = {};')).replace(/function wavURL[\s\S]*?\n}\n/, '');
  const sounds = new Function(...Object.keys(api), snd + '\nreturn { idPCM, intervalPCM, SR };')(...Object.values(api)); // the sounds' code, with the engine's names in scope
  const worst = [];
  for (const S of STATIONS) for (const [kind, pcm] of [['ID chime', sounds.idPCM(S)], ['interval tune', sounds.intervalPCM(S).pcm]]) {
    const m = lufs(Float64Array.from(pcm), sounds.SR);
    worst.push(m.I);
    // Mission Control's are the Quindar tones, set against its voice as auditioned (-27 dBFS RMS under -20 LUFS
    // takes), not to the programs' loudness: alone they read about -28 LUFS.
    const want = S.quindar ? -28 : -20;
    if (Math.abs(m.I - want) > 1) bad(`${S.call} ${kind}: ${m.I.toFixed(1)} LUFS, not within 1 LU of ${want}`);
    if (m.peak > -1) bad(`${S.call} ${kind}: peaks at ${m.peak.toFixed(1)} dBFS`);
  }
  console.log(`station sounds: ${STATIONS.length * 2} measured, ${Math.min(...worst).toFixed(1)} to ${Math.max(...worst).toFixed(1)} LUFS`);
}
// Filler for a slot whose recording can't play: the station's own, never longer than the gap, close
// to it once the gap is a few minutes, the same for the same seed, and without the files to skip.
for (const S of STATIONS) {
  for (const secs of [90, 300, 900, 1700]) {
    const a = fillerFor(S, P, secs, 7), total = a.reduce((x, it) => x + it.d, 0);
    if (total > secs) bad(`fillerFor ${S.key} ${secs} s: ${Math.round(total)} s of filler`);
    if (secs >= 300 && secs - total > 60) bad(`fillerFor ${S.key} ${secs} s: ${Math.round(secs - total)} s left over`);
    if (JSON.stringify(a) !== JSON.stringify(fillerFor(S, P, secs, 7))) bad(`fillerFor ${S.key}: not the same for the same seed`);
    if (a.some((it) => !it.f || (it.k === 'prog' && S.type !== 'feed'))) bad(`fillerFor ${S.key}: something other than filler`); // a tape runs hours: Mission Control fills with its programs too
    const skip = new Set(a.map((it) => ia(it.id, it.f)));
    if (fillerFor(S, P, secs, 7, skip).some((it) => skip.has(ia(it.id, it.f)))) bad(`fillerFor ${S.key}: played a file it was told to skip`);
  }
}
// A short gap gets filler whenever anything in the pool fits it, even when the next 48 in rotation are all too long
// (on 3 Dec CI found WGPN playing 136 s of interval signal after a record that wouldn't load: before this, about one
// short gap in seven on the Gramophone and one in four on the Jukebox got none).
for (const S of STATIONS) {
  const items = (S.type === 'music' ? [S.songs] : S.fill.map(([name]) => name)).flatMap((n) => P[n] || []).concat((P['talkfill_' + S.key] || []).filter((x) => !x.days)); // a talk station's own commercials too
  let none = 0, tries = 0;
  for (const secs of [60, 90, 120, 150, 240]) if (items.some((x) => x.d <= secs)) for (let seed = 1; seed <= 100; seed++) { tries++; if (!fillerFor(S, P, secs, seed).length) none++; }
  if (none) bad(`fillerFor ${S.key}: no filler in ${none} of ${tries} short gaps that something in the pool fits`);
}
// Records in parts (the owner's call, 3 Dec: the two parts of Midsummer Night's Dream always back to back). A set plays
// whole, its parts one after another and in order with nothing between them, on The Gramophone and in the program
// stations' filler, with levels, the load gap and breaks too; with a part held out none of it plays; the stand-in
// filler keeps a set together, and leaves it out when a part is to be skipped; and the page knows a later part whose
// part before it wouldn't load (lostPart), and fills its slot too.
{
  const mk = (f, part, d = 100) => ({ k: 'music', id: 'x', f, d, t: f, part }), solo = { k: 'music', id: 'y', f: 'y', d: 50, t: 'y' };
  const j = joinParts([mk('b', [2, 2], 120), solo, mk('a', [1, 2])]);
  if (j.length !== 2 || !j[0].set || j[0].set.map((x) => x.f).join() !== 'a,b' || j[0].d !== 220 || j[0].f !== 'a' || j[1] !== solo) bad('joinParts: two parts should make one record of both, in order, in the first part\'s place');
  if (joinParts([mk('a', [1, 2]), solo]).length !== 1 || joinParts([mk('a', [1, 2]), mk('b', [1, 2])]).length) bad('joinParts: a set missing a part, or with one listed twice, should drop out');
  const os = [{ id: 'x', f: 'a', part: [1, 2] }, { id: 'x', f: 'b', part: [2, 2] }, { id: 'z', f: 'c' }], gone = new Set([ia('x', 'a')]);
  if (lostPart(os, 1, gone) !== os[0] || lostPart(os, 1, new Set()) || lostPart(os, 0, gone) || lostPart(os, 2, gone)) bad('lostPart: only a later part, after a part that would not load, has one lost');
  const sets = new Map();
  for (const x of P.g78) if (x.part) { if (!sets.has(x.id)) sets.set(x.id, []); sets.get(x.id).push(x); }
  if (!sets.size) bad("records in parts: none in The Gramophone's catalog (Midsummer Night's Dream should be one)");
  for (const [id, ps] of sets) if (ps.length !== ps[0].part[1]) bad(`records in parts: ${id} lists ${ps.length} of its ${ps[0].part[1]} parts`);
  const key = (x) => x.ps || x.id; // the set: the Gramophone's Archive item, or the Jukebox's set key (its sides are each an item)
  const together = (label, segs) => {
    let whole = 0;
    segs.forEach((g, i) => {
      if (!g.part) return;
      const p = segs[i - 1], nx = segs[i + 1], at = g.s === undefined ? `item ${i}` : `${Math.round(g.s)} s`;
      if (g.part[0] > 1 && !(p && key(p) === key(g) && p.part && p.part[0] === g.part[0] - 1)) bad(`${label}: “${g.t}” at ${at} doesn't follow the part before it`);
      if (g.part[0] < g.part[1] && !(nx && key(nx) === key(g) && nx.part && nx.part[0] === g.part[0] + 1)) bad(`${label}: “${g.t}” at ${at} isn't followed by its next part`);
      if (g.part[0] === g.part[1]) whole++;
    });
    return whole;
  };
  const lvPath = __dirname + '/../catalog/levels.json', T = fs.existsSync(lvPath) ? JSON.parse(fs.readFileSync(lvPath, 'utf8')).items : {};
  const PX = withBreak(applyGap(applyLevels(parseCatalog(CAT), T), 2), 12), plays = {};
  for (const [n, Px] of [['', P], ['levels, gap and breaks: ', PX]]) for (const S of STATIONS) if (S.songs === 'g78' || (S.fill || []).some(([k]) => k === 'g78')) for (const w of [0, 1, 2]) {
    const k = together(`${n}${S.key} week ${w}`, w || n ? build(S, w, Px) : all[S.key]);
    plays[S.key] = (plays[S.key] || 0) + k;
  }
  if (!plays.gramophone) bad('records in parts: The Gramophone never plays one in three weeks');
  // The Jukebox's sets (research/jukebox/catalog.py part_sets): each Library of Congress side is its own item, so a set's
  // lines carry its key. Its whole sets join, its lone parts stay single, and a week of a year with sets plays them whole.
  const JB = JSON.parse(fs.readFileSync(__dirname + '/../catalog/jukebox.json', 'utf8')), jb = api.jukeItems(JB.e), jsets = new Map();
  for (const x of jb) if (x.part) { if (!x.ps) bad(`the Jukebox: ${x.id} is a part with no set's key`); if (!jsets.has(x.ps)) jsets.set(x.ps, []); jsets.get(x.ps).push(x); }
  for (const [k, ps] of jsets) if (ps.length !== ps[0].part[1] || !ps.some((x) => x.id === k && x.part[0] === 1)) bad(`the Jukebox's set ${k}: ${ps.length} of its ${ps[0].part[1]} parts, its key ${ps.some((x) => x.id === k) ? 'not its first part' : 'none of them'}`);
  const want = ['1913 Turkey-trot dance medley', '1914 Mira d\'acerbe lagrime', '1914 Tangled tunes', '1914 The girl from Utah', '1915 Introduction and chorus of villagers',
    '1915 Prelude and Siciliana', '1917 Il dolce suono', '1924 Rhapsody in blue']; // the Easter hymn's waits for Easter
  const got = [...jsets.values()].map((ps) => ps.find((x) => x.part[0] === 1)).map((x) => `${x.y} ${x.t}`).sort();
  if (got.length !== want.length || want.some((w, i) => !got[i].startsWith(w))) bad(`the Jukebox's sets: ${got.join('; ') || 'none'}; they should be ${want.join('; ')}`);
  const jj = joinParts(jb);
  if (jj.length !== jb.length - jsets.size || jj.filter((x) => x.set).length !== jsets.size) bad(`the Jukebox: joinParts makes ${jj.filter((x) => x.set).length} records of ${jsets.size} sets`);
  const JS = STATIONS.find((S) => S.songs === 'juke');
  // A week's sides as tools/ndlib.py jukebox_crate gives them: a set's in its last side's year (the Mad Scene, 1917 and 1922, in 1922's).
  const setYear = new Map([...jsets].map(([k, ps]) => [k, String(Math.max(...ps.map((x) => +x.y)))]));
  for (const y of ['1913', '1915', '1922', '1924']) {
    const Px = Object.assign(Object.create(Object.getPrototypeOf(P)), P, { juke: jb.filter((x) => (x.ps ? setYear.get(x.ps) : x.y) === y) });
    let n = 0;
    for (const w of [0, 1]) n += together(`the Jukebox, ${y}'s sides, week ${w}`, build(JS, w, Px));
    if (!n) bad(`the Jukebox: ${y}'s set never plays in two weeks of ${y}'s sides`);
  }
  console.log(`records in parts: ${sets.size} set${sets.size === 1 ? '' : 's'}, played whole ${Object.entries(plays).map(([k, n]) => `${n}× on ${k}`).join(', ')} (three weeks, twice over)`);
  const [id, ps] = [...sets][0] || [];
  if (ps) {
    const P4 = excludeFiles(parseCatalog(CAT), [ps[0].id + '/' + ps[0].f]);
    for (const S of STATIONS) for (const w of [0, 1]) if (build(S, w, P4).some((g) => g.id === id && g.part)) bad(`records in parts: ${S.key} week ${w} plays part of a set with a part held out`);
    const G = STATIONS.find((x) => x.key === 'gramophone'), skip = new Set([ia(ps[0].id, ps[0].f)]);
    let seen = 0;
    for (let seed = 1; seed <= 400; seed++) {
      const a = fillerFor(G, P, 1700, seed);
      together(`fillerFor seed ${seed}`, a); seen += a.filter((it) => it.id === id && it.part && it.part[0] === 1).length;
      if (fillerFor(G, P, 1700, seed, skip).some((it) => it.id === id && it.part)) { bad(`fillerFor seed ${seed}: plays part of a set with a part to skip`); break; }
    }
    if (!seen) bad('fillerFor: never picked the set in 400 tries');
  }
}
// The old-time radio stations' crates (tools/ndlib.py otr_crate, the owner's picks of 5 Dec): next week's catalog carries
// a crate for each, every series one series however many Archive sets it spans (the Jack Benny Program's ten seasons),
// marked so, and the week plays each series' share in the crate's order, from its start again if the week outlasts the
// crate (Rocket's 143 hours). Holding a file out leaves the rest of the crate as it was.
{
  const PC = parseCatalog(CAT), PX = parseCatalog(CAT), spread = [];
  const first = (key) => PX[key].find((s) => s.eps.length > 1);
  excludeFiles(PX, ['whodunit', 'laugh'].map((key) => first(key).eps[1]).map((e) => e.id + '/' + e.f));
  for (const key of ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh']) {
    if (CAT[key].o == null) { bad(`crates: next week's ${key} isn't a crate ('o')`); continue; }
    for (const [label, Pk] of [['', PC], [', a file held out', PX]]) {
      const names = new Set(CAT[key].s.filter((s) => !s.b).map((s) => s.n)), S = STATIONS.find((x) => x.key === key); // a block's series apart (below)
      if (Pk[key].length !== names.size || Pk[key].some((s) => !s.crate || !s.serial)) bad(`crates${label}: ${key} should play its ${names.size} series as one each, in order`);
      const at = new Map(), next = Pk[key].map(() => 0), seen = Pk[key].map(() => new Set());
      Pk[key].forEach((s, si) => s.eps.forEach((e, i) => at.set(e.id + '/' + e.f, [si, i])));
      const segs = build(S, 0, Pk), L = segs[segs.length - 1].s + segs[segs.length - 1].d;
      let out = 0, n = 0;
      for (const g of segs) {
        const p = g.k === 'prog' && g.pi === 0 && !g.hk && at.get(g.id + '/' + g.f);
        if (!p) continue;
        n++;
        if (p[1] !== next[p[0]]) { if (!out) bad(`crates${label}: ${key} plays “${g.t}” (${Pk[key][p[0]].series}) out of the crate's order`); out++; }
        next[p[0]] = (p[1] + 1) % Pk[key][p[0]].eps.length;
        seen[p[0]].add(Math.min(3, Math.floor((4 * g.s) / L)));
      }
      if (!label) spread.push(`${key} ${n} episodes, ${seen.filter((q) => q.size === 4).length} of ${seen.length} series in every quarter of the week`);
    }
  }
  console.log(`crates, next week: ${spread.join('; ')}`);
  // Where the week left each series, for the week after's crate (crateLeftOff, tools/left_off.js): every series marked,
  // after the last of its crate episodes the week played, or at the first where it played none.
  const w = weekOf('2026-12-14'), snaps = api.loadSnapshots([{ from: '2026-12-14', exclude: [], catalog: CAT }]), lo = api.crateLeftOff(snaps, w);
  const sch = schedulerFor(snaps, { before: spacingBefore(snaps, w) });
  for (const key of api.OTR) {
    const series = snaps[0].P[key].concat(snaps[0].P['blk_' + key] || []), name = new Map(series.flatMap((x) => x.eps.map((e) => [e.id + '/' + e.f, x.series]))), last = {};
    for (const g of sch.forWeek(STATIONS.find((x) => x.key === key), w)) if (g.k === 'prog' && g.pi === 0 && !g.hk && name.has(g.id + '/' + g.f)) last[name.get(g.id + '/' + g.f)] = g.id + '/' + g.f;
    const wrong = series.filter((x) => { const m = (lo[key] || {})[x.series], want = last[x.series] ? ['after', last[x.series]] : ['at', x.eps[0].id + '/' + x.eps[0].f]; return !m || m[0] !== want[0] || m[1] !== want[1]; });
    if (!lo[key] || Object.keys(lo[key]).length !== series.length || wrong.length) bad(`crateLeftOff: ${key}'s marks for ${wrong.map((x) => x.series).join(', ') || 'its series'} aren't where the week left them`);
  }
}
// Rocket's block (the owner's call of 5 Dec: its nonfiction in an hour of its own every evening, the fiction around it):
// next week every day's block hour opens with the legal ID and a nonfiction program on the hour, its programs are the
// block's series' alone and end within it, no other program starts in it or runs into it, each block series plays in
// its crate's order, and a week without the block's series (a catalog before them) schedules as it did.
{
  const S = STATIONS.find((x) => x.key === 'rocket'), PB = parseCatalog(CAT), blk = new Set((PB.blk_rocket || []).map((x) => x.series));
  if (!S.blocks || !blk.size) bad("Rocket's block: next week's catalog has no series for it, or Rocket's line no block");
  else {
    const segs = build(S, 0, PB), [{ at, hours }] = S.blocks, inBlock = (x) => { const h = (x % DAY) / HOUR; return h >= at && h < at + hours; };
    const overlaps = (a, b) => { for (let d = Math.floor(a / DAY); d <= Math.floor(b / DAY); d++) if (a < d * DAY + (at + hours) * HOUR && b > d * DAY + at * HOUR) return true; return false; };
    let wrong = 0, opens = 0, n = 0;
    const next = new Map(PB.blk_rocket.map((x) => [x.series, 0])), order = new Map(PB.blk_rocket.flatMap((x) => x.eps.map((e, i) => [e.id + '/' + e.f, i])));
    for (const g of segs) {
      if (g.k !== 'prog' || g.hk) continue;
      const mine = blk.has(g.a), end = g.s + g.d;
      if (mine) { n++; if (!inBlock(g.s) || !inBlock(end - 1)) wrong++; if (g.pi === 0) { const i = order.get(g.id + '/' + g.f); if (i < next.get(g.a)) wrong++; next.set(g.a, i + 1); } }
      else if (overlaps(g.s, end)) wrong++;
    }
    for (let d = 0; d < 7; d++) { const i = segs.findIndex((g) => g.s === d * DAY + at * HOUR); if (i >= 0 && segs[i].k === 'id' && segs[i + 1] && segs[i + 1].k === 'prog' && blk.has(segs[i + 1].a)) opens++; }
    if (wrong || opens !== 7 || n < 14) bad(`Rocket's block: ${wrong} programs where they shouldn't be, ${opens} of 7 days opened with the legal ID and a block program, ${n} block programs`);
    console.log(`Rocket's block, next week: ${n} programs of ${blk.size} series in its ${hours}-hour block at ${at}:00, every day opened on the hour`);
  }
}
// Story Hour's crate (tools/ndlib.py story_crate, the owner's picks of 5 Dec): next week's catalog carries a crate of its
// stories, marked so; the week plays them in the crate's order, each once, a story in parts its parts back to back in
// order (a legal ID between two, where the top of the hour falls); holding out a part holds out its story. And where
// the week left off (crateLeftOff): the crate's stories in order, and those the week played.
{
  const S = STATIONS.find((x) => x.key === 'storytime'), PS = parseCatalog(CAT);
  if (CAT.storytime.o == null) bad("Story Hour's crate: next week's storytime isn't a crate ('o')");
  else {
    const at = new Map(PS.stories.map((x, i) => [x.items[0].id + '/' + x.items[0].f, i])), segs = build(S, 0, PS), progs = segs.filter((g) => g.k === 'prog' && !g.hk && !g.gr);
    const firsts = progs.filter((g) => g.pi === 0).map((g) => at.get(g.id + '/' + g.f)), twice = firsts.length - new Set(firsts).size;
    let behind = 0; // stories passed over: before the furthest one played, not yet played themselves
    firsts.forEach((i, n) => { const seen = new Set(firsts.slice(0, n + 1)); behind = Math.max(behind, [...Array(Math.max(...firsts.slice(0, n + 1)) + 1).keys()].filter((j) => !seen.has(j)).length); });
    if (PS.stories.some((x) => !x.crate) || firsts.some((i) => i === undefined) || twice || behind > 5) bad(`Story Hour's crate: the week should play its stories in the crate's order, each once (${twice} twice, ${behind} passed over at most)`);
    let split = 0;
    for (const x of PS.stories.filter((y) => y.whole)) {
      const k = segs.findIndex((g) => g.k === 'prog' && g.id === x.items[0].id && g.f === x.items[0].f);
      if (k < 0) continue;
      const run = segs.slice(k).filter((g) => g.k === 'prog').slice(0, x.items.length), between = segs.slice(k, segs.indexOf(run[run.length - 1]) + 1).filter((g) => g.k !== 'prog');
      if (run.some((g, j) => g.f !== x.items[j].f || g.pi !== j) || between.some((g) => g.k !== 'id')) split++;
    }
    if (split) bad(`Story Hour's crate: ${split} stories in parts don't play their parts back to back, in order`);
    const x = PS.stories.find((y) => y.whole), PH = excludeFiles(parseCatalog(CAT), x ? [x.items[1].id + '/' + x.items[1].f] : []);
    if (x && build(S, 0, PH).some((g) => g.id === x.items[0].id && x.items.some((it) => it.f === g.f))) bad("Story Hour's crate: a story in parts with a part held out still plays");
    const w = weekOf('2026-12-14'), snaps = api.loadSnapshots([{ from: '2026-12-14', exclude: [], catalog: CAT }]), lo = api.crateLeftOff(snaps, w).storytime;
    const played = new Set(schedulerFor(snaps, { before: spacingBefore(snaps, w) }).forWeek(S, w).filter((g) => g.k === 'prog' && g.pi === 0 && !g.hk).map((g) => g.id + '/' + g.f));
    const crate = snaps[0].P.stories.map((y) => y.items[0].id + '/' + y.items[0].f);
    if (!lo || JSON.stringify(lo.crate) !== JSON.stringify(crate) || JSON.stringify(lo.aired) !== JSON.stringify(crate.filter((y) => played.has(y)))) bad("crateLeftOff: Story Hour's crate and the stories its week played aren't what the week did");
    console.log(`Story Hour's crate, next week: ${PS.stories.length} stories (${PS.stories.filter((y) => y.whole).length} in parts), ${new Set(firsts).size} played, ${behind} passed over at most`);
  }
}
// Fair airplay (audit A6, 3 Dec): over four weeks with next week's breaks, every music station's items air within a
// quarter of the median, or four plays of it where that's more. Before, the closest fit for an hour's last stretch looked across the next 90 at once, and
// the longest pieces kept jumping the queue (Free Form's longest aired 296 times against a median of 84).
{
  const lvPath = __dirname + '/../catalog/levels.json', LV = fs.existsSync(lvPath) ? JSON.parse(fs.readFileSync(lvPath, 'utf8')).items : {};
  const PF = withBreak(applyGap(applyLevels(parseCatalog(CAT), LV), 2), 12), spread = [];
  for (const S of STATIONS.filter((x) => x.type === 'music')) {
    const n = new Map((PF[S.songs] || []).map((x) => [x.id + '/' + x.f, 0]));
    for (const w of [0, 1, 2, 3]) for (const g of build(S, w, PF)) { const k = g.id + '/' + g.f; if (n.has(k)) n.set(k, n.get(k) + 1); }
    // Each week's rotation is its own, so an item can air once a week more or less than another: four plays either
    // way is the least of the band, which matters once a library is big enough that each item airs a dozen times in
    // four weeks (the Gramophone's 1,143 records, 5 Dec: 8 to 12 around a median of 11).
    const c = [...n.values()].sort((a, b) => a - b), med = c[c.length >> 1], lo = c[0], hi = c[c.length - 1], tol = Math.max(0.25 * med, 4);
    if (!med || lo < med - tol || hi > med + tol) {
      const worst = [...n].sort((a, b) => b[1] - a[1])[0];
      bad(`fair airplay: ${S.key}'s items air ${lo} to ${hi} times in four weeks, around a median of ${med} (most: ${worst[0]}, ${worst[1]})`);
    }
    spread.push(`${S.key} ${lo}–${hi} (median ${med})`);
  }
  console.log(`fair airplay over four weeks: ${spread.join(', ')}`);
}
// Promos (the owner's calls of 7 Dec 2026): every other sweeper break goes to a line whose window holds it, the one that aired
// longest ago, none again within four hours; the take is the listener's zone's, the opener before and the name after.
{
  const { promoPass, promoTake, promoZone, annChoose, PROMO_SPACE, PROMO_JOIN, weekOf, HOUR: H } = api;
  const mk = () => { const g = []; for (let i = 0; i < 48; i++) g.push({ k: 'imaging', s: i * 1800, d: 12, n: i }, { k: 'prog', s: i * 1800 + 12, d: 1788 }); return g; };
  const W = [[0, 24 * H, 'shows', '', 0], [6 * H, 19 * H, 'tonight', '', 0], [0, 13 * H, 'saturday', 'dragnet', 0]];
  const P = { pw: { from: '2027-01-04', s: { whodunit: W } } }, S = { key: 'whodunit' }, week = weekOf('2027-01-04');
  const segs = promoPass(S, week, P, mk()), brks = segs.filter((g) => g.k === 'imaging');
  if (brks.some((g, i) => g.pr && i % 2 === 0)) bad('promos: a promo in a break that isn\'t every other one');
  if (brks.some((g) => g.pr && !W.some((w) => w[2] === g.pr[0] && g.s >= w[0] && g.s < w[1]))) bad('promos: a promo outside its line\'s window');
  const by = {}; for (const g of brks) if (g.pr) (by[g.pr[0]] = by[g.pr[0]] || []).push(g.s);
  for (const [line, ts] of Object.entries(by)) if (ts.some((x, i) => i && x - ts[i - 1] < PROMO_SPACE)) bad(`promos: ${line} twice within ${PROMO_SPACE / H} hours`);
  if (Object.keys(by).sort().join() !== 'saturday,shows,tonight') bad(`promos: every line in its window gets its turn (${Object.keys(by)})`);
  if ((brks.find((g) => g.pr && g.pr[0] === 'saturday') || {}).pr + '' !== 'saturday,dragnet,0') bad('promos: a marathon line carries its series\' name');
  if (JSON.stringify(promoPass(S, week, P, mk())) !== JSON.stringify(segs)) bad('promos: the same week, the same promos');
  if (promoPass(S, week + 1, P, mk()).some((g) => g.pr)) bad('promos: a week\'s windows used in another week');
  const a = { promo: [{ id: 'promo-shows', p: 'shows', z: '', end: 5, v0: 0.3 }, { id: 'promo-tonight-et', p: 'tonight', z: 'et', end: 6, v0: 0.3 }, { id: 'promo-tonight-ct', p: 'tonight', z: 'ct', end: 5.8, v0: 0.3 }],
    opener: [{ id: 'opener', end: 1.7, v0: 0.3 }], names: [{ id: 'name-dragnet', nm: 'dragnet', end: 1.6, v0: 0.3 }], sweeper: [{ id: 'sweeper-1', end: 4 }] };
  if (promoTake(a, { pr: ['tonight', '', 0] }, 'ct').id !== 'promo-tonight-ct' || promoTake(a, { pr: ['tonight', '', 0] }, 'mt').id !== 'promo-tonight-et') bad('promos: the zone\'s take, Eastern\'s where there is none');
  const op = promoTake(a, { pr: ['shows', '', 1] }, 'pt');
  if (!op || op.id !== 'opener+promo-shows' || Math.abs(op.parts[1].at - (1.7 + PROMO_JOIN - 0.3)) > 1e-9 || Math.abs(op.end - (op.parts[1].at + 5)) > 1e-9) bad(`promos: the opener before its line, a breath apart (${op && op.id})`);
  if (promoTake(a, { pr: ['saturday', 'dragnet', 0] }, 'et') !== null || promoTake({ ...a, promo: [...a.promo, { id: 'promo-saturday-et', p: 'saturday', z: 'et', end: 2.6, v0: 0.3 }] }, { pr: ['saturday', 'suspense', 0] }, 'et') !== null) bad('promos: no promo without its line or its name');
  if (annChoose(a, { k: 'imaging', n: 0, pr: ['shows', '', 1] }, 11).id !== 'opener+promo-shows' || annChoose(a, { k: 'imaging', n: 0, pr: ['shows', '', 1] }, 6).id !== 'sweeper-1') bad('promos: a promo that fits its break, the sweeper where it doesn\'t');
  // Introductions (KOTW's, the owner's call of 22 Dec 2026): a town, its year closer after it than a promo's parts, and what's
  // said after them; a show with no year by way of the Archive; the sweeper where a recording is missing or they don't fit.
  const { introTake, INTRO_JOIN } = api, at0 = (x) => x.toFixed(3);
  const kn = { from: [{ id: 'from-wkac', nm: 'wkac', end: 2.8, v0: 0.2 }], aired: [{ id: 'aired-2011', nm: '2011', end: 2.1, v0: 0.2 }, { id: 'aired-archive', nm: 'archive', end: 2.2, v0: 0.2 }], after: [{ id: 'after-dial', nm: 'dial', end: 3, v0: 0.2 }], sweeper: a.sweeper };
  const it = introTake(kn, { fr: ['wkac', '2011', 'dial'] }), says = (fr, room) => annChoose(kn, { k: 'imaging', n: 0, fr }, room).id;
  if (!it || it.id !== 'from-wkac+aired-2011+after-dial' || at0(it.parts[1].at) !== at0(2.8 + INTRO_JOIN - 0.2) || at0(it.parts[2].at) !== at0(it.parts[1].at + 2.1 + PROMO_JOIN - 0.2) || at0(it.end) !== at0(it.parts[2].at + 3)) bad(`introductions: the town, its year and what's after them, in turn (${it && it.id})`);
  if (says(['wkac', '', ''], 12) !== 'from-wkac+aired-archive') bad('introductions: a show with no year comes by way of the Archive');
  if (says(['wkac', '1999', ''], 12) !== 'sweeper-1' || says(['kdth', '2011', ''], 12) !== 'sweeper-1' || says(['wkac', '2011', 'other'], 12) !== 'sweeper-1' || says(['wkac', '2011', 'dial'], 7) !== 'sweeper-1') bad('introductions: the sweeper where one isn\'t recorded, or doesn\'t fit');
  // A pirate's (87.9, 558) gives its own name first, its plain IDs in turn, where the break has room for one.
  const pir = Object.assign({ legal: [{ id: 'legal-1', end: 2.4, v0: 0.2 }, { id: 'legal-2', end: 3, v0: 0.2 }] }, kn), led = (n, d) => (introTake(pir, { fr: ['wkac', '2011', '', 1], n, d }) || {}).id;
  if (led(0, 12) !== 'legal-1+from-wkac+aired-2011' || led(1, 12) !== 'legal-2+from-wkac+aired-2011' || led(0, 6) !== 'from-wkac+aired-2011') bad(`introductions: a pirate's, its own name first where it fits: ${led(0, 12)}, ${led(1, 12)}, ${led(0, 6)}`);
  const t = (y, m, d) => Date.UTC(y, m - 1, d, 18) / 1000;
  const zones = [[t(2027, 1, 4), -360, 'ct'], [t(2027, 7, 4), -360, 'mt'], [t(2027, 7, 4), -420, 'pt'], [t(2027, 1, 4), -420, 'mt'], [t(2027, 1, 4), -600, 'et'], [t(2027, 1, 4), 0, 'et'], [t(2027, 7, 4), -240, 'et']];
  for (const [when, local, want] of zones) if (promoZone(when, local) !== want) bad(`promos: a clock ${local} minutes from UTC on ${new Date(when * 1000).toISOString().slice(0, 10)} should hear ${want}, not ${promoZone(when, local)}`);
}
// Audit A11: with where each tape ends carried in its week (feedEndsOf, written by tools/build.py from the snapshot's
// levels), Mission Control's week is the snapshot's whatever tape levels a page carries beyond those of the tapes
// that air in it: here, those alone, for this week only, where the build keeps three weeks' worth.
{
  const dir = __dirname + '/../snapshots', S = STATIONS.find((x) => x.type === 'feed'), { airing, ends } = require('./feed_airing.js');
  const snap = fs.readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort().map((n) => JSON.parse(fs.readFileSync(dir + '/' + n, 'utf8'))).filter((x) => !x.partial && x.catalog.mission).pop();
  if (S && snap) {
    const k = weekOf(snap.from), t0 = weekStart(k) - EPOCH, on = new Set(airing(snap.catalog, [[t0, weekStart(k + 1) - EPOCH]])[0].map(([i, f]) => i + '|' + f));
    const tapes = new Set(snap.catalog.mission.m.flatMap((m) => m.t.map((t) => m.i + '|' + t.split('|')[0]))), lv = {};
    for (const [item, files] of Object.entries(snap.levels || {})) for (const [f, v] of Object.entries(files)) if (!tapes.has(item + '|' + f) || on.has(item + '|' + f)) (lv[item] = lv[item] || {})[f] = v;
    const Pof = (o) => loadSnapshots([Object.assign({}, snap, o)])[0].P, cut = (g) => JSON.stringify([g.k, g.id, g.f, Math.round(g.s * 1000), Math.round(g.d * 1000)]);
    const mc = Object.assign({}, snap.catalog.mission, { ends: ends(snap.catalog, snap.levels, snap.gap, snap.brk) });
    const want = buildStation(S, k, Pof({})).map(cut), got = buildStation(S, k, Pof({ levels: lv, catalog: Object.assign({}, snap.catalog, { mission: mc }) })).map(cut);
    const at = want.findIndex((x, j) => x !== got[j]);
    if (on.size < 20 || on.size > tapes.size / 4) bad(`KAPO: ${on.size} of ${tapes.size} tapes air in the week of ${snap.from}?`);
    if (at >= 0 || want.length !== got.length) bad(`KAPO: with its tapes' ends, and the levels of only those that air, the week of ${snap.from} isn't the snapshot's (from segment ${at}: ${got[at]}, not ${want[at]})`);
    // Without the ends it isn't, or the check above would prove nothing.
    if (JSON.stringify(buildStation(S, k, Pof({ levels: lv })).map(cut)) === JSON.stringify(want)) bad("KAPO: with the levels of only the tapes that air, and no ends, its week should differ from the snapshot's");
  }
}
// Every feature's first week (FIRST, audit M7): the Monday src/stations.json gives each, as a week number, and the
// features' rules by it: the soft legal ID and spacing from their first weeks, not before.
{
  const T = JSON.parse(fs.readFileSync(__dirname + '/../src/stations.json', 'utf8')), want = {};
  for (const [k, v] of Object.entries(T.schedule)) if (v && /^\d{4}-\d{2}-\d{2}$/.test(v.from)) want[k] = weekOf(v.from);
  for (const S of T.stations) if (S.start) want[S.key] = weekOf(S.start);
  if (JSON.stringify(api.FIRST) !== JSON.stringify(want)) bad(`FIRST isn't the first weeks src/stations.json gives: ${JSON.stringify(api.FIRST)}, not ${JSON.stringify(want)}`);
  for (const [k, w] of Object.entries(api.FIRST)) if (!Number.isInteger(w)) bad(`FIRST.${k}: ${w} isn't a week (a Monday's)`);
  if (api.softWeek(api.FIRST.softId - 1) || !api.softWeek(api.FIRST.softId) || api.spaceWeek(api.FIRST.spacing - 1) || !api.spaceWeek(api.FIRST.spacing)) bad('the soft legal ID or spacing should begin in its first week, not before');
}
// Story Hour's stories in parts, each part with its story's name (bk: research/library/build.py story_name), by which
// the page names the whole program, not by its first part (the owner's report of 8 Dec 2026).
{
  const parted = P.stories.filter((x) => x.items.length > 1), unnamed = parted.filter((x) => x.items.some((it) => !it.bk || it.bk !== x.items[0].bk));
  if (!parted.length) bad('Story Hour: no story in parts in the catalog');
  if (unnamed.length) bad(`Story Hour: ${unnamed.length} of ${parted.length} stories in parts without one name on every part: ${unnamed.slice(0, 3).map((x) => x.items[0].t).join('; ')}`);
  if (P.stories.some((x) => x.items.length === 1 && x.items[0].bk)) bad('Story Hour: a story in one file with a name of its parts');
}
// URL sanity
console.log(ia(P.works[0].items[0].id, P.works[0].items[0].f));
console.log(ia(P.g78[0].id, P.g78[0].f));
console.log(fail ? `${fail} FAILURES` : 'ALL CHECKS PASSED');
process.exitCode = fail ? 1 : 0;
