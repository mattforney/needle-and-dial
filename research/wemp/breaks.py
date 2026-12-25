#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where WEMP's shows take their breaks, for research/wemp/breaks.json (docs/weekly.md, "Where its shows stop"): from a
week's recordings listened through (research/library/wemptalk_<n>.json.gz) to each stop and return, checked. And, with
--kotw, the same for KOTW's, for research/kotw/heard.json, from research/library/kotwclocks_<n>.json.gz.

    python3 research/wemp/breaks.py week 2027-01-25       # the recordings WEMP plays that week, drafted ahead of time in a
                                                          # scratch copy, put in talk_sample.json to be listened through
    python3 research/wemp/breaks.py twice                 # any two of a show's recordings that hold the same audio, once the new
                                                          # ones are listened through: one of them shouldn't air
    python3 research/wemp/breaks.py plan [--shares 14]    # the likely places in every recording listened through and not in
                                                          # breaks.json or an earlier round yet, as a round for the end of
                                                          # research/kotw/listen.json
    python3 research/wemp/breaks.py logs RUN DIR          # that round's logs, once the survey has run it, a file a share
    python3 research/wemp/breaks.py read DIR PICKS.txt    # what's likely a break in each recording it heard, to read; and a
                                                          # line a recording to put right, the sure ones already in it
    python3 research/wemp/breaks.py close DIR NAME TIME   # one place closer up, in the recording whose name has NAME in it: every
                                                          # word with its time, and how loud the voices and the rest are; or, of
                                                          # 18:12-18:48, its quiet spells, however short, after a finished line
    python3 research/wemp/breaks.py hear PLACES.txt       # a round of more places to hear as closely, a line a recording
    python3 research/wemp/breaks.py pick DIR PICKS.txt NEW.json   # those lines as breaks, to the hundredth of a second
    python3 research/wemp/breaks.py spell NEW.json        # a round that spells out both sides of each stop and return in NEW.json
    python3 research/wemp/breaks.py look [--all] LOG...   # that round's logs: each place where someone may be cut off; or every
                                                          # stop and return, to read, with those marked
    python3 research/wemp/breaks.py add NEW.json [DIR]    # NEW.json's recordings, put into breaks.json; and what the round in
                                                          # DIR heard of them, into what read learns from

For KOTW, week names a file for the week's recordings too, which plan is given: week 2027-01-18 WEEK.json, plan WEEK.json.

