#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's weeknight draft (tools/wemp_draft.py), on a stand-in survey of Art Bell's nights:
  - each weeknight's block is 1 to 5 AM Eastern the morning after the night's date, in its week's seconds;
  - a night takes the show of its date in the year sharing the calendar (1998 for 2026, 1999 for 2027); else the same
    date in the nearest year; else the nearest date in the shared year; never a fragment, a night in several files,
    a stream-only one, or a show already drafted;
  - a night that runs short plays again from the top, as much as the block needs and no more than the show; a long
    one doesn't;
  - the names come out of the file names readably.
  python3 tools/test_wemp_draft.py
"""
import datetime as dt, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import wemp_draft as W  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)


def night(key, hours, files=1, show='Coast to Coast AM', stream=False, name=None):
    return key, {'id': 'item-' + key, 'show': show, 'host': 'bell', 'secs': int(hours * 3600), 'stream': stream,
                 'files': [name or f'{key} - Coast to Coast AM with Art Bell - Guest {key}.mp3'] * files}


best = dict([
    night('1998-12-14', 3.1),                    # Mon: its own date
    night('1998-12-15', 1.2),                    # Tue: a fragment, so another year's
    night('1997-12-15', 2.6),
    night('2006-12-15', 2.9),
    night('1998-12-16', 2.8, files=3),           # Wed: in three files, so not yet
    night('1998-12-17', 2.5, stream=True),       # Thu: stream-only, so the next nearest date
    night('1998-12-18', 2.4),
    night('1999-12-17', 2.2),                    # ... unless the same date in another year: this one
    night('1993-12-18', 2.0),                    # Fri: its own, which Wednesday's near-date search mustn't take
    night('1999-01-01', 4.0),                    # 2027's calendar is 1999's
])
cat, rows = W.draft(dt.date(2026, 12, 14), 1, best)
got = {r['night']: r.get('date') for r in rows}
check(got['2026-12-14'] == '1998-12-14', f"Monday's show: {got['2026-12-14']}")
check(got['2026-12-15'] == '1997-12-15', f"Tuesday's show, its own a fragment: {got['2026-12-15']} (want the nearest year's, 1997)")
check(got['2026-12-16'] is None, f"Wednesday took {got['2026-12-16']}: a night in three files, or another night's own date")
check(got['2026-12-17'] == '1999-12-17', f"Thursday's show, its own stream-only: {got['2026-12-17']}")
check(got['2026-12-18'] == '1998-12-18', f"Friday's show: {got['2026-12-18']}")
check(len({d for d in got.values() if d}) == len([d for d in got.values() if d]), f'a show drafted twice: {got}')
# The blocks: Tuesday to Saturday, 1 to 5 AM Eastern, in the week's seconds (a week of standard time).
sl = cat['weeks']['2026-12-14']
want = [(dt.date.fromisoformat(r['night']).weekday() + 1) * 86400 + 3600 for r in rows if r.get('date')]
check([s['a'] for s in sl] == want, f"blocks at {[s['a'] for s in sl]}, not {want}")
check(all(s['e'] - s['a'] == 4 * 3600 for s in sl), 'a block not four hours long')
check(all(s['sh'] == 'c2c' and s['dt'] for s in sl), 'a block without its show or date')
# Again from the top: the short night as much as the block needs, the long one not at all.
for s in sl:
    secs = int(s['p'][0]['e'].split('|')[1])
    if secs >= W.HOLDS:
        check(len(s['p']) == 1, f"{s['dt']}: runs {secs} s and still plays again")
    else:
        f, d, t, r0, r1 = s['p'][1]['e'].split('|')
        check(f == s['p'][0]['e'].split('|')[0] and r0 == '0', f"{s['dt']}: the repeat isn't the show's own file from the top")
        check(int(r1) == min(secs, W.HOLDS - secs + W.SPARE), f"{s['dt']}: plays {r1} s again for {secs} s of show")
check(cat['sh']['c2c']['c'] == W.C2C_CLOCK and W.HOLDS == 10480, f"the clock holds {W.HOLDS} s of the show in the block")
# 2027's nights take 1999's dates; the long one isn't repeated.
cat2, rows2 = W.draft(dt.date(2026, 12, 28), 1, best)
r = [x for x in rows2 if x['night'] == '2027-01-01'][0]
check(r.get('date') == '1999-01-01' and r['again_min'] == 0, f"1 Jan 2027: {r}")
check(W.twin(2026) == 1998 and W.twin(2027) == 1999 and W.twin(2028) == 2000, 'the calendars shared')
# Names from file names.
for f, want in [('1992-12-12 - Coast to Coast AM with Art Bell - Area 51 - John Lear - Bob Lazar.mp3', 'Area 51 - John Lear - Bob Lazar'),
                ('Art-Bell-SIT-Michio-Kaku-Advanced-ET-Civilizations.mp3', 'Michio Kaku Advanced ET Civilizations'),
                ('1998-12-14 art bell-peter gersten attorney for ufologists.mp3', 'Peter Gersten Attorney For Ufologists')]:
    check(W.topic(f) == want, f'{f!r} -> {W.topic(f)!r}, not {want!r}')

# Art Bell's own breaks: a measured night cut where its seven breaks were, each hour's first part due at :06, its second
# at :34; the parts fill the block's eight halves exactly, so nothing plays again.
mon_f = best['1998-12-14']['files'][0]
brk = [1200, 2500, 3750, 5000, 6250, 7500, 8750]
cat3, rows3 = W.draft(dt.date(2026, 12, 14), 1, best, {('item-1998-12-14', mon_f): (brk, 9990.4)})
s3 = next(s for s in cat3['weeks']['2026-12-14'] if s['dt'] == '1998-12-14')
got = [(x['due'], x['e'].split('|')[3:]) for x in s3['p']]
want = [(h * 3600 + d, [str(a), str(b)]) for (h, d), (a, b) in zip([(h, d) for h in range(4) for d in (360, 2040)],
                                                                    zip([0] + brk, brk + [9990], strict=True), strict=True)]
check(got == want, f'own breaks: {got}')
check(all(x['e'].split('|')[1] == '9990' and 'again' not in x['e'] for x in s3['p']), 'own breaks: the length, or a part played again')
check(next(r for r in rows3 if r.get('date') == '1998-12-14')['own'] == 7 and '| his own, 7 |' in W.markdown(rows3, dt.date(2026, 12, 14), 1),
      'own breaks: the summary')
check(all(not x.get('due') for s in cat3['weeks']['2026-12-14'] if s['dt'] != '1998-12-14' for x in s['p']), 'a night not measured lost its clock')
# A shorter night's parts come round again from the top, on the same breaks.
p4 = W.own_pieces('it', 'f.mp3', 'T', [1000, 2200], 3300, 2)
check([(x['due'], x['e'].split('|')[2:]) for x in p4] == [(360, ['T', '0', '1000']), (2040, ['T', '1000', '2200']), (3960, ['T', '2200', '3300']),
                                                          (5640, ['T (again, from the top)', '0', '1000'])], f'own breaks again: {p4}')

if fails:
    print('\n'.join('FAIL ' + f for f in fails))
    sys.exit(1)
print(f'wemp draft: {len(rows)} weeknights drafted from a stand-in survey: all held')
