# SPDX-License-Identifier: MPL-2.0
"""Builds the site into dist/.

dist/index.html  the page; it fetches the schedule snapshots it needs from beside it
dist/weeks/       those snapshots, a file each: the one on air this week and any already drafted for later
                 weeks (see tools/snapshot.py), named by their content (audit A3)
dist/catalog.json the catalog as it stands in catalog/, which the tools and checks read
dist/audio/announcements/  the stations' approved announcements (audio/announcements, from tools/voices),
                 listed on the page by station and kind with where each one's voice ends
dist/audio/jingles/  the approved jingles (audio/jingles, from tools/jingles): legal IDs over a music bed
dist/audio/alerts/  the emergency alerts' recordings (audio/alerts, from tools/alerts.py): see docs/alerts.md
dist/audio/news/  the newscasts and the stations' weather that the page's weeks air (named in catalog/news.json and
                 catalog/weather.json, from the news-audio and weather-audio branches): see news_audio
dist/fonts/       the page's fonts (fonts/), self-hosted
dist/about.html, updates.html, stations.html, app.html, privacy.html, terms-of-use.html, press.html, 404.html  the site's pages
                 beside the radio (tools/site_pages.py)
dist/ratings.html  the owner's ratings book, which opens with its key alone and which no page links (tools/ratings.py)
dist/feed.xml, feed.css, favicon.ico  the Updates page's posts, for an RSS reader, and how a browser shows them (tools/feed.py)
dist/app.webmanifest, sw.js  what makes the site an app a phone or computer can install (tools/app.py)

ND_NOW=2026-12-01T12:00Z overrides the build's idea of now, for testing week changes.
--debug also writes dist/index-debug.html, with the event log on unless the address says
?debug=0, for testing on a phone, where adding ?debug=1 to the address is awkward.
--branch NAME makes dist/index.html (and index-debug.html) a preview of that branch, for the Preview a branch
workflow (audit O2): a line at the foot of the page says so, search engines are asked to leave it out, and it
never loads a newer build of the live site.
The preview and next pages below carry their weeks written in, so they also work opened as files.
--next also writes dist/next.html: the live page with any station the catalog has and the snapshots
don't yet (a new station, before its first week), and its levels, for trying it before it goes on air.
--preview also writes dist/preview.html: the same weeks with catalog/levels.json applied to all of
them, as it stands, the load gap and the longer station breaks (ndlib.GAP, ndlib.BREAK), any station
the catalog has and the snapshots don't yet (a new station, before its first week), and a banner
with a switch for the limiter, for listening to levels before they go on air (they do so only with a
new week's snapshot; see tools/snapshot.py).
"""
import datetime
import hashlib
from itertools import pairwise
import json
import os
import re
import shutil
import subprocess
import sys

import alerts  # noqa: E402
import page_weight  # noqa: E402
import promos  # noqa: E402
from ndlib import BREAK, EPOCH, GAP, ROOT, SITE, SNAPSHOTS, TABLE, bare, catalog_levels, crate_levels, date_week, engine_source, fault_script, fields_of, fill_page, follow, head_catalog, head_tags, in_effect, lean, load_snapshots, news_files, no_lineup, on_dial, page_css, page_template, poster_css, script_json, snapshot_hash, weather_files, talk_week, week_date, week_index, week_start, with_counter, with_policy
from ratings import write_ratings  # noqa: E402
from site_pages import popups, write_pages  # noqa: E402
from feed import write_feed  # noqa: E402

cat = head_catalog()
blob = json.dumps(cat, ensure_ascii=False, separators=(',', ':'))
(ROOT / 'dist').mkdir(exist_ok=True)
(ROOT / 'dist' / 'catalog.json').write_text(blob, encoding='utf-8')

now = datetime.datetime.fromisoformat(os.environ['ND_NOW'].replace('Z', '+00:00')) if os.environ.get('ND_NOW') else datetime.datetime.now(datetime.timezone.utc)
k = week_index(now)
snaps = load_snapshots()
# This week's snapshot and any drafted for later weeks. With no snapshots at all (a fresh
# clone), the catalog itself stands in, from the first week.
cur = in_effect(snaps, k)
page = [cur] + [s for w, s in snaps if w > k and s is not cur] if snaps else [{'from': week_date(0), 'exclude': [], 'catalog': cat}]
# Each week's promo windows (tools/promos.py), from its own snapshot, so a promo names only what that week plays. Every
# week carries its own, an empty one included, so a later week never keeps the one before's.
page = [dict(s, catalog=dict(s['catalog'], pw=promos.windows(date_week(s['from']), s['catalog']))) for s in page]
# Spacing across the week boundary (src/engine.js spacingBefore, tools/tails.js): what each program station started
# late in the week before this week and the next two, worked out from the committed snapshots, goes on the page's
# first week, so a program from late on a Sunday isn't played again early the Monday after. Each week's schedule is
# then the same whichever build carries it.
if snaps:
    tails = subprocess.run(['node', str(ROOT / 'tools' / 'tails.js'), str(k), str(k + 2)], capture_output=True, text=True, check=True)
    page[0] = dict(page[0], before=json.loads(tails.stdout))


