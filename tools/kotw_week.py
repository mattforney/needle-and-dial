#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""KOTW's week: what 840's daytimer airs each day, from sunrise to sunset in Ottumwa, drafted from its lineup.

The lineup is Matt's (his calls of 9 to 12 Dec 2026, and of 22 Dec on the six questions in "KOTW's daytime lineup"): a
small town's full-service station, other small towns' own shows in KOTW's hours. GRID below is that week, in Central
time. Every hour opens with NND News Radio, commercials and the weather, and KOTW News at its times on weekdays; "after
that, commercials and fillers as necessary so the programming fits within hour-long blocks". A show stops only at its own
breaks, or between two songs, never in the middle of a segment (his marks of 23 Dec). A ball game carries none of the
news. KOTW is on the air from sunrise to sunset, so the hours at either end of the day come and go with the sun
(tools/ndlib.py, daytimer_day): a block the sun never reaches isn't drafted.

Which episode airs: the one whose own date is nearest the day's in the year, on its own weekday where it can be, from
those not yet aired (pick()), so a show talks of the season it's heard in; a set with no dates goes on in its order from
where the weeks before left it. An episode comes round again only once all of its show has aired, and four months on.

  python3 tools/kotw_week.py MONDAY [MONDAY ...] --sample [FILE]

writes the recordings those weeks would play, in groups, for the measuring run (research/kotw/clocks_sample.json, which
research/kotw/measure.py reads on GitHub's servers).

  python3 tools/kotw_week.py --next --missing

drafts next week where the catalog hasn't it: the weekly chain's call (.github/workflows/archive-check.yml on Saturday,
and library-survey.yml on the Sunday before with the Monday it measures, --missing). A week before KOTW's first (its
"start" in src/stations.json), one with its snapshot, or one before a week the catalog has already is left as it is.
"""
import argparse
import datetime as dt
import itertools
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kotw_layout as LY  # noqa: E402  (an hour's programs between its news and its breaks)
import kotw_points as KP  # noqa: E402  (which shows are records)
import kotw_shows as KS  # noqa: E402  (the shows and their episodes)
import mp3_marks as MM  # noqa: E402  (which bytes of a recording a stretch is)
import ndlib  # noqa: E402  (the schedule's weeks, and Ottumwa's sun)
from wemp_week import dumps, has_lineup  # noqa: E402  (840's catalogs in their own layout; whether a snapshot has a lineup)

CENTRAL = ZoneInfo('America/Chicago')
SAMPLE = os.path.join(ROOT, 'research', 'kotw', 'clocks_sample.json')
POINTS = os.path.join(ROOT, 'research', 'kotw', 'points.json')

# What's left of a show once its own station's commercials are cut out of it, roughly: enough to plan an hour by. The
# measured recordings say how much, when the hour is laid out. 1 for a show not named: posted without them.
KEEP = {'dial': 0.84, 'dialsat': 0.84, 'horses': 0.87, 'thrifty': 0.84, 'playaction': 0.75, 'mayor': 0.84, 'danw': 0.84, 'turner': 0.84, 'coach': 0.84,
        'markw': 0.78, 'myb': 0.84, 'maxhealth': 0.84, 'truehealth': 0.84, 'campbell': 0.88, 'sportstalk': 0.78, 'tailgate': 0.84, 'coaches': 0.84, 'cir': 0.84}
# What fills out an hour its shows leave short, by the hour, each once if an episode of it fits: Bend's Your Town, an
# interview of ten minutes to half an hour, or several, and features of a few minutes each. Your Town goes before the
# hour's own show at 10 (its place in the lineup), the rest after.
FILL = {8: ('newsmakers', 'chamber'), 9: ('pets', 'chamber'), 10: ('yourtown', 'yourtown', 'yourtown', 'chamber'),
        11: ('yourtown', 'newsmakers', 'yourtown', 'newsmakers'), 12: ('newsmakers', 'chamber', 'newsmakers', 'yourtown', 'pets')}
HOUR = 49  # minutes of an hour's programs, between its news and its breaks
SPARE = 0.6  # what a minute of records goes toward filling its block: more are picked than it holds, as shows are left at a song's end; what isn't played is given back
REST = 120  # days before a show's episode may air again
HOLIDAYS = {(12, 24), (12, 25), (12, 31), (1, 1), (7, 4)}  # days whose own shows talk of nothing else
SEASON = 45  # days, at most, between a filler's own date and the day it airs: an interview is about what's coming up
TIMELY = ('farm', 'chamber')  # features held to that too, and to REST, though the day has a place for them: there are few
LATER = 7  # days' distance added to an episode better kept for its own week, still to come
AGAIN = 21  # days' distance added to an episode as long, to the second, as one just aired: often the same show, posted again for a week off

# The weekday's half hour at 10:30, its hour at 11 and its music, Monday to Friday.
HALF = ('horses', 'thrifty', 'playaction', 'father', 'campbell')
MUSIC = ('wpxn', 'bps', ('jamboree', 'solidgold'), 'drjazz', 'mintz')
TOWNS = ('wlng', 'maddaddy', 'kvik', 'kcln', 'wgqr', 'kinkel')  # every other Monday, one of these stations' tapes in WPXN's place
MIDDAY = {'wpxn': (10 * 60, 15 * 60 + 30)}  # few of WPXN's tapes cover its block at their own hours: once those have aired lately, one that began between these times plays as records do
COUNTRY = ('wxxq', 'wow', 'krcs', 'kbcw', 'wolt', 'kkow', 'kclc')  # and every other Wednesday one of these country stations' first, the weeks between
NOON = ('bugs', 'pets', 'chamber', 'pets', 'bugs')  # the noon half hour's local feature, by weekday
RECORDS = ('mostly', 'rhythm', 'swing', 'frank', 'dusty')  # Sunday's old records, an hour at a time
KIN = {k: want for want in (*MUSIC, TOWNS, COUNTRY, RECORDS) if isinstance(want, tuple) for k in want}  # the shows one day's records are from, where they're several
FEATURES = ('yourtown', 'newsmakers', 'chamber', 'pets', 'bugs')  # what fills a stretch a show left by ending early
ANYTIME = ('pets',)  # and, where none of those is near enough its own time of year, one that needn't be
LAST = ('pets', 'bugs')  # and one of these before minutes of nothing, heard in the last half hour or not
TUNES = ('cmt',)  # and first, among the records, a quarter hour of more
CLOCKED = ('gmc', 'standard', 'wpxn')  # the shows on their own clock, which a feature may come in the middle of
SPACED = ('chamber', 'pets', 'bugs')  # the shortest of them, the same voice every time: not twice in half an hour
MOST = 4  # times a day, at most, that one of those airs, unless there'd be minutes of nothing
GAMES = {5: (((8, 25), (11, 10), 'football'), ((12, 1), (3, 8), 'basketball'), ((4, 1), (8, 15), 'legion')),  # Saturday's and Sunday's game, by season
         6: (((4, 1), (10, 7), 'sox'), ((10, 8), (11, 25), 'volleyball'), ((12, 1), (3, 8), 'basketball'))}
# KOTW's first week on the air has tapes of stations much like it, too few for a weekly place (its lineup, 22 Dec 2026): by
# weekday and hour, what takes the place of the block that starts then, as blocks() lists them.
FIRST = {(0, 13): [(13 * 60, 16 * 60, 'music', ['wsbs', TOWNS])], (1, 11): [(11 * 60, 12 * 60, 'hour', ['partyline'])],
         (2, 13): [(13 * 60, 14 * 60, 'hour', ['krcs']), (14 * 60, 16 * 60, 'music', [MUSIC[2]])],
         (5, 13): [(13 * 60, 15 * 60, 'game', ['basketball']), (15 * 60, 16 * 60, 'hour', ['auction']), (16 * 60, 17 * 60, 'music', ['edge'])]}
ONE = (COUNTRY, 'wsbs', 'krcs')  # among a day's records, one tape of these: there are few


def within(day, a, b):
    """Whether a date is in a season, from month and day a to month and day b, over New Year's where b is before a."""
    x = (day.month, day.day)
    return a <= x <= b if a <= b else x >= a or x <= b


