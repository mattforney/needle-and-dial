#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The site's pages beside the radio (tools/site_pages.py): offline checks.

  python3 tools/test_site_pages.py      # after python3 tools/build.py

1. Each page is there, with one content policy that lets in only its own style block, fonts and pictures from the site
   and the app's details, and no script but a line that each has, Updates' and the app's own few, and the visit counter
   (src/count.js), each by hash, and the script the counter loads. A branch's preview has no counter, nor do the build's
   other copies of the radio; and while the site counts visits, the privacy policy, the terms and About say so, as the
   first two do of its listeners and of the radio's error reports.
2. Each page names the site's others at its top and the fine print in its foot, and marks its own; every link to a page of
   the site, or to a place on one, finds it; a page the site doesn't list asks not to be indexed, and so does a branch
   preview's copy. So does every other page the build writes (a preview's radio, its listening page), and none takes a
   style, a script or a font from another site.
3. Stations has every station on the dial, with its frequency, its name, what it plays and the way to it, and one from the
   week before its first, with its date in place of the way; its newscasts are among what's synthetic on About from then
   too, and so are the stations' weather and the emergency alerts from the week before their first. About links the code and its license, which the radio's page names at its top. Updates
   has every post, once, newest first, those whose day hasn't come out of sight, and under Coming up those that say so
   (soon). A pop-up over the radio
   (popup, in src/updates.json), which can come with a post or by itself, has a name no other has, words a phone has
   room for, and six stations at most, all on the air by its day; the radio's page has those still to show, each from 00:00
   Eastern on its day, and version.json the ones whose stations this build's weeks put on the air.
4. Stations links every upload those stations play (the Jukebox's by their collection) and every jingle's bed,
   and where an upload carries a Creative Commons license the license follows it. A talk station's show has its host or
   where it's from in the station's list. A station's note on what its programs can hold (`note`, such as the pirates') is
   here and on no other page. Every station has an address of its own (640/), which sends on to the radio and
   names a picture of the station.
5. The holidays' programs are all listed one way (the owner's rule of 31 December 2026), a later holiday's too: under the one
   heading, Holiday programming, each holiday has a menu of its own with its name on it, in the year's order, Christmas
   and New Year's Day apart, and in it each station that airs any has its own under its name, in the dial's order, with
   every upload its catalog has for the day. So a season without a line in HOLIDAYS (tools/site_pages.py), or a station
   in one that programs() doesn't know, stops here.
6. The Jukebox's record of what it leaves out adds up (research/jukebox/left-out.json, which docs/screens.md links), and no page
   names a recording that's held: neither its identifier nor its file.
7. Every page's footer, the radio's too, links the Archive's donate page and the site's accounts on other networks, each
   at an address on the network it names and in a tab of its own.
8. What Press offers to save is there, as large as it says, under a name that says whose it is, and icons/press/ has nothing
   else. It counts the stations on the dial and all that they have to play, so a catalog of a new kind, whose recordings
   recordings() doesn't find, stops here; and what it says of 840 and 1562 comes the week before their first, as Stations has them.
9. The owner's ratings book (tools/ratings.py) has a page with one content policy, which lets in its own style and script and
   asks nobody but the book. It says that it's private; no page links it, the feed doesn't, and the app doesn't keep it. While
   there's a book, the privacy policy says what's in it.
"""
import base64
import collections
import datetime
import hashlib
import json
import pathlib
import re
import struct
import sys
import tempfile
from html import unescape
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import alerts  # noqa: E402
from ndlib import BEACON, COUNTS, FEED, NOTE, ROOT, SEASONS, SITE, TABLE, date_week, icon_links, now, on_dial, typeset, week_index, week_start  # noqa: E402
from ratings import NAME as RATINGS, SHUT, book_at  # noqa: E402
from site_pages import (  # noqa: E402
    ARCHIVE, FINE, HOLIDAYS, IN_APP, LOGOS, MOVED, NAV, PAGES, PICTURES, POP_DAYS, about as about_page, days_of, directory as stations_page, flabel,
    heading, library, live_at, marked, on_the_day, picture, plainly, posts as posts_of, press as press_page, programs, prose, read_updates, recordings,
    short, stations, ticket_office, unmarked, updates, uploads, write_pages)

DIST = ROOT / 'dist'
problems = []


def check(ok, what):
    if not ok:
        problems.append(what)


class Page(HTMLParser):
    """A page's links, ids, policy, style and scripts, and whether its tags close as they open."""
    VOID = {'meta', 'link', 'base', 'br', 'img', 'hr', 'input', 'source', 'wbr'}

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
places_on = {f: parse(at.read_text(encoding='utf-8')).ids for f, _ in PAGES if (at := DIST / f'{f}.html').exists()}  # the places a link can name on each
texts = {}
LOST = '404'  # what GitHub Pages shows for an address the site doesn't have
for name in [*(f for f, _ in PAGES), LOST]:
    path = DIST / f'{name}.html'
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
        want = ' '.join([*(sha(s) for s in scripts), *([BEACON] if SITE['analytics'] else [])]) or "'none'"
        check(rules.get('script-src') == want, f'{name}: script-src {rules.get("script-src")!r}, its scripts {want!r}')
        check(rules.get('connect-src') == (COUNTS if SITE['analytics'] else None), f'{name}: connect-src {rules.get("connect-src")!r}')
        counter = [s for s in scripts if BEACON in s]
        check(len(counter) == (1 if SITE['analytics'] else 0) and all(f'"{SITE["analytics"]}"' in x and f'<script>{x}</script>\n</head>' in text for x in counter), f'{name}: {len(counter)} visit counters, or not with the site\'s token, or not at the end of its head')
        scripts = [s for s in scripts if s not in counter]
        check(scripts[:1] == ([] if name == LOST else [IN_APP % name]) and len(scripts) == {LOST: 0, 'updates': 2, 'stations': 2, 'app': 2}.get(name, 1), f'{name}: its scripts should be the line that puts it over the radio in the app, but on {LOST}, and one more on Updates, on Stations and on the app\'s: {[s[:60] for s in scripts]}')
        check(rules.get('font-src') == "'self'" and rules.get('img-src') == "'self'", f'{name}: fonts or pictures from elsewhere')
        check(rules.get('manifest-src') == "'self'" and '<link rel="manifest" href="app.webmanifest">' in text, f'{name}: doesn\'t name the app\'s details, or may not load them')
    check(icon_links() in text and icon_links() in (DIST / 'index.html').read_text(encoding='utf-8'), f'{name}: its icons aren\'t the radio page\'s, each named by what\'s in it')
    said = unescape(re.sub(r'<(script|style)\b.*?</\1>|<[^>]*>', '', text, flags=re.S))
    check(name == 'stations' or not re.search(r'["\']', said), f'{name}: a typewriter\'s quotation mark or apostrophe in {re.findall(r".{0,30}[" + chr(34) + chr(39) + r"].{0,30}", said)[:3]}')  # typeset() curls only a pair with no tag between; Stations has recordings' own
    # 2. Navigation and links
    check(p.current == ([name] if name in dict([*NAV, *FINE]) else []), f'{name}: marks {p.current} as the page it is')
    check(('target="radio"' in text) == (name != LOST), f'{name}: its links to the radio {"open a window of their own" if name == LOST else "don’t name the radio’s window"}')
    check(('<base href="/">' in text) == (name == LOST), f'{name}: its links start from {"where it is" if name == LOST else "the root"}')
    for f in (*dict(NAV), *dict(FINE), 'about#takedown'):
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
            check(page_ in dict(PAGES) or (DIST / page_).is_file(), f'{name}: a link to {href}, which isn\'t built')
        if frag and target is not None:
            check(frag in target.ids or (target is index and re.fullmatch(r'\d+(\.\d)?', frag)), f'{name}: a link to {href}, which has no #{frag}')  # or a station's number, below
        check(not frag or page_ not in places_on or frag in places_on[page_], f'{name}: a link to {href}, which has no #{frag}')
    robots = [m.get('content') for m in p.metas if m.get('name') == 'robots']
    check(robots == ([] if SITE['listed'] and name != LOST else ['noindex']), f'{name}: robots {robots}, listed {SITE["listed"]}')

