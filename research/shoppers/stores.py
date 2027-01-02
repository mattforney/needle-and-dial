# SPDX-License-Identifier: MPL-2.0
"""The shops' tapes, one by one, from the list in tapes.json: what Kmart's stores played over their ceilings, and what played in
the other stores, the restaurants and the malls of America.

The list was made by hand (2 January 2027) from a search of the Archive. The heart of it is the tapes a Kmart worker kept,
one for each month from October 1989 and one for each week of half of 1992, with the announcements between the songs. Beside
them are the records S.S. Kresge's stores played before they were Kmarts; the Gap's, Abercrombie & Fitch's and other stores' own
tapes and discs; the programs that Muzak, AEI and 3M made for anybody who paid; and the radio stations that did the same for
people at home, beautiful music, with their own announcers. Left out of it: what somebody made since to sound like a store
(vaporwave, and mixes called "mall music"), and today's streams.

Read by hear.py, which listens to them, and by what lays out the weeks and makes the catalog.
"""
import bisect
import functools
import gzip
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.join(HERE, 'tapes.json')
LEAD = 2  # seconds a phone takes to load a recording, before each part of a tape

# Each store, service and station: its name, where it was (a store's trade, where it had branches everywhere), and the kind of
# thing it is, which says when its tapes are on (plan.py).
STORES = {
    # Kmart, and the dime stores it grew out of
    'kmart': ('Kmart', 'discount department stores', 'kmart'),
    'kmart-ads': ('Kmart', 'discount department stores', 'ads'),
    'kresge': ('S.S. Kresge', 'dime stores', 'kresge'),
    'kresge-xmas': ('S.S. Kresge', 'dime stores', 'xmas'),
    'kresge-training': ('S.S. Kresge', 'dime stores', 'talk'),
    # other stores
    'gap': ('Gap', 'clothing stores', 'mall'),
    'gapkids': ('GapKids', 'clothing stores', 'mall'),
    'babygap': ('babyGap', 'clothing stores', 'mall'),
    'gapbody': ('GapBody', 'clothing stores', 'mall'),
    'banana': ('Banana Republic', 'clothing stores', 'mall'),
    'abercrombie': ('Abercrombie & Fitch', 'clothing stores', 'mall'),
    'abkids': ('abercrombie kids', 'clothing stores', 'mall'),
    'talbots': ('Talbots', 'clothing stores', 'mall'),
    'mgr': ('Merry-Go-Round', 'clothing stores', 'mall'),
    'sunglass': ('Sunglass Hut', 'sunglasses and watches', 'mall'),
    'spencer': ('Spencer Gifts', 'novelty shops', 'mall'),
    'soundwarehouse': ('Sound Warehouse', 'record stores', 'mall'),
    'walmart': ('Walmart', 'discount department stores', 'aisle'),
    'wards': ('Montgomery Ward', 'department stores', 'aisle'),
    'debenhams': ('Debenhams', 'department stores, Britain', 'aisle'),
    'costplus': ('Cost Plus World Market', 'furniture and food', 'xmas'),
    'store': ('A store with no name on its tape', 'by AEI Music', 'mall'),
    'nrj': ('A store in France', 'by AEI Music', 'mall'),
    # where people ate, and a movie theater
    'redlobster': ('Red Lobster', 'seafood restaurants', 'table'),
    'quiznos': ('Quiznos', 'sandwich shops', 'table'),
    'showbiz': ('ShowBiz Pizza Place', 'pizza and a robot band', 'table'),
    'amc': ('AMC Theatres', 'before the movie', 'table'),
    # the services that sold music to anybody with a ceiling
    'muzak': ('Muzak', 'background music', 'muzak'),
    'muzak-cd': ('Muzak', 'background music', 'muzak'),
    'muzak-xmas': ('Muzak', 'background music', 'xmas'),
    'muzak-talk': ('Muzak', 'background music', 'talk'),
    '3m': ('3M', 'background music', 'muzak'),
    'seeburg': ('Seeburg', 'background music', 'muzak'),
    'rowe': ('Rowe Customusic', 'background music', 'muzak'),
    'tapemates': ('Tape-Mates', 'background music', 'muzak'),
    'philips': ('Philips', 'background music', 'muzak'),
    'lti': ('L.T.I. Music Bank', 'background music', 'muzak'),
    'aei': ('AEI Music', 'music for stores and restaurants', 'aei'),
    'aei-xmas': ('AEI Music', 'music for stores and restaurants', 'xmas'),
    'dmx-xmas': ('DMX', 'music for stores and restaurants', 'xmas'),
    # the same music at home: beautiful-music radio, and the firms that made its tapes
    'wger': ('WGER', 'Bay City, Michigan', 'radio'),
    'wgmz': ('WGMZ', 'Flint, Michigan', 'radio'),
    'wjoi': ('WJOI', 'Detroit', 'radio'),
    'wmbn': ('WMBN', 'Petoskey, Michigan', 'radio'),
    'kalamusic': ('Kalamusic', 'Kalamazoo, Michigan', 'radio'),
    'wrfm': ('WRFM', 'New York', 'radio'),
    'wtfm': ('WTFM', 'New York', 'radio'),
    'wpat': ('WPAT', 'Paterson, New Jersey', 'radio'),
    'whud': ('WHUD', 'Peekskill, New York', 'radio'),
    'wezn': ('WEZN', 'Bridgeport, Connecticut', 'radio'),
    'wkci': ('WKCI', 'New Haven, Connecticut', 'radio'),
    'wjib': ('WJIB', 'Boston', 'radio'),
    'wmnb': ('WMNB', 'North Adams, Massachusetts', 'radio'),
    'wdvr': ('WDVR', 'Philadelphia', 'radio'),
    'whp': ('WHP', 'Harrisburg, Pennsylvania', 'radio'),
    'williamsport': ('The cable system', 'Williamsport, Pennsylvania', 'radio'),
    'wjbr': ('WJBR', 'Wilmington, Delaware', 'radio'),
    'wfpg': ('WFPG', 'Atlantic City, New Jersey', 'radio'),
    'wdox': ('WDOX', 'Wildwood Crest, New Jersey', 'radio'),
    'wgay': ('WGAY', 'Washington, D.C.', 'radio'),
    'wjmd': ('WJMD', 'Washington, D.C.', 'radio'),
    'wwmd': ('WWMD', 'Hagerstown, Maryland', 'radio'),
    'whbc': ('WHBC', 'Canton, Ohio', 'radio'),
    'wwez': ('WWEZ', 'Cincinnati', 'radio'),
    'wloo': ('WLOO', 'Chicago', 'radio'),
    'wlak': ('WLAK', 'Chicago', 'radio'),
    'wezw': ('WEZW', 'Milwaukee', 'radio'),
    'ks95': ('KS95', 'St. Paul, Minnesota', 'radio'),
    'kbmr': ('KBMR', 'Bismarck, North Dakota', 'radio'),
    'kwhg': ('KWHG', 'Lincoln, Nebraska', 'radio'),
    'koez': ('KOEZ', 'Newton, Kansas', 'radio'),
    'wtfmk': ('WTFM', 'Kingsport, Tennessee', 'radio'),
    'wyde': ('WYDE', 'Birmingham, Alabama', 'radio'),
    'wrsa': ('WRSA', 'Decatur, Alabama', 'radio'),
    'wpch': ('WPCH', 'Atlanta', 'radio'),
    'wujm': ('WUJM', 'Charleston, South Carolina', 'radio'),
    'wezv': ('WEZV', 'Myrtle Beach, South Carolina', 'radio'),
    'wjyr': ('WJYR', 'Myrtle Beach, South Carolina', 'radio'),
    'wktz': ('WKTZ', 'Jacksonville, Florida', 'radio'),
    'wwlv': ('WWLV', 'Daytona Beach, Florida', 'radio'),
    'whoo': ('WHOO', 'Orlando, Florida', 'radio'),
    'wcvu': ('WCVU', 'Solana, Florida', 'radio'),
    'wavv': ('WAVV', 'Marco, Florida', 'radio'),
    'wlyf': ('WLYF', 'Miami', 'radio'),
    'wfba': ('WFBA', 'Kendall, Florida', 'radio'),
    'romantico': ('Radio Romántico', 'Willemstad, Curaçao', 'radio'),
    'kynd': ('KYND', 'Pasadena, Texas', 'radio'),
    'kmeo': ('KMEO', 'Phoenix', 'radio'),
    'kqyt': ('KQYT', 'Phoenix', 'radio'),
    'ksfi': ('KSFI', 'Salt Lake City', 'radio'),
    'kyss': ('KYSS', 'Missoula, Montana', 'radio'),
    'kixi': ('KIXI', 'Seattle', 'radio'),
    'kxl': ('KXL-FM', 'Portland, Oregon', 'radio'),
    'koit': ('KOIT', 'San Francisco', 'radio'),
    'ksby': ('KSBY', 'San Luis Obispo, California', 'radio'),
    'kruz': ('KRUZ', 'Santa Barbara, California', 'radio'),
    'kpmj': ('KPMJ', 'Oxnard, California', 'radio'),
    'bonneville': ('Bonneville', 'programs for radio stations', 'radio'),
    'schulke': ('Schulke Radio Productions', 'programs for radio stations', 'radio'),
    'tm': ('TM Productions', 'programs for radio stations', 'radio'),
    'format': ('A program service', 'programs for radio stations', 'radio'),
    'unknown': ('A station nobody wrote down', 'beautiful music', 'radio'),
}


