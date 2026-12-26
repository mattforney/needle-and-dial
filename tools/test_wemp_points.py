#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""tools/wemp_points.py: a show's recordings on its own points, Rush Limbaugh's from the stings under his voice.
  - a file's segments end where its stings end; the sting closing the file is its end, not a break; a weak match is
    no sting;
  - the hard break follows the segment whose sting is nearest 19 minutes in;
  - an hour: the first segment from :06, the one before the hard break ending at :29:30, the hour's last at :59, the
    breaks on each side of :30 alike, and a minute at least when the talk runs long;
  - a day's pieces: each file's segments in order, whole and end to end, each due its hour's offset and more; an hour
    with no file of its own plays the first again from the top; a file not measured leaves the day on its clock;
  - a night's show from one recording: an hour of it to an hour of the slot, from where its hours begin (else its
    thirds), three segments an hour cut at the pauses nearest their places, from :06 to :59;
  - Imus as KCAA carried it: the recurring stretches as Matt called them, KCAA's spread to the spots in its breaks (not
    past Imus's bumper, not to a repeated morning's show); KCAA's top of each hour cut from its first spot after Imus's
    last to a second before his intro, its breaks with the news between their spots, edges at Imus's bumpers and in
    pauses; what's left due where it was, then again from the top; and on Matt's two mornings as measured, his calls;
  - Heather Wade's breaks: Matt's calls read from the first second named to the end of the last, what he kept kept; the
    pods of commercials he heard, on every night he heard, their breaks (judged where he heard them) and margins; each
    night's breaks, a break he heard cut as he called it, the others a pod laid where it fits best by loudness (a fair
    likeness placed, a weak one or one past its break not: the margins); notes held aren't used; on his nights as
    measured, his calls, and on 28 Dec 2018's, the six breaks he didn't hear placed from his pods.
  - A recording with its breaks cut out (her Midnight in the Desert): a break call's join at the second of its two; two
    segments an hour, its hours turning at every second join, each hour from :06, the last ending at :59, a slot's hour
    past the show's its first again; joins that make no whole hours, or none, nothing.
  - A cut that is a whole spot as measured, cut as measured.
  - RM World Travel's hours: a pod too short for a break isn't laid in it; a break no pod fits, cut where the hour
    heard cut it; an hour on its own points, from :06, each stretch due where it was but for the breaks cut out of the
    recording, which take what the hour lacks so its last stretch ends at :59.
