// SPDX-License-Identifier: MPL-2.0
// Station breaks as they air (audit M1, 3 Dec 2026): every station's announcements composed by the page itself
// (SKY.annPrep), the voice, the jingle or the chime as a 10 s break plays them, read back from the page, trimmed to
// the end of the chime or voice, and laid out on a review page with the take's text.
//
//   python3 tools/build.py && node tools/review/aired.js OUT_DIR [station,station]
//
// Needs Chrome (CHROME_PATH, or /usr/bin/google-chrome), ffmpeg and playwright-core. Every take in
// audio/announcements/manifest.json is rendered, approved or waiting. Nothing it writes belongs in the repository.
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const ROOT = path.join(__dirname, '..', '..');
let pw;
try { pw = require('playwright-core'); } catch (e) { pw = require(path.join(ROOT, 'node_modules', 'playwright-core')); }
const out = process.argv[2];
if (!out) { console.error('usage: node tools/review/aired.js OUT_DIR [station,station]'); process.exit(2); }
const only = process.argv[3] ? new Set(process.argv[3].split(',')) : null;
const man = JSON.parse(fs.readFileSync(path.join(ROOT, 'audio', 'announcements', 'manifest.json'), 'utf8'));
const stations = man.stations.filter((s) => !only || only.has(s.key));
// every take, approved or waiting, with the page's own fields
const ANN = {};
for (const st of stations) for (const c of st.clips) (ANN[st.key] = ANN[st.key] || { legal: [], sweeper: [] })[c.kind === 'legal' ? 'legal' : 'sweeper'].push({ id: c.id, file: 'src/' + c.file, end: c.voice[1] });
let html = fs.readFileSync(path.join(ROOT, 'dist', 'index.html'), 'utf8');
html = html.replace(/(<script id="announcements" type="application\/json">)[\s\S]*?(<\/script>)/, (m, a, b) => a + JSON.stringify(ANN) + b);
(async () => {
  const browser = await pw.chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--mute-audio'] });
  const ctx = await browser.newContext();
  await ctx.route(/fonts\.(googleapis|gstatic)\.com|archive\.org/, (r) => r.abort());
  await ctx.route('http://nd.test/**', (r) => r.fulfill({ status: 200, contentType: 'text/html', body: html }));
  await ctx.route('http://nd.test/src/**', (r) => r.fulfill({ status: 200, contentType: 'audio/mpeg', body: fs.readFileSync(path.join(ROOT, 'audio', 'announcements', new URL(r.request().url()).pathname.slice(5))) }));
  const page = await ctx.newPage();
  // A station that starts with a later week (6925 and the Jukebox did on 7 Dec) is on the page only from then: if
  // one is missing, the page plays a week on (?debug=1&days=7, the drafted week), and the station comes on the dial
  // at the page's next look, within 15 s.
  const missing = async () => page.evaluate((keys) => keys.filter((k) => !window.SKY.STATIONS.some((x) => x.key === k)), stations.map((s) => s.key));
  await page.goto('http://nd.test/');
  if ((await missing()).length) {
    await page.goto('http://nd.test/?debug=1&days=7');
    for (let i = 0; i < 25 && (await missing()).length; i++) await new Promise((ok) => setTimeout(ok, 1000));
  }
  const gone = await missing();
  if (gone.length) throw new Error('not on the page this week or next: ' + gone.join(', '));
  fs.rmSync(out, { recursive: true, force: true });
  const data = [];
  for (const st of stations) {
    const carts = [];
    for (const c of st.clips) {
      const kind = c.kind === 'legal' ? 'legal' : 'sweeper';
      const r = await page.evaluate(async ([key, kind, id]) => {
        const S = window.SKY.STATIONS.find((x) => x.key === key), clip = window.SKY.ANN[key][kind].find((x) => x.id === id), e = window.SKY.annPrep(S, clip, 10);
        for (let i = 0; i < 100 && !e.ready && !e.failed; i++) await new Promise((ok) => setTimeout(ok, 50));
        if (!e.ready) return { err: 'not ready' };
        const buf = new Uint8Array(await (await fetch(e.url)).arrayBuffer());
        let bin = ''; for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
        return { b64: btoa(bin), used: e.used, chime: e.chime };
      }, [st.key, kind, c.id]);
      if (r.err) throw new Error(st.key + ' ' + c.id + ': ' + r.err);
      const wav = path.join(os.tmpdir(), `aired-${st.key}-${c.id}.wav`), mp3 = path.join(out, st.key, c.id + '.mp3');
      fs.mkdirSync(path.dirname(mp3), { recursive: true });
      fs.writeFileSync(wav, Buffer.from(r.b64, 'base64'));
      execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', wav, '-t', String(Math.min(10, r.used + 0.6)), '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '96k', mp3]);
      fs.unlinkSync(wav);
      carts.push({ id: c.id, kind, text: c.text, ok: !!c.approved, chime: r.chime, len: +r.used.toFixed(2), file: `${st.key}/${c.id}.mp3` });
    }
    data.push({ key: st.key, call: st.call, name: st.name, voice: st.voice, carts });
  }
  await browser.close();
  const tpl = fs.readFileSync(path.join(__dirname, 'templates', 'aired.html'), 'utf8');
  fs.writeFileSync(path.join(out, 'index.html'), tpl.replace('__DATA__', () => JSON.stringify(data).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029')));
  const n = data.reduce((k, s) => k + s.carts.length, 0);
  console.log(n, 'breaks rendered;', data.reduce((k, s) => k + s.carts.filter((x) => x.chime).length, 0), 'with the chime; page in', out);
})().catch((e) => { console.error(e); process.exit(1); });
