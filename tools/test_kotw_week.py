#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""KOTW's week, 840's daytimer's: the planner (tools/kotw_week.py), its shows' episodes (kotw_shows.py), the hour laid
out (kotw_layout.py) and where a recording may stop (kotw_points.py).

  - Ottumwa's sunrise and sunset are the engine's to the minute, every day of two years.
  - Laid out on some hundred hours of made-up shows: every stretch plays once and in order; none sounds over a top of the
    hour, or before the news there is over; each of KOTW's newscasts has its break; no break is shorter than the liner;
    and the last ends in time. A tape that keeps its own clock is never ahead of it.
  - Over a year, each day's blocks follow one another from the sign-on to the sign-off, each show in them is one the
    survey found, and a game is in its season.
  - The weekly chain drafts a week of KOTW's only from its first on, and where neither the catalog nor a snapshot has it;
    what nobody has measured of it goes to the survey in groups a job takes at once (research/kotw/unmeasured.py).
  - Eight weeks in a row play no episode twice, a holiday's morning show only on that holiday, and never two weeks running a
    show as long to the second as the last (often the same one, posted again).
  - A show stops at its own breaks and nowhere else, one of records at a silence between two songs too. A break is found
    where the evidence for it is, or is where someone who read the words set it, to the hundredth of a second; a show
    posted without its breaks has none cut, only asked about. A tape's clock is what most of the times its hosts give
    agree on.
  - The catalog has the bytes of every stretch cut out of a recording that's marked, by which the page loads it.
  - Every town and year the shows from other towns can be introduced by has its line in the announcer's scripts, each line
    there is some show's, and the recordings approved so far fit the break before a show.
  - Three whole weeks drafted, what isn't measured on made-up points, pass the drafter's own checks and play through the
    engine as they were laid out (tools/test_kotw_air.js): the winter's shortest days, the week the clocks change in, and
    one whose sunrise is about the top of the hour and whose ball games run up to the sunset.
  - Every week in catalog/kotw.json does too, on recordings that are measured, with nothing in them still to read.

  python3 tools/test_kotw_week.py
"""
import base64
import collections
import datetime as dt
import json
import math
import multiprocessing
import os
import random
import re
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kotw_layout as LY  # noqa: E402
import kotw_points as KP  # noqa: E402
import kotw_shows as KS  # noqa: E402
import kotw_week as KW  # noqa: E402
import measure_list as ML  # noqa: E402
import mp3_marks as MM  # noqa: E402
import ndlib  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'research', 'kotw'))
import draw  # noqa: E402
import listen  # noqa: E402
import unmeasured  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'tools', 'voices'))
import package as VP  # noqa: E402

fails = []


def check(ok, what):
    if not ok:
        fails.append(what)
        print('FAIL', what)


# ---- The sun: the week's drafter and the engine agree on when KOTW is on the air
first, days = dt.date(2026, 12, 1), 730
js = subprocess.run(['node', '-e', f"const {{ daytimerDay, DAY }} = require('./src/engine.js'); const d0 = Date.UTC({first.year}, {first.month - 1}, {first.day}) / 1000 / DAY;"
                     f"console.log(JSON.stringify(Array.from({{ length: {days} }}, (_, i) => daytimerDay(d0 + i))))"], cwd=ROOT, capture_output=True, text=True, check=True)
for i, (on, off) in enumerate(json.loads(js.stdout)):
    mine = [int(t.timestamp()) for t in ndlib.daytimer_day(first + dt.timedelta(days=i))]
    check(mine == [on, off], f'{first + dt.timedelta(days=i)}: KOTW on the air {mine}, the engine says {[on, off]}')

# ---- The layout
rng = random.Random(840)


def made_up(name, secs, own=0, keep=0.85, songs=0):
    """A made-up show's atoms: `own` breaks of its own, cut out, but one in four that whoever posted it had cut already; and
    in one of records, a silence between two songs about every so many seconds (songs), one in four of them after a song
    its host comes back from, where it can only be left."""
    out, u, gone, breaks = [], 0.0, 0.0, sorted(secs * (n + rng.uniform(0.6, 1.4)) / (own + 1) for n in range(own))
    for end in [*breaks, secs]:
        places, t = [], u
        while songs and (t := t + songs * rng.uniform(0.5, 1.6)) < end - 30:
            places.append((t, rng.choice((1.0, 1.0, 1.0, math.inf)), False))
        for e, q, hard in [*places, (end, 0, end == secs or rng.random() > 0.25)]:
            out.append({'x': (name, 0), 'a': round(u + gone, 1), 'b': round(e + gone, 1), 'q': q, 'last': q == math.inf, 'hard': hard, 'keep': 5})
            u = e
        gone += secs * (1 - keep) / own if hard and end < secs else 0
    return out


def goes_on(atoms, at, i):
    """Whether an hour of records whose last stretch ended before atom `at` may go on from atom i: from there; from a show
    after it, the rest of this one left or whole ones passed over; or, where this one was left at a song its host comes back
    talking of, from one of its next three places after that, with some minutes of it to go."""
    if i == at or atoms[i]['x'] != atoms[i - 1]['x']:
        return i == at or i > at and (not at or atoms[at - 1]['last'] or atoms[at]['x'] != atoms[at - 1]['x'])
    places = [k for k in range(at + 1, i + 1) if not atoms[k - 1]['last']]
    left = sum(x['b'] - x['a'] for x in atoms[i:] if x['x'] == atoms[i]['x'])
    return i > at > 0 and atoms[at - 1]['last'] and atoms[i]['x'] == atoms[at - 1]['x'] and len(places) <= 3 and left >= LY.REST


def held(name, atoms, lines, marks, t0, end, whole=True, used=None):
    """A layout's lines against the rules every one keeps."""
    over, at, gaps = None, 0, []
    for i, q, t in lines:
        check(i == at if whole else goes_on(atoms, at, i), f'{name}: atom {i} plays where {at} is next')
        check(i == 0 or not atoms[i - 1]['last'], f'{name}: a show comes back at atom {i}, which its host talks into the middle of')
        stop = t + math.ceil(atoms[q - 1]['b'] - atoms[i]['a'])
        check(t >= (t0 if over is None else over + LY.JOIN), f'{name}: a stretch at {t}, {t - (over or t0)} s after the one before')
        check(stop <= end + 1, f'{name}: sounds to {stop}, the block ends at {end}')
        for m in marks:
            check(m.news or not (t < m.t + m.hold and stop > m.t - 1), f'{name}: {t} to {stop} sounds over the hour at {m.t}')
        gaps.append((over or t0, t))
        over, at = stop, q
    for m in marks:
        check(not m.news or any(u <= m.t + LY.LATE + 1 and max(u, m.t) + LY.NEWS <= v for u, v in [*gaps, (over, end)]), f'{name}: no break for the news at {m.t}')
    check(at == (len(atoms) if whole else used) or (not whole and atoms[at - 1]['last']), f'{name}: {at} of {len(atoms)} atoms played')


