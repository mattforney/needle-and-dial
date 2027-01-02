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
import functools
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.join(HERE, 'tapes.json')


@functools.cache
def listed():
    """Every recording of the list, or the stretch of one that's its own (a to z, in seconds): the store or the station it's
    of, the day, month, year or decade it's from ('1992-02-02', '1992-02', '1992', '1960s'), and what it's called."""
    with open(LIST, encoding='utf-8') as f:
        rows = json.load(f)['tapes']
    return [{'i': ident, 'f': name, 'd': secs, 'st': store, 'day': day, 't': title, 'a': cut[0][0] if cut else 0, 'z': cut[0][1] if cut else secs} for ident, name, secs, store, day, title, *cut in rows]
