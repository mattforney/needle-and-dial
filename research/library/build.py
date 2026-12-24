#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Library build: Matt's picks of 5 Dec 2026 (the doc "Bigger libraries for the original ten stations") made into
catalogs, from the survey's data beside this script.

    python3 research/library/build.py PART ... [--no-screen]

  christmas   The Christmas programming's additions: research/christmas/added.json, which details.py puts after
              picks.json's (curate.py's, from the Christmas survey), and catalog/holiday.json made again with them:
              - Old-time radio: every Christmas and New Year's episode of the series Matt picked, by the Christmas
                curation's rules (curate.py's kind_of: a Christmas word in the title, a word that only may be
                Christmas or a winter word for a December broadcast; five minutes to an hour; a title that names a
                story once a station, one that names only the season once a series; picks.json's counted first).
                Ranger Bill's are among them: Matt reserved that series for Christmas or blocks of its own. Every
                season of the Jack Benny Program (Matt, 5 Dec; those before 1945 from otrsets.json.gz). A title comes
                from the file where the survey's is empty, only the series' name or still dated.
              - Story Hour: the two Christmas collections the Christmas survey didn't have (LibriVox's of 2019 and
                2025), by curate.py's rules (stories of 6 1/2 to 60 minutes, poems under 5), a story or poem the
                programming has in another reading left out, unless its title names only the season.
              - Rocket's two Christmas countdown serials (COUNTDOWN, Matt's call of 5 Dec): every chapter, with the
                hour it plays and its first day this season (src/engine.js plays a chapter a day to Christmas Eve).
