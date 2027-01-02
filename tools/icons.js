// SPDX-License-Identifier: MPL-2.0
// The pictures that are lettered (audit C5), drawn in headless Chrome into icons/ in the posters' inks and type
// (DESIGN.md), and the icon for a browser that wants an .ico:
//
//   favicon.ico            icon.svg at 16, 32 and 48 px (the other browsers take icon.svg itself)
//   share.jpg              1200 × 630, the picture a shared link shows: the site's name over a street of five stations' buildings,
//                          the logo's standing over it
//   stations/KEY.jpg       512 px, square (a JPEG, a third a PNG's weight): a station's picture for the phone's lock screen and the media controls
//                          (setMediaSession), its poster: its call letters, its frequency and name, and the needle on
//                          its spot on its band's dial (src/stations.json; the owner picked these four on 9 Dec 2026)
//   links/NUMBER.jpg       1200 × 630: what a link to a station shows, its poster with its place on the dial
//   posts/NAME.webp        1200 × 600, and NAME-night.webp: the picture of a post on Updates (POSTS, below; src/updates.json
//                          says which post has it, and what's in it for who can't see it)
//   press/needle-and-dial-NAME      the logo for writers to save, off the press page (LOGOS, in tools/site_pages.py): street.jpg,
//                          share.jpg's picture twice as big; for-light.png and for-dark.png, the logo beside the site's name, on
//                          nothing, lettered for either ground; logo.png, its building alone; and square.png, whole, on its
//                          own ground. NAME.webp is a small copy of each for that page to show
//
//   node tools/icons.js      (again after changing icon.svg, the logo, a card or a station's poster; then python3 tools/build.py)
//   node tools/icons.js --links             the links' alone
//   node tools/icons.js --press             the press page's alone
//   node tools/icons.js --posts [NAME …]    the posts' alone, or those
//
// tools/logo.py and tools/posters.py print the pictures under the lettering, so python3 has to have numpy, Pillow and scipy
// (PYTHON=… names another). The logo as an icon, for a phone and for the installed app, is tools/logo.py's alone.
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }

