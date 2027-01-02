# SPDX-License-Identifier: MPL-2.0
"""Tests for the code that decides what airs (audit T1, 2 Dec 2026): python3 tools/test_builders.py

1. Each catalog builder, run in a scratch folder from its committed inputs, makes its committed output again, byte for
   byte: 6925's library, the Jukebox's, Mission Control's catalog, the Christmas picks and the library build's (the owner's
   picks of 5 Dec: the Christmas programming's additions and the programming made again with them; the Gramophone's,
   Free Form's, the Taper's Section's and Nocturne's additions, the last two stations' second round among them; the
   old-time radio stations' and Story Hour's whole libraries, Laugh Line's classic comedies and the other stations'
   classic series picked from their copies among them; Easter's programs, with the page they're heard on before they air). A change to a builder's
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
9. 558's weeks air one tape of each show (28 Dec 2026): none that another tape stands for (research/pirates/copies.py), and
   none that comes back, itself or as a tape with a stretch of the same recording, in less than plan558.py's fewest weeks,
   but for the hours laid out by hand. And a day that a ship is remembered for has that ship's tapes of it, each on its own
   date: John Peel's last night on Radio London starts at midnight on 14 August, not a night later.
10. The comedies' titles, off their files and the radio index, read as titles do (research/comedies/pick.py, 28 Dec). Of a
   broadcast's copies a whole one airs before one with its commercials cut out, unless that one is far clearer (hear.py),
   and a show filed under another's name stands by itself once it's titled by hand (copies.py). An episode that series.json
   keeps for a holiday by hand is off the year-round schedule, and one it lets go is on it.
11. A better copy of a broadcast airs in the place of its set's: a sound one for a damaged one (research/library/swaps.json,
   28 Dec 2026), and one posted clearer since (clearer_swaps.json.gz, research/comedies/clearer.py), under its title and
   date, and the first one doesn't; and the build takes the lists the same way however often it runs.
12. What counts as another copy of a show, and what makes one better than the one on the air (clearer.py, 29 Dec 2026).
13. What an older series lacks, and that nothing is added that's on the air under another date or title (lacking.py and
   pick.py --older, 29 Dec 2026).
14. 94.5's weeks (1 Jan 2027) air no tape that's out of its list, and seldom one that was on less than plan945.py's fewest weeks
   before. They go by London's clock (the owner's call), in the weeks when only one of London and New York has moved its
   clocks too: a tape with its hour is on at it on its own date, and each night from 1 to 5 AM there has its own sound. Those
   made around Christmas and New Year's wait for that time of the year.
15. 1562's weeks (1 Jan 2027) air no tape that's out of its list, none twice in a week, and none that was on the week before,
   but for the brief ones between programs. A tape with its hour is on at it, by Amsterdam's clock (the owner's call), no more
   than six minutes are left between two, and a day a pirate is remembered for has every tape of it. Those made around
   Christmas and New Year's wait for that time of the year.
16. 87.9's weeks (2 Jan 2027) air nothing that's out of its lists. Around Pirate Cat's own year no program is on twice in a
   week, or back in less than plan879.py's fewest weeks, but one laid out by hand. A show made for a holiday waits for it, and
   every tape of the country's other pirates (research/pirates/america.py), who came on 11 January 2027, has its turn in
   their first year. Of a tape that holds several programs, no two have a second of it in common.
"""
import collections
import gzip
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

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
     ['catalog/jukebox.json', 'research/jukebox/held.json', 'research/jukebox/left-out.json', 'research/jukebox/easter.json']),
    ('research/mission/make_catalog.py', [], ['research/mission'], ['catalog/mission.json']),
    ('research/christmas/curate.py', [], ['research/christmas', 'research/library/sermons.json'], ['research/christmas/picks.json']),
    # The owner's picks of 5 Dec added to the Christmas programming, from the library survey's data (research/library).
    ('research/library/build.py', ['christmas'],
     ['research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/holiday.json',
      *[f'catalog/{k}.json' for k in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')]],
     ['research/christmas/added.json', 'catalog/holiday.json']),
    # The owner's music picks of 5 Dec: the Gramophone's records (and its holds), Free Form's albums (both rounds), the Taper's
    # Section's concerts and Nocturne's Chopin and second-round works, each added to its catalog as it stands, and
    # Nocturne's works of the season in the Christmas programming.
    ('research/library/build.py', ['gramophone', 'freeform', 'tapers', 'nocturne', '--no-screen'],
     ['research/library', 'research/christmas', 'research/gramophone', 'research/archive.py', 'tools/screen.py', 'catalog/holiday.json',
      *[f'catalog/{k}.json' for k in ('gramophone', 'freeform', 'tapers', 'nocturne', 'whodunit', 'midnight', 'rocket', 'saddle', 'laugh')]],
     ['catalog/gramophone.json', 'research/gramophone/held.json', 'catalog/freeform.json', 'catalog/tapers.json', 'catalog/nocturne.json',
      'catalog/holiday.json']),
    # The recording of each broadcast of Laugh Line's classic comedies (28 Dec), from what was heard of its copies.
    ('research/comedies/pick.py', [], ['research/comedies', 'research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/measurements.json'], ['research/library/comedypicks.json.gz']),
    # And of the classic series of Whodunit, Midnight, Rocket and Prairie, by the same scripts.
    ('research/comedies/pick.py', ['--classics'], ['research/comedies', 'research/classics', 'research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/measurements.json'],
     ['research/library/classicpicks.json.gz']),
    # And of what the five stations' first series lacked (29 Dec), beside every show of theirs on the air.
    ('research/comedies/pick.py', ['--older'], ['research/comedies', 'research/older', 'research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/measurements.json',
                                                *[f'catalog/{k}.json' for k in (*OTR, 'holiday', 'easter')]],
     ['research/library/olderpicks.json.gz']),
    # And every episode of the old-time radio series the owner picked, each added to its station's catalog as it stands.
    ('research/library/build.py', ['otr'],
     ['research/library', 'research/comedies', 'research/classics', 'research/older', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/measurements.json',
      'catalog/holiday.json', *[f'catalog/{k}.json' for k in OTR]],
     [f'catalog/{k}.json' for k in OTR]),
    # And Story Hour's whole library (the owner's picks of 5 Dec), one reading of each story by the measuring.
    ('research/library/build.py', ['storytime'],
     ['research/library', 'research/christmas', 'research/archive.py', 'tools/screen.py', 'catalog/storytime.json', 'catalog/measurements.json', 'catalog/holiday.json'],
     ['catalog/storytime.json']),
    # And the commercials and announcements for WEMP's breaks and KOTW's (audit A16, 22 Dec 2026), and the old-time radio
    # stations' commercials (27 Dec), into their catalogs as they stand.
    ('research/spots/build.py', [], ['research/spots', 'research/library/spots.json.gz', 'tools/wemp_week.py', 'tools/wemp_days.py', 'tools/wemp_points.py', 'tools/mp3_marks.py', 'tools/ndlib.py',
                                     'src/stations.json', 'src/site.json', 'catalog/wemp.json', 'catalog/kotw.json', 'catalog/ads.json'],
     ['catalog/wemp.json', 'catalog/kotw.json', 'catalog/ads.json']),
    # And the AM and FM pirates' weeks (the owner's go of 27 Dec 2026), from what plan558.py, plan879.py and plan945.py laid out.
    ('research/pirates/build.py', [], ['research/pirates', *[f'research/library/{p.name}' for p in sorted((ROOT / 'research' / 'library').glob('pirates_whole_*.json.gz'))]],
     ['catalog/fm879.json', 'catalog/am558.json', 'catalog/fm945.json']),
    # And the Dutch pirates', from what research/dutch/plan.py laid out.
    ('research/dutch/build.py', [], ['research/dutch', 'research/pirates', 'research/library/dutch_whole.json.gz', *[f'research/library/{p.name}' for p in sorted((ROOT / 'research' / 'library').glob('pirates_whole_*.json.gz'))]],
     ['catalog/am1562.json']),
    # And Easter's programs, on the dates of the year they stand for.
    ('research/easter/build.py', ['--year', json.loads((ROOT / 'catalog' / 'easter.json').read_text(encoding='utf-8'))['from'][:4]],
     ['research/easter', 'research/library', 'research/archive.py', 'research/scrub.py', 'research/jukebox/easter.json',
      *[f'catalog/{k}.json' for k in ('whodunit', 'midnight', 'saddle', 'laugh', 'storytime', 'nocturne', 'tapers', 'numbers', 'jukebox')]],
     ['catalog/easter.json']),
]
# What a build without the list says about it differs from what a screened one says: the line that says so is left
# out of the comparison.
SCREEN_LINE = re.compile(r'^(Screened:|\*\*Not screened\*\*).*\n', re.M)
INPUT_TOO = {'research/numbers/held.json', 'research/jukebox/held.json', 'catalog/holiday.json', 'research/gramophone/held.json',
             'catalog/gramophone.json', 'catalog/freeform.json', 'catalog/tapers.json', 'catalog/nocturne.json',
             'catalog/storytime.json', 'catalog/wemp.json', 'catalog/kotw.json', 'catalog/ads.json', *[f'catalog/{k}.json' for k in OTR],
             'research/library/olderpicks.json.gz'}  # read, then written back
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
            read = (lambda f: gzip.decompress(f.read_bytes())) if w.endswith('.gz') else (lambda f: f.read_text(encoding='utf-8'))
            got, want = read(tmp / w) if (tmp / w).exists() else None, read(ROOT / w)
            if w.endswith('.md'):
                got, want = (SCREEN_LINE.sub('', got) if got else got), SCREEN_LINE.sub('', want)
            check(got == want, f'{script} makes {w} other than committed: build it again and look at the difference')
        print(f'{script}: {", ".join(writes)} as committed')

# And the page Easter's programs are heard on before they air: a row for every recording picked, each with a file, a
# length and, where it has a place to jump to, a list of them (the page's script stops at anything else).
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, str(ROOT / 'research' / 'easter' / 'listen.py'), '--out', tmp], check=True, capture_output=True, timeout=120)
    page = (pathlib.Path(tmp) / 'easter.html').read_text(encoding='utf-8')
    rows = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S)[1])
    H = json.loads((ROOT / 'catalog' / 'easter.json').read_text(encoding='utf-8'))
    easters = {f"{x['i']}/{e.split('|')[0]}" for c in H.values() if isinstance(c, dict) for x in [*c.get('s', []), *c.get('p', []), *c.get('w', [])] for e in x.get('e') or x['t']}
    easters |= {'/'.join(e.split('|')[:2]) for k in ('gramophone', 'jukebox') for e in H.get(k, {}).get('e', [])}
    got = {urllib.parse.unquote(r['u'].split('/download/')[1]) for r in rows if '/download/' in r['u']}
    check(got == easters, f"the page of Easter's programs: {len(easters - got)} of the catalog's not on it, {len(got - easters)} not in the catalog: {sorted(easters ^ got)[:3]}")
    odd = [r['t'] for r in rows if not r['d'] > 0 or not isinstance(r.get('j', []), list) or ('/download/' not in r['u'] and not (pathlib.Path(tmp) / r['u']).exists())]
    check(not odd, f"the page of Easter's programs: {len(odd)} rows it can't play: {odd[:3]}")
    print(f"the page of Easter's programs: {len(rows)} rows, every one of the catalog's {len(easters)} recordings on it")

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

