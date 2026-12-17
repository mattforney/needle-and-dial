#!/usr/bin/env python3
"""WEMP's weekday draft (tools/wemp_weekdays.py), on stand-in surveys of two shows:
  - the years sharing a calendar, nearest 1998 first; and the clock around a show's own length an hour, which for Coast
    to Coast AM's length gives its own clock's breaks;
  - a weekday takes the show of its date in a year sharing the calendar, 1998's first; else the same weekday within three
    days of the date, an original before a repeat, then the year nearest 1998; never a day too short, with a guest host
    named, or drafted already; and only the files the Archive gives anyone;
  - each slot in its week's seconds, at its show's hours; a day that runs short plays again from the top, as much as the
    slot needs and no more than the show; a long one doesn't;
  - a show with no survey is left out, and said so;
  - a show on its own points: Limbaugh's from his stings; Imus's where KCAA's breaks were found, what's left of a
    morning due where it was and again from the top two hours on, a morning not measured on the clock.
  - Gordon Deal's days on their own points where Matt's calls account for them (deal_points()): his day as he called it,
    a day his commercials and his breaks' stretches are found in, and not one short of them; from :06, each stretch due
    where it was, the breaks cut out of the recording taking what the hour lacks;
  - Phil Hendrie's hours, a file each, on their own points where Matt heard every hour of a day (heard_hours()): each
    from :06 as Deal's hour is; a day with an hour he hasn't heard on the clock;
  - each file as long as the clocks survey measured it, where it did (load_lengths()), on its own points or the clock;
  - a day whose recording isn't the show at all is never picked.
  python3 tools/test_wemp_weekdays.py
"""
import datetime as dt, os, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import wemp_weekdays as W  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print('FAIL', msg)


check(W.twins(2026)[:3] == [1998, 2009, 1987] and 2015 in W.twins(2026), f'2026 shares its calendar with {W.twins(2026)} (of two as near 1998, the later first)')
check(W.twins(2027)[0] == 1999 and {2010, 2021} <= set(W.twins(2027)), f'2027 shares its calendar with {W.twins(2027)}')
c = W.clock(2620)
check([b[1] for b in c] == [360, 120, 250, 120, 130] and W.holds(c) == 2620, f'the clock around Coast to Coast AM\'s 43:40 an hour: {c}')
check([b[0] for b in c] == sorted(b[0] for b in c) and [b[2] for b in c].count('float') == 2, f'the clock in order: {c}')
check(W.clock(3500)[1][1] == 60, 'a float is never under a minute')
check(W.per_hour({'d': {'id': 'i', 'files': [['a.mp3', 2 * 3600, '', False]]}}, 6, 10, 3600) == 2100, 'two hours of a four-hour slot: 35 minutes an hour')
check(W.per_hour({'d': {'id': 'i', 'files': [['a.mp3', 3.9 * 3600, '', False]]}}, 6, 10, 3600) == 2700, 'nearly four of four: 45 minutes an hour')


def day(hours, files=4, guest=False, repeat=False, private=0, item='item'):
    secs = hours * 3600 / files
    return {'id': item, 'files': [[f'hour{i + 1}.mp3', secs, '', i < private] for i in range(files)], 'guest': guest, 'repeat': repeat}


