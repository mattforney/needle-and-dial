#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""87.9's weeks: Pirate Cat Radio's last year at its own hours, and the other pirates in between.

Pirate Cat's shows are on when they were: the same day of the week, at the same hour by San Francisco's clock, in the week of
the year they were made. Its recordings run from 7 March 2010 to 16 February 2011, and 2010's days of the week are 2027's, so
from 8 March each is on on its own date; January and February take the same week of 2011, a day off the date. No recording is
left of 17 February to 6 March, and those weeks replay November's (TURNS). Its Easter weekend is on at Easter (EASTER). A show whose hour isn't known is on on its day, at
one that's likely for it.

The hours nobody recorded at Pirate Cat go to the other shows (shows.py, OTHERS) and the rest of the country's pirates
(america.py): of all the ways to run some of them between one Pirate Cat show and the next, the one that scores best (worth),
which favors a show on its own day of the week, at an hour that suits it, near its date in the year, that has been on less
than the others, and not the one that was on yesterday. Radio Valencia's two shows have their own hours every week (WEEKLY).
A band's session from Austin fills what's left over, and where the others run short, a Pirate Cat show from another season
(AGAIN), if it can be one that hasn't been on yet. Nothing said in a show counts for or against it. What a week airs doesn't
come back for REST weeks.

  python3 research/pirates/plan879.py FIRST LAST        lay out the weeks of these Mondays, and all between, afresh
  python3 research/pirates/plan879.py --mend WEEK ITEM/FILE...   lay out only the stretches of a week that these recordings have

It writes research/pirates/weeks/fm879.json, the weeks before FIRST as they stand: {monday: [[seconds into the week, [[item,
file, from, to], ...]], ...]}. build.py makes the catalog from it. Hours laid out by hand are in opening.json.
"""
import collections
import datetime
import hashlib
import itertools
import json
import os
import sys
from zoneinfo import ZoneInfo

import america
import shows
from plan558 import BREAK, LEAD, REST, UTC, apart, clock, monday, save
from shows import letters

HERE = os.path.dirname(os.path.abspath(__file__))
WEEKS = os.path.join(HERE, 'weeks', 'fm879.json')
OPENING = os.path.join(HERE, 'opening.json')
PACIFIC = ZoneInfo('America/Los_Angeles')
TURNS = [(datetime.date(2027, 2, 18), 835), (datetime.date(2027, 3, 7), 850), (datetime.date(2028, 2, 20), 887)]  # up to each day, how many weeks back Pirate Cat's week is
# Easter Sunday was 4 April in 2010 and is 28 March in 2027: Pirate Cat's Easter weekend, Good Friday to Easter Monday, is on a
# week early, and the weekend before it a week late. {day of the schedule: how many days on from its own}
EASTER = {friday + datetime.timedelta(days=n): on for friday, on in ((datetime.date(2027, 3, 26), 7), (datetime.date(2027, 4, 2), -7)) for n in range(4)}
AGAIN = 12  # weeks between a Pirate Cat show's own day on the schedule and another it fills in on
WAIT = 200  # the most seconds between one show and the next: short pieces and the announcer fill them
STOPS = 420  # the most seconds a show's own recording can stop before its hours do (spring 2010's ran 115 minutes)
APART = 900  # seconds of dead air inside a show past which the rest of it waits for its own time
TAIL = 150  # seconds of a show's end that can go without a loss: the next one's DJ is mostly heard there
HOLD = 21  # days before its own date that a show is held back
OFTEN = 0.1  # how much less a minute of a show is worth for each time it has been on already
ONCE = 0.15  # and how much less again once it has been on at all: each has its first turn before others have their second
FIRST = 0.6  # how much more a minute of a show that hasn't been on at all is worth at the year's end than at its start: all get a turn
BEAM, NEAR = 48, 110  # how many ways are kept at each step, and how many shows are looked at for a stretch
# Radio Valencia's two shows are on every week at the hour they had there, before anything else is laid out: {show: (day of the
# week, hour)}. One of them had been Pirate Cat's too.
WEEKLY = {'baghdadbythebay': (3, 20), 'radiocoyote': (4, 14)}


def back(day):
    """The day in Pirate Cat's year that a day of the schedule replays."""
    return day - datetime.timedelta(weeks=next(n for until, n in TURNS if day < until)) + datetime.timedelta(days=EASTER.get(day, 0))