NEW.json has breaks.json's own form: {item: {file: {"d": its seconds, "set": [[stop, return], ...]}}}. A round runs on the
branch (the library survey's listen_1 on, as many as it was dealt to); what's heard goes only to the run's log.

A line of PICKS.txt is a recording's name, a colon, and its breaks in order, a time each: 14:23.2 for one with nothing to
leave out, 10:54.5>11:00.9 for one that comes back later, 0>0:36.5 for a start that's cut, 41:20.1>end for an end that is.
Each time stands for the place read shows nearest it, at the seconds given there; =9:00 is that second itself. A line of
PLACES.txt is a recording's name, or part of it, a colon, and what to hear, 18:12-18:48 and so on: a place that read has
nothing near, or whose sound it heard only one side of. That round's logs go in the same DIR as the first's. A recording
of KOTW's goes by its item and its file, item/file, since some files are named the same.

Where a break is likely is learned from the breaks already checked, so it gets better as weeks are added: each second of a
recording listened through is described by how loud it and its neighbors are, its silences, what recurs, how much it sounds
like talk or music, and what kind of line is said before and after it. Judged on days it hadn't learned from, the week of
28 December 2026's, about 25 places an hour held 9 in 10 of a day's stops and returns. Of those, heard closely, read shows
about 10 an hour, and they hold nearly 9 in 10 of the stops: it learns from every place heard near a checked break so far
(edges.json.gz). It's sure only of Limbaugh's by itself, so someone has to read the words either side of the rest. Needs
numpy and scikit-learn.
"""
import argparse
import glob
import gzip
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BREAKS, SAMPLE, LEARNED = (os.path.join(ROOT, 'research', 'wemp', n) for n in ('breaks.json', 'talk_sample.json', 'edges.json.gz'))
ROUNDS = os.path.join(ROOT, 'research', 'kotw', 'listen.json')
HEARD, POINTS, GROUPS = (os.path.join(ROOT, 'research', 'kotw', n) for n in ('heard.json', 'points.json', 'clocks_sample.json'))  # KOTW's: its breaks as read, those found, and what's measured
THROUGH = {'wemp': 'wemptalk', 'kotw': 'kotwclocks'}  # what the recordings listened through are saved as
OURS = 'wemp'  # the station whose recordings these are (--kotw: kotw)
SHOWS = ['c2c', 'deal', 'hendrie', 'imus', 'laporte', 'leykis', 'limbaugh', 'maxa', 'mitd', 'mitdbell', 'nye']
SPANS = ((-30, -12), (-12, -5), (-5, -1), (0, 2), (1, 5), (5, 12), (12, 30))  # seconds from a second: what's before it and after it
KINDS = 'brghanwcoq'  # the kinds of line the listening-through marks (research/kotw/measure.py)
LEAST = {'limbaugh': .1, 'deal': .1, 'imus': .15, 'laporte': .05, 'mitd': .02, 'mitdbell': .02, 'nye': .02}  # how likely a place has to be to be heard; .03 for the rest
SAME = ('maxa',)  # the same show clock every week, to a second or two: its earlier recordings' breaks say where to listen
BEFORE, AFTER, ENDS, LONGEST, LAP = 9, 10, 14, 38, 2  # seconds heard either side of a place, and at a recording's own start and end; the longest stretch, and what two of one place share
COST, LOAD = 1.85, 25  # seconds a second of `around` takes to hear, and an entry to begin
PAST = 24  # seconds a recording may run past the length the Archive lists
SHOWN, SURE, ONE = .07, .75, 5  # how likely a place has to be to be read, and to be picked unread; places this many seconds apart are one break's
APART = 1500  # seconds of a show with no stop that read points out: an hour with one break or none makes a long one
FEW = .25  # of the places heard that aren't a break, this many are learned from
EACH = 5  # hours of KOTW's new recordings in a group to be listened through, at most: one part of the survey
TWIN, OFTEN = .93, 3  # how closely two minutes of one recording's loudness has to follow another's to be the same audio, and in how many places: a local commercial or two is in several


def read(path):
    with (gzip.open if path.endswith('.gz') else open)(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def checked(of=None):
    """The breaks checked so far, this station's or the one named: {(item, file): {'d', 'set'}}."""
    if (of or OURS) == 'kotw':
        found = read(POINTS)
        return {tuple(k.split('/', 1)): {'d': found[k]['d'], 'set': x['set']} for k, x in read(HEARD).items() if 'set' in x and 'part' not in x and k in found}
    return {(i, f): x for i, fs in read(BREAKS).items() if i != '_' for f, x in fs.items()}


def through(of=None):
    """Every recording listened through, this station's or the one named's: {(item, file): what's known of each of its seconds}."""
    paths = sorted(glob.glob(os.path.join(ROOT, 'research', 'library', f'{THROUGH[of or OURS]}_*.json.gz')))
    return {(f['i'], f['f']): f for p in paths for f in read(p)['files'] if 'like' in f}


def called(k):
    """What a recording, (item, file), goes by in the lists read and written: its file, and on KOTW its item too."""
    return '/'.join(k) if OURS == 'kotw' else k[1]


def tag(sh):
    """A show's name in a round, which both stations' recordings go through."""
    return sh if OURS == 'kotw' else f'wemp-{sh}'


def never():
    """What tells whether a recording, (item, file), of a show and a day never airs: a day of WEMP's that isn't the show, or
    one KOTW leaves out."""
    if OURS == 'kotw':
        out = {k for k, x in read(HEARD).items() if x.get('out')}
        return lambda k, x: called(k) in out
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from wemp_weekdays import NOT_THE_SHOW
    return lambda k, x: x['dt'] in NOT_THE_SHOW.get(x['sh'], ())


def edges(x):
    """A recording's stops and returns, the ones at its own start and end left out."""
    return [t for a, b in x['set'] for t in ([a] if a > 3 else []) + ([b] if b - a > 4 and b < x['d'] - 3 else [])]


def seconds(f):
    """What's known of each second of a recording listened through, a row a second."""
    import numpy as np
    n = int(f['secs'])
    whole = lambda x: np.pad(np.array(x[:n], float), (0, max(0, n - len(x[:n]))), mode='edge')  # noqa: E731
    beside = lambda x, r, how=np.max: how(np.lib.stride_tricks.sliding_window_view(np.pad(x, r, mode='edge'), 2 * r + 1), axis=1)  # noqa: E731
    t = np.arange(n)

    def mean(x, a, b):  # of the seconds from a to b after each
        run, lo, hi = np.concatenate(([0], np.cumsum(x, dtype=float))), np.clip(t + a, 0, n), np.clip(t + b, 0, n)
        return np.where(hi > lo, (run[hi] - run[lo]) / np.maximum(1, hi - lo), 0)

    loud, low, change, mix, key, talk, song, music = (whole(x) for x in [f[k] for k in ('lv', 'lef', 'chg', 'mix', 'key')] + f['like'])
    loud -= np.median(loud)
    rows = [loud, beside(loud, 2, np.min), beside(loud, 1, np.min), change, beside(change, 1), beside(change, 3), mix, beside(mix, 2), beside(mix, 5),
            key, beside(key, 3), beside(key, 6)] + [mean(x, a, b) for x in (talk, song, music, low, loud, change) for a, b in SPANS]
    long, deep, gap, words = np.zeros((4, n))
    for a, b, d in f['sil']:  # its silences: how long and how deep
        near = slice(max(0, int(a) - 1), int(b) + 2)
        long[near], deep[near] = np.maximum(long[near], b - a), np.maximum(deep[near], -d)
    rows += [long, beside(long, 2), deep, beside(deep, 2)]
    said, last = f['say'], 0
    ends, starts = sorted(s[1] for s in said), sorted(s[0] for s in said)
    k, j = np.searchsorted(ends, t + .5) - 1, np.searchsorted(starts, t + .5)
    since = np.where(k >= 0, t + .5 - np.array([*ends, 0])[k], 60)
    until = np.where(j < len(starts), np.array([*starts, 0])[j] - t - .5, 60)
    for a, b, count, *_ in said:  # where nobody talks, and how fast they do
        if a - last > .8:
            near = slice(max(0, int(last) - 1), int(a) + 2)
            gap[near] = np.maximum(gap[near], a - last)
        words[max(0, int(a)):int(b) + 1], last = count / max(1, b - a), max(last, b)
    rows += [np.minimum(since, 60), np.minimum(until, 60), gap] + [mean(words, a, b) for a, b in ((-10, 0), (0, 10), (-30, -10), (10, 30))]
    for kind in KINDS:
        here = np.zeros(n)
        for a, b, _, kinds, *_ in said:
            if kind in kinds:
                here[max(0, min(n - 1, int(a))):int(b) + 1] = 1
        rows += [mean(here, a, b) for a, b in ((-20, 1), (-6, 1), (0, 20), (0, 6))]
    on, off, inside = np.full(n, 30.), np.full(n, 30.), np.zeros(n)
    for a, b, *_ in f.get('rec') or []:  # what's heard more than once in the recording, or in others
        on, off, inside[max(0, int(a)):int(b) + 1] = np.minimum(on, abs(t - a)), np.minimum(off, abs(t - b)), 1
    rows += [on, off, inside, mean(inside, -12, 0), mean(inside, 0, 12)]
    rows += [t / n, np.minimum(t, 3000), np.minimum(n - t, 3000), t % 3600, np.full(n, min(n, 12000))] + [np.full(n, float(f['sh'] == s)) for s in SHOWS]
    return np.stack(rows, 1).astype(np.float32)


def learned(heard, known):
    """A finder of likely breaks, learned from every recording that's been listened through and whose breaks are known."""
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    rng, rows, right = np.random.default_rng(1), [], []
    for k in known:
        if k not in heard:
            continue
        x = seconds(heard[k])
        off = np.min([abs(np.arange(len(x)) + .5 - t) for t in edges(known[k])] + [np.full(len(x), 99.)], 0)
        keep = (off <= 1.6) | (off >= 6) & (rng.random(len(x)) < .12)  # an eighth of the seconds that aren't near one is plenty
        rows.append(x[keep])
        right.append(off[keep] <= 1.6)
    return HistGradientBoostingClassifier(max_iter=220, learning_rate=.07, max_leaf_nodes=24, min_samples_leaf=25, l2_regularization=2., random_state=1).fit(
        np.concatenate(rows), np.concatenate(right))


def likely(finder, f, least, apart=9):
    """The seconds of a recording listened through where a break is that likely, none within `apart` of a likelier one."""
    import numpy as np
    p, out = finder.predict_proba(seconds(f))[:, 1], []
    for t in np.argsort(-p):
        if p[t] < least:
            break
        if all(abs(t - u) > apart for u in out):
            out.append(int(t))
    return sorted(out)


def stretches(places, secs):
    """What to hear of a recording: its own start and end, and either side of each place, in stretches of LONGEST at most."""
    out, whole = [], []
    for a, b in [(0, ENDS)] + [(max(0, t - BEFORE), t + AFTER) for t in sorted(places)] + [(secs - ENDS, secs + PAST)]:
        if whole and a <= whole[-1][1] + LAP:
            whole[-1][1] = max(b, whole[-1][1])
        else:
            whole.append([a, b])
    for a, b in whole:
        while b - a > LONGEST:
            out.append([round(a, 1), round(a + LONGEST, 1)])
            a += LONGEST - LAP
        if b - a > LAP + 1:
            out.append([round(a, 1), round(b, 1)])
    return out


def dealt(entries, shares):
    """A round's entries, [(seconds it takes, entry)], in the order that gives each share about as much to do: research/kotw/
    listen.py's share k of n hears the k-th, the k+n-th and so on."""
    hands = [[0, []] for _ in range(shares)]
    for cost, e in sorted(entries, key=lambda x: -x[0]):
        hand = min(hands, key=lambda h: h[0])
        hand[0] += cost
        hand[1].append(e)
    hands.sort(key=lambda h: -len(h[1]))
    most = len(hands[0][1])
    print(f'{sum(len(h[1]) for h in hands)} entries, about {hands[0][0] / 60:.0f} minutes a share')
    # a hand that runs out before the last of the deal hears the round's quickest entry again, so that the order holds
    spare = [min(entries, key=lambda x: x[0])[1]] * most
    return [(h[1] + spare)[k] for k in range(most) for h in hands][:max((most - 1) * shares + sum(len(h[1]) == most for h in hands), 0)]


def put(entries):
    """The entries as the last round of research/kotw/listen.json, one a line."""
    with open(ROUNDS, encoding='utf-8') as f:
        was = f.read().rstrip()
    now = was[:-len('\n]')] + ',\n[\n' + ',\n'.join(json.dumps(e, ensure_ascii=False) for e in entries) + '\n]\n]\n'
    assert json.loads(now) == [*json.loads(was), entries]
    with open(ROUNDS, 'w', encoding='utf-8') as f:
        f.write(now)


def week(monday):
    """The recordings a week plays that nobody has listened through, put into talk_sample.json, and the survey's parts for
    them. The week is drafted from those before it, and any the catalog hasn't yet are drafted first, all in a scratch copy."""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import ndlib
    run = lambda *a: subprocess.run([sys.executable, *a], check=True, stdout=subprocess.PIPE, text=True).stdout  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        cat, sample = os.path.join(tmp, 'wemp.json'), os.path.join(tmp, 'sample.json')
        for a, b in ((os.path.join(ROOT, 'catalog', 'wemp.json'), cat), (os.path.join(ROOT, 'research', 'wemp', 'clocks_sample.json'), sample)):
            shutil.copyfile(a, b)
        first, last = ndlib.date_week(ndlib.STARTS['wemp']), ndlib.date_week(monday)
        for k in range(max([first, *(ndlib.date_week(w) + 1 for w in read(cat)['weeks'])]), last + 1):
            print(run(os.path.join(ROOT, 'tools', 'wemp_week.py'), ndlib.week_date(k), '--catalog', cat, '--report', os.path.join(tmp, 'week.md'), '--drafts', os.path.join(tmp, 'drafts')).split('\n')[1])
        told = run(os.path.join(ROOT, 'research', 'wemp', 'week_plan.py'), '--week', monday, '--drafts', os.path.join(tmp, 'drafts'), '--sample', sample, '--talk', SAMPLE)
    print('to listen through:', ' '.join(p for p in json.loads(re.search(r'parts=(.*)', told)[1]) if p.startswith('wemptalk_')) or 'nothing new')


def kotw_week(monday, sample):
    """The recordings KOTW plays in a week, written to the sample named, for plan; those nobody has listened through, put at the
    end of clocks_sample.json, a station's together; and the survey's parts for them. The weeks before it that the catalog
    hasn't yet are drafted first, and count as aired."""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import ndlib
    first, had = ndlib.date_week(ndlib.STARTS['kotw']), read(os.path.join(ROOT, 'catalog', 'kotw.json'))['weeks']
    weeks = [ndlib.week_date(k) for k in range(max([first, *(ndlib.date_week(w) + 1 for w in had)]), ndlib.date_week(monday) + 1)]
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'kotw_week.py'), *weeks, '--sample', sample], check=True, stdout=subprocess.DEVNULL)
    with open(GROUPS, encoding='utf-8') as f:
        was = f.read().rstrip()
    groups, new, parts = json.loads(was)['groups'], [], set()
    at = {(x['i'], x['f']): n for n, g in enumerate(groups, 1) for x in g['files']}
    done, hours = set(through()), lambda xs: sum(y.get('to', y['d']) - y.get('from', 0) for y in xs) / 3600
    for g in read(sample)['groups']:
        for x in g['files']:
            k = (x['i'], x['f'])
            if k in at and k not in done:
                parts.add(at[k])  # measured before what each second sounds like was, or not yet
            elif k not in at:
                if not new or new[-1][0] != g['name'] or hours([*new[-1][1], x]) > EACH:
                    new.append((g['name'], []))
                new[-1][1].append(x)
                at[k] = len(groups) + len(new)
                parts.add(at[k])
    if new:
        rows = [f'{{"name":{json.dumps(name)},"hours":{round(hours(xs), 1)},"files":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in xs) + '\n]}' for name, xs in new]
        now = was.removesuffix(']}').rstrip() + ',\n' + ',\n'.join(rows) + '\n]}\n'
        assert json.loads(now)['groups'][:len(groups)] == groups and len(json.loads(now)['groups']) == len(groups) + len(new)
        with open(GROUPS, 'w', encoding='utf-8') as f:
            f.write(now)
    print('to listen through:', ' '.join(f'kotwclocks_{n}' for n in sorted(parts)) or 'nothing new')


