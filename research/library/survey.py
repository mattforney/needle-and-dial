#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Library survey: what the Internet Archive holds to add to the original ten stations (Matt's call, 4 Dec 2026).

The ten play the libraries chosen in the browser on 25 Nov (research/prototype/README.md): the five old-time radio
stations six series each and seven to fourteen episodes a series, Story Hour 55 stories, Nocturne 37 works, the
Taper's Section 11 concerts, Free Form 97 tracks and the Gramophone 195 records. So a program airs six to eight times
a week, and a record or a track fifteen to twenty-odd. This lists what could join each library, from the sources each
plays now and under the rights its card states (src/stations.json), for Matt to pick from.

Runs on GitHub's servers (library-survey.yml, a job for each part), since the Archive isn't reachable from where the
catalogs are planned. Each part writes two files beside this script:

  otr          the five old-time radio stations (Whodunit, Midnight, Rocket, Prairie, Laugh Line): every episode in the
               Old Time Radio Researchers' sets of the series they play, and in the sets of candidate series for each
               (SERIES); and every OTRR item on the Archive
  storytime    LibriVox's collections of short stories in English: every story, with its author and length
  poems        LibriVox's Short Poetry Collections in English, for Story Hour's poems (6 Dec): every poem, with its poet
               and length
  sacred       the Great 78 Project's sacred records dated 1926 or earlier, for the Gramophone's Sunday-morning hour (6 Dec):
               files, lengths, label, performers, with the 28 it holds as sacred
  nocturne     Musopen's recordings: every work in the collection Nocturne plays from, and in Musopen's other items
  tapers       the Live Music Archive's most downloaded shows, four for each of the 150 most downloaded artists:
               tracks, lengths, venue, source, and whether the show is stream-only (which keeps it off the air)
  freeform     the netlabels' most downloaded albums under a Creative Commons licence: tracks, lengths, licence
  freeformmore the netlabels' albums past the first 450, in Free Form's sound (5 Dec): tracks, lengths, licence
  classicalmore Creative Commons recordings of classical works, for Nocturne (5 Dec): tracks, lengths, licence
  nocturnesources every item of the Creative Commons sources classicalmore found, read whole (5 Dec)
  storyauthors Story Hour's stories credited to "Various" or no one (8 Dec): each one's writer, from LibriVox's catalog
               page for its collection
  gramophone   the Great 78 Project's most downloaded records dated 1926 or earlier that aren't in the catalog, the
               Christmas records or the holds: files, lengths, label, performers. A record published in 1926 is public
               domain in the US from 1 Jan 2027 (the Music Modernization Act: 100 years for those of 1923 to 1946)
  nightnews, nighttalk, dayprograms, dayservice
               the third pass for the stations to come (Matt's calls of 9 Dec: read every kind whole, and leave the
               years open, so modern programs such as Art Bell's are counted with the old): each kind's 400 most
               downloaded items read whole and grouped into series, each series with its items, files, hours, the
               years its titles and file names give, licences and stream-only share
  artbell, nighthosts, spots, smalltown, dayshows
               the fourth pass (Matt's calls of 9 Dec, evening: a New York clear channel in news and talk at night, a
               full-service daytimer in Ottumwa, Iowa, by day, both leaning on the 1990s and 2000s): every Art Bell night
               on the Archive by date; the night station's talk hosts and shows of the 1970s to the 2020s; commercials,
               PSAs and short features of every era for the breaks; small stations' own recordings, station by station,
               and local programs; the daytimer's syndicated programs
  mornings, weekends, features
               the fifth pass (Matt's calls of 10 Dec, evening): WEMP's mornings and weekend specialty hours, and Paul
               Harvey and 60-Second Science for KOTW, each kind's 400 most downloaded items read whole
  deal, imus, limbaugh, leykis, hendrie, downloads
               the sixth pass (10 Dec, night): every item of each of WEMP's weekday shows read whole, each day's show by
               its date, as artbell does for Bell's nights; and whether the Archive gives a stream-only file to anyone
               (a HEAD on a few files' download addresses, plain ones beside them)
  newstalk    for the night-time skywave stations to come (Matt's calls of 9 Dec 2026: distant clear-channel stations
               in news and talk, as WABC, WGN and WRKO ran): newscasts, commentators, forums, talk hosts, the Voice of
               America and Armed Forces Radio
  fullservice  for the daytimer to come (9 Dec: a small-town full-service station, with news, sports, music programs,
               talk and local programs, and gospel on Sunday mornings as the Gramophone's sacred hour): farm programs,
               sports, country radio shows, gospel and religious radio, homemaker and morning shows, the government's
               transcriptions and public service announcements, and what's left of small stations' own programs
               Each candidate: how many items the Archive has, their years, collections and licences, and the 25 most
               downloaded read whole (hours, stream-only, licence), for Matt to pick from; nothing is chosen here.

  <part>.json.gz   what was found, for a builder to read
  <part>.md        the summary: counts, lengths, years, and the candidates

    python3 research/library/survey.py [PART ...]     (all six without one)

Nothing here is screened by a word list: the lists are private (tools/screen.py), so what is picked is screened where
they are kept. The troupe rule (TROUPE) marks the Gramophone candidates it would hold for Matt to hear.
"""
import difflib
import gzip
import json
import os
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
import archive  # noqa: E402  (the Archive requests every script makes, audit M4)
from scrub import scrub  # noqa: E402  (no e-mail address saved, audit S2)

UA = archive.agent('Library survey')
PAUSE = 0.5  # seconds between metadata requests, since the six parts run at once
TROUPE = re.compile(r'\b(minstrel|black ?face)', re.I)  # tools/screen.py's: held for Matt to hear, not a verdict


def get(url, tries=4):
    return archive.get(url, UA, tries=tries, post=scrub)


def scrape(q, fields, most=None):
    return archive.scrape(q, fields, UA, progress=True, most=most, post=scrub)


def search(q, fields, rows=1000, pages=1):
    """The advanced search's results, most downloaded first, a page of rows at a time."""
    out = []
    for page in range(1, pages + 1):
        docs = get('https://archive.org/advancedsearch.php?' + urllib.parse.urlencode(
            {'q': q, 'fl[]': fields.split(','), 'rows': rows, 'page': page, 'output': 'json', 'sort[]': 'downloads desc'}, doseq=True)).get('response', {}).get('docs', [])
        out += docs
        if len(docs) < rows:
            break
    return out


def text(v):
    v = ' '.join(map(str, v)) if isinstance(v, list) else str(v or '')
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', v)).strip()


def lst(v):
    return v if isinstance(v, list) else [v] if v else []


def cell(v, n=60):
    """Text for a table cell: one line, no pipe, cut to n characters."""
    return text(v).replace('|', '/')[:n]


def secs_of(v):
    """A file's length as the Archive gives it: seconds, or h:mm:ss or m:ss."""
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        m = re.fullmatch(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', str(v).strip())
        return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def compact(s):
    return re.sub(r'[^a-z0-9]+', '', str(s or '').lower())


def date_of(s):
    """An air date in a file name or title, as YYYY-MM-DD (or the year alone), or ''."""
    s = str(s or '')
    m = re.search(r'(?<!\d)(19[2-6]\d)[-._ ](0[1-9]|1[0-2])[-._ ]([0-2]\d|3[01])', s) or re.search(r'(?<!\d)(19[2-6]\d)(0[1-9]|1[0-2])([0-2]\d|3[01])(?!\d)', s)
    if m:
        return '-'.join(m.groups())
    m = re.search(r'(?<!\d)([2-6]\d)[-.](0[1-9]|1[0-2])[-.]([0-2]\d|3[01])', s) or re.search(r'(?<!\d)([2-6]\d)(0[1-9]|1[0-2])([0-2]\d|3[01])(?!\d)', s)
    if m:
        return '19' + '-'.join(m.groups())
    m = re.search(r'(?<!\d)(19[2-6]\d)(?!\d)', s)
    return m.group(1) if m else ''


def files(md):
    """An item's MP3s: name, seconds, what each file's own tags say, and whether it is the original upload."""
    out = []
    for f in md.get('files', []):
        if not str(f.get('name', '')).lower().endswith('.mp3'):
            continue
        out.append({'name': f['name'], 'secs': round(secs_of(f.get('length')), 1), 'title': text(f.get('title')), 'creator': text(f.get('creator')),
                    'artist': text(f.get('artist')), 'album': text(f.get('album')), 'track': text(f.get('track')), 'format': f.get('format', ''),
                    'original': f.get('source') == 'original', 'private': str(f.get('private', '')).lower() == 'true'})
    return out


def item(md):
    """What an item's metadata says of the item as a whole."""
    m = md.get('metadata', {})
    return {'title': text(m.get('title')), 'creator': text(m.get('creator')), 'date': text(m.get('date')), 'licenseurl': text(m.get('licenseurl')),
            'restricted': str(m.get('access-restricted-item', '')).lower() == 'true', 'collection': lst(m.get('collection')),
            'subject': [text(s) for s in lst(m.get('subject'))][:12], 'description': text(m.get('description'))[:600]}


def fetch(idents, label, keep):
    """Each item's metadata, as keep(md) keeps it; an item that fails is noted, not fatal."""
    out, t0 = {}, time.time()
    for n, ident in enumerate(idents):
        try:
            md = archive.metadata(ident, UA, post=scrub)
            out[ident] = keep(md) if md.get('metadata') else {'error': 'no metadata: gone, or dark'}
        except Exception as e:  # noqa: BLE001  (an item gone, refused or garbled: say so and go on)
            out[ident] = {'error': f'{type(e).__name__}: {e}'[:160]}
        if n % 50 == 0:
            print(f'{label}: metadata {n}/{len(idents)}, {time.time() - t0:.0f} s', flush=True)
        time.sleep(PAUSE)
    return out


def once(xs):
    """The files of one take of each track: the VBR MP3 made from a lossless original where there is one, then the
    original MP3; never the 64 kb/s copy. Keyed by the name without its extension or copy suffix."""
    seen, out = set(), []
    rank = {'VBR MP3': 0}
    for f in sorted(xs, key=lambda f: (rank.get(f['format'], 1 if f['original'] else 2), f['name'])):
        k = re.sub(r'(_vbr|_64kb)?\.mp3$', '', f['name'], flags=re.I)
        if f['secs'] and not f['name'].lower().endswith('_64kb.mp3') and k not in seen:
            seen.add(k)
            out.append(f)
    return sorted(out, key=lambda f: f['name'])


def write(part, data, lines):
    data = dict(data, at=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()))
    with gzip.open(os.path.join(HERE, part + '.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump(scrub(data), f, separators=(',', ':'), ensure_ascii=False)
    with open(os.path.join(HERE, part + '.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:40]), flush=True)


def catalog(key):
    with open(os.path.join(ROOT, 'catalog', key + '.json'), encoding='utf-8') as f:
        return json.load(f)


def band(eps, lo, hi):
    return sum(1 for e in eps if lo * 60 <= e[1] < hi * 60)


# ---- the five old-time radio stations ----------------------------------------------------------------------------
OTR = {'whodunit': 'Whodunit (detectives and crime)', 'midnight': 'Midnight (suspense and horror)', 'rocket': 'Rocket (science fiction)',
       'saddle': 'Prairie (westerns)', 'laugh': 'Laugh Line (comedy)'}
# Candidate series for each, matched against every OTRR item's title and identifier with spaces and punctuation
# ignored. American network and syndicated series of the 1930s to the early 1960s, as the stations play now: no
# 1970s or 1980s revivals (CBS Radio Mystery Theater, Mindwebs), still under copyright, and no BBC or SABC series.
# Some are here to be marked, not aired (a builder holds caricature dialect, as Matt's screening principles do).
# The Jack Benny Program, a set a season: every season, Matt's call of 5 Dec 2026 (the first pass read those from 1945).
JACK_BENNY = ['id:OTRR_Jack_Benny_Singles_1932-1934'] + [f'id:OTRR_Jack_Benny_Singles_{y}-{y + 1}' for y in range(1934, 1955)]
SERIES = {
    'whodunit': ['Adventures of Sam Spade', 'Philip Marlowe', 'Boston Blackie', 'The Fat Man', 'Nick Carter', 'Dragnet', 'Johnny Madero',
                 'Pat Novak', 'Barrie Craig', 'The Saint', 'Candy Matson', 'Mr and Mrs North', 'Michael Shayne', 'Casey Crime Photographer',
                 'Thin Man', 'Sherlock Holmes', 'The Falcon', 'Bulldog Drummond', 'Martin Kane', 'Rocky Fortune', 'Mr District Attorney',
                 'Gang Busters', 'The Line Up', 'Jeff Regan', 'Pete Kellys Blues', 'Dangerous Assignment', 'Frank Race', 'Ellery Queen',
                 'Nero Wolfe', 'Night Beat', '21st Precinct', 'Mystery Is My Hobby', 'Calling All Cars', 'Big Town', 'Tales of Fatima',
                 'Hearthstone of the Death Squad', 'Danger Dr Danfield', 'Black Museum', 'Results Incorporated', 'The Man Called X',
                 'Crime Does Not Pay', 'Murder and Mr Malone', 'Hercule Poirot', 'Charlie Chan', 'Mr Moto',
                 'This Is Your FBI', 'Philo Vance', 'Mr Keen', 'Rogues Gallery', 'Counterspy', 'Crime Club', 'Crime and Peter Chambers',
                 'Murder By Experts', 'Big Story', 'Whitehall 1212', 'Cloak and Dagger', 'Casebook Gregory Hood', 'Mr Malone',
                 'Lives of Harry Lime', 'Stand By For Crime', 'Secrets of Scotland Yard', 'Case Dismissed', 'Bold Venture', 'Top Secret',
                 'Police Reporter', 'In the Name of the Law', 'Salute to the Law'],
    'midnight': ['Lights Out', 'Quiet Please', 'Hermits Cave', 'Arch Oboler', 'Sealed Book', 'Mystery in the Air', 'Dark Fantasy',
                 'Witchs Tale', 'Hall of Fantasy', 'Murder at Midnight', 'Stay Tuned for Terror', 'The Unexpected', 'Haunting Hour',
                 'Creeps by Night', 'Molle Mystery Theatre', 'Strange Dr Weird', 'The Clock', 'Mystery House', 'Dark Venture', 'Nightmare',
                 'Inner Sanctum', 'Suspense', 'Escape', 'Whistler', 'Mysterious Traveler', 'Weird Circle', 'Strange Wills', 'The Shadow',
                 'Tales from the Morgue', 'Obsession', 'Devil and Mr O', 'CBS Radio Workshop', 'Theater Five', 'Strange As It Seems'],
    'rocket': ['2000 Plus', 'Exploring Tomorrow', 'Tales of Tomorrow', 'Beyond Tomorrow', 'Flash Gordon', 'Buck Rogers', 'Tom Corbett',
               'Captain Video', 'Latitude Zero', 'Out of This World', 'Space Adventures of Super Noodle', 'Exploring the Unknown',
               'Dimension X', 'X Minus One', 'Space Patrol', 'Planet Man', 'Superman', 'Rocky Jordan', 'Destination Space', 'Magic Island',
               'Jonathan Thomas', 'Jump Jump'],
    'saddle': ['Lone Ranger', 'Hopalong Cassidy', 'Cisco Kid', 'Wild Bill Hickok', 'Dr Sixgun', 'Hashknife Hartley', 'Luke Slaughter',
               'Frontier Gentleman', 'Melody Ranch', 'Roy Rogers', 'Straight Arrow', 'Red Ryder', 'Bobby Benson', 'Sergeant Preston',
               'Challenge of the Yukon', 'Hawk Larabee', 'Hawk Durango', 'Death Valley Days', 'Zane Grey', 'The Sheriff', 'Tom Mix',
               'Tennessee Jed', 'Lightning Jim', 'Gunsmoke', 'Have Gun', 'Texas Rangers', 'Six Shooter', 'Fort Laramie', 'Frontier Town',
               'Gene Autry', 'Matt Dillon', 'Wild Wild West', 'The Westerners', 'Silver Eagle', 'Riders of the Purple Sage', 'Frontier Fighters',
               'Blair of the Mounties', 'Red Horse Ranch', 'Diamond K', 'Romance of the Ranchos', 'All Star Western Theatre', 'Ranger Bill'],
    'laugh': ['Fibber McGee', 'Life of Riley', 'Burns and Allen', 'Duffys Tavern', 'Bickersons', 'My Favorite Husband', 'Vic and Sade',
              'Aldrich Family', 'Fred Allen', 'Bob Hope', 'Lum and Abner', 'Couple Next Door', 'December Bride', 'Meet Corliss Archer',
              'A Date with Judy', 'My Friend Irma', 'Halls of Ivy', 'Ozzie and Harriet', 'Red Skelton', 'Bob and Ray', 'Life with Luigi',
              'The Goldbergs', 'Baby Snooks', 'Easy Aces', 'My Little Margie', 'Junior Miss', 'Great Gildersleeve', 'Jack Benny',
              'Our Miss Brooks', 'Harris Faye', 'Abbott Costello', 'Father Knows Best', 'Amos n Andy', 'Beulah', 'Edgar Bergen',
              'Charlie McCarthy', 'Martin and Lewis', 'Eddie Cantor', 'Milton Berle', 'Henry Morgan', 'Archie Andrews', 'Blondie',
              'The Penny Singleton Show', 'Mr and Mrs Blandings', 'Granby\'s Green Acres', 'Honest Harold', 'Sad Sack', 'Cass Daley',
              'Evening With Groucho', 'Mel Blanc', 'Bright Star', 'Harold Peary Show', 'Joan Davis', 'My Son Jeep', 'Dennis Day', 'Victor Borge',
              'Old Gold Comedy Theater', 'Danny Kaye', 'Damon Runyon'] + JACK_BENNY,
}


def otr():
    items = scrape('(identifier:OTRR_* OR identifier:Otrr_* OR identifier:otrr_*) AND mediatype:audio', 'identifier,title,date,downloads,item_size,licenseurl')
    print('OTRR items', len(items), flush=True)
    by_id = {it['identifier']: it for it in items}
    want, current = defaultdict(set), {}
    for st in OTR:
        for s in catalog(st)['s']:
            current[s['i']] = {'station': st, 'series': s['n'], 'used': [e.split('|')[0] for e in s['e']]}
            want[s['i']].add(st)
    found = {}
    for st, names in SERIES.items():
        for name in names:
            c = compact(name)
            if name.startswith('id:'):  # one set by its identifier: a season of a show with a set a season
                ids = [it['identifier'] for it in items if it['identifier'] == name[3:]]
            else:
                ids = [it['identifier'] for it in items if c in compact(it.get('title')) or c in compact(it['identifier'])]
            ids.sort(key=lambda i: ('single' not in i.lower(), -(by_id[i].get('downloads') or 0)))
            found[f'{st}/{name}'] = ids[:6]
            for i in ids[:2]:
                want[i].add(st)
    got = fetch(sorted(want), 'otr', lambda md: {'item': item(md), 'files': files(md)})
    sets = {i: otr_set(got[i], want[i], (by_id.get(i) or {}).get('downloads'), current.get(i)) for i in sorted(want)}
    L = ['# Library survey: the old-time radio stations', '',
         f'{len(items)} items on the Archive under OTRR identifiers. For each station, the sets it plays from now (with how many of their '
         'episodes it uses), then the candidate series found, by their episodes’ lengths: a half-hour show runs 20 to 35 minutes, a '
         'quarter-hour serial 10 to 20.', '']
    for st, label in OTR.items():
        L += [f'## {label}', '', '| Set | Uses | 20–35 min | 10–20 min | 45–65 min | Years | Downloads |', '|---|---|---|---|---|---|---|']
        rows = sorted((i for i, s in sets.items() if st in s['stations']), key=lambda i: (sets[i]['current'] is None or sets[i]['current']['station'] != st, -(sets[i]['downloads'] or 0)))
        for i in rows:
            s = sets[i]
            if 'error' in s:
                L.append(f'| {i} | | {cell(s["error"])} | | | | |')
                continue
            eps, ys = s['episodes'], sorted(e[3][:4] for e in s['episodes'] if e[3])
            uses = len(s['current']['used']) if s['current'] and s['current']['station'] == st else ''
            L.append(f'| {i} ({cell(s["title"], 50)}){" · restricted" if s["restricted"] else ""} | {uses} | {band(eps, 20, 35)} | {band(eps, 10, 20)} | {band(eps, 45, 65)} | '
                     f'{ys[0] + "–" + ys[-1] if ys else ""} | {s["downloads"] or ""} |')
        missing = [n for n in SERIES[st] if not found[f'{st}/{n}']]
        L += ['', 'Not found among the OTRR’s sets: ' + (', '.join(missing) or 'none'), '']
    L += ['## Every OTRR item, most downloaded first', '']
    L += [f"- {it['identifier']} | {cell(it.get('title'), 80)} | {it.get('downloads') or 0} dl | {(it.get('item_size') or 0) / 1e9:.1f} GB" for it in sorted(items, key=lambda x: -(x.get('downloads') or 0))]
    write('otr', {'items': items, 'found': found, 'sets': sets}, L)


def otr_set(g, stations, downloads, current):
    """A set as the survey keeps it: its episodes, each [file, seconds, title, air date], from its original MP3s."""
    base = {'stations': sorted(stations), 'downloads': downloads, 'current': current}
    if 'error' in g:
        return dict(base, error=g['error'])
    mp = [f for f in g['files'] if f['secs']]
    mp = [f for f in mp if f['original']] or mp
    eps = [[f['name'], f['secs'], f['title'] or re.sub(r'\.mp3$', '', os.path.basename(f['name']), flags=re.I), date_of(f['name']) or date_of(f['title'])] for f in mp]
    return dict(base, title=g['item']['title'], licenseurl=g['item']['licenseurl'], restricted=g['item']['restricted'], episodes=eps)


def otrsets():
    """The sets SERIES names by identifier that the first pass hasn't read, added since it ran (Jack Benny's seasons
    before 1945, Matt's call of 5 Dec), read as the first pass reads its sets, into otrsets.json.gz beside it: the
    library build takes them with the first pass's, which stays as it was."""
    with gzip.open(os.path.join(HERE, 'otr.json.gz'), 'rt', encoding='utf-8') as f:
        first = json.load(f)
    want = {}
    for st, names in SERIES.items():
        for name in names:
            if name.startswith('id:') and name[3:] not in first['sets']:
                want.setdefault(name[3:], set()).add(st)
    by_id = {it['identifier']: it for it in first['items']}
    got = fetch(sorted(want), 'otrsets', lambda md: {'item': item(md), 'files': files(md)})
    sets = {i: otr_set(got[i], want[i], (by_id.get(i) or {}).get('downloads'), None) for i in sorted(want)}
    L = ['# Library survey: old-time radio sets added by name since the first pass', '',
         f'{len(sets)} sets, read as the first pass reads its own (otr.md).', '',
         '| Set | Stations | 20–35 min | 10–20 min | 45–65 min | Years | Downloads |', '|---|---|---|---|---|---|---|']
    for i, x in sets.items():
        if 'error' in x:
            L.append(f'| {i} | {", ".join(x["stations"])} | {cell(x["error"])} | | | | |')
            continue
        eps, ys = x['episodes'], sorted(e[3][:4] for e in x['episodes'] if e[3])
        L.append(f'| {i} ({cell(x["title"], 50)}) | {", ".join(x["stations"])} | {band(eps, 20, 35)} | {band(eps, 10, 20)} | {band(eps, 45, 65)} | '
                 f'{ys[0] + "–" + ys[-1] if ys else ""} | {x["downloads"] or ""} |')
    write('otrsets', {'sets': sets}, L)


# ---- Story Hour --------------------------------------------------------------------------------------------------
STORY = re.compile(r'(short stor|stories|story collection|ghost|horror|myster|detective|science fiction|humou?r|weird|fairy|tales|short works|fiction)', re.I)
NOT_STORY = re.compile(r'(poe?try|poems?|\bverse|sonnets?|hymns?|\bsongs?\b|letters|essays?|speeches|non-?fiction|dramatic|multilingual|bible|psalms?|sermons?|carols?|quotations|proverbs)', re.I)


def storytime():
    items = scrape('collection:librivoxaudio AND mediatype:audio AND (title:collection OR title:"short works")', 'identifier,title,date,downloads,language')
    eng = [it for it in items if not lst(it.get('language')) or any(str(x).lower() in ('eng', 'english') for x in lst(it.get('language')))]
    cands = sorted((it for it in eng if STORY.search(text(it.get('title'))) and not NOT_STORY.search(text(it.get('title')))), key=lambda x: -(x.get('downloads') or 0))[:700]
    now = [s['i'] for s in catalog('storytime')['s']]
    ids = list(dict.fromkeys([it['identifier'] for it in cands] + now))
    print('LibriVox collections', len(items), 'in English', len(eng), 'of stories', len(cands), flush=True)
    got = fetch(ids, 'storytime', lambda md: {'item': item(md), 'files': files(md)})
    by_id = {it['identifier']: it for it in items}
    coll = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            coll[i] = g
            continue
        mp = [f for f in g['files'] if f['secs']]
        use = [f for f in mp if f['name'].lower().endswith('_64kb.mp3')] or [f for f in mp if f['original']] or mp
        coll[i] = {'title': g['item']['title'], 'downloads': (by_id.get(i) or {}).get('downloads'), 'current': i in now, 'licenseurl': g['item']['licenseurl'],
                   'stories': [[f['name'], f['secs'], f['title'], f['creator'] or f['artist'], f['album']] for f in sorted(use, key=lambda f: f['name'])]}
    ok = {i: c for i, c in coll.items() if 'stories' in c}
    every = [s for c in ok.values() for s in c['stories']]
    fits = [s for s in every if 5 * 60 <= s[1] <= 55 * 60]
    L = ['# Library survey: Story Hour', '',
         f'{len(items)} LibriVox items titled as collections or short works; {len(eng)} in English; {len(cands)} of stories, looked at with the six Story Hour plays from: '
         f'{len(every)} stories, {len(fits)} of 5 to 55 minutes. Story Hour plays 55 now.', '',
         'Lengths: ' + ' · '.join(f'{lo}–{hi} min {sum(1 for s in every if lo * 60 <= s[1] < hi * 60)}' for lo, hi in ((0, 5), (5, 15), (15, 30), (30, 45), (45, 55), (55, 65), (65, 999))), '',
         'Authors of the stories of 5 to 55 minutes, most first: ' + ' · '.join(f'{a} {n}' for a, n in Counter(s[3] for s in fits if s[3]).most_common(80)), '',
         '## Collections, most downloaded first', '', '| Collection | 5–55 min | Stories | Downloads | Now |', '|---|---|---|---|---|']
    for i, c in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0)):
        L.append(f'| {i} ({cell(c["title"])}) | {sum(1 for s in c["stories"] if 5 * 60 <= s[1] <= 55 * 60)} | {len(c["stories"])} | {c["downloads"] or ""} | {"yes" if c["current"] else ""} |')
    bad = [i for i, c in coll.items() if 'error' in c]
    L += ['', f'Failed: {", ".join(bad) or "none"}']
    write('storytime', {'collections': coll}, L)


# ---- Nocturne ------------------------------------------------------------------------------------------------------
def nocturne():
    cur = catalog('nocturne')
    found = search('(musopen OR collection:musopen) AND mediatype:audio', 'identifier,title,creator,downloads,licenseurl,date', rows=300)
    ids = list(dict.fromkeys(i for i in [cur['i'], cur.get('fi')] + [d['identifier'] for d in found[:40]] if i))
    got = fetch(ids, 'nocturne', lambda md: {'item': item(md), 'files': files(md)})
    used = sorted({t.split('|')[0].rsplit('/', 1)[0] for w in cur['w'] for t in w['t'] if '/' in t.split('|')[0]})
    out = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            out[i] = g
            continue
        works = defaultdict(list)
        for f in once(g['files']):
            works[os.path.dirname(f['name']) or '.'].append([f['name'], f['secs'], f['title'], f['creator'] or f['artist'], f['album']])
        out[i] = dict(g['item'], works=works)
    L = ['# Library survey: Nocturne', '', f'Nocturne plays {len(cur["w"])} works from {cur["i"]}, from {len(used)} of its folders, and its filler, Chopin, from {cur.get("fi")}. '
         f'{len(found)} items found for Musopen; the {len(ids)} most downloaded looked at.', '']
    for i, it in out.items():
        if 'error' in it:
            L.append(f'- {i}: {it["error"]}')
            continue
        tot = sum(t[1] for w in it['works'].values() for t in w)
        L += [f'## {i} ({cell(it["title"], 70)}): {len(it["works"])} folders, {tot / 3600:.1f} h, {it["licenseurl"] or "no licence stated"}{" · restricted" if it["restricted"] else ""}', '']
        for folder, tracks in sorted(it['works'].items()):
            L.append(f'- {folder}{" (plays now)" if i == cur["i"] and folder in used else ""} | {len(tracks)} tracks | {sum(t[1] for t in tracks) / 60:.0f} min | {cell(tracks[0][4] or tracks[0][2], 70)}')
        L.append('')
    L += ['## Every Musopen item found, most downloaded first', '']
    L += [f"- {d['identifier']} | {cell(d.get('title'), 80)} | {d.get('downloads') or 0} dl | {text(d.get('licenseurl'))}" for d in found]
    write('nocturne', {'items': out, 'found': found, 'used': used}, L)


# ---- The Taper's Section -------------------------------------------------------------------------------------------
def tapers():
    top = search('collection:etree AND mediatype:etree', 'identifier,creator,date,title,venue,coverage,downloads', rows=1000, pages=6)
    print('etree shows', len(top), flush=True)
    now = [s['i'] for s in catalog('tapers')['s']]
    dl = {s['identifier']: s.get('downloads') for s in top}
    per = defaultdict(list)
    for s in top:
        per[text(s.get('creator')) or '?'].append(s)
    artists = sorted(per, key=lambda a: -sum(s.get('downloads') or 0 for s in per[a]))[:150]
    ids = list(dict.fromkeys([s['identifier'] for a in artists for s in per[a][:4]] + now))

    def keep(md):
        m = md.get('metadata', {})
        return {'item': item(md), 'venue': text(m.get('venue')), 'coverage': text(m.get('coverage')), 'source': text(m.get('source'))[:200],
                'lineage': text(m.get('lineage'))[:200], 'taper': text(m.get('taper'))[:80], 'stream_only': text(m.get('stream_only')).lower() == 'true',
                'files': files(md)}
    got = fetch(ids, 'tapers', keep)
    out = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            out[i] = g
            continue
        tr = once(g['files'])
        out[i] = {'artist': g['item']['creator'], 'date': g['item']['date'][:10], 'title': g['item']['title'], 'venue': g['venue'], 'coverage': g['coverage'],
                  'source': g['source'], 'lineage': g['lineage'], 'taper': g['taper'], 'restricted': g['item']['restricted'] or g['stream_only'],
                  'private': sum(1 for f in tr if f['private']), 'downloads': dl.get(i), 'current': i in now,
                  'tracks': [[f['name'], f['secs'], f['title']] for f in tr]}
    ok = {i: s for i, s in out.items() if 'tracks' in s}
    free = {i: s for i, s in ok.items() if not s['restricted'] and not s['private'] and s['tracks']}
    L = ['# Library survey: The Taper’s Section', '',
         f'The Live Music Archive’s {len(top)} most downloaded shows are by {len(per)} artists; the four most downloaded of each of the {len(artists)} most downloaded '
         f'artists looked at, with the {len(now)} the station plays: {len(ok)} answered, {len(ok) - len(free)} of them stream-only or with private files (off the air), '
         f'{len(free)} that can play.', '',
         '| Artist | Show | Date | Venue | Length | Tracks | Source | Downloads | Now |', '|---|---|---|---|---|---|---|---|---|']
    for i, s in sorted(free.items(), key=lambda kv: (kv[1]['artist'].lower(), kv[1]['date'])):
        L.append(f'| {cell(s["artist"], 30)} | {i} | {s["date"]} | {cell(s["venue"], 30)}, {cell(s["coverage"], 24)} | {sum(t[1] for t in s["tracks"]) / 60:.0f} min | '
                 f'{len(s["tracks"])} | {cell(s["source"], 40)} | {s["downloads"] or ""} | {"yes" if s["current"] else ""} |')
    L += ['', 'Stream-only or with private files: ' + (', '.join(sorted(f'{s["artist"]} {s["date"]}' for s in ok.values() if s['restricted'] or s['private'])) or 'none')]
    write('tapers', {'shows': out, 'top': top}, L)


# ---- Free Form -----------------------------------------------------------------------------------------------------
def freeform():
    top = search('collection:netlabels AND mediatype:audio', 'identifier,creator,title,date,licenseurl,downloads,subject', rows=1000, pages=4)
    cc = [a for a in top if 'creativecommons.org' in text(a.get('licenseurl'))]
    print('netlabel albums', len(top), 'under a CC licence', len(cc), flush=True)
    now = [a['i'] for a in catalog('freeform')['s']]
    ids = list(dict.fromkeys([a['identifier'] for a in cc[:450]] + now))
    got = fetch(ids, 'freeform', lambda md: {'item': item(md), 'files': files(md)})
    by_id = {a['identifier']: a for a in top}
    out = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            out[i] = g
            continue
        a, subj = by_id.get(i, {}), [text(x).lower() for x in lst(by_id.get(i, {}).get('subject'))] or [x.lower() for x in g['item']['subject']]
        out[i] = {'artist': text(a.get('creator')) or g['item']['creator'], 'album': text(a.get('title')) or g['item']['title'], 'date': (text(a.get('date')) or g['item']['date'])[:10],
                  'licenseurl': text(a.get('licenseurl')) or g['item']['licenseurl'], 'downloads': a.get('downloads'), 'subject': subj[:10],
                  'explicit': any('explicit' in x for x in subj), 'current': i in now, 'restricted': g['item']['restricted'],
                  'tracks': [[f['name'], f['secs'], f['title'], f['creator'] or f['artist']] for f in once(g['files'])]}
    ok = {i: a for i, a in out.items() if 'tracks' in a}

    def fit(a):
        return [t for t in a['tracks'] if 90 <= t[1] <= 600]

    def lic(u):
        return re.sub(r'^https?://creativecommons\.org/(licenses|publicdomain)/', '', u).strip('/') or '(none)'
    L = ['# Library survey: Free Form', '',
         f'The netlabels collection’s {len(top)} most downloaded albums, {len(cc)} of them under a Creative Commons licence; the {min(450, len(cc))} most downloaded of those looked at, '
         f'with the {len(now)} the station plays: {sum(len(fit(a)) for a in ok.values())} tracks of 1½ to 10 minutes. Free Form plays 97 now.', '',
         'Licences: ' + ' · '.join(f'{x} {n}' for x, n in Counter(lic(a['licenseurl']) for a in ok.values()).most_common(20)), '',
         'Subjects: ' + ' · '.join(f'{x} {n}' for x, n in Counter(s for a in ok.values() for s in a['subject']).most_common(80)), '',
         '| Artist | Album | 1½–10 min | Licence | Subjects | Downloads | Now |', '|---|---|---|---|---|---|---|']
    for i, a in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0)):
        L.append(f'| {cell(a["artist"], 28)} | {i} ({cell(a["album"], 40)}) | {len(fit(a))} | {lic(a["licenseurl"])} | {cell(", ".join(a["subject"][:4]), 50)}'
                 f'{" · explicit" if a["explicit"] else ""} | {a["downloads"] or ""} | {"yes" if a["current"] else ""} |')
    write('freeform', {'albums': out}, L)


# ---- The Gramophone ----------------------------------------------------------------------------------------------
def gramophone():
    recs = search('collection:georgeblood AND mediatype:audio AND date:[1890-01-01 TO 1926-12-31]', 'identifier,title,creator,date,subject,downloads', rows=1000, pages=6)
    have = {e.split('|')[0] for e in catalog('gramophone')['e']}
    with open(os.path.join(ROOT, 'catalog', 'holiday.json'), encoding='utf-8') as f:
        have |= {e.split('|')[0] for e in json.load(f).get('gramophone', {}).get('e', [])}
    with open(os.path.join(ROOT, 'research', 'gramophone', 'held.json'), encoding='utf-8') as f:
        held = json.load(f)
    have |= set(held.get('ids', [])) | {k.split('/')[0] for k in held.get('reserved', {})}
    cleared = set(held.get('cleared', {}))
    cands = [r for r in recs if r['identifier'] not in have and text(r.get('title')) and 'none legible' not in r['identifier'].lower().replace('-', ' ')][:1200]
    print('78s dated 1926 or earlier', len(recs), 'candidates', len(cands), flush=True)

    def keep(md):
        m = md.get('metadata', {})
        return {'item': item(md), 'publisher': text(m.get('publisher')), 'year': text(m.get('year')), 'notes': text(m.get('notes'))[:300],
                'ids': [text(x) for x in lst(m.get('external-identifier'))][:6], 'files': files(md)}
    got = fetch([r['identifier'] for r in cands], 'gramophone', keep)
    out = {}
    for r in cands:
        g = got[r['identifier']]
        if 'error' in g:
            out[r['identifier']] = g
            continue
        fs = [f for f in g['files'] if f['format'] == 'VBR MP3' and 100 <= f['secs'] <= 330]
        fs = [f for f in fs if 'restored' in f['name'].lower()] or fs
        out[r['identifier']] = {'title': text(r.get('title')), 'creator': text(r.get('creator')), 'date': text(r.get('date'))[:10], 'year': g['year'],
                                'publisher': g['publisher'], 'ids': g['ids'], 'notes': g['notes'], 'downloads': r.get('downloads'),
                                'subject': [text(x) for x in lst(r.get('subject'))][:8], 'troupe': bool(TROUPE.search(text(r.get('creator')))),
                                'cleared': r['identifier'] in cleared, 'restricted': g['item']['restricted'], 'files': [[f['name'], f['secs'], f['title']] for f in fs[:4]]}
    ok = {i: r for i, r in out.items() if r.get('files')}
    L = ['# Library survey: The Gramophone', '',
         f'The Great 78 Project’s {len(recs)} most downloaded records dated 1926 or earlier; {len(cands)} of them not in the catalog, the Christmas records or the holds, '
         f'looked at; {len(ok)} with a file of 100 to 330 seconds, {sum(1 for r in ok.values() if r["date"][:4] == "1926")} of them dated 1926 (public domain from 1 Jan 2027). '
         f'The troupe rule would hold {sum(1 for r in ok.values() if r["troupe"])} for a listen; Matt has cleared {sum(1 for r in ok.values() if r["cleared"])} already. '
         'None is screened by the word list here.', '',
         'Years: ' + ' · '.join(f'{y} {n}' for y, n in sorted(Counter(r['date'][:4] for r in ok.values()).items())), '',
         'Labels: ' + ' · '.join(f'{x} {n}' for x, n in Counter(r['publisher'] or '?' for r in ok.values()).most_common(25)), '',
         'Performers, most records first: ' + ' · '.join(f'{x} {n}' for x, n in Counter(r['creator'] for r in ok.values()).most_common(80)), '',
         'Subjects: ' + ' · '.join(f'{x} {n}' for x, n in Counter(s.lower() for r in ok.values() for s in r['subject']).most_common(40))]
    write('gramophone', {'records': out}, L)



SACRED_Q = ('subject:(sacred OR hymn OR hymns OR religious OR gospel OR spiritual OR spirituals OR church OR psalm OR psalms OR anthem OR '
            'anthems OR oratorio OR chorale) OR title:(hymn OR hymns OR sacred OR psalm OR "rock of ages" OR "abide with me" OR "nearer my god" OR '
            '"lead kindly light" OR "holy city" OR "the palms" OR "ave maria" OR "onward christian" OR "lost chord" OR "lord\'s prayer" OR '
            '"my shepherd" OR "rugged cross" OR "hour of prayer" OR "in the garden" OR "beautiful isle" OR "shall we gather" OR "ninety and nine" OR '
            '"jesus" OR "saviour" OR "savior" OR "holy" OR "hallelujah" OR "gloria" OR "te deum" OR "requiem" OR "the lord" OR "my god")')


def sacred():
    """The Great 78 Project's sacred records dated 1926 or earlier (Matt's call of 6 Dec: a Sunday 8 AM hour of sacred
    records on the Gramophone, its 28 held hymns and sacred records filled out with more): hymns, sacred songs,
    spirituals, anthems and the like, by their subjects and titles, most downloaded first, with the 28 for comparison;
    files, lengths, label, performers. Not those in its year-round catalog or the Christmas records, nor one it holds
    for a reason other than being sacred."""
    recs = search('collection:georgeblood AND mediatype:audio AND date:[1890-01-01 TO 1926-12-31] AND (' + SACRED_Q + ')',
                  'identifier,title,creator,date,subject,downloads', rows=1000, pages=4)
    with open(os.path.join(ROOT, 'research', 'gramophone', 'held.json'), encoding='utf-8') as f:
        held = json.load(f)
    reserved = {k.split('/')[0]: v for k, v in held.get('reserved', {}).items() if v.startswith('Sacred')}
    have = {e.split('|')[0] for e in catalog('gramophone')['e']}
    with open(os.path.join(ROOT, 'catalog', 'holiday.json'), encoding='utf-8') as f:
        have |= {e.split('|')[0] for e in json.load(f).get('gramophone', {}).get('e', [])}
    have |= set(held.get('ids', [])) | {k.split('/')[0] for k, v in held.get('reserved', {}).items() if not v.startswith('Sacred')}
    by_id = {r['identifier']: r for r in recs}
    ids = list(dict.fromkeys(list(reserved) + [r['identifier'] for r in recs if r['identifier'] not in have and text(r.get('title'))][:700]))
    print('sacred 78s dated 1926 or earlier', len(recs), 'looked at', len(ids), 'of them', len(reserved), 'held now', flush=True)

    def keep(md):
        m = md.get('metadata', {})
        return {'item': item(md), 'publisher': text(m.get('publisher')), 'year': text(m.get('year')), 'notes': text(m.get('notes'))[:300], 'files': files(md)}
    got = fetch(ids, 'sacred', keep)
    out = {}
    for i in ids:
        g, r = got[i], by_id.get(i) or {}
        if 'error' in g:
            out[i] = g
            continue
        fs = [f for f in g['files'] if f['format'] == 'VBR MP3' and 100 <= f['secs'] <= 330]
        fs = [f for f in fs if 'restored' in f['name'].lower()] or fs
        out[i] = {'title': text(r.get('title')) or g['item']['title'], 'creator': text(r.get('creator')) or g['item']['creator'],
                  'date': (text(r.get('date')) or g['item']['date'])[:10], 'year': g['year'], 'publisher': g['publisher'], 'notes': g['notes'],
                  'downloads': r.get('downloads'), 'subject': [text(x) for x in lst(r.get('subject'))][:8] or g['item']['subject'][:8],
                  'held': i in reserved, 'troupe': bool(TROUPE.search(text(r.get('creator')) or g['item']['creator'])),
                  'restricted': g['item']['restricted'], 'files': [[f['name'], f['secs'], f['title']] for f in fs[:4]]}
    ok = {i: r for i, r in out.items() if r.get('files')}
    L = ['# Library survey: sacred records for the Gramophone', '',
         f'The Great 78 Project\u2019s records dated 1926 or earlier whose subjects or titles say sacred: {len(recs)}; the {len(ids)} looked at '
         f'(the {len(reserved)} the Gramophone holds as sacred, then the most downloaded not in its catalog, the Christmas records or its other holds), '
         f'{len(ok)} with a file of 100 to 330 seconds, {sum(1 for r in ok.values() if r["date"][:4] == "1926")} of them dated 1926 (public domain from '
         f'1 Jan 2027). The troupe rule would hold {sum(1 for r in ok.values() if r["troupe"])} for a listen. None is screened by the word list here.', '',
         'Years: ' + ' · '.join(f'{y} {n}' for y, n in sorted(Counter(r['date'][:4] for r in ok.values()).items())), '',
         'Labels: ' + ' · '.join(f'{x} {n}' for x, n in Counter(r['publisher'] or '?' for r in ok.values()).most_common(25)), '',
         'Performers, most records first: ' + ' · '.join(f'{x} {n}' for x, n in Counter(r['creator'] for r in ok.values()).most_common(60)), '',
         'Subjects: ' + ' · '.join(f'{x} {n}' for x, n in Counter(s.lower() for r in ok.values() for s in r['subject']).most_common(40)), '',
         '## Records, most downloaded first', '', '| Record | Performer | Date | Downloads | Held now |', '|---|---|---|---|---|']
    for i, r in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0)):
        L.append(f'| {cell(r["title"], 50)} ({i[:60]}) | {cell(r["creator"], 40)} | {r["date"][:10]} | {r["downloads"] or ""} | {"yes" if r["held"] else ""} |')
    bad = [i for i, r in out.items() if 'error' in r]
    L += ['', f'Failed: {", ".join(bad[:40]) or "none"}']
    write('sacred', {'records': out}, L)

# ---- the second pass (Matt's picks, 5 Dec): beyond the first pass's sources ----------------------------------------
OTRR = re.compile(r'^otrr_', re.I)
GENRES = {'whodunit': 'detective OR mystery OR crime OR police', 'midnight': 'horror OR suspense OR supernatural OR thriller OR mystery',
          'rocket': '"science fiction" OR scifi OR "sci-fi" OR space', 'saddle': 'western OR westerns OR cowboy', 'laugh': 'comedy OR sitcom OR humor OR humour'}


def otrmore():
    """Old-time radio beyond the OTRR's sets: other uploads of every series the five stations play or Matt picked (by
    name, from the first pass's sets), episode by episode; and, for each station, the most downloaded items of its
    kind in the Archive's old-time radio collection that no such series covers, for new series to pick from."""
    with gzip.open(os.path.join(HERE, 'otr.json.gz'), 'rt', encoding='utf-8') as f:
        first = json.load(f)
    names = {}  # series name, as the OTRR titles it -> stations
    for i, st in first['sets'].items():
        if st.get('episodes'):
            n = re.sub(r'\s*-\s*(single episodes?|singles?).*$|^otrr\s+(certified\s+)?', '', text(st.get('title')), flags=re.I).strip() or i
            for station in st['stations']:
                names.setdefault(n, set()).add(station)
    found, want = {}, {}
    for n in sorted(names):
        q = f'title:("{n}") AND mediatype:audio'
        try:
            docs = search(q, 'identifier,title,creator,date,downloads,collection,item_size', rows=40)
        except Exception as e:  # noqa: BLE001
            found[n] = {'error': str(e)[:120]}
            continue
        c = compact(n)
        docs = [d for d in docs if not OTRR.match(d['identifier']) and c in compact(d.get('title'))]
        found[n] = {'stations': sorted(names[n]), 'items': docs[:12]}
        for d in docs[:6]:
            want.setdefault(d['identifier'], set()).update(names[n])
        time.sleep(PAUSE)
    print('series searched', len(names), 'items to read', len(want), flush=True)
    got = fetch(sorted(want), 'otrmore', lambda md: {'item': item(md), 'files': files(md)})
    items = {}
    for i in sorted(want):
        g = got[i]
        if 'error' in g:
            items[i] = g
            continue
        mp = [f for f in g['files'] if f['secs']]
        mp = [f for f in mp if f['original']] or mp
        items[i] = {'title': g['item']['title'], 'stations': sorted(want[i]), 'collection': g['item']['collection'], 'restricted': g['item']['restricted'],
                    'episodes': [[f['name'], f['secs'], f['title'] or re.sub(r'\.mp3$', '', os.path.basename(f['name']), flags=re.I), date_of(f['name']) or date_of(f['title'])] for f in mp]}
    covered = {compact(n) for n in names}
    discover = {}
    for station, words in GENRES.items():
        docs = search(f'collection:oldtimeradio AND mediatype:audio AND subject:({words})', 'identifier,title,creator,date,downloads,subject', rows=500)
        discover[station] = [d for d in docs if not OTRR.match(d['identifier']) and not any(c in compact(d.get('title')) for c in covered if len(c) > 5)][:300]
        time.sleep(PAUSE)
    L = ['# Library survey: old-time radio beyond the OTRR’s sets', '', f'{len(names)} series searched by name; {len(items)} other uploads read.', '',
         '| Series | Stations | Other uploads | Their episodes |', '|---|---|---|---|']
    for n, fd in sorted(found.items()):
        its = [items[d['identifier']] for d in fd.get('items', []) if d['identifier'] in items and 'episodes' in items[d['identifier']]]
        L.append(f"| {cell(n, 50)} | {', '.join(fd.get('stations', []))} | {len(fd.get('items', []))} | {sum(len(x['episodes']) for x in its)} |")
    for station, docs in discover.items():
        L += ['', f'## Not yet covered: {OTR[station]}', ''] + [f"- {d['identifier']} | {cell(d.get('title'), 80)} | {d.get('downloads') or 0} dl" for d in docs[:120]]
    write('otrmore', {'found': found, 'items': items, 'discover': discover}, L)


# Period nonfiction Rocket might play beside its science fiction (Matt's question of 5 Dec): science, space and research
# programs of the 1930s to the 1960s, by name, and what the old-time radio collection files under science.
SCIENCE_SERIES = ['Adventures in Research', 'Excursions in Science', 'Exploring the Unknown', 'Science Magazine of the Air',
                  'Adventures in Science', 'The Human Adventure', 'The World Is Yours', 'Men of Vision', 'Doctor Fights',
                  'The Quick and the Dead', 'Destination Space', 'Space Story', 'Exploring Space', 'Science in the News',
                  'Report from Space', 'Science Editor', 'Johns Hopkins Science Review', 'Hayden Planetarium', 'Watson Davis',
                  'Science Service', 'Story of Science', 'Atomic Energy', 'Man and the Atom', 'The Atom and You',
                  'Conquest of Space', 'Space Age', 'Voice of America science', 'NASA radio', 'Smithsonian radio']


def rocketfact():
    """Nonfiction Rocket might add (Matt's question of 5 Dec): each science series by name, the items that carry it and
    their episodes (file, seconds, title, air date); and the old-time radio collection's items filed under science,
    space or astronomy and not under fiction, for series these names miss."""
    found, want = {}, {}
    for n in SCIENCE_SERIES:
        try:
            docs = search(f'title:("{n}") AND mediatype:audio', 'identifier,title,creator,date,downloads,collection,item_size', rows=40)
        except Exception as e:  # noqa: BLE001
            found[n] = {'error': str(e)[:120]}
            continue
        c = compact(n)
        docs = [d for d in docs if c in compact(d.get('title'))]
        found[n] = {'items': docs[:15]}
        for d in docs[:8]:
            want.setdefault(d['identifier'], set()).add(n)
        time.sleep(PAUSE)
    discover = search('collection:oldtimeradio AND mediatype:audio AND subject:(science OR astronomy OR space OR atomic OR research) '
                      'AND NOT subject:(fiction OR "science fiction" OR "sci-fi" OR scifi)', 'identifier,title,creator,date,downloads,subject,item_size', rows=300)
    print('series searched', len(SCIENCE_SERIES), 'items to read', len(want), 'filed under science', len(discover), flush=True)
    got = fetch(sorted(want), 'rocketfact', lambda md: {'item': item(md), 'files': files(md)})
    items = {}
    for i in sorted(want):
        g = got[i]
        if 'error' in g:
            items[i] = g
            continue
        mp = [f for f in g['files'] if f['secs']]
        mp = [f for f in mp if f['original']] or mp
        items[i] = {'title': g['item']['title'], 'series': sorted(want[i]), 'collection': g['item']['collection'], 'licenseurl': g['item']['licenseurl'],
                    'restricted': g['item']['restricted'],
                    'episodes': [[f['name'], f['secs'], f['title'] or re.sub(r'\.mp3$', '', os.path.basename(f['name']), flags=re.I), date_of(f['name']) or date_of(f['title'])] for f in mp]}
    L = ['# Library survey: period nonfiction for Rocket', '', f'{len(SCIENCE_SERIES)} series searched by name; {len(items)} items read; '
         f'{len(discover)} items the old-time radio collection files under science.', '',
         '| Series | Items | Episodes read | Hours | 10–20 min | 25–35 min | Years |', '|---|---|---|---|---|---|---|']
    for n, fd in found.items():
        its = [items[d['identifier']] for d in fd.get('items', []) if d['identifier'] in items and 'episodes' in items[d['identifier']]]
        eps = [e for x in its for e in x['episodes']]
        ys = sorted(e[3][:4] for e in eps if e[3])
        L.append(f"| {cell(n, 40)} | {len(fd.get('items', []))} | {len(eps)} | {sum(e[1] for e in eps) / 3600:.1f} | {band(eps, 10, 20)} | "
                 f"{band(eps, 25, 35)} | {ys[0] + '–' + ys[-1] if ys else ''} |")
    L += ['', '## The items read', ''] + [f"- {i} | {cell(x.get('title'), 70)} | {', '.join(x.get('series', []))} | {len(x.get('episodes', []))} files | "
                                          f"{sum(e[1] for e in x.get('episodes', [])) / 3600:.1f} h | {x.get('licenseurl') or ''}" for i, x in items.items() if 'episodes' in x]
    L += ['', '## Filed under science in the old-time radio collection', ''] + [f"- {d['identifier']} | {cell(d.get('title'), 70)} | {d.get('downloads') or 0} dl" for d in discover[:200]]
    write('rocketfact', {'found': found, 'items': items, 'discover': discover}, L)


# Science fiction Rocket might add (Matt, 5 Dec): the series he named, and more of 2000 Plus than its OTRR singles.
ROCKET_SF = ['Exploring Tomorrow', 'Tales of Tomorrow', 'Beyond Tomorrow', 'Tom Corbett', 'Space Cadet', 'Buck Rogers', '2000 Plus']


def rocketsf():
    """Science fiction series for Rocket (Matt's picks to survey, 5 Dec): each by name, the items that carry it (the
    OTRR's sets among them) and their episodes (file, seconds, title, air date). A file the Archive gives no length
    for is kept, at 0 seconds, and counted: an OTRR "Maintained" set read as empty in the first pass for want of them."""
    found, want = {}, {}
    for n in ROCKET_SF:
        try:
            docs = search(f'title:("{n}") AND mediatype:audio', 'identifier,title,creator,date,downloads,collection,item_size', rows=60)
        except Exception as e:  # noqa: BLE001
            found[n] = {'error': str(e)[:120]}
            continue
        c = compact(n)
        docs = [d for d in docs if c in compact(d.get('title')) or c in compact(d.get('identifier'))]
        found[n] = {'items': docs[:25]}
        for d in docs[:20]:
            want.setdefault(d['identifier'], set()).add(n)
        time.sleep(PAUSE)
    print('series searched', len(ROCKET_SF), 'items to read', len(want), flush=True)
    got = fetch(sorted(want), 'rocketsf', lambda md: {'item': item(md), 'files': files(md)})
    items = {}
    for i in sorted(want):
        g = got[i]
        if 'error' in g:
            items[i] = g
            continue
        mp = [f for f in g['files'] if f['original']] or g['files']
        items[i] = {'title': g['item']['title'], 'series': sorted(want[i]), 'collection': g['item']['collection'], 'licenseurl': g['item']['licenseurl'],
                    'restricted': g['item']['restricted'], 'date': g['item']['date'],
                    'episodes': [[f['name'], f['secs'], f['title'] or re.sub(r'\.mp3$', '', os.path.basename(f['name']), flags=re.I), date_of(f['name']) or date_of(f['title'])] for f in mp]}
    L = ['# Library survey: science fiction for Rocket', '', f'{len(ROCKET_SF)} series searched by name; {len(items)} items read.', '',
         '| Series | Items | Episodes read | Without a length | Hours | Years |', '|---|---|---|---|---|---|']
    for n, fd in found.items():
        its = [items[d['identifier']] for d in fd.get('items', []) if d['identifier'] in items and 'episodes' in items[d['identifier']]]
        eps = [e for x in its for e in x['episodes']]
        ys = sorted(e[3][:4] for e in eps if e[3])
        L.append(f"| {cell(n, 40)} | {len(fd.get('items', []))} | {len(eps)} | {sum(1 for e in eps if not e[1])} | {sum(e[1] for e in eps) / 3600:.1f} | "
                 f"{ys[0] + '–' + ys[-1] if ys else ''} |")
    L += ['', '## The items read', ''] + [f"- {i} | {cell(x.get('title'), 70)} | {', '.join(x.get('series', []))} | {len(x.get('episodes', []))} files | "
                                          f"{sum(e[1] for e in x.get('episodes', [])) / 3600:.1f} h | {', '.join(x.get('collection', [])[:3])} | {x.get('licenseurl') or ''}"
                                          for i, x in items.items() if 'episodes' in x]
    write('rocketsf', {'found': found, 'items': items}, L)


def storymore():
    """LibriVox's other books of short stories in English: single-writer collections and anthologies not titled as a
    collection or short works (the first pass took those), every section with its writer and length."""
    q = 'collection:librivoxaudio AND mediatype:audio AND (title:stories OR title:tales OR title:sketches OR title:yarns) AND NOT title:collection AND NOT title:"short works"'
    docs = scrape(q, 'identifier,title,creator,date,downloads,language')
    eng = [d for d in docs if not lst(d.get('language')) or any(str(x).lower() in ('eng', 'english') for x in lst(d.get('language')))]
    eng.sort(key=lambda d: -(d.get('downloads') or 0))
    print('LibriVox books of stories', len(docs), 'in English', len(eng), flush=True)
    pick = eng[:700]
    got = fetch([d['identifier'] for d in pick], 'storymore', lambda md: {'item': item(md), 'files': files(md)})
    books = {}
    for d in pick:
        g = got[d['identifier']]
        if 'error' in g:
            books[d['identifier']] = g
            continue
        mp = [f for f in g['files'] if f['secs']]
        use = [f for f in mp if f['name'].lower().endswith('_64kb.mp3')] or [f for f in mp if f['original']] or mp
        books[d['identifier']] = {'title': text(d.get('title')), 'creator': text(d.get('creator')), 'downloads': d.get('downloads'),
                                  'stories': [[f['name'], f['secs'], f['title'], f['creator'] or f['artist'] or text(d.get('creator'))] for f in sorted(use, key=lambda f: f['name'])]}
    ok = {i: b for i, b in books.items() if 'stories' in b}
    allst = [s for b in ok.values() for s in b['stories']]
    L = ['# Library survey: more stories for Story Hour', '', f'{len(eng)} LibriVox books of stories in English beyond the collections; the {len(pick)} most downloaded read: '
         f'{len(allst)} sections, {sum(1 for s in allst if 300 <= s[1] <= 3300)} of 5 to 55 minutes.', '',
         '| Book | Writer | Sections, 5–55 min | Sections |', '|---|---|---|---|']
    L += [f"| {i} ({cell(b['title'], 50)}) | {cell(b['creator'], 30)} | {sum(1 for s in b['stories'] if 300 <= s[1] <= 3300)} | {len(b['stories'])} |" for i, b in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0))]
    write('storymore', {'books': books}, L)



