// src/page/02-weeks.js, part of the page's own script (audit M9): the weeks the page plays: this week's and those drafted, their stations' records, the Jukebox's, a later week as it comes.
// SPDX-License-Identifier: MPL-2.0
// The weeks the page plays (audit A3, 4 Dec): this week's schedule and any drafted for later weeks. On the site each
// is a file of its own beside the page (dist/weeks/, named by its content, so a browser's copy of an older week is
// never taken for it), which the head asks for as it is read (EARLY_WEEKS), so it comes alongside the page; the radio
// starts once they're in. Written into the page they were two thirds of it, sent again with every build. A page with its weeks written
// in (a preview, next.html, a test's own) starts at once. A file that doesn't come is asked for again 2, 10 and 60
// seconds on, then every five minutes, and at once when the page comes back into view or back online, as the
// Jukebox's records are, with a line at the top saying the radio is waiting for it. A file that isn't there at all
// is one a newer build replaced, and this page a browser's copy from before it: with a newer build out (version.json,
// audit A2), the page loads that, once. The radio starts with every week to the one on the air, and the next once its
// Monday is under WEEK_LEAD off; a later week waits in LATER until the clock or the Radio Log needs it (fetchLater,
// audit P5, 8 Dec 2026), each later week being what changed from the week before.
const LATER = [], WEEK_LEAD = 6 * 3600;
let NEWER_ASKED = false; // newerBuild asks once a page
const WEEKS = await loadWeeks(window.EARLY_WEEKS.list || JSON.parse(document.getElementById('catalog').textContent));
// The weeks drafted: each the page carries a snapshot of, in or waiting in LATER. The Radio Log lists a week to come
// only once it's drafted (audit A13, 14 Dec 2026): before, it listed next week from this week's catalog, and the crate
// stations' next episodes, chosen only when the week is drafted on Saturday, made most of those listings wrong.
const DRAFTED = new Set((window.EARLY_WEEKS.list || JSON.parse(document.getElementById('catalog').textContent)).filter((w) => w && typeof w.from === 'string').map((w) => weekOf(w.from)));
// A week's or a station's file not there: is a newer build out? Then this page is older than the site, and loads it,
// once (sessionStorage remembers, so a copy that comes back the same isn't loaded again and again).
async function newerBuild() {
  if (NEWER_ASKED) return; NEWER_ASKED = true;
  try {
    const r = await fetch('version.json?t=' + Date.now(), { cache: 'no-store' }), v = r.ok ? await r.json() : null;
    if (!v || typeof v.build !== 'string' || !v.build || v.build === BUILD || sessionStorage.getItem('needle-dial.stale') === BUILD) return;
    sessionStorage.setItem('needle-dial.stale', BUILD);
    dlog(`a newer build is out (${v.build}): loading it`); location.reload();
  } catch (e) {} // no answer, or no storage to stop a loop with: the page keeps asking for its files instead
}
async function loadWeeks(list) {
  const t0 = performance.now();
  if (!Array.isArray(list) || !list.some((s) => s.src)) return list;
  const at = (Date.now() + TEST_SHIFT) / 1000;
  let n = list.length;
  while (n > 1 && list[n - 1].src && weekStart(weekOf(list[n - 1].from)) - WEEK_LEAD > at) n--;
  LATER.push(...list.slice(n)); list = list.slice(0, n);
  const box = $('#wait'), show = (m) => { $('#waitNote').textContent = m; box.hidden = false; };
  if (location.protocol === 'file:') { show('Opened as a file, the page can’t fetch its schedule from beside it. Serve the folder instead (python3 -m http.server -d dist) and open the page from there.'); return new Promise(() => {}); }
  const slow = setTimeout(() => show('This week’s schedule is still on its way. The radio is ready the moment it arrives.'), 4000);
  const naps = new Set(), wake = () => { for (const early of [...naps]) early(); }, seen = () => { if (!document.hidden) wake(); };
  const nap = (sec) => new Promise((ok) => {
    const t1 = performance.now(), done = () => { clearTimeout(t); naps.delete(early); ok(); };
    const early = () => { if (performance.now() - t1 >= 10000) done(); }, t = setTimeout(done, sec * 1000);
    naps.add(early);
  });
  document.addEventListener('visibilitychange', seen); addEventListener('online', wake);
  let asked = false;
  const newer = newerBuild;
  const one = async (s) => {
    for (let k = 0; ; k++) {
      try {
        const r = await (!k && window.EARLY_WEEKS.asked[s.src] ? window.EARLY_WEEKS.asked[s.src] : fetch(s.src)); // the head's request first
        if (r.status === 404 && !asked) { asked = true; newer(); }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        const w = await r.json();
        if (!w || w.from !== s.from || !w.catalog) throw new Error('not that week’s schedule');
        if (k) dlog(`the week of ${s.from}: in on try ${k + 1}`);
        return w;
      } catch (e) {
        const sec = k < 3 ? [2, 10, 60][k] : 300;
        dlog(`the week of ${s.from} didn't load: ${e.message || e}; trying again in ${sec} s`);
        show('This week’s schedule didn’t load. The radio keeps asking for it, and is ready the moment it arrives.');
        await nap(sec);
      }
    }
  };
  const got = await Promise.all(list.map((s) => (s.src ? one(s) : s)));
  clearTimeout(slow); box.hidden = true;
  document.removeEventListener('visibilitychange', seen); removeEventListener('online', wake);
  dlog(`the schedule: ${got.map((s) => 'the week of ' + s.from).join(', ')}, in ${Math.round(performance.now() - t0)} ms`);
  return got;
}
// Each station's records (audit P5, 8 Dec 2026, Matt's call): a file of their own beside the week's (its parts), all
// asked for at once (the head asked for this week's), the radio starting once they're in or after PART_WAIT with those
// that are. A station whose file isn't in yet waits off the dial (LATE) and comes on as it arrives (partsIn); one
// that doesn't come is asked for again 2, 10 and 60 seconds on, then every five minutes, as a week's file is. A file
// not there at all is one a newer build replaced: before the radio starts the page loads that build, once, as for a
// week's file; after, the hourly check (checkBuild) sees to it.
const PARTS = {}, PART_BUSY = new Map(), PART_WAIT = 2500, PART_NAPS = new Set(), CRATES = new Map(); // CRATES: the Jukebox's records by week, once in
let PARTS_LIVE = false, PARTS_T = 0; // the radio started: a part in from now on is put in place (partsIn), soon after
const partsSoon = () => { if (!PARTS_T) PARTS_T = setTimeout(() => { PARTS_T = 0; partsIn(); }, 150); };
const partNap = (sec) => new Promise((ok) => { const t0 = performance.now(), done = () => { clearTimeout(t); PART_NAPS.delete(early); ok(); }, early = () => { if (performance.now() - t0 >= 10000) done(); }, t = setTimeout(done, sec * 1000); PART_NAPS.add(early); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) for (const early of [...PART_NAPS]) early(); });
addEventListener('online', () => { for (const early of [...PART_NAPS]) early(); });
function fetchPart(src) {
  if (PARTS[src]) return Promise.resolve(true);
  if (PART_BUSY.has(src)) return PART_BUSY.get(src);
  const job = (async () => {
    for (let k = 0; ; k++) {
      try {
        const r = await (!k && window.EARLY_WEEKS.asked[src] ? window.EARLY_WEEKS.asked[src] : fetch(src));
        if (r.status === 404) { dlog(`a station's file (${src}) is gone: a newer build has replaced it`); if (!PARTS_LIVE) newerBuild(); return false; }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        const d = await r.json();
        if (!d || typeof d.k !== 'string' || !d.c) throw new Error('not a station’s records');
        PARTS[src] = d;
        if (k) dlog(`${d.k}'s records: in on try ${k + 1}`);
        if (PARTS_LIVE) partsSoon();
        return true;
      } catch (e) {
        const sec = k < 3 ? [2, 10, 60][k] : 300;
        if (k < 4) dlog(`a station's file (${src}) didn't load: ${e.message || e}; trying again in ${sec} s`);
        await partNap(sec);
      }
    }
  })();
  PART_BUSY.set(src, job);
  job.finally(() => PART_BUSY.delete(src));
  return job;
}
{ const t0 = performance.now(), want = [...new Set(WEEKS.flatMap((w) => partsMissing(w, PARTS)))];
  if (want.length) {
    await Promise.race([Promise.all(want.map(fetchPart)), new Promise((ok) => setTimeout(ok, PART_WAIT))]);
    const n = want.filter((src) => PARTS[src]).length;
    dlog(`the stations' records: ${n} of ${want.length} files in, in ${Math.round(performance.now() - t0)} ms${n < want.length ? '; the rest come on the dial as they arrive' : ''}`);
  } }
