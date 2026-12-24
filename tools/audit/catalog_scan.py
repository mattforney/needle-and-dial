#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Scans the catalogs for text the page would show badly, and 6925's station names for variants.

Every catalog: each field of each entry (titles, names, card lines) for characters decoded wrongly ("Boh?me",
"Ã©", the replacement character), text too long for a card (over 110 characters, not counting identifiers and file
names), and the same file of the same Archive item listed twice in one station.

6925: its station names spelled more than one way ("Iron Man" and "Ironman Radio"), which split a station's shows
in the Radio Log and its holds (held.json matches names exactly); names with a date left in; names that are only a
number; card lines that are empty, have no year, or (for shows heard off the air) no frequency.

  python3 tools/audit/catalog_scan.py [--examples N]

On 2 Dec it found 139,150 strings, 16 decoded wrongly, 29 over 110 characters and none listed twice; and 1,027
station names across 6925's 4,038 shows, 56 of them spelled more than one way (906 shows).
"""
import argparse
import collections
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
CAT = ROOT / 'catalog'
SKIP = {'levels.json', 'measurements.json'}
BADCHARS = re.compile(r'[A-Za-z]\?[A-Za-z]|�|Ã[\x80-\xbf©¨¡¤¶¼½]|â€|Â[ \xa0-\xbf]')


def strings(x, path=(), item=''):
    """(where, the Archive item it belongs to, the string) for every string in a catalog."""
    if isinstance(x, dict):
        item = x['i'] if isinstance(x.get('i'), str) else item
        for k, v in x.items():
            yield from strings(v, path + (k,), item)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v, path, item)
    elif isinstance(x, str):
        yield path, item, x


SHOWN = lambda x: ' ' in x.strip() and not re.search(r'\.(mp3|ogg|flac|wav|m4a)$', x, re.I)  # not an identifier or a file name


def text_scan(n_ex):
    total, bad, long_, dups = 0, [], [], []
    for f in sorted(CAT.glob('*.json')):
        if f.name in SKIP:
            continue
        seen = collections.Counter()
        for path, item, s in strings(json.loads(f.read_text(encoding='utf-8'))):
            fields = s.split('|')
            if '|' in s:
                seen[(path, item, fields[0], fields[1] if len(fields) > 1 else '')] += 1
            for x in fields:
                total += 1
                if BADCHARS.search(x):
                    bad.append(f'{f.stem}: {x[:80]}')
                if len(x) > 110 and SHOWN(x):
                    long_.append(f'{f.stem}: {len(x)} characters, {x[:60]}…')
        dups += [f'{f.stem}: {k[1][:40]} {k[2][:60]} ({n}×)' for k, n in seen.items() if n > 1]
    print(f'Every catalog: {total:,} strings; {len(bad)} decoded wrongly, {len(long_)} over 110 characters, {len(dups)} listed twice')
    for label, xs in (('decoded wrongly', bad), ('over 110 characters', long_), ('listed twice', dups)):
        for x in xs[:n_ex]:
            print(f'   {label}: {x}')


def key(name):
    """A station name reduced to what its spellings share: lower case, no punctuation, no "radio" or "the"."""
    k = re.sub(r'[^a-z0-9 ]', '', name.lower().replace('&', ' and '))
    k = re.sub(r'\b(the|radio|shortwave|sw|international|intl|broadcasting|station)\b', ' ', k)
    return re.sub(r'\s+', '', k)


def names_scan(n_ex):
    cat = json.loads((CAT / 'numbers.json').read_text(encoding='utf-8'))
    shows = [(x['g'], e.split('|')) for grp in ('p', 'h') for x in cat.get(grp, []) for e in x['e']]
    names = collections.Counter(p[2] for _, p in shows)
    groups = collections.defaultdict(set)
    for n in names:
        groups[key(n)].add(n)
    split = {k: v for k, v in groups.items() if k and len(v) > 1}
    split_shows = sum(names[n] for v in split.values() for n in v)
    dated = [n for n in names if re.search(r'\b(19|20)\d\d\b|\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d', n, re.I)]
    numeric = [n for n in names if re.fullmatch(r'[\d\s.,-]+', n)]
    lines = [p[3] if len(p) > 3 else '' for _, p in shows]
    off_air = [(p[3] if len(p) > 3 else '') for g, p in shows if g == 'n']
    print(f'6925: {len(shows):,} shows, {len(names):,} station names; {len(split)} stations spelled more than one way '
          f'({split_shows:,} shows, {100 * split_shows / max(1, len(shows)):.0f}%); {len(dated)} names with a date in them '
          f'({sum(names[n] for n in dated)} shows); {len(numeric)} only a number ({sum(names[n] for n in numeric)} shows)')
    print(f'   card lines: {sum(1 for x in lines if not x.strip())} empty, {sum(1 for x in lines if not re.search(r"(19|20)[0-9][0-9]", x))} without a year; '
          f'{sum(1 for x in off_air if not re.search(r"kHz|[0-9]{4,5} ?(USB|LSB|AM)", x))} of {len(off_air):,} heard off the air without a frequency')
    for v in sorted(split.values(), key=lambda v: -sum(names[n] for n in v))[:n_ex]:
        print('   spelled more than one way: ' + ' / '.join(f'{n} ({names[n]})' for n in sorted(v, key=lambda n: -names[n])))
    for n in dated[:n_ex]:
        print(f'   a date in the name: {n}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--examples', type=int, default=8, help='how many of each to show (default 8)')
    a = ap.parse_args()
    text_scan(a.examples)
    names_scan(a.examples)
