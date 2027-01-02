# SPDX-License-Identifier: MPL-2.0
"""87.9's other Americans, tape by tape, from the list in america.json.

shows.py reads Pirate Cat Radio's last year, and the station's first guests, from uploads whose names follow a pattern. These
follow none: WSQT's news from Washington, Milwaukee's Pirate Station, Radio Valencia, which took 87.9 up in San Francisco after
Pirate Cat, the teenagers of Yonkers who were on it in 1971, and two dozen more with a tape or a few each; and the rest of Santa
Cruz's and Olympia's shows, whose first five shows.py has. So the list was made by hand (2 January 2027), from a search of the
Archive, and a computer heard the tapes for their dates, hours and DJs. Some of Yonkers' oldest are stretches of The Pirate's
Cove, the show on which one of its pirates played them years later. Left out of it: the shortwave pirates, which are 6925's;
stations that were on the web alone; licensed stations' programs about pirates; hours with nothing on them; and second copies,
found by their sound (copies.py). Santa Cruz's DJs have put more than a thousand hours up, so its longest-running shows have a
share each, from all their years. Nothing is left out for what is said on it (the owner, 27 December 2026).

Read by plan879.py, which lays out the weeks, and build.py, which makes the catalog.

  python3 research/pirates/america.py     puts the true length of each tape that has been measured in the list
"""
import functools
import json
import os

import land
import shows

HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.join(HERE, 'america.json')
EVENINGS = (*shows.EVENING, 0, 1)

# Each station: its name, where it was, and the hours that suit a tape of its that doesn't say when it was made
STATIONS = {
    # the capital, 2010 to 2013
    'wsqt': ('WSQT', 'Washington, D.C.', (17, 18)),
    # New York, from 1970
    'wkov': ('WKOV', 'Yonkers, New York', EVENINGS),
    'wsex': ('WSEX', 'Yonkers, New York', EVENINGS),
    'wxmn': ('WXMN', 'Yonkers, New York', EVENINGS),
    'kprc': ('KPRC', 'Monticello, Maine', EVENINGS),  # Yonkers' too: its studio was there, its transmitter in Maine
    'kpf': ('KPF-941', 'Yonkers, New York', EVENINGS),
    'nine': ('Stereo 9 FM', 'New York', EVENINGS),
    'whot': ('WHOT', 'Brooklyn', EVENINGS),
    'wrbz': ('WRBZ', 'Brooklyn', EVENINGS),
    'free': ('Free 103.9', 'Brooklyn', EVENINGS),
    'ny': ('Pirates of New York', 'New York', EVENINGS),
    # at sea: a minesweeper off New Jersey for a day in 1973, and a freighter off Long Island for five in 1987
    'rfa': ('Radio Free America', 'off Cape May, New Jersey', range(12, 22)),
    'rni': ('Radio Newyork International', 'off Long Island', EVENINGS),
    # New England and Pennsylvania
    'sbn': ('Stenson Broadcasting Network', 'Worcester, Massachusetts', EVENINGS),
    'bigcity': ('Big City Radio', 'Boston', EVENINGS),
    'rfb': ('Radio Free Brattleboro', 'Vermont', EVENINGS),
    'mix95': ('Mix 95', 'Philadelphia', EVENINGS),
    'pitt': ('97.9 FM', 'Pittsburgh', EVENINGS),
    # the Middle West
    'wtps': ('WTPS, the Pirate Station', 'Milwaukee', EVENINGS),
    'btr': ('BTR', 'Milwaukee', EVENINGS),
    'wicked': ('Wicked Radio', 'Wisconsin', EVENINGS),
    'redline': ('Redline Radio', 'Chicago', range(12, 20)),
    'hrr': ('Human Rights Radio', 'Springfield, Illinois', range(8, 20)),
    'rfd': ('Radio Free Detroit', 'Detroit', EVENINGS),
    'flint': ('Radio Free Flint', 'Michigan', EVENINGS),
    'mpls': ('Pirates of Minneapolis', 'Minneapolis', range(12, 24)),
    'pillsbury': ('Pillsbury House Radio', 'Minneapolis', range(9, 18)),
    'kaw': ('KAW', 'Lawrence, Kansas', EVENINGS),
    'kc': ('100.5 FM', 'Kansas City, Kansas', EVENINGS),
    'derbycon': ('Radio Free Derbycon', 'Louisville, Kentucky', range(24)),
    # the West: Santa Cruz and Olympia, whose tapes say their hours more often than not, were on around the clock
    'frsc': (*shows.SOURCES['frsc'], range(9, 24)),
    'olympia': (*shows.SOURCES['olympia'], range(9, 24)),
    'pvr': ('Poudre Valley Radio', 'Fort Collins, Colorado', EVENINGS),
    'frb': ('Free Radio Berkeley', 'California', EVENINGS),
    'hilltop': ('Free Radio Hilltop', 'Berkeley, California', EVENINGS),
    'tree': ('Tree Radio Berkeley', 'California', EVENINGS),
    'blr': ('Berkeley Liberation Radio', 'California', EVENINGS),
    'sflr': ('San Francisco Liberation Radio', 'San Francisco', EVENINGS),
    'valencia': ('Radio Valencia', 'San Francisco', EVENINGS),
    'kblt': ('KBLT', 'Los Angeles', EVENINGS),
    'mountain': ('The Mountain Radio Project', 'Los Angeles', EVENINGS),
    'rasd': ('radioActive San Diego', 'San Diego', EVENINGS),
    'vine': ('The Vine-Ripened Empire', 'Seattle', EVENINGS),
    'kbutt': ('KBUTT', 'Oregon', range(12, 20)),
}