The Gramophone's, Free Form's and the Taper's Section's titles go through the private word list
(~/screen/gramophone.txt, or ND_LIBRARY_SCREEN); what it holds stays out, recorded by identifier (the Gramophone's in
research/gramophone/held.json, the others' in held.json here), and is listed blotted. CI, which has no list, runs
those parts with --no-screen (tools/test_builders.py): the held lists alone keep titles out, and the output must come
out as committed. The old-time radio stations and Story Hour have no word list (Matt, 5 Dec 2026): their parts
(christmas, otr) read no list and hold nothing.
"""
import difflib
import gzip
from collections import defaultdict
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'research', 'christmas'))
from candidates import LIST, Flags, compact  # noqa: E402
from curate import clean, date_in, kind_of  # noqa: E402
from details import programs  # noqa: E402

STATIONS = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')
# The survey's sets the doc didn't list (nothing usable, or too little): not picked.
NOT_PICKED = {
    'OTRR_Police_Reporter_Singles', 'OTRR_Salute_to_the_Law_Singles', 'OTRR_Stand_By_For_Crime_Singles',
    'OTRR_Strange_As_It_Seems_Singles', 'OTRR_Strange_Dr_Weird_Singles',
    'OTRR_Jonathan_Thomas_And_His_Christmas_On_The_Moon_Singles', 'OTRR_Jump_Jump_Ice_Queen_Singles', 'OTRR_Magic_Island_Singles',
    'OTRR_Blair_of_the_Mounties_Singles', 'OTRR_Frontier_Fighters_Singles', 'OTRR_Red_Horse_Ranch_Singles',
    'OTRR_Tales_From_The_Diamond_K_Singles',
    'OTRR_My_Son_Jeep_Singles', 'OTRR_Victor_Borge_Collection_Singles', 'OTRR_Afloat_With_Henry_Morgan_Singles',
    'OTRR_An_Evening_With_Groucho_Singles',
}
# A series' name as the doc gave it, where the OTRR's set title ("<name> - Single Episodes") isn't it.
NAMES = {
    'OTRR_Suspense_Singles_By_Year_1942': 'Suspense',
    'OTRR_This_Is_Your_FBI_Singles': 'This Is Your FBI',
    'OTRR_Harey_Lime_Singles': 'The Lives of Harry Lime',
    'OTRR_Hopalong_Singles': 'Hopalong Cassidy',
    'OTRR_Roy_Rogers_Singles': 'The Roy Rogers Show',
    'OTRR_Mel_Blanc_Singles': 'The Mel Blanc Show',
    'OTRR_Harold_Peary_Show_Singles': 'The Harold Peary Show',
    'OTRR_Day_in_the_Life_of_Dennis_Day_Singles': 'A Day in the Life of Dennis Day',
    'OTRR_Damon_Runyon_Singles': 'The Damon Runyon Theatre',
    'OTRR_Duffys_Tavern_Singles': "Duffy's Tavern",
    'OTRR_Nick_Carter_Master_Detective_Singles': 'Nick Carter, Master Detective',
    'OTRR_Falcon_Singles': 'The Falcon',
    'OTRR_Jeff_Regan_Singles': 'Jeff Regan, Investigator',
    'OTRR_New_Adventures_of_Nero_Wolfe_Singles': 'The New Adventures of Nero Wolfe',
    'OTRR_Romance_Ranchos_Singles': 'Romance of the Ranchos',
    'OTRR_Wild_Bill_Hickock_Singles': 'Wild Bill Hickok',
    'OTRR_PMarlowe_Singles': 'The Adventures of Philip Marlowe',
    'OTRR_Philip_Marlowe_Singles': 'The Adventures of Philip Marlowe',
    'OTRR_Sam_Spade_Singles': 'The Adventures of Sam Spade',
    'OTRR_Man_Called_X_Singles': 'The Man Called X',
    'OTRR_Line_Up_Singles': 'The Line Up',
    'OTRR_Big_Story_Singles': 'The Big Story',
    'OTRR_Frank_Race_Singles': 'The Adventures of Frank Race',
    'OTRR_Rogues_Gallery_Singles': "Rogue's Gallery",
    'OTRR_Black_Museum_Singles': 'The Black Museum',
    'OTRR_Sealed_Book_Singles': 'The Sealed Book',
    'OTRR_The_Devil_And_Mr_O_Singles': 'The Devil and Mr. O',
    'OTRR_Chet_Chetters_Tales_from_the_Morgue_Singles': "Chet Chetter's Tales from the Morgue",
    'OTRR_Molle_Mystery_Theatre_Singles': 'Molle Mystery Theatre',
    'OTRR_Halls_Of_Ivy_Singles': 'The Halls of Ivy',
    'OTRR_Joan_Davis_Singles': 'The Joan Davis Show',
    'OTRR_Danny_Kaye_Singles': 'The Danny Kaye Show',
    'OTRR_Mr_Malone_Singles': 'Murder and Mr. Malone',
    'OTRR_Casebook_Gregory_Hood_Singles': 'The Casebook of Gregory Hood',
}
# Titles the files spell wrong: (set or item, title as made) to the title.
TITLES = {('OTRR_Dragnet_Singles', '22 Rifle for Christmas'): '.22 Rifle for Christmas',
          ('OTRR_Dragnet_Singles', 'The Big New Years'): "The Big New Year's",
          ('OTRR_Romance_Ranchos_Singles', 'Christmas at Misson San Gabriel'): 'Christmas at Mission San Gabriel',
          ('csw_2019_1912_librivox', 'In Memorium'): 'In Memoriam'}
CHRISTMAS_BOOKS = ['csw_2019_1912_librivox', 'christmasshortworks2025_2512_librivox']
TRACK_NO = re.compile(r'^\d{1,3}\s*[-–.]\s*')
# Not an episode: the candidates' list, less the words a story's title can hold ("The Missing Heir").
NOT_EPISODE = re.compile(r'\b(audition|rehearsal|promo|trailer|incomplete|partial|excerpt|fragment|sample|aircheck|bloopers?|outtakes?|unaired)\b', re.I)
# An air date in a title or file name: 49-12-22, 1949-12-22, 491222, 4x-xx-xx (a year not known), xx-xx-xx.
DATE = re.compile(r'(?<!\d)[\(\[]?(?:(?:19)?\d\d[-.]\d\d[-.]\d\d|\d[\dx]-[\dx]{2}-[\dx]{2}|xx-xx-xx|[3-6]\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01]))[\)\]]?(?!\d)', re.I)
# What follows an air date before the title: an episode number or a code ("(108)", "ep028", "#011", "-003-", "[CandF] -").
EPNO = re.compile(r'^(?:\(\s*\d{1,4}\s*\)|ep\.?\s*\d+|#\s*\d+|-\d{1,4}-|\d{1,4}(?=\s|[A-Z])|\[[^\]]*\])\s*[-:]?\s*', re.I)
# Words a Christmas title shares with other series' Christmas shows: two series' "Christmas Show"s are two shows.
GENERIC = set('christmas xmas new year years eve show program programme party parties shopping present presents gift gifts '
              'bonus day special story tree broadcast annual holiday santa claus the a an s at of for on in and with to is'.split())


def load(name):
    with gzip.open(os.path.join(HERE, name + '.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)


MORE = os.path.join(HERE, 'more.json')  # series Matt asked for more of (5 Dec), by station: the uploads of them to add
# Files a set holds that aren't its series': a Phil Harris show among the OTRR's 2000 Plus singles.
NOT_THE_SERIES = {('OTRR_2000_Plus_Singles', 'subtest/Phil Harris 47-01-19 (017) Interior Decorator.mp3')}


def more():
    """more.json's series, as {station: {series: {'items': [Archive item, ...], and 'block', 'minutes', 'numbered',
    'same', 'skip' where it has them}}}."""
    raw = {k: v for k, v in json.load(open(MORE, encoding='utf-8')).items() if k != 'note'}
    return {k: {n: (c if isinstance(c, dict) else {'items': c}) for n, c in v.items()} for k, v in raw.items()}


UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')


def otr_data():
    """The radio survey's sets: the first pass's (otr.json.gz) and those named since (otrsets.json.gz, when it's here);
    and the uploads of the series Matt asked for more of (more.json), from the survey of science fiction for Rocket
    (rocketsf.json.gz), each a set of its station's."""
    sets = dict(load('otr')['sets'])
    if os.path.exists(os.path.join(HERE, 'otrsets.json.gz')):
        sets.update(load('otrsets')['sets'])
    found = {}
    for part in ('rocketsf', 'rocketfact'):
        if os.path.exists(os.path.join(HERE, part + '.json.gz')):
            found.update(load(part)['items'])
    for station, series in more().items():
        for c in series.values():
            for i in c['items']:
                x = found.get(i) or {}
                eps = x.get('episodes') or []
                # A radio index's upload (an item a broadcast, named by a UUID): its files are named by hashes and their
                # tags sometimes another show's, so its catalogers' title, with the date, is the episode's.
                if UUID.match(i) and eps:
                    eps = [[f, secs, x['title'], date_in(x['title']) or d] for f, secs, _t, d in eps]
                if eps:
                    sets[i] = {'title': x['title'], 'stations': [station], 'episodes': eps}
    return sets


def station_sets(cand, key, data):
    """A station's sets: the candidates' rows (candidates.py's order), then the sets named since the first pass, each
    as {'set', 'title'}; one the survey couldn't read is left out."""
    rows = list(cand['otr'][key])
    known = {r['set'] for r in rows}
    rows += [{'set': i, 'title': x.get('title', '')} for i, x in data.items()
             if i not in known and key in x.get('stations', []) and x.get('episodes')]
    return rows


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return json.load(f)


def write(obj, *path):
    with open(os.path.join(ROOT, *path), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def dump_catalog(obj, *path):
    """A station's catalog in the form catalog/ keeps them, an entry a line, so a change shows line by line: lists of
    strings one to a line, an object a line with its own list after it."""
    def j(v):
        return json.dumps(v, ensure_ascii=False, separators=(',', ':'))

    def strs(v):
        return isinstance(v, list) and v and all(isinstance(x, str) for x in v)

    def item(x):
        head = [(k, v) for k, v in x.items() if not strs(v)]
        tail = [(k, v) for k, v in x.items() if strs(v)]
        out = '{' + ','.join(f'{j(k)}:{j(v)}' for k, v in head)
        for n, (k, v) in enumerate(tail):
            out += (',' if head or n else '') + f'{j(k)}:[\n' + ',\n'.join(j(e) for e in v) + ']'
        return out + '}'
    parts = []
    for k, v in obj.items():
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            parts.append(f'{j(k)}:[\n' + ',\n'.join(item(x) for x in v) + '\n]')
        elif strs(v):
            parts.append(f'{j(k)}:[\n' + ',\n'.join(j(e) for e in v) + '\n]')
        else:
            parts.append(f'{j(k)}:{j(v)}')
    with open(os.path.join(ROOT, *path), 'w', encoding='utf-8') as f:
        f.write('{' + ','.join(parts) + '}\n')


def series_names():
    """Each set's name: the station catalogs' own, then the doc's (NAMES) and more.json's; series_name() falls back on
    the set's."""
    names = dict(NAMES)
    names.update({i: n for series in more().values() for n, c in series.items() for i in c['items']})
    for key in STATIONS:
        names.update({s['i']: s['n'] for s in read('catalog', key + '.json')['s']})
    return names


def series_name(r, names):
    if re.match(r'OTRR_Jack_Benny_Singles_', r['set']):
        return 'The Jack Benny Program'
    if r['set'] in names:
        return names[r['set']]
    t = re.sub(r'\s*-\s*single episodes?.*$', '', r.get('title') or '', flags=re.I).strip()
    if not t or '_' in t or re.match(r'otrr\b', t, re.I):  # no title but the set's name
        t = re.sub(r'^otrr_|_singles?$', '', r['set'], flags=re.I).replace('_', ' ')
    return t


def title_key(t):
    """curate.py's: the same story under a note in brackets is the same story."""
    return re.sub(r'\W+', ' ', re.sub(r'\s*\(.*?\)\s*', ' ', t.lower())).strip()


def distinctive(key):
    """A title that names a story (Back for Christmas), not only the season (Christmas Show)."""
    return any(w not in GENERIC for w in key.split())


def episode_title(raw, fname, series):
    """An episode's title, from the survey's (raw) or, where that's empty, the series' name or still dated, its file's:
    without the series, air date and number the file names lead with, notes in brackets that carry a date ("Repeat of
    50-11-22"), what follows "aka", or the services' tags."""
    words = r'\W*'.join(re.findall(r'[A-Za-z0-9]+', series))

    def tidy(t):
        t = re.sub(r'\.mp3$', '', t, flags=re.I).replace('_', ' ')
        if words:  # the series' name before the title, with a date not known ("Exploring Tomorrow.19xx.xx.xx The Liar")
            u = re.sub(rf'^{words}(?:x{{4,}}|[\s\-.:_,]+)(?:19xx\W?xx\W?xx|x{{4,}}|xx-xx-xx)?[\s\-.:_,]*', '', t, flags=re.I)
            t = u if u.strip() else t
        t = re.sub(r'\s*[\(\[][^\)\]]*\d\d-\d\d-\d\d[^\)\]]*[\)\]]', '', t)  # a note with a date in it
        t = re.sub(r'\s+', ' ', t)
        m = DATE.search(t)
        if m:
            after = t[m.end():].strip(' -_[]')
            while True:
                stripped = EPNO.sub('', after, count=1).strip(' -_[]')
                if stripped == after:
                    break
                after = stripped
            # the title before the date, where none follows it or only the series' name does ("LGDI - [HSG Synd.#011]
            # - Drop Dead [510723]", "Here's to Veterans xx-xx-xx (0045) Dennis Day")
            before = re.sub(r'^[A-Z]{2,5}\s*-\s*(\[[^\]]*\]\s*-\s*)?', '', t[:m.start()]).strip(' -_[]')
            t = after if after and compact(after) not in compact(series) else before or after
        # a date in the American order after the title ("Requiem 04-05-1950"), a repeat's note ("epRepeat of no9"), before
        # clean takes a name and a date for a file's note
        t = re.sub(r'\s*\b\d{1,2}-\d{1,2}-(?:19)?\d\d\s*$|\bep\s*repeat\s*(?:of\s*)?no\.?\s*\d+\b', '', t, flags=re.I).strip()
        t = clean(t)  # curate.py's: Suspense's file notes and the like
        t = re.sub(r'\s*[\s(](aka|a\.k\.a\.)\s.*$', '', t, flags=re.I)
        t = re.sub(r'\s*\((AFRS|AFRTS)[^)]*\)?|\s+(AFRS|AFRTS)\b.*$', '', t)
        t = re.sub(r'^TCOT\b', 'The Case of the', t)
        if ' ' not in t and re.search(r'[a-z][A-Z]', t):
            t = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', t)  # "TheGreenHillsOfEarth"
            t = re.sub(r'^(A|An)(?=[A-Z][a-z])', r'\1 ', t)  # "AVeteran"
        t = re.sub(r'^(19[2-6]\d)\s+(?=[A-Za-z])', '', t)  # a year before the title ("1950 The Robot Killer")
        # an episode's number or a track's before it ("Ep0001-Convict", "#366 Road to Glory", "(349) - The Heat Pump",
        # "(xxx) The Mechanical Mole", "444 - Five Million Dollars Deep", "05 Vacation on Venus"; not "22 Rifle")
        t = re.sub(r'^(?:19)?\d\dx{2,4}\b[\s\-.:_,]*', '', t.strip(), flags=re.I)  # a year and no month or day ("46xxxx (003) Trigger Man")
        t = re.sub(r'^(?:ep\s*\d+\W*|#\s*\d+\s*|\((?:\d+|x+)\)\W*|\d{3}\s*-\s*|0\d\s+(?=[A-Z][a-z]))', '', t.strip(), flags=re.I)
        # and after it: a run's place ("Ep01of12-1939-04"), a note on the sound
        t = re.sub(r'\s*ep\d+of\d+.*$|\s*\((?:poor|bad|low)[^)]*\)', '', t, flags=re.I)
        t = re.sub(r'^(.+?),\s*(the|a|an)$', lambda m: m.group(2).capitalize() + ' ' + m.group(1), t.strip(), flags=re.I)  # "Insect, the"
        return re.sub(r'\s+', ' ', t).strip(' -_')
    for t in (tidy(raw), tidy(fname)):
        if t and compact(t) not in compact(series) and not DATE.search(t):
            return t
    return ''


class Screen:
    """The word list (Flags), or, run with --no-screen as CI runs it, held.json alone: what the list held before stays
    out, by identifier (item or set, and file); a title new since goes unchecked. With the list, a newly held title
    goes in held.json, by identifier only, and is listed blotted. A title Matt has heard and wants on the air goes under
    "cleared", with his reason; then nothing holds it."""

    def __init__(self, use_list):
        self.path = os.path.join(HERE, 'held.json')
        self.data = json.load(open(self.path, encoding='utf-8')) if os.path.exists(self.path) else {'note': HELD_NOTE, 'ids': [], 'cleared': {}}
        self.ids, self.cleared = set(self.data['ids']), self.data.get('cleared', {})
        self.flags = Flags(LIST) if use_list else None
        self.new = []

    def holds(self, ident, title, where):
        if ident in self.cleared:
            return False
        if ident in self.ids:
            return True
        if self.flags and self.flags.flagged(title):
            self.ids.add(ident)
            self.new.append(f'{where}: {self.flags.blot(title)}')
            return True
        return False

    def save(self):
        if self.flags:
            self.data['ids'] = sorted(self.ids)
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)


HELD_NOTE = ('Titles the library build (build.py) holds off Free Form and the Taper\'s Section for what they say, found by the private word list '
             "the Gramophone's screen uses: item or set, and file. A title Matt has heard and wants on the air goes under "
             '"cleared", by the same identifier, with his reason; then nothing holds it.')


def christmas_episodes(screen, picks):
    """Each station's Christmas and New Year's episodes beyond picks.json's, a station's series in the survey's order."""
    cand, data, names = load('candidates'), otr_data(), series_names()
    out = {}
    for key in STATIONS:
        have = picks['otr'].get(key, [])
        told = {k for k in (title_key(e.split('|')[2]) for s in have for e in s['e']) if distinctive(k)}  # a station's
        mine = {(s['i'], title_key(e.split('|')[2])) for s in have for e in s['e']}  # a series' own
        dates = {(s['i'], e.split('|')[3]) for s in have for e in s['e'] if e.split('|')[3]}
        files = {(s['i'], e.split('|')[0]) for s in have for e in s['e']}
        block = {n for n, c in more().get(key, {}).items() if c.get('block')}  # a block's series play in its hours alone
        for r in station_sets(cand, key, data):
            if r['set'] in NOT_PICKED:
                continue
            name, new = series_name(r, names), []
            if name in block:
                continue
            for fname, secs, raw, date in sorted(data[r['set']]['episodes'], key=lambda e: (e[3] or '9999', e[0])):
                t = episode_title(raw, fname, name)
                t = TITLES.get((r['set'], t), t)
                d = date or date_in(raw) or date_in(fname) or ''
                if not t or NOT_EPISODE.search(f'{raw} {fname} {t}') or not 300 <= secs <= 3700 or (r['set'], fname) in files:
                    continue
                kind, k = kind_of(t, d), title_key(t)
                if not kind or (r['set'], k) in mine or k in told or (d and (r['set'], d) in dates):
                    continue
                mine.add((r['set'], k))
                if distinctive(k):
                    told.add(k)
                if d:
                    dates.add((r['set'], d))
                new.append(f'{fname}|{round(secs)}|{t}|{d}|{kind}')
            if new:
                out.setdefault(key, []).append({'i': r['set'], 'n': name, 'e': new})
    return out


def christmas_readings(screen, picks):
    """Story Hour's: the Christmas collections the Christmas survey didn't have, by curate.py's rules."""
    stories, out = load('storytime')['collections'], []
    plain = lambda e: compact(TRACK_NO.sub('', e.split('|')[2]))  # noqa: E731
    told = {plain(e) for x in picks['storytime'] for e in x['stories']}
    sung = {plain(e) for x in picks['storytime'] for e in x['poems']}
    for book in CHRISTMAS_BOOKS:
        if any(x['i'] == book for x in picks['storytime']):
            continue
        c, lines, verses = stories[book], [], []
        for fname, secs, title, _author, _album in c['stories']:
            t = TRACK_NO.sub('', title or os.path.splitext(fname)[0]).strip()
            t = TITLES.get((book, t), t)
            line = f'{fname}|{round(secs)}|{t}|'  # the collection's author, as curate.py's: the survey's per-reading authors aren't all right
            if 390 <= secs <= 3600 and (compact(t) not in told or not distinctive(title_key(t))):  # three "Christmas"es, three stories
                told.add(compact(t))
                lines.append(line)
            elif 30 <= secs < 300 and compact(t) not in sung:
                sung.add(compact(t))
                verses.append(line)
        if lines or verses:
            out.append({'i': book, 'n': c['title'], 'a': 'Various', 'stories': lines, 'poems': verses})
    return out


# Christmas countdown serials (Matt's call of 5 Dec 2026, on Rocket): a chapter a day, each on the month and day it
# first aired, to the last on Christmas Eve, each serial at its own hour, Eastern. They joined on 5 Dec, so this season
# they start on 7 Dec, the first week a snapshot can carry them, and catch up two chapters a day (src/engine.js).
COUNTDOWN = {'rocket': [('OTRR_Jump_Jump_Ice_Queen_Singles', 'Jump Jump and the Ice Queen', '16:00'),
                        ('OTRR_Jonathan_Thomas_And_His_Christmas_On_The_Moon_Singles', 'Jonathan Thomas and His Christmas on the Moon', '17:00')]}
COUNTDOWN_FROM = '2026-12-07'


def countdown():
    """Each countdown serial: its chapters in order, file|seconds|title|date, and the day this season's countdown
    starts (from): its first chapter's month and day this year, or COUNTDOWN_FROM where that's later."""
    data, out = load('otr')['sets'], {}
    for key, serials in COUNTDOWN.items():
        for sid, name, at in serials:
            eps = sorted(data[sid]['episodes'], key=lambda e: (e[3], e[0]))
            if not all(len(e[3]) == 10 for e in eps):
                sys.exit(f'{sid}: a chapter without its air date can\'t count down')
            lines = [f'{f}|{round(secs)}|{episode_title(raw, f, name)}|{date}' for f, secs, raw, date in eps]
            out.setdefault(key, []).append({'i': sid, 'n': name, 'at': at, 'from': max(COUNTDOWN_FROM[:4] + eps[0][3][4:], COUNTDOWN_FROM), 'e': lines})
    return out


def christmas_poems(picks, readings_added):
    """The year's poems kept for Christmas (POEMS_CHRISTMAS, Matt's calls of 6 Dec), as the Christmas programming's
    poems: each collection's an entry, each poem's line with its title and poet as the year's pool would give them
    (POEM_TITLES, POETS); one the programming reads already, by its title, left out."""
    from readings import title_key  # noqa: E402  (research/christmas)
    cols = load('poems')['collections']
    sung = {title_key(e.split('|')[2]) for x in picks['storytime'] + readings_added for e in x['poems']}
    by = defaultdict(list)
    for i, f in sorted(POEMS_CHRISTMAS):
        c = cols[i]
        titles = story_titles([x[2] for x in c['poems']])
        n = next(k for k, x in enumerate(c['poems']) if x[0] == f)
        t = POEM_TITLES.get(titles[n], titles[n])
        if title_key(t) not in sung:
            sung.add(title_key(t))
            by[i].append(f'{f}|{round(c["poems"][n][1])}|{t}|{poet(c["poems"][n][3])}')
    return [{'i': i, 'n': cols[i]['title'], 'a': 'Various', 'stories': [], 'poems': by[i]} for i in sorted(by)]


def christmas(screen):
    picks = read('research', 'christmas', 'picks.json')
    readings_added = christmas_readings(screen, picks)
    added = {'note': ("Matt's picks of 5 Dec added to the Christmas programming, from the library survey "
                      '(research/library/build.py christmas); details.py puts them after picks.json\'s. With them, the '
                      "year's poems kept for Christmas (Matt's calls of 6 Dec)."),
             'otr': christmas_episodes(screen, picks), 'storytime': readings_added + christmas_poems(picks, readings_added), 'countdown': countdown()}
    write(added, 'research', 'christmas', 'added.json')
    H = programs(read('catalog', 'holiday.json'), picks, added)
    order = ['from', 'to', 'note', 'aired', *STATIONS, 'storytime', 'gramophone', 'tapers', 'jukebox', 'nocturne']
    write({k: H[k] for k in order if k in H} | {k: v for k, v in H.items() if k not in order}, 'catalog', 'holiday.json')
    n = sum(len(s['e']) for v in added['otr'].values() for s in v)
    print(f"Christmas: {n} old-time radio episodes, {sum(len(x['stories']) for x in added['storytime'])} stories and "
          f"{sum(len(x['poems']) for x in added['storytime'])} poems beyond picks.json's; countdown serials: "
          + '; '.join(f"{c['n']} ({len(c['e'])} chapters, from {c['from']} at {c['at']})" for v in added['countdown'].values() for c in v))



# ---- The Gramophone -------------------------------------------------------------------------------------------------
# Matt's calls of 5 Dec on the eight records the word list flagged among the 1,064 (the doc's Gramophone table).
GRAMOPHONE_CLEARED = {
    '78_the-minstrel-boy_john-mccormack-moore_gbia0033998b':
        "Matt's call, 5 Dec: Thomas Moore's Irish ballad; nothing in it is offensive (the word list caught its title)",
}
# The records held for Matt to hear (5 Dec), as he called them on 6 Dec after listening: eight cleared, seven held.
HEARD_CLEARED = "Matt listened, 6 Dec: nothing offensive in the lyrics"
GRAMOPHONE_CLEARED.update({i: HEARD_CLEARED for i in (
    '78_ive-waited-honey_harry-macdonough_gbia0362647a', '78_honey-boy_gbia0014514a',
    '78_peaches-and-cream_miss-ada-jones-and-mr-len-spencer_gbia0298108b', '78_it-aint-gonna-rain-no-mo_wendell-hall_gbia0023333b',
    '78_go-long-mule_creamer-king-harry-raymond_gbia0000224b', '78_in-nineteen-ninety-nine_al-bernard_gbia0087579a',
    '78_it-aint-gonna-rain-no-mo_al-bernard-frank-ferera-wendell-hall-and-fred-forster_gbia0022440a',
    '78_down-ole-virginia_honey-duke-grant_gbia0160312b')})
HEARD_HELD = "Matt listened, 6 Dec: held for offensive language"
# The sacred survey's records held for him to hear (6 Dec), as he called them on 7 Dec after listening: two cleared for
# the Sunday-morning hour; one for the year-round rotation instead, a song about going home that calls home heaven, not a
# sacred song (GRAMOPHONE_ROTATION); and Sahi al-Jufun held, a love poem.
GRAMOPHONE_CLEARED.update({i: "Matt listened, 7 Dec: nothing offensive" for i in (
    '78_exhortation_creighton-thompson-lieut-jim-europes-singing-serenaders-will-m-cook_gbia0298579b',
    '78_oh-lawdy_reed-miller-strickland_gbia0079686b')})
GRAMOPHONE_ROTATION = {'78_all-aboard-for-heaven_ernest-hare-rose-meyer_gbia0164664a':
                       "Matt listened, 7 Dec: not offensive, and fine for the rotation; not a sacred song, so not the Sunday-morning hour"}
GRAMOPHONE_CLEARED.update(GRAMOPHONE_ROTATION)
LOVE_POEM = "Matt listened, 7 Dec: a love poem, not a sacred record (the Archive tags it a hymn); held"
# A performer the file names wrongly: its first name after the title is the composer's.
GRAMOPHONE_PERFORMER = {'78_go-long-mule_creamer-king-harry-raymond_gbia0000224b': 'Harry Raymond'}
MATT_HELD = "Matt's call, 5 Dec: held for an offensive title, offensive lyrics or both"
# What the build holds besides, by hand on 5 Dec, by his principles (claude/screening-principles.md in the Project).
LATER = 'Copyright: a later recording or issue than the Archive\'s date says'
GRAMOPHONE_HOLDS = {
    '78_chant_artie-shaw-and-his-orchestra-art-shaw_gbia0198867b': LATER + ' (Artie Shaw led an orchestra from 1936; dated 1922)',
    '78_back-in-your-own-back-yard_billie-holiday-and-her-orch-billie-holiday-jolson-rose_gbia0383318a': LATER + ' (Billie Holiday, 1938; dated 1919)',
    '78_aint-misbehavin_bobby-hackett-and-his-orch.-razaf-waller-brooks-master-records-in_gbia0002714a': LATER + ' (a 1929 song, Bobby Hackett from 1938; dated 1923)',
    '78_ace-in-the-hole_chick-bullock-and-his-levee-loungers-chick-bullock_gbia0386145b': LATER + ' (Chick Bullock, 1930s; dated 1921)',
    '78_and-then-i-wrote-a-song-about-you_the-champagne-music-of-lawrence-welk-lois-best_gbia0206677a': LATER + " (Lawrence Welk's Champagne Music, 1940s; dated 1922)",
    '78_heart_the-pied-pipers-john-mercer_gbia0283946': LATER + ' (the Pied Pipers, songs of 1955; dated 1909)',
    '78_i-get-evil-when-my-love-comes-down_gabriel-brown-and-his-guitar-gabriel-brown_gbia0062268a': LATER + ' (Gabriel Brown recorded in the 1940s; dated 1923)',
    '78_mexicano-hasta-las-cachas_pedro-infante-mesperon-e-cortazar_gbia0345307a': LATER + ' (Pedro Infante recorded from 1943; dated 1921)',
    '78_dear-liberace_ruth-wallis-the-frank-coviello-orchestra_gbia0388459a': LATER + ' (Ruth Wallis, 1950s; dated 1901)',
    '78_doin-the-new-low-down_willie-lewis-and-his-orchestra-willie-lewis-joe-hayman-big_gbia0364559a': LATER + " (a 1928 song, Willie Lewis's Paris orchestra of the 1930s; dated 1920)",
    '78_yellow-dog-blues_bessie-smith-hendersons-hot-six_gbia0464774a': LATER + ' (a 1925 recording on Wolf, a reissue label of much later)',
    '78_like-an-angel-you-flew-into-everyones-heart-lindbergh_vernon-dalhart-stone-mclau_gbia0358412a': LATER + " (a song about Lindbergh's flight of 1927; dated 1921)",
    '78_jig-walk_duke-ellington-ellington_gbia0001314a': LATER + " (piano rolls by Ellington and Fats Waller on one Paramount disc: a later issue; dated 1922)",
    '78_the-mess-around-a-wholetone-study_fats-waller_gbia0001314b': LATER + " (the other side of the same disc)",
    '78_the-larboard-watch_gbia0061076': LATER + " (an item that mixes a 1909 side with a 1930s one, Lani McIntire's Aloha Islanders)",
    '78_if-you-see-sally_ted-lewis-and-his-band-ted-lewis-donaldson-kahn-egan_gbia0047279b': LATER + ' (most likely: the song is of 1927, public domain from 2028; dated 1926)',
    '78_dreaming-the-waltz-away-sonando-durante-todo-el-vals_ray-miller-and-his-orchestra_gbia0067088a': 'Copyright: its label is not legible, so its date cannot be checked (the first catalog left these out too)',
    '78_bake-dat-chicken-pie_arthur-collins-and-byron-g-harlan_gbia0301231a': 'A dialect title (Matt\'s principle: a dialect title is held, as an offensive one is)',
    '78_id-leave-my-happy-home-for-you_arthur-collins_gbia0362649a': HEARD_HELD,
    '78_my-hannah-lady_arthur-collins_gbia0362646a': "Broken at the Archive: mostly silence after the needle's noise at the start (Matt listened, 6 Dec)",
    '78_you-told-me-you-had-money-in-the-bank_arthur-collins_gbia0362654a': HEARD_HELD,
    '78_ole-man-moon_j-w-meyers_gbia0045346a': HEARD_HELD,
    '78_a-little-bit-o-honey_evan-williams-w-g-wilson-carrie-jacobs-bond_gbia0017816a': HEARD_HELD,
    '78_fourth-of-july-in-jim-town_miller-and-lyles-miller-lyles_gbia0303929a': HEARD_HELD,
    '78_dixieland-memories-no-2_the-orpheus-male-chorus_gbia0023268': HEARD_HELD,
    '78_william-tell-overture---part-1_soderos-band-g.-rossini_gbia0011522': "A second copy of Sodero's Band's William Tell Overture, which is in",
    '78_sahil-guefoun-i_cheikh-youssef-el-menialawi-caire_gbia0299355a': LOVE_POEM,
    '78_sahil-guefoun-ii_cheikh-youssef-el-menialawi-caire_gbia0299355b': LOVE_POEM,
}
SACRED = ("Sacred: plays only in the Gramophone's Sunday-morning sacred hour (catalog/gramophone.json's s, Matt's call of 6 Dec), "
          "not the year-round catalog (Matt's principle: hymns play in season)")
GRAMOPHONE_RESERVED = {i: SACRED for i in (
    '78_safe-in-the-arms-of-jesus_paul-hardy-crosby-doane_gbia0436974b',
    '78_beautiful-isle-of-somewhere_evan-williams-mrs.-jossie-b.-pounds-j.-s.-fearis_gbia0006036a',
    '78_beautiful-isle-of-somewhere_john-young-frederick-wheeler-and-edison-mixed-quartet_gbia0023323b',
    '78_beautiful-isle-of-somewhere_evan-williams-mrs-jessie-b-pounds-j-s-fearis_gbia0016597a',
    '78_beautiful-isle-of-somewhere_john-mccormack-l-b-pounds-j-s-fearis_gbia0034003a',
    '78_lead-kindly-light_evan-williams-newman-dykes_gbia0010548a',
    '78_onward-christian-soldiers_ernestine-schumann-heink-s-baring-gould-sir-arthur-sull_gbia0039038a',
    '78_abide-with-me_reinald-werrenrath-h-f-lyte-w-h-monk_gbia0058340b',
    '78_abide-with-me_alma-gluck-louise-homer-h.-f.-lyte-wm.-h.-monk_gbia0012688a',
    '78_abide-with-me_alma-gluck-louise-homer-lyte-monk-victor-orchestra_gbia0012549a',
    '78_abide-with-me_geraldine-farrar-lyte-monk_gbia0061731a',
    '78_where-is-my-wandering-boy-tonight_arthur-hall-and-john-ryan-lowry_gbia0011472b',
    '78_ma-toiv_moishe-oysher-kadimah-singers-sam-medoff_gbia0432650a',
    '78_angels-ever-bright-and-fair_emma-albani-hndel-william-h-seltsam_gbia0187608a',
    '78_ave-maria_charles-gounod_gbia0083647b',
    '78_ave-maria_carl-flesch-schubert-wilhelmj_gbia0023257a',
    '78_ave-maria_carl-flesch-schubert-wilhelm_gbia0023206a',
    '78_ave-maria_gounod_gbia3037872b',
    '78_ave-maria_jascha-heifetz-andr-benoist-schubert-wilhelmj_gbia0294145a',
    '78_the-old-arks-a-moverin_homer-rodeheaver_gbia0014435b',
    '78_come-thou-fount-of-every-blessing_john-wyeth-metropolitan-quartet_gbia0083652a',
    '78_god-be-with-you-till-we-meet-again_alma-gluck-and-efrem-zimbalist-j.-e.-rankin-w.-g_gbia0009499a',
    '78_beautiful-harbor-lights_vaughan-quartet-franklin_gbia0038798a',
    '78_beulah-land_thomas-chalmers-juo-r-sweeney_gbia0078146b',
    '78_tell-mother-ill-be-there_sloan-and-litchfield-fillmore_gbia0011472a',
    '78_jesus-my-lord-my-god-my-all_john-mccormack_gbia0058637b',
    '78_hallelujah-chorus_oratorio-chorus-handel_gbia0300716a',
    '78_santo-genoveffa-parte-2a-la-cunnanna-a-morti_gaspare-marrone-e-co_gbia0058722',
    '78_it-is-well-with-my-soul_louise-homer-h-g-spafford-p-p-bliss-mark-andrews_gbia0058457b',  # a hymn in the rotation, 6 Dec
)}
GRAMOPHONE_RESERVED['78_det-gamal-och-det-nya-aret-del-2_trosten-lennarston-stockholm_gbia0076240'] = (
    "New Year's only: a Swedish New Year's record (Matt's principle: seasonal records play in season)")
ONE_PART = 'One part of a record in parts, the rest not in the same item (Matt\'s principle: none of it plays without the others)'
SMALL = set('a an and as at but by for from in into nor of on or the to vs with de la le du des del el y e o con per'.split())
ROMAN = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6, 'vii': 7, 'viii': 8, 'ix': 9, 'x': 10}
PART_WORD = re.compile(r"\b(?:part|parte|pt\.?|del|figures?|series(?:\s+no\.?)?|exercises?)\s*(\d+|[ivx]+)(?:[aoªº])?\b(?!\w)", re.I)  # Parte 1a too
PART_NO = re.compile(r"\b(?:nos?\.?|selection\s+no\.?)\s*(\d+|[ivx]+)\b(?!\w)", re.I)
ONE_OF = re.compile(r"\b(?:part|parte|pt\.?|del)\s*(\d+|[ivx]+)(?:[aoªº])?\b", re.I)