LONGEST, LONG = 6000, 3600  # seconds: a recording longer than LONGEST is several, each LONG or so, cut at its pauses
SHORTEST = 420  # and one shorter than this isn't a program by itself
REST_DEEP, SONG_DEEP = 9, 25  # dB a pause is down: the least that's kept (hear.py), and what's nearly always between two songs
EMPTY = 20  # seconds of nothing on a recording that are left out


@functools.cache
def listed():
    """Every recording of the list, or the stretch of one that's its own (a to z, in seconds): the store or the station it's
    of, the day, month, year or decade it's from ('1992-02-02', '1992-02', '1992', '1960s'), and what it's called."""
    with open(LIST, encoding='utf-8') as f:
        rows = json.load(f)['tapes']
    return [{'i': ident, 'f': name, 'd': secs, 'st': store, 'day': day, 't': title, 'a': cut[0][0] if cut else 0, 'z': cut[0][1] if cut else secs} for ident, name, secs, store, day, title, *cut in rows]


@functools.cache
def heard():
    """What hear.py found on each recording, by 'item/file'."""
    path = os.path.join(HERE, 'heard.json.gz')
    if not os.path.exists(path):
        return {}
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def talking(spoken, t, room=3):
    """Whether somebody speaks at second t of a recording, or within `room` seconds of it."""
    n = bisect.bisect_right(spoken, [t + room, float('inf')])
    return any(b > t - room for _, b in spoken[max(0, n - 3):n])


