"""Program blocks for the old-time radio stations (Matt's calls, 6 Dec 2026, in the plan "Program blocks for the
spoken-word stations"), from the Monday src/stations.json names (schedule.blocks.from), in every week that carries
no Christmas or New Year's programs. tools/ndlib.py head_catalog puts them in each week's snapshot; the page's engine
(src/engine.js nightTargets) plays them at their times, and the rotation plays the rest of the week as before.

Prime time, as it aired. A station's evening hours (prime) play each series' next week of its first run: the episodes
of one week of the run, each on the weekday it first aired (from its air date), a week of the run a week, in
air-date order. A series that moved nights moves with them. A series at the end of its run rests for as many weeks as
it ran, then starts again, and its slots go back to the rotation meanwhile. A night's order is by length of run,
longest first, after the known original slots (fixed: Jack Benny at 7 on Sundays, The Lone Ranger at 7:30, Johnny
Dollar's 1955-56 serial at 8). A serial, or a series of fewer than `short` episodes, plays only there (slotOnly), and
leaves the rotation: no part of a serial turns up out of place. A serial with no dates (Planet Man) is a strip, its
chapters in order on the days it names. Undated episodes of other series stay in the rotation alone.

Marathons. Saturday and Sunday afternoons each hold one series for one to three hours by the length of its run, from
where its last marathon ended, the stations' series in turn, longest run first. A series' first marathon starts
halfway through its run, so its marathons and its evenings don't play the same episodes for years.

A night is a window of the station's evening: its items in order, the fixed ones with their mark. This module places
them as the engine will (the engine's clock rules: a program of up to 14:50 on a quarter hour, up to 29:50 on :00 or
:30, up to 59:50 on :00): the fixed ones on their marks, a quarter-hour show in the quarter hour after a fixed one of
that length (Johnny Dollar's serial, then a 15-minute show of the night), and the rest in order, each in the first slot
it fits from the night's start. So a crowded night sheds its least-run series that the rotation plays anyway, never a
serial or a short series, before it would run past the window's 'over'.

    python3 tools/blocks.py --week 2027-01-04 [--station whodunit]   # a week's nights and marathons, as text
"""
import argparse
import datetime
import json
import math
import sys
from functools import lru_cache
from zoneinfo import ZoneInfo

import ndlib
from ndlib import ROOT, date_week, week_date, week_start

CFG = ndlib._SCHEDULE['blocks']
START = CFG['from']
EASTERN = ZoneInfo('America/New_York')
DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
QH, HOUR, ID = 900, 3600, 10


def on(k):
    """Whether schedule week k is one the blocks play in (from START on)."""
    return week_date(k) >= START


# ---- the engine's clock (src/engine.js stepFor, breakFor, canStart, for a station of shows) ---------------------------
def step_for(d, pb=ID):
    return QH if d <= QH - pb else 2 * QH if d <= 2 * QH - pb else HOUR if d <= HOUR - pb else 2 * QH


def break_for(d, pb):
    return ID if pb > ID and step_for(d, pb) != step_for(d, ID) else pb


def can_start(d, B, pb):
    return B % QH == 0 and B % step_for(d, pb) == 0


@lru_cache(maxsize=1)
def _levels():
    p = ROOT / 'catalog' / 'levels.json'
    return json.loads(p.read_text(encoding='utf-8'))['items'] if p.exists() else {}


def length(i, line):
    """An episode's length on the air: its trimmed length where catalog/levels.json has it, as the engine's
    applyLevels takes it (rounded up to a second), else the catalog's."""
    f, secs = line.split('|')[:2]
    v = (_levels().get(i) or {}).get(f)
    return max(1, math.ceil(v[2] - v[1])) if v and v[2] > v[1] else max(1, round(float(secs)))


def at(k, day, hhmm):
    """Seconds into schedule week k of hh:mm Eastern on its day `day` (0 Monday); an hour before the window's start,
    as 01:00 after a 21:00, is the next day's (the caller passes day + 1)."""
    h, m = (int(x) for x in hhmm.split(':'))
    monday = datetime.date.fromisoformat(week_date(k))
    local = datetime.datetime.combine(monday + datetime.timedelta(days=day), datetime.time(h, m), tzinfo=EASTERN)
    return int((local - week_start(k)).total_seconds())


