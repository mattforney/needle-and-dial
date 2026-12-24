#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Promos (Matt's calls of 7 Dec 2026): python3 tools/test_promos.py

tools/promos.py works out when each station's lines may air, week by week, and the engine plays them in those windows
(src/engine.js promoPass, checked in tools/test_engine.js). Here: the Christmas lines' windows in the holiday weeks, the
openers' week, a block week's lines from a stand-in week's nights (the evening blocks, the marathons with their series,
the writer of the week, Johnny Dollar's serial, the Lone Ranger), that every line and name the windows can ask for
is in tools/voices/scripts.txt for its station, in every zone where it names a time, and that every promo fits a
station break, with its opener or its longest name joined to it (the built page's takes: python3 tools/build.py first).
"""
import datetime
import json
import re

import blocks
import promos
import ndlib
from ndlib import ROOT, date_week, week_start

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL ' + what)


E = blocks.EASTERN


def at(k, ymd, hhmm='00:00'):
    """Seconds into week k of an Eastern date and time."""
    d = datetime.datetime.fromisoformat(f'{ymd}T{hhmm}').replace(tzinfo=E)
    return round((d - week_start(k)).total_seconds())


def wins(w, key, line=None):
    return [x for x in w['s'].get(key, []) if line is None or x[2] == line]


# Christmas: the week of 14 Dec carries every Christmas line all week; the 21st's ends each at its moment
k = date_week('2026-12-14')
w = promos.windows(k, {})
L = round((week_start(k + 1) - week_start(k)).total_seconds())
check(w['from'] == '2026-12-14', 'a week\'s windows name its Monday')
for key in ('whodunit', 'midnight', 'saddle', 'laugh', 'storytime', 'gramophone', 'nocturne', 'jukebox'):
    check(wins(w, key, 'season') == [[0, L, 'season', '', 0]], f'{key}: its seasonal line all week of 14 Dec')
for key, line in (('rocket', 'serials'), ('rocket', 'science'), ('storytime', 'carol'), ('mission', 'apollo')):
    check(wins(w, key, line) == [[0, L, line, '', 0]], f'{key}: {line} all week of 14 Dec')
check(not wins(w, 'tapers'), 'no New Year\'s lines before 26 Dec')
check(not any(x[2].endswith('-greeting') for ws in w['s'].values() for x in ws), 'no greetings in the week of 14 Dec')
k = date_week('2026-12-21')
w = promos.windows(k, {})
check(wins(w, 'rocket', 'serials') == [[0, at(k, '2026-12-24', '16:00'), 'serials', '', 0]], 'the serials\' line until the first of them airs on Christmas Eve')
check(wins(w, 'storytime', 'carol') == [[0, at(k, '2026-12-24', '18:00'), 'carol', '', 0]], 'A Christmas Carol\'s line until 6 PM on Christmas Eve')
check(wins(w, 'mission', 'apollo') == [[0, at(k, '2026-12-24', '19:11'), 'apollo', '', 0]], 'Apollo 8\'s line until 7:11 PM on Christmas Eve')
check(wins(w, 'jukebox', 'season') == [[0, at(k, '2026-12-26'), 'season', '', 0]], 'the Jukebox\'s line through Christmas Day')
check(wins(w, 'tapers', 'nye') == [[at(k, '2026-12-26'), at(k, '2026-12-28'), 'nye', '', 0]], 'the New Year\'s Eve concert\'s line from 26 Dec')
# The greetings (Matt's calls of 9 Dec): every station's Christmas greeting on Christmas Eve and Day in all four zones,
# each station with a voice (one waiting for its announcer has none to air: promos.VOICED; nor have 840's two yet)
keys = [x['key'] for x in json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))['stations'] if x['key'] in promos.VOICED and x['key'] not in promos.NO_GREETINGS]
check(len(keys) >= 13 and set(promos.STATION_KEYS) - set(keys) <= {'wemp', 'kotw'}, f'the voiced stations: {keys}')
for key in keys:
    check(wins(w, key, 'christmas-greeting') == [[at(k, '2026-12-24', '06:00'), at(k, '2026-12-26', '03:00'), 'christmas-greeting', '', 0]],
          f'{key}: its Christmas greeting from 6 AM Eastern on Christmas Eve to midnight Pacific on Christmas Day')
    check(not wins(w, key, 'newyear-greeting'), f'{key}: no New Year\'s greeting in Christmas week')

# The week before the blocks: the lines without a day of their own, after the opener; the seasonal lines to 30 Dec
k = date_week('2026-12-28')
w = promos.windows(k, {})
L = round((week_start(k + 1) - week_start(k)).total_seconds())
check(wins(w, 'whodunit', 'season') == [[0, at(k, '2026-12-31'), 'season', '', 0]], 'the seasonal lines through 30 Dec')
check(wins(w, 'tapers', 'nye') == [[0, at(k, '2026-12-31', '21:00'), 'nye', '', 0]] and wins(w, 'tapers', 'newyear') == [[0, at(k, '2027-01-01', '20:00'), 'newyear', '', 0]],
      'the New Year\'s concerts\' lines until 9 PM on the 31st and 8 PM on the 1st')
for key in keys:
    check(wins(w, key, 'newyear-greeting') == [[at(k, '2026-12-31', '06:00'), at(k, '2027-01-02', '03:00'), 'newyear-greeting', '', 0]],
          f'{key}: its New Year\'s greeting from 6 AM Eastern on New Year\'s Eve to midnight Pacific on New Year\'s Day')
    check(not wins(w, key, 'christmas-greeting'), f'{key}: no Christmas greeting after Christmas week')
opened = sorted((key, x[2]) for key in w['s'] for x in w['s'][key] if x[4])
check(opened == sorted([(k2, ln) for k2, lines in promos.OPENED.items() for ln in lines] + [('gramophone', 'sacred')]), f'the opened lines in the week of 28 Dec: {opened}')
check(not wins(w, 'whodunit', 'tonight') and not wins(w, 'storytime', 'mysteries'), 'no line with a day of its own before the blocks')

# A block week, from a stand-in week's nights
k = date_week(blocks.START)
night = lambda d, hhmm, eps, **kw: {'a': at(k, d, hhmm), 'e': at(k, d, hhmm) + 3600, 'x': at(k, d, hhmm) + 3600, 'p': eps, **kw}  # noqa: E731
jd = lambda d: {'i': 'jd', 'n': 'Yours Truly, Johnny Dollar', 'e': 'x', 'at': at(k, d, '20:00')}  # noqa: E731
days = ['2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07', '2027-01-08']
cat = {'whodunit': {'n': [night(d, '19:00', [jd(d)]) for d in days] + [night('2027-01-09', '13:00', [{'i': 'x', 'n': 'Dragnet', 'e': 'x'}]),
                                                                          night('2027-01-10', '13:00', [{'i': 'x', 'n': "Mr. Keen, Tracer of Lost Persons", 'e': 'x'}])]},
       'saddle': {'n': [night('2027-01-05', '17:00', [{'i': 'x', 'n': 'Hopalong Cassidy', 'e': 'x'}]),
                        night('2027-01-08', '17:00', [{'i': 'x', 'n': 'The Lone Ranger', 'e': 'x', 'at': at(k, '2027-01-08', '19:30')}])]},
       'storytime': {'n': [{'a': at(k, '2027-01-10', '21:00'), 'e': 0, 'x': 0, 'g': 'author', 'p': [{'i': 'x', 'n': 'Jacob & Wilhelm Grimm', 'e': 'x', 's': 0}]}]},
       'gramophone': {'w': [[at(k, '2027-01-10', '08:00'), at(k, '2027-01-10', '09:00')]]}}
w = promos.windows(k, cat)
L = round((week_start(k + 1) - week_start(k)).total_seconds())
check(wins(w, 'whodunit', 'tonight') == [[at(k, d, '06:00'), at(k, d, '19:00'), 'tonight', '', 0] for d in days], 'a tonight line from 6 AM until its block, on the days it plays')
check(wins(w, 'whodunit', 'saturday') == [[0, at(k, '2027-01-09', '13:00'), 'saturday', 'dragnet', 0]]
      and wins(w, 'whodunit', 'sunday') == [[0, at(k, '2027-01-10', '13:00'), 'sunday', 'mr-keen-tracer-of-lost-persons', 0]], 'the marathon lines until their start, with their series')
check(wins(w, 'whodunit', 'dollar') == [[0, at(k, '2027-01-08', '20:00'), 'dollar', '', 0]], 'Johnny Dollar\'s line in a week of all five weeknights, until Friday\'s')
cat['whodunit']['n'][2]['p'] = []
check(not wins(promos.windows(k, cat), 'whodunit', 'dollar'), 'no Johnny Dollar line in a week missing a weeknight')
check(wins(w, 'saddle', 'buckaroos') == [[at(k, d, '06:00'), at(k, d, '17:00'), 'buckaroos', '', 0] for d in ('2027-01-05', '2027-01-08')], 'the children\'s hours\' line on their days')
check(wins(w, 'saddle', 'ranger') == [[at(k, '2027-01-08', '06:00'), at(k, '2027-01-08', '19:30'), 'ranger', '', 0]], 'the Lone Ranger\'s line on the days he rides, until 7:30')
check(not wins(w, 'saddle', 'tonight'), 'no tonight line on a day its block plays nothing')
check(wins(w, 'storytime', 'writer') == [[0, at(k, '2027-01-10', '21:00'), 'writer', 'jacob-and-wilhelm-grimm', 0]], 'the writer of the week until Sunday\'s hour')
check(wins(w, 'gramophone', 'sacred') == [[0, at(k, '2027-01-10', '08:00'), 'sacred', '', 1], [at(k, '2027-01-10', '09:00'), L, 'sacred', '', 0]],
      'the sacred hour\'s line opened until its first hour, then on its own')
check(not wins(w, 'midnight'), 'no lines for a station whose week has no nights')

# Every line and name the windows can ask for is recorded for its station
lines, names, zoned, opener = {}, {}, {}, set()
key = None
for raw in (ROOT / 'tools' / 'voices' / 'scripts.txt').read_text(encoding='utf-8').split('\n'):
    m = re.match(r'== (\w+) ', raw)
    if m:
        key = m.group(1)
    m = re.match(r'promo ([a-z0-9-]+)(?: (et|ct|mt|pt))?:', raw)
    if m:
        lines.setdefault(key, set()).add(m.group(1))
        if m.group(2):
            zoned.setdefault((key, m.group(1)), set()).add(m.group(2))
    m = re.match(r'name ([a-z0-9-]+):', raw)
    if m:
        names.setdefault(key, set()).add(m.group(1))
    if raw.startswith('opener:'):
        opener.add(key)
asked = {('whodunit', 'season'), ('whodunit', 'shows'), ('whodunit', 'tonight'), ('whodunit', 'dollar'), ('whodunit', 'saturday'), ('whodunit', 'sunday')}
for kk in (date_week('2026-12-14'), date_week('2026-12-21'), date_week('2026-12-28')):
    for st, ws in promos.windows(kk, {})['s'].items():
        asked |= {(st, x[2]) for x in ws}
        if any(x[4] for x in ws):
            check(st in opener, f'{st}: an opened line but no opener in the scripts')
for st, ln in sorted(asked | {(s, x) for s in ('midnight', 'rocket', 'saddle', 'laugh') for x in ('shows', 'tonight', 'saturday', 'sunday')}
                     | {('rocket', 'cadets'), ('saddle', 'buckaroos'), ('saddle', 'ranger'), ('storytime', 'writer'), ('storytime', 'mysteries'), ('gramophone', 'sacred')}):
    check(ln in lines.get(st, set()), f'{st}: no "promo {ln}" line in the scripts')
for (st, ln), zs in zoned.items():
    check(zs == {'et', 'ct', 'mt', 'pt'}, f'{st} promo-{ln}: a take for every zone ({sorted(zs)})')
for st in blocks.CFG['prime']:
    lib = json.loads((ROOT / 'catalog' / f'{st}.json').read_text(encoding='utf-8'))
    S = blocks.series(st, lib)
    keep = blocks.slot_only(st, S)
    want = {promos.slug(S[n]['show']) for n, x in S.items() if n not in keep and blocks._marathon_hours(len(x['eps']))}
    check(want <= names.get(st, set()), f'{st}: marathon series with no name recorded: {sorted(want - names.get(st, set()))[:5]}')
lib = json.loads((ROOT / 'catalog' / 'storytime.json').read_text(encoding='utf-8'))
want = {promos.slug(a) for a in blocks.writers(lib)}
check(want <= names.get('storytime', set()), f'storytime: writers with no name recorded: {sorted(want - names.get("storytime", set()))[:5]}')

# Every promo fits a station break (7 Dec 2026: the Gramophone's opener and its sacred-hour line ran 9.8 to 10 s, so
# the line would never have aired). A break holds BREAK - GAP seconds for the take and its tail (src/engine.js
# annFits), and a promo with an opener or a name is its recordings joined PROMO_JOIN apart (promoTake). Each take, in
# every zone: alone; after the opener, where a week gives its line one; and before the station's longest name, where
# the line ends in a colon, so any week's series or writer fits. A shorter break, as some between programs are, plays
# the sweeper instead, as meant. The takes' lengths are the page's own (python3 tools/build.py first, as CI does).
eng = ndlib.engine_source()
JOIN, TAIL = (float(re.search(rf'\b{n} = ([\d.]+)', eng).group(1)) for n in ('PROMO_JOIN', 'ANN_TAIL'))
ROOM = ndlib.BREAK - ndlib.GAP
page = ROOT / 'dist' / 'index.html'
check(page.exists(), 'dist/index.html: build the page first (python3 tools/build.py)')
ann = json.loads(page.read_text(encoding='utf-8').split('<script id="announcements"', 1)[1].split('>', 1)[1].split('</script>', 1)[0]) if page.exists() else {}
colon, key = set(), None
for raw in (ROOT / 'tools' / 'voices' / 'scripts.txt').read_text(encoding='utf-8').split('\n'):
    m = re.match(r'== (\w+) ', raw)
    if m:
        key = m.group(1)
    m = re.match(r'promo ([a-z0-9-]+)(?: (?:et|ct|mt|pt))?: (.*)$', raw)
    if m and m.group(2).rstrip().endswith(':'):
        colon.add((key, m.group(1)))
opened = {(st, x[2]) for st, ws in promos.windows(date_week(blocks.START) - 1, {})['s'].items() for x in ws if x[4]}


def joined(parts):
    at = 0
    for i, c in enumerate(parts):
        at = (at + JOIN - (c.get('v0') or 0) if i else 0) + c['end']
    return at


fit = 0
for st, a in ann.items():
    op, nms = (a.get('opener') or [None])[0], a.get('names') or []
    for c in a.get('promo') or []:
        ways = [('', [c])]
        if (st, c['p']) in opened:
            check(op is not None, f'{st}: {c["id"]} follows an opener, and there is no opener take')
            ways += [('the opener + ', [op, c])] if op else []
        if (st, c['p']) in colon and nms:
            ways = [(pre, parts + [max(nms, key=lambda n: joined(parts + [n]))]) for pre, parts in ways]
        for pre, parts in ways:
            s = joined(parts) + TAIL
            fit += 1
            check(s <= ROOM + 1e-9, f'{st}: {pre}{c["id"]}{" + " + parts[-1]["id"] if len(parts) > 1 and parts[-1] is not c else ""}'
                  f' runs {s:.2f} s with its tail, past the {ROOM} s a station break holds')
check(fit > 100, f'only {fit} promos measured against a station break')

print(f'{len(fails)} FAILURES' if fails else 'ALL PROMO CHECKS PASSED')
raise SystemExit(1 if fails else 0)
