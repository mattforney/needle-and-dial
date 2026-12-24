// SPDX-License-Identifier: MPL-2.0
// src/engine/06-sun.js, part of the schedule engine (src/engine.js): the sun over Ottumwa, Iowa, which decides who has
// 840 on the dial.
//
// Matt's calls of 9 Dec 2026: 840 carries two stations, as it did for many a small town. By day it's KOTW, a full-service
// daytimer licensed to Ottumwa, Iowa (a Class D station on a clear channel, which may be on the air only from local
// sunrise to local sunset); by night it's WEMP, a New York clear channel in news and talk, whose signal comes in once
// the daytimer is off. Each day of programming is timed to Ottumwa's actual sunrise and sunset that day ("each day of
// programming should be timed to Ottumwa's actual sunrise and sunset that day"), the same moments for every listener
// wherever they are. KOTW signs on at the first whole minute at or after sunrise and off at the last whole minute at or
// before sunset, as its license would have it; from then to the next sign-on, 840 is WEMP's.
// The times are NOAA's solar calculator's (the equations of its spreadsheet, after Meeus): the moment the top of the
// sun meets the horizon, 0.833° below it for refraction and the sun's semidiameter, at Ottumwa's coordinates.
// tools/test_sun.js holds them to Matt's figures and to published tables, which differ among themselves by a minute or
// two (each takes its own coordinates and refraction).
const OTTUMWA = Object.freeze({ lat: 41.0161, lon: -92.4114 });
const rad = (d) => (d * Math.PI) / 180, deg = (r) => (r * 180) / Math.PI;
// The moment the sun rises (up) or sets at `where` on local date D (days since 1970: the date's number, as weekOf counts
// them), in seconds since 1970; null on a day it doesn't (never at Ottumwa's latitude). Worked out at noon UTC first,
// then again at the moment found, until it holds.
function sunAt(D, up, where = OTTUMWA) {
  let m = 720; // minutes after 00:00 UTC of day D
  for (let k = 0; k < 4; k++) {
    const t = (D + 2440587.5 + m / 1440 - 2451545) / 36525; // Julian centuries from J2000
    const L0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360, M = 357.52911 + t * (35999.05029 - 0.0001537 * t);
    const e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t), om = 125.04 - 1934.136 * t;
    const C = Math.sin(rad(M)) * (1.914602 - t * (0.004817 + 0.000014 * t)) + Math.sin(rad(2 * M)) * (0.019993 - 0.000101 * t) + Math.sin(rad(3 * M)) * 0.000289;
    const lam = L0 + C - 0.00569 - 0.00478 * Math.sin(rad(om));
    const eps = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60 + 0.00256 * Math.cos(rad(om));
    const dec = deg(Math.asin(Math.sin(rad(eps)) * Math.sin(rad(lam)))), y = Math.tan(rad(eps / 2)) ** 2;
    const eqt = 4 * deg(y * Math.sin(2 * rad(L0)) - 2 * e * Math.sin(rad(M)) + 4 * e * y * Math.sin(rad(M)) * Math.cos(2 * rad(L0)) - 0.5 * y * y * Math.sin(4 * rad(L0)) - 1.25 * e * e * Math.sin(2 * rad(M)));
    const c = Math.cos(rad(90.833)) / (Math.cos(rad(where.lat)) * Math.cos(rad(dec))) - Math.tan(rad(where.lat)) * Math.tan(rad(dec));
    if (c < -1 || c > 1) return null;
    const ha = deg(Math.acos(c));
    m = 720 - 4 * (where.lon + (up ? ha : -ha)) - eqt;
  }
  return D * DAY + m * 60;
}
// Minutes east of UTC in Ottumwa (Central time) at moment t: daylight time from 2 AM on March's second Sunday to 2 AM on
// November's first, as easternOffset has New York's.
function centralOffset(t) {
  const y = new Date(t * 1000).getUTCFullYear();
  return t >= Date.UTC(y, 2, nthSunday(y, 2, 2), 8) / 1000 && t < Date.UTC(y, 10, nthSunday(y, 10, 1), 7) / 1000 ? -300 : -360;
}
// Ottumwa's local date at moment t, as a day number.
const ottumwaDay = (t) => Math.floor((t + centralOffset(t) * 60) / DAY);
// KOTW's day on the air for local date D: [sign-on, sign-off], seconds since 1970, each a whole minute.
const daytimerDay = (D) => [Math.ceil(sunAt(D, true) / 60) * 60, Math.floor(sunAt(D, false) / 60) * 60];
// Whether the daytimer has 840 at moment t (else the night station does).
function daytimerOn(t) { const [on, off] = daytimerDay(ottumwaDay(t)); return t >= on && t < off; }
// Who has 840 at moment t: a station marked as the daytimer (sun 'day') between its sign-on and sign-off, one marked as
// the night station (sun 'night') the rest of the time; any other station always. The page's dial, seek, presets and
// tuning see only the stations that have their frequency now, so 840 changes hands on its own at sunrise and sunset.
const holds = (S, t) => (S.sun === 'day' ? daytimerOn(t) : S.sun === 'night' ? !daytimerOn(t) : true);
// The daytimer's week as heard: off the air from each sunset to the next sunrise (840 is the night station's then); on
// each day, its sign-on's recordings (its announcement, then the anthem) from the first whole minute after sunrise,
// its own week where it falls between, cut to fit, and its sign-off's recordings ending on the last whole minute
// before sunset. A recording cut at its start plays on from where it would be by then, as tuning in does, and a
// program cut so is listed from there, joined in progress (joined). Each sign-on and sign-off is one listing, its first
// recording's n 0, the rest counting on, as a program's pieces do.
const isFileSeg = (g) => typeof g.f === 'string' && typeof g.id === 'string';
function frameDaytimer(S, week, P, segs) {
  const base = weekStart(week), L = weekLen(week), so = P['signon_' + S.key] || [], sf = P['signoff_' + S.key] || [];
  const lenOf = (xs) => xs.reduce((a, x) => a + x.d, 0), SO = lenOf(so), SF = lenOf(sf), out = [];
  const push = (o, s, d) => { if (d > 0) out.push(Object.assign({}, o, { s, d })); };
  // The station's own segments within [a, b), cut to fit.
  const clip = (a, b) => {
    for (const g of segs) {
      const s0 = Math.max(a, g.s), s1 = Math.min(b, g.s + g.d);
      if (s1 <= s0) continue;
      // A newscast starts at its beginning and ends at its end, so one the sun cuts gives its seconds to the interval signal.
      if (g.k === 'news' && s1 - s0 < g.d) { push({ k: 'interval' }, s0, s1 - s0); continue; }
      const o = Object.assign({}, g);
      if (isFileSeg(g) && s0 > g.s) {
        const lead = g.lead || 0, at = (g.skip || 0) + Math.max(0, s0 - g.s - lead); // where the recording is by then
        Object.assign(o, { skip: at, lead: 0, joined: 1 }, g.out != null ? { out: Math.max(at, g.out) } : {});
      }
      if (isFileSeg(g) && s1 < g.s + g.d && o.out != null) o.out = Math.min(o.out, o.skip + (s1 - s0) - (o.lead || 0));
      if (o.at0 != null && o.at0 < a) delete o.at0; // a show's listing from before the sign-on: from its first piece instead
      push(o, s0, s1 - s0);
    }
  };
  const series = (xs, at, k) => { let t = at; xs.forEach((x, i) => { push(Object.assign({}, x, { k, n: i }), t, x.d); t += x.d; }); };
  let t = 0;
  for (let D = Math.floor(base / DAY) - 1; D * DAY < base + L; D++) {
    let [on, off] = daytimerDay(D);
    on -= base; off -= base;
    if (off <= 0 || on >= L) continue;
    on = Math.max(on, 0); off = Math.min(off, L);
    push({ k: 'off' }, t, on - t);
    const a = on + SO <= off - SF ? on : null;
    if (a == null) { push({ k: 'off' }, on, off - on); t = off; continue; } // a day too short for both (never at Ottumwa)
    series(so, on, 'signon');
    clip(on + SO, off - SF);
    series(sf, off - SF, 'signoff');
    t = off;
  }
  push({ k: 'off' }, t, L - t);
  const n = { id: 0, imaging: 0 }; // the legal IDs and liners left, numbered through the week again, as buildTalk numbers them
  for (const g of out) if (g.k in n) g.n = n[g.k]++;
  return out;
}