laid = 0
for n in range(60):  # an hour's shows, or two hours', with the noon newscast in some
    hours, noon = rng.choice((1, 1, 2)), n % 3 == 0
    marks = [LY.Mark(3600, LY.TOP)] if hours == 2 else []
    marks = [LY.Mark(900, LY.NEWS, True), *marks] if noon else marks
    room, atoms = hours * 3600 - hours * LY.TOP - (LY.NEWS if noon else 0) - hours * 420, []
    while room > 240:
        secs = min(room, rng.uniform(200, 3000))
        atoms += made_up(f'show {len(atoms)}', secs, own=int(secs // 500))
        room -= secs * 1.04 + 20
    got = LY.lay(atoms, LY.TOP, marks, hours * 3600 - LY.TAIL)
    if got:
        laid += 1
        held(f'layout {n}', atoms, got[1], marks, LY.TOP, hours * 3600 - LY.TAIL)
check(laid >= 50, f"{laid} of 60 made-up hours could be laid out")
for n in range(15):  # an afternoon of records, stopped by the sunset
    atoms = [x for k in range(4) for x in made_up(f'records {k}', 3500, songs=190)]
    marks, end = [LY.Mark(3600, LY.TOP), LY.Mark(7200, LY.TOP_NEWS)], rng.randrange(9000, 10800)
    got = LY.lay(atoms, LY.TOP, marks, end, whole=False, music=True)
    check(got, f'records {n}: nothing laid out')
    if got:
        held(f'records {n}', atoms, got[1], marks, LY.TOP, end, whole=False, used=got[2])
        air = sum(atoms[q - 1]['b'] - atoms[i]['a'] for i, q, _ in got[1])
        check(air > 0.72 * (end - LY.TOP * 2 - LY.TOP_NEWS), f'records {n}: {air:.0f} s of records in {end}')
show = lambda name, *ends: [{'x': (name, 0), 'a': a, 'b': b, 'q': q, 'last': q == math.inf, 'hard': b == ends[-1][0], 'keep': 5} for a, (b, q) in zip((0, *(b for b, _ in ends)), ends, strict=False)]  # noqa: E731
hour = lambda *shows: [(i, q) for i, q, _ in LY.lay([x for y in shows for x in y], LY.TOP, [], 3600 - LY.TAIL, music=True)[1]]  # noqa: E731
got = hour(show('too long', (4000, 0)), show('fits', (1500, 1), (3000, 0)))
check(got[0][0] == 1 and got[-1][1] == 3, f'an hour of records whose first show is longer than it, with no place to stop: {got}')
got = hour(show('fades', (1000, math.inf), (1200, math.inf), (2400, 1), (4000, 0)))
check(got in ([(0, 1), (3, 4)], [(0, 2), (3, 4)]), f"a show left at a song's end, whose next silence between two songs is at 2400 s: {got}")
got = hour(show('fades', (1000, math.inf), (3400, 1), (3600, 0)), show('next', (1700, 0)))
check(got == [(0, 1), (3, 4)], f'a show left with 200 s of it after its next place to stop, and another after it: {got}')
got = hour(show('unbroken', (2900, 0)))
check(got == [(0, 1)], f'48 minutes of records with no place to stop, and nothing else for the hour: {got}')
for n in range(25):  # a morning show near its own clock, from 6:15
    atoms, zero = made_up('morning', 9000, own=14, keep=0.75), 900
    marks = sorted([LY.Mark(h * 3600, LY.TOP) for h in (1, 2)] + [LY.Mark(h * 3600 + 2700, LY.NEWS, True) for h in (0, 1, 2)], key=lambda m: m.t)
    lines, _ = LY.live(atoms, lambda x, zero=zero: zero + x['a'], marks, 1500, 10800 - LY.TAIL)
    plays = sum(LY.secs(x) for i, q, _ in lines for x in atoms[i:q])
    check(plays > 4500, f'morning {n}: {plays:.0f} seconds of a two-and-a-half-hour show')
    over, ends = None, {z for _, z in LY.segments(atoms)}
    for i, q, t in lines:
        own = zero + atoms[i]['a']
        check(-190 <= t - own <= 610, f'morning {n}: atom {i} at {t}, {t - own:.0f} s off its own time')
        check((i == 0 or i in ends) and q in ends, f'morning {n}: plays from atom {i} to {q}, not from one break to another')
        check(over is None or t >= over + LY.JOIN, f'morning {n}: a stretch at {t}, {t - (over or 0)} s after the one before')
        over = t + math.ceil(atoms[q - 1]['b'] - atoms[i]['a'])
        for m in marks:
            check(m.news or not (t < m.t + m.hold and over > m.t - 1), f'morning {n}: {t} to {over} sounds over the hour at {m.t}')
tape = lambda *ends: [{'x': ('tape', 0), 'a': a, 'b': b, 'q': q, 'last': False, 'hard': q == 0, 'keep': 5} for a, b, q in ends]  # noqa: E731
brief = tape((0, 40, 0.5), (40, 700, 3), (700, 1400, 3), (1400, 2100, 3), (2100, 3000, 0))
check(all(q - i > 1 for i, q, _ in LY.lay(brief, LY.TOP, [], 3600 - LY.TAIL)[1] if i == 0), 'an hour with a break 40 seconds into its show')
one = LY.live(tape((0, 1700, 0), (2000, 3300, 0), (4000, 6000, 0)), lambda x: x['a'], [LY.Mark(3600, LY.TOP)], 0, 7200 - LY.TAIL)[0]
check([(i, q) for i, q, _ in one] == [(0, 1), (1, 2), (2, 3)] and all(abs(t - u) <= 120 for (*_, t), u in zip(one, (0, 2000, 4000), strict=True)), f'a tape that fits its own clock: {one}')
long = LY.live(tape((0, 1700, 0), (1900, 4500, 0), (4700, 6000, 0)), lambda x: x['a'], [LY.Mark(3600, LY.TOP)], 0, 7200 - LY.TAIL)[0]
check([(i, q) for i, q, _ in long] == [(0, 1), (2, 3)], f'a tape with a stretch on over the top of the hour, which is left out, not cut into: {long}')
due = LY.live(tape((0, 1000, 0), (1200, 2650, 0), (2850, 3500, 0)), lambda x: x['a'], [LY.Mark(2700, LY.NEWS, True)], 0, 3600 - LY.TAIL)[0]
check(all(not (t < 2700 + LY.NEWS and t + 650 > 2700 + LY.LATE) for *_, t in due) and len(due) == 3 and due[2][2] >= 2700 + LY.NEWS, f"a tape whose break at 2650 s has the station's news at 2700: {due}")
split = [{'x': ('one', 0), 'ep': 1, 'a': a, 'b': b, 'q': 0, 'last': False, 'hard': True, 'keep': 5} for a, b in ((0, 300), (400, 1100), (1200, 1700))]
at = [t for *_, t in LY.lay(split, LY.TOP, [LY.Mark(2700, LY.NEWS, True)], 3600 - LY.TAIL, loose=True)[1]]
check(max(b - a - 300 for a, b in zip(at, at[1:], strict=False)) < 700, f'a show with a break of many minutes in its middle, for the news: it sounds at {at}')

# ---- The planner
day = dt.date(2027, 1, 1)
while day.year == 2027:
    on, off = KW.sun(day)
    bs = KW.blocks(day, on, off)
    check(bs[0][0] <= on and bs[-1][1] >= off, f'{day}: blocks from {bs[0][0]} to {bs[-1][1]} minutes, on the air {on} to {off}')
    for (_, e, *_), (a, *_) in zip(bs, bs[1:], strict=False):
        check(a <= e, f'{day}: nothing from {e} to {a} minutes after midnight')
    for a, e, how, shows in bs:
        check(how in ('hour', 'music', 'live', 'game') and a < e, f'{day}: a block {how} from {a} to {e}')
        for want in shows:
            for key in want if isinstance(want, tuple) else (want,):
                check(key in KS.SHOWS, f'{day}: no show {key}')
                check(bool(KS.SHOWS.get(key, {}).get('nn')) == (how == 'game' and want == shows[0]), f'{day}: {key} in a block {how}')
    day += dt.timedelta(days=1)
surveys, air = {}, None
for key in KS.SHOWS:
    check(len(KS.episodes(key, surveys)) > 0, f'{key}: the survey has no episode')
air, seen, titles, long = KW.Airing(surveys, KW.read_points()), {}, KW.names(surveys), {}
for k in range(8):
    monday = (dt.date(2026, 12, 21) + dt.timedelta(days=7 * k)).isoformat()
    for day, _, got in KW.plan(monday, air):
        for key, ep, _ in got:
            first = ep['p'][0][:2]
            check(first not in seen, f'{day}: {key} {first} again, aired {seen.get(first)}')
            seen[first] = day
            if key == 'gmc' and (int(ep['dt'][5:7]), int(ep['dt'][8:])) in KW.HOLIDAYS:
                check(ep['dt'][5:] == f'{day:%m-%d}', f"{day}: the morning show is {ep['dt']}'s")
            if KS.SHOWS[key].get('today'):
                check(ep['dt'][5:] == f'{day:%m-%d}', f"{day}: {key} says it's {ep['dt'][5:]}")
            check(not ep['dt'] or not KW.within(KS.aired_on(ep['dt']), (12, 5), (12, 25)) or not KW.within(day, (12, 26), (2, 28)), f"{day}: {key} is from before Christmas, {ep['dt']}")
            if key in ('horses', 'danw', 'markw', 'tailgate', 'julia', 'garden'):  # once a week
                check(long.get(key) != round(ep['secs']), f"{day}: {key} {ep['dt']} is as long, to the second, as the week before's")
                long[key] = round(ep['secs'])
# KOTW's first week has its tapes of stations much like it, each once, before those blocks' own records or in place of their
# show; no other week has any
starts, tapes = ndlib.STARTS.pop('kotw', None), ('wsbs', 'krcs', 'partyline', 'auction')
for start in ('2027-01-11', '2027-01-18', None):  # one of either kind of week, by turns
    if start:
        ndlib.STARTS['kotw'] = start
    for monday in ('2027-01-11', '2027-01-18'):
        got = [key for _, _, eps in KW.plan(monday, KW.Airing(surveys, KW.read_points())) for key, _, _ in eps if key in tapes]
        check(sorted(got) == (sorted(tapes) if monday == start else ['krcs'] * ('krcs' in got)), f'the week of {monday}, KOTW starting {start}: its tapes are {got}')
    ndlib.STARTS.pop('kotw', None)
if starts:
    ndlib.STARTS['kotw'] = starts
# What the weekly chain leaves alone (--missing, --next): any week before KOTW's first or with none set, one the catalog or its
# snapshot has, and one before a week that's drafted; a snapshot from before KOTW was on doesn't count
starts = ndlib.STARTS.pop('kotw', None)
with tempfile.TemporaryDirectory() as folder:
    for monday, slots in (('2027-01-18', [{'a': 1}]), ('2027-01-25', [])):
        with open(os.path.join(folder, monday + '.json'), 'w', encoding='utf-8') as f:
            json.dump({'catalog': {'kotw': {'sl': slots}, 'wemp': {'sl': [{'a': 1}]}}}, f)
    why = lambda monday, *has: KW.settled(monday, {'weeks': dict.fromkeys(has, [])}, folder)  # noqa: E731
    check("isn't set" in (why('2027-01-11') or ''), f"with no first week: {why('2027-01-11')}")
    ndlib.STARTS['kotw'] = '2027-01-11'
    got = [why('2027-01-04'), why('2027-01-11', '2027-01-11'), why('2027-01-18'), why('2027-02-01', '2027-02-08'), why('2027-01-11'), why('2027-01-25', '2027-01-11')]
    check([bool(x) for x in got] == [True] * 4 + [False] * 2 and all(w in x for w, x in zip(('before', 'catalog has it', 'snapshot', '2027-02-08'), got, strict=False)), f'weeks the chain leaves alone: {got}')
del ndlib.STARTS['kotw']
if starts:
    ndlib.STARTS['kotw'] = starts
# What of a week is measured first (research/kotw/unmeasured.py): what's in no group, a station's together and five hours at most to
# a group; and the group again of one that was never measured, or was before each second's sound was
tape = lambda name, hours, **more: {'i': 'item', 'f': name, 'd': hours * 3600, **more}  # noqa: E731
plays = [{'name': 'one station', 'files': [tape('a', 3), tape('b', 1), tape('c', 4), tape('d', 6, **{'from': 0, 'to': 1800}), tape('old', 1)]}, {'name': 'another', 'files': [tape('e', 1), tape('early', 1)]}]
new, parts = unmeasured.grouped(plays, [{'files': [tape('old', 1)]}, {'files': [tape('early', 1)]}], {('item', 'old')})
check([(name, [x['f'] for x in xs]) for name, xs in new] == [('one station', ['a', 'b']), ('one station', ['c', 'd']), ('another', ['e'])] and parts == [2, 3, 4, 5], f'to measure: {new}, the parts {parts}')

spare = KW.Airing(surveys)  # an episode there turned out to be no room for goes back
one = spare.pick('pets', dt.date(2026, 12, 21))[1]
spare.aired('pets', one['p'], dt.date(2026, 12, 21))
two = spare.pick('pets', dt.date(2026, 12, 21))[1]
spare.dropped('pets', one['p'])
check(two is not one and spare.pick('pets', dt.date(2026, 12, 21))[1] is one, 'an episode its hour had no room for stays aired')
wolt = [bool(KW.Airing(surveys).pick('wolt', dt.date(*day))) for day in ((2026, 12, 23), (2027, 1, 20))]
check(wolt == [True, False], f"Country Earl's Christmas show can air on 23 December and 20 January: {wolt}")
# In a gap in December, June's pets for adoption can go, and June's Chamber of Commerce notes can't
class Only:
    def __init__(self, key):
        self.has = (key, {'dt': '2019-06-20', 'secs': 200, 'p': [(key, 'a file.mp3', 200)]})

    def pick(self, keys, _, ok, fill):
        return self.has if self.has[0] in keys and ok(self.has[1]) else None

    def known(self, _):
        return True

    def aired(self, *_):
        pass


filled = {k: bool(KW.Day(dt.date(2026, 12, 30), [], {}).feature(33600, 34800, 45, Only(k))) for k in ('pets', 'chamber')}
check(filled == {'pets': True, 'chamber': False}, f'a gap on 30 December filled from June: {filled}')
again = KW.Day(dt.date(2026, 12, 30), [], {})
again.rows = [(33000, 33200, [{'key': 'pets'}])]
check(not again.feature(33600, 33940, 45, Only('pets')) and again.feature(35100, 35440, 45, Only('pets')), 'pets for adoption twice in half an hour, or not even half an hour after')
check(again.feature(33600, 34800, 45, Only('pets')) and not again.feature(33600, 34800, 45, Only('chamber')), 'twenty minutes of nothing, when there are pets for adoption; or June\'s Chamber of Commerce notes in it')
often = KW.Day(dt.date(2026, 12, 30), [], {})
often.rows = [(t, t + 200, [{'key': 'pets'}]) for t in range(43200, 43200 + KW.MOST * 3600, 3600)]
check(not often.feature(33600, 33940, 45, Only('pets')) and often.feature(33600, 34800, 45, Only('pets')), f'pets for adoption more than {KW.MOST} times in a day, or minutes of nothing in their place')

for key, eps in ((k, KS.episodes(k, surveys)) for k in KS.SHOWS):
    for e in eps:
        said = KS.card(key, e['p'][0][1], titles.get(e['p'][0][0], ''))
        check(said and '|' not in said and len(said) < 160 and not re.search(r'\.mp3|_', said, re.I), f'{key} {e["dt"]}: its card says {said!r}')

# ---- The recognizer's words as sentences: one runs on from a segment to the next, unless someone pauses there
Word, Segment = collections.namedtuple('Word', 'start end word probability'), collections.namedtuple('Segment', 'words')
said, t = [], 10.0
for text, pause in (("We'll be right back. Right after this, it's Mr. Jones with", 0.1), ('the farm report. And he said that', 0.8), ('corn was up', 0)):
    words = [Word(t + 0.35 * k, t + 0.35 * k + 0.3, ' ' + w, 0.9) for k, w in enumerate(text.split())]
    said.append(Segment(words))
    t = words[-1].end + pause
got = [(text, over) for _, _, text, _, over in listen.sentences(said)]
check(got == [("We'll be right back.", True), ("Right after this, it's Mr. Jones with the farm report.", True), ('And he said that', False), ('corn was up', False)], f'sentences from words: {got}')

# ---- What's spelled out at an edge: a letter that lasts is one letter, two with nothing between them are two, | parts words
letters = {0: '<pad>', 4: '|', 5: 'E', 6: 'T', 10: 'I', 11: 'H', 12: 'S'}
got = [[round(a, 2), round(b, 2), w, round(p, 1)] for a, b, w, p in listen.spelled([0, 6, 6, 11, 0, 10, 12, 12, 0, 4, 4, 0, 6, 0, 5, 0, 5, 4], [0.9] * 10 + [0.4] + [0.8] * 7, letters)]
check(got == [[0.02, 0.16, 'THIS', 0.9], [0.24, 0.34, 'TEE', 0.8]], f'words from letters: {got}')

# ---- The pictures of the sound where a show stops: read from a round's logs with the words heard at the same second
with tempfile.TemporaryDirectory() as folder:
    log = os.path.join(folder, 'share.log')
    with open(log, 'w', encoding='utf-8') as f:
        f.write(f'2026-12-24T07:28:00.1234567Z ## Made Up, 2012-01-09 | item | A title | dir/tape.mp3 | 20:31\n2026-12-24T07:28:01.1234567Z [1:06.20 picture 2.00] {"0z" * 16 * 80}\n'
                '2026-12-24T07:28:02.1234567Z [1:06.20 stop] {"c": "in a jiff", "w": [[-50, -10, "<jiff>"]], "l": [20]}\n[a line of something else]\n')
    drawn, heard = draw.read([log])
at = ('item/dir/tape.mp3', 66.2)
check(list(drawn) == [at] and drawn[at][0] == 'Made Up, 2012-01-09' and len(drawn[at][1]) == 32 * 80 and drawn[at][2] == 2 and heard == {at: [[-50, -10, '<jiff>']]}, f'a picture from a log: {list(drawn)}, {heard}')
shown = draw.figure(at, *drawn[at], heard[at], 1)
sheet = base64.b64decode(re.search(r'base64,([^"]+)', shown)[1])
check(sheet.startswith(b'\x89PNG') and struct.unpack('>II', sheet[16:24]) == (40, 32) and 'left:25.00%;top:0px">&lt;jiff&gt;' in shown and 'dir/tape.mp3, 1:06.20' in shown, f'a picture drawn: {shown[:200]}')


# ---- The points: a break found where its words and its commercials are
def measured(say, secs, sh='mayor', **more):
    """A made-up recording as research/kotw/measure.py leaves it: talk all through, each sentence surely heard."""
    how = [[round(max(0.0, b[0] - a[1]), 1), 90, 0] for a, b in zip(say, [*say[1:], [secs]], strict=True)]
    return {'sh': sh, 'i': 'an-item', 'f': 'a file.mp3', 'secs': secs, 'say': say, 'how': how, 'rec': [], 'sil': [], **{k: [v] * (secs + 1) for k, v in (('lv', -20), ('lef', 40), ('mix', 0), ('key', 0))}, **more}


say, rec, t = [], [], 0.0
while t < 3300:  # an hour's talk, a break at 15 and 40 minutes: commercials that recur, a host who says so
    if any(a <= t < a + 180 for a in (900, 2400)):
        a = t
        say.append([t, t + 8, 20, 'a'])
        rec.append([a, a + 30, 7])
        t += 30
    else:
        say.append([t, t + 9.0, 25, 'b' if any(0 < a - t <= 10 for a in (900, 2400)) else 'r' if any(0 <= t - a - 180 < 10 for a in (900, 2400)) else ''])
        t += 10 if not any(0 < a - t <= 10 for a in (900, 2400)) else next(a for a in (900, 2400) if a > t) - t
x = measured(say, 3300, rec=rec)
got = KP.points(x, {'7': {'files': 5, 'times': 20}})
check(len(got['cut']) == 2 and all(abs(a - u) < 15 and abs(b - u - 180) < 15 for (a, b), u in zip(got['cut'], (900, 2400), strict=False)), f"two breaks at 900 and 2400 s, found {got['cut']}")
check(got['at'] == [], f"a talk show with breaks of its own can be stopped anywhere else: {got['at']}")
whole = KP.points(dict(x, sh='yourtown'), {'7': {'files': 5, 'times': 20}})
check(whole['cut'] == [] and [round(a) for a, _ in whole.get('ask', [])] == [round(a) for a, _ in got['cut']], f"a show posted without its breaks: cut at {whole['cut']}, to read at {whole.get('ask')}")
check('ask' not in KP.points(dict(x, sh='yourtown'), {'7': {'files': 5, 'times': 20}}, {'cut': []}), 'a recording someone has read is asked about again')
near = KP.points(x, {}, {'cut': [[898.4, 1081.5]]})['cut']  # by hand, a second or so out: at the sentence's end, and the next one's start
check(all(abs(u - v) <= 0.3 for u, v in zip(near[0], (899, 1080), strict=True)), f'a break set by hand at 898.4 to 1081.5 s goes to {near}')
read = KP.points(dict(x, sh='yourtown'), {'7': {'files': 5, 'times': 20}}, {'set': [[898.4, 1081.5], [1500.0, 1500.0]]})
check(read['cut'] == [[898.4, 1081.5], [1500.0, 1500.0]] and read.get('read') and 'ask' not in read, f'breaks set by the words around them are used as they are: {read}')

# Dead air: a tape that opens on nothing and runs on after its show, with a break wiped out of it. Not a soft song, only
# faint, nor a hole that cuts a song off in the middle, though in a talk show it's a break all the same
level = [-100] * 4 + [-20] * 294 + [-28, -44] + [-100] * 12 + [-20] * 88 + [-66] * 9 + [-20] * 191 + [-100] * 11 + [-20] * 189 + [-46] + [-100] * 100
wiped = [KP.points(measured([[5.0, 9.0, 12, '']], 901, sh, lv=level), {}, h)['cut'] for sh, h in (('bps', {'set': []}), ('bps', {'set': [[299.9, 312.0], [800.1, 901]]}), ('yourtown', {'set': [[700.0, 740.0]]}))]
check(wiped == [[[0, 3.9], [300.2, 311.9], [801.2, 901]], [[0, 3.9], [299.9, 312.0], [800.1, 901]], [[0, 3.9], [300.2, 311.9], [600.2, 610.9], [700.0, 740.0], [801.2, 901]]], f'dead air to 0:04, from 5:00 to 5:12 and from 13:21, and a hole at 10:00: {wiped}')

# "We'll be right back", and at once "welcome back": the show's own break, cut out by whoever posted it. Not where it's the
# show's opening, which says it will be right back again
own = {}
for name, marks in (('cut out', {400: 'b', 410: 'r'}), ('a promo', {400: 'b', 410: 'r', 420: 'b'}), ('none', {400: 'b'})):
    said = [[t, t + 9.2, 20, marks.get(t, '')] for t in range(0, 900, 10)]
    own[name] = KP.points(measured(said, 900, 'yourtown', sil=[[409.3, 409.9, -60]]), {})
check([own[k]['cut'] for k in own] == [[[409.6, 409.6]], [], []] and not any(x['at'] for x in own.values()), f"a show's own break, cut out at 409.6 s: {own}")
said = [[m * 60.0, m * 60 + 4.0, 9, '', (359 + m + (0 if m % 3 else 47)) % 720] for m in range(4, 200, 7)]  # a tape from 5:59:30, one time in three misheard
tape = dict(measured(said, 12507, 'standard'), f='12-27-09WDWS1400AMChampaignIllinois0559CST.MP3')
check(abs((KP.points(tape, {}).get('own') or 0) - (5 * 3600 + 59 * 60 + 30)) <= 30, f"a tape from 5:59:30 AM, found to start at {KP.points(tape, {}).get('own')} s")
check('own' not in KP.points(dict(tape, sh='wlng'), {}), "a tape that keeps no clock has a start of its own")

# Four songs, the host talking after the first: a record show stops at the silence between the second and the third, and can
# be left as the first ends, before the host talks of it; not where the host has brought the next one on, nor at a hush in the
# middle of a song, nor at a singer's pause
songs = measured([[60.0, 66.0, 7, ''], [200.0, 204.0, 14, ''], [204.6, 209.0, 15, ''], [209.8, 215.0, 16, ''], [260.0, 266.0, 8, '']], 600, 'bps',
                 sil=[[199.2, 199.9, -70], [215.2, 216.0, -70], [300.0, 300.5, -60], [400.0, 400.8, -80], [500.0, 500.9, -80]],
                 lef=[40 if 199 <= t <= 215 else 10 for t in range(601)], key=[120 if min(abs(t - 400), abs(t - 215), abs(t - 300)) < 3 else 110 if abs(t - 200) < 6 else 5 for t in range(601)])
songs['how'][0][1] = songs['how'][-1][1] = 45  # sung
at = KP.points(songs, {})['at']
check([k for _, k in at] == ['last', 'song'] and all(abs(t - u) <= 0.06 for (t, _), u in zip(at, (199.55, 400.4), strict=True)), f"a record show's places to stop: {at}")
# By hand, a break's edges go to the sentences they part, not to one that is all on their other side, nor to a sung line near them
tight = measured([[10.0, 20.0, 30, ''], [20.4, 21.2, 3, ''], [50.0, 51.5, 5, ''], [52.0, 60.0, 25, ''], [100.0, 110.0, 4, ''], [150.0, 160.0, 4, '']], 200)
tight['how'][4][1] = tight['how'][5][1] = 45  # sung
near = [KP.snapped(tight, a, b) for a, b in ((20.3, 51.6), (111.4, 148.7), (110.3, 149.8))]
check(near == [[20.0, 51.5], [111.4, 148.7], [110.0, 149.8]], f'breaks set by hand near short sentences and songs: {near}')
# One song that fades into the next with no silence is no place to stop
fades = measured([[10.0, 14.0, 14, '']], 600, 'bps', mix=[95 if abs(t - 300) < 4 else 5 for t in range(601)], key=[90 if t == 300 else 5 for t in range(601)])
check(KP.points(fades, {})['at'] == [], f"one song fading into another at 300 s: places to stop at {KP.points(fades, {})['at']}")
# The host's first few words, less surely heard over a song's last notes, are the host's too: the song ends before them
back = measured([[60.0, 66.0, 7, ''], [197.0, 199.6, 5, ''], [200.0, 204.0, 14, ''], [204.6, 209.0, 15, ''], [209.8, 215.0, 16, '']], 400, 'bps', sil=[[196.4, 196.9, -60], [199.7, 199.9, -60]], lef=[40 if 196 <= t <= 215 else 10 for t in range(401)], key=[120 if abs(t - 198) < 3 else 5 for t in range(401)])
back['how'][0][1], back['how'][1][1] = 45, 80
at = KP.points(back, {})['at']
check([k for _, k in at] == ['last'] and abs(at[0][0] - 196.65) < 0.1, f'a host back at 197 s, a few words before the first surely heard: {at}')
# and where the sound changes most some seconds before anyone's surely heard, whatever was said there is the host's as well
sooner = measured([[60.0, 66.0, 7, ''], [193.0, 196.0, 5, ''], [200.0, 204.0, 14, ''], [204.6, 209.0, 15, ''], [209.8, 215.0, 16, '']], 400, 'bps', sil=[[192.2, 192.8, -60], [199.6, 199.9, -60]], lef=[40 if 192 <= t <= 215 else 10 for t in range(401)], key=[150 if abs(t - 192) < 3 else 80 if abs(t - 200) < 3 else 5 for t in range(401)])
sooner['how'][0][1], sooner['how'][1][1] = 45, 65
at = KP.points(sooner, {})['at']
check([k for _, k in at] == ['last'] and abs(at[0][0] - 192.5) < 0.1, f'a host back at 193 s, heard surely only from 200 s: {at}')
chat = measured([[10.0 * k, 10.0 * k + 9, 20, ''] for k in range(60)], 600, 'gmc', sil=[[10.0 * k + 9.1, 10.0 * k + 9.9, -60] for k in range(60)])
at = [KP.points(chat, {}, h) for h in ({}, {'records': True})]
check(not any(x['at'] or x['cut'] for x in at), f"talk with a pause every ten seconds and no break of its own can be stopped: {at}")

# A minute with no words in a talk show is a song, with a silence between it and the next to stop at, and a host who comes
# back after it; but not where it sounds like talk, which is words the recognizer missed
said = [[10.0 * k, 10.0 * k + 9, 24, ''] for k in range(60) if not 40 <= k < 46]
missed = {quiet: KP.points(measured(said, 600, 'gmc', sil=[*([s[1], s[0] + 10, -60] for s in said), [430.0, 430.8, -60], [459.4, 459.8, -60]], lef=[quiet if 400 <= t < 460 else 40 for t in range(601)],
                                    key=[120 if min(abs(t - 430), abs(t - 460)) < 3 else 5 for t in range(601)]), {})['at'] for quiet in (40, 5)}
check(missed == {40: [], 5: [[430.4, 'song'], [459.6, 'last']]}, f'a minute with no words, that sounds like talk, and like two songs: places to stop at {missed}')
run_on = measured([[0.0, 100.0, 200, ''], [100.1, 190.0, 200, '']], 200, 'mayor')  # the next one's first word, a tenth of a second after the quiet: not heard
run_on['how'][0][0] = 0.6
check(KP.over(run_on, 0) == 99.9 and KP.over(run_on, 1) == 190.0, f'over at {KP.over(run_on, 0)} s, the next word at 100.1')
hand = [KP.points(songs, {}, {'at': at})['at'] for at in ([[395.0, 'last']], [[405.0, None]], [[500.4, 'song']])]
check([[k for _, k in h] for h in hand] == [['last', 'last'], ['last'], ['last', 'song', 'song']] and hand[0][1][0] == 395.0, f'places to stop set by hand, in place of the one at 400 s, none near it, and one more: {hand}')

# A commercial's three sentences on two days, and one thing the host says every day
spot = lambda at, marks: [[at + 6 * k, at + 6 * k + 4, 12, ''] for k in range(len(marks))]  # noqa: E731
days = [measured([[10.0, 14.0, 9, ''], *spot(at, (1, 2, 3)), [900.0, 904.0, 9, '']], 1000, f=f) for at, f in ((300.0, 'one.mp3'), (510.0, 'two.mp3'))]
for x in days:
    for h, m in zip(x['how'], (77, 1, 2, 3, 78), strict=True):
        h[2] = m
check(KP.twins(days) == {'an-item/one.mp3': [[300.0, 316.0]], 'an-item/two.mp3': [[510.0, 526.0]]}, f'a commercial that ran on two days: {KP.twins(days)}')

# Nobody is left out for who they are or what they talk about, but by hand, with why (Matt, 25 Dec 2026)
talk = measured([[10.0 * k, 10.0 * k + 9, 20, 'o'] for k in range(100)], 1000, 'yourtown')  # each sentence of it marked as about an office or an election, as in the measurements made before then
check([KP.points(talk, {}, h).get('out', False) for h in ({}, {'out': 'why'})] == [False, True], 'left out, other than by hand')
some = KS.episodes('yourtown', {})[0]['p'][0]
check(all(some not in e['p'] for e in KW.Airing({}, {f'{some[0]}/{some[1]}': {'out': True}}).episodes('yourtown')), 'a recording marked out can air')

# ---- What a day's lines in the catalog say
# An hour is about 55 minutes of show: one goes as far as a stretch that's longer, and is left there for good
stretch = lambda a, b: {'x': ('one', 0), 'a': a, 'b': b, 'q': 0, 'last': False, 'hard': b == 9000, 'keep': 5}  # noqa: E731
got = [KW.Day.playable(xs) for xs in ([stretch(0, 600), stretch(700, 1500), stretch(1500, 5000), stretch(5100, 9000)], [stretch(0, 4000), stretch(4000, 9000)], [stretch(0, 600), stretch(700, 1500)])]
check([len(x) for x in got] == [2, 0, 2] and got[0][-1]['last'] and got[0][-1]['hard'] and got[0][-1]['q'] == math.inf and not got[2][-1]['last'], f"a show up to its first stretch that's too long for any hour: {got}")
# A stretch cut out of a marked recording has its bytes, unless it's over an hour (a ball game); its seconds keep their hundredths
kept, files = [500, *[480000] * 400], [('an-item', 'marked.mp3', 12000.0), ('an-item', 'other.mp3', 900.0)]
slot = {'a': 36000, 'e': 43200, 'sh': 'yourtown', 'dt': '2011-12-28', 'ep': {'p': files}, 'p': [(0, 0, 11999.8, 36000), (0, 10718.76, 11000.2, 36300), (0, 100, 3800, 36700), (0, 0, 200.05, 40500), (1, 20.5, 400, 40800)]}
got = KW.write([slot], dt.date(2026, 12, 28), '2026-12-28', {}, {'an-item/other.mp3': {'d': 902.4}}, {'an-item/marked.mp3': kept})[0]['p']
check([x.get('by') for x in got] == [None, MM.by_bytes(kept, 10718.76, 11000.2), None, MM.by_bytes(kept, 0, 200.05), None], f"the bytes of a day's stretches: {[x.get('by') for x in got]}")
check([x['e'].split('|')[3:] for x in got] == [['0', '11999.8'], ['10718.76', '11000.2'], ['100', '3800'], ['0', '200.05'], ['20.5', '400']], f"a day's stretches, from and to: {[x['e'] for x in got]}")

# ---- Whole weeks, drafted and played
class Made:
    """The points of what's measured, and made-up ones for the rest, such as the finder leaves: in records, a silence between
    two songs every three to eight minutes, one in three of them only to leave the show at; in talk, a break of its own every
    eight to fifteen, one in two cut out already, and always so in a show posted without them."""

    def __init__(self, known, files):
        self.known, self.files = known, files

    def get(self, key, other=None):
        if key not in self.known and key in self.files:
            r, (sh, secs), cut, at = random.Random(key), self.files[key], [], []
            t = r.uniform(180, 480) if sh in KP.RECORDS else r.uniform(300, 900)
            while t < secs - 120:
                if sh in KP.RECORDS:
                    at.append([round(t, 1), r.choice(('song', 'song', 'last'))])
                    t += r.uniform(180, 480)
                else:
                    gone = 0 if sh in KP.WHOLE else r.choice((0, r.uniform(60, 240)))
                    cut.append([round(t, 1), round(min(t + gone, secs - 1), 1)])
                    t += gone + r.uniform(480, 900)
            self.known[key] = {'d': secs - 1, 'cut': cut, 'at': at}
        return self.known.get(key, other)


def played(path, *mondays):
    """What the engine makes of a catalog's weeks: the failures, a line each."""
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'test_kotw_air.js'), path, *mondays], capture_output=True, text=True)
    return [line for line in (r.stdout + r.stderr).splitlines() if line] if r.returncode else []


