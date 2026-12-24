#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's weekend draft (tools/wemp_weekends.py), on a stand-in survey and stand-in weeknight and weekday drafts:
  - Eastern time across the changes of the clocks, and each weekend slot's place in its week: a Sunday night across a
    change runs an hour short or long, as the air does;
  - an episode's title from its file name, the uploader's notes and misspellings out;
  - Heather Wade's nights: the longest recording of a date, Midnight in the Desert's or The Kingdom of Nye's; a weekend
    night takes the same date in a year sharing the calendar, else the nearest date within three days, an original
    before a replay, then the year nearest 1998; never a night too short or too long, private, flawed or drafted already;
    where her breaks were found, what they leave due where it was, the replay too; a recording with her breaks cut out,
    on its own points where Matt heard them; else whole, on WEMP's top of the hour;
  - the slots: Sunday night on the week's Monday, Saturday night on its Sunday and again from 5 AM, marked a replay;
    Friday night's Coast to Coast AM again on Saturday from 5 AM; RM World Travel's two hours, each from its own item, on
    Saturday at 7 PM, only a Saturday with both, on its own points where its hours' breaks are found (else WEMP's clock),
    found from Matt's calls on one Saturday's hours; Friday's three hours of Limbaugh on Sunday from 7 to 10 PM, on his
    points when Friday's are;
  - Art Bell's weekend evenings: on Saturday, a Coast to Coast AM from an earlier year than the one sharing the calendar,
    of the same date or within three days of it across New Year too, never a weeknight's; on Sunday his Midnight in the
    Desert of the same date in a year sharing the calendar, else the nearest time of year, never one too long for its
    three hours, on its own points: its first two hours to midnight, its third the next week's Monday midnight to 1 AM,
    from where Sunday's ended; the first week's that of the Sunday before, drafted after the weeks' own; its hours where
    the clocks survey heard them open, its segments cut at its pauses;
  - The Tech Guy on both afternoons, matched as a weekday is, no guest host's, again from the top for a short day; and
    without a survey, none of these.
  python3 tools/test_wemp_weekends.py
