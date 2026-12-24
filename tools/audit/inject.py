#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The injection test, part one: a copy of the built site in which every string that comes from outside (the
Archive's titles, names and notes in the page's weeks, dist/weeks/ since audit A3, in each station's records, a file of
their own in dist/parts/ since 8 Dec (#93), and in the Jukebox's weekly records; the announcements' texts) carries
markup that would run if it ever reached the page as HTML. Part two, inject_tour.js, tours that copy.

  python3 tools/audit/inject.py [site folder] [out folder]     (defaults dist/ and /tmp/nd-inject)

Prints how many strings carry the payload, and stops (exit 1) if a file the page lists (a week, a station's part)
carries none: the audit of 14 Dec found the script had skipped the parts since they began, 28% of the strings (T13).
Leaves numbers, dates and the files' own names alone, so the schedule still works.
"""
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
PAY = '"\'><img src=x onerror="window.__xss=(window.__xss||0)+1"><svg onload="window.__xss=(window.__xss||0)+1">'
DISPLAY = {'a', 'al', 'l', 'n', 'c', 'p', 'x', 'v'}  # catalog keys whose strings are shown as they are
count = 0


def field(s):
    global count
    if not re.search(r'[A-Za-z]', s) or re.fullmatch(r'[\d:TZ.+-]+', s):
        return s
    count += 1
    return s + PAY


def walk(x, key=None):
    if isinstance(x, dict):
        return {k: (v if k == 'levels' else walk(v, k)) for k, v in x.items()}
    if isinstance(x, list):
        return [walk(v, key) for v in x]
    if isinstance(x, str):
        if '|' in x:  # an entry: the file's name first, then what is shown about it
            p = x.split('|')
            return '|'.join([p[0]] + [field(f) for f in p[1:]])
        if key in DISPLAY:
            return field(x)
    return x


def ann_walk(x, key=None):
    global count
    if isinstance(x, dict):
        return {k: ann_walk(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [ann_walk(v, key) for v in x]
    if isinstance(x, str) and key in ('bed', 'text'):
        count += 1
        return x + PAY
    return x


def swap(html, script_id, fn):
    a, rest = html.split(f'<script id="{script_id}" type="application/json">', 1)
    blob, b = rest.split('</script>', 1)
    out = json.dumps(fn(json.loads(blob)), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return a + f'<script id="{script_id}" type="application/json">' + out + '</script>' + b


def main():
    src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'dist')
    out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else '/tmp/nd-inject')
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(src, out)
    h = (out / 'index.html').read_text(encoding='utf-8')
    h = swap(h, 'catalog', walk)
    h = swap(h, 'announcements', ann_walk)
    (out / 'index.html').write_text(h, encoding='utf-8')
    # The page's weeks, each a file beside it since audit A3 (the page lists them by name, and the names stay), and
    # each station's records in a week, a file of their own since 8 Dec ({k: station, c: its catalog, lv: levels}).
    per = {}

    def carry(f, fn):
        global count
        before = count
        f.write_text(json.dumps(fn(json.loads(f.read_text(encoding='utf-8'))), ensure_ascii=False), encoding='utf-8')
        per[f.relative_to(out).as_posix()] = count - before
    for f in sorted((out / 'weeks').glob('*.json')) if (out / 'weeks').exists() else []:
        carry(f, walk)
    for f in sorted((out / 'parts').glob('*.json')) if (out / 'parts').exists() else []:
        carry(f, lambda d: dict(d, c=walk(d['c'])))
    for f in sorted((out / 'jukebox').glob('*.json')) if (out / 'jukebox').exists() else []:
        carry(f, lambda d: dict(d, e=[walk(e) for e in d['e']]))
    # Every file the page lists has strings of its own to carry it: one that carries none is one this script skipped.
    blob = h.split('<script id="catalog" type="application/json">', 1)[1].split('</script>', 1)[0]
    listed = list(dict.fromkeys(x for w in json.loads(blob) for x in [w.get('src')] + list(w.get('parts') or []) if x))  # once each: weeks share parts
    none = [x for x in listed if not per.get(x)]
    print(f'{count} strings carry the payload, in {out}: {sum(per.get(x, 0) for x in listed)} in the {len(listed)} files the page lists '
          f'({sum(1 for x in listed if x.startswith("parts/"))} of them stations\' parts), {sum(v for k, v in per.items() if k.startswith("jukebox/"))} in the Jukebox\'s records')
    if none:
        sys.exit(f'inject.py: {len(none)} of the files the page lists carry no payload, so the test would not reach them: {", ".join(none[:8])}')


if __name__ == '__main__':
    main()
