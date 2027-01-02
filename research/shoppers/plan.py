#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""107.9's weeks: which store's tape is on when.

The station keeps store hours, by New York's clock (DAYS). Kmart is on at noon and at 6 PM, and all day on Saturdays. Before the
doors open it's Muzak, at nine the dime stores Kmart grew out of, in the afternoon whoever else had music made for a shop, in
the evening the mall, and overnight the radio stations that played the same music to people at home.

Around the tapes with an hour of their own, each stretch gets, of all the ways to run tapes one after another, the one that
scores best (worth): tapes of the hour's kind, made at this time of the year, not heard for long or never, and from another
store than the one before. What a week airs doesn't come back for REST weeks; Kmart's 55 tapes, 18 of which are on each week,
for three. A Kmart tape made for one week of 1992 is on at noon on that week's Saturday. The Christmas tapes wait for the day
after Thanksgiving: Kmart's own at noon, and the others' on more and more (ADVENT) until they're all there is, on Christmas Eve
and Christmas Day.

  python3 research/shoppers/plan.py FIRST LAST        lay out the weeks of these Mondays, and all between, afresh

It writes research/shoppers/weeks.json, the weeks before FIRST as they stand: [seconds into the week, [[item, file, from, to],
...]], a row a slot. build.py makes the catalog from it. What's laid out by hand is in opening.json: a moment, by New York's
clock, and the tape that's on then, as stores.py's tapes() names it.
"""
import datetime
import hashlib
import json
import os
import sys
from zoneinfo import ZoneInfo

import stores

HERE = os.path.dirname(os.path.abspath(__file__))
WEEKS, OPENING = os.path.join(HERE, 'weeks.json'), os.path.join(HERE, 'opening.json')
UTC, EASTERN = datetime.timezone.utc, ZoneInfo('America/New_York')
BREAK, LEAD = 12, stores.LEAD  # the station's break before a tape (its introduction), and the time a phone takes to load it
AFTER = 44  # seconds left after each tape: the station's name, and one of Kmart's announcements
WAIT = 220  # the most seconds that may be left before a tape with its hour, AFTER among them: announcements fill them
TAIL = 1500  # and the most of a tape that may be lost there, which stops at a pause
SOFT = 6 * 3600  # how much is laid out at a time
REST, LEAST = 6, 2  # weeks before a tape comes back, and the fewest, where its kind has nothing else
AGAIN = 14  # weeks by which it counts as well rested
NEAR, BEAM = 48, 40  # how many tapes are looked at after each, and how many ways are kept
HOLD = 42  # days before a dated recording's own day that it waits for it

# What's on from each hour of the day, by New York's clock: the kinds of stores.py, the hour's own first, then what may fill in
# for it. Each kind has the hours that its tapes fill with about as many weeks of rest as the others'.
WEEKDAY = (
    (0, 'radio', 'muzak'), (2.5, 'muzak', 'radio'), (9, 'kresge', 'muzak'), (10.5, 'aei', 'muzak'), (12, 'kmart'),
    (13.4, 'table', 'aei', 'mall'), (14.4, 'aei', 'mall'), (16, 'mall', 'aei'), (18, 'kmart'), (19.4, 'mall', 'aei'), (23, 'radio', 'muzak'),
)
SATURDAY = (0, 'radio', 'muzak'), (2.5, 'muzak', 'radio'), (9, 'kresge', 'muzak'), (10, 'kmart'), (19, 'mall', 'aei'), (23, 'radio', 'muzak')
SUNDAY = (
    (0, 'radio', 'muzak'), (2.5, 'muzak', 'radio'), (9, 'kresge', 'muzak'), (10.9, 'talk', 'aisle', 'aei'), (12, 'kmart'),
    (13.4, 'aei', 'mall'), (16, 'mall', 'aei'), (18, 'kmart'), (19.4, 'mall', 'aei'), (23, 'radio', 'muzak'),
)
DAYS = (*[WEEKDAY] * 5, SATURDAY, SUNDAY)
KMARTS = (*[(12, 18)] * 5, (10, 12), (12, 18))  # the hours that a tape of Kmart's starts on, each day of the week
# Christmas, from the day after Thanksgiving: from so many days before it, its tapes have these hours too, [from, to).
ADVENT = ((30, ((10.5, 12), (19.4, 21.4))), (19, ((6, 9),)), (12, ((13.4, 18),)), (5, ((23, 24), (0, 2.5), (21.4, 23))), (1, ((0, 24),)))
JOY = 3  # and the days before one of them comes back


def monday(day):
    """The moment a schedule week starts: midnight in New York."""
    return datetime.datetime.combine(day, datetime.time(), EASTERN).astimezone(UTC)


def clock(start, at):
    """The time in New York, `at` seconds into the week that starts at `start`."""
    return (start + datetime.timedelta(seconds=at)).astimezone(EASTERN)


def seconds(start, day, hour):
    """And how many seconds into that week an hour of a day is."""
    when = datetime.datetime.combine(day, datetime.time(int(hour), round(hour % 1 * 60)), EASTERN)
    return int((when.astimezone(UTC) - start).total_seconds())


def sources():
    """The tapes, with what laying out a week needs."""
    out = [x for x in stores.tapes() if x['kind'] != 'ads']
    for x in out:
        x['date'] = datetime.date.fromisoformat(x['day']) if len(x['day']) == 10 else None
        x['month'] = int(x['day'][5:7]) if len(x['day']) >= 7 else None
        x['radio'] = stores.STORES[x['st']][2] == 'radio'
        x['tie'] = int(hashlib.sha1(x['key'].encode()).hexdigest()[:8], 16) / 2 ** 32  # settles equals, the same every time
        x['long'] = BREAK + LEAD + x['d'] + AFTER
    return out


def advent(day):
    """How many days it is to Christmas from the day after Thanksgiving on, or None before that and after Christmas."""
    eve = datetime.date(day.year, 11, 1)
    thanks = eve + datetime.timedelta(days=(3 - eve.weekday()) % 7 + 21)
    left = (datetime.date(day.year, 12, 25) - day).days
    return left if day > thanks and left >= 0 else None


def christmas(when):
    """Whether the hour is one of Christmas's."""
    left, hour = advent(when.date()), when.hour + when.minute / 60
    return left is not None and any(left <= days and any(a <= hour < b for a, b in hours) for days, hours in ADVENT)


