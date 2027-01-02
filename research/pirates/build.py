#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The pirate stations' catalogs, from their weeks: catalog/fm879.json (87.9 FM), catalog/am558.json (558 AM) and
catalog/fm945.json (94.5 FM).

plan879.py, plan558.py and plan945.py say which recording is on when (weeks/), each a second in the week and stretches of files. This
adds what the page and the announcer say of each: the station it's from and where that was, the show or the DJs, the day it
aired. A slot runs to the next one's start, and its last recording as far into it as it goes (src/engine/06-talk.js freeSlot):
a recording longer than its slot stops at its last pause there. The short pieces for what's left over are in pieces.json.

  python3 research/pirates/build.py           write the catalogs (tools/test_builders.py checks that they're what is committed)
  python3 research/pirates/build.py --list 2027-01-04   print a week of each, by the clocks of its own place
"""
import datetime
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import america  # noqa: E402
import land  # noqa: E402
import plan558  # noqa: E402
import plan879  # noqa: E402
import ships  # noqa: E402
import shows  # noqa: E402

CATALOG = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'catalog')


def load(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return json.load(f)


def length(week):
    """The seconds of the schedule week that starts on a Monday (an hour off where New York's clocks change in it)."""
    day = datetime.date.fromisoformat(week)
    return int((plan558.monday(day + datetime.timedelta(days=7)) - plan558.monday(day)).total_seconds())


def entry(ident, path, secs, title, start, end, cut):
    """A recording in a slot, or its stretch from start to end where it isn't whole. cut: the slot is over before it is, so
    it's measured with its pauses (cm, src/engine/03-catalog.js), to stop at one."""
    title = title.replace('|', '/')
    if '|' in path:
        sys.exit(f'build: a | in the name of {ident}/{path}')
    return {'i': ident, 'e': f'{path}|{secs}|{title}' + (f'|{start}|{end}' if start or end < secs else ''), **({'cut': 1} if cut else {})}


def lengths():
    """How long a recording of the two stations read whole is, by its item and file, in seconds."""
    whole = ships.whole()
    return lambda ident, path: next(f[1] for f in whole[ident]['files'] if f[0] == path)


def slots(week, rows, of, goes, lasts):
    """A week's slots, each to the next one's start. of(item, file, start) says what it is, from where its first recording
    starts: show key, title, day; goes(item, file, start, seconds) says which stretches of a file are played, from a start in
    it: [[item, file, from, to], ...]; lasts(item, file) is how long the file is."""
    out = []
    for n, (at, parts) in enumerate(rows):
        key, title, day = of(*parts[0][:3])
        p, t, until = [], at + plan558.BREAK, rows[n + 1][0] if n + 1 < len(rows) else length(week)
        for ident, path, start, _ in parts:
            secs = lasts(ident, path)
            for _, _, a, z in goes(ident, path, round(start, 1) if start % 1 else int(start), secs):
                t += plan558.LEAD + math.ceil(z - a)
                p.append(entry(ident, path, secs, title, a, z, t > until))
        out.append({'a': at, 'e': until, 'sh': key, 'dt': day, 'p': p})
    return out


def am558():
    """558's: a ship's tape a slot, without its dead air. A show is a station in one place."""
    known, fixed, sh, dead = ships.known(), ships.fixes('ships'), {}, shows.quiet()

    def of(ident, path, _):
        x = known[f'{ident}/{path}']
        where = ships.place(x['st'], x['when'])
        key = x['st'] if len(ships.STATIONS[x['st']][1]) == 1 else x['st'] + '-' + re.sub(r'\W', '', where.split(' ')[-1].lower())
        sh[key] = {'n': ships.STATIONS[x['st']][0], 'a': where, 'fr': x['st']}
        return key, x['t'], x['when']

    def goes(ident, path, start, secs):
        return shows.sounding(ident, path, min(secs, fixed.get(f'{ident}/{path}', {}).get('to', secs)), dead, start)
    weeks = {w: slots(w, [[r[0], [[r[1], r[2], r[3], r[4]]]] for r in rows], of, goes, lengths()) for w, rows in load('weeks/am558.json').items()}
    return {'k': 'am558', 'sh': dict(sorted(sh.items())), 'fl': load('pieces.json')['am558'], 'weeks': weeks}


def fm879():
    """87.9's: a show, a tape, or a band's session, a slot, each stretch of it up to where its recording goes quiet or ends."""
    known, sh, dead = {america.key(*x['parts'][0][:3]): x for x in (*shows.cat(), *shows.others(), *shows.sessions(), *america.tapes())}, {}, shows.quiet()
    stations, whole, secs = {**shows.SOURCES, **america.STATIONS}, lengths(), america.lengths()

    def of(*first):
        x = known[america.key(*first)]
        n, a, *_ = stations[x['src']]
        sh[x['src']] = {'n': n, 'a': a, **({} if x['src'] == 'cat' else {'fr': x['src']})}
        return x['src'], x['t'], x['day']

    def goes(ident, path, start, lasts):
        return shows.sounding(ident, path, america.until(ident, path, start, lasts), dead, start)[:1]
    weeks = {w: slots(w, rows, of, goes, lambda *x: secs.get('/'.join(x)) or whole(*x)) for w, rows in load('weeks/fm879.json').items()}
    return {'k': 'fm879', 'sh': dict(sorted(sh.items())), 'fl': load('pieces.json')['fm879'], 'weeks': weeks}


def fm945():
    """94.5's: a land pirate's tape a slot, each stretch of it up to where its recording goes quiet or ends."""
    known, secs, sh, dead = {x['key']: x for x in land.tapes()}, land.lengths(), {}, shows.quiet()

    def of(ident, path, _):
        x = known[f'{ident}/{path}']
        n, a, _ = land.STATIONS[x['st']]
        sh[x['st']] = {'n': n, 'a': a, 'fr': x['st']}
        return x['st'], x['t'], x['day']
    weeks = {w: slots(w, rows, of, lambda *x: shows.sounding(x[0], x[1], x[3], dead, x[2])[:1], lambda *x: secs['/'.join(x)]) for w, rows in load('weeks/fm945.json').items()}
    return {'k': 'fm945', 'sh': dict(sorted(sh.items())), 'fl': load('pieces.json')['fm945'], 'weeks': weeks}


def written(cat):
    """A catalog as it's kept: a line a slot, for its changes to be read."""
    def line(x):
        return json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    weeks = ',\n'.join(f'{line(w)}:[\n' + ',\n'.join(line(s) for s in rows) + '\n]' for w, rows in cat['weeks'].items())
    fills = ',\n'.join(line(g) for g in cat['fl'])
    return f'{{"k":{line(cat["k"])},\n"sh":{line(cat["sh"])},\n"fl":[' + (f'\n{fills}\n' if fills else '') + f'],\n"weeks":{{\n{weeks}\n}}}}\n'


def listed(cat, week, zone):
    """A week as its place's clocks have it, a line a slot."""
    start, last = plan558.monday(datetime.date.fromisoformat(week)), None
    for s in cat['weeks'][week]:
        t = plan558.clock(start, s['a'], zone)
        if t.date() != last:
            print(f'\n{t:%A %-d %B}')
            last = t.date()
        show = cat['sh'][s['sh']]
        print(f"  {t:%H:%M}  {(s['e'] - s['a']) / 60:4.0f} min  {show['n']}, {show['a']}: {s['p'][0]['e'].split('|')[2]}" + (f" ({s['dt']})" if s['dt'] else '') + (f", {len(s['p'])} files" if len(s['p']) > 1 else ''))


if __name__ == '__main__':
    for make, zone in ((fm879, plan879.PACIFIC), (am558, plan558.LONDON), (fm945, plan558.LONDON)):
        catalog = make()
        if sys.argv[1:2] == ['--list']:
            listed(catalog, sys.argv[2], zone)
            continue
        with open(os.path.join(CATALOG, catalog['k'] + '.json'), 'w', encoding='utf-8') as f:
            f.write(written(catalog))
        print(catalog['k'], sum(len(w) for w in catalog['weeks'].values()), 'slots in', len(catalog['weeks']), 'weeks')