def alike(one, other):
    """Where a recording listened through holds the same audio as another: [(second in the one, second in the other), ...], a
    place for each two minutes of it, five minutes apart, that rises and falls in loudness, second by second, as the other does."""
    import numpy as np

    def shape(x):  # each second against the half minute around it
        v = np.array(x['lv'], float)
        return v - np.convolve(np.pad(v, 15, mode='edge'), np.ones(31) / 31, mode='valid')

    a, b, out = shape(one), shape(other), []
    size, span = 1 << (len(a) + len(b)).bit_length(), 120
    whole, power = np.fft.rfft(b, size), np.concatenate(([0], np.cumsum(b * b)))
    for s in range(0, len(a) - span + 1, 300):
        piece = a[s:s + span]
        fit = np.fft.irfft(np.conj(np.fft.rfft(piece, size)) * whole, size)[:max(0, len(b) - span + 1)]
        fit = fit / np.sqrt(np.maximum(piece @ piece, 1e-6) * np.maximum(power[span:] - power[:-span], 1e-6)) if len(fit) else fit
        if len(fit) and fit.max() > TWIN:
            out.append((s, int(fit.argmax())))
    return out


def twice():
    """Two recordings of a show that hold the same audio, one of them new: the Archive has some hours under two dates, and WEMP
    would play them both. Recordings that never air are left out."""
    import edges as E
    known, heard, out, found = checked(), through(), never(), False
    its = [(k, x) for k, x in heard.items() if not out(k, x)]
    for n, (k, x) in enumerate(its):
        for j, y in its[n + 1:]:
            if x['sh'] == y['sh'] and not (k in known and j in known) and len(same := alike(x, y)) >= OFTEN:
                found = True
                print(f"{x['sh']} {x['dt']} {called(k)} and {y['dt']} {called(j)}: the same audio at", ', '.join(f'{E.stamp(a)} and {E.stamp(b)}' for a, b in same))
    if not found:
        print('no two recordings of a show hold the same audio')