# Only the live site counts its visits: of the build's own pages, the radio's and those above do, and none of a branch's
# preview. And while it does, its pages say so, and none says otherwise.
for path in sorted(DIST.rglob('*.html')):
    name = path.relative_to(DIST).as_posix()
    check((BEACON in path.read_text(encoding='utf-8')) == (bool(SITE['analytics']) and name in {'index.html', *(f'{f}.html' for f in texts)}), f'{name}: {"counts its visits" if BEACON in path.read_text(encoding="utf-8") else "has no visit counter"}')
with tempfile.TemporaryDirectory() as tmp:
    write_pages(pathlib.Path(tmp), live=False)
    counted = sorted(f.relative_to(tmp).as_posix() for f in pathlib.Path(tmp).rglob('*.html') if re.search(f'{re.escape(COUNTS)}|{re.escape(BEACON)}|{re.escape(NOTE)}', f.read_text(encoding='utf-8')))
    check(not counted, f'a branch\'s preview would count visits: {counted}')
for name, says in (('about', 'We count visits'), ('privacy', 'Cloudflare Web Analytics'), ('terms-of-use', 'We count visits')):
    text = re.sub(r'<(script|style)\b.*?</\1>|<[^>]*>', '', texts.get(name, ''), flags=re.S)
    check((says in text) == bool(SITE['analytics']) and not (SITE['analytics'] and re.search(r'is sent to us|(?:no|any|without) (?:analytics|tracking)', text)), f'{name}: what it says of counting visits isn\'t what the site does (analytics, in src/site.json)')
for name, says in (('privacy', 'Counting listeners'), ('terms-of-use', 'how many are listening')):
    check((says in texts.get(name, '')) == bool(SITE['listeners']), f'{name}: what it says of counting listeners isn\'t what the site does (listeners, in src/site.json)')
for name, says in (('privacy', 'Error reports'), ('terms-of-use', 'errors the radio runs into')):
    check((says in texts.get(name, '')) == bool(SITE['faults']), f'{name}: what it says of error reports isn\'t what the site does (faults, in src/site.json)')
kept = re.search(r'"KEPT": (\d+)', (ROOT / 'listeners' / 'wrangler.jsonc').read_text(encoding='utf-8'))[1]
check(not SITE['faults'] or f'deletes the count after {kept} days' in texts['privacy'], f'privacy: the error reports\' counts are kept for {kept} days (KEPT, in listeners/wrangler.jsonc), and it says otherwise')

# The ratings book, which the listener count's program keeps: what the policy says of it, and its page, which is the owner's alone.
check(('totals for each station, hour by hour' in texts['privacy'] and "they aren't deleted" in unescape(texts['privacy']).replace('\u2019', "'")) == bool(SITE['listeners']), "privacy: what it says of each station's totals isn't what the site does (listeners/book.js)")
if SITE['listeners']:
    text = (DIST / f'{RATINGS}.html').read_text(encoding='utf-8')
    p, rules = parse(text), dict((r.split(' ', 1) + [''])[:2] for m in parse(text).metas if m.get('http-equiv') == 'Content-Security-Policy' for r in m['content'].split('; '))
    (style,), (script,) = (re.findall(rf'<{t}>(.*?)</{t}>', text, re.S) for t in ('style', 'script'))
    want = {'default-src': "'none'", 'style-src': sha(style), 'script-src': sha(script), 'connect-src': book_at(True), 'img-src': "'self'", 'font-src': "'self'", 'manifest-src': "'self'", 'base-uri': "'none'", 'form-action': "'none'"}
    check(rules == want and text.count('<script') == text.count('<style') == 1 and not p.bad and not p.stack, f'{RATINGS}: its policy is {rules}, for {want}; or it has more than one script or style, or tags that don\'t close as they open')
    check(f'id="now" role="status">{typeset(SHUT)}</p>' in text and '<div class="text" id="book" hidden>' in text, f'{RATINGS}: doesn\'t say that it\'s private, or shows its figures\' places before it opens')
    linked = [x.relative_to(DIST).as_posix() for x in [*DIST.rglob('*.html'), DIST / FEED, DIST / 'sw.js', DIST / 'app.webmanifest'] if re.search(rf'["\'/]{RATINGS}(?:\.html)?["\'#?<]', x.read_text(encoding='utf-8'))]
    check(not linked and not p.current, f'{RATINGS}: named in {linked}, where nothing should lead to it, or in its own header')

# Every page of the build, those only a preview publishes too (audit C10: its listening page asked for a font from
# Google, and had no noindex).
for path in sorted(DIST.rglob('*.html')):
    name, text = path.relative_to(DIST).as_posix(), path.read_text(encoding='utf-8')
    listed = SITE['listed'] and name in {'index.html', *(f'{f}.html' for f, _ in PAGES)}
    check(('<meta name="robots" content="noindex">' in text) != listed, f'{name}: {"asks not to be indexed" if listed else "no noindex"}')
    away = re.findall(r'<(?:link(?=[^>]*rel="(?:stylesheet|preload|preconnect|modulepreload)")|script|img|iframe)[^>]*(?:href|src)="(?:https?:)?//([^/"]+)', text)
    away += re.findall(r'@import[^;]*?//([^/"\')]+)', text)
    check(not away, f'{name}: takes something from {sorted(set(away))}')

