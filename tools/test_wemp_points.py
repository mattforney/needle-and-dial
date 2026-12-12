#!/usr/bin/env python3
"""tools/wemp_points.py: a show's recordings on its own points, Rush Limbaugh's from the stings under his voice.
  - a file's segments end where its stings end; the sting closing the file is its end, not a break; a weak match is
    no sting;
  - the hard break follows the segment whose sting is nearest 19 minutes in;
  - an hour: the first segment from :06, the one before the hard break ending at :29:30, the hour's last at :59, the
    breaks on each side of :30 alike, and a minute at least when the talk runs long;
  - a day's pieces: each file's segments in order, whole and end to end, each due its hour's offset and more; an hour
    with no file of its own plays the first again from the top; a file not measured leaves the day on its clock;
  - a night's show from one recording: an hour of it to an hour of the slot, from where its hours begin (else its
    thirds), three segments an hour cut at the pauses nearest their places, from :06 to :59.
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
# A night's show on its own points (Midnight in the Desert's): an hour of the show to an hour of the slot, three segments
check(P.snap(1000, [[1040, 1041, -60], [950, 951, -55], [1200, 1201, -70]]) == 1040.5 and P.snap(1000, [[1200, 1201, -70]]) == 1000.0,
      'a cut moves to the pause nearest it, within a minute and a half')
nt = P.night('m', 'n.mp3', 8550, 'A night')
spans = [tuple(float(v) for v in x['e'].split('|')[3:5]) for x in nt]
check(len(nt) == 9 and [x['due'] // 3600 for x in nt] == [0] * 3 + [1] * 3 + [2] * 3 and [x['due'] % 3600 for x in nt[::3]] == [360] * 3,
      f"three hours, three segments each, each hour from :06: {[x['due'] for x in nt]}")
check(spans[0][0] == 0 and spans[-1][1] == 8550 and all(a[1] == b[0] for a, b in zip(spans, spans[1:], strict=False)) and spans[3][0] == 2850,
      f'end to end, its hours its thirds: {spans}')
ends = [x['due'] % 3600 + b - a for x, (a, b) in zip(nt, spans, strict=True)]
check(all(abs(e - 3540) <= 1 for e in ends[2::3]) and all(nt[k + 1]['due'] % 3600 - ends[k] >= 60 for k in range(9) if k % 3 != 2),
      f'each hour ends at :59, its two breaks a minute at least: {ends}')
nt2 = P.night('m', 'n.mp3', 8550, 'A night', [0, 2900, 5700], [[1000, 1001, -60]])
check([tuple(float(v) for v in x['e'].split('|')[3:5]) for x in nt2][:4] == [(0, 1000.5), (1000.5, 1933.3), (1933.3, 2900), (2900, 3833.3)],
      f"its hours where they were heard to begin, a cut at its pause: {[x['e'] for x in nt2][:4]}")
# Music, from the low-energy rate a second: bumpers where a night's show took its breaks
lef = [50] * 3000
for a, n in ((100, 5), (500, 12), (515, 10), (1400, 13), (2000, 20)):
    for t in range(a, a + n):
        lef[t] = 5
lef[1406] = 60  # a word over the music, bridged: without it, two runs too short to count
check(P.music(lef) == [(500, 525), (1400, 1413), (2000, 2020)], f'music: 8 s or more, joined where close, a word over it bridged: {P.music(lef)}')
check(P.seams_from([(1000, 1010), (1900, 1920)], 3000) == ([0.0, 1000.0, 1900.0], 2) and P.seams_from([(400, 410)], 3000, pauses=[[995, 996, -60]]) == ([0.0, 995.5, 2000.0], 0),
      'an hour turns at the break nearest its third, else at the pause nearest it')
nt3 = P.night('m', 'n.mp3', 8550, 'A night', [0, 2700, 5600], (), marks=[900.0, 2000.0, 2690.0, 3400.0, 4700.0])
check([float(x['e'].split('|')[4]) for x in nt3][:6] == [900.0, 2000.0, 2700.0, 3400.0, 4700.0, 5600.0],
      f"each hour's segments end at its own breaks nearest their places: {[x['e'] for x in nt3][:6]}")
print(f'{len(fails)} FAILURES' if fails else 'own points: all held')
sys.exit(1 if fails else 0)