def around(k, sh, spans):
    """What to hear closely of a recording as a round's entries, [(seconds it takes, entry), ...], 170 s of it in one at most."""
    out, cur = [], []
    for s in [*spans, None]:
        if cur and (s is None or sum(b - a for a, b in [*cur, s]) > 170):
            out.append((LOAD + COST * sum(b - a for a, b in cur), [tag(sh), k[0], {'file': k[1], 'around': cur}]))
            cur = []
        cur = cur + [s]
    return out


def plan(shares, sample=None):
    """A round of the likely places in every recording listened through whose breaks aren't checked and which no round has gone
    through yet; for KOTW, of the recordings of a week's sample, with the edges its own finder has too (points.json)."""
    known, heard, out, clock = checked(), through(), never(), {}
    finder = learned({**through('wemp'), **through('kotw')}, {**checked('wemp'), **checked('kotw')})
    for k, x in known.items():
        if k in heard and heard[k]['sh'] in SAME:
            clock.setdefault(heard[k]['sh'], []).extend(edges(x))
    # one gone through has been heard to its end, and past it
    asked = {(e[1], e[2]['file']) for r in read(ROUNDS) for e in r if e[0] == tag(e[0].removeprefix('wemp-')) and any(b > heard.get((e[1], e[2]['file']), {'secs': 1e9})['secs'] + PAST / 2 for _, b in e[2].get('around', ()))}
    week = {(x['i'], x['f']) for g in read(sample)['groups'] for x in g['files']} if sample else set(heard)
    found, entries = read(POINTS) if OURS == 'kotw' else {}, []
    if missing := week - set(heard) - set(known):
        print('not listened through:', ', '.join(called(k) for k in sorted(missing)))
    for k, x in heard.items():
        if k not in week or k in known or k in asked or out(k, x):
            continue
        its = clock.get(x['sh']) or likely(finder, x, LEAST.get(x['sh'], .03))
        its = [*its, *(t for t in edges({'d': x['secs'], 'set': found.get(called(k), {}).get('cut', [])}) if all(abs(t - u) > 4 for u in its))]
        entries += around(k, x['sh'], stretches(its, x['secs']))
    if not entries:
        print('nothing to hear: every recording listened through has its breaks checked, or is in a round already')
        return
    put(dealt(entries, shares))


