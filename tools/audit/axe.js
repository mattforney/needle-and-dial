// SPDX-License-Identifier: MPL-2.0
// axe-core over the built page, in full: every WCAG 2.2 A and AA rule and the best practices, on a desktop
// (1280 by 900) and a phone (393 by 852), light and dark, with the radio off and then playing. Gate C runs the same
// rules in CI and fails on any violation; this lists everything, what axe left for a person to judge ("needs
// review") included, with examples, for the audit.
//
//   node tools/audit/axe.js [site folder]      (default dist/; build first with tools/build.py)
//
// Exits 1 if any rule is violated.
const fs = require('fs');
const path = require('path');
const { DIST, serve, launch, offline, playSomething } = require('./lib');

const AXE = fs.readFileSync(path.join(path.dirname(require.resolve('axe-core/package.json')), 'axe.min.js'), 'utf8');
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];

(async () => {
  const site = await serve(process.argv[2] || DIST);
  const b = await launch();
  const all = new Map();
  let failed = 0;
  for (const [w, h, device] of [[1280, 900, 'desktop'], [393, 852, 'phone']]) {
    for (const scheme of ['light', 'dark']) {
      const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: scheme, ...(device === 'phone' ? { isMobile: true, hasTouch: true } : {}) });
      await offline(ctx);
      const p = await ctx.newPage();
      await p.goto(site.base, { waitUntil: 'load' }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1200);
      await p.evaluate(AXE); // as the test's own code: the page's content policy (audit S4) refuses a script added to it
      for (const state of ['off', 'playing']) {
        if (state === 'playing') await playSomething(p);
        const r = await p.evaluate(async (tags) => {
          const r = await window.axe.run(document, { runOnly: { type: 'tag', values: tags } });
          const ex = (v) => v.nodes.slice(0, 3).map((n) => n.target.join(' ') + ' :: ' + (n.failureSummary || '').split('\n').slice(1, 2).join('').trim());
          return { v: r.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, n: v.nodes.length, ex: ex(v) })), passes: r.passes.length, incomplete: r.incomplete.map((v) => `${v.id}:${v.nodes.length}`) };
        }, TAGS);
        for (const v of r.v) {
          const e = all.get(v.id) || { impact: v.impact, help: v.help, where: [], ex: v.ex };
          e.where.push(`${device}/${scheme}/${state}:${v.n}`); all.set(v.id, e);
        }
        failed += r.v.length;
        console.log(`${device} ${scheme} ${state}: ${r.v.length} rules violated, ${r.passes} passed; needs review: ${r.incomplete.join(', ') || 'none'}`);
      }
      await ctx.close();
    }
  }
  for (const [id, e] of all) console.log(`\n${id} [${e.impact}] ${e.help}\n   where: ${e.where.join(' ')}\n   e.g. ${e.ex.join('\n        ')}`);
  console.log(failed ? `\n${all.size} rules violated` : '\nno rule violated');
  await b.close(); site.close();
  process.exitCode = failed ? 1 : 0;
})().catch((e) => { console.error(e); process.exit(1); });