def whole(monday):
    """A week drafted on its own, nothing aired before it: what's wrong with it."""
    air = KW.Airing(surveys, KW.read_points())
    points = Made(KW.read_points(), {f'{f[0]}/{f[1]}': (key, f[2]) for key in KS.SHOWS for e in air.episodes(key) for f in e['p']})
    slots, days = KW.draft(monday, air, points)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'kotw.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(dict(cat, sh=KW.shows(slots), weeks={monday: slots}), f)
        bad = KW.checks(monday, slots) + played(path)
    for day, _, laid_out in days:
        rows = [(0, laid_out.on), *((t, over) for t, over, _ in laid_out.rows), (laid_out.off, 0)]
        for (_, over), (t, _) in zip(rows, rows[1:], strict=False):
            if t - over > 12 * 60:
                bad.append(f'{day}: {(t - over) / 60:.0f} minutes without a show from {over // 3600}:{over % 3600 // 60:02d}')
        t, over, xs = laid_out.rows[0]
        if over - t < KW.LY.BRIEF:
            bad.append(f'{day} opens with {over - t} seconds of a show')
        if xs[0]['key'] in ('gmc', 'standard') and not KW.marks(day, laid_out.on, t):  # its hosts give the time
            late = t - KW.own_clock(xs[0]['key'], xs[0]['ep'], points) - xs[0]['a']
            if not -180 <= late <= 480:
                bad.append(f'{day} opens with a morning show {late:.0f} seconds behind its own clock')
    return bad


