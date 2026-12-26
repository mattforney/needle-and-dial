#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The site's pages beside the radio (tools/site_pages.py): offline checks.

  python3 tools/test_site_pages.py      # after python3 tools/build.py

1. Each page is there, with one content policy that lets in only its own style block and fonts and pictures from the
   site, and no script but Updates' own few lines, each by hash.
2. Each page's navigation names the four pages and marks its own; every link to a page of the site, or to a place on
   one, finds it; a page the site doesn't list asks not to be indexed, and so does a branch preview's copy. So does
   every other page the build writes (a preview's radio, its listening page), and none takes a style, a script or a
   font from another site.
3. About lists every station on the dial, and one from the week before its first, with its date; its newscasts are among
   what's synthetic from then too. It links the code and its license, which the radio's page names at its top. Updates
   has every entry, once: what's coming soonest first, then the rest newest first.
4. Credits links every upload a station on About's list plays (the Jukebox's by their collection) and every jingle's bed,
   and where an upload carries a Creative Commons license the license follows it. A talk station's line names each of its
   shows that has a host, by the host or by name; one without has where it's from in the station's list.
5. What doesn't air adds up, and no page names a recording that's held: neither its identifier nor its file.
"""
import base64
import hashlib
import json
import pathlib
import re
import sys
from html.parser import HTMLParser

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ndlib import ROOT, SITE, TABLE, date_week, now, on_dial, week_index  # noqa: E402
from site_pages import ARCHIVE, PAGES, about as about_page, credits as credits_page, uploads  # noqa: E402

DIST = ROOT / 'dist'
problems = []


def check(ok, what):
    if not ok:
        problems.append(what)


class Page(HTMLParser):
    """A page's links, ids, policy, style and scripts, and whether its tags close as they open."""
    VOID = {'meta', 'link', 'br', 'img', 'hr', 'input', 'source', 'wbr'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.ids, self.metas, self.stack, self.bad, self.current = [], set(), [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        if tag == 'a' and 'href' in a:
            self.links.append(a['href'])
            if a.get('aria-current') == 'page':
                self.current.append(a['href'])
        if tag == 'meta':
            self.metas.append(a)
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.bad.append(tag)
        else:
            self.stack.pop()


def parse(text):
    p = Page()
    p.feed(text)
    p.close()
    return p


def sha(x):
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(x.encode('utf-8')).digest()).decode()


index = parse((DIST / 'index.html').read_text(encoding='utf-8'))
texts = {}
for name, _title in PAGES:
    path = DIST / name
    if not path.exists():
        problems.append(f'{name}: not built')
        continue
    text = texts[name] = path.read_text(encoding='utf-8')
    p = parse(text)
    # 1. The policy
    check(not p.bad and not p.stack, f'{name}: tags that don\'t close as they open ({p.bad[:3] or p.stack[:3]})')
    csp = [m['content'] for m in p.metas if m.get('http-equiv') == 'Content-Security-Policy']
    check(len(csp) == 1, f'{name}: {len(csp)} content policies')
    if csp:
        rules = dict((r.split(' ', 1) + [''])[:2] for r in csp[0].split('; '))
        check(rules.get('default-src') == "'none'", f'{name}: default-src is {rules.get("default-src")!r}')
        check('unsafe' not in csp[0], f'{name}: an unsafe source in its policy')
        styles = re.findall(r'<style>(.*?)</style>', text, re.S)
        check(len(styles) == 1 and rules.get('style-src') == sha(styles[0]), f'{name}: its style block and its policy disagree')
        scripts = re.findall(r'<script>(.*?)</script>', text, re.S)
        check(len(re.findall(r'<script', text)) == len(scripts), f'{name}: a script that isn\'t inline')
        want = ' '.join(sha(s) for s in scripts) if scripts else "'none'"
        check(rules.get('script-src') == want, f'{name}: script-src {rules.get("script-src")!r}, its scripts {want!r}')
        check(bool(scripts) == (name == 'updates.html'), f'{name}: {len(scripts)} scripts')
        check(rules.get('font-src') == "'self'" and rules.get('img-src') == "'self'", f'{name}: fonts or pictures from elsewhere')
    # 2. Navigation and links
    check(p.current == [name], f'{name}: marks {p.current} as the page it is')
    for f, _ in PAGES:
        check(f in p.links, f'{name}: no link to {f}')
    for href in p.links:
        if re.match(r'https?:', href):
            continue
        if href.startswith('mailto:'):
            check(href[7:] in {'info@needleanddial.com', 'reports@needleanddial.com', 'takedown@needleanddial.com'}, f'{name}: mail to an address that isn\'t the site\'s: {href[7:10]}…')
            continue
        page_, _, frag = href.partition('#')
        target = index if page_ in ('./', 'index.html') else p if page_ == '' else None
        if page_ not in ('', './', 'index.html'):
            check((DIST / page_).exists(), f'{name}: a link to {href}, which isn\'t built')
        if frag and target is not None:
            check(frag in target.ids, f'{name}: a link to {href}, which has no #{frag}')
    robots = [m.get('content') for m in p.metas if m.get('name') == 'robots']
    check(robots == ([] if SITE['listed'] else ['noindex']), f'{name}: robots {robots}, listed {SITE["listed"]}')

# Every page of the build, those only a preview publishes too (audit C10: its listening page asked for a font from
# Google, and had no noindex).
for path in sorted(DIST.rglob('*.html')):
    name, text = path.relative_to(DIST).as_posix(), path.read_text(encoding='utf-8')
    listed = SITE['listed'] and name in {'index.html', *(f for f, _ in PAGES)}
    check(('<meta name="robots" content="noindex">' in text) != listed, f'{name}: {"asks not to be indexed" if listed else "no noindex"}')
    away = re.findall(r'<(?:link(?=[^>]*rel="(?:stylesheet|preload|preconnect|modulepreload)")|script|img|iframe)[^>]*(?:href|src)="(?:https?:)?//([^/"]+)', text)
    away += re.findall(r'@import[^;]*?//([^/"\')]+)', text)
    check(not away, f'{name}: takes something from {sorted(set(away))}')

# The radio links the four pages.
for f, _ in PAGES:
    check(f in index.links, f'index.html: no link to {f}')

# Every page asks for the Archive, in its footer: a link to its donate page.
for name, text in [('index.html', (DIST / 'index.html').read_text(encoding='utf-8')), *texts.items()]:
    footer = re.search(r'<footer.*?</footer>', text, re.S)
    check(footer and 'href="https://archive.org/donate"' in footer.group(0), f'{name}: no link in its footer to the Archive\'s donate page')

# 3. About and Updates
about, week = texts.get('about.html', ''), week_index(now())
on = {s['key'] for s in TABLE['stations'] if on_dial(s, week + 1)}
for s in TABLE['stations']:
    row = f'>{s["call"]} · ' in about
    check(row == (s['key'] in on), f"about.html: {'a' if row else 'no'} row for {s['call']}, {'on' if s['key'] in on else 'not on'} the dial by next week")
# A station with a first week of its own (src/stations.json, start) comes onto the pages the week before it, with its date
# (audit C9), and its newscasts, if it has any, with it.
for s in TABLE['stations']:
    for n in (2, 1, 0) if s.get('start') else ():  # weeks before its first
        k = date_week(s['start']) - n
        a, c = about_page(k, 1926, 1926), credits_page(k, 1926)
        row = re.search(rf'<tr><td class="call">{re.escape(s["call"])} · .*?</tr>', a)
        check(bool(row) == (f'<h2 id="{s["key"]}"' in c) == (n < 2), f"{s['call']}, {n} weeks before its first: on About or Credits too soon, or not in time")
        check(bool(row and '(from ' in row[0]) == ('On the air from ' in c) == (n == 1), f"{s['call']}, {n} weeks before its first: its date missing, or still there")
        if s.get('news'):
            named = bool(re.search(rf"{s['call']}'s (and [A-Z]+'s )?newscasts", a))
            check(named == ('id="sounders"' in c) == (n < 2), f"{s['call']}, {n} weeks before its first: its newscasts there too soon, or not in time")
# Where the code is, and its license: linked from About, and named at the top of the radio's page, which carries the code.
top = (DIST / 'index.html').read_text(encoding='utf-8').split('<title>')[0]
for url in ('https://github.com/mattforney/needle-and-dial', 'https://mozilla.org/MPL/2.0/'):
    check(f'href="{url}"' in about, f'about.html: no link to {url}')
    check(url in top, f'index.html: no {url} at its top')
up = texts.get('updates.html', '')
for e in json.loads((ROOT / 'src' / 'updates.json').read_text(encoding='utf-8'))['entries']:
    check(re.fullmatch(r'\d{4}-\d\d-\d\d', e['date']) and e['title'] and e['text'], f'updates.json: an entry without a date, title or text ({e.get("title")})')
    check(up.count(f'<h3>{e["title"].replace("&", "&amp;").replace(chr(39), "&#x27;")}</h3>') == 1, f'updates.html: "{e["title"]}" not there once')
soon = re.findall(r'data-date="([^"]+)"', up.split('id="soon"')[1].split('id="past"')[0]) if 'id="soon"' in up else []
past = re.findall(r'data-date="([^"]+)"', up.split('id="past"')[1]) if 'id="past"' in up else []
check(soon == sorted(soon) and past == sorted(past, reverse=True), f'updates.html: out of order ({soon} | {past})')
check(not soon or not past or min(soon) > max(past), 'updates.html: something coming dated before an update')

# 4. Credits
cred = texts.get('credits.html', '')
linked = set(re.findall(r'href="' + re.escape(ARCHIVE) + r'([^"#?]+)"', cred))
rights = json.loads((ROOT / 'catalog' / 'rights.json').read_text(encoding='utf-8'))
for s in TABLE['stations']:
    c = ROOT / 'catalog' / f'{s["key"]}.json'
    if s['key'] == 'jukebox' or not c.exists():
        continue
    lib = json.loads(c.read_text(encoding='utf-8'))
    if s['type'] == 'talk':
        unnamed = [x['n'] for x in lib['sh'].values() if 'a' in x and x['a'] not in s['rights'] and x['n'] not in s['rights']]
        check(not unnamed, f"stations.json: {s['call']}'s rights line names neither {unnamed} nor their hosts")
        adrift = [x['n'] for x in lib['sh'].values() if not x.get('a') and not x.get('of')]
        check(not adrift, f'catalog/{s["key"]}.json: {adrift} have neither a host nor where they\'re from')
    if s['key'] not in on:
        continue
    missing = [i for i in uploads(s['key'], lib) if i.replace('&', '&amp;') not in linked]
    check(not missing, f'credits.html: {len(missing)} of {s["key"]}\'s uploads not linked ({missing[:3]})')
made = {'sh': {'gmc': {'n': 'Good Morning Clarksville', 'of': 'WJZM in Clarksville, Tennessee'}}, 'weeks': {'2026-12-21': [{'sh': 'gmc', 'dt': '2015-12-23', 'p': [{'i': 'GMC122315'}]}]}}
check(uploads('kotw', made) == {'GMC122315': ['Good Morning Clarksville, WJZM in Clarksville, Tennessee: 23 December 2015']}, f'credits.html: a show from another town as {uploads("kotw", made)}')
check('https://archive.org/details/hessel-digital-library' in cred, 'credits.html: the Jukebox\'s collection not credited')
for st in json.loads((ROOT / 'audio' / 'jingles' / 'manifest.json').read_text(encoding='utf-8'))['stations']:
    if st['key'] in on and any(c.get('approved') for c in st['clips']):
        b = st['bed']  # an Archive item, or a file's page on Wikimedia Commons (840's)
        check(f'href="{b["page"]}"' in cred if b.get('page') else b['identifier'] in linked, f"credits.html: {st['call']}'s jingle bed not credited")
sm = ROOT / 'audio' / 'sounders' / 'manifest.json'
for st in json.loads(sm.read_text(encoding='utf-8'))['stations'] if sm.exists() else []:
    if any(x.get('news') and x['key'] in on for x in TABLE['stations']) and any(c.get('approved') for c in st['clips']):
        check(f'href="{st["bed"]["page"]}"' in cred, f"credits.html: {st['name']}'s sounder not credited")
for li in re.findall(r'<li>(.*?)</li>', cred):
    m = re.match(r'<a href="' + re.escape(ARCHIVE) + r'([^"]+)"', li)
    r = m and rights['items'].get(m[1].replace('&amp;', '&'))
    if r:
        name, deed = rights['licences'][r[0]]
        check(f'<a href="{deed}">{name}</a>' in li, f'credits.html: {m[1]} without its license, {name}')

# 5. What doesn't air
lo = texts.get('left-off.html', '')
jl = json.loads((ROOT / 'research' / 'jukebox' / 'left-out.json').read_text(encoding='utf-8'))
check(jl['sides'] - jl['plays'] == sum(jl['left out'].values()), f"left-out.json: {jl['sides']} sides, {jl['plays']} play, {sum(jl['left out'].values())} left out")
juke = json.loads((ROOT / 'catalog' / 'jukebox.json').read_text(encoding='utf-8'))
check(jl['plays'] == len(juke['e']), f"left-out.json: {jl['plays']} play, the Jukebox's catalog has {len(juke['e'])}")
check(f"{jl['plays']:,} of them play" in lo, 'left-off.html: the Jukebox\'s count not there')
held = set()
for p in ('research/jukebox/held.json', 'research/gramophone/held.json', 'research/library/held.json'):
    h = json.loads((ROOT / p).read_text(encoding='utf-8'))
    held |= set(h.get('ids') or []) | set(h.get('heard') or [])
held_files = [f.split('/', 1)[1] for f in json.loads((ROOT / 'catalog' / 'review' / 'held.json').read_text(encoding='utf-8'))['files']]
for name, text in texts.items():
    named = sorted(i for i in held if i and i in text)
    check(not named, f'{name}: names held recordings ({named[:3]})')
    check(not any(f in text for f in held_files), f'{name}: names a file held by hand')

# A branch preview's pages ask not to be indexed even once the site is listed (tools/build.py passes listed=False).
import tempfile  # noqa: E402
from site_pages import write_pages  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    write_pages(pathlib.Path(tmp), listed=False)
    for f, _ in PAGES:
        p = Page()
        p.feed((pathlib.Path(tmp) / f).read_text(encoding='utf-8'))
        check([m.get('content') for m in p.metas if m.get('name') == 'robots'] == ['noindex'], f'{f}: a preview\'s copy without its noindex tag')

if problems:
    print('\n'.join(problems))
    sys.exit(1)
print(f'site pages: {len(texts)} pages, {len(linked):,} uploads credited, policies, links and counts check out')