def poems():
    """LibriVox's Short Poetry Collections in English, for Story Hour's poems (6 Dec): the poems fill the minutes
    between its stories, some 29 hours a week, and its 45 played about 21 times a week each. Every collection's
    poems, with each one's poet and length, most downloaded collection first."""
    q = 'collection:librivoxaudio AND mediatype:audio AND title:("short poetry collection" OR "short poetry")'
    docs = scrape(q, 'identifier,title,date,downloads,language')
    eng = [d for d in docs if not lst(d.get('language')) or any(str(x).lower() in ('eng', 'english') for x in lst(d.get('language')))]
    cands = sorted((d for d in eng if re.search(r'short\s*poetry', text(d.get('title')), re.I)), key=lambda d: -(d.get('downloads') or 0))
    now = [c['i'] for c in catalog('storytime').get('p', [])]
    ids = list(dict.fromkeys(now + [d['identifier'] for d in cands]))
    print('LibriVox short poetry collections', len(docs), 'in English', len(eng), 'titled so', len(cands), flush=True)
    got = fetch(ids, 'poems', lambda md: {'item': item(md), 'files': files(md)})
    by_id = {d['identifier']: d for d in docs}
    coll = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            coll[i] = g
            continue
        mp = [f for f in g['files'] if f['secs']]
        use = [f for f in mp if f['name'].lower().endswith('_64kb.mp3')] or [f for f in mp if f['original']] or mp
        coll[i] = {'title': g['item']['title'], 'downloads': (by_id.get(i) or {}).get('downloads'), 'current': i in now, 'licenseurl': g['item']['licenseurl'],
                   'poems': [[f['name'], f['secs'], f['title'], f['creator'] or f['artist'], f['album']] for f in sorted(use, key=lambda f: f['name'])]}
    ok = {i: c for i, c in coll.items() if 'poems' in c}
    every = [x for c in ok.values() for x in c['poems']]
    short = [x for x in every if x[1] < 300]
    L = ['# Library survey: poems for Story Hour', '',
         f'{len(docs)} LibriVox items titled as short poetry; {len(eng)} in English; {len(cands)} Short Poetry Collections, read with the two Story Hour '
         f'plays now: {len(every)} files, {len(short)} under 5 minutes. Story Hour plays 45 poems now.', '',
         'Lengths: ' + ' · '.join(f'{lo}–{hi} min {sum(1 for x in every if lo * 60 <= x[1] < hi * 60)}' for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 999))), '',
         'Poets of the poems under 5 minutes, most first: ' + ' · '.join(f'{a} {n}' for a, n in Counter(x[3] for x in short if x[3]).most_common(80)), '',
         '## Collections, most downloaded first', '', '| Collection | Under 5 min | Files | Downloads | Now |', '|---|---|---|---|---|']
    for i, c in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0)):
        L.append(f'| {i} ({cell(c["title"])}) | {sum(1 for x in c["poems"] if x[1] < 300)} | {len(c["poems"])} | {c["downloads"] or ""} | {"yes" if c["current"] else ""} |')
    bad = [i for i, c in coll.items() if 'error' in c]
    L += ['', f'Failed: {", ".join(bad) or "none"}']
    write('poems', {'collections': coll}, L)