def stretches(a, z, h):
    """Where a long recording is cut, so that each part is LONG or so: of all the ways to do it, the one with the evenest parts
    that start and end at its deepest pauses, where nobody is speaking."""
    n = max(1, round((z - a) / LONG))
    if z - a <= LONGEST:
        return [[a, z]]
    stops = [(t, down) for t, _, down in h.get('gaps', []) if a + 900 < t < z - 900 and not talking(h.get('spoken', []), t)]
    if not stops:  # not heard yet, or never quiet
        stops = [(a + (z - a) * k / n, 0) for k in range(1, n)]
    size = (z - a) / n
    best = {a: (0, None)}  # by where a part ends: what the way there costs, and where the part began
    for t, down in [*stops, (z, 60)]:
        ways = [(cost + ((t - b - size) / size) ** 2 * 10 + max(0, 45 - down) / 15, b) for b, (cost, _) in best.items() if 0.55 * size <= t - b <= 1.5 * size]
        if ways:
            best[t] = min(ways)
    if z not in best:
        return [[a, z]]
    cuts, t = [], z
    while t is not None:
        cuts.append(t)
        t = best[t][1]
    cuts.reverse()
    return [[b, c] for b, c in zip(cuts, cuts[1:], strict=False)]


@functools.cache
def tapes():
    """Every tape as plan.py and build.py take it: a recording from where its sound starts to where it ends, without what's
    empty in the middle, or a stretch of a long one. Its store and kind, its day, its title, its parts, [item, file, from, to],
    how long they last, and where it can stop sooner (stops: the second, by its own time, and how deep the pause is)."""
    out = []
    for x in listed():
        h = heard().get(f"{x['i']}/{x['f']}", {})
        a, z = x['a'], x['z']
        if h:
            a = max(a, round(h['start'] - 0.3, 1)) if h['start'] > 1 else a
            z = min(z if x['z'] < x['d'] else h['secs'], round(h['end'] + 0.7, 1))
        empty = [d for d in h.get('dead', []) if d[1] - d[0] >= EMPTY]
        cuts = stretches(a, z, h)
        for n, (b, c) in enumerate(cuts):
            parts, at = [], b
            for d0, d1 in empty:
                if d1 > at and d0 < c:
                    parts.append([x['i'], x['f'], at, min(c, d0 + 0.5)])
                    at = max(at, d1 - 0.3)
            parts.append([x['i'], x['f'], at, c])
            parts = [[i, f, round(p, 1), round(q, 1)] for i, f, p, q in parts if q - p >= 20]
            stops, done = [], 0
            for _, _, p, q in parts:
                stops += [(done + t - p, down) for t, _, down in h.get('gaps', []) if p < t < q and not talking(h.get('spoken', []), t, 1)]
                done += math.ceil(q - p) + LEAD
            if not parts or done - LEAD < (SHORTEST if STORES[x['st']][2] != 'talk' else 60):
                continue
            key = f"{x['i']}/{x['f']}" + (f'@{int(b)}' if len(cuts) > 1 else '')
            out.append({'key': key, 'st': x['st'], 'kind': STORES[x['st']][2], 'day': x['day'], 't': x['t'] + (f', hour {n + 1}' if len(cuts) > 1 else ''), 'parts': parts, 'd': done - LEAD, 'stops': stops})
    return out
