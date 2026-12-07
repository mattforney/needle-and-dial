#!/usr/bin/env python3
"""When each station's promos may air (Matt's calls of 7 Dec 2026, in the doc "Sweepers for the program blocks:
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
- A block week: each station's shows line; a "tonight" line (Story Hour's and the Gramophone's lines all week) on the
  days its evening block has programs, from 6 AM until the block starts, so "today" is one day in all four zones;
  the marathon lines until their start, with the week's series; the writer of the week until Sunday's hour; Johnny
  Dollar's line in a week the 1955-56 serial plays all five weeknights at 8, until Friday's; the Lone Ranger's on the
  days he rides at 7:30, until then. The Gramophone's sacred hour line opens with "Starting Sunday, January tenth." in
  the two weeks before its first hour.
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
SEASON = ('whodunit', 'midnight', 'saddle', 'laugh', 'storytime', 'gramophone', 'nocturne')
KIDS = {'rocket': 'cadets', 'saddle': 'buckaroos'}  # the line for an evening window of children's series
OPENED = {'whodunit': ['shows'], 'midnight': ['shows'], 'rocket': ['shows'], 'saddle': ['shows'], 'laugh': ['shows'],
          'storytime': ['kinds', 'children', 'scifi', 'ghosts']}
APOLLO = (19, 11)  # Apollo 8's tape on Christmas Eve, Eastern (FEED_BREAKS)


def slug(s):
    """A name's key in the scripts (name KEY): lower case, '&' as 'and', apostrophes dropped, the rest hyphens."""
    s = s.replace('&', ' and ').replace('’', '').replace("'", '').lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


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
        kids = {w['from'] for w in blocks.CFG['prime'][key] if 'series' in w}
        dollar = set()
        for nt in nights:
            t = clock(nt['a'])
            if t.strftime('%H:%M') == blocks.CFG['marathon']['from'] and t.strftime('%a') in blocks.CFG['marathon']['days']:
                add(key, 0, nt['a'], t.strftime('%A').lower(), slug(nt['p'][0]['n']) if nt['p'] else '')
                continue
            add(key, morning(nt['a']), nt['a'], KIDS[key] if t.strftime('%H:%M') in kids else 'tonight')
            for p in nt['p']:
                if 'at' not in p:
                    continue
                m = clock(p['at'])
                if key == 'saddle' and p['n'] == 'The Lone Ranger':
                    add(key, morning(p['at']), p['at'], 'ranger')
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


def every_line(k, ahead=7):
    """The promo test copy only (branch promo-test, 7 Dec 2026, never merged): week k airs every line, with each name
    and opener the next `ahead` weeks give it, all week long, so a phone test hears every station's promos now. The
    joined ones (an opener before, a name after) come first."""
    L = round((week_start(k + 1) - week_start(k)).total_seconds())
    combos = {}
    for j in range(k + 1, k + 1 + ahead):
        for key, ws in windows(j, ndlib.head_catalog(j))['s'].items():
            for _a, _b, line, name, opener in ws:
                combos.setdefault(key, {}).setdefault((line, name, opener), None)
    return {'from': week_date(k), 's': {key: [[0, L, *c] for c in sorted(cs, key=lambda c: not (c[1] or c[2]))]
                                         for key, cs in combos.items()}}


if __name__ == '__main__':
    k = date_week(sys.argv[1]) if len(sys.argv) > 1 else ndlib.week_index(ndlib.now()) + 1
    cat = ndlib.head_catalog(k)
    w = windows(k, cat)
    for key, ws in w['s'].items():
        for a, b, line, name, opener in ws:
            fmt = lambda s: (week_start(k) + datetime.timedelta(seconds=s)).astimezone(EASTERN).strftime('%a %H:%M')  # noqa: E731
            print(f"{key:10} {line:10} {fmt(a)} to {fmt(b)}{' + ' + name if name else ''}{' (opener first)' if opener else ''}")
