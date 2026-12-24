#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Checks the catalogs of the stations built with a slur screen against their private word lists (audit S3, 2 Dec
2026). Four were:

  6925         catalog/numbers.json      ~/screen/6925.txt         ND_SCREEN             research/numbers/curate.py
  jukebox      catalog/jukebox.json      ~/screen/jukebox.txt      ND_JUKEBOX_SCREEN     research/jukebox/catalog.py
  gramophone   catalog/gramophone.json   ~/screen/gramophone.txt   ND_GRAMOPHONE_SCREEN  built in the browser, 25 Nov
  commercials  catalog/ads.json          ~/screen/commercials.txt  ND_COMMERCIALS_SCREEN built in the browser, 25 Nov

with their Christmas and New Year's records (catalog/holiday.json) for the Jukebox and the Gramophone. The other
stations' catalogs were never screened by a word list, and 840's (WEMP and KOTW) have none either (Matt, 20 Dec 2026). The lists stay outside the repository; Matt keeps them.

The Jukebox and the Gramophone share one list since 2 Dec, word for word; this warns when the two files differ (above
a "# Gramophone only" line, should the Gramophone ever need a section of its own again). That list reads titles, not
performers, since a group's own name is no slur; minstrel troupes and blackface acts are caught by their performer
name instead (TROUPE, as research/jukebox/catalog.py has it).

A builder screens what it adds; this checks what is in the catalogs now, whoever put it there: a record added by
hand, a list that changed, a station rebuilt without its screen. Run it when a screened catalog changes, and in the
monthly audit. What Matt has heard and cleared may stay: 6925's recordings (research/numbers/held.json, "cleared"),
the Jukebox's sides and the Gramophone's records (research/jukebox/held.json and research/gramophone/held.json).

  python3 tools/screen.py [station ...] [--no-screen] [--show]

Without a station's list it stops with an error, unless run with --no-screen, which reports that station as not
screened. It names what it flags by Archive item and file with the flagged words blotted out, unless --show.
Exits 0 when nothing uncleared is flagged, 1 when something is, 2 when a list is missing.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path(os.path.expanduser('~/screen'))
TROUPE = re.compile(r'\b(minstrel|black ?face)', re.I)
STATIONS = {
    '6925': ('ND_SCREEN', '6925.txt'),
    'jukebox': ('ND_JUKEBOX_SCREEN', 'jukebox.txt'),
    'gramophone': ('ND_GRAMOPHONE_SCREEN', 'gramophone.txt'),
    'commercials': ('ND_COMMERCIALS_SCREEN', 'commercials.txt'),
}


class Screen:
    """A station's word list: lines matched at the start of a word, any case, as patterns (6925's and the Jukebox's
    builders read them so); or, with a "# match: anywhere" line, plain text matched anywhere in the lower-cased text
    with a space at each end, an underscore at either end of a line standing for that space (the 25 Nov lists)."""

    def __init__(self, path):
        lines = path.read_text(encoding='utf-8').splitlines()
        self.anywhere = any(re.match(r'#\s*match:\s*anywhere\b', x.strip()) for x in lines)
        terms = [x.strip() for x in lines if x.strip() and not x.strip().startswith('#')]
        if self.anywhere:
            subs = [re.sub(r'^_|_$', ' ', t.lower()) for t in terms]
            self.rx = re.compile('|'.join(re.escape(t) for t in subs)) if subs else None
        else:
            self.rx = re.compile(r'\b(' + '|'.join(terms) + r')', re.I) if terms else None
        self.n = len(terms)

    def find(self, text):
        """The stretches of `text` the list flags, as (start, end)."""
        if not self.rx:
            return []
        if self.anywhere:
            x = ' ' + text.lower() + ' '
            spans, i = [], 0
            while (m := self.rx.search(x, i)):
                spans.append((max(0, m.start() - 1), min(len(text), m.end() - 1)))
                i = m.start() + 1
            return spans
        return [m.span() for m in self.rx.finditer(text)]

    def blot(self, text):
        """`text` with what the list flags in it blotted out, read with hyphens and underscores as spaces, as file
        and item names join their words (one character for one, so the stretches line up)."""
        out = list(text)
        for a, b in self.find(re.sub(r'[-_]', ' ', text)):
            for k in range(a, b):
                if not out[k].isspace():
                    out[k] = '▒'
        return ''.join(out)


def shared(path):
    """A list's patterns above its "# Gramophone only" line: the part the Jukebox and the Gramophone share."""
    out = []
    for x in path.read_text(encoding='utf-8').splitlines():
        if x.strip().lower().startswith('# gramophone only'):
            break
        if x.strip() and not x.strip().startswith('#'):
            out.append(x.strip())
    return out


