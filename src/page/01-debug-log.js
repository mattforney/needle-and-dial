// src/page/01-debug-log.js, part of the page's own script (audit M9): the debug log (?debug=1), kept across a reload, and the page's own failures in it.
// SPDX-License-Identifier: MPL-2.0
/* Debug log: add ?debug=1 to the address. Kept in localStorage so it survives a reload. It comes first, so the page's
   weeks loading (below), and any failure meanwhile, go into it too. */
const $ = (s) => document.querySelector(s);
const QS = new URLSearchParams(location.search);
const BUILD = '__BUILD__';
const PREVIEW = __PREVIEW__; // the preview build's note (tools/build.py --preview), or null
const UPDATE = { build: '' }; // a newer build seen by checkBuild, that loads when the radio is turned off
const DEBUG_PAGE = __DEBUG__; // dist/index-debug.html (tools/build.py --debug): the log on unless the address says ?debug=0
const DBG = { on: QS.get('debug') === '1' || (DEBUG_PAGE && QS.get('debug') !== '0'), lines: [], hb: 0, paint: 0 };
// ?debug=1&days=n plays the schedule n days on, and &at=2026-12-24T21:20-05:00 from that moment instead, within 60
// days either way (CLOCK.shift, below): read here, as the page's weeks load by the clock too (loadWeeks).
const TEST_SHIFT = !DBG.on ? 0 : QS.get('at') && Math.abs(Date.parse(QS.get('at')) - Date.now()) <= 60 * 86400000 ? Date.parse(QS.get('at')) - Date.now()
  : QS.get('days') ? Math.max(-60, Math.min(60, +QS.get('days') || 0)) * 86400000 : 0; // far enough to hear Christmas from a preview built weeks before
// The log kept from before a reload: its lines, if it's a list of them (audit S6); otherwise it starts again.
if (DBG.on) { try { const v = JSON.parse(localStorage.getItem('needle-dial.debug') || '[]'); if (Array.isArray(v)) DBG.lines = v.filter((x) => typeof x === 'string').slice(-3000); } catch (e) {} }
function dlog(msg) {
  const d = new Date();
  DBG.lines.push(d.toTimeString().slice(0, 8) + '.' + String(d.getMilliseconds()).padStart(3, '0') + (document.hidden ? ' [bg] ' : ' ') + msg);
  if (DBG.lines.length > 3000) DBG.lines.splice(0, DBG.lines.length - 3000); // room for several hours with the screen locked
  if (!DBG.on) return;
  try { localStorage.setItem('needle-dial.debug', JSON.stringify(DBG.lines)); } catch (e) {}
  if (!DBG.paint) DBG.paint = setTimeout(paintDbg, 150);
}
// The page's own failures go into this log too (audit T3), so a listener's report carries them: an error nothing
// caught, with the line and function it came from, and a promise that failed with nothing to catch it. An error
// from a script that isn't the page's (a browser extension's, the page having none of its own) is noted as such,
// without its address. One that comes again and again (in the carrier's loop, say) is written its first three
// times, then counted at its 10th, 100th and each 1,000th, so it can't push the rest of the log out. It comes ahead
// of the page's weeks, so a failure while they load is caught too; one in the engine, above, isn't, and keeps the
// page from starting at all.
{
  const seen = new Map(), here = location.href.split('#')[0];
  const fnOf = (stack) => { // the function the error came from: the stack's first frame, as Chrome or Firefox and Safari write it
    for (const l of String(stack || '').split('\n')) {
      const m = /^\s+at (?:async )?(?:([\w$.<>]+) \()?/.exec(l) || /^([^@]*)@\S*:\d+:\d+$/.exec(l);
      if (m) return m[1] || '';
    }
    return '';
  };
  const note = (kind, msg, at) => {
    try {
      const key = kind + '|' + msg + '|' + at, n = (seen.get(key) || 0) + 1;
      if (seen.size > 1000) seen.clear(); // a thousand different failures: count afresh
      seen.set(key, n);
      if (n <= 3 || n === 10 || n === 100 || n % 1000 === 0) dlog(`${kind}: ${String(msg).slice(0, 300)}${at ? ` (${at})` : ''}${n > 3 ? `, ${n} times now` : ''}`);
    } catch (e) {} // the log itself failing: nothing to be done here
  };
  const named = (x) => (x instanceof Error ? `${x.name}: ${x.message}` : typeof x === 'string' ? x : (() => { try { return JSON.stringify(x); } catch (e) { return String(x); } })());
  addEventListener('error', (e) => {
    if (!(e instanceof ErrorEvent)) return;
    const own = !!e.filename && e.filename.split('#')[0] === here, fn = own && e.error ? fnOf(e.error.stack) : '';
    const where = own ? (e.lineno ? `line ${e.lineno}:${e.colno}` : '') + (fn ? ' in ' + fn : '') : `not the page's own script${/^[a-z-]+:/.test(e.filename || '') ? ': ' + e.filename.split(':')[0] : ''}`;
    note('page error', e.error ? named(e.error) : String(e.message || 'unknown').replace(/^Uncaught /, ''), where.trim());
  });
  addEventListener('unhandledrejection', (e) => { const fn = e.reason instanceof Error ? fnOf(e.reason.stack) : ''; note('unhandled rejection', named(e.reason), fn ? 'in ' + fn : ''); });
}
function paintDbg() { DBG.paint = 0; const pre = $('#dbgLog'); if (!DBG.on || !pre || document.hidden) return; const atEnd = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 8; pre.textContent = DBG.lines.slice(-200).join('\n'); if (atEnd) pre.scrollTop = pre.scrollHeight; }