python3 tools/test_wemp_points.py
"""
import json, os, sys, tempfile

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
H = 3600
# Any show on its own breaks, as checked (research/wemp/breaks.json): an hour's breaks as near alike as they come, one of them
# at the half hour for its news, none under a minute, or over eight unless there's so little talk that the top's is as long
# (and half an hour's talk in three segments: four minutes, the news in the middle of twelve, and twelve at the top)
def breaks_of(lens):
    due = P.dues_of(lens)
    return due, [(d + n, then) for d, n, then in zip(due, lens, due[1:], strict=False)]
for lens in ([700, 500, 500, 460], [600, 500, 420, 300, 340], [500, 400, 400, 400, 400], [1250, 1250], [300, 900, 900], [615, 615, 615]):
    due, gaps = breaks_of(lens)
    top = H + due[0] - due[-1] - lens[-1]
    check(due[0] == 360 and top >= 419 and all(59 <= b - a <= max(481, top + 1) for a, b in gaps), f'{lens}: from :06, over by :59, its breaks one to eight minutes, or as long as the top of the hour\'s: {due}')
    check(any(a <= 1801 and b - max(a, 1790) >= 180 for a, b in gaps), f'{lens}: a break at the half hour that holds its news, the talk before it over by :30: {gaps}')
# ... the breaks before it the shorter for it (the first hour here: Hendrie's that Matt heard run 40 seconds past the half hour on
# 25 Dec 2026), but none under a minute and a half, and nothing changed where there's no break before it to shorten
for lens, want in (([696, 503, 810, 327], 1800), ([720, 560, 700, 300], 1800), ([720, 660, 480, 600], 1840), ([1470, 900], 1830)):
    due, gaps = breaks_of(lens)
    half = [(a, b) for a, b in gaps if a <= 1860 and b - max(a, 1790) >= 180]
    check(len(half) == 1 and want - 10 < half[0][0] <= want + 1 and min(b - a for a, b in gaps) >= 89, f'{lens}: the talk before the half hour over by {want}: {gaps}')
due, gaps = breaks_of([1400, 900, 700])
check(abs(gaps[0][1] - gaps[0][0] - 90) <= 1 and abs(gaps[1][1] - gaps[1][0] - 90) <= 1, f'no room for the news at the half hour: the breaks alike: {gaps}')
check(P.dues_of([765, 909, 242, 241]) == [360, 1466, 2716, 3299], f"no break a quarter of an hour long for the half hour's news: {P.dues_of([765, 909, 242, 241])}")
check(P.dues_of([2000]) == [360] and P.dues_of([600] * 5) == [360, 1020, 1680, 2340, 3000], 'one segment from :06; talk that fills the hour, a minute a break')
# A night in one recording, shared out to hours of it
halves = [[0, 1], [2, 3], [4, 5], [6, 7]]
check(P.in_hours([1200, 1300, 1250, 1250, 1200, 1300, 1300, 1200], 4) == P.in_hours([1440] * 8, 4) == halves, 'a night of eight halves: four hours')
check(P.in_hours([1261] * 7, 4) == halves, f'one short: from the top again after it, and no hour half empty: {P.in_hours([1261] * 7, 4)}')
check(P.in_hours([1300] * 8 + [400], 4) == [[0, 1], [2, 3], [4, 5], [6, 7, 8]] and P.in_hours([1270] * 23, 4) == halves, 'its last few minutes kept where the hours hold them; a night twice as long as its slot, its first half')
check(P.in_hours([900, 400, 1200, 300, 2300, 700, 1700], 3) == [[0, 1, 2], [3, 4], [5, 6]], f'each hour as near alike as they come: {P.in_hours([900, 400, 1200, 300, 2300, 700, 1700], 3)}')
check(P.in_hours([1000, 3300, 1000], 3) is None, 'a segment no hour holds')
# A day of hour files, and a night in one: whole but for its breaks, an opening that isn't the show's left out, again from the top
known = {('it', 'h1.mp3'): (2200.5, [[600.25, 604], [1500, 1500]]), ('it', 'h2.mp3'): (2100, [[0, 12.5], [900, 1000]]), ('n', 'n.mp3'): (7400, [[1200, 1210], [2500, 2500], [3700, 3720], [5000, 5000], [6200, 6200]])}
pd = P.on_breaks([('it', 'h1.mp3', 'Monday, part 1 of 2'), ('it', 'h2.mp3', 'Monday, part 2 of 2')], known, 3)
check([x['e'].split('|')[3:] for x in pd] == [['0', '600.25'], ['604', '1500'], ['1500', '2200.5'], ['12.5', '900'], ['1000', '2100']] + [['0', '600.25'], ['604', '1500'], ['1500', '2200.5']], f"a day on its breaks: {[x['e'] for x in pd]}")
check([x['due'] // 3600 for x in pd] == [0] * 3 + [1] * 2 + [2] * 3 and pd[5]['e'].split('|')[2] == 'Monday, part 1 of 2 (again, from the top)', 'an hour of it to an hour, the third the first again')
pn = P.on_breaks([('n', 'n.mp3', 'x')], known, 4)
check([x['due'] // 3600 for x in pn] == [0, 0, 1, 1, 2, 2, 3, 3] and [x['e'].split('|')[3] for x in pn[::2]] == ['0', '2500', '5000', '0'], f"a night on its breaks: {[(x['due'], x['e']) for x in pn]}")
check(P.on_breaks([('it', 'h1.mp3', 'x'), ('it', 'h3.mp3', 'x')], known, 2) is None and P.on_breaks([], known, 2) is None, 'a recording not checked: the day as it was')
# A week's slots laid out on them: a weekday's hours, a station's air in its own time, a night split between Sunday and Monday
known |= {('k', 'k.mp3'): (7200, [[0, 360], [1000.25, 1200], [3300, 4000]]), ('m', 'm.mp3'): (8400, [[1300, 1310], [2800, 2800], [4100, 4110], [5600, 5600], [7000, 7010]])}
slots = [{'a': 0, 'e': H, 'sh': 'mitdbell', 'dt': 'd0', 'p': [{'i': 'm', 'e': 'm.mp3|8400|x|5600|8400', 'due': 360}]},
         {'a': 15 * H, 'e': 18 * H, 'sh': 'limbaugh', 'dt': 'd1', 'p': [{'i': 'it', 'e': 'h1.mp3|2200|one', 'due': 360}, {'i': 'it', 'e': 'h2.mp3|2100|two|0|900', 'due': 3960}, {'i': 'it', 'e': 'h2.mp3|2100|two|900|2100', 'due': 5000}, {'i': 'it', 'e': 'h1.mp3|2200|one (again, from the top)', 'due': 7560}]},
         {'a': 30 * H, 'e': 34 * H, 'sh': 'imus', 'dt': 'd2', 'p': [{'i': 'k', 'e': 'k.mp3|7200|air|361|7200', 'due': 361}]},
         {'a': 40 * H, 'e': 44 * H, 'sh': 'c2c', 'dt': 'd3', 'p': [{'i': 'n', 'e': 'other.mp3|7400|x'}]},
         {'a': 6 * 24 * H + 22 * H, 'e': 7 * 24 * H, 'sh': 'mitdbell', 'dt': 'd4', 'p': [{'i': 'm', 'e': 'm.mp3|8400|x|0|2800', 'due': 360}]},
         {'a': 53 * H, 'e': 57 * H, 'sh': 'c2c', 'dt': 'd5', 'p': [{'i': 'n', 'e': 'n.mp3|7400|x (replay)'}, {'i': 'n', 'e': 'n.mp3|7400|x|0|3000'}]}]
laid = P.relaid(slots, known)
check([s['dt'] for s in laid] == ['d0', 'd1', 'd2', 'd4', 'd5'] and slots[3]['p'] == [{'i': 'n', 'e': 'other.mp3|7400|x'}], f"the days checked, and no other: {[s['dt'] for s in laid]}")
check([x['e'].split('|')[2] for x in slots[1]['p']] == ['one'] * 3 + ['two'] * 2 + ['one (again, from the top)'] * 3, f"each file's own title: {[x['e'] for x in slots[1]['p']]}")
check([(x['due'], x['e'].split('|')[3:]) for x in slots[2]['p'][:3]] == [(360, ['360', '1000.25']), (1200, ['1200', '3300']), (4000, ['4000', '7200'])] and slots[2]['p'][3]['due'] == 7560,
      f"a station's air keeps its place in the hour: {[(x['due'], x['e']) for x in slots[2]['p']]}")
# ... but where that would leave a break of a quarter of an hour, each hour's breaks are shared out
air = P.cut_pieces('k', 'k.mp3', 7200, 'air', [[0, 360], [1200, 1500], [2400, 3990], [4700, 4950], [5030, 5900]], 4)
even, long = P.spaced(air), lambda p: [float(v) for v in p['e'].split('|')[3:5]]
gaps = [q['due'] - p['due'] - (long(p)[1] - long(p)[0]) for p, q in zip(even, even[1:], strict=False)]
check([x['e'] for x in even] == [x['e'] for x in air] and [x['due'] // H for x in even] == [0, 0, 1, 1, 1, 2, 2, 3, 3, 3] and [x['due'] % H for x in even[:3:2]] == [360, 360], f"the same pieces, each in its hour: {[x['due'] for x in even]}")
check(max(gaps) < 1000 < max(q['due'] - p['due'] - (long(p)[1] - long(p)[0]) for p, q in zip(air, air[1:], strict=False)), f'and no break so long: {gaps}')
check(P.spaced(slots[2]['p']) == slots[2]['p'] and P.spaced([]) == [], 'no break that long: the pieces as they are')
straight = {'p': [{'due': 360, 'e': 'a.mp3|3600|x|0|600'}, {'due': 2400, 'e': 'a.mp3|3600|x|600|'}, {'due': 5460, 'e': 'b.mp3|900|y'}]}
check(P.long_breaks(straight) == [(960, 1440)] and P.long_breaks(straight, 1500) == [], f'a break of 24 minutes, where an hour had no stop: {P.long_breaks(straight)}')
check([x['e'].split('|')[3] for x in slots[4]['p']] == ['0', '1310', '2800', '4110'] and all(0 <= x['due'] < 2 * H for x in slots[4]['p']), f"Sunday's two hours: {[(x['due'], x['e']) for x in slots[4]['p']]}")
check([x['due'] // H for x in slots[5]['p']] == [0, 0, 1, 1, 2, 2, 3, 3] and [x['e'].split('|')[2] for x in slots[5]['p']] == ['x (replay)'] * 6 + ['x (replay) (again, from the top)'] * 2, f"a replay whose piece from the top was titled another way: one recording all the same: {[(x['due'], x['e']) for x in slots[5]['p']]}")
check([x['e'].split('|')[3] for x in slots[0]['p']] == ['5600', '7010'] and slots[0]['p'][0]['due'] == 360, f"and Monday's first, the night's third: {[(x['due'], x['e']) for x in slots[0]['p']]}")
# Imus as KCAA carried it: KCAA's breaks found from what Matt heard (research/wemp/imus_heard.json) and cut


def morning(i, dt, rec, sil=()):
    return {'i': i, 'f': i + '.mp3', 'dt': dt, 'secs': 7480.0, 'rec': rec, 'sil': list(sil)}


# Morning a, heard: 1 his intro, 2 his bumper, 3 KCAA's spot, 9 called both ways
heard = {('a', 'a.mp3'): [[0, 30, 'cut', ''], [365, 372, 'keep', 'intro'], [1000, 1008, 'keep', 'bumper'], [1100, 1160, 'cut', ''],
                          [2000, 2004, 'keep', ''], [5000, 5004, 'cut', ''], [3365, 3375, 'keep', ''], [3440, 3500, 'cut', ''],
                          [3965, 3972, 'keep', 'intro']]}
ma = morning('a', '2010-01-04', [[0, 30, 3], [365, 372, 1], [1000, 1008, 2], [1100, 1160, 3], [2000, 2004, 9], [3365, 3375, 2],
                                 [3440, 3500, 3], [3965, 3972, 1], [5000, 5004, 9]])
# Morning b, not heard: its first break KCAA's spots around its two-minute news, an unknown spot after his bumper; an
# unknown far from any spot; a short one touching a spot and a short one not; one with his bumper between it and the spot
mb = morning('b', '2010-01-05', [
    [0, 30, 3], [360, 366, 1],
    [1000, 1008, 2], [1010, 1070, 4], [1100, 1160, 3], [1300, 1360, 3],
    [1600, 1660, 5],
    [2400, 2404, 6], [2404.5, 2465, 3],
    [2800, 2804, 7], [2815, 2875, 3],
    [3150, 3210, 3], [3220, 3228, 2], [3230, 3290, 8],
    [3360, 3370, 2], [3375, 3435, 4], [3440, 3500, 3], [3962, 3970, 1],
    [4500, 4560, 3], [4562, 4567, 2], [4568, 4628, 3],
    [5200, 5208, 2], [5208.5, 5212, 9], [5320, 5380, 3],
    [5800, 5808, 2], [6200, 6260, 3],
    [6975, 7000, 3], [7040, 7045, 2], [7046, 7106, 3]], [[4498.9, 4499.7, -60], [3959.5, 3960.5, -60], [1360.2, 1366.0, -76]])
# Mornings c and d: the one the other's show again (10 the show, long, beside a spot)
mc = morning('c', '2010-01-06', [[1000, 2000, 10], [2001, 2061, 3]])
md = morning('d', '2010-01-07', [[900, 1900, 10], [1901, 1961, 3]])
lab, intro = P.kcaa_labels({'files': [ma, mb, mc, md]}, heard)
check(lab.get(1) == 'imus' and intro == {1} and lab.get(2) == 'imus' and lab.get(3) == 'kcaa' and 9 not in lab,
      f"as Matt called them, the intro his, and one he called both ways no one's: {lab}, {intro}")
check(lab.get(4) == 'kcaa' and 5 not in lab and lab.get(6) == 'kcaa' and 7 not in lab and 8 not in lab and 10 not in lab,
      f"KCAA's spread to a spot beside its spot and a short piece touching one; not far off, not past his bumper, not a repeated show: {lab}")
cut = P.kcaa_cuts(mb, lab, intro)
check(cut[0] == [0, 359.0], f"the first hour's top: to a second before his intro: {cut[:1]}")
check(cut[1] == [1008, 1365.7], f"a break from the end of his bumper, its news between two spots with it, and the dead air after: {cut[1:2]}")
check([2400, 2465] in cut and [2815, 2875] in cut and not any(a <= 1600 < b for a, b in cut) and not any(a <= 2800 < b for a, b in cut),
      f'the short piece touching a spot cut with it; the far one and the short one off it kept: {cut}')
check([3150, 3210] in cut and not any(a <= 3230 < b for a, b in cut), f'his bumper ends a break: {cut}')
check([3370, 3961.0] in cut, f"the top of the hour from his bumper about :56 to a second before his intro: {cut}")
check([4499.2, 4628] in cut, f'two cuts a scrap apart are one, its edge in the pause: {cut}')
check([5212, 5380] in cut and [6200, 6260] in cut, f'a break from the end of his outro bumper (and the tag on it), unless the bumper is too far before it: {cut}')
check(cut[-2:] == [[6975, 7000], [7045, 7480.0]], f"the last hour's top from KCAA's first spot after his last sounder before the hour, to the end: {cut[-2:]}")
check(P.kcaa_cuts(morning('e', '2010-01-08', [[0, 30, 3]]), lab, intro) is None, 'no intro: the clock not measured')
pk = P.cut_pieces('b', 'b.mp3', 7480, 'Tuesday', cut, 4)
keep = [tuple(float(v) for v in x['e'].split('|')[3:5]) for x in pk]
check(keep[0] == (359.0, 1008.0) and pk[0]['due'] == 359 and all(x['due'] == round(a) for x, (a, _b) in zip(pk[:len(pk) // 2], keep, strict=False)),
      f'each stretch due where it was in its hour: {[x["due"] for x in pk][:4]}')
n = len(pk) // 2
check(len(pk) == 2 * n and all(pk[n + k]['due'] == pk[k]['due'] + 2 * H and pk[n + k]['e'].split('|')[2] == 'Tuesday (again, from the top)' for k in range(n)),
      f"the two hours again from the top for the slot's last two: {[x['due'] for x in pk]}")
check(P.cut_pieces('b', 'b.mp3', 7480, 'Tuesday', None, 4) is None, 'no cuts: no points')
# Matt's two mornings as measured: the rule cuts what he cut and keeps what he kept
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(root, 'tools', 'fixtures', 'kcaa-imus-two-mornings.json')) as f:
    two = json.load(f)
heard2 = P.heard_calls(os.path.join(root, 'research', 'wemp', 'imus_heard.json'))
lab2, intro2 = P.kcaa_labels(two, heard2)
over = lambda a, b, cs: sum(max(0, min(b, c1) - max(a, c0)) for c0, c1 in cs)  # noqa: E731
for x in two['files']:
    cs = P.kcaa_cuts(x, lab2, intro2)
    for a, b, call, what in heard2[(x['i'], x['f'])]:
        share = over(a, b, cs) / (b - a)
        check(share >= 0.85 if call == 'cut' else share <= 0.15, f"{x['dt']} {a}-{b} {call} ({what}): {share:.2f} of it cut")
# With their intros found, Matt's own intro calls change nothing on those mornings
for x in two['files']:
    check(P.kcaa_cuts(x, lab2, intro2, heard2[(x['i'], x['f'])]) == P.kcaa_cuts(x, lab2, intro2), f"{x['dt']}: his intro calls moved a cut")
# An hour whose intro isn't the 2010 mornings' (4 Jan 2013's, KCAA's imaging new that year): with none of Matt's calls
# its clock isn't measured; with his, its top ends where he heard Imus begin, to the second, KCAA having run over his
# first seconds (14 Dec 2026)
e = {'i': 'e', 'f': 'e.mp3', 'dt': '2013-01-04', 'secs': 4000, 'sil': [],
     'rec': [[100, 110, 'kc'], [1000, 1008, 'im'], [3300, 3308, 'im'], [3400, 3460, 'kc'], [3600, 3620, 'kc']]}
labE = {'kc': 'kcaa', 'im': 'imus'}
check(P.kcaa_cuts(e, labE, set()) is None, "no intro found and none heard: the morning isn't measured")
cutE = P.kcaa_cuts(e, labE, set(), [[0, 386, 'cut', ''], [386, 396, 'keep', 'intro'], [3972, 3982, 'keep', 'intro']])
check(cutE == [[0, 386.0], [3308.0, 3972.0]], f"each hour's top to where he heard Imus begin, the second's from his bumper: {cutE}")
check(P.kcaa_cuts(e, labE, set(), [[386, 396, 'cut', 'intro'], [3972, 3982, 'cut', 'intro']]) is None, 'only an intro he kept marks one')
# A morning he heard through (4 Jan 2013, 15 Dec 2026): what he called to cut is cut, joined to what it touches; on
# one he didn't, his cut calls only teach the rule (kcaa_labels)
callsE = [[0, 386, 'cut', ''], [386, 396, 'keep', 'intro'], [2500, 2560, 'cut', 'commercials'], [2560, 2570, 'cut', 'sweeper'],
          [3200, 3250, 'cut', 'commercials'], [3280, 3290, 'cut', 'sweeper'], [3972, 3982, 'keep', 'intro']]
thru = P.kcaa_cuts(e, labE, set(), callsE, through=True)
check(thru == [[0, 386.0], [2500, 2570], [3200, 3250], [3280, 3290], [3308.0, 3972.0]], f'heard through: his cuts too, those that touch joined: {thru}')
check(P.kcaa_cuts(e, labE, set(), callsE) == [[0, 386.0], [3308.0, 3972.0]], 'not heard through: as the rule finds')
with tempfile.TemporaryDirectory() as tmp:
    hp = os.path.join(tmp, 'heard.json')
    with open(hp, 'w') as f:
        json.dump({'_': '', 'm': {'m.mp3': {'heard': [], 'through': True}, 'n.mp3': {'heard': []}}}, f)
    check(P.heard_through(hp) == {('m', 'm.mp3')}, f'heard through as the notes mark it: {P.heard_through(hp)}')
check(P.heard_through(os.path.join(root, 'research', 'wemp', 'imus_heard.json')) == {('kcaa-imus-20130104', '20130104.mp3')}, 'Matt heard 4 Jan 2013 through, and only that morning')

# Heather Wade's breaks: the pods of commercials Matt heard, laid over each night's breaks by their loudness
def noise(seed, n):  # a loudness, second by second, that nothing else repeats
    out, v = [], seed
    for _ in range(n):
        v = (v * 1103515245 + 12345) % 2 ** 31
        out.append(-30 + v % 17)
    return out


def night(i, rec, at):  # a night's measure: its loudness its own, but what at lays in ({from: [dB, ...]})
    lv = noise(sum(map(ord, i)) + 7, 7200)
    for a, v in at.items():
        lv[a:a + len(v)] = v
    return {'i': i, 'f': i + '.mp3', 'dt': i, 'secs': 7200.0, 'rec': rec, 'lv': lv}


pod1, pod2 = noise(11, 270), noise(29, 255)
blend = lambda pod, w, seed: [round(w * a + (1 - w) * b) for a, b in zip(pod, noise(seed, len(pod)), strict=True)]  # noqa: E731
weak, fair = blend(pod1, 0.25, 5), blend(pod1, 0.5, 9)  # a pod heard, mixed with what isn't, a little and a lot
wh = night('h', [[0, 30, 31], [100, 400, 30], [1900, 2190, 30]], {110: pod1, 1915: pod2})
heard_w = {('h', 'h.mp3'): [[0, 30, 'keep', 'intro'], [100, 109, 'keep', 'bumper'], [110, 380, 'cut', ''], [381, 400, 'keep', 'bumper'],
                            [1900, 1914, 'keep', 'bumper'], [1915, 2170, 'cut', ''], [2171, 2190, 'keep', 'bumper']]}
wn = night('n', [[0, 30, 31], [500, 800, 30], [3000, 3260, 30], [3290, 3300, 30], [5000, 5300, 30], [6000, 6300, 30], [6600, 6900, 30]],
           {512: pod1, 5070: pod2, 6010: weak, 6612: fair})
calls_cut = P.called_cuts([[100, 109, 'keep', ''], [110, 379, 'cut', ''], [380, 399, 'cut', ''], [400, 410, 'keep', ''],
                           [600, 700, 'cut', ''], [695, 697, 'keep', '']])
check(calls_cut == [[110, 400], [600, 695], [698, 701]],
      f"a call from the second it names first to the end of its last, two that meet one, a keep inside a cut kept: {calls_cut}")
model = P.pods_model({'files': [wh, wn]}, heard_w)
check(model['breaks'] == {30} and model['lead'] == 10 and model['tail'] == 19 and [(a, n) for a, n, _ in model['pods']] == [(110, 271), (1915, 256)],
      f"the heard night's pods, its break clusters and their tightest margins: {model['breaks']}, {model['lead']}, {model['tail']}")
check(P.pods_cuts(wh, model, heard_w[('h', 'h.mp3')]) == [[110.0, 381.0], [1915.0, 2171.0]],
      f"the heard night cut as Matt cut it: {P.pods_cuts(wh, model, heard_w[('h', 'h.mp3')])}")
cn = P.pods_cuts(wn, model)
check(cn[0] == [512.0, 783.0], f'a pod heard, laid where it fits in another night: {cn[:1]}')
check(cn[1] == [3008, 3283], f"a break no pod fits (its two stretches one): the stretch but for the pods' margins, less {P.POD_SAFE}: {cn[1:2]}")
check(cn[2] == [5008, 5283], f'a pod that fits only past its break: the margins again: {cn[2:3]}')
rw, rf = (P.pod_fit(wn['lv'], model['pods'][0], a, a + 300)[0] for a in (6000, 6600))
check(0.3 < rw < 0.5 and 0.7 < rf < 0.9 and cn[3] == [6008, 6283] and cn[4] == [6612.0, 6883.0],
      f"a pod as like as {rf:.2f} placed, one as like as {rw:.2f} not (the margins): {cn[3:]}")
check(P.pods_cuts(night('e', [[0, 30, 31]], {}), model) is None, 'no break found: not measured')
check(P.pods_model({'files': [wn]}, heard_w) is None, 'no night heard: no model')
# a night he heard some of: the breaks he heard as he called them, though a pod fits them; the rest from the pods
cs = P.pods_cuts(wn, model, [[505, 790, 'cut', ''], [791, 800, 'keep', ''], [3001, 3010, 'keep', '']])
check(cs[0] == [505.0, 791.0] and cs[1] == [3011, 3283] and cs[2:] == cn[2:],
      f"a break he heard cut as he called it, not where its pod fits; his keep kept from a break he didn't hear: {cs[:2]}")
# a second night heard: its pods join the first's, and its breaks are judged only where he heard them
wm = night('m', [[0, 30, 31], [900, 1200, 30]] + [[s, s + 300, 30] for s in (2000, 3000, 4000, 5000)], {912: noise(41, 260)})
model_m = P.pods_model({'files': [wh, wm]}, {**heard_w, ('m', 'm.mp3'): [[905, 1180, 'cut', ''], [1181, 1200, 'keep', '']]})
check([(a, n) for a, n, _ in model_m['pods']] == [(110, 271), (1915, 256), (905, 276)] and model_m['breaks'] == {30} and model_m['tail'] == 19,
      f"pods from both nights heard, the break unheard on the second not counted against its cluster: {[(a, n) for a, n, _ in model_m['pods']]}, {model_m['breaks']}")
with tempfile.TemporaryDirectory() as td:
    hp = os.path.join(td, 'w_heard.json')
    with open(hp, 'w', encoding='utf-8') as f:
        json.dump({'_': '', 'w': {'a.mp3': {'heard': [[1, 2, 'cut', '']]}, 'b.mp3': {'hold': 'asked', 'heard': [[1, 2, 'cut', '']], 'through': True}}}, f)
    check(set(P.heard_calls(hp)) == {('w', 'a.mp3')} and P.heard_through(hp) == set(), f'notes held are not used: {set(P.heard_calls(hp))}')
# a recording with its breaks cut out, on its own points where he heard them (her Midnight in the Desert)
jb = P.called_breaks([[1451, 1452, 'break', ''], [10, 20, 'keep', ''], [200, 201, 'break', ''], [450, 451, 'break', '']])
check(jb == [201.0, 451.0, 1452.0], f"a break call's join, at the second of its two: {jb}")
jp = P.joined('j', 'j.mp3', 2000, 'J', [200, 450, 700], 3)
check([x['e'] for x in jp] == ['j.mp3|2000|J|0|200', 'j.mp3|2000|J|200|450', 'j.mp3|2000|J|450|700', 'j.mp3|2000|J|700|2000',
                               'j.mp3|2000|J (again, from the top)|0|200', 'j.mp3|2000|J (again, from the top)|200|450'],
      f"two segments an hour, its hours turning at every second join, a slot's third hour its first again: {[x['e'] for x in jp]}")
check([x['due'] for x in jp] == [360, 3540 - 250, H + 360, H + 3540 - 1300, 2 * H + 360, 2 * H + 3540 - 250],
      f'each hour from :06, the last ending at :59, its break between: {[x["due"] for x in jp]}')
check(P.joined('j', 'j.mp3', 2000, 'J', [200, 450], 3) is None and P.joined('j', 'j.mp3', 2000, 'J', [], 3) is None and P.joined('j', 'j.mp3', 600, 'J', [200, 450, 700], 3) is None,
      'joins that make no whole hours, none, or one past the end: none')
# a pod too short for its break isn't laid in it, though its loudness fits best: the margins, or where the hour heard cut it
short = (1000, 60, wn['lv'][512:572])  # pod1's first minute, as it lies in the other night
ms = {**model, 'pods': model['pods'] + [short]}
check(P.pods_cuts(wn, ms)[0] == [512.0, 783.0], f"a break's pod, not a shorter one fitting a part of it: {P.pods_cuts(wn, ms)[:1]}")
check(P.pods_cuts(wn, model, at=[[3010, 3270]])[1] == [3010.0, 3270.0] and P.pods_cuts(wn, model, at=[[3010, 3270]])[2] == [5008, 5283],
      f"a break no pod fits, cut where the hour heard cut it, if it did: {P.pods_cuts(wn, model, at=[[3010, 3270]])[1:3]}")
# a cut that is a whole spot as the survey measured it, to within POD_SNAP at both ends, is cut as measured
sp = noise(77, 30)
spm = {'pods': [(0, 30, sp)], 'breaks': {30}, 'lead': 0, 'tail': 0}
snap1 = P.pods_cuts(night('s1', [[600.3, 629.6, 30]], {600: sp}), spm)
snap2 = P.pods_cuts(night('s2', [[590, 640, 30]], {600: sp}), spm)
check(snap1 == [[600.3, 629.6]] and snap2 == [[600.0, 630.0]], f"a spot cut as measured, a pod inside a longer stretch where it lies: {snap1}, {snap2}")
# an hour of a show in a file of its own (RM World Travel's), on its own points
hp = P.hour_points('m', 'm.mp3', 2736, 'M', [[540, 659], [1308, 1367], [1787, 1966]], [2327], 1)
check([x['e'] for x in hp] == ['m.mp3|2736|M|0|540', 'm.mp3|2736|M|659|1308', 'm.mp3|2736|M|1367|1787', 'm.mp3|2736|M|1966|2327', 'm.mp3|2736|M|2327|2736'],
      f"what its cuts leave, split at the break cut out of it: {[x['e'] for x in hp]}")
check([x['due'] - H for x in hp] == [360, 360 + 659, 360 + 1367, 360 + 1966, 3540 - 409],
      f"from :06 each due where it was, the break cut out taking what the hour lacks, the last ending at :59: {[x['due'] - H for x in hp]}")
h2 = P.hour_points('m', 'm.mp3', 2736, 'M', [], [1000, 2000], 0)
check([x['due'] for x in h2] == [360, 360 + 1000 + 222, 360 + 2000 + 444] and P.hour_points('m', 'm.mp3', 2736, 'M', [], [], 0)[0]['due'] == 360,
      f"two breaks cut out share what the hour lacks; none, the hour from :06 as it is: {[x['due'] for x in h2]}")
h3 = P.hour_points('m', 'm.mp3', 2479, 'M', [[0, 177]], [831, 1238, 2126], 2)  # its first three minutes off the air
s3 = (3540 - 360 - (2479 - 177)) / 3
check([x['e'].split('|', 3)[3] for x in h3] == ['177|831', '831|1238', '1238|2126', '2126|2479']
      and [x['due'] - 2 * H for x in h3] == [360, round(360 + 831 - 177 + s3), round(360 + 1238 - 177 + 2 * s3), round(360 + 2126 - 177 + 3 * s3)],
      f"a cut from the start trims the hour, which opens at :06 with what follows: {[(x['due'] - 2 * H, x['e']) for x in h3]}")
# Matt's nights as measured cut as he cut them, and the breaks of 28 Dec 2018's he didn't hear placed from his pods
with open(os.path.join(root, 'tools', 'fixtures', 'wade-two-nights.json')) as f:
    two_w = json.load(f)
for x in two_w['files']:
    lv = [-90] * int(x['secs'] + 1)
    for a, v in x['lv'].items():
        lv[int(a):int(a) + len(v)] = v
    x['lv'] = lv
heard_w2 = P.heard_calls(os.path.join(root, 'research', 'wemp', 'wade_heard.json'))
model2 = P.pods_model(two_w, heard_w2)
for x in two_w['files']:
    calls = heard_w2.get((x['i'], x['f'])) or []
    cs, mine = P.pods_cuts(x, model2, calls), P.called_cuts(calls)
    for a, b, call, what in calls:  # a cut call all cut but what he kept of it (19 Dec's 31:27-31:28), a keep call none
        share = over(a, b + 1, cs) / (over(a, b + 1, mine) if call == 'cut' else b + 1 - a)
        check(share == 1 if call == 'cut' else share == 0, f"{x['dt']} {a}-{b} {call} ({what}): {share:.2f} of it cut")
    rest = [(s, t) for s, t in P.pod_blocks(x, model2['breaks']) if not any(a < t and s < b for a, b in mine)]
    if x['dt'] == '2018-12-28':
        fits = [max(P.pod_fit(x['lv'], p, s, t)[0] for p in model2['pods']) for s, t in rest]
        check(len(cs) == 7 and len(rest) == 6 and all(r >= 0.85 for r in fits),
              f"{x['dt']}: its seven breaks, the six he didn't hear each a pod he heard: {[round(r, 2) for r in fits]}")
        placed = [max(P.pod_fit(x['lv'], p, s, t) + (p[1],) for p in model2['pods']) for s, t in rest]
        check(all([float(k), float(k + n)] in cs for r, k, n in placed), f"{x['dt']}: those six cut where his pods lie in them: {cs}")
    else:
        check(not rest and len(cs) == 7, f"{x['dt']}: every break heard: {cs}")
print(f'{len(fails)} FAILURES' if fails else 'own points: all held')
sys.exit(1 if fails else 0)