def build_id():
    # Short commit plus build time, shown in the debug log; '+' means src/, catalog/ or snapshots/ had uncommitted changes.
    try:
        git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        sha, dirty = git('rev-parse', '--short', 'HEAD'), git('status', '--porcelain', '--', 'src', 'catalog', 'snapshots')
    except Exception:
        sha, dirty = 'nogit', ''
    return f"{sha}{'+' if dirty else ''} {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M}Z"


def announcements():
    """The approved takes in audio/announcements, copied to dist/, by station: legal IDs and sweepers, each
    with its file (named by its content, so a new take is never an old one from a cache) and where its
    voice ends. A take waiting for approval stays off the air. The newscasts' takes too, under their service's key
    (fmt news: NND News Radio's, nnd, and WEMP News', which WEMP names in src/stations.json news): the opens and
    closes the page joins around a day's newscast (src/page/06-sounds.js newsPick), WEMP News' giving the time."""
    src = ROOT / 'audio' / 'announcements'
    if not (src / 'manifest.json').exists():
        return {}
    out, waiting = {}, []
    for st in json.loads((src / 'manifest.json').read_text(encoding='utf-8'))['stations']:
        for c in st['clips']:
            if not c.get('approved'):
                waiting.append(f"{st['call']} {c['id']}")
                continue
            body = (src / c['file']).read_bytes()
            dst = ROOT / 'dist' / 'audio' / 'announcements' / c['file']
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(body)
            # By kind: legal IDs, sweepers (the Jukebox's year lines among them), the please-stand-by (trouble), and the promos with what the page joins
            # to them (src/engine.js promoTake): each promo's line and zone, the opener, each name's key; where its voice
            # starts too (v0), so the page joins two takes a breath apart; and the newscasts' opens and closes (news), joined the same way.
            # An introduction's parts (introTake) are joined so too: its town (from), its year (aired) and what's said after them (after), each by its key.
            kind = {'legal': 'legal', 'promo': 'promo', 'opener': 'opener', 'name': 'names', 'trouble': 'trouble', 'signon': 'signon', 'signoff': 'signoff',
                    'open': 'news', 'close': 'news', 'wxopen': 'news', 'wxclose': 'news', 'from': 'from', 'aired': 'aired', 'after': 'after'}.get(c['kind'], 'sweeper')
            out.setdefault(st['key'], {}).setdefault(kind, []).append(
                {'id': c['id'], 'file': f"audio/announcements/{c['file']}?v={hashlib.sha256(body).hexdigest()[:10]}", 'end': c['voice'][1], **({'yr': c['year']} if c.get('year') else {}),
                 **({'v0': c['voice'][0]} if kind in ('promo', 'opener', 'names', 'news', 'from', 'aired', 'after') else {}), **({'p': c['promo'], 'z': c.get('zone', '')} if kind == 'promo' else {}),
                 **({'nm': c['name']} if kind in ('names', 'from', 'aired', 'after') else {})})
    # A newscast's takes are a news service's, not a station's: no legal ID to miss.
    bare = [st['call'] for st in json.loads((src / 'manifest.json').read_text(encoding='utf-8'))['stations'] if st.get('fmt') != 'news' and not out.get(st['key'], {}).get('legal')]
    print('announcements:', sum(len(v) for k in out.values() for v in k.values()), 'approved takes for', len(out), 'stations'
          + (f"; waiting for approval: {', '.join(waiting)}" if waiting else '') + (f"; no legal ID yet, so the chime alone at the top of the hour: {', '.join(bare)}" if bare else ''))
    # Jingles: a station's legal IDs over its music bed. A station with any approved jingle airs its legal
    # IDs in turn at the top of the hour (top), each as its jingle where it has an approved one and as the
    # voice alone where it doesn't: a line too long for its bed (voice_only), or a jingle awaiting approval.
    jsrc, jn, jwait, plain = ROOT / 'audio' / 'jingles', 0, [], []
    if (jsrc / 'manifest.json').exists():
        for st in json.loads((jsrc / 'manifest.json').read_text(encoding='utf-8'))['stations']:
            got = {}
            for c in st['clips']:
                if not c.get('approved'):
                    jwait.append(f"{st['call']} {c['id']}")
                    continue
                body = (jsrc / c['file']).read_bytes()
                dst = ROOT / 'dist' / 'audio' / 'jingles' / c['file']
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(body)
                got[c['legal']] = {'id': c['id'], 'file': f"audio/jingles/{c['file']}?v={hashlib.sha256(body).hexdigest()[:10]}", 'end': c['seconds'], 'jingle': True}
                jn += 1
            a = out.get(st['key'], {})
            if got and a.get('legal'):
                a['top'] = [got.get(x['id'], x) for x in a['legal']]
                plain += [f"{st['call']} {x['id']}" for x in a['legal'] if x['id'] not in got]
                bd = st['bed']  # credited on the page, under the rights
                a['bed'] = ', '.join(str(x) for x in (bd['title'], bd['creator'], bd.get('year')) if x)
        print('jingles:', jn, 'approved for', sum(1 for k in out.values() if k.get('top')), 'stations'
              + (f"; waiting for approval: {', '.join(jwait)}" if jwait else '')
              + (f"; the voice alone in its turn at the top of the hour: {', '.join(plain)}" if plain else ''))
    # Sounders: a newscast's opens over its sounder (tools/jingles/beds.py sounders). Each approved one airs in its open's
    # place, under the same id, the whole of it, music and voice, before the day's stories (src/page/06-sounds.js
    # newsPick); an open without one airs as the voice alone.
    ssrc, sn, swait = ROOT / 'audio' / 'sounders', 0, []
    if (ssrc / 'manifest.json').exists():
        for st in json.loads((ssrc / 'manifest.json').read_text(encoding='utf-8'))['stations']:
            got = {}
            for c in st['clips']:
                if not c.get('approved'):
                    swait.append(f"{st['call']} {c['id']}")
                    continue
                body = (ssrc / c['file']).read_bytes()
                dst = ROOT / 'dist' / 'audio' / 'sounders' / c['file']
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(body)
                got[c['id']] = {'id': c['id'], 'file': f"audio/sounders/{c['file']}?v={hashlib.sha256(body).hexdigest()[:10]}", 'end': c['seconds'], 'sounder': True}
            a = out.get(st['key'], {})
            sn += sum(1 for x in a.get('news', []) if x['id'] in got)
            if got and a.get('news'):
                a['news'] = [got.get(x['id'], x) for x in a['news']]
        print('sounders:', sn, 'approved, each in its open\'s place' + (f"; waiting for approval: {', '.join(swait)}" if swait else ''))
    return out