with open(os.path.join(ROOT, 'catalog', 'kotw.json'), encoding='utf-8') as f:
    cat = json.load(f)
WHOLE = ('2026-12-28', '2027-03-08', '2027-07-19')
with multiprocessing.get_context('fork').Pool(len(WHOLE)) as pool:
    for monday, wrong in zip(WHOLE, pool.map(whole, WHOLE, chunksize=1), strict=True):
        for bad in wrong:
            check(False, f'the week of {monday}, drafted whole: {bad}')

# ---- The introductions: "From WKAC in Athens, Alabama," "as it aired in twenty-eleven."
_, blocks, problems = VP.read_scripts()
lines = next(b['lines'] for b in blocks if b['station']['key'] == 'kotw')
asked, air = {'from': set(), 'aired': {'archive'}, 'after': set()}, KW.Airing(surveys, KW.read_points())
for key in KS.SHOWS:
    town, after = KS.town(key) or (None, None)
    if town:
        asked['from'].add(town)
        asked['after'] |= {after} - {None}
        asked['aired'] |= {e['dt'][:4] for e in air.episodes(key) if e['dt']}
for kind, want in asked.items():
    have = {L['name'] for L in lines if L['kind'] == kind}
    check(have == want, f'scripts.txt, KOTW\'s "{kind}" lines: none for {sorted(want - have)}; no show asks for {sorted(have - want)}')