leykis = {
    '2004-12-13': day(2.6),                   # Mon 14 Dec 2026: no 1998 or 2009 show, so the same weekday nearest 1998: this one
    '2003-12-15': day(2.6, guest=True),       # ... not this one, a guest host's
    '2005-12-12': day(2.6),                   # ... nor this, a year further from 1998
    '2009-12-15': day(2.4),                   # Tue: the same date in 2009, sharing 2026's calendar
    '2004-12-16': day(1.5),                   # Wed: too short to count
    '2004-12-15': day(2.5, repeat=True),      # Wed: the same weekday, but a repeat ...
    '2006-12-13': day(2.5),                   # ... so this original, further from 1998
    '2004-12-17': day(3.6, private=2),        # Fri: two of its four files private, so 1.8 h counts
    '2005-12-16': day(2.7),
    '2009-12-21': day(10.2, files=15),       # Mon 21 Dec: ten hours under one date, a set misdated, so not this
    '2004-12-20': day(2.5),
}
hendrie = {'1998-12-14': day(2.0, files=1), '1999-12-14': day(2.1, files=1), '1998-12-15': day(1.9, files=1)}
deal = {'2022-06-14': day(0.6, files=1), '2022-07-19': day(0.6, files=1), '2022-06-13': day(0.55, files=1)}  # a summer of mornings
cat, rows, said = W.draft(dt.date(2026, 12, 14), 2, {'leykis': leykis, 'hendrie': hendrie, 'deal': deal})
got = {(r['show'], r['day']): r['date'] for r in rows}
check(got[('leykis', '2026-12-14')] == '2004-12-13', f"Leykis Monday: {got[('leykis', '2026-12-14')]}")
check(got[('leykis', '2026-12-15')] == '2009-12-15', f"Leykis Tuesday: {got[('leykis', '2026-12-15')]}")
check(got[('leykis', '2026-12-16')] == '2006-12-13', f"Leykis Wednesday: {got[('leykis', '2026-12-16')]}")
check(got[('leykis', '2026-12-17')] is None, f"Leykis Thursday took {got[('leykis', '2026-12-17')]}")
check(got[('leykis', '2026-12-18')] == '2005-12-16', f"Leykis Friday: {got[('leykis', '2026-12-18')]} (2004's has too little the Archive gives)")
check(got[('leykis', '2026-12-21')] == '2004-12-20', f"Leykis Monday 21 Dec: {got[('leykis', '2026-12-21')]} (2009's ten hours are no day)")
check(got[('hendrie', '2026-12-14')] == '1998-12-14' and got[('hendrie', '2026-12-15')] == '1998-12-15', 'Hendrie: 1998\'s dates')
check({r['day']: r['date'] for r in rows if r['show'] == 'hendrie' and r['day'] >= '2026-12-16' and r['date']} == {'2026-12-22': '1999-12-14'},
      'Hendrie after its own dates: only the Tuesday it has, at the nearest time of year')
check(set(cat['sh']) == {'leykis', 'hendrie', 'deal'} and 'no survey' in said['imus'], f'the shows: {sorted(cat["sh"])}, {said}')
# A show with only a summer: the same weekday at the nearest time of year, December's nearest being July's, then June's
check(got[('deal', '2026-12-15')] == '2022-07-19' and got[('deal', '2026-12-22')] == '2022-06-14', f"Deal's Tuesdays: {got[('deal', '2026-12-15')]}, {got[('deal', '2026-12-22')]}")
check(got[('deal', '2026-12-14')] == '2022-06-13' and got[('deal', '2026-12-21')] is None, f"Deal's Mondays: {got[('deal', '2026-12-14')]}, {got[('deal', '2026-12-21')]}")
sl = cat['weeks']['2026-12-14']
ley = [s for s in sl if s['sh'] == 'leykis']
check([s['a'] for s in ley] == [(n * 24 + 18) * 3600 for n in (0, 1, 2, 4)], f"Leykis's slots at {[s['a'] for s in ley]}")
check(all(s['e'] - s['a'] == 4 * 3600 for s in ley), 'a Leykis slot not four hours long')
hen = [s for s in sl if s['sh'] == 'hendrie']
check([(s['a'], s['e']) for s in hen] == [(22 * 3600, 25 * 3600), (46 * 3600, 49 * 3600)], f"Hendrie's slots: {[(s['a'], s['e']) for s in hen]}")
check([s['a'] for s in sl] == sorted(s['a'] for s in sl), "the week's slots out of order")
# The pieces: the day's files in order, none private; then from the top again, as much as the slot needs and no more
# than the show.
room = 4 * W.holds(cat['sh']['leykis']['c'])
for s in ley:
    own = [x for x in s['p'] if 'again' not in x['e']]
    again = [x for x in s['p'] if 'again' in x['e']]
    secs = sum(int(x['e'].split('|')[1]) for x in own)
    agains = sum(int(x['e'].split('|')[4]) if x['e'].count('|') == 4 else int(x['e'].split('|')[1]) for x in again)
    if secs >= room:
        check(not again, f"{s['dt']}: runs {secs} s, the slot holds {room}, and still plays again")
    else:
        check(0 < agains <= min(secs, room - secs + W.SPARE) and agains >= min(secs, room - secs + W.SPARE) - 1, f"{s['dt']}: {agains} s again for {room - secs} s short")
    check(all('hour' in x['e'] for x in s['p']) and [x['e'].split('|')[0] for x in own] == sorted(x['e'].split('|')[0] for x in own), f"{s['dt']}: its files out of order")