def kinds(when):
    """The kinds of an hour: its own, then what fills in."""
    hour = when.hour + when.minute / 60
    return next(block[1:] for block in reversed(DAYS[when.weekday()]) if block[0] <= hour)


def suits(x, when):
    """What a tape's kind is worth at an hour: the most in its own, something where it fills in, and little elsewhere."""
    if christmas(when):
        return 1 if x['kind'] == 'xmas' else -2
    if x['kind'] == 'xmas':
        return -9
    own = kinds(when)
    return (1, 0.45, 0.3)[own.index(x['kind'])] if x['kind'] in own else -0.6 if x['kind'] == 'kmart' else -0.1


def season(x, day):
    """What its date adds: for a store's tape the most in its own month, and something in the next to it; for a day of radio the
    most on its own date, for which it waits, and a little for three weeks after."""
    if x['kind'] == 'xmas' and not x['date'] or not x['month']:
        return 0
    if x['radio'] and x['date']:
        ahead = (x['date'].replace(year=2000) - day.replace(year=2000)).days % 366
        return 0.9 if ahead == 0 else -0.4 if ahead <= HOLD else 0.2 * max(0, 1 - (366 - ahead) / 21)
    apart = abs(x['month'] - day.month)
    return (0.3, 0.1)[min(apart, 12 - apart)] if min(apart, 12 - apart) < 2 else 0


def worth(x, day, rested):
    """What a minute of a tape is worth on a day, but for its kind: by its date, and the weeks since it was on (None: never)."""
    often = 3 if x['kind'] == 'xmas' else 7 if x['kind'] == 'kmart' else AGAIN
    return season(x, day) + 0.1 * x['tie'] + (0.3 if rested is None else 0.8 * (min(rested, often) / often - 1))


def shorter(x, room):
    """How much of a tape fits in so many seconds, ending at a pause: None where too much of it would be lost."""
    fits = [t for t, _ in x['stops'] if t <= room and x['d'] - t <= TAIL and t >= 1200]
    return max(fits) if fits else None