# A page's address is its name alone (the owner, 31 Dec 2026): nothing that's published links one with .html, nor says it's there.
for path in [DIST / 'index.html', DIST / FEED, *(DIST / f'{f}.html' for f in (*dict(PAGES), *MOVED, LOST)), *DIST.glob('[0-9]*/index.html')]:
    long = re.findall(rf'(?:href|src|content)="((?:{re.escape(SITE["url"])}|(?!https?:))[^"]*\.html\b[^"]*)', path.read_text(encoding='utf-8'))
    check(not long, f'{path.relative_to(DIST)}: {sorted(set(long))}, with .html')

# A page the site had sends whoever has its address on to the page that has what's left of it, and does nothing else.
for name, to in MOVED.items():
    path = DIST / f'{name}.html'
    text = path.read_text(encoding='utf-8') if path.is_file() else ''
    p = parse(text)
    check(to in dict(PAGES) and name not in dict(PAGES) and p.links == [to] and f'<meta http-equiv="refresh" content="0; url={to}">' in text and '<script' not in text, f'{name}: doesn\'t send on to {to}')

# Every station has an address of its own, by its number on the dial (addresses, in tools/site_pages.py): the page there
# sends on to the radio, and does nothing else, under a policy that lets it do nothing else; it says what the station is,
# and names a picture of it that's there, 1200 by 630 and under 300 KB, past which some apps show none.
places = {}
for s in TABLE['stations']:
    if on_dial(s, week_index(now()) + 1):
        places.setdefault(f"{s['f']:g}", []).append(s)
built = {d.name for d in DIST.iterdir() if d.is_dir() and re.fullmatch(r'[\d.]+', d.name)}
check(built == set(places), f'addresses: {sorted(built ^ set(places))} built or missing against the stations on the dial by next week')
for f in sorted(built & set(places), key=float):
    text = (DIST / f / 'index.html').read_text(encoding='utf-8')
    p, name = parse(text), f'{f}/index.html'
    check(not p.bad and not p.stack and p.links == [f'../#{f}'], f"{name}: links {p.links}, or tags that don't close as they open")
    scripts, styles = (re.findall(rf'<{t}>(.*?)</{t}>', text, re.S) for t in ('script', 'style'))
    note = f"try{{sessionStorage.setItem('{NOTE}',document.referrer)}}catch(e){{}}" if SITE['analytics'] else ''  # where its visitor came from, for the counter
    check(scripts == [f"{note}location.replace('../#{f}')"] and len(re.findall(r'<script', text)) == 1, f'{name}: its scripts are {scripts}')
    csp = next((m['content'] for m in p.metas if m.get('http-equiv') == 'Content-Security-Policy'), '')
    check("default-src 'none'" in csp and 'unsafe' not in csp and all(sha(x) in csp for x in scripts + styles), f'{name}: its policy, {csp!r}')
    said = {m.get('property') or m.get('name'): m['content'] for m in p.metas if 'content' in m}
    check(said.get('og:url') == f"{SITE['url']}{f}/" and f'<link rel="canonical" href="{SITE["url"]}{f}/">' in text, f'{name}: says it is {said.get("og:url")}')
    check(said.get('twitter:card') == 'summary_large_image' and all(x['call'] in said.get('og:image:alt', '') and (len(places[f]) > 1 or x['name'] == x['call'] or x['name'] in said.get('og:title', '')) for x in places[f]), f'{name}: {said.get("og:title")!r} and {said.get("og:image:alt")!r} don\'t name what\'s there')
    pic = pathlib.Path(DIST / said.get('og:image', '').removeprefix(SITE['url']).split('?')[0])
    data = pic.read_bytes() if pic.is_file() else b''
    size = next(((int.from_bytes(m[2]), int.from_bytes(m[1])) for m in [re.search(rb'\xff[\xc0\xc2]..\x08(..)(..)', data, re.S)] if m), None)
    check(size == (1200, 630) and len(data) < 300_000, f'{name}: its picture, {pic.name}, is {size}, {len(data)} bytes (node tools/icons.js --links)')

# The radio links every page: in the app, only one that it links opens over it (src/page/02-pages.js). And its links to a place,
# on its own page or on another, have somewhere to go.
for f in (*dict(PAGES), 'about#takedown'):
    check(f in index.links, f'index.html: no link to {f}')
for href in index.links:
    page_, _, frag = href.partition('#')
    check(not frag or frag in (places_on.get(page_, ()) if page_ else index.ids) or '/' in page_, f'index.html: a link to {href}, which has no #{frag}')

# Every page asks for the Archive, in its footer: a link to its donate page. And it links the site's accounts on other
# networks (social, in src/site.json), each on the network it names: the addresses are put in by hand. On their left is the
# site's own RSS feed (tools/feed.py), whose tab keeps hold of the radio's, for its way back.
HOSTS = {'Facebook': 'www.facebook.com', 'Instagram': 'www.instagram.com', 'X': 'x.com'}
for s in SITE['social']:
    check(s['url'].startswith(f'https://{HOSTS.get(s["name"])}/'), f'site.json: {s["name"]}\'s address, {s["url"]}, isn\'t on {HOSTS.get(s["name"], "a network this test knows")}')
for name, text in [('index.html', (DIST / 'index.html').read_text(encoding='utf-8')), *texts.items()]:
    footer = re.search(r'<footer.*?</footer>', text, re.S)
    check(footer and 'href="https://archive.org/donate"' in footer.group(0), f'{name}: no link in its footer to the Archive\'s donate page')
    follow = re.findall(r'<a href="([^"]+)" target="_blank" rel="([^"]+)" aria-label="([^"]+)"><svg aria-hidden="true" [^>]+><path d="[^"]+"/></svg></a>', footer.group(0).partition('<nav class="follow"')[2]) if footer else []
    check(follow == [('feed.xml', 'opener', 'RSS'), *((s['url'], 'noopener', s['name']) for s in SITE['social'])], f'{name}: its footer links {follow}, not the feed and then the accounts in src/site.json')