fri = next(s for s in ley if s['dt'] == '2005-12-16')
check(len([x for x in fri['p'] if 'again' not in x['e']]) == 4, 'Friday: all four of its files')
check(next(s for s in ley if s['dt'] == '2004-12-13')['p'][0]['e'].endswith('|Monday 13 December 2004, part 1 of 4'), 'a piece titled by its day and part')
# Limbaugh on his own points where his stings were measured: Monday's day measured, Tuesday's not
rush = {'2009-12-14': day(1.85, files=3, item='r14'), '2009-12-15': day(1.85, files=3, item='r15')}
hour = 1.85 * 3600 / 3
st = {('r14', f'hour{n}.mp3'): (hour, [[700.0, 0.8, 30], [1140.0, 0.8, 30], [1900.0, 0.8, 30], [2150.0, 0.8, 30], [hour - 4.3, 0.8, 30]]) for n in (1, 2, 3)}
cat3, rows3, _said3 = W.draft(dt.date(2026, 12, 14), 1, {'limbaugh': rush}, {'limbaugh': (st, 4.3)})
mon, tue = (next(s for s in cat3['weeks']['2026-12-14'] if s['dt'] == d) for d in ('2009-12-14', '2009-12-15'))
check(len(mon['p']) == 15 and all('due' in x for x in mon['p']) and not any('again' in x['e'] for x in mon['p']), f"Monday on his own points, no again: {len(mon['p'])}")
check([x['due'] // 3600 for x in mon['p']] == [0] * 5 + [1] * 5 + [2] * 5 and mon['p'][0]['due'] == 360, f"each hour's segments in its hour: {[x['due'] for x in mon['p']]}")
check(mon['p'][0]['e'] == 'hour1.mp3|2220|Monday 14 December 2009, part 1 of 3|0|704.3', f"a segment's line: {mon['p'][0]['e']}")
check(not any('due' in x for x in tue['p']) and [x['e'] for x in tue['p']][:1] == ['hour1.mp3|2220|Tuesday 15 December 2009, part 1 of 3'], "Tuesday's not measured: on the clock")
check([r.get('own', 0) for r in rows3 if r['date']] == [15, 0], f"the rows: {[r.get('own') for r in rows3]}")
check('On its own points' in W.markdown(cat3, rows3, _said3, dt.date(2026, 12, 14), 1), 'the summary says so')
# A best-of with its ads cut (research/wemp/cuts.json): the stretches around them air, and again from the top the same
check(all(c0 < c1 for f in W.CUTS.values() for cs in f.values() for c0, c1 in cs), 'the cuts run forward')
W.CUTS['bestof'] = {'hour1.mp3': [[100.0, 400.0], [1000.0, 1300.0]]}
cat5, rows5, _s5 = W.draft(dt.date(2026, 12, 14), 1, {'hendrie': {'1998-12-14': day(2.0, files=1, item='bestof')}})
p5 = next(s for s in cat5['weeks']['2026-12-14'] if s['dt'] == '1998-12-14')['p']
lines = [x['e'].split('|') for x in p5]
check([(x[3], x[4]) for x in lines] == [('0', '100'), ('400', '1000'), ('1300', '7200'), ('0', '100'), ('400', '1000'), ('1300', '2100')]
      and [x[2].endswith('(again, from the top)') for x in lines] == [False] * 3 + [True] * 3, f'the ads cut, and from the top again around them: {lines}')
r5 = next(r for r in rows5 if r['date'] == '1998-12-14')
check(r5['cut_min'] == 10 and r5['hours'] == round(6600 / 3600, 2), f"the row counts what airs: {r5}")
del W.CUTS['bestof']
# Imus as KCAA carried it, on his own points where KCAA's breaks were found: Monday's morning measured, Tuesday's not
imus = {'2010-12-13': day(2.08, files=1, item='k13'), '2010-12-14': day(2.08, files=1, item='k14')}
kc = {('k13', 'hour1.mp3'): [[0, 360], [1100, 1400], [3380, 3965], [7000, 7488]], ('k14', 'hour1.mp3'): None}
cat6, rows6, said6 = W.draft(dt.date(2026, 12, 14), 1, {'imus': imus}, None, {'imus': kc})
mon6, tue6 = (next(s for s in cat6['weeks']['2026-12-14'] if s['dt'] == d) for d in ('2010-12-13', '2010-12-14'))
spans6 = [tuple(float(v) for v in x['e'].split('|')[3:5]) for x in mon6['p']]
check(spans6[:4] == [(360, 1100), (1400, 3380), (3965, 7000), (360, 1100)] and [x['due'] for x in mon6['p']][:4] == [360, 1400, 3965, 7560],
      f"Monday: what KCAA's cuts leave, each due where it was in its hour, then again from the top two hours on: {[x['e'] for x in mon6['p']][:4]}")
check(len(mon6['p']) == 6 and all('(again, from the top)' in x['e'] for x in mon6['p'][3:]) and all(x['due'] < 4 * 3600 for x in mon6['p']),
      f"the slot's four hours: {[x['due'] for x in mon6['p']]}")
check(not any('due' in x for x in tue6['p']), "Tuesday's morning not measured: on the clock")
r6 = {r['date']: r for r in rows6 if r['date']}
check(r6['2010-12-13']['kcaa'] and r6['2010-12-13']['own'] == 3 and r6['2010-12-13']['cut_min'] == round((360 + 300 + 585 + 488) / 60) and not r6['2010-12-14']['kcaa'],
      f'the rows: {r6}')
md6 = W.markdown(cat6, rows6, said6, dt.date(2026, 12, 14), 1)
# A day whose recording isn't the show at all is never picked (1 Jan 2010's Imus was KCAA's own programming)
was, W.NOT_THE_SHOW = W.NOT_THE_SHOW, {'imus': {'2010-12-14': 'not Imus'}}
_c7, rows7, _s7 = W.draft(dt.date(2026, 12, 14), 1, {'imus': imus}, None, {'imus': kc})
W.NOT_THE_SHOW = was
check(not any(r['date'] == '2010-12-14' for r in rows7) and any(r['date'] == '2010-12-13' for r in rows7), f"a day that isn't the show set aside: {[r['date'] for r in rows7]}")
check('2010-01-01' in W.NOT_THE_SHOW['imus'], "1 Jan 2010's Imus set aside")
check("KCAA's breaks cut: 29 min" in md6 and 'from 8 AM (its own points: 3 stretches)' in md6, 'the summary says so')
md3 = W.markdown(cat3, rows3, _said3, dt.date(2026, 12, 14), 1)
check('Set aside: Fri 01 Jan 2010, ' in md6 and md6.count('Set aside:') == 1 and 'Set aside:' not in md3,
      'the summary names the morning set aside, under Imus alone')
# Gordon Deal on his own points where Matt's calls account for a day's breaks: Tuesday's measured, Monday's not
dm = {'2022-06-14': day(0.6, files=1, item='d14'), '2022-06-13': day(0.55, files=1, item='d13')}
hp = {('d14', 'hour1.mp3'): ([[533.0, 563.0], [1711.0, 1741.0]], [1148.0, 1515.0])}
cat8, rows8, said8 = W.draft(dt.date(2026, 12, 14), 1, {'deal': dm}, None, None, {'deal': hp})
tu8, mo8 = (next(s for s in cat8['weeks']['2026-12-14'] if s['dt'] == d) for d in ('2022-06-14', '2022-06-13'))
check([x['due'] for x in tu8['p']] == [360, 360 + 563, 360 + 1148 + (3540 - 360 - 2160) // 2, 360 + 1515 + (3540 - 360 - 2160), 360 + 1741 + (3540 - 360 - 2160)]
      and tu8['p'][-1]['e'].endswith('|1741|2160') and not any('due' in x for x in mo8['p']),
      f"Tuesday from :06, due where it was but the two breaks cut out, its last stretch ending at :59; Monday on the clock: {[(x['due'], x['e']) for x in tu8['p']]}")
md8 = W.markdown(cat8, rows8, said8, dt.date(2026, 12, 14), 1)
check('1 of its 2 days' in md8 and '— (its own points: 5 segments)' in md8 and 'breaks at 19:08, 25:15' in md8, 'the summary says so')
# deal_points(): his day as he called it; another day his commercials and breaks are found in, on its points; one short of them not
with tempfile.TemporaryDirectory() as td:
    import gzip, json, random
    rnd = random.Random(8)
    loud = lambda n: [rnd.randint(-30, -10) for _ in range(n)]  # noqa: E731
    s1, s2 = loud(30), loud(31)
    def dy(i, at, rec):  # a day's measure: its spots laid into its loudness, its recurring stretches
        lv = loud(2075)
        for a, v in at.items():
            lv[a:a + len(v)] = v
        return {'i': i, 'f': i + '.mp3', 'dt': i, 'secs': 2075.0, 'lv': lv, 'rec': rec}
    heard_day = dy('h', {533: s1, 1711: s2}, [[532.6, 562.6, 4], [1710.8, 1741.4, 6], [1075.0, 1147.6, 7], [1506.7, 1514.5, 10]])
    same_day = dy('s', {600: s1, 1800: s2}, [[600.0, 630.0, 4], [1800.0, 1831.0, 6], [1100.0, 1172.5, 7], [1600.0, 1608.0, 10], [300.0, 305.0, 7]])
    short_day = dy('n', {600: s1}, [[600.0, 630.0, 4], [1100.0, 1172.5, 7], [1600.0, 1608.0, 10]])
    with gzip.open(os.path.join(td, 'clocks_deal.json.gz'), 'wt') as fz:
        json.dump({'files': [heard_day, same_day, short_day]}, fz)
    with open(os.path.join(td, 'deal_heard.json'), 'w') as fz:
        json.dump({'_': '', 'h': {'h.mp3': {'heard': [[533, 562, 'cut', ''], [1075, 1147, 'keep', ''], [1147, 1148, 'break', ''], [1507, 1514, 'keep', ''],
                                                      [1514, 1515, 'break', ''], [1711, 1741, 'cut', '']]}}}, fz)
    dp = W.deal_points(td, os.path.join(td, 'deal_heard.json'))
    check(dp[('h', 'h.mp3')] == ([[532.6, 562.6], [1710.8, 1741.4]], [1148.0, 1515.0]),
          f"his day as he called it, each cut the spot as measured: {dp[('h', 'h.mp3')]}")
    check(dp.get(('s', 's.mp3')) == ([[600.0, 630.0], [1800.0, 1831.0]], [1172.9, 1608.5]) and ('n', 'n.mp3') not in dp,
          f"a day with his commercials and his breaks' stretches found; one without a commercial of his not: {dp}")
# Phil Hendrie's hours, a file each, on their own points where Matt heard every hour of a day: each from :06, due where it
# was but for the breaks cut out; a day with an hour he hasn't heard on the clock; each file as long as it measured, where
# it was measured, and as long as listed where it wasn't
hm = {'1999-12-16': day(1.92, files=3, item='hThu'), '1999-12-15': day(1.92, files=3, item='hWed')}  # 2304 s an hour, as listed
hh = {('hThu', 'hour1.mp3'): ([], [648.0, 1075.0, 1915.0]), ('hThu', 'hour2.mp3'): ([], [665.0]),
      ('hThu', 'hour3.mp3'): ([[100, 130]], [606.0]), ('hWed', 'hour1.mp3'): ([], [600.0]), ('hWed', 'hour2.mp3'): ([], [610.0])}
ln = {('hThu', 'hour1.mp3'): 2326.4, ('hThu', 'hour3.mp3'): 2321.4, ('hWed', 'hour1.mp3'): 2314.9, ('hWed', 'hour3.mp3'): 2314.9}
cat9, rows9, said9 = W.draft(dt.date(2026, 12, 14), 1, {'hendrie': hm}, None, None, {'hendrie': hh}, ln)
th9, we9 = (next(s for s in cat9['weeks']['2026-12-14'] if s['dt'] == d) for d in ('1999-12-16', '1999-12-15'))
s1, s2, s3 = (3540 - 360 - 2326.4) / 3, 3540 - 360 - 2304, 3540 - 360 - 2321.4
check([x['due'] for x in th9['p']] == [360, round(360 + 648 + s1), round(360 + 1075 + 2 * s1), round(360 + 1915 + 3 * s1),
                                       3600 + 360, round(3600 + 360 + 665 + s2), 7200 + 360, 7200 + 360 + 130, round(7200 + 360 + 606 + s3)]
      and th9['p'][3]['e'] == 'hour1.mp3|2326|Thursday 16 December 1999, part 1 of 3|1915|2326.4' and th9['p'][5]['e'].endswith('|2304|Thursday 16 December 1999, part 2 of 3|665|2304')
      and not any('due' in x for x in we9['p']),
      f"Thursday's hours from :06, due where they were but their breaks, each as long as it measured; Wednesday on the clock: {[(x['due'], x['e']) for x in th9['p']]}")
check([x['e'] for x in we9['p']] == [f'hour{n}.mp3|{s}|Wednesday 15 December 1999, part {n} of 3' for n, s in ((1, 2315), (2, 2304), (3, 2315))],
      f"Wednesday on the clock, each hour whole, as long as it measured where it was: {[x['e'] for x in we9['p']]}")
r9 = next(r for r in rows9 if r['date'] == '1999-12-16')
check(r9['own'] == 9 and r9['joins'] == [[648.0, 1075.0, 1915.0], [665.0], [606.0]], f"Thursday's row: {r9}")
md9 = W.markdown(cat9, rows9, said9, dt.date(2026, 12, 14), 1)
check('where Matt heard its breaks, 1 of its 2 days' in md9 and '- Thu 16 Dec 1999: hour 1, breaks at 10:48, 17:55, 31:55; hour 2, breaks at 11:05; hour 3, 1:40–2:10; breaks at 10:06' in md9,
      'the summary says so, hour by hour')
# heard_hours(): his calls on each hour (a held one not), what they cut and where the breaks were; load_lengths(): every
# clocks survey's recordings as measured, but one it couldn't read
with tempfile.TemporaryDirectory() as td:
    import gzip, json
    with open(os.path.join(td, 'hendrie_heard.json'), 'w') as fz:
        json.dump({'_': '', 'p': {'h1.mp3': {'heard': [[0, 17, 'keep', ''], [647, 648, 'break', ''], [1074, 1075, 'break', '']]},
                                  'h2.mp3': {'heard': [[664, 665, 'break', ''], [700, 729, 'cut', '']]},
                                  'h3.mp3': {'heard': [[1, 2, 'break', '']], 'hold': 'not yet'}}}, fz)
    got9 = W.heard_hours(os.path.join(td, 'hendrie_heard.json'))
    check(got9 == {('p', 'h1.mp3'): ([], [648.0, 1075.0]), ('p', 'h2.mp3'): ([[700, 730]], [665.0])}, f'each hour he heard as he called it: {got9}')
    check(W.heard_hours(os.path.join(td, 'none.json')) == {}, 'no calls, no hours')
    for show, fl in (('hendrie', [{'i': 'p', 'f': 'h1.mp3', 'dt': 'x', 'secs': 2326.4}, {'i': 'p', 'f': 'h2.mp3', 'dt': 'x', 'error': 'unread'}]),
                     ('leykis', [{'i': 'l', 'f': 'a.mp3', 'dt': 'y', 'secs': 2468.4}])):
        with gzip.open(os.path.join(td, f'clocks_{show}.json.gz'), 'wt') as fz:
            json.dump({'files': fl}, fz)
    check(W.load_lengths(td) == {('p', 'h1.mp3'): 2326.4, ('l', 'a.mp3'): 2468.4}, f'the measured lengths: {W.load_lengths(td)}')
print(f'{len(fails)} FAILURES' if fails else "WEMP's weekday draft: all held")
sys.exit(1 if fails else 0)
