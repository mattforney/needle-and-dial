// SPDX-License-Identifier: MPL-2.0
// The page's cost in headless Chrome: what it downloads, how soon it is usable, its memory, and the processor it
// takes while it sits there, off and playing, on a desktop at full speed and on a phone-sized screen with the
// processor slowed four times (a phone-class device). Then, at full speed, where idle time goes: style recalcs and
// layouts per 20 s off, scrolled down, playing, and in a background tab, and the animations running.
//
//   node tools/audit/perf.js [site folder] [--profile]      (default dist/; build first with tools/build.py)
//
// --profile adds the functions that spent the most main-thread time in the first 20 s with the radio off.
// What 2 Dec measured: 203 KB transferred; usable in 0.40 s on a desktop and 1.14 s phone-class; 6.9 MB of script
// heap; an idle page restyling 1,241 times in 20 s with the radio off, which P1 brought to 40 in 10 s.
const { DIST, serve, launch, offline, playSomething } = require('./lib');

(async () => {
  const args = process.argv.slice(2), profile = args.includes('--profile'), root = args.find((a) => !a.startsWith('--')) || DIST;
  const site = await serve(root);
  const b = await launch();
  const metrics = async (cdp) => Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((m) => [m.name, m.value]));

  for (const rate of [1, 4]) {
    const ctx = await b.newContext(rate === 4 ? { viewport: { width: 393, height: 852 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true } : { viewport: { width: 1280, height: 900 } });
    await offline(ctx);
    const p = await ctx.newPage(), cdp = await ctx.newCDPSession(p);
    await cdp.send('Network.enable'); await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate }); await cdp.send('Performance.enable');
    let bytes = 0; cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
    const errs = []; p.on('pageerror', (e) => errs.push(e.message.slice(0, 120)));
    await p.goto(site.base, { waitUntil: 'load' }); await p.waitForTimeout(1500);
    const nav = await p.evaluate(() => {
      const n = performance.getEntriesByType('navigation')[0], f = performance.getEntriesByName('first-contentful-paint')[0];
      return { transferKB: Math.round(n.transferSize / 1024), htmlKB: Math.round(n.decodedBodySize / 1024), domContentLoadedMs: Math.round(n.domContentLoadedEventEnd), loadMs: Math.round(n.loadEventEnd), firstPaintMs: f ? Math.round(f.startTime) : null, elements: document.querySelectorAll('*').length };
    });
    const m0 = await metrics(cdp);
    const r = { ...nav, totalKB: Math.round(bytes / 1024), scriptMsToLoad: Math.round(m0.ScriptDuration * 1000), heapMB: +(m0.JSHeapUsedSize / 1048576).toFixed(1) };
    await p.waitForTimeout(20000);
    const m1 = await metrics(cdp);
    r.idleOffCpuPct = +(100 * (m1.TaskDuration - m0.TaskDuration) / 20).toFixed(1);
    await playSomething(p);
    const m2 = await metrics(cdp); await p.waitForTimeout(30000); const m3 = await metrics(cdp);
    r.playingCpuPct = +(100 * (m3.TaskDuration - m2.TaskDuration) / 30).toFixed(1);
    r.heapPlayingMB = +(m3.JSHeapUsedSize / 1048576).toFixed(1); r.listeners = m3.JSEventListeners; r.errors = errs.slice(0, 2);
    console.log(`${rate === 1 ? 'desktop, full speed' : 'phone-class, 4x slower'}: ${JSON.stringify(r)}`);
    await ctx.close();
  }

  // Where idle time goes, at full speed.
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
  await offline(ctx);
  const p = await ctx.newPage(), cdp = await ctx.newCDPSession(p);
  await cdp.send('Performance.enable');
  if (profile) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 500 }); await cdp.send('Profiler.start'); }
  await p.goto(site.base, { waitUntil: 'load' });
  if (profile) {
    await p.waitForTimeout(20000);
    const prof = (await cdp.send('Profiler.stop')).profile, byId = new Map(prof.nodes.map((n) => [n.id, n])), self = new Map();
    prof.samples.forEach((id, i) => { const n = byId.get(id), k = (n.callFrame.functionName || '(anonymous)') + ':' + (n.callFrame.lineNumber + 1); self.set(k, (self.get(k) || 0) + (prof.timeDeltas[i] || 0) / 1000); });
    console.log('most main-thread time, first 20 s off:', [...self].filter(([k]) => !/^\((idle|program|garbage)/.test(k)).sort((a, z) => z[1] - a[1]).slice(0, 12).map(([k, v]) => `${k} ${Math.round(v)} ms`).join(' | '));
  } else await p.waitForTimeout(5000);
  const span = async (label, secs) => {
    const a = await metrics(cdp); await p.waitForTimeout(secs * 1000); const z = await metrics(cdp), d = (k) => Math.round((z[k] - a[k]) * 1000);
    console.log(`${label.padEnd(32)} per ${secs} s: tasks ${d('TaskDuration')} ms, script ${d('ScriptDuration')}, style ${d('RecalcStyleDuration')}, layout ${d('LayoutDuration')}; ${z.RecalcStyleCount - a.RecalcStyleCount} style recalcs, ${z.LayoutCount - a.LayoutCount} layouts`);
  };
  const animations = () => p.evaluate(() => document.getAnimations().map((a) => `${a.animationName || a.transitionProperty || 'animation'} on ${a.effect && a.effect.target ? a.effect.target.id || a.effect.target.className : '?'}`).slice(0, 10));
  await span('radio off, page at the top', 20);
  console.log('  animations running:', (await animations()).join('; ') || 'none');
  await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await span('radio off, scrolled to the foot', 20);
  await p.evaluate(() => window.scrollTo(0, 0)); await playSomething(p); await span('radio on, playing', 20);
  console.log('  animations running:', (await animations()).join('; ') || 'none');
  const other = await ctx.newPage(); await other.goto('about:blank'); await other.bringToFront(); await span('playing, tab in the background', 20);
  await b.close(); site.close();
})().catch((e) => { console.error(e); process.exit(1); });