# 3. About and Updates, and what Stations has of each station
about, cred, week = texts.get('about', ''), texts.get('stations', ''), week_index(now())
on = {s['key'] for s in TABLE['stations'] if on_dial(s, week + 1)}
for s in TABLE['stations']:
    part = f'<h2 id="{s["key"]}"' in cred
    check(part == (s['key'] in on), f"stations.html: {'a' if part else 'no'} part for {s['call']}, {'on' if s['key'] in on else 'not on'} the dial by next week")
    if part:
        own, way = re.search(rf'<header data-key="{s["key"]}">.*?</header>', cred, re.S), f'target="radio" href="./#{s["f"]:g}"'
        said = unescape(re.sub(r'<[^>]*>', '', own[0])) if own else ''
        lacks = [x for x in (flabel(s), heading(s), re.sub(r'\{last\}.*', '', s['fmt'])) if typeset(x) not in said] + ([] if own and own[0].count(way) == (1 if on_dial(s, week) is False else 2) else [way])
        check(not lacks, f"stations.html: {s['call']}'s entry doesn't have {lacks}")
        rest = unescape(cred.split(f'<h2 id="{s["key"]}"', 1)[1].split('<h2 ', 1)[0])
        check(typeset(s.get('note') or '') in rest, f"stations.html: {s['call']}'s note on what its programs can hold isn't there, and no other page has it")
# A station with a first week of its own (src/stations.json, start) comes onto Stations the week before it, with its date
# (audit C9), which gives way at its first moment, and its newscasts, if it has any, onto About too.
for s in TABLE['stations']:
    for n in (2, 1, 0) if s.get('start') else ():  # weeks before its first
        k = date_week(s['start']) - n
        a, c = about_page(k, 1926), stations_page(k, 1926, 1926)
        own = re.search(rf'<h2 id="{s["key"]}".*?(?=<h2|$)', c, re.S)  # its part of the page: another station may start the week after
        check(bool(own) == (n < 2), f"{s['call']}, {n} weeks before its first: on Stations too soon, or not in time")
        waits = own and re.search(r'data-from="(\d+)">On the air from .*?<a class="to" href="[^"]*"( hidden)?>', own[0])
        check(int(waits[1]) == week_start(k + 1).timestamp() and waits[2] if waits else n != 1, f"{s['call']}, {n} weeks before its first: its date missing or not its first moment, or the way to it there too soon")
        check(n == 1 or not own or ('data-from' not in own[0] and '<a class="to" href' in own[0] and 'hidden' not in own[0].split('</header>')[0]), f"{s['call']}, on the air: its date still there, or no way to it")
        if s.get('news'):
            told = [x in a for x in ('top-of-the-hour news', 'and news fill', 'sweepers, newscasts, ', 'Newscasts are generated')]
            check(all(told) == any(told) == ('id="sounders"' in c) == (n < 2), f"{s['call']}, {n} weeks before its first: its newscasts there too soon, or not in time")
# The emergency alerts (tools/alerts.py): told of from the week before the first of a station on the dial.
firsts = [week_index(t) for key, a, _ in alerts.every()[0] if (t := alerts.first(key, a)) and on_dial(next(s for s in TABLE['stations'] if s['key'] == key), week_index(t))]
for n in (2, 1, 0) if firsts else ():
    a, c = about_page(min(firsts) - n, 1926), stations_page(min(firsts) - n, 1926, 1926)
    told = [x in a for x in ('and emergency alerts', 'and alerts are', 'alert tones are never used')]
    check(all(told) == any(told) == ('id="alerts"' in c) == (n < 2), f"{n} weeks before the first emergency alert: on About or Stations too soon, or not in time")
# The stations' weather, once it's approved: told of from the week before its first report.
wx = ROOT / 'catalog' / 'weather.json'
for n in (2, 1, 0) if wx.exists() else ():
    k = date_week(min(json.loads(wx.read_text(encoding='utf-8'))['d'])) - n
    told = [x in about_page(k, 1926) for x in ('jingles, weather, and', ', weather, and alerts are', 'and weather reports are')]
    check(all(told) == any(told) == ('id="weather"' in stations_page(k, 1926, 1926)) == (n < 2), f'the weather, {n} weeks before its first: on About or Stations too soon, or not in time')
# Where the code is, and its license: linked from About, and named at the top of the radio's page, which carries the code.
top = (DIST / 'index.html').read_text(encoding='utf-8').split('<title>')[0]
for url in ('https://github.com/Stargazer-Media/needle-and-dial', 'https://mozilla.org/MPL/2.0/'):
    check(f'href="{url}"' in about, f'about.html: no link to {url}')
    check(url in top, f'index.html: no {url} at its top')
up, entries = texts.get('updates', ''), read_updates()
for e in entries:
    text = e.get('text')
    post = {'date', 'title', 'text'} <= set(e) <= {'date', 'title', 'text', 'picture', 'stations', 'popup', 'major', 'soon'} and e['title'] and text and (isinstance(text, str) or all(text))
    alone = set(e) == {'date', 'popup'} and 'title' in e['popup']  # a pop-up without a post, with a title of its own
    check(re.fullmatch(r'\d{4}-\d\d-\d\d', e.get('date', '')) and (post or alone), f'updates.json: neither a post (a date, a title and a text) nor a pop-up by itself: {json.dumps(e)[:90]}')


def posts_on(body):
    """The posts on Updates, down the page: the heading each is under, whether it's in sight, when it goes live, its title and
    what's under that."""
    return [(head, not out, int(live), title, text) for head, part in re.findall(r'<h2>(.*?)</h2>(.*?)(?=<h2>|$)', body, re.S)
            for live, out, title, text in re.findall(r'<article data-live="(\d+)"(?: id="[^"]+")?( hidden)?>.*?<h3>(.*?)</h3>(.*?)</article>', part, re.S)]


past, ahead = ([x for x in posts_on(up) if x[0] == head] for head in ('So far', 'Coming up'))
posts = posts_of(entries)
whole = lambda e: picture(e) + ''.join(f'<p>{x}</p>' for x in prose(e['text'])) + ticket_office(e).replace('href="./#', 'target="radio" href="./#')  # noqa: E731
check(len(posts) == sum('text' in e for e in entries) and [x[2:4] for x in past] == [(e['live'].timestamp(), marked(e['title'])) for e in posts], 'updates.html: not every post of src/updates.json, once, newest first')
for x, e in zip(past, posts, strict=False):
    check(x[4].replace(' target="radio"', '') == whole(e).replace(' target="radio"', ''), f"updates.html, {e['title']}: its picture, its text or the way to its station isn't as src/updates.json has it")