# 8. Story Hour's stories in parts (the owner's report of 8 Dec 2026: A Christmas Carol showed as its first part through all of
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

# 9. Story Hour's credits (the owner's ask of 8 Dec 2026): a writer without the life dates a tag carries, and a title without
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
# One reading of each story, known by its title and writer as Story Hour credits them (the owner's call of 8 Dec, from the
# week of 14 Dec): no two of the library's stories share both, a story in parts by its name.
sys.path.insert(0, str(ROOT / 'research' / 'christmas'))
import readings  # noqa: E402
twice = collections.Counter((readings.title_key(p[5] if len(p) > 5 else p[2]), readings.author_key(p[3])) for p in tales if len(p) < 5 or p[4].startswith('1/'))
twice = [k for k, v in twice.items() if v > 1 and k[0] and k[1]]
check(not twice, f'catalog/storytime.json: {len(twice)} stories in more than one reading by their credited title and writer ({twice[:3]})')
various = [p[2] for p in tales if p[3] == 'Various']
check(not various, f'catalog/storytime.json: {len(various)} stories credited to "Various" ({various[:3]}): one story is by its writer, or no one')
# A file whose tag names someone other than its writer is credited to its writer, as its title names them, and the
# title is then without them (TAG_FIXES; the owner's calls of 12 Dec 2026): "Stiffner and Jim (Thirdly, Bill) by Henry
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
# Its sermons (the owner's calls of 27 Dec 2026): those picked by hand, each with its mark, in the order they take their turns,
# a week each: no preacher two weeks running, the last week of a round and the first of the next among them. One left out
# says why, and the Jukebox's sides are left to it (the owner's call, the same day). A preacher's songs are in the hour, unmarked.
talks = json.loads((ROOT / 'research' / 'library' / 'sermons.json').read_text(encoding='utf-8'))
marked, turns = [p for p in sides if p[7:] == ['sermon']], [r['a'] for r in talks['air']]
check(marked == [[r['i'], r['f'], str(r['d']), str(r['y']), r['t'], r['a'], '', 'sermon'] for r in talks['air']], "the Gramophone's sermons aren't sermons.json's, in its order, with their mark")
close = [a for a, b in zip(turns, turns[1:] + turns[:1], strict=True) if a == b]
check(not close, f"the Gramophone's sermons: {', '.join(close)} two weeks running")
airs = [r for name in ('air', 'season', 'readings', 'songs') for r in talks[name]]
check(all(r.get('heard') for r in airs), 'a sermon, a reading or a song to air that has not been heard right through yet (heard in research/library/sermons.json; research/library/sermons.py)')
check(not [r for r in airs if r['i'].startswith('loc-jukebox')], "one of the Jukebox's sides among the Gramophone's sermons (the owner's call of 27 Dec 2026: they stay the Jukebox's)")
check(all([r['i'], r['f'], str(r['d']), str(r['y']), r['t'], r['a']] in sides for r in talks['songs']), "a preacher's song that isn't among the hour's records, by its year, or is marked as a sermon")
check(all(r.get('why') for r in talks['out']), 'a sermon left out without saying why (research/library/sermons.json)')
for r in talks['season']:
    check(r['i'] in (ROOT / 'research' / r['for'].lower() / 'picks.json').read_text(encoding='utf-8'), f"{r['t']}, a sermon kept for {r['for']}, isn't among its picks")
# And the page they're heard on before they air (research/library/listen.py): each of them, with what it says or why it's out.
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, str(ROOT / 'research' / 'library' / 'listen.py'), '--out', tmp], check=True, capture_output=True, timeout=120)
    page = (pathlib.Path(tmp) / 'sermons.html').read_text(encoding='utf-8')
    rows = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S)[1])
    check([(r['t'], r['d']) for r in rows] == [(r['t'], r['d']) for k in ('air', 'season', 'songs', 'out') for r in talks[k]] and all(r['n'] for r in rows), "the page of the Gramophone's sermons isn't sermons.json's, each with a line on it")
