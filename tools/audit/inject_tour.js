// SPDX-License-Identifier: MPL-2.0
// The injection test, part two: tours the copy inject.py made (every outside string carrying markup) and checks
// that none of it became an element or ran. The tour: the page loading, the radio on, every preset on every band,
// seeking through AM, every day of the Radio Log and each station's own list, with the folds opened.
//
//   node tools/audit/inject_tour.js [copy folder] [ISO time]      (defaults /tmp/nd-inject and now)
//
// Give a time to see another week, such as Christmas week: 2026-12-24T20:00:00Z (the page takes it from ?at=, up to
// 60 days away). Prints a summary; exits 1 if any markup ran, became an element, or reached a link's address.
const { serve, launch, offline } = require('./lib');

(async () => {
  const root = process.argv[2] || '/tmp/nd-inject', at = process.argv[3] || '';
  const site = await serve(root);
  const b = await launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
  await offline(ctx);
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', (e) => errs.push(e.message.slice(0, 160)));
  const total = { ran: 0, elements: 0, shownAsText: 0, steps: 0 };
  const step = async (where) => {
    const r = await p.evaluate(() => {
      const bad = [...document.querySelectorAll('img[src="x"], svg[onload], [onerror], [onload]')];
      return { ran: window.__xss || 0, elements: bad.length, first: bad.slice(0, 3).map((e) => e.parentElement ? e.parentElement.tagName + '.' + e.parentElement.className : e.tagName), shownAsText: (document.body.innerText.match(/<img src=x/g) || []).length };
    });
    if (r.ran || r.elements) console.log('INJECTED at', where, JSON.stringify(r));
    total.ran = Math.max(total.ran, r.ran); total.elements += r.elements; total.shownAsText = Math.max(total.shownAsText, r.shownAsText); total.steps++;
  };
  const unfold = async () => { for (let g = 0; g < 4; g++) { const f = await p.$('#rlBody button:text-matches("^Show")'); if (!f) break; try { await f.click({ timeout: 800 }); } catch (e) { break; } } };
  await p.goto(site.base + 'index.html?debug=1' + (at ? '&at=' + encodeURIComponent(at) : ''));
  await p.waitForTimeout(2500); await step('load');
  await p.click('#power'); await p.waitForTimeout(1500); await step('power');
  let stations = 0;
  for (const band of ['#bAM', '#bFM', '#bSW']) {
    await p.click(band); await p.waitForTimeout(400);
    const n = await p.$$eval('#presets button', (bs) => bs.length);
    for (let i = 0; i < n; i++) {
      const k = (await p.$$('#presets button'))[i];
      if (/Empty/.test(await k.textContent())) continue;
      await k.click(); await p.waitForTimeout(1700); stations++;
      await step(`${band} preset ${i + 1}`);
    }
  }
  await p.click('#bAM');
  for (let i = 0; i < 9; i++) { await p.click('#seekUp'); await p.waitForTimeout(1500); await step('seek AM ' + i); }
  const days = await p.$$eval('#rlDays button', (bs) => bs.length);
  for (let d = 0; d < days; d++) { await (await p.$$('#rlDays button'))[d].click(); await p.waitForTimeout(500); await unfold(); await p.waitForTimeout(300); await step('Radio Log day ' + d); }
  for (const v of await p.$$eval('#rlStation option', (os) => os.map((o) => o.value))) {
    await p.selectOption('#rlStation', v); await p.waitForTimeout(500); await unfold(); await step('Radio Log station ' + (v || 'all'));
  }
  const links = await p.$$eval('a[href]', (as) => as.map((a) => a.getAttribute('href')).filter((h) => /[<>"]/.test(h)).length);
  console.log(JSON.stringify({ at: at || 'now', stations, steps: total.steps, markupRan: total.ran, injectedElements: total.elements, payloadShownAsText: total.shownAsText, linksWithRawMarkup: links, pageErrors: errs.slice(0, 3) }, null, 1));
  await b.close(); site.close();
  process.exitCode = total.ran || total.elements || links ? 1 : 0;
})().catch((e) => { console.error(e); process.exit(1); });
