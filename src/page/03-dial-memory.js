// src/page/03-dial-memory.js, part of the page's own script (audit M9): the bands, and the dial as the listener left it.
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
const save = () => { try { localStorage.setItem('needle-dial.v1', JSON.stringify({ band: R.band, f: R.f, vol: R.vol, tone: R.tone, sleep: R.sleep })); } catch (e) {} };
const MUTE = !!window.__SKY_TEST_MUTE__;
const fmtTime = (sec) => new Date(sec * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const fmtDur = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
const fmtDate = (d) => { if (!d || !/^\d{4}-\d{2}-\d{2}$/.test(d) || /-00/.test(d)) return d && /^\d{4}/.test(d) ? d.slice(0, 4) : ''; const [y, m, dd] = d.split('-').map(Number); return new Date(Date.UTC(y, m - 1, dd)).toLocaleDateString([], { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' }); };