def title_case(t):
    """An all-capitals title or name, as the catalog writes the rest: "POMP AND CIRCUMSTANCE" to "Pomp and
    Circumstance"; one that already has small letters stays as it is."""
    letters = [c for c in t if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) < 0.8 * len(letters):
        return t
    out = []
    for n, w in enumerate(re.split(r'(\s+|-)', t.lower())):
        core = w.strip('"(\'')
        if not core or w.isspace() or w == '-':
            out.append(w)
        elif core.rstrip('.,;:!?') in ROMAN and len(core.rstrip('.,;:!?')) > 1:
            out.append(w.upper())
        elif n and core in SMALL:
            out.append(w)
        else:
            i = len(w) - len(w.lstrip('"(\''))
            w = w[:i] + w[i:i + 1].upper() + w[i + 1:]
            w = re.sub(r"\b(o'|mc)([a-z])", lambda m: m.group(1).capitalize() + m.group(2).upper(), w)
            out.append(w)
    return ''.join(out)


def record_title(t):
    t = re.sub(r'\s*\((restored|take \d+)\)\s*$', '', t.strip(), flags=re.I)
    t = re.sub(r'^\d{1,3}\s*-\s*', '', t).strip()
    if len(t) > 1 and t[0] == t[-1] == '"':
        t = t[1:-1]
    return title_case(t)


def record_performer(fname, creator):
    """The performer as the file names it: "<title> - <performer> - <composer>", the first part after the title
    that the item's creators name (a title can hold " - " itself)."""
    stem = re.sub(r'^\d{1,3}\s*-\s*', '', re.sub(r'\.mp3$', '', fname, flags=re.I))
    cre = compact(creator)
    for seg in [x.strip() for x in stem.split(' - ')][1:]:
        seg = re.sub(r'-?restored$', '', seg).strip()
        if seg and compact(seg) and compact(seg) in cre:
            return title_case(seg)
    return ''


def part_of(t):
    if re.search(r'\bintro(duction)?\b', t, re.I) and not PART_WORD.search(t):
        return 0
    m = PART_WORD.search(t) or PART_NO.search(t)
    if not m:
        return None
    v = m.group(1).lower()
    return int(v) if v.isdigit() else ROMAN.get(v)


def record_lines(rid, r, x):
    """An item's lines for the catalog: its sides in parts, in order, when its files make a set (each with a part
    number, or the same title on each); else up to two sides, each a record (the first catalog's rule)."""
    files, cre = x['files'], compact(x.get('creator') or '')

    def stem_title(fname):  # a side the item doesn't title: its file's name, less the performer and composers after it
        segs = [g.strip() for g in re.sub(r'^\d{1,3}\s*-\s*', '', fname.rsplit('.', 1)[0]).split(' - ')]
        while len(segs) > 1 and compact(segs[-1]) and compact(re.sub(r'-?restored$', '', segs[-1])) in cre:
            segs.pop()
        return ' - '.join(segs)
    sides = [(f[0], f[1], f[2] or stem_title(f[0])) for f in files]
    nums = [part_of(t) for _, _, t in sides]
    same = len(sides) > 1 and len({compact(record_title(t)) for _, _, t in sides}) == 1
    if len(sides) > 1 and (same or (None not in nums and len(set(nums)) == len(nums))):
        order = sides if same else [s for _, s in sorted(zip(nums, sides, strict=True))]
        return [(f, secs, t, f'{n}/{len(order)}') for n, (f, secs, t) in enumerate(order, 1)]
    return [(f, secs, t, None) for f, secs, t in sides[:2]]


# The Gramophone's Sunday-morning hour of sacred records (Matt's call of 6 Dec 2026; src/stations.json's
# schedule.blocks.sacred, from the week of 4 Jan 2027): the 28 it holds as sacred, then every sacred record the survey
# found (survey.py sacred) that these rules let in, by their subjects (sacred, religious, gospel, hymn, spiritual) or a
# hymn's or sacred song's title; none of Christmas (the Christmas programming has its records) or of Easter (kept for
# Easter programming, as the Easter Fantasia is), no national anthem, opera aria, sermon or song that only names a
# hymn; one record of each title and performer (a performer named within the other's, the two within SAME_SECS of each
# other, is the same record), the most downloaded copy; through the word list, as its other records are. Each is
# reserved (SACRED): it plays only in the hour, and the rotation never has it. The catalog's s. Every version of a
# title is kept (Matt's call of 7 Dec), and the versions of one (same_hymn) share a mark, an eighth field: the hour's
# rotation (tools/ndlib.py sacred_crate) gives the title one turn and its versions take turns at it, so no two of
# them air in a week.
SAME_SECS = 15
# Out of the hour by hand, with what a record held as sacred is reserved as instead, if one is: none now (Santa
# Genoveffa, a spoken Sicilian drama in four parts, cleared for the hour by Matt on 7 Dec; Sahi al-Jufun held).
SACRED_SKIP = {}
SACRED_FIX = {'78_lead-kindly-love_geraldine-farrar-cardinal-j-h-newman-rev-j-b-dykes_gbia0051454a': 'Lead, Kindly Light'}  # the item's typo
SACRED_COPY = ("Sacred: another copy of a record that plays in the Gramophone's Sunday-morning sacred hour, which plays one of each "
               "(Matt's principle: of duplicate recordings, only one)")
SACRED_SUBJECTS = re.compile(r'\b(sacred|religious|gospel|hymns?|spirituals?|catholic hymn)\b', re.I)
SACRED_TITLE = re.compile(
    r"rock of ages|abide with me|nearer,? my god|lead,? kindly light|holy city|onward,? christian|lost chord|lord'?s prayer|lord is my shepherd|"
    r"twenty.third psalm|\bpsalm|rugged cross|hour of prayer|^in the garden$|beautiful isle of somewhere|shall we gather|ninety and nine|"
    r"sweet by and by|\bjesus\b|j[ée]sus de nazareth|saviou?r|hallelujah chorus|holy,? holy|holy god|holy ghost|crown him|come,? thou fount|"
    r"softly and tenderly|life.?line|church in the wildwood|roll is called|brighten the corner|power in the blood|blessed assurance|"
    r"what a friend|faith of our fathers|o god,? our help|mighty fortress|doxology|open the gates of the temple|face to face|my faith looks up|"
    r"sun of my soul|hark,? hark,? my soul|lead on,? o king|steal away|swing low|deep river|nobody knows (de|the) trouble|go down,? moses|"
    r"were you there|feel the spirit|need of prayer|what a mornin|roll,? jordan|ezekiel saw|joshua fit|ave maria|agnus dei|\bgloria\b|te deum|"
    r"requiem (mass|aeternam)|missa|stabat mater|cujus animam|o salutaris|panis angelicus|ave verum|exultate deo|hymn of praise|medley of hymns|waited for the lord|"
    r"the lord is|seek ye the lord|lord is mindful|god be with you|it is well with my soul|land that is fairer|beulah land|i need thee|"
    r"lover of my soul|when i survey|worship the king|all hail the power|guide me,? o|king of love|green hill far away|just as i am|"
    r"take my life|blest be the tie|old,? old story|sweet peace|angels ever bright|the holy|old ark|wandering boy|\bsacred\b(?! joy)|"
    r"\bgospel|\bhymn\b", re.I)
NOT_SACRED = re.compile(r"national|fasci|garibaldi|hatikv|himno|soleil|hymn to the sun|rachel|\bbum\b|garden of my heart|among the palms|"
                        r"beside the palms|palmar|funeral service|scripture lesson|sermon|battle hymn|star.spangled|marseillaise|god save|"
                        r"holy moses|old church choir|state song|garibald|jocelyn|^absent$|garden of romance|garden of to.?morrow|"
                        r"garden of the good|^none listed|way down south|degree dirge|master mason|degree hymn|milagro de la virgen|"
                        r"^the rosary$|home,? sweet home", re.I)
SACRED_CHRISTMAS = re.compile(r"christmas|silent night|holy night|adeste|\bnoel\b|nowell|bethlehem|nativity|shepherds|\byule|three kings|we three|"
                              r"o come,? all|hark,? the herald|joy to the world|wenceslas|cantique de no|stille nacht|minuit,? chr|mitternacht|"
                              r"bethelhem|star of beth|birthday of a king|holy child|chris ?mas|nazareth|sacred lullaby|vom himmel hoch|manger|"
                              r"\bcarols?\b|midnight clear|realms of glory|bambino|infant", re.I)
SACRED_EASTER = re.compile(r"\beaster\b|^the palms\b|\(the palms\)|les rameaux|palm sunday|resurrection|\bis ris(e|en)\b|crucifix|stri[fv]e is o.er|"
                           r"jesus lives|christ arose|wsta[łl] pan|jezus [źż]yje|st\.? luke 23|^hosanna\W*$", re.I)
# Seasonal for another faith's holidays, as Christmas and Easter are: kept for their season (Matt's principle)
SACRED_SEASON = re.compile(r"yom kippur|rosh hashan|purim|chanuk|hanuk|passover|pesach", re.I)
SEASON_ONLY = "A Jewish holiday's only: kept for its season, if there is programming for it (Matt's principle: seasonal records play in season)"
SACRED_THANKS = re.compile(r"thanksgiving|harvest home|thankful people", re.I)
THANKS_ONLY = "Thanksgiving only: kept for its season, if there is programming for it (Matt's principle: seasonal records play in season)"
# For Matt to hear before any plays (his screening principles: dialect and minstrel pieces held for a listen): a mock
# sermon in dialect, a dialect title, a comedian's novelty
SACRED_HEAR = re.compile(r"^exhortation\b|oh lawdy|all aboard for heaven", re.I)
HEAR_SACRED = "Held for Matt to hear: possibly dialect or a novelty, before it plays in the Sunday-morning sacred hour"
EASTER_ONLY = 'Easter only: kept for Easter programming, if there is some, not the year-round catalog'


def sacred_title(t):
    """A title as the hour tells one hymn from another: without words in brackets, a "The" or "A" before it, or a tail
    that only says what it is (- Anthem, - Twelfth Mass); 'til as till."""
    t = re.sub(r"\s*\([^)]*\)", '', t.lower())
    t = re.sub(r"\s+-\s+[^-]*\b(anthem|hymn|sacred|mass|oratorio)\s*$", '', t)
    t = re.sub(r"(?<![a-z])'?til(l)?\b", 'till', t)
    return compact(re.sub(r"^\W*(the|a|an)\s+", '', t))


def same_hymn(a, b):
    """Two titles of one piece: the same, but for a typo (Soliders), or one the start of the other (God Be with You Till
    We Meet, ... Again)."""
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9 or (min(len(a), len(b)) >= 12 and (a.startswith(b) or b.startswith(a)))


def same_record(a, b):
    """Two sides of one piece (performer, seconds, year): the same performer, whatever the record (one of each, as the
    rotation keeps); else, within SAME_SECS of each other, a performer named within the other's or misspelled
    (Shumann-Heink), or none named on one, the same year."""
    (p, s, y), (q, d, z) = a, b
    if p and p == q:
        return True
    if abs(s - d) > SAME_SECS:
        return False
    if not p or not q:
        return y == z
    tp, tq = (frozenset(w for w in re.findall(r'[a-z]+', re.sub(r'(quart|quint|sext|oct)ette\b', r'\1et', n.lower())) if w not in SMALL and len(w) > 1)
              for n in (p, q))
    return bool(tp and tq and (tp <= tq or tq <= tp)) or difflib.SequenceMatcher(None, compact(p), compact(q)).ratio() >= 0.85


