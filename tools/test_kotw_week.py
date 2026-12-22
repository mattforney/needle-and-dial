#!/usr/bin/env python3
"""KOTW's week, 840's daytimer's: the planner (tools/kotw_week.py), its shows' episodes (kotw_shows.py), the hour laid
out (kotw_layout.py) and where a recording may stop (kotw_points.py).

  - Ottumwa's sunrise and sunset are the engine's to the minute, every day of two years.
  - Laid out on some hundred hours of made-up shows: every stretch plays once and in order; none sounds over a top of the
    hour, or before the news there is over; each of KOTW's newscasts has its break; no break is shorter than the liner;
    and the last ends in time. A tape that keeps its own clock is never ahead of it.
  - Over a year, each day's blocks follow one another from the sign-on to the sign-off, each show in them is one the
    survey found, and a game is in its season.
  - Eight weeks in a row play no episode twice, none with a politician or a candidate in its title, a holiday's morning
    show only on that holiday, and never two weeks running a show as long to the second as the last (often the same one,
    posted again).
  - A break is found where the evidence for it is; a show posted without its breaks has none cut, only asked about, and
    stops best where they were; and a tape's clock is what most of the times its hosts give agree on.
  - Every town and year the shows from other towns can be introduced by has its line in the announcer's scripts, each line
    there is some show's, and the recordings approved so far fit the break before a show.
  - Three whole weeks drafted, what isn't measured on made-up points, pass the drafter's own checks and play through the
    engine as they were laid out (tools/test_kotw_air.js): the winter's shortest days, the week the clocks change in, and
    one whose sunrise is about the top of the hour and whose ball games run up to the sunset.
  - Every week in catalog/kotw.json does too, on recordings that are measured, with nothing in them still to read.

  python3 tools/test_kotw_week.py
"""
import datetime as dt
import json
import math
import multiprocessing
import os
import random
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kotw_layout as LY  # noqa: E402
import kotw_points as KP  # noqa: E402
import kotw_shows as KS  # noqa: E402
import kotw_week as KW  # noqa: E402
import ndlib  # noqa: E402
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


def made_up(name, secs, every, own=0, keep=0.85):
    """A made-up show's atoms: a place to stop about every so many seconds, and `own` breaks of its own cut out."""
    ends, t = [], 0.0
    while t < secs:
        t = min(secs, t + every * rng.uniform(0.5, 1.6))
        ends.append(round(t, 1))
    hard = {round(len(ends) * (n + 1) / (own + 1)) for n in range(own)}
    out, u, gone = [], 0.0, 0.0
    for n, e in enumerate(ends):
        cut = n + 1 in hard and n + 1 < len(ends)
        out.append({'x': (name, 0), 'a': round(u + gone, 1), 'b': round(e + gone, 1), 'q': 0 if cut or n == len(ends) - 1 else rng.uniform(1, 7), 'hard': cut or n == len(ends) - 1, 'keep': 5})
        u, gone = e, gone + (secs * (1 - keep) / own if cut else 0)
    return out


def held(name, atoms, lines, marks, t0, end, whole=True, used=None):
    """A layout's lines against the rules every one keeps."""
    over, at = None, 0
    for i, q, t in lines:
        check(i == at, f'{name}: atom {i} plays where {at} is next')
        stop = t + math.ceil(atoms[q - 1]['b'] - atoms[i]['a'])
        check(t >= (t0 if over is None else over + LY.JOIN), f'{name}: a stretch at {t}, {t - (over or t0)} s after the one before')
        check(stop <= end + 1, f'{name}: sounds to {stop}, the block ends at {end}')
        for m in marks:
            if m.news:
                check(not (t < m.t + LY.NEWS - LY.LATE and stop > m.t + LY.LATE + 1), f'{name}: no break for the news at {m.t}')
                if over is not None and over <= m.t + LY.LATE + 1 and t > m.t and over >= m.t - LY.EARLY:
                    check(t >= max(m.t, over) + LY.NEWS, f'{name}: back at {t}, the news at {m.t} not over')
            else:
                check(not (t < m.t + m.hold and stop > m.t - 1), f'{name}: {t} to {stop} sounds over the hour at {m.t}')
        over, at = stop, q
    check(at == (len(atoms) if whole else used), f'{name}: {at} of {len(atoms)} atoms played')


