// SPDX-License-Identifier: MPL-2.0
// The page's own script as the built page carries it: src/page/*.js joined in their names' order (audit M9, 15 Dec
// 2026), each without its first line (its name and what it holds), and the last newline left to the template's own
// line; and the page template with it written in where it says __PAGE__, as tools/build.py fills it (ndlib.py
// page_source and page_template). For the tools that read the page's code.
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
function source() {
  const dir = path.join(ROOT, 'src', 'page');
  const out = fs.readdirSync(dir).filter((n) => /^\d\d-[a-z-]+\.js$/.test(n)).sort().map((n) => {
    const text = fs.readFileSync(path.join(dir, n), 'utf8');
    if (!text.startsWith(`// src/page/${n}`)) throw new Error(`src/page/${n}: its first line should name it`);
    return text.slice(text.indexOf('\n') + 1);
  }).join('');
  return out.endsWith('\n') ? out.slice(0, -1) : out;
}
function template() {
  const tpl = fs.readFileSync(path.join(ROOT, 'src', 'index.template.html'), 'utf8');
  if (tpl.split('__PAGE__').length !== 2) throw new Error('the template should hold __PAGE__ once');
  return tpl.replace('__PAGE__', () => source());
}
module.exports = { source, template };