def _span(k, day, frm, to):
    """A window's start and end in seconds into the week; an end at or before its start is the next day's."""
    a = at(k, day, frm)
    e = at(k, day, to)
    return a, (e if e > a else at(k, day + 1, to))


# ---- a station's series ----------------------------------------------------------------------------------------------
def series(key, lib):
    """{name: {'show': the name the card shows, 'eps': [(Archive item, line)] in air-date order}} of a station's
    library, without its block series (Rocket's hour of science, 'b'), and each serial (serials) apart from the
    series it was a run of."""
    cut = CFG.get('serials', {}).get(key, {})
    keep = [s for s in lib['s'] if not s.get('b')]
    out = {name: {'show': name, 'eps': [(keep[p]['i'], e) for p, e in pl]} for name, pl in ndlib._otr_places({**lib, 's': keep}).items()}
    for name, c in cut.items():
        par = out.get(c['of'])
        if not par:
            continue
        mine = [(i, e) for i, e in par['eps'] if c['from'] <= ndlib._air(e)[:10] <= c['to']]
        par['eps'] = [x for x in par['eps'] if x not in mine]
        if mine:
            out[name] = {'show': c['of'], 'eps': mine}
    return out


def slot_only(key, S):
    """The series that play only in their slots: the serials named, and every series of fewer than `short` episodes."""
    return set(CFG.get('slotOnly', {}).get(key, [])) | {n for n, x in S.items() if len(x['eps']) < CFG['short']}


def crate_lib(key, lib, aired=()):
    """A station's library for the rotation's crate in a block week: without the series that play only in their
    slots, without a serial's episodes in the series it was a run of, and without the episodes the week's prime time
    and marathons play (aired: (item, line) pairs), so nothing plays twice in the week. The crate's series pick up
    after an episode left out this way as after any other gone from the library (ndlib._otr_start)."""
    S = series(key, lib)
    out = {(i, e) for n in slot_only(key, S) for i, e in S.get(n, {'eps': []})['eps']} | set(aired)
    for name in CFG.get('serials', {}).get(key, {}):
        out |= set(S.get(name, {'eps': []})['eps'])
    sets = [dict(s, e=[e for e in s['e'] if (s['i'], e) not in out]) for s in lib['s']]
    return dict(lib, s=[s for s in sets if s['e']])


def _weeks(eps):
    """A series' first run by its weeks: for each week of air dates with an episode, [(weekday, item, line)] in date
    order. Undated episodes have no place in it."""
    by = {}
    for i, e in eps:
        y = ndlib._air(e)[:10]
        if len(y) < 10 or y == '9999':
            continue
        d = datetime.date.fromisoformat(y)
        by.setdefault(d - datetime.timedelta(days=d.weekday()), []).append((d.weekday(), y, i, e))
    return [[(w, i, e) for w, _y, i, e in sorted(v, key=lambda z: z[1])] for _m, v in sorted(by.items())]


def _turn(n, j):
    """Which of a run's n weeks plays in block week j: each in turn, then as many weeks of rest; None while resting."""
    r = j % (2 * n)
    return r if r < n else None


# ---- placing a night as the engine will ------------------------------------------------------------------------------
def _place(items, a, x, pb0):
    """Places a night's items (dicts with d, and at for a fixed one) as the engine's nightTargets does: the fixed ones
    on their marks; after a fixed one of a quarter hour, the night's first other quarter-hour show in the quarter hour
    after it; then the rest in order, each at the first mark from the night's start at which it fits before x, clear
    of what's placed. Returns the items' starts (None for one that doesn't fit)."""
    taken, starts = [], [None] * len(items)
    clear = lambda B, E: not any(B < e and E > s for s, e in taken)  # noqa: E731
    for n, it in enumerate(items):
        pb = break_for(it['d'], pb0)
        if it.get('at') is not None and can_start(it['d'], it['at'], pb) and clear(it['at'], it['at'] + pb + it['d']):
            taken.append((it['at'], it['at'] + pb + it['d']))
            starts[n] = it['at']
    for f in [n for n in range(len(items)) if starts[n] is not None and step_for(items[n]['d'], break_for(items[n]['d'], pb0)) == QH]:
        for n, it in enumerate(items):
            pb = break_for(it['d'], pb0)
            if starts[n] is None and it.get('at') is None and step_for(it['d'], pb) == QH:
                B = items[f]['at'] + QH
                if B + pb + it['d'] <= x and can_start(it['d'], B, pb) and clear(B, B + pb + it['d']):
                    taken.append((B, B + pb + it['d']))
                    starts[n] = B
                break
    for n, it in enumerate(items):
        if starts[n] is not None or it.get('at') is not None:
            continue
        d, pb = it['d'], break_for(it['d'], pb0)
        B = a
        while B + pb + d <= x and (not can_start(d, B, pb) or not clear(B, B + pb + d)):
            B += 60
        if B + pb + d <= x:
            taken.append((B, B + pb + d))
            starts[n] = B
    return starts