print(f"the Gramophone's sermons: {len(marked)}, a week each, no preacher two weeks running")
# So are the commercials and announcements for WEMP's breaks and KOTW's, which their weeks carry only once they're drafted,
# and the old-time radio stations' commercials.
for key, whose in (('wemp', "WEMP's breaks"), ('kotw', "KOTW's breaks"), ('ads', "the old-time stations' breaks")):
    spots = [(g['i'], *e.split('|')) for g in json.loads((ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8')).get('fl', []) for e in g['e']]
    left = [p[3] for p in spots if (p[0], p[1]) not in tried]
    check(not left, f"{whose}: {len(left)} spots not measured ({', '.join(left[:3])}): run the measuring's spots library")
    if not left:
        print(f"{whose}: all {len(spots)} commercials and announcements measured")
# And Easter's programs, each of which has one day to play: one the measuring couldn't fetch would be a silence there.
sound = {f"{m['id']}/{m['f']}" for m in json.loads((ROOT / 'catalog' / 'measurements.json').read_text(encoding='utf-8'))['files'] if not m.get('error')}
check(easters <= sound, f"Easter's programs: {len(easters - sound)} not measured, or not there to be ({', '.join(sorted(easters - sound)[:3])}): run the measuring's easter library")
if easters <= sound:
    print(f"Easter's programs: all {len(easters)} recordings measured")

# The Jukebox's records in parts (research/jukebox/catalog.py part_sets; the owner's principle, 3 Dec: a record in parts plays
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
# Its Easter records wait for Easter, as the Gramophone's do (the owner's call, 9 Dec): the Gramophone's rule, and Cavalleria's
# Easter hymn by its first words; not a patriotic song's "resurrection".
check(jbc.EASTER.pattern.startswith(lib.SACRED_EASTER.pattern), "the Jukebox's Easter rule should begin with the Gramophone's, as it stands")
titles = [line.split('|')[4] for line in json.loads((ROOT / 'catalog' / 'jukebox.json').read_text(encoding='utf-8'))['e']]
check(not any(jbc.easter(t) for t in titles), f"the Jukebox: Easter records play all year: {[t for t in titles if jbc.easter(t)][:5]}")
check('Resurrection of Ukraine' in titles and 'Inneggiamo il signor' not in titles, "the Jukebox: a patriotic song held for Easter, or Cavalleria's Easter hymn playing")
kept = [line.split('|') for line in json.loads((ROOT / 'research' / 'jukebox' / 'easter.json').read_text(encoding='utf-8'))['e']]
hymn = [f for f in kept if len(f) > 6]  # Cavalleria's Easter hymn, a set of two; a Polish family's Easter, a part alone, plays no more than the others do
check(left.get('Easter') == 41 and len(kept) == 40 and all(jbc.easter(f[4]) for f in kept) and [f[6] for f in sorted(hymn, key=lambda f: f[6])] == ['1/2', '2/2'],
      f"the Jukebox: {left.get('Easter')} Easter sides kept for Easter, not 41, or {len(kept)} to play, not 40")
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

# And 558's weeks: one tape a show, and none back before its time (9 above).
sys.path.insert(0, str(ROOT / 'research' / 'pirates'))
import plan558  # noqa: E402
tapes = {x['key']: x for x in plan558.Tapes().all}
by_hand = json.loads((ROOT / 'research' / 'pirates' / 'opening.json').read_text(encoding='utf-8'))['am558']
laid_out, last = json.loads((ROOT / 'research' / 'pirates' / 'weeks' / 'am558.json').read_text(encoding='utf-8')), {}
kept_days, EASTERS = set(), {'03-26', '03-28', '03-29', '04-10', '04-14', '04-15'}  # Easter's are laid out by hand
for n, (week, rows) in enumerate(sorted(laid_out.items())):
    hands = {(r[1], r[2]) for r in by_hand.get(week, [])}
    on = {f'{i}/{f}' for _, i, f, *_ in rows if (i, f) not in hands}
    gone = sorted(on - set(tapes))
    check(not gone, f'558: the week of {week} airs {len(gone)} tapes that are out, or copies of others: {gone[:3]}')
    again = sorted(k for k in on & set(tapes) if any(n - last.get(t, -99) < plan558.SHORT for t in (k, *tapes[k]['twins'])))
    check(not again, f'558: in the week of {week}, {len(again)} tapes are back in less than {plan558.SHORT} weeks: {again[:3]}')
    last.update(dict.fromkeys(on, n))
    start = plan558.monday(plan558.datetime.date.fromisoformat(week))
    for at, i, f, a, _ in rows:
        x = tapes.get(f'{i}/{f}')
        if x and x['event'] and x['hours'] and (i, f) not in hands:
            began = plan558.clock(start, at + plan558.BREAK + plan558.LEAD - a)
            check((began.month, began.day) == (x['date'].month, x['date'].day), f"558: a tape of {x['day']} is on as of {began:%Y-%m-%d %H:%M}: {x['t']}")
            kept_days.add(f'{began:%m-%d}')
timed_days = {x['day'][5:] for x in tapes.values() if x['day'] in plan558.DAYS and x['event'] and x['hours']}
check(timed_days <= kept_days | EASTERS, f'558: remembered days with nothing of their own on: {sorted(timed_days - kept_days - EASTERS)}')
print(f'558: {len(laid_out)} weeks, one tape of each show; {len(timed_days)} remembered days')

# And 94.5's (14 above).
import plan945  # noqa: E402
land_tapes = {f'{p[0]}/{p[1]}': x for x in plan945.sources() for p in x['parts']}
by_hand = json.loads((ROOT / 'research' / 'pirates' / 'opening.json').read_text(encoding='utf-8'))['fm945']
laid_out = sorted(json.loads((ROOT / 'research' / 'pirates' / 'weeks' / 'fm945.json').read_text(encoding='utf-8')).items())
last, soon, nights = {}, [], collections.defaultdict(collections.Counter)
for n, (week, rows) in enumerate(laid_out):
    day, hands = plan945.datetime.date.fromisoformat(week), {(p[0], p[1]) for r in by_hand.get(week, []) for p in r[1]}
    start, on = plan945.monday(day), set()
    length = int((plan945.monday(day + plan945.datetime.timedelta(days=7)) - start).total_seconds())
    gone = sorted({f'{p[0]}/{p[1]}' for _, parts in rows for p in parts} - set(land_tapes))
    check(not gone, f'94.5: the week of {week} airs {len(gone)} recordings that are out of its list: {gone[:3]}')
    for (at, parts), until in zip(rows, [*(r[0] for r in rows[1:]), length], strict=True):
        x = land_tapes.get(f'{parts[0][0]}/{parts[0][1]}')
        if not x:
            continue
        check(x['key'] not in on, f"94.5: {x['key']} is on twice in the week of {week}")
        on.add(x['key'])
        if (parts[0][0], parts[0][1]) not in hands and n - last.get(x['key'], -99) < plan945.REST:
            soon.append((week, x['key']))
        for second in range(at, until, 600):
            when = plan945.clock(start, second, plan945.LONDON)
            if 1 <= when.hour < 5:
                nights[week][x['kind'] == plan945.stretch(when)[0]] += 1
        began = plan945.clock(start, at + plan945.BREAK + plan945.LEAD - parts[0][2], plan945.LONDON)
        days = {began.date(), (began - plan945.datetime.timedelta(hours=5)).date()}  # by the calendar, and by the schedule, whose day starts at 5 AM
        check((parts[0][0], parts[0][1]) in hands or any(plan945.may(x, d) for d in days), f"94.5: a tape of {x['day']} is on out of its season, on {began:%d %B}: {x['key']}")
        if x['on'] is not None and x['date'] and (began.month, began.day) == (x['date'].month, x['date'].day) and (parts[0][0], parts[0][1]) not in hands:
            check(abs(began.hour * 3600 + began.minute * 60 + began.second - x['on']) <= 60, f"94.5: a tape of {x['day']} is on from {began:%H:%M}, and was made at {x['on'] // 3600}:{x['on'] % 3600 // 60:02}: {x['key']}")
    last.update(dict.fromkeys(on, n))
check(len(soon) <= 20, f'94.5: {len(soon)} tapes are back in less than {plan945.REST} weeks: {soon[:5]}')
apart = [w for w, _ in laid_out if len({plan945.clock(plan945.monday(plan945.datetime.date.fromisoformat(w)), at, plan945.LONDON).hour for at in (0, 6 * 86400)} | {5}) > 1]  # London isn't five hours ahead all week
check(len(apart) >= 3 and all(c[True] >= 0.6 * sum(c.values()) for c in nights.values()), f"94.5: nights without their own sound: {[(w, dict(c)) for w, c in nights.items() if c[True] < 0.6 * sum(c.values())]}; weeks when only one place has moved its clocks: {apart}")
print(f"94.5: {len(laid_out)} weeks by London's clock, {len(soon)} tapes back early; {len(apart)} weeks when only one place has moved its clocks")

# And 87.9's (16 above).
import america  # noqa: E402
import plan879  # noqa: E402
cats, guests, bands = plan879.sources()
known = {x['key']: x for some in (*cats.values(), guests, bands) for x in some}
whose = {f'{p[0]}/{p[1]}' for x in known.values() for p in x['parts']}
ours = {x['key'] for x in guests if x['src'] in america.STATIONS}
own = {x['key'] for some in cats.values() for x in some}
by_hand = json.loads((ROOT / 'research' / 'pirates' / 'opening.json').read_text(encoding='utf-8'))['fm879']
laid_out = sorted(json.loads((ROOT / 'research' / 'pirates' / 'weeks' / 'fm879.json').read_text(encoding='utf-8')).items())
last, turns = {}, collections.Counter()
for n, (week, rows) in enumerate(laid_out):
    start, on, hands = plan879.monday(plan879.datetime.date.fromisoformat(week)), set(), [r[0] for r in by_hand.get(week, [])]
    gone = sorted({f'{p[0]}/{p[1]}' for _, parts in rows for p in parts} - whose)
    check(not gone, f'87.9: the week of {week} airs {len(gone)} recordings that are out of its lists: {gone[:3]}')
    for at, parts in rows:
        key = america.key(*parts[0][:3])
        x = known.get(key)
        if not x:
            check(bool(gone), f'87.9: the week of {week} has a stretch of a tape that none of its programs is: {key}')
            continue
        check(key not in on or key in own, f'87.9: {key} is on twice in the week of {week}')
        on.add(key)
        if at in hands or key in own:  # Pirate Cat's year is on by the calendar, the dead air out of it and cut where the week turns
            continue
        check(n - last.get(key, -99) > plan879.REST, f'87.9: {key} is back in the week of {week}, {n - last.get(key, -99)} weeks after it was on')
        day = plan879.clock(start, at, plan879.PACIFIC).date()
        check(any(plan879.may(x, day + plan879.datetime.timedelta(days=d)) for d in (-1, 0, 1)), f'87.9: {key} is on out of its season, on {day:%d %B}')
    last.update(dict.fromkeys(on, n))
    turns.update(on)
if laid_out[-1][0] >= '2027-12-27':
    check(all(turns[key] for key in ours), f"87.9: tapes of the country's other pirates that are never on: {sorted(key for key in ours if not turns[key])[:5]}")
for name, stretches in america.cuts().items():
    check(all(a[1] <= b[0] for a, b in plan879.itertools.pairwise(stretches)), f'87.9: two programs of one tape have a stretch of it in common: {name}')
print(f"87.9: {len(laid_out)} weeks; {len(ours)} programs of the country's other pirates, on {min(turns[key] for key in ours)} to {max(turns[key] for key in ours)} times each")

# And 1562's (15 above).
sys.path.insert(0, str(ROOT / 'research' / 'dutch'))
import plan as dutch  # noqa: E402
dutch_tapes, laid_out, last, kept_days = {x['key']: x for x in dutch.sources()}, sorted(dutch.load().items()), {}, set()
timed = 0
for n, (week, rows) in enumerate(laid_out):
    day, on = dutch.datetime.date.fromisoformat(week), set()
    start = dutch.monday(day)
    length = int((dutch.monday(day + dutch.datetime.timedelta(days=7)) - start).total_seconds())
    gone = sorted({r[1] for r in rows} - set(dutch_tapes))
    check(not gone, f'1562: the week of {week} airs {len(gone)} tapes that are out of its list, or copies of others: {gone[:3]}')
    for (at, key, into, run), until in zip(rows, [r[0] for r in rows[1:]] + [length], strict=True):
        x = dutch_tapes.get(key)
        if not x:
            continue
        began = dutch.clock(start, at + dutch.BREAK + dutch.LEAD - into, dutch.AMSTERDAM)
        check(key not in on, f'1562: {key} is on twice in the week of {week}')
        check(x['brief'] or n - last.get(key, -99) >= dutch.SHORT, f'1562: {key} is back in the week of {week}, having been on the week before')
        left = until - at - dutch.BREAK - dutch.LEAD - run
        check(left <= 360, f'1562: {left / 60:.0f} minutes are left after {began:%a %d %b %H:%M}, in the week of {week}')
        on.add(key)
        if x['on'] is not None and not x['brief'] and not any(key in put for put in dutch.PUT.values()):
            off = (began.hour * 3600 + began.minute * 60 + began.second - x['on'] + 43200) % 86400 - 43200
            check(abs(off) <= dutch.TRIM, f"1562: a tape made at {x['on'] // 3600}:{x['on'] % 3600 // 60:02} is on as of {began:%a %d %b %H:%M}: {key}")
            timed += run / 3600
        night = began - dutch.datetime.timedelta(hours=dutch.DAWN)  # the small hours are the night before's
        check(not x['festive'] or not (1, 16) <= (night.month, night.day) < (12, 10), f'1562: {key} was made around Christmas, and is on as of {began:%a %d %b %H:%M}')
        if x['day'] in dutch.DAYS and (dutch.GIVEN.get(night.date().isoformat()) == x['from'] or (began.month, began.day) == (x['date'].month, x['date'].day)):
            kept_days.add(key)
    last.update(dict.fromkeys(on, n))
missed = sorted(key for key, x in dutch_tapes.items() if x['day'] in dutch.DAYS and x['on'] is not None and not x['plain'] and key not in kept_days)
check(not missed, f"1562: tapes of the days its pirates are remembered for, which aren't on then: {missed}")
print(f"1562: {len(laid_out)} weeks by Amsterdam's clock, {timed:,.0f} hours of them at the hours they were made; {len({dutch_tapes[key]['day'] for key in kept_days})} remembered days")

# 10. The comedies' titles, as their files and the radio index have them, and as they air.
sys.path.insert(0, str(ROOT / 'research' / 'comedies'))
import pick  # noqa: E402

TITLES = {'A Dip In The Ocean': 'A Dip in the Ocean', 'McGee is a Radio Show Guest': 'McGee Is a Radio Show Guest', 'Guest: Victor Moore': 'With Victor Moore',
          'Guest Dorothy Lamour': 'With Dorothy Lamour', 'Flash Magazine Part 2': 'Flash Magazine, Part 2', 'Andy Gets Married - Part 1': 'Andy Gets Married, Part 1',
          'Playing Carnegie Hall, Part 1 of 2': 'Playing Carnegie Hall, Part 1 of 2', 'Wally Ballou & the Gunk Experiment (JD 1234)': 'Wally Ballou and the Gunk Experiment',
          'The Hope Chest: The Missing Key': 'The Hope Chest: The Missing Key', 'Unknown': 'Broadcast of February 17, 1948', '': 'Broadcast of February 17, 1948'}
for raw, want in TITLES.items():
    got = pick.titled({'d': '1948-02-17', 'n': 0, 't': raw}, {})
    check(got == want, f'a comedy titled {raw!r} airs as {got!r}, not {want!r}')
byhand = pick.titled({'d': '', 'n': 31, 't': 'A Little Boy Named'}, {'titles': {'#31': 'The Runaway Boy'}, 'rename': [['Boy', 'Man']]})
check(byhand == 'The Runaway Boy', f'a title put right by hand airs as {byhand!r}')
print(f"the comedies' titles: {len(TITLES) + 1} read")

# Which of a broadcast's copies airs, by how long each is and how clear (research/comedies/hear.py), and a show filed under
# another's name, apart from it once it has a title by hand (copies.py); and the two settings that say by hand what the
# recordings don't: how long a series' slot was, and a date whose recordings are all of one broadcast (alike.py).
import alike  # noqa: E402
import copies  # noqa: E402
import hear  # noqa: E402

CHOICES = [('a whole copy before a clearer one with its commercials cut out', [(29.5, 20), (24, 28)], 0),
           ('one with its commercials cut out that sounds far better', [(29.5, 15), (24, 30)], 1),
           ('one that can start on the half hour before one that runs past it', [(30.2, 30), (29.6, 28)], 1),
           ("one of the slot's length before one whose tape runs slow", [(31.5, 30), (29.5, 28)], 1),
           ("one without another program's half hour after it", [(29.5, 20), (59, 40)], 0)]
for what, two, want in CHOICES:
    cs = [{'i': 'a-set', 'f': f'{n}.mp3', 's': round(60 * minutes), 'k': 64, 'x': False} for n, (minutes, _) in enumerate(two)]
    got = hear.choose(cs, [{'voice': -12, 'floor': -12 - clear, 'top': 5, 'clip': 0} for _, clear in two], 1800)
    check(got == want, f'of two copies it should be {what}, not number {got}')
for rates, clear, clip, want in (((8, 96), (45, 27), (0, 0), 1), ((18, 32), (24, 20), (0, 0), 1), ((18, 32), (31, 20), (0, 0), 0), ((32, 32), (24, 22), (40, 4), 1), ((32, 32), (24, 16), (8, 4), 0)):
    got = hear.choose([{'i': 'a-set', 'f': f'{n}.mp3', 's': 1770, 'k': k, 'x': False} for n, k in enumerate(rates)], [{'voice': -12, 'floor': -12 - x, 'top': 5, 'clip': y} for x, y in zip(clear, clip, strict=True)], 1800)
    check(got == want, f'of copies at {rates} kb/s, whose voices stand {clear} dB clear with {clip} samples in a thousand distorted, it should be number {want}, not {got}')
whole = {'I': -16, 'prog': -20, 'TP': 2, 'dur': 1770, 'd': 1770, 'bytes': 1770 * 125 * 64, 'kbps': 64}  # a copy as tools/loudness_survey.js measures it from end to end
FAULTS = [('with nothing wrong', {}, 0), ('with a burst of noise 10 decibels over full scale', {'TP': 10}, 8), ('with one of 80', {'TP': 80}, 20),
          ('whose format changes partway', {'I': -45}, 10), ('that breaks off after 25 of its 29.5 minutes', {'dur': 1500}, 10),
          ('whose page gives twice its length', {'d': 3540}, 0), ('whose page guesses at its length, and its size too', {'d': 2000, 'kbps': 56}, 0),
          ("that wouldn't download", {'error': 'HTTP 404'}, 0)]
for what, fault, want in FAULTS:
    got = hear.hurt({**whole, **fault})
    check(got == want, f'a copy {what} loses {got} of its score, not {want}')
for rate, clear, want in ((64, 14, 1), (64, 11, 1), (64, 10, 0), (16, 22, 0), (16, 40, 1)):
    got = hear.choose([{'i': 'a-set', 'f': f'{n}.mp3', 's': 1770, 'k': k, 'x': False} for n, k in enumerate((64, rate))], [{'voice': -12, 'floor': -32, 'top': 5, 'clip': 0, 'hurt': 8}, {'voice': -12, 'floor': -12 - clear, 'top': 5, 'clip': 0}], 1800)
    check(got == want, f"of a damaged copy 20 decibels clear at 64 kb/s and a sound one {clear} clear at {rate}, it should be number {want}, not {got}")
hear.records = lambda: [{**whole, 'id': 'a-set', 'f': what, 'lead_silent': 2.3, 'tail_silent': 0, **m} for what, m in (('a page near enough', {'d': 1790}), ('a page far off', {'d': 2010}), ('damaged, and a page far off', {'d': 1950, 'TP': 10}))]
got = hear.lengths()
check(got == {('a-set', 'a page far off'): 1768}, f'of three copies measured from end to end, the one whose page is far off, and not the damaged one, goes by the length it was measured at: {got}')
show = {'index': [], 'sets': {'a-set': None}, 'years': [1939, 1953], 'minutes': [['1939', 20, 40]], 'daily': '1939-01-01'}
stray = {'a-set': {'title': 'A set', 'files': [['Show 1952-09-28 Girl Trouble.mp3', 1790, 64], ['Show xx-xx-xx Girl Trouble.mp3', 1790, 64]]}}
named = {'a-set/Show xx-xx-xx Girl Trouble.mp3': 'Detention'}
for told, want in (({'undated': 'all'}, [('1952-09-28', 'Girl Trouble', 2)]),
                   ({'undated': 'all', 'named': named}, [('1952-09-28', 'Girl Trouble', 1), ('', 'Detention', 1)]),
                   ({'named': named}, [('1952-09-28', 'Girl Trouble', 1), ('', 'Detention', 1)])):
    got = [(b['d'], b['t'], len(b['c'])) for b in copies.kept('Show', {**show, **told}, stray)]
    check(got == want, f'two files of one title, with {told}: {got}')
for told, want in (({}, (1700, 19)), ({'longer': {'a-set': [24, 1.05]}}, (1785, 18)), ({'longer': {'a-set': [19, 1.05]}}, (1700, 19))):
    got = [(c['s'], c['k']) for b in copies.kept('Show', {**show, **told}, {'a-set': {'title': 'A set', 'files': [['Show 1952-09-28 Girl Trouble.mp3', 1700, 19]]}}) for c in b['c']]
    check(got == [want], f"a file at 19 kb/s of an upload whose lengths are {told or 'as its page has them'}: {got}")
sketches = [{'title': 'A set', 'files': [[f'Show 1948-05-{day} Sketch.mp3', 640, 64]]} for day in (14, 21, 28)]
for told, want in (({}, 900), ({'slot': 30}, 1800)):
    got = {b['slot'] for b in copies.kept('Show', {**show, 'sets': {'0': None, '1': None, '2': None}, 'minutes': [['1939', 9, 40]], **told}, {str(n): x for n, x in enumerate(sketches)})}
    check(got == {want}, f'ten minutes out of a show, {told or "no slot given"}: a slot of {got} seconds, not {want}')
apart = [('1945-09-08', [alike.sketch(words) for words in both]) for both in (('Prell shampoo leaves your hair radiantly clean', 'Peg says the car needs a new tire today'),
                                                                              ('What a revolting development this is said Riley', 'Junior broke his bicycle on the way home from school'))]
for one, want in (((), 2), (('1945-09-08',), 1)):
    got = len(set(alike.groups(apart, one=one)))
    check(got == want, f"two recordings of a date with no words in common, the date {'said' if one else 'not said'} to be one broadcast's: {got} broadcasts")
# A script played again a year later isn't the same recording, though its words are the same: they keep no time with the
# first's. Nor do a tape that runs slow and its original share more than their words and their pace (alike.py's performed).
script = [f'word{n} said' for n in range(60)]
first = [(1.4 * n, w) for n, w in enumerate(script)]
SAID = [('a copy whose tape runs slow by 4 in a hundred', [(3 + 1.04 * t, w) for t, w in first], 1), ('another performance', [(1.02 * t + 1.6 * (n % 7 - 3), w) for n, (t, w) in enumerate(first)], 2)]
for what, words, want in SAID:
    two = [(day, *zip(*(alike.timed(ws), alike.timed(ws)), strict=True)) for day, ws in (('1949-01-02', first), ('1950-01-01', words))]
    got = len(set(alike.groups(two)))
    check(got == want, f"{what} of a show, under another date: {got} broadcasts, not {want}, by how they keep time ({alike.pace([[(a, b) for (a, _), (b, _) in zip(first, words, strict=True)]])})")
# Nor are two weeks' shows with one sponsor's message in both: it's read out again at the same pace, but no closer than that,
# where a recording's words come to a tenth of a second (closely). Two of one title are, by what one stretch has in common, and
# so are two that series.json says are one (its twins), whose stretches have hardly any words in common.
reread = [(t + 0.18 * (n % 4 - 1.5), w) for n, (t, w) in enumerate(first)]
both = [[(t, u) for (t, _), (u, _) in zip(first, reread, strict=True)]]
got = len(set(alike.groups([(day, *zip(*(alike.timed(ws), alike.timed(ws)), strict=True)) for day, ws in (('1949-01-02', first), ('1949-01-09', reread))])))
check(got == 2 and alike.pace(both)[1] == 1 and alike.closely(both) == 0.5, f'a message read again a week later: {got} broadcasts, by how it keeps time ({alike.pace(both)}, {alike.closely(both)} closely)')
TALES = 'he walked a long way over the hills that night', 'nobody goes near the salt marsh after dark any more', 'the ferry was late and the fog came in from the sea', 'my uncle kept a parrot that could say the alphabet'
pair = [('1949-01-02', [alike.sketch(TALES[0]), alike.sketch(TALES[1])]), ('1951-05-06', [alike.sketch(TALES[0]), alike.sketch(TALES[2])]), ('1952-01-01', [alike.sketch(TALES[3]), alike.sketch(TALES[3])])]
for told, want in (({}, 3), ({'known': [('1949-01-02', '1951-05-06')]}, 2), ({'known': [('1949-01-02', '1952-01-01')]}, 3), ({'same': [('1952-01-01', '1949-01-02')]}, 2), ({'same': [('1952-01-01', '1948-01-01')]}, 3)):
    got = len(set(alike.groups(pair, **told)))
    check(got == want, f'three recordings, two with one opening, told {told}: {got} broadcasts, not {want}')
# A date that series.json pairs with itself (again) has recordings of two performances under it, and only those that keep time
# are one: told nothing, all of a date's are.
for (what, words, want), told in ((x, t) for x in SAID for t in ((), {('1949-01-02', '1949-01-02')})):
    got = len(set(alike.groups([('1949-01-02', *zip(*(alike.timed(ws), alike.timed(ws)), strict=True)) for ws in (first, words)], apart=told)))
    check(got == (want if told else 1), f"{what} of a show, under the same date{', which has two' if told else ''}: {got} broadcasts")
# A stretch of one recording is found in the whole of another, cut elsewhere and with its tape running slow; not where the
# show only has the same words in it, said at other times (alike.inside, for research/comedies/through.py).
tale = [(1.5 * n, f'spoken{n}') for n in range(400)]
numbers, seconds = alike.timed([(t - 300, w) for t, w in tale if 300 <= t < 390])
for what, words, want in (('cut 100 seconds later, and slow by 4 in a hundred', [(1.04 * (t - 100), w) for t, w in tale if t >= 100], len(numbers)),
                          ('told over at another pace', [(t * (1 + (n % 11) / 5), w) for n, (t, w) in enumerate(tale)], 0)):
    start, step = alike.inside(numbers, seconds, alike.places(words))
    check(len(step) == want if want else len(step) < 8, f'a stretch of a show in the whole of one {what}: {len(step)} of {len(numbers)} words in step, from {start} s')
    check(not want or abs(start - 208) < 1.5, f'a stretch that starts at 208 seconds is found at {start}')
print(f"the comedies' copies: {len(CHOICES) + len(FAULTS) + 3 * len(SAID) + 25} choices tried")

# An episode that only its story keeps for a holiday (series.json's holiday) is off the year-round schedule, and one whose
# title or day only seems to be a holiday's is on it (research/library/build.py, picked).
year_round = {(s['n'], p[3] or p[2]) for k in OTR for s in json.loads((ROOT / 'catalog' / f'{k}.json').read_text(encoding='utf-8'))['s'] for p in (e.split('|') for e in s['e'])}
for kind, stem in (('comedies', 'comedypicks'), ('classics', 'classicpicks')):
    if not (ROOT / 'research' / 'library' / f'{stem}.json.gz').exists():
        continue
    of = json.loads((ROOT / 'research' / kind / 'series.json').read_text(encoding='utf-8'))['series']
    recorded = json.loads(gzip.decompress((ROOT / 'research' / 'library' / f'{stem}.json.gz').read_bytes()))['series']
    by_hand = [(n, which, day) for n, c in of.items() for which, day in c.get('holiday', {}).items()]
    never = [f'{n} {which}' for n, which, _ in by_hand if which not in {r[4] or r[3] for r in recorded.get(n, [])}]
    check(by_hand and not never, f'the {kind}: an episode kept for a holiday by hand that was never picked: {never or "none is kept by hand"}')
    amiss = [f'{n} {which}' for n, which, day in by_hand if ((n, which) in year_round) == bool(day)]
    check(not amiss, f'the {kind}: kept for a holiday by hand yet on the year-round schedule, or the other way about: {amiss}')
    print(f'the {kind}: {len(by_hand)} episodes kept for a holiday by hand, or let go by it')

# 10b. The older series' titles, without the notes on their files that the sets' names leave on them, in the function and in
# the catalogs as they stand.
NOTED = {'Eve (128-48) 29169 30m46s AFRS': 'Eve', 'The Lester Matson Matter [AFRTS]': 'The Lester Matson Matter', 'The Doubtful Dairy Matter [AFRTS': 'The Doubtful Dairy Matter',
         'Bargain in Death (aka-The Racket)': 'Bargain in Death', 'UNTITLED (aka-The Lost Ring); more': 'The Lost Ring', '(xxx) Family Prepares For Easter': 'Family Prepares For Easter',
         'Graveyard Gertie (Repeat of # 128)': 'Graveyard Gertie', "Milkman's Ring epaka-Milk Run": "Milkman's Ring", 'Stella Starr Caper (4min in middle missing)': 'Stella Starr Caper',
         'The Phantom Chase Matter - Ep 8 (no script #7 produced) (7th of 9)': 'The Phantom Chase Matter - Ep 8 (7th of 9)', '#047 - "And Hope To Die"': 'And Hope To Die', "'Try And Get It' Quiz Show": "'Try And Get It' Quiz Show",
         'TCOT Missing Heiress': 'The Case of the Missing Heiress', 'The Cinder Dick [Part 2]': 'The Cinder Dick [Part 2]', 'The Long Night (Part 1)': 'The Long Night (Part 1)', 'Beneficiary -- Death': 'Beneficiary -- Death'}
got = {t: lib.unnoted(t) for t in NOTED}
check(got == NOTED, f"unnoted: a title without its file's notes ({[(t, g) for t, g in got.items() if g != NOTED[t]]})")
noted = [(s['n'], e.split('|')[2]) for k in OTR for s in json.loads((ROOT / 'catalog' / f'{k}.json').read_text(encoding='utf-8'))['s'] for e in s['e'] if lib.unnoted(e.split('|')[2]) != e.split('|')[2]]
check(not noted, f"a title on the old-time stations with a note of its file's still on it: {noted[:5]}")

# 11. Another copy of a broadcast in the place of its set's: a dated one's in a row after its set's, with the others from the
# same item; one without a date, or one of two the same day, between the two halves of the set; another file of the same set
# where the first was; the copy of a copy where that was changed in turn; and a set made whole again before the next build.
def line(n, d=''):
    return f'{n}.mp3|1700|Story {n}|{d}'


sets = [{'i': 'dated', 'n': 'A', 'e': [line(n, f'1950-01-0{n}') for n in (1, 2, 3, 4)]}, {'i': 'undated', 'n': 'B', 'e': [line(n) for n in (5, 6, 7)]}, {'i': 'other', 'n': 'C', 'e': [line(8, '1951-01-08'), line(9, '1951-01-09'), line(99, '1951-01-09')]}]
changes = [*({'n': n, 't': f'Story {k}', 'd': d, 'was': [i, f'{k}.mp3'], 'now': [j, f'{k}b.mp3', 1710]}
             for i, j, n, k, d in (('dated', 'sound', 'A', 2, '1950-01-02'), ('undated', 'sound', 'B', 6, ''), ('other', 'other', 'C', 8, '1951-01-08'))),
           *({'n': n, 'was': [i, was], 'now': [j, now, 1720]} for i, was, j, now, n in (('sound', '2b.mp3', 'clear', '2c.mp3', 'A'), ('dated', '4.mp3', 'clear', '4c.mp3', 'A'), ('other', '9.mp3', 'clear', '9c.mp3', 'C')))]
got = lib.swapped(sets, changes)
check([(s['i'], [e.split('|')[0] for e in s['e']]) for s in got] == [('dated', ['1.mp3', '3.mp3']), ('clear', ['2c.mp3', '4c.mp3']), ('undated', ['5.mp3']), ('sound', ['6b.mp3']), ('undated', ['7.mp3']),
                                                                     ('other', ['8b.mp3']), ('clear', ['9c.mp3']), ('other', ['99.mp3'])]
      and got[1]['e'] == ['2c.mp3|1720|Story 2|1950-01-02', '4c.mp3|1720|Story 4|1950-01-04'] and got[1]['n'] == 'A', f'swapped: each copy in its place, under its title and date ({got})')
check([(s['i'], [e.split('|')[0] for e in s['e']]) for s in lib.unswapped(got, changes)] == [('dated', ['1.mp3', '3.mp3']), ('undated', ['5.mp3', '7.mp3']), ('other', ['99.mp3'])],
      f'unswapped: the sets as they were, less those whose place another took ({lib.unswapped(got, changes)})')
again = [{**x, 'secs': 1700} for x in changes]
got = [lib.unswapped(lib.swapped(sets, again), again)]
got.append(lib.swapped(got[0], again))
check(got == [sets, lib.swapped(sets, again)], f'unswapped: each recording back in its set, where the change says how long it is, and the same sets from a second build ({got})')
# A recording that was another show's goes to the one whose it is, while the other gets its own: each change is for a date.
pair = [{'i': 'set', 'n': 'A', 'e': [line(1, '1950-01-01'), line(2, '1950-01-02')]}]
moves = [{'n': 'A', 'secs': 1700, 'was': was, 'now': now, **on} for was, now, on in (
    (['set', '2.mp3'], ['clear', '2b.mp3', 1720], {}), (['clear', '2b.mp3'], ['own', '2c.mp3', 1730], {'on': '1950-01-02'}), (['set', '1.mp3'], ['clear', '2b.mp3', 1720], {'on': '1950-01-01'}))]
moves[1]['secs'] = 1720
got = lib.swapped(pair, moves)
check(sorted((s['i'], *s['e']) for s in got) == [('clear', '2b.mp3|1720|Story 1|1950-01-01'), ('own', '2c.mp3|1730|Story 2|1950-01-02')] and lib.unswapped(got, moves) == pair
      and lib.unswapped(lib.swapped(pair, moves[:1]), moves) == pair, f"swapped: another show's recording to the one whose it is, and back again ({got}, {lib.unswapped(got, moves)})")
# What an older series lacked (olderpicks.json.gz, research/comedies/pick.py --older) goes in with its item's others, by its
# date, or in a row of the item's own after the series' last; a holiday's doesn't; and a second build starts without them.
found = {'A': [['dated', '0.mp3', 1700, 'Story 0 (repeat)', '1949-12-01'], ['more', '5b.mp3', 1710, 'Story 5', '1950-01-05'], ['more', 'x.mp3', 1700, 'The Christmas Story', '1950-12-24']],
         'B': [['more', '6b.mp3', 1700, 'Story 6b', '']], 'Nobody': [['more', 'n.mp3', 1700, 'Story n', '']]}
really, lib.older_picks = lib.older_picks, lambda: {'series': found, 'now': {}, 'back': {'C': [['other', '99.mp3', 1700, 'Story 99', '1951-01-09']]}, 'undone': {}, 'twice': {}}
more, why = lib.with_older([{**s, 'e': list(s['e'])} for s in sets])
check([(s['n'], s['i'], [e.split('|')[0] for e in s['e']]) for s in more] == [('A', 'dated', ['0.mp3', '1.mp3', '2.mp3', '3.mp3', '4.mp3']), ('A', 'more', ['5b.mp3']), ('B', 'undated', ['5.mp3', '6.mp3', '7.mp3']), ('B', 'more', ['6b.mp3']), ('C', 'other', ['8.mp3', '9.mp3', '99.mp3'])]
      and more[0]['e'][0] == '0.mp3|1700|Story 0|1949-12-01' and dict(why) == {'holiday': 1}, f'with_older: what a series lacked in its place, less what waits for Christmas ({more}, {dict(why)})')
check(lib.without_older(more) == [*sets[:2], {**sets[2], 'e': sets[2]['e'][:2]}], f"without_older: the sets as they were, and without what an earlier run added ({lib.without_older(more)})")
lib.older_picks = really
tried = 0
for key in lib.STATIONS:
    on = {(s['i'], e.split('|')[0]): (s['n'], *e.split('|')[2:]) for s in json.loads((ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8'))['s'] for e in s['e']}
    listed = lib.swaps(key)
    gone, now = ({tuple(x[k][:2]) for x in listed} for k in ('was', 'now'))
    off = {at for x in lib.swaps(key, ('back',)) if (at := tuple(x['now'][:2])) not in now}
    check(not off & on.keys(), f"{key}: {len(off & on.keys())} copies are on the air that the list hasn't any more, such as {sorted(off & on.keys())[:2]}")
    check(not (other := lib.NOT_THE_SERIES & on.keys()), f"{key}: {len(other)} files on the air aren't their series', such as {sorted(other)[:2]}")
    for x in listed:
        tried += 1
        was, at = tuple(x['was']), tuple(x['now'][:2])
        if 'on' in x:  # what it took the place of may be another show's by now
            fits = [(v := on.get(k)) and (v[0], v[2] if len(v[2]) == 10 else '') == (x['n'], x['on']) for k in (was, at)] in ([None, True], [False, True])
        else:
            fits = was not in on and (at in gone or at in on and on[at] == (x['n'], x.get('t', on[at][1]), x.get('d', on[at][2])))
        check(fits, f"{key}: the better copy of {x['n']}'s {x['was'][1]} isn't the one on the air")
print(f'the recordings whose place another copy took: {tried}')

# 12. What makes a copy better than the one on the air (research/comedies/clearer.py): a show's copies are the files of its
# date and those of its title, but not another performance of it, another show's of that day, or a file that's been worked
# over; and it takes a copy that sounds clearly better, more so at a low bit rate, or a whole one that sounds as good.
import clearer  # noqa: E402

shows = [{'i': 'on', 'f': f, 'secs': 1770.0, 't': t, 'd': d} for f, t, d in (('1.mp3', 'The Long Walk', '1950-01-02'), ('2.mp3', 'The Red Door', '1950-01-09'), ('3.mp3', 'The Idyll of Miss Sarah Brown', ''))]
files = [['50-01-02 The Long Walk.mp3', 1770, 128], ['50-01-03 The Long Walk.mp3', 1770, 128], ['51-06-02 The Long Walk.mp3', 1770, 128], ['50-01-09 The Red Door (restored).mp3', 1770, 128],
         ['50-01-09 The Red Door.mp3', 1770, 128], ['Idyll Of Miss Jarah Brown with Garold Mohr.mp3', 1770, 128], ['A Story of Another Name.mp3', 1770, 128]]
found = clearer.held('A Series', {'index': 'A Series', 'sets': ['set']}, {'set': {'title': 'A Series', 'files': files}})
got = [[c['f'] for c in cs] for cs in clearer.matched('A Series', shows, found)]
check(got == [[files[0][0], files[1][0]], [files[4][0]], [files[5][0]]], f"clearer.py: each show's copies, by date, title and a title's words ({got})")


def sounds(clean, top=6.0):
    return {'voice': -20.0, 'floor': -20.0 - clean, 'top': top, 'clip': 0.0}


def copy(k, secs=1770):
    return {'i': 'x', 'f': f'{k}.mp3', 's': secs, 'k': k, 'x': False}


tries = [(copy(128), sounds(25), copy(128), sounds(28)), (copy(128), sounds(25), copy(128), sounds(30)), (copy(128), sounds(25), copy(32), sounds(33)), (copy(128), sounds(25), copy(32), sounds(37)),
         (copy(128, 1300), sounds(25), copy(128), sounds(25)), (copy(128, 1300), sounds(25), copy(128), sounds(20)), (copy(32), sounds(25), copy(128), None),
         (copy(128), sounds(25), copy(128, 1640), sounds(31)), (copy(128), sounds(25), copy(128, 1640), sounds(34)), (copy(128, 1810), sounds(25), copy(128, 1740), sounds(26)),
         (copy(128, 1810), sounds(25), copy(128, 1690), sounds(26)), (copy(128, 1290), sounds(25), copy(128, 825), sounds(35))]
got = [clearer.better([a, b], [x, y], 1800) for a, x, b, y in tries]
check(got == [[], [1], [], [1], [1], [], [], [], [1], [1], [], []], f'clearer.py: a copy that sounds clearly better, more so at a low bit rate or cut short, or a whole one, or one that fits the clock, about as good ({got})')
got = clearer.better([copy(128), copy(128, 1600), copy(128)], [sounds(25), sounds(33), sounds(31)], 1800)
check(got == [2, 1], f'clearer.py: a copy with all of a show goes before one that sounds a little better and lacks some of it ({got})')
got = [clearer.slot(secs) for secs in (870, 960, 1290, 1950, 3500)]
check(got == [900, 900, 1800, 1800, 3600], f"clearer.py: the room a show has, a half hour for one of 20 minutes or a slow tape's 32 ({got})")
got = [clearer.noted(f'{n}.mp3') for n in ('64-09-09 The Decoration (sl clipped end) LQ', '64-09-09 The Decoration (clipped close)', '58-06-08 The River AFRS#982', '55-05-17 The Big Squealer', '52-10-19 The Cut Price')]
check(got == [20, 4, 4, 0, 0], f"clearer.py: what a collector's note in a file's name takes off, and a title's own words don't ({got})")
got = [clearer.same({'same': share, 'later': later}) for share, later in (([0.3], []), ([0.1, 0.09], []), ([0.1, 0.02], []), ([0.05, 0.4], []), ([0.9], ['podcast']))]
check(got == [True, True, False, True, False], f'clearer.py: one broadcast by what a minute of two copies shares, at one place or at both, and no host of our own day ({got})')
got = clearer.better([copy(128), copy(128, 1915)], [sounds(25), sounds(45)], 1800)
check(got == [], f"clearer.py: a copy too long for the station's next show to wait for doesn't take the place of one that isn't ({got})")
names = [f'{n}.mp3' for n in range(40)]
got = [clearer.share(names, part, 4, str) for part in (1, 2, 3, 4)]
check(sorted(x for one in got for x in one) == sorted(names) and clearer.share(names[5:], 2, 4, str) == [x for x in got[1] if x in names[5:]],
      f"clearer.py: each machine's part of a run, whatever else has been found since ({[len(one) for one in got]})")
said = [(0.4 * k, f'w{k}') for k in range(150)]
slow = [(3 + 1.06 * t, w) for t, w in said if w not in ('w20', 'w21', 'w90')]
got = [clearer.pace(said, slow), clearer.pace(said, [(t + (30 if t > 40 else 0), w) for t, w in said]), clearer.pace(said, [(t, f'other{w}') for t, w in said])]
check(got[0] and abs(got[0] - 1.06) < 0.005 and got[1] == 1 and got[2] is None, f'clearer.py: how fast a copy runs by when its words come, whatever was cut between them ({got})')
tries = [(1770, 1860, 33, 1.05), (1770, 1860, 38, 1.05), (1770, 1860, 33, 1.0), (1900, 1770, 30, 0.93), (1420, 1590, 45, 1.11), (1770, 1690, 33, None), (1770, 1800, 30, None),
         (1428, 1590, 30, 1.034), (1579, 1895, 30, 1.07)]
got = [clearer.astray({'pace': rate}, [copy(128, a), copy(128, b)], [sounds(25), sounds(clean)], 1) for a, b, clean, rate in tries]
check(got == [True, False, False, False, True, True, False, False, True], f"clearer.py: a copy that runs slow or fast, where either copy comes nearer to a show's length at the speed of the one on the air, has to sound far better ({got})")

# 13. What an older series lacks (research/comedies/lacking.py): what the sets hold that isn't on the air under its date, or
# within two weeks of it or without one under a title like its own, on a day the series ran, and that isn't an old script
# played again. And a recording that's on the air is never added under another date, but one that's clearer takes its place
# (pick.py).
import lacking  # noqa: E402
import pick  # noqa: E402

shows = [{'i': 'on', 'f': f'{n}.mp3', 'secs': 1770.0, 't': t, 'd': d, 'year': True, 'now': ('on', f'{n}.mp3', 1770)}
         for n, (t, d) in enumerate((('The Long Walk', '1950-01-02'), ('The Red Door', '1950-01-09'), ('A Man of Iron', ''), ('The Quiet Town', '1950-03-06')))]
FILES = {'50-01-09 The Crimson Door': None, '50-01-16 The Long Walk': 'on the air', '50-02-06 The Man of Iron': 'on the air', '50-02-13 The Salt Marsh': '', '50-02-21 Somebody Else': "another's, by its day",
         '50-12-25 The Christmas Tree': '', '51-03-05 The Quiet Town': 'played again', '52-03-03 The Quiet Town': ''}
lacking.aired = lambda: {'A Series': shows}
cfg = {'index': [], 'sets': {'a-set': None}, 'years': [1949, 1952], 'minutes': [['1949', 20, 40]], 'days': [['1949-01-01', '1952-12-31', [0]]], 'repeats': [['1951-01-01', '1951-12-31']], 'off': 1}
rows = lacking.lacks('A Series', cfg, {'a-set': {'title': 'A Series', 'files': [[f'A Series {n}.mp3', 1770, 64] for n in FILES]}})
got = {f"{b['d'][2:]} {b['t']}": why for why, b, _ in rows}
check(got == {n: why for n, why in FILES.items() if why is not None}, f'lacking.py: what a series lacks, and why the rest is no loss ({got})')
check([b['t'] for why, b, _ in rows if not why and lacking.holiday(b)] == ['The Christmas Tree'], 'lacking.py: of those, the one that waits for Christmas')
# The other copies of a show on the air are to be heard where series.json doubts it (hear), under the dates it puts right and
# without the files it skips, as those of a show that's lacking are; and one that it names under through is heard right through.
import through  # noqa: E402

was = lacking.clearer.held, lacking.clearer.config
lacking.clearer.held = lambda *_: [{'i': 'b-set', 'f': f, 's': 1770, 'k': 64, 't': 'Unknown', 'd': '1950-01-02', 'x': False} for f in ('a.mp3', 'b.mp3', 'c.mp3')]
lacking.clearer.config = lambda: {'A Series': {}}
its = lacking.kept('A Series', {**cfg, 'hear': ['1950-01-02', '1950-01-09'], 'dates': {'b-set/b.mp3': '1950-01-09'}, 'skip': [['b-set', 'c.mp3']]}, {'a-set': {'title': 'A Series', 'files': [['A Series 50-02-13 The Salt Marsh.mp3', 1770, 64]]}})
lacking.clearer.held, lacking.clearer.config = was
got = {b['d']: [c['f'] for c in b['c'] if c['i'] == 'b-set'] for b in its if 'air' in b and len(b['c']) > 1}
check(got == {'1950-01-02': ['a.mp3'], '1950-01-09': ['b.mp3']}, f'lacking.py: the other copies of two shows on the air, one with its date put right and one skipped: {got}')
was = through.copies.series, through.copies.STEM
through.copies.series, through.copies.STEM = lambda: {'A Series': {'through': ['1950-01-09', 'A Man of Iron']}}, 'older'
got = {f for _, f in through.picked({(e['i'], e['f']): ('A Series', e['d'], e['t']) for e in shows}, {(e['i'], e['f']): 1770 for e in shows}) if f in {e['f'] for e in shows}}
through.copies.series, through.copies.STEM = was
check(got == {'1.mp3', '2.mp3'}, f'through.py: the shows on the air that series.json asks for, by date or title: {got}')


def told(d, t, words, clean, air=False):
    """A broadcast as pick.py has it once it's heard: its one copy, how that sounds and what's said in it."""
    c = {'i': 'on' if air else 'a-set', 'f': f'{d}.mp3', 's': 1770, 'k': 64, 'x': False}
    h = {'n': 0, 'says': 1, 'words': [200, 120], 'later': False, 'modern': [], 'sketch': [alike.sketch(words), alike.sketch(words)]}
    return {'b': {'d': d, 'n': 0, 't': t, 'c': [c], 'slot': 1800, **({'air': 'year'} if air else {})}, 'cs': [c], 'qs': [sounds(clean)], 'heard': [h], 'clear': {0}, 'whole': {0}}


rows = [told('1950-01-02', 'The Long Walk', 'he walked a long way over the hills that night', 20, air=True), told('1951-06-04', 'Over the Hills', 'he walked a long way over the hills that night', 32),
        told('1951-06-11', 'The Salt Marsh', 'nobody goes near the salt marsh after dark any more', 25)]
out, twins, _ = pick.settled(rows)
check(out == {0: (1, 0), 2: (2, 0)} and twins == {1: 0} and pick.clearer_one(rows[0], rows[1], 0) and not pick.clearer_one(rows[1], rows[0], 0),
      f"pick.py: a show on the air found again under another date stays under its own, from the clearer copy, and a new one is added ({out}, {twins})")
twins = pick.settled(rows, same=[('1950-01-02', '1951-06-11')])[1]
check(twins == {1: 0, 2: 0}, f'pick.py: a new show that series.json says is one on the air (twins) is left out ({twins})')
# Of two shows on the air that are one recording, the later comes off, and the earlier plays from the better of the two
# copies; unless the later has a recording of its own among its other copies, which then plays under its name (hear and wrong
# in series.json have those listened to). The build leaves out what comes off, and the swaps of it.
HILLS, MARSH, known = 'he walked a long way over the hills that night', 'nobody goes near the salt marsh after dark any more', {}


def on_air(d, t, *recordings):
    """A show on the air as lacking.kept() gives it, its own copy first, with what was heard of each: (file, words, how clean)."""
    known.update({('on', f): {'q': sounds(clean), 'h': {'says': 1, 'words': [200, 120], 'later': False, 'modern': [], 'sketch': [alike.sketch(words)] * 2}, 't': 0} for f, words, clean in recordings})
    return {'d': d, 'n': 0, 't': t, 'c': [{'i': 'on', 'f': f, 's': 1770, 'k': 64, 't': t, 'x': False, 'tag': ''} for f, *_ in recordings], 'slot': 1800, 'air': 'year', 'own': ['on', recordings[0][0], 1770, t, d]}


bs = [on_air('1950-01-02', 'The Long Walk', ('a.mp3', HILLS, 20)), on_air('1950-02-06', 'Over the Hills', ('b.mp3', HILLS, 32)), on_air('1950-03-06', 'The Salt Marsh', ('c.mp3', HILLS, 20), ('d.mp3', MARSH, 25))]
was = pick.copies.WHICH, pick.copies.series, pick.copies.found, pick.hear.before, lacking.kept
pick.copies.WHICH, pick.copies.series, pick.copies.found, pick.hear.before, lacking.kept = 'older', lambda: {'A Series': {}}, dict, lambda: (known, {}), lambda *_: bs
_, _, now, off = pick.picks()
pick.copies.WHICH, pick.copies.series, pick.copies.found, pick.hear.before, lacking.kept = was
check(now == {'A Series': [['on', 'a.mp3', 1770, 'on', 'b.mp3', 1770, '1950-01-02'], ['on', 'c.mp3', 1770, 'on', 'd.mp3', 1770, '1950-03-06']]} and off == {'A Series': [['on', 'b.mp3', 1770, 'Over the Hills', '1950-02-06']]},
      f"pick.py: of two shows on the air from one recording the later comes off, but for one with its own ({dict(now)}, {dict(off)})")
really, lib.older_picks = lib.older_picks, lambda: {'series': {}, 'now': {'Suspense': [['set', '1.mp3', 1770, 'on', '1b.mp3', 1770, ''], ['on', '1b.mp3', 1770, 'on', '1c.mp3', 1770, ''], ['set', '2.mp3', 1770, 'on', '1b.mp3', 1770, '']]},
                                                         'back': {}, 'undone': {}, 'twice': {'Suspense': [['set', '1.mp3', 1770, 'One', '1950-01-02']]}}
ours = [[x['was'], x['now'][:2]] for parts in (('year',), ('back', 'year')) for x in lib.swaps('midnight', parts) if x['now'][1] in ('1b.mp3', '1c.mp3')]
check(ours == [[['set', '2.mp3'], ['on', '1b.mp3']], [['set', '1.mp3'], ['on', '1b.mp3']], [['on', '1b.mp3'], ['on', '1c.mp3']], [['set', '2.mp3'], ['on', '1b.mp3']]],
      f"swaps: none for a show that comes off, but where the last build's are undone ({ours})")
# The better copy of the two is often the later show's own file, so once it plays under the earlier's name a build and a
# picking have to know the one from the other: by title and date.
lib.older_picks = lambda: {'series': {}, 'now': {'Suspense': [['on', 'a.mp3', 1770, 'on', 'b.mp3', 1765, '1950-01-02']]}, 'back': {}, 'undone': {}, 'twice': {'Suspense': [['on', 'b.mp3', 1765, 'Over the Hills', '1950-02-06']]}}
sets, builds = [{'i': 'on', 'n': 'Suspense', 'e': ['a.mp3|1770|The Long Walk|1950-01-02', 'b.mp3|1765|Over the Hills|1950-02-06']}], []
for _ in range(2):
    mine = [[x for x in lib.swaps('midnight', parts) if x['n'] == 'Suspense' and x['was'][0] == 'on'] for parts in (('back', 'year'), ('year',))]
    builds.append(lib.swapped(lib.unswapped(lib.without_older(builds[-1] if builds else sets), mine[0]), mine[1]))
check(builds == [[{'i': 'on', 'n': 'Suspense', 'e': ['b.mp3|1765|The Long Walk|1950-01-02']}]] * 2, f"a show that comes off, whose file plays under the other's name, once built and once built again ({builds})")
lib.older_picks = really

print(f'{len(fails)} FAILURES' if fails else 'ALL BUILDER TESTS PASSED')
sys.exit(1 if fails else 0)
