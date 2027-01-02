// src/page/03-dial-memory.js, part of the page's own script (audit M9): the bands, the dial as the listener left it, and when they first came.
// SPDX-License-Identifier: MPL-2.0
// The bands: AM and SW in kHz, FM in MHz. Shortwave runs from the 49-meter band to 10 MHz, past the pirates' 43
// meters, 40 and 41 (the hams, more broadcasters) and 31 (the world's broadcasters).
const BANDS = ['AM', 'FM', 'SW'];
const RANGE = { AM: [530, 1700], FM: [87.5, 108], SW: [5800, 10000] };
const R = { on: false, band: 'AM', f: { AM: 640, FM: 93.3, SW: 6925 }, vol: 0.75, tone: 'hifi', sleep: 'night' };
const SLEEP_MODES = ['night', 'always', 'off']; // the sleep timer's settings: Night only, Always, Off (sleepTick)
// The dial as it was left: only what save() writes, and each part only if it's what it should be (audit S6), so a
// damaged or hand-edited value leaves that part as it starts rather than breaking the page: the band one of the three,
// each frequency on its band (a dial saved before the shortwave band came has none for it), the volume a number from
// 0 to 1, the tone one of the two, the sleep timer one of its three.
try {
  const s = JSON.parse(localStorage.getItem('needle-dial.v1') || '{}');
  if (s && typeof s === 'object') {
    if (BANDS.includes(s.band)) R.band = s.band;
    for (const b of BANDS) { const f = s.f && s.f[b]; if (typeof f === 'number' && f >= RANGE[b][0] && f <= RANGE[b][1]) R.f[b] = f; }
    if (typeof s.vol === 'number' && Number.isFinite(s.vol)) R.vol = Math.min(1, Math.max(0, s.vol));
    if (s.tone === 'hifi' || s.tone === 'am') R.tone = s.tone;
    if (SLEEP_MODES.includes(s.sleep)) R.sleep = s.sleep;
  }
} catch (e) {}
// A link to one station, by its number on the dial: needleanddial.com/#840, which its short address, needleanddial.com/840,
// sends on to (tools/site_pages.py). A page it opens starts with the needle there; on one that's open already the needle goes
// there, the radio playing on or staying off (tuneLink). A number that's no station's, or one's that isn't on the air yet,
// leaves the dial as it was. The address drops the number either way, so that loaded again the page goes by the dial. A post
// on Updates about a new station ends with such a link, which says Tune in, so to a radio that's off the card says how to hear
// that station (ASKED, in render) while the needle's on it, not how to find another.
const LINK = /^#(\d{2,5}(?:\.\d)?)$/;
const linkedStation = (hash) => { const m = LINK.exec(hash); return (m && [...STATIONS, ...LATE.values()].find((S) => S.f === Number(m[1]))) || null; };
let ASKED = null;
const dropLink = () => { if (LINK.test(location.hash)) try { history.replaceState(history.state, '', location.pathname + location.search); } catch (e) {} };
{ const S = ASKED = linkedStation(location.hash); if (S) { R.band = S.band; R.f[S.band] = S.f; } dropLink(); }
function tuneLink(hash) { const S = linkedStation(hash); dropLink(); if (S) { ASKED = S; sweepTo(S.band, S.f); } return !!S; }
addEventListener('hashchange', () => { if (LINK.test(location.hash)) tuneLink(location.hash); });
// When this browser first came here, in seconds since 1970, for the pop-ups that say what's new, which only those who knew
// the site before see (src/page/19-popup.js). It's asked before the page keeps anything, as a look at the page is enough
// to keep the dial: a browser with that, or anything else of the site's, from before this was kept (28 Dec 2026) came
// before (0). In one that keeps nothing, every visit is the first. A preview's storage is the live site's own, so a
// preview only reads it.
const CAME = (() => {
  try {
    const kept = (k) => localStorage.getItem('needle-dial.' + k), was = kept('came'), t = Math.floor(Date.now() / 1000);
    if (was !== null) return Number(was) <= t ? Number(was) : 0; // damaged, or by a clock that was ahead: somebody came
    const first = ['v1', 'presets', 'loads', 'popups'].every((k) => kept(k) === null) ? t : 0;
    if (!PREVIEW) localStorage.setItem('needle-dial.came', first);
    return first;
  } catch (e) { return Infinity; }
})();
const save = () => { try { localStorage.setItem('needle-dial.v1', JSON.stringify({ band: R.band, f: R.f, vol: R.vol, tone: R.tone, sleep: R.sleep })); } catch (e) {} };
const MUTE = !!window.__SKY_TEST_MUTE__;
const fmtTime = (sec) => new Date(sec * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const fmtDur = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
const fmtDate = (d) => { if (!d || !/^\d{4}-\d{2}-\d{2}$/.test(d) || /-00/.test(d)) return d && /^\d{4}/.test(d) ? d.slice(0, 4) : ''; const [y, m, dd] = d.split('-').map(Number); return new Date(Date.UTC(y, m - 1, dd)).toLocaleDateString([], { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' }); };
/* When a shop's tape played, or was made, as a sentence has it: "in February 1992", "in 1973", "in the 1960s" */
const fmtIn = (d) => 'in ' + (/^\d{3}0s$/.test(d) ? 'the ' + d : /^\d{4}-\d{2}/.test(d) ? new Date(d.slice(0, 7) + '-01T00:00:00Z').toLocaleDateString('en-US', { year: 'numeric', month: 'long', timeZone: 'UTC' }) : d.slice(0, 4));
/* A day inside a line, as 6925's loggers write it ("6925 kHz USB · 5 Jun 2022, 00:02 UTC"), put as the site's other dates are */
const redate = (s) => (s || '').replace(/\b(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})\b/g, (was, d, m, y) => { const at = 'JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(m); return at < 0 ? was : fmtDate(y + '-' + String(at / 3 + 1).padStart(2, '0') + '-' + d.padStart(2, '0')); });