CLASSICAL = {'Kimiko Ishizaka': 'creator:"Kimiko Ishizaka" OR title:"Open Well-Tempered Clavier" OR title:"Open Goldberg"',
             'US Marine Band': 'creator:("United States Marine Band" OR "U.S. Marine Band" OR "US Marine Band" OR "President\'s Own")',
             'US Air Force Band': 'creator:("United States Air Force Band" OR "U.S. Air Force Band" OR "USAF Band" OR "Air Force Strings")',
             'US Army Band': 'creator:("United States Army Band" OR "U.S. Army Band" OR "Pershing\'s Own" OR "Army Field Band")',
             'US Navy Band': 'creator:("United States Navy Band" OR "U.S. Navy Band" OR "Navy Band")',
             'Coast Guard Band': 'creator:("Coast Guard Band")',
             'Public domain or CC0, tagged classical': 'subject:(classical OR "classical music" OR baroque OR symphony OR sonata OR chamber)'}


def classical():
    """Classical recordings Nocturne could add beyond Musopen: Kimiko Ishizaka's CC0 Bach, the US military bands
    (works of the US government, so public domain as recordings; a work they play must be public domain too), and
    whatever else the Archive tags classical under a public-domain or CC0 licence."""
    pools = {}
    for name, q in CLASSICAL.items():
        docs = search(f'({q}) AND mediatype:audio', 'identifier,title,creator,date,downloads,licenseurl,subject', rows=400)
        if name.startswith('Public domain'):
            docs = [d for d in docs if re.search(r'publicdomain|/zero/', text(d.get('licenseurl')))]
        pools[name] = docs
        time.sleep(PAUSE)
    want = list(dict.fromkeys(d['identifier'] for docs in pools.values() for d in docs[:40] if 'musopen' not in d['identifier'].lower()))
    got = fetch(want, 'classical', lambda md: {'item': item(md), 'files': files(md)})
    items = {}
    for i in want:
        g = got[i]
        if 'error' in g:
            items[i] = g
            continue
        tr = once(g['files'])
        items[i] = dict(g['item'], tracks=[[f['name'], f['secs'], f['title'], f['creator'] or f['artist'], f['album']] for f in tr])
    L = ['# Library survey: classical beyond Musopen', '']
    for name, docs in pools.items():
        L += [f'## {name}: {len(docs)} items', '']
        for d in docs[:40]:
            it = items.get(d['identifier'], {})
            tr = it.get('tracks', [])
            L.append(f"- {d['identifier']} | {cell(d.get('title'), 60)} | {cell(d.get('creator'), 30)} | {len(tr)} tracks, {sum(t[1] for t in tr) / 3600:.1f} h | {text(d.get('licenseurl')) or 'no licence stated'} | {d.get('downloads') or 0} dl")
        L.append('')
    write('classical', {'pools': pools, 'items': items}, L)


