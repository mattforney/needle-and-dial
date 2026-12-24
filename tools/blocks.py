# SPDX-License-Identifier: MPL-2.0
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
            x = min(max(e, _span(k, d, w['from'], w['over'])[1]), int((week_start(k + 1) - week_start(k)).total_seconds()))  # a night ends with its week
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


# ---- Story Hour: genre hours and the author of the week ----------------------------------------------------------------
# Matt's calls of 6 Dec 2026 (the program-blocks plan): each window of the evening holds one genre, by the collection a
# story comes in (its 'g' in catalog/storytime.json: children's, science fiction, ghost and horror, mystery and
# detective), and Sunday at 9 PM an hour of one writer, a different one each week. The rest of the day is the general
# short stories and poems, the crate as before (ndlib.story_crate). Each genre's stories stand in a queue, the crate's
# order (show_key) to begin with, round and round: a window takes, of the queue's next twelve, the one that leaves the
# least air (_fill), a story read in parts whole, each part at a time the schedule gives the engine (Story Hour's clock).
# The air between is the rotation's, its poems mostly.
SH = CFG.get('story', {})
STORY_CLOCK = 60 * next((s.get('clock', 1) for s in json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))['stations'] if s['key'] == 'storytime'), 1)
NOT_WRITERS = {'Various', 'Anonymous', 'Unknown'}


@lru_cache(maxsize=4)
def _stories(blob):
    """Story Hour's stories in the crate's order: [{'key', 'g', 'a', 'd', 'i', 'rows', 'ls'}], ls each part's length on
    the air (length: as the engine trims it), d the story's."""
    lib = json.loads(blob)
    out = []
    for ci, rows in sorted(ndlib.story_units(lib), key=lambda u: ndlib.show_key(lib['s'][u[0]]['i'], u[1][0])):
        c = lib['s'][ci]
        ls = tuple(length(c['i'], r) for r in rows)
        out.append({'key': f"{c['i']}/{rows[0].split('|')[0]}", 'g': c.get('g'), 'a': rows[0].split('|')[3].strip(),
                    'd': sum(ls), 'i': c['i'], 'rows': tuple(rows), 'ls': ls})
    return tuple(out)


def stories(lib):
    return _stories(json.dumps({'s': lib['s'], 'p': lib.get('p', [])}, sort_keys=True))


def story_windows(k):
    """Week k's Story Hour windows: [(start, end, latest end, genre)], in seconds into the week, in time order; a
    window that runs past the week's end stops there."""
    if not SH or not on(k):
        return []
    length = (week_start(k + 1) - week_start(k)).total_seconds()
    out = []
    for d in range(7):
        for h in SH['hours']:
            if DAYS[d] not in h.get('days', DAYS):
                continue
            a, e = _span(k, d, h['from'], h['to'])
            x = _span(k, d, h['from'], h['over'])[1] if 'over' in h else e
            if a < length:
                out.append((a, min(e, length), min(x, length), h['genre']))
    return sorted(out)


def writers(lib):
    """The author of the week's round: each writer with SH['authors'] stories or more, by hours on hand, most first."""
    n, hours = {}, {}
    for u in stories(lib):
        if u['a'] and u['a'] not in NOT_WRITERS:
            n[u['a']] = n.get(u['a'], 0) + 1
            hours[u['a']] = hours.get(u['a'], 0) + u['d']
    return sorted((a for a in n if n[a] >= SH.get('authors', 15)), key=lambda a: (-hours[a], a))


@lru_cache(maxsize=8)
def _fitting(blob, genre, k, pb):
    """The stories that fit their genre's roomiest window of week k on their own, by _fill's rules: one that never would
    plays in the rest of the day instead."""
    wins = [(a, e, x) for a, e, x, g in story_windows(k) if g == genre]
    if not wins:
        return frozenset()
    a, e, x = max(wins, key=lambda w: (w[2] - w[0], -w[0]))
    least = poem_least(json.loads(blob))
    return frozenset(u['key'] for u in _stories(blob) if (u['g'] == genre or genre == 'author') and _fill([u], [0], a, e, x, pb, least=least))


def story_break(k):
    """The station break before a story in week k's snapshot (ndlib.break_for), as the engine has it."""
    return ndlib.break_for(k) or ID


def fitting(lib, genre, k):
    """The keys of the stories that fit a genre's windows in week k (for 'author', any story that fits the author hour)."""
    return _fitting(json.dumps({'s': lib['s'], 'p': lib.get('p', [])}, sort_keys=True), genre, k, story_break(k))


LOOK, PASS = 12, 60  # how far on a window looks for its next story, and what each pick it waits through is worth (s)