const ROOT = path.join(__dirname, '..'), OUT = path.join(ROOT, 'icons'), SHEETS = fs.mkdtempSync(path.join(os.tmpdir(), 'sheets-'));
const data = (type, ...f) => `data:${type};base64,${fs.readFileSync(path.join(...f)).toString('base64')}`;
const { stations: STATIONS, print: { paper: PAPER, night: NIGHT, lift: LIFT, logo: LOGO } } = JSON.parse(fs.readFileSync(path.join(ROOT, 'src', 'stations.json'), 'utf8'));
const LINKS = process.argv.includes('--links'), POSTS_ONLY = process.argv.includes('--posts'), PRESS_ONLY = process.argv.includes('--press'), ALL_OF_THEM = !LINKS && !POSTS_ONLY && !PRESS_ONLY;
const SITE = JSON.parse(fs.readFileSync(path.join(ROOT, 'src', 'site.json'), 'utf8')).url;
const KEY = '#2a191c', NEEDLE = '#b3301f'; // the plain key ink and the needle's red, as on the page (src/index.template.html)
const FACE = `@font-face{font-family:Archivo;font-weight:400 900;font-stretch:75% 125%;src:url(${data('font/woff2', ROOT, 'fonts', 'archivo-latin.woff2')}) format('woff2')}`;
const TYPE = `${FACE}
*{box-sizing:border-box}html,body{margin:0;overflow:hidden}body{position:relative;font-family:Archivo}
body::after{content:"";position:absolute;inset:0;background:url(${data('image/webp', ROOT, 'posters', 'grain.webp')})}`; // the stock's grain, over all of it
// A station's call letters, in the ink that leads its poster, as a mask of their outline: where and how is the style's.
const call = (S) => `background:${S.inks[S.lead || 1]};-webkit-mask-image:url(${data('image/svg+xml', ROOT, 'posters', S.key + '-call.svg')})`;
// The needle, as on the page: a ring standing clear above the strip, r px across to its edge, over a line down to the bottom.
const needle = (x, y, r, w) => `<svg class="needle" width="100%" height="100%"><path d="M${x} ${y}v999" stroke="${NEEDLE}" stroke-width="${w}"/><circle cx="${x}" cy="${y}" r="${r - w / 2}" fill="${PAPER}" stroke="${NEEDLE}" stroke-width="${w}"/></svg>`;
// The bands as the dial draws them (RANGE in src/page/03-dial-memory.js, and the narrow dial's figures).
const BAND = {
  AM: { range: [530, 1700], marks: [600, 800, 1000, 1200, 1400, 1600], fig: String, minor: 50 },
  FM: { range: [87.5, 108], marks: [88, 92, 96, 100, 104, 108], fig: String, minor: 1 },
  SW: { range: [5800, 10000], marks: [6000, 7000, 8000, 9000, 10000], fig: (f) => String(f / 1000), minor: 250 },
};
const fLabel = (S) => (S.band === 'AM' ? [S.f, 'AM'] : S.band === 'SW' ? [(S.f / 1000).toFixed(3), 'MHz'] : [S.f.toFixed(1), 'FM']);
const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;');
// A station's strip of dial, along the foot of its picture, w px across and k times the lock screen's size, with the needle on
// its frequency (over a figure, the figure goes).
function strip(S, w, h, k) {
  const B = BAND[S.band], [a, b] = B.range, x = (f) => 86 * k + (f - a) / (b - a) * (w - 114 * k), at = x(S.f), ink = S.inks[3], n = (v) => +v.toFixed(1);
  const ticks = [];
  for (let f = Math.ceil(a / B.minor) * B.minor; f <= b + 1e-9; f += B.minor) {
    const major = B.marks.some((m) => Math.abs(m - f) < B.minor / 2);
    ticks.push(`<path d="M${x(f).toFixed(1)} 0v${n((major ? 20 : 11) * k)}" stroke="${ink}" stroke-width="${n((major ? 3.5 : 1.8) * k)}"/>`);
  }
  const figs = B.marks.filter((m) => Math.abs(x(m) - at) > 27 * k).map((m) => `<text x="${x(m).toFixed(1)}" y="${n(52 * k)}" text-anchor="middle">${B.fig(m)}</text>`).join('');
  return `<style>.strip{position:absolute;inset:auto 0 0;height:${n(78 * k)}px;background:${PAPER}}.strip svg{display:block;font:700 ${n(21 * k)}px Archivo;fill:${ink}}.strip b{position:absolute;left:${n(24 * k)}px;top:${n(29 * k)}px;color:${ink};font-weight:900;font-stretch:112%;font-size:${n(24 * k)}px;line-height:1;letter-spacing:-.02em}
.needle{position:absolute;inset:0}</style>
<div class="strip"><svg width="${w}" height="${n(78 * k)}">${ticks.join('')}${figs}</svg><b>${S.band}</b></div>
${needle(at.toFixed(1), n(h - 95 * k), 18 * k, 8 * k)}`;
}
const nameOf = (S) => esc(S.name === S.call ? S.tag : S.name);
// A station's picture: its poster, square. Its call letters across the top, its frequency and name beside its picture,
// and its band's strip of dial along the bottom.
function stationCard(S) {
  const [num, unit] = fLabel(S);
  return `<!doctype html><meta charset="utf-8"><style>${TYPE}
body{width:512px;height:512px;color:${S.inks[3]};background:url(${data('image/png', SHEETS, S.key + '.png')})}
.call{position:absolute;left:28px;top:28px;width:456px;height:112px;${call(S)};-webkit-mask-repeat:no-repeat;-webkit-mask-size:contain}
.say{position:absolute;left:28px;bottom:122px;width:180px;font-weight:700;font-size:27px;line-height:1.08;letter-spacing:-.02em}
.say b{display:block;width:max-content;font-weight:900;font-stretch:118%;font-size:${String(num).length > 4 ? 48 : 58}px;line-height:.95;letter-spacing:-.045em}.say i{display:block;margin-bottom:8px;font-style:normal;font-weight:800}
</style>
<div class="call"></div>
<div class="say"><b>${num}</b><i>${unit}</i><span class="name">${nameOf(S)}</span></div>
${strip(S, 512, 512, 1)}`;
}
// The picture a link to a station shows (its address, tools/site_pages.py): its poster again, wide, with what's on it and
// where it is. Where two share a frequency by the sun, each has its half, the day's first.
const address = (S) => `${SITE.replace(/^https:..|.$/g, '')}/<b>${S.f}</b>`;
function wideCard(S) {
  const [num, unit] = fLabel(S);
  return `<!doctype html><meta charset="utf-8"><style>${TYPE}
body{width:1200px;height:630px;color:${S.inks[3]};background:url(${data('image/png', SHEETS, S.key + '-wide.png')})}
.call{position:absolute;left:56px;top:50px;width:560px;height:${S.free ? 170 : 136}px;${call(S)};-webkit-mask-repeat:no-repeat;-webkit-mask-size:contain}
.say{position:absolute;left:56px;top:${S.free ? 240 : 197}px;width:600px;letter-spacing:-.02em}.say>*{display:block}
.num{font-weight:900;font-stretch:118%;font-size:78px;line-height:1;letter-spacing:-.045em}.num i{font-style:normal;font-size:.62em}
.name{margin:14px 0 6px;font-weight:900;font-stretch:112%;font-size:46px;line-height:1.05;letter-spacing:-.03em}.fmt{font-weight:600;font-size:30px;line-height:1.2;text-wrap:balance}
.at{position:absolute;left:56px;bottom:162px;font-weight:600;font-size:30px;line-height:1;letter-spacing:-.01em}.at b{font-weight:900}
</style>
<div class="call"></div>
<div class="say">${S.free ? '' : `<span class="num">${num} <i>${unit}</i></span>`}<span class="name">${nameOf(S)}</span><span class="fmt">${esc(S.fmt.replace(/, 1898–{last}/, ''))}</span></div>
<div class="at">${address(S)}</div>
${strip(S, 1200, 630, 1.3)}`;
}
function halvesCard(pair) {
  const S = pair[0], [num, unit] = fLabel(S);
  const half = (T, i) => { const night = T.sun === 'night'; return `<div class="half" style="left:${i * 600}px;color:${night ? T.inks[0] : T.inks[3]};background:url(${data('image/png', SHEETS, T.key + '-half.png')})"><i class="call" style="${call(T)}${night ? `;background:${T.inks[0]}` : ''}"></i><b>${nameOf(T)}</b><span>${night ? 'After dark' : 'Sunrise to sunset'}</span></div>`; };
  return `<!doctype html><meta charset="utf-8"><style>${TYPE}
body{width:1200px;height:630px}
.half{position:absolute;top:0;width:600px;height:630px;padding:44px 48px;font-size:28px;font-weight:600;line-height:1.2;letter-spacing:-.02em}.half .call{display:block;width:250px;height:64px;margin-bottom:14px;-webkit-mask-repeat:no-repeat;-webkit-mask-size:contain}.half b{display:block;font-weight:900;font-stretch:112%;font-size:34px}
.plate{position:absolute;left:600px;top:262px;transform:translateX(-50%);padding:16px 26px 18px;background:${PAPER};color:${S.inks[3]};text-align:center;white-space:nowrap;font-size:26px;font-weight:600;line-height:1}
.plate .num{display:block;margin-bottom:8px;font-weight:900;font-stretch:118%;font-size:92px;line-height:.9;letter-spacing:-.045em}.plate .num i{font-style:normal;font-size:.5em}.plate b{font-weight:900}
</style>
${pair.map(half).join('')}
<div class="plate"><span class="num">${num} <i>${unit}</i></span>${address(S)}</div>
${strip(S, 1200, 630, 1.3)}`;
}
// The picture a shared link shows: the name and what the site is, over the street (tools/logo.py).
const card = (street) => `<!doctype html><meta charset="utf-8"><style>${TYPE}
body{width:1200px;height:630px;color:${KEY};background:url(${data('image/png', SHEETS, street)}) 0 0/100%}
h1{position:absolute;left:44px;top:34px;margin:0;font-weight:900;font-stretch:125%;font-size:150px;line-height:.86;letter-spacing:-.055em}
p{position:absolute;left:52px;top:306px;margin:0;font-weight:700;font-size:37px;line-height:1.2;letter-spacing:-.015em}
</style>
<h1>Needle<br>&amp; Dial</h1><p>Radio from the Internet Archive</p>`;
// The logo beside the site's name, set as at the top of every page (.home, in tools/site_pages.py), ten times as big and on nothing.
const lockup = (end, ink) => `<!doctype html><meta charset="utf-8"><style>${FACE}
body{margin:0;width:3200px;height:600px;display:flex;align-items:center;color:${ink};font:900 300px/1 Archivo;font-stretch:125%;letter-spacing:-.03em;white-space:nowrap}
img{width:600px;height:600px;margin:0 125px 0 -45px}
</style><img alt="" src="${data('image/png', SHEETS, `logo${end}.png`)}">Needle &amp; Dial`;
// Each cut out down to what's on it, with a little room all round, and a small copy of every one.
const PRESS_FILES = `import pathlib, sys
from PIL import Image
sheets, out = map(pathlib.Path, sys.argv[1:])
for name, across in (("street", 1600), ("for-light", 800), ("for-dark", 800), ("logo", 400), ("square", 400)):
    im = Image.open(sheets / f"{name}.png")
    if name in ("for-light", "for-dark", "logo"):
        box = im.getbbox()
        cut = Image.new("RGBA", (box[2] - box[0] + 60, box[3] - box[1] + 60))
        cut.paste(im.crop(box), (30, 30))
        im = cut
    else:
        im = im.convert("RGB")
    big = out / f"needle-and-dial-{name}.{'jpg' if name == 'street' else 'png'}"
    im.save(big, **({"quality": 90, "subsampling": 0, "progressive": True} if name == "street" else {}), optimize=True)
    im.resize((across, round(im.height * across / im.width)), Image.LANCZOS).save(out / f"{name}.webp", quality=80, method=6)
    print(f"icons/press/{big.name}: {im.width} x {im.height}, {big.stat().st_size} bytes; {name}.webp: {(out / f'{name}.webp').stat().st_size} bytes")`;

