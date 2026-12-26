#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""research/wemp/breaks.py: what's heard of a recording is every likely place and its own start and end, in stretches short
enough and overlapping; a round is dealt so that research/kotw/listen.py's shares have about as much to do each; breaks
put into breaks.json leave the rest as it was, and ones out of order are refused; a stop with a word across it, or one
the voice runs on past, is shown, and one in a silence isn't; and in a stretch heard closely (research/wemp/edges.py) a
silence between two tunes and a cut from one to another are found, at their seconds, with the words either side, a time
written down stands for the nearest of them, and a pause too short to be one is listed after a finished line; more places
can be asked for, by a recording's name; two recordings of a show that hold the same audio are named; and KOTW's breaks go
into its heard.json, by item and file, and leave what else is settled there.  Needs numpy.
python3 research/wemp/test_breaks.py
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breaks as B  # noqa: E402
import edges as E  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print('FAIL', msg)


def said(do, *a):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        do(*a)
    return out.getvalue()


# What to hear
got = B.stretches([5, 700, 712, 1000], 1200)
check(got[0] == [0, 15] and got[-1] == [1186, 1224], f'its start, with a place near it, and its end, and past it: {got}')
check([691, 722] in got and [991, 1010] in got, f'two places near each other are one stretch: {got}')
long = B.stretches(range(300, 400, 8), 1200)[1:-1]
check(all(b - a <= B.LONGEST for a, b in long) and all(b == c + B.LAP for (_, b), (c, _) in zip(long, long[1:], strict=False)) and long[0][0] == 291 and long[-1][1] == 406,
      f'a long one is heard a part at a time, each beginning a little before the last one ends: {long}')
check(B.edges({'d': 1000, 'set': [[0, 12.5], [300, 300.02], [500, 640], [990, 1000]]}) == [12.5, 300, 500, 640, 990], 'its stops, and its returns where something is cut out')

# Dealing a round
entries = [(cost, f'e{n}') for n, cost in enumerate([300, 280, 200, 190, 170, 90, 80, 60, 50, 40, 30])]
with contextlib.redirect_stdout(io.StringIO()):
    deal = B.dealt(entries, 3)
cost = {e: c for c, e in entries}
shares = [deal[k::3] for k in range(3)]
check(set(deal) == set(cost) and max(sum(cost[e] for e in s) for s in shares) < 1.15 * sum(cost.values()) / 3 + 300 / 3, f'every entry, each share with about as much: {shares}')
check(len({*deal}) == len(entries) and max(map(len, shares)) - min(map(len, shares)) <= 1, f'and as many: {shares}')