def hear(path, shares):
    """PLACES.txt's lines as a round of their own."""
    import edges as E
    heard, entries = through(), []
    with open(path, encoding='utf-8') as f:
        for line in filter(None, map(str.strip, f)):
            name, _, spans = line.rpartition(': ')
            its = [k for k in heard if name in called(k)]
            if len(its) != 1:
                sys.exit(f'{name}: {len(its)} recordings listened through have that in their names')
            spans = [[E.clock(t) for t in s.split('-')] for s in spans.split()]
            if long := [s for s in spans if not 0 < s[1] - s[0] <= LONGEST]:
                sys.exit(f'{name}: from a second to a later one, {LONGEST} s apart at most, not {long}')
            entries += around(its[0], heard[its[0]]['sh'], spans)
    put(dealt(entries, shares))


def logs(run, folder):
    """The logs of a round's finished shares, through GitHub's own tool, a file a share."""
    import subprocess
    ask = lambda path: subprocess.run(['gh', 'api', f'repos/{{owner}}/{{repo}}/actions/{path}'], capture_output=True, check=True, cwd=ROOT).stdout  # noqa: E731
    os.makedirs(folder, exist_ok=True)
    shares = [j for j in json.loads(ask(f'runs/{run}/jobs?per_page=100'))['jobs'] if 'listen_' in j['name']]
    for j in shares:
        if j['status'] == 'completed':
            with open(os.path.join(folder, f"{j['id']}.log"), 'wb') as f:
                f.write(ask(f"jobs/{j['id']}/logs"))
    print(sum(j['conclusion'] == 'success' for j in shares), 'of', len(shares), 'shares done', *[f"{j['name']}: {j['conclusion']}" for j in shares if j['conclusion'] not in ('success', None)])