def tapersmore():
    """The Live Music Archive past the first pass's 150 artists: the next artists by downloads among its 20,000 most
    downloaded shows, their two most downloaded shows each, stream-only ones marked as before."""
    top = search('collection:etree AND mediatype:etree', 'identifier,creator,date,title,venue,coverage,downloads', rows=1000, pages=20)
    per = defaultdict(list)
    for s in top:
        per[text(s.get('creator')) or '?'].append(s)
    ranked = sorted(per, key=lambda a: -sum(s.get('downloads') or 0 for s in per[a]))
    artists = ranked[150:650]
    ids = list(dict.fromkeys(s['identifier'] for a in artists for s in per[a][:2]))
    print('etree shows', len(top), 'artists', len(per), 'shows to read', len(ids), flush=True)
    dl = {s['identifier']: s.get('downloads') for s in top}

    def keep(md):
        m = md.get('metadata', {})
        return {'item': item(md), 'venue': text(m.get('venue')), 'coverage': text(m.get('coverage')), 'source': text(m.get('source'))[:200],
                'stream_only': text(m.get('stream_only')).lower() == 'true', 'files': files(md)}
    got = fetch(ids, 'tapersmore', keep)
    out = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            out[i] = g
            continue
        tr = once(g['files'])
        out[i] = {'artist': g['item']['creator'], 'date': g['item']['date'][:10], 'venue': g['venue'], 'coverage': g['coverage'], 'source': g['source'],
                  'restricted': g['item']['restricted'] or g['stream_only'], 'private': sum(1 for f in tr if f['private']), 'downloads': dl.get(i),
                  'tracks': [[f['name'], f['secs'], f['title']] for f in tr]}
    ok = {i: s for i, s in out.items() if 'tracks' in s and s['tracks'] and not s['restricted'] and not s['private']}
    L = ['# Library survey: the Live Music Archive, artists 151 to 650', '', f'{len(top)} shows by {len(per)} artists; {len(artists)} artists, {len(ids)} shows read, {len(ok)} that can play.', '',
         '| Artist | Show | Date | Venue | Length | Downloads |', '|---|---|---|---|---|---|']
    L += [f"| {cell(s['artist'], 30)} | {i} | {s['date']} | {cell(s['venue'], 30)}, {cell(s['coverage'], 24)} | {sum(t[1] for t in s['tracks']) / 60:.0f} min | {s['downloads'] or ''} |"
          for i, s in sorted(ok.items(), key=lambda kv: (kv[1]['artist'].lower(), kv[1]['date']))]
    write('tapersmore', {'shows': out}, L)


SCENES = {'punk and hardcore': r'punk|hardcore|crust|grind|oi!|ska', 'metal': r'metal|doom|sludge|thrash|black metal|death metal',
          'noise and experimental': r'noise|experimental|harsh|power electronics|avant|glitch|musique', 'techno, house and club': r'techno|house|trance|minimal|club|edm|electro\b|acid',
          'drum and bass, dubstep, breakcore': r'drum.?n.?bass|drum and bass|dubstep|breakcore|jungle|breakbeat|dnb|bass music', 'chiptune': r'chip|8.?bit|tracker|demoscene',
          'ambient and drone': r'ambient|drone|dark ambient|soundscape|field', 'industrial, darkwave and goth': r'industrial|darkwave|goth|ebm|synthwave|coldwave|post.?punk',
          'rock and indie rock': r'rock|grunge|shoegaze|garage|indie', 'hip-hop and rap': r'hip.?hop|rap\b|beats', 'pop and electropop': r'pop'}


def netlabels():
    """The netlabels collection's Creative Commons albums sorted by scene, for a station of the sounds Free Form
    doesn't play (Matt, 5 Dec): the 8,000 most downloaded albums, and the tracks of the 400 most downloaded that fit no
    Free Form style."""
    top = search('collection:netlabels AND mediatype:audio', 'identifier,creator,title,date,licenseurl,downloads,subject', rows=1000, pages=8)
    cc = [a for a in top if 'creativecommons.org' in text(a.get('licenseurl'))]
    scene = {}
    for a in cc:
        subj = ' '.join(text(x).lower() for x in lst(a.get('subject'))) + ' ' + text(a.get('title')).lower()
        scene[a['identifier']] = next((k for k, rx in SCENES.items() if re.search(rx, subj)), 'other')
    pick = [a['identifier'] for a in cc if scene[a['identifier']] in SCENES and scene[a['identifier']] not in ('hip-hop and rap', 'pop and electropop', 'rock and indie rock', 'ambient and drone')][:400]
    got = fetch(pick, 'netlabels', lambda md: {'item': item(md), 'files': files(md)})
    albums = {}
    for a in cc:
        i = a['identifier']
        g = got.get(i)
        albums[i] = {'artist': text(a.get('creator')), 'album': text(a.get('title')), 'licenseurl': text(a.get('licenseurl')), 'downloads': a.get('downloads'),
                     'subject': [text(x).lower() for x in lst(a.get('subject'))][:10], 'scene': scene[i]}
        if g and 'files' in g:
            albums[i]['tracks'] = [[f['name'], f['secs'], f['title'], f['creator'] or f['artist']] for f in once(g['files'])]
    by = Counter(scene.values())
    L = ['# Library survey: the netlabels by scene', '', f'{len(top)} most downloaded netlabel albums, {len(cc)} under a Creative Commons licence.', '',
         'Scenes: ' + ' · '.join(f'{k} {n}' for k, n in by.most_common()), '']
    for k in SCENES:
        rows = [a for a in albums.values() if a['scene'] == k]
        L += [f'## {k}: {len(rows)} albums', ''] + [f"- {cell(a['artist'], 30)} | {cell(a['album'], 60)} | {len(a.get('tracks', []))} tracks | {a['downloads'] or 0} dl" for a in sorted(rows, key=lambda a: -(a['downloads'] or 0))[:60]] + ['']
    write('netlabels', {'albums': albums}, L)


# Free Form's sound, as the first pass's shortlist kept to it (4 Dec): downtempo and instrumental hip-hop, jazz, folk
# and acoustic, world, piano, with ambient, indie and post-rock beside them. Not its sound: noise, grindcore, punk,
# metal, techno and club tracks, drum and bass, chiptune, industrial and goth, readings.
FF_IN = re.compile(r'downtempo|trip.?hop|hip.?hop|\bbeats?\b|jazz|folk|acoustic|\bworld\b|piano|lounge|chill|lo.?fi|bossa|latin|balkan|brass|soul|funk'
                   r'|blues|\bdub\b|reggae|instrumental|songwriter|guitar|cinematic|soundtrack|post.?rock|indie|easy listening|swing|afro|cumbia'
                   r'|tango|klezmer|gypsy|celtic|bluegrass|country|ambient|electronica', re.I)
FF_OUT = re.compile(r'noise|grind|crust|punk|hardcore|metal|techno|house|club|trance|drum.?n.?bass|drum and bass|\bdnb\b|dubstep|breakcore|jungle'
                    r'|chip|8.?bit|tracker|industrial|darkwave|goth|\bebm\b|harsh|power electronics|gabber|hardstyle|minimal|\bidm\b|glitch|doom'
                    r'|sludge|thrash|dark ambient|audio ?book|reading|spoken|podcast|poetry|radio show|lecture|interview|field recording', re.I)


def freeformmore():
    """More albums for Free Form (Matt, 5 Dec): the netlabels collection's Creative Commons albums past the 450 the
    first pass read, none the station plays: those whose subjects or title are in its sound first, then those that
    say nothing of their sound, the 600 most downloaded in all. Tracks, lengths, licence, and the item's description,
    which often says what the subjects don't."""
    top = search('collection:netlabels AND mediatype:audio', 'identifier,creator,title,date,licenseurl,downloads,subject', rows=1000, pages=8)
    with gzip.open(os.path.join(HERE, 'freeform.json.gz'), 'rt', encoding='utf-8') as f:
        read = set(json.load(f)['albums'])
    now = {a['i'] for a in catalog('freeform')['s']}
    sound, bare, why = [], [], Counter()
    for a in top:
        i, u = a['identifier'], text(a.get('licenseurl'))
        s = ' '.join(text(x) for x in lst(a.get('subject'))) + ' ' + text(a.get('title'))
        if i in read or i in now:
            why['read before, or on the air'] += 1
        elif 'creativecommons.org' not in u or '/licenses/sampling/' in u:
            why['no licence that lets it play'] += 1
        elif FF_OUT.search(s):
            why['not the station\'s sound'] += 1
        elif FF_IN.search(s):
            sound.append(i)
        else:
            bare.append(i)
    ids = (sound + bare)[:600]
    print('netlabel albums', len(top), dict(why), 'in its sound', len(sound), 'saying nothing of it', len(bare), 'to read', len(ids), flush=True)
    by_id = {a['identifier']: a for a in top}
    got = fetch(ids, 'freeformmore', lambda md: {'item': item(md), 'files': files(md)})
    out = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            out[i] = g
            continue
        a, subj = by_id[i], [text(x).lower() for x in lst(by_id[i].get('subject'))]
        out[i] = {'artist': text(a.get('creator')) or g['item']['creator'], 'album': text(a.get('title')) or g['item']['title'], 'date': (text(a.get('date')) or g['item']['date'])[:10],
                  'licenseurl': text(a.get('licenseurl')), 'downloads': a.get('downloads'), 'subject': subj[:10], 'sound': i in sound,
                  'explicit': any('explicit' in x for x in subj), 'restricted': g['item']['restricted'], 'description': g['item']['description'][:400],
                  'tracks': [[f['name'], f['secs'], f['title'], f['creator'] or f['artist']] for f in once(g['files']) if not f['private']]}
    ok = {i: a for i, a in out.items() if 'tracks' in a and not a['restricted'] and sum(1 for t in a['tracks'] if 90 <= t[1] <= 600) >= 3}

    def fit(a):
        return [t for t in a['tracks'] if 90 <= t[1] <= 600]

    def lic(u):
        return re.sub(r'^https?://creativecommons\.org/(licenses|publicdomain)/', '', u).strip('/') or '(none)'
    L = ['# Library survey: more for Free Form', '',
         f'The netlabels collection\'s {len(top)} most downloaded albums, past the 450 the first pass read: {len(sound)} in Free Form\'s sound by their subjects, '
         f'{len(bare)} saying nothing of it; {len(ids)} read, {len(ok)} with three or more tracks of 1½ to 10 minutes '
         f'({sum(min(9, len(fit(a))) for a in ok.values())} tracks at nine an album at most, '
         f'{sum(sum(t[1] for t in fit(a)[:9]) for a in ok.values()) / 3600:.0f} hours).', '',
         'Left out: ' + ' · '.join(f'{k} {n}' for k, n in why.items()), '',
         'Licences: ' + ' · '.join(f'{x} {n}' for x, n in Counter(lic(a['licenseurl']) for a in ok.values()).most_common(20)), '',
         '| Artist | Album | 1½–10 min | Hours (nine at most) | Licence | Subjects | Downloads | Sound |', '|---|---|---|---|---|---|---|---|']
    for i, a in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0)):
        L.append(f'| {cell(a["artist"], 28)} | {i} ({cell(a["album"], 40)}) | {len(fit(a))} | {sum(t[1] for t in fit(a)[:9]) / 3600:.1f} | {lic(a["licenseurl"])} '
                 f'| {cell(", ".join(a["subject"][:4]), 50)}{" · explicit" if a["explicit"] else ""} | {a["downloads"] or ""} | {"subjects" if a["sound"] else "?"} |')
    write('freeformmore', {'albums': out}, L)


# Classical works and their performers, for a search of the Archive's Creative Commons recordings (5 Dec): Nocturne
# plays complete works of the public-domain repertoire, so a recording needs a licence from its performers and a work
# whose composer's rights have run out. Readings (LibriVox) and Musopen, which Nocturne has read already, are left out.
CLASSICAL_MORE = ('classical OR symphony OR sonata OR concerto OR quartet OR quintet OR prelude OR fugue OR nocturne OR etude OR mazurka '
                  'OR overture OR baroque OR orchestra OR orchestral OR "chamber music" OR piano OR cello OR violin OR harpsichord OR organ '
                  'OR Bach OR Mozart OR Beethoven OR Chopin OR Schubert OR Brahms OR Haydn OR Handel OR Vivaldi OR Liszt OR Schumann '
                  'OR Mendelssohn OR Debussy OR Satie OR Tchaikovsky OR Dvorak OR Grieg OR Ravel OR Scarlatti OR Telemann OR Purcell')


def classicalmore():
    """Creative Commons recordings of classical works on the Archive, for Nocturne (Matt, 5 Dec): audio items whose
    subjects or title name the repertoire, under a Creative Commons licence or public-domain mark, LibriVox and Musopen
    left out, the 400 most downloaded: tracks, lengths, licence, and the description, which says who plays and where
    the recording comes from (an upload of a commercial or pre-1926 recording is no use, whatever licence it claims)."""
    q = f'(subject:({CLASSICAL_MORE}) OR title:({CLASSICAL_MORE})) AND mediatype:audio'
    top = search(q, 'identifier,title,creator,date,licenseurl,downloads,subject,collection', rows=1000, pages=6)
    why, keep = Counter(), []
    for d in top:
        i, u, col = d['identifier'], text(d.get('licenseurl')), ' '.join(text(c) for c in lst(d.get('collection'))).lower()
        if 'creativecommons.org' not in u:
            why['no Creative Commons licence or mark'] += 1
        elif 'librivox' in i.lower() or 'librivox' in col:
            why['a reading'] += 1
        elif 'musopen' in i.lower() or 'musopen' in text(d.get('creator')).lower():
            why['Musopen, read before'] += 1
        elif re.search(r'podcast|hpr\d|radio show|lecture', i + ' ' + text(d.get('title')), re.I):
            why['a podcast or talk'] += 1
        else:
            keep.append(d)
    ids = [d['identifier'] for d in keep[:400]]
    print('classical items', len(top), dict(why), 'to read', len(ids), flush=True)
    got = fetch(ids, 'classicalmore', lambda md: {'item': item(md), 'files': files(md)})
    by_id = {d['identifier']: d for d in keep}
    out = {}
    for i in ids:
        g = got[i]
        if 'error' in g:
            out[i] = g
            continue
        d = by_id[i]
        out[i] = {'title': text(d.get('title')) or g['item']['title'], 'creator': text(d.get('creator')) or g['item']['creator'],
                  'date': (text(d.get('date')) or g['item']['date'])[:10], 'licenseurl': text(d.get('licenseurl')), 'downloads': d.get('downloads'),
                  'subject': [text(x).lower() for x in lst(d.get('subject'))][:10], 'collection': lst(d.get('collection'))[:4],
                  'restricted': g['item']['restricted'], 'description': g['item']['description'],
                  'tracks': [[f['name'], f['secs'], f['title'], f['creator'] or f['artist']] for f in once(g['files']) if not f['private']]}
    ok = {i: a for i, a in out.items() if a.get('tracks') and not a['restricted']}

    def lic(u):
        return re.sub(r'^https?://creativecommons\.org/(licenses|publicdomain)/', '', u).strip('/') or '(none)'
    L = ['# Library survey: Creative Commons classical for Nocturne', '',
         f'{len(top)} audio items naming the repertoire, most downloaded first; {len(keep)} under a Creative Commons licence or mark, '
         f'not readings, Musopen or podcasts; {len(ids)} read, {len(ok)} with MP3s ({sum(sum(t[1] for t in a["tracks"]) for a in ok.values()) / 3600:.0f} hours).', '',
         'Left out: ' + ' · '.join(f'{k} {n}' for k, n in why.items()), '',
         'Licences: ' + ' · '.join(f'{x} {n}' for x, n in Counter(lic(a['licenseurl']) for a in ok.values()).most_common(20)), '',
         '| Item | Title | Creator | Tracks | Hours | Licence | Downloads |', '|---|---|---|---|---|---|---|']
    for i, a in sorted(ok.items(), key=lambda kv: -(kv[1]['downloads'] or 0)):
        L.append(f'| {i} | {cell(a["title"], 50)} | {cell(a["creator"], 30)} | {len(a["tracks"])} | {sum(t[1] for t in a["tracks"]) / 3600:.1f} | {lic(a["licenseurl"])} | {a["downloads"] or ""} |')
    write('classicalmore', {'items': out}, L)


# The sources classicalmore found whose recordings their performers or label put under Creative Commons, read whole
# (5 Dec): Eric Pancer's recordings of the University of Chicago Symphony Orchestra, the DuPage Symphony Orchestra and
# their ensembles; the OnClassical label; Martha Goldstein's piano recordings (the Al Goldstein collection).
NOCTURNE_SOURCES = {'Eric Pancer (University of Chicago, DuPage Symphony)': 'creator:("Eric Pancer")',
                    'OnClassical': 'identifier:onclassical* OR subject:onclassical OR description:"onclassical.com"',
                    'Martha Goldstein': '"Martha Goldstein"'}


def nocturnesources():
    """Every item of the sources classicalmore found worth reading whole, for Nocturne: tracks, lengths, licence and
    description (who plays, the works and their composers)."""
    pools, items = {}, {}
    for name, q in NOCTURNE_SOURCES.items():
        docs = search(f'({q}) AND mediatype:audio', 'identifier,title,creator,date,licenseurl,downloads,subject', rows=500)
        pools[name] = docs
        time.sleep(PAUSE)
    ids = list(dict.fromkeys(d['identifier'] for docs in pools.values() for d in docs))
    got = fetch(ids, 'nocturnesources', lambda md: {'item': item(md), 'files': files(md)})
    for i in ids:
        g = got[i]
        if 'error' in g:
            items[i] = g
            continue
        items[i] = dict(g['item'], tracks=[[f['name'], f['secs'], f['title'], f['creator'] or f['artist']] for f in once(g['files']) if not f['private']])
    L = ['# Library survey: Nocturne\'s Creative Commons sources, whole', '']
    for name, docs in pools.items():
        L += [f'## {name}: {len(docs)} items', '']
        for d in docs:
            it = items.get(d['identifier'], {})
            tr = it.get('tracks', [])
            L.append(f"- {d['identifier']} | {cell(d.get('title'), 60)} | {cell(d.get('creator'), 30)} | {len(tr)} tracks, {sum(t[1] for t in tr) / 3600:.1f} h | {text(d.get('licenseurl')) or 'no licence stated'} | {d.get('downloads') or 0} dl")
        L.append('')
    write('nocturnesources', {'pools': pools, 'items': items}, L)


# LibriVox's catalog page for a recording, as an item's description links to it ("https://librivox.org/short-mystery-and-
# suspense-collection-13-by-various/"), not its pages for an author, a reader or a group.
LIBRIVOX_PAGE = re.compile(r'https?://(?:www\.)?librivox\.org/(?!(?:author|reader|group|search|category|pages)/)([\w%-]+)/?', re.I)


class Tables(HTMLParser):
    """A page's tables, each a list of rows, each a list of its cells' text (a cell left open closes at the next cell or
    at the row's end, as browsers read it)."""
    def __init__(self):
        super().__init__()
        self.tables, self.row, self.cell = [], None, None

    def flush(self):
        if self.cell is not None and self.row is not None:
            self.row.append(re.sub(r'\s+', ' ', ''.join(self.cell)).strip())
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.tables.append([])
        elif tag == 'tr' and self.tables:
            self.flush()
            self.row = []
            self.tables[-1].append(self.row)
        elif tag in ('td', 'th') and self.row is not None:
            self.flush()
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ('td', 'th', 'tr'):
            self.flush()

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def sections(page):
    """A LibriVox catalog page's sections: [(number, title, author)], from its table whose head names a Section and a
    Chapter; the author from its Author column (a compilation's) or, where it has none, from the chapter's title when
    it ends "by" a writer ("The Baron's Quarry by Egerton Castle"). A book by one writer, with neither, gives nothing."""
    t = Tables()
    t.feed(page)
    for rows in t.tables:
        head = [c.lower() for c in rows[0]] if rows else []
        if not ({'section', 'chapter'} <= set(head)):
            continue
        n, c, a = head.index('section'), head.index('chapter'), head.index('author') if 'author' in head else None
        out = []
        for r in rows[1:]:
            m = re.search(r'\d+', r[n]) if len(r) > max(n, c, a or 0) else None
            if not m:
                continue
            if a is not None:
                out.append((int(m.group(0)), r[c], r[a]))
            else:
                by = re.match(r'^(.*\S)\s+by\s+(\S.*?)\s*$', r[c], re.I)
                if by and len(by.group(2).split()) >= 2:
                    out.append((int(m.group(0)), by.group(1), by.group(2)))
        return out
    return []