shutil.rmtree(ROOT / 'dist' / 'audio', ignore_errors=True)
shutil.rmtree(ROOT / 'dist' / 'jukebox', ignore_errors=True)  # the Jukebox's weekly records, written again below
shutil.rmtree(ROOT / 'dist' / 'weeks', ignore_errors=True)  # the page's weeks, likewise
# The page's typeface, served from beside it (fonts/: Archivo, under the SIL Open Font License).
shutil.rmtree(ROOT / 'dist' / 'fonts', ignore_errors=True)
shutil.copytree(ROOT / 'fonts', ROOT / 'dist' / 'fonts')
# The stations' posters (posters/, printed by tools/posters.py).
shutil.rmtree(ROOT / 'dist' / 'posters', ignore_errors=True)
shutil.copytree(ROOT / 'posters', ROOT / 'dist' / 'posters', ignore=shutil.ignore_patterns('*.md'))
# The site's icons and the picture a shared link shows (icons/, made by tools/logo.py and tools/icons.js, audit C5).
shutil.rmtree(ROOT / 'dist' / 'icons', ignore_errors=True)
shutil.copytree(ROOT / 'icons', ROOT / 'dist' / 'icons')
# Everything the build writes into the page's scripts is JSON from script_json, with every '<' escaped (audit S5), and
# goes in with fill_page, in one pass over the template (page_html, below).
TAKES = announcements()
ann = script_json(TAKES)


def news_audio(cats):
    """The newscasts the page's weeks air (catalog/news.json, each week's in its snapshot: ndlib.news_week) and the
    stations' weather (catalog/weather.json, ndlib.weather_week), copied to dist/audio/news/ from audio/news/, which the
    build fills from the news-audio and weather-audio branches, where the runs that record them keep them, or from the
    copy the site serves (tools/news/store.py; audio/news/ itself isn't committed), each named by its content as the takes
    are, and checked against its name. A week that names a recording the build can't find isn't published: its station
    would play the interval signal in its place. The site on the air keeps the build before, until the recording is there
    (docs/runbook.md)."""
    sys.path.insert(0, str(ROOT / 'tools' / 'news'))
    import store  # noqa: E402
    src, dst = ROOT / 'audio' / 'news', ROOT / 'dist' / 'audio' / 'news'
    for key, files, what, branch in (('news', news_files, 'newscasts', store.BRANCH), ('weather', weather_files, 'weather reports', 'weather-audio')):
        want = set().union(*(files(c) for c in cats)) if cats else set()
        if not want:
            continue
        missing, err = sorted(f for f in want if not (src / f).is_file() or not store.as_named(f, (src / f).read_bytes())), ''
        if missing:
            missing, err = store.get(missing, src, (branch, store.SITE))
        if missing:
            sys.exit(f"{key}: {len(missing)} of the {len(want)} {what} the page's weeks name are neither on the {branch} branch nor on the site, as their names say: "
                     f"{', '.join(missing[:5])}{' …' if len(missing) > 5 else ''}{f' ({err})' if err else ''}. docs/runbook.md says what to do")
        dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(want):
            shutil.copyfile(src / f, dst / f)
        days = sorted({dy for c in cats for dy in (c.get(key) or {}).get('d', {})})
        print(f'{key}:', len(want), what, 'for', ', '.join(days) if len(days) < 9 else f'{days[0]} to {days[-1]}')


