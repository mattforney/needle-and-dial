#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""research/wemp/breaks.py: what's heard of a recording is every likely place and its own start and end, in stretches short
enough and overlapping; a round is dealt so that research/kotw/listen.py's shares have about as much to do each; breaks
put into breaks.json leave the rest as it was, and ones out of order are refused; and a stop with a word across it, or one
the voice runs on past, is shown, and one in a silence isn't.  python3 research/wemp/test_breaks.py
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import breaks as B  # noqa: E402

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

print('breaks: ' + (f'{len(fails)} WRONG' if fails else 'all held'))
sys.exit(1 if fails else 0)