def near(folder):
    """What a round's logs in a folder heard of each recording listened through: {(item, file): [(stretch, its places)]}, in
    order. A log cuts a long name short."""
    import edges as E
    names, out = list(through()), {}
    for x in E.heard(sorted(glob.glob(os.path.join(folder, '*.log')))):
        if k := next((k for k in names if k[0] == x['key'][0] and k[1].startswith(x['key'][1])), None):
            out.setdefault(k, []).append((x, E.places(x)))
    return {k: sorted(v, key=lambda s: s[0]['a']) for k, v in out.items()}


def sure(rounds):
    """How likely each place near()'s rounds heard is a stop, and a return: {(item, file): [(place, stretch, stop, return)]},
    a place heard twice taken once, as learned from every place in edges.json.gz."""
    import edges as E
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    rows = read(LEARNED)['rows']
    x, own = np.array([r[3] for r in rows], np.float32), np.array([r[1] or r[2] for r in rows], bool)
    how = []
    for what in (1, 2):
        finder = HistGradientBoostingClassifier(max_iter=200, learning_rate=.06, max_leaf_nodes=15, min_samples_leaf=12, l2_regularization=1., random_state=0)
        how.append(finder.fit(x, np.array([r[what] for r in rows], bool), sample_weight=np.where(own, 1, 1 / FEW)))
    out = {}
    for k, its in rounds.items():
        got = []
        for s, ps in its:
            if ps:
                stop, back = (h.predict_proba(np.array([E.measures(s, p, ps) for p in ps], np.float32))[:, 1] for h in how)
                got += [(p, s, float(a), float(b)) for p, a, b in zip(ps, stop, back, strict=True) if not any(abs(q['a'] - p['a']) < .1 for q, *_ in got)]
        out[k] = sorted(got, key=lambda g: g[0]['a'])
    return out


def show(folder, picks):
    """Each recording's likely places to read, and picks: a line each, with the sure ones."""
    if os.path.exists(picks):
        sys.exit(f'{picks} is there already: name another, so that no line put right in it is lost')
    import edges as E
    rounds, heard, lines = near(folder), through(), []
    for k, places in sorted(sure(rounds).items(), key=lambda kv: (heard[kv[0]]['sh'], heard[kv[0]]['dt'] or '', kv[0])):
        f, taken = heard[k], []
        for g in sorted(places, key=lambda g: -max(g[2:])):  # the likeliest of each few seconds
            if max(g[2:]) >= SHOWN and not any(abs(g[0]['a'] - h[0]['a']) < ONE for h in taken):
                taken.append(g)
        taken.sort(key=lambda g: g[0]['a'])
        print(f"\n== {f['sh']} {f['dt'] or ''} {called(k)} {E.stamp(f['secs'])}")
        words = [w for s, _ in rounds[k] for w in s['w']]
        print('   opens:', ' '.join(str(w[2]) for w in words[:12]), '| ends:', ' '.join(str(w[2]) for w in words[-14:]), f"@ {E.stamp(words[-1][1])}" if words else '')
        mine, last = [], 0
        for p, s, a, b in taken:
            stop, back = E.settle(s, p)
            if min(a, b) >= SURE:
                mine.append(E.stamp(stop))
            before, after = E.said(s, p)
            print(f"  {'*' if min(a, b) >= SURE else ' '} {a:.2f}/{b:.2f} {E.stamp(stop):>9}>{E.stamp(back)} {'quiet' if p['quiet'] else 'join '} {p['b'] - p['a']:4.1f} s, nobody for {p['gone']:.1f}+{p['next']:.1f}{' THROUGH' if p['through'] else ''}, "
                  f"music {p['mb']}/{p['ma']} | {before[-60:]} || {after[:60]}")
            if a >= .3:
                if stop - last > APART:
                    print(f'    ({(stop - last) / 60:.0f} minutes with no likely stop before this one)')
                last = back
        if f['secs'] - last > APART:
            print(f"    ({(f['secs'] - last) / 60:.0f} minutes with no likely stop to the end)")
        lines.append(f"{called(k)}: {' '.join(mine)}")
    with open(picks, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'\n{len(lines)} recordings; {picks} has a line for each')