news_audio([s['catalog'] for s in page] + ([cat] if {'--preview', '--next'} & set(sys.argv[1:]) else []))
# The emergency alerts (tools/alerts.py, docs/alerts.md): those of the next months, for the page to break into its
# programs with, and their recordings, copied to dist/audio/alerts/. One whose recording isn't of its copy stays off the air.
ALERTS, files, waiting = alerts.on_air(now)
for f in files:
    (ROOT / 'dist' / 'audio' / 'alerts').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / 'audio' / 'alerts' / f, ROOT / 'dist' / 'audio' / 'alerts' / f)
print('alerts:', sum(map(len, ALERTS.values())), 'to come or just past' + (f"; not recorded as their copy stands: {', '.join(waiting)}" if waiting else ''))
ALERTS = script_json(ALERTS)
# Licences and credits for the cards (tools/rights.py, audit C3): the items under a Creative Commons licence, and the
# licences' names and links.
rp = ROOT / 'catalog' / 'rights.json'
rj = json.loads(rp.read_text(encoding='utf-8')) if rp.exists() else {}
rights = script_json({'licences': rj.get('licences', {}), 'items': rj.get('items', {})})
# The page: src/index.template.html, with its own script (src/page/, its parts joined: ndlib.page_template) written in
# where it says __PAGE__ (audit M9), and served without the source's comments (ndlib.lean, audit P10).
tpl = lean(page_template())
# The schedule engine (src/engine/, its parts joined: ndlib.engine_source) goes in whole, between the markers
# tools/test_playback.js finds in a built page, with its station table (src/stations.json) written in where the engine
# require()s it (audit M2). The engine is code, written in as it is: it may not hold the sequences that would end its
# script element or keep it from ending.
engine = bare(engine_source())
REQUIRE = "require('./stations.json')"
assert engine.count(REQUIRE) == 1 and not any(x in engine.lower() for x in ('</script', '<!--', '<script'))
ENGINE = '// ==ENGINE==\n' + engine.replace(REQUIRE, script_json(TABLE)) + '// ==/ENGINE=='


def page_html(weeks, build, debug=False, preview=None):
    """The page: the template with the engine, its weeks (inline_for: each written in, or its file's name, which the
    head asks for as it is read), the announcements, the credits, the pop-ups, the footer's links to the site's accounts, the build's name, whether the debug log is on, whether
    the installed app keeps a copy of the site (offline, in src/site.json), where it hears how many are listening (listeners, in the same file; a preview's own, apart from the site's), what tells the site of a failure (fault_script), and a preview's note (or none) written in. Search engines may list only the live page, and that only once src/site.json says so
    (audit C5): a preview or a debug copy, never; and only the live page counts its visits (with_counter). Last, the page's
    content policy, with its own scripts' hashes (audit S4)."""
    assert re.fullmatch(r'[0-9A-Za-z+ :.-]+', build), build  # it goes in a quoted string as it is
    live = preview is None and not debug
    listed = SITE['listed'] and live
    files = [w['src'] for w in weeks if 'src' in w]
    assert all(re.fullmatch(r'weeks/[0-9a-f]{16}\.json', f) for f in files), files  # the head asks for each as it is
    html = fill_page(tpl, {'__HEAD__': head_tags(listed), '__POSTERS__': poster_css() + '\n' + page_css(), '__ENGINE__': ENGINE, '__CATALOG__': script_json(weeks), '__ANNOUNCE__': ann, '__RIGHTS__': rights, '__ALERTS__': ALERTS, '__POPUPS__': script_json(POPUPS), '__FOLLOW__': follow(),
                                       '__BUILD__': build, '__DEBUG__': 'true' if debug else 'false', '__KEEP__': 'true' if SITE['offline'] else 'false',
                                       '__LISTENERS__': script_json({'at': SITE['listeners'] if live else SITE['listeners'].replace('.', '-preview.', 1), 'site': SITE['url'].rstrip('/')} if SITE['listeners'] else None), '__FAULTS__': fault_script(build, live), '__PREVIEW__': script_json(preview)})
    return with_policy(with_counter(html) if live else html)