def gramophone_sacred(screen, H, ids, why, newly):
    """The lines of the Gramophone's Sunday-morning hour (cat['s']): its records reserved as SACRED, those of Easter
    as EASTER_ONLY; one the word list catches held, as its other records are."""
    raw, out, per = dict(load('sacred')['records']), [], []
    g = load('gramophone')['records']  # a record reserved as sacred that the sacred survey didn't find: the Gramophone's survey's
    raw.update({i: dict(g[i], held=True) for i, w in GRAMOPHONE_RESERVED.items() if w == SACRED and i not in raw and i in g})
    # what an earlier run made of the survey's records, made again from these rules (so the result doesn't hang on it)
    for i in [i for i in H['reserved'] if i in raw and i not in GRAMOPHONE_RESERVED]:
        del H['reserved'][i]
    for i in [i for i in ids if i in raw and why.get(i) == HEAR_SACRED]:
        ids.discard(i)
    for rid, x in sorted(raw.items(), key=lambda kv: (not kv[1].get('held'), -(kv[1].get('downloads') or 0), kv[0])):
        if 'files' not in x or not x['files'] or (rid in ids and not x.get('held')) or rid in GRAMOPHONE_ROTATION:
            continue
        if rid in SACRED_SKIP:
            if x.get('held') and SACRED_SKIP[rid]:
                H['reserved'][rid] = SACRED_SKIP[rid]
            continue
        t, subj = x['title'], ' '.join(x.get('subject', []))
        if not x.get('held'):
            if 'christmas' in subj.lower() or SACRED_CHRISTMAS.search(t) or kind_of(t, ''):
                continue
            if SACRED_EASTER.search(t):
                H['reserved'].setdefault(rid, EASTER_ONLY)
                continue
            if SACRED_SEASON.search(t):
                H['reserved'].setdefault(rid, SEASON_ONLY)
                continue
            if SACRED_THANKS.search(t):
                H['reserved'].setdefault(rid, THANKS_ONLY)
                continue
            if SACRED_HEAR.search(t) and rid not in GRAMOPHONE_CLEARED:
                ids.add(rid)
                why[rid] = HEAR_SACRED
                continue
            if NOT_SACRED.search(t) or not (SACRED_SUBJECTS.search(subj) or SACRED_TITLE.search(t)):
                continue
        year = (x.get('date') or '')[:4]
        if not year.isdigit() or int(year) > 1926:
            continue
        lines = record_lines(rid, None, x)
        if len(lines) == 1 and ONE_OF.search(x['title']):
            continue  # one part of a set, the rest not in the item
        rows = []
        for f, secs, ft, pt in lines:
            ft = x['title'] if re.fullmatch(r'\s*none listed\s*', ft or '', re.I) else ft  # a side its tags don't title: the item's
            title, perf = SACRED_FIX.get(rid) or record_title(ft), GRAMOPHONE_PERFORMER.get(rid) or record_performer(f, x.get('creator') or '')
            perf = perf.strip(' -–—,;:')
            if rid not in GRAMOPHONE_CLEARED and screen.flags and (screen.flags.flagged(title) or screen.flags.flagged(re.sub(r'(.)\1+', r'\1', title))):
                ids.add(rid)
                why[rid] = 'The word list (spelled with a doubled letter) catches its title'
                newly.append(f'The Gramophone\'s sacred hour, {year}: {screen.flags.blot(re.sub(r"(.)\1+", r"\1", title))} (the word list)')
                rows = None
                break
            tk, me = sacred_title(title), (perf, secs, year)
            hymn = next((h for h in per if same_hymn(tk, h[0])), None)
            if not pt and hymn and any(same_record(me, o) for o in hymn[1]):
                continue  # the same record
            row = [rid, f, str(round(secs)), year, title.replace('|', '/'), perf.replace('|', '/'), pt or '']
            if not pt or pt.startswith('1/'):
                if hymn:
                    hymn[1].append(me)
                    hymn[2].append(row)
                else:
                    per.append((tk, [me], [row]))
            rows.append(row)
        if rows:
            out.append(rows)
            H['reserved'][rid] = SACRED
        elif rows is not None and x.get('held'):
            H['reserved'][rid] = SACRED_COPY
    kept = {id(r) for o in out for r in o}
    for tk, _, members in per:  # a title's versions: its mark on each (a record in parts is a title of its own)
        live = [r for r in members if id(r) in kept and not r[6]]
        if len(live) > 1:
            for r in live:
                r.append(tk)
    out.sort(key=lambda o: (o[0][3], o[0][4].lower(), o[0][0]))
    return ['|'.join(r if len(r) > 7 else r[:6] + ([r[6]] if r[6] else [])) for o in out for r in o]


def gramophone(screen):
    cand, raw = load('candidates')['gramophone'], load('gramophone')['records']
    sraw = load('sacred')['records']  # the sacred survey's records Matt put in the rotation (GRAMOPHONE_ROTATION)
    raw = {**raw, **{i: sraw[i] for i in GRAMOPHONE_ROTATION if i not in raw and i in sraw}}
    held_path = os.path.join(ROOT, 'research', 'gramophone', 'held.json')
    H = json.load(open(held_path, encoding='utf-8'))
    ids, why = set(H['ids']) - set(GRAMOPHONE_CLEARED), H['why']  # a record cleared after a listen leaves the held list
    matt = {i for i, *_ in cand['held'] if i not in GRAMOPHONE_CLEARED}
    for i in matt:
        ids.add(i)
        why.setdefault(i, MATT_HELD)
    for i, w in GRAMOPHONE_HOLDS.items():
        ids.add(i)
        why[i] = w
    H['cleared'].update(GRAMOPHONE_CLEARED)
    H['reserved'].update(GRAMOPHONE_RESERVED)
    cat = read('catalog', 'gramophone.json')
    keep = [e for e in cat['e'] if e.split('|')[0] not in ids and e.split('|')[0] not in H['reserved']]
    have = {e.split('|')[0] for e in keep}
    seen = {(compact(e.split('|')[4]), compact(e.split('|')[5])) for e in keep}
    new, newly = [], []
    for r in cand['records'] + [{'id': i} for i in GRAMOPHONE_CLEARED]:
        rid = r['id']
        if rid in have or rid in ids or rid in H['reserved'] or rid not in raw:
            continue
        x = raw[rid]
        year = (x.get('date') or '')[:4]
        lines = record_lines(rid, r, x)
        if len(lines) == 1 and ONE_OF.search(x['title']):
            ids.add(rid)
            why[rid] = ONE_PART
            newly.append(f'The Gramophone, {year}: {record_title(x["title"])} (one part only)')
            continue
        out = []
        for f, secs, t, pt in lines:
            title, perf = record_title(t), GRAMOPHONE_PERFORMER.get(rid) or record_performer(f, x.get('creator') or '')
            if rid not in GRAMOPHONE_CLEARED and screen.flags and (screen.flags.flagged(title) or screen.flags.flagged(re.sub(r'(.)\1+', r'\1', title))):
                ids.add(rid)
                why[rid] = 'The word list (spelled with a doubled letter) catches its title'
                newly.append(f'The Gramophone, {year}: {screen.flags.blot(re.sub(r"(.)\1+", r"\1", title))} (the word list)')
                out = None
                break
            if not pt and (compact(title), compact(perf)) in seen:
                continue
            seen.add((compact(title), compact(perf)))
            out.append('|'.join([rid, f, str(round(secs)), year, title.replace('|', '/'), perf.replace('|', '/')] + ([pt] if pt else [])))
        if out:
            new.append(out)
    new.sort(key=lambda o: (o[0].split('|')[3], o[0].split('|')[4].lower(), o[0]))
    cat['e'] = keep + [e for o in new for e in o]
    cat['s'] = gramophone_sacred(screen, H, ids, why, newly)
    H['ids'] = sorted(ids)
    H['why'] = {i: why[i] for i in sorted(why) if i in ids}
    H['cleared'] = dict(sorted(H['cleared'].items()))
    H['reserved'] = dict(sorted(H['reserved'].items()))
    dump_catalog(cat, 'catalog', 'gramophone.json')
    with open(held_path, 'w', encoding='utf-8') as f:
        json.dump(H, f, ensure_ascii=False, indent=1)
    n_parts = sum(1 for o in new if len(o) > 1 and '/' in o[0].split('|')[-1])
    print(f"The Gramophone: {len(keep)} records kept, {len(new)} added ({n_parts} in parts, "
          f"{sum(1 for o in new if o[0].split('|')[3] == '1926')} from 1926, which play from 1 Jan 2027); "
          f"{len(cat['e'])} lines")
    print(f"The Gramophone's Sunday-morning hour: {len(cat['s'])} lines, "
          f"{round(sum(int(e.split('|')[2]) for e in cat['s']) / 3600, 1)} hours, {sum(1 for e in cat['s'] if e.split('|')[3] == '1926')} from 1926")
    screen.new += newly



