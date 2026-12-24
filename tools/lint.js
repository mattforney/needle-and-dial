// SPDX-License-Identifier: MPL-2.0
// Lint (audit T5): ESLint's recommended rules over every JavaScript file in the repository and the page's own script
// (eslint.config.mjs), and Ruff's pyflakes and bugbear rules over the Python (ruff.toml), as the 2 Dec audit ran
// them. Each must be clean: an unused variable fails it too. The page's script is read from the built page
// (python3 tools/build.py first), every inline script that isn't JSON data, and handed to ESLint as page.js.
// And every source file has the license line at its top (LICENSING.md), which a new file is easily left without.
// ESLint comes with npm ci (package.json pins it); Ruff is the version requirements/lint.txt pins, with its hashes:
//
//   python3 -m pip install --require-hashes -r requirements/lint.txt
//   node tools/lint.js            (npm run lint; npm run ci runs it, as CI does)
const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
let fail = 0;
function run(what, cmd, args, input) {
  const r = spawnSync(cmd, args, { cwd: ROOT, input, stdio: [input === undefined ? 'inherit' : 'pipe', 'inherit', 'inherit'], encoding: 'utf8' });
  if (r.error || r.status !== 0) { fail++; console.log(`FAIL  ${what}${r.error ? ': ' + r.error.message : ''}`); } else console.log(`clean ${what}`);
}

const eslint = path.join(ROOT, 'node_modules', '.bin', 'eslint');
if (!fs.existsSync(eslint)) { fail++; console.log('FAIL  ESLint is not installed: npm ci'); } else {
  run('ESLint: the JavaScript files', eslint, ['--max-warnings=0', '.']);
  const page = path.join(ROOT, 'dist', 'index.html');
  if (!fs.existsSync(page)) { fail++; console.log("FAIL  ESLint: the page's script: no dist/index.html (python3 tools/build.py)"); } else {
    const code = [...fs.readFileSync(page, 'utf8').matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter((m) => !/json|src=/.test(m[1])).map((m) => m[2]).join('\n');
    run("ESLint: the page's script", eslint, ['--max-warnings=0', '--stdin', '--stdin-filename', 'page.js'], code);
  }
}

// Ruff: the version CI installs, so a clean run here is a clean run there.
const want = (/^ruff==([\d.]+)/m.exec(fs.readFileSync(path.join(ROOT, 'requirements', 'lint.txt'), 'utf8')) || [])[1];
const have = ((spawnSync('python3', ['-m', 'ruff', '--version'], { encoding: 'utf8' }).stdout || '').match(/ruff ([\d.]+)/) || [])[1];
if (have !== want) { fail++; console.log(`FAIL  Ruff: CI runs ${want}, and this has ${have || 'none'} (python3 -m pip install --require-hashes -r requirements/lint.txt)`); }
else run('Ruff: the Python files', 'python3', ['-m', 'ruff', 'check', '--no-cache', '--quiet', '.']);

// The license line: in a file's first ten lines, under a shebang, a page's doctype and charset, or a part's own name.
const LICENSE = 'SPDX-License-Identifier: MPL-2.0';
const sources = spawnSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', '*.js', '*.mjs', '*.py', '*.sh', '*.html'], { cwd: ROOT, encoding: 'utf8' }).stdout.split('\0')
  .filter((f) => f && fs.existsSync(path.join(ROOT, f)));
const bare = sources.filter((f) => !fs.readFileSync(path.join(ROOT, f), 'utf8').split('\n', 10).join('\n').includes(LICENSE));
if (bare.length) { fail++; console.log(`FAIL  The license line: add "${LICENSE}", as a comment, at the top of ${bare.join(', ')}`); } else console.log(`clean The license line: ${sources.length} source files`);

console.log(fail ? `lint: ${fail} failed` : 'lint: all clean');
process.exitCode = fail ? 1 : 0;
