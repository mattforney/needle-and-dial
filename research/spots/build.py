#!/usr/bin/env python3
"""The commercials and public service announcements for WEMP's breaks (audit A16, 22 Dec 2026; Matt's call of 10 Dec: WEMP
can use the ones the survey found), into its catalog as its fill (fl).

    python3 research/spots/build.py

picks.json names them: a run of files of one of the Archive's items (i), commercials (ad) or announcements (psa) as its
kind (k), the year they're from (y: a year, a decade, or nothing where nobody says), and the files (e: [file, title], or
[file, title, year] where a file's year is its own, or [file, title, year, from] where it opens with a slate, "Episode
134, Dreadnought", and the spot starts at from, in seconds). A title opens with whose spot it is, then, after a colon,
which of theirs: no stretch of spots plays two of one sponsor's (src/engine/03-catalog.js). Each file has to be in the
survey's own data (research/library/spots.json.gz, 10 Dec 2026), which gives the seconds it lasts, and each is named once.
What each says, and where a slate ends, comes from listen.py.

A week not drafted yet carries none of them (tools/ndlib.py talk_week), and a week with a snapshot keeps the ones it was
drafted with. Picks added here air once they're measured (measure.yml, its library spots) and a week is drafted after it.
"""
import gzip
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from wemp_week import dumps  # noqa: E402  (the catalog's own layout)

PICKS = os.path.join(ROOT, 'research', 'spots', 'picks.json')
SURVEY = os.path.join(ROOT, 'research', 'library', 'spots.json.gz')
CATALOG = os.path.join(ROOT, 'catalog', 'wemp.json')
SHORT, LONG = 8, 125  # seconds: a spot runs ten, thirty, sixty or ninety; a longer file is a program, or a whole tape of them


def surveyed():
    """{(item, file): seconds} of every file the survey read that anyone may play."""
    with gzip.open(SURVEY, 'rt', encoding='utf-8') as f:
        kinds = json.load(f)['kinds']
    return {(i, x['name']): x['secs'] for v in kinds.values() for i, it in v['read'].items() for x in it['files'] if not x['private']}


def fill(picks, secs):
    """The picks as the catalog holds them: [{i, k, e: ["file|seconds|title|year", ...]}, ...], a spot cut off its slate
    "file|seconds|title|year|from|to"."""
    out, seen = [], set()
    for g in picks:
        lines = []
        for f, title, *own in g['e']:
            at, year, start = (g['i'], f), (own or [g['y']])[0], own[1] if len(own) > 1 else 0
            assert at in secs, f'{at}: not in the survey'
            assert at not in seen, f'{at}: picked twice'
            assert SHORT <= secs[at] - start <= LONG and start < 10, f'{at}: {secs[at]} s, from {start}'
            assert title and not any('|' in x for x in (f, title, year)), f'{at}: no title, or a bar in it'
            seen.add(at)
            lines.append(f'{f}|{math.ceil(secs[at])}|{title}|{year}' + (f'|{start}|{math.ceil(secs[at])}' if start else ''))
        assert g['k'] in ('ad', 'psa') and lines, f"{g['i']}: {g['k']}, {len(lines)} files"
        out.append({'i': g['i'], 'k': g['k'], 'e': lines})
    return out


def main():
    with open(PICKS, encoding='utf-8') as f:
        picks = json.load(f)
    with open(CATALOG, encoding='utf-8') as f:
        cat = json.load(f)
    secs = surveyed()
    cat['fl'] = fill(picks, secs)
    with open(CATALOG, 'w', encoding='utf-8') as f:
        f.write(dumps(cat))
    for k, what in (('ad', 'commercials'), ('psa', 'announcements')):
        mine = [secs[(g['i'], e[0])] for g in picks if g['k'] == k for e in g['e']]
        print(f'{len(mine)} {what}, {sum(mine) / 60:.0f} minutes, from {sum(1 for g in picks if g["k"] == k)} runs')


if __name__ == '__main__':
    main()
