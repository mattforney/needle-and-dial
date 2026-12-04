// The site's icons and its link preview's picture (audit C5), drawn in headless Chrome into icons/ from icons/icon.svg
// and the card below, in the radio's own colours and type (DESIGN.md): the walnut cabinet, the badge on its grille
// cloth, the lit dial glass and its red needle.
//
//   favicon.ico            32 px, for browsers that ask for an .ico (the others take icon.svg itself)
//   apple-touch-icon.png   180 px, square: a phone rounds its corners
//   og.png                 1200 × 630, the picture a shared link shows
//
//   node tools/icons.js      (again after changing icon.svg or the card; then python3 tools/build.py)
const fs = require('fs');
const path = require('path');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require('playwright'); }

const ROOT = path.join(__dirname, '..'), OUT = path.join(ROOT, 'icons');
const font = (f) => `data:font/woff2;base64,${fs.readFileSync(path.join(ROOT, 'fonts', f)).toString('base64')}`;
const SCALE = ['54', '60', '70', '80', '90', '100', '120', '140', '160'];
const CARD = `<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:Limelight;src:url(${font('limelight-latin-400-normal.woff2')}) format('woff2')}
@font-face{font-family:Oswald;font-weight:200 700;src:url(${font('oswald-latin-wght-normal.woff2')}) format('woff2')}
@font-face{font-family:Newsreader;font-weight:200 800;src:url(${font('newsreader-latin-opsz-normal.woff2')}) format('woff2')}
html,body{margin:0;width:1200px;height:630px}
body{display:grid;place-items:center;background:radial-gradient(900px 520px at 50% 0%,#2c1b10 0%,#0e0a08 72%)}
.cab{box-sizing:border-box;width:1104px;height:534px;padding:34px 44px 30px;border-radius:40px;display:flex;flex-direction:column;gap:24px;
  background:linear-gradient(90deg,#26150a,#4b2c17 18%,#734628 50%,#4b2c17 82%,#26150a);box-shadow:0 28px 60px rgba(0,0,0,.65),inset 0 2px 0 rgba(255,255,255,.07)}
.grille{position:relative;height:150px;border-radius:18px;box-shadow:inset 0 0 0 3px #8a6630,inset 0 6px 14px rgba(0,0,0,.45);
  background:repeating-linear-gradient(90deg,#3b2e22 0 7px,#2b2017 7px 13px)}
.badge{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);white-space:nowrap;padding:4px 44px 10px;border-radius:999px;
  font:66px/1.2 Limelight;color:#f3d38a;background:#4f3519;box-shadow:inset 0 0 0 3px #8a6630,0 6px 16px rgba(0,0,0,.4)}
.dial{position:relative;height:186px;border-radius:18px;overflow:hidden;box-shadow:inset 0 0 0 4px #d9b878,0 0 44px rgba(255,210,122,.28);
  background:radial-gradient(120% 140% at 50% 50%,#ffd27a 0%,#f7e5b8 45%,#d9b878 100%)}
.scale{position:absolute;left:54px;right:54px;top:30px;display:flex;justify-content:space-between;font:500 38px/1 Oswald;color:#4b2c17}
.ticks{position:absolute;left:54px;right:54px;bottom:42px;height:34px;
  background:repeating-linear-gradient(90deg,#4b2c17 0 3px,transparent 3px 30px) bottom/100% 34px no-repeat,
             repeating-linear-gradient(90deg,#4b2c17 0 2px,transparent 2px 15px) bottom/100% 18px no-repeat}
.band{position:absolute;left:24px;bottom:12px;font:600 20px/1 Oswald;letter-spacing:.14em;color:#8a6630}
.needle{position:absolute;top:12px;bottom:12px;left:63%;width:9px;margin-left:-4px;border-radius:5px;background:#e2412b;box-shadow:3px 2px 7px rgba(40,16,8,.4)}
.line{text-align:center;font:400 40px/1 Newsreader;color:#f3e9d8;letter-spacing:.01em}
</style>
<div class="cab">
  <div class="grille"><div class="badge">Needle &amp; Dial</div></div>
  <div class="dial"><div class="scale">${SCALE.map((n) => `<span>${n}</span>`).join('')}</div><div class="ticks"></div><div class="band">AM · KILOCYCLES</div><div class="needle"></div></div>
  <div class="line">Radio from the Internet Archive</div>
</div>`;

// An .ico holding one PNG (the format every browser since 2007 reads): its directory, then the image.
function ico(png, px) {
  const head = Buffer.alloc(22);
  head.writeUInt16LE(0, 0); head.writeUInt16LE(1, 2); head.writeUInt16LE(1, 4); // reserved, an icon, one image
  head.writeUInt8(px, 6); head.writeUInt8(px, 7); head.writeUInt8(0, 8); head.writeUInt8(0, 9);
  head.writeUInt16LE(1, 10); head.writeUInt16LE(32, 12); head.writeUInt32LE(png.length, 14); head.writeUInt32LE(22, 18);
  return Buffer.concat([head, png]);
}

(async () => {
  const browser = await pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome' });
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  async function shot(html, w, h, transparent) {
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(html, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    return page.screenshot({ type: 'png', omitBackground: !!transparent });
  }
  const svg = fs.readFileSync(path.join(OUT, 'icon.svg'), 'utf8');
  const icon = (s, px) => `<!doctype html><style>html,body{margin:0;background:transparent}svg{display:block;width:${px}px;height:${px}px}</style>${s}`;
  fs.writeFileSync(path.join(OUT, 'favicon.ico'), ico(await shot(icon(svg, 32), 32, 32, true), 32));
  const square = svg.replace('<rect width="64" height="64" rx="14"', '<rect width="64" height="64" rx="0"');
  if (square === svg) throw new Error("icon.svg's background isn't the rect this expects");
  fs.writeFileSync(path.join(OUT, 'apple-touch-icon.png'), await shot(icon(square, 180), 180, 180));
  fs.writeFileSync(path.join(OUT, 'og.png'), await shot(CARD, 1200, 630));
  await browser.close();
  for (const f of ['favicon.ico', 'apple-touch-icon.png', 'og.png']) console.log(`icons/${f}: ${fs.statSync(path.join(OUT, f)).size} bytes`);
})().catch((e) => { console.error(e); process.exit(1); });
