#!/usr/bin/env python3
"""Library build: Matt's picks of 5 Dec 2026 (the doc "Bigger libraries for the original ten stations") made into
catalogs, from the survey's data beside this script.

    python3 research/library/build.py christmas [--no-screen]

  christmas   The Christmas programming's additions: research/christmas/added.json, which details.py puts after
              picks.json's (curate.py's, from the Christmas survey), and catalog/holiday.json made again with them:
              - Old-time radio: every Christmas and New Year's episode of the series Matt picked, by the Christmas
                curation's rules (curate.py's kind_of: a Christmas word in the title, a word that only may be
                Christmas or a winter word for a December broadcast; five minutes to an hour; a title that names a
                story once a station, one that names only the season once a series; picks.json's counted first).
                Ranger Bill's are among them: Matt reserved that series for Christmas or blocks of its own. The Jack
                Benny seasons before 1945 wait for his listen. A title comes from the file where the survey's is
                empty, only the series' name or still dated.
              - Story Hour: the two Christmas collections the Christmas survey didn't have (LibriVox's of 2019 and
                2025), by curate.py's rules (stories of 6 1/2 to 60 minutes, poems under 5), a story or poem the
                programming has in another reading left out, unless its title names only the season.
Every title goes through the private word list (~/screen/gramophone.txt, or ND_LIBRARY_SCREEN); what it holds stays
out, recorded in held.json by identifier, and is listed blotted. CI, which has no list, runs it with --no-screen
(tools/test_builders.py): held.json alone keeps titles out, and the output must come out as committed.
"""
import gzip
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
DATE = re.compile(r'(?<!\d)\(?(?:(?:19)?\d\d[-.]\d\d[-.]\d\d|\d[\dx]-[\dx]{2}-[\dx]{2}|xx-xx-xx|[3-6]\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01]))\)?(?!\d)', re.I)
# What follows an air date before the title: an episode number or a code ("(108)", "ep028", "#011", "-003-", "[CandF] -").
EPNO = re.compile(r'^(?:\(\s*\d{1,4}\s*\)|ep\.?\s*\d+|#\s*\d+|-\d{1,4}-|\d{1,4}(?=\s|[A-Z])|\[[^\]]*\])\s*[-:]?\s*', re.I)
# Words a Christmas title shares with other series' Christmas shows: two series' "Christmas Show"s are two shows.
GENERIC = set('christmas xmas new year years eve show program programme party parties shopping present presents gift gifts '
              'bonus day special story tree broadcast annual holiday santa claus the a an s at of for on in and with to is'.split())