def odd(day):
    """Whether a day is in one of the schedule's odd weeks: what takes turns, takes them by the week."""
    return ndlib.date_week((day - dt.timedelta(days=day.weekday())).isoformat()) % 2 == 1


def first_week(day):
    """Whether a day is in KOTW's first week on the air (src/stations.json, its "start")."""
    start = ndlib.STARTS.get('kotw')
    return start is not None and 0 <= (day - dt.date.fromisoformat(start)).days < 7


def eleven(day):
    """The weekday's hour at 11. Monday's is the mayor's show, and the one Dan Williams kept up after it, in turn with Ali
    Turner's; Wednesday's, Clarksville's businesses, is Tuesday's too for the half of the year Valley Talk has no shows from
    (all of them are from a May to September), in turn with a Clarksville chiropractor's; Thursday's is a football coach's in
    season, then the kitchen's until spring."""
    wd, summer = day.weekday(), within(day, (4, 15), (9, 30))
    if wd == 0:
        return ('turner',) if odd(day) else ('mayor', 'danw')
    return {1: ('valley',) if summer else ('myb',) if odd(day) else ('maxhealth', 'truehealth'), 2: ('myb',), 3: ('coach',) if within(day, (8, 20), (11, 10)) else ('valley',) if summer else ('julia',), 4: ('markw',)}[wd]


def music_of(day):
    """The weekday's records, 1 to 4, a list of shows. Monday's are WPXN's days, in turn with a tape or two of another small
    town's station; Wednesday's two shows of country have an old tape of a country station before them every other week."""
    wd = day.weekday()
    return [TOWNS] if wd == 0 and odd(day) else [COUNTRY, MUSIC[wd]] if wd == 2 and not odd(day) else [MUSIC[wd]]