def _fit(items, a, x, pb0, keep):
    """The night's items that fit before x: while one doesn't, the last-ranked item the rotation plays anyway (not in
    keep) leaves the night, and the rest are placed again. An item in keep that still doesn't fit is dropped too:
    the check (tools/test_blocks.py) shows none does."""
    items = list(items)
    while True:
        starts = _place(items, a, x, pb0)
        if all(s is not None for s in starts):
            return items
        out = [n for n in range(len(items)) if items[n]['name'] not in keep and items[n].get('at') is None]
        if not out:
            return [it for it, s in zip(items, starts, strict=True) if s is not None]
        del items[out[-1]]


def strips_of(key):
    """{series: [weekdays]} for a station's series that play by the night rather than by their air dates: a strip
    (Planet Man, Monday to Friday) and a series without dates on its night of the week (weekly)."""
    out = dict(CFG.get('strips', {}).get(key, {}))
    out.update({name: [day] for name, day in CFG.get('weekly', {}).get(key, {}).items()})
    return out


def _runs(key, S):
    """Each series' run as prime time plays it, week by week: [[(weekday, item, line)]]. A strip's (strips_of) are its
    episodes in order, a week's worth to each week; the rest, the weeks they first aired (_weeks)."""
    strips = strips_of(key)
    out = {}
    for name, x in S.items():
        if name in strips:
            days, eps = [DAYS.index(d) for d in strips[name]], x['eps']
            out[name] = [[(d, i, e) for d, (i, e) in zip(days, eps[w * len(days):(w + 1) * len(days)], strict=False)] for w in range(math.ceil(len(eps) / len(days)))]
        else:
            out[name] = _weeks(x['eps'])
    return out


def tonight(key, lib, k, S=None, runs=None):
    """Week k's episodes for a station's prime time, before they're placed: {weekday: [(series, item, line)]}, each
    series' next week of its run (or of its strip), in its order; {} outside the block weeks. S and runs, if given, are
    series(key, lib) and _runs(key, S), worked out once by a caller that asks about many weeks."""
    if key not in CFG.get('prime', {}) or not on(k):
        return {}
    S = S if S is not None else series(key, lib)
    runs = runs if runs is not None else _runs(key, S)
    j = k - date_week(START)
    out = {d: [] for d in range(7)}
    for name, weeks in runs.items():
        w = _turn(len(weeks), j) if weeks else None
        if w is not None:
            for d, i, e in weeks[w]:
                out[d].append((name, i, e))
    return out


def nights(key, lib, k, pb0):
    """Week k's prime time on a station: [{'a': start, 'e': end, 'x': how late it may run (seconds into the week),
    'p': [{'i': item, 'n': series as the card shows it, 'e': line, 'at': a fixed mark}], in order]}, a window a night."""
    wins = CFG.get('prime', {}).get(key)
    due = tonight(key, lib, k)
    if not wins or not due:
        return []
    S = series(key, lib)
    keep = slot_only(key, S)
    fixed = CFG.get('fixed', {}).get(key, {})
    named = {n for w in wins for n in w.get('series', [])}
    out = []
    for d in range(7):
        for w in wins:
            mine = [z for z in due[d] if z[0] in w['series']] if 'series' in w else [z for z in due[d] if z[0] not in named]
            if not mine:
                continue
            a, e = _span(k, d, w['from'], w['to'])
            x = max(e, _span(k, d, w['from'], w['over'])[1])
            items = []
            for name, i, line in mine:
                f = fixed.get(name)
                mark = at(k, d, f[1]) if f and DAYS[d] in f[0] and a <= at(k, d, f[1]) < x else None
                items.append({'name': name, 'show': S[name]['show'], 'i': i, 'e': line, 'd': length(i, line), 'at': mark, 'run': len(S[name]['eps'])})
            # fixed first, then by length of run, longest first (a series' own episodes keep their order)
            items.sort(key=lambda it: (it['at'] is None, -it['run'], it['name']))
            items = _fit(items, a, x, pb0, keep)
            out.append({'a': a, 'e': e, 'x': x, 'p': [{'i': it['i'], 'n': it['show'], 'e': it['e'], **({'at': it['at']} if it['at'] is not None else {})} for it in items]})
    return out