// ---- The posts' pictures
// Each is what its post is about, in the inks it has on the site: the posters of its stations side by side, as they hang on
// the wall (DESIGN.md), each with a line under its call letters, its name unless there's another, and one on its band, and
// over them, on a plate of plain paper, what they share (plate); every station's at once (all); or one thing by itself, with
// what it says beside it (mark, say): the site's own logo or RSS's, printed as a building is, or a station's building. By
// night every one is another print, as everything on the site is.
const POST = { w: 1200, h: 600, band: 86 };
const ALL = { across: 7, h: 200 }; // the welcome's: seven posters across and three down, and the site's own in what the stations leave of the last row
const allAt = (i) => ({ x: Math.round((i % ALL.across) * POST.w / ALL.across), y: Math.floor(i / ALL.across) * ALL.h });
const allWide = (i, n) => (i < n ? allAt(i % ALL.across + 1).x || POST.w : POST.w) - allAt(i).x; // the nth is the site's own
const TALLY = 'M3 1.5L3.6 13.5M7.9 1.5L7.7 13.5M11.7 1.5L12.5 13.5M17 1.5L16.1 13.5M1 11.5L20.2 3.5M25.6 1.5L26.2 13.5M30.5 1.5L30.3 13.5'; // seven, as the ticket has them (src/page/10-company.js)
const POSTS = {
  rss: { mark: 'rss' },
  pirates: { on: [['am558', '', '558 AM'], ['fm879', '', '87.9 FM']] },
  classics: { on: ['laugh', 'whodunit', 'midnight', 'rocket', 'saddle'] },
  alerts: { mark: 'mission', say: '<h1 style="top:52px">This is<br>only a<br>test.</h1>' }, // the weekly test's own words, 1971's
  listeners: { mark: 'laugh', say: `<svg style="position:absolute;left:50px;top:66px" width="403" height="190" viewBox="0 0 31.8 15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="${TALLY}"/></svg><h1 style="top:296px;font-size:94px">7 listening</h1>` },
  played: { mark: 'jukebox', say: '<h1 style="top:52px;font-size:118px">What<br>was that<br>song?</h1>' },
  // The time of a program to come, as the Radio Log has it: underlined, over the leaf of a calendar that says what a press of it does
  calendar: { mark: 'midnight', say: '<h1 style="top:34px;font-size:124px;line-height:1.02">Tonight<br>at <u>8:00</u></h1><svg style="position:absolute;left:234px;top:336px" width="117" height="117" viewBox="0 0 13 13" fill="currentColor"><path fill-rule="evenodd" d="M0 2h2.5v-2h2v2h4v-2h2v2h2.5v11h-13zM1.5 5.5v6h10v-6z"/></svg>' },
  welcome: { all: '2027-01-11' }, // its day: a station that starts after it isn't there yet
  840: { on: [['kotw', '', 'Sunrise to sunset'], ['wemp', '', 'Sunset to sunrise']], plate: '840 <i>AM</i>' },
  land: { mark: 'fm945', say: '<h1 style="top:52px;font-size:170px">Hold<br>tight.</h1>' }, // what its DJs say to whoever is listening
  american: { mark: 'fm879', say: '<h1 style="top:46px;font-size:128px;line-height:.98">Tune in<br>tonight<br>at 11.</h1>' }, // WKOV's words, Yonkers, 23 September 1970
  dutch: { mark: 'am1562', say: '<h1 style="top:52px;font-size:124px">Uw radio<br>is niet<br>kapot.</h1>' }, // "your radio isn't broken", as its announcer says
  aisle: { mark: 'shoppers', say: '<h1 style="top:52px;font-size:124px">Cleanup<br>on aisle<br>seven.</h1>' }, // as its announcer says
  // The weather those stations give on the day itself, 11 January (weather/): the day's high, and what the air was full of
  weather: { on: [['whodunit', 'New York, 1954', '21°', 'snow'], ['storytime', 'New York, 1915', '36°'], ['mission', 'Houston, 1971', '77°', 'fog']] },
  launch: { mark: 'logo', say: '<h1>Needle<br>&amp; Dial</h1><p>Radio from the Internet Archive</p>' },
  easter: { on: ['laugh', 'storytime', 'nocturne', 'gramophone', 'jukebox'], plate: 'March 28' },
  'easter-840': { on: [['kotw', '', '840 AM'], ['wemp', '', '840 AM']], plate: 'April 4' },
};
const byKey = (key) => STATIONS.find((S) => S.key === key);
const allOn = (P) => STATIONS.filter((S) => !(S.start > P.all));
for (const name of Object.keys(POSTS)) if (byKey(name)) throw new Error(`a post's picture needs a name that isn't a station's key, as their prints share a folder: ${name}`);
const lifted = (ink) => '#' + [1, 3, 5].map((i) => { const [a, b] = [ink, NIGHT].map((h) => parseInt(h.slice(i, i + 2), 16)); return Math.round(a + (b - a) * LIFT).toString(16).padStart(2, '0'); }).join(''); // as ndlib.lifted
// Snow falling across a poster, w px wide, the same flakes every time, and none on the line under its call letters, which is
// too small to be read through them. (Fog is printed with it: tools/posters.py.)
function snow(w, paper) {
  let n = 7; const rnd = () => (n = (n * 16807) % 2147483647) / 2147483647, h = POST.h - POST.band;
  const flakes = Array.from({ length: 170 }, () => [rnd() * w, rnd() * h, 1.8 + 4.6 * rnd() ** 2]).filter(([x, y, r]) => y + r < 136 || y - r > 194 || x - r > 360);
  return `<svg width="${w}" height="${h}" fill="${paper}">${flakes.map(([x, y, r]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}"/>`).join('')}</svg>`;
}
function postCard(name, night) {
  const P = POSTS[name], end = night ? '-night' : '', paper = night ? NIGHT : PAPER, pic = (f) => `url(${data('image/png', SHEETS, f + end + '.png')})`;
  const inks = (S) => (night ? { ground: S.inks[3], call: lifted(S.inks[0]), key: lifted(S.inks[0]) } : { ground: S.inks[0], call: S.inks[S.lead || 1], key: S.inks[3] });
  const letters = (S) => `background:${inks(S).call};-webkit-mask-image:url(${data('image/svg+xml', ROOT, 'posters', S.key + '-call.svg')})`;
  const on = P.all ? [...allOn(P).map((S) => [S.key]), ['logo']] : (P.on || []).map((x) => (Array.isArray(x) ? x : [x, '', String(byKey(x).f)])).map(([key, say, ...x]) => [key, say || (P.on && P.on.length < 4 ? nameOf(byKey(key)) : ''), ...x]);
  const w = POST.w / on.length, few = on.length < 4, name1 = P.all ? allWide(on.length - 1, on.length - 1) - 200 : 0; // the room beside the logo in the welcome's last tile
  const one = byKey(P.mark); // whose poster it is, where it's a station's
  const body = P.mark ? `<div class="mark" style="background:${pic(name)}${one ? `;color:${inks(one).key}` : ''}">${P.say || ''}${one ? `<i class="call" style="${letters(one)}"></i>` : ''}</div>`
    : P.all ? on.map(([key], i) => `<div class="tile" style="left:${allAt(i).x}px;top:${allAt(i).y}px;width:${allWide(i, on.length - 1)}px;background:${pic(`${name}-${key}`)}">${key !== 'logo' ? `<i class="call" style="${letters(byKey(key))}"></i>` : name1 > 100 ? `<b style="font-size:${Math.round(name1 / 4.4)}px">Needle<br>&amp; Dial</b>` : ''}</div>`).join('')
      : on.map(([key, say, foot, kind], i) => { const S = byKey(key), I = inks(S); return `<div class="col" style="left:${i * w}px;color:${I.key};background:${pic(`${name}-${key}`)}">${kind === 'snow' ? snow(w, paper) : ''}<i class="call" style="${letters(S)}"></i><b>${say}</b><span style="background:${I.key};color:${I.ground}">${esc(foot)}</span></div>`; }).join('') + (P.plate ? `<div class="plate" style="background:${paper};color:${byKey(on[0][0]).inks[3]}">${P.plate}</div>` : '');
  return `<!doctype html><meta charset="utf-8"><style>${TYPE}