laid = 0
for n in range(60):  # an hour's shows, or two hours', with the noon newscast in some
    hours, noon = rng.choice((1, 1, 2)), n % 3 == 0
    marks = [LY.Mark(3600, LY.TOP)] if hours == 2 else []
    marks = [LY.Mark(900, LY.NEWS, True), *marks] if noon else marks
    room, atoms = hours * 3600 - hours * LY.TOP - (LY.NEWS if noon else 0) - hours * 420, []
    while room > 240:
        secs = min(room, rng.uniform(200, 3000))
        atoms += made_up(f'show {len(atoms)}', secs, 45, own=int(secs // 900))
        room -= secs * 1.04 + 20
    got = LY.lay(atoms, LY.TOP, marks, hours * 3600 - LY.TAIL)
    if got:
        laid += 1
        held(f'layout {n}', atoms, got[1], marks, LY.TOP, hours * 3600 - LY.TAIL)
check(laid >= 54, f"{laid} of 60 made-up hours could be laid out")
for n in range(15):  # an afternoon of records, stopped by the sunset
    atoms = [x for k in range(4) for x in made_up(f'records {k}', 3500, 190)]
    marks, end = [LY.Mark(3600, LY.TOP), LY.Mark(7200, LY.TOP_NEWS)], rng.randrange(9000, 10800)
    got = LY.lay(atoms, LY.TOP, marks, end, whole=False, music=True)
    check(got, f'records {n}: nothing laid out')
    if got:
        held(f'records {n}', atoms, got[1], marks, LY.TOP, end, whole=False, used=got[2])
        air = sum(atoms[q - 1]['b'] - atoms[i]['a'] for i, q, _ in got[1])
        check(air > 0.72 * (end - LY.TOP * 2 - LY.TOP_NEWS), f'records {n}: {air:.0f} s of records in {end}')
for n in range(25):  # a morning show on its own clock, from 6:15
    atoms, zero = made_up('morning', 9000, 40, own=11, keep=0.75), 900
    marks = sorted([LY.Mark(h * 3600, LY.TOP) for h in (1, 2)] + [LY.Mark(h * 3600 + 2700, LY.NEWS, True) for h in (0, 1, 2)], key=lambda m: m.t)
    lines, _ = LY.live(atoms, lambda x, zero=zero: zero + x['a'], marks, 1500, 10800 - LY.TAIL)
    check(lines, f'morning {n}: nothing laid out')
    for i, q, t in lines:
        check(t >= zero + atoms[i]['a'] - 1, f'morning {n}: atom {i} at {t}, before its own time {zero + atoms[i]["a"]:.0f}')
        stop = t + math.ceil(atoms[q - 1]['b'] - atoms[i]['a'])
        for m in marks:
            check(m.news or not (t < m.t + m.hold and stop > m.t - 1), f'morning {n}: {t} to {stop} sounds over the hour at {m.t}')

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
air, seen, titles, long = KW.Airing(surveys), {}, KW.names(surveys), {}
office = re.compile(KS.OFFICE)
for k in range(8):
    monday = (dt.date(2026, 12, 21) + dt.timedelta(days=7 * k)).isoformat()
    for day, _, got in KW.plan(monday, air):
        for key, ep, _ in got:
            first = ep['p'][0][:2]
            check(first not in seen, f'{day}: {key} {first} again, aired {seen.get(first)}')
            seen[first] = day
            if key == 'gmc' and (int(ep['dt'][5:7]), int(ep['dt'][8:])) in KW.HOLIDAYS:
                check(ep['dt'][5:] == f'{day:%m-%d}', f"{day}: the morning show is {ep['dt']}'s")
            if key in ('horses', 'danw', 'markw', 'tailgate', 'julia', 'garden'):  # once a week
                check(long.get(key) != round(ep['secs']), f"{day}: {key} {ep['dt']} is as long, to the second, as the week before's")
                long[key] = round(ep['secs'])
            if key in ('yourtown', 'newsmakers'):
                check(not office.search(titles.get(first[0], '')), f'{day}: {key} has {titles.get(first[0])}')
for key, eps in ((k, KS.episodes(k, surveys)) for k in KS.SHOWS):
    for e in eps:
        said = KS.card(key, e['p'][0][1], titles.get(e['p'][0][0], ''))
        check(said and '|' not in said and len(said) < 160 and not re.search(r'\.mp3|_', said, re.I), f'{key} {e["dt"]}: its card says {said!r}')

# ---- The points: a break found where its words and its commercials are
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
x = {'sh': 'mayor', 'secs': 3300, 'say': say, 'rec': rec, 'sil': [], 'lef': [40] * 3301}
got = KP.points(x, {'7': {'files': 5, 'times': 20}})
check(len(got['cut']) == 2 and all(abs(a - u) < 15 and abs(b - u - 180) < 15 for (a, b), u in zip(got['cut'], (900, 2400), strict=False)), f"two breaks at 900 and 2400 s, found {got['cut']}")
check(got['at'] and not any(a < t < b for t, _ in got['at'] for a, b in got['cut']), 'a place to stop inside a break')
whole = KP.points(dict(x, sh='yourtown'), {'7': {'files': 5, 'times': 20}})
check(whole['cut'] == [] and [round(a) for a, _ in whole.get('ask', [])] == [round(a) for a, _ in got['cut']], f"a show posted without its breaks: cut at {whole['cut']}, to read at {whole.get('ask')}")
check('ask' not in KP.points(dict(x, sh='yourtown'), {'7': {'files': 5, 'times': 20}}, {'cut': []}), 'a recording someone has read is asked about again')

gap = {'sh': 'yourtown', 'secs': 900, 'say': [[t, t + 9.2, 20, {400: 'b', 410: 'r'}.get(t, '')] for t in range(0, 900, 10)], 'rec': [], 'sil': [[409.3, 409.9, -60]], 'lef': [40] * 901}
best = min(KP.points(gap, {})['at'], key=lambda x: x[1])
check(abs(best[0] - 409.6) < 0.1 and best[1] < 1, f'the show\'s own break, cut out at 409.6 s, is the best place to stop: found {best}')
said = [[m * 60.0, m * 60 + 4.0, 9, '', (359 + m + (0 if m % 3 else 47)) % 720] for m in range(4, 200, 7)]  # a tape from 5:59:30, one time in three misheard
tape = {'sh': 'standard', 'f': '12-27-09WDWS1400AMChampaignIllinois0559CST.MP3', 'secs': 12507, 'say': said, 'rec': [], 'sil': [], 'lef': [40] * 12508}
check(abs((KP.points(tape, {}).get('own') or 0) - (5 * 3600 + 59 * 60 + 30)) <= 30, f"a tape from 5:59:30 AM, found to start at {KP.points(tape, {}).get('own')} s")
check('own' not in KP.points(dict(tape, sh='wlng'), {}), "a tape that keeps no clock has a start of its own")

# ---- Whole weeks, drafted and played
class Made:
    """The points of what's measured, and made-up ones for the rest: a place to stop every minute or so, one in six good."""

    def __init__(self, known, lengths):
        self.known, self.lengths = known, lengths

    def get(self, key, other=None):
        if key not in self.known and key in self.lengths:
            r, at, t = random.Random(key), [], 30.0
            while t < self.lengths[key] - 30:
                at.append([round(t, 1), r.choice((0.5, 2, 3, 4, 5, 6))])
                t += r.uniform(30, 110)
            self.known[key] = {'d': self.lengths[key] - 1, 'cut': [], 'at': at}
        return self.known.get(key, other)


def played(path, *mondays):
    """What the engine makes of a catalog's weeks: the failures, a line each."""
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'test_kotw_air.js'), path, *mondays], capture_output=True, text=True)
    return [line for line in (r.stdout + r.stderr).splitlines() if line] if r.returncode else []