def blocks(day, on, off):
    """A day's blocks, in order, that the sun reaches between on and off (minutes after midnight, Central): (from, to, how,
    shows), the times in minutes too. how: 'hour', shows that fit their hours whole; 'live', a morning show or a day's tape
    that keeps its own clock; 'music', a day's records, as many shows as it takes, the last going on in its next block and
    left at a song's end where the day has no other; 'game', a ball game, and what follows it to the block's end. A block
    that starts between hours starts once the one before it has ended. A show may be a tuple: whichever of them has the
    episode nearest the day."""
    wd, T = day.weekday(), lambda h, m=0: h * 60 + m
    if wd < 5:
        music, talk = music_of(day), wd in (0, 3)  # Sports Talk's afternoons
        b = [(T(5, 30), T(6), 'hour', ['cmt']), (T(6), T(9), 'live', ['gmc']), (T(9), T(10), 'hour', ['dial']),
             (T(10), T(11), 'hour', [HALF[wd]]), (T(11), T(12), 'hour', [eleven(day)]),
             (T(12), T(13), 'hour', ['farm', 'history', NOON[wd], 'votts']), (T(13), T(16), 'live' if music == ['wpxn'] else 'music', music),
             (T(16), T(16, 30), 'hour', ['harvey', 'kornsports', 'science'])]
        evening = {0: 'bps', 2: 'edge'}[wd] if wd in (0, 2) and off >= T(17, 30) else music[-1]  # a second show for a long Wednesday
        b.append((T(16, 20), T(18), 'hour', ['sportstalk']) if talk else (T(16, 20), T(18), 'music', [evening]))
        if within(day, (3, 14), (9, 26)):
            if wd in (1, 4) and within(day, (5, 24), (7, 31)):
                b.append((T(18), T(21), 'game', [('baseball', 'softball') if wd == 1 else ('softball', 'baseball')]))
            else:
                b.append((T(18), T(19), 'hour', [('sears', 'mutual')]))
                b += [(T(19), T(20), 'hour', ['mystery']), (T(20), T(21), 'music', [evening])] if off >= T(20) else [(T(19), T(20), 'music', [evening])]
        else:
            b.append((T(18), T(19), 'music', [evening]))
    elif wd == 5:
        coaches = within(day, (8, 20), (2, 20))  # football's, then the winter teams'
        b = [(T(5), T(8), 'music', ['clay']), (T(8), T(9), 'hour', ['coaches']) if coaches else (T(8), T(9), 'music', ['clay']), (T(9), T(10), 'hour', ['dialsat']),
             (T(10), T(11), 'hour', ['julia']), (T(11), T(12), 'hour', ['garden']), (T(12), T(13), 'hour', ['tailgate'])]
        game = next((g for a, e, g in GAMES[5] if within(day, a, e)), None)
        after = (['quizbowl'] * 4 if within(day, (9, 1), (11, 30)) else []) + ['edge']
        b.append((T(13), T(17), 'game', [game, *after]) if game else (T(13), T(15), 'hour', ['cir']))
        if not game:
            b.append((T(15), T(17), 'music', ['edge']))
        b.append((T(17), T(18), 'hour', ['genmills']) if within(day, (2, 13), (11, 10)) else (T(17), T(18), 'music', ['edge']))
        b += [(T(18), T(18, 35), 'hour', ['riders']), (T(18, 35), T(21), 'music', ['clay'])] if within(day, (3, 1), (11, 10)) else [(T(18), T(21), 'music', ['clay'])]
    else:
        game = next((g for a, e, g in GAMES[6] if within(day, a, e)), None)
        late = 'countdown' if odd(day) else RECORDS
        b = [(T(5, 30), T(6), 'hour', ['cmt']), (T(6), T(8), 'live', ['standard']), (T(8), T(8, 36), 'hour', [('haysmill', 'moll', 'newhope')]), (T(8, 36), T(9, 27), 'music', ['appalachian']),
             (T(9, 27), T(10), 'hour', [('gospel', 'unshackled')]), (T(10), T(13), 'music', [RECORDS])]
        b.append((T(13), T(17), 'game', [game, late]) if game else (T(13), T(17), 'music', [late]))
        b.append((T(17), T(21), 'music', ['bigbroadcast'] if within(day, (3, 1), (11, 10)) else [late]))
    if first_week(day):
        b = [y for x in b for y in FIRST.get((wd, x[0] // 60), [x])]
    return [x for x in b if x[1] > on and x[0] < off]


class Airing:
    """What has aired, and what airs next: each show's episodes, and those played. Not one left out once it was heard
    (points: tools/kotw_points.py's 'out')."""

    def __init__(self, surveys=None, points=None):
        self.surveys, self.eps, self.used, self.last = surveys if surveys is not None else {}, {}, {}, {}
        self.points = points or {}
        self.out = {k for k, p in self.points.items() if p.get('out')}

    def known(self, ep):
        """Whether an episode's recordings have all been measured."""
        return all(f'{i}/{f}' in self.points for i, f, _ in ep['p'])

    def secs(self, key, ep):
        """What an episode plays, in seconds, its own station's breaks cut out: as measured, or else roughly (KEEP)."""
        if not self.known(ep):
            return ep['secs'] * KEEP.get(key, 1)
        return sum(p['d'] - sum(b - a for a, b in p['cut']) for p in (self.points[f'{i}/{f}'] for i, f, _ in ep['p']))

    def episodes(self, key):
        if key not in self.eps:
            self.eps[key] = [e for e in KS.episodes(key, self.surveys) if not any(f'{i}/{f}' in self.out for i, f, _ in e['p'])] if key in KS.SHOWS else []
        return self.eps[key]

    def aired(self, key, files, day):
        """Note an episode's recordings, (item, file, ...) each, as played on a day."""
        used = self.used.setdefault(key, {})
        for f in files:
            self.last[key, *f[:2]], used[tuple(f[:2])] = used.get(tuple(f[:2])), day

    def dropped(self, key, files):
        """Take that back, for an episode there turned out to be no room for: it's free again."""
        for f in files:
            before = self.last.get((key, *f[:2]))
            if before:
                self.used[key][tuple(f[:2])] = before
            else:
                self.used[key].pop(tuple(f[:2]), None)

    def pick(self, keys, day, ok=lambda e: True, fill=False):
        """The episode for a day from a show, or from several (a tuple): (show, episode), or None. Of those not aired, the
        nearest to the day in the year (apart()), and AGAIN more where it may be one just aired; an undated one, in its
        set's order after the last aired, before any more than two months off. Where all have aired, the nearest of those
        not heard for REST days; and failing that the one heard longest ago, but not to fill out an hour (fill)."""
        best = None
        for key in keys if isinstance(keys, tuple) else (keys,):
            if not within(day, *KS.SHOWS.get(key, {}).get('only', ((1, 1), (12, 31)))):
                continue
            eps, used = self.episodes(key), self.used.get(key, {})
            heard = [max((used[f[:2]] for f in e['p'] if f[:2] in used), default=None) for e in eps]
            at = max((n for n, x in enumerate(heard) if x and not eps[n]['dt']), default=-1)
            lately = {round(e['secs']) for e, x in zip(eps, heard, strict=True) if x and (day - x).days < REST and e['secs'] > 1200}
            for n, e in enumerate(eps):
                if not ok(e):
                    continue
                last = heard[n]
                rank = 0 if last is None else 1 if (day - last).days >= REST else 2
                if rank == 2 and fill:
                    continue
                near = (apart(day, KS.aired_on(e['dt'])) + (AGAIN if round(e['secs']) in lately else 0), e['dt']) if e['dt'] else (60 + (n - at - 1) % len(eps) / 1000, '')
                cost = (rank, last.toordinal() if rank == 2 else 0, *near)
                if best is None or cost < best[0]:
                    best = (cost, key, e)
        return best and best[1:]


def apart(day, was):
    """How far an episode's date is from a day of the year, in days, a day and a half more off its weekday. A holiday's
    show is that day's, whatever its weekday, and SEASON further off from any other; so is one from the weeks before
    Christmas, once that's over. One whose own week is still to come this month is LATER more, kept for it."""
    ahead = (was.timetuple().tm_yday - day.timetuple().tm_yday) % 365
    n, holiday = min(ahead, 365 - ahead), (was.month, was.day) in HOLIDAYS
    if holiday and (was.month, was.day) == (day.month, day.day):
        return 0
    past = holiday or (within(was, (12, 5), (12, 25)) and within(day, (12, 26), (2, 28)))
    return n + (0 if day.weekday() == was.weekday() else 1.5) + (SEASON if past else 0) + (LATER if 3 <= ahead <= 30 else 0)


def in_season(day, ep):
    """Whether an episode is near enough its own time of year to fill out an hour."""
    return not ep['dt'] or apart(day, KS.aired_on(ep['dt'])) <= SEASON


def day_of(monday, since=None):
    """A week's days, from its Monday, or those from a date on (since)."""
    days = [dt.date.fromisoformat(monday) + dt.timedelta(days=i) for i in range(7)]
    return [d for d in days if since is None or d >= since]


def sun(day):
    """KOTW's sign-on and sign-off on a date, in minutes after midnight, Central."""
    return [t.astimezone(CENTRAL).hour * 60 + t.astimezone(CENTRAL).minute for t in ndlib.daytimer_day(day)]


def fits(day, how, shows, want, a, e, on, off):
    """What a day's block asks of an episode: a tape that keeps its own clock is on all through it, a show alone in less
    than an hour is short enough, a farm report is from near its own time of year (TIMELY), and a show that says what day
    it is has that date ('today')."""
    if KS.SHOWS.get(want, {}).get('today'):
        return lambda ep: ep['dt'][5:] == f'{day:%m-%d}'
    if how == 'live':
        return covers(want, max(a, on), min(e, off))
    if how == 'hour' and len(shows) == 1:
        return within_block(a, e, on)
    return (lambda ep: in_season(day, ep)) if want in TIMELY else lambda ep: True


def strips(monday, air, since=None):
    """The shows a week has on several days, their episodes given out together: each day's nearest, then two days' changed
    places wherever that brings them nearer their own dates (Christmas Eve's to Christmas Eve). {(day, from, show): (show, episode)}."""
    at, out, far = {}, {}, lambda slot, x: apart(slot[0], KS.aired_on(x[1]['dt']))
    for day in day_of(monday, since):
        on, off = sun(day)
        for a, e, how, shows in blocks(day, on, off):
            for want in shows if how in ('hour', 'live') else ():
                at.setdefault(want, []).append((day, a, fits(day, how, shows, want, a, e, on, off)))
    for want, days in at.items():
        if len({day for day, _, _ in days}) < 2:
            continue
        got = []
        for day, _, ok in days:
            got.append(air.pick(want, day, ok, fill=want in TIMELY))
            if got[-1]:
                air.aired(got[-1][0], got[-1][1]['p'], day)
        better = True
        while better:
            better = False
            for n in range(len(got)):
                for m in range(n):
                    x, y = got[n], got[m]
                    if x and y and x[1]['dt'] and y[1]['dt'] and days[n][2](y[1]) and days[m][2](x[1]) and far(days[n], y) + far(days[m], x) < far(days[n], x) + far(days[m], y):
                        got[n], got[m], better = y, x, True
        for (day, a, _), found in zip(days, got, strict=True):
            if found:
                air.aired(found[0], found[1]['p'], day)
                out[day, a, want] = found
    return out


def plan(monday, air, since=None):
    """The week's blocks and the episodes they play: [(day, block, [(show, episode, whether it's only filling), ...]), ...]."""
    out, given = [], strips(monday, air, since)
    for day in day_of(monday, since):
        on, off = sun(day)
        going, station = {}, {}  # the day's records: what's left of the last show in the block before, and whose tapes a day of TOWNS has
        for a, e, how, shows in blocks(day, on, off):
            if how == 'live' and shows[0] in MIDDAY and not air.pick(shows[0], day, fits(day, how, shows, shows[0], a, e, on, off), fill=True):
                how = 'music'
            got, need = [], min(e, off + 5) - max(a, on - 15)
            for n, want in enumerate(shows):
                if how == 'music' or (how == 'game' and n and n == len(shows) - 1):
                    # as many as the block holds, with its hours' news and commercials, less what's left from before
                    room = need - sum(air.secs(k, x) for k, x, _ in got) / 60 - going.get(want, 0)
                    while room > 0:
                        found = (air.pick(station[want], day, fill=True) if want in station else None) or air.pick(want, day, midday(want))
                        if not found:
                            break
                        if want is TOWNS:
                            station[want] = found[0]
                        got.append((*found, False))
                        air.aired(found[0], found[1]['p'], day)
                        room -= air.secs(*found) / 60 * SPARE
                        if want in ONE:
                            break
                    if want not in ONE:
                        going[want] = -room
                    continue
                found = given.get((day, a, want)) or air.pick(want, day, fits(day, how, shows, want, a, e, on, off), fill=want in TIMELY)
                if found:
                    got.append((*found, False))
                    air.aired(found[0], found[1]['p'], day)
            if how == 'hour' and e - a >= 60:
                more = filling(day, a, e, got, air)
                got = [x for x in more if a == 600 and x[0] == 'yourtown'] + got + [x for x in more if a != 600 or x[0] != 'yourtown']
            out.append((day, (a, e, how), got))
    return out


def within_block(a, e, on):
    """Whether an episode is short enough for a block of less than an hour, after its news, the break before it or the
    sign-on."""
    first = on * 60 + ANTHEM + LY.JOIN if on > a else a * 60 + (LY.TOP if a % 60 == 0 else OPEN)
    return lambda ep: e - a >= 60 or ep['secs'] <= e * 60 - first - LY.TAIL


def filling(day, a, e, got, air):
    """What fills out an hour (or two) whose shows leave it short, a few minutes at least: each filler show's nearest
    episode that fits what's left, while more than a few minutes are. None of a show the hour has already."""
    room, out = HOUR * (e - a) / 60 - (3 if a <= 735 < e else 0) - sum(air.secs(key, ep) / 60 for key, ep, _ in got), []
    for key in FILL.get(a // 60, ()):
        if any(key == k for k, _, _ in got):
            continue
        fit = lambda x, k=key, most=60 * (room + 2): air.secs(k, x) <= most and in_season(day, x)  # noqa: E731
        found = (air.pick(key, day, lambda x, ok=fit: air.known(x) and ok(x), fill=True) or air.pick(key, day, fit, fill=True)) if room > 3 else None
        if found:
            out.append((*found, True))
            air.aired(key, found[1]['p'], day)
            room -= air.secs(key, found[1]) / 60
    return out


def midday(want):
    """What a day's records ask of a tape that has a clock of its own (MIDDAY): that it's not from the morning or the night."""
    a, b = MIDDAY.get(want, (0, 0))
    return lambda ep: not b or a <= KS.starts(want, ep['p'][0][1]) <= b


def covers(key, a, e):
    """Whether an episode that keeps its own clock is on from a to e, a quarter hour short at most at either end."""
    def ok(ep):
        at = KS.starts(key, ep['p'][0][1])
        return at is not None and at <= a + 15 and at + ep['secs'] / 60 >= e - 15
    return ok


def sample(plans, most=8.0):
    """The recordings of drafted weeks in groups for the measuring run: a station's together, so what recurs on it is heard
    to, in groups of about `most` hours at most, and of a long tape only the hours that air (from, to)."""
    seen, by = set(), {}
    for day, (a, e, how), got in plans:
        on, off = sun(day)
        for key, ep, _ in got:
            for item, file, secs in ep['p']:
                if (item, file) in seen:
                    continue
                seen.add((item, file))
                x = {'sh': key, 'dt': ep['dt'], 'i': item, 'f': file, 'd': secs}
                if how == 'live':
                    at = KS.starts(key, file)
                    x['from'], x['to'] = max(0, (max(a, on) - 20 - at) * 60), min(secs, (min(e, off) + 10 - at) * 60)
                elif e > off and secs > (off + 15 - a) * 60:  # sunset ends it early
                    x['to'] = (off + 15 - a) * 60
                by.setdefault(KS.SHOWS[key]['of'], []).append(x)
    hours = lambda x: (x.get('to', x['d']) - x.get('from', 0)) / 3600  # noqa: E731
    groups = []
    for of, xs in sorted(by.items(), key=lambda kv: -sum(map(hours, kv[1]))):
        xs.sort(key=lambda x: (x['sh'], x['dt'] or '', x['f']))
        while xs:
            part, n = [], 0.0
            while xs and (not part or n + hours(xs[0]) <= most):
                n += hours(xs[0])
                part.append(xs.pop(0))
            home = next((g for g in groups if g['hours'] + n <= most), None) if n < most / 2 else None
            if home:
                home['files'] += part
                home['name'] += '; ' + of
                home['hours'] = round(home['hours'] + n, 1)
            else:
                groups.append({'name': of, 'hours': round(n, 1), 'files': part})
    return groups


# ---- The week laid out: each day's shows between the news, second by second (tools/kotw_layout.py).

OWN_NEWS = (6 * 60 + 45, 7 * 60 + 45, 8 * 60 + 45, 12 * 60 + 15)  # KOTW News, Monday to Friday, in breaks of its own (Matt's times)
WITH_NEWS = (16, 17)  # and the tops of the hour it joins
ANTHEM = 80  # seconds of sign-on, and of sign-off
OPEN = 90  # seconds of break before a block that doesn't start on the hour
SOON = 240  # and what there has to be between that and the top of the hour for the block to start before the news
GAME = 120  # and from the top of the hour to a ball game's first sound: the legal ID and commercials, no news
GAP = 300  # seconds without a show, not counting its news, that a feature goes into
NOTHING = 344  # and with its news, seconds that one has to: past 360 the engine's commercials stop (src/engine's TALK_FILL_MAX)
WHOLE = 360  # a show shorter than this has no breaks but its own
COSTS = {'song': 1.0, 'last': math.inf}  # what a break costs at each kind of place but a show's own breaks (tools/kotw_points.py)


def marks(day, a, e):
    """The times KOTW's own news is due between a and e, seconds after the day's midnight, neither counted."""
    weekday, out = day.weekday() < 5, [LY.Mark(h * 3600, LY.TOP_NEWS if day.weekday() < 5 and h in WITH_NEWS else LY.TOP) for h in range(24)]
    if weekday:
        out += [LY.Mark(m * 60, LY.NEWS, True) for m in OWN_NEWS]
    return sorted((m for m in out if a < m.t < e), key=lambda m: m.t)


def atoms(key, ep, points, filler=False):
    """An episode as the layout's atoms (tools/kotw_layout.py): the stretches of its recordings between the places they
    may stop, their own station's breaks cut out (points: tools/kotw_points.py's; a recording not measured plays whole).
    A day in several recordings goes in the order its hosts' times put them in, where all of them give it. A short feature
    stops nowhere but at its own breaks."""
    out, at = [], [(points.get(f'{item}/{file}') or {}).get('own') for item, file, _ in ep['p']]
    for n in sorted(range(len(at)), key=lambda n: at[n] if None not in at else n):
        item, file, secs = ep['p'][n]
        p = points.get(f'{item}/{file}') or {'d': round(secs - 1.2, 1), 'cut': [], 'at': []}
        u, places = 0.0, p['at'] if ep['secs'] >= WHOLE else []
        for a, b in [*p['cut'], [p['d'], None]]:  # to its very end, as measured: many are cut tight to a last word
            if a - u > 1:
                for t, kind in [*([t, kind] for t, kind in places if u + 20 < t < a - 20), [a, 'own']]:
                    # its sound can go on over a break whoever posted it had cut out, and between two songs
                    out.append({'x': (f'{item}/{file}', n), 'a': u, 'b': t, 'q': COSTS.get(kind, 0), 'hard': kind == 'own' and a != b, 'last': kind == 'last', 'keep': 5, 'ep': ep, 'key': key, 'filler': filler})
                    u = t
            u = b
    if out:
        out[-1].update(q=0, hard=True, last=False, keep=0.5)  # its end
    return out


def own_clock(key, ep, points):
    """When a tape that keeps its own clock started, seconds after midnight: by the times its hosts give, where it's
    measured, else its name's or its show's hour."""
    item, file, _ = ep['p'][0]
    at, named = (points.get(f'{item}/{file}') or {}).get('own'), KS.starts(key, file)
    return at if at is not None else None if named is None else named * 60


class Day:
    """A day laid out from its plan's blocks: rows, a line for each stretch of sound, (when it starts, when it's over, its
    atoms), in seconds after midnight; and notes, what didn't fit."""

    def __init__(self, day, planned, points):
        self.day, self.points, self.rows, self.notes, self.left = day, points, [], [], {}
        on, off = sun(day)
        self.on, self.off = on * 60 + ANTHEM, off * 60 - ANTHEM - LY.TAIL  # between the sign-on's anthem and the sign-off's
        self.t = self.on  # when the last sound was over
        for a, e, how, got in planned:
            getattr(self, how)(a * 60, min(e * 60, self.off), got)

    def gaps(self, air):
        """A feature in each stretch a show that ended early left without one, longer than a break should be: before the
        top of the hour it runs to, or after its news."""
        n = 0  # the row after the stretch: the first is from the sign-on
        while n <= len(self.rows):
            over, then = self.rows[n - 1][1] if n else self.on, self.rows[n][0] - LY.JOIN if n < len(self.rows) else self.off
            top, first, n = (over // 3600 + 1) * 3600, n == 0, n + 1
            before, after = (self.rows[k][2][0] if 0 <= k < len(self.rows) else None for k in (n - 2, n - 1))
            if before and after and before['ep'] is after['ep'] and then < top and before['key'] not in CLOCKED:
                continue  # a break of the show's own, however long
            tuned = any(x and x['key'] in KP.RECORDS for x in (before, after))
            back = top + (LY.TOP_NEWS if self.day.weekday() < 5 and top // 3600 in WITH_NEWS else LY.TOP)
            for a, e in ((over, min(then, top - LY.TAIL)), (back, min(then, top + 3600 - LY.TAIL))):
                rows = self.feature(a, e, 0 if a == back else LY.JOIN if first else 45, air, tuned) if e > a else []
                if rows:
                    self.rows[n - 1:n - 1] = rows
                    break

    def feature(self, over, end, after, air, tuned=False):
        """The rows of a feature to fill the time from over to end, none sounding for a while after over; none where it's
        too short for one, or nothing fits. One that's been measured, where there is one; and where there would be nothing
        else for minutes on end, even a voice heard in the last half hour. tuned: it's among records."""
        news, long = [m for m in marks(self.day, over - LY.LATE, end) if m.news], end - over > NOTHING
        if end - over - sum(m.hold for m in news) < GAP and not long:
            return []
        begins = max([over + after, *(m.back(over) for m in news if m.t < over + LY.EARLY)])  # KOTW News, first in the break
        rooms = [end - begins - 15, *(m.t - begins - 1 for m in news if m.t > begins + 60)]
        near = {x['key'] for a, b, xs in self.rows if b > over - 1800 and a < end + 1800 for x in xs if x['key'] in SPACED}
        near |= {key for key in SPACED if sum(any(x['key'] == key for x in xs) for *_, xs in self.rows) >= MOST}
        tries = [(TUNES, r, 0.6 * r, near) for r in rooms if tuned] + [(FEATURES, r, x * r, near) for r in rooms for x in (0.6, 0.3, 0)] + [(ANYTIME, r, 0, near) for r in rooms]
        tries = [*itertools.product((True, False), tries), *((known, (LAST, r, 0, but)) for but in (near, ()) for known in (True, False) for r in rooms if long)]
        for known, (keys, room, least, spoken) in tries:  # most of it, or some; or up to the newscast
            found = air.pick(tuple(k for k in keys if k not in spoken), self.day, lambda x, a=least, b=room, k=keys, sure=known: a <= x['secs'] <= b and (k != FEATURES or in_season(self.day, x)) and (air.known(x) or not sure), fill=True)
            xs = atoms(*found, self.points) if found else []
            got = xs and LY.lay(xs, begins, marks(self.day, begins, end), end, loose=True)
            rows = [(t, t + math.ceil(xs[q - 1]['b'] - xs[i]['a']), xs[i:q]) for i, q, t in got[1]] if got else []
            breaks = [*zip([over, *(r[1] for r in rows)], [*(r[0] for r in rows), end + LY.JOIN], strict=True)]
            if rows and all(any(u <= m.t + LY.LATE and m.back(u) <= v for u, v in breaks) for m in news):  # it leaves KOTW News its break
                air.aired(found[0], found[1]['p'], self.day)
                return rows
        return []

    def put(self, xs, lines):
        """A block's lines, as the layout gives them, onto the day."""
        for i, q, t in lines:
            self.t = t + math.ceil(xs[q - 1]['b'] - xs[i]['a'])
            self.rows.append((t, self.t, xs[i:q]))

    def opens(self, a, game=False):
        """When a block may first sound: after the news at the top of its hour (before a game, the legal ID and
        commercials), or a break after the block before it; at the sign-on, right after the anthem. Too near the next top
        of the hour (SOON), after its news."""
        if a % 3600 or self.t > a:
            t, a = self.t + (OPEN if self.rows else LY.JOIN), (self.t // 3600 + 1) * 3600
            if t <= a - SOON:
                return t
        return a + (GAME if game else LY.TOP_NEWS if self.day.weekday() < 5 and a // 3600 in WITH_NEWS else LY.TOP)

    def lay(self, xs, a, e, **how):
        """Atoms laid out in a block's time, or None: tools/kotw_layout.py's lay(), between the news due in it."""
        t0 = self.opens(a)
        return LY.lay(xs, t0, marks(self.day, min(t0, max(a, self.t)), e), e - (0 if e == self.off else LY.TAIL), **how) if xs and t0 < e - 60 else None

    def hour(self, a, e, got):
        """Shows that fit their hours whole, with the least left out where they can't be: every filler, or fewer; then
        a segment or two of one show, from one place it may stop to another; then its end. One the sunset ends stops at
        such a place before the sign-off."""
        xs = [x for key, ep, filler in got for x in atoms(key, ep, self.points, filler)]
        short, loose = e == self.off, e % 3600 != 0 and e != self.off
        tries, fillers = [], list(dict.fromkeys(id(x['ep']) for x in xs if x['filler']))
        for n in range(2 ** len(fillers)):
            drop = {x for k, x in enumerate(fillers) if n >> k & 1}
            some = [x for x in xs if id(x['ep']) not in drop]
            got = self.lay(some, a, e, whole=not short, loose=loose)
            if got:
                tries.append((got[0] + 3 * len(drop), some, got[1], ''))
        if not tries or min(tries, key=lambda x: x[0])[0] > 60:
            tries += self.shorter([x for x in xs if not x['filler']], a, e, loose)
        if tries:
            _, xs, lines, why = min(tries, key=lambda x: x[0])
            self.put(xs, lines)
            if why:
                self.notes.append(f'{a // 3600}:{a % 3600 // 60:02d}: {why}')
        elif xs:
            self.notes.append(f'{a // 3600}:{a % 3600 // 60:02d}: nothing fits')

    def shorter(self, xs, a, e, loose):
        """Ways to fit shows too long for their hours: without a stretch of one of them, the least that lets the rest fit,
        from one place it may stop to another, not its opening nor its close; or stopping before its end."""
        tries, begins = [], self.opens(a)
        room = e - begins - sum(m.hold + (0 if m.news else LY.TAIL) for m in marks(self.day, max(a, begins), e))
        over = sum(map(LY.secs, xs)) - room
        joints = [0, *(n + 1 for n, x in enumerate(xs) if not x['last'])]
        for p, u in enumerate(joints):
            tried = 0
            for v in joints[p + 1:]:
                lost = sum(map(LY.secs, xs[u:v]))
                if xs[v - 1]['ep'] is not xs[u]['ep'] or tried == 3:
                    break
                if lost < over:
                    continue
                tried += 1
                own = [n for n, x in enumerate(xs) if x['ep'] is xs[u]['ep']]
                before, after = sum(map(LY.secs, xs[own[0]:u])), sum(map(LY.secs, xs[v:own[-1] + 1]))
                some = [*xs[:u], *xs[v:]]
                if before:
                    some[u - 1] = dict(some[u - 1], hard=True)  # the sound can't run on over what's left out
                got = self.lay(some, a, e, loose=loose)
                if got:
                    tries.append((got[0] + 12 + lost / 60 + (30 if before < 240 else 0) + (15 if after < 60 else 0), some, got[1], f"{xs[u]['key']} without {lost / 60:.0f} of its minutes"))
        got = None if tries else self.lay(xs, a, e, whole=False)
        if got:
            tries.append((got[0], xs, got[1], f"{xs[-1]['key']} stops {sum(map(LY.secs, xs[got[2]:])) / 60:.0f} minutes early"))
        return tries

    def music(self, a, e, got):
        """Records: as much of the day's shows as fits. What's left goes on in the day's next block of them: the shows passed
        over, and the rest of the last, from the next place it can go on from."""
        key = KIN.get(got[-1][0], got[-1][0]) if got else next(reversed(self.left), None)
        shows = [*self.left.get(key, ()), *(y for y in (self.playable(atoms(k, ep, self.points)) for k, ep, _ in got) if y)]
        xs = [x for y in shows for x in y]
        best = self.lay(xs, a, e, music=True)
        if best:
            self.put(xs, best[1])
            self.left[key] = []
            played = [n for i, q, _ in best[1] for n in range(i, q)]
            for y, n in zip(shows, itertools.accumulate(map(len, shows), initial=0), strict=False):
                mine = [k - n for k in played if n <= k < n + len(y)]
                rest = y[next((k for k in range(max(mine) + 1, len(y)) if not y[k - 1]['last']), len(y)):] if mine else y
                if sum(map(LY.secs, rest)) >= LY.BRIEF:
                    self.left[key].append(rest)

    @staticmethod
    def playable(xs):
        """A show's atoms up to the first that no hour is long enough for, left for good there: most are recordings nobody
        has measured."""
        n = next((n for n, x in enumerate(xs) if LY.secs(x) > 3600 - LY.TOP - LY.TAIL), len(xs))
        return [*xs[:n - 1], dict(xs[n - 1], last=True, q=math.inf, hard=True)] if 0 < n < len(xs) else xs[:n]

    def game(self, a, e, got):
        """A ball game, its broadcast whole, which the engine stops for the legal ID alone on the hour; then what follows."""
        if not got:
            return
        t = self.opens(a, game=True)
        for part in LY.parts(atoms(*got[0][:2], self.points)):
            whole = dict(part[0], b=part[-1]['b'])
            over = t + math.ceil(LY.secs(whole))
            for _ in range(2):  # the legal ID and the liner at each top of the hour it crosses
                over = t + math.ceil(LY.secs(whole)) + LY.HOURLY * (over // 3600 - t // 3600)
            if over > self.off:  # the sunset ends it
                whole, over = dict(whole, b=round(whole['b'] - (over - self.off), 1)), self.off
            if whole['b'] - whole['a'] < 60:
                break
            self.rows.append((t, over, [whole]))
            self.t, t = over, over + LY.JOIN
        if e - self.t > 600:
            self.music(self.t, e, got[1:])

    def live(self, a, e, got):
        """A tape on its own clock, each stretch of it near its own time: from the sign-on, or after the news at the top of
        its hour."""
        if not got:
            return
        key, ep, _ = got[0]
        at, begins = own_clock(key, ep, self.points), self.opens(a) if a >= self.on else self.on + LY.JOIN
        xs = atoms(key, ep, self.points)
        if xs:
            lines, _ = LY.live(xs, lambda x: at + x['a'], marks(self.day, max(a, begins), e), begins, e - (0 if e == self.off else LY.TAIL))
            self.put(xs, lines)

    def slots(self):
        """The day's slots, a program each: [{'a', 'e', 'sh', 'dt', 'ep', 'p': [(recording, from, to, due)]}], seconds
        after midnight. A program is listed from its slot's start: the top of the hour whose news it follows, or where
        the one before it ended; the day's first, from the sign-on. Where another came between, it goes on in a slot of its own."""
        out = []
        for t, over, xs in self.rows:
            piece = (xs[0]['x'][1], xs[0]['a'], xs[-1]['b'], t)
            if not out or out[-1]['ep'] is not xs[0]['ep']:
                before, top = out[-1]['e'] if out else min(self.on, t - LY.JOIN), t // 3600 * 3600
                out.append({'a': top if out and before <= top < t <= top + 900 else before, 'sh': xs[0]['key'], 'dt': xs[0]['ep']['dt'], 'ep': xs[0]['ep'], 'p': []})
            out[-1]['p'].append(piece)
            out[-1]['e'] = over
        if out and self.off - out[-1]['e'] < 900:
            out[-1]['e'] = self.off + LY.TAIL  # the breaks after it run to the sign-off
        return out


def names(surveys):
    """Each item's title, from the survey's lists read so far."""
    return {it['id']: it.get('title') or '' for part in surveys.values() for s in part.values() for it in s['items']}


def write(day_slots, day, monday, titles, points, marked=None):
    """A day's slots as the catalog has them: seconds into the Eastern week, and each recording's line, its length as
    measured where the Archive's is short of that, with the bytes of a stretch cut out of one (by), so that it starts and
    stops on its second in every browser (marked: tools/mp3_marks.py's); but none for one of over an hour, a ball game,
    which is too much for a phone to hold."""
    zero, out = midnight(day, monday), []
    for s in day_slots:
        item, file, _ = s['ep']['p'][s['p'][0][0]]
        head, p = KS.card(s['sh'], file, titles.get(item, '')).replace('|', '/'), []
        for n, a, b, t in s['p']:
            item, file, secs = s['ep']['p'][n]
            long = math.ceil(max(secs, (points.get(f'{item}/{file}') or {}).get('d', 0)))
            p.append({'i': item, 'e': f'{file}|{long}|{head}|{a:.8g}|{b:.8g}', 'due': t - s['a']})
        out.append({'a': zero + s['a'], 'e': zero + s['e'], 'sh': s['sh'], **({'dt': s['dt']} if s['dt'] else {}), 'p': p})
    MM.give(out, marked or {}, 3600)
    return out


def midnight(day, monday):
    """A day's midnight in Central time, in seconds from the start of its Eastern week: by its noon, so a day the clocks
    change on is counted as its afternoon has it (KOTW is never on the air before the change)."""
    return int((dt.datetime(day.year, day.month, day.day, 12, tzinfo=CENTRAL) - ndlib.week_start(ndlib.date_week(monday))).total_seconds()) - 12 * 3600


def shows(slots, old=None):
    """The catalog's shows (sh): each one's name and where it's from (of, for the Credits page), nn for a ball game, and
    the lines that introduce one from another town (fr, its town's; af, what's said after its year)."""
    out = dict(old or {})
    for key in {s['sh'] for s in slots} | (out.keys() & KS.SHOWS.keys()):  # those of the weeks before too, as they are now
        fr, af = KS.town(key) or (None, None)
        out[key] = {'n': KS.SHOWS[key]['n'], 'of': KS.SHOWS[key]['of'], **({'nn': 1} if KS.SHOWS[key].get('nn') else {}), **({'fr': fr} if fr else {}), **({'af': af} if af else {})}
    return dict(sorted(out.items()))


def day_in(monday, s):
    """The date a slot of a catalog's week is on."""
    return (ndlib.week_start(ndlib.date_week(monday)) + dt.timedelta(seconds=s['a'])).astimezone(CENTRAL).date()


def aired(cat, before, air, since=None):
    """Note what the catalog's weeks before a Monday played, so it doesn't come round again too soon; and that week's own
    days before a date (since), which are given back: they stay as they aired."""
    kept = [s for s in cat.get('weeks', {}).get(before, []) if since and day_in(before, s) < since]
    for monday, slots in [*sorted((w, x) for w, x in cat.get('weeks', {}).items() if w < before), (before, kept)]:
        for s in slots:
            air.aired(s['sh'], [(p['i'], p['e'].split('|')[0]) for p in s['p']], day_in(monday, s))
    return kept


def draft(monday, air, points, since=None, marked=None):
    """A week drafted, or its days from a date on: (its slots as the catalog has them, its days for the report)."""
    planned = {}
    for day, (a, e, how), got in plan(monday, air, since):
        planned.setdefault(day, []).append((a, e, how, got))
    laid = {day: Day(day, xs, points) for day, xs in planned.items()}
    for day, xs in planned.items():  # what its hours had no room for can air another day
        played = {id(x['ep']) for _, _, on in laid[day].rows for x in on}
        for key, ep in ((key, ep) for _, _, _, got in xs for key, ep, _ in got if id(ep) not in played):
            air.dropped(key, ep['p'])
    titles, days, out = names(air.surveys), [], []
    for day, d in laid.items():
        d.gaps(air)
        mine = d.slots()
        days.append((day, mine, d))
        out += write(mine, day, monday, titles, points, marked)
    return out, days


def checks(monday, slots):
    """What's wrong with a week's slots, a line each: none if it may be written."""
    bad, end, seen, hms = [], 0, {}, lambda t: f'{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}'
    k = ndlib.date_week(monday)
    length = int((ndlib.week_start(k + 1) - ndlib.week_start(k)).total_seconds())
    for s in slots:
        day = (ndlib.week_start(k) + dt.timedelta(seconds=(s['a'] + s['e']) / 2)).astimezone(CENTRAL).date()
        zero, (on, off), weekday = midnight(day, monday), (60 * x for x in sun(day)), day.weekday() < 5
        name, nn = f"{day:%a} {hms(s['a'] - zero)} {s['sh']} {s.get('dt', '')}", KS.SHOWS[s['sh']].get('nn')
        if not 0 <= s['a'] < s['e'] <= length:
            bad.append(f'{name}: outside the week')
        if s['a'] < end:
            bad.append(f'{name}: starts before the slot before it ends')
        end = max(end, s['e'])
        if s['e'] - zero > off - ANTHEM or s['a'] - zero > off or s['e'] - zero < on:
            bad.append(f'{name}: out of the day KOTW is on the air ({hms(on)} to {hms(off)})')
        if KS.SHOWS[s['sh']].get('today') and s['dt'][5:] != f'{day:%m-%d}':
            bad.append(f"{name}: its host says it's another day")
        last = s['a'] - zero
        for p in s['p']:
            f = p['e'].split('|')
            a, b = float(f[3]), float(f[4])
            t, was = s['a'] - zero + p['due'], last
            last = t + math.ceil(b - a)
            if not 0 <= a < b <= float(f[1]):
                bad.append(f'{name}: plays {a:g} to {b:g} s of {f[1]}')
            if t < was + LY.JOIN:
                bad.append(f'{name}: {hms(t)} is too soon after what ended at {hms(was)}')
            top = t // 3600 * 3600
            if not nn and top >= was:  # the first sound after a top of the hour: past its news
                hold = LY.TOP_NEWS if weekday and top // 3600 in WITH_NEWS else LY.TOP
                if t < top + hold and t > on + ANTHEM + LY.JOIN:
                    bad.append(f'{name}: {hms(t)}, before the news from {hms(top)} is over')
            if not nn and last > top + 3600 - 1:
                bad.append(f'{name}: sounds over the top of the hour at {hms(top + 3600)}')
            for m in OWN_NEWS if weekday and not nn else ():
                if t < 60 * m + LY.NEWS - 6 and last > 60 * m + LY.LATE + 10 and t > on + ANTHEM + LY.JOIN:
                    bad.append(f'{name}: no break for KOTW News at {hms(60 * m)}')
        if last > s['e'] - zero:
            bad.append(f"{name}: ends at {hms(last)}, after its slot")
        first = (s['sh'], s['p'][0]['i'], s['p'][0]['e'])
        if first in seen:
            bad.append(f'{name}: aired already on {seen[first]}')
        seen[first] = f'{day:%a}'
    return bad


def report(monday, days):
    """The drafted days, to read: each program's stretches, and what didn't fit."""
    hms, L = lambda t: f'{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}', [f'# KOTW, the week of {monday}', '', 'Drafted by `tools/kotw_week.py`. Times are Central; a program\'s stretches of sound, its breaks between them.', '']
    for day, slots, d in days:
        breaks = d.off - max(d.on, slots[0]['p'][0][3]) - sum(math.ceil(b - max(a, a + d.on - t)) for s in slots for _, a, b, t in s['p'])
        L += [f'## {day:%A, %d %B %Y}', '', f'On the air {hms(d.on)} to {hms(d.off)}, {breaks / (d.off - d.on):.0%} of it breaks and news.', '']
        for s in slots:
            L.append(f"- {hms(s['a'])} **{KS.SHOWS[s['sh']]['n']}**{', ' + s['dt'] if s['dt'] else ''}: " + ', '.join(f'{hms(t)} to {hms(t + math.ceil(b - a))}' for _, a, b, t in s['p']))
        L += [*(['', 'Cut to fit: ' + '; '.join(d.notes) + '.'] if d.notes else []), '']
    return '\n'.join(L)


def read_points(path=POINTS):
    """Each measured recording's own breaks and the places it may stop (tools/kotw_points.py), by item/file."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def settled(monday, cat, snapshots):
    """Why the weekly chain drafts nothing for a week, or None: it isn't KOTW's yet, or it's drafted."""
    first, later = ndlib.STARTS.get('kotw'), sorted(w for w in cat.get('weeks', {}) if w > monday)
    if not first:
        return "KOTW's first week isn't set (src/stations.json, its \"start\")"
    if monday < first:
        return f"before KOTW's first week, {first}"
    if monday in cat.get('weeks', {}):
        return 'the catalog has it'
    if has_lineup(os.path.join(snapshots, monday + '.json'), 'kotw'):
        return 'it has its snapshot, so it is fixed'
    return f"the catalog holds a later week, drafted from this one as it was ({', '.join(later)})" if later else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('monday', nargs='*', help='the weeks, in order, each its Monday: YYYY-MM-DD')
    ap.add_argument('--next', action='store_true', help='next week, the Monday after this one (Eastern)')
    ap.add_argument('--missing', action='store_true', help="draft a week only from KOTW's first on, and where the catalog hasn't it")
    ap.add_argument('--due', action='store_true', help='say whether --missing would draft the week: exit 0 if so, else 1')
    ap.add_argument('--snapshots', default=os.path.join(ROOT, 'snapshots'))
    ap.add_argument('--sample', nargs='?', const=SAMPLE, help='write the recordings the weeks play, for the measuring run, and draft nothing')
    ap.add_argument('--catalog', default=os.path.join(ROOT, 'catalog', 'kotw.json'))
    ap.add_argument('--points', default=POINTS, help="the recordings' breaks and stops, from tools/kotw_points.py")
    ap.add_argument('--report', default=os.path.join(ROOT, 'research', 'kotw', 'week.md'))
    ap.add_argument('--since', type=dt.date.fromisoformat, help='a week under way: draft it again from this date on, YYYY-MM-DD, its days before as the catalog has them')
    ap.add_argument('--check', action='store_true', help='draft and check, writing nothing')
    a = ap.parse_args()
    if bool(a.monday) == a.next:
        ap.error('a Monday or more, or --next')
    if a.next:
        a.monday = [ndlib.week_date(ndlib.week_index(ndlib.now()) + 1)]
    with open(a.catalog, encoding='utf-8') as f:
        cat = json.load(f)
    if a.missing or a.due:
        whys = {m: settled(m, cat, a.snapshots) for m in a.monday}
        for m, why in whys.items():
            print(f'KOTW, the week of {m}: ' + (f'{why}; nothing drafted' if why else 'may be drafted' if a.due else "not in the catalog, so drafted"))
        a.monday = [m for m in a.monday if not whys[m]]
        if a.due or not a.monday:
            sys.exit(0 if a.monday or not a.due else 1)
    if a.sample:
        air = Airing(points=read_points(a.points))
        aired(cat, a.monday[0], air)
        plans = [x for m in a.monday for x in plan(m, air)]
        for day, (x, e, how), got in plans:
            print(f"{day:%a %d %b} {x // 60}:{x % 60:02d}-{e // 60}:{e % 60:02d} {how:5} " + '; '.join(f"{k} {ep['dt'] or ep['p'][0][1][:40]} ({ep['secs'] / 60:.0f} min)" for k, ep, _ in got))
        groups = sample(plans)
        with open(a.sample, 'w', encoding='utf-8') as f:
            f.write('{"weeks":' + json.dumps(a.monday) + ',\n"groups":[\n' + ',\n'.join(
                '{"name":' + json.dumps(g['name']) + f',"hours":{g["hours"]},"files":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in g['files']) + ']}' for g in groups) + ']}\n')
        print(f"{sum(len(g['files']) for g in groups)} recordings, {sum(g['hours'] for g in groups):.0f} hours to hear, in {len(groups)} groups: " + ', '.join(f"{g['hours']}" for g in groups))
        return
    points, marked, surveys, texts, bad = read_points(a.points), MM.known(), {}, [], []
    for monday in a.monday:
        air = Airing(surveys, points)
        kept = aired(cat, monday, air, a.since)
        slots, days = draft(monday, air, points, a.since, marked)
        wrong = checks(monday, slots)
        cat = dict(cat, sh=shows(slots, cat['sh']), weeks=dict(cat.get('weeks', {}), **{monday: kept + slots}))
        unmeasured = sorted({f"{p['i']}/{p['e'].split('|')[0]}" for s in slots for p in s['p']} - set(points))
        inexact = sorted({f"{p['i']}/{p['e'].split('|')[0]}" for s in slots for p in s['p'] if 'by' not in p and float(p['e'].split('|')[3]) > 0})
        print(f"KOTW, the week of {monday}: {len(slots)} programs, {sum(len(s['p']) for s in slots)} stretches of sound; {len(unmeasured)} recordings not measured" + (f", {', '.join(unmeasured[:6])}" if unmeasured else '') + (f"; {len(inexact)} started partway without their bytes, so a browser may land seconds off, {', '.join(inexact[:6])}" if inexact else ''))
        for file in sorted({f"{p['i']}/{p['e'].split('|')[0]}" for s in slots for p in s['p']}):
            if 'ask' in points.get(file, ()):  # its station's commercials may be in it still (tools/kotw_points.py, doubts())
                print(f"  to read, and settle in research/kotw/heard.json: {file}, " + ', '.join(f'{a / 60:.1f} to {b / 60:.1f} minutes in' for a, b in points[file]['ask']))
        for day, _, d in days:
            for n in d.notes:
                print(f'  {day:%a} {n}')
        texts.append(report(monday, days))
        bad += wrong
    if bad:
        sys.exit('not written:\n  ' + '\n  '.join(bad))
    if a.check:
        print('checked: nothing written')
        return
    with open(a.catalog, 'w', encoding='utf-8') as f:
        f.write(dumps(cat))
    if a.report:
        with open(a.report, 'w', encoding='utf-8') as f:
            f.write('\n'.join(texts).rstrip() + '\n')
    print(f'written: {os.path.relpath(a.catalog, ROOT)}' + (f', {os.path.relpath(a.report, ROOT)}' if a.report else ''))


if __name__ == '__main__':
    main()