def at(start, day, hour):
    """Seconds into the week that starts at `start`, of an hour on a day by San Francisco's clock."""
    return int((datetime.datetime.combine(day, datetime.time(hour), PACIFIC).astimezone(UTC) - start).total_seconds())


def airs(made):
    """The days of the schedule that replay a day of Pirate Cat's year."""
    days = [(made + datetime.timedelta(weeks=n, days=on), until) for until, n in TURNS for on in (0, 7, -7)]
    return [d for d, until in days if d < until and back(d) == made]


def guests(start, cat):
    """Pirate Cat's shows for the week that have no hour of their own: each only for its day, at an hour that's likely for it."""
    out = []
    for n in range(8):
        day = clock(start, 0, PACIFIC).date() + datetime.timedelta(days=n)
        out += [{**x, 'wd': day.weekday(), 'suits': shows.LIKELY[x['show']], 'own': True, 'only': day, 'show': letters(x['t'])} for x in cat.get(back(day).isoformat(), []) if x['on'] is None]
    return out


def again(monday_, cat):
    """Pirate Cat's shows from another season, whose own days on the schedule are AGAIN weeks off or more, for the hours no other
    show is left for: not its news, nor what it had on for Easter Sunday, Halloween, Thanksgiving or Christmas."""
    out = []
    for x in (x for rows in cat.values() for x in rows):
        made = datetime.date.fromisoformat(x['day'])
        if x['t'] == 'Pirate Cat Radio News' or made == shows.easter(made.year) or (10, 28) <= (made.month, made.day) <= (10, 31) or made.month == 11 and 22 <= made.day <= 27 or made.month == 12 and made.day > 10:
            continue
        if all(abs((d - monday_).days) >= 7 * AGAIN for d in airs(made)):
            hours = [x['on']] if x['on'] is not None else list(shows.LIKELY[x['show']])
            out.append({**x, 'wd': made.weekday(), 'suits': tuple((h + n) % 24 for h in hours for n in range(max(1, round(x['d'] / 3600)))), 'own': False, 'again': True, 'day': '', 'show': letters(x['t'])})
    return out


def may(x, day):
    """Whether a show can be on that day: one of Pirate Cat's without an hour on its own only, one named for a day of the week
    on that, one made for a holiday around it (shows.waits), and one for Easter on Easter Sunday, which moves."""
    if 'only' in x:
        return x['only'] == day
    if x.get('own') and x['wd'] != day.weekday():
        return False
    if any(shows.EASTER.search(p[1]) for p in x['parts']):
        return day == shows.easter(day.year)
    kept = shows.waits(x)
    return not kept or shows.within((day.month, day.day), kept)


def later(parts, secs):
    """What's left of a recording's stretches when `secs` seconds of them have gone by."""
    out = []
    for i, f, a, z in parts:
        gone = min(secs, z - a)
        secs -= gone
        if z - a - gone >= shows.LEAST:
            out.append([i, f, a + gone, z])
    return out