def fill(pool, start, t0, end, hard, before, rests):
    """Tapes from t0 to end, by a search that keeps the best ways so far. hard: a tape has its own hour at the end, so the last
    one is done, or cut at a pause, by then; otherwise it runs over it."""
    ways, best, looked, worths = [(0.0, t0, ())], None, {}, {}
    for _ in range(40):
        ahead = []
        for score, t, run in ways:
            left = end - t
            if left <= (WAIT - AFTER if hard else 0):
                v = score - 0.05 * max(0, left)
                if best is None or v > best[0]:
                    best = (v, run, t)
                continue
            slot = t // 1200
            if slot not in looked:
                when = clock(start, slot * 1200 + 600)
                day = when.date()
                if day not in worths:
                    worths[day] = [(worth(x, day, rests(x, when)), x) for x in pool]
                near, count = [], {}
                middles = {}
                for v, x in worths[day]:
                    half = x['long'] // 1200 * 600
                    if half not in middles:
                        middles[half] = when + datetime.timedelta(seconds=half)
                    near.append((v + (suits(x, when) + suits(x, middles[half])) / 2, x))
                near.sort(key=lambda p: -p[0])
                looked[slot] = []
                for v, x in near:
                    count[x['st']] = count.get(x['st'], 0) + 1
                    if count[x['st']] <= NEAR // 3 * (2 if hard else 1):
                        looked[slot].append((v, x))
                    if len(looked[slot]) == NEAR * (2 if hard else 1):
                        break
            playing = run[-1][1]['st'] if run else before
            for v, x in looked[slot]:
                if any(x is y for _, y, _ in run):
                    continue
                lasts, lost = x['d'], 0
                if hard and x['long'] > left:
                    lasts = shorter(x, left - BREAK - LEAD - AFTER)
                    if lasts is None:
                        continue
                    lost = x['d'] - lasts
                need = BREAK + LEAD + lasts + AFTER
                gain = need / 60 * (v - (0.3 if playing == x['st'] and x['kind'] != 'kmart' else 0)) - 6 - lost / 40
                ahead.append((score + gain, t + need, (*run, (t, x, lasts))))
        if not ahead:
            break
        ahead.sort(key=lambda w: -(w[0] - 1.1 * (w[1] - t0) / 60))
        ways, seen = [], {}
        for w in ahead:
            k = w[1] // 240
            if seen.get(k, 0) < 3 and len(ways) < BEAM:
                seen[k] = seen.get(k, 0) + 1
                ways.append(w)
    return best


def row_of(t, x, lasts):
    """A tape's row: its parts, up to where it stops."""
    parts, done = [], 0
    for i, f, a, z in x['parts']:
        if lasts - done < 20:
            break
        parts.append([i, f, a, z if z - a <= lasts - done + 1 else round(a + lasts - done, 1)])
        done += z - a + LEAD
    return [t, parts]


def over(row):
    """When a row's recordings are done, in seconds into the week."""
    return int(row[0] + BREAK + sum(LEAD + p[3] - p[2] for p in row[1]) + 0.999)


def anchors(tapes, start, day0, busy, rests, put):
    """Kmart's tapes on their hours, two a day: [(second, tape), ...]. On Saturday at noon, the one made for this very week of the
    year, if there is one; otherwise the one that's worth the most. From the day after Thanksgiving, noon has one of its Christmas
    tapes, and so has any hour that's Christmas's. busy: what's laid out by hand, from when to when."""
    out = []
    for n in range(7):
        day = day0 + datetime.timedelta(days=n)
        for hour in KMARTS[n]:
            at = seconds(start, day, hour)
            when = clock(start, at)
            if any(a <= at + 600 and at < z for a, z in busy):
                continue
            tree = christmas(when) or advent(day) is not None and hour == 12
            free = [x for x in tapes if x['st'] == 'kmart' and (x['kind'] == 'xmas') == tree and ((r := rests(x, when)) is None or r * 7 >= (JOY if tree else 14))]
            own = [x for x in free if x['date'] and hour == 12 and n == 5 and 0 <= (day.replace(year=2000) - x['date'].replace(year=2000)).days % 366 <= 6]
            pick = max(own or free, key=lambda x: worth(x, day, rests(x, when)) + (0.2 if x['d'] > 4200 else 0), default=None)
            if pick:
                out.append((at, pick))
                put(pick, at)
    return out


