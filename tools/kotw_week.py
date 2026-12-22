#!/usr/bin/env python3
"""KOTW's week: what 840's daytimer airs each day, from sunrise to sunset in Ottumwa, drafted from its lineup.

The lineup is Matt's (his calls of 9 to 12 Dec 2026, and of 22 Dec on the six questions in "KOTW's daytime lineup"): a
small town's full-service station, other small towns' own shows in KOTW's hours. GRID below is that week, in Central
time. Every hour opens with NND News Radio, commercials and the weather, and KOTW News at its times on weekdays; "after
that, commercials and fillers as necessary so the programming fits within hour-long blocks". A ball game carries none of
the news. KOTW is on the air from sunrise to sunset, so the hours at either end of the day come and go with the sun
(tools/ndlib.py, daytimer_day): a block the sun never reaches isn't drafted.

Which episode airs: the one whose own date is nearest the day's in the year, on its own weekday where it can be, from
those not yet aired (pick()), so a show talks of the season it's heard in; a set with no dates goes on in its order from
where the weeks before left it. An episode comes round again only once all of its show has aired, and four months on.

  python3 tools/kotw_week.py MONDAY [MONDAY ...] --sample [FILE]

writes the recordings those weeks would play, in groups, for the measuring run (research/kotw/clocks_sample.json, which
research/kotw/measure.py reads on GitHub's servers).
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kotw_shows as KS  # noqa: E402  (the shows and their episodes)
import ndlib  # noqa: E402  (the schedule's weeks, and Ottumwa's sun)

CENTRAL = ZoneInfo('America/Chicago')
SAMPLE = os.path.join(ROOT, 'research', 'kotw', 'clocks_sample.json')

# What's left of a show once its own station's commercials are cut out of it, roughly: enough to plan an hour by. The
# measured recordings say how much, when the hour is laid out. 1 for a show not named: posted without them.
KEEP = {'dial': 0.84, 'dialsat': 0.84, 'horses': 0.87, 'thrifty': 0.84, 'playaction': 0.75, 'mayor': 0.84, 'danw': 0.84, 'turner': 0.84, 'coach': 0.84,
        'markw': 0.78, 'myb': 0.84, 'campbell': 0.88, 'sportstalk': 0.78, 'tailgate': 0.84, 'coaches': 0.84, 'cir': 0.84}
# What fills out an hour its shows leave short, by the hour, each once if an episode of it fits: Bend's Your Town, an
# interview of ten minutes to half an hour, or several, and features of a few minutes each. Your Town goes before the
# hour's own show at 10 (its place in the lineup), the rest after.
FILL = {8: ('newsmakers', 'chamber'), 9: ('pets', 'chamber'), 10: ('yourtown', 'yourtown', 'yourtown', 'chamber'),
        11: ('yourtown', 'newsmakers', 'yourtown', 'newsmakers'), 12: ('newsmakers', 'chamber', 'newsmakers')}
HOUR = 49  # minutes of an hour's programs, between its news and its breaks
REST = 120  # days before a show's episode may air again

# The weekday's half hour at 10:30, its hour at 11 and its music, Monday to Friday.
HALF = ('horses', 'thrifty', 'playaction', 'father', 'campbell')
MUSIC = ('wpxn', 'bps', 'jamboree', 'drjazz', 'mintz')
NOON = ('bugs', 'pets', 'chamber', 'pets', 'bugs')  # the noon half hour's local feature, by weekday
GAMES = {5: (((8, 25), (11, 10), 'football'), ((12, 1), (3, 8), 'basketball'), ((4, 1), (8, 15), 'legion')),  # Saturday's and Sunday's game, by season
         6: (((4, 1), (10, 7), 'sox'), ((10, 8), (11, 25), 'volleyball'), ((12, 1), (3, 8), 'basketball'))}


def within(day, a, b):
    """Whether a date is in a season, from month and day a to month and day b, over New Year's where b is before a."""
    x = (day.month, day.day)
    return a <= x <= b if a <= b else x >= a or x <= b