def cats(start, end, cat):
    """Pirate Cat's rows of a week: each broadcast from its hour to its next hour's start, cut where the week turns. Dead air
    at its start or for longer than APART is time for other shows, so that what's left is on when it was; shorter, it's
    skipped."""
    out, first = [], clock(start, 0, PACIFIC).date()
    for n in range(-1, 9):
        day = first + datetime.timedelta(days=n)
        for x in cat.get(back(day).isoformat(), []):
            if x['on'] is None:
                continue
            a, runs = at(start, day, x['on']), []
            z = a + max(3600, round(x['secs'] / 3600) * 3600)
            for p in x['parts']:
                if runs and p[2] - runs[-1][-1][3] <= APART:
                    runs[-1].append(p)
                else:
                    runs.append([p])
            for run in runs:
                on = a + (run[0][2] if run is not runs[0] or run[0][2] > WAIT else 0)
                if on < 0:  # it's under way as the week turns
                    on, run = 0, later(run, -on)
                if run and on < end:
                    done = over([on, run])
                    out.append([on, run, min(z if z - done <= STOPS else done, end)])  # whole: it stops at the slot's end, at a pause (freeSlot)
    out.sort(key=lambda r: r[0])
    for r, s in itertools.pairwise(out):
        if s[0] < r[2]:
            sys.exit(f'plan879: two of Pirate Cat’s shows at once: {r[1][0][1]} and {s[1][0][1]}')
    return out