# ---- Free Form, the Taper's Section, Nocturne -----------------------------------------------------------------------
# Matt's picks of 5 Dec in the doc's Free Form table: every album but Frog Legs (kzz003), which waits for his listen.
# Item, and the artist and album as the doc named them (the Archive's own names carry catalog numbers and labels).
FREEFORM_PICKS = [
    ('DWK217', 'Boogie Belgique', 'Nightwalker, Vol. 1'),
    ('DWK315', 'Anitek', 'Luna'),
    ('DWK155', 'Poldoore', 'Lush Life'),
    ('DWK119', 'Jenova 7', 'Dusted Jazz, Vol. 2'),
    ('DWK037', 'Gone (x3)', 'Gone EP'),
    ('DWK301', 'Mounika', 'Born to Be Beats'),
    ('DWK044', 'Lo-Fi Scientists', 'Lo-Fi Scientists'),
    ('DWK163', 'deeB', 'Daydream'),
    ('DWK069', 'Esbe', 'Late Night Headphones, Vol. 1'),
    ('DWK138', 'Romo', 'Listen, Love'),
    ('DWK063', 'Twin Muses', 'French Afrocentric EP'),
    ('mia049', 'Aphilas', 'Instrumentally Ill'),
    ('MIXG032', 'Various artists', 'Retrovision'),
    ('MIXG010', 'Yokandesh', 'Viva Como Queira'),
    ('foot090', 'Nienvox', 'Sign'),
    ('foot018', 'Chico Correa & Electronic Band', 'Chico Correa & Electronic Band'),
    ('foot053', 'Flu', 'No Flu do Mundo'),
    ('Lav47', 'Fabio Anile', 'Weigthless'),
    ('pcr089EmilDavydov-Sketches', 'Emil Davydov', 'Sketches'),
    ('Hfr022-zakWhitefield-DormRoomEp', 'Zak Whitefield', 'Dorm Room EP'),
    ('NS051', 'Sergi Boal', 'Nylon & Turtle'),
    ('NS042', 'Wacky Southern Current', 'In a Realm of Uncertain Summer'),
    ('NS019', 'pEACEFANg', 'pEACEFANg EP'),
    ('lbn016Plusplus-gameOver', 'Plusplus', 'Game Over'),
    ('lbn005Ballpen-TheDreamsTrilogy-october112010', 'Ballpen', 'The Dreams Trilogy'),
    ('LBN003_-_Elisa_Luu_-_The_time_of_waiting', 'Elisa Luu', 'The Time of Waiting'),
    ('LBN004_-_difondo_-_Habitat', 'difondo', 'Habitat'),
    ('diymAR06', 'Derek Clegg', 'Across Town'),
    ('12rec.054', 'The Sleeping Tree', 'Leaves and Roots'),
    ('12rec.036', 'Crepusculum', 'Sky Diaries EP'),
    ('csr027', 'Edith Frost', 'Demos'),
    ('ca457_bbb', 'Bubamara Brass Band', 'Bubamarija / Kashtanizma EP'),
    ('ca446_opa', 'Opa!', 'Nakurlah'),
    ('pj007', 'Tagliogrezzo', 'Acqua e Sapone'),
    ('ca228_mbp', 'Marinoni, Baracco, Petrelli', 'Incoming Call'),
    ('ca230_tab', 'Trio Argentino de Bajos', 'El orden de los bajos no altera el producto'),
    ('mz001_Mademoi_Selle', 'Mademoi Selle', 'Bipolar Disorder'),
    ('torsion_raindrops', 'Torsion', 'Raindrops'),
    ('slc36.chuzausen-mr_default', 'Chuzausen', 'Mr. Default'),
    ('ThatCroonerfromNowhere_Cummingsoon_EP', 'That Crooner from Nowhere', 'Cumming Soon EP'),
    ('badpanda096', 'memotone', 'badpanda096'),
    ('badpanda093', 'Flamingo', 'badpanda093'),
    ('JTREP04', 'Ras Amerlock', 'Farther East'),
    ('suredread', 'Sure Dread', 'Redemption / Eight Pack'),
    ('12rec.026', 'Giraffe', 'Giraffe LP'),
    ('iatmp3001', 'Bjorn Kleinhenz and Pete Thompson', 'Pigbone 3000'),
    ('EntertainmentForTheBraindead-Roadkillaaahh.009', 'Entertainment for the Braindead', 'Roadkill'),
    ('mmm018', 'Toys for Elliot', 'The National Tapes'),
    ('rb093', 'moji moji', 'N'),
]
# The second round (Matt's picks of 5 Dec in the doc "More music for Nocturne and Free Form": every album), from the
# survey of the netlabels past the first pass's 450 (freeformmore.json.gz), under the doc's names for artist and album.
FREEFORM_MORE = [
    ('45rpm0392010NamelessDancers-RainCafe', 'Nameless Dancers', 'Rain Cafe'),
    ('DWK114', 'Anitek', 'Sae Yeon'),
    ('DWK154', 'Thegntlmn', 'Earbuds'),
    ('SSTAR03', 'Koan', 'Fulfilled Wish EP'),
    ('DWK383', 'Jazz One Beats', 'The MPC Files'),
    ('Mam135-Evenings-NorthDormEp', 'Evenings', 'North Dorm EP'),
    ('DWK100', 'Frenic', 'Lessons From The Past'),
    ('DWK137', 'Jenova 7 & Mr. Moods', 'Time Travellers'),
    ('siro378HexagoneSun-SubtleGrowth', 'Hexagon Sun', 'Subtle Growth'),
    ('BSXE0002', 'Tha Silent Partner', 'Tha Complete Platters Sessions XE'),
    ('foot054', 'Flu', '... e a alegria continua'),
    ('brokenkites_the_envious_dead', 'Brokenkites', 'The Envious Dead'),
    ('12rec.024', 'Skism', 'Skism EP'),
    ('45rpm0462011AlexeyKarpov-Lorca', 'Alexey Karpov', 'Lorca'),
    ('lokw001', 'Moosefrog', 'Come EP'),
    ('diginet006', 'spaceTourist', 'last year summer'),
    ('DWK025', 'Skipless', 'Jazzamentals EP'),
    ('1bit_020', 'Frank Molder', 'Firefox'),
    ('DWK365', 'Leon', 'Philosophy'),
    ('Ray_Garrido_-_Tropicotrip', 'Ray Garrido', 'Tropicotrip'),
    ('NS031', 'Rho', 'Breathing Through the Liquid System'),
    ('nws.bpm030', 'mb3', 'mix for TEDx 1: music for coffee breaks'),
    ('DWK180', 'Nora Naughty', 'Parts Of My Life'),
    ('siro423HuCreix-FarFromMyLostHistory', 'Hu Creix', 'Far From My Lost History'),
    ('siro103Jackjack-Guess', 'JackJack', 'Guess'),
    ('polygon011', 'Tecx', 'Sound, Exit and Stop.'),
    ('TheDangerGirlStarship-Teenager', 'The Danger Girl Starship', 'Teenager'),
    ('qd4235', 'Acid42', 'Madlangkanta'),
    ('BSXE0001', 'Just Plain Ant', 'Songs About Something XE'),
    ('nivel_del_mar_vol1', 'Nivel del Mar', 'Sounds for Soulsurfers'),
    ('birdsong017', 'Beatmapper', 'birdsong remixes'),
    ('ca229_h', 'Humberto Luis Schenone', 'Um Perto, a Percussion Trip'),
    ('EXT003', 'Kusudama', 'Jazz TV'),
    ('ca336_r', 'Rara', 'Krautfeuer'),
    ('top.12', 'top-40.org', 'Summer Time'),
    ('headphonica.hpcd096', 'The Plastic Jazz Orchestra', '39°'),
    ('ca485_dv', 'Diversion Voice', 'Underwater'),
    ('badpanda073', 'Baby Jazz', 'badpanda073'),
    ('qd-4218', 'David Chen', 'Down with the New'),
    ('losttigres', 'Lost Tigres', 'Extra sound from da black universe'),
    ('ca281_meg', 'Menhirs of Er Grah', 'Live on Vombat Radio'),
    ('ca325_d', 'dmyra', 'Unpollution'),
    ('Vkrsnl039IshtarOmbre', 'Ishtar', 'Ishtar Ombre'),
    ('ca334_meg', 'Menhirs of Er Grah', 'Live in London'),
    ('csr065', 'Pee Bug', 'The Reckoning'),
    ('Kil035-ElectricHambone-DownturnBoogie', 'Electric Hambone', 'Downturn Boogie'),
    ('ca401_d', 'dmyra', 'Anyday Calliope'),
    ('ca466_y', 'Yonograph', 'Silent Opening'),
    ('SixtySixNorth_ConvergenceVol1', 'SixtySixNorth', 'Convergence Vol.1'),
    ('LTE_Kuzumaki_Sessions', 'Lonesome Tofu Expressway', 'The Kuzumaki Sessions'),
    ('diymVA05', 'Various artists', 'DIY Music 5'),
    ('pmc048', 'Richard Whyte', 'Wireless'),
    ('MFR015', 'echoes', 'Tonight The Lone Wolf Rides Alone'),
    ('MFR003', 'Shacker', 'The Dimly Lit Room'),
    ('12rec059', 'Derrick Hart', 'Songs From A Cross (The Sea)'),
    ('ar-bsides01-dana-hilliot-2003-2005', 'Dana Hilliot', 'B-sides 2003–2005'),
    ('foot009', 'eXp', 'Shades Of Grey (and other short stories)'),
    ('sis02', 'Sun, Cancelled', 'On My 8th Day at Sea EP'),
    ('trastienda020', 'MadreOceano', 'Eleven Songs written & recorded on the bathtub'),
    ('NS057', 'Art Sonic', 'Roadside Sketches'),
    ('mr_duke_keys', 'Mr Duke', "I Can't Find My Keys"),
    ('12rec.045', 'Protestant Work Ethic', 'Turned, and Turning EP'),
    ('siro743Meklabor-PrimaVara', 'Meklabor', 'Prima Vara'),
    ('JTREP01', 'Disrupt', 'Roots Matrix EP'),
    ('Brass_Islands_of_Dub', 'Mikuś', 'Brass Islands of Dub'),
    ('messian_dread_-_reasonings_in_dub_-_2006_net_album', 'Messian Dread', 'Reasonings In Dub'),
    ('Starfrosch-DubLife', 'Starfrosch', 'Dub Life'),
    ('bd0001', 'Baroque Dub', 'Version Excursions'),
    ('messian_dread_-_roots_and_culture_-_2007', 'Messian Dread', 'Roots And Culture'),
    ('EAR010', 'Wrexsoul', 'Accelerating To the Sun'),
    ('45rpm0362010Eugenekha-ElectricDreadlocks', 'EugeneKha', 'Electric Dreadlocks'),
    ('emb016', 'Terminal Sound System', 'The Unquiet Sun'),
    ('JTREP06', 'Tapes', 'Compuriddims'),
    ('JTREP03', 'Blue Vitriol', 'They Went To Titan'),
    ('phoke41', 'Christian Bjoerklund', 'Skapmat EP'),
    ('BSMX0047', 'mabafu', 'Little Boy'),
    ('kpu048', 'Dub Jay', 'Mai EP'),
    ('DPH044', 'R-Juna', 'Rockers Dub'),
    ('moulin016', 'atone', 'un an plus tard EP'),
    ('Breathe_01', 'Various artists', 'Breathe 01'),
    ('45rpm0422010ToxicChicken-GifkipOrchestra', 'Toxic Chicken', 'GIFKIP ORCHESTRA'),
    ('ca262_o', 'Orquestra Popular De Paio Pires', 'Orquestra Popular De Paio Pires'),
    ('birdsong028', 'Cherly KaCherly', 'Drop a 4 note Soundtrack'),
    ('placesofimportance', 'Ambient Collective', 'Places Of Importance'),
    ('mia050', 'Various artists', 'Lighted Apartment Compilation'),
    ('frec007', 'Various artists', 'Debussy Bach Restaurant'),
    ('sfp04', 'Coax', 'Artifacts and Discovery'),
    ('le003', 'Seestrings', 'Oh My God, Am I Here All Alone?'),
    ('prep30', 'Various artists', 'prepost tredve'),
    ('ca315_fp', 'Fabrizio Paterlini', 'Viandanze'),
    ('1bit_016', 'Kiorda Daekin', 'Introduction'),
    ('PL007', 'Nyctalgia', 'Time Changed Everything'),
    ('siro782SwinDeorin-MoonflowerEp', 'Swin Deorin', 'Moonflower EP'),
    ('brh03_V._A._-_Breathe_03', 'Various artists', 'Breathe 03'),
    ('siro442OnceWereGhosts-TransientSilence', 'Once Were Ghosts', 'Transient Silence'),
    ('EarLand3', 'East Island', 'Sadly Brain The Album'),
    ('sfp14', 'Coax', 'From the Endless Auburn'),
    ('ffs62', 'I.V.Lab', 'Last Journey Before The Storm'),
    ('epa015', 'Felipe Baradit Stevenson', 'ambientales'),
    ('sub048', 'Zen Savauge', 'Inconnu'),
    ('JON7NET016', 'Various artists', 'Sound Without Film remixes'),
    ('ffs06', 'Dsrv', 'Amateur'),
    ('BLUnderwood_The_Maze_of_Shadows', 'BLUnderwood', 'The Maze of Shadows'),
    ('nws.bpm032', 'indip', "danse d'ouverture"),
    ('rain014', 'Martin Dot', 'For You'),
    ('waag_rel149', 'Cousin Silas', 'Cousin Silas & Friends, Vol. 8, Part 6'),
    ('monokrak86SonorefictionisolatedSounds', 'Sonorefiction', 'Isolated Sounds'),
    ('JON7NET015', 'Jon 7', 'Sound Without Film'),
    ('tA_A_pnov30', 'photophob', 'november 30'),
    ('BSOG0045', 'Nic Bommarito', 'A Quiet Age'),
    ('HeroinesOfTheU.s.s.r-AMapOfLostCauses', 'Heroines of the U.S.S.R', 'A Map of Lost Causes'),
    ('CANDY014', 'Various artists', 'Burning Chocolate'),
    ('12rec.037', 'Nic Bommarito', 'Taciturn'),
    ('moulin002', 'dudley', 'seasonal lp'),
    ('AH002_orange_crush_-_the_fields', 'Orange Crush', 'The Fields'),
    ('USR-012', '1984', 'Ritorno a casa in un pomeriggio estivo'),
    ('pj012', 'Sister Benz', 'e.p.'),
    ('sis05', 'The London Apartments', 'Dialogue Of One'),
    ('LovelyBallet001', 'Various artists', '2007 Rhâââ Lovely Festival Compilation'),
    ('ca317_mum', 'Magical Unicellular Music', 'Kampuchea, my Kampuchea'),
    ('sis01', 'Sepia Hours', 'Five Thousand Steps EP'),
    ('USR-007', 'Pro Audio', "Saturday We're Even"),
    ('csr070', 'the wades', 'greatest hits'),
    ('ca365_ss', 'Sakee Sed', 'Alle basi della roncola'),
    ('brec007', 'Kiselnye Berega', 'Chernotrop'),
    ('trastienda016', 'Hubre', 'January Have Others'),
    ('emb020', 'A Beautiful Machine', 'Another Time EP'),
    ('MFR001', 'Shacker', 'Knowing Her Best, Blackbeard Defends the Open Sea'),
    ('csr034', 'Bruce Lenkei', 'Indolent Perambulation'),
    ('AH003_corwin_trails_-_corwin_trails', 'Corwin Trails', 'Corwin Trails'),
    ('12rec.029', 'El Senor Ciuf Ciuf', 'As Seen From Above'),
    ('open004', 'Tesla Ghost', 'TakeOff EP'),
    ('sel02', 'M.a.z.c.a', 'first hour of summer'),
    ('JAM-008', "The I Love You But I'm Not In Love With Yous", 'Long Live Jimmy Tango'),
    ('moulin005', 'dirge', 'fountain ep'),
    ('trastienda021', 'Los Tiki Phantoms', 'Demo Sessions'),
    ('pncd05', 'Lluvia Acida & Ursula Calderón', 'Kuluana'),
    ('MFR004', 'Bike', 'How Is That Possible'),
    ('iatmp3002', 'The Grand Opening', 'Location EP'),
    ('trastienda007', 'Waiting Room', 'V.A.N.'),
    ('drcm12', 'Various artists', 'Marginales Vol. 1'),
    ('siro590Galati-WideOpenSpaces', 'Galati', 'Wide Open Spaces'),
    ('MFR010', 'Bike', 'Stroke Me Gently, Lady Luck'),
]
# The Taper's Section: all 55 concerts of the doc's table, the five marked for explicit lyrics among them (Matt set
# them to Add).
TAPERS_PICKS = [
    '1999-04-16.paf.sbd.unknown.10169.sbeok.flacf', 'tlg2006-10-21.mk4v.flac16', 'pattersonh2006-01-07.184.flac16',
    'ryanadams2006-10-17.sbd.flac16', 'tsp2007-06-19.mbho.flac16', 'mfs2005-01-15.shnf',
    'calexico2003-04-25.flac16', 'um2004-02-07.shnf', 'sci2000-10-27.tlm170.flac16',
    'ymsb2004-04-17.sbd.flac16', 'del2005-08-31.flac16', 'rre2005-04-06.flacf',
    'bfft2004-04-06.ck61.shnf', 'cj20060217.early', 'bt2003-08-26.flac16',
    'wh2003-09-20.flac16', 'abird2005-04-09', 'dcfc2005-11-17.flac16',
    'spoon2007-11-08.flac16.matrix', 'eits2008-03-21.m300.flac16', 'mogwai2006-04-25.mbho.flac16',
    'gybe2001-09-28.flac16', 'jritter2006-04-21.flac16', 'wz1996-01-12.flacf',
    'bbragg2000-06-06.flacf', 'CVB2006-01-20sbd', 'gpn2006-02-18.flac16',
    'dtb2007-06-15.mod461.flac16', 'skb2006-01-22_16bit', 'kw2001-10-05',
    'dso2001-03-31.sbd.tetzeli.sbeok.flac16', 'ms2002-12-07.ecm.shnf', 'gomez2005-01-25.dpa4011.flac16',
    'jbt2004-05-27.flac', 'rhitchcock2003-11-17.aud.flac16', 'billystrings2017-08-29.gondos.sbd.flac16',
    'gsbg2006-03-17.flac16', 'lf1973-07-19.flacf', 'otr2005-08-27.flac16',
    'ds1983-02-12.flac16', 'esmith2003-01-31.flac16', 'db2007-05-20.rm.flac16',
    'sts9-2004-03-04', 'grateful2015-07-05.flac16', '10-29-15DeadAndCompanyTimesUnionCenterAlbanyNy',
    'furthur2010-06-29.zoomH2.banaszewski.108532.flac24', 'maroon5-2004-10-21.flac16', 'tmg2002-10-23',
    'pinback2003-04-09.flac16', 'Beirut2012-01-23', 'tend2002-01-22.shnf',
    'hw3-2005-02-20.shnf', 'bhs2001-10-16.shnf', 'Ween2002-05-05',
    'ssuckers2004-02-02.shnf',
]
CHOPIN_ITEM = 'musopen-chopin-complete-works-flac'  # Nocturne: the doc's "More Chopin between the works"


def licence_name(url):
    """"http://creativecommons.org/licenses/by-nc-nd/3.0/us/" to "CC BY-NC-ND 3.0 US", as the catalog writes it."""
    m = re.search(r'licenses/([a-z-]+)/([\d.]+)(?:/([a-z]{2})(?=/|$))?', url or '')
    if not m:
        return ''
    return ' '.join(['CC', m.group(1).upper(), m.group(2)] + ([m.group(3).upper()] if m.group(3) else []))


def track_title(t, artists):
    """A track's title without its number or its artist's name before it ("01 Memotone - Fractal")."""
    t = re.sub(r'^\d{1,3}[\s.\-–_]+', '', re.sub(r'\\(.)', r'\1', t).strip())  # and the source's escapes: "Ego Trippin\'"
    m = re.match(r'^(.+?)\s+-\s+(.+)$', t)
    if m and any(compact(m.group(1)) == compact(a) for a in artists if compact(a)):
        t = m.group(2)
    if re.fullmatch(r'(?:[A-Z][a-z]+)+', t):  # "SoInLoveWithYou"
        t = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', t)
    return (t[:1].upper() + t[1:]).replace('|', '/')


def same_artist(a, b):
    """Whether a track's artist is the album's: one name the other's start, "&" read as "and" (the survey cuts a
    track's artist at 30 characters)."""
    a, b = compact(a.replace('&', 'and')), compact(b.replace('&', 'and'))
    return not a or not b or a.startswith(b) or b.startswith(a)


def freeform(screen):
    """Each picked album's tracks of 1 1/2 to 10 minutes, nine at most (the first catalog's rules), under the doc's
    names for artist and album; a track's own artist only where it isn't the album's. The first round's picks, then the
    second's (FREEFORM_MORE), each from its survey."""
    cat = read('catalog', 'freeform.json')
    have = {a['i'] for a in cat['s']}
    added = 0
    for picks, survey in ((FREEFORM_PICKS, 'freeform'), (FREEFORM_MORE, 'freeformmore')):
        data = load(survey)['albums']
        for i, artist, album in picks:
            if i in have:
                continue
            a, tracks = data[i], []
            for f, secs, title, who in a['tracks']:
                if not 90 <= secs <= 600:
                    continue
                t = track_title(title, [artist, a.get('artist') or '', who])
                if screen.holds(f'{i}|{f}', t, f'Free Form, {artist}, {album}'):
                    continue
                who = re.sub(r'\s*\|\s*', ', ', who or '')  # "Cousin Silas | Tim Jones": the line's own separator
                tracks.append(f"{f}|{round(secs)}|{t}|{'' if same_artist(who, artist) else who}")
                if len(tracks) == 9:
                    break
            if len(tracks) >= 3:
                cat['s'].append({'i': i, 'a': artist, 'al': '' if album == i else album, 'l': licence_name(a['licenseurl']), 't': tracks})
                have.add(i)
                added += 1
    dump_catalog(cat, 'catalog', 'freeform.json')
    print(f"Free Form: {added} albums added, {len(cat['s'])} in all, {sum(len(a['t']) for a in cat['s'])} tracks")


def tapers(screen):
    """Each picked concert whole, every track in order, as the station plays its others."""
    data, cat = load('tapers')['shows'], read('catalog', 'tapers.json')
    have = {x['i'] for x in cat['s']}
    added = 0
    for i in TAPERS_PICKS:
        if i in have:
            continue
        x, tracks = data[i], []
        for f, secs, title in x['tracks']:
            t = (title or f.rsplit('.', 1)[0]).replace('|', '/').strip()
            if not t.strip(' >-'):  # Andrew Bird's opening piece, titled only by the segue into the next
                t = 'Untitled' + (' >' if '>' in t else '')
            if screen.holds(f'{i}|{f}', t, f"The Taper's Section, {x['artist']}, {x['date']}"):
                continue
            tracks.append(f'{f}|{round(secs)}|{t}')
        cat['s'].append({'i': i, 'a': x['artist'], 'd': x['date'], 'v': x.get('venue') or '', 'c': x.get('coverage') or '', 't': tracks})
        added += 1
    dump_catalog(cat, 'catalog', 'tapers.json')
    hours = sum(int(t.split('|')[1]) for x in cat['s'] for t in x['t']) / 3600
    print(f"The Taper's Section: {added} concerts added, {len(cat['s'])} in all, {hours:.0f} hours")


def nocturne(screen):
    """Between the works, Musopen's complete Chopin (214 pieces, CC0) in place of the 99 from its smaller collection,
    most of them the same recordings: each piece under its file's name, with its pianist. Then the second round's works
    (nocturne_more.py), each naming its upload, after the works the catalog has; and those of them the Christmas
    programming plays too, as catalog/holiday.json's nocturne."""
    import nocturne_more
    works, cat = load('nocturne')['items'][CHOPIN_ITEM]['works'], read('catalog', 'nocturne.json')
    lines = []
    for f, secs, _title, player, _album in sorted((w for ws in works.values() for w in ws), key=lambda w: w[0].lower()):
        lines.append(f"{f}|{round(secs)}|{f.rsplit('.', 1)[0].replace('|', '/')}|{player}")
    cat['fi'], cat['f'] = CHOPIN_ITEM, lines
    more, xmas = nocturne_more.works()
    have = {(w.get('i', cat['i']), w['n']) for w in cat['w']}
    added = [w for w in more if (w['i'], w['n']) not in have]
    cat['w'] += added
    cat = {k: cat[k] for k in ('k', 'i', 'w', 'fi', 'f')}  # the works before the pieces between them, as the file had them
    dump_catalog(cat, 'catalog', 'nocturne.json')
    H = read('catalog', 'holiday.json')
    H['nocturne'] = {'w': xmas}
    write(H, 'catalog', 'holiday.json')
    hours = lambda ws: sum(int(t.split('|')[1]) for w in ws for t in w['t']) / 3600  # noqa: E731
    print(f"Nocturne: {len(lines)} Chopin pieces between the works ({sum(int(x.split('|')[1]) for x in lines) / 3600:.1f} hours); "
          f"{len(added)} works added, {len(cat['w'])} in all ({hours(cat['w']):.1f} hours); {len(xmas)} for the Christmas programming too ({hours(xmas):.1f} hours)")


