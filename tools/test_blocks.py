#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Program blocks (tools/blocks.py, src/engine.js nightTargets): offline checks.

  python3 tools/test_blocks.py

Over a year of block weeks, on every old-time radio station:
1. The settings name series the stations have, and windows that parse; every series has a run in prime time, by its
   air dates or, without them, on a night of its own.
2. Every episode of a night is of that night's weekday, as it first aired (a strip's, of a day its strip names), and a
   known original slot's is on its mark.
3. A series' episodes come week after week in air-date order, a week of its run a week, then rest as long as it ran.
4. Every episode due that a serial or a short series has is placed; what a crowded night sheds, the rotation plays.
5. The rotation's crate holds none of the series that play only in their slots, nor a serial's episodes.
6. A marathon picks up where the series' last one ended, passing over only what plays in prime time that week, and
   meets no prime time.
7. Before the first block week, and in a week with Christmas or New Year's programs, no blocks.
8. The engine places every episode the snapshot gives it (Story Hour's stories too), in its window, a fixed one on its
   mark, and plays it once that week, and every station's schedule ends when its week does (node tools/test_nights.js):
   every week of the year (audit T15, 21 Dec 2026; three of them before, so the three that ran past their Sunday
   midnight went unseen).
9. On Story Hour, each window holds its genre's stories (the author hour, the week's writer's), each part on a mark the
   engine can start it on; nothing plays twice in a week, nor in the rest of the day; each genre goes round its stories,
   none again before all but blocks.LOOK - 1 of the rest have played, and over a year every one of them plays; a story
   the genre hours play isn't in the author hour within four weeks, nor the other way round; the rest of the day plays
   no story of a writer whose hour is within blocks.NEAR weeks.
"""
import datetime
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blocks  # noqa: E402
import ndlib  # noqa: E402
from ndlib import OTR, ROOT, date_week, week_start  # noqa: E402

problems = []
WEEKS = 52
K0 = date_week(blocks.START)
LIBS = {key: json.loads((ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8')) for key in OTR}
PB = ndlib.break_for(K0) or blocks.ID


def check(ok, what):
    if not ok:
        problems.append(what)


def day_of(k, s):
    """The Eastern weekday (0 Monday) of a moment s seconds into week k."""
    return datetime.datetime.fromtimestamp(week_start(k).timestamp() + s, blocks.EASTERN).weekday()


# 1. Settings
cfg = blocks.CFG
for key, wins in cfg['prime'].items():
    check(key in OTR, f'prime: {key} is no old-time radio station')
    names = set(blocks.series(key, LIBS[key]))
    for w in wins:
        for t in ('from', 'to', 'over'):
            check(len(w[t]) == 5 and w[t][2] == ':', f'prime {key}: {t} {w[t]!r}')
        for n in w.get('series', []):
            check(n in names, f'prime {key}: no series {n!r}')
for part in ('fixed', 'slotOnly', 'strips', 'weekly'):
    for key, v in cfg.get(part, {}).items():
        names = set(blocks.series(key, LIBS[key]))
        for n in v:
            check(n in names, f'{part} {key}: no series {n!r}')

# Every series has a run in prime time: a series without dates a night of its own (weekly) or a strip, so none is
# left out of the evenings, nor gone from the station altogether where it plays only in its slots (a short one).
for key in OTR:
    S = blocks.series(key, LIBS[key])
    runs = blocks._runs(key, S)
    for name in S:
        check(runs.get(name), f'{key}: {name} has no air dates and no night of its own: give it one in schedule.blocks.weekly')
    for name, day in cfg.get('weekly', {}).get(key, {}).items():
        check(day in blocks.DAYS, f'weekly {key}: {name} on {day!r}')
        check(name not in S or not blocks._weeks(S[name]['eps']), f'weekly {key}: {name} has air dates, which give its nights')

# 2-4. Prime time, a year of it
for key in OTR:
    lib, S = LIBS[key], blocks.series(key, LIBS[key])
    keep = blocks.slot_only(key, S)
    strips = blocks.strips_of(key)
    fixed = cfg.get('fixed', {}).get(key, {})
    where = {(i, e): (name, n) for name, x in S.items() for n, (i, e) in enumerate(x['eps'])}
    hist = {}
    for k in range(K0, K0 + WEEKS):
        due = blocks.tonight(key, lib, k)
        sent = blocks.nights(key, lib, k, PB)
        placed = {(p['i'], p['e']) for n in sent for p in n['p']}
        for n in sent:
            d = day_of(k, n['a'])
            starts = blocks._place([{'d': blocks.length(p['i'], p['e']), 'at': p.get('at'), 'name': ''} for p in n['p']], n['a'], n['x'], PB)
            check(all(s is not None for s in starts), f'{key} {ndlib.week_date(k)}: a night it sends that does not fit')
            for p in n['p']:
                name = where[(p['i'], p['e'])][0]
                y = ndlib._air(p['e'])[:10]
                if name in strips:
                    check(blocks.DAYS[d] in strips[name], f'{key}: {name} on {blocks.DAYS[d]}, not a strip day')
                else:
                    check(datetime.date.fromisoformat(y).weekday() == d, f'{key} {ndlib.week_date(k)}: {name} of {y} on a {blocks.DAYS[d]}')
                if 'at' in p:
                    f = fixed.get(name)
                    check(f and blocks.DAYS[d] in f[0] and p['at'] == blocks.at(k, d, f[1]), f'{key}: {name} at a mark it has no slot for')
        for items in due.values():
            for name, i, e in items:
                if name in keep:
                    check((i, e) in placed, f'{key} {ndlib.week_date(k)}: {name} ({ndlib._air(e)[:10]}) due and not placed')
                hist.setdefault(name, {}).setdefault(k, []).append(where[(i, e)][1])
    # 3. A series' episodes week after week in order; back to its start only after a week of rest
    for name, weeks in hist.items():
        last, last_k = -1, None
        for k in sorted(weeks):
            pos = sorted(weeks[k])
            if pos[0] <= last:
                check(last_k is not None and k - last_k > 1, f'{key} {ndlib.week_date(k)}: {name} goes back in its run without a rest')
            last, last_k = pos[-1], k

# _turn: a run of n weeks, then n weeks of rest
for n in (1, 3, 13, 52):
    seq = [blocks._turn(n, j) for j in range(4 * n)]
    check(seq == (list(range(n)) + [None] * n) * 2, f'_turn({n}): {seq[:2 * n]}')

# 5. The rotation's crate
for key in OTR:
    lib, S = LIBS[key], blocks.series(key, LIBS[key])
    crate = blocks.crate_lib(key, lib)
    lines = {(s['i'], e) for s in crate['s'] for e in s['e']}
    for name in blocks.slot_only(key, S):
        check(not (set(S[name]['eps']) & lines), f'{key}: {name} plays only in its slots, but the crate has it')
    for name, c in cfg.get('serials', {}).get(key, {}).items():
        check(not any(c['from'] <= ndlib._air(e)[:10] <= c['to'] for i, e in lines if i in {x[0] for x in S[name]['eps']} and (i, e) in set(S[name]['eps'])),
              f'{key}: the crate has a part of {name}')
    check(lines, f'{key}: an empty crate')

# 6. Marathons
for key in OTR:
    lib = LIBS[key]
    S = blocks.series(key, lib)
    prev = {}
    for k in range(K0, K0 + WEEKS):
        ms = blocks.marathons(key, lib, k, PB)
        check(len(ms) == len(cfg['marathon']['days']), f'{key} {ndlib.week_date(k)}: {len(ms)} marathons')
        sent = blocks.nights(key, lib, k, PB)
        prime = [(n['a'], n['x']) for n in sent]
        due = {(i, e) for v in blocks.tonight(key, lib, k).values() for _n, i, e in v}
        for m in ms:
            check(m['p'], f'{key} {ndlib.week_date(k)}: an empty marathon')
            if not m['p']:
                continue
            check(not any(m['a'] < x and m['e'] > a for a, x in prime), f'{key} {ndlib.week_date(k)}: a marathon meets prime time')
            name = next(nm for nm, x in S.items() if (m['p'][0]['i'], m['p'][0]['e']) in x['eps'])
            eps = S[name]['eps']
            # from where its last marathon ended (the first, halfway through the run), in order, passing over only
            # what plays in prime time that week
            q = (prev[name] + 1) % len(eps) if name in prev else len(eps) // 2
            for p in m['p']:
                check((p['i'], p['e']) not in due, f'{key} {ndlib.week_date(k)}: {name} ({ndlib._air(p["e"])[:10]}) in both prime time and a marathon')
                for _ in range(len(eps)):
                    if eps[q] == (p['i'], p['e']):
                        break
                    check(eps[q] in due, f'{key} {ndlib.week_date(k)}: {name}\'s marathon passes over {ndlib._air(eps[q][1])[:10]}, not in prime time')
                    q = (q + 1) % len(eps)
                q = (q + 1) % len(eps)
            prev[name] = eps.index((m['p'][-1]['i'], m['p'][-1]['e']))

# 7. No blocks before their first week, nor in a week with holiday programs
for key in OTR:
    check(blocks.nights(key, LIBS[key], K0 - 1, PB) == [] and blocks.marathons(key, LIBS[key], K0 - 1, PB) == [], f'{key}: blocks before {blocks.START}')
cat = ndlib.head_catalog(week=K0 - 1, left_off=False)
check(not any('n' in cat[key] for key in OTR), f'head_catalog: blocks in the week before {blocks.START}')
cat = ndlib.head_catalog(week=K0, left_off=False)
check(all('n' in cat[key] for key in OTR), f'head_catalog: no blocks in the week of {blocks.START}')
# the Gramophone's Sunday-morning hour of sacred records: its hours in a block week, none before, a crate of its records
# every week (ndlib.sacred_crate), SACRED_CRATE hours of them, one version of a title
g = cat['gramophone']
marks = [e.split('|')[7] for e in g.get('s', []) if len(e.split('|')) > 7]
check(g.get('s') and g.get('o') == K0 and g.get('w') == blocks.sacred_hours(K0) and len(blocks.sacred_hours(K0)) == 1
      and ndlib.SACRED_CRATE * 3600 <= sum(int(e.split('|')[2]) for e in g['s']) < ndlib.SACRED_CRATE * 3600 + 900 and len(marks) == len(set(marks)) and set(marks) <= set(g.get('v', {})),
      f'head_catalog: the Gramophone\'s sacred hour, or its crate, not as it should be in the week of {blocks.START}')
before = ndlib.head_catalog(week=K0 - 1, left_off=False)['gramophone']
check('w' not in before and before.get('s') and before.get('o') == K0 - 1,
      f'head_catalog: the Gramophone\'s sacred hour, or not its crate, in the week before {blocks.START}')

# 9. Story Hour: each window holds its genre's stories (the author hour, the week's writer's), a story read in parts
#    whole and in order, each part on Story Hour's clock; nothing twice in a week, and none of it in the rest of the
#    day's crate; each genre goes round its stories, none again before all but blocks.LOOK - 1 of the rest have played,
#    and every one of them plays once the genre's hours have had time for them all.
SL = json.loads((ROOT / 'catalog' / 'storytime.json').read_text(encoding='utf-8'))
UNITS = blocks.stories(SL)
ROW = {(u['i'], r.split('|')[0]): u for u in UNITS for r in u['rows']}
RND = blocks.writers(SL)
LEAST = blocks.poem_least(SL)
check(RND and not set(RND) & blocks.NOT_WRITERS, f'story: the author round {RND[:3]}')
check(all(h['genre'] in ('kids', 'sf', 'horror', 'mystery', 'author') for h in blocks.SH['hours']), 'story: a genre the catalog has no stories of')
fits = {g: set(blocks.fitting(SL, g, K0)) for g in ('kids', 'sf', 'horror', 'mystery')}
seq, last, aired = {g: [] for g in fits}, {g: {} for g in fits}, {g: 0 for g in fits}
slot = {}  # a story's last play: (week, 'author' or 'genre')
for k in range(K0, K0 + WEEKS):
    sn, wins, week, SPB = blocks.story_nights(SL, k), blocks.story_windows(k), [], blocks.story_break(k)
    check(sn, f'story {ndlib.week_date(k)}: no windows')
    for nt in sorted(sn, key=lambda nt: (nt['g'] != 'author', nt['a'])):  # the author hour first, as story_nights works the week
        check((nt['a'], nt['e'], nt['x'], nt['g']) in wins, f'story {ndlib.week_date(k)}: a window not in the settings')
        us = []
        for p in nt['p']:
            u = ROW[(p['i'], p['e'].split('|')[0])]
            if not us or us[-1] is not u:
                us.append(u)
        for u in us:
            got = [p['e'] for p in nt['p'] if ROW[(p['i'], p['e'].split('|')[0])] is u]
            check(got == list(u['rows']), f'story {ndlib.week_date(k)}: {u["key"]} not whole and in order')
            where = 'author' if nt['g'] == 'author' else 'genre'
            if u['key'] in slot and slot[u['key']][1] != where:
                check(k - slot[u['key']][0] > 4, f'story {ndlib.week_date(k)}: {u["key"]} in the {where} hours {k - slot[u["key"]][0]} weeks after the other')
            slot[u['key']] = (k, where)
            if nt['g'] == 'author':
                check(u['a'] == RND[(k - K0) % len(RND)], f'story {ndlib.week_date(k)}: {u["a"]} in the author hour of {RND[(k - K0) % len(RND)]}')
                if u['g'] in fits:  # a genre story the author hour plays goes to the back of its genre's queue too
                    last[u['g']][u['key']] = len(seq[u['g']])
                    seq[u['g']].append(u['key'])
            else:
                g = nt['g']
                check(u['g'] == g, f'story {ndlib.week_date(k)}: a {u["g"]} story in the {g} hours')
                if u['key'] in last[g]:
                    since = len(set(seq[g][last[g][u['key']] + 1:]))
                    check(since >= len(fits[g]) - blocks.LOOK, f'story {ndlib.week_date(k)}: {u["key"]} again after {since} of the {len(fits[g])} {g} stories')
                last[g][u['key']] = len(seq[g])
                seq[g].append(u['key'])
                aired[g] += u['d']
            week.append(u['key'])
        need = sum(blocks.length(p['i'], p['e']) + SPB for p in nt['p'])
        check(need <= nt['x'] - nt['a'], f'story {ndlib.week_date(k)}: a {nt["g"]} window holds more than it has room for')
        # each part on Story Hour's clock (the engine's canStart), after the one before, leaving no gap a poem can't
        # fill; each story starting in the window's hours, the last ending by its latest end
        t, firsts = nt['a'], {ROW[(p['i'], p['e'].split('|')[0])]['rows'][0] for p in nt['p']}
        for p in nt['p']:
            d, B = blocks.length(p['i'], p['e']), p['s']
            check(B >= t and B % blocks.STORY_CLOCK == 0 and not 60 < B - t < LEAST
                  and (B % blocks.HOUR == 0 if d > blocks.HOUR - SPB else B + SPB + d <= (B // blocks.HOUR + 1) * blocks.HOUR),
                  f'story {ndlib.week_date(k)}: {p["e"].split("|")[2]} off Story Hour\'s clock ({B - nt["a"]} s into its window)')
            check(p['e'] not in firsts or B < nt['e'], f'story {ndlib.week_date(k)}: {p["e"].split("|")[2]} starts after its window')
            t = B + SPB + d
        check(t <= nt['x'], f'story {ndlib.week_date(k)}: a {nt["g"]} window runs past its latest end')
    check(len(week) == len(set(week)), f'story {ndlib.week_date(k)}: a story twice in the week')
    crate = {(c['i'], e.split('|')[0]) for c in blocks.story_lib(SL, k, sn)['s'] for e in c['e']}
    check(not any((u['i'], r.split('|')[0]) in crate for key in set(week) for u in [next(x for x in UNITS if x['key'] == key)] for r in u['rows']),
          f'story {ndlib.week_date(k)}: the crate for the rest of the day has a story of the windows')
    check(not any(ROW[x]['key'] in fits.get(ROW[x]['g'], ()) for x in crate if ROW[x]['g']), f'story {ndlib.week_date(k)}: a genre story in the rest of the day')
    near = {RND[(k - K0 + d) % len(RND)] for d in range(-blocks.NEAR, blocks.NEAR + 1)}
    check(not any(ROW[x]['a'] in near for x in crate), f'story {ndlib.week_date(k)}: a story in the rest of the day by a writer whose hour is within {blocks.NEAR} weeks')
# picking up from the snapshots of the weeks before (ndlib.story_past) as from the weeks worked out
past = {k: blocks.story_nights(SL, k) for k in range(K0, K0 + 3)}
check(blocks.story_nights(SL, K0 + 3, past) == blocks.story_nights(SL, K0 + 3), 'story: a week after snapshots not as one worked out')
past[K0 + 1] = []  # a week that aired none: the queues stand as the week before left them
check(blocks.story_nights(SL, K0 + 3, past) != blocks.story_nights(SL, K0 + 3), 'story: a week that aired none taken as one that aired its windows')
for g, ks in fits.items():
    check(ks, f'story: no {g} stories fit their windows')
    whole = sum(u['d'] for u in UNITS if u['key'] in ks)
    check(aired[g] < 1.25 * whole or not ks - set(seq[g]), f'story: {len(ks - set(seq[g]))} {g} stories never played in {WEEKS} weeks')

# 8. The engine places what the snapshot gives it, every week of the year, and every station's week ends when the week does
with tempfile.TemporaryDirectory() as t:
    files = []
    for k in range(K0, K0 + WEEKS):
        if not blocks.blocks_week(k):
            continue
        files.append(os.path.join(t, ndlib.week_date(k) + '.json'))
        with open(files[-1], 'w', encoding='utf-8') as f:
            json.dump({'from': ndlib.week_date(k), 'brk': ndlib.break_for(k), 'gap': ndlib.GAP, 'catalog': ndlib.head_catalog(week=k, left_off=False)}, f, ensure_ascii=False)
    check(len(files) > WEEKS - 4, f'only {len(files)} of the {WEEKS} weeks have blocks')
    r = subprocess.run(['node', os.path.join(HERE, 'test_nights.js'), *files], capture_output=True, text=True)
    if r.returncode:
        problems.append('test_nights.js: ' + (r.stdout + r.stderr).strip()[-6000:])
    else:
        print(r.stdout.strip())

if problems:
    print('\n'.join(problems[:60]) + (f'\n... and {len(problems) - 60} more' if len(problems) > 60 else ''))
    sys.exit(1)
print(f'program blocks: {WEEKS} weeks on {len(OTR)} stations and Story Hour check out')