def storyauthors():
    """Story Hour's stories credited to "Various" or to no one (Matt's ask of 8 Dec 2026: "The Premature Burial
    (Various)" on the dial, where the Archive's tags on the file say Various), each by its writer as LibriVox's catalog
    page for its collection gives it: the page the item's description links to, its table of sections, the section
    whose number is the file's track, its title checked against the story's, a typist's slip or a writer's name after it aside (or
    else the section of the story's title). Writes storyauthors.json.gz, {"authors": {item: {file: writer}}, "missed": [[item, file, why]]}, which
    research/library/build.py storytime credits them by."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'christmas'))
    import readings  # noqa: E402  (a title as one work's, as the Christmas readings are keyed)
    want = defaultdict(dict)
    for s in catalog('storytime')['s']:
        for e in s['e']:
            p = e.split('|')
            if len(p) < 4 or p[3].strip() in ('', 'Various'):
                want[s['i']][p[0]] = p[2]
    found, missed, seen_page = defaultdict(dict), [], []
    for i, fs in sorted(want.items()):
        try:
            md = get('https://archive.org/metadata/' + urllib.parse.quote(i))
            m = LIBRIVOX_PAGE.search(' '.join(str(v) for v in lst(md.get('metadata', {}).get('description'))))
            page = archive.get(m.group(0), UA, text=True) if m else ''
            secs = sections(page)
            if m and not secs and not seen_page:  # what a page without the table held, the first time: for the summary
                t = Tables()
                t.feed(page)
                seen_page.append(f'{m.group(0)}: {len(page)} characters, title {re.search(r"<title>(.*?)</title>", page, re.S | re.I).group(1).strip()[:80] if re.search(r"<title>(.*?)</title>", page, re.S | re.I) else "none"!r}, '
                                 f'{len(t.tables)} tables, their first rows {[x[:3] for x in t.tables if x][:2]}')
        except Exception as e:  # noqa: BLE001  (one collection that won't answer leaves the others)
            missed += [[i, f, f'unreadable: {e}'] for f in fs]
            continue
        if not secs:
            missed += [[i, f, 'no LibriVox page with sections and their authors' if m else 'no LibriVox page linked'] for f in fs]
            continue
        tracks = {f['name']: f.get('track') for f in md.get('files', [])}
        for f, title in fs.items():
            k = re.match(r'\s*(\d+)', str(tracks.get(f) or '')) or re.search(r'_(\d{1,3})_', f)
            at = [x for x in secs if k and x[0] == int(k.group(1))]
            a_, b_ = (readings.title_key(at[0][1]), readings.title_key(title)) if at else ('', '')
            if not (at and (difflib.SequenceMatcher(None, a_, b_).ratio() >= 0.85 or (len(a_) >= 6 and b_.startswith(a_)))):
                at = [x for x in secs if readings.title_key(x[1]) == readings.title_key(title)]
            who = re.sub(r'\s+', ' ', at[0][2]).strip() if len(at) == 1 else ''
            if who and who.lower() not in ('various', 'unknown'):
                found[i][f] = who
            else:
                missed.append([i, f, f'{len(at)} sections of its title' if len(at) != 1 else f'the section gives {who or "no one"}'])
        time.sleep(PAUSE)
    n = sum(len(v) for v in want.values())
    lines = ['# Story Hour: writers for the stories credited to "Various" or no one', '',
             f'{sum(len(v) for v in found.values())} of {n} stories in {len(want)} collections found on LibriVox\'s catalog pages; {len(missed)} not:', '']
    lines += [f'- {i} {f}: {why}' for i, f, why in missed]
    lines += ['', 'A page without the table: ' + seen_page[0]] if seen_page else []
    write('storyauthors', {'authors': found, 'missed': missed}, lines)


# ---- Stations to come: the night-time skywave stations and the daytimer (Matt's calls of 9 Dec 2026) --------------
# Each candidate is a group, a name and an advanced-search query. The Archive is searched by title, creator, subject
# and collection, so a query catches what is named for its kind; years and collections show what it caught.
# Most kinds are looked for among radio's own collections (RADIO), since the Archive's podcasts and LibriVox readings
# share their words ("round table", "farm", "breakfast club"); the first pass, without it, caught mostly those.
RADIO = '(collection:oldtimeradio OR collection:radioprograms OR identifier:OTRR_* OR identifier:Otrr_* OR subject:"old time radio" OR subject:otr)'
NEWSTALK = [
    ('News', 'Newscasts', f'{RADIO} AND (title:(news OR newscast OR newscasts OR "news of the world" OR "world news" OR "news roundup") OR subject:(news OR newscasts))'),
    ('News', 'Wartime news and documentaries', f'{RADIO} AND title:(war OR wwii OR "d-day" OR "pearl harbor" OR "v-e day" OR "v-j day") AND title:(news OR report OR words OR sound)'),
    ('Commentary', 'Commentators', f'{RADIO} AND (title:(murrow OR kaltenborn OR heatter OR winchell OR "lowell thomas" OR "fulton lewis" OR "paul harvey" OR '
     '"drew pearson" OR "elmer davis" OR "gram swing" OR sevareid OR "edward p. morgan" OR "morgan beatty" OR "john w. vandercook") OR creator:(murrow OR kaltenborn OR '
     'heatter OR winchell OR "lowell thomas" OR "fulton lewis" OR "paul harvey" OR "drew pearson" OR "elmer davis" OR sevareid))'),
    ('Forums', 'Public-affairs forums and interviews', f'{RADIO} AND title:("town meeting of the air" OR "round table" OR "meet the press" OR "capitol cloakroom" OR '
     '"invitation to learning" OR "reviewing stand" OR "face the nation" OR "report to the nation" OR "american forum of the air" OR "people\'s platform" OR '
     '"wake up america" OR "you and the world" OR "university of chicago")'),
    ('Talk', 'Talk hosts', 'mediatype:audio AND (title:("long john nebel" OR "jean shepherd" OR "barry gray" OR "joe pyne" OR "barry farber" OR "bob and ray" OR '
     '"candy jones" OR "party line") OR creator:("long john nebel" OR "jean shepherd" OR "barry gray" OR "joe pyne" OR "barry farber" OR "bob and ray"))'),
    ('Talk', 'NBC Monitor', 'mediatype:audio AND title:monitor AND (title:nbc OR creator:nbc OR subject:nbc)'),
    ('Public domain', 'Voice of America, before 1980', 'mediatype:audio AND (title:"voice of america" OR creator:"voice of america" OR subject:"voice of america") AND '
     'date:[1940-01-01 TO 1979-12-31]'),
    ('Public domain', 'Armed Forces Radio', 'mediatype:audio AND (title:afrs OR title:"armed forces radio" OR creator:"armed forces radio" OR subject:"armed forces radio")'),
]
FULLSERVICE = [
    ('Farm', 'Farm and home programs', f'{RADIO} AND (title:("farm and home" OR "farm hour" OR farm OR farmer OR farmers OR "4-h" OR livestock OR grange OR '
     '"market report" OR "aunt sammy" OR "country journal") OR subject:(agriculture OR farm OR farming))'),
    ('Farm', 'The Department of Agriculture\'s radio', 'mediatype:audio AND (title:("aunt sammy" OR "housekeepers\' chat" OR "national farm and home") OR '
     'creator:("department of agriculture" OR usda)) AND NOT collection:podcasts'),
    ('Sports', 'Sports broadcasts and shows', f'{RADIO} AND (title:(baseball OR "world series" OR boxing OR football OR "sports newsreel" OR "cavalcade of sports" '
     'OR sports) OR subject:(sports OR baseball))'),
    ('Music programs', 'Country radio shows', f'{RADIO} AND title:("grand ole opry" OR "national barn dance" OR "louisiana hayride" OR "renfro valley" OR '
     '"ozark jubilee" OR "town hall party" OR "country style" OR "barn dance" OR hillbilly OR jamboree OR "light crust doughboys" OR "bob wills" OR '
     'o\'daniel OR "melody roundup" OR "town and country" OR hoedown OR "western caravan" OR "country music time")'),
    ('Gospel', 'Gospel and religious radio', f'{RADIO} AND (title:(gospel OR "revival hour" OR "lutheran hour" OR "back to the bible" OR "hour of decision" OR '
     '"church of the air" OR "hymns of all churches" OR "sacred heart" OR quartet OR "light and life" OR "family theater") OR subject:(gospel OR religious OR religion))'),
    ('Talk', 'Homemaker and morning shows', f'{RADIO} AND title:("aunt sammy" OR "betty crocker" OR "mary margaret mcbride" OR "arthur godfrey" OR '
     '"breakfast club" OR "galen drake" OR "kate smith" OR homemaker OR "home forum" OR "don mcneill" OR "house party" OR "art linkletter" OR "queen for a day")'),
    ('Public service', 'Government transcriptions: Treasury, veterans, civil defense, recruiting', 'mediatype:audio AND title:("guest star" OR "treasury star parade" OR '
     '"proudly we hail" OR "here\'s to veterans" OR "stars for defense" OR "country style usa" OR "navy hour" OR "army hour" OR "air force hour" OR '
     '"civil defense" OR "savings bonds" OR "time for defense" OR "family theater" OR "army bandstand" OR "navy hoedown" OR "country music time")'),
    ('Public service', 'Public service announcements', f'{RADIO} AND (title:("public service" OR psa OR "civil defense" OR conelrad OR smokey OR "savings bond") '
     'OR subject:("public service announcements" OR "public service announcement"))'),
    ('Local radio', 'AM stations\' airchecks before 1966', 'mediatype:audio AND (title:aircheck OR title:"air check" OR subject:aircheck OR subject:airchecks OR '
     'collection:airchecks) AND date:[1930-01-01 TO 1965-12-31]'),
    ('Local radio', 'Swap shops and call-in shows', 'mediatype:audio AND title:("swap shop" OR tradio OR "trading post" OR "party line" OR "dial a deal" OR '
     '"bargain counter" OR "radio auction") AND date:[1930-01-01 TO 1979-12-31]'),
]
FORMAT_FIELDS = 'identifier,title,date,year,downloads,item_size,licenseurl,collection,creator'
FORMAT_TOP = 500    # the most downloaded, for each candidate's years, collections and licences
FORMAT_READ = 25    # of those, the most downloaded read whole: their files' hours, stream-only, licence


def found_count(q):
    """How many items the advanced search finds for q."""
    return get('https://archive.org/advancedsearch.php?' + urllib.parse.urlencode({'q': q, 'fl[]': 'identifier', 'rows': 0, 'output': 'json'}, doseq=True)
               ).get('response', {}).get('numFound', 0)


def year_of(it):
    y = str(it.get('year') or '')[:4] or str(it.get('date') or '')[:4]
    return int(y) if y.isdigit() else int((date_of(it.get('title')) or '0')[:4] or 0)


def formats(part, heading, intro, cands):
    data, L = {}, [f'# {heading}', '', intro, '',
                   '| Group | Candidate | Items | Dated before 1976 | Hours in the 25 most downloaded | Stream-only of those | Licensed (CC or PD) of those | Years | Collections |',
                   '|---|---|---|---|---|---|---|---|---|']
    sections = []
    for group, label, q in cands:
        try:
            n, docs = found_count(q), search(q, FORMAT_FIELDS, rows=FORMAT_TOP)
        except Exception as e:  # noqa: BLE001  (a query the Archive refuses: say so and go on)
            data[label] = {'group': group, 'query': q, 'error': f'{type(e).__name__}: {e}'[:200]}
            L.append(f'| {group} | {label} | error: {cell(data[label]["error"], 80)} | | | | | | |')
            continue
        read = fetch([d['identifier'] for d in docs[:FORMAT_READ]], f'{part}: {label}', lambda md: {'item': item(md), 'files': once(files(md))})
        ok = {i: x for i, x in read.items() if 'error' not in x}
        hours = sum(f['secs'] for x in ok.values() for f in x['files']) / 3600
        stream = sum(1 for x in ok.values() if x['item']['restricted'])
        licensed = sum(1 for x in ok.values() if x['item']['licenseurl'])
        ys = sorted(y for y in (year_of(d) for d in docs) if 1900 <= y <= 2030)
        old = sum(1 for y in ys if y < 1976)
        cols = Counter(c for d in docs for c in lst(d.get('collection')) if c not in ('audio', 'opensource_audio', 'community', 'audio_music'))
        data[label] = {'group': group, 'query': q, 'found': n, 'top': docs, 'read': read}
        L.append(f'| {group} | {label} | {n:,} | {old} of {len(ys)} dated | {hours:,.0f} | {stream} of {len(ok)} | {licensed} of {len(ok)} | '
                 f'{(str(ys[0]) + "–" + str(ys[-1])) if ys else ""} | {cell(", ".join(c for c, _ in cols.most_common(4)), 70)} |')
        sections += [f'## {label} ({group})', '', f'Query: `{q}`', '', f'{n:,} items. The most downloaded, read whole:', '',
                     '| Item | Title | Year | Downloads | Files | Hours | Stream-only | Licence |', '|---|---|---|---|---|---|---|---|']
        for d in docs[:FORMAT_READ]:
            x = read.get(d['identifier']) or {}
            if 'error' in x:
                sections.append(f'| {d["identifier"]} | {cell(d.get("title"), 60)} | {year_of(d) or ""} | {d.get("downloads") or 0} | {cell(x["error"], 40)} | | | |')
                continue
            sections.append(f'| {d["identifier"]} | {cell(d.get("title"), 60)} | {year_of(d) or ""} | {d.get("downloads") or 0} | {len(x.get("files", []))} | '
                            f'{sum(f["secs"] for f in x.get("files", [])) / 3600:.1f} | {"yes" if x.get("item", {}).get("restricted") else ""} | '
                            f'{cell(x.get("item", {}).get("licenseurl"), 50)} |')
        sections.append('')
    write(part, {'candidates': data}, L + [''] + sections)


def newstalk():
    formats('newstalk', 'Survey: news and talk for the night-time skywave stations',
            "Matt's calls of 9 Dec 2026: after a listener's sunset, distant clear-channel stations in news and talk drift in, as WABC, WGN and WRKO "
            "ran. What the Archive has for them, by kind. Rights differ by kind: the government's own (the Voice of America, Armed Forces Radio) are "
            "public domain; network news and talk are the networks' and hosts', as the old-time radio the stations play now is.", NEWSTALK)


def fullservice():
    formats('fullservice', 'Survey: a full-service daytimer',
            "Matt's calls of 9 Dec 2026: a small-town daytimer, full service: news, sports, music programs, talk and local programs (high school "
            "sports, a swap shop like Dial a Deal), with gospel on Sunday mornings as the Gramophone's sacred hour. What the Archive has for it, by "
            "kind. The government's transcriptions (Treasury, veterans, civil defense, recruiting, the Department of Agriculture) are public domain "
            "works of the US government, though their music and guests may not be; local programs that are gone would be made here, as the "
            "stations' own announcements are.", FULLSERVICE)


# ---- The stations to come, read whole (third pass, Matt's calls of 9 Dec 2026) -----------------------------------
# Every kind of the second pass, with no years left out (the Voice of America, airchecks and swap shops had been held
# to before 1980 or 1966), and modern kinds beside them: Art Bell's Coast to Coast AM and the overnight network talk
# of the 1970s to 2000s, news under open licences, modern farm, sports, gospel and small-station recordings, and Paul
# Harvey's news and comment.
NOT_PODCASTS = 'NOT collection:podcasts NOT collection:podcasts_miscellaneous NOT collection:podcasts_mirror'
NIGHT_NEWS = [k for k in NEWSTALK if k[0] in ('News', 'Commentary', 'Forums')] + [
    ('Commentary', 'Paul Harvey', 'mediatype:audio AND (title:"paul harvey" OR creator:"paul harvey")'),
    ('News, open licence', 'Democracy Now! and Pacifica', 'mediatype:audio AND (title:"democracy now" OR creator:"democracy now" OR creator:pacifica OR '
     'title:"free speech radio news" OR collection:pacificaradioarchives)'),
]
NIGHT_TALK = [k for k in NEWSTALK if k[0] in ('Talk', 'Public domain') and not k[1].startswith('Voice of America')] + [
    ('Public domain', 'Voice of America', 'mediatype:audio AND (title:"voice of america" OR creator:"voice of america" OR subject:"voice of america")'),
    ('Talk, modern', "Art Bell and Coast to Coast AM", 'mediatype:audio AND (creator:"art bell" OR title:"art bell" OR title:"coast to coast am" OR '
     'title:"coast to coast a.m." OR creator:"coast to coast am" OR (title:dreamland AND title:bell) OR title:"midnight in the desert")'),
    ('Talk, modern', 'Overnight and network talk, 1970s to 2000s', f'mediatype:audio AND (title:("larry king show" OR "jim bohannon" OR "bruce williams" OR '
     f'talknet OR "joey reynolds" OR "phil hendrie" OR "bob grant" OR "sally jessy raphael" OR "neal boortz" OR "tom snyder" OR "mutual broadcasting") OR '
     f'creator:("larry king" OR "jim bohannon" OR "bruce williams" OR "joey reynolds" OR "phil hendrie" OR "bob grant")) {NOT_PODCASTS}'),
]
DAY_PROGRAMS = [k for k in FULLSERVICE if k[0] in ('Farm', 'Sports', 'Music programs', 'Gospel')] + [
    ('Farm, modern', 'Farm and market broadcasts', f'mediatype:audio AND title:("farm report" OR "farm news" OR "market report" OR "farm broadcast" OR '
     f'"ag report" OR "farm and ranch" OR "livestock report" OR "grain report") {NOT_PODCASTS}'),
    ('Sports, modern', 'High school and minor-league broadcasts', f'mediatype:audio AND title:("high school football" OR "high school basketball" OR '
     f'"play-by-play" OR "play by play" OR "minor league" OR "state championship" OR "homecoming game") {NOT_PODCASTS}'),
    ('Gospel, modern', 'Southern gospel and gospel hours', f'mediatype:audio AND title:("southern gospel" OR "gospel hour" OR "gospel quartet" OR '
     f'"singing convention" OR "gospel time" OR "gospel jubilee") {NOT_PODCASTS}'),
]
DAY_SERVICE = [k for k in FULLSERVICE if k[0] in ('Talk', 'Public service')] + [
    ('Local radio', "Stations' airchecks", 'mediatype:audio AND (title:aircheck OR title:"air check" OR subject:aircheck OR subject:airchecks OR collection:airchecks)'),
    ('Local radio', 'Swap shops and call-in shows', 'mediatype:audio AND title:("swap shop" OR tradio OR "trading post" OR "party line" OR "dial a deal" OR '
     '"bargain counter" OR "radio auction" OR "swap and shop" OR "buy sell trade")'),
    ('Local radio, modern', "Today's stations, recorded (Radio Station Archives)", 'collection:radiostationarchives'),
]
INVENTORY_READ = 400  # each kind's most downloaded items, read whole


def any_date(s):
    """A date in a title or file name, any year from 1920 to 2029, as YYYY-MM-DD or YYYY; or ''. Two-digit years count
    only in a full date (98-03-12: 1998)."""
    s = str(s or '')
    m = re.search(r'(?<!\d)(19[2-9]\d|20[0-2]\d)[-._ ]?(0[1-9]|1[0-2])[-._ ]?([0-2]\d|3[01])(?!\d)', s)
    if m:
        return '-'.join(m.groups())
    m = re.search(r'(?<!\d)(\d\d)[-._](0[1-9]|1[0-2])[-._]([0-2]\d|3[01])(?!\d)', s)
    if m:
        y = int(m.group(1))
        return f'{1900 + y if y >= 20 else 2000 + y}-{m.group(2)}-{m.group(3)}'
    m = re.search(r'(?<!\d)(19[2-9]\d|20[0-2]\d)(?!\d)', s)
    return m.group(1) if m else ''


GENERIC_CREATORS = re.compile(r'^(various|unknown|n/?a|none|old time radio researchers?( group)?|otrr|otr|radio|public domain|archive)\b', re.I)


def series_stem(t):
    """A title with its dates, numbers, parts and volumes taken off: what an item's series is called."""
    t = str(t or '').lower()
    t = re.sub(r'(?<!\d)(19|20)\d\d([-/._ ]\d{1,2}([-/._ ]\d{1,2})?)?(?!\d)', ' ', t)
    t = re.sub(r'(?<!\d)\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}(?!\d)', ' ', t)
    t = re.sub(r'\b(pt|part|vol|volume|disc|disk|set|no|number|episode|ep|eps|show|shows|program|hour|reel|tape|cd)\.?\s*\d+\b', ' ', t)
    t = re.sub(r'\d+', ' ', t)
    t = re.sub(r"[^a-z&' ]+", ' ', t)
    return re.sub(r'\s+', ' ', t).strip()[:60] or '(untitled)'


def series_of(doc, it):
    """An item's series: its creator, unless that's generic, else its title's stem."""
    c = (it.get('creator') or text(doc.get('creator')) or '').strip()
    return c[:60].strip() if c and not GENERIC_CREATORS.match(c) else series_stem(it.get('title') or doc.get('title'))