# Later snapshots go on the page as just the stations, and the items' levels, that differ from the one
# before; an item whose levels went away is listed as null.
def changed_levels(a, b):
    la, lb = a.get('levels') or {}, b.get('levels') or {}
    return {k: lb.get(k) for k in sorted(set(la) | set(lb)) if la.get(k) != lb.get(k)}


# Mission Control's tapes air by the clock alone (tools/feed_airing.js), so a page needs the levels of only the
# tapes that air in its weeks, and two weeks more in case a weekly rebuild is missed; the others' (most of 384
# tapes, about 300 bytes each) stay in the snapshots. Programs and short pieces air any week: theirs all stay.
# Every week keeps the same window, three weeks from its Monday, whatever else the page carries (audit A11, 8 Dec
# 2026): a tape's levels set how long it plays, and so the fill after it in the feed's pass, and before this a week
# that had the next on the page kept a window of one week, so Saturday's publish changed Mission Control's week
# under its listeners. From the week of 14 Dec (schedule.feedEnds) a week carries, too, where each tape ends in its
# slot as its snapshot plays it (feed_airing.js ends), so its week is the snapshot's whatever levels it carries.
FEED_ENDS = date_week(TABLE['schedule']['feedEnds']['from'])


def airing_only(weeks):
    out, at = [], lambda k: (week_start(k) - EPOCH).total_seconds()  # a week's start, in seconds from EPOCH
    node = lambda q: json.loads(subprocess.run(['node', str(ROOT / 'tools' / 'feed_airing.js')], input=json.dumps(q), capture_output=True, text=True, check=True).stdout)  # noqa: E731
    for s in weeks:
        mc = (s.get('catalog') or {}).get('mission')
        if not mc or not s.get('levels'):
            out.append(s); continue
        k = date_week(s['from'])
        keep = {tuple(x) for x in node({'catalog': s['catalog'], 'windows': [[at(k), at(k + 3)]]})[0]}
        tapes = {(m['i'], t.split('|')[0]) for m in mc.get('m', []) for t in m['t']}
        cat = s['catalog'] if k < FEED_ENDS else dict(s['catalog'], mission=dict(mc, ends=node({'catalog': s['catalog'], 'levels': s['levels'], 'gap': s.get('gap', 0), 'brk': s.get('brk', 0), 'ends': True})))
        out.append(dict(s, catalog=cat, levels={item: {f: v for f, v in files.items() if (item, f) not in tapes or (item, f) in keep} for item, files in s['levels'].items()}))
    return out


# A week's file carries the levels of only the files its catalog names (6 Dec 2026). A snapshot keeps the levels of
# every file of each Archive item it plays, and an old-time radio set holds hundreds of episodes of which a week's crate
# takes a few: the week of 7 Dec's file was 768 KB compressed, 62% of it levels, 20,191 files' of which its catalog names
# 7,384. A file stays where its name is one of the catalog's fields (a line's, split at its bars) anywhere in the week:
# one an item doesn't play that week but another names keeps a few bytes more, never fewer than the engine needs. The
# snapshots keep them all. After crates_out, which takes the Jukebox's records and their levels into a file of their own.
def named_only(weeks):
    out = []
    for s in weeks:
        lv = s.get('levels')
        if not lv:
            out.append(s)
            continue
        named = fields_of(s.get('catalog') or {}, set())
        keep = {}
        for item, files in lv.items():
            fs = {f: v for f, v in files.items() if f in named} if isinstance(files, dict) else None
            if fs:
                keep[item] = fs
        out.append(dict(s, levels=keep))
    return out


# A week's levels go on the page packed, each item's as a list in the order the page reads them (tools/pack_levels.js;
# audit P5, 8 Dec 2026), not keyed by file name: the names are in the week's catalog already. The week of 7 Dec's
# file was 536 KB compressed, 45% of it levels and most of that the names; packed, it is 405 KB. A later week's
# levels then go on the page as the items whose lists differ from the week before's (changed_levels), each list in
# the order of its own week's catalog, which the page has merged by then. After named_only, last.
def packed(weeks):
    todo = [s for s in weeks if s.get('levels')]
    if not todo:
        return weeks
    r = subprocess.run(['node', str(ROOT / 'tools' / 'pack_levels.js')], input=json.dumps([{'catalog': s['catalog'], 'levels': s['levels']} for s in todo]),
                       capture_output=True, text=True, encoding='utf-8', check=True)
    lists = iter(json.loads(r.stdout))
    return [dict(s, levels=next(lists)) if s.get('levels') else s for s in weeks]


