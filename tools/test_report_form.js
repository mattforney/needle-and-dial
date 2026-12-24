// SPDX-License-Identifier: MPL-2.0
// Checks the repository's report form, .github/ISSUE_TEMPLATE/report.yml, against GitHub's form schema as
// documented (GitHub only reports a bad form once it is on the default branch), for anyone with a GitHub account; and
// that the radio's Report link, which writes an email instead (7 Dec 2026: no GitHub account needed), writes it to
// reports@ with the lines tools/test_playback.js reads back (reportFields and reportURL in src/page/15-report.js).
//
//   node tools/test_report_form.js
//
// Needs the yaml dev package (npm install).
const fs = require('fs');
const path = require('path');
const YAML = require('yaml');

const ROOT = path.join(__dirname, '..');
const FORM = '.github/ISSUE_TEMPLATE/report.yml';
const problems = [];
const bad = (m) => problems.push(m);

// ---- the form, against https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema
const doc = YAML.parseDocument(fs.readFileSync(path.join(ROOT, FORM), 'utf8'));
for (const e of doc.errors) bad('YAML: ' + e.message);
const form = doc.toJS() || {};
const TOP = ['name', 'description', 'title', 'labels', 'assignees', 'projects', 'type', 'body'];
const ATTRS = {
  markdown: ['value'],
  input: ['label', 'description', 'placeholder', 'value'],
  textarea: ['label', 'description', 'placeholder', 'value', 'render'],
  dropdown: ['label', 'description', 'multiple', 'options', 'default'],
  checkboxes: ['label', 'description', 'options'],
};
const VALID = { input: ['required', 'min_length'], textarea: ['required', 'min_length'], dropdown: ['required'], checkboxes: ['required'] };
for (const k of Object.keys(form)) if (!TOP.includes(k)) bad(`unknown top-level key "${k}"`);
for (const k of ['name', 'description']) if (typeof form[k] !== 'string' || !form[k].trim()) bad(`"${k}" must be a non-empty string`);
if (!(Array.isArray(form.labels) && form.labels.includes('report'))) bad('the form should label its issues "report"');
const body = Array.isArray(form.body) ? form.body : [];
if (!body.length) bad('"body" must be a list of fields');
if (!body.some((el) => el && el.type !== 'markdown')) bad('the form needs at least one field that is not markdown');
const ids = new Set(), labels = new Set();
body.forEach((el, i) => {
  const at = `body[${i}]${el && el.id ? ' (' + el.id + ')' : ''}`;
  if (!el || !ATTRS[el.type]) return bad(`${at}: unknown type "${el && el.type}"`);
  for (const k of Object.keys(el)) if (!['type', 'id', 'attributes', 'validations'].includes(k)) bad(`${at}: unknown key "${k}"`);
  const a = el.attributes || {};
  for (const k of Object.keys(a)) if (!ATTRS[el.type].includes(k)) bad(`${at}: "${k}" is not an attribute of ${el.type}`);
  if (el.type === 'markdown') {
    if (el.id !== undefined) bad(`${at}: markdown takes no id`);
    if (typeof a.value !== 'string' || !a.value.trim()) bad(`${at}: markdown needs a value`);
    if (el.validations) bad(`${at}: markdown takes no validations`);
    return;
  }
  if (el.id !== undefined) {
    if (typeof el.id !== 'string' || !/^[A-Za-z0-9_-]+$/.test(el.id)) bad(`${at}: an id may use only letters, digits, - and _`);
    if (ids.has(el.id)) bad(`${at}: id used twice`);
    ids.add(el.id);
  }
  if (typeof a.label !== 'string' || !a.label.trim()) bad(`${at}: needs a label`);
  else { if (labels.has(a.label)) bad(`${at}: label used twice`); labels.add(a.label); }
  if (el.type === 'dropdown' || el.type === 'checkboxes') {
    const opts = Array.isArray(a.options) ? a.options.map((o) => (el.type === 'checkboxes' && o ? o.label : o)) : [];
    if (!opts.length) bad(`${at}: needs options`);
    if (opts.some((o) => typeof o !== 'string' || !o.trim())) bad(`${at}: every option needs text`);
    if (new Set(opts).size !== opts.length) bad(`${at}: options must differ`);
    if (a.default !== undefined && (!Number.isInteger(a.default) || a.default < 0 || a.default >= opts.length)) bad(`${at}: default must be an option's index`);
    if (a.default !== undefined && opts.some((o) => /^(none|n\/a)$/i.test(o))) bad(`${at}: with a default, "None" and "n/a" are not allowed as options`);
  }
  for (const [k, v] of Object.entries(el.validations || {})) {
    if (!VALID[el.type].includes(k)) bad(`${at}: "${k}" is not a validation of ${el.type}`);
    else if (k === 'required' && typeof v !== 'boolean') bad(`${at}: required must be true or false`);
    else if (k === 'min_length' && !(Number.isInteger(v) && v >= 0)) bad(`${at}: min_length must be a whole number`);
  }
});
for (const k of ['reason', 'station', 'aired']) { const el = body.find((x) => x && x.id === k); if (!el || !(el.validations && el.validations.required)) bad(`"${k}" should be a required field`); }

// ---- the radio's Report link: an email to reports@, with these lines, in this order
const tpl = require('./page_source').template(); // the page, its script's parts joined (audit M9)
const to = /const REPORT_TO = '([^']+)'/.exec(tpl);
if (!to || to[1] !== 'reports@needleanddial.com') bad('REPORT_TO should be reports@needleanddial.com');
if (!/function reportURL\(\) \{[\s\S]*?'mailto:' \+ REPORT_TO \+ '\?subject=' \+ encodeURIComponent\([\s\S]*?'&body='/.test(tpl)) bad('reportURL should write a mailto: link to REPORT_TO, its subject and body encoded');
const fn = /function reportFields\(\) \{[\s\S]*?\n\}/.exec(tpl);
const LINES = ['Station', 'Playing', 'Recording', 'Time in the recording', 'Aired', 'Just before', 'Site version'];
const said = fn ? [...fn[0].matchAll(/^\s*\['([^']+)', /gm)].map((m) => m[1]) : [];
if (said.join('|') !== LINES.join('|')) bad(`the email's lines are ${said.join(', ') || 'not found'}; tools/test_playback.js reads ${LINES.join(', ')}`);

for (const p of problems) console.log('FAIL  ' + p);
console.log(problems.length ? `${problems.length} problem${problems.length > 1 ? 's' : ''} with the report form or email` : `report form OK: ${ids.size} fields; the Report link's email: ${said.length} lines to ${to[1]}`);
process.exitCode = problems.length ? 1 : 0;
