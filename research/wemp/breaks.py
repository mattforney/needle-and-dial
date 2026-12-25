#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where WEMP's shows take their breaks, for research/wemp/breaks.json (docs/weekly.md, "Where its shows stop"): from a
week's recordings listened through (research/library/wemptalk_<n>.json.gz) to each stop and return, checked.

    python3 research/wemp/breaks.py plan [--shares 14]    # the likely places in every recording listened through and not in
                                                          # breaks.json yet, as a round for the end of research/kotw/listen.json
    python3 research/wemp/breaks.py spell NEW.json        # a round that spells out both sides of each stop and return in NEW.json
    python3 research/wemp/breaks.py look LOG...           # that round's logs: each place where someone may be cut off
    python3 research/wemp/breaks.py add NEW.json          # NEW.json's recordings, put into breaks.json

NEW.json has breaks.json's own form: {item: {file: {"d": its seconds, "set": [[stop, return], ...]}}}. A round runs on the
branch (the library survey's listen_1 on, as many as it was dealt to); what's heard goes only to the run's log.

Where a break is likely is learned from the breaks already checked, so it gets better as weeks are added: each second of a
recording listened through is described by how loud it and its neighbors are, its silences, what recurs, how much it sounds
like talk or music, and what kind of line is said before and after it. Judged on days it hadn't learned from, the week of
28 December 2026's, about 25 places an hour held 9 in 10 of a day's stops and returns. Needs numpy and scikit-learn.
"""
import argparse
import glob
import gzip
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BREAKS, SAMPLE = (os.path.join(ROOT, 'research', 'wemp', n) for n in ('breaks.json', 'talk_sample.json'))
THROUGH, ROUNDS = os.path.join(ROOT, 'research', 'library', 'wemptalk_*.json.gz'), os.path.join(ROOT, 'research', 'kotw', 'listen.json')
SHOWS = ['c2c', 'deal', 'hendrie', 'imus', 'laporte', 'leykis', 'limbaugh', 'maxa', 'mitd', 'mitdbell', 'nye']
SPANS = ((-30, -12), (-12, -5), (-5, -1), (0, 2), (1, 5), (5, 12), (12, 30))  # seconds from a second: what's before it and after it
KINDS = 'brghanwcoq'  # the kinds of line the listening-through marks (research/kotw/measure.py)
LEAST = {'limbaugh': .1, 'deal': .1, 'imus': .15, 'laporte': .05, 'mitd': .02, 'mitdbell': .02, 'nye': .02}  # how likely a place has to be to be heard; .03 for the rest
SAME = ('maxa',)  # the same show clock every week, to a second or two: its earlier recordings' breaks say where to listen
BEFORE, AFTER, ENDS, LONGEST, LAP = 9, 10, 14, 38, 2  # seconds heard either side of a place, and at a recording's own start and end; the longest stretch, and what two of one place share
COST, LOAD = 1.85, 25  # seconds a second of `around` takes to hear, and an entry to begin
PAST = 24  # seconds a recording may run past the length the Archive lists


def read(path):
    with (gzip.open if path.endswith('.gz') else open)(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def checked():
    """The breaks checked so far: {(item, file): {'d', 'set'}}."""
    return {(i, f): x for i, fs in read(BREAKS).items() if i != '_' for f, x in fs.items()}


def through():
    """Every recording listened through: {(item, file): what's known of each of its seconds}."""
    return {(f['i'], f['f']): f for p in sorted(glob.glob(THROUGH)) for f in read(p)['files'] if 'like' in f}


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


def plan(shares):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from wemp_weekdays import NOT_THE_SHOW  # days that never air
    known, heard = checked(), through()
    finder, clock = learned(heard, known), {}
    for k, x in known.items():
        if k in heard and heard[k]['sh'] in SAME:
            clock.setdefault(heard[k]['sh'], []).extend(edges(x))
    entries = []
    for (i, f), x in heard.items():
        if (i, f) in known or x['dt'] in NOT_THE_SHOW.get(x['sh'], ()):
            continue
        cur = []
        for s in [*stretches(clock.get(x['sh']) or likely(finder, x, LEAST.get(x['sh'], .03)), x['secs']), None]:
            if cur and (s is None or sum(b - a for a, b in [*cur, s]) > 170):
                entries.append((LOAD + COST * sum(b - a for a, b in cur), [f"wemp-{x['sh']}", i, {'file': f, 'around': cur}]))
                cur = []
            cur = cur + [s]
    if not entries:
        print('nothing to hear: every recording listened through is in breaks.json')
        return
    put(dealt(entries, shares))


def spell(path, shares):
    heard, entries = through(), []
    for i, fs in read(path).items():
        for f, x in fs.items():
            ask = [[t, k] for a, b in x['set'] for t, k in ((a, 'stop'), (b, 'return')) if (t > .05 if k == 'stop' else t < x['d'] - .05)]
            entries.append((LOAD + 2.2 * len(ask), [f"wemp-{heard[i, f]['sh']}", i, {'file': f, 'spelled': ask}]))
    put(dealt(entries, shares))


def look(paths):
    """Each stop or return that a word seems to run through, or where the voice is up to it and past it with no fall in level."""
    word = lambda ws: ' '.join(f"{w[2]}{'' if w[3] >= 60 else '?'}" for w in ws)  # noqa: E731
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
            if across or lull < 12 and kind == 'stop' and after and after[0][0] < 50:
                if name != last:
                    print('==', name[:110])
                    last = name
                print(f"{at:>9} {kind:6} {lull:4.0f} dB | {word(before[-7:])[-60:]:>60} || {word(after[:7])[:50]}{'  ACROSS IT: ' + word(across) if across else ''}")
    print(count, 'stops and returns spelled out')


def add(path):
    row, num = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': ')), lambda t: int(t) if t == int(t) else round(t, 2)  # noqa: E731
    all_ = read(BREAKS)
    for i, fs in read(path).items():
        for f, x in fs.items():
            flat = [t for pair in x['set'] for t in pair]
            assert flat == sorted(flat) and 0 <= flat[0] and flat[-1] <= x['d'], f'{f}: its breaks aren’t in order, or run past its end'
            all_.setdefault(i, {})[f] = {'d': num(x['d']), 'set': [[num(a), num(b)] for a, b in x['set']]}
    items = [f' {row(i)}: {{\n' + ',\n'.join(f'  {row(f)}: {row(x)}' for f, x in sorted(fs.items())) + '\n }' for i, fs in sorted(all_.items()) if i != '_']
    with open(BREAKS, 'w', encoding='utf-8') as f:
        f.write(f'{{\n "_": {row(all_["_"])},\n' + ',\n'.join(items) + '\n}\n')
    print(sum(len(fs) for i, fs in all_.items() if i != '_'), 'recordings in breaks.json')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('do', choices=('plan', 'spell', 'look', 'add'))
    ap.add_argument('files', nargs='*')
    ap.add_argument('--shares', type=int, default=14, help='survey parts to deal the round to, up to 20')
    a = ap.parse_args()
    if a.do == 'plan':
        plan(a.shares)
    elif a.do == 'look':
        look(a.files)
    elif len(a.files) != 1:
        sys.exit(f'{a.do}: name one file')
    elif a.do == 'spell':
        spell(a.files[0], a.shares)
    else:
        add(a.files[0])