engine = ndlib.engine_source()
near, apart, tail = (float(re.search(rf'\b{n} = ([\d.]+)', engine)[1]) for n in ('INTRO_JOIN', 'PROMO_JOIN', 'ANN_TAIL'))
with open(os.path.join(ROOT, 'audio', 'announcements', 'manifest.json'), encoding='utf-8') as f:
    clips = [c for s in json.load(f)['stations'] if s['key'] == 'kotw' for c in s['clips'] if c.get('approved')]
long = {k: max((c['voice'][1] - c['voice'][0] for c in clips if c['kind'] == k), default=0) for k in asked}
check(sum(long.values()) + near + apart + tail + 0.3 <= LY.LINER, f"an introduction could run {sum(long.values()) + near + apart + tail + 0.3:.1f} s, past the {LY.LINER} s before a show")

# ---- What's in the catalog
known = KW.read_points()
for bad in played(os.path.join(ROOT, 'catalog', 'kotw.json')) if cat.get('weeks') else ():
    check(False, f'catalog/kotw.json: {bad}')
for monday, slots in sorted(cat.get('weeks', {}).items()):
    for bad in KW.checks(monday, slots):
        check(False, f'catalog/kotw.json, {monday}: {bad}')
    for s in slots:
        check(cat['sh'].get(s['sh'], {}).get('n') == KS.SHOWS[s['sh']]['n'], f"catalog/kotw.json: {s['sh']} isn't named as the shows have it")
        for p in s['p']:
            file = p['e'].split('|')[0]
            check(f"{p['i']}/{file}" in known, f"catalog/kotw.json, {monday}: {s['sh']} plays {file}, which isn't measured")
            check('ask' not in known.get(f"{p['i']}/{file}", ()), f"catalog/kotw.json, {monday}: {s['sh']} plays {file}, which may have its station's commercials left in: read it, and say in research/kotw/heard.json")

# ---- The recordings to measure for loudness: every one its weeks play, whatever show has been taken out since they were listed
with tempfile.TemporaryDirectory() as tmp:
    ML.OUT = os.path.join(tmp, 'list.json')
    ML.write('kotw')
    with open(ML.OUT, encoding='utf-8') as f:
        listed = {f"{x['id']}/{x['f']}" for x in json.load(f)['files']}
for monday, slots in sorted(cat.get('weeks', {}).items()):
    left = sorted({f"{p['i']}/{p['e'].split('|')[0]}" for s in slots for p in s['p']} - listed)
    check(not left, f"tools/measure_list.py kotw: {len(left)} recordings of the week of {monday} aren't in its list: {', '.join(left[:3])}")

print(f'{len(fails)} failures' if fails else f"KOTW's week: all held; {laid} made-up hours laid out, {len(seen)} episodes planned over eight weeks, {len(WHOLE)} weeks drafted and played, {len(cat.get('weeks', {}))} in the catalog")
sys.exit(1 if fails else 0)