"""
import datetime as dt, os, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import wemp_weekends as W  # noqa: E402
import wemp_points as WP  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print('FAIL', msg)


H = 3600
utc = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc)  # noqa: E731
check(W.eastern(dt.date(2026, 12, 20), 1) == utc(2026, 12, 20, 6), 'a December night at 1 AM is 6:00 UTC')
check(W.eastern(dt.date(2026, 7, 5), 19) == utc(2026, 7, 5, 23), 'a July evening at 7 PM is 23:00 UTC')
check(W.eastern(dt.date(2027, 3, 14), 1) == utc(2027, 3, 14, 6) and W.eastern(dt.date(2027, 3, 14), 5) == utc(2027, 3, 14, 9),
      'the clocks go forward at 2 AM on 14 March 2027: 1 AM standard, 5 AM daylight')
check(W.eastern(dt.date(2026, 11, 1), 1) == utc(2026, 11, 1, 5) and W.eastern(dt.date(2026, 11, 1), 5) == utc(2026, 11, 1, 10),
      'the clocks go back at 2 AM on 1 November 2026: 1 AM daylight (the first of two), 5 AM standard')
dec = dt.date(2026, 12, 14)
check(W.span(dec, W.SUN, 1, 5) == ((6 * 24 + 1) * H, (6 * 24 + 5) * H) and W.span(dec, 0, 1, 5) == (H, 5 * H), 'December: Sunday and Monday 1 to 5 AM')
check(W.span(dec, W.SAT, 19, 21) == ((5 * 24 + 19) * H, (5 * 24 + 21) * H), 'Saturday 7 to 9 PM')
a, e = W.span(dt.date(2027, 3, 8), W.SUN, 1, 5)
check((a, e - a) == ((6 * 24 + 1) * H, 3 * H), f'Sunday 14 March 2027, 1 to 5 AM: {a}, {e - a} s, three hours of air')
a, e = W.span(dt.date(2027, 11, 1), W.SUN, 1, 5)
check((a, e - a) == ((6 * 24 + 1) * H, 5 * H), f'Sunday 7 November 2027, 1 to 5 AM: {a}, {e - a} s, five hours of air')
check(W.span(dt.date(2027, 11, 1), W.SUN, 19, 21)[0] == (6 * 24 + 20) * H, 'that Sunday at 7 PM is an hour later into the week')

for name, want in [('2018/20181219 - Terry Lovelace - Incident at devils den.mp3', 'Terry Lovelace - Incident at Devils Den'),
                   ('2018/20180102 - MITD - Wayne Mallows - Vampyre Tales.mp3', 'Wayne Mallows - Vampyre Tales'),
                   ('2018/20181227 - Dr Stephen Braude - Psychokinesis.mp3.mp3', 'Dr Stephen Braude - Psychokinesis'),
                   ('2018/20181228 - Peter Maxwell Stattery - Eceti Australia.mp3', 'Peter Maxwell Slattery - ECETI Australia'),
                   ('2018/20181203 - TKON on LNM - Bill Bean - The Spiritual Warrior.mp3', 'Bill Bean - The Spiritual Warrior'),
                   ('2021/20210101 - 2021 Predictions Night 2.mp3', '2021 Predictions Night 2'),
                   ('20241004 - Open Lines - Is Society Falling Apart.mp3', 'Open Lines - Is Society Falling Apart')]:
    check(W.episode_title(name) == want, f'{name!r} titled {W.episode_title(name)!r}, not {want!r}')


def f(name, hours, private=False, creator=''):
    return {'name': name, 'secs': hours * H, 'private': private, 'creator': creator}


survey = {'kinds': {'Weekend overnights': {'read': {
    'Heather-Wade-2018-Archive': {'item': {'creator': 'Heather Wade', 'restricted': False}, 'files': [
        f('2018/20181213 - Jason Offutt - Time Travel.mp3', 3.98),          # Sun 13 Dec 2026: the same date, 2018
        f('2018/20181219 - Dr G - 55 min Extra Edition.mp3', 0.93),         # Sat 19 Dec: not this, an extra hour of the date ...
        f('2018/20181219 - Terry Lovelace - Incident at devils den.mp3', 3.99),  # ... but the night's own
        f('2018/20181220 - Open Lines - Replay of Best Calls.mp3', 3.9),    # Sun 20 Dec: a replay, so ...
        f('2018/20181221 - Open Lines - Winter Solstice.mp3', 5.6),         # ... not too long a night either ...
        f('2018/20181218 - Michael - 11 days.mp3', 3.98),                   # ... but this one, two days earlier
        f('2018/20181227 - Braude - Psychokinesis.mp3', 2.0),               # Sat 26 Dec: too short to count
        f('2018/20181228 - Slattery - ECETI.mp3', 3.98, private=True),      # ... and private
        f('2018/20181229 - INCOMPLETE - missing 40 min of audio.mp3', 3.5),  # ... and flawed: no night
        f('2018/20180102 - MITD - Wayne Mallows - Vampyre Tales.mp3', 3.23, creator='Midnight in the Desert'),
    ]},
    'Heather-Wade-2020-Archive': {'item': {'creator': 'Heather Wade', 'restricted': False}, 'files': [
        f('2020/20201220 - Open Lines - Our Year Ahead.mp3', 4.0),          # Sun 20 Dec: a year further from 1998 than 2018's
        f('2020/20201226 - Open Lines - Missing Time.mp3', 3.9),            # Sat 26 Dec: "Missing Time" is a subject, not a flaw
    ]},
    'Heather-Wade-2021-Archive': {'item': {'creator': 'Heather Wade', 'restricted': False}, 'files': [
        f('2021/20210103 - Open Lines - The Year Ahead.mp3', 4.1),          # Sun 3 Jan 2027: the same date in 2021, 2027's twin
    ]},
}}, 'Travel': {'read': {
    'maxa21a': {'item': {'creator': 'RMWorldTravel', 'restricted': False}, 'files': [f('x-rmaxa_sat_20241221a.mp3', 0.76)]},
    'maxa21b': {'item': {'creator': 'RMWorldTravel', 'restricted': False}, 'files': [f('x-rmaxa_sat_20241221b.mp3', 0.76)]},
    'maxa28b': {'item': {'creator': 'RMWorldTravel', 'restricted': False}, 'files': [f('x-rmaxa_sat_20241228b.mp3', 0.76)]},  # its first hour isn't there
    'maxa04a': {'item': {'creator': 'RMWorldTravel', 'restricted': False}, 'files': [f('x-rmaxa_sat_20250104a.mp3', 0.76)]},
    'maxa04b': {'item': {'creator': 'RMWorldTravel', 'restricted': False}, 'files': [f('x-rmaxa_sat_20250104b.mp3', 0.76)]},
}}}}
days = W.wade_days(survey)
check('Lovelace' in days['2018-12-19']['files'][0][0], "a date's longest recording is its night, not its extra hour")
check(days['2018-01-02']['sh'] == 'mitd' and days['2018-12-13']['sh'] == 'nye', 'Midnight in the Desert early in 2018, The Kingdom of Nye later')
check(days['2018-12-29']['flaw'] and not days['2020-12-26']['flaw'] and days['2018-12-20']['repeat'], 'flaws and replays named in titles')

bell = lambda d, secs: {'a': (5 * 24 + 1) * H, 'e': (5 * 24 + 5) * H, 'sh': 'c2c', 'dt': d, 'p': [  # noqa: E731
    {'i': 'bell', 'e': f'{d}.mp3|{secs}|A Night'}, {'i': 'bell', 'e': f'{d}.mp3|{secs}|A Night (again, from the top)|0|1800'}]}
nights = {'weeks': {'2026-12-14': [bell('1997-12-18', 9000)], '2026-12-21': [bell('2002-12-25', 9500)]}}  # none the third week
rush = lambda d: {'a': (4 * 24 + 15) * H, 'e': (4 * 24 + 18) * H, 'sh': 'limbaugh', 'dt': d, 'p': [  # noqa: E731
    {'i': 'r' + d, 'e': f'{d}-hour-{n}.mp3|2200|Friday, part {n} of 3'} for n in (1, 2, 3)]}
weekdays = {'sh': {'limbaugh': {'n': 'The Rush Limbaugh Show', 'a': 'Rush Limbaugh', 'c': [[0, 360, 'top']]}},
            'weeks': {'2026-12-14': [rush('2009-12-18')], '2026-12-21': [rush('2005-12-23')], '2026-12-28': [rush('2010-01-01')]}}
bellnight = lambda show, hours, files=1, stream=False: {'id': 'bell', 'show': show, 'files': [f'{show}-{n}.mp3' for n in range(files)],  # noqa: E731
                                                       'secs': round(hours * H), 'stream': stream}
artbell = {
    '1997-12-19': bellnight('Coast to Coast AM', 2.8),     # Sat 19 Dec 2026: the same date the nearest year before 1998
    '1996-12-19': bellnight('Coast to Coast AM', 2.9),     # ... not this, a year further
    '1997-12-18': bellnight('Coast to Coast AM', 2.9),     # a weeknight's already: never again
    '1997-12-26': bellnight('Dreamland', 1.8),             # Sat 26 Dec: not a Coast to Coast AM ...
    '1996-12-26': bellnight('Coast to Coast AM', 2.9, files=2),  # ... nor a night in two files ...
    '1995-12-27': bellnight('Coast to Coast AM', 2.5),     # ... so this, a day later
    '1999-12-26': bellnight('Coast to Coast AM', 2.9),     # ... never a later year's
    '1998-01-02': bellnight('Coast to Coast AM', 1.2),     # Sat 2 Jan 2027: a fragment ...
    '1997-12-31': bellnight('Coast to Coast AM', 2.7),     # ... so 31 Dec 1997, two days earlier across New Year
    '1998-12-20': bellnight('Dreamland', 1.85),            # Sun 20 Dec: no Dreamland now ...
    '2015-12-20': bellnight('Midnight in the Desert', 2.4),  # ... but Midnight in the Desert of the same date in 2015
    '2015-12-27': bellnight('Midnight in the Desert', 2.7),  # Sun 27 Dec: too long for its three hours ...
    '2015-12-28': bellnight('Midnight in the Desert', 2.3),  # ... so the nearest time of year, a day later
    '2015-12-24': bellnight('Midnight in the Desert', 2.3),  # ... not three days earlier
    '2016-01-04': bellnight('Midnight in the Desert', 2.4, files=2),  # Sun 3 Jan 2027: not a night in two files ...
    '2015-12-29': bellnight('Midnight in the Desert', 2.35),  # ... so five days earlier, across New Year
    '2015-12-11': bellnight('Midnight in the Desert', 2.4),  # Sun 13 Dec, before the first week: its third hour after midnight
}
tg = lambda hours, files=3, guest=False: {'id': 'tg', 'files': [[f'tg{n}.mp3', hours * H / files, '', False] for n in range(files)], 'guest': guest, 'repeat': False}  # noqa: E731
laporte = {
    '2009-12-19': tg(1.5),                 # Sat 19 Dec 2026: the same date in 2009, sharing the calendar
    '2009-12-20': tg(1.8, guest=True),     # Sun 20 Dec: a guest host's, so ...
    '2005-12-18': tg(1.6),                 # ... the same weekday two days earlier
    '2004-12-26': tg(1.0),                 # too short a day
}
cat, rows, said = W.draft(dec, 3, survey, nights, weekdays, artbell, laporte)
wade = {r['night']: r['date'] for r in rows if r['slot'] == 'wade'}
# Sun 27 Dec has no night within three days (too short, private, flawed, or drafted), so the nearest time of year: 2 Jan
# 2018's; Sat 2 Jan 2027 then takes 3 Jan 2021's, a day later
check(wade == {'2026-12-13': '2018-12-13', '2026-12-19': '2018-12-19', '2026-12-20': '2018-12-18', '2026-12-26': '2020-12-26',
               '2026-12-27': '2018-01-02', '2027-01-02': '2021-01-03'}, f"Heather Wade's nights: {wade}")
# 3 Jan 2027 is Sunday night of the week of 4 Jan, not drafted here; its 2021 twin would match it
check(W.pick_night(dt.date(2027, 1, 3), days, set(), 5 * H)[0] == '2021-01-03', '3 Jan 2027: the same date in 2021, which shares its calendar')
check(W.pick_night(dt.date(2026, 3, 1), days, set(), 5 * H)[1].endswith('days off'), 'a night far from any of hers: the nearest time of year')

wk = cat['weeks']['2026-12-14']
check([s['a'] for s in wk] == sorted(s['a'] for s in wk), "the week's slots out of order")
at = {(s['a'], s['sh']): s for s in wk}
mon = at.get((H, 'nye'))
check(mon and mon['dt'] == '2018-12-13' and mon['e'] == 5 * H, 'Sunday 13 Dec\'s night on the week\'s Monday, 1 to 5 AM')
sun, rep = at.get(((6 * 24 + 1) * H, 'nye')), at.get(((6 * 24 + 5) * H, 'nye'))
check(sun and rep and rep['dt'] == sun['dt'] == '2018-12-19' and rep['e'] - rep['a'] == 4 * H, 'Saturday night\'s Heather Wade on Sunday, 1 AM and again 5 AM')
check(rep and [x['e'].split('|')[0] for x in rep['p']] == [x['e'].split('|')[0] for x in sun['p']] and all(x['e'].split('|')[2].endswith(' (replay)') for x in rep['p']),
      'the replay: the same pieces, marked')
br = at.get(((5 * 24 + 5) * H, 'c2c'))
check(br and br['dt'] == '1997-12-18' and br['p'][0]['e'] == '1997-12-18.mp3|9000|A Night (replay)' and br['p'][1]['e'] == '1997-12-18.mp3|9000|A Night (again, from the top)|0|1800',
      f'Saturday 5 AM: Friday night\'s Bell again, its again-from-the-top kept: {br and br["p"]}')
check(not any(s['a'] == (5 * 24 + 5) * H for s in cat['weeks']['2026-12-28']) and any(r['slot'] == 'bell replay' and r['week'] == '2026-12-28' and not r['date'] for r in rows),
      'no Friday night, no replay')
mx = at.get(((5 * 24 + 19) * H, 'maxa'))
check(mx and mx['dt'] == '2024-12-21' and [x['i'] for x in mx['p']] == ['maxa21a', 'maxa21b'] and mx['p'][1]['e'].endswith('Saturday 21 December 2024, part 2 of 2'),
      f'Saturday 7 PM: RM World Travel, each hour from its own item: {mx and mx["p"]}')
# 26 Dec: 28 Dec 2024 hasn't both hours, so the nearest time of year left, 4 Jan 2025; then 2 Jan 2027 has none
check([s['dt'] for s in cat['weeks']['2026-12-21'] if s['sh'] == 'maxa'] == ['2025-01-04'], "26 Dec: 4 Jan 2025's Saturday")
check(not any(s['sh'] == 'maxa' for s in cat['weeks']['2026-12-28']), '2 Jan 2027: none left')
check(W.WD.holds(cat['sh']['maxa']['c']) >= round(0.76 * H) and [b[1] for b in cat['sh']['maxa']['c'] if b[2] == 'float'] == [60, 60],
      f"RM World Travel's clock holds its hour: {cat['sh']['maxa']['c']}")
# RM World Travel on its own points, where its hours' breaks are found (maxa_points()): 21 Dec 2024's; 4 Jan 2025's aren't
ca, cb = [[540, 659], [1308, 1367], [1787, 1966]], [[540, 658], [1308, 1367], [1787, 1966]]
pts = {('maxa21a', 'x-rmaxa_sat_20241221a.mp3'): (ca, [2327.0]), ('maxa21b', 'x-rmaxa_sat_20241221b.mp3'): (cb, [2327.0]),
       ('maxa04a', 'x-rmaxa_sat_20250104a.mp3'): (None, [2327.0])}
catm, rowsm, _sm = W.draft(dec, 3, survey, nights, weekdays, artbell, laporte, None, None, None, pts)
mo = next(s for s in catm['weeks']['2026-12-14'] if s['sh'] == 'maxa')
check([x['due'] for x in mo['p']] == [360, 1019, 1727, 2326, 3131, H + 360, H + 1018, H + 1727, H + 2326, H + 3131]
      and mo['p'][4]['e'].endswith('|2327|2736') and mo['p'][1]['e'].endswith('Saturday 21 December 2024, part 1 of 2|659|1308'),
      f"Sat 19 Dec: each hour from :06, due where it was but the break cut out, its last stretch ending at :59: {[(x['due'], x['e']) for x in mo['p']]}")
m4 = next(s for s in catm['weeks']['2026-12-21'] if s['sh'] == 'maxa')
rm = [r for r in rowsm if r['slot'] == 'maxa' and r['date']]
check(not any('due' in x for x in m4['p']) and [bool(r.get('own')) for r in rm] == [True, False],
      f"Sat 26 Dec: an hour whose breaks weren't found, on WEMP's clock as before: {m4['p']}")
mdm = W.markdown(catm, rowsm, _sm, dec, 3)
check('on its own points: 6.0, 5.9 min cut' in mdm and "on WEMP's clock" in mdm and 'hour 1 9:00–10:59, 21:48–22:47, 29:47–32:46, break at 38:47' in mdm,
      'the summary says how each Saturday plays')
# maxa_points(): his calls on one Saturday's hours, the commercials laid over another's, else cut where his hour had them
with tempfile.TemporaryDirectory() as td:
    import gzip, json, random
    rnd = random.Random(4)
    loud = lambda n: [rnd.randint(-30, -10) for _ in range(n)]  # noqa: E731
    pod = loud(119)
    def hr(i, f, at):  # an hour's measure: its breaks' stretches recurring, at laid into its loudness
        lv = loud(2736)
        for a, v in at.items():
            lv[a:a + len(v)] = v
        return {'i': i, 'f': f, 'dt': f[-13:-5], 'secs': 2736.0, 'lv': lv, 'rec': [[528, 681, 2], [1298, 1394, 2]]}
    clk = {'files': [hr('A', 'x-rmaxa_sat_20241221a.mp3', {540: pod}), hr('C', 'x-rmaxa_sat_20241228a.mp3', {542: pod})]}
    with gzip.open(os.path.join(td, 'clocks_maxa.json.gz'), 'wt') as fz:
        json.dump(clk, fz)
    with open(os.path.join(td, 'maxa_heard.json'), 'w') as fz:
        json.dump({'_': '', 'A': {'x-rmaxa_sat_20241221a.mp3': {'heard': [[528, 539, 'keep', ''], [540, 658, 'cut', ''], [659, 681, 'keep', ''],
                                                                        [1298, 1307, 'keep', ''], [1308, 1366, 'cut', ''], [1367, 1394, 'keep', ''],
                                                                        [2326, 2327, 'break', '']]}}}, fz)
    mp = W.maxa_points(td, os.path.join(td, 'maxa_heard.json'))
    check(mp[('A', 'x-rmaxa_sat_20241221a.mp3')] == ([[540.0, 659.0], [1308.0, 1367.0]], [2327.0])
          and mp[('C', 'x-rmaxa_sat_20241228a.mp3')] == ([[542.0, 661.0], [1308.0, 1367.0]], [2327.0]),
          f"his hour as he called it; another week's: its commercials where they fit, a break they don't fit where his had it, his break cut out: {mp}")
    check(W.maxa_points(os.path.join(td, 'none'), os.path.join(td, 'maxa_heard.json')) is None, 'no survey: none')
li = at.get(((6 * 24 + 19) * H, 'limbaugh'))
check(li and li['dt'] == '2009-12-18' and li['e'] == (6 * 24 + 22) * H and [x['e'] for x in li['p']] == [f'2009-12-18-hour-{n}.mp3|2200|Friday, part {n} of 3 (replay)' for n in (1, 2, 3)],
      f"Sunday 7 to 10 PM: Friday's three hours of Limbaugh: {li and li['p']}")
check(cat['sh']['limbaugh'] == weekdays['sh']['limbaugh'] and cat['sh']['mitd']['n'] == 'Midnight in the Desert' and cat['sh']['nye']['c'] == W.TOP,
      f"the shows: {sorted(cat['sh'])}")
short = next(s for s in cat['weeks']['2026-12-28'] if s['sh'] == 'mitd' and s['a'] == H)
room = 4 * W.WD.holds(W.TOP)
check(int(short['p'][1]['e'].split('|')[4]) == round(min(3.23 * H, room - 3.23 * H + W.WD.SPARE)), f"a short night plays again from the top: {short['p'][1]['e']}")
bell = {(r['slot'], r['day']): r['date'] for r in rows if r['slot'].startswith('bell ') and 'day' in r}
check(bell == {('bell saturday', '2026-12-19'): '1997-12-19', ('bell sunday', '2026-12-20'): '2015-12-20', ('bell saturday', '2026-12-26'): '1995-12-27',
               ('bell sunday', '2026-12-27'): '2015-12-28', ('bell saturday', '2027-01-02'): '1997-12-31', ('bell sunday', '2027-01-03'): '2015-12-29'},
      f"Art Bell's weekend evenings: {bell}")
sa = at.get(((5 * 24 + 21) * H, 'c2c'))
check(sa and sa['e'] == (6 * 24 + 1) * H and sa['p'][1]['e'].endswith(f'|0|{min(round(2.8 * H), 4 * 2620 - round(2.8 * H) + W.WN.SPARE)}'),
      f'Saturday 9 PM to 1 AM: an earlier year\'s Coast to Coast AM, again from the top for what\'s left: {sa}')
# Sunday 10 PM to 1 AM: Midnight in the Desert on its own points, its third hour the next week's Monday midnight to 1 AM
mi = at.get(((6 * 24 + 22) * H, 'mitdbell'))
S20 = round(2.4 * H)
span_of = lambda x: tuple(float(v) for v in x['e'].split('|')[3:5])  # noqa: E731
check(mi and mi['e'] == 7 * 24 * H and mi['dt'] == '2015-12-20' and cat['sh']['mitdbell'] == {'n': 'Midnight in the Desert', 'a': 'Art Bell', 'c': W.TOP}
      and 'dreamland' not in cat['sh'], f'Sunday 10 PM to midnight: Midnight in the Desert, ending as the week does: {mi}')
check(mi and [x['due'] // H for x in mi['p']] == [0, 0, 0, 1, 1, 1] and mi['p'][0]['due'] == 360 and mi['p'][3]['due'] == H + 360
      and span_of(mi['p'][0])[0] == 0 and abs(span_of(mi['p'][-1])[1] - S20 * 2 / 3) <= 1
      and all(span_of(a)[1] == span_of(b)[0] for a, b in zip(mi['p'], mi['p'][1:], strict=False)), f'its first two hours, a segment of a third of an hour each: {mi and mi["p"]}')
m21 = next((s for s in cat['weeks']['2026-12-21'] if s['a'] == 0), None)
check(m21 and m21['e'] == H and m21['sh'] == 'mitdbell' and m21['dt'] == '2015-12-20' and [x['due'] // H for x in m21['p']] == [0, 0, 0]
      and m21['p'][0]['due'] == 360 and span_of(m21['p'][0])[0] == span_of(mi['p'][-1])[1] and span_of(m21['p'][-1])[1] == S20,
      f"Monday 21 Dec, midnight to 1 AM: its third hour, from where Sunday's ended to its end: {m21}")
last = lambda p: p['due'] + span_of(p)[1] - span_of(p)[0]  # noqa: E731
check(all(abs(last(p) % H - WP.LAST_END) <= 1 for p in (mi['p'][2], mi['p'][5], m21['p'][2])), 'each hour of it ends at :59')
m14 = next((s for s in cat['weeks']['2026-12-14'] if s['a'] == 0), None)
check(m14 and m14['dt'] == '2015-12-11' and span_of(m14['p'][0])[0] == round(2.4 * H * 2 / 3, 1),
      f"the first week's hour after midnight: the third hour of the Sunday before's, drafted for it: {m14}")
check(any(r['slot'] == 'bell after midnight' and r['week'] == '2026-12-14' and r['sunday'] == '2026-12-13' for r in rows)
      and not any(r.get('date') == '2015-12-11' for r in rows if r['slot'] == 'bell sunday'), 'the Sunday before is no Sunday of the weeks')
check(W.pick_mitd(dt.date(2026, 12, 20), {'2015-12-21': {'id': 'm', 'show': 'Midnight in the Desert', 'files': ['m.mp3'], 'secs': W.MITD_MAX + 1}}, set()) is None,
      'one too long for its three hours never')
# Measured (the clocks survey): its hours turn and its segments end where its bumper music starts, or a bumper plays again
lef = [50] * S20
for a in (1500, 2700, 2715, 4300, 5640):  # hour 1's break; its hour turning (music, a word over it); hour 2's; hour 3's
    for t in range(a, a + 10):
        lef[t] = 4
clk = {'files': [{'i': 'bell', 'f': 'Midnight in the Desert-0.mp3', 'lef': lef, 'sil': [[3700, 3701, -60]], 'rec': [[1000, 1004, 7], [5630, 5636, 3]]}]}
cat6, rows6, _s6 = W.draft(dec, 1, survey, nights, weekdays, artbell, laporte, clk)
mi6 = next(s for s in cat6['weeks']['2026-12-14'] if s['sh'] == 'mitdbell' and s['a'] > 0)
r6 = next(r for r in rows6 if r['slot'] == 'bell sunday' and r['date'])
check([span_of(x)[1] for x in mi6['p']] == [1000.0, 1500.0, 2700.0, 3700.5, 4300.0, 5630.0] and r6['seams'] == [0.0, 2700.0, 5630.0] and r6['heard'] == 2,
      f"measured: its hours turn at its music, its segments end at its breaks, else at a pause: {[x['e'] for x in mi6['p']]}, {r6}")
lap = {r['day']: r['date'] for r in rows if r['slot'] == 'laporte'}
check(lap.get('2026-12-19') == '2009-12-19' and lap.get('2026-12-20') == '2005-12-18' and not any(v == '2004-12-26' for v in lap.values()),
      f'The Tech Guy: {lap}')
tgs = at.get(((5 * 24 + 16) * H, 'laporte'))
check(tgs and tgs['e'] == (5 * 24 + 19) * H and [x['e'].split('|')[2] for x in tgs['p']][:3] == [f'Saturday 19 December 2009, part {n} of 3' for n in (1, 2, 3)]
      and any('again' in x['e'] for x in tgs['p']), f'Saturday 4 to 7 PM: The Tech Guy, its day in order, again from the top: {tgs and [x["e"] for x in tgs["p"]]}')
check(cat['sh']['laporte']['n'] == 'The Tech Guy' and W.WD.holds(cat['sh']['laporte']['c']) == 2100, f"The Tech Guy's clock: {cat['sh']['laporte']}")
# Limbaugh on his own points: Sunday's replay is the segments of Friday's three hours, due where they were
pts = {'sh': weekdays['sh'], 'weeks': {'2026-12-14': [dict(rush('2009-12-18'), p=[
    {'i': 'r', 'e': f'h{h + 1}.mp3|2200|Friday, part {h + 1} of 3|{a}|{b}', 'due': h * H + d} for h in range(3) for a, b, d in ((0, 700, 360), (700, 1140, 1330), (1140, 2200, 2000))])]}}
cat4, rows4, _said4 = W.draft(dec, 1, survey, nights, pts)
li4 = next(s for s in cat4['weeks']['2026-12-14'] if s['sh'] == 'limbaugh' and s['a'] == (6 * 24 + 19) * H)
check([x['due'] for x in li4['p']] == [h * H + d for h in range(3) for d in (360, 1330, 2000)] and all(x['e'].endswith(' (replay)|' + x['e'].split('|', 3)[3]) for x in li4['p'])
      and next(r for r in rows4 if r['slot'] == 'limbaugh')['own'] == 9, f"Sunday's Limbaugh on his own points: {li4['p']}")
# Heather Wade on her own points where her breaks were found: 19 Dec 2018's night measured, 13 Dec's not
wc = {('Heather-Wade-2018-Archive', '2018/20181219 - Terry Lovelace - Incident at devils den.mp3'): [[1651, 1888], [3455, 3672], [5268, 5501]],
      ('Heather-Wade-2018-Archive', '2018/20181213 - Jason Offutt - Time Travel.mp3'): None}
cat7, rows7, _s7 = W.draft(dec, 1, survey, nights, weekdays, artbell, laporte, None, wc)
at7 = {(s['a'], s['sh']): s for s in cat7['weeks']['2026-12-14']}
sun7, rep7, mon7 = at7.get(((6 * 24 + 1) * H, 'nye')), at7.get(((6 * 24 + 5) * H, 'nye')), at7.get((H, 'nye'))
spans7 = [tuple(float(v) for v in x['e'].split('|')[3:5]) for x in sun7['p']]
check(spans7 == [(0, 1651), (1888, 3455), (3672, 5268), (5501, round(3.99 * H))] and [x['due'] for x in sun7['p']] == [0, 1888, 3672, 5501],
      f'Saturday night: what her breaks leave, each due where it was: {[x["e"] for x in sun7["p"]]}')
check([x['due'] for x in rep7['p']] == [x['due'] for x in sun7['p']] and all(x['e'].split('|')[2].endswith(' (replay)') for x in rep7['p']),
      'the replay at 5 AM: the same, due the same in its slot, marked')
check(not any('due' in x for x in mon7['p']), "13 Dec's night not measured: whole, on WEMP's top of the hour")
r7 = next(r for r in rows7 if r['slot'] == 'wade' and r['date'] == '2018-12-19')
check(r7['own'] == 4 and r7['breaks'] == 3 and r7['cut_min'] == round((237 + 217 + 233) / 60), f'its row: {r7}')
md7 = W.markdown(cat7, rows7, _s7, dec, 1)
check('(its own points: 4 stretches, her 3 breaks cut, 11 min)' in md7 and 'Wed 19 Dec 2018: 0:27:31–0:31:28' in md7, 'the summary says so')
# Her Midnight in the Desert, its breaks cut out of the recording, on its own points where Matt heard them (17 Dec 2026)
mitd = ('Heather-Wade-2018-Archive', '2018/20180102 - MITD - Wayne Mallows - Vampyre Tales.mp3')
joins = WP.called_breaks(WP.heard_calls(os.path.join(W.ROOT, 'research', 'wemp', 'wade_heard.json'))[mitd])
cat8, rows8, _s8 = W.draft(dec, 3, survey, nights, weekdays, artbell, laporte, None, None, {mitd: joins})
m8 = next(s for s in cat8['weeks']['2026-12-28'] if s['sh'] == 'mitd' and s['a'] == H)
ends8 = [float(x['e'].split('|')[4]) for x in m8['p']]
check(len(joins) == 7 and [x['due'] // H for x in m8['p']] == [0, 0, 1, 1, 2, 2, 3, 3] and all(x['due'] % H == 360 for x in m8['p'][::2])
      and ends8 == joins + [round(3.23 * H, 1)] and all(abs(x['due'] % H + b - a - 3540) < 1 for x, (a, b) in zip(m8['p'][1::2], list(zip([0.0] + ends8, ends8, strict=False))[1::2], strict=True)),
      f"Sun 27 Dec's night of 2 Jan 2018: an hour of hers an hour of the slot, from :06, the last ending at :59, cut at her breaks: {[(x['due'], x['e']) for x in m8['p']]}")
r8 = next(r for r in rows8 if r['slot'] == 'wade' and r['date'] == '2018-01-02')
md8 = W.markdown(cat8, rows8, _s8, dec, 3)
check(r8['own'] == 8 and '(its own points: 8 segments, her 7 breaks as Matt heard them)' in md8 and '0:47:35 (the hour)' in md8, f'its row, and the summary: {r8}')
cat2, rows2, said2 = W.draft(dec, 1, survey, nights, weekdays)
check('laporte' not in cat2['sh'] and 'no survey' in said2['laporte'] and 'bell' in said2 and not any(r['slot'] in ('bell saturday', 'bell sunday') for r in rows2), f'no surveys, no slots: {said2}')
print(f'{len(fails)} FAILURES' if fails else "WEMP's weekend draft: all held")
sys.exit(1 if fails else 0)