def entries(station):
    """(item, file, text to screen, key, performers) for each recording in a station's catalogs. The text is what that
    station's own screen reads: 6925's, a recording's station or title, its card line and its file name; the
    Jukebox's, a side's title (its file and item are named from it too), and the Gramophone's, a record's title alone
    (its file and item name the performers as well), not their performers, who are checked against TROUPE; the
    commercials', the file name."""
    if station == '6925':
        cat = json.loads((ROOT / 'catalog' / 'numbers.json').read_text(encoding='utf-8'))
        for group in ('p', 'f', 'h'):
            for x in cat.get(group, []):
                for e in x['e']:
                    f, _, name, line = (e.split('|') + ['', '', '', ''])[:4]
                    yield x['i'], f, ' '.join([name, line, f]), x['i'] + '#' + hashlib.sha1((x['i'] + '/' + f).encode()).hexdigest()[:12], ''
    elif station == 'commercials':
        cat = json.loads((ROOT / 'catalog' / 'ads.json').read_text(encoding='utf-8'))
        for e in cat['e']:
            f = e.split('|')[0]
            yield cat['i'], f, f.replace('_', ' ').replace('--', ' '), None, ''
    else:
        sources = [json.loads((ROOT / 'catalog' / f'{station}.json').read_text(encoding='utf-8'))['e']]
        holiday = json.loads((ROOT / 'catalog' / 'holiday.json').read_text(encoding='utf-8'))
        sources.append(holiday.get(station, {}).get('e', []))
        for es in sources:
            for e in es:
                p = (e.split('|') + [''] * 6)[:6]
                item, f, title, who = p[0], p[1], p[4], p[5]
                text = title if station == 'gramophone' else ' '.join([title, f, re.sub(r'[-_]', ' ', item)])
                yield item, f, text, item, who


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('stations', nargs='*', help=' | '.join(STATIONS) + ' (all of them, if none is named)')
    ap.add_argument('--no-screen', action='store_true', help='report a station whose list is missing as not screened, instead of stopping')
    ap.add_argument('--show', action='store_true', help='print flagged names whole (for whoever holds the lists)')
    a = ap.parse_args(argv)
    names = a.stations or list(STATIONS)
    unknown = [s for s in names if s not in STATIONS]
    if unknown:
        ap.error('no screened station called ' + ', '.join(unknown) + '; the screened ones are ' + ', '.join(STATIONS))
    missing = []
    screens = {}
    for s in names:
        env, file = STATIONS[s]
        path = pathlib.Path(os.environ.get(env) or HOME / file)
        if not path.is_file() or not Screen(path).n:
            missing.append(f'{s} ({path}, or set {env})')
        else:
            screens[s] = (path, Screen(path))
    if missing and not a.no_screen:
        print('screen.py: no word list for ' + '; '.join(missing) + '. Run with --no-screen to check the rest and report '
              'these as not screened.', file=sys.stderr)
        return 2
    heldj = {s: json.loads((ROOT / 'research' / s / 'held.json').read_text(encoding='utf-8')) for s in ('jukebox', 'gramophone')}
    cleared = set(json.loads((ROOT / 'research' / 'numbers' / 'held.json').read_text(encoding='utf-8')).get('cleared', {}))
    for h in heldj.values():
        cleared |= set(h.get('cleared', {}))
    bad = 0
    if 'jukebox' in screens and 'gramophone' in screens and shared(screens['jukebox'][0]) != shared(screens['gramophone'][0]):
        print('WARNING: the Jukebox\'s and the Gramophone\'s lists differ above "# Gramophone only"; they are meant to be one list')
    for s in names:
        if s not in screens:
            print(f'{s}: NOT SCREENED (--no-screen): no list, so nothing in its catalogs was checked')
            continue
        path, sc = screens[s]
        n, flagged = 0, []
        for item, f, text, key, who in entries(s):
            n += 1
            if sc.find(text) or TROUPE.search(who):
                flagged.append((item, f, key in cleared))
        held = []
        if s in heldj:  # a record held must not be in the catalog, unless Matt has cleared it
            held = sorted({item for item, _, _, _, _ in entries(s) if item in set(heldj[s]['ids']) - cleared})
        uncleared = [x for x in flagged if not x[2]]
        bad += len(uncleared) + len(held)
        print(f'{s}: screened with {path} ({sc.n} {"words" if sc.anywhere else "patterns"}): {n} recordings, '
              f'{len(flagged)} flagged' + (f', {len(flagged) - len(uncleared)} of them cleared by Matt' if len(flagged) > len(uncleared) else '')
              + (f'; {len(held)} held sides in the library' if held else ''))
        show = (lambda t: t) if a.show else sc.blot
        for item, f, ok in flagged:
            print(f'   {"cleared" if ok else "FLAGGED"}  {show(item)}  {show(f)}')
        for item in held:
            print(f'   HELD     {show(item)}')
    print('nothing flagged that hasn\'t been cleared' if not bad else f'{bad} flagged and not cleared: take them out, or have Matt listen')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
