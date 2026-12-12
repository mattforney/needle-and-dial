#!/usr/bin/env python3
"""WEMP's weekend draft (tools/wemp_weekends.py), on a stand-in survey and stand-in weeknight and weekday drafts:
  - Eastern time across the changes of the clocks, and each weekend slot's place in its week: a Sunday night across a
    change runs an hour short or long, as the air does;
  - an episode's title from its file name, the uploader's notes and misspellings out;
  - Heather Wade's nights: the longest recording of a date, Midnight in the Desert's or The Kingdom of Nye's; a weekend
    night takes the same date in a year sharing the calendar, else the nearest date within three days, an original
    before a replay, then the year nearest 1998; never a night too short or too long, private, flawed or drafted already;
  - the slots: Sunday night on the week's Monday, Saturday night on its Sunday and again from 5 AM, marked a replay;
    Friday night's Coast to Coast AM again on Saturday from 5 AM; RM World Travel's two hours, each from its own item, on
    Saturday at 7 PM, only a Saturday with both; Friday's first two hours of Limbaugh on Sunday at 7 PM;
  - Art Bell's weekend evenings: on Saturday, a Coast to Coast AM from an earlier year than the one sharing the calendar,
    of the same date or within three days of it across New Year too, never a weeknight's; on Sunday a Dreamland of the
    same date, else within three days, else the nearest time of year, else his Midnight in the Desert;
  - The Tech Guy on both afternoons, matched as a weekday is, no guest host's, again from the top for a short day; and
    without a survey, none of these.
  python3 tools/test_wemp_weekends.py
"""
import datetime as dt, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import wemp_weekends as W  # noqa: E402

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
    '1998-12-20': bellnight('Dreamland', 1.85),            # Sun 20 Dec: Dreamland of the same date in 1998
    '1998-12-27': bellnight('Dreamland', 1.0),             # Sun 27 Dec: too short ...
    '1997-12-28': bellnight('Dreamland', 1.6),             # ... so a Sunday a day later, 1997: short of Sunday's two hours
    '1998-12-13': bellnight('Dreamland', 2.0),             # Sun 13 Dec, before the first week: its hour after midnight
    '1996-01-07': bellnight('Dreamland', 1.6),             # Sun 3 Jan 2027: none within three days, so the nearest time of year
    '1995-02-05': bellnight('Dreamland', 1.6),             # ... not this, further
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
li = at.get(((6 * 24 + 19) * H, 'limbaugh'))
check(li and li['dt'] == '2009-12-18' and [x['e'] for x in li['p']] == ['2009-12-18-hour-1.mp3|2200|Friday, part 1 of 3 (replay)', '2009-12-18-hour-2.mp3|2200|Friday, part 2 of 3 (replay)'],
      f"Sunday 7 PM: Friday's first two hours of Limbaugh: {li and li['p']}")
check(cat['sh']['limbaugh'] == weekdays['sh']['limbaugh'] and cat['sh']['mitd']['n'] == 'Midnight in the Desert' and cat['sh']['nye']['c'] == W.TOP,
      f"the shows: {sorted(cat['sh'])}")
short = next(s for s in cat['weeks']['2026-12-28'] if s['sh'] == 'mitd' and s['a'] == H)
room = 4 * W.WD.holds(W.TOP)
check(int(short['p'][1]['e'].split('|')[4]) == round(min(3.23 * H, room - 3.23 * H + W.WD.SPARE)), f"a short night plays again from the top: {short['p'][1]['e']}")
bell = {(r['slot'], r['day']): r['date'] for r in rows if r['slot'].startswith('bell ') and 'day' in r}
check(bell == {('bell saturday', '2026-12-19'): '1997-12-19', ('bell sunday', '2026-12-20'): '1998-12-20', ('bell saturday', '2026-12-26'): '1995-12-27',
               ('bell sunday', '2026-12-27'): '1997-12-28', ('bell saturday', '2027-01-02'): '1997-12-31', ('bell sunday', '2027-01-03'): '1996-01-07'},
      f"Art Bell's weekend evenings: {bell}")
sa = at.get(((5 * 24 + 21) * H, 'c2c'))
check(sa and sa['e'] == (6 * 24 + 1) * H and sa['p'][1]['e'].endswith(f'|0|{min(round(2.8 * H), 4 * 2620 - round(2.8 * H) + W.WN.SPARE)}'),
      f'Saturday 9 PM to 1 AM: an earlier year\'s Coast to Coast AM, again from the top for what\'s left: {sa}')
dr = at.get(((6 * 24 + 22) * H, 'dreamland'))
check(dr and dr['e'] == 7 * 24 * H and cat['sh']['dreamland']['n'] == 'Dreamland' and cat['sh']['dreamland']['c'] == W.TOP, f'Sunday 10 PM to midnight: Dreamland, ending as the week does: {dr}')
check(W.pick_dreamland(dt.date(2026, 12, 20), {'2015-12-21': {'id': 'm', 'show': 'Midnight in the Desert', 'files': ['m.mp3'], 'secs': 9000}}, set())[1] == 'Midnight in the Desert',
      'no Dreamland left: his Midnight in the Desert')
