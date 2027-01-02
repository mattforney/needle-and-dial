#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""107.9's catalog, catalog/shoppers.json, from its weeks.

plan.py says which tape is on when (weeks.json), each a second in the week and stretches of files. This adds what the page and
the announcer say of each: the store it played in, or the station it's of, its title, and its date. A slot runs to the next
one's start; what's left of it after the tape goes to the station's name and Kmart's announcements (pieces.json).

The station has a license, so its legal ID airs near every hour: where a tape plays through it, over the pause between two songs
that's nearest (ids), within NEAR of :00, and clear of anybody speaking. An introduction that close has it already.

  python3 research/shoppers/build.py                     write the catalog (tools/test_builders.py checks that it's what is committed)
  python3 research/shoppers/build.py --list 2027-01-18   print a week, by New York's clock
"""
import bisect
import datetime
import json
import math
import os
import sys

import plan
import stores

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'catalog', 'shoppers.json')
HOUR = 3600
NEAR = 300  # the most seconds from the hour that a legal ID may be, for a pause
VOICE = 8  # seconds the ID takes, over music: what has to be clear of anybody speaking
# What a tape did on its date, by its kind, for the card: "Played in stores in February 1992". A day of radio aired.
DID = {'kmart': 'Played in stores', 'kresge': 'Made', 'mall': 'Played in stores', 'aisle': 'Played in stores', 'table': 'Played', 'aei': 'Made', 'muzak': 'Made', 'talk': 'Made', 'xmas': 'Played in stores'}


def length(week):
    """The seconds of the schedule week that starts on a Monday (an hour off where New York's clocks change in it)."""
    day = datetime.date.fromisoformat(week)
    return int((plan.monday(day + datetime.timedelta(days=7)) - plan.monday(day)).total_seconds())


def clear(spoken, a, z):
    """Whether nobody speaks between two seconds of a recording."""
    n = bisect.bisect_left(spoken, [z, 0])
    return not any(b > a for _, b in spoken[max(0, n - 3):n])


def soft(at, parts, until):
    """Where the legal ID is read over a tape that starts at `at`, for each :00 it plays through: seconds of its files, a list a
    part. until: when the next introduction, which has one, is on."""
    out, t = [[] for _ in parts], at + plan.BREAK
    spans = []  # when each part is on, and how much of its file is over by then
    for ident, name, a, z in parts:
        spans.append((t + plan.LEAD, t + plan.LEAD + z - a, a, stores.heard().get(f'{ident}/{name}', {})))
        t += plan.LEAD + math.ceil(z - a)
    for hour in range((at // HOUR + 1) * HOUR, int(t), HOUR):
        if hour - at <= NEAR or until - hour <= NEAR:
            continue  # the introduction's own ID is near enough
        ways = []
        for n, (b, e, a, h) in enumerate(spans):
            spoken = h.get('spoken', [])
            for second, _, down in h.get('gaps', []):
                on = b + second - a
                if abs(on - hour) <= NEAR and b + 30 < on < e - 2 * plan.BREAK and clear(spoken, second - 1, second + VOICE):
                    ways.append((abs(on - hour) + 12 * max(0, stores.SONG_DEEP - down), n, second))
            if b + 30 < hour < e - 2 * plan.BREAK:  # the hour itself, or the nearest to it with nobody speaking
                second = next((s for k in range(0, NEAR, 5) for s in (a + hour - b + k, a + hour - b - k) if a + 30 < s < a + e - b - 2 * plan.BREAK and clear(spoken, s - 1, s + VOICE)), a + hour - b)
                ways.append((400 + abs(second - a - hour + b), n, second))
        if ways:
            _, n, second = min(ways)
            out[n].append(round(second, 1))
    return out


def entry(ident, name, secs, title, a, z, ids):
    """A recording in a slot, or its stretch from a to z where it isn't whole, and where the legal ID is read over it."""
    if '|' in name:
        sys.exit(f'build: a | in the name of {ident}/{name}')
    return {'i': ident, 'e': f"{name}|{secs}|{title.replace('|', '/')}" + (f'|{a:g}|{z:g}' if a > 0 or z < secs else ''), **({'ids': sorted(ids)} if ids else {})}


def catalog():
    known = {}  # by item and file: the stretches of it that are tapes
    for x in stores.tapes():
        for i, f, a, z in x['parts']:
            known.setdefault((i, f), []).append((a, z, x))
    lasts = {(x['i'], x['f']): x['d'] for x in stores.listed()}
    with open(os.path.join(HERE, 'weeks.json'), encoding='utf-8') as f:
        weeks = json.load(f)
    sh, out = {}, {}
    for w, rows in weeks.items():
        out[w] = []
        for n, (at, parts) in enumerate(rows):
            until = rows[n + 1][0] if n + 1 < len(rows) else length(w)
            i, f, a, _ = parts[0]
            x = next((x for b, c, x in known.get((i, f), []) if b - 1 <= a < c), None)
            if not x:
                sys.exit(f'build: {i}/{f} from {a}, in the week of {w}, is no tape of the list now: lay its weeks out again')
            name, where, kind = stores.STORES[x['st']]
            sh[x['st']] = {'n': name, **({'a': where} if where else {}), 'fr': x['st'], **({'w': DID[kind]} if kind in DID and not x['st'].startswith('radio') else {})}
            ids = soft(at, parts, until)
            out[w].append({'a': at, 'e': until, 'sh': x['st'], 'dt': x['day'], 'p': [entry(i, f, lasts[i, f], x['t'], a, z, s) for (i, f, a, z), s in zip(parts, ids, strict=True)]})
    with open(os.path.join(HERE, 'pieces.json'), encoding='utf-8') as f:
        pieces = json.load(f)
    return {'k': 'shoppers', 'sh': dict(sorted(sh.items())), 'fl': pieces, 'weeks': out}


def written(cat):
    """A catalog as it's kept: a line a slot, for its changes to be read."""
    def line(x):
        return json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    weeks = ',\n'.join(f'{line(w)}:[\n' + ',\n'.join(line(s) for s in rows) + '\n]' for w, rows in cat['weeks'].items())
    fills = ',\n'.join(line(g) for g in cat['fl'])
    return f'{{"k":{line(cat["k"])},\n"sh":{line(cat["sh"])},\n"fl":[' + (f'\n{fills}\n' if fills else '') + f'],\n"weeks":{{\n{weeks}\n}}}}\n'


def listed(cat, week):
    """A week by New York's clock, a line a slot."""
    start, last = plan.monday(datetime.date.fromisoformat(week)), None
    for s in cat['weeks'][week]:
        t = plan.clock(start, s['a'])
        if t.date() != last:
            print(f'\n{t:%A %-d %B}')
            last = t.date()
        show = cat['sh'][s['sh']]
        print(f"  {t:%H:%M}  {(s['e'] - s['a']) / 60:4.0f} min  {show['n']}: {s['p'][0]['e'].split('|')[2]}" + (f" ({s['dt']})" if s['dt'] else '') + (f", {len(s['p'])} parts" if len(s['p']) > 1 else ''))


if __name__ == '__main__':
    made = catalog()
    if sys.argv[1:2] == ['--list']:
        listed(made, sys.argv[2])
    else:
        with open(CATALOG, 'w', encoding='utf-8') as f:
            f.write(written(made))
        print(sum(len(w) for w in made['weeks'].values()), 'slots in', len(made['weeks']), 'weeks')