def whole(monday):
    """A week drafted on its own, nothing aired before it: what's wrong with it."""
    air = KW.Airing(surveys)
    lengths = {f'{f[0]}/{f[1]}': f[2] for key in KS.SHOWS for e in air.episodes(key) for f in e['p']}
    slots, days = KW.draft(monday, air, Made(KW.read_points(), lengths))
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'kotw.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(dict(cat, sh=KW.shows(slots), weeks={monday: slots}), f)
        bad = KW.checks(monday, slots) + played(path)
    for day, _, laid_out in days:
        rows = [(0, laid_out.on), *((t, over) for t, over, _ in laid_out.rows), (laid_out.off, 0)]
        for (_, over), (t, _) in zip(rows, rows[1:], strict=False):
            if t - over > 15 * 60:
                bad.append(f'{day}: {(t - over) / 60:.0f} minutes without a show from {over // 3600}:{over % 3600 // 60:02d}')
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
asked, air = {'from': set(), 'aired': {'archive'}, 'after': set()}, KW.Airing(surveys)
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

print(f'{len(fails)} failures' if fails else f"KOTW's week: all held; {laid} made-up hours laid out, {len(seen)} episodes planned over eight weeks, {len(WHOLE)} weeks drafted and played, {len(cat.get('weeks', {}))} in the catalog")
sys.exit(1 if fails else 0)