def eleven(day):
    """The weekday's hour at 11. Monday's is the mayor's show, and the one Dan Williams kept up after it, in turn with Ali
    Turner's; Thursday's is a football coach's in season, and Valley Talk the rest of the year, as on Tuesday."""
    wd = day.weekday()
    if wd == 0:
        return ('mayor', 'danw') if ndlib.date_week(day.isoformat()) % 2 == 0 else ('turner',)
    return {1: ('valley',), 2: ('myb',), 3: ('coach',) if within(day, (8, 20), (11, 10)) else ('valley',), 4: ('markw',)}[wd]


def blocks(day, on, off):
    """A day's blocks, in order, that the sun reaches between on and off (minutes after midnight, Central): (from, to, how,
    shows), the times in minutes too. how: 'hour', shows that fit their hours whole; 'live', a morning show or a day's tape
    that keeps its own clock; 'music', a day's records, as many shows as it takes, the last going on in its next block and
    left at a song's end where the day has no other; 'game', a ball game, and what follows it to the block's end. A show
    may be a tuple: whichever of them has the episode nearest the day."""
    wd, T = day.weekday(), lambda h, m=0: h * 60 + m
    if wd < 5:
        music, talk = MUSIC[wd], wd in (0, 3)  # Sports Talk's afternoons
        b = [(T(5, 30), T(6), 'hour', ['cmt', 'cmt']), (T(6), T(9), 'live', ['gmc']), (T(9), T(10), 'hour', ['dial']),
             (T(10), T(11), 'hour', [HALF[wd]]), (T(11), T(12), 'hour', [eleven(day)]),
             (T(12), T(13), 'hour', ['farm', 'history', NOON[wd], 'votts']), (T(13), T(16), 'live' if music == 'wpxn' else 'music', [music]),
             (T(16), T(16, 20), 'hour', ['harvey', 'kornsports', 'science'])]
        b.append((T(16, 20), T(18), 'hour', ['sportstalk']) if talk else (T(16, 20), T(18), 'music', [music]))
        evening = 'cmt' if music == 'wpxn' else music
        if within(day, (3, 14), (9, 26)):
            if wd in (1, 4) and within(day, (5, 24), (7, 31)):
                b.append((T(18), T(21), 'game', [('baseball', 'softball') if wd == 1 else ('softball', 'baseball')]))
            else:
                b.append((T(18), T(19), 'hour', [('sears', 'mutual')]))
                b += [(T(19), T(20), 'hour', ['mystery']), (T(20), T(21), 'music', [evening])] if off >= T(20) else [(T(19), T(20), 'music', [evening])]
        else:
            b.append((T(18), T(19), 'music', [evening]))
    elif wd == 5:
        coaches = within(day, (8, 25), (11, 10))
        b = [(T(5), T(8), 'music', ['clay']), (T(8), T(9), 'hour', ['coaches']) if coaches else (T(8), T(9), 'music', ['clay']), (T(9), T(10), 'hour', ['dialsat']),
             (T(10), T(12), 'hour', ['julia', 'garden']), (T(12), T(13), 'hour', ['tailgate'])]
        game = next((g for a, e, g in GAMES[5] if within(day, a, e)), None)
        after = (['quizbowl'] * 4 if within(day, (9, 1), (11, 30)) else []) + ['edge']
        b.append((T(13), T(17), 'game', [game, *after]) if game else (T(13), T(15), 'hour', ['cir']))
        if not game:
            b.append((T(15), T(17), 'music', ['edge']))
        b.append((T(17), T(18), 'hour', ['genmills']) if within(day, (2, 13), (11, 10)) else (T(17), T(18), 'music', ['edge']))
        b += [(T(18), T(18, 35), 'hour', ['riders']), (T(18, 35), T(21), 'music', ['clay'])] if within(day, (3, 1), (11, 10)) else [(T(18), T(21), 'music', ['clay'])]
    else:
        game = next((g for a, e, g in GAMES[6] if within(day, a, e)), None)
        b = [(T(5), T(8), 'live', ['standard']), (T(8), T(9), 'hour', [('haysmill', 'moll', 'newhope'), ('gospel', 'unshackled')]),
             (T(9), T(10), 'music', ['appalachian']), (T(10), T(13), 'music', ['mostly'])]
        b.append((T(13), T(17), 'game', [game, 'countdown']) if game else (T(13), T(17), 'music', ['countdown']))
        b.append((T(17), T(21), 'music', ['bigbroadcast'] if within(day, (3, 1), (11, 10)) else ['countdown']))
    return [x for x in b if x[1] > on and x[0] < off]