with tempfile.TemporaryDirectory() as tmp:
    # Into breaks.json
    B.BREAKS, was = shutil.copy(B.BREAKS, tmp), B.read(B.BREAKS)
    new = os.path.join(tmp, 'new.json')

    def put(pairs):
        with open(new, 'w', encoding='utf-8') as f:
            json.dump({'a-new-item': {'one.mp3': {'d': 1200.0, 'set': pairs}}}, f)
        return said(B.add, new)

    put([[0, 7.5], [600.123, 600.14], [1100, 1200.0]])
    now = B.read(B.BREAKS)
    check(now.pop('a-new-item') == {'one.mp3': {'d': 1200, 'set': [[0, 7.5], [600.12, 600.14], [1100, 1200]]}} and now == was, 'a recording goes in, to the hundredth, and nothing else changes')
    for wrong in ([[600, 590]], [[600, 610], [605, 700]], [[600, 1300]]):
        try:
            put(wrong)
            check(False, f'{wrong}: refused')
        except AssertionError:
            pass

    # And KOTW's, into its own list: what else was settled about a recording stays there
    B.OURS, B.HEARD = 'kotw', shutil.copy(B.HEARD, tmp)
    with open(B.HEARD, encoding='utf-8') as f:
        text = f.read()
    was = json.loads(text)
    one = next(k for k, x in was.items() if 'cut' in x and '/' not in k.split('/', 1)[1])
    was[one].update({'own': 27000, 'part': True, 'at': [[70.0, None]]})
    with open(B.HEARD, 'w', encoding='utf-8') as f:
        json.dump(was, f)
    with open(new, 'w', encoding='utf-8') as f:
        json.dump({'a-new-item': {'one.mp3': {'d': 1200.0, 'set': []}}, one.split('/')[0]: {one.split('/')[1]: {'d': 9000.0, 'set': [[0, 7.5], [600.123, 600.14]]}}}, f)
    said(B.add, new)
    now, rest = B.read(B.HEARD), {k: v for k, v in was.items() if k != one}
    check(now.pop('a-new-item/one.mp3') == {'set': []}, 'one with no break of its own to stop at')
    check(now.pop(one) == {'set': [[0.0, 7.5], [600.12, 600.14]], 'own': 27000, 'at': [[70.0, None]]} and now == rest, f'its breaks as read take the place of those found, and the rest stays: {one}')
    with open(B.HEARD, encoding='utf-8') as f:
        lines = f.read().split('\n')
    check(all(line in lines or line + ',' in lines or line.removesuffix(',') in lines or line.startswith(f' {json.dumps(one, ensure_ascii=False)}') for line in text.split('\n')), 'and every other line as it was')
    B.OURS = 'wemp'

    # Spelled out: levels are decibels under full scale, a fiftieth of a second each, 3 s either side
    level = lambda gap: [20] * (150 - gap) + [60] * (2 * gap) + [20] * (150 - gap)  # noqa: E731
    edge = lambda at, kind, words, gap: f'2026-12-24T23:00:00.0000000Z [{at} {kind} spelled] ' + json.dumps({'s': words, 'c': [], 'l': level(gap)})  # noqa: E731
    log = os.path.join(tmp, 'log')
    with open(log, 'w', encoding='utf-8') as f:
        f.write('\n'.join(['2026-12-24T23:00:00.0000000Z ## wemp-nye | item | one.mp3',
                           edge('1:00.00', 'stop', [[-60, -10, 'BREAK', 90], [90, 130, 'HELLO', 90]], 10),   # a finished line, in a silence
                           edge('2:00.00', 'stop', [[-60, -20, 'THE', 90], [-10, 40, 'KINGDOM', 90]], 0),    # through a word
                           edge('3:00.00', 'stop', [[-60, -4, 'OF', 90], [10, 40, 'NYE', 90]], 0),           # and between two
                           edge('4:00.00', 'return', [[-90, -70, 'BYE', 90], [12, 60, 'WELCOME', 90]], 0)]))  # right before a word
    shown = said(B.look, [log])
    check('2:00.00' in shown and 'KINGDOM' in shown.split('ACROSS IT:')[1].splitlines()[0], f'a word across it: {shown}')
    check('3:00.00' in shown and '1:00.00' not in shown and '4:00.00' not in shown and '4 stops and returns' in shown, f'the voice running on, and no other: {shown}')
    shown = said(lambda: B.look([log], every=True)).splitlines()
    check([line[:1] for line in shown[1:5]] == [' ', '*', '*', ' '], f'or all of them, those two marked: {shown}')
    check('BREAK -0.10 || +0.90 HELLO' in shown[1], f'with how near the words come: {shown[1]}')

    # Heard closely: from 100 s into a recording, someone talks for 6 s, a tune plays for 3, nothing for 0.6, another tune for
    # 5.4 until it's cut into a third, and 3 s on someone talks again over that
    rng = np.random.default_rng(1)
    tunes = {(6, 9): range(4, 12), (9.6, 15): range(16, 26), (15, 24): range(8, 30, 3)}
    voices, rest = np.zeros((24 * E.COLUMNS, E.BANDS), int), np.zeros((24 * E.COLUMNS, E.BANDS), int)
    v, m = [np.full(24 * E.FRAMES, 80) for _ in 'vm']
    for a, b in ((0, 6), (18, 24)):
        voices[a * E.COLUMNS:b * E.COLUMNS, 3:20] = 40 + rng.integers(0, 6, ((b - a) * E.COLUMNS, 17))
        v[a * E.FRAMES:b * E.FRAMES] = 22 + rng.integers(0, 3, (b - a) * E.FRAMES)
    for (a, b), bands in tunes.items():
        rest[round(a * E.COLUMNS):b * E.COLUMNS, list(bands)] = 44 + rng.integers(0, 3, (round((b - a) * E.COLUMNS), len(bands)))
        m[round(a * E.FRAMES):b * E.FRAMES] = 24 + rng.integers(0, 2, round((b - a) * E.FRAMES))
    m[15 * E.FRAMES:] += 5
    like = [[95, 0, 3] if t < 6 or t >= 18 else [0, 0, 97] for t in np.arange(0, 24, .25)]
    word = lambda a, b, w: [100 + a, 100 + b, w]  # noqa: E731
    drawn = lambda x: ''.join(E.SHADES[k] for k in x.flat)  # noqa: E731
    apart = {'w': [word(1, 2, "We'll"), word(2, 3, 'be'), word(3, 4, 'right'), word(4, 5.9, 'back.'), word(18.1, 19, 'Welcome'), word(19, 20, 'back.')], 's': [], 'v': v.tolist(), 'm': m.tolist(), 'k': like, 'a': like}
    with open(log, 'w', encoding='utf-8') as f:
        at = '2026-12-24T23:00:00.0000000Z '
        f.write(f"{at}## wemp-nye | item | The show | {'long name ' * 9} | 40:00\n{at}[1:40.00 to 2:04.00 apart] {json.dumps(apart)}\n{at}[1:40.00 to 2:04.00 voices] {drawn(voices)}\n{at}[1:40.00 to 2:04.00 rest] {drawn(rest)}\n")
    got = E.heard([log])
    check(len(got) == 1 and got[0]['sh'] == 'nye' and got[0]['key'][0] == 'item' and (got[0]['a'], got[0]['b']) == (100, 124), f"a stretch read back: {[(x['sh'], x['key'], x['a'], x['b']) for x in got]}")
    its = E.places(got[0])
    still = [p for p in its if p['quiet']]
    check(len(still) == 1 and (still[0]['a'], still[0]['b']) == (109, 109.6) and E.settle(got[0], still[0]) == (109.15, 109.54), f'the silence, and where to stop and come back in it: {still}')
    cut = [p for p in its if not p['quiet'] and abs(p['a'] - 115) <= .1]
    check(len(cut) == 1 and E.settle(got[0], cut[0]) == (114.99, 115.01), f"the cut, to a hundredth either side: {[(p['a'], E.settle(got[0], p)) for p in its if not p['quiet']]}")
    check(E.said(got[0], still[0]) == ("We'll be right back.", 'Welcome back.') and still[0]['gone'] > 2.5 and 8 < still[0]['next'] < 9, f'and what is said either side of it: {E.said(got[0], still[0])}, {still[0]}')
    lines = E.closer(got[0], 118.3, .6)
    check(lines == ['Welcome<1:58.10>', '   1:57.72 voices 80 80 22 23 22 22 22 22 23', '             rest 29 29 29 30 29 29 29 29 29'], f'one moment closer up, its words and its levels: {lines}')
    faint = {**got[0], 'v': got[0]['v'].copy(), 'm': got[0]['m'].copy()}
    for t in (19 * E.FRAMES, 20 * E.FRAMES):  # a pause of 0.12 s after a word, and one after the line it's in
        faint['v'][t:t + 3], faint['m'][t:t + 3] = 80, 34
    lines = E.spells(faint, 108, 124)
    check([line.split(',')[0] + line[line.index(' |'):] for line in lines] == ["1:49.00 to 1:49.60 | We'll be right back. || Welcome back.", '2:00.00 to 2:00.12 | Welcome back. || '], f'its quiet spells, a short one only after a finished line: {lines}')
    check([p['a'] for p in E.places(faint) if p['quiet']] == [109], 'too faint a one to be a place by itself')
    check({len(E.measures(got[0], p, its)) for p in its} == {20 + 4 * len(E.CUES) + len(E.SHOWS)}, 'as many measures of each')

    # The same audio under two dates: 25 minutes of the first are in the second, louder, and none of either is in the third
    loud = np.random.default_rng(2).normal(20, 4, (3, 2400))
    loud[1, 300:1800] = loud[0, 600:2100] + 6
    B.through = lambda: {('item', f'{n}.mp3'): {'sh': 'nye', 'dt': f'2001-01-0{n}', 'lv': x.tolist()} for n, x in enumerate(loud, 1)}
    B.checked = dict
    found = said(B.twice)
    check(found.startswith('nye 2001-01-01 1.mp3 and 2001-01-02 2.mp3: the same audio at 10:00.00 and 5:00.00, 15:00.00 and 10:00.00') and len(found.splitlines()) == 1, f'the two that hold the same audio, and where: {found}')
    B.checked = lambda: dict.fromkeys(B.through())
    check(said(B.twice).startswith('no two'), 'and not again once both are in breaks.json')

    # More to hear
    B.ROUNDS, places = os.path.join(tmp, 'listen.json'), os.path.join(tmp, 'places.txt')
    B.through = lambda: {('item', f'The show, {n}.mp3'): {'sh': 'nye'} for n in ('one', 'two')}

    def ask(line):
        with open(B.ROUNDS, 'w', encoding='utf-8') as f:
            f.write('[\n[\n["wemp-nye", "item", {"file": "The show, one.mp3", "words": [60]}]\n]\n]\n')
        with open(places, 'w', encoding='utf-8') as f:
            f.write(line + '\n')
        said(B.hear, places, 1)
        return B.read(B.ROUNDS)[1]

    mine = ask('one.mp3: 1:00-1:30 10:00-10:38 20:00-20:38 30:00-30:38 40:00-40:20.5')
    check(sorted((e[0], e[1], e[2]['file'], e[2]['around']) for e in mine) == [
        ('wemp-nye', 'item', 'The show, one.mp3', [[60, 90], [600, 638], [1200, 1238], [1800, 1838], [2400, 2420.5]])], f'as a round of its own: {mine}')
    mine = ask('two: 1:00-1:38 10:00-10:38 20:00-20:38 30:00-30:38 40:00-40:20')
    check(sorted(e[2]['around'] for e in mine) == [[[60, 98], [600, 638], [1200, 1238], [1800, 1838]], [[2400, 2420]]], f'no more than an entry should hold: {mine}')
    for wrong in ('The show: 1:00-1:30', 'three: 1:00-1:30', 'one: 1:00-1:39', 'one: 1:30-1:00'):
        try:
            ask(wrong)
            check(False, f'{wrong}: refused')
        except SystemExit:
            pass

    # A line of times
    spots = [(109.15, 109.54), (114.99, 115.01), (300, 300.02)]
    check(B.pairs('1:49.2 1:55>5:00.1', spots, 400) == [[109.15, 109.54], [114.99, 300.02]], f"a time stands for the place nearest it: {B.pairs('1:49.2 1:55>5:00.1', spots, 400)}")
    check(B.pairs('0>1:49.5 =3:20>=3:21.5 5:00>end', spots, 400) == [[0, 109.54], [200, 201.5], [300, 400]], 'or the start, the end or a second of its own')
    try:
        B.pairs('2:30', spots, 400)
        check(False, 'a time with nothing near it is refused')
    except AssertionError:
        pass

print('breaks: ' + (f'{len(fails)} WRONG' if fails else 'all held'))
sys.exit(1 if fails else 0)