def inventory(part, heading, intro, cands, read=INVENTORY_READ, spot=None, extra=None):
    """Each kind's read most downloaded items, read whole and grouped into series. spot: also count the files that
    short (seconds), for spots and PSAs. extra: (data, lines) another survey adds after the kinds."""
    sp = f' Spots ({spot} s or less) |' if spot else ''
    data, L = {}, [f'# {heading}', '', intro, '',
                   '| Group | Kind | Items found | Read | Series | Hours read | Years (titles and files) | Licensed of those read | Stream-only of those read |' + sp,
                   '|---|---|---|---|---|---|---|---|---|' + ('---|' if spot else '')]
    sections = []
    for group, label, q in cands:
        try:
            n, docs = found_count(q), search(q, FORMAT_FIELDS, rows=read)
        except Exception as e:  # noqa: BLE001  (a query the Archive refuses: say so and go on)
            data[label] = {'group': group, 'query': q, 'error': f'{type(e).__name__}: {e}'[:200]}
            L.append(f'| {group} | {label} | error: {cell(data[label]["error"], 80)} | | | | | | |')
            continue
        docs = docs[:read]
        got = fetch([d['identifier'] for d in docs], f'{part}: {label}', lambda md: {'item': item(md), 'files': once(files(md))})
        by = defaultdict(lambda: {'items': [], 'files': 0, 'secs': 0.0, 'years': [], 'licensed': 0, 'stream': 0, 'collections': Counter(), 'downloads': 0, 'spots': 0})
        for d in docs:
            x = got.get(d['identifier']) or {}
            if 'error' in x:
                continue
            it, fs = x['item'], x['files']
            sr = by[series_of(d, it)]
            sr['items'].append(d['identifier'])
            sr['files'] += len(fs)
            sr['secs'] += sum(f['secs'] for f in fs)
            sr['spots'] += sum(1 for f in fs if spot and f['secs'] <= spot)
            sr['licensed'] += bool(it['licenseurl'])
            sr['stream'] += it['restricted']
            sr['downloads'] += d.get('downloads') or 0
            sr['collections'].update(c for c in it['collection'] if c not in ('audio', 'opensource_audio', 'community', 'audio_music'))
            ys = [any_date(f['name'])[:4] for f in fs] + [any_date(f['title'])[:4] for f in fs]
            ys = [int(y) for y in ys if y] or [y for y in [int(any_date(it['title'])[:4] or 0) or year_of(d)] if y]
            sr['years'] += ys
        rows = sorted(by.items(), key=lambda kv: -kv[1]['secs'])
        allyears = sorted(y for _, sr in rows for y in sr['years'] if 1920 <= y <= 2029)
        hours = sum(sr['secs'] for _, sr in rows) / 3600
        nread = sum(len(sr['items']) for _, sr in rows)
        span = lambda ys: f'{ys[0]}–{ys[-1]} (most {ys[len(ys) // 2]})' if ys else ''  # noqa: E731
        L.append(f'| {group} | {label} | {n:,} | {nread} | {len(rows)} | {hours:,.0f} | {span(allyears)} | '
                 f'{sum(sr["licensed"] for _, sr in rows)} | {sum(sr["stream"] for _, sr in rows)} |' + (f' {sum(sr["spots"] for _, sr in rows):,} |' if spot else ''))
        data[label] = {'group': group, 'query': q, 'found': n, 'read': got,
                       'series': {k: {**{f: v[f] for f in ('items', 'files', 'secs', 'licensed', 'stream', 'downloads', 'spots')}, 'years': sorted(v['years']),
                                      'collections': dict(v['collections'].most_common(5))} for k, v in rows}}
        sections += [f'## {label} ({group})', '', f'Query: `{q}`', '', f'{n:,} items found; the {nread} most downloaded read whole, in {len(rows)} series '
                     f'(an item\'s creator, or its title without dates and numbers). The 40 longest:', '',
                     '| Series | Items | Files | Hours | Years | Licensed | Stream-only | Collections | An item |' + (' Spots |' if spot else ''),
                     '|---|---|---|---|---|---|---|---|---|' + ('---|' if spot else '')]
        for k, sr in rows[:40]:
            ys = sorted(y for y in sr['years'] if 1920 <= y <= 2029)
            sections.append(f'| {cell(k, 50)} | {len(sr["items"])} | {sr["files"]} | {sr["secs"] / 3600:,.1f} | {span(ys)} | {sr["licensed"]} | {sr["stream"]} | '
                            f'{cell(", ".join(c for c, _ in sr["collections"].most_common(2)), 40)} | {sr["items"][0]} |' + (f' {sr["spots"]} |' if spot else ''))
        sections.append('')
    xdata, xlines = extra or ({}, [])
    write(part, {'kinds': data, **xdata}, L + [''] + sections + xlines)


INTRO3 = ("The third pass (Matt's calls of 9 Dec 2026: every kind read whole, the years left open). Each kind's {read} most downloaded "
          "items are read whole and grouped into series by creator, or by title without its dates and numbers. Years come from "
          "the titles and file names, so a set uploaded in 2011 of broadcasts from 1944 counts as 1944. Licences are what the "
          "uploaders marked; nothing here is checked for rights, and nothing is picked.")


def nightnews():
    inventory('nightnews', 'Survey, third pass: news for the night-time skywave stations', INTRO3.format(read=INVENTORY_READ), NIGHT_NEWS)


def nighttalk():
    inventory('nighttalk', 'Survey, third pass: talk for the night-time skywave stations', INTRO3.format(read=INVENTORY_READ), NIGHT_TALK)


def dayprograms():
    inventory('dayprograms', "Survey, third pass: the daytimer's programs (farm, sports, music, gospel)", INTRO3.format(read=INVENTORY_READ), DAY_PROGRAMS)


def dayservice():
    inventory('dayservice', "Survey, third pass: the daytimer's talk, public service and local radio", INTRO3.format(read=INVENTORY_READ), DAY_SERVICE)


# ---- The stations to come, fourth pass (Matt's calls of 9 Dec 2026, evening) ------------------------------------------
# The night station is a New York clear channel in news and talk, the daytimer a full-service station in Ottumwa, Iowa.
# Both lean on the 1990s and 2000s, with the 1970s to the 2020s to fill gaps. Coast to Coast AM airs only as Art Bell's
# show. Breaks run each show's own clock at full length, so the stations need commercials and PSAs of every era.
ARTBELL_Q = ('mediatype:audio AND (creator:"art bell" OR title:"art bell" OR title:"coast to coast am" OR title:"coast to coast a.m." OR '
             'creator:"coast to coast am" OR (title:dreamland AND title:bell) OR title:"midnight in the desert" OR '
             '(title:"somewhere in time" AND title:bell) OR (title:"dark matter" AND title:bell))')
# Who hosts a night, from its file's own name and tags first, then its item's: Art Bell's guest and later hosts by name,
# and Dreamland after 1999 was Whitley Strieber's. A Coast to Coast AM night before 2003 that names no one was Bell's
# show (George Noory took the weeknights in January 2003); after that, unnamed, it's counted apart.
OTHER_HOST = re.compile(r'noory|punnett|knapp|rollye|siegel|hilly ?rose|barbara simpson|strieber|connie willis|john b\.? ?wells|lisa garr|'
                        r'dave schrader|richard syrett|jimmy church|heather wade|david ?icke ?show', re.I)
BELL = re.compile(r'art\W{0,2}bell|artbell|\bab\b|midnight in the desert|dark matter|somewhere in time|dreamland', re.I)
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def real_day(d):
    """Whether YYYY-MM-DD is a day the calendar has (a file name can say 1997-02-30)."""
    import datetime
    try:
        datetime.date.fromisoformat(d)
        return True
    except ValueError:
        return False


def bell_show(name):
    n = name.lower()
    return ('Dreamland' if 'dreamland' in n else 'Somewhere in Time' if 'somewhere in time' in n else
            'Midnight in the Desert' if 'midnight in the desert' in n else 'Dark Matter' if 'dark matter' in n else 'Coast to Coast AM')


def bell_host(f, it, ident, d):
    """'bell', 'other' or 'unnamed' for a file dated d."""
    own = ' '.join(str(f.get(k) or '') for k in ('name', 'title', 'artist', 'album'))
    whole = f'{it["title"]} {it["creator"]} {ident}'
    for t in (own, whole):
        if OTHER_HOST.search(t) and not (t is whole and BELL.search(own)):
            return 'other'
        if BELL.search(t):
            return 'other' if 'dreamland' in t.lower() and d >= '2000' and 'bell' not in t.lower() else 'bell'
    return 'bell' if d < '2003' else 'unnamed'


def artbell():
    """Every item the Art Bell search finds, read whole: each night's show by its date, the items that hold it, its
    files and length, so a night on the air can be matched to a night of the show."""
    import datetime
    n, docs = found_count(ARTBELL_Q), search(ARTBELL_Q, FORMAT_FIELDS, rows=1000, pages=9)
    got = fetch([d['identifier'] for d in docs], 'artbell', lambda md: {'item': item(md), 'files': [
        [f['name'], f['secs'], f['title'], f['album']] for f in once(files(md))]})
    nights = defaultdict(list)  # date -> [{id, show, host, files, secs, licensed, stream}]
    for ident, x in got.items():
        if 'error' in x:
            continue
        it, by = x['item'], defaultdict(list)
        for name, secs, title, album in x['files']:
            d = any_date(name) or any_date(title)
            if len(d) == 10 and real_day(d):
                by[d].append({'name': name, 'secs': secs, 'title': title, 'album': album})
        for d, fs in by.items():
            hosts = Counter(bell_host(f, it, ident, d) for f in fs)
            nights[d].append({'id': ident, 'show': bell_show(' '.join(f['name'] + ' ' + f['title'] for f in fs) + ' ' + it['title']),
                              'host': hosts.most_common(1)[0][0], 'files': [f['name'] for f in sorted(fs, key=lambda f: f['name'])],
                              'secs': round(sum(f['secs'] for f in fs)), 'licensed': bool(it['licenseurl']), 'stream': it['restricted']})
    best = {}  # a night's Bell show: the playable item holding the most of it
    for d, srcs in nights.items():
        ok = [s for s in srcs if s['host'] == 'bell' and not s['stream']]
        if ok:
            best[d] = max(ok, key=lambda s: (s['secs'], -len(s['files'])))
    hosts = Counter()
    for d, srcs in nights.items():
        hosts['Art Bell' if d in best else 'other hosts' if any(s['host'] == 'other' for s in srcs) else
              'stream-only' if any(s['host'] == 'bell' for s in srcs) else 'unnamed, 2003 on'] += 1
    ok = [x for x in got.values() if 'error' not in x]
    L = ['# Survey, fourth pass: every night of Art Bell on the Archive', '',
         "Matt's calls of 9 Dec 2026: Coast to Coast AM airs only as Art Bell's show, and each night on the air is matched to a night of "
         "it (2026's calendar is 1998's and 2027's is 1999's, so many nights can be the same date and weekday). Every item the search "
         "finds is read whole. A night's date comes from its file names or tags (uploaders differ on whether a show is dated by its "
         "evening or its morning); its host from the file's own name and tags first, then its item's. A night before 2003 that names "
         "no one counts as Bell's, since George Noory took the weeknights in January 2003. Each of Bell's nights is played from "
         "the item that holds the most of it, never a stream-only one.", '',
         f'Query: `{ARTBELL_Q}`', '',
         f'{n:,} items found, {len(docs):,} listed, {len(ok):,} read ({len(docs) - len(ok)} failed or gone). Dated nights: '
         + ', '.join(f'{k} {v:,}' for k, v in hosts.most_common()) + '.', '']
    yrs = defaultdict(lambda: {'n': 0, 'secs': 0, 'shows': Counter()})
    for d, s in best.items():
        y = yrs[d[:4]]
        y['n'] += 1
        y['secs'] += s['secs']
        y['shows'][s['show']] += 1
    L += ['## By year', '', '| Year | Nights | Hours | Shows |', '|---|---|---|---|']
    L += [f'| {y} | {v["n"]} | {v["secs"] / 3600:,.0f} | {", ".join(f"{k} {c}" for k, c in v["shows"].most_common())} |' for y, v in sorted(yrs.items())]
    days = Counter(WEEKDAYS[datetime.date.fromisoformat(d).weekday()] for d in best)
    L += ['', '## By weekday (of the date given)', '', '| ' + ' | '.join(WEEKDAYS) + ' |', '|' + '---|' * 7, '| ' + ' | '.join(str(days[w]) for w in WEEKDAYS) + ' |']
    hs = sorted(s['secs'] / 3600 for s in best.values())
    q = lambda p: hs[min(len(hs) - 1, int(p * len(hs)))] if hs else 0  # noqa: E731
    bands = Counter(min(int(h), 5) for h in hs)
    one = sum(1 for s in best.values() if len(s['files']) == 1)
    L += ['', "## How long a night's show runs", '',
          f'{one:,} of {len(best):,} nights are one file. Hours: tenth percentile {q(.1):.1f}, quarter {q(.25):.1f}, median {q(.5):.1f}, '
          f'three quarters {q(.75):.1f}, ninetieth {q(.9):.1f}.', '',
          '| Under 1 h | 1–2 h | 2–3 h | 3–4 h | 4–5 h | 5 h or more |', '|---|---|---|---|---|---|',
          '| ' + ' | '.join(str(bands[b]) for b in range(6)) + ' |']
    L += ['', '## The calendar matches', '', "Nights with a Bell show on the same date in the year that shares the calendar (2026: 1998; 2027: 1999), and on "
          "the same date in any year.", '', '| Month | 1998 (2026) | 1999 (2027) | Any year, of the month\'s days |', '|---|---|---|---|']
    for m in range(1, 13):
        n98 = sum(1 for d in best if d.startswith(f'1998-{m:02d}'))
        n99 = sum(1 for d in best if d.startswith(f'1999-{m:02d}'))
        md = {d[5:] for d in best if d[5:7] == f'{m:02d}'}
        L.append(f'| {datetime.date(2001, m, 1):%B} | {n98} | {n99} | {len(md)} of {(datetime.date(2001 + m // 12, m % 12 + 1, 1) - datetime.date(2001, m, 1)).days + (m == 2)} |')
    items_by = defaultdict(lambda: [0, 0])
    for s in best.values():
        items_by[s['id']][0] += 1
        items_by[s['id']][1] += s['secs']
    L += ['', '## The items that hold the most nights', '', '| Item | Title | Nights | Hours | Licence |', '|---|---|---|---|---|']
    for ident, (k, secs) in sorted(items_by.items(), key=lambda kv: -kv[1][1])[:40]:
        it = got[ident]['item']
        L.append(f'| {ident} | {cell(it["title"], 60)} | {k} | {secs / 3600:,.0f} | {cell(it["licenseurl"], 40)} |')
    write('artbell', {'query': ARTBELL_Q, 'found': n, 'nights': nights, 'best': best,
                      'items': {i: x['item'] for i, x in got.items() if 'error' not in x}, 'errors': {i: x['error'] for i, x in got.items() if 'error' in x}}, L)


