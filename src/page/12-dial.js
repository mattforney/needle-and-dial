// src/page/12-dial.js, part of the page's own script (audit M9): the dial: the pointer and what it is on.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Dial ---------- */
const PAD = 30;
const fx = (band, f, W) => PAD + (f - RANGE[band][0]) / (RANGE[band][1] - RANGE[band][0]) * (W - 2 * PAD);
const xf = (band, x, W) => RANGE[band][0] + (x - PAD) / (W - 2 * PAD) * (RANGE[band][1] - RANGE[band][0]);
const clampF = (band, f) => Math.min(RANGE[band][1], Math.max(RANGE[band][0], f));
// One pointer for the three scales, as on a set with a single tuning capacitor (Matt's idea; roadmap, Phase 2): the
// band switch leaves the pointer where it stands and reads the other scale there, so AM 640 is FM 89.4 and SW 6.195.
const posOf = (band, f) => (f - RANGE[band][0]) / (RANGE[band][1] - RANGE[band][0]);
const fAt = (band, x) => RANGE[band][0] + x * (RANGE[band][1] - RANGE[band][0]);
// What the dial and the tuning knob say they're on: the frequency in words, and the station there, if any.
const dialText = (b, f) => { const at = stationAt(b, f); return (b === 'AM' ? Math.round(f) + ' kilohertz AM' : b === 'SW' ? (f / 1000).toFixed(3) + ' megahertz shortwave' : f.toFixed(1) + ' megahertz FM') + (at ? ', ' + at.call + (at.name === at.call ? '' : ' ' + at.name) : ''); };
function drawDial() {
  const svg = $('#dialSvg'), W = svg.clientWidth, H = svg.clientHeight; if (!W) return;
  const on = R.on, ink = on ? '#3a2410' : '#6b5c48', dim = on ? 'rgba(58,36,16,.38)' : 'rgba(107,92,72,.4)', narrow = W < 560;
  const out = [], short = H < 140; // the phone's dial: the scales close in, so the keys still clear Safari's bottom bar
  // A scale on its baseline: its figures over its ticks (up), or under them; the band's name level with the figures.
  const row = (band, base, up) => {
    const act = R.band === band, col = act ? ink : dim, [a, b] = RANGE[band], labY = up ? base - (short ? 12 : 14) : base + (short ? 20 : 26);
    out.push(`<text x="10" y="${labY}" font-family="Oswald, 'Oswald Fallback', sans-serif" font-size="${short ? 12 : 13}" fill="${col}">${band}</text>`);
    const minor = band === 'AM' ? 10 : band === 'SW' ? 100 : 0.5, labels = band === 'AM' ? (narrow ? [600, 800, 1000, 1200, 1400, 1600] : [550, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700])
      : band === 'SW' ? (narrow ? [6000, 7000, 8000, 9000, 10000] : [6000, 6500, 7000, 7500, 8000, 8500, 9000, 9500, 10000]) : (narrow ? [88, 92, 96, 100, 104, 108] : [88, 90, 92, 94, 96, 98, 100, 102, 104, 106, 108]);
    for (let f = Math.ceil(a / minor) * minor; f <= b + 1e-9; f += minor) { const x = fx(band, f, W); const major = labels.some(L => Math.abs(L - f) < minor / 2); const len = major ? (short ? 8 : 10) : (short ? 4 : 5); out.push(`<line x1="${x}" x2="${x}" y1="${up ? base - len : base}" y2="${up ? base : base + len}" stroke="${col}" stroke-width="${major ? 1.4 : .8}"/>`); }
    labels.forEach(L => { const x = fx(band, L, W); const lab = band === 'AM' ? String(L / 10) : band === 'SW' ? String(L / 1000) : String(L); out.push(`<text x="${x}" y="${labY}" text-anchor="middle" font-family="Oswald, 'Oswald Fallback', sans-serif" font-size="${narrow ? 12 : 14}" fill="${col}">${lab}</text>`); });
    // call letters of stations close together (KAPO and WHAH, 40 kHz apart) move apart, their dots staying put
    const st = bandStations(band).map((S) => ({ S, x: fx(band, S.f, W) })).sort((p, q) => p.x - q.x).map((o) => Object.assign(o, { lx: o.x })), GAP = 40;
    for (let i = 1; i < st.length; i++) if (st[i].lx - st[i - 1].lx < GAP) { const m = (st[i].x + st[i - 1].x) / 2; st[i - 1].lx = m - GAP / 2; st[i].lx = m + GAP / 2; }
    st.forEach(({ S, x, lx }) => { out.push(`<circle cx="${x}" cy="${base}" r="3" fill="${act && on ? '#b8341f' : col}"/>` + (narrow ? '' : `<text x="${lx}" y="${up ? base + 16 : base - 8}" text-anchor="middle" font-family="Oswald, 'Oswald Fallback', sans-serif" font-size="12" font-weight="600" fill="${act && on ? '#7a2414' : col}">${S.call}</text>`)); });
  };
  // AM at the top, its figures over its ticks; shortwave under it and, past a rule, FM, their figures under their ticks
  // and their stations' call letters over them, so no two scales' letters meet
  const ruleY = short ? 65 : 114;
  row('AM', short ? 25 : 38, true); row('SW', short ? 40 : 78, false); row('FM', short ? 72 : 130, false);
  out.push(`<line x1="${PAD}" x2="${W - PAD}" y1="${ruleY}" y2="${ruleY}" stroke="${dim}" stroke-width="1"/>`);
  svg.innerHTML = out.join('');
  drawNeedle();
}
function drawFlag() {
  const fl = $('#flag'), W = $('#dialSvg').clientWidth, { S } = strongest(), show = R.on && W > 0 && W < 560 && !!TUNED && S === TUNED;
  if (show) { const x = fx(R.band, R.f[R.band], W); if (fl.textContent !== S.call) fl.textContent = S.call; fl.style.left = x + 'px'; fl.classList.toggle('left', x > W - 64); }
  fl.classList.toggle('show', show);
}
function drawNeedle() {
  const svg = $('#dialSvg'), W = svg.clientWidth, b = R.band, f = R.f[b]; $('#needle').style.left = fx(b, f, W) + 'px'; drawFlag();
  // The dial and the tuning knob are one control in two places: both give the frequency and the station there.
  const vt = dialText(b, f);
  for (const el of [$('#dial'), $('#tuneKnob')]) { el.setAttribute('aria-valuemin', RANGE[b][0]); el.setAttribute('aria-valuemax', RANGE[b][1]); el.setAttribute('aria-valuenow', f.toFixed(b === 'FM' ? 1 : 0)); if (el.getAttribute('aria-valuetext') !== vt) el.setAttribute('aria-valuetext', vt); }
  $('#tuneKnob .ind').style.transform = `rotate(${(f - RANGE[b][0]) / (RANGE[b][1] - RANGE[b][0]) * 1080}deg)`;
}
function drawEye(s) { const h = (1 - s) * 75 + 6, r = 44, a1 = (-90 - h) * Math.PI / 180, a2 = (-90 + h) * Math.PI / 180; const glow = R.on ? 1 : 0.15; $('#eye').innerHTML = `<defs><radialGradient id="eg" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#d9ffe6" stop-opacity="${glow}"/><stop offset=".55" stop-color="#4cf28f" stop-opacity="${glow}"/><stop offset="1" stop-color="#0d4a27" stop-opacity="${glow}"/></radialGradient></defs><circle cx="50" cy="50" r="49" fill="#120d08"/><circle cx="50" cy="50" r="${r}" fill="url(#eg)"/><path d="M50 50 L${50 + r * Math.cos(a1)} ${50 + r * Math.sin(a1)} A${r} ${r} 0 ${h > 90 ? 1 : 0} 1 ${50 + r * Math.cos(a2)} ${50 + r * Math.sin(a2)} Z" fill="#06130b"/><circle cx="50" cy="50" r="12" fill="#1c140c"/>`; }