def load(name):
    with gzip.open(os.path.join(HERE, name + '.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return json.load(f)


def write(obj, *path):
    with open(os.path.join(ROOT, *path), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def series_names():
    """Each set's name: the station catalogs' own, then the doc's (NAMES); series_name() falls back on the set's."""
    names = dict(NAMES)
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
    def tidy(t):
        t = re.sub(r'\.mp3$', '', t, flags=re.I).replace('_', ' ')
        t = re.sub(r'\s*[\(\[][^\)\]]*\d\d-\d\d-\d\d[^\)\]]*[\)\]]', '', t)  # a note with a date in it
        t = re.sub(r'\s+', ' ', t)
        m = DATE.search(t)
        if m:
            after = t[m.end():].strip(' -_')
            while True:
                stripped = EPNO.sub('', after, count=1).strip(' -_')
                if stripped == after:
                    break
                after = stripped
            t = after or re.sub(r'^[A-Z]{2,5}\s*-\s*(\[[^\]]*\]\s*-\s*)?', '', t[:m.start()]).strip(' -_')
        t = clean(t)  # curate.py's: Suspense's file notes and the like
        t = re.sub(r'\s+(aka|a\.k\.a\.)\s.*$', '', t, flags=re.I)
        t = re.sub(r'\s+(AFRS|AFRTS)\b.*$', '', t)
        t = re.sub(r'^TCOT\b', 'The Case of the', t)
        if ' ' not in t and re.search(r'[a-z][A-Z]', t):
            t = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', t)  # "TheGreenHillsOfEarth"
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


HELD_NOTE = ('Titles the library build (build.py) holds off the stations for what they say, found by the private word list '
             "the Gramophone's screen uses: item or set, and file. A title Matt has heard and wants on the air goes under "
             '"cleared", by the same identifier, with his reason; then nothing holds it.')


def christmas_episodes(screen, picks):
    """Each station's Christmas and New Year's episodes beyond picks.json's, a station's series in the survey's order."""
    cand, otr, names = load('candidates'), load('otr'), series_names()
    out = {}
    for key in STATIONS:
        have = picks['otr'].get(key, [])
        told = {k for k in (title_key(e.split('|')[2]) for s in have for e in s['e']) if distinctive(k)}  # a station's
        mine = {(s['i'], title_key(e.split('|')[2])) for s in have for e in s['e']}  # a series' own
        dates = {(s['i'], e.split('|')[3]) for s in have for e in s['e'] if e.split('|')[3]}
        files = {(s['i'], e.split('|')[0]) for s in have for e in s['e']}
        for r in cand['otr'][key]:
            if r['set'] in NOT_PICKED or re.match(r'OTRR_Jack_Benny_Singles_19(3\d|4[0-4])', r['set']):
                continue
            name, new = series_name(r, names), []
            for fname, secs, raw, date in sorted(otr['sets'][r['set']]['episodes'], key=lambda e: (e[3] or '9999', e[0])):
                t = episode_title(raw, fname, name)
                t = TITLES.get((r['set'], t), t)
                d = date or date_in(raw) or date_in(fname) or ''
                if not t or NOT_EPISODE.search(f'{raw} {fname} {t}') or not 300 <= secs <= 3700 or (r['set'], fname) in files:
                    continue
                kind, k = kind_of(t, d), title_key(t)
                if not kind or (r['set'], k) in mine or k in told or (d and (r['set'], d) in dates):
                    continue
                if screen.holds(f"{r['set']}|{fname}", t, f'{name}, {d or "undated"}'):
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
            if screen.holds(f'{book}|{fname}', t, c['title']):
                continue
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


def christmas(screen):
    picks = read('research', 'christmas', 'picks.json')
    added = {'note': ("Matt's picks of 5 Dec added to the Christmas programming, from the library survey "
                      '(research/library/build.py christmas); details.py puts them after picks.json\'s.'),
             'otr': christmas_episodes(screen, picks), 'storytime': christmas_readings(screen, picks)}
    write(added, 'research', 'christmas', 'added.json')
    H = programs(read('catalog', 'holiday.json'), picks, added)
    order = ['from', 'to', 'note', *STATIONS, 'storytime', 'gramophone', 'tapers', 'jukebox']
    write({k: H[k] for k in order if k in H} | {k: v for k, v in H.items() if k not in order}, 'catalog', 'holiday.json')
    n = sum(len(s['e']) for v in added['otr'].values() for s in v)
    print(f"Christmas: {n} old-time radio episodes, {sum(len(x['stories']) for x in added['storytime'])} stories and "
          f"{sum(len(x['poems']) for x in added['storytime'])} poems beyond picks.json's")


PARTS = {'christmas': christmas}

if __name__ == '__main__':
    args = sys.argv[1:]
    use_list = '--no-screen' not in args
    asked = [a for a in args if a != '--no-screen']
    if not asked or any(a not in PARTS for a in asked):
        sys.exit(f'name one or more of: {" ".join(PARTS)} (and --no-screen to build from held.json alone)')
    if use_list and not os.path.exists(LIST):
        sys.exit(f'no word list at {LIST} (set ND_LIBRARY_SCREEN), or run with --no-screen to build from held.json alone')
    screen = Screen(use_list)
    for a in asked:
        PARTS[a](screen)
    screen.save()
    if use_list:
        print(f'screened: every title checked against the private list; {len(screen.new)} newly held')
        for h in screen.new:
            print('  held:', h)
    else:
        print('NOT SCREENED (--no-screen): titles new to the survey were not checked; held.json alone kept titles out')