body{width:${POST.w}px;height:${POST.h}px}.col,.tile{position:absolute;overflow:hidden}.call{position:absolute;-webkit-mask-repeat:no-repeat;-webkit-mask-size:contain}
.col{top:0;width:${w}px;height:${POST.h}px}.col .call{left:${few ? 40 : 24}px;top:36px;width:${few ? Math.min(w - 80, 360) : w - 48}px;height:${few ? 92 : 58}px}
.col b{position:absolute;left:40px;top:142px;font-weight:800;font-stretch:108%;font-size:40px;line-height:1.1;letter-spacing:-.03em;white-space:nowrap}
.col span{position:absolute;inset:auto 0 0;height:${POST.band}px;display:grid;place-items:center;font-weight:900;font-stretch:118%;font-size:50px;line-height:1;letter-spacing:-.04em}
.tile{height:${ALL.h}px}.tile .call{left:12px;top:12px;width:112px;height:30px}.tile b{position:absolute;left:190px;top:50%;transform:translateY(-50%);font-weight:900;font-stretch:125%;line-height:.86;letter-spacing:-.055em;color:${night ? lifted(LOGO[0]) : LOGO[3]}}
.plate{position:absolute;left:50%;top:${few ? 236 : 126}px;transform:translateX(-50%);padding:14px 26px 17px;font-weight:900;font-stretch:118%;font-size:96px;line-height:.9;letter-spacing:-.045em;white-space:nowrap}.plate i{font-style:normal;font-size:.5em}
.mark{position:absolute;inset:0;color:${night ? lifted(LOGO[0]) : LOGO[3]}}.mark h1{position:absolute;left:44px;top:120px;margin:0;font-weight:900;font-stretch:125%;font-size:140px;line-height:.86;letter-spacing:-.055em}.mark .call{left:50px;bottom:44px;width:300px;height:64px;-webkit-mask-position:0 100%}.mark p{position:absolute;left:52px;top:380px;margin:0;font-weight:700;font-size:40px;line-height:1.2;letter-spacing:-.015em}
</style>${body}`;
}
// What tools/posters.py prints under a post's picture, by day or by night: [its name, whose, its size, where the picture
// stands on it (left, top, side), its dots, night, fog].
function postPrints(name, night) {
  const P = POSTS[name], end = night ? '-night' : '', foot = POST.h - POST.band;
  if (P.mark) return [[name + end, P.mark, [POST.w, POST.h], P.mark === 'rss' ? [340, 40, 520] : [652, 34, 520], 8, night, false]];
  if (P.all) return [...allOn(P).map((S) => S.key), 'logo'].map((key, i, all) => { const w = allWide(i, all.length - 1); return [`${name}-${key}${end}`, key, [w, ALL.h], key !== 'logo' ? [7, 42, 158] : w < 200 ? [6, 20, 160] : [14, 14, 172], 4, night, false]; });
  const w = POST.w / P.on.length, side = Math.min(w - 8, 318); // under its two lines of lettering
  return P.on.map((x) => (Array.isArray(x) ? x : [x])).map(([key, , , sky]) => [`${name}-${key}${end}`, key, [w, POST.h], [(w - side) / 2, foot - side * .994, side], side > 300 ? 6 : 4.8, night, sky === 'fog']);
}

// An .ico holding PNGs, each [the image, its px] (the format every browser since 2007 reads): its directory, then the images.
function ico(images) {
  const head = Buffer.alloc(6 + 16 * images.length);
  let at = head.length;
  head.writeUInt16LE(1, 2); head.writeUInt16LE(images.length, 4); // an icon, and how many images
  images.forEach(([png, px], i) => {
    const o = 6 + 16 * i;
    head.writeUInt8(px, o); head.writeUInt8(px, o + 1);
    head.writeUInt16LE(1, o + 4); head.writeUInt16LE(32, o + 6); head.writeUInt32LE(png.length, o + 8); head.writeUInt32LE(at, o + 12);
    at += png.length;
  });
  return Buffer.concat([head, ...images.map(([png]) => png)]);
}

(async () => {
  const python = (...a) => execFileSync(process.env.PYTHON || 'python3', a, { stdio: 'inherit' });
  const named = process.argv.slice(process.argv.indexOf('--posts') + 1), posts = LINKS || PRESS_ONLY ? [] : Object.keys(POSTS).filter((n) => !POSTS_ONLY || !named.length || named.includes(n));
  if (ALL_OF_THEM || LINKS) python(path.join(__dirname, 'posters.py'), '--sheets', SHEETS);
  if (ALL_OF_THEM) python(path.join(__dirname, 'logo.py'), '--share', path.join(SHEETS, 'share.png'));
  if (ALL_OF_THEM || PRESS_ONLY) python(path.join(__dirname, 'logo.py'), '--press', SHEETS);
  if (posts.length) {
    fs.writeFileSync(path.join(SHEETS, 'prints.json'), JSON.stringify(posts.flatMap((n) => [false, true].flatMap((night) => postPrints(n, night)))));
    python(path.join(__dirname, 'posters.py'), '--prints', SHEETS);
  }
  const browser = await pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome' });
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  async function shot(html, w, h, transparent, jpeg) {
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(html, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    return page.screenshot(jpeg ? { type: 'jpeg', quality: jpeg } : { type: 'png', omitBackground: !!transparent });
  }
  const made = [], write = (f, data) => { fs.mkdirSync(path.dirname(path.join(OUT, f)), { recursive: true }); fs.writeFileSync(path.join(OUT, f), data); made.push(f); };
  for (const name of posts) for (const night of [false, true]) {
    const f = `posts/${name}${night ? '-night' : ''}.webp`, png = path.join(SHEETS, 'post.png');
    fs.writeFileSync(png, await shot(postCard(name, night), POST.w, POST.h));
    fs.mkdirSync(path.join(OUT, 'posts'), { recursive: true });
    python('-c', 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=72, method=6)', png, path.join(OUT, f));
    made.push(f);
  }
  if (ALL_OF_THEM || PRESS_ONLY) {
    fs.mkdirSync(path.join(OUT, 'press'), { recursive: true });
    fs.writeFileSync(path.join(SHEETS, 'street.png'), await shot(card('street.png').replace('<style>', '<style>html{zoom:2}'), 2400, 1260));
    for (const [name, end, ink] of [['for-light', '', KEY], ['for-dark', '-night', NIGHT]]) fs.writeFileSync(path.join(SHEETS, `${name}.png`), await shot(lockup(end, ink), 3200, 600, true));
    python('-c', PRESS_FILES, SHEETS, path.join(OUT, 'press'));
  }
  if (ALL_OF_THEM) {
    const svg = fs.readFileSync(path.join(OUT, 'icon.svg'), 'utf8'), tabs = [];
    for (const px of [16, 32, 48]) tabs.push([await shot(`<!doctype html><style>html,body{margin:0;background:transparent}svg{display:block;width:${px}px;height:${px}px}</style>${svg}`, px, px, true), px]);
    write('favicon.ico', ico(tabs));
    write('share.jpg', await shot(card('share.png'), 1200, 630, false, 88)); // under 300 KB: some apps show no picture over that
    for (const S of STATIONS) {
      const jpg = await shot(stationCard(S), 512, 512, false, 90);
      // the name has two lines beside the picture: a longer one than The Taper's Section would run into it
      const over = await page.evaluate(() => { const r = document.querySelector('.name').getBoundingClientRect(); return r.width > 182 || r.height > 64; });
      if (over) throw new Error(`${S.key}: its name is too long for the card`);
      write(`stations/${S.key}.jpg`, jpg);
    }
  }
  if (ALL_OF_THEM || LINKS) for (const f of new Set(STATIONS.map((S) => S.f))) {
    const on = STATIONS.filter((S) => S.f === f).sort((a, b) => (a.sun === 'night') - (b.sun === 'night'));
    const jpg = await shot(on.length > 1 ? halvesCard(on) : wideCard(on[0]), 1200, 630, false, 86);
    const over = await page.evaluate(() => { const at = document.querySelector('.at'), say = document.querySelector('.say'); return at && say.getBoundingClientRect().bottom > at.getBoundingClientRect().top - 12; });
    if (over) throw new Error(`${on[0].key}: what's on it runs into its address on the picture for a link`);
    write(`links/${f}.jpg`, jpg);
  }
  await browser.close();
  fs.rmSync(SHEETS, { recursive: true });
  for (const f of made) console.log(`icons/${f}: ${fs.statSync(path.join(OUT, f)).size} bytes`);
})().catch((e) => { console.error(e); process.exit(1); });