seen = [x[1] for x in past]
check(any(seen) and seen == sorted(seen), f'updates.html: a post that waits is under one in sight ({seen})')
check([x[2:4] for x in ahead] == [x[2:4] for x, e in reversed([*zip(past, posts, strict=True)]) if e.get('soon') and not x[1]], 'updates.html: what is under Coming up is not what says so, the soonest first')
check('](' not in up and not any('*' in x[3] + x[4] for x in past), "updates.html: a link in a post that isn't written [words](address), or a title that isn't written *so*")
# What each names: its stations, and those it links to by their number, are on the dial by its day; the marks of its italics
# are in pairs; and its picture is there by day and by night, as big as the page says (1200 by 600), described in words, and
# light enough for a phone (icons/posts/, printed by tools/icons.js). No picture is left there that no post has.
def webp(f):
    """A WebP's width, height and size in bytes, or noughts if it isn't one. A cut-out one (VP8X) has the first two elsewhere."""
    b = f.read_bytes() if f.is_file() else b''
    if b[:4] == b'RIFF' and b[8:16] == b'WEBPVP8X':
        return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little'), len(b)
    return (*(n & 0x3fff for n in struct.unpack('<HH', b[26:30])), len(b)) if b[:4] == b'RIFF' and b[8:16] == b'WEBPVP8 ' else (0, 0, 0)


for e in posts:
    day, says, lines = datetime.date.fromisoformat(e['date']), f"updates.json, {e['title']}", [e['title'], *([e['text']] if isinstance(e['text'], str) else e['text'])]
    there = {s['key']: f"{s['f']:g}" for s in TABLE['stations'] if on_dial(s, date_week((day - datetime.timedelta(days=day.weekday())).isoformat()))}
    off = [x for x in e.get('stations', []) if x not in there] + [x for line in lines for x in re.findall(r'\]\((\d[^)]*)\)', line) if x not in there.values()]
    check(not off, f"{says}: {off} isn't on the dial by {e['date']}")
    check(all(line.count('*') % 2 == 0 and line.count('[') == line.count('](') for line in lines), f'{says}: a * without its other, or a [ without its address')
    pic = e.get('picture')
    check(pic is None or ({'name', 'alt'} <= set(pic) <= {'name', 'alt', 'to'} and 0 < len(pic['alt']) <= 400), f'{says}: its picture needs a name and, in words, what it shows (alt), in 400 letters at most, and can go somewhere (to): {pic}')
    for end in ('', '-night') if pic else ():
        w, h, size = webp(DIST / 'icons' / 'posts' / f"{pic['name']}{end}.webp")
        check((w, h) == (1200, 600) and size < 140_000, f"{says}: icons/posts/{pic['name']}{end}.webp is {w} by {h} and {size} bytes, not a WebP of 1200 by 600 in 140,000 at most (tools/icons.js --posts)")
left = {f.name for f in (DIST / 'icons' / 'posts').iterdir()} - {f"{e['picture']['name']}{end}.webp" for e in posts if 'picture' in e for end in ('', '-night')}
check(not left, f'icons/posts/: {sorted(left)}, which no post has')
# The way to its RSS feed (tools/feed.py), under each heading: the style shows the first in sight, as the one over what's
# coming goes with the last of it.
RSS = r'<header><h2>[^<]+</h2><p class="rss"><a href="feed\.xml"><svg aria-hidden="true" [^>]+><path d="[^"]+"/></svg>Follow by RSS</a></p></header>'
check(len(re.findall(RSS, up)) == up.count('<h2>') and 'section:not([hidden])~section .rss{display:none}' in up, "updates.html: a heading without the way to the feed under it, or more than one in sight")
# The same on made-up entries, from the minute before the first of them that waits to the day of the last. Two are of one
# day, and go live together, in the file's order.
made = [{'date': '2027-05-04', 'title': 'C', 'text': 'c', 'soon': True}, {'date': '2027-05-03', 'title': 'B', 'text': ['b & b', 'see [About](about)'], 'soon': True},
        {'date': '2027-05-03', 'title': 'D', 'text': 'd', 'soon': True}, {'date': '2027-05-03', 'popup': {'id': 'x', 'title': 'P', 'text': 'p'}}, {'date': '2027-05-01', 'title': 'A', 'text': 'a'}]
for day, want in (('2027-05-03T04:00:59+00:00', 'Coming up: B, D, C | So far: (C), (B), (D), A'), ('2027-05-03T04:01:01+00:00', 'Coming up: C | So far: (C), B, D, A'),
                  ('2027-05-04T04:01+00:00', 'So far: C, B, D, A')):
    page_ = updates(datetime.datetime.fromisoformat(day), made)
    got = ' | '.join(f'{head}: ' + ', '.join(t if sight else f'({t})' for h, sight, _, t, _ in posts_on(page_) if h == head) for head in re.findall('<h2>(.*?)</h2>', page_))
    check(got == want, f'updates.html on {day}: {got}, not {want}, those out of sight in brackets')
    check('<h3>B</h3><p>b &amp; b</p><p>see <a href="about">About</a></p>' in page_, f"updates.html on {day}: a post's paragraphs, or a link in one, are wrong")
# A day's posts all go live at 12:01 AM by New York's clock, summer and winter and on the days it changes (the owner, 30 Dec 2026),
# each a second after the one under it, for the readers that sort the feed by time.
for day, want in (('2027-01-04', '05:01'), ('2027-07-04', '04:01'), ('2027-03-14', '05:01'), ('2027-11-07', '04:01')):
    got = [f'{live_at(day, n):%Y-%m-%d %H:%M:%S}' for n in range(3)]
    check(got == [f'{day} {want}:0{n}' for n in range(3)], f'{day}: its posts go live at {got}, in UTC, not at {want}')
# What a post can have, on one made up: a title in italics, a link to a station, to an account of the site's and to a page, a
# picture by day and by night, and, as it announces 840's two stations and 558, a ticket to each place on the dial.
page_ = updates(datetime.datetime.fromisoformat('2027-05-04T04:01+00:00'), [{'date': '2027-05-03', 'title': "*Gunsmoke* & more", 'picture': {'name': 'it', 'alt': 'A "boot" & a hat'},
                 'text': "Hear *Amos 'n' Andy* on [Laugh *Line*](1240), [Nocturne](89.5) or [Facebook](Facebook), & see [About](about).", 'stations': ['kotw', 'am558', 'wemp']}])
