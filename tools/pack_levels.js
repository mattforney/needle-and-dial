// SPDX-License-Identifier: MPL-2.0
// A page's weeks' levels, each item's as a list in the order the page reads them in (src/engine.js levelOrder;
// audit P5, 8 Dec 2026), for tools/build.py: the file names are in the week's catalog already, and keyed by them the
// levels were nearly half a week's file. A file the catalog names without levels is 0 in its item's list; an item
// none of whose files has levels, or that the catalog doesn't name, is left out.
//
//   echo '[{"catalog": {...}, "levels": {...}}, ...]' | node tools/pack_levels.js   -> [{item: [...], ...}, ...]
//   echo '{"split": [{"catalog": {...}, "levels": {...}}, ...]}' | node tools/pack_levels.js   -> [{core, parts}, ...]
const fs = require('fs');
const { parseCatalog, levelOrder, packPart, PART_KEYS } = require('../src/engine.js');

function pack(catalog, levels) {
  const out = {};
  for (const [id, files] of [...levelOrder(parseCatalog(catalog))].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))) {
    const L = levels[id];
    if (!L || typeof L !== 'object' || Array.isArray(L)) continue;
    const list = new Array(files.size).fill(0);
    for (const [f, i] of files) if (Array.isArray(L[f])) list[i] = L[f];
    if (list.some((v) => v)) out[id] = list;
  }
  return out;
}

// A week split for the page (tools/build.py parts_out; audit P5, 8 Dec 2026): the catalog's shared lists with their
// levels packed against them, and each station's part (src/engine.js PART_KEYS) with its levels packed against it
// read alone (packPart), the same reading the page unpacks with.
function split(catalog, levels) {
  const core = Object.fromEntries(Object.entries(catalog).filter(([k]) => !PART_KEYS.includes(k)));
  return { core: { catalog: core, levels: packPart('', core, levels) }, parts: PART_KEYS.filter((k) => catalog[k]).map((k) => ({ k, c: catalog[k], lv: packPart(k, catalog[k], levels) })) };
}

module.exports = { pack, split };

if (require.main === module) {
  const q = JSON.parse(fs.readFileSync(0, 'utf8'));
  process.stdout.write(JSON.stringify(q.split ? q.split.map((w) => split(w.catalog, w.levels || {})) : q.map((w) => pack(w.catalog, w.levels || {}))));
}