def _piece(t, d, pb, least):
    """Where a piece d seconds long has its break, the window taken to t, by the engine's rules (canStart,
    nightTargets): on Story Hour's clock (five-minute marks), one over an hour's length on the hour, one under it
    ending by the next top of the hour, and not where it leaves a gap after t no poem fills (over a minute and under
    least, the station's shortest poems)."""
    B = math.ceil(t / STORY_CLOCK) * STORY_CLOCK
    while 60 < B - t < least or (B % HOUR if d > HOUR - pb else B + pb + d > (B // HOUR + 1) * HOUR):
        B += STORY_CLOCK
    return B


def _parts_at(ls, t, pb, least):
    """The breaks of a story's parts (ls, their lengths), back to back from t, and where it ends."""
    out = []
    for d in ls:
        out.append(_piece(t, d, pb, least))
        t = out[-1] + pb + d
    return out, t


@lru_cache(maxsize=None)
def _own_air(ls, pb, least):
    """The least air a story leaves between its own parts, wherever in the hour it starts (one in parts may have to
    wait for the top of the hour between them): air it leaves wherever it plays, so no reason to pass it over."""
    best = math.inf
    for m in range(0, HOUR, STORY_CLOCK):
        at, end = _parts_at(ls, 10 * HOUR + m, pb, least)
        best = min(best, end - at[0] - sum(pb + d for d in ls))
    return best


def _fill(units, queue, a, e, x, pb, skip=(), least=0, waits=None):
    """The stories a window [a, e) takes from a queue (indices into units, the one played longest ago first), each with its
    parts' breaks: [(index, [break, ...])]. Of the queue's first LOOK, the one that leaves the least air (the time the
    rotation fills: a story under an hour can't run through the top of one, so one may have to wait for it), beyond
    what its own parts leave wherever it plays (_own_air), less PASS for each pick it has waited through among the
    first LOOK (waits, kept from window to window: so none waits for ever, as the engine's rotation does with programs
    passed over); its first part starts before the window's end, and it ends by x. A story played goes to the back of
    the queue, so none plays again before all but LOOK - 1 of the rest have."""
    t, took, waits = a, [], {} if waits is None else waits
    while t < e:
        best = None
        for idx in queue[:LOOK]:
            u = units[idx]
            if u['key'] in skip:
                continue
            at, end = _parts_at(u['ls'], t, pb, least)
            if at[0] >= e or end > x:
                continue
            cost = end - t - sum(pb + d for d in u['ls']) - _own_air(u['ls'], pb, least) - PASS * waits.get(idx, 0)
            if best is None or cost < best[0]:
                best = (cost, idx, at, end)
        if best is None:
            break
        _, idx, at, t = best
        took.append((idx, at))
        _played(queue, idx, waits)
    return took


def _played(queue, idx, waits):
    """A story played: each of the queue's first LOOK it went before has waited a pick more; it goes to the back."""
    for n in queue[:LOOK]:
        if n != idx:
            waits[n] = waits.get(n, 0) + 1
    waits.pop(idx, None)
    queue.remove(idx)
    queue.append(idx)  # round and round


def poem_least(lib):
    """The shortest gap Story Hour's poems can count on filling, as the engine works it out (nightTargets): the
    20th-percentile poem's length on the air, its load gap included (applyLevels, applyGap)."""
    ds = sorted(length(c['i'], e) + ndlib.GAP for c in lib.get('p', []) for e in c['e'])
    return ds[len(ds) // 5] if ds else math.inf


@lru_cache(maxsize=1)
def _holiday():
    p = ROOT / 'catalog' / 'holiday.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def blocks_week(k):
    """Whether week k has program blocks (ndlib.head_catalog): from START on, in a week without Christmas or New
    Year's programs."""
    return on(k) and not (_holiday() and ndlib.holiday_in(_holiday(), k, countdown=False))


def story_nights(lib, k, past=None):
    """Week k's genre hours and author hour on Story Hour, as nights: [{'a', 'e', 'x', 'g', 'p': [{'i', 'n', 'e', 's'}]}],
    a story read in parts as its parts in order, each part with the time of its break (s, seconds into the week: the
    engine plays it there). Each genre's queue, and the author round, stand where the weeks before left them: a week
    with a snapshot (past: {week: its Story Hour nights}, ndlib.story_past) as it aired, one without as worked out the
    same way, from the first block week on (one without blocks plays none). A story the author hour plays isn't in that
    week's genre hours."""
    wins = story_windows(k)
    if not wins:
        return []
    k0, rnd, least, pb0, past = date_week(START), writers(lib), poem_least(lib), story_break(k), past or {}
    ok = {g: fitting(lib, g, k0) for g in {h['genre'] for h in SH['hours']}}
    units = stories(lib)
    row = {(u['i'], r.split('|')[0]): n for n, u in enumerate(units) for r in u['rows']}
    queues = {g: [n for n, u in enumerate(units) if u['g'] == g and u['key'] in ok[g]] for g in ok if g != 'author'}
    mine = {a: [n for n, u in enumerate(units) if u['a'] == a and u['key'] in ok.get('author', ())] for a in rnd}
    waits = {name: {} for name in [*queues, *mine]}  # each queue's picks waited through (_fill)

    def elsewhere(n, in_author_hour):
        """A story played in one of its queues goes to the back of its other (its genre's, its writer's) too, so the
        author hour doesn't play a story its genre's hours just did, nor they one it did."""
        name = units[n]['g'] if in_author_hour else units[n]['a']
        q = queues.get(name) if in_author_hour else mine.get(name)
        if q is not None and n in q:
            q.remove(n)
            q.append(n)
            waits[name].pop(n, None)

    out, last = [], None  # last: the writer of the last author hour
    for kk in range(k0, k + 1):
        if kk < k and kk in past:  # as it aired, the author hour first (as worked out below)
            for nt in sorted(past[kk], key=lambda x: (x['g'] != 'author', x['a'])):
                aired = []
                for p in nt['p']:
                    n = row.get((p['i'], p['e'].split('|')[0]))
                    if n is not None and n not in aired:
                        aired.append(n)
                for n in aired:
                    name = units[n]['a'] if nt['g'] == 'author' else nt['g']
                    q = mine.get(name) if nt['g'] == 'author' else queues.get(name)
                    if q is not None and n in q:
                        _played(q, n, waits[name])
                    elsewhere(n, nt['g'] == 'author')
                if nt['g'] == 'author' and nt['p']:
                    last = nt['p'][0]['n']
            continue
        if kk < k and not blocks_week(kk):
            continue
        ws = story_windows(kk)
        author = (rnd[(rnd.index(last) + 1) % len(rnd)] if last in rnd else rnd[(kk - k0) % len(rnd)]) if rnd else None
        took = {n: _fill(units, mine[author], a, e, x, pb0, least=least, waits=waits[author]) for n, (a, e, x, g) in enumerate(ws) if g == 'author' and author}
        if any(took.values()):
            last = author
        for i, _ in (y for t in took.values() for y in t):
            elsewhere(i, True)
        played = {units[i]['key'] for t in took.values() for i, _ in t}
        for n, (a, e, x, g) in enumerate(ws):
            if g != 'author':
                took[n] = _fill(units, queues[g], a, e, x, pb0, played, least, waits[g])
                for i, _ in took[n]:
                    elsewhere(i, False)
        if kk == k:
            for n, (a, e, x, g) in enumerate(ws):
                if took.get(n):
                    out.append({'a': a, 'e': e, 'x': x, 'g': g, 'p': [{'i': units[i]['i'], 'n': units[i]['a'], 'e': r, 's': B}
                                                                    for i, at in took[n] for r, B in zip(units[i]['rows'], at, strict=True)]})
    return out


NEAR = 2  # weeks either side of a writer's author hour in which the rest of the day plays none of their stories


def sacred_hours(k):
    """The Gramophone's Sunday-morning hour of sacred records in week k (schedule.blocks.sacred, Matt's call of 6 Dec
    2026): [(start, end)], seconds into the week, Eastern time; none before the first block week."""
    S = CFG.get('sacred')
    if not S or not on(k):
        return []
    return [_span(k, d, S['from'], S['to']) for d in range(7) if DAYS[d] in S.get('days', DAYS)]


def story_lib(lib, k, sn):
    """Story Hour's library for week k's crate, the rest of the day's: without the stories the genre hours play (any
    story of a genre that fits its windows), the author hour's (sn: story_nights' for the week), or any story of the
    writers of the author hours NEAR weeks either side, so the rest of the day doesn't play a story of theirs just
    before or after their hour (the round goes in writers' order, one a week)."""
    if not story_windows(k):
        return lib
    k0, gone = date_week(START), {p['i'] + '/' + p['e'].split('|')[0] for nt in sn for p in nt['p']}
    rnd, author = writers(lib), next((nt['p'][0]['n'] for nt in sn if nt['g'] == 'author' and nt['p']), None)
    near = {rnd[(rnd.index(author) + d) % len(rnd)] for d in range(-NEAR, NEAR + 1)} if author in rnd else set()
    fit = {g: fitting(lib, g, k0) for g in {u['g'] for u in stories(lib)} if g}
    for u in stories(lib):
        if (u['g'] and u['key'] in fit[u['g']]) or u['a'] in near:
            gone.add(u['key'])
    drop = set()
    for u in stories(lib):
        if u['key'] in gone:
            drop.update((u['i'], r.split('|')[0]) for r in u['rows'])
    return dict(lib, s=[dict(c, e=[e for e in c['e'] if (c['i'], e.split('|')[0]) not in drop]) for c in lib['s']])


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
