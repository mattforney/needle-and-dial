// A page's weeks' levels, each item's as a list in the order the page reads them in (src/engine.js levelOrder;
// audit P5, 8 Dec 2026), for tools/build.py: the file names are in the week's catalog already, and keyed by them the
// levels were nearly half a week's file. A file the catalog names without levels is 0 in its item's list; an item
// none of whose files has levels, or that the catalog doesn't name, is left out.
//
//   echo '[{"catalog": {...}, "levels": {...}}, ...]' | node tools/pack_levels.js   -> [{item: [...], ...}, ...]
const fs = require('fs');
const { parseCatalog, levelOrder } = require('../src/engine.js');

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

module.exports = { pack };

if (require.main === module) {
  process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0, 'utf8')).map((w) => pack(w.catalog, w.levels || {}))));
}