face = next(a['url'] for a in SITE['social'] if a['name'] == 'Facebook')
check('<h3><i>Gunsmoke</i> &amp; more</h3><picture><source media="(prefers-color-scheme:dark)" srcset="icons/posts/it-night.webp"><img src="icons/posts/it.webp" width="1200" height="600" loading="lazy" alt="A “boot” &amp; a hat"></picture>' in page_
      and f'<p>Hear <i>Amos ’n’ Andy</i> on <a href="./#1240">Laugh <i>Line</i></a>, <a href="./#89.5">Nocturne</a> or <a href="{face}">Facebook</a>, &amp; see <a href="about">About</a>.</p><div class="tunes">' in page_, f'updates.html: a post with everything in it comes out as {page_}')
check([(to, re.sub(r'<[^>]+>', '', words)) for to, words in re.findall(r'<a class="tune" href="([^"]+)">(.*?)</a>', page_)] == [('./#840', 'KOTW 840 AM Hometown Radio WEMP 840 AM News/Talk Tune in'), ('./#558', '558 AM Pirate ships Tune in')], f"updates.html: the tickets to 840 and 558 are {re.findall('<a class=.tune.*?</a>', page_)}")
# The pop-ups, over the radio's page (src/page/19-popup.js). A browser keeps the names of those it has shown for good, so a
# name used twice would hide the second.
radio, by = (DIST / 'index.html').read_text(encoding='utf-8'), {s['key']: s for s in TABLE['stations']}
own = [e for e in entries if isinstance(e.get('popup'), dict)]  # one of its own, not the name of another's (tools/test_updates.py)
pops, shown = {e['popup']['id']: e for e in own}, json.loads(radio.split('<script id="popups" type="application/json">')[1].split('</script>')[0])
check(len(pops) == len(own), 'updates.json: two pop-ups with one name (id)')
for name, e in pops.items():
    p, day, says = e['popup'], datetime.date.fromisoformat(e['date']), f'updates.json, the pop-up {name}'
    check(re.fullmatch(r'[a-z0-9-]{1,30}', name) and set(p) <= {'id', 'title', 'text', 'stations', 'link'}, f'{says}: its name, or something else in it, is wrong')
    check(0 < len(unmarked(p['text'])) <= 280, f"{says}: {len(unmarked(p['text']))} letters, where a phone has room for 280")
    check(len(p.get('stations', [])) <= 6, f"{says}: {len(p.get('stations', []))} stations, where its sheet of stamps has room for six")
    that = date_week((day - datetime.timedelta(days=day.weekday())).isoformat())  # its own week, and not `week`, which is now's to the end
    check(all(k in by and on_dial(by[k], that) for k in p.get('stations', [])), f"{says}: a station of {p.get('stations')} isn't on the air by {e['date']}")
    check('link' not in p or (len(p['link']) == 2 and p['link'][1].startswith('#') and f'id="{p["link"][1][1:]}"' in radio), f"{says}: its link goes to no place on the radio's page")
    at = datetime.datetime.combine(day, datetime.time(0, 1), ZoneInfo('America/New_York')).timestamp()  # 12:01 AM, with its post
    due = [x for x in shown if x['id'] == name]
    left = at + POP_DAYS * 86400 - now().timestamp()  # of its day, which can end between the build and this check
    check(len(due) == (left > 0) or (len(due) == 1 and left > -3600), f'index.html: the pop-up {name} is there {len(due)} times')
    check(all((x['at'], x['until'], x['title'], x['text'], x['stations']) == (at, at + POP_DAYS * 86400, typeset(p.get('title') or e['title']), typeset(p['text']), p.get('stations', [])) for x in due), f"index.html: the pop-up {name} isn't as src/updates.json has it")
turn = sorted(pops, key=lambda name: pops[name]['date'], reverse=True)
check([x['id'] for x in shown] == [name for name in turn if name in {x['id'] for x in shown}], f"index.html: its pop-ups, {[x['id'] for x in shown]}, aren't the newest first, and a day's in the file's order")
version = json.loads((DIST / 'version.json').read_text(encoding='utf-8'))
check(f"const BUILD = '{version['build']}';" in radio and all(x in shown for x in version['popups']), "version.json: its build or its pop-ups aren't the page's")

# 4. The credits, on Stations
linked = set(re.findall(r'href="' + re.escape(ARCHIVE) + r'([^"#?]+)"', cred))
rights = json.loads((ROOT / 'catalog' / 'rights.json').read_text(encoding='utf-8'))
for s in TABLE['stations']:
    c = ROOT / 'catalog' / f'{s["key"]}.json'
    if s['key'] == 'jukebox' or not c.exists():
        continue
    lib = json.loads(c.read_text(encoding='utf-8'))
    if s['type'] == 'talk':
        adrift = [x['n'] for x in lib['sh'].values() if not x.get('a') and not x.get('of')]
        check(not adrift, f'catalog/{s["key"]}.json: {adrift} have neither a host nor where they\'re from')
    if s['key'] not in on:
        continue
    missing = [i for i in uploads(s['key'], lib) if i.replace('&', '&amp;') not in linked]
    check(not missing, f'stations.html: {len(missing)} of {s["key"]}\'s uploads not linked ({missing[:3]})')
ads = json.loads((ROOT / 'catalog' / 'ads.json').read_text(encoding='utf-8'))
missing = [i for i in uploads('ads', ads) if i.replace('&', '&amp;') not in linked]
check(not missing, f"stations.html: {len(missing)} of the old-time stations' commercials' uploads not linked ({missing[:3]})")
made = {'sh': {'gmc': {'n': 'Good Morning Clarksville', 'of': 'WJZM in Clarksville, Tennessee'}}, 'weeks': {'2026-12-21': [{'sh': 'gmc', 'dt': '2015-12-23', 'p': [{'i': 'GMC122315'}]}]}}
check(uploads('kotw', made) == {'GMC122315': ['Good Morning Clarksville, WJZM in Clarksville, Tennessee: December 23, 2015']}, f'stations.html: a show from another town as {uploads("kotw", made)}')
made = {'sh': {'hendrie': {'n': 'The Phil Hendrie Show', 'a': 'Phil Hendrie'}}, 'weeks': {'2027-03-29': [{'sh': 'hendrie', 'dt': '1998-04-09', 'p': [{'i': 'phskfi1998'}, {'i': 'phskfi1998', 'dt': '1998-04-00'}]}]}}
check(uploads('wemp', made) == {'phskfi1998': ['The Phil Hendrie Show: April 1998 and April 9, 1998']}, f'stations.html: a recording with a date of its own as {uploads("wemp", made)}')
# the month first in every date people read (the owner, 31 December 2026), and a list of dates told apart from their commas
got = [days_of(x) for x in (['1974'], ['1998-04-09', '1998-04-00'], ['1984-05-24', '1984-07-01'], ['1984-02-16', '1984-05-23', '1984-06-02'], ['1986-05'], [''])]
check(got == ['1974', 'April 1998 and April 9, 1998', 'May 24, 1984, and July 1, 1984', 'February 16, 1984, and 2 more', 'May 1986', ''], f"stations.html: a recording's days as {got}")
got = [short(x) for x in (['A', 'B'], ['A', 'B', 'C'], ['A: May 1, 1984', 'B'], ['A: May 1, 1984', 'B', 'C'])]
check(got == ['A, B', 'A, B and 1 more', 'A: May 1, 1984; B', 'A: May 1, 1984; B; and 1 more'], f'stations.html: a list as {got}')
odd = [x for x in re.findall(r'<time[^>]*>([^<]*)</time>', (DIST / 'updates.html').read_text(encoding='utf-8')) if not re.fullmatch(r'[A-Z][a-z]+ [1-9]\d?, 20\d\d', x)]
check(not odd, f'updates.html: dates without the month first: {odd}')
check('https://archive.org/details/hessel-digital-library' in cred, 'stations.html: the Jukebox\'s collection not credited')
for st in json.loads((ROOT / 'audio' / 'jingles' / 'manifest.json').read_text(encoding='utf-8'))['stations']:
    if st['key'] in on and any(c.get('approved') for c in st['clips']):
        b = st['bed']  # an Archive item, or a file's page on Wikimedia Commons (840's)
        check(f'href="{b["page"]}"' in cred if b.get('page') else b['identifier'] in linked, f"stations.html: {st['call']}'s jingle bed not credited")
