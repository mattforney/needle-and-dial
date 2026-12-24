# SPDX-License-Identifier: MPL-2.0
"""Tests for the code that decides what airs (audit T1, 2 Dec 2026): python3 tools/test_builders.py

1. Each catalog builder, run in a scratch folder from its committed inputs, makes its committed output again, byte for
   byte: 6925's library, the Jukebox's, Mission Control's catalog, the Christmas picks and the library build's (Matt's
   picks of 5 Dec: the Christmas programming's additions and the programming made again with them; the Gramophone's,
   Free Form's, the Taper's Section's and Nocturne's additions, the last two stations' second round among them; the
   old-time radio stations' and Story Hour's whole libraries). A change to a builder's
   parsing or rules then shows in this test until its catalog is built again and committed, so every change to what
   airs is a change someone reviews. The builders screened with a private list run without it (--no-screen), from
   the holds they recorded (held.json), as CI has no list.
2. 6925's name parser (research/numbers/airchecks.py) reads real recording names as a listener would
   (tools/fixtures/aircheck-names.json, read by hand).
3. 6925's rules hold in its catalog: shortwave only (2.3 to 30 MHz), so none of the medium-wave and FM pirates, the
   licensed college station or the AM and FM airchecks found among its sources on 1 and 2 Dec.
4. 6925's stations go by one name each (audit T2): every spelling in research/numbers/stations.json has become its
   station's name, and no two names come within a letter or two of each other, alike once case, spaces and
   punctuation are set aside, with or without the words radio, shortwave, the, station, international and pirate;
   nor is a name another's plus a date, time, decade, mode or test ("Kracker021007", "WMPR AM - 00's"). A pair
   listed there as distinct passes. A new spelling of a known station fails here until it goes in the table.
5. No show is in 6925's catalog twice (3 Dec): one file in two collections, a cleaned copy beside its original, or two
   listeners' recordings of one broadcast (research/numbers/airchecks.same_show).
6. No title or name in any catalog has a character its source lost (4 Dec, audit T6): a U+FFFD, text decoded twice, or a
   "?" between two letters (audit T14).
7. Of a series' copies of one episode, the radio build keeps the cleanest (5 Dec).
8. Every side of the Gramophone's catalog has been measured (6 Dec), every year's and its Sunday hour's: the measuring
   that goes by what plays now (its catalog library) would leave a year's records unmeasured until they air, as it
   would have 1926's, so records added to its catalog wait for the measuring's gramophone library before they merge.
"""
import collections
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'research' / 'numbers'))
from airchecks import parse, same_show  # noqa: E402

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL', what)