const SNAPS = loadSnapshots(WEEKS.map((w) => assembleWeek(w, PARTS))), PARTS_AT_START = Object.keys(PARTS).length;
// ?softid=1 or 0: every week with the soft legal ID (src/engine.js softWeek) or without it, to hear it before its week
// comes, or the old way after. This listener's schedule for its stations then differs from everyone else's.
const SOFTID = QS.get('softid') === '1' ? true : QS.get('softid') === '0' ? false : null;
const SCH = schedulerFor(SNAPS, { soft: SOFTID, wants: (w) => { if (!LATER.length || weekOf(LATER[0].from) > w) return false; fetchLater(); return true; }, waiting: (w) => LATER.length > 0 && weekOf(LATER[0].from) <= w });
if (SOFTID != null) dlog(`the soft legal ID ${SOFTID ? 'on' : 'off'} in every week (?softid=${SOFTID ? 1 : 0})`);
// A new station whose catalog this week's snapshot doesn't carry yet (Mission Control or the Jukebox, before its
// first week) isn't on the air: it stays off the dial until a week that has it. The Jukebox's records come in a
// file of their own for each week (loadCrates): until this week's arrive, it waits off the dial (LATE).
const STATIONS_ALL = STATIONS.slice(), LATE = new Map(), OFF = new Set();
const snapFor = (w) => SNAPS.reduce((p, s) => (s.week <= w ? s : p), SNAPS[0]);
const COUNT = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen'];
const andList = (a) => (a.length < 3 ? a.join(' and ') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]);
const lc1 = (t) => t.charAt(0).toLowerCase() + t.slice(1);
// The years in the station table's lines that move at New Year's: {last} in the Gramophone's format line, the year of
// the latest records it plays in week w, and {pd} in a rights line, the latest year whose recordings are in the US
// public domain that week, 101 before the year the week starts in (tools/ndlib.py gramophone_crate).
const pdYear = (w) => new Date(weekStart(w) * 1000).getUTCFullYear() - 101;
const lastYear = (w) => { const ys = (snapFor(w).P.g78 || []).map((r) => +r.y).filter(Boolean); return ys.length ? Math.max(...ys) : pdYear(w); };
const fmtText = (S, w) => S.fmt.replace('{last}', () => lastYear(w));
// A station's format line, with the year the Jukebox plays in week w ("this week, 1916").
const fmtOf = (S, w) => { const y = S.songs && snapFor(w).P[S.songs + 'Year']; return y ? `${fmtText(S, w)} · this week, ${String(y).replace('-', '–')}` : fmtText(S, w); };
// The Jukebox's records: a file for each week beside the page (the build's crates), fetched once the page is up, so
// the page stays as light as it was. Each goes into its week's catalog as the snapshot's own lists did (levels,
// load gap, files held out); when this week's are in, the station comes on the dial. A file that doesn't come is
// asked for again 2, 10 and 60 seconds on, then every five minutes for as long as the page is open, and at once
// when the page comes back into view or back online, if the last try is 10 seconds past (audit A5): a hiccup
// longer than a minute at load no longer keeps WJBX off the dial until the listener reloads. Each week's file is
// fetched on its own, and let go once its week is over.
const CRATE_WAITS = [2, 10, 60], CRATE_EVERY = 300, CRATE_NAPS = new Set();
const crateNap = (sec) => new Promise((ok) => {
  const t0 = performance.now(), done = () => { clearTimeout(t); CRATE_NAPS.delete(early); ok(); };
  const early = () => { if (performance.now() - t0 >= 10000) done(); }, t = setTimeout(done, sec * 1000);
  CRATE_NAPS.add(early);
});
const crateWake = () => { for (const early of [...CRATE_NAPS]) early(); };
document.addEventListener('visibilitychange', () => { if (!document.hidden) crateWake(); });
addEventListener('online', crateWake);
async function loadCrate(s) {
  for (let k = 0; ; k++) {
    try {
      const r = await fetch(s.juke.src);
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const d = await r.json(), mini = { juke: jukeItems(d.e) };
      excludeFiles(applyGap(applyLevels(mini, d.levels || {}), s.gap), s.exclude);
      s.P.juke = mini.juke; s.juke.done = true; CRATES.set(s.from, mini.juke);
      for (const x of SNAPS) if (x.from === s.from && x !== s) { x.P.juke = mini.juke; if (x.juke) x.juke.done = true; } // the week as partsIn made it since
      for (const S of STATIONS) if (S.songs === 'juke') SCH.forget(S);
      dlog(`the Jukebox's records for the week of ${s.from}: ${mini.juke.length}, ${String(s.juke.y).replace('-', '–')}${k ? ` (try ${k + 1})` : ''}`);
      return true;
    } catch (e) {
      if (k === CRATE_WAITS.length) dlog(`the Jukebox's records for the week of ${s.from} didn't load: ${e.message || e}; trying again every ${CRATE_EVERY / 60} minutes`);
      await crateNap(k < CRATE_WAITS.length ? CRATE_WAITS[k] : CRATE_EVERY);
      if (snapFor(weekAt(nowS())).week > s.week) { dlog(`the Jukebox's records for the week of ${s.from}: let go, the week is over`); return false; }
    }
  }
}
function loadCrates() { for (const s of SNAPS) if (s.juke && !s.juke.done) loadCrate(s).then((ok) => { if (ok) stationsBack(); }); }
// A later week (LATER), asked for once the clock or the Radio Log needs it (the scheduler's wants, and every 15 s from
// WEEK_LEAD before its Monday): quietly, as the Jukebox's records are, and again 2, 10 and 60 seconds on, then every
// five minutes. Until it's in, a schedule for it is drafted from the week before's catalog and not kept. In, it
// joins the weeks the scheduler has, every station's schedules are built again, and what shows is drawn again. A
// file that isn't there at all is one a newer build replaced: the page lets that week and any after it go, plays
// on from the weeks it has, and asks whether a newer build is out (checkBuild), which it loads when it can.
let LATER_BUSY = null;
function fetchLater() {
  if (LATER_BUSY || !LATER.length) return;
  const s = LATER[0];
  LATER_BUSY = (async () => {
    for (let k = 0; ; k++) {
      try {
        const r = await (!k && window.EARLY_WEEKS.asked[s.src] ? window.EARLY_WEEKS.asked[s.src] : fetch(s.src));
        if (r.status === 404) { dlog(`the week of ${s.from}: its file is gone, a newer build's replaced it; playing on from the weeks in`); LATER.length = 0; checkBuild(); return; }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        const w = await r.json();
        if (!w || w.from !== s.from || !w.catalog) throw new Error('not that week’s schedule');
        if (!(await addWeek(w))) { dlog(`the week of ${s.from}: a station's file is gone, a newer build's replaced it; playing on from the weeks in`); LATER.length = 0; checkBuild(); return; }
        dlog(`the week of ${s.from}: in${k ? ` on try ${k + 1}` : ''}, asked for as the clock or the Radio Log needed it`);
        return;
      } catch (e) {
        if (k < 4) dlog(`the week of ${s.from} didn't load: ${e.message || e}; trying again in ${k < CRATE_WAITS.length ? CRATE_WAITS[k] : CRATE_EVERY} s`);
        await crateNap(k < CRATE_WAITS.length ? CRATE_WAITS[k] : CRATE_EVERY);
      }
    }
  })().catch((e) => dlog(`the week of ${s.from}: ${e.message || e}`)).finally(() => { LATER_BUSY = null; });
}
// A later week comes in whole: its stations' records first, then the week. Put together while they were still on their
// way, a station whose record a holiday program names (in the week's own file) had none to play, and its week didn't
// build (11 Dec 2026: the week of 14 Dec, asked for by Sunday in the Radio Log); the week was then added again on the
// retry. Once in, it isn't added twice.
async function addWeek(w) {
  const got = await Promise.all(partsMissing(w, PARTS).map(fetchPart));
  if (got.includes(false)) return false;
  if (WEEKS.some((x) => x.from === w.from)) return true;
  WEEKS.push(w);
  if (LATER.length && LATER[0].from === w.from) LATER.shift();
  partsIn();
  const s = SNAPS.find((x) => x.from === w.from);
  if (s && s.juke && !s.juke.done) loadCrate(s).then((ok) => { if (ok) stationsBack(); });
  return true;
}
// A station's records in after the radio started (fetchPart), or a later week's (addWeek): every week put together
// again from its file and the parts in (assembleWeek), the Jukebox's records kept, every station's schedules built
// again, and a station whose records came in on the dial. A station set aside (OFF) that a later week brings waits for
// it from here on (audit A17, 21 Dec 2026): a page opened before that week was loaded never put it on the dial.
function partsIn() {
  const fresh = loadSnapshots(WEEKS.map((w) => assembleWeek(w, PARTS)));
  for (const s of fresh) {
    if (!s.juke) continue;
    const c = CRATES.get(s.from), old = SNAPS.find((x) => x.from === s.from);
    if (c) { s.P.juke = c; s.juke.done = true; } else if (old && old.juke) s.juke = old.juke; // a crate still coming: loadCrate finds the week as it is then
  }
  SNAPS.splice(0, SNAPS.length, ...fresh);
  for (const S of STATIONS_ALL) { SCH.forget(S); if (OFF.has(S.key) && brought(S, weekAt(nowS()))) { OFF.delete(S.key); LATE.set(S.key, S); } }
  stationsBack(); renderLog(); renderRadioLog(); render();
}
// A station waiting (LATE) comes on the dial, in its place, once this week has it: its records in (the Jukebox's),
// or a new week begun that carries it.
function stationsBack() {
  const s0 = snapFor(weekAt(nowS()));
  let back = 0;
  for (const [key, S] of LATE) if (onAir(S, s0.P)) { LATE.delete(key); SCH.forget(S); back++; dlog(`${S.call} is on the dial`); }
  if (!back) return;
  STATIONS.splice(0, STATIONS.length, ...STATIONS_ALL.filter((S) => !OFF.has(S.key) && !LATE.has(S.key)));
  const box = $('#rows'), had = document.activeElement && box.contains(document.activeElement) ? document.activeElement.dataset.key : '';
  box.innerHTML = ''; // the rows again, the station in its place among them, and focus back where it was
  drawDial(); renderPresets(); renderLog(); renderRadioLog(); renderRights(); render();
  if (had) { const el = box.querySelector(`.row[data-key="${had}"]`); if (el) el.focus(); }
}
// Whether week w0 or a later one on the page brings a station: its records are in, or in a file still to come.
function brought(S, w0) {
  const s0 = snapFor(w0);
  const waiting = (s) => { const w = WEEKS.find((x) => x.from === s.from), ref = w && w.catalog && w.catalog[S.key]; return !!(ref && typeof ref.src === 'string' && !PARTS[ref.src]); };
  return SNAPS.some((s) => (s === s0 || s.week > w0) && (onAir(S, s.P) || (S.songs === 'juke' && !!s.juke) || waiting(s)));
}
// A station a later week on the page brings (a page left open into Monday) waits off the dial too, and comes on
// with that week (stationsBack, every 15 s). The week is the page's own, a test's shift with it (TEST_SHIFT; nowS isn't
// set yet), or a rehearsal of a week to come sorted the stations by the real one.
{ const w0 = weekAt((Date.now() + TEST_SHIFT) / 1000), P0 = snapFor(w0).P;
  for (let i = STATIONS.length - 1; i >= 0; i--) {
    const S = STATIONS[i];
    if (onAir(S, P0)) continue;
    if (brought(S, w0)) LATE.set(S.key, S); else OFF.add(S.key);
    STATIONS.splice(i, 1);
  } }
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