# Dreamland's hour after midnight, the next week's Monday midnight to 1 AM: it carries on where Sunday's stopped
check(dr and [x['e'] for x in dr['p']] == ['Dreamland-0.mp3|6660|0|0|6360'], f"Sunday's: SUNDAY_HOLDS of it, so it ends before midnight: {dr and dr['p']}")
after = lambda wk: next((s for s in cat['weeks'][wk] if s['a'] == 0), None)  # noqa: E731
m21 = after('2026-12-21')
check(m21 and m21['e'] == H and m21['sh'] == 'dreamland' and m21['dt'] == '1998-12-20'
      and [x['e'] for x in m21['p']] == ['Dreamland-0.mp3|6660|0|6360|6660', f'Dreamland-0.mp3|6660|0 (again, from the top)|0|{min(6660, 3 * 3240 - 6660 + W.WD.SPARE)}'],
      f'Monday 21 Dec, midnight to 1 AM: the rest of it, then again from the top: {m21}')
sun27 = next(s for s in cat['weeks']['2026-12-21'] if s['sh'] == 'dreamland' and s['a'] > 0)
m28 = after('2026-12-28')
check([x['e'] for x in sun27['p']] == ['Dreamland-0.mp3|5760|0', 'Dreamland-0.mp3|5760|0 (again, from the top)|0|600']
      and m28 and [x['e'] for x in m28['p']] == [f'Dreamland-0.mp3|5760|0 (again, from the top)|600|{min(5760, 3 * 3240 - 5760 + W.WD.SPARE)}'],
      f"a short one: Sunday's plays it whole and from the top again, Monday's carries on with that: {sun27['p']}, {m28 and m28['p']}")
m14 = after('2026-12-14')
check(m14 and m14['dt'] == '1998-12-13' and m14['p'][0]['e'] == 'Dreamland-0.mp3|7200|0|6360|7200',
      f"the first week's hour after midnight: the Sunday before's, drafted for it: {m14}")
check(any(r['slot'] == 'bell after midnight' and r['week'] == '2026-12-14' and r['sunday'] == '2026-12-13' for r in rows)
      and not any(r.get('date') == '1998-12-13' for r in rows if r['slot'] == 'bell sunday'), 'the Sunday before is no Sunday of the weeks')
check(W.heard(W.split(m21['p'], 100)[0]) == 100 and W.split(m21['p'], 100)[1][0]['e'].endswith('|6460|6660'), 'split cuts a piece in two')
check(W.split(m21['p'], 300) == ([m21['p'][0]], [m21['p'][1]]), "a cut at a piece's end cuts nothing")
lap = {r['day']: r['date'] for r in rows if r['slot'] == 'laporte'}
check(lap.get('2026-12-19') == '2009-12-19' and lap.get('2026-12-20') == '2005-12-18' and not any(v == '2004-12-26' for v in lap.values()),
      f'The Tech Guy: {lap}')
tgs = at.get(((5 * 24 + 16) * H, 'laporte'))
check(tgs and tgs['e'] == (5 * 24 + 19) * H and [x['e'].split('|')[2] for x in tgs['p']][:3] == [f'Saturday 19 December 2009, part {n} of 3' for n in (1, 2, 3)]
      and any('again' in x['e'] for x in tgs['p']), f'Saturday 4 to 7 PM: The Tech Guy, its day in order, again from the top: {tgs and [x["e"] for x in tgs["p"]]}')
check(cat['sh']['laporte']['n'] == 'The Tech Guy' and W.WD.holds(cat['sh']['laporte']['c']) == 2100, f"The Tech Guy's clock: {cat['sh']['laporte']}")
# Limbaugh on his own points: Sunday's replay is the segments of Friday's first two hours, due where they were
pts = {'sh': weekdays['sh'], 'weeks': {'2026-12-14': [dict(rush('2009-12-18'), p=[
    {'i': 'r', 'e': f'h{h + 1}.mp3|2200|Friday, part {h + 1} of 3|{a}|{b}', 'due': h * H + d} for h in range(3) for a, b, d in ((0, 700, 360), (700, 1140, 1330), (1140, 2200, 2000))])]}}
cat4, rows4, _said4 = W.draft(dec, 1, survey, nights, pts)
li4 = next(s for s in cat4['weeks']['2026-12-14'] if s['sh'] == 'limbaugh' and s['a'] == (6 * 24 + 19) * H)
check([x['due'] for x in li4['p']] == [360, 1330, 2000, H + 360, H + 1330, H + 2000] and all(x['e'].endswith(' (replay)|' + x['e'].split('|', 3)[3]) for x in li4['p'])
      and next(r for r in rows4 if r['slot'] == 'limbaugh')['own'] == 6, f"Sunday's Limbaugh on his own points: {li4['p']}")
cat2, rows2, said2 = W.draft(dec, 1, survey, nights, weekdays)
check('laporte' not in cat2['sh'] and 'no survey' in said2['laporte'] and 'bell' in said2 and not any(r['slot'] in ('bell saturday', 'bell sunday') for r in rows2), f'no surveys, no slots: {said2}')
print(f'{len(fails)} FAILURES' if fails else "WEMP's weekend draft: all held")
sys.exit(1 if fails else 0)