# The Jukebox's records go beside the page, a file a week (dist/jukebox/), which the page fetches once it's up
# (loadCrates in the template): a year's records, up to some 1,600, would add a third to the page. In the page
# the week's catalog keeps only the year (y), how many (n) and the file (src, named by its content so a browser's
# copy of an older week is never taken for it); their levels go in the file too.
def crates_out(weeks):
    out = []
    for s in weeks:
        jb = (s.get('catalog') or {}).get('jukebox')
        if not jb or not jb.get('e'):
            out.append(s)
            continue
        crate, kept = crate_levels(s.get('levels') or {}, {e.split('|')[0] for e in jb['e']}, s['catalog'])
        body = json.dumps({'y': jb['y'], 'e': jb['e'], 'levels': crate}, ensure_ascii=False, separators=(',', ':'))
        name = f"jukebox/{hashlib.sha256(body.encode()).hexdigest()[:16]}.json"
        (ROOT / 'dist' / 'jukebox').mkdir(parents=True, exist_ok=True)
        (ROOT / 'dist' / name).write_text(body, encoding='utf-8')
        stub = {'k': 'jukebox', 'y': jb['y'], 'n': len(jb['e']), 'src': name}
        out.append(dict(s, catalog=dict(s['catalog'], jukebox=stub), levels=kept))
    return out


# This week's schedule and the weeks drafted after it go beside the page too, a file a week (dist/weeks/), which the
# page fetches as it starts, its head asking for them (audit A3, 4 Dec): written in, they were two thirds of the page,
# sent again with every build, and the weeks up to Christmas would have made it a megabyte. In the page each keeps
# its Monday (from), which tools/site_check.py reads, and its file (src, named by its content as the Jukebox's are).
def weeks_out(slim):
    out = []
    for s in slim:
        body = json.dumps(s, ensure_ascii=False, separators=(',', ':'))
        name = f"weeks/{hashlib.sha256(body.encode()).hexdigest()[:16]}.json"
        (ROOT / 'dist' / 'weeks').mkdir(parents=True, exist_ok=True)
        (ROOT / 'dist' / name).write_text(body, encoding='utf-8')
        out.append(dict({'from': s['from'], 'src': name}, **({'parts': s['parts']} if s.get('parts') else {})))
    return out


# Each station's records go in a file of their own beside the page too, dist/parts/, named by its content (audit P5,
# 8 Dec 2026, the owner's call): the week's file keeps what the stations share (the promo windows, the ads, Christmas and New
# Year's, the Jukebox's stub) and names each station's part, so the page plays a station once its own file is in, not
# after the whole week. A part unchanged from the week before is the same file, fetched once. Each part's levels are
# packed against the part read alone, and the week's own against its shared lists (tools/pack_levels.js split,
# src/engine.js packPart), the reading the page unpacks with. Every week's file is whole: no week rests on the one
# before it, as a later week did when it carried only what changed.
def parts_out(weeks):
    r = subprocess.run(['node', str(ROOT / 'tools' / 'pack_levels.js')], input=json.dumps({'split': [{'catalog': s['catalog'], 'levels': s.get('levels') or {}} for s in weeks]}),
                       capture_output=True, text=True, encoding='utf-8', check=True)
    out = []
    for s, sp in zip(weeks, json.loads(r.stdout), strict=True):
        cat, names = dict(sp['core']['catalog']), []
        for part in sp['parts']:
            body = json.dumps(part, ensure_ascii=False, separators=(',', ':'))
            name = f"parts/{hashlib.sha256(body.encode()).hexdigest()[:16]}.json"
            (ROOT / 'dist' / 'parts').mkdir(parents=True, exist_ok=True)
            (ROOT / 'dist' / name).write_text(body, encoding='utf-8')
            cat[part['k']] = {'src': name}
            names.append(name)
        out.append(dict({k: v for k, v in s.items() if k not in ('catalog', 'levels', 'partial')}, catalog=cat, levels=sp['core']['levels'], parts=names))
    return out


def changed_catalog(a, b):
    """A later week's catalog on the page: each station's that changed from the week before, and null for one the week
    before had and this one hasn't (the Christmas programs on 4 Jan 2027), which the page then drops: without it, the
    page kept it into the week."""
    return dict({k: v for k, v in b['catalog'].items() if a['catalog'].get(k) != v}, **{k: None for k in a['catalog'] if k not in b['catalog']})


def inline_for(weeks, files=False):
    """The page's weeks: this week's whole, the later ones as what changed from the week before; written in, or with
    files, each in a file of its own beside the page (weeks_out)."""
    weeks = named_only(crates_out(airing_only(weeks)))
    if files:  # beside the page: each week whole, each station's records a part of their own (parts_out)
        return weeks_out(parts_out(weeks))
    weeks = packed(weeks)
    slim = [weeks[0]] + [dict({'from': b['from'], 'exclude': b['exclude'], 'partial': True, 'catalog': changed_catalog(a, b)}, **({'levels': changed_levels(a, b)} if changed_levels(a, b) else {}), **({'gap': b.get('gap', 0)} if b.get('gap', 0) != a.get('gap', 0) else {}), **({'brk': b.get('brk', 0)} if b.get('brk', 0) != a.get('brk', 0) else {})) for a, b in pairwise(weeks)]
    return slim


