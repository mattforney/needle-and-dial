# SPDX-License-Identifier: MPL-2.0
"""What tools/build.py writes into the page's script elements (audit S5): python3 tools/test_page_data.py

Every string the build writes in, an Archive title say, comes out with no '<' in it and reads back as it went in;
the template is filled in one pass, so text written in is never taken for a placeholder; and the real template,
filled with a catalog whose titles hold the sequences that once could swallow the page ('<!--' then '<script'),
keeps its script elements as the template has them. tools/test_engine.js checks the built page the same way.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ndlib  # noqa: E402

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL', what)


NASTY = ['<!--<script>', '</script><script>window.__ran = 1</script>', '</SCRIPT >', '<!-- -->', 'a\u2028b\u2029c',
         '"quoted" & back\\slash', 'reads __DEBUG__ __PREVIEW__ __BUILD__', "$& $1 $'"]
for x in NASTY:
    out = ndlib.script_json({'t': x, 'list': [x]})
    check('<' not in out and '\u2028' not in out and '\u2029' not in out, f'script_json leaves a < or a line separator in {x!r}: {out}')
    check(json.loads(out) == {'t': x, 'list': [x]}, f'script_json: {x!r} does not read back')

# A week's levels, split for the page (tools/build.py crates_out): the Jukebox's records take theirs to the crate's
# file, and one another station names too keeps its levels in the week as well (audit A9, 8 Dec 2026). In the week of
# 14 Dec the Jukebox's 1904-05 records hold "O come all ye faithful", which the Gramophone plays at Christmas.
lv = {'rec': {'f.mp3': [5.5, 0, 132.3]}, 'side': {'g.mp3': [1, 0, 10]}, 'otr': {'h.mp3': [2, 0, 20]}}
cat = {'jukebox': {'k': 'jukebox', 'y': 1905, 'e': ['rec|f.mp3|132|O come all ye faithful', 'side|g.mp3|10|A side']},
       'holiday': {'gramophone': {'e': ['rec|f.mp3|132|1905|O come all ye faithful']}}, 'whodunit': {'s': [{'i': 'otr', 'e': ['h.mp3|20|An episode']}]}}
crate, week = ndlib.crate_levels(lv, {'rec', 'side'}, cat)
check(crate == {'rec': lv['rec'], 'side': lv['side']}, f'the crate keeps its records\' levels: {crate}')
check(week == {'rec': lv['rec'], 'otr': lv['otr']}, f'the week keeps the levels of a record another station names, and the rest: {week}')

# The page's own script in parts (audit M9): each part names itself on its first line, which the join leaves out; the
# parts join in their names' order where the template says __PAGE__, the last line's newline the template's own, so
# the page closes its script on the line after the last part's; and the tools' joiner (tools/page_source.js) agrees.
import subprocess  # noqa: E402
parts = sorted(p for p in (ndlib.ROOT / 'src' / 'page').glob('*.js'))
texts = [p.read_text(encoding='utf-8') for p in parts]
check(len(parts) >= 10 and all(re.fullmatch(r'\d\d-[a-z-]+\.js', p.name) for p in parts), f'src/page/: parts named NN-name.js: {[p.name for p in parts]}')
check(all(t.startswith(f'// src/page/{p.name}, part of the page') and t.endswith('\n') for p, t in zip(parts, texts, strict=True)), 'each part names itself on its first line and ends its last')
joined = ndlib.page_source()
check(joined == ''.join(t.split('\n', 1)[1] for t in texts)[:-1], 'the parts join in their names\' order, each without its first line, the last newline left out')
full = ndlib.page_template()
check('__PAGE__' not in full and full.count(joined) == 1 and full.split(joined)[1].startswith('\n})();\n</script>'), 'the template takes the joined script once, and closes it on the next line')
js = subprocess.run(['node', '-e', "process.stdout.write(require('./tools/page_source.js').source())"], cwd=ndlib.ROOT, capture_output=True, text=True, check=True).stdout
check(js == joined, 'tools/page_source.js joins the parts as ndlib.page_source does')

# The real template, filled with a catalog, announcements and a preview note that hold each of the strings above.
tpl = ndlib.page_template()  # its own script's parts joined in (audit M9)
catalog = [{'from': '2026-11-30', 'catalog': {'gramophone': {'k': 'gramophone', 'e': [f'item{i}|f.mp3|180|1923|{x}|{x}' for i, x in enumerate(NASTY)]}}}]
note = {'note': ' '.join(NASTY)}
values = {'__HEAD__': ndlib.head_tags(False), '__ENGINE__': '/* the engine */', '__CATALOG__': ndlib.script_json(catalog), '__ANNOUNCE__': ndlib.script_json({'gramophone': {'id': [{'text': x} for x in NASTY]}}),
          '__RIGHTS__': ndlib.script_json({'licences': {}, 'items': {}}), '__BUILD__': 'abc1234 2026-12-03 20:00Z', '__DEBUG__': 'false', '__PREVIEW__': ndlib.script_json(note)}
page = ndlib.fill_page(tpl, values)
opens = lambda h: len(re.findall(r'<script\b', h, re.I))  # noqa: E731
check(opens(page) == opens(tpl), f'the filled page has {opens(page)} script elements; the template, {opens(tpl)}')
for m in re.finditer(r'<script\b([^>]*)>(.*?)</script', page, re.S | re.I):
    check(not re.search(r'<!--|<script', m.group(2), re.I), f'a script element ({m.group(1).strip() or "the page script"}) holds <!-- or <script')
block = lambda name: page.split(f'<script id="{name}" type="application/json">')[1].split('</script>')[0]  # noqa: E731
check(json.loads(block('catalog')) == catalog, 'the catalog does not read back from the page as it went in')
check(json.loads(block('announcements'))['gramophone']['id'][1]['text'] == NASTY[1], 'the announcements do not read back')
check(json.loads(page.split('const PREVIEW = ')[1].split('; // the preview')[0]) == note, 'the preview note does not read back')
check("const BUILD = 'abc1234 2026-12-03 20:00Z';" in page and 'const DEBUG_PAGE = false;' in page, 'the build and debug values are not where the template has them')
check(not re.search(r'__[A-Z]+__', page.replace('reads __DEBUG__ __PREVIEW__ __BUILD__', '')), 'a placeholder left in the page')
# The head's address tags (audit C5): whole addresses from src/site.json, and noindex on a page that isn't listed.
listed, unlisted = ndlib.head_tags(True), ndlib.head_tags(False)
url = ndlib.SITE['url']
check(f'<link rel="canonical" href="{url}">' in listed and f'<meta property="og:image" content="{url}icons/og.png">' in listed and url.startswith('https://') and url.endswith('/'),
      'canonical and og:image are whole addresses from src/site.json')
check('noindex' not in listed and unlisted.startswith('<meta name="robots" content="noindex">') and unlisted.endswith(listed), 'noindex on an unlisted page, and only there')
check(page.count('<meta name="robots"') == 1 and page.index('<meta name="robots"') < page.index('</head>') and page.index('og:image" content') < page.index('og:image:width'),
      'the tags in the head, og:image before its width')

# The content policy (audit S4): the page's own script and style by hash, data blocks left out (they never run),
# right after the charset, nothing unsafe.
import base64, hashlib  # noqa: E401,E402
mini = '<!DOCTYPE html>\n<html><head>\n<meta charset="utf-8">\n<style>b{color:red}</style></head><body><script type="application/json">{"a":"<"}</script><script>var x = 1;</script></body></html>'
out = ndlib.with_policy(mini)
pol = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', out)
h = lambda t: "'sha256-%s'" % base64.b64encode(hashlib.sha256(t.encode()).digest()).decode()  # noqa: E731
check(pol and out.index(pol.group(0)) == out.index('<meta charset="utf-8">') + len('<meta charset="utf-8">\n'), 'the policy right after the charset')
check(pol and f"script-src {h('var x = 1;')};" in pol.group(1) and f"style-src {h('b{color:red}')};" in pol.group(1), f'the hashes of the script and the style: {pol and pol.group(1)}')
check(pol and "default-src 'none'" in pol.group(1) and 'unsafe' not in pol.group(1) and 'data:' not in pol.group(1), 'nothing by default, nothing unsafe')

# fill_page wants every placeholder, each once in the template
for wrong in (dict(values, __EXTRA__='x'), {k: v for k, v in values.items() if k != '__RIGHTS__'}):
    try:
        ndlib.fill_page(tpl, wrong)
        check(False, 'fill_page took the wrong set of values')
    except AssertionError:
        pass
try:
    ndlib.fill_page(tpl.replace('__RIGHTS__', ''), values)
    check(False, 'fill_page took a template with a placeholder missing')
except AssertionError:
    pass

# The stations as src/stations.json lists them are the order the page lists them in where it doesn't sort them itself
# (the Radio Log's station list, the credits): band by band, AM, FM then shortwave, as the dial and the guide have
# them, and each band by frequency. On 7 Dec 2026 the Radio Log had 6925 between two FM stations.
BANDS = ('AM', 'FM', 'SW')
listed = [(BANDS.index(s['band']), s['f']) for s in json.loads((ndlib.ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))['stations']]
check(listed == sorted(listed), 'src/stations.json lists its stations out of band order (AM, FM, shortwave, each by frequency)')

# The built page names each week's draft by its snapshot file (snap), the hash tools/site_check.py compares with main's
# so that a week drafted again reads as unpublished until the page carries that draft (audit O11, 14 Dec 2026).
built = ndlib.ROOT / 'dist' / 'index.html'
if built.exists():
    weeks = json.loads(built.read_text(encoding='utf-8').split('<script id="catalog" type="application/json">', 1)[1].split('</script>', 1)[0])
    files = {p.stem: p for p in ndlib.SNAPSHOTS.glob('*.json')}
    for w in weeks:
        if w['from'] in files:
            check(w.get('snap') == ndlib.snapshot_hash(files[w['from']].read_bytes()), f'the page names the draft of the week from {w["from"]} as {w.get("snap")}, not its snapshot\'s')
    check(any(w['from'] in files for w in weeks) or not files, 'the page carries none of the snapshots')

print(f'{len(fails)} failures' if fails else 'page data: all checks passed')
sys.exit(1 if fails else 0)