# The night station's talk, the 1970s to the 2020s: hosts by name (a podcast copy of a radio show is still the show, so
# podcasts aren't left out here; the collections column shows where each lives).
NIGHT_HOSTS = [
    ('Talk, network', 'Network talk, evenings and overnight', 'mediatype:audio AND (title:("larry king" OR "jim bohannon" OR "bruce williams" OR talknet OR '
     '"sally jessy raphael" OR "bernard meltzer" OR "joey reynolds" OR "ray briem" OR "john batchelor" OR "other side of midnight" OR "frank morano" OR '
     '"red eye radio" OR "doug stephan" OR "joy browne" OR "tom leykis") OR creator:("larry king" OR "jim bohannon" OR "bruce williams" OR "joey reynolds" OR '
     '"ray briem" OR "john batchelor" OR "frank morano" OR "joy browne" OR "tom leykis"))'),
    ('Talk, local', 'Clear-channel and big-city hosts', 'mediatype:audio AND title:(brudnoy OR "larry glick" OR "extension 720" OR "milt rosenberg" OR '
     'nightside OR "steve and johnnie" OR "ed schwartz" OR "barry gray" OR "bob grant" OR "barry farber" OR "gene burns" OR "jerry williams" OR '
     '"john gambling" OR "rambling with gambling" OR "joan hamburg" OR "curtis and kuby" OR "curtis sliwa" OR "jim eason" OR "michael jackson show")'),
    ('Stations', 'The clear-channel stations recorded', f'mediatype:audio AND title:(wabc OR wor OR wgn OR wbz OR kmox OR wlw OR wbap OR wwl OR kdka OR wcco OR '
     f'whas OR wjr OR wsb OR koa OR kfi OR kgo OR wtic OR wtam OR wrva OR wsm OR wcbs OR wnbc OR wmca OR wnew OR whn OR wfan OR kyw OR wls OR wbbm OR wham OR '
     f'wbt OR kfab OR kvoo OR wwva OR woai OR ksl OR kex OR wowo OR "1010 wins") {NOT_PODCASTS}'),
    ('Talk, trucking', 'Overnight trucker shows', 'mediatype:audio AND title:("bill mack" OR "midnight cowboy" OR "road gang" OR "dave nemo" OR '
     '"charlie douglas" OR "truckin bozo" OR "truckin\' bozo" OR "dale sommers" OR "midnight trucking" OR "trucking network" OR "interstate radio network" OR '
     '"country crossroads")'),
    ('Sports', 'Sports talk', 'mediatype:audio AND title:("sports byline" OR "ron barr" OR "sports babe" OR "jim rome" OR "steve somers" OR "mike and the mad dog" OR '
     '"mike & the mad dog" OR wfan OR "espn radio" OR "fox sports radio" OR "sporting news radio" OR "sports talk" OR sportstalk OR "sports phone")'),
    ('Sports', 'Play-by-play, 1970s on', 'mediatype:audio AND title:("radio broadcast" OR "radio call" OR "play-by-play" OR "play by play" OR "full game" OR '
     '"complete game") AND title:(yankees OR mets OR cubs OR "white sox" OR cardinals OR reds OR tigers OR braves OR orioles OR "red sox" OR phillies OR '
     'pirates OR knicks OR nets OR celtics OR lakers OR bulls OR pistons OR rangers OR islanders OR devils OR bruins OR "red wings" OR blackhawks OR giants OR '
     'jets OR football OR basketball OR hockey OR baseball) AND date:[1970-01-01 TO 2029-12-31]'),
    ('Talk, late night', 'Late-night and paranormal talk beyond Art Bell', 'mediatype:audio AND title:("jeff rense" OR "sightings on the radio" OR '
     '"whitley strieber" OR "unknown country" OR "clyde lewis" OR "heather wade" OR "jimmy church" OR "the paracast" OR "darkness radio" OR "after hours am" OR '
     '"x zone" OR "rob mcconnell" OR "hilly rose" OR "mike siegel")'),
    ('Talk, issues', 'Political and issues talk', 'mediatype:audio AND (title:("rush limbaugh" OR "sean hannity" OR "michael savage" OR "savage nation" OR '
     '"mark levin" OR "gordon liddy" OR "neal boortz" OR "michael medved" OR "dennis prager" OR "laura ingraham" OR "hugh hewitt" OR "radio factor" OR '
     '"alan colmes" OR "jim hightower" OR "thom hartmann" OR "randi rhodes" OR "al franken show" OR "ed schultz" OR "mike malloy" OR "stephanie miller" OR '
     '"air america" OR "mike gallagher" OR "bill press") OR creator:("rush limbaugh" OR "sean hannity" OR "michael savage" OR "mark levin" OR '
     '"thom hartmann" OR "randi rhodes" OR "mike malloy"))'),
    ('Talk, advice', 'Advice, money, health and tech talk', 'mediatype:audio AND title:("clark howard" OR "dave ramsey" OR "dean edell" OR "dr. laura" OR '
     '"laura schlessinger" OR "kim komando" OR "leo laporte" OR "the tech guy" OR "bob brinker" OR moneytalk OR "handel on the law" OR "joy browne" OR '
     '"toni grant" OR "ric edelman" OR "the garden show" OR "computer america" OR "car talk")'),
    ('News, network', 'Network newscasts, 1970s on', 'mediatype:audio AND title:("cbs news" OR "abc news" OR "nbc news" OR "mutual news" OR "cnn radio" OR '
     '"ap network news" OR "world news roundup" OR "news on the hour" OR "westwood one news" OR "fox news radio" OR "abc information network" OR newscast) '
     'AND date:[1970-01-01 TO 2029-12-31]'),
]
# Commercials and PSAs of every era, from the old-time ones the stations play now to today's, and the short features
# stations filled breaks with (Coast to Coast AM's clock fills its local breaks with a consumer feature and PSAs).
SPOTS = [
    ('Commercials', 'Old-time radio commercials', f'{RADIO} AND title:(commercial OR commercials OR advert OR adverts OR advertisement OR advertisements OR '
     'jingles OR sponsor)'),
    ('Commercials', 'Radio commercials, any era', 'mediatype:audio AND (title:("radio commercial" OR "radio commercials" OR "radio ad" OR "radio ads" OR '
     '"radio spot" OR "radio spots" OR "radio advertising" OR "radio advertisement" OR "old commercials" OR "vintage commercials" OR "classic commercials" OR '
     '"commercial jingles") OR subject:("radio commercials" OR "radio advertising" OR "radio commercial" OR "radio ads"))'),
    ('Commercials', 'Commercials by decade', 'mediatype:audio AND title:(commercial OR commercials OR ads OR adverts OR spots) AND title:(1960s OR 1970s OR '
     '1980s OR 1990s OR 2000s OR 2010s OR sixties OR seventies OR eighties OR nineties OR "60s" OR "70s" OR "80s" OR "90s")'),
    ('Commercials', 'Spots in the airchecks', 'mediatype:audio AND collection:airchecks AND title:(commercials OR commercial OR spots OR ads OR breaks)'),
    ('PSAs', 'Public service announcements, any era', 'mediatype:audio AND (title:("public service announcement" OR "public service announcements" OR psa OR '
     'psas OR "ad council" OR "public service spots") OR subject:("public service announcements" OR "public service announcement" OR psa OR "ad council"))'),
    ('PSAs', "The government's spots", 'mediatype:audio AND title:(census OR "savings bond" OR "savings bonds" OR "selective service" OR "social security" OR '
     'medicare OR "smokey bear" OR "forest service" OR fema OR "national guard" OR "army reserve" OR "navy recruiting" OR "peace corps" OR noaa OR cdc) AND '
     'title:(psa OR psas OR spot OR spots OR announcement OR announcements OR radio)'),
    ('Features', 'Short features stations filled breaks with', 'mediatype:audio AND title:("earth and sky" OR "earth & sky" OR stardate OR "star date" OR '
     '"osgood file" OR "pulse of the planet" OR "moment of science" OR "science update" OR "rest of the story" OR "health minute" OR "medical minute" OR '
     '"digital minute" OR "consumer minute" OR "daily consumer" OR "this day in history" OR "60-second science")'),
]
SPOT_MAX = 125  # a file this short is a spot, a PSA or a short feature: a 30 or a 60, or a two-minute feature
# The daytimer's own programs, wherever they are: swap shops, morning shows, obituaries and local news, winter sports
# (it's basketball and wrestling season through the beta), church services, polka and old-time hours.
SMALLTOWN = [
    ('Local programs', 'Swap shops and Tradio, any era', 'mediatype:audio AND title:(tradio OR "swap shop" OR "swap and shop" OR "swap n shop" OR '
     '"trading post" OR "dial a deal" OR "bargain counter" OR "buy sell trade" OR "radio auction" OR "party line" OR "want ads")'),
    ('Local programs', "Small stations' morning shows", 'mediatype:audio AND (collection:radiostationarchives OR collection:airchecks) AND '
     'title:(morning OR "wake up" OR breakfast OR sunrise OR coffee)'),
    ('Local programs', 'Obituaries, community calendars and local news', 'mediatype:audio AND (collection:radiostationarchives OR collection:airchecks) AND '
     'title:(obituaries OR obituary OR funeral OR "community calendar" OR "bulletin board" OR "local news" OR "news update" OR "school lunch" OR birthday OR '
     '"lost and found" OR closings OR cancellations)'),
    ('Local sports', 'High school basketball, wrestling and winter sports', 'mediatype:audio AND title:(basketball OR wrestling OR volleyball) AND '
     'title:("high school" OR hs OR varsity OR "state tournament" OR district OR regional OR substate OR conference OR girls OR boys)'),
    ('Local sports', 'College and state-network sports', 'mediatype:audio AND title:(hawkeyes OR cyclones OR "iowa state" OR "university of iowa" OR '
     '"northern iowa" OR huskers OR badgers OR gophers OR illini) AND title:(football OR basketball OR wrestling OR game OR radio)'),
    ('Local religion', 'Church services and religious hours on small stations', 'mediatype:audio AND (collection:radiostationarchives OR collection:airchecks) '
     'AND title:(church OR "worship service" OR "sunday service" OR sermon OR mass OR revival OR chapel OR "gospel hour")'),
    ('Music, local', 'Polka, old-time and ethnic hours', 'mediatype:audio AND (collection:radiostationarchives OR collection:airchecks OR '
     'collection:radioprograms) AND title:(polka OR "old time music" OR "barn dance" OR czech OR slovak OR german OR irish OR norwegian OR "big band")'),
]
# The daytimer's syndicated programs, the 1970s to the 2020s.
DAY_SHOWS = [
    ('Daytime talk', 'Daytime talk and features small stations carried', 'mediatype:audio AND title:("paul harvey" OR "rest of the story" OR "dean edell" OR '
     '"dr. laura" OR "laura schlessinger" OR "clark howard" OR "dave ramsey" OR "kim komando" OR "osgood file" OR "charles osgood" OR "bruce williams" OR '
     '"doug stephan")'),
    ('Farm', 'Farm networks and market reports, 1970s on', 'mediatype:audio AND title:(brownfield OR agritalk OR "agri-talk" OR "farm report" OR '
     '"market report" OR "farm news" OR "ag news" OR "agriculture usa" OR "farm progress" OR "orion samuelson" OR "farm director" OR "grain markets" OR '
     '"livestock markets" OR "cattle report" OR "hog report" OR "market line" OR rfd) AND date:[1970-01-01 TO 2029-12-31]'),
    ('Religious', 'Religious programs small stations carried', 'mediatype:audio AND title:("thru the bible" OR "through the bible" OR "vernon mcgee" OR '
     '"lutheran hour" OR "back to the bible" OR unshackled OR "focus on the family" OR "haven of rest" OR "insight for living" OR "charles stanley" OR '
     '"hour of decision" OR "radio bible class" OR "gospel greats" OR "bible hour" OR "chapel of the air" OR "old fashioned revival hour" OR "hour of power" OR '
     '"grace to you" OR "turning point")'),
    ('Music', 'Syndicated country, standards and oldies shows', 'mediatype:audio AND title:("american country countdown" OR "country gold" OR "crook & chase" OR '
     '"crook and chase" OR "grand ole opry" OR "midnite jamboree" OR "midnight jamboree" OR "music of your life" OR "big band jump" OR "swingin\' years" OR '
     '"rock, roll and remember" OR "rock roll & remember" OR "american top 40" OR "casey kasem" OR "classic country" OR "country countdown" OR "polka party" OR '
     '"hometown polka" OR "rick dees" OR "solid gold saturday night")'),
    ('Sports', 'Afternoon and weekend sports: day baseball, college football, racing', 'mediatype:audio AND title:("radio broadcast" OR "radio call" OR '
     '"play-by-play" OR "play by play" OR "radio network" OR "full game" OR "complete game") AND title:(baseball OR cubs OR cardinals OR hawkeyes OR cyclones OR '
     '"college football" OR nascar OR "motor racing network" OR "performance racing network" OR "indianapolis 500" OR "indy 500" OR "daytona 500" OR '
     '"kentucky derby" OR "world series" OR "rose bowl")'),
]
INTRO4 = ("The fourth pass (Matt's calls of 9 Dec 2026, evening): the night station is a New York clear channel in news and talk and the "
          "daytimer a full-service station in Ottumwa, Iowa, both leaning on the 1990s and 2000s, with the 1970s to the 2020s to fill gaps. "
          "Each kind's {read} most downloaded items are read whole and grouped into series by creator, or by title without its dates and "
          "numbers. Years come from the titles and file names. Licences are what the uploaders marked; nothing here is checked for rights, "
          "and nothing is picked.")


def nighthosts():
    inventory('nighthosts', "Survey, fourth pass: the night station's talk, the 1970s to the 2020s", INTRO4.format(read=INVENTORY_READ), NIGHT_HOSTS)


def spots():
    inventory('spots', 'Survey, fourth pass: commercials, PSAs and short features of every era',
              INTRO4.format(read=INVENTORY_READ) + f' Here a file of {SPOT_MAX} seconds or less counts as a spot: a 30, a 60, or a short feature; '
              'the tables count them apart.', SPOTS, spot=SPOT_MAX)


def dayshows():
    inventory('dayshows', "Survey, fourth pass: the daytimer's syndicated programs, the 1970s to the 2020s", INTRO4.format(read=INVENTORY_READ), DAY_SHOWS)


# What each kind of local program looks like in a title, for the station map.
LOCAL_KINDS = [('swap shop', r'tradio|swap|trading post|dial.?a.?deal|bargain|buy.?sell|want ads'), ('morning show', r'morning|wake.?up|breakfast|sunrise'),
               ('news', r'\bnews\b|newscast|\bupdate\b'), ('obituaries', r'obituar|funeral'),
               ('farm', r'\bfarm|\bmarkets?\b|grain|livestock|cattle|\bhogs?\b|\bag\b|agri'), ('football', r'football'), ('basketball', r'basketball|hoops'),
               ('wrestling', r'wrestl'), ('baseball', r'baseball|softball'), ('church', r'church|worship|sermon|\bmass\b|chapel|revival|gospel|bible'),
               ('polka and ethnic', r'polka|czech|slovak|german|irish|norweg'), ('talk', r'\btalk|call.?in|open line')]
LOCAL_RX = [(k, re.compile(p, re.I)) for k, p in LOCAL_KINDS]
CALL = re.compile(r'(?<![A-Za-z])([KW][A-Z]{2,3})(?:[- ]?(AM|FM|LP|LPFM))?(?![A-Za-z])')
US_STATE = re.compile(r'\b(Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|'
                      r'Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|'
                      r'New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|'
                      r'South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming)\b')
GENERIC_COLLECTIONS = {'radiostationarchives', 'audio', 'opensource_audio', 'community', 'audio_music', 'fav-*', 'radioprograms', 'podcasts'}