def worth(x, when, day, yesterday, before):
    """What a minute of a show is worth at an hour of a day."""
    on = [(when + datetime.timedelta(minutes=m)).hour for m in range(5, max(6, x['d'] // 60), 30)]
    fits = sum(h in x['suits'] for h in on) / len(on)
    v = 1 + (0.4 if x.get('hour') is None else 0.65) * fits  # the hour it was on counts for more than one that would suit it
    night = when.weekday() if when.hour >= 5 else (when.weekday() - 1) % 7
    if x['wd'] is not None:
        v += 0.1 + 0.25 * fits if x['wd'] in (when.weekday(), night) else -0.12
    if (made := shows.made(x)):
        v += 0.25 * max(0, 1 - apart(made, day) / 45)
        ahead = (made.replace(year=2000) - day.replace(year=2000)).days % 366 if (made.month, made.day) != (2, 29) else 0
        if 0 < ahead <= HOLD:
            v -= 0.3  # it can come on its own day
    if 'only' in x:
        v += 0.4 if fits else -0.5
    if 'again' in x:
        v -= 0.35
    elif not x['often'] and x['src'] != 'kaos':
        v += FIRST * day.timetuple().tm_yday / 365
    v -= yesterday.get(x['show'], 0) + OFTEN * x['often'] + (ONCE if x['often'] else 0)
    if before and before['show'] == x['show'] and x['src'] != 'kaos':
        v -= 0.3
    elif before and before['src'] == x['src']:
        v -= 0.05
    return v


def fill(pool, sessions, start, t0, end, before, aired, wide=1, wait=WAIT):
    """The shows from t0 to end, by a search that keeps the best ways so far (`wide` times as many), the last over within
    `wait` of the end."""
    day = clock(start, t0 + 1800, PACIFIC).date()
    yesterday = {}  # how much less each show is worth for having been on lately: the most today
    for on, show in aired:
        ago = abs(t0 - on) / 86400
        if ago < 2.2:
            yesterday[show] = yesterday.get(show, 0) + (0.35 if ago < 0.8 else 0.12)
    middle = clock(start, (t0 + end) / 2, PACIFIC)
    room = end - t0 + TAIL
    near = sorted((x for x in pool if x['d'] <= room and may(x, middle.date())), key=lambda x: -(worth(x, middle, day, yesterday, None) + 0.2 * x['tie']))[:NEAR * wide]
    short = sorted((x for x in sessions if x['d'] <= room and may(x, middle.date())), key=lambda x: x['tie'])[:30 * wide]
    ways, best = [(0.0, t0, (), before)], None
    for _ in range(16):
        ahead = []
        for score, t, run, last in ways:
            left = end - t
            if left <= wait:
                v = score - 0.04 * left
                if best is None or v > best[0]:
                    best = (v, run)
            for x in near + (short if not run or run[-1][1]['src'] != 'kaos' or left < 5400 else []):
                if any(x['key'] == y['key'] or (x['show'] == y['show'] != 'kaossessions') for _, y, _ in run):
                    continue
                need = lasting(x)
                cut = max(0, need - left)
                if cut > TAIL:
                    continue
                when = clock(start, t, PACIFIC)
                v = score + (need - cut) / 60 * worth(x, when, day, yesterday, last) - 6 - cut / 60 + 5 * x['tie']
                if x['src'] == 'kaos':
                    v -= 0.55 * (need - cut) / 60
                elif when.minute < 4 or 30 <= when.minute < 34:
                    v += 5
                ahead.append((v, t + need - cut, run + ((t, x, cut),), x))
        ahead.sort(key=lambda w: -w[0] + 1.2 * (w[1] - t0) / 60)
        ways, seen = [], {}
        for w in ahead:
            k = w[1] // 300
            if seen.get(k, 0) < 4 * wide and len(ways) < BEAM * wide:
                seen[k] = seen.get(k, 0) + 1
                ways.append(w)
        if not ways:
            break
    return best[1] if best else ()


def lasting(x):
    """How long a show takes, with the break before it and the time a phone takes to load each of its recordings."""
    return x['d'] + BREAK + LEAD + 2 * (len(x['parts']) - 1)


def rows_of(run):
    out = []
    for t, x, cut in run:
        parts = [list(p) for p in x['parts']]
        while cut and parts:  # the end that runs over goes
            if parts[-1][3] - parts[-1][2] > cut + 30:
                parts[-1][3] -= cut
                cut = 0
            else:
                p = parts.pop()
                cut = max(0, cut - (p[3] - p[2]) - 2)
        out.append([t, parts])
    return out


def week(monday_, lately, ever, given, cat, pool, sessions):
    """A week's rows, around Pirate Cat's shows and those laid out by hand. lately: the rows of the REST weeks before it; ever:
    how often each program was on in all the weeks before it."""
    start = monday(monday_)
    end = int((monday(monday_ + datetime.timedelta(days=7)) - start).total_seconds())
    used = {america.key(*p[:3]) for r in lately + given for p in r[1]}
    hand = [[r[0], r[1], over(r)] for r in given]
    set_ = sorted(hand + [r for r in cats(start, end, cat) if not any(r[0] < h[2] and h[0] < r[2] for h in hand)], key=lambda r: r[0])
    spare = again(monday_, cat)
    pool = pool + guests(start, cat) + [x for x in spare if x['key'] not in ever]
    more = pool + [x for x in spare if x['key'] in ever]  # for when nothing else is left
    for x in (*more, *sessions):
        x['often'] = ever[x['key']]
    for show, (weekday, hour) in WEEKLY.items():
        day = monday_ + datetime.timedelta(days=weekday)
        a = at(start, day, hour)
        room = min((r[0] for r in set_ if r[2] > a), default=end) - a  # none, where another is on
        fit = [x for x in pool if x['show'] == show and x['key'] not in used and may(x, day) and lasting(x) <= room + TAIL]
        if fit:
            _, x = max(((worth(x, clock(start, a, PACIFIC), day, {}, None) + 0.2 * x['tie'], x) for x in fit), key=lambda w: w[0])
            row = rows_of([(a, x, max(0, lasting(x) - room))])[0]
            set_ = sorted([*set_, [*row, over(row)]], key=lambda r: r[0])
            used.add(x['key'])
    out, t, aired, before = [], 0, [], None
    named = {x['key']: letters(x['t']) for L in (*cat.values(), pool, sessions) for x in L}
    for r in set_:  # what's on that day at its own hour counts too
        aired.append((r[0], named.get(america.key(*r[1][0][:3]), '')))
    for fixed in set_ + [[end, None, end]]:
        while fixed[0] - t > WAIT:  # a long stretch in parts, each to the hour
            stop = fixed[0] if fixed[0] - t <= 10 * 3600 else (t // 3600 + 8) * 3600
            free, wider, short = ([x for x in L if x['key'] not in used] for L in (pool, more, sessions))
            tries = (free, 1, WAIT), (free, 4, WAIT), (wider, 1, WAIT), (wider, 4, WAIT), (wider, 4, 5 * WAIT)
            run = next((r for L, wide, wait in tries if (r := fill(L, short, start, t, stop, before, aired, wide, wait))), ())
            if not run:
                print(f'plan879: nothing fits {clock(start, t, PACIFIC):%a %H:%M} to {clock(start, stop, PACIFIC):%a %H:%M}, {(stop - t) / 60:.0f} min', file=sys.stderr)
            for a, x, _ in run:
                used.add(x['key'])
                aired.append((a, x['show']))
                before = x
            out += rows_of(run)
            t = stop
        if fixed[1]:
            out.append([fixed[0], fixed[1]])
            before = {'show': named.get(america.key(*fixed[1][0][:3]), ''), 'src': 'cat'}
        t = fixed[2]
    return out


def over(row):
    """When a row's recordings are done, in seconds into the week."""
    return int(row[0] + BREAK + LEAD + sum(p[3] - p[2] for p in row[1]) + 2 * (len(row[1]) - 1) + 0.999)


def sources():
    """What there is to air: Pirate Cat's shows by the day they were made, the other pirates', and Austin's sessions."""
    cat, pool, sessions = {}, shows.others() + america.tapes(), shows.sessions()
    for x in shows.cat():
        cat.setdefault(x['day'], []).append(x)
    for x in (*pool, *sessions, *(x for rows in cat.values() for x in rows)):
        x['key'] = america.key(*x['parts'][0][:3])
        x['tie'] = int(hashlib.sha1(x['key'].encode()).hexdigest()[:8], 16) / 2 ** 32
    return cat, pool, sessions


def aired_in(weeks):
    """How often each program was on in some weeks."""
    return collections.Counter(k for rows in weeks.values() for r in rows for k in {america.key(*p[:3]) for p in r[1]})


def mend(first, bad):
    """A week laid out again only where the recordings named are, the rest as it stands, with nothing from the weeks near it on
    either side."""
    with open(WEEKS, encoding='utf-8') as f:
        weeks = json.load(f)
    day = datetime.date.fromisoformat(first)
    kept = [r for r in weeks[first] if not {f'{p[0]}/{p[1]}' for p in r[1]} & set(bad)]
    if (lost := set(bad) - {f'{p[0]}/{p[1]}' for r in weeks[first] for p in r[1]}):
        sys.exit(f'plan879: not in the week of {first}: {sorted(lost)}')
    near = [r for w, rows in weeks.items() if w != first and abs((day - datetime.date.fromisoformat(w)).days) <= 7 * REST for r in rows]
    weeks[first] = week(day, near, aired_in(weeks), kept, *sources())
    save(WEEKS, weeks)


def main(first, last):
    weeks = {}
    if os.path.exists(WEEKS):
        with open(WEEKS, encoding='utf-8') as f:
            weeks = json.load(f)
    with open(OPENING, encoding='utf-8') as f:
        given = json.load(f)['fm879']
    weeks = {k: v for k, v in weeks.items() if k < first}
    found, k = sources(), datetime.date.fromisoformat(first)
    while k.isoformat() <= last:
        lately = [r for w, rows in weeks.items() if (k - datetime.date.fromisoformat(w)).days <= 7 * REST for r in rows]
        weeks[k.isoformat()] = week(k, lately, aired_in(weeks), given.get(k.isoformat(), []), *found)
        k += datetime.timedelta(days=7)
        save(WEEKS, weeks)
    return weeks


if __name__ == '__main__':
    if sys.argv[1:2] == ['--mend'] and len(sys.argv) > 3:
        mend(sys.argv[2], sys.argv[3:])
    elif len(sys.argv) == 3:
        main(*sys.argv[1:])
    else:
        sys.exit(__doc__)