# 1. Rebuilds: the builder, its arguments, what it reads (copied as they are), what it writes (each must come out as
# committed). Outputs are removed from the scratch copy first, so a builder that stops writing one fails here.
OTR = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')
BUILDS = [
    ('research/numbers/curate.py', ['--no-screen'], ['research/numbers', 'catalog/measurements.json', 'src/stations.json'],
     ['catalog/numbers.json', 'research/numbers/held.json', 'research/numbers/curate.md']),
    ('research/jukebox/catalog.py', ['--no-screen'], ['research/jukebox', 'catalog/measurements.json', 'src/stations.json'],
     ['catalog/jukebox.json', 'research/jukebox/held.json', 'research/jukebox/left-out.json']),
    ('research/mission/make_catalog.py', [], ['research/mission'], ['catalog/mission.json']),
    ('research/christmas/curate.py', [], ['research/christmas'], ['research/christmas/picks.json']),
    # Matt's picks of 5 Dec added to the Christmas programming, from the library survey's data (research/library).
    ('research/library/build.py', ['christmas'],
     ['research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/holiday.json',
      *[f'catalog/{k}.json' for k in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')]],
     ['research/christmas/added.json', 'catalog/holiday.json']),
    # Matt's music picks of 5 Dec: the Gramophone's records (and its holds), Free Form's albums (both rounds), the Taper's
    # Section's concerts and Nocturne's Chopin and second-round works, each added to its catalog as it stands, and
    # Nocturne's works of the season in the Christmas programming.
    ('research/library/build.py', ['gramophone', 'freeform', 'tapers', 'nocturne', '--no-screen'],
     ['research/library', 'research/christmas', 'research/gramophone', 'research/archive.py', 'tools/screen.py', 'catalog/holiday.json',
      *[f'catalog/{k}.json' for k in ('gramophone', 'freeform', 'tapers', 'nocturne', 'whodunit', 'midnight', 'rocket', 'saddle', 'laugh')]],
     ['catalog/gramophone.json', 'research/gramophone/held.json', 'catalog/freeform.json', 'catalog/tapers.json', 'catalog/nocturne.json',
      'catalog/holiday.json']),
    # And every episode of the old-time radio series Matt picked, each added to its station's catalog as it stands.
    ('research/library/build.py', ['otr'],
     ['research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/measurements.json', *[f'catalog/{k}.json' for k in OTR]],
     [f'catalog/{k}.json' for k in OTR]),
    # And Story Hour's whole library (Matt's picks of 5 Dec), one reading of each story by the measuring.
    ('research/library/build.py', ['storytime'],
     ['research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/storytime.json', 'catalog/measurements.json', 'catalog/holiday.json'],
     ['catalog/storytime.json']),
    # And the commercials and announcements for WEMP's breaks and KOTW's (audit A16, 22 Dec 2026), into their catalogs as
    # they stand.
    ('research/spots/build.py', [], ['research/spots', 'research/library/spots.json.gz', 'tools/wemp_week.py', 'tools/wemp_points.py', 'tools/mp3_marks.py', 'tools/ndlib.py',
                                     'src/stations.json', 'src/site.json', 'catalog/wemp.json', 'catalog/kotw.json'],
     ['catalog/wemp.json', 'catalog/kotw.json']),
]
# What a build without the list says about it differs from what a screened one says: the line that says so is left
# out of the comparison.
SCREEN_LINE = re.compile(r'^(Screened:|\*\*Not screened\*\*).*\n', re.M)
INPUT_TOO = {'research/numbers/held.json', 'research/jukebox/held.json', 'catalog/holiday.json', 'research/gramophone/held.json',
             'catalog/gramophone.json', 'catalog/freeform.json', 'catalog/tapers.json', 'catalog/nocturne.json',
             'catalog/storytime.json', 'catalog/wemp.json', 'catalog/kotw.json', *[f'catalog/{k}.json' for k in OTR]}  # read, then written back
for script, args, reads, writes in BUILDS:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for r in reads:
            src, dst = ROOT / r, tmp / r
            dst.parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__')) if src.is_dir() else shutil.copy2(src, dst))
        for w in writes:
            if w not in INPUT_TOO and (tmp / w).exists():
                (tmp / w).unlink()
        (tmp / 'catalog').mkdir(exist_ok=True)
        env = dict(os.environ, ND_SCREEN=str(tmp / 'no-list.txt'), ND_JUKEBOX_SCREEN=str(tmp / 'no-list.txt'))
        run = subprocess.run([sys.executable, '-I', str(tmp / script), *args], cwd=tmp, env=env, capture_output=True, text=True, timeout=600)
        if run.returncode:
            check(False, f'{script} stopped: {(run.stderr or run.stdout).strip()[-300:]}')
            continue
        for w in writes:
            got = (tmp / w).read_text(encoding='utf-8') if (tmp / w).exists() else None
            want = (ROOT / w).read_text(encoding='utf-8')
            if w.endswith('.md'):
                got, want = (SCREEN_LINE.sub('', got) if got else got), SCREEN_LINE.sub('', want)
            check(got == want, f'{script} makes {w} other than committed: build it again and look at the difference')
        print(f'{script}: {", ".join(writes)} as committed')

# 2. 6925's name parser, case by case.
cases = json.loads((ROOT / 'tools' / 'fixtures' / 'aircheck-names.json').read_text(encoding='utf-8'))['cases']
for c in cases:
    want = {k: v for k, v in c.items() if k != 'name'}
    got = parse(c['name'])
    check(got == want, f'airchecks.parse({c["name"]!r}) gives {got}, not {want}')
print(f'airchecks.parse: {len(cases)} names')

# 3. 6925's rules, in its catalog.
cat = json.loads((ROOT / 'catalog' / 'numbers.json').read_text(encoding='utf-8'))
shows = [(p['g'], p['i'], *e.split('|')[:4]) for p in cat['p'] + cat.get('h', []) for e in p['e']]
for _g, i, f, _secs, st, line in shows:
    m = re.search(r'(?<![\d.])(\d+(?:\.\d+)?) kHz', line)
    if m:
        check(2300 <= float(m.group(1)) <= 30000, f'6925: {i}/{f} was heard on {m.group(1)} kHz, off shortwave')
    text = ' '.join([i, f, st, line])
    check(not re.search(r'(?i)\bmw\b|medium ?wave', text), f'6925: {i}/{f} ({st}) was heard on medium wave')
    check(not re.search(r'(?i)\b(wkov|wsex|wsqt|wesu)\b|^wonderland|pirate.s cove', st), f'6925: {st} ({i}) is an AM or FM pirate, or a licensed station')
    check(not re.search(r'(?i)wkov|wsex|wsqt|wonderland', i), f'6925: {i} is one of the AM or FM pirates or the licensed station left out on 1 Dec')
print(f'6925: {len(shows)} shows checked against its rules')

# 4. One name a station.
table = json.loads((ROOT / 'research' / 'numbers' / 'stations.json').read_text(encoding='utf-8'))
names = {st for _, _, _, _, st, _ in shows}
left = sorted(v for vs in table['names'].values() for v in vs if v in names)
check(not left, f'6925: spellings in stations.json still in the catalog: {left[:5]}')
apart = {frozenset(x[:2]) for x in table['distinct']}


def key(s):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\b(radio|shortwave|the|station|international|pirate)\b', ' ', s.lower()))


def within(a, b, cap):
    """Whether the edit distance between a and b is at most cap."""
    if abs(len(a) - len(b)) > cap:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        if min(cur) > cap:
            return False
        prev = cur
    return prev[-1] <= cap


def whole(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


# Two names a letter or two apart, compared without words such as Radio and with them (3 Dec: "Undercover Radiio" was
# eight letters from "Undercover" with Radio taken out, and one from "Undercover Radio" with it left in).
near = set()
for keyer in (key, whole):
    keyed = sorted((keyer(s), s) for s in names if keyer(s))
    for n, (ka, a) in enumerate(keyed):
        for kb, b in keyed[n + 1:]:
            m = min(len(ka), len(kb))
            cap = 0 if m < 6 else 1 if m < 10 else 2  # call letters a letter apart are different stations
            if (ka == kb or (cap and within(ka, kb, cap))) and frozenset((a, b)) not in apart:
                near.add(f'{a} ~ {b}')
# A name that is another's plus a date, time, decade, mode or test ("Kracker021007", "WMPR AM - 00's", "Zoidberg Radio ID").
JUNK = re.compile(r"(?i)\d{4,}|\d{1,2}:\d{2}|\b\d0'?s\b|\b(am|usb|lsb|test|testing|id|off air)\b")
plain = {whole(s): s for s in names}
for s in names:
    b = plain.get(whole(JUNK.sub(' ', s)))
    if b and b != s and frozenset((s, b)) not in apart:
        near.add(f'{s} ~ {b}')
near = sorted(near)
check(not near, f'6925: {len(near)} station names a letter or two apart, or one another plus a date or a mode, not in stations.json: ' + '; '.join(near[:8]))
spellings = {v for vs in table['names'].values() for v in vs}
check(set(table.get('titles', {})) <= spellings, f'6925: titles for spellings stations.json does not fold: {sorted(set(table["titles"]) - spellings)[:5]}')
print(f'6925: {len(names)} station names, {sum(len(v) for v in table["names"].values())} spellings folded in, {len(apart)} pairs kept apart')

# 5. No show twice (3 Dec): one tape in two collections, a cleaned copy beside its original, or two listeners'
# recordings of one broadcast (research/numbers/airchecks.same_show).
buckets = {}
for _g, i, f, secs, st, line in shows:
    e = (i, '|'.join([f, secs, st, line]))
    buckets.setdefault(('station', st), []).append(e)  # the same station
    buckets.setdefault(('file', re.sub(r'[^a-z0-9]', '', re.sub(r'(?:[_ -]?cleaned|_64kb|\.mp3)+$', '', f.lower()))), []).append(e)  # one file
twice = sorted({f'{a[0]}/{a[1].split("|")[0]} and {b[0]}/{b[1].split("|")[0]}' for xs in buckets.values()
                for n, a in enumerate(xs) for b in xs[n + 1:] if same_show(a[1], b[1])})
check(not twice, f'6925: {len(twice)} shows in the catalog twice: ' + '; '.join(twice[:5]))
print(f'6925: no show twice, among {len(shows)}')

# 6. No title or name in any catalog has a character its source lost (audit T6, 4 Dec): a U+FFFD where the Library of
# Congress's records dropped an accented letter ("Boh\ufffdme"), or text decoded twice over ("BohÃ¨me"). A builder puts
# the right one back (research/jukebox/catalog.py's LOST) and this keeps a new one from reaching the air unseen. The
# Library's records lose a letter as a "?" too ("Karnawa?owy", audit T14), which no title has between two letters.
LOST = re.compile('\ufffd|Ã[\u0080-\u00bf]|â€|(?<=[^\\W\\d_])\\?(?=[^\\W\\d_])')
for path in sorted((ROOT / 'catalog').glob('*.json')):
    if path.name in ('measurements.json', 'levels.json', 'rights.json'):
        continue
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', path.read_text(encoding='utf-8')):
        check(not LOST.search(m.group(1)) or '://' in m.group(1), f'catalog/{path.name}: a character lost in "{m.group(1)[:80]}"')
print('catalogs: no character lost from a title or name')

# 7. Of a series' copies of one episode (more.json, 5 Dec), the radio build keeps the cleanest where every copy is
# measured, one on the air where one isn't, and one copy whatever the title's form ("Insect, the", "The Insect"), its
# part ("Rocket into Danger (Part 1)", "Rocket Into Danger 001") or an "aka"; parts 1 and 2 stay two episodes.
sys.path.insert(0, str(ROOT / 'research' / 'library'))
sys.path.insert(0, str(ROOT / 'research' / 'christmas'))
import build as lib  # noqa: E402
check(lib.copy_key('Insect, the') == lib.copy_key('The Insect') and lib.copy_key('When Machines Went Mad') == lib.copy_key('When the Machines Went Mad'),
      "copy_key: one episode's title, however a copy gives it")
check(lib.cleanness([{'voice': -20, 'floor': -80}], [600]) == 60 and lib.cleanness([{'voice': -20, 'floor': -80, 'TP': 0.2}], [600]) == 54
      and lib.cleanness([{'voice': -20}], [600]) is None, 'cleanness: voice less floor, 6 dB off for clipping, none while unmeasured')
real = lib.more
try:
    lib.more = lambda: {'rocket': {'S': {'items': ['up']}}}
    cat = {'s': [{'i': 'air', 'n': 'S', 'e': ['a1.mp3|1700|The Insect|1950-05-17', 'a2.mp3|1700|Worlds Apart|1950-11-15']}]}
    data = {'up': {'episodes': [['u1.mp3', 1700, 'Insect, the', '1950-05-17'], ['u2.mp3', 1700, 'Worlds Apart', '1950-11-15'], ['u3.mp3', 1700, 'The Robot Killer', '1950']]}}
    m = {('air', 'a1.mp3'): {'voice': -20, 'floor': -60}, ('up', 'u1.mp3'): {'voice': -20, 'floor': -75}, ('up', 'u2.mp3'): {'voice': -20, 'floor': -90}}
    k, meta = lib.best_copies('rocket', cat, data, m)
    check(k == {('air', 'a1.mp3'): False, ('up', 'u1.mp3'): True, ('air', 'a2.mp3'): True, ('up', 'u2.mp3'): False, ('up', 'u3.mp3'): True}
          and meta.get(('up', 'u1.mp3')) == ('The Insect', '1950-05-17'),
          f'best_copies: the cleanest of a measured episode, the one on the air of one not all measured, a new one alone kept ({k}, {meta})')
finally:
    lib.more = real
k = lib.copy_keys('52-01-08_Rocket_Into_Danger_001', 'Rocket Into Danger 001', {}, 'Tom Corbett, Space Cadet')
check(k == lib.copy_keys('Rocket into Danger (Part 1)', 'Rocket into Danger (Part 1)', {}, 'Tom Corbett, Space Cadet') and not k & lib.copy_keys('x', 'Rocket into Danger (Part 2)', {}, ''),
      f'copy_keys: a part however a copy numbers it, and its other part another episode ({k})')
check(lib.copy_keys('ET_58-01-22_0007_First_Men_On_The_Moon_aka_The_Moon_is_New', 'First Men on the Moon', {}, 'Exploring Tomorrow') & lib.copy_keys('', 'The Moon Is New', {}, 'Exploring Tomorrow')
      and not lib.copy_keys('Buck Rogers 39-05-03 (xxx) The Mechanical Mole - Part 1', 'The Mechanical Mole - Part 1', {}, 'Buck Rogers') & lib.copy_keys('Buck Rogers 39-05-05 (xxx) The Mechanical Mole - Part 2', 'The Mechanical Mole - Part 2', {}, 'Buck Rogers'),
      "copy_keys: an aka is the episode's other name; a placeholder like (xxx) isn't a name")
print('copies: one of each episode, the cleanest')

# 8. Story Hour's stories in parts (Matt's report of 8 Dec 2026: A Christmas Carol showed as its first part through all of
# it): a part by its number in any form, a stave as a Christmas Carol's are, and the name the page gives the program.
check([lib.roman(w) for w in ('ix', 'xiv', 'xl', 'lxxxix', 'iiii', 'il', '')] == [9, 14, 40, 89, None, None, None], 'roman: numerals to 89, and only numerals')
check(lib.story_part('The Moonstone, Chapter XIV') == ('The Moonstone', 14, True) and lib.story_part('Wake Not the Dead, Part Eleven') == ('Wake Not the Dead', 11, False)
      and lib.story_part('A Christmas Carol, Stave 3') == ('A Christmas Carol', 3, False) and lib.story_part('Stave 2') is None,
      'story_part: Chapter XIV, Part Eleven and Stave 3 are parts; a part with no story before it is not')
rows = lambda *ts: [('f.mp3', 600, t, 'W') for t in ts]  # noqa: E731
check(lib.story_name(rows('A Scap of Paper part 1', 'A Scrap of Paper part 2')) == 'A Scrap of Paper'
      and lib.story_name(rows('It Could Be Anything. Part 1', 'It Could Be Anything. Part 2')) == 'It Could Be Anything'
      and lib.story_name(rows('Portrait of W.H. Chapter 1', 'Portrait of W.H. Chapter 2')) == 'Portrait of W.H.'
      and lib.story_name(rows('Two Gentlemen of Kentucky" (part one)', 'Two Gentlemen of Kentucky" (part two)')) == 'Two Gentlemen of Kentucky'
      and lib.story_name(rows('"Aquae Multae Non––" (Part I)', '"Aquae Multae Non––" (Part II)')) == '"Aquae Multae Non––"',
      "story_name: the parts' title without the part, a typist's slip, a full stop and an open quotation mark aside, an initial's stop kept")
st = json.loads((ROOT / 'catalog' / 'storytime.json').read_text(encoding='utf-8'))
parts = [e.split('|') for s in st['s'] for e in s['e'] if len(e.split('|')) > 4]
check(parts and all(len(p) == 6 and p[5] for p in parts), f"catalog/storytime.json: every story's part names its story ({sum(1 for p in parts if len(p) < 6 or not p[5])} of {len(parts)} don't)")
print(f'Story Hour: {len(parts)} parts, each with its story\'s name')

# 9. Story Hour's credits (Matt's ask of 8 Dec 2026): a writer without the life dates a tag carries, and a title without
# the writer it's credited to ("A Fable by Mark Twain (Mark Twain)" on the dial); a title naming someone else keeps it.
check(lib.credit_name('Hans Christian Andersen (1805-1875)') == 'Hans Christian Andersen' and lib.credit_name('Susan Glaspell (1876 - 1948)') == 'Susan Glaspell'
      and lib.credit_name('Mark Twain') == 'Mark Twain', 'credit_name: life dates off, a name as it is')
check(lib.bare_title('A Fable by Mark Twain', 'Mark Twain') == 'A Fable' and lib.bare_title('1619 And The Negro in Virginia by C. Braxton Bryan', 'Braxton Bryan') == '1619 And The Negro in Virginia'
      and lib.bare_title('The Terror by Night', 'Various') == 'The Terror by Night' and lib.bare_title('Down by the Salley Gardens', 'W. B. Yeats') == 'Down by the Salley Gardens',
      "bare_title: the credited writer off a title's end, by surname; anyone else's by stays")
tales = [e.split('|') for s in st['s'] for e in s['e']]
doubled = [p[2] for p in tales if lib.bare_title(p[2], p[3]) != p[2]]
dated = [p[3] for p in tales if lib.credit_name(p[3]) != p[3]]
check(not doubled and not dated, f'catalog/storytime.json: {len(doubled)} titles that end with their writer ({doubled[:2]}), {len(dated)} credits with life dates ({dated[:2]})')
check(lib.titled_writer('The Sick Physician by Dorothy Canfield (1879-1958)') == 'Dorothy Canfield' and lib.titled_writer('The Wasted Gift by anonymous') == 'Anonymous'
      and lib.titled_writer('It Snows by Enrico Castelnuovo, edited by Edith Wharton') == 'Enrico Castelnuovo' and lib.titled_writer('The Terror by Night') == '',
      'titled_writer: a name after the last "by", an editor aside; "by Night" names no one')
# One reading of each story, known by its title and writer as Story Hour credits them (Matt's call of 8 Dec, from the
# week of 14 Dec): no two of the library's stories share both, a story in parts by its name.
sys.path.insert(0, str(ROOT / 'research' / 'christmas'))
import readings  # noqa: E402
twice = collections.Counter((readings.title_key(p[5] if len(p) > 5 else p[2]), readings.author_key(p[3])) for p in tales if len(p) < 5 or p[4].startswith('1/'))
twice = [k for k, v in twice.items() if v > 1 and k[0] and k[1]]
check(not twice, f'catalog/storytime.json: {len(twice)} stories in more than one reading by their credited title and writer ({twice[:3]})')
various = [p[2] for p in tales if p[3] == 'Various']
check(not various, f'catalog/storytime.json: {len(various)} stories credited to "Various" ({various[:3]}): one story is by its writer, or no one')
# A file whose tag names someone other than its writer is credited to its writer, as its title names them, and the
# title is then without them (TAG_FIXES; Matt's calls of 12 Dec 2026): "Stiffner and Jim (Thirdly, Bill) by Henry
# Lawson" was "A Highland Seer"'s, two of Anna Cora Mowatt's "Unknown"'s.
fixed = {p[0]: p for p in tales if p[0] in lib.TAG_FIXES}
check(len(fixed) == len(lib.TAG_FIXES) and fixed['cb021_15_various_64kb.mp3'][2:4] == ['Stiffner and Jim (Thirdly, Bill)', 'Henry Lawson']
      and all(p[3] == lib.TAG_FIXES[f] and ' by ' not in p[2] for f, p in fixed.items()), f"a wrong tag's story credited to its writer: {list(fixed.values())}")
print(f"Story Hour: {len(tales)} stories' titles without their writers, their credits without life dates, none by \"Various\"")

# 10. The Gramophone's sides all measured, every year's and its Sunday hour's (6 Dec); one the measuring tried and couldn't
# read counts as measured, its error kept there for the weekly check to look at.
tried = {(m['id'], m['f']) for m in json.loads((ROOT / 'catalog' / 'measurements.json').read_text(encoding='utf-8'))['files']}
g78 = json.loads((ROOT / 'catalog' / 'gramophone.json').read_text(encoding='utf-8'))
sides = [e.split('|') for k in ('e', 's') for e in g78.get(k, [])]
left = [p[4] for p in sides if (p[0], p[1]) not in tried]
check(not left, f"the Gramophone: {len(left)} sides not measured ({', '.join(left[:3])}): run the measuring's gramophone library")
if not left:
    print(f"the Gramophone: all {len(sides)} sides measured, every year's and its Sunday hour's")
# So are the commercials and announcements for WEMP's breaks and KOTW's, which their weeks carry only once they're drafted.
for key in ('wemp', 'kotw'):
    spots = [(g['i'], *e.split('|')) for g in json.loads((ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8')).get('fl', []) for e in g['e']]
    left = [p[3] for p in spots if (p[0], p[1]) not in tried]
    check(not left, f"{key.upper()}'s breaks: {len(left)} spots not measured ({', '.join(left[:3])}): run the measuring's spots library")
    if not left:
        print(f"{key.upper()}'s breaks: all {len(spots)} commercials and announcements measured")

# The Jukebox's records in parts (research/jukebox/catalog.py part_sets; Matt's principle, 3 Dec: a record in parts plays
# whole): a title's part however the Library writes it, and only whole sets, one performer's in one year, marked.
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location('jukebox_catalog', ROOT / 'research' / 'jukebox' / 'catalog.py')
jbc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jbc)
for t, want in [('Rhapsody in blue, part 2', ('rhapsody in blue', 2)), ('Turkey-trot dance medley (Part 1)', ('turkey trot dance medley', 1)),
                ('La gallina (Turkey-trot), Turkey-trot dance medley (Part 2)', ('turkey trot dance medley', 2)),
                ('Decidi al mio destin, Pagliacci : Dúo Nedda y Silvio, pt. 1', ('pagliacci dúo nedda y silvio', 1)),
                ('Prison scene, part III', ('prison scene', 3)), ('Apart from you', None), ('Counterpart', None), ('The departure', None)]:
    check(jbc.part_of(t) == want, f'the Jukebox: part_of({t!r}) is {jbc.part_of(t)!r}, not {want!r}')
L = lambda i, y, t, a: f'{i}|{i}.mp3|200|{y}|{t}|{a}'  # noqa: E731
got = jbc.part_sets([L('a2', 1924, 'Rhapsody in blue, part 2', 'G'), L('a1', 1924, 'Rhapsody in blue, part 1', 'G'),
                     L('b2', 1915, 'Prelude, part 2', 'S'), L('c1', 1914, 'Medley, part 1', 'X'), L('c2', 1914, 'Medley, part 2', 'Y'),
                     L('d1', 1912, 'Dance, part 1', 'Z'), L('d3', 1912, 'Dance, part 3', 'Z')])
check(got == {'a1': (1, 2, 'a1'), 'a2': (2, 2, 'a1')}, f'the Jukebox: part_sets should join only the whole set, keyed by its part 1: {got}')
# A set found by its disc joins in its given order, whatever its titles say; one with a side missing is held whole, as is
# a titled part in no set.
SL = [L('t1', 1914, 'Tunes, part 1', 'C'), L('t2', 1914, 'Tunes', 'C'), L('m2', 1922, 'Scene, part 2', 'G'), L('u2', 1915, 'Hymn', 'E'), L('x2', 1910, 'Trio, part 3', 'K')]
got = jbc.part_sets(SL, [('t1', 't2'), ('m1', 'm2'), ('u1', 'u2')])
check(got == {'t1': (1, 2, 't1'), 't2': (2, 2, 't1')}, f'the Jukebox: part_sets should mark a given set only with all its sides there: {got}')
lone = jbc.lone_parts(SL, got, [('t1', 't2'), ('m1', 'm2'), ('u1', 'u2')])
check(lone == {'m2', 'u2', 'x2'}, f'the Jukebox: lone_parts should hold a titled part in no set and a given set\'s sides when one is missing: {sorted(lone)}')
jlib = json.loads((ROOT / 'catalog' / 'jukebox.json').read_text(encoding='utf-8'))
sets = {}
for line in jlib['e']:
    f = line.split('|')
    if len(f) > 6:
        sets.setdefault(f[7], []).append(f)
want = {'Rhapsody in blue', 'Turkey-trot dance medley', 'The girl from Utah', 'Tangled tunes', "Mira d'acerbe lagrime", 'Prelude and Siciliana',
        'Introduction and chorus of villagers', 'Il dolce suono'}  # the Easter hymn's, with the Easter records
firsts = {next(f for f in fs if f[6].startswith('1/'))[4] for fs in sets.values()}
check(len(sets) == len(want) and all(any(f.startswith(w) for f in firsts) for w in want) and all(len(v) == int(v[0][6].split('/')[1]) for v in sets.values()),
      f"the Jukebox's catalog: its sets begin {sorted(firsts)}")
left = json.loads((ROOT / 'research' / 'jukebox' / 'left-out.json').read_text(encoding='utf-8'))['left out']
check(left.get('part alone') == 7, f"the Jukebox: {left.get('part alone')} parts alone held, not the 7 whose other parts the library doesn't have")
check(not any(jbc.part_of(line.split('|')[4]) and len(line.split('|')) < 8 for line in jlib['e']), 'the Jukebox: a titled part plays outside a set')
# Its Easter records wait for Easter, as the Gramophone's do (Matt's call, 9 Dec): the Gramophone's rule, and Cavalleria's
# Easter hymn by its first words; not a patriotic song's "resurrection".
check(jbc.EASTER.pattern.startswith(lib.SACRED_EASTER.pattern), "the Jukebox's Easter rule should begin with the Gramophone's, as it stands")
titles = [line.split('|')[4] for line in json.loads((ROOT / 'catalog' / 'jukebox.json').read_text(encoding='utf-8'))['e']]
check(not any(jbc.easter(t) for t in titles), f"the Jukebox: Easter records play all year: {[t for t in titles if jbc.easter(t)][:5]}")
check('Resurrection of Ukraine' in titles and 'Inneggiamo il signor' not in titles, "the Jukebox: a patriotic song held for Easter, or Cavalleria's Easter hymn playing")
check(left.get('Easter') == 38, f"the Jukebox: {left.get('Easter')} Easter sides kept for Easter, not 38")
# A set of two years' sides plays in its later year's week, whole: the Mad Scene (1917 and 1922) in 1922's, not 1917's.
import ndlib  # noqa: E402
k0 = ndlib.date_week(jlib['start'])
week_of = {g['y']: k0 + i for i, g in enumerate(jlib['groups'])}
k22 = next(k for y, k in week_of.items() if y == '1922') + len(jlib['groups']) * 2  # a pass through the years well into 2027
k17 = next(k for y, k in week_of.items() if y == '1917') + len(jlib['groups']) * 2
mad = {'loc-jukebox-20110-il-dolce-suono', 'loc-jukebox-62842-mad-scene-part-2'}
in22 = {e.split('|')[0] for e in ndlib.jukebox_crate(jlib, k22)['e']} & mad
in17 = {e.split('|')[0] for e in ndlib.jukebox_crate(jlib, k17)['e']} & mad
check(in22 == mad and not in17, f"the Jukebox's crates: the Mad Scene's sides in 1922's week {sorted(in22)}, in 1917's {sorted(in17)}")
print(f"the Jukebox: {len(sets)} records in parts marked, {sum(len(v) for v in sets.values())} sides; {left.get('part alone')} parts alone held")

print(f'{len(fails)} FAILURES' if fails else 'ALL BUILDER TESTS PASSED')
sys.exit(1 if fails else 0)
