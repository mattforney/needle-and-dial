#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""When each station's promos may air (the owner's calls of 7 Dec 2026, in the doc "Sweepers for the program blocks:
scripts"): for a week, each line's windows, worked out from that week's snapshot, so a line names only what the week
plays. tools/build.py puts them in each week's file beside the page (the catalog's pw), and the engine (promoPass in
src/engine.js) gives every other sweeper break whose moment is in a line's window to the line that aired longest ago,
none again within four hours; the page plays the listener's zone's take of it (promoTake). The lines themselves are in
tools/voices/scripts.txt ("promo NAME [ZONE]", "opener", "name KEY").

  windows(k, catalog) -> {'from': Monday, 's': {station: [[start, end, line, name, opener], ...]}}

start and end are seconds into the week; name is the slug of the name the page says after a line ending in a colon (a
marathon's series, the writer of the week), '' for none; opener is 1 for a line said after the station's opener
("Starting January fourth."). The rules, Eastern time:

- Christmas, from the holiday catalog's first day (14 Dec 2026): each station's seasonal line until the Christmas
  programs end (30 Dec; the Jukebox's, which plays its Christmas records on the 24th and 25th, until the 25th);
  Rocket's countdown serials until the first of them airs on Christmas Eve; A Christmas Carol until 6 PM on Christmas
  Eve; Apollo 8 until 7:11 PM that evening (FEED_BREAKS in src/engine.js); from 26 Dec the New Year's Eve concert until
  9 PM on the 31st, and New Year's Day's until 8 PM on the 1st. Rocket's hour of science from 14 Dec on, every week.
- The week before the program blocks' first (28 Dec): the lines with no day of their own, after the opener.
- A block week: each station's shows line, and its second in a week that plays every show it names (MORE); a "tonight"
  line (Story Hour's and the Gramophone's lines all week) on the days its evening block has programs, from 6 AM until the
  block starts, so "today" is one day in all four zones, and one for the earlier block of a station that has one (EARLY)
  the same way; the marathon lines until their start, with the week's series; the writer of the week until Sunday's hour;
  Johnny Dollar's line in a week the 1955-56 serial plays all five weeknights at 8, until Friday's; a show's own at the
  hour it's known for (KNOWN: the Lone Ranger at 7:30, The Shadow at 5:30 on Sundays) on the days it plays then, until it
  does. The Gramophone's sacred hour line opens with "Starting Sunday, January tenth." in the two weeks before its first
  hour.
- Holiday greetings (the owner's calls of 9 Dec 2026), every station's: its Christmas greeting from 6 AM Eastern on Christmas
  Eve to 3 AM Eastern on the 26th, and its New Year's from 6 AM on New Year's Eve to 3 AM on 2 January (midnight
  Pacific), so each is heard on its two days, and only then, in all four mainland zones.
- Easter (catalog/easter.json, in the year it's built for): the line of each station that has one ("easter"), from the
  Monday before until the first of its Easter Sunday programs starts, or on Whodunit and Prairie, whose afternoon starts
  with shows the line doesn't name, the first it does (EASTER_NAMES), and on the pirates, whose Easter is in their own
  weeks, EASTER_PIRATES; and every station's greeting ("easter-greeting") from 6 AM Eastern on Easter Sunday to 3 AM on
  the Monday. 840's two stations keep 1999's calendar, so theirs go by its Easter, a week later in 2027: until the program
  each one's line names (EASTER_840).
- The shops' tapes: the line that says when Kmart's are on, all week, in a week that has them at those hours (kmarts).
"""
import datetime
import json
import re
import sys

import ndlib
from ndlib import ROOT, date_week, week_date, week_start

import blocks

EASTERN = blocks.EASTERN
HOLIDAY = json.loads((ROOT / 'catalog' / 'holiday.json').read_text(encoding='utf-8'))
EASTER = ROOT / 'catalog' / 'easter.json'
STATION_KEYS = [x['key'] for x in json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))['stations']]
# The stations with a voice: a section of their own in the scripts. One still waiting for its announcer has no lines
# to air yet, so no greetings; nor have 840's two, voiced on 10 Dec 2026, for Christmas or New Year's, or the AM and FM
# pirates and the shops' tapes, which start in January 2027, after the holidays.
SCRIPTS = (ROOT / 'tools' / 'voices' / 'scripts.txt').read_text(encoding='utf-8')
VOICED = set(re.findall(r'^== (?!news )(\w+) ', SCRIPTS, re.M))  # a station's block, not a newscast's
NO_GREETINGS = {'wemp', 'kotw', 'am558', 'fm879', 'fm945', 'am1562', 'shoppers'}
SEASON = ('whodunit', 'midnight', 'saddle', 'laugh', 'storytime', 'gramophone', 'nocturne')
# The line for an evening's earlier window, of its own series: children's, or the daily quarter hours of Laugh Line and
# Whodunit; Midnight's has one series at a time, so a line for each: Chandu's here, The Shadow's below.
EARLY = {'rocket': 'cadets', 'saddle': 'buckaroos', 'laugh': 'quarters', 'whodunit': 'chapters', 'midnight': {'Chandu the Magician': 'chandu'}}
KNOWN = {'saddle': {'The Lone Ranger': 'ranger'}, 'whodunit': {'Sherlock Holmes': 'holmes'}, 'midnight': {'The Shadow': 'shadow'}, 'rocket': {'The Adventures of Superman': 'superman'}}
# The series a station's second line of its shows names ("more", for those added in January 2027). A series that plays only
# in its slots rests between its runs (tools/blocks.py), and the line with it: Flash Gordon's 31 chapters are half a year's.
MORE = {'whodunit': ['The Saint', 'Sherlock Holmes', 'The Green Hornet', 'Gang Busters'],
        'midnight': ['The Shadow', 'Lights Out'],
        'rocket': ['The Adventures of Superman', 'Flash Gordon', 'Buck Rogers in the 25th Century'],
        'saddle': ['The Cisco Kid', 'Red Ryder', 'Tom Mix and His Ralston Straight Shooters'],
        'laugh': ['Fibber McGee and Molly', 'The Burns and Allen Show', 'The Bob Hope Show', 'The Red Skelton Show']}
OPENED = {'whodunit': ['shows'], 'midnight': ['shows'], 'rocket': ['shows'], 'saddle': ['shows'], 'laugh': ['shows'],
          'storytime': ['kinds', 'children', 'scifi', 'ghosts']}
APOLLO = (19, 11)  # Apollo 8's tape on Christmas Eve, Eastern (FEED_BREAKS)
EASTER_NAMES = {'whodunit': 'Martyred Rat', 'saddle': 'Crisis At Easter Creek'}  # the program a station's Easter line runs until, by the title in its file's name, whichever copy airs
# The pirates' Easter is in their own weeks (research/pirates, research/dutch), not the season's catalog. What each one's line runs until, in
# hours from Easter Sunday's midnight: 558's Top 500 starts on Good Friday at 5 AM, Boulder's Easter show on Sunday at 2 PM,
# and the first tapes of other Easters on Good Friday, 94.5's at 10 AM and 1562's at 3 PM.
EASTER_PIRATES = {'am558': 5 - 48, 'fm879': 14, 'fm945': 10 - 48, 'am1562': 15 - 48}
# 840's Easter, and the hours from its midnight, Eastern, to the program each one's line names: KOTW's sign-on, the sunrise
# service's (it's off the air from Saturday's sunset), and WEMP's Coast to Coast AM of Good Friday night, at 1 AM on Saturday
EASTER_840 = {'kotw': (datetime.date(2027, 4, 4), 0), 'wemp': (datetime.date(2027, 4, 4), -23)}


def slug(s):
    """A name's key in the scripts (name KEY): lower case, '&' as 'and', apostrophes dropped, the rest hyphens."""
    s = s.replace('&', ' and ').replace('’', '').replace("'", '').lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def has_line(key, line):
    """Whether a station's block in the scripts has a promo of this name."""
    block = re.search(rf'^== {key} .*?(?=^== |\Z)', SCRIPTS, re.M | re.S)
    return bool(block and re.search(rf'^promo {re.escape(line)}(?: et)?:', block.group(), re.M))


def easter_firsts(cat):
    """When each station's Easter Sunday programs begin, or the one its line names (EASTER_NAMES), from the season's
    catalog: {station: (Easter Sunday, hours from its midnight)}."""
    md = cat['fill'][0][0]
    day, out = datetime.date.fromisoformat(cat['from'][:5] + md), {}
    for key, rows in cat['set'].items():
        out[key] = [int(at[:2]) + int(at[3:]) / 60 for d, at, name in rows if d == md and EASTER_NAMES.get(key, '') in name]
    for key, rows in cat['only'].items():
        out[key] = out.get(key, []) + [r[4] for r in rows if r[0] == md]
    return {key: (day, min(v)) for key, v in out.items() if v} | {key: (day, h) for key, h in EASTER_PIRATES.items()}


def kmarts(k, slots):
    """Whether a week of the shops' tapes has Kmart's at noon and at six every day, and all Saturday between them, as its line says."""
    w0 = week_start(k).astimezone(EASTERN)

    def on(day, hour):
        t = (datetime.datetime.combine(w0.date() + datetime.timedelta(days=day), datetime.time(hour), EASTERN) - w0).total_seconds()
        return any(x['sh'] == 'kmart' and x['a'] <= t + 600 and t + 1800 <= x['e'] for x in slots)
    return all(on(day, hour) for day in range(7) for hour in ((10, 11, 12, 13, 14, 15, 16, 17, 18) if day == 5 else (12, 18)))


def windows(k, cat):
    w0, L = week_start(k), (week_start(k + 1) - week_start(k)).total_seconds()
    sec = lambda dt: (dt - w0).total_seconds()  # noqa: E731
    et = lambda y, m, d, h=0, mi=0: datetime.datetime(y, m, d, h, mi, tzinfo=EASTERN)  # noqa: E731
    out = {}

    def add(key, a, b, line, name='', opener=0):
        a, b = max(0, a), min(L, b)
        if b > a:
            out.setdefault(key, []).append([round(a), round(b), line, name, opener])

    # Christmas, and Rocket's hour of science from then on
    x0 = datetime.date.fromisoformat(HOLIDAY['from'])
    y, start = x0.year, sec(et(x0.year, x0.month, x0.day))
    for key in SEASON:
        add(key, start, sec(et(y, 12, 31)), 'season')
    add('jukebox', start, sec(et(y, 12, 26)), 'season')
    first = min(c['at'] for c in HOLIDAY['rocket']['c'])
    add('rocket', start, sec(et(y, 12, 24, *map(int, first.split(':')))), 'serials')
    add('rocket', start, L, 'science')
    add('storytime', start, sec(et(y, 12, 24, 18)), 'carol')
    add('mission', start, sec(et(y, 12, 24, *APOLLO)), 'apollo')
    add('tapers', sec(et(y, 12, 26)), sec(et(y, 12, 31, 21)), 'nye')
    add('tapers', sec(et(y, 12, 26)), sec(et(y + 1, 1, 1, 20)), 'newyear')
    for key in [k for k in STATION_KEYS if k in VOICED and k not in NO_GREETINGS]:  # the greetings
        add(key, sec(et(y, 12, 24, 6)), sec(et(y, 12, 26, 3)), 'christmas-greeting')
        add(key, sec(et(y, 12, 31, 6)), sec(et(y + 1, 1, 2, 3)), 'newyear-greeting')

    if EASTER.exists():  # Easter's lines and greetings
        firsts = easter_firsts(json.loads(EASTER.read_text(encoding='utf-8')))
        theirs = next(iter(firsts.values()))[0]
        for key, (day, h) in {**firsts, **EASTER_840}.items():
            if has_line(key, 'easter'):
                add(key, sec(et(day.year, day.month, day.day)) - 6 * 86400, sec(et(day.year, day.month, day.day)) + h * 3600, 'easter')
        for key in [k for k in STATION_KEYS if has_line(k, 'easter-greeting')]:
            day, _ = EASTER_840.get(key, (theirs, 0))
            add(key, sec(et(day.year, day.month, day.day, 6)), sec(et(day.year, day.month, day.day)) + 27 * 3600, 'easter-greeting')

    if kmarts(k, (cat.get('shoppers') or {}).get('sl') or []):
        add('shoppers', 0, L, 'kmart')

    k0 = date_week(blocks.START)
    if k == k0 - 1:  # the week before the blocks: the lines without a day of their own, after the opener
        for key, lines in OPENED.items():
            for line in lines:
                add(key, 0, L, line, opener=1)
    if k in (k0 - 1, k0):  # the Gramophone's, until its first sacred hour
        first_hour = blocks.sacred_hours(k0)[0][0] + (week_start(k0) - w0).total_seconds()
        add('gramophone', 0, first_hour, 'sacred', opener=1)
    if not blocks.on(k):
        return {'from': week_date(k), 's': out}

    morning = lambda a: sec(datetime.datetime.combine((w0 + datetime.timedelta(seconds=a)).astimezone(EASTERN).date(), datetime.time(6), EASTERN))  # noqa: E731
    clock = lambda a: (w0 + datetime.timedelta(seconds=a)).astimezone(EASTERN)  # noqa: E731
    for key in blocks.CFG['prime']:
        nights = (cat.get(key) or {}).get('n') or []
        if not nights:
            continue
        add(key, 0, L, 'shows')
        if set(MORE[key]) <= {s['n'] for s in cat[key].get('s', [])} | {p['n'] for nt in nights for p in nt['p']}:
            add(key, 0, L, 'more')
        early = {w['from'] for w in blocks.CFG['prime'][key] if 'series' in w}
        dollar = set()
        for nt in nights:
            t = clock(nt['a'])
            if t.strftime('%H:%M') == blocks.CFG['marathon']['from'] and t.strftime('%a') in blocks.CFG['marathon']['days']:
                add(key, 0, nt['a'], t.strftime('%A').lower(), slug(nt['p'][0]['n']) if nt['p'] else '')
                continue
            line = EARLY[key] if t.strftime('%H:%M') in early else 'tonight'
            if isinstance(line, dict):
                line = next((line[p['n']] for p in nt['p'] if p['n'] in line), None)
            if line:
                add(key, morning(nt['a']), nt['a'], line)
            for p in nt['p']:
                if 'at' not in p:
                    continue
                m = clock(p['at'])
                if p['n'] in KNOWN.get(key, {}):
                    add(key, morning(p['at']), p['at'], KNOWN[key][p['n']])
                if key == 'whodunit' and m.strftime('%H:%M') == '20:00' and m.weekday() < 5:
                    dollar.add(m.weekday())
        if dollar == set(range(5)):
            fri = max(p['at'] for nt in nights for p in nt['p'] if 'at' in p and clock(p['at']).weekday() == 4)
            add(key, 0, fri, 'dollar')
    sn = (cat.get('storytime') or {}).get('n') or []
    if sn:
        for line in ('kinds', 'children', 'scifi', 'ghosts', 'mysteries'):
            add('storytime', 0, L, line)
        author = next((nt for nt in sn if nt['g'] == 'author' and nt['p']), None)
        if author:
            add('storytime', 0, author['a'], 'writer', slug(author['p'][0]['n']))
    sacred = (cat.get('gramophone') or {}).get('w') or []
    if sacred:
        add('gramophone', 0 if k > k0 else sacred[0][1], L, 'sacred')
    return {'from': week_date(k), 's': out}


if __name__ == '__main__':
    k = date_week(sys.argv[1]) if len(sys.argv) > 1 else ndlib.week_index(ndlib.now()) + 1
    cat = ndlib.head_catalog(k)
    w = windows(k, cat)
    for key, ws in w['s'].items():
        for a, b, line, name, opener in ws:
            fmt = lambda s: (week_start(k) + datetime.timedelta(seconds=s)).astimezone(EASTERN).strftime('%a %H:%M')  # noqa: E731
            print(f"{key:10} {line:10} {fmt(a)} to {fmt(b)}{' + ' + name if name else ''}{' (opener first)' if opener else ''}")
