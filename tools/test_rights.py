#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Licences and credits (tools/rights.py, audit C3): offline checks.

  python3 tools/test_rights.py      # after python3 tools/build.py

1. A Creative Commons licence URL, in each form the Archive gives one, names the licence and links its deed; CC0, a
   public-domain mark and anything else name none.
2. A credit is the creator as one short line, without an e-mail address or the brackets one leaves.
3. The items the tool looks up include every one the page plays this week (tools/archive_check.js reads those).
4. catalog/rights.json is well formed, and lists only items a catalog names.
5. The built page carries every listed item and licence.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rights  # noqa: E402

problems = []


def expect(what, got, want):
    if got != want:
        problems.append(f'{what}: got {got!r}, expected {want!r}')


# 1. Licence URLs
for url, want in [
    ('http://creativecommons.org/licenses/by-nc-sa/3.0/', ('by-nc-sa/3.0', 'CC BY-NC-SA 3.0')),
    ('https://creativecommons.org/licenses/by-nd/4.0/', ('by-nd/4.0', 'CC BY-ND 4.0')),
    ('http://creativecommons.org/licenses/by-nc-sa/3.0/us/', ('by-nc-sa/3.0/us', 'CC BY-NC-SA 3.0 US')),
    ('http://creativecommons.org/licenses/by-nc/3.0/deed.en_US', ('by-nc/3.0', 'CC BY-NC 3.0')),
    ('HTTP://CreativeCommons.org/licenses/by/2.5/', ('by/2.5', 'CC BY 2.5')),
    ('http://creativecommons.org/licenses/sampling+/1.0/', ('sampling+/1.0', 'CC Sampling Plus 1.0')),
]:
    L = rights.licence(url)
    expect(url, L and L[:2], want)
    if L: expect(url + ' links its deed', L[2], f'https://creativecommons.org/licenses/{want[0]}/')
for url, kind in [('http://creativecommons.org/publicdomain/zero/1.0/', 'cc0'), ('https://creativecommons.org/publicdomain/mark/1.0/', 'public domain mark'),
                  ('http://creativecommons.org/licenses/publicdomain/', 'public domain dedication'),
                  ('', 'no licence stated'), ('https://www.gnu.org/licenses/gpl-3.0.html', 'other licence')]:
    expect(url or '(none)', rights.licence(url), None)
    expect('kind of ' + (url or '(none)'), rights.kind_of(url), kind)

# 2. Credits (the addresses are put together here, so no committed file holds one: tools/test_privacy.py)
AT = '@'
for creator, want in [('SWLing.com', 'SWLing.com'), (['Kracker Radio', 'DJ Wheels'], 'Kracker Radio, DJ Wheels'), (f'Joe Taper (joe.taper{AT}example.com)', 'Joe Taper'),
                      ('<b>Radio</b> Azteca', 'Radio Azteca'), ('Band (live)', 'Band (live)'), (None, ''), (f'someone{AT}example.org', ''), ('x' * 100, 'x' * 77 + '…')]:
    expect(f'credit({creator!r})', rights.credit(creator), want)

# 3. Every item the page plays this week is looked up
names = rights.catalog_items()
if not os.path.exists(os.path.join(ROOT, 'dist', 'catalog.json')):
    problems.append('no dist/catalog.json: run python3 tools/build.py first')
else:
    js = "const {loadCatalog}=require('./tools/archive_check.js'); console.log(JSON.stringify([...new Set(loadCatalog().map((x) => x.id))]));"
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True, cwd=ROOT)
    if out.returncode:
        problems.append('archive_check.js loadCatalog: ' + out.stderr.strip()[:300])
    else:
        played = set(json.loads(out.stdout.strip().splitlines()[-1]))
        missed = sorted(played - names)
        if missed: problems.append(f'{len(missed)} item(s) the page plays this week that rights.py would not look up: {missed[:5]}')
        print(f'rights.py looks up {len(names)} items; the page plays {len(played)} this week, all of them among those')

# 4 and 5. The file, and the page
path = os.path.join(ROOT, 'catalog', 'rights.json')
if not os.path.exists(path):
    problems.append('no catalog/rights.json: run tools/rights.py where the Archive can be reached (rights.yml)')
else:
    d, bad = rights.check(path)
    problems += bad
    page = os.path.join(ROOT, 'dist', 'index.html')
    if os.path.exists(page):
        m = re.search(r'<script id="rights" type="application/json">(.*?)</script>', open(page, encoding='utf-8').read(), re.S)
        got = json.loads(m.group(1)) if m else {}
        expect('the page carries rights.json', got, {'licences': d['licences'], 'items': d['items']})
    print('rights.json:', ', '.join(f'{k} {v}' for k, v in d['counts'].items()), f'| {len(d["items"])} items with a licence on their cards')

for p in problems: print('FAIL:', p)
print('ok' if not problems else f'{len(problems)} problem(s)')
sys.exit(1 if problems else 0)