def stationmap():
    """Every item in the Radio Station Archives, counted by the station collection it sits in, with what its titles say it
    is; then each of the biggest stations' own page, to tell a small American station from the rest."""
    by, cursor, total, t0 = defaultdict(lambda: {'items': 0, 'downloads': 0, 'years': Counter(), 'kinds': Counter()}), None, 0, time.time()
    while True:
        d = get('https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode(
            {'q': 'collection:radiostationarchives', 'fields': 'identifier,collection,title,date,downloads', 'count': 10000, **({'cursor': cursor} if cursor else {})}))
        for r in d.get('items', []):
            cs = [c for c in lst(r.get('collection')) if c not in GENERIC_COLLECTIONS and not c.startswith('fav-')]
            s = by[cs[0] if cs else '(the archive itself)']
            s['items'] += 1
            s['downloads'] += int(r.get('downloads') or 0)
            y = str(r.get('date') or '')[:4]
            if y.isdigit():
                s['years'][int(y)] += 1
            t = text(r.get('title'))
            s['kinds'].update(k for k, rx in LOCAL_RX if rx.search(t))
        total += len(d.get('items', []))
        cursor = d.get('cursor')
        print(f'stationmap: {total:,} of {d.get("total")} items, {time.time() - t0:.0f} s', flush=True)
        if not cursor:
            break
    top = sorted(by.items(), key=lambda kv: -kv[1]['items'])[:400]
    pages = fetch([c for c, _ in top if not c.startswith('(')], 'stationmap: station pages', lambda md: {k: text(md.get('metadata', {}).get(k))[:400] for k in ('title', 'description')})
    rows = []
    for c, s in top:
        pg = pages.get(c) or {}
        about = f'{pg.get("title", "")} {pg.get("description", "")} {c}'
        call = CALL.search(pg.get('title', '') + ' ' + c.upper())
        state = US_STATE.search(about)
        ys = sorted(s['years'].elements())
        rows.append({'collection': c, 'title': pg.get('title', ''), 'call': call.group(1) if call else '', 'state': state.group(1) if state else '',
                     'items': s['items'], 'downloads': s['downloads'], 'years': [ys[0], ys[len(ys) // 2], ys[-1]] if ys else [], 'kinds': dict(s['kinds'])})
    us = [r for r in rows if r['state'] or (r['call'] and not re.search(r'\b(radio\s+\w+\s+(de|del|la|el)|españa|méxico|argentina)\b', r['title'], re.I))]
    head = '| Collection | Station | Call | State | Items | Years (most) | ' + ' | '.join(k for k, _ in LOCAL_KINDS) + ' |'
    sep = '|' + '---|' * (6 + len(LOCAL_KINDS))
    line = lambda r: (f'| {r["collection"]} | {cell(r["title"], 40)} | {r["call"]} | {r["state"]} | {r["items"]:,} | '  # noqa: E731
                      f'{(str(r["years"][0]) + "–" + str(r["years"][2]) + " (" + str(r["years"][1]) + ")") if r["years"] else ""} | '
                      + ' | '.join(str(r['kinds'].get(k, '')) for k, _ in LOCAL_KINDS) + ' |')
    L = ["## Small stations' own recordings, station by station", '',
         "Matt's calls of 9 Dec 2026: the daytimer is a full-service station in Ottumwa, Iowa, and its local half (swap shops, farm and "
         "market reports, obituaries, high school sports, church services) is what the earlier passes found least of. Stations upload "
         "their own recordings to the Archive's Radio Station Archives, each into a collection of its own. Every item there is counted "
         "by that collection, with how many of its titles name each kind of local program (a title can name several). Each of the 400 "
         "biggest collections' own pages gives its name; the call letters and state come from it. Years are the items' dates.", '',
         f'{total:,} items in {len(by):,} collections.', '',
         f'### Stations that look American: {len(us)} of the 400 biggest', '', head, sep] + [line(r) for r in us] + [
         '', '### The 400 biggest collections', '', head, sep] + [line(r) for r in rows]
    return {'stationmap': {'total': total, 'collections': len(by), 'stations': rows}}, L


def smalltown():
    inventory('smalltown', "Survey, fourth pass: the daytimer's local programs", INTRO4.format(read=INVENTORY_READ), SMALLTOWN, extra=stationmap())



# ---- The stations to come, fifth pass (Matt's calls of 10 Dec 2026, evening) ------------------------------------------
# WEMP's weekdays: Rush Limbaugh to 6 PM, Tom Leykis 6 to 10, Phil Hendrie 10 to 1 and Art Bell 1 to 5, all Eastern; its
# mornings (5 to 9 AM) and much of its weekends are open. Matt asks what news and talk the Archive has for the mornings
# (the 5 AM hour's network newsmagazines, First Light, America in the Morning and This Morning with Gordon Deal among
# them, then a morning show, rotated if no one show is deep enough), and for weekend specialty hours (gardening, travel,
# legal advice and the like). KOTW takes Paul Harvey's three a day and 60-Second Science once a day: their depth, by
# kind and length.
MORNINGS = [
    ('Newsmagazines', "The 5 AM hour's network newsmagazines", 'mediatype:audio AND (title:("america in the morning" OR "americas first news" OR '
     '"america\'s first news" OR "gordon deal" OR "wall street journal this morning" OR "wsj this morning" OR "john trout" OR "dirk van" OR '
     '"early morning news" OR "morning in america" OR "daybreak usa" OR "first news") OR (title:"first light" AND title:(radio OR westwood OR '
     '"dial global" OR "dirk van" OR "michael toscano")) OR creator:("gordon deal" OR "jim bohannon" OR "dirk van" OR "westwood one" OR '
     '"dial global"))'),
    ('Morning talk', 'Syndicated morning talk, the 1980s on', 'mediatype:audio AND title:(imus OR "bob and tom" OR "bob & tom" OR "john boy and billy" OR '
     'mancow OR "morning sedition" OR "bill press" OR "bill bennett" OR "glenn beck" OR "stephanie miller" OR "young turks" OR "don and mike" OR '
     '"rick and bubba" OR "lex and terry" OR "mike gallagher" OR "jim and sam" OR "opie and anthony" OR "laura ingraham" OR "neal boortz" OR "doug stephan") '
     'AND date:[1980-01-01 TO 2029-12-31]'),
    ('Morning talk', "New York's own mornings", 'mediatype:audio AND title:(wabc OR wor OR wcbs OR "1010 wins" OR wnbc OR wfan OR wmca OR wnew OR whn OR '
     'wnyc OR "newsradio 88" OR "newsradio 880") AND title:(morning OR mornings OR breakfast OR "wake up" OR gambling OR imus OR curtis OR kuby OR '
     '"a.m." OR sunrise)'),
    ('News', 'All-news radio and newscasts, 1985 on', 'mediatype:audio AND title:("all news" OR "all-news" OR newsradio OR "news radio" OR newscast OR '
     'newscasts OR "news update" OR "top of the hour" OR "news on the hour" OR "radio news") AND date:[1985-01-01 TO 2029-12-31] ' + NOT_PODCASTS),
]
WEEKENDS = [
    ('Weekend specialty', 'Gardening and home', 'mediatype:audio AND title:("garden show" OR "garden hotline" OR "gardening show" OR "garden guy" OR '
     '"you bet your garden" OR "mike mcgrath" OR "garden line" OR gardenline OR "dirt doctor" OR "howard garrett" OR "money pit" OR "on the house" OR '
     '"house smarts" OR "home improvement" OR handyman OR "carey brothers" OR "tom kraeutler" OR "the home show" OR "lawn and garden") AND '
     'date:[1980-01-01 TO 2029-12-31]'),
    ('Weekend specialty', 'Travel, food, pets and the outdoors', 'mediatype:audio AND title:("travel show" OR "travel talk" OR "travel radio" OR "rudy maxa" OR '
     '"peter greenberg" OR "travel guy" OR "savvy traveler" OR "food show" OR "food talk" OR "restaurant show" OR "food guy" OR "wine show" OR '
     '"outdoor show" OR "outdoors show" OR "fishing show" OR "hunting show" OR "pet show" OR "pet talk" OR "animal talk" OR "pet radio") AND '
     'date:[1980-01-01 TO 2029-12-31]'),
    ('Weekend specialty', 'Legal, money, car, health and computer advice', 'mediatype:audio AND title:("legal talk" OR "law show" OR "ask the lawyer" OR '
     '"lawyer show" OR "legally speaking" OR "handel on the law" OR "law talk" OR "car show" OR "car doctor" OR "car clinic" OR "auto talk" OR "car guy" OR '
     '"money show" OR "money talk" OR moneytalk OR "ric edelman" OR "bob brinker" OR "real estate show" OR "health show" OR "dean edell" OR '
     '"kim komando" OR "computer america" OR "computer show" OR "on computers") AND date:[1980-01-01 TO 2029-12-31]'),
    ('Weekend specialty', "Weekend overnights' paranormal talk", 'mediatype:audio AND title:("midnight in the desert" OR "heather wade" OR dreamland OR '
     '"somewhere in time" OR "dark matter" OR "ground zero" OR "beyond belief" OR "coast to coast am") AND date:[1990-01-01 TO 2029-12-31]'),
]
FEATURES = [
    ('Features', "Paul Harvey: News and Comment and The Rest of the Story", 'mediatype:audio AND (title:("paul harvey" OR "rest of the story") OR '
     'creator:"paul harvey")'),
    ('Features', "Scientific American's 60-Second Science", 'mediatype:audio AND (title:("60-second science" OR "60 second science" OR "sixty second science") '
     'OR creator:"scientific american")'),
]
INTRO5 = ("The fifth pass (Matt's calls of 10 Dec 2026, evening): WEMP's open hours (its mornings, 5 to 9 AM Eastern, and its weekends) and the "
          "features KOTW takes. Each kind's {read} most downloaded items are read whole and grouped into series by creator, or by title without its "
          "dates and numbers. Years come from the titles and file names. Licences are what the uploaders marked; nothing here is checked for "
          "rights, and nothing is picked.")


def mornings():
    inventory('mornings', "Survey, fifth pass: WEMP's mornings, 5 to 9 AM Eastern", INTRO5.format(read=INVENTORY_READ), MORNINGS)


def weekends():
    inventory('weekends', "Survey, fifth pass: WEMP's weekend specialty hours", INTRO5.format(read=INVENTORY_READ), WEEKENDS)


def features():
    inventory('features', "Survey, fifth pass: Paul Harvey and 60-Second Science for KOTW",
              INTRO5.format(read=INVENTORY_READ) + f' A file of {SPOT_MAX} seconds or less counts as a spot; the tables count them apart. '
              'The data keeps every file read, with its length, to sort Harvey into his three daily kinds.', FEATURES, spot=SPOT_MAX)

# ---- WEMP's weekday shows, sixth pass (Matt's calls of 10 Dec 2026, night) --------------------------------------------
# WEMP's weekdays, Eastern time: Gordon Deal 5 to 6 AM, Imus 6 to 10, Limbaugh from WEMP's sign-on to 6 PM, Leykis 6 to
# 10 PM, Hendrie 10 PM to 1 AM. As for Art Bell's nights (artbell), every item each show's search finds is read whole,
# and each day's show is found by its date, so a day on the air can be matched to a day of the show and its hours put
# in order. Guest hosts and repeats are flagged only where a file's or item's words name them.
WEEKDAY_SHOWS = {
    'deal': ('This Morning with Gordon Deal', 'mediatype:audio AND (title:("gordon deal" OR "wsj this morning" OR "wall street journal this morning" OR '
             '"americas first news" OR "america\'s first news") OR creator:"gordon deal")', ''),
    'imus': ('Imus in the Morning', 'mediatype:audio AND (title:imus OR creator:imus)', ''),
    'limbaugh': ('The Rush Limbaugh Show', 'mediatype:audio AND (title:(limbaugh OR "rush 24/7") OR creator:limbaugh)',
                 r'steyn|walter williams|todd herman|ken matthews|mark belling|roger hedgecock|jason lewis|buck sexton|clay travis|brian kilmeade|tom sullivan'),
    'leykis': ('The Tom Leykis Show', 'mediatype:audio AND (title:leykis OR creator:leykis)', ''),
    'hendrie': ('The Phil Hendrie Show', 'mediatype:audio AND (title:hendrie OR creator:hendrie)', ''),
    # the seventh pass (11 Dec): Leo Laporte's weekend show, read as the weekday shows are (Matt's call of 10 Dec: Laporte
    # on WEMP's weekend afternoons); "Jake the Tech Guy" is someone else's podcast
    'laporte': ('The Tech Guy', 'mediatype:audio AND title:"tech guy" AND NOT title:jake', ''),
}
GUEST = r'guest host|sitting in|fill(ing)?[ -]in for|in for (rush|imus|tom|phil)\b'
MONTHS = {m: i + 1 for i, m in enumerate(('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'))}


def day_of(s):
    """A full date in a title or file name as YYYY-MM-DD, written with numbers (any_date) or with the month's name
    ("June 14, 2022", "14 June 2022", "Jun 14 2022"), or ''."""
    d = any_date(s)
    if len(d) == 10 and real_day(d):
        return d
    m = re.search(r'\b([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+((?:19|20)\d\d)\b', str(s or '')) or re.search(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+((?:19|20)\d\d)\b', str(s or ''))
    if not m:
        return ''
    a, b, y = m.groups()
    mon, dd = (a, b) if a[0].isalpha() else (b, a)
    k = next((v for n, v in MONTHS.items() if n.startswith(mon.lower()) and len(mon) >= 3), 0)
    d = f'{y}-{k:02d}-{int(dd):02d}' if k else ''
    return d if d and real_day(d) else ''
REPEAT = re.compile(r'best of|\bbest-of\b|\bencore\b|\breplay\b|rebroadcast', re.I)
INTRO6 = ("The sixth pass (Matt's calls of 10 Dec 2026, night): WEMP's weekday shows. As for Art Bell's nights, every item the search "
          "finds is read whole and each day's show is found by its date: its files' names and tags (in numbers, or with the month's "
          "name), else, for an item of eight files or fewer, the item's title or its own date. A day counts as one the Archive gives anyone when its item isn't stream-only and its files aren't "
          "private, and is played from the item holding the most of it. Guest hosts and repeats are counted only where a file or "
          "title names them. Licences are what the uploaders marked; nothing here is checked for rights, and nothing is picked.")


def weekday_show(part):
    """Every item a weekday show's search finds, read whole: each day's show by its date, with each item holding it,
    its files ([name, seconds, title, private]) and how much of it the Archive gives anyone."""
    import datetime
    name, q, hosts = WEEKDAY_SHOWS[part]
    guest = re.compile(GUEST + (f'|{hosts}' if hosts else ''), re.I)
    n, docs = found_count(q), search(q, FORMAT_FIELDS, rows=1000, pages=10)
    got = fetch([d['identifier'] for d in docs], part, lambda md: {'item': item(md), 'files': [
        [f['name'], f['secs'], f['title'], f['album'], f['private']] for f in once(files(md))]})
    days, undated = defaultdict(list), Counter()
    for ident, x in got.items():
        if 'error' in x:
            continue
        it, fs = x['item'], x['files']
        # an item holding one day's show (eight files or fewer), dated by its title, else by its own date
        own = (day_of(it['title']) or (it['date'][:10] if len(it['date']) >= 10 and real_day(it['date'][:10]) else '')) if len(fs) <= 8 else ''
        by = defaultdict(list)
        for f in fs:
            d = next((d for d in (day_of(f[0]), day_of(f[2]), day_of(f[3])) if d), own)
            if d:
                by[d].append(f)
            else:
                undated[ident] += 1
        for d, dfs in by.items():
            dfs.sort(key=lambda f: f[0])
            ok = [] if it['restricted'] else [f for f in dfs if not f[4]]
            words = ' '.join(f'{f[0]} {f[2]} {f[3]}' for f in dfs) + f' {it["title"]}'
            days[d].append({'id': ident, 'files': [[f[0], f[1], f[2], f[4]] for f in dfs], 'secs': round(sum(f[1] for f in dfs)),
                            'playable': round(sum(f[1] for f in ok)), 'licensed': bool(it['licenseurl']),
                            'guest': bool(guest.search(words)), 'repeat': bool(REPEAT.search(words))})
    best = {}
    for d, srcs in days.items():
        ok = [s for s in srcs if s['playable']]
        if ok:
            best[d] = max(ok, key=lambda s: (s['playable'], -len(s['files'])))
    read = {i: x for i, x in got.items() if 'error' not in x}
    stream_items = [i for i, x in read.items() if x['item']['restricted']]
    L = [f'# Survey, sixth pass: every day of {name} on the Archive', '', INTRO6, '', f'Query: `{q}`', '',
         f'{n:,} items found, {len(docs):,} listed, {len(read):,} read ({len(docs) - len(read)} failed or gone). {len(days):,} dated days: '
         f'{len(best):,} the Archive gives anyone, {len(days) - len(best):,} it only streams. {len(stream_items):,} item{"s are" if len(stream_items) != 1 else " is"} stream-only, '
         f'{sum(sum(f[1] for f in read[i]["files"]) for i in stream_items) / 3600:,.0f} hours. {sum(undated.values()):,} files in '
         f'{len(undated):,} items carry no date.', '']
    yrs = defaultdict(list)
    for d, s in best.items():
        yrs[d[:4]].append(s)
    L += ['## By year: the days the Archive gives anyone', '',
          '| Year | Days | Hours | Median hours a day | Median files a day | Guest hosts named | Repeats named | Licensed |', '|---|---|---|---|---|---|---|---|']
    for y, ss in sorted(yrs.items()):
        hs, fc = sorted(s['playable'] / 3600 for s in ss), sorted(len(s['files']) for s in ss)
        L.append(f'| {y} | {len(ss)} | {sum(hs):,.0f} | {hs[len(hs) // 2]:.1f} | {fc[len(fc) // 2]} | {sum(s["guest"] for s in ss)} | '
                 f'{sum(s["repeat"] for s in ss)} | {sum(s["licensed"] for s in ss)} |')
    wd = Counter(WEEKDAYS[datetime.date.fromisoformat(d).weekday()] for d in best)
    L += ['', '## By weekday (of the date given)', '', '| ' + ' | '.join(WEEKDAYS) + ' |', '|' + '---|' * 7, '| ' + ' | '.join(str(wd[w]) for w in WEEKDAYS) + ' |']
    bands = [(0, .5, 'Under 30 min'), (.5, 1, '30–60 min'), (1, 2, '1–2 h'), (2, 3, '2–3 h'), (3, 4, '3–4 h'), (4, 5, '4–5 h'), (5, 99, '5 h or more')]
    hs = sorted(s['playable'] / 3600 for s in best.values())
    L += ['', "## How long a day's show runs", '', '| ' + ' | '.join(b[2] for b in bands) + ' |', '|' + '---|' * len(bands),
          '| ' + ' | '.join(str(sum(1 for h in hs if lo <= h < hi)) for lo, hi, _ in bands) + ' |']
    per = defaultdict(lambda: [0, 0])
    for s in best.values():
        per[s['id']][0] += 1
        per[s['id']][1] += s['playable']
    L += ['', '## The items that hold the most days', '', '| Item | Title | Days | Hours | Collections | Licence |', '|---|---|---|---|---|---|']
    for ident, (k, secs) in sorted(per.items(), key=lambda kv: -kv[1][1])[:30]:
        it = read[ident]['item']
        L.append(f'| {ident} | {cell(it["title"], 60)} | {k} | {secs / 3600:,.0f} | {cell(", ".join(it["collection"][:2]), 40)} | {cell(it["licenseurl"], 40)} |')
    sample = sorted(best)[::max(1, len(best) // 6)][:6]
    L += ['', '## A few days, file by file', '']
    for d in sample:
        s = best[d]
        L += [f'{d} ({WEEKDAYS[datetime.date.fromisoformat(d).weekday()]}), `{s["id"]}`: ' + '; '.join(f'{cell(f[0], 70)} {f[1] / 60:.0f} min' for f in s['files'][:8]), '']
    if undated:
        L += ['## Items with files that carry no date', '', '| Item | Title | Undated files | Hours | Stream-only |', '|---|---|---|---|---|']
        for ident, k in undated.most_common(15):
            x = read[ident]
            L.append(f'| {ident} | {cell(x["item"]["title"], 60)} | {k} | {sum(f[1] for f in x["files"]) / 3600:,.0f} | {"yes" if x["item"]["restricted"] else ""} |')
    write(part, {'query': q, 'found': n, 'days': days, 'best': best, 'undated': dict(undated),
                 'items': {i: {k: x['item'][k] for k in ('title', 'creator', 'date', 'licenseurl', 'restricted', 'collection')} for i, x in read.items()},
                 'errors': {i: x['error'] for i, x in got.items() if 'error' in x}}, L)


def deal():
    weekday_show('deal')


def imus():
    weekday_show('imus')


def limbaugh():
    weekday_show('limbaugh')


def leykis():
    weekday_show('leykis')


def hendrie():
    weekday_show('hendrie')


def laporte():
    weekday_show('laporte')


# Does the Archive give a stream-only item's file to anyone? (Matt's question of 10 Dec 2026, night: could the radio play
# Gordon Deal's stream-only mornings, or the weekend advice shows?) One HEAD on each file's download address, as the radio
# would ask for it, the Archive's redirect followed, with plain items beside them. Nothing else is tried: a file the
# Archive refuses stays refused.
PROBES = [
    ('Gordon Deal, 2015: the item stream-only, its file private', 'the-morning-with-gordon-deal-2015-11-12', 'gd_20151112.mp3'),
    ('Gordon Deal, 2021: the item stream-only, its file private', 'fomav4gibyfwsqiev3u09f9la6ru3h5g17rrtzuo', 'dcfjeaabte0cqjd-7828535.mp3'),
    ('Gordon Deal, 2022: a plain podcast item', 'y7ujkc9qfruge6akxxh5cmf0w0muox03twjpdfe4', 'rxt3knzq9kksdmw-8101963.mp3'),
    ('The Money Pit: the item stream-only, its file private', '084_audioboom.composts7432089', '084_audioboom.composts7432089.mp3'),
    ('Rudy Maxa, 2015: the item stream-only, its file private', 'g77yrls1stln8vniqaksnvscrhsngi3l1dvclisv', 'bbo5mtjmjmsztry-rmaxa_sat_20150815a.mp3'),
    ('Rudy Maxa, 2024: a plain podcast item', 'cetirzdy4y4vaks1uawvnawvoj5d1x8slw1x5boh', '1srce53nxgyiusy-rmaxa_sat_20241228b.mp3'),
    ("KDMT Denver's Money Talk: the item stream-only, its file not private", 'KDMT_1690_AM_20180117_010000', 'KDMT_1690_AM_20180117_010000.mp3'),
    ('BBC Hereford & Worcester, The Sunday Gardening Show: the item stream-only, its file not private',
     'BBC_Hereford_Worcester_20171015_110000_The_Sunday_Gardening_Show', 'BBC_Hereford_Worcester_20171015_110000_The_Sunday_Gardening_Show.mp3'),
    ('Heather Wade, 2018: a licensed item', 'Heather-Wade-2018-Archive', '2018/20181214 - Open Lines - Eperienced Magic.mp3'),
    ("KOTW's anthem: a file on the air now", 'TheStarSpangledBannerInstrumental', 'the_star_spangled_banner.mp3'),
]


def downloads():
    answer = {200: 'gives it', 401: 'asks for a sign-in', 403: 'refuses it', 404: "hasn't got it"}
    rows, L = [], ['# Survey, sixth pass: does the Archive give a stream-only file to anyone?', '',
                   "Matt's question of 10 Dec 2026: could the radio play the stream-only items (Gordon Deal's 2015 mornings, the weekend "
                   "advice shows) if our own rule let it? One HEAD request on each file's download address, the one the radio plays, with "
                   "the Archive's redirect followed, and plain items beside them. Nothing else is tried.", '',
                   '| What | Item | Item stream-only | File private | The Archive | Answered from |', '|---|---|---|---|---|---|']
    for why, ident, fname in PROBES:
        r = {'why': why, 'id': ident, 'file': fname}
        try:
            md = archive.metadata(ident, UA, post=scrub)
            f = next((f for f in md.get('files', []) if f.get('name') == fname), {})
            r.update(restricted=str(md.get('metadata', {}).get('access-restricted-item', '')).lower() == 'true',
                     private=str(f.get('private', '')).lower() == 'true', listed=bool(f))
        except Exception as e:  # noqa: BLE001
            r['meta_error'] = f'{type(e).__name__}: {e}'[:160]
        try:
            status, where, hs = archive.head(archive.download_url(ident, fname), UA)
            r.update(status=status, host=urllib.parse.urlsplit(where).hostname or '', length=hs.get('Content-Length', ''), type=hs.get('Content-Type', ''))
        except Exception as e:  # noqa: BLE001
            r['error'] = f'{type(e).__name__}: {e}'[:160]
        rows.append(r)
        said = r.get('error') or f'{answer.get(r["status"], "answers")} ({r["status"]}' + (f', {r["type"]}' if r.get('type') else '') + ')'
        L.append(f'| {why} | `{ident}` | {"yes" if r.get("restricted") else "no"} | {"yes" if r.get("private") else "no"} | {said} | {r.get("host", "")} |')
        time.sleep(PAUSE)
    write('downloads', {'probes': rows}, L)


# ---- copies of a recording the weekly check found gone (Matt's call of 15 Dec 2026: replace it if the Archive has
# another copy, drop it if not) ------------------------------------------------------------------------------------
GONE = [{'id': 'loc-jukebox-247316-ave-maria', 'loc': '247316', 'title': 'ave maria', 'who': 'hayward', 'year': '1905',
         'what': 'Ave Maria (Gounod), Florence Hayward, Victor 4251, matrix B-2179, 30 Jan 1905: the Jukebox side gone on 12 Dec 2026'}]


def copies():
    """Other copies on the Archive of each recording in GONE: the same item under another identifier (its Library of
    Congress number in the identifier or the description), or the same title by the same performer in any collection,
    the Great 78 Project's included; each hit's date, collection and MP3s with their lengths."""
    out, L = {}, ['# Library survey: copies of recordings the weekly check found gone', '']
    for g in GONE:
        # The most exact first, each with its own share of the items looked at (the run of 15 Dec: a bare number in
        # the identifier matched 200 web crawls and court files, and they took every place).
        qs = [f'collection:georgeblood AND title:("{g["title"]}") AND (creator:({g["who"]}) OR subject:({g["who"]}))',
              f'title:("{g["title"]}") AND (creator:({g["who"]}) OR description:({g["who"]})) AND mediatype:audio',
              f'"jukebox-{g["loc"]}" AND mediatype:audio', f'identifier:*jukebox*{g["loc"]}*']
        hits, failed = {}, []
        for q in qs:
            try:
                found = search(q, 'identifier,title,creator,date,collection,downloads', rows=200)
            except Exception as e:  # noqa: BLE001  (a query the search refuses: say so and try the next)
                failed.append(f'{q}: {type(e).__name__}: {e}'[:200])
                continue
            for r in [r for r in found if r['identifier'] != g['id']][:25]:
                hits.setdefault(r['identifier'], dict(r, q=q))
        ids = list(hits)
        got = fetch(ids, 'copies ' + g['loc'], lambda md: {'item': item(md), 'files': files(md)})
        out[g['id']] = {'what': g['what'], 'queries': qs, 'failed': failed, 'hits': {i: dict(hits[i], **got[i]) for i in ids}}
        L += [f'## {g["what"]}', '', f'Searched: {" · ".join(qs)}', '', f'Queries that failed: {" · ".join(failed) or "none"}', '',
              f'{len(ids)} items found.', '',
              '| Item | Title | Performer | Date | MP3s (seconds) | Query |', '|---|---|---|---|---|---|']
        for i in ids:
            r, x = hits[i], got[i]
            mp3 = ', '.join(f'{f["name"]} ({f["secs"]:.0f})' for f in x.get('files', [])[:4]) if 'error' not in x else x['error']
            L.append(f'| {i} | {cell(text(r.get("title")), 50)} | {cell(text(r.get("creator")), 40)} | {text(r.get("date"))[:10]} | {cell(mp3, 120)} | {qs.index(r["q"]) + 1} |')
        L.append('')
    write('copies', {'gone': out}, L)


def christmaswriters():
    """Every Christmas story and poem of Story Hour's (catalog/holiday.json) by the writer LibriVox's catalog page for
    its collection names (the Saturday check of 12 Dec 2026 found four credited to a neighbour's writer, where the
    Archive's tags on the file name the wrong one): the page the item's description links to, its section by the file's
    track or else by its title, as storyauthors finds them. Writes christmaswriters.json.gz, {"rows": [[item, file,
    title, credited, LibriVox's writer or '', why not found]]}, the ones that differ listed first in the summary."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'christmas'))
    import readings  # noqa: E402  (a title as one work's, as the Christmas readings are keyed)
    with open(os.path.join(ROOT, 'catalog', 'holiday.json'), encoding='utf-8') as f:
        H = json.load(f)
    want = defaultdict(dict)
    for part in ('s', 'p'):
        for s in H.get('storytime', {}).get(part, []):
            for e in s['e']:
                x = e.split('|')
                want[s['i']][x[0]] = (x[2] if len(x) > 2 else '', x[3] if len(x) > 3 else '')
    rows = []
    for i, fs in sorted(want.items()):
        try:
            md = get('https://archive.org/metadata/' + urllib.parse.quote(i))
            m = LIBRIVOX_PAGE.search(' '.join(str(v) for v in lst(md.get('metadata', {}).get('description'))))
            secs = sections(archive.get(m.group(0), UA, text=True)) if m else []
        except Exception as e:  # noqa: BLE001  (one collection that won't answer leaves the others)
            rows += [[i, f, t, a, '', f'unreadable: {e}'[:120]] for f, (t, a) in fs.items()]
            continue
        tracks = {f['name']: f.get('track') for f in md.get('files', [])}
        for f, (title, credited) in fs.items():
            k = re.match(r'\s*(\d+)', str(tracks.get(f) or '')) or re.search(r'_(\d{1,3})_', f)
            at = [x for x in secs if k and x[0] == int(k.group(1))]
            a_, b_ = (readings.title_key(at[0][1]), readings.title_key(title)) if at else ('', '')
            if not (at and (difflib.SequenceMatcher(None, a_, b_).ratio() >= 0.85 or (len(a_) >= 6 and b_.startswith(a_)))):
                at = [x for x in secs if readings.title_key(x[1]) == readings.title_key(title)]
            who = re.sub(r'\s+', ' ', at[0][2]).strip() if len(at) == 1 else ''
            why = '' if who else ('no LibriVox page with sections and their authors' if not secs else f'{len(at)} sections of its title')
            rows.append([i, f, title, credited, who, why])
        time.sleep(PAUSE)

    def same(a, b):  # the same writer, as far as names go: a surname of one in the other
        wa, wb = (set(re.findall(r'[a-z]{3,}', readings.title_key(x))) for x in (a, b))
        return bool(wa & wb)
    differ = [r for r in rows if r[4] and not same(r[3], r[4])]
    lines = ['# Story Hour: the Christmas stories\' writers against LibriVox\'s catalog pages', '',
             f'{len(rows)} stories and poems in {len(want)} collections; {sum(1 for r in rows if r[4])} found on a catalog page, '
             f'{len(differ)} credited to someone else:', '', '| Item | File | Title | Credited | LibriVox |', '|---|---|---|---|---|']
    lines += [f'| {r[0]} | {r[1]} | {cell(r[2], 60)} | {r[3]} | {r[4]} |' for r in differ]
    lines += ['', 'Not found:', ''] + [f'- {r[0]} {r[1]}: {r[5]}' for r in rows if not r[4]]
    write('christmaswriters', {'rows': rows}, lines)


PARTS = {'otr': otr, 'storytime': storytime, 'nocturne': nocturne, 'tapers': tapers, 'freeform': freeform, 'gramophone': gramophone,
         'otrmore': otrmore, 'storymore': storymore, 'classical': classical, 'tapersmore': tapersmore, 'netlabels': netlabels,
         'otrsets': otrsets, 'rocketfact': rocketfact, 'rocketsf': rocketsf, 'freeformmore': freeformmore, 'classicalmore': classicalmore, 'nocturnesources': nocturnesources,
         'poems': poems, 'sacred': sacred, 'storyauthors': storyauthors, 'newstalk': newstalk, 'fullservice': fullservice,
         'nightnews': nightnews, 'nighttalk': nighttalk, 'dayprograms': dayprograms, 'dayservice': dayservice,
         'artbell': artbell, 'nighthosts': nighthosts, 'spots': spots, 'smalltown': smalltown, 'dayshows': dayshows,
         'mornings': mornings, 'weekends': weekends, 'features': features,
         'deal': deal, 'imus': imus, 'limbaugh': limbaugh, 'leykis': leykis, 'hendrie': hendrie, 'downloads': downloads,
         'laporte': laporte, 'copies': copies, 'christmaswriters': christmaswriters}


def main(asked):
    asked = asked or ['otr', 'storytime', 'nocturne', 'tapers', 'freeform', 'gramophone']
    bad = [a for a in asked if a not in PARTS]
    if bad:
        sys.exit(f'unknown part {", ".join(bad)}: one or more of {" ".join(PARTS)}')
    for a in asked:
        t0 = time.time()
        PARTS[a]()
        print(f'{a}: {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