sm = ROOT / 'audio' / 'sounders' / 'manifest.json'
for st in json.loads(sm.read_text(encoding='utf-8'))['stations'] if sm.exists() else []:
    if any(x.get('news') and x['key'] in on for x in TABLE['stations']) and any(c.get('approved') for c in st['clips']):
        check(f'href="{st["bed"]["page"]}"' in cred, f"stations.html: {st['name']}'s sounder not credited")
for li in re.findall(r'<li>(.*?)</li>', cred):
    m = re.match(r'<a href="' + re.escape(ARCHIVE) + r'([^"]+)"', li)
    r = m and rights['items'].get(m[1].replace('&amp;', '&'))
    if r:
        name, deed = rights['licences'][r[0]]
        check(f'<a href="{deed}">{name}</a>' in li, f'stations.html: {m[1]} without its license, {name}')

# 5. The holidays' programs, listed by holiday and by station
def ids_in(c):
    """The uploads a station has in a season's catalog, whatever its programs are kept as."""
    return {x['i'] for part in 'scpw' for x in c.get(part, [])} | ({e.split('|')[0] for e in c.get('e', [])})


part = re.findall(r'<h2 id="holiday">Holiday programming</h2>(.*?)(?=<h2|$)', re.search(r'<main.*?</main>', cred, re.S)[0], re.S)
check(len(part) == 1 and cred.count('class="day"') == (part or [''])[0].count('class="day"'), f'stations.html: {len(part)} headings for Holiday programming, or a menu of it elsewhere')
part = (part or [''])[0]
said = unescape(part.partition('<details')[0])
check(all(typeset(name) in said for _, name, *_ in HOLIDAYS), f'stations.html: a holiday missing from its sentence, {said}')
check({'holiday', *SEASONS} == {h[2] for h in HOLIDAYS if h[2]}, f"HOLIDAYS (tools/site_pages.py) has the seasons {sorted({h[2] for h in HOLIDAYS if h[2]})}, not {sorted({'holiday', *SEASONS})}")
menus = re.findall(r'<details class="day" id="([^"]+)"><summary>(.*?): ([\d,]+) uploads</summary>(.*?)</details>', part, re.S)
check([(at, unescape(name)) for at, name, *_ in menus] == [(at, typeset(name)) for at, name, season, *_ in HOLIDAYS if season], f'stations.html: menus for {[x[1] for x in menus]}')
order, lists = [typeset(heading(s)) for s in stations(week)], {}
for at, name, n, body in menus:
    own = lists[at] = {unescape(h): {unescape(i) for i in re.findall(re.escape(ARCHIVE) + r'([^"#?]+)"', ul)} for h, ul in re.findall(r'<h3>(.*?)</h3><ul class="plain">(.*?)</ul>', body, re.S)}
    check([*own] == [h for h in order if h in own] and own, f"stations.html, {name}: its stations are {[*own]}, not the dial's in its order")
    check(int(n.replace(',', '')) == len(set().union(*own.values())), f'stations.html, {name}: says {n} uploads, and links {len(set().union(*own.values()))}')
    check(re.sub(r'<h3>.*?</h3><ul class="plain">.*?</ul>', '', body, flags=re.S) == '', f'stations.html, {name}: something outside a station\'s list')
numbers = json.loads((ROOT / 'catalog' / 'numbers.json').read_text(encoding='utf-8'))
for season in ('holiday', *SEASONS):
    c, mine = json.loads((ROOT / 'catalog' / f'{season}.json').read_text(encoding='utf-8')), [h[0] for h in HOLIDAYS if h[2] == season]
    c = {k: v for k, v in c.items() if isinstance(v, dict)}
    if season == 'holiday':
        c['numbers'] = {'p': numbers['h']}  # 6925's Christmas and New Year's shows
    for s in TABLE['stations']:
        want = ids_in(c.get(s['key'], {})) if s['key'] in on else set()
        got = set().union(*(lists[at].get(typeset(heading(s)), set()) for at in mine if at in lists))
        check(not want - got, f"stations.html: {len(want - got)} of {s['call']}'s uploads in catalog/{season}.json aren't under its name ({sorted(want - got)[:3]})")
# what a line says: one name to an upload, its recordings in order of their dates, and a talk station's shows by their own days
made = {'s': [{'n': 'Suspense', 'i': 'a', 'e': ['x|9|Out for Christmas|1958-12-21|xm', 'y|9|Back for Christmas|1943-12-23', 'z|9|Russian New Year|1957-12-29|ny']}]}
got = [programs('midnight', made, kind) for kind in ('xm', 'ny')]
check(got == [{('Suspense', 'a'): ': Back for Christmas (1943); Out for Christmas (1958)'}, {('Suspense', 'a'): ': Russian New Year (1957)'}], f'stations.html: a series with two holidays as {got}')
made = {'sh': {'rc': {'n': 'Radio Caroline'}}, 'weeks': {'2027-12-20': [{'sh': 'rc', 'a': 5 * 86400, 'dt': day, 'p': [{'i': day, 'e': f'f|9|{title}'}]} for day, title in (
    ('1977-12-25', 'Stuart Russell'), ('1979-03-04', 'Christmas in March'), ('1979-06-01', 'Tom Anderson'))], '2027-06-07': [{'sh': 'rc', 'a': 0, 'dt': '1976-12-25', 'p': [{'i': 'June', 'e': 'f|9|Mark Lawrence'}]}]}}