def close(folder, name, *times):
    """The words and the levels around each of these times, in the recording whose name has name in it; of a time to a time, its
    quiet spells."""
    import edges as E
    rounds = {k: v for k, v in near(folder).items() if name in called(k)}
    for k, its in rounds.items():
        for t in times:
            first, last = E.clock(t.split('-')[0]), E.clock(t.split('-')[-1])
            xs = [s for s, _ in its if s['a'] <= last and first <= s['b']]
            print(f'\n== {called(k)} {t}' + ('' if xs else ': not heard'))
            if xs and last > first:
                print('\n'.join(dict.fromkeys(line for x in xs for line in E.spells(x, first, last))))
            elif xs:
                print('\n'.join(E.closer(max(xs, key=lambda x: min(E.clock(t) - x['a'], x['b'] - E.clock(t))), E.clock(t))))


def pairs(times, places, secs):
    """A line of PICKS.txt's times as breaks, [[stop, return], ...]: each time stands for the place nearest it, of [(stop,
    return), ...], a stop by its stop and a return by its return; secs is how long the recording is."""
    import edges as E

    def nearest(time, side):
        at = E.clock(time)
        got = min(places, key=lambda p: abs(p[side] - at))
        assert abs(got[side] - at) <= .6, f'nothing within 0.6 s of {time}'
        return got

    def one(time, side):
        return (0, 0) if time == '0' else (secs, secs) if time == 'end' else (E.clock(time[1:]),) * 2 if time[0] == '=' else nearest(time, side)

    out = []
    for time in times.split():
        stop, _, back = time.partition('>')
        out.append([one(stop, 0)[0], one(back, 1)[1] if back else one(stop, 0)[1]])
    return out


def pick(folder, picks, path):
    """PICKS.txt's lines as NEW.json's breaks, each at the seconds of the place nearest it."""
    import edges as E
    rounds, heard, out = near(folder), through(), {}
    with open(picks, encoding='utf-8') as f:
        lines = [re.match(r'(.*\.\w+):(?: (.*))?$', line.strip()).groups('') for line in f if line.strip()]
    for name, times in lines:
        k = next(k for k in rounds if called(k) == name)
        secs = heard[k]['secs']
        try:
            its = pairs(times, [E.settle(s, p) for s, ps in rounds[k] for p in ps], secs)
        except AssertionError as why:
            sys.exit(f'{name}: {why}')
        out.setdefault(k[0], {})[k[1]] = {'d': secs, 'set': its}
        ends = [0, *(t for p in its for t in p), secs]
        long = max(b - a for a, b in zip(ends[::2], ends[1::2], strict=True))
        print(f"{name}: {len(its)} breaks{f', {long / 60:.0f} MINUTES WITH NO STOP' if long > APART else ''}")
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


def learn(folder, path):
    """What a round heard of NEW.json's recordings, put with what read learns from: each place's measures, and whether the show
    stops there or comes back; of the places that are neither, FEW."""
    import edges as E
    import numpy as np
    heard, rng, rows = through(), np.random.default_rng(1), read(LEARNED)['rows'] if os.path.exists(LEARNED) else []
    new = {(i, f): x for i, fs in read(path).items() if i != '_' for f, x in fs.items()}
    for k, its in near(folder).items():
        if k not in new:
            continue
        for s, ps in its:
            for p in ps:
                at = lambda t, p=p: p['a'] - .3 <= t <= p['b'] + .3  # noqa: E731
                stop, back = any(a > .05 and at(a) for a, _ in new[k]['set']), any(b < new[k]['d'] - .05 and at(b) for _, b in new[k]['set'])
                if stop or back or rng.random() < FEW:
                    rows.append([f"{heard[k]['sh']}/{heard[k]['dt']}", int(stop), int(back), E.measures(s, p, ps)])
    text = json.dumps({'rows': rows}, separators=(',', ':')).replace('.0,', ',').replace('.0]', ']')
    with open(LEARNED, 'wb') as f:
        f.write(gzip.compress(text.encode(), 9, mtime=0))
    print(len(rows), 'places to learn from')


def spell(path, shares):
    heard, entries = through(), []
    for i, fs in read(path).items():
        for f, x in fs.items():
            ask = [[t, k] for a, b in x['set'] for t, k in ((a, 'stop'), (b, 'return')) if (t > .05 if k == 'stop' else t < x['d'] - .05)]
            entries.append((LOAD + 2.2 * len(ask), [tag(heard[i, f]['sh']), i, {'file': f, 'spelled': ask}]))
    put(dealt(entries, shares))