# ---- The old-time radio stations: every episode of the picked series ----------------------------------------------
# Matt's picks of 5 Dec: every series the doc listed, each station's and the Also found (Whodunit), all their
# episodes. Ranger Bill is reserved for Christmas or a block of its own (his note), so it stays off the rotation.
RESERVED_SERIES = {'OTRR_Ranger_Bill_Singles'}
SERIAL_SETS = {'OTRR_Planet_Man_Ver2_Singles'}  # chapters of a quarter hour, as now
OTHER_HOLIDAYS = re.compile(r"\beaster\b|thanksgiving|hallowe.?en|valentine|\bnew year", re.I)


def holiday_title(title):
    """Christmas, New Year's or another holiday by its title."""
    return bool(kind_of(title, '') or OTHER_HOLIDAYS.search(title))


def otr_eligible(fname, secs, title, date, serial, minutes=None):
    """Why an episode stays off the rotation, or None: shorter than 12 minutes (a fragment, or half of an episode
    split in two files) or longer than 65, or outside a series' own lengths (minutes, more.json); an audition or a
    rehearsal; Christmas, New Year's or another holiday by its title, or broadcast from 20 to 31 December (kept for the
    season, as the doc said)."""
    if minutes:
        if not minutes[0] * 60 <= secs <= minutes[1] * 60:
            return 'length'
    elif not ((600 <= secs <= 800) if serial else (12 * 60 <= secs <= 65 * 60)):
        return 'length'
    if NOT_EPISODE.search(f'{title} {fname}'):
        return 'not an episode'
    if kind_of(title, date) or holiday_title(title) or (len(date) == 10 and date[5:7] == '12' and date[8:] >= '20'):
        return 'holiday'
    return None


def cleanness(ms, secs):
    """How clean a recording is, from the measuring of its files (catalog/measurements.json): their voice less their
    floor, by length, 6 dB off where one clips (a true peak of 0 dBFS or more); None while any of them is unmeasured."""
    if not all(m and m.get('voice') is not None and m.get('floor') is not None for m in ms):
        return None
    return sum((m['voice'] - m['floor']) * d for m, d in zip(ms, secs, strict=True)) / sum(secs) - (6 if any((m.get('TP') or -99) >= 0 for m in ms) else 0)


def copy_key(t):
    """One episode's title however a copy gives it ("Insect, the" and "The Insect", "When Machines Went Mad" and "When
    the Machines Went Mad"): lower case, without articles or punctuation."""
    return ' '.join(w for w in re.findall(r'[a-z0-9]+', t.lower()) if w not in ('the', 'a', 'an'))


def copy_keys(raw, title, cfg, series=''):
    """Every name a copy gives its episode: its title, the names in its brackets and the one after an "aka" in its raw
    title, each without a guest's name ("The Dark Curtain With Veronica Lake"), its part as "part N" ("Rocket into
    Danger (Part 1)", "Rocket Into Danger 001", "Doomed Cargo, Part 1 of 2"); its episode number, where the series'
    titles number its episodes (numbered: "ep001", "Ep01of12", "(002)", "095 - 441230 - ..."); the names a 'same' list
    gives an episode with one of these. Not a name that is only the series', a date's, a number or a placeholder."""
    bare = set(copy_key(series).split())

    def part(t):
        return re.sub(r'[\s,:(-]*\b(?:part|pt|p)\.?\s*0*(\d)\b(?:\s*of\s*\d)?\s*\)?|\s+0{1,2}(\d)$', lambda m: ' part ' + (m.group(1) or m.group(2)), t, flags=re.I)

    def names(t):
        out = set()
        t = part(t or '')
        for name in [re.sub(r'\(([^()]*)\)', ' ', t)] + re.findall(r'\(([^()]*)\)', t):
            k = copy_key(re.sub(r'\s+(?:w|with)\.?\s+[A-Z].*$', '', name.strip()))
            if any(len(w) > 2 and not re.fullmatch(r'x+|\d+', w) and w not in bare | {'part'} for w in k.split()):
                out.add(k)
        return out
    keys = names(title)
    m = re.search(r'[\s(](?:aka|a\.k\.a\.)\s+([^)]+)', re.sub(r'\.mp3$', '', raw or '', flags=re.I).replace('_', ' '), re.I)
    if m:
        keys |= names(m.group(1))
    if cfg.get('numbered'):
        m = re.search(r'\bep(?:isode)?\.?\s*0*(\d{1,4})(?!\d)|\((\d{3})\)|^\s*(\d{3})\b|\bx{4,}\s+(\d{2,4})\b', (raw or '').replace('_', ' '), re.I)
        if m:
            keys.add('ep ' + str(int(next(g for g in m.groups() if g))))
    for group in cfg.get('same', []):
        alias = set().union(*(names(g) for g in group))
        if keys & alias:
            keys |= alias
    return keys


def _top(group, j):
    """Union and find's root of j, halving the path on the way."""
    while group[j] != j:
        group[j] = group[group[j]]
        j = group[j]
    return j


def best_copies(key, cat, data, meas):
    """For each series of the station's in more.json: every copy of each of its episodes in its sources (and any left on
    the air in cat), one episode however many names its copies give it (copy_keys), and the one to keep: the cleanest
    by the measuring (cleanness), where every copy is measured (Matt's call of 5 Dec: of duplicate recordings, the
    highest-quality one), or else one on the air, or else the first. Returns ({(set, file): kept} for every copy
    weighed, {(set, file): (title, date)} for each new copy kept: the title and date of the first source listed with a
    copy of it, or the date any copy has where that one has none). One that isn't an episode isn't weighed."""
    out, meta = {}, {}
    for name, cfg in more().get(key, {}).items():
        skip = {tuple(x) for x in cfg.get('skip', [])}
        rank = {i: n for n, i in enumerate(cfg['items'])}
        copies, aired = [], set()  # (set, file, seconds, on the air, keys, title, date)
        for x in cat['s']:
            if x['n'] == name:
                for e in x['e']:
                    q = (e.split('|') + [''] * 4)
                    if (x['i'], q[0]) not in NOT_THE_SERIES:
                        copies.append((x['i'], q[0], float(q[1]), True, copy_keys(q[2], q[2], cfg, name), q[2], q[3]))
                        aired.add((x['i'], q[0]))
        for i in cfg['items']:
            for fname, secs, raw, date in (data.get(i) or {}).get('episodes', []):
                t = episode_title(raw, fname, name)
                d = date or date_in(raw) or date_in(fname) or ''
                if (i, fname) not in aired and (i, fname) not in skip and t and not otr_eligible(fname, secs, t, d, False, cfg.get('minutes')):
                    copies.append((i, fname, secs, False, copy_keys(raw, t, cfg, name), t, d))
        group, owner = list(range(len(copies))), {}  # one episode: copies that share a name, by union and find
        for j, c in enumerate(copies):
            for k in c[4]:
                if k in owner:
                    group[_top(group, j)] = _top(group, owner[k])
                else:
                    owner[k] = j
        eps = defaultdict(list)
        for j in range(len(copies)):
            eps[_top(group, j)].append(copies[j])
        for cs in eps.values():
            q = [cleanness([meas.get((c[0], c[1]))], [c[2]]) for c in cs]
            if all(x is not None for x in q):
                best = max(range(len(cs)), key=lambda j: (q[j], cs[j][3], -j))
            else:
                best = next((j for j, c in enumerate(cs) if c[3]), 0)
            out.update({(c[0], c[1]): j == best for j, c in enumerate(cs)})
            if not cs[best][3]:
                first = min(cs, key=lambda c: (rank.get(c[0], len(rank)), c[1]))
                date = first[6] if len(first[6]) == 10 else next((c[6] for c in cs if len(c[6]) == 10), first[6] or cs[best][6])
                meta[(cs[best][0], cs[best][1])] = (first[5], date)
    return out, meta


def otr(screen):
    cand, data, names = load('candidates'), otr_data(), series_names()
    meas = {(x['id'], x['f']): x for x in read('catalog', 'measurements.json')['files']}
    report = []
    for key in STATIONS:
        cat = read('catalog', key + '.json')
        why = defaultdict(int)
        # The series it has more of: one copy of each episode (best_copies); a file not of its series out.
        # A series of more.json's is made again each time from its sources (its OTRR set too, where it has one), as
        # best_copies chooses them, so a second build makes the same catalog.
        cfgs = more().get(key, {})
        cat['s'] = [x for x in cat['s'] if x['n'] not in cfgs]
        keep, meta = best_copies(key, cat, data, meas)
        by = {s['i']: s for s in cat['s']}
        order = [s['i'] for s in cat['s']]
        # A broadcast once a series, whichever of its sets holds it (Suspense's own and its 1942 set, the two of
        # Philip Marlowe), the ones on the air counted first.
        dates, titles = defaultdict(set), defaultdict(set)
        for x in cat['s']:
            for e in x['e']:
                q = (e.split('|') + ['', '', '', ''])
                titles[x['n']].add(compact(q[2]))
                if len(q[3]) == 10:
                    dates[x['n']].add(q[3])
        for r in station_sets(cand, key, data):
            sid = r['set']
            if sid in NOT_PICKED or sid in RESERVED_SERIES or sid not in data:
                continue
            name = series_name(r, names)
            cfg = cfgs.get(name, {})
            have = by.get(sid, dict({'i': sid, 'n': name}, **({'b': cfg['block']} if cfg.get('block') else {}), e=[]))
            lines = list(have['e'])
            files = {e.split('|')[0] for e in lines}
            serial = sid in SERIAL_SETS
            for fname, secs, raw, date in sorted(data[sid]['episodes'], key=lambda e: (e[3] or '9999', e[0])):
                if fname in files:
                    continue
                if keep.get((sid, fname)) is False:
                    why['another copy, less clean'] += 1
                    continue
                if name in cfgs and not keep.get((sid, fname)):  # best_copies didn't weigh it: not an episode, or skipped
                    why['not an episode of its series' if (sid, fname) in {tuple(x) for x in cfgs[name].get('skip', [])} else 'not an episode'] += 1
                    continue
                if (sid, fname) in NOT_THE_SERIES:
                    why['not of its series'] += 1
                    continue
                t = TITLES.get((sid, episode_title(raw, fname, name)), episode_title(raw, fname, name))
                d = date or date_in(raw) or date_in(fname) or ''
                t, d = meta.get((sid, fname), (t, d))
                bad = 'untitled' if not t else otr_eligible(fname, secs, t, d, serial, cfg.get('minutes'))
                if not bad and not keep.get((sid, fname)) and ((len(d) == 10 and d in dates[name]) or (len(d) != 10 and compact(t) in titles[name])):
                    bad = 'a second copy'
                if bad:
                    why[bad] += 1
                    continue
                files.add(fname)
                titles[name].add(compact(t))
                if len(d) == 10:
                    dates[name].add(d)
                lines.append(f'{fname}|{round(secs)}|{t}|{d}')
            if not lines:
                continue
            have['e'] = sorted(lines, key=lambda e: ((e.split('|') + [''] * 4)[3] or '9999', e))
            if sid not in by:
                by[sid] = have
                order.append(sid)
        old = [i for i in order if i in {s['i'] for s in cat['s']}]
        new = sorted((i for i in order if i not in old), key=lambda i: -len(by[i]['e']))
        cat['s'] = [by[i] for i in old + new]
        dump_catalog(cat, 'catalog', key + '.json')
        hours = sum(int(e.split('|')[1]) for s in cat['s'] for e in s['e']) / 3600
        report.append(f"{key}: {len(cat['s'])} series, {sum(len(s['e']) for s in cat['s'])} episodes, {hours:.0f} hours "
                      f"(left out: {', '.join(f'{k} {v}' for k, v in sorted(why.items()))})")
    for line in report:
        print(line)


# ---- Story Hour ----------------------------------------------------------------------------------------------------
STORY_SKIP = {'Christmas'}  # candidates.py's families Story Hour's year doesn't take: the Christmas programming has those
# Writers of stories in caricature dialect are held for Matt to hear one before any goes on (his screening principles,
# candidates.py DIALECT). He heard Irvin S. Cobb's and Octavus Roy Cohen's and approved them (5 Dec 2026).
DIALECT_HEARD = re.compile(r'irvin s\. cobb|octavus roy cohen', re.I)
TRACK = re.compile(r'^\s*(\d{1,3})\b\s*[-–.:]?\s*(?=\D)')
NUMBER = {w: n + 1 for n, w in enumerate('one two three four five six seven eight nine ten eleven twelve thirteen fourteen '
                                          'fifteen sixteen seventeen eighteen nineteen twenty'.split())}
# A part by its number: "Part 2", "Chapter XIV", "Part Eleven", or a stave, as A Christmas Carol's are (Matt's report of
# 8 Dec 2026, of its parts on Christmas Eve: works in parts should play, and be named, whole in regular weeks too).
PART = re.compile(r'\b(?:part|chapter|stave)\s+(\d+|' + '|'.join(NUMBER) + r'|[ivxl]+)\b', re.I)


def roman(w):
    """A Roman numeral's value (to 89), or None for letters that aren't one."""
    if not w or not re.fullmatch(r'(xl|l?x{0,3})(ix|iv|v?i{0,3})', w):
        return None
    v = {'i': 1, 'v': 5, 'x': 10, 'l': 50}
    return sum(-v[a] if v[a] < v.get(b, 0) else v[a] for a, b in zip(w, w[1:] + ' ', strict=True))


def unmangle(t):
    """Text the Archive's metadata decoded as Latin-1 once or more ("CafÃÂ©", "GebrÃÂÃÂ¼der"), as it was ("Café",
    "Gebrüder"): undone a decoding at a time while that gives UTF-8. Text as it should be doesn't (an "é" alone
    isn't UTF-8), so it stays."""
    for _ in range(8):
        for enc in ('latin-1', 'cp1252'):
            try:
                u = t.encode(enc).decode('utf-8')
                break
            except (UnicodeEncodeError, UnicodeDecodeError):
                u = t
        if u == t:
            return t
        t = u
    return t


def story_titles(stories):
    """A collection's titles as Story Hour gives them: without the track numbers LibriVox's files lead with ("01 -
    Acid Bath"), where most of the collection's titles have them, so a story whose title is a number keeps it; without a
    reader's name after a dash; without the backslash an apostrophe sometimes has."""
    titles = [unmangle(t or '').replace("\\'", "'").strip() for t in stories]
    numbered = [TRACK.match(t) for t in titles]
    if sum(1 for m in numbered if m) >= 0.6 * len(titles):
        titles = [t[m.end():] if m else t for t, m in zip(titles, numbered, strict=True)]
    return [re.sub(r'\s*[-–]\s*read by\b.*$', '', t, flags=re.I).strip() for t in titles]


def story_part(title):
    """A story read in parts, one file a part, by its title: (the story's title without the part, the part's number,
    whether it says chapter), or None."""
    ms = list(PART.finditer(title))
    if not ms:
        return None
    m, w = ms[-1], ms[-1].group(1).lower()
    n = int(w) if w.isdigit() else NUMBER.get(w) or roman(w)
    base = re.sub(r'[\s,:;.\-–("“”]+$', '', title[:m.start()]).strip()
    return (base, n, m.group(0).lower().startswith('chapter')) if base and n else None


def story_name(rows):
    """A story read in parts by its own name, which the page gives the whole program, the part playing on the card
    (Matt's report of 8 Dec 2026: A Christmas Carol showed as its first part through all of it): the title its parts give
    without the part, the one most of them give or, of as many, the longest, so a typist's slip in one ("A Scap of
    Paper") gives way. What comes before the part loses its separators and a full stop ("It Could Be Anything. Part
    1"), not an initial's ("Portrait of W.H. Chapter 1"), and a quotation mark it leaves open."""
    names = []
    for r in rows:
        ms = list(PART.finditer(r[2])) if story_part(r[2]) else []
        if not ms:
            continue
        b = re.sub(r'(?<![A-Z])\.$', '', re.sub(r'[\s,:;\-–—(]+$', '', r[2][:ms[-1].start()])).strip()
        b = b.strip('"') if b.count('"') % 2 else b
        names.append(b.strip('“”') if b.count('“') != b.count('”') else b)
    return max(dict.fromkeys(names), key=lambda x: (names.count(x), len(x))) if names else ''


def same_story(a, b):
    """Whether two parts' titles name one story: the same, or but for a slip of the typist's ("A Scap of Paper")."""
    a, b = compact(a), compact(b)
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9


# A writer's life dates, as some of LibriVox's tags carry them: "Hans Christian Andersen (1805-1875)", "(1862 - 1924)",
# sometimes with their brackets escaped.
LIFE = re.compile(r'\s*\\?[(\[]\s*(?:c\.\s*)?\d{4}\s*[-–]\s*(?:c\.\s*)?\d{4}\s*\\?[)\]]')


