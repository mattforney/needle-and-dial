#!/usr/bin/env python3
"""tools/wemp_points.py: a show's recordings on its own points, Rush Limbaugh's from the stings under his voice.
  - a file's segments end where its stings end; the sting closing the file is its end, not a break; a weak match is
    no sting;
  - the hard break follows the segment whose sting is nearest 19 minutes in;
  - an hour: the first segment from :06, the one before the hard break ending at :29:30, the hour's last at :59, the
    breaks on each side of :30 alike, and a minute at least when the talk runs long;
  - a day's pieces: each file's segments in order, whole and end to end, each due its hour's offset and more; an hour
    with no file of its own plays the first again from the top; a file not measured leaves the day on its clock.
python3 tools/test_wemp_points.py
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wemp_points as P  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print('FAIL', msg)


L = 4.3  # the sting's length
# An hour's file as his 2009 ones are: stings at 11:43, 19:02, 33:01 and 36:20, and one closing the file at its end
secs = 2215.8
peaks = [[703.5, 0.86, 40], [1142.5, 0.83, 38], [1981.6, 0.86, 41], [2180.2, 0.76, 35], [secs - L, 0.72, 33], [500.0, 0.17, 3]]
ends = P.cuts(peaks, secs, L)
check(ends == [707.8, 1146.8, 1985.9, 2184.5, 2215.8], f'the segments end where the stings do, the last with the file: {ends}')
check(P.cuts([[3.0, 0.9, 40]] + peaks, secs, L)[0] == 707.8, 'a sting at the very start is no break')
check(P.hard_of(ends, L) == 1, f'the hard break follows the sting nearest 19:00: {P.hard_of(ends, L)}')
check(P.hard_of([600.0, 1500.0, 2000.0], L) is None, 'no sting near 19:00, no hard break')

lens = [ends[0]] + [b - a for a, b in zip(ends, ends[1:], strict=False)]
due = P.hour_dues(lens, 1)
end = [d + n for d, n in zip(due, lens, strict=True)]
check(due[0] == 360, f'the first segment from :06: {due}')
check(abs(end[1] - 1770) <= 1, f'the segment before the hard break ends at :29:30: {end}')
check(abs(end[-1] - 3540) <= 1, f"the hour's last ends at :59: {end}")
gaps = [b - a for a, b in zip(end, due[1:], strict=False)]
check(all(g >= 60 for g in gaps) and max(gaps[1:]) - min(gaps[1:]) <= 2, f'the breaks after :30 alike: {gaps}')
long = P.hour_dues([1500, 900, 1000, 900], 1)  # more talk than the hour holds after :30
lend = [d + n for d, n in zip(long, [1500, 900, 1000, 900], strict=True)]
check(all(b - a >= 59 for a, b in zip(lend, long[1:], strict=False)) and lend[-1] > 3540, f'talk too long for the hour: a minute a break, and it runs on: {long}')
check(P.hour_dues([700, 400, 800], None)[0] == 360 and abs(P.hour_dues([700, 400, 800], None)[-1] + 800 - 3540) <= 1, 'no hard break: from :06 to :59')

files = [(f'h{n}.mp3', 2220, f'Friday, part {n} of 2') for n in (1, 2)]
st = ({('it', 'h1.mp3'): (secs, peaks), ('it', 'h2.mp3'): (secs, peaks[:2] + peaks[3:])}, L)
p = P.pieces('it', files, st, 3)
lines = [x['e'].split('|') for x in p]
check(len(p) == 5 + 4 + 5, f'each file in segments, the third hour the first again: {len(p)}')
check([x['due'] // 3600 for x in p] == [0] * 5 + [1] * 4 + [2] * 5, f"each segment in its hour: {[x['due'] for x in p]}")
for f in ('h1.mp3', 'h2.mp3'):
    seg = [(float(x[3]), float(x[4])) for x in lines[:9] if x[0] == f]
    check(seg[0][0] == 0 and seg[-1][1] == secs and all(a[1] == b[0] for a, b in zip(seg, seg[1:], strict=False)), f'{f}: whole, end to end: {seg}')
check(all(x[1] == '2220' for x in lines) and lines[0][2] == 'Friday, part 1 of 2' and lines[9][2] == 'Friday, part 1 of 2 (again, from the top)',
      f'titles: {[x[2] for x in lines]}')
check(all(a['due'] < b['due'] for a, b in zip(p, p[1:], strict=False)), 'the dues in order')
check(P.pieces('it', files, ({('it', 'h1.mp3'): (secs, peaks)}, L), 2) is None, 'a file not measured: the day stays on its clock')
check(P.pieces('it', files, None, 2) is None, 'no stings: no points')
print(f'{len(fails)} FAILURES' if fails else 'own points: all held')
sys.exit(1 if fails else 0)