# The stations whose tapes are of several shows, each named before a colon in its title, and what's on it after
SHOWS = {'valencia', 'frsc', 'olympia'}


@functools.cache
def listed():
    """The list as it's kept (america.json)."""
    with open(LIST, encoding='utf-8') as f:
        return json.load(f)


def lengths():
    """How long each recording is, in seconds, by 'item/file'."""
    return {f'{ident}/{name}': secs for ident, name, secs, *_ in listed()['tapes']}


@functools.cache
def cuts():
    """The recordings that hold several programs, or more than the one: the seconds each runs from and to, by 'item/file'."""
    out = {}
    for ident, name, _, _, _, _, _, *more in listed()['tapes']:
        if len(more) > 1:
            out.setdefault(f'{ident}/{name}', []).append(tuple(more[1]))
    return {k: sorted(v) for k, v in out.items()}


def key(ident, name, at=0):
    """What a program goes by, from a second of its recording: 'item/file', and the second it starts at on a recording that's cut."""
    found = [a for a, _ in cuts().get(f'{ident}/{name}', []) if a <= at]
    return f'{ident}/{name}' + (f'@{found[-1]}' if found else '')


def until(ident, name, at, secs):
    """Where the program that has a second of a recording ends: where it's cut, or with the recording."""
    return min([z for a, z in cuts().get(f'{ident}/{name}', []) if a <= at < z], default=secs)


def tapes():
    """Every program, as shows.others() gives the other guests': its station and what it's called, the day it aired as far as
    it's known, the day of the week and the hours it was on, and the stretches of its recordings with something on them. One
    that came in several parts is one program, and a tape of half a day is several."""
    out, dead = [], shows.quiet()
    for ident, name, secs, st, day, at, title, *more in listed()['tapes']:
        part, (start, end) = more[0] if more else 0, more[1] if len(more) > 1 else (0, secs)
        parts = shows.sounding(ident, name, min(end, secs), dead, start)
        if part > 1:
            out[-1]['parts'] += parts
            continue
        hour = (int(at[:2]) * 60 + int(at[3:]) + 15) // 60 % 24 if at else None  # from a quarter to, it's the next hour's
        show = title.split(':')[0] if st in SHOWS else st
        out.append({'src': st, 'show': shows.letters(show), 't': title, 'day': day, 'hour': hour, 'parts': parts, 'listed': True})
    for x in out:
        made = shows.made(x)
        x['d'] = shows.lasts(x['parts'])
        x['wd'] = made.weekday() if made else None
        x['suits'] = STATIONS[x['src']][2] if x['hour'] is None else tuple((x['hour'] + n) % 24 for n in range(-(-x['d'] // 3600)))
    return out


if __name__ == '__main__':
    land.true(LIST, 'talk_fm879')
