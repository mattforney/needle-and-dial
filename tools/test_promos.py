#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Promos (the owner's calls of 7 Dec 2026): python3 tools/test_promos.py

tools/promos.py works out when each station's lines may air, week by week, and the engine plays them in those windows
(src/engine.js promoPass, checked in tools/test_engine.js). Here: the Christmas lines' windows in the holiday weeks, the
openers' week, Easter's in the year its catalog is for, a block week's lines from a stand-in week's nights (the evening blocks, the marathons with their series,
the writer of the week, Johnny Dollar's serial, the shows with an hour of their own), that every line and name the windows can ask for
is in tools/voices/scripts.txt for its station, in every zone where it names a time, that every take on the air says its
line there, and that every promo fits a station break, with its opener or its longest name joined to it (the built page's
takes: python3 tools/build.py first).
"""
import datetime
import json
import pathlib
import re
import sys

import blocks
import promos
import ndlib
from ndlib import ROOT, date_week, week_start

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'voices'))
import package  # noqa: E402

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
# The greetings (the owner's calls of 9 Dec): every station's Christmas greeting on Christmas Eve and Day in all four zones,
# each station with a voice (one waiting for its announcer has none to air: promos.VOICED; nor have 840's two yet, or the
# AM and FM pirates and the shops' tapes, which start after the holidays)
keys = [x['key'] for x in json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))['stations'] if x['key'] in promos.VOICED and x['key'] not in promos.NO_GREETINGS]
check(len(keys) >= 13 and set(promos.STATION_KEYS) - set(keys) <= {'wemp', 'kotw', 'am558', 'fm879', 'fm945', 'am1562', 'shoppers'}, f'the voiced stations: {keys}')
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

# Easter, in the year its catalog is built for: each station's line from the Monday before until the first of its Easter
# Sunday programs, or the one it names, and every station's greeting from 6 AM Eastern on Easter Sunday to midnight Pacific;
# 840's two by 1999's Easter, a week later
if promos.EASTER.exists():
    firsts = promos.easter_firsts(json.loads(promos.EASTER.read_text(encoding='utf-8')))
    theirs = next(iter(firsts.values()))[0]
    check(set(promos.EASTER_NAMES) <= set(firsts), f'the programs those lines name are on Easter Sunday: {sorted(set(promos.EASTER_NAMES) - set(firsts))}')
    check(not set(promos.EASTER_840) & set(firsts) and all(day - theirs == datetime.timedelta(days=7) for day, _ in promos.EASTER_840.values()), f"840's Easter is a week after {theirs}: {promos.EASTER_840}")
    firsts.update(promos.EASTER_840)
    for key in promos.STATION_KEYS:
        day, until = firsts.get(key, (theirs, 24))
        monday = day - datetime.timedelta(days=6)
        k = date_week(monday.isoformat())
        w, before, after = (promos.windows(k + n, {}) for n in (0, -1, 1))
        L = round((week_start(k + 1) - week_start(k)).total_seconds())
        check(monday.weekday() == 0 and w['from'] == monday.isoformat(), f'{key}: Easter Sunday ends its week: {day}')
        want = [[0, round(at(k, day.isoformat()) + until * 3600), 'easter', '', 0]] if promos.has_line(key, 'easter') and until < 24 else []
        check(wins(w, key, 'easter') == want, f'{key}: its Easter line from Monday until the first of its Easter Sunday programs, or the one it names: {wins(w, key, "easter")}')
        greets = promos.has_line(key, 'easter-greeting')
        check(wins(w, key, 'easter-greeting') == ([[at(k, day.isoformat(), '06:00'), L, 'easter-greeting', '', 0]] if greets else [])
              and wins(after, key, 'easter-greeting') == ([[0, 3 * 3600, 'easter-greeting', '', 0]] if greets else []),
              f'{key}: its Easter greeting from 6 AM Eastern on Easter Sunday to midnight Pacific')
        check(not wins(before, key, 'easter') and not wins(after, key, 'easter') and not wins(before, key, 'easter-greeting'), f'{key}: no Easter line in another week')

# A block week, from a stand-in week's nights
k = date_week(blocks.START)
night = lambda d, hhmm, eps, **kw: {'a': at(k, d, hhmm), 'e': at(k, d, hhmm) + 3600, 'x': at(k, d, hhmm) + 3600, 'p': eps, **kw}  # noqa: E731
jd = lambda d: {'i': 'jd', 'n': 'Yours Truly, Johnny Dollar', 'e': 'x', 'at': at(k, d, '20:00')}  # noqa: E731
days = ['2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07', '2027-01-08']
at_mark = lambda d, hhmm, name: {'i': 'x', 'n': name, 'e': 'x', 'at': at(k, d, hhmm)}  # noqa: E731
cat = {'whodunit': {'n': [night(d, '18:00', [jd(d)] + [at_mark(d, '20:30', 'Sherlock Holmes')] * (d == days[0])) for d in days]
                    + [night(days[0], '17:00', [at_mark(days[0], '17:00', 'Perry Mason')]), night('2027-01-09', '13:00', [{'i': 'x', 'n': 'Dragnet', 'e': 'x'}]),
                       night('2027-01-10', '13:00', [{'i': 'x', 'n': "Mr. Keen, Tracer of Lost Persons", 'e': 'x'}])]},
       'saddle': {'n': [night('2027-01-05', '17:00', [{'i': 'x', 'n': 'Hopalong Cassidy', 'e': 'x'}]),
                        night('2027-01-08', '17:00', [{'i': 'x', 'n': 'The Lone Ranger', 'e': 'x', 'at': at(k, '2027-01-08', '19:30')}])]},
       'midnight': {'n': [night(days[1], '17:00', [{'i': 'x', 'n': 'Chandu the Magician', 'e': 'x'}]), night('2027-01-10', '17:00', [at_mark('2027-01-10', '17:30', 'The Shadow')])]},
       'rocket': {'n': [night(days[0], '17:00', [at_mark(days[0], '17:15', 'The Adventures of Superman')]), night(days[1], '17:00', [{'i': 'x', 'n': 'Space Patrol', 'e': 'x'}])]},
       'laugh': {'n': [night('2027-01-06', '17:00', [{'i': 'x', 'n': 'Easy Aces', 'e': 'x'}]), night('2027-01-06', '19:00', [{'i': 'x', 'n': 'Duffy\'s Tavern', 'e': 'x'}])]},
       'storytime': {'n': [{'a': at(k, '2027-01-10', '21:00'), 'e': 0, 'x': 0, 'g': 'author', 'p': [{'i': 'x', 'n': 'Jacob & Wilhelm Grimm', 'e': 'x', 's': 0}]}]},
       'gramophone': {'w': [[at(k, '2027-01-10', '08:00'), at(k, '2027-01-10', '09:00')]]}}
for key, named in promos.MORE.items():  # the rotation's
    cat[key]['s'] = [{'i': 'x', 'n': n, 'e': []} for n in named]
w = promos.windows(k, cat)
L = round((week_start(k + 1) - week_start(k)).total_seconds())
check(wins(w, 'whodunit', 'tonight') == [[at(k, d, '06:00'), at(k, d, '18:00'), 'tonight', '', 0] for d in days], 'a tonight line from 6 AM until its block, on the days it plays')
check(wins(w, 'whodunit', 'saturday') == [[0, at(k, '2027-01-09', '13:00'), 'saturday', 'dragnet', 0]]
      and wins(w, 'whodunit', 'sunday') == [[0, at(k, '2027-01-10', '13:00'), 'sunday', 'mr-keen-tracer-of-lost-persons', 0]], 'the marathon lines until their start, with their series')
check(wins(w, 'whodunit', 'dollar') == [[0, at(k, '2027-01-08', '20:00'), 'dollar', '', 0]], 'Johnny Dollar\'s line in a week of all five weeknights, until Friday\'s')
cat['whodunit']['n'][2]['p'] = []
check(not wins(promos.windows(k, cat), 'whodunit', 'dollar'), 'no Johnny Dollar line in a week missing a weeknight')
check(wins(w, 'saddle', 'buckaroos') == [[at(k, d, '06:00'), at(k, d, '17:00'), 'buckaroos', '', 0] for d in ('2027-01-05', '2027-01-08')], 'the children\'s hours\' line on their days')
check(wins(w, 'saddle', 'ranger') == [[at(k, '2027-01-08', '06:00'), at(k, '2027-01-08', '19:30'), 'ranger', '', 0]], 'the Lone Ranger\'s line on the days he rides, until 7:30')
check(not wins(w, 'saddle', 'tonight'), 'no tonight line on a day its block plays nothing')
check(wins(w, 'whodunit', 'chapters') == [[at(k, days[0], '06:00'), at(k, days[0], '17:00'), 'chapters', '', 0]]
      and wins(w, 'whodunit', 'holmes') == [[at(k, days[0], '06:00'), at(k, days[0], '20:30'), 'holmes', '', 0]], 'the detective serials\' line until 5 PM, and Sherlock Holmes\'s until 8:30')
check([x for x in wins(w, 'midnight') if x[:2] != [0, L]] == [[at(k, days[1], '06:00'), at(k, days[1], '17:00'), 'chandu', '', 0], [at(k, '2027-01-10', '06:00'), at(k, '2027-01-10', '17:30'), 'shadow', '', 0]],
      'Midnight\'s 5 PM hour: Chandu\'s line on his days, and The Shadow\'s on Sunday until 5:30')
check(wins(w, 'rocket', 'cadets') == [[at(k, d, '06:00'), at(k, d, '17:00'), 'cadets', '', 0] for d in days[:2]]
      and wins(w, 'rocket', 'superman') == [[at(k, days[0], '06:00'), at(k, days[0], '17:15'), 'superman', '', 0]], 'Superman\'s line on the days he\'s on, until 5:15')
check(wins(w, 'laugh', 'quarters') == [[at(k, '2027-01-06', '06:00'), at(k, '2027-01-06', '17:00'), 'quarters', '', 0]]
      and wins(w, 'laugh', 'tonight') == [[at(k, '2027-01-06', '06:00'), at(k, '2027-01-06', '19:00'), 'tonight', '', 0]], 'the daily quarter hours\' line until 5 PM, and the evening\'s until 7')
for key in promos.MORE:
    check([x[2] for x in wins(w, key) if x[:2] == [0, L] and x[2] != 'science'] == ['shows', 'more'], f'{key}: its two lines of its shows, all week')
    cat[key]['s'].pop()
    check(not wins(promos.windows(k, cat), key, 'more'), f'{key}: no second line in a week without a show it names')
check(wins(w, 'storytime', 'writer') == [[0, at(k, '2027-01-10', '21:00'), 'writer', 'jacob-and-wilhelm-grimm', 0]], 'the writer of the week until Sunday\'s hour')
check(wins(w, 'gramophone', 'sacred') == [[0, at(k, '2027-01-10', '08:00'), 'sacred', '', 1], [at(k, '2027-01-10', '09:00'), L, 'sacred', '', 0]],
      'the sacred hour\'s line opened until its first hour, then on its own')
cat['midnight']['n'] = []
check(not wins(promos.windows(k, cat), 'midnight'), 'no lines for a station whose week has no nights')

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
    m = re.match(r'name ([a-z0-9-]+): (.*)', raw)
    if m:
        names.setdefault(key, {})[m.group(1)] = m.group(2)
    if raw.startswith('opener:'):
        opener.add(key)
asked = {('whodunit', 'season'), ('whodunit', 'shows'), ('whodunit', 'tonight'), ('whodunit', 'dollar'), ('whodunit', 'saturday'), ('whodunit', 'sunday')}
for kk in (date_week('2026-12-14'), date_week('2026-12-21'), date_week('2026-12-28')):
    for st, ws in promos.windows(kk, {})['s'].items():
        asked |= {(st, x[2]) for x in ws}
        if any(x[4] for x in ws):
            check(st in opener, f'{st}: an opened line but no opener in the scripts')
early = {(s, x) for s, line in promos.EARLY.items() for x in (line.values() if isinstance(line, dict) else [line])}
for st, ln in sorted(asked | early | {(s, x) for s in blocks.CFG['prime'] for x in ('shows', 'more', 'tonight', 'saturday', 'sunday')}
                     | {(s, x) for s, of in promos.KNOWN.items() for x in of.values()} | {('storytime', 'writer'), ('storytime', 'mysteries'), ('gramophone', 'sacred')}):
    check(ln in lines.get(st, set()), f'{st}: no "promo {ln}" line in the scripts')
for (st, ln), zs in zoned.items():
    check(zs == {'et', 'ct', 'mt', 'pt'}, f'{st} promo-{ln}: a take for every zone ({sorted(zs)})')
for st in blocks.CFG['prime']:
    lib = json.loads((ROOT / 'catalog' / f'{st}.json').read_text(encoding='utf-8'))
    S = blocks.series(st, lib)
    check(set(promos.MORE[st]) <= {x['show'] for x in S.values()}, f'{st}: its second line of its shows names one it hasn\'t: {sorted(set(promos.MORE[st]) - {x["show"] for x in S.values()})}')
    keep = blocks.slot_only(st, S)
    want = {promos.slug(S[n]['show']): blocks._marathon_hours(len(x['eps'])) for n, x in S.items() if n not in keep and blocks._marathon_hours(len(x['eps']))}
    has = names.get(st, {})
    check(set(want) <= set(has), f'{st}: marathon series with no name recorded: {sorted(set(want) - set(has))[:5]}')
    short = [n for n, h in want.items() if n in has and not has[n].startswith(('An hour of ', 'Two hours of ', 'Three hours of ')[h - 1])]
    check(not short, f'{st}: marathon series whose name gives other hours than it plays: {short[:5]}')
lib = json.loads((ROOT / 'catalog' / 'storytime.json').read_text(encoding='utf-8'))
want = {promos.slug(a) for a in blocks.writers(lib)}
check(want <= set(names.get('storytime', {})), f'storytime: writers with no name recorded: {sorted(want - set(names.get("storytime", {})))[:5]}')

# A take on the air says its line. One whose line has changed since would still say the old words, as "An hour of Duffy's
# Tavern" before a marathon of two, once the series had more shows (29 Dec 2026).
said = {(b['station']['key'], L['id']): L['text'] for b in package.read_scripts()[1] for L in b['lines']}
for x in json.loads((ROOT / 'audio' / 'announcements' / 'manifest.json').read_text(encoding='utf-8'))['stations']:
    for c in x['clips']:
        now = said.get((x['key'], c['id']), c['text'])
        check(now == c['text'] or not c.get('approved'), f'{x["key"]} {c["id"]}: the take on the air says "{c["text"]}", and its line is "{now}" now: record it, and put it in once the owner has heard it')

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
# A take waiting to be heard is measured too, so one too long to air is recorded again before anyone's asked to approve it.
for x in json.loads((ROOT / 'audio' / 'announcements' / 'manifest.json').read_text(encoding='utf-8'))['stations']:
    for c in x['clips']:
        if c['kind'] == 'promo' and not c.get('approved'):
            ann.setdefault(x['key'], {}).setdefault('promo', []).append({'id': c['id'], 'p': c['promo'], 'v0': c['voice'][0], 'end': c['voice'][1]})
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