def on_air(t):
    """The stations on the air at a moment (in seconds since 1970) by the weeks the page has: those whose first week has
    come, a talk station only with a lineup."""
    s = next((s for s in reversed(page) if week_start(date_week(s['from'])).timestamp() <= t), page[0])
    w = date_week(s['from'])
    return {st['key'] for st in TABLE['stations'] if st['key'] in s['catalog'] and on_dial(st, w)} - {st['key'] for st in no_lineup(s['catalog'], w)}


BUILD = build_id()
POPUPS = popups()
catalog = inline_for(page, files=True)
# Each week names its draft, the hash of its snapshot file (snap), which tools/site_check.py compares with main's: a
# week drafted again reads as unpublished until the page carries the new draft (audit O11, 14 Dec 2026).
DRAFTS = {p.stem: snapshot_hash(p.read_bytes()) for p in SNAPSHOTS.glob('*.json')}
catalog = [dict(w, snap=DRAFTS[w['from']]) if w['from'] in DRAFTS else w for w in catalog]
# --branch NAME: the page as a preview of that branch, published beside the live site (tools/pages.py)
BRANCH = sys.argv[sys.argv.index('--branch') + 1] if '--branch' in sys.argv[1:-1] else None
LABEL = {'note': f"A preview of the branch {BRANCH}, built {BUILD}: not the live site, and gone once the branch is.", 'limiter': False} if BRANCH else None
html = page_html(catalog, BUILD, preview=LABEL)
# Beside the page, its build: an open page asks for it every ten minutes, and loads a newer one (audit A2, 3 Dec). One
# that's playing doesn't until it's turned off, so its pop-ups are here too, for it to show (src/page/19-popup.js): a
# station's once this build has the week that puts it on the air.
(ROOT / 'dist' / 'version.json').write_text(json.dumps({'build': BUILD, 'popups': [p for p in POPUPS if set(p['stations']) <= on_air(p['at'])]}, ensure_ascii=False) + '\n', encoding='utf-8')
# The site's own domain (src/site.json), for GitHub Pages, which reads it from CNAME at the site's root. CI replaces
# gh-pages whole on every publish, so the file comes with each build, or the domain would fall off at the next one.
HOST = SITE['url'].split('/')[2]
if not HOST.endswith('.github.io'):
    (ROOT / 'dist' / 'CNAME').write_text(HOST + '\n', encoding='utf-8')
(ROOT / 'dist' / 'index.html').write_text(html, encoding='utf-8')
# Beside it, the site's pages (tools/site_pages.py, 6 Dec 2026): About, Updates, Stations, the app's and the fine print.
PAGE_BYTES = write_pages(ROOT / 'dist', live=not BRANCH, listed=SITE['listed'] and not BRANCH)  # a branch preview's pages: never listed, nor counted
# And the owner's, the ratings book (tools/ratings.py), which opens with its key alone.
write_ratings(ROOT / 'dist', live=not BRANCH)
# And its feed, the Updates page's posts for an RSS reader (tools/feed.py).
FEED_POSTS = write_feed(ROOT / 'dist')
# Last, what makes the site an app (tools/app.py), as it lists each file above that the installed app keeps.
from app import write_app  # noqa: E402
from pages import slug  # noqa: E402
APP = write_app(ROOT / 'dist', catalog, TAKES, slug(BRANCH) if BRANCH else '')
if '--debug' in sys.argv[1:]:
    (ROOT / 'dist' / 'index-debug.html').write_text(page_html(catalog, BUILD, debug=True, preview=LABEL), encoding='utf-8')
if '--preview' in sys.argv[1:]:
    lv_path = ROOT / 'catalog' / 'levels.json'
    # and any station the catalog has that the snapshots don't yet (a new one, before its first week), so it can be heard
    weeks = [dict(s, catalog=dict(s['catalog'], **{k: v for k, v in cat.items() if k not in s['catalog']}), gap=GAP, brk=BREAK) for s in page]
    weeks = [dict(s, levels=catalog_levels(s['catalog'])) for s in weeks]
    made = json.loads(lv_path.read_text(encoding='utf-8')).get('made') or ''
    when = datetime.date.fromisoformat(made).strftime('%-d %b') if made else ''
    note = (f"The new levels (catalog/levels.json{' of ' + when if when else ''}), a {GAP} s load gap before each recording and {BREAK} s station breaks, on this week's schedule. "
            "Trims and gaps change some lengths, so it won't match the live site minute for minute. Use Chrome or Firefox on a computer: an iPhone can't set levels.")
    (ROOT / 'dist' / 'preview.html').write_text(page_html(inline_for(weeks), build_id() + ' preview', preview={'note': note}), encoding='utf-8')
    print('preview: levels for', sum(len(v) for s in weeks for v in (s.get('levels') or {}).values()), 'files in', ', '.join(s['from'] for s in weeks))
