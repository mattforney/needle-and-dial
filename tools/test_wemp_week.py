#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's week, drafted from what aired before it (tools/wemp_week.py), on the surveys in research/library and a catalog
of its own in a scratch folder:
  - what a catalog has aired (wemp_points.aired()): each show's days in the weeks before a Monday, with the last week that
    played each, and the Midnight in the Desert the week before played on its Sunday night ('' none, None no such week; no
    file, nothing);
  - the checks before writing: a slot outside the week, one overlapping another, a show without a clock, a day aired in
    a week before (Art Bell's nights all one store, Heather Wade's one; but not Gordon Deal's, weeks enough before), and a
    Monday midnight hour that isn't the third hour of the Sunday before's, each said;
  - three weeks drafted one after another, the third across the change to daylight time: each week's own slots, in
    time order, none of a day an earlier week played, its Monday midnight hour the Sunday before's; the weeks before
    left as they were, and the commercials and announcements for its breaks, which a drafted week carries and no other
    (ndlib.talk_week); each piece of a marked recording with the bytes it's loaded by; drafting the last week again
    changes nothing;
  - what it won't draft: a week before WEMP's first, one with its snapshot (but with --force), one with a later week in
    the catalog, any week with no first week set; --next says why and does nothing, with no error; --missing drafts a
    week only where the catalog hasn't it, one whose snapshot went without it included; --check writes nothing and keeps
    the drafts where asked.
  python3 tools/test_wemp_week.py
"""
import json, os, shutil, subprocess, sys, tempfile, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mp3_marks as MM  # noqa: E402
import ndlib  # noqa: E402
import wemp_points as WP  # noqa: E402
import wemp_week as WW  # noqa: E402

sys.path.insert(1, os.path.join(os.path.dirname(HERE), 'research', 'wemp'))
import week_plan  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print('FAIL', msg)


def slot(a, e, sh, d):
    return {'a': a, 'e': e, 'sh': sh, 'dt': d, 'p': []}


tmp = tempfile.mkdtemp()
try:
    # What a catalog has aired
    cat = {'k': 'wemp', 'sh': {}, 'weeks': {
        '2027-03-01': [slot(0, 3600, 'mitdbell', '2015-12-01'), slot(3600, 18000, 'c2c', '1999-03-01'), slot(6 * 86400 + 79200, 7 * 86400, 'mitdbell', '2016-03-06')],
        '2027-03-08': [slot(3600, 18000, 'deal', '2022-07-11')],
    }}
    path = os.path.join(tmp, 'aired.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(cat, f)
    used, sun = WP.aired(path, dt.date(2027, 3, 8), 'mitdbell')
    check(used == {'mitdbell': {'2015-12-01': '2027-03-01', '2016-03-06': '2027-03-01'}, 'c2c': {'1999-03-01': '2027-03-01'}} and sun == '2016-03-06',
          f'the week before 8 Mar: {used}, {sun!r}')
    used, sun = WP.aired(path, dt.date(2027, 3, 15), 'mitdbell')
    check('deal' in used and sun == '', f'the week before 15 Mar played no Sunday night: {sun!r}')
    used, sun = WP.aired(path, dt.date(2027, 3, 1), 'mitdbell')
    check(used == {} and sun is None, f'nothing before 1 Mar, and no week before it: {used}, {sun!r}')
    check(WP.aired(os.path.join(tmp, 'none.json'), dt.date(2027, 3, 8), 'mitdbell') == ({}, None) and WP.aired(None, dt.date(2027, 3, 8), 'mitdbell') == ({}, None),
          'no catalog, nothing aired')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'weeks': {w: [slot(18000, 21600, 'deal', '2022-07-11')] for w in ('2027-02-22', '2027-01-18')}}, f)
    used, _ = WP.aired(path, dt.date(2027, 3, 29), 'mitdbell')
    check(used == {'deal': {'2022-07-11': '2027-02-22'}}, f'a day that aired twice, with the later week: {used}')

    # The checks before writing
    sh = {'c2c': {}, 'mitdbell': {}, 'deal': {}, 'nye': {}}
    week = 168 * 3600
    ok = [slot(0, 3600, 'mitdbell', '2016-03-06'), slot(3600, 18000, 'c2c', '1999-03-09'), slot(18000, 21600, 'deal', '2022-07-12')]
    check(WW.checks('2027-03-15', ok, sh, {'c2c': {'1999-03-01'}}, '2016-03-06') == [], 'a good week passes')
    say = lambda bad: ' | '.join(bad)  # noqa: E731
    bad = WW.checks('2027-03-15', ok + [slot(week - 60, week + 60, 'deal', '2022-07-13')], sh, {}, '2016-03-06')
    check(any('outside the week' in b for b in bad), f'a slot past the week\'s end: {say(bad)}')
    bad = WW.checks('2027-03-15', [ok[0], ok[1], slot(17000, 21600, 'deal', '2022-07-12')], sh, {}, '2016-03-06')
    check(any('before the slot before it ends' in b for b in bad), f'overlapping slots: {say(bad)}')
    bad = WW.checks('2027-03-15', ok + [slot(21600, 25200, 'imus', '2010-03-15')], sh, {}, '2016-03-06')
    check(any('no clock' in b for b in bad), f'a show without a clock: {say(bad)}')
    n = WP.OVER['deal']
    for back, fine in ((n, True), (n - 1, False)):
        last = (dt.date(2027, 3, 15) - dt.timedelta(weeks=back)).isoformat()
        bad = WW.checks('2027-03-15', ok, sh, {'deal': {'2022-07-12': last}}, '2016-03-06')
        check(not bad if fine else [b for b in bad if '2022-07-12: aired in a week before' in b] == bad != [], f"a morning of Gordon Deal's again after {back} weeks: {say(bad)}")
    bad = WW.checks('2027-03-15', ok, sh, {'mitdbell': {'1999-03-09'}}, '2016-03-06')
    check(any('1999-03-09: aired in a week before' in b for b in bad), f"a night aired as Midnight in the Desert, as Coast to Coast AM again: {say(bad)}")
    bad = WW.checks('2027-03-15', ok + [slot(25200, 39600, 'nye', '2018-03-15')], sh, {'mitd': {'2018-03-15'}}, '2016-03-06')
    check(any('2018-03-15: aired in a week before' in b for b in bad), f"Heather Wade's night again under her other show: {say(bad)}")
    check(WW.checks('2027-03-15', ok, sh, {'mitdbell': {'2016-03-06'}}, '2016-03-06') == [], "the Monday midnight hour goes on with the Sunday before's, aired")
    bad = WW.checks('2027-03-15', ok, sh, {}, '2016-03-13')
    check(any("Monday's midnight hour" in b for b in bad), f"a Monday midnight hour not the Sunday before's: {say(bad)}")
    bad = WW.checks('2027-03-15', ok, sh, {}, '')
    check(any('aired no Midnight' in b for b in bad), f'a Monday midnight hour after a Sunday with none: {say(bad)}')

    # The recordings to listen through: a day's together, as many days as a job takes at once, and none twice
    day = lambda a, sh, d, files, h: dict(slot(a, a + 3600, sh, d), p=[{'i': 'it', 'e': f'{f_}|{h * 3600}|x'} for f_ in files])  # noqa: E731
    heard = {'note': 'x', 'groups': [{'name': 'old', 'hours': 1, 'files': [{'sh': 'imus', 'dt': '', 'i': 'it', 'f': 'heard.mp3', 'd': 3600}]}]}
    slots = [day(90000, 'imus', 'd2', ['c.mp3', 'd.mp3'], 1), day(0, 'imus', 'd1', ['a.mp3', 'b.mp3', 'b.mp3', 'heard.mp3'], 1), day(200000, 'imus', 'd3', ['e.mp3'], 1), day(300000, 'c2c', 'd4', ['long.mp3'], 8)]
    groups = week_plan.talk(slots, heard)
    got = [[r['f'] for r in g['files']] for g in heard['groups']]
    check(groups == [2, 3, 4] and got == [['heard.mp3'], ['long.mp3'], ['a.mp3', 'b.mp3', 'c.mp3', 'd.mp3'], ['e.mp3']], f'the recordings to listen through, by show and day: {groups}, {got}')
    check(week_plan.talk(slots, heard) == [] and json.loads(week_plan.talk_dumps(heard)) == heard, 'nothing new to listen through the second time, and the list written as it is')
    # ... from WEMP's first week on: the one before it is measured, but it never airs. And clips are made for Matt to mark
    # only of a day whose recordings' breaks haven't all been read
    first, (item, f_) = ndlib.STARTS['wemp'], next(iter(WP.load_breaks()))
    week = [slots[3], dict(slot(400000, 403600, 'maxa', 'd5'), p=[{'i': item, 'e': f_ + '|3600|x'}])]
    for monday, more in ((str(dt.date.fromisoformat(first) - dt.timedelta(7)), []), (first, ['wemptalk_1', 'wemptalk_2'])):
        told = {n: os.path.join(tmp, n + '.json') for n in (*WW.DRAFTS, 'sample', 'talk')}
        for n, path in told.items():
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({'sample': {'note': '', 'shows': {}}, 'talk': {'note': '', 'groups': []}}.get(n, {'weeks': {monday: week if n == WW.DRAFTS[0] else []}}), f)
        ran = subprocess.run([sys.executable, week_plan.__file__, '--week', monday, '--drafts', tmp, '--sample', told['sample'], '--talk', told['talk'], '--days'], capture_output=True, text=True, check=False)
        check(ran.stdout.splitlines()[-3:] == ['parts=' + json.dumps(['clocks_c2c', 'clocks_maxa', *more]), 'c2c_days=d4', 'maxa_days='], f'what the week of {monday} gives the run to do: {ran.stdout}{ran.stderr}')

    # Three weeks drafted one after another, on the surveys, into a catalog of their own
    with open(os.path.join(os.path.dirname(HERE), 'catalog', 'wemp.json'), encoding='utf-8') as f:
        base = json.load(f)
    catp, snaps, rep = os.path.join(tmp, 'wemp.json'), os.path.join(tmp, 'snapshots'), os.path.join(tmp, 'week.md')
    os.makedirs(snaps)
    with open(catp, 'w', encoding='utf-8') as f:
        f.write(WW.dumps(dict(base, weeks={})))

    def run(*args, env=None):
        r = subprocess.run([sys.executable, os.path.join(HERE, 'wemp_week.py'), *args, '--catalog', catp, '--snapshots', snaps, '--report', rep],
                           capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr

    weeks = ['2027-03-01', '2027-03-08', '2027-03-15']
    seen, kept = {}, {}
    for n, w in enumerate(weeks):
        code, out = run(w, '--first', weeks[0])
        check(code == 0 and 'written' in out, f'the week of {w}: {out[-600:]}')
        with open(catp, encoding='utf-8') as f:
            got = json.load(f)
        sl = got['weeks'].get(w, [])
        check(len(sl) >= 30 and [s['a'] for s in sl] == sorted(s['a'] for s in sl), f'{w}: {len(sl)} slots, in time order')
        for x, before in kept.items():
            check(got['weeks'][x] == before, f'{w}: the week of {x} left as it was')
        group = lambda s: WW.GROUPS.get(s, s)  # noqa: E731
        head = next((s for s in sl if s['a'] == 0 and s['sh'] == 'mitdbell'), None)
        again = [(s['sh'], s['dt']) for s in sl if s.get('dt') and s is not head and s['dt'] in seen.get(group(s['sh']), ())]
        check(not again, f'{w}: days an earlier week played: {again}')
        if n:
            prev = got['weeks'][weeks[n - 1]]
            sun = max((s for s in prev if s['sh'] == 'mitdbell' and s['a'] >= 6 * 86400), key=lambda s: s['a'], default=None)
            check(head is not None and sun is not None and head['dt'] == sun['dt'], f"{w}: Monday's midnight hour {head and head['dt']}, the Sunday before's {sun and sun['dt']}")
        for s in sl:
            if s.get('dt'):
                seen.setdefault(group(s['sh']), set()).add(s['dt'])
        kept[w] = sl
    pieces, marked = [(p, p['e'].split('|')) for sl in kept.values() for s in sl for p in s['p']], MM.known()
    bare = sorted({f[0] for p, f in pieces if 'by' not in p and f"{p['i']}/{f[0]}" in marked and (len(f) > 3 and float(f[3]) > 0 or 'due' not in p)})
    check(not bare and any('by' in p for p, _ in pieces), f"{sum('by' in p for p, _ in pieces)} of {len(pieces)} pieces have their bytes; marked, and without: {bare[:5]}")
    off = [f[0] for p, f in pieces if 'by' in p and p['by'][0] != max(0, float(f[3] if len(f) > 3 else 0) - 0.3) // MM.MARK]
    check(not off, f"pieces whose bytes don't start at the mark before them: {off[:5]}")
    k = ndlib.date_week(weeks[0])
    on, off = ndlib.talk_week(got, k), ndlib.talk_week(got, k - 1)
    check(base['fl'] and got['fl'] == on['fl'] == base['fl'], 'the spots for the breaks, kept by the drafts and carried by a drafted week')
    check(off['sl'] == [] and 'fl' not in off, f'a week not drafted: no slots, nor spots for the breaks ({sorted(off)})')
    with open(rep, encoding='utf-8') as f:
        md = f.read()
    check(md.startswith(f'# WEMP, the week of {weeks[-1]}') and '## WEMP weeknights' in md and 'taken as aired' in md, f'the report: {md[:200]}')
    with open(catp, encoding='utf-8') as f:
        before = f.read()
    code, out = run(weeks[-1], '--first', weeks[0])
    with open(catp, encoding='utf-8') as f:
        check(code == 0 and f.read() == before, f'the last week drafted again: the catalog unchanged ({out[-300:]})')

    # What it won't draft
    code, out = run('2027-02-22', '--first', weeks[0])
    check(code and "before WEMP's first week" in out, f'a week before the first: {out[-200:]}')
    code, out = run(weeks[1], '--first', weeks[0])
    check(code and 'a later week' in out and '2027-03-15' in out, f'a week with a later one in the catalog: {out[-200:]}')
    shutil.copyfile(catp, catp + '.0')
    snap = os.path.join(snaps, '2027-03-22.json')
    with open(snap, 'w', encoding='utf-8') as f:
        json.dump({'catalog': {'wemp': {'k': 'wemp', 'sl': [slot(0, 3600, 'mitdbell', '2016-03-20')]}}}, f)
    code, out = run('2027-03-22', '--first', weeks[0])
    check(code and 'its snapshot' in out, f'a week with its snapshot: {out[-200:]}')
    code, out = run('2027-03-22', '--first', weeks[0], '--missing')
    check(code == 0 and 'its snapshot' in out and 'nothing drafted' in out, f'--missing, a week with its snapshot: said, no error: {out[-200:]}')
    code, out = run('2027-03-22', '--first', weeks[0], '--force')
    with open(catp, encoding='utf-8') as f:
        check(code == 0 and '2027-03-22' in json.load(f)['weeks'], f'--force drafts it: {out[-200:]}')
    # The Saturday chain's backstop (audit O15): a week the catalog has is left as it is, one it hasn't is drafted, and so
    # is one whose snapshot was drafted without it; a week before the first is said and left
    with open(catp, encoding='utf-8') as f:
        before = f.read()
    code, out = run('2027-03-22', '--first', weeks[0], '--missing')
    with open(catp, encoding='utf-8') as f:
        check(code == 0 and 'nothing drafted' in out and f.read() == before, f'--missing, a week the catalog has: {out[-200:]}')
    shutil.copyfile(catp + '.0', catp)
    with open(snap, 'w', encoding='utf-8') as f:
        json.dump({'catalog': {'wemp': {'k': 'wemp', 'sl': []}}}, f)
    code, out = run('--next', '--missing', '--first', weeks[0], env=dict(os.environ, ND_NOW='2027-03-20T12:43:00Z'))
    with open(catp, encoding='utf-8') as f:
        check(code == 0 and 'written' in out and len(json.load(f)['weeks'].get('2027-03-22', [])) >= 30, f'--next --missing on the Saturday, a snapshot without WEMP: {out[-300:]}')
    code, out = run('--next', '--missing', '--first', '2027-04-05', env=dict(os.environ, ND_NOW='2027-03-20T12:43:00Z'))
    check(code == 0 and "before WEMP's first week" in out, f"--next --missing before WEMP's first week: {out[-200:]}")
    shutil.copyfile(catp + '.0', catp)
    if not WW.first_week():
        code, out = run('2027-03-22')
        check(code and "first week isn't set" in out, f'no first week set: {out[-200:]}')
        env = dict(os.environ, ND_NOW='2027-03-17T12:00:00Z')
        code, out = run('--next', env=env)
        check(code == 0 and 'nothing drafted' in out and '2027-03-22' in out, f'--next with no first week: said, no error: {out[-200:]}')
    drafts = os.path.join(tmp, 'drafts')
    code, out = run('2027-03-22', '--check', '--drafts', drafts)
    with open(catp, encoding='utf-8') as f:
        check(code == 0 and 'nothing written' in out and '2027-03-22' not in json.load(f)['weeks'], f'--check writes nothing: {out[-200:]}')
    check(sorted(os.listdir(drafts)) == sorted(f'{n}.{x}' for n in WW.DRAFTS for x in ('json', 'md')), f'--check keeps the drafts: {os.listdir(drafts)}')
finally:
    shutil.rmtree(tmp)

print(f'{len(fails)} FAILURES' if fails else "WEMP's week, drafted from what aired before it: all held")
sys.exit(1 if fails else 0)