got = on_the_day(next(s for s in TABLE['stations'] if s['key'] == 'am558'), made, *HOLIDAYS[-1][4:])
check([i for _, i in got] == ['1977-12-25', '1979-03-04'] and got['Radio Caroline', '1977-12-25'] == ': Stuart Russell (December 25, 1977)', f"stations.html: 558's Christmas as {got}")
got = [plainly(*x) for x in (('216042 A Christmas Eve [r 14575926]', "Miro's Band"), ("O HOLY NIGHT", "COLIN O'MORE And Aeolian Male Quartet"), ('Noël', 'caruso, enrico ; adam, adolphe ; church of the ascension choir'))]
check(got == [('Christmas Eve', "Miro's Band"), ('O Holy Night', "Colin O'More and Aeolian Male Quartet"), ('Noël', 'Enrico Caruso, Adolphe Adam, and Church of the Ascension Choir')], f'stations.html: old records as {got}')

# 6. What's kept off the air
jl = json.loads((ROOT / 'research' / 'jukebox' / 'left-out.json').read_text(encoding='utf-8'))
check(jl['sides'] - jl['plays'] == sum(jl['left out'].values()), f"left-out.json: {jl['sides']} sides, {jl['plays']} play, {sum(jl['left out'].values())} left out")
juke = json.loads((ROOT / 'catalog' / 'jukebox.json').read_text(encoding='utf-8'))
check(jl['plays'] == len(juke['e']), f"left-out.json: {jl['plays']} play, the Jukebox's catalog has {len(juke['e'])}")
held = set()
for p in ('research/jukebox/held.json', 'research/gramophone/held.json', 'research/library/held.json'):
    h = json.loads((ROOT / p).read_text(encoding='utf-8'))
    held |= set(h.get('ids') or []) | set(h.get('heard') or [])
held_files = [f.split('/', 1)[1] for f in json.loads((ROOT / 'catalog' / 'review' / 'held.json').read_text(encoding='utf-8'))['files']]
for name, text in texts.items():
    named = sorted(i for i in held if i and i in text)
    check(not named, f'{name}: names held recordings ({named[:3]})')
    check(not any(f in text for f in held_files), f'{name}: names a file held by hand')

# 8. Press: what there is to save, and what it counts
text, by = texts.get('press', ''), collections.Counter(s['band'] for s in TABLE['stations'] if s['key'] in on)
saves = re.findall(r'<figure class="save"><img src="([^"]+)" width="(\d+)" height="(\d+)" [^>]*><figcaption><a href="([^"]+)" download(?:="([^"]+)")?>', text)
check(len(saves) == text.count('<figure') == len(PICTURES) + len(LOGOS) + len(places), f'press.html: {len(saves)} things to save, not its pictures, its logos and one for each place on the dial')
for show, w, h, file, name in saves:
    b = (DIST / file).read_bytes() if (DIST / file).is_file() else b''
    size = struct.unpack('>II', b[16:24]) if b[:4] == b'\x89PNG' else next(((int.from_bytes(m[2]), int.from_bytes(m[1])) for m in [re.search(rb'\xff[\xc0\xc2]..\x08(..)(..)', b, re.S)] if m), (0, 1))
    check(size == (int(w), int(h)) and (name or file.rsplit('/', 1)[1]).startswith('needle-and-dial-'), f'press.html: {file} is {size}, not {w} by {h}, or its name doesn\'t say whose it is')
    small = webp(DIST / show)
    check(show == file or (abs(small[0] / max(small[1], 1) - size[0] / size[1]) < .01 and small[2] < 300_000), f'press.html: {show}, which shows {file}, is {small[:2]} in {small[2]} bytes: another shape, or too heavy')
left = {f.name for f in (DIST / 'icons' / 'press').iterdir()} - {x.rsplit('/', 1)[1] for show, _, _, file, _ in saves for x in (show, file)}
check(not left, f'icons/press/: {sorted(left)}, which the page doesn\'t have')
none = [s['call'] for s in TABLE['stations'] if on_dial(s, week) and not recordings(s['key'])]
check(not none, f'press.html: nothing of what {none} have is counted (recordings, in tools/site_pages.py)')
(many, hours, first), got = library(week), re.search(r'More than ([\d,]+), the oldest from (\d{4})\. Played end to end, they’d last more than (\w+) years', text)
check(got and 0 <= many - int(got[1].replace(',', '')) < 1000 and int(got[2]) == first and got[3] == ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight'][int(hours // 8766)],
      f'press.html: {many:,} recordings of {hours:,.0f} hours from {first} on, as {got and got[0]!r}')
check(f'{sum(by.values())} in all, with {by["AM"]} on AM, {by["FM"]} on FM, and {by["SW"]} on shortwave' in text, f'press.html: doesn\'t count the stations as the dial has them, {dict(by)}')
starts = {s['key']: s['start'] for s in TABLE['stations'] if s.get('start')}
starts['tree'] = min(m for m, runs in json.loads((ROOT / 'catalog' / 'fm879.json').read_text(encoding='utf-8'))['weeks'].items() if any(r['sh'] == 'tree' for r in runs))  # the later of the two pirates
for key, says in (('wemp', 'share 840 AM'), ('am1562', '1562 AM is in Dutch'), ('tree', 'up a redwood in Berkeley')):
    k = date_week(starts[key])
    check([says in press_page(k - n) for n in (2, 1, 0)] == [False, True, True], f'press.html: “{says}” there too soon, or not in time')

# A branch preview's pages ask not to be indexed even once the site is listed (tools/build.py passes listed=False).
import tempfile  # noqa: E402
from site_pages import write_pages  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    write_pages(pathlib.Path(tmp), listed=False)
    for f, _ in PAGES:
        p = Page()
        p.feed((pathlib.Path(tmp) / f'{f}.html').read_text(encoding='utf-8'))
        check([m.get('content') for m in p.metas if m.get('name') == 'robots'] == ['noindex'], f'{f}: a preview\'s copy without its noindex tag')

if problems:
    print('\n'.join(problems))
    sys.exit(1)
print(f'site pages: {len(texts)} pages, {len(linked):,} uploads credited, policies, links and counts check out')