class Airing:
    """What has aired, and what airs next: each show's episodes, and those played."""

    def __init__(self, surveys=None):
        self.surveys, self.eps, self.used = surveys if surveys is not None else {}, {}, {}

    def episodes(self, key):
        if key not in self.eps:
            self.eps[key] = KS.episodes(key, self.surveys) if key in KS.SHOWS else []
        return self.eps[key]

    def aired(self, key, files, day):
        """Note an episode as played on a day, by its first recording."""
        self.used.setdefault(key, {})[tuple(files[0][:2])] = day

    def pick(self, keys, day, ok=lambda e: True, fill=False):
        """The episode for a day from a show, or from several (a tuple): (show, episode), or None. Of those not aired, the
        nearest to the day in the year, a day and a half more off its weekday; an undated one, in its set's order after
        the last aired, before any more than two months off. Where all have aired, the nearest of those not heard for REST
        days; and failing that the one heard longest ago, but not to fill out an hour (fill)."""
        best = None
        for key in keys if isinstance(keys, tuple) else (keys,):
            eps, used = self.episodes(key), self.used.get(key, {})
            ids = [tuple(e['p'][0][:2]) for e in eps]
            at = max((n for n, x in enumerate(ids) if x in used and not eps[n]['dt']), default=-1)
            for n, e in enumerate(eps):
                if not ok(e):
                    continue
                last = used.get(ids[n])
                rank = 0 if last is None else 1 if (day - last).days >= REST else 2
                if rank == 2 and fill:
                    continue
                near = (apart(day, dt.date.fromisoformat(e['dt'])), e['dt']) if e['dt'] else (60 + (n - at - 1) % len(eps) / 1000, '')
                cost = (rank, last.toordinal() if rank == 2 else 0, *near)
                if best is None or cost < best[0]:
                    best = (cost, key, e)
        return best and best[1:]


def apart(day, was):
    """How far an episode's date is from a day of the year, in days, a day and a half more off its weekday."""
    n = abs(day.timetuple().tm_yday - was.timetuple().tm_yday)
    return min(n, 365 - n) + (0 if day.weekday() == was.weekday() else 1.5)


def day_of(monday):
    return [dt.date.fromisoformat(monday) + dt.timedelta(days=i) for i in range(7)]


def sun(day):
    """KOTW's sign-on and sign-off on a date, in minutes after midnight, Central."""
    return [t.astimezone(CENTRAL).hour * 60 + t.astimezone(CENTRAL).minute for t in ndlib.daytimer_day(day)]


def plan(monday, air):
    """The week's blocks and the episodes they play: [(day, block, [(show, episode), ...]), ...]."""
    out = []
    for day in day_of(monday):
        on, off = sun(day)
        going = {}  # the day's records: what's left of the last show in the block before
        for a, e, how, shows in blocks(day, on, off):
            got, need = [], min(e, off + 5) - max(a, on - 15)
            for n, want in enumerate(shows):
                if how == 'music' or (how == 'game' and n):
                    # as many as the block holds, with its hours' news and commercials, less what's left from before
                    room = need - sum(x['secs'] for _, x in got) / 60 - going.get(want, 0)
                    while room > 0:
                        found = air.pick(want, day)
                        if not found:
                            break
                        got.append(found)
                        air.aired(found[0], found[1]['p'], day)
                        room -= found[1]['secs'] / 60 * 1.12
                    going[want] = -room
                    continue
                found = air.pick(want, day, covers(want, max(a, on), min(e, off)) if how == 'live' else lambda x: True)
                if found:
                    got.append(found)
                    air.aired(found[0], found[1]['p'], day)
            if how == 'hour' and e - a >= 60:
                more = filling(day, a, e, got, air)
                got = [x for x in more if a == 600 and x[0] == 'yourtown'] + got + [x for x in more if a != 600 or x[0] != 'yourtown']
            out.append((day, (a, e, how), got))
    return out