def week(tapes, first, on, given):
    """A week's rows, around those laid out by hand (given). on: when each tape was on, by its key."""
    start = monday(first)
    end = int((monday(first + datetime.timedelta(days=7)) - start).total_seconds())

    def rests(x, when):
        """The weeks between a moment and the nearest time the tape is on, before or after it."""
        days = [abs((when.date() - d).days) for k in (x['key'], *x.get('twins', ())) for d in on.get(k, ())]
        return min(days) / 7 if days else None

    def put(x, at):
        on.setdefault(x['key'], []).append(clock(start, at).date())

    fixed = [(at, row_of(at, x, x['d']), x) for at, x in given]
    fixed += [(at, row_of(at, x, x['d']), x) for at, x in anchors(tapes, start, first, [(at, over(row)) for at, row, _ in fixed], rests, put)]
    fixed.sort(key=lambda f: f[0])
    rows, t, before = [], 0, None
    for at, row, x in [*fixed, (end, None, None)]:
        while at - t > WAIT:
            hard, found = at - t <= SOFT * 1.5, None
            for rest in (REST, 5, 4, 3, LEAST):
                pool = [y for y in tapes if (r := rests(y, clock(start, t))) is None or (r * 7 >= JOY if y['kind'] == 'xmas' else r >= (min(rest, 2.5) if y['kind'] == 'kmart' else rest))]
                if (found := fill(pool, start, t, at if hard else t + SOFT, hard, before, rests)) and found[1]:
                    break
            if not found or not found[1]:
                print(f'plan: nothing fits {clock(start, t):%a %d %b %H:%M}, {(at - t) / 60:.0f} min', file=sys.stderr)
                break
            for a, y, lasts in found[1]:
                rows.append(row_of(a, y, lasts))
                put(y, a)
                before = y['st']
            t = found[2]
        if row:
            rows.append(row)
            before, t = x['st'], over(row) + AFTER
    return rows


def save(weeks):
    """A line a slot, for its changes to be read."""
    body = ',\n'.join(f'{json.dumps(w)}: [\n' + ',\n'.join(' ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n]' for w, rows in sorted(weeks.items()))
    with open(WEEKS, 'w', encoding='utf-8') as f:
        f.write('{\n' + body + '\n}\n')


def by_hand(tapes):
    """What opening.json lays out, by week: {the Monday: [(second, tape), ...]}."""
    with open(OPENING, encoding='utf-8') as f:
        times = json.load(f)['on']
    by, out = {x['key']: x for x in tapes}, {}
    for when, key in times.items():
        t = datetime.datetime.fromisoformat(when)
        first = t.date() - datetime.timedelta(days=t.weekday())
        if key not in by:
            sys.exit(f'plan: {key}, by hand on {when}, is no tape of the list')
        out.setdefault(first.isoformat(), []).append((seconds(monday(first), t.date(), t.hour + t.minute / 60), by[key]))
    return out


def main(first, last):
    weeks, tapes = {}, sources()
    if os.path.exists(WEEKS):
        with open(WEEKS, encoding='utf-8') as f:
            weeks = {k: v for k, v in json.load(f).items() if k < first}
    given, spans, on = by_hand(tapes), {}, {}
    for x in tapes:
        for i, f, a, z in x['parts']:
            spans.setdefault(f'{i}/{f}', []).append((a, z, x['key']))
    for w, rows in weeks.items():
        for r in rows:
            for i, f, a, z in r[1]:
                for b, c, key in spans.get(f'{i}/{f}', []):
                    if min(z, c) - max(a, b) > 60:
                        on.setdefault(key, []).append(clock(monday(datetime.date.fromisoformat(w)), r[0]).date())
    for w, rows in given.items():  # a tape kept by hand for a day to come rests before it too
        for at, x in rows if w >= first else ():
            on.setdefault(x['key'], []).append(clock(monday(datetime.date.fromisoformat(w)), at).date())
    day = datetime.date.fromisoformat(first)
    while day.isoformat() <= last:
        weeks[day.isoformat()] = week(tapes, day, on, given.get(day.isoformat(), []))
        day += datetime.timedelta(days=7)
    save(weeks)
    return weeks


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