def look(paths, every=False):
    """Each stop or return that a word seems to run through, or where the voice is up to it and past it with no fall in level;
    or every one, those marked. The words either side come with how far from it the last one ends and the next one starts."""
    word = lambda ws: ' '.join(f"{w[2]}{'' if w[3] >= 60 else '?'}" for w in ws)  # noqa: E731
    away = lambda t: f'{t / 100:+.2f}'  # noqa: E731
    count, name, last = 0, '', None
    for p in paths:
        with open(p, encoding='utf-8', errors='replace') as f:
            lines = [re.sub(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ', '', line.rstrip('\n')) for line in f]
        for line in lines:
            if line.startswith('## '):
                name = line[3:]
            m = re.match(r'\[(\d+:[\d.]+) (stop|return) spelled\] (\{.*)', line)
            if not m:
                continue
            at, kind, d = m[1], m[2], json.loads(m[3])
            count += 1
            level, mid = d['l'], len(d['l']) // 2
            usual = lambda a, b: statistics.median(level[max(0, mid + round(a * 50)):mid + round(b * 50)] or [99])  # noqa: E731, B023
            lull = max(sum(level[k:k + 4]) / 4 for k in range(mid - 6, mid + 2)) - (usual(-2.5, -.4) if kind == 'stop' else usual(.3, 2.5))  # decibels the quietest 0.08 s there is under what's around
            words = [w for w in d['s'] if len(w[2]) > 1 or w[3] >= 60]
            across = [w for w in words if w[0] < -6 and w[1] > 6 and w[3] >= 30]
            before, after = [w for w in words if w[1] <= 6], [w for w in words if w[0] >= -6]
            doubt = across or lull < 12 and kind == 'stop' and after and after[0][0] < 50
            if doubt or every:
                if name != last:
                    print('==', name[:110])
                    last = name
                print(f"{'*' if doubt else ' '}{at:>9} {kind:6} {lull:4.0f} dB | {word(before[-7:])[-60:]:>60} {away(before[-1][1]) if before else '':>5} || "
                      f"{away(after[0][0]) if after else '':>5} {word(after[:7])[:50]}{'  ACROSS IT: ' + word(across) if across else ''}")
    print(count, 'stops and returns spelled out')


def add(path):
    row, num = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': ')), lambda t: int(t) if t == int(t) else round(t, 2)  # noqa: E731
    new = read(path)
    for fs in new.values():
        for f, x in fs.items():
            flat = [t for pair in x['set'] for t in pair]
            assert flat == sorted(flat) and (not flat or 0 <= flat[0] and flat[-1] <= x['d']), f'{f}: its breaks aren’t in order, or run past its end'
    if OURS == 'kotw':  # what else is settled about a recording stays; its breaks as they were found, or read in part, don't
        heard = read(HEARD)
        for i, fs in new.items():
            for f, x in fs.items():
                was = {k: v for k, v in heard.get(f'{i}/{f}', {}).items() if k not in ('set', 'cut', 'part', 'end')}
                heard[f'{i}/{f}'] = {'set': [[float(round(t, 2)) for t in pair] for pair in x['set']], **was}
        with open(HEARD, 'w', encoding='utf-8') as f:
            f.write('{\n' + ',\n'.join(f' {row(k)}: {row(x)}' for k, x in sorted(heard.items())) + '\n}\n')
        print(len(heard), 'recordings in heard.json; now python3 tools/kotw_points.py --write')
        return
    all_ = read(BREAKS)
    for i, fs in new.items():
        for f, x in fs.items():
            all_.setdefault(i, {})[f] = {'d': num(x['d']), 'set': [[num(a), num(b)] for a, b in x['set']]}
    items = [f' {row(i)}: {{\n' + ',\n'.join(f'  {row(f)}: {row(x)}' for f, x in sorted(fs.items())) + '\n }' for i, fs in sorted(all_.items()) if i != '_']
    with open(BREAKS, 'w', encoding='utf-8') as f:
        f.write(f'{{\n "_": {row(all_["_"])},\n' + ',\n'.join(items) + '\n}\n')
    print(sum(len(fs) for i, fs in all_.items() if i != '_'), 'recordings in breaks.json')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('do', choices=('week', 'twice', 'plan', 'logs', 'read', 'close', 'hear', 'pick', 'spell', 'look', 'add'))
    ap.add_argument('files', nargs='*')
    ap.add_argument('--shares', type=int, default=14, help='survey parts to deal the round to, up to 20')
    ap.add_argument('--all', action='store_true', help='look: every stop and return, those where someone may be cut off marked')
    ap.add_argument('--kotw', action='store_true', help="KOTW's recordings, not WEMP's")
    a = ap.parse_args()
    OURS = 'kotw' if a.kotw else 'wemp'
    wants = {'week': (1 + a.kotw,), 'twice': (0,), 'plan': (a.kotw,), 'logs': (2,), 'read': (2,), 'close': range(3, 99), 'hear': (1,), 'pick': (3,), 'spell': (1,), 'add': (1, 2)}
    if a.do in wants and len(a.files) not in wants[a.do]:
        sys.exit(f'{a.do}: see the top of this file for what to name')
    if a.do == 'week':
        (kotw_week if a.kotw else week)(*a.files)
    elif a.do == 'twice':
        twice()
    elif a.do == 'plan':
        plan(a.shares, *a.files)
    elif a.do == 'look':
        look(a.files, a.all)
    elif a.do == 'close':
        close(*a.files)
    elif a.do in ('hear', 'spell'):
        {'hear': hear, 'spell': spell}[a.do](a.files[0], a.shares)
    elif a.do == 'add':
        add(a.files[0])
        if a.files[1:]:
            learn(a.files[1], a.files[0])
    else:
        {'logs': logs, 'read': show, 'pick': pick}[a.do](*a.files)