# A file whose own tag names someone other than its story's writer, and the writer, as its title names them (Matt's
# calls of 12 Dec 2026): "Stiffner and Jim (Thirdly, Bill) by Henry Lawson" (LibriVox's Fairytales, Tall Stories & Scams
# 1908) was tagged "A Highland Seer"; "The Fiend by Alexander Afanasief" (Short Story Collection 81) "Raoul Lafagette";
# "Nourishment of the Soul by Chuang Tzu" (Short Story Collection 85) "Jin Changzu", and two of Anna Cora Mowatt's
# there "Unknown".
TAG_FIXES = {'cb021_15_various_64kb.mp3': 'Henry Lawson', 'ss081_06_various_64kb.mp3': 'Alexander Afanasief',
             'ss085_14_various_64kb.mp3': 'Chuang Tzu', 'ss085_01_various_64kb.mp3': 'Anna Cora Mowatt',
             'ss085_04_various_64kb.mp3': 'Anna Cora Mowatt'}


def credit_name(a):
    """A writer as Story Hour credits them, without the life dates a tag carries (Matt's ask of 8 Dec 2026: the dial's
    row gave "The Daisy By Hans Christian Andersen (Hans Christian Andersen (1805-1875))")."""
    return re.sub(r'\s+', ' ', LIFE.sub('', a or '')).strip()


def bare_title(t, a):
    """A story's title without its writer, where it ends by naming the one it's credited to ("A Fable by Mark Twain",
    "The Marching Morons Part 1 by Cyril M. Kornbluth", "The Eyes Have It Philip K Dick": the dial gave the writer
    twice, the credit after the title); after a "by", the same writer by surname, as readings.py keys them, or in full
    ("by Anonymous"), an editor or translator after them left out too ("It Snows by Enrico Castelnuovo, edited by Edith
    Wharton"); without one, the writer's whole name, of two words or more. A title that ends by naming someone
    else ("The Terror by Night", or a writer the credit doesn't give) keeps it."""
    import readings  # noqa: E402  (a writer by surname, as the Christmas readings are keyed)
    letters = lambda x: re.sub(r'[^a-z]', '', credit_name(x).lower())  # noqa: E731
    cut = lambda x: re.sub(r'[\s,;:\-–—]+$', '', x)  # noqa: E731
    m = re.match(r'^(.*\S)\s+by\s+(.+?)\s*$', re.sub(r',?\s+(?:edited|translated)\s+by\s+.*$', '', t, flags=re.I), re.I)
    if m:
        who = credit_name(m.group(2)).rstrip('.,;: ')
        same = letters(who) == letters(a) or (readings.author_key(a) and readings.author_key(who) == readings.author_key(a))
        return (cut(m.group(1)) or t) if same and letters(a) else t
    words = t.split()
    if len(a.split()) >= 2:
        for k in range(1, len(words)):
            if letters(' '.join(words[k:])) == letters(a):
                return cut(' '.join(words[:k])) or t
    return t


def titled_writer(t):
    """The writer a title names after its last "by", for a story whose file's tag names no one or "Various" and whose
    writer LibriVox's page doesn't give ("The Sick Physician by Dorothy Canfield (1879-1958)", "The Lost Duchess by
    Anonymous"): a name of two words or more, or Anonymous, its life dates off, an editor or translator after it left
    out ("It Snows by Enrico Castelnuovo, edited by Edith Wharton"). A title like "The Terror by Night" names no one."""
    m = re.match(r'^.*\S\s+by\s+(.+?)$', re.sub(r',?\s+(?:edited|translated)\s+by\s+.*$', '', t, flags=re.I), re.I)
    who = credit_name(m.group(1)).rstrip('.,;: ') if m else ''
    if who.lower() == 'anonymous':
        return 'Anonymous'
    return who if len(who.split()) >= 2 and who[:1].isupper() else ''


def story_units(stories, found=None):
    """A collection's stories as Story Hour plays them: ([(file, seconds, title, writer, the title and the writer as the
    collection gives them)], why it stays out or None), title and writer as Story Hour credits them (bare_title,
    credit_name; the writer LibriVox's catalog page gives a story the file's tag calls Various, found; the writer of a
    file whose tag names someone else, TAG_FIXES),
    each a story or a story read in parts, its parts in order, which plays as one program (src/engine.js). A story's
    parts are a run of the collection's files whose titles name parts 1, 2, ... of one story by one writer; a part
    without the rest stays out. A chapter on its own, with no other of its book in the collection, is read as a piece
    of its own ("Chapter 13 of Phantastes")."""
    titles = story_titles([x[2] for x in stories])
    tags = [credit_name(TAG_FIXES.get(x[0]) or unmangle(x[3] or '')) for x in stories]
    writers = [credit_name((found or {}).get(x[0]) or (titled_writer(t) if g in ('', 'Various') else g)) for x, t, g in zip(stories, titles, tags, strict=True)]
    writers = ['' if w == 'Various' else w for w in writers]  # one story isn't by "Various": no credit rather than that
    rows = [(x[0], x[1], bare_title(t, w), w, t, g) for x, t, w, g in zip(stories, titles, writers, tags, strict=True)]
    pts = [story_part(r[2]) for r in rows]
    out, i = [], 0
    while i < len(rows):
        pt = pts[i]
        if not pt:
            out.append(([rows[i]], None))
            i += 1
            continue
        j = i + 1
        while j < len(rows) and pts[j] and rows[j][5] == rows[i][5] and pts[j][1] == pt[1] + (j - i) and same_story(pts[j][0], pt[0]):
            j += 1
        kin = sum(1 for k, q in enumerate(pts) if q and k != i and rows[k][5] == rows[i][5] and same_story(q[0], pt[0]))
        if j - i > 1 and pt[1] == 1:
            w = next((r[3] for r in rows[i:j] if r[3]), '')  # a story's parts by one writer, as any of them is credited
            out.append(([(*r[:2], bare_title(r[4], w), w, *r[4:]) for r in rows[i:j]], None))
        elif j - i == 1 and pt[2] and not kin:
            out.append(([rows[i]], None))
        else:
            out.append((rows[i:j], 'a part without the rest'))
        i = j
    return out


def storytime(screen):
    """Story Hour's library (Matt's picks of 5 Dec 2026: every category): the stories of the survey's collections by
    candidates.py's families, the Christmas collections aside, as candidates.py takes them (5 to 55 minutes a file), with
    no word list (Matt's call, 5 Dec) and none by a writer of dialect stories he hasn't heard; none with a holiday in its
    title nor one the Christmas programming reads (kept for the season, as the radio stations' are); a story read in
    parts whole, or not at all. Then one
    reading of each story (its title and writer, keyed as readings.py keys the Christmas ones): Matt's call of 5 Dec, the
    highest-quality one, which is the cleanest by the measuring (catalog/measurements.json: its voice less its floor,
    6 dB off for a true peak of 0 dBFS or more, a story in parts by the mean of its parts), once every reading of it is
    measured; until then, every reading. The collections stand in order of their Archive item, each story's files in
    the collection's order, a story in parts marked n/of after its writer; the engine plays the week's crate of them
    (tools/ndlib.py story_crate)."""
    import readings  # noqa: E402  (one work's title and writer, as the Christmas readings are keyed)
    from candidates import DIALECT, family  # noqa: E402
    d, cur = load('storytime'), read('catalog', 'storytime.json')
    meas = {(x['id'], x['f']): x for x in read('catalog', 'measurements.json')['files']}
    xmas = {(readings.title_key(p[2]), readings.author_key(p[3] if len(p) > 3 and p[3] else x.get('a', ''))) for x in read('catalog', 'holiday.json')['storytime']['s']
            for p in (e.split('|') for e in x['e'])}  # the Christmas programming's stories, for the season
    cols = {i: c for i, c in d['collections'].items() if 'stories' in c}
    fp = os.path.join(HERE, 'storyauthors.json.gz')  # the writers of stories the files' tags call Various (8 Dec)
    found = json.load(gzip.open(fp, 'rt', encoding='utf-8'))['authors'] if os.path.exists(fp) else {}
    for s in cur['s']:  # one the survey doesn't have, as the catalog has it
        if s['i'] not in cols:
            cols[s['i']] = {'title': '', 'stories': [(*e.split('|')[:2], *e.split('|')[2:4], '') for e in s['e']]}
            cols[s['i']]['stories'] = [(f, float(sec), t, a, '') for f, sec, t, a, _ in cols[s['i']]['stories']]
    why, held = defaultdict(int), []
    units = []  # (item, rows, key)
    for i in sorted(cols):
        c = cols[i]
        if family(c['title']) in STORY_SKIP:
            continue
        for rows, out in story_units(c['stories'], found.get(i)):
            if out:
                why[out] += len(rows)
                continue
            # Kept out, kept for Christmas, held for Matt to hear and one of a story's readings, by its title and writer as
            # Story Hour credits them (bare_title; credit_name; the writer LibriVox gives one its file calls Various): Matt's
            # call of 8 Dec, from the week of 14 Dec, so two readings of a story are known as one whether or not a title
            # named its writer ("A Fable by Mark Twain", "A Fable"), and one by "Various" is known by its writer.
            t, a = story_part(rows[0][2])[0] if len(rows) > 1 else rows[0][2], rows[0][3]
            if not t:
                why['untitled'] += len(rows)
            elif not all(300 <= x[1] <= 3300 for x in rows):
                why['under 5 or over 55 minutes'] += len(rows)
            elif any(holiday_title(x[2]) for x in rows):
                why['a holiday in its title'] += len(rows)
            elif (readings.title_key(t), readings.author_key(a)) in xmas:
                why['in the Christmas programming'] += len(rows)
            elif DIALECT.search(a) and not DIALECT_HEARD.search(a):
                why['held for Matt to hear: a writer of dialect stories'] += len(rows)
                held.append(f'{t} ({a}): https://archive.org/details/{i}/{rows[0][0]}')
            else:
                units.append((i, rows, (readings.title_key(t), readings.author_key(a))))
    groups = defaultdict(list)
    for u in units:
        groups[u[2]].append(u)

    def clean(u):  # how clean a reading is, or None while any of its files is unmeasured
        ms = [meas.get((u[0], x[0])) or {} for x in u[1]]
        if not all(m.get('voice') is not None and m.get('floor') is not None for m in ms):
            return None
        d = sum(x[1] for x in u[1])
        return sum((m['voice'] - m['floor']) * x[1] for m, x in zip(ms, u[1], strict=True)) / d - (6 if any((m.get('TP') or -99) >= 0 for m in ms) else 0)

    keep, waiting = set(), 0
    for key, us in groups.items():
        if len(us) == 1 or not key[0]:
            keep.update(id(u) for u in us)
            continue
        q = [clean(u) for u in us]
        if any(x is None for x in q):
            keep.update(id(u) for u in us)
            waiting += 1
            continue
        best = max(range(len(us)), key=lambda j: (q[j], -j))
        keep.add(id(us[best]))
        why['another reading, less clean'] += sum(len(u[1]) for j, u in enumerate(us) if j != best)
    by = defaultdict(list)
    for u in units:
        if id(u) in keep:
            n, name = len(u[1]), story_name(u[1])
            by[u[0]] += [f'{f}|{round(sec)}|{t}|{a}' + (f'|{k + 1}/{n}|{name}' if n > 1 else '') for k, (f, sec, t, a, _, _) in enumerate(u[1])]
    # Each collection's genre, by its title (candidates.py's families), for the genre hours of the program blocks
    # (tools/blocks.py, from 4 Jan 2027): children's, ghost and horror, science fiction, mystery and detective; any other
    # collection is the general short stories, which play the rest of the day.
    genre = {"Children's": 'kids', 'Ghost and horror': 'horror', 'Science fiction': 'sf', 'Mystery and detective': 'mystery'}
    cur['s'] = [{'i': i, **({'g': genre[family(cols[i]['title'])]} if family(cols[i]['title']) in genre else {}), 'e': by[i]} for i in sorted(by)]
    pkeys = {(readings.title_key(p[2]), readings.author_key(p[3])) for x in read('catalog', 'holiday.json')['storytime'].get('p', []) for p in (e.split('|') for e in x['e'])}
    cur['p'], pwhy, pheld, pwait = story_poems(cur, meas, xmas | pkeys)
    cur['pk'] = children_poems(cur['p'])
    dump_catalog(cur, 'catalog', 'storytime.json')
    n = sum(len(x['e']) for x in cur['s'])
    print(f"storytime: {sum(1 for u in units if id(u) in keep)} stories ({n} files), "
          f"{round(sum(int(e.split('|')[1]) for x in cur['s'] for e in x['e']) / 3600)} hours in {len(cur['s'])} collections; "
          f"{waiting} stories with more than one reading still to measure (left out: " + ', '.join(f'{k} {v}' for k, v in sorted(why.items())) + ')')
    for h in held:
        print('  held:', h)
    print(f"storytime poems: {sum(len(x['e']) for x in cur['p'])} ({len(cur['pk'])} for children) in {len(cur['p'])} collections; {pwait} poems with more than one reading "
          f"still to measure (left out: " + ', '.join(f'{k} {v}' for k, v in sorted(pwhy.items())) + ')')
    for h in pheld:
        print('  held:', h)


