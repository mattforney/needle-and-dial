// SPDX-License-Identifier: MPL-2.0
// The page's weeks as the page has them once every file is in (audit P5, 8 Dec 2026): each week's file beside the
// page (dist/weeks/), its stations' records from their own files (dist/parts/), put together as the page puts them
// (src/engine.js assembleWeek), for the checks that schedule from the built page. api: the engine's names, from
// require('../src/engine.js') or from the page's own script.
const fs = require('fs');
const path = require('path');

function pageWeeks(htmlPath, api) {
  const dir = path.dirname(htmlPath), html = fs.readFileSync(htmlPath, 'utf8');
  const list = JSON.parse(html.split('<script id="catalog" type="application/json">')[1].split('</script>')[0]);
  if (!Array.isArray(list)) return { list, raw: list, parts: {}, weeks: list };
  const parts = {};
  for (const s of list) for (const src of (s && s.parts) || []) if (!parts[src]) parts[src] = JSON.parse(fs.readFileSync(path.join(dir, src), 'utf8'));
  const raw = list.map((s) => (s && s.src ? JSON.parse(fs.readFileSync(path.join(dir, s.src), 'utf8')) : s));
  return { list, raw, parts, weeks: api.assembleWeek ? raw.map((w) => api.assembleWeek(w, parts)) : raw };
}

module.exports = { pageWeeks };
