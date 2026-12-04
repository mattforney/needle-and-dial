#!/usr/bin/env python3
"""The injection test, part one: a copy of the built site in which every string that comes from outside (the
Archive's titles, names and notes in the page's weeks, dist/weeks/ since audit A3, and in the Jukebox's weekly
records; the announcements' texts) carries markup that would run if it ever reached the page as HTML. Part two,
inject_tour.js, tours that copy.

  python3 tools/audit/inject.py [site folder] [out folder]     (defaults dist/ and /tmp/nd-inject)

Prints how many strings carry the payload. Leaves numbers, dates and the files' own names alone, so the schedule
still works.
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
    # The page's weeks, each a file beside it since audit A3 (the page lists them by name, and the names stay).
    for f in sorted((out / 'weeks').glob('*.json')) if (out / 'weeks').exists() else []:
        f.write_text(json.dumps(walk(json.loads(f.read_text(encoding='utf-8'))), ensure_ascii=False), encoding='utf-8')
    for f in sorted((out / 'jukebox').glob('*.json')) if (out / 'jukebox').exists() else []:
        d = json.loads(f.read_text(encoding='utf-8'))
        d['e'] = [walk(e) for e in d['e']]
        f.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    print(f'{count} strings carry the payload, in {out}')


if __name__ == '__main__':
    main()