# Story Hour's poems (Matt's call of 6 Dec 2026, "more poems"): they fill the minutes between its stories, some 29 hours
# of its week, and it had 45, each played about 21 times a week. They come from LibriVox's Short Poetry Collections
# (survey.py poems), the two it had first, then the most downloaded, a collection at a time, until the pool has POEMS
# poems: about 945 plays a week over 600, each about one and a half times a week; then the children's poems those
# collections don't have, from the rest (CHILDREN_POEMS, Matt's picks of 8 Dec). A poem is a file of 20 seconds to 5
# minutes (under that a fragment or a note; over it, a poem too long for the minutes it fills), none with a holiday in its
# title nor one the Christmas programming reads or keeps for it (POEMS_CHRISTMAS), none by a writer of dialect pieces
# Matt hasn't heard, none held for his call (POEMS_HELD); one reading of each poem, the cleanest by the measuring as
# Story Hour's stories are chosen, once every reading of it is measured (until then every reading). The catalog's own
# lines stand for the files it has: the Archive's tags cut some titles short ("A Child" for Robert Graves's "A Child's
# Nightmare").
POEMS = 600
FIRST_POEMS = ('short_poetry_001_librivox', 'shortpoetry_002_librivox')  # the two collections Story Hour's 45 came from
POEMS_HELD = {}  # (item, file): why, until Matt's call
# Kept out of the year's pool for a holiday's own programming, if there is some (Matt's call of 6 Dec 2026): Spenser's
# "Easter", for Easter 2027, as the Gramophone's Easter Fantasia is kept (research/gramophone/held.json).
POEMS_LATER = {('spc190_1904_librivox', 'spc190_easter_lcw_64kb.mp3'): 'Easter programming'}
# Matt's calls of 6 Dec 2026 on what was held: Gunga Din cleared; the hymns, prayers and spirituals reserved for
# Christmas, in this year's Christmas programming; and there too the Christmas poems the year's pool leaves out, those
# whose titles say so (by holiday_title) and those whose don't. The Christmas programming takes each (christmas_poems)
# unless it reads that poem already: Christmas Bells, The Oxen and 'Twas the Night Before Christmas it does.
POEMS_CHRISTMAS = {
    ('shortpoetry_024_librivox', 'amazinggrace_newton_law_64kb.mp3'),  # Amazing Grace (John Newton)
    ('short_poetry_009_librivox', 'lords_prayer_64kb.mp3'),  # The Lord's Prayer
    ('shortpoetry_012_librivox', 'godownmoses_trad_lw_64kb.mp3'),  # Go Down, Moses
    ('shortpoetry_021_librivox', 'o_lord_thy_wing_outspread_blew_klm_64kb.mp3'),  # O Lord, Thy Wing Outspread (William John Blew)
    ('shortpoetry_019_librivox', 'lost_sheep_clephane_ehl_64kb.mp3'),  # The Lost Sheep (Elizabeth Cecilia Clephane)
    ('spc165_1703_librivox', 'spc165_hymn_h43_64kb.mp3'),  # A Hymn (G. K. Chesterton)
    ('spc190_1904_librivox', 'spc190_hymns_apc_64kb.mp3'),  # Hymns and Anthems Sung at Wellesley College (Caroline Hazard)
    ('spc_187_1812_librivox', 'spc187_fountainofsiloam_da_64kb.mp3'),  # Fountain of Siloam (Robert Murray M'Cheyne)
    ('shortpoetry_019_librivox', 'oxen_hardy_dda_64kb.mp3'),  # The Oxen (Thomas Hardy)
    ('spc_187_1812_librivox', 'spc187_babushka_lcw_64kb.mp3'),  # Babushka (Edith M. Thomas)
    ('short_poetry_001_librivox', 'christmas_bells_longfellow_pmk_64kb.mp3'),  # Christmas Bells (Longfellow)
    ('shortpoetry_019_librivox', 'twas_the_night_moore_rtf_64kb.mp3'),  # 'Twas the Night Before Christmas (Clement C. Moore)
    ('spc168_1706_librivox', 'spc168_christmascarol1862_cpb_64kb.mp3'),  # A Christmas Carol for 1862 (George MacDonald)
    ('spc_187_1812_librivox', 'spc187_firstchristmasapart_lcw_64kb.mp3'),  # The First Christmas Apart (Elizabeth Stuart Phelps)
}
# Story Hour's children's hour (its nights of children's stories, from the week of 4 Jan 2027) plays only children's
# poems between its stories (Matt, 7 Dec 2026). They are Matt's picks of 8 Dec from the children's poems among the
# survey's collections: poems from their poets' books for children, and some not strictly for children whose style or
# subject still fits them (his call), by poet and title, each title as the poem's card shows it. A poem is one by its
# title and its poet's surname, as the pool keys them (research/christmas/readings.py), so a title's spellings and
# punctuation are the same poem. Those the pool's collections don't have come from the rest of the survey's, every
# reading of each, and the measuring keeps the cleanest (story_poems). The catalog lists them as pk (item/file);
# src/engine.js fills the hour from them alone. Left out by his call, among others: Eugene Field's "Little Boy Blue", of
# a child's death, and John B. Tabb's devotional "The Lamb Child", which the Christmas programming reads.
CHILDREN_POEMS = {
    'William Allingham': {'The Bubble', 'The Fairies'},
    'Hilaire Belloc': {'Algernon', 'Charles Augustus Fortescue', 'Franklin Hyde', 'George', 'Godolphin Horne', 'Henry King', 'Hildebrand', 'Jim',
                       'Lord Lundy', 'Lord Lundy II', 'Matilda, Who Told Lies, and Was Burned to Death', 'On the Gift of a Book to a Child',
                       'Rebecca', 'The Elephant', 'The Frog', 'The Hippopotamus', 'The Microbe', 'The Scorpion', 'The Whale', 'The Yak'},
    'William Blake': {'The Lamb'},
    'Gelett Burgess': {"Limerick (I'd rather have habits than clothes)", 'The Purple Cow'},
    'Lewis Carroll': {'A Boat Beneath a Sunny Sky', 'A-Sitting on a Gate', 'Beautiful Soup', 'Brother and Sister', 'Father William',
                      'How Doth the Little Crocodile', 'Jabberwocky', 'Prologue to Alice', 'Rules and Regulations', 'The Lobster-Quadrille',
                      "The Mad Gardener's Song", "The Pig's Tale", 'The Walrus and the Carpenter', "The White Rabbit's Verses"},
    'Phoebe Cary': {"They Didn't Think"},
    'Hilda Conkling': {'About My Dreams', 'Chickadee', 'For You Mother', 'Peacock Feathers', 'Snowflake Song'},
    'Walter de la Mare': {'Bunches of Grapes', 'Miss T.', 'Silver', 'Some One', 'The Buckle', 'The Horseman', 'Tired Tim', 'Up and Down'},
    'Mary Mapes Dodge': {'The Merry Wind'},
    'Eugene Field': {'Dutch Lullaby', 'In the Firelight', 'Norse Lullaby', "Seein' Things", 'The Awful Bugaboo', 'The Duel', 'The Little Peach',
                     'The Night Wind', 'The Sugar-Plum Tree', 'When I Was a Boy'},
    'Eliza Lee Follen': {'Kitty in the Basket', 'The Moon'},
    'Rose Fyleman': {'Fairies', 'The Fairy Ball'},
    'Sarah Josepha Hale': {"Mary's Lamb"},
    'Oliver Herford': {'The Dog', "The Fairies' Concert"},
    'Mary Howitt': {'The Spider and the Fly'},
    'Charles Kingsley': {'The Lost Doll', 'Young and Old'},
    'Rudyard Kipling': {"A Smuggler's Song", 'A Truthful Song', 'I Keep Six Honest Serving Men', 'If', 'The Dane-Geld', 'The Glory of the Garden',
                        'The Law of the Jungle', 'The Reeds of Runnymede', "The Runes on Weland's Sword", 'The Way through the Woods'},
    'Edward Lear': {'How Pleasant to Know Mr Lear', 'Incidents in the Life of My Uncle Arly', 'The Broom, the Shovel, the Poker, and the Tongs',
                    'The Courtship of the Yonghy-Bonghy-Bò', 'The Daddy Long-Legs and the Fly', 'The Duck and the Kangaroo', 'The Jumblies',
                    'The New Vestments', 'The Nutcrackers and the Sugar-Tongs', 'The Owl and the Pussycat', 'The Pobble Who Has No Toes',
                    "The Quangle Wangle's Hat", 'The Table and the Chair', 'The Two Old Bachelors', 'Twenty-Six Nonsense Rhymes and Pictures'},
    'Henry Wadsworth Longfellow': {"The Children's Hour"},
    'George MacDonald': {'A Birthday-Wish', 'The Baby', 'The Wind and the Moon'},
    'A. A. Milne': {'Bad Sir Brian Botany', 'Buttercup Days', 'Lines and Squares', 'Pinkle Purr', 'Sneezles', 'The End', 'Vespers',
                    'Wind on the Hill'},
    'Emilie Poulsson': {'At the Pond', 'To Sleep'},
    'William Brighty Rands': {'Topsy-Turvy World'},
    'Laura E. Richards': {'Bird Song', 'The Owl, the Eel, and the Warming-Pan'},
    'James Whitcomb Riley': {'Little Orphant Annie', 'The Raggedy Man'},
    'Christina Rossetti': {'The Wind', 'Who Has Seen the Wind?'},
    'Robert Louis Stevenson': {'A Good Play', 'A Thought', 'At the Sea-side', 'Autumn Fires', 'Bed in Summer', 'Escape at Bedtime', 'Foreign Lands',
                               'From a Railway Carriage', 'My Shadow', 'Pirate Story', 'Rain', 'Shadow March', 'Singing', 'Summer Sun', 'The Cow',
                               'The Hayloft', 'The Land of Counterpane', 'The Land of Nod', 'The Swing', 'The Unseen Playmate', 'The Wind',
                               'To Alison Cunningham', 'Where Go the Boats', 'Whole Duty of Children', 'Windy Nights', 'Winter-time',
                               'Young Night Thought'},
    'John B. Tabb': {'Fascination'},
    'Ann Taylor': {'The Cow'},
    'Jane Taylor': {'Learning to Go Alone', 'Morning', 'The Violet'},
    'Celia Thaxter': {'Little Gustava'},
    'Traditional': {'Thomas Rymer and Queen of Elfland'},
    'Isaac Watts': {'Against Quarreling and Fighting', 'How Doth the Little Busy Bee', 'The Sluggard'},
    'Carolyn Wells': {'A Day Dream', 'An Alice Alphabet', 'How to Know the Wild Animals', 'The Butter Betty Bought', 'The Tutor',
                      'Wild Animals I Have Met'},
}
# Other titles some of their readings go by, a poem's first line or a spelling: each reading is that poem's, under its
# title above.
CHILDREN_TITLES = {
    'Hilaire Belloc': {'George, Who Played with a Dangerous Toy': 'George', 'Rebecca, Who Slammed Doors for Fun and Perished Miserably': 'Rebecca'},
    'Lewis Carroll': {'You are old, father William': 'Father William', 'How doth the little': 'How Doth the Little Crocodile',
                      'The Whiting and the Snail': 'The Lobster-Quadrille'},
    'Eugene Field': {'Dutch Lullabye': 'Dutch Lullaby', 'The Sugar Plum Tree': 'The Sugar-Plum Tree'},
    'Edward Lear': {'The Broom and the Shovel, the Poker and Tongs': 'The Broom, the Shovel, the Poker, and the Tongs',
                    'The Coutship of the Yonghy Bonghy Bo': 'The Courtship of the Yonghy-Bonghy-Bò'},
    'Isaac Watts': {'Against Idleness and Mischief': 'How Doth the Little Busy Bee'},
}


def children_keys():
    """{(title key, poet key): title}: each children's poem (CHILDREN_POEMS) and the other titles its readings go by
    (CHILDREN_TITLES), as the pool keys a poem."""
    from readings import author_key, title_key  # noqa: E402  (research/christmas)
    keys = {}
    for a, titles in CHILDREN_POEMS.items():
        for t in titles:
            k = (title_key(t), author_key(a))
            assert k not in keys, f'two children\'s poems are one by the pool\'s key: {t} and {keys[k]}'
            keys[k] = t
    for a, other in CHILDREN_TITLES.items():
        for o, t in other.items():
            assert t in CHILDREN_POEMS[a], f'{o}: {t} is not one of {a}\'s children\'s poems'
            keys[(title_key(o), author_key(a))] = t
    return keys


def children_poems(p):
    """Story Hour's children's poems (CHILDREN_POEMS) among its poems p, as item/file."""
    from readings import author_key, title_key  # noqa: E402  (research/christmas)
    kids = children_keys()
    return sorted(f"{c['i']}/{f}" for c in p for f, _sec, t, a in (e.split('|')[:4] for e in c['e']) if (title_key(t), author_key(a)) in kids)


# The Archive's tags have some titles and names wrong or cut short, and a poem's card shows them: put right here
POEM_TITLES = {'What Soft Cerubic Creatures': 'What Soft Cherubic Creatures', 'Fame is a Food That Dead Mean Eat': 'Fame Is a Food That Dead Men Eat',
               'The Rollicking Mastadon': 'The Rollicking Mastodon', 'Waking from Drunkeness on a Spring Day': 'Waking from Drunkenness on a Spring Day',
               'Richard Corey': 'Richard Cory', 'Dulce et Decorum': 'Dulce et Decorum Est', 'Thou Art not Lovelier than Lilacs No': 'Thou Art Not Lovelier Than Lilacs — No',
               'The Tiger': 'The Tyger', 'Sonnet 018': 'Sonnet 18', 'Parable of the Old Men and the': 'The Parable of the Old Man and the Young',
               'Parable of the Old Men and the Young': 'The Parable of the Old Man and the Young', 'Thy Fingers Make Early Flowers': 'Thy Fingers Make Early Flowers Of',
               'Clancy of the overflow': 'Clancy of the Overflow'}
POETS = {'Austiin Dobson': 'Austin Dobson', 'Emily Brontk': 'Emily Brontë', 'Hillaire Belloc': 'Hilaire Belloc', 'Edna St. Millay': 'Edna St. Vincent Millay',
         'E. Millay': 'Edna St. Vincent Millay', 'Henry Davis Thoreau': 'Henry David Thoreau', 'Walter de la Mere': 'Walter de la Mare', 'Walter De la Mare': 'Walter de la Mare',
         'Edward Arlington Robinson': 'Edwin Arlington Robinson', 'DH Lawrence': 'D. H. Lawrence', 'William Yeats': 'William Butler Yeats', 'e.e. cummings': 'E. E. Cummings',
         'Alfred Tennyson': 'Alfred, Lord Tennyson', 'Alfred Lord Tennyson': 'Alfred, Lord Tennyson', 'Charlotte Perkins S. Gilman': 'Charlotte Perkins Gilman',
         'Andrew Barton Banjo Paterson': 'A. B. "Banjo" Paterson', "A. B. 'Banjo' Paterson": 'A. B. "Banjo" Paterson', 'Oliver Wendell Holmes, Sr.': 'Oliver Wendell Holmes',
         'James Henry Leigh Hunt': 'Leigh Hunt', 'Ernest L. Thayer': 'Ernest Lawrence Thayer', 'Edgar Guest': 'Edgar A. Guest', 'Benjamin King': 'Ben King',
         'James Newton': 'John Newton', 'Mathew 6:9-13 KJV': 'The Bible (Matthew 6:9–13, King James Version)'}


def poet(a):
    """A poet as a line gives them: without the years some tags add ("Robert Frost (1874-1963)"), and as POETS puts
    them right."""
    a = re.sub(r'\s*\(\s*(?:c\.\s*)?\d{3,4}\s*[-–]\s*(?:\d{2,4})?\s*\)\s*$', '', unmangle(a or '').replace("\\'", "'")).strip()
    return POETS.get(a, a)


def story_poems(cur, meas, xmas):
    """Story Hour's poems: [{'i', 'e'}] as the catalog keeps them, why the rest stay out, those held for Matt, and how
    many poems wait for their readings to be measured. The children's poems (CHILDREN_POEMS) the collections taken don't
    have come from the rest of the survey's, every reading of each; one the taken collections have keeps its reading."""
    import readings  # noqa: E402
    from candidates import DIALECT  # noqa: E402
    cols = {i: c for i, c in load('poems')['collections'].items() if 'poems' in c}
    have = {(c['i'], e.split('|')[0]): e for c in cur.get('p', []) for e in c['e']}
    order = list(FIRST_POEMS) + [i for i, _c in sorted(cols.items(), key=lambda kv: (-(kv[1]['downloads'] or 0), kv[0])) if i not in FIRST_POEMS]
    kids = children_keys()
    units, seen, why, held = [], set(), defaultdict(int), []

    def poems(i):  # a collection's poems, (file, seconds, title, poet, key), its catalog lines standing for the files it has
        for (f, sec, _t, a, _al), t in zip(cols[i]['poems'], story_titles([x[2] for x in cols[i]['poems']]), strict=True):
            if (i, f) in have:
                f, sec, t, a = have[(i, f)].split('|')[:4]
                sec = float(sec)
            t, a = POEM_TITLES.get(t, t), poet(a)
            key = (readings.title_key(t), readings.author_key(a))
            if key in kids:  # a children's poem, under the title the list gives it
                t = kids[key]
                key = (readings.title_key(t), key[1])
            yield f, sec, t, a, key

    def take(i, f, sec, t, a, key):
        if not t:
            why['untitled'] += 1
        elif not 20 <= sec < 300:
            why['under 20 seconds, or 5 minutes or more'] += 1
        elif (i, f) in POEMS_LATER:
            why['kept for ' + POEMS_LATER[(i, f)]] += 1
        elif holiday_title(t):
            why['a holiday in its title'] += 1
        elif key in xmas:
            why['in the Christmas programming'] += 1
        elif (i, f) in POEMS_CHRISTMAS:
            why['kept for Christmas'] += 1
        elif DIALECT.search(a) and not DIALECT_HEARD.search(a):
            why['held for Matt to hear: a writer of dialect pieces'] += 1
            held.append(f'{t} ({a}): https://archive.org/details/{i}/{f}')
        elif (i, f) in POEMS_HELD:
            why['held for Matt: ' + POEMS_HELD[(i, f)]] += 1
            held.append(f'{t} ({a}): https://archive.org/details/{i}/{f}')
        else:
            units.append((i, f, sec, t, a, key))
            seen.add(key)

    taken = set()
    for i in order:
        if i not in cols or len(seen) >= POEMS:
            continue
        taken.add(i)
        for f, sec, t, a, key in poems(i):
            take(i, f, sec, t, a, key)
    pooled = set(seen)
    for i in order:  # the children's poems the collections taken don't have (Matt's picks of 8 Dec 2026): every reading
        if i in cols and i not in taken:
            for f, sec, t, a, key in poems(i):
                if key in kids and key not in pooled:
                    take(i, f, sec, t, a, key)

    def clean(u):  # how clean a reading is, as the stories' are, or None while it is unmeasured
        m = meas.get((u[0], u[1])) or {}
        if m.get('voice') is None or m.get('floor') is None:
            return None
        return m['voice'] - m['floor'] - (6 if (m.get('TP') or -99) >= 0 else 0)

    groups = defaultdict(list)
    for u in units:
        groups[u[5]].append(u)
    keep, waiting = [], 0
    for key, us in groups.items():
        q = [clean(u) for u in us]
        if len(us) == 1 or not key[0]:
            keep += us
        elif any(x is None for x in q):
            keep += us
            waiting += 1
        else:
            keep.append(us[max(range(len(us)), key=lambda j: (q[j], -j))])
            why['another reading, less clean'] += len(us) - 1
    by = defaultdict(list)
    for i, f, sec, t, a, _key in keep:
        by[i].append((f, f'{f}|{round(sec)}|{t}|{a}'))
    return [{'i': i, 'e': [line for _f, line in sorted(by[i])]} for i in sorted(by)], why, held, waiting


PARTS = {'christmas': christmas, 'gramophone': gramophone, 'freeform': freeform, 'tapers': tapers, 'nocturne': nocturne, 'otr': otr,
         'storytime': storytime}
SCREENED = {'gramophone', 'freeform', 'tapers'}  # the parts with a word list; the radio stations and Story Hour have none

if __name__ == '__main__':
    args = sys.argv[1:]
    asked = [a for a in args if a != '--no-screen']
    if not asked or any(a not in PARTS for a in asked):
        sys.exit(f'name one or more of: {" ".join(PARTS)} (and --no-screen to build from the held lists alone)')
    screened = SCREENED.intersection(asked)
    use_list = bool(screened) and '--no-screen' not in args
    if use_list and not os.path.exists(LIST):
        sys.exit(f'no word list at {LIST} (set ND_LIBRARY_SCREEN), or run with --no-screen to build from the held lists alone')
    screen = Screen(use_list)
    for a in asked:
        PARTS[a](screen)
    screen.save()
    if use_list:
        print(f'screened ({" ".join(sorted(screened))}): every title checked against the private list; {len(screen.new)} newly held')
        for h in screen.new:
            print('  held:', h)
    elif screened:
        print('NOT SCREENED (--no-screen): titles new to the survey were not checked; the held lists alone kept titles out')
