#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The commercials and public service announcements for the breaks of 840's two stations (audit A16, 22 Dec 2026; Matt's
calls of 10 Dec: WEMP can use the ones the survey found, and WKLC's of 1999 are KOTW's), into their catalogs as their
fill (fl).

    python3 research/spots/build.py

picks.json names WEMP's, and picks_kotw.json KOTW's commercials: a run of files of one of the Archive's items (i),
commercials (ad) or announcements (psa) as its kind (k), the year they're from (y: a year, a decade, or nothing where
nobody says), and the files (e: [file, title], or [file, title, year] where a file's year is its own, or [file, title,
year, from] where it opens with a slate, "Episode 134, Dreadnought", and the spot starts at from, in seconds, or [file,
title, year, from, to] where something else follows it too). A run for one time of the year says so (w: its first and
last day, "MM-DD"), and airs on those days alone. A title opens with whose spot it is, then, after a colon, which of
theirs: no stretch of spots plays two of one sponsor's (src/engine/03-catalog.js). Each file has to be in the survey's
own data (research/library/spots.json.gz, 10 Dec 2026), which gives the seconds it lasts, and each is named once. What
each says, and where a slate ends, comes from listen.py. KOTW has the announcements of WEMP's that suit its years too
(shared()).

A week not drafted yet carries none of them (tools/ndlib.py talk_week), and a week with a snapshot keeps the ones it was
drafted with. Picks added here air once they're measured (measure.yml, its library spots) and a week is drafted after it.
"""
import gzip
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from wemp_week import dumps  # noqa: E402  (the catalog's own layout)

PICKS = {'wemp': os.path.join(ROOT, 'research', 'spots', 'picks.json'), 'kotw': os.path.join(ROOT, 'research', 'spots', 'picks_kotw.json')}
SURVEY = os.path.join(ROOT, 'research', 'library', 'spots.json.gz')
SHORT, LONG = 8, 125  # seconds: a spot runs ten, thirty, sixty or ninety; a longer file is a program, or a whole tape of them
SINCE, UNDATED = '1977', {'psa-tapes'}  # KOTW's announcements, by their year; and a reel with no year on it that sounds of the 1990s


def surveyed():
    """{(item, file): seconds} of every file the survey read that anyone may play."""
    with gzip.open(SURVEY, 'rt', encoding='utf-8') as f:
        kinds = json.load(f)['kinds']
    return {(i, x['name']): x['secs'] for v in kinds.values() for i, it in v['read'].items() for x in it['files'] if not x['private']}


def shared(picks):
    """WEMP's announcements that KOTW, a station of the 1990s and 2000s, airs too: the ones from SINCE on, and UNDATED's."""
    out = []
    for g in picks:
        mine = [e for e in g['e'] if (e[2:] or [g['y']])[0] >= SINCE or g['i'] in UNDATED] if g['k'] == 'psa' else []
        if mine:
            out.append({**g, 'e': mine})
    return out


def fill(picks, secs):
    """The picks as the catalog holds them: [{i, k, e: ["file|seconds|title|year", ...]}, ...], a spot cut off its slate
    "file|seconds|title|year|from|to", and a run's days with it (w)."""
    out, seen = [], set()
    for g in picks:
        lines = []
        for f, title, *own in g['e']:
            at, year, start = (g['i'], f), (own or [g['y']])[0], own[1] if len(own) > 1 else 0
            assert at in secs, f'{at}: not in the survey'
            assert at not in seen, f'{at}: picked twice'
            end = own[2] if len(own) > 2 else math.ceil(secs[at])
            assert SHORT <= end - start <= LONG and start < 10 and end <= math.ceil(secs[at]), f'{at}: {secs[at]} s, from {start} to {end}'
            assert title and not any('|' in x for x in (f, title, year)), f'{at}: no title, or a bar in it'
            seen.add(at)
            lines.append(f'{f}|{math.ceil(secs[at])}|{title}|{year}' + (f'|{start}|{end}' if len(own) > 1 else ''))
        assert g['k'] in ('ad', 'psa') and lines, f"{g['i']}: {g['k']}, {len(lines)} files"
        days = g.get('w', [])
        assert not days or (len(days) == 2 and all(re.fullmatch(r'\d\d-\d\d', x) for x in days) and days[0] <= days[1]), f"{g['i']}: its days {days}"
        out.append({'i': g['i'], 'k': g['k'], **({'w': days} if days else {}), 'e': lines})
    return out


def main():
    picks, secs = {}, surveyed()
    for key, path in PICKS.items():
        with open(path, encoding='utf-8') as f:
            picks[key] = json.load(f)
    picks['kotw'] += shared(picks['wemp'])
    for key, mine in picks.items():
        path = os.path.join(ROOT, 'catalog', f'{key}.json')
        with open(path, encoding='utf-8') as f:
            cat = json.load(f)
        cat['fl'] = fill(mine, secs)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(dumps(cat))
        said = []
        for k, what in (('ad', 'commercials'), ('psa', 'announcements')):
            long = [secs[(g['i'], e[0])] for g in mine if g['k'] == k for e in g['e']]
            said.append(f'{len(long)} {what}, {sum(long) / 60:.0f} minutes, from {sum(1 for g in mine if g["k"] == k)} runs')
        print(f'{key.upper()}: {"; ".join(said)}')


if __name__ == '__main__':
    main()