def _marathon_hours(run):
    return next((h for n, h in CFG['marathon']['hours'] if run >= n), 0)


def marathons(key, lib, k, pb0):
    """Week k's weekend marathons on a station, as nights: a window each, its series' next episodes, in order, from
    where its last marathon ended, as many as fit in its hours. An episode playing in prime time that week is left out
    (the marathon goes on with the next), so nothing plays twice in a week. Worked out week by week from the first
    block week, since what each left out moves where the next starts."""
    if key not in CFG.get('prime', {}) or not on(k):
        return []
    S = series(key, lib)
    keep = slot_only(key, S)
    cycle = sorted((n for n, x in S.items() if n not in keep and _marathon_hours(len(x['eps']))), key=lambda n: (-len(S[n]['eps']), n))
    if not cycle:
        return []
    m = CFG['marathon']
    k0, runs = date_week(START), _runs(key, S)
    nxt = {n: len(S[n]['eps']) // 2 for n in cycle}  # the first from halfway through the run, well clear of prime time
    out = []
    for kk in range(k0, k + 1):
        due = {(i, e) for v in tonight(key, lib, kk, S, runs).values() for _n, i, e in v}
        for slot, day in enumerate(m['days']):
            name = cycle[(len(m['days']) * (kk - k0) + slot) % len(cycle)]
            eps, hours = S[name]['eps'], _marathon_hours(len(S[name]['eps']))
            pos = [q for q in ((nxt[name] + r) % len(eps) for r in range(len(eps))) if eps[q] not in due]
            take = pos[:_fits([eps[q] for q in pos], 0, hours, pb0)]
            if take:
                nxt[name] = (take[-1] + 1) % len(eps)
            if kk == k:
                a = at(k, DAYS.index(day), m['from'])
                out.append({'a': a, 'e': a + hours * HOUR, 'x': a + hours * HOUR, 'p': [{'i': eps[q][0], 'n': S[name]['show'], 'e': eps[q][1]} for q in take]})
    return out


def _fits(eps, start, hours, pb0):
    """How many of a series' episodes from `start` fit, one after another on the clock, in a marathon of `hours`."""
    t, n, end = 0, 0, hours * HOUR
    while n < len(eps):
        i, line = eps[(start + n) % len(eps)]
        d = length(i, line)
        pb = break_for(d, pb0)
        B = math.ceil(t / 60) * 60
        while not can_start(d, B, pb):
            B += 60
        if B + pb + d > end:
            break
        t = B + pb + d
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--week', default=START, help='the Monday of a schedule week (default: the first block week)')
    ap.add_argument('--station', help='one station (default: every old-time radio station)')
    a = ap.parse_args()
    k = date_week(a.week)
    pb0 = ndlib.break_for(k) or ID
    for key in [a.station] if a.station else ndlib.OTR:
        lib = json.loads((ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8'))
        print(f'== {key}, week of {a.week}')
        for w in nights(key, lib, k, pb0) + marathons(key, lib, k, pb0):
            day = datetime.datetime.fromtimestamp(week_start(k).timestamp() + w['a'], EASTERN)
            print(f"  {day:%a %H:%M}, until {datetime.datetime.fromtimestamp(week_start(k).timestamp() + w['e'], EASTERN):%H:%M}: "
                  + '; '.join(f"{p['n']} ({p['e'].split('|')[3] or 'undated'}){' at ' + format(datetime.datetime.fromtimestamp(week_start(k).timestamp() + p['at'], EASTERN), '%H:%M') if 'at' in p else ''}" for p in w['p']))


if __name__ == '__main__':
    sys.exit(main())