if '--preview' in sys.argv[1:] and (ROOT / 'research' / 'library' / 'clocks_imus.json.gz').exists():
    # dist/listen/: the seventh survey pass's listening page (research/wemp/listen.py), for checking by ear where its
    # measurements put WEMP's shows' breaks. It plays the Archive's files, as the radio does, so it lives on the site.
    subprocess.run([sys.executable, str(ROOT / 'research' / 'wemp' / 'listen.py'), '--out', str(ROOT / 'dist' / 'listen')], check=True)
if '--preview' in sys.argv[1:] and (ROOT / 'research' / 'spots' / 'page.py').exists():
    # dist/listen/spots.html and spots-kotw.html: the commercials and announcements for WEMP's breaks and KOTW's, to hear
    # and to mark any to leave out
    subprocess.run([sys.executable, str(ROOT / 'research' / 'spots' / 'page.py'), '--out', str(ROOT / 'dist' / 'listen')], check=True)
if '--preview' in sys.argv[1:] and (ROOT / 'research' / 'easter' / 'picks.json').exists():
    # dist/listen/easter.html: Easter's programs (catalog/easter.json), to hear before they air
    subprocess.run([sys.executable, str(ROOT / 'research' / 'easter' / 'listen.py'), '--out', str(ROOT / 'dist' / 'listen')], check=True)
if '--preview' in sys.argv[1:] and (ROOT / 'research' / 'library' / 'sermons.json').exists():
    # dist/listen/sermons.html: the Gramophone's sermons, to hear before they air
    subprocess.run([sys.executable, str(ROOT / 'research' / 'library' / 'listen.py'), '--out', str(ROOT / 'dist' / 'listen')], check=True)
if '--preview' in sys.argv[1:] and (ROOT / 'research' / 'kotw' / 'clips.py').exists():
    # dist/listen/kotw.html and wemp.html: short clips of the places 840's drafted weeks stop their shows, to spot-check by ear
    for station in ('kotw', 'wemp'):
        subprocess.run([sys.executable, str(ROOT / 'research' / 'kotw' / 'clips.py'), '--station', station, '--out', str(ROOT / 'dist' / 'listen')], check=True)
if '--next' in sys.argv[1:]:
    # dist/next.html: the live page with the stations the catalog has and the snapshots don't yet (a new station,
    # before its first week) on the dial, with their levels, for trying them on a phone before they go on the air. One whose
    # weeks are laid out one by one (a talk station's: 87.9 and 558) plays its first, on the same days and hours.
    table = {st['key']: st for st in TABLE['stations']}
    new = {key: cat[key] for key in cat if all(key not in s['catalog'] for s in page)}
    for key in new:
        if table.get(key, {}).get('type') == 'talk':
            lib = json.loads((ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8'))
            new[key] = talk_week(lib, date_week(min(lib['weeks'])))
    extra = catalog_levels(new)
    weeks = [dict(s, catalog=dict(s['catalog'], **new), levels=dict(s.get('levels') or {}, **extra)) for s in page]
    called = [f"{st['f']} {st['band']}" if st.get('free') else f"{st['name']} ({st['call']}, {st['f']} {st['band']})" for st in (table[key] for key in new if key in table)]
    many = len(called) > 1
    note = (f"{' and '.join(called)} {'aren’t' if many else 'isn’t'} on the live site yet: this copy adds {'their first weeks' if many else 'its first week'} to this week's schedule. "
            if called else 'Nothing here is new. ') + 'Everything else is the live schedule.'
    (ROOT / 'dist' / 'next.html').write_text(page_html(inline_for(weeks), build_id() + ' next', preview={'note': note, 'limiter': False}), encoding='utf-8')
    print('next: adds', ', '.join(new) or 'nothing', 'with levels for', sum(len(v) for v in extra.values()), 'files')
print('catalog bytes', len(blob.encode()), 'sha256', hashlib.sha256(blob.encode()).hexdigest()[:16])
print('week', k, '(' + week_date(k) + '); snapshots on the page:', ', '.join(s['from'] for s in page))
print('pages:', ', '.join(f'{n} {b} bytes' for n, b in PAGE_BYTES.items()))
print('feed:', FEED_POSTS, 'post' if FEED_POSTS == 1 else 'posts')
print('app: keeps', *(('nothing (offline, in src/site.json)',) if not APP[0] else (APP[0], 'files,', APP[1], 'bytes')))
print('html bytes', len(html.encode()), '| weeks beside it:', ', '.join(f"{w['from']} {(ROOT / 'dist' / w['src']).stat().st_size} bytes" for w in catalog))
print(*page_weight.report(ROOT / 'dist')[0], sep='\n')  # audit P10; the check of its own in tools/ci.js warns when one is over its budget
