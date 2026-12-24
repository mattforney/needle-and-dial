// SPDX-License-Identifier: MPL-2.0
// The schedule engine: each station's week, the same for every listener, built from the week's catalog snapshot.
// Its parts, by concern, are src/engine/*.js (audit M7, 8 Dec 2026), joined in their names' order into one script:
// the page carries them so joined (tools/build.py, with ndlib.engine_source), and the tools load them so, here, with
// require('../src/engine.js') (audit M2, 3 Dec 2026). The parts are one script, as in the page, their names shared:
// a name one part defines, the others use. ESLint reads them joined, in the built page's script (tools/lint.js).
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const DIR = path.join(__dirname, 'engine');
const SOURCE = fs.readdirSync(DIR).filter((n) => /^\d\d-[a-z-]+\.js$/.test(n)).sort().map((n) => fs.readFileSync(path.join(DIR, n), 'utf8')).join('');
vm.runInThisContext(`(function (require, module) {\n${SOURCE}\n})`, { filename: path.join(DIR, 'joined.js') })(require, module);
Object.defineProperty(module.exports, 'SOURCE', { value: SOURCE }); // the joined script, as the page carries it
