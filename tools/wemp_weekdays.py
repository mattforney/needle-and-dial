#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's weekday shows: each weekday on the air matched to a day of its show, a draft.

Matt's calls of 10 Dec 2026 (night). WEMP's weekdays, in Eastern time:
  5 to 6 AM        This Morning with Gordon Deal
  6 to 10 AM       Imus in the Morning
  3 to 6 PM        The Rush Limbaugh Show ("from sign-on until 6pm": WEMP has 840 from KOTW's sign-off, 5:38 to 9:51 PM)
  6 to 10 PM       The Tom Leykis Show
  10 PM to 1 AM    The Phil Hendrie Show
Art Bell's Coast to Coast AM has 1 to 5 AM (tools/wemp_draft.py). From 10 AM to 3 PM WEMP is never heard: KOTW has 840
then all year (its sign-on is between 6:33 and 8:47 AM Eastern, its sign-off between 5:38 and 9:51 PM).

A day's recordings play whole but for what research/wemp/cuts.json takes out of them (Tom Leykis's KLSX airchecks lose the
station's breaks: 26 Dec 2003's first hour as Matt called them, the rest as research/wemp/leykis_find.py finds them from
his calls; the hours counted are what airs), each file as long as the clocks survey measured
it where it did (DATA/clocks_<show>.json.gz, each file decoded whole; Matt's call of 17 Dec 2026), not as long as the
Archive lists it: the Archive lists 1999's Hendrie hours 11 seconds short and his Rose Parade of 1998 30, three of
Leykis's days 10 to 15 seconds an hour short, and Limbaugh's hours 4 seconds long. Which day plays, and each show's
clock, go by the lengths listed, as for every day of a show the survey hasn't measured.

Each day's show comes from the sixth survey pass's every day of the show on the Archive (DATA/<show>.json.gz, written
by research/library/survey.py), played from the item that holds the most of it and that the Archive gives anyone (no
stream-only item, no private file). For a weekday on the air, the same rules for every show:
  1. the same date in a year that shares the calendar (2026's are 1998, 2009 and 2015; 2027's 1999, 2010 and 2021), the
     nearest to 1998 first: the same weekday too, and in 1998 the same date as Art Bell's night and the day's news;
  2. else the same weekday within three days of the date, in any year: an original before a day its files or title call
     a repeat ("best of"), then the year nearest to 1998 (of two as near, the later), then the nearest date;
  3. else the same weekday at the nearest time of year the show has, for a show the Archive has only a season of;
  4. else, for a show that starts over (wemp_points.OVER: Gordon Deal's, Matt's call of 25 Dec 2026), the day of the same
     weekday that aired longest ago, weeks enough before.
A day counts if the Archive gives at least the show's FULL of it and no more than its slot's hours and a quarter (more
is several days under one date, or a set misdated), no guest host is named for it, and, but for rule 4, it isn't drafted
already.

Each show keeps its own clock at full length (Matt's call of 9 Dec 2026). A show measured for its own points plays on
them (tools/wemp_points.py: Rush Limbaugh's, from the stings under his voice, DATA/stings_limbaugh.json.gz), each hour of
its day an hour of the slot, its segments due where his breaks left them. Imus in the Morning's recordings are KCAA's air
(Matt's notes of 13 Dec 2026): where KCAA's breaks are found in a morning (DATA/clocks_imus.json.gz, from Matt's calls on
two mornings he heard, research/wemp/imus_heard.json), they're cut, KCAA's top of each hour and its breaks within it, and
what's left of Imus plays due where it was in its hour, so WEMP's breaks fall where KCAA's did; KCAA carried two of his
four hours, so they play again from the top from 8 AM. This Morning with Gordon Deal's recordings (Matt's notes of 17
Dec 2026 on 14 Jun, 20 Jun and 12 Jul 2022's, research/wemp/deal_heard.json) carry commercials, the same 72-second ad
and closing 14 seconds on every morning among them, and have two breaks cut out of them: every kind of stretch he cut is
cut wherever it recurs (deal_points(): DATA/clocks_deal.json.gz), and a morning whose two breaks are found, after the ad
and after the 8-second stretch that ended them on 14 June, plays on its own points from :06, each stretch due where it
was, the two breaks taking what the hour lacks so its last stretch ends at :59 (tools/wemp_points.py hour_points()); a
morning short of a break, or with an ad he hasn't heard, plays on the clock with its commercials cut. The Phil Hendrie Show's are an hour
a file with its breaks cut out (Matt's notes of 17 and 18 Dec 2026 on 23 and 29 Dec 1999's three hours and 21, 22 and 23
Dec 2009's, his marks on the listening page's clips of 28 and 29 Dec 2009's, and his notes of 19 Dec 2026 on the music it
showed in 22 Dec 2000's and 4 Jan 2002's and his marks on its clips of their other breaks, research/wemp/hendrie_heard.json): in 1999, joins where his bumper music going out jumps to the music coming back; in
2000 and 2002, where the music fades into a moment's silence and a new song starts; in 2009, where the music fades and a
new song starts, the bottom of the hour's after the sweeper he played before it. His
program from 2007 aired 1 to 4 AM Eastern, a traditional talk show until he brought back his format in 2009, and all his
shows from 2007 on ran on another clock than those of 2006 and before, the original run's (his notes of 18 Dec 2026). A day whose every hour
he heard plays each on its own points as Deal's hour does (heard_hours()), from :06 to its closing bumper at :59; an off-air
start he cut is trimmed, the hour opening at :06 with the show. Until a show's own clock is in hand, its clock
here is WEMP's breaks around the show's own length an hour: the top of the hour (6:00, with the legal ID, NND News Radio,
WEMP News, spots and the weather), the bottom (4:10 from :29:50, with the half hour's news) and 2:10 from :57:50, as
Coast to Coast AM's clock has them; and two floating breaks, from :12 and :42, that take the rest of the hour, so an hour
holds what an hour of the show holds in its recordings (the median of its counted days, kept between 35 and 45 minutes).
Worked out for Coast to Coast AM, that gives its own clock's 2:00 floats. A day short of its slot plays again from the top for what's left, as Bell's
nights do; a long one stops at its last break in the slot.

  python3 tools/wemp_weekdays.py 2026-12-14 --weeks 3 --data DIR [--out DIR]

writes OUT/weekdays.json (the shows, with their clocks, and each week's slots, as catalog/wemp.json has them) and
OUT/weekdays.md (the days, for reading). With --aired CATALOG (catalog/wemp.json's form), the weeks it holds before the
first Monday count as aired: no show's day they played is drafted again (tools/wemp_week.py). A show without its survey in DATA is left out and said so. Nothing here goes
on the air: WEMP's catalog needs its fill, its recordings' levels and the word screens first.
"""
import argparse, datetime as dt, gzip, json, os, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ndlib  # noqa: E402  (the schedule's weeks, counted as the page counts them)
import wemp_points as WP  # noqa: E402  (a show on its own points)

# key, name, host, first and last hour (Eastern; past 24 is the next morning), FULL: the least of a day that counts (s)
SHOWS = [
    ('deal', 'This Morning with Gordon Deal', 'Gordon Deal', 5, 6, 25 * 60),
    ('imus', 'Imus in the Morning', 'Don Imus', 6, 10, 90 * 60),
    ('limbaugh', 'The Rush Limbaugh Show', 'Rush Limbaugh', 15, 18, 90 * 60),
    ('leykis', 'The Tom Leykis Show', 'Tom Leykis', 18, 22, 120 * 60),
    ('hendrie', 'The Phil Hendrie Show', 'Phil Hendrie', 22, 25, 90 * 60),
]
FIXED = [[0, 360, 'top'], [1790, 250, 'hard'], [3470, 130, 'hard']]  # WEMP's breaks around every show, as C2C's clock
FLOATS = (720, 2520)  # the two floating breaks, from :12 and :42
SPARE = 900  # the show again from the top runs this much past what the slot holds, so the engine ends it at a break
# Stretches of a recording that don't air, by item and file (a best-of's ads: Matt's call of 12 Dec 2026)
with open(os.path.join(ROOT, 'research', 'wemp', 'cuts.json'), encoding='utf-8') as _f:
    CUTS = {k: v for k, v in json.load(_f).items() if k != '_'}
# Days never picked, by show: their recordings aren't the show at all, or not that day's, or have lost too much of it
NOT_THE_SHOW = {'imus': {'2010-01-01': "KCAA's own programming that New Year's Day, none of it Imus (Matt heard it, 13 Dec 2026)",
                         '2010-02-11': 'KCAA lost him for his first 17 minutes that morning, to dead air and then music, so 23 minutes of its first hour are his'},
                'hendrie': {'2010-01-13': 'its second hour is the third of the day before, the same recording second for second'},
                'leykis': {'2003-01-28': 'two of its three files are the same hour, and one hour more is short of a day'}}
MARK_SLACK = 3  # a break cut out of a recording is found again by the recurring stretch that ends at it, as long as it but for this
JOIN_SNAP = 1.0  # a break cut out of a recording this near past the end of a cut is at it
UNHEARD_AD = 10  # a recurring stretch this long, of a kind Matt hasn't heard, that other mornings have too: an ad not yet heard
ERA = 1998  # the year a show's day is matched nearest to: WEMP leans on the 1990s and 2000s, and 1998 is 2026's
# What an hour of a show holds is kept between 35 and 45 minutes, a talk hour's usual: a show whose recordings hold less of
# a day than its slot (Imus's run about two of his four hours, as KCAA carried them) still gets an hour's usual breaks.
PER_HOUR = (2100, 2700)


def clock(per_hour):
    """WEMP's clock around a show that holds per_hour seconds an hour: the fixed breaks, and two floats sharing the rest
    of the hour, each in whole tens of seconds and at least a minute."""
    f = max(60, round((3600 - per_hour - sum(b[1] for b in FIXED)) / 20) * 10)
    return sorted(FIXED + [[FLOATS[0], f, 'float'], [FLOATS[1], f, 'float']])


def holds(c):
    """The show's seconds an hour under clock c."""
    return 3600 - sum(b[1] for b in c)


def twins(year):
    """The years from 1980 to 2025 that share year's calendar (the weekday of 1 January, and leap or not), nearest to
    ERA first, and of two as near the later."""
    leap = lambda y: y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)  # noqa: E731
    same = [y for y in range(1980, 2026) if dt.date(y, 1, 1).weekday() == dt.date(year, 1, 1).weekday() and leap(y) == leap(year)]
    return sorted(same, key=lambda y: (abs(y - ERA), -y))


def playable(b):
    """A day's files that the Archive gives anyone, and their seconds."""
    fs = [f for f in b['files'] if not f[3]]
    return fs, sum(f[1] for f in fs)


def counts(b, full, most):
    """Whether a day counts: at least full of it the Archive gives anyone, at most most (a day of ten hours under one date
    is several days, or a set, misdated), and no guest host named."""
    if not b:
        return False
    secs = playable(b)[1]
    return full <= secs <= most and not b.get('guest')


def pick(day, best, full, most, used):
    """The show's day for weekday day on the air: (its date, how it matched), or None."""
    ok = lambda k: k not in used and counts(best.get(k), full, most)  # noqa: E731
    for y in twins(day.year):
        k = f'{y}-{day:%m-%d}'
        if ok(k):
            return k, f'same date, {y}'
    near = []
    for k in best:
        d = dt.date.fromisoformat(k)
        if d.weekday() != day.weekday() or not ok(k):
            continue
        try:
            off = (d - dt.date(d.year, day.month, day.day)).days
        except ValueError:  # 29 February in a year without one
            continue
        if abs(off) <= 3:
            near.append((bool(best[k].get('repeat')), abs(d.year - ERA), -d.year, abs(off), k, off))
    if near:
        rep, _, _, _, k, off = min(near)
        return k, f'same weekday, {k[:4]}' + (f', {abs(off)} day{"s" if abs(off) > 1 else ""} {"later" if off > 0 else "earlier"}' if off else '') + (', a repeat' if rep else '')
    # 3. else the same weekday at the nearest time of year it has (a show with only a season on the Archive: Gordon Deal's
    #    playable mornings are June and July 2022's)
    doy = lambda d: (d - dt.date(d.year, 1, 1)).days  # noqa: E731
    far = [(bool(best[k].get('repeat')), min(abs(doy(dt.date.fromisoformat(k)) - doy(day)), 365 - abs(doy(dt.date.fromisoformat(k)) - doy(day))),
            abs(int(k[:4]) - ERA), k) for k in best if dt.date.fromisoformat(k).weekday() == day.weekday() and ok(k)]
    if not far:
        return None
    rep, gap, _, k = min(far)
    return k, f'same weekday, {dt.date.fromisoformat(k):%d %b %Y}: the nearest time of year it has, {gap} days off' + (', a repeat' if rep else '')


def start_over(day, key, best, full, most, last):
    """The day of a show that starts over (wemp_points.OVER) for weekday day on the air, once pick() has none left: of
    those of the same weekday, the one that aired longest ago, weeks enough before: (its date, how it matched), or None.
    last: {date: the Monday of the last week that played it}."""
    monday = day - dt.timedelta(days=day.weekday())
    old = [(wk, k) for k, wk in last.items() if dt.date.fromisoformat(k).weekday() == day.weekday() and k not in NOT_THE_SHOW.get(key, ())
           and counts(best.get(k), full, most) and monday - dt.date.fromisoformat(wk) >= dt.timedelta(weeks=WP.OVER[key])]
    if not old:
        return None
    wk, k = min(old)
    return k, f'starts over: last aired in the week of {dt.date.fromisoformat(wk):%d %b %Y}'


def per_hour(best, h0, h1, full):
    """What an hour of the show holds in its recordings: the median of its counted days, by the hours of its slot."""
    xs = [playable(b)[1] / (h1 - h0) for b in best.values() if counts(b, full, most_of(h0, h1))]
    return min(max(round(statistics.median(xs)), PER_HOUR[0]), PER_HOUR[1]) if xs else None


def most_of(h0, h1):
    """The most of a day that counts: its slot's hours and a quarter more."""
    return (h1 - h0) * 3600 * 1.25


def stretches(item, fs, more=None):
    """A day's files as the stretches of them that air, in order: (index, file, from, to), each file whole but where
    CUTS, or more ({file: [[from, to], ...]}, the commercials found in it), takes stretches out of it."""
    out = []
    for i, f in enumerate(fs):
        a = 0.0
        for c0, c1 in sorted(CUTS.get(item, {}).get(f[0], []) + list((more or {}).get(f[0], []))):
            if c0 - a >= 1:
                out.append((i, f, a, c0))
            a = max(a, c1)
        if f[1] - a >= 1:
            out.append((i, f, a, f[1]))
    return out


def title(day, i, n):
    """A piece's title: the day the show aired, and which of its files."""
    return f'{day:%A} {day.day} {day:%B %Y}' + (f', part {i + 1} of {n}' if n > 1 else '')


def draft(monday, weeks, data, points=None, kcaa=None, hours=None, lengths=None, cuts=None, history=None):
    """Each weekday of the weeks from monday, for each show in data ({key: its days, the survey's best}): the catalog's
    shows and slots, and a row a day for the summary. points: {key: its stings, wemp_points.load's}, for a show on its
    own points; kcaa: {key: each recording's cuts, wemp_points.kcaa_load's}, for a show as KCAA carried it on its own;
    hours: {key: {(item, file): (cuts, joins)}}, for a day an hour a file whose every hour of the slot is among them, each
    on its own points (deal_points()'s, heard_hours()'s); lengths: {(item, file): seconds}, each file's measured length,
    which it plays to in place of the length listed (load_lengths()'s); cuts: {key: {(item, file): [[from, to], ...]}}, the
    commercials cut from a day that plays on WEMP's clock (load_cuts()'s); history: {key: {date: week}}, the days of each show
    the weeks before have played and the last week that played each (wemp_points.aired()), not drafted again but by a show
    that starts over."""
    sh, out, rows, said, points, kcaa, hours, lengths, cuts = ({}, {}, [], {}, points or {}, kcaa or {}, hours or {}, lengths or {},
                                                              cuts or {})
    for key, name, host, h0, h1, full in SHOWS:
        best = data.get(key)
        ph = per_hour(best, h0, h1, full) if best else None
        if not ph:
            said[key] = 'no survey yet' if best is None else 'no day of it counts'
            continue
        c = clock(ph)
        room = (h1 - h0) * holds(c)
        sh[key] = {'n': name, 'a': host, 'c': c}
        said[key] = f'{ph / 60:.1f} min an hour in its recordings: floats of {c[1][1] // 60}:{c[1][1] % 60:02d}'
        last = dict((history or {}).get(key, {}))  # each day that has aired, and the last week that played it
        used = set(NOT_THE_SHOW.get(key, ())) | set(last)
        for w in range(weeks):
            for n in range(5):  # Monday to Friday
                day = monday + dt.timedelta(days=7 * w + n)
                k = ndlib.week_index(dt.datetime.combine(monday + dt.timedelta(days=7 * w), dt.time(12), tzinfo=dt.timezone.utc))
                got = pick(day, best, full, most_of(h0, h1), used)
                if not got and key in WP.OVER:
                    got = start_over(day, key, best, full, most_of(h0, h1), last)
                if not got:
                    rows.append({'show': key, 'day': day.isoformat(), 'date': None})
                    continue
                d, how = got
                used.add(d)
                last[d] = (monday + dt.timedelta(days=7 * w)).isoformat()
                b, aired = best[d], dt.date.fromisoformat(d)
                fs, secs = playable(b)
                fs = [[f[0], lengths.get((b['id'], f[0]), f[1]), *f[2:]] for f in fs]  # each as long as it measured, where it was
                own = WP.pieces(b['id'], [(f[0], f[1], title(aired, i, len(fs))) for i, f in enumerate(fs)], points.get(key), h1 - h0)
                kc = kcaa.get(key, {}).get((b['id'], fs[0][0])) if len(fs) == 1 and not own else None
                own = own or WP.cut_pieces(b['id'], fs[0][0], fs[0][1], title(aired, 0, 1), kc, h1 - h0)
                # An hour a file, the slot's every hour accounted for: each on its own points
                hp = [hours.get(key, {}).get((b['id'], f[0])) for f in fs] if len(fs) == h1 - h0 and not own else None
                hp = hp if hp and all(hp) else None
                if hp:
                    own = [x for n, f in enumerate(fs) for x in WP.hour_points(b['id'], f[0], f[1], title(aired, n, len(fs)), hp[n][0], hp[n][1], n)]
                st = (stretches(b['id'], fs, {f[0]: cuts.get(key, {}).get((b['id'], f[0]), []) for f in fs}) if kc is None and not hp else [(0, fs[0], a, z) for a, z in WP.kept_of(kc, fs[0][1])] if kc is not None
                      else [(n, f, a, z) for n, f in enumerate(fs) for a, z in WP.kept_of(hp[n][0], f[1])])
                whole = lambda f, a, z: a == 0 and z == f[1]  # noqa: E731
                p = own or [{'i': b['id'], 'e': f'{f[0]}|{round(f[1])}|{title(aired, i, len(fs))}' + ('' if whole(f, a, z) else f'|{WP.num(a)}|{WP.num(z)}')}
                            for i, f, a, z in st]
                cut, secs = sum(f[1] for f in fs) - sum(z - a for _i, _f, a, z in st), sum(z - a for _i, _f, a, z in st)
                first = sum(1 for x in own if 'again' not in x['e']) if own else 0
                again, need = 0, (round(min(secs, room - secs + SPARE)) if secs < room and not own else 0)
                for i, f, a, z in st:  # from the top again, as much as the slot needs
                    if need <= 0:
                        break
                    take = min(round(z - a), need)
                    t = f'{f[0]}|{round(f[1])}|{title(aired, i, len(fs))} (again, from the top)'
                    p.append({'i': b['id'], 'e': t + ((f'|0|{take}' if take < round(f[1]) else '') if whole(f, a, z) else f'|{WP.num(a)}|{WP.num(a + take)}')})
                    again += take
                    need -= take
                # A weekday's slot never spans a change of the clocks (those come on Sunday mornings), so its place in the
                # week is its hours since Monday 00:00 Eastern.
                a = (n * 24 + h0) * 3600
                out.setdefault(ndlib.week_date(k), []).append({'a': a, 'e': a + (h1 - h0) * 3600, 'sh': key, 'dt': d, 'p': p})
                rows.append({'show': key, 'day': day.isoformat(), 'date': d, 'how': how, 'hours': round(secs / 3600, 2), 'files': len(fs),
                             'again_min': round(again / 60), 'item': b['id'], 'own': first, 'cut_min': round(cut / 60), 'kcaa': kc is not None}
                            | ({'cuts': kc} if kc is not None else {}) | ({'hour_cuts': [q[0] for q in hp], 'joins': [q[1] for q in hp]} if hp else {}))
    for v in out.values():
        v.sort(key=lambda s: s['a'])
    return {'sh': sh, 'weeks': out}, rows, said


def markdown(cat, rows, said, monday, weeks):
    L = [f"# WEMP's weekday shows: a draft from {monday.isoformat()}, {weeks} week{'s' if weeks > 1 else ''}", '',
         "Made by `tools/wemp_weekdays.py` from the sixth survey pass's every day of each show on the Archive. Each weekday plays the "
         "show of the same date in a year sharing the calendar where there is one (1998's first), else the same weekday within three "
         "days of the date, the year nearest 1998 first. A show's clock here is WEMP's breaks around what an hour of the show holds in "
         "its recordings, until its own clock is in hand; a day that runs short plays again from the top. Each file plays as long as the "
         "clocks survey measured it, where it did, not as long as the Archive lists it.", '']
    for key, name, _host, h0, h1, _full in SHOWS:
        hours = f'{h0 % 12 or 12} {"AM" if h0 % 24 < 12 else "PM"} to {h1 % 12 or 12} {"AM" if h1 % 24 < 12 else "PM"}'
        L += [f'## {name}, {hours} Eastern', '', f'{said.get(key, "")}.', '']
        if key not in cat['sh']:
            continue
        c = cat['sh'][key]['c']
        mine = [r for r in rows if r['show'] == key]
        if any(r.get('own') and r.get('kcaa') for r in mine):
            L += [f"On its own points (`tools/wemp_points.py`'s `kcaa_cuts()`) where KCAA's breaks were found in its recordings, "
                  f"{sum(1 for r in mine if r.get('own'))} of its {sum(1 for r in mine if r['date'])} days: from Matt's calls on two "
                  "mornings he heard (`research/wemp/imus_heard.json`), KCAA's top of each hour cut, from its first spot after Imus's "
                  "bumper about :56 to his intro at about :06, and its breaks, its spots and the traffic or news between them; what's "
                  "left due where it was in its hour, so WEMP's breaks fall where KCAA's did; his two hours again from the top from "
                  "8 AM. A day not measured plays on its clock:", '']
        elif key == 'hendrie' and any(r.get('joins') for r in mine):
            L += [f"On its own points (`tools/wemp_weekdays.py`'s `heard_hours()`, `tools/wemp_points.py`'s `hour_points()`) where "
                  f"Matt heard its breaks, {sum(1 for r in mine if r.get('own'))} of its {sum(1 for r in mine if r['date'])} days: an hour "
                  "a file, its breaks cut out of the recording (his calls on 23 and 29 Dec 1999's, 22 Dec 2000's, 4 Jan 2002's and 21, 22, 23, 28 "
                  "and 29 Dec 2009's three hours, `research/wemp/hendrie_heard.json`): in 1999 each a join where the bumper music going out "
                  "jumps to the music coming back, in 2000 and 2002 where the music fades into a moment's silence and a new song starts, in "
                  "2009 where the music fades and a new song starts; from :06, each stretch due where it was, the breaks taking "
                  "what the hour lacks, its last stretch, the closing bumper, ending at :59; an off-air start he cut trimmed. A day he "
                  "hasn't heard plays on its clock:", '']
        elif any(r.get('joins') for r in mine):
            L += [f"On its own points (`tools/wemp_weekdays.py`'s `deal_points()`, `tools/wemp_points.py`'s `hour_points()`) where "
                  f"Matt's calls account for its breaks, {sum(1 for r in mine if r.get('own'))} of its {sum(1 for r in mine if r['date'])} "
                  "days: from his calls on three mornings (`research/wemp/deal_heard.json`), every kind of stretch he cut cut wherever "
                  "it recurs (the same 72-second ad and closing 14 seconds on every morning among them), the two breaks cut out of the "
                  "recording found after the ad and after the 8-second stretch that ended them on 14 June; from :06, each stretch due "
                  "where it was, the breaks taking what the hour lacks, its last stretch ending at :59. A morning short of a break, or "
                  "with an ad he hasn't heard, plays on its clock with its commercials cut:", '']
        elif any(r.get('own') for r in mine):
            L += [f"On its own points (`tools/wemp_points.py`) where its recordings were measured, {sum(1 for r in mine if r.get('own'))} "
                  f"of its {sum(1 for r in mine if r['date'])} days: each hour of the day an hour of the slot, his segments between "
                  "his stings, the first from :06, the one before the hard break ending at :29:30 and the hour's last at :59. A day "
                  'not measured plays on its clock:', '']
        L += ['Clock: ' + ', '.join(f'{b[2]} {b[0] // 60}:{b[0] % 60:02d} for {b[1] // 60}:{b[1] % 60:02d}' for b in c) +
              f'; the slot holds {(h1 - h0) * holds(c) / 3600:.2f} h of the show.', '',
              '| Day | Show of | How it matches | Hours | Files | Again from the top |', '|---|---|---|---|---|---|']
        for r in mine:
            day = dt.date.fromisoformat(r['day'])
            if not r['date']:
                L.append(f'| {day:%a %d %b %Y} | none found | | | | |')
                continue
            cutby = "KCAA's breaks cut" if r.get('kcaa') else 'what Matt cut' if key == 'hendrie' else 'its ads cut'
            L.append(f"| {day:%a %d %b %Y} | {dt.date.fromisoformat(r['date']):%a %d %b %Y}{f' ({cutby}: ' + str(r['cut_min']) + ' min)' if r.get('cut_min') else ''} | {r['how']} | {r['hours']} | {r['files']} | "
                     f"{'from 8 AM (its own points: ' + str(r['own']) + ' stretches)' if r.get('own') and r.get('kcaa') else '— (its own points: ' + str(r['own']) + ' segments)' if r.get('own') else str(r['again_min']) + ' min' if r['again_min'] else '—'} |")
        L.append('')
        if NOT_THE_SHOW.get(key):  # a recording that isn't the show at all, never picked
            L += ['Set aside: ' + '; '.join(f'{dt.date.fromisoformat(d):%a %d %b %Y}, {why}' for d, why in sorted(NOT_THE_SHOW[key].items())) + '.', '']
        if any(r.get('cuts') for r in mine):
            hms = lambda s: f'{int(s) // 3600}:{int(s) % 3600 // 60:02d}:{int(s) % 60:02d}'  # noqa: E731
            L += ["KCAA's cuts in each morning's recording, from and to, hours, minutes and seconds into the file:", '']
            L += [f"- {dt.date.fromisoformat(r['date']):%a %d %b %Y}: " + ', '.join(f'{hms(a)}–{hms(b)}' for a, b in r['cuts'])
                  for r in mine if r.get('cuts')]
            L.append('')
        if any(r.get('joins') for r in mine):
            ms = lambda s: f'{int(s) // 60}:{int(s) % 60:02d}'  # noqa: E731
            said_of = lambda cuts, joins, ms=ms: ', '.join(f'{ms(a)}–{ms(b)}' for a, b in cuts) + ('; ' if cuts else '') + 'breaks at ' + ', '.join(ms(j) for j in joins)  # noqa: E731
            if all(len(r['joins']) == 1 for r in mine if r.get('joins')):  # a day in one file
                L += ['Its commercials cut and its breaks cut out of the recording, minutes and seconds into each day:', '']
                L += [f"- {dt.date.fromisoformat(r['date']):%a %d %b %Y}: " + said_of(r['hour_cuts'][0], r['joins'][0]) for r in mine if r.get('joins')]
            else:
                L += ["What's cut and the breaks cut out of the recording, minutes and seconds into each hour's file:", '']
                L += [f"- {dt.date.fromisoformat(r['date']):%a %d %b %Y}: " + '; '.join(f'hour {n + 1}, ' + said_of(c, j) for n, (c, j) in enumerate(zip(r['hour_cuts'], r['joins'], strict=True)))
                      for r in mine if r.get('joins')]
            L.append('')
    return '\n'.join(L)


def load(data_dir):
    """Each show's days from its survey, {key: best}, for the shows whose file is in data_dir."""
    out = {}
    for key, *_ in SHOWS:
        f = os.path.join(data_dir, key + '.json.gz')
        if os.path.exists(f):
            with gzip.open(f, 'rt', encoding='utf-8') as fh:
                out[key] = json.load(fh)['best']
    return out


def load_kcaa(data_dir):
    """Each recording's cuts for the shows KCAA carried (Imus), {key: wemp_points.kcaa_load's}, where data_dir has their
    clocks survey."""
    got = WP.kcaa_load(data_dir, os.path.join(ROOT, 'research', 'wemp', 'imus_heard.json'))
    return {'imus': got} if got else {}


def deal_cuts(x, model, whole, calls=None):
    """A morning's commercials, [[from, to], ...] in seconds into its file (x: its clocks survey entry): what Matt called
    to cut in it (calls: his on this morning), each the recurring stretch within POD_SNAP of it at both ends if one is (as
    the survey measured it, his notes going by the second); each recurring stretch of a kind he cut whole (whole:
    {(cluster, length)}), as long but for POD_SNAP; and in a longer stretch of a commercial's kind (model: pods_model()'s;
    20 June's 72 seconds and the 8 after them), the commercial he cut where its loudness fits best (pod_fit(), POD_R,
    inside the stretch but for POD_IN). What he called to keep stays."""
    rec = x['rec']
    near = lambda a, b: next(([float(s), float(t)] for s, t, _c in rec if abs(s - a) <= WP.POD_SNAP and abs(t - b) <= WP.POD_SNAP),  # noqa: E731
                             [float(a), float(b)])
    out = [near(a, b) for a, b in WP.called_cuts(calls or [])]
    for s, t, c in rec:
        ns = [n for k, n in whole if k == c]
        if any(abs(t - s - n) <= WP.POD_SNAP for n in ns):
            out.append([float(s), float(t)])
        elif ns and c in model['breaks'] and t - s > max(ns) + WP.POD_SNAP and 'lv' in x:
            fits = [WP.pod_fit(x['lv'], p, s, t) + (p[1],) for p in model['pods'] if any(abs(p[1] - n) <= WP.POD_SNAP + 1 for n in ns)]
            fits = [f for f in fits if f[0] >= WP.POD_R and f[1] is not None and s - WP.POD_IN <= f[1] and f[1] + f[2] <= t + WP.POD_IN]
            if fits:
                _r, k, n = max(fits)
                out.append([float(k), float(k + n)])
    merged = []
    for a, b in sorted(out):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    for a, b in [(int(a), int(b) + 1) for a, b, call, _w in calls or [] if call == 'keep']:  # a cut never takes what he kept
        merged = [q for c0, c1 in merged for q in ([c0, min(c1, a)], [max(c0, b), c1]) if q[1] - q[0] >= 1]
    return merged


def deal_points(data_dir, heard_path):
    """Gordon Deal's mornings that Matt's calls account for (research/wemp/deal_heard.json): ({(item, file): (cuts,
    joins)}, the mornings on their own points; {(item, file): cuts}, the others, which play on WEMP's clock with their
    commercials cut). Each morning's commercials are deal_cuts()'s: every kind of stretch he cut, wherever it recurs. Its
    breaks cut out of the recording are where he heard them, else where a morning he heard them in had them: at the end
    of the commercial that ended at one there (the 72 seconds on every morning), or past the end of the recurring stretch
    that did (its kind, as long but for MARK_SLACK, the only one), as far past as there. A break within JOIN_SNAP past a
    cut's end is at it. A morning goes on its own points whose breaks are all found and which has no recurring stretch of
    a kind he hasn't heard, UNHEARD_AD seconds or longer, that another morning has too (an ad not yet heard). None without
    the survey or his calls."""
    path = os.path.join(data_dir, 'clocks_deal.json.gz')
    if not os.path.exists(path):
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        clk = json.load(f)
    heard = WP.heard_calls(heard_path)
    model = WP.pods_model(clk, heard)
    if not model:
        return None
    days = [x for x in clk['files'] if 'rec' in x]
    whole, known, kinds = set(), set(), {}
    for x in days:
        for _s, _t, c in x['rec']:
            kinds.setdefault(c, set()).add(x['dt'])
        calls = heard.get((x['i'], x['f']))
        if not calls:
            continue
        cut, spans = WP.called_cuts(calls), WP.called_cuts([[a, b, 'cut', w] for a, b, _c, w in calls])
        for s, t, c in x['rec']:
            whole |= {(c, round(t - s, 1)) for a, b in cut if abs(s - a) <= WP.POD_SNAP and abs(t - b) <= WP.POD_SNAP}
            known |= {c for a, b in spans if s < b and a < t}
    marks = []  # what ended each break he heard: ('cut', its kind) or ('rec', its kind, length, how far past)
    for x in days:
        calls = heard.get((x['i'], x['f']))
        if not calls or not WP.called_breaks(calls):
            continue
        cuts = deal_cuts(x, model, whole, calls)
        for j in WP.called_breaks(calls):
            ad = next(([a, b] for a, b in cuts if 0 <= j - b <= JOIN_SNAP), None)
            if ad:
                marks.append(('cut', next((c for s, t, c in x['rec'] if abs(t - ad[1]) <= WP.POD_SNAP and s < ad[1]), None)))
            else:
                marks.append(min((('rec', c, t - s, j - t) for s, t, c in x['rec'] if abs(t - j) <= 1), key=lambda m: abs(m[3]), default=None))
        break  # the first such morning's
    if not marks or any(m is None or m[1] is None for m in marks):
        return None
    own, clock = {}, {}
    for x in days:
        calls = heard.get((x['i'], x['f']))
        cuts = deal_cuts(x, model, whole, calls)
        joins = WP.called_breaks(calls or [])
        if not joins:
            for m in marks:
                got = ([b for a, b in cuts if any(c == m[1] and s < b and a < t for s, t, c in x['rec'])] if m[0] == 'cut'
                       else [t + m[3] for s, t, c in x['rec'] if c == m[1] and abs(t - s - m[2]) <= MARK_SLACK])
                joins.append(got[0] if len(got) == 1 else None)
        unheard = [c for s, t, c in x['rec'] if c not in known and t - s >= UNHEARD_AD and len(kinds[c]) > 1]
        if None in joins or unheard:
            if cuts:
                clock[(x['i'], x['f'])] = cuts
            continue
        joins = sorted(round(next((b for a, b in cuts if 0 <= j - b <= JOIN_SNAP), j), 1) for j in joins)
        own[(x['i'], x['f'])] = (cuts, joins)
    return own, clock


def heard_hours(heard_path):
    """A show's hours, a file each, that Matt heard ({(item, file): (cuts, joins)}): what his calls in heard_path cut, and
    where they put the breaks cut out of the recording, with the breaks found from what he called ("found"). Empty
    without his calls."""
    if not os.path.exists(heard_path):
        return {}
    with open(heard_path, encoding='utf-8') as f:
        found = {(i, fn): v.get('found', []) for i, fs in json.load(f).items() if i != '_' for fn, v in fs.items()}
    return {k: (WP.called_cuts(calls), WP.called_breaks(calls + found.get(k, []))) for k, calls in WP.heard_calls(heard_path).items()}


def load_lengths(data_dir):
    """Each recording of the shows' clocks surveys in data_dir (clocks_<show>.json.gz, research/wemp/clocks.py decoding
    each file whole), its length as measured: {(item, file): seconds}."""
    out = {}
    for key, *_ in SHOWS:
        path = os.path.join(data_dir, f'clocks_{key}.json.gz')
        if os.path.exists(path):
            with gzip.open(path, 'rt', encoding='utf-8') as f:
                out.update({(x['i'], x['f']): x['secs'] for x in json.load(f)['files'] if 'error' not in x and x.get('secs')})
    return out


def load_hours(data_dir):
    """Each recording's cuts and breaks for the shows whose hour is a file of its own on its own points, {key: ...}:
    Gordon Deal's (deal_points(), where data_dir has his clocks survey) and Phil Hendrie's (heard_hours())."""
    deal = deal_points(data_dir, os.path.join(ROOT, 'research', 'wemp', 'deal_heard.json'))
    got = {'deal': deal and deal[0], 'hendrie': heard_hours(os.path.join(ROOT, 'research', 'wemp', 'hendrie_heard.json'))}
    return {k: v for k, v in got.items() if v}


def load_cuts(data_dir):
    """The commercials cut from the days that play on WEMP's clock, {key: {(item, file): cuts}}: Gordon Deal's mornings
    not on their own points (deal_points()'s)."""
    deal = deal_points(data_dir, os.path.join(ROOT, 'research', 'wemp', 'deal_heard.json'))
    return {'deal': deal[1]} if deal and deal[1] else {}


def load_points(data_dir):
    """The stings of each show that has them in data_dir, {key: wemp_points.load's}."""
    return {key: got for key, *_ in SHOWS if (got := WP.load(data_dir, key))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('monday', help='the Monday of the first week, YYYY-MM-DD')
    ap.add_argument('--weeks', type=int, default=1)
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'research', 'wemp'))
    ap.add_argument('--aired', help="a catalog whose weeks before the first Monday count as aired (catalog/wemp.json's form)")
    a = ap.parse_args()
    monday = dt.date.fromisoformat(a.monday)
    if monday.weekday():
        sys.exit(f'{a.monday} is not a Monday')
    cat, rows, said = draft(monday, a.weeks, load(a.data), load_points(a.data), load_kcaa(a.data), load_hours(a.data), load_lengths(a.data),
                            load_cuts(a.data), WP.aired(a.aired, monday, 'mitdbell')[0])
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'weekdays.json'), 'w', encoding='utf-8') as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
    md = markdown(cat, rows, said, monday, a.weeks)
    with open(os.path.join(a.out, 'weekdays.md'), 'w', encoding='utf-8') as f:
        f.write(md + '\n')
    print(md)


if __name__ == '__main__':
    main()