def filling(day, a, e, got, air):
    """What fills out an hour (or two) whose shows leave it short, a few minutes at least: each filler show's nearest
    episode that fits what's left, while more than a few minutes are."""
    room, out = HOUR * (e - a) / 60 - (3 if a <= 735 < e else 0) - sum(ep['secs'] / 60 * KEEP.get(key, 1) for key, ep in got), []
    for key in FILL.get(a // 60, ()):
        found = air.pick(key, day, lambda x, most=60 * (room + 2): x['secs'] <= most, fill=True) if room > 3 else None
        if found:
            out.append(found)
            air.aired(key, found[1]['p'], day)
            room -= found[1]['secs'] / 60
    return out


def starts(key, name):
    """When a tape that keeps its own clock starts, minutes after midnight, Central: from its name (WPXN's and WDWS's
    ..0559CST), or the show's own hour (Good Morning Clarksville's 6:00)."""
    if key == 'gmc':
        return 360
    m = re.search(r'(?i)(\d\d)(\d\d)c[sd]t', name)
    return int(m[1]) * 60 + int(m[2]) if m else None


def covers(key, a, e):
    """Whether an episode that keeps its own clock is on from a to e, a quarter hour short at most at either end."""
    def ok(ep):
        at = starts(key, ep['p'][0][1])
        return at is not None and at <= a + 15 and at + ep['secs'] / 60 >= e - 15
    return ok


def sample(plans, most=8.0):
    """The recordings of drafted weeks in groups for the measuring run: a station's together, so what recurs on it is heard
    to, in groups of about `most` hours at most, and of a long tape only the hours that air (from, to)."""
    seen, by = set(), {}
    for day, (a, e, how), got in plans:
        on, off = sun(day)
        for key, ep in got:
            for item, file, secs in ep['p']:
                if (item, file) in seen:
                    continue
                seen.add((item, file))
                x = {'sh': key, 'dt': ep['dt'], 'i': item, 'f': file, 'd': secs}
                if how == 'live':
                    at = starts(key, file)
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('monday', nargs='+', help='the weeks, in order, each its Monday: YYYY-MM-DD')
    ap.add_argument('--sample', nargs='?', const=SAMPLE, help='write the recordings the weeks play, for the measuring run')
    a = ap.parse_args()
    air = Airing()
    plans = [x for m in a.monday for x in plan(m, air)]
    for day, (x, e, how), got in plans:
        print(f"{day:%a %d %b} {x // 60}:{x % 60:02d}-{e // 60}:{e % 60:02d} {how:5} " + '; '.join(f"{k} {ep['dt'] or ep['p'][0][1][:40]} ({ep['secs'] / 60:.0f} min)" for k, ep in got))
    if a.sample:
        groups = sample(plans)
        with open(a.sample, 'w', encoding='utf-8') as f:
            f.write('{"weeks":' + json.dumps(a.monday) + ',\n"groups":[\n' + ',\n'.join(
                '{"name":' + json.dumps(g['name']) + f',"hours":{g["hours"]},"files":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in g['files']) + ']}' for g in groups) + ']}\n')
        print(f"{sum(len(g['files']) for g in groups)} recordings, {sum(g['hours'] for g in groups):.0f} hours to hear, in {len(groups)} groups: " + ', '.join(f"{g['hours']}" for g in groups))


if __name__ == '__main__':
    main()
