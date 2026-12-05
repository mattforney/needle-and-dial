"""Tests for the weekly snapshot tool, in a scratch folder: python3 tools/test_snapshot.py"""
import contextlib
import datetime
import io
import json
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ndlib  # noqa: E402
import snapshot  # noqa: E402

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL', what)


# Week arithmetic: Mondays from EPOCH, at 00:00 Central to 30 Nov 2026 and 00:00 Eastern from 7 Dec, following
# daylight saving time (audit C4). tools/test_engine.js checks every week for 30 years against the engine's own count.
check(ndlib.date_week('2026-11-23') == 0 and ndlib.date_week('2026-11-30') == 1 and ndlib.week_date(5) == '2026-12-28', 'week dates')
at = datetime.datetime.fromisoformat
check([ndlib.week_start(k).isoformat() for k in (1, 2, 15, 16, 49, 50)] == ['2026-11-30T06:00:00+00:00', '2026-12-07T05:00:00+00:00', '2027-03-08T05:00:00+00:00',
      '2027-03-15T04:00:00+00:00', '2027-11-01T04:00:00+00:00', '2027-11-08T05:00:00+00:00'], 'week starts: Central, then Eastern, with daylight saving time')
check(ndlib.week_index(at('2026-12-06T22:59:59-06:00')) == 1 and ndlib.week_index(at('2026-12-06T23:00:00-06:00')) == 2, 'the last Central week ends at 11 PM Sunday Central')
check(ndlib.week_index(at('2027-03-14T23:59:59-04:00')) == 15 and ndlib.week_index(at('2027-03-15T00:00:00-04:00')) == 16, 'a week turns at midnight Eastern in summer too')
check(ndlib.week_date(ndlib.week_index(at('2027-11-07T23:30:00-05:00'))) == '2027-11-01', "November's 169-hour week runs to midnight Eastern Standard Time")
try:
    ndlib.date_week('2026-11-24')
    check(False, 'a Tuesday is not a schedule Monday')
except ValueError:
    pass
check(ndlib.break_for(ndlib.date_week('2026-11-30')) == 0 and ndlib.break_for(ndlib.date_week(ndlib.BREAK_FROM)) == ndlib.BREAK == 12 and ndlib.break_for(9) == 12, 'the longer station break from the week of 7 Dec')
check(ndlib.in_effect([(0, 'a'), (2, 'b')], 1) == 'a' and ndlib.in_effect([(0, 'a'), (2, 'b')], 2) == 'b' and ndlib.in_effect([(3, 'c')], 1) == 'c' and ndlib.in_effect([], 1) is None, 'in_effect')

# What an Archive check holds out: broken files, files changed since they were measured (audit S7) and unapproved
# stream-only items, nothing else.
with tempfile.TemporaryDirectory() as tmp:
    report = pathlib.Path(tmp, 'check.json')
    report.write_text(json.dumps({'pending': ['so'], 'results': [
        {'id': 'a', 'f': '1.mp3', 'status': 'ok'}, {'id': 'a', 'f': '2.mp3', 'status': 'gone'}, {'id': 'a', 'f': '3.mp3', 'status': 'missing'},
        {'id': 'b', 'f': '1.mp3', 'status': 'refused'}, {'id': 'b', 'f': '2.mp3', 'status': 'failed'}, {'id': 'b', 'f': '3.mp3', 'status': 'length'},
        {'id': 'c', 'f': '1.mp3', 'status': 'unchecked'}, {'id': 'c', 'f': '2.mp3', 'status': 'changed'}, {'id': 'so', 'f': 'x.mp3', 'status': 'ok'}]}))
    check(snapshot.exclusions(report) == ['a/2.mp3', 'a/3.mp3', 'b/1.mp3', 'b/2.mp3', 'c/2.mp3', 'so/x.mp3'], 'exclusions: ' + repr(snapshot.exclusions(report)))
    d = json.loads(report.read_text()); d['holdChanged'] = False; report.write_text(json.dumps(d))
    check('c/2.mp3' not in snapshot.exclusions(report), 'files changed since measured stay in when the check found too many to hold')

# The tool end to end, against a scratch snapshots/ folder and a stand-in catalog, levels table and hold list.
cat = {'one': {'k': 1}}
LEVELS, HELD = {}, []
snapshot.catalog_levels = lambda c: json.loads(json.dumps(LEVELS))
snapshot.held = lambda: list(HELD)
with tempfile.TemporaryDirectory() as tmp:
    snapshot.SNAPSHOTS = ndlib.SNAPSHOTS = pathlib.Path(tmp, 'snapshots')
    snapshot.head_catalog = lambda week=None: json.loads(json.dumps(cat))

    def run(*args, now='2026-11-26T12:00Z'):
        os.environ['ND_NOW'] = now
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            snapshot.main(list(args))
        return out.getvalue().strip()

    files = lambda: sorted(p.name for p in snapshot.SNAPSHOTS.glob('*.json'))
    check(run() == 'snapshots/2026-11-30.json' and files() == ['2026-11-30.json'], 'first run drafts next week')
    check(json.loads(pathlib.Path(tmp, 'snapshots/2026-11-30.json').read_text()) == {'from': '2026-11-30', 'exclude': [], 'gap': ndlib.GAP, 'catalog': cat}, 'the draft parses and holds the catalog and the load gap')
    check(run() == '' and files() == ['2026-11-30.json'], 'a second run with nothing new writes nothing')
    report = pathlib.Path(tmp, 'check.json')
    report.write_text(json.dumps({'pending': [], 'results': [{'id': 'a', 'f': '1.mp3', 'status': 'gone'}]}))
    check(run('--exclude-from', str(report)) == 'snapshots/2026-11-30.json' and ndlib.load_snapshots()[0][1]['exclude'] == ['a/1.mp3'], 'a new finding updates the draft')
    # A week later the draft is on air. The week after it is the first with the longer station break, so it needs a file of its own.
    check(run('--exclude-from', str(report), now='2026-12-03T12:00Z') == 'snapshots/2026-12-07.json' and files() == ['2026-11-30.json', '2026-12-07.json'], 'the week the longer break starts gets a draft')
    d = json.loads(pathlib.Path(tmp, 'snapshots/2026-12-07.json').read_text())
    check(d.get('brk') == ndlib.BREAK and d.get('gap') == ndlib.GAP and d['exclude'] == ['a/1.mp3'] and d['catalog'] == cat, 'that draft carries the break: ' + repr({k: d.get(k) for k in ('brk', 'gap', 'exclude')}))
    # If the following week would schedule the same way, no new file.
    check(run('--exclude-from', str(report), now='2026-12-10T12:00Z') == '' and files() == ['2026-11-30.json', '2026-12-07.json'], 'an unchanged week needs no file')
    cat['one']['k'] = 2
    check(run(now='2026-12-10T12:00Z') == 'snapshots/2026-12-14.json', 'a catalog change drafts the next week')
    cat['one']['k'] = 1
    report.write_text(json.dumps({'pending': [], 'results': [{'id': 'a', 'f': '1.mp3', 'status': 'gone'}]}))
    check(run('--exclude-from', str(report), now='2026-12-10T12:00Z') == 'removed snapshots/2026-12-14.json' and files() == ['2026-11-30.json', '2026-12-07.json'], 'a draft that matches the week before is removed')
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            run('--week', '2026-11-30', now='2026-12-03T12:00Z')
        check(False, 'a week on air is fixed')
    except SystemExit:
        pass
    check(ndlib.dump_snapshot({'from': 'x', 'exclude': [], 'catalog': {'a': 1, 'b': {'c': '|'}}}).count('\n') == 4, 'one station per line')

# Levels and the hold list in drafts: carried, compared, and written one Archive item per line.
with tempfile.TemporaryDirectory() as tmp:
    snapshot.SNAPSHOTS = ndlib.SNAPSHOTS = pathlib.Path(tmp, 'snapshots')
    snapshot.head_catalog = lambda week=None: {'one': {'i': 'item-a', 'e': ['x.mp3|60']}}
    LEVELS.update({'item-a': {'x.mp3': [-2.5, 0.4, 59.1]}})
    HELD.extend(['item-b/held.mp3'])
    report = pathlib.Path(tmp, 'check.json')
    report.write_text(json.dumps({'pending': [], 'results': [{'id': 'item-a', 'f': 'gone.mp3', 'status': 'gone'}]}))
    check(run('--exclude-from', str(report)) == 'snapshots/2026-11-30.json', 'a draft with levels and held files')
    d = json.loads(pathlib.Path(tmp, 'snapshots/2026-11-30.json').read_text())
    check(d.get('levels') == {'item-a': {'x.mp3': [-2.5, 0.4, 59.1]}}, 'the draft carries the levels: ' + repr(d.get('levels')))
    check(d.get('gap') == ndlib.GAP, 'the draft carries the load gap: ' + repr(d.get('gap')))
    check(d['exclude'] == ['item-a/gone.mp3', 'item-b/held.mp3'], 'held files join what the Archive check holds out: ' + repr(d['exclude']))
    check(run('--exclude-from', str(report)) == '', 'unchanged levels write nothing')
    LEVELS['item-a']['x.mp3'] = [-3.0, 0.4, 59.1]
    check(run('--exclude-from', str(report)) == 'snapshots/2026-11-30.json', 'changed levels update the draft')
    text = ndlib.dump_snapshot({'from': 'x', 'exclude': [], 'catalog': {'a': 1}, 'levels': {'i1': {'f': [1, 2, 3]}, 'i2': {'g': [0, 0, 9]}}})
    check(json.loads(text)['levels']['i2'] == {'g': [0, 0, 9]} and text.count('\n') == 6, 'levels one item per line, and the file still parses')
    text = ndlib.dump_snapshot({'from': 'x', 'exclude': [], 'gap': 2, 'catalog': {'a': 1}})
    check(json.loads(text)['gap'] == 2 and json.loads(text)['catalog'] == {'a': 1}, 'a gap goes in the head line, and the file still parses')
    text = ndlib.dump_snapshot({'from': 'x', 'exclude': [], 'gap': 2, 'brk': 12, 'catalog': {'a': 1}})
    check(text.split('\n')[0].startswith('{"from":"x","exclude":[],"gap":2,"brk":12,') and json.loads(text)['brk'] == 12, 'a break goes in the head line too')
    check('brk' not in ndlib.dump_snapshot({'from': 'x', 'exclude': [], 'brk': 0, 'catalog': {'a': 1}}), 'no break, no brk')
    # The real helpers, on scratch files: levels only for items the catalog plays; the hold list's files.
    lv = pathlib.Path(tmp, 'levels.json')
    lv.write_text(json.dumps({'items': {'item-a': {'x.mp3': [1, 0, 9]}, 'item-z': {'y.mp3': [1, 0, 9]}}}))
    check(ndlib.catalog_levels({'one': {'i': 'item-a', 'e': ['x.mp3|60']}}, lv) == {'item-a': {'x.mp3': [1, 0, 9]}}, 'catalog_levels keeps only the items the catalog plays')
    check(ndlib.catalog_levels({}, pathlib.Path(tmp, 'none.json')) == {}, 'no levels table, no levels')
    hp = pathlib.Path(tmp, 'held.json')
    hp.write_text(json.dumps({'files': {'b/2.mp3': 'damaged', 'a/1.mp3': 'upheld report'}}))
    check(ndlib.held(hp) == ['a/1.mp3', 'b/2.mp3'] and ndlib.held(pathlib.Path(tmp, 'none.json')) == [], 'held reads the hold list')

# One station into a week already drafted (audit A4, 2 Dec): its catalog and levels as they stand, every other
# station's as drafted, the week otherwise unchanged; and refused for a week with no draft or already on air.
with tempfile.TemporaryDirectory() as tmp:
    snapshot.SNAPSHOTS = ndlib.SNAPSHOTS = pathlib.Path(tmp, 'snapshots')
    head = {'ads': {'i': 'ad-item', 'e': ['a.mp3|30']}, 'mission': {'i': 'm-old', 'e': ['t.mp3|900']}}
    snapshot.head_catalog = lambda week=None: json.loads(json.dumps(head))
    LEVELS.clear()
    LEVELS.update({'ad-item': {'a.mp3': [1, 0, 29]}, 'm-old': {'t.mp3': [2, 0, 899]}})
    snapshot.catalog_levels = lambda c: {i: v for i, v in json.loads(json.dumps(LEVELS)).items() if i in json.dumps(c)}
    HELD.clear()
    path = pathlib.Path(tmp, 'snapshots/2026-12-07.json')
    check(run('--week', '2026-12-07') == 'snapshots/2026-12-07.json', '--add: a drafted week to add to')
    before = json.loads(path.read_text())
    # Since the draft: the commercials and their levels changed, and Mission Control has a new tape, measured.
    head['ads']['e'] = ['b.mp3|40']
    LEVELS['ad-item'] = {'b.mp3': [3, 0, 39]}
    head['mission'] = {'i': 'm-new', 'e': ['u.mp3|1200']}
    LEVELS['m-new'] = {'u.mp3': [4, 0, 1199]}
    HELD.append('x/held.mp3')
    check(run('--add', 'mission', '--week', '2026-12-07') == 'snapshots/2026-12-07.json', '--add writes the draft')
    d = json.loads(path.read_text())
    check(d['catalog']['mission'] == head['mission'] and d['catalog']['ads'] == before['catalog']['ads'], "--add: only that station's catalog changes")
    check(d.get('levels') == {'ad-item': {'a.mp3': [1, 0, 29]}, 'm-new': {'u.mp3': [4, 0, 1199]}}, "--add: its levels come in, the old tape's go, the others' stay as drafted: " + repr(d.get('levels')))
    check(d['exclude'] == ['x/held.mp3'] and {k: d.get(k) for k in ('from', 'gap', 'brk')} == {k: before.get(k) for k in ('from', 'gap', 'brk')}, '--add: held files held, the week otherwise the same')
    check(path.read_text() == ndlib.dump_snapshot(d), '--add writes the usual layout')
    check(run('--add', 'mission', '--week', '2026-12-07') == '', '--add again changes nothing')
    head['saddle'] = {'s': []}
    check(run('--add', 'saddle', '--week', '2026-12-07') == 'snapshots/2026-12-07.json' and list(json.loads(path.read_text())['catalog']) == ['ads', 'saddle', 'mission'], '--add: a station new to the week, in the usual order')
    for args, now, what in [(('--add', 'mission', '--week', '2026-12-14'), '2026-11-26T12:00Z', 'a week with no draft of its own'),
                            (('--add', 'mission', '--week', '2026-12-07'), '2026-12-08T12:00Z', 'a week on air'),
                            (('--add', 'nocturne', '--week', '2026-12-07'), '2026-11-26T12:00Z', 'a station with nothing for the week'),
                            (('--add', 'mission', '--exclude-from', 'check.json'), '2026-11-26T12:00Z', 'with an Archive check')]:
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                run(*args, now=now)
            check(False, '--add should refuse ' + what)
        except SystemExit:
            pass
    check(json.loads(path.read_text())['catalog']['mission'] == head['mission'], '--add: a refusal writes nothing')

# The Jukebox's records for a week: a year group a week from its first week, none before it, and a side from year
# Y only from 1 January of Y+102 (1925's from 2027).
lib = {'k': 'jukebox', 'start': '2026-12-07', 'groups': [{'y': '1900-03', 'from': 1900, 'to': 1903}, {'y': '1904', 'from': 1904, 'to': 1904}, {'y': '1924-25', 'from': 1924, 'to': 1925}],
       'e': ['a|a.mp3|180|1901|One|P', 'b|b.mp3|170|1903|Two|', 'c|c.mp3|160|1904|Three|Q', 'd|d.mp3|150|1924|Four|R', 'e|e.mp3|140|1925|Five|S']}
cr = lambda day: ndlib.jukebox_crate(lib, ndlib.date_week(day))
check(cr('2026-11-30') == {'k': 'jukebox', 'y': '', 'e': []}, 'the Jukebox has no records before its first week')
check(cr('2026-12-07')['y'] == '1900-03' and [e[0] for e in cr('2026-12-07')['e']] == ['a', 'b'], 'its first week: 1900 to 1903')
check(cr('2026-12-14')['y'] == '1904' and [e[0] for e in cr('2026-12-14')['e']] == ['c'], 'its second week: 1904')
check(cr('2026-12-21')['y'] == '1924-25' and [e[0] for e in cr('2026-12-21')['e']] == ['d'], "1924's week in 2026: no 1925 sides yet")
check(cr('2027-01-11')['y'] == '1924-25' and [e[0] for e in cr('2027-01-11')['e']] == ['d', 'e'], "1924's week in 2027: 1925's sides too")
check(cr('2026-12-28')['y'] == '1900-03', 'the cycle starts again after its last group')

# The Gramophone's records for a week: one dated year Y only in a week that starts in Y+101 or later (1926's from the
# week of 4 Jan 2027), and its Christmas and New Year's records by the same rule.
lib = {'k': 'gramophone', 'e': ['a|a.mp3|180|1912|One|P', 'b|b.mp3|170|1925|Two|Q', 'c|c.mp3|160|1926|Three|R', 'd|d.mp3|150|1927|Four|S|1/2']}
gr = lambda day: [e[0] for e in ndlib.gramophone_crate(lib, ndlib.date_week(day))['e']]
check(gr('2026-12-07') == ['a', 'b'], "the Gramophone in 2026: 1925's records, not 1926's")
check(gr('2026-12-28') == ['a', 'b'], "the week of 28 Dec 2026, which takes in New Year's Day: still not 1926's")
check(gr('2027-01-04') == ['a', 'b', 'c'], "the week of 4 Jan 2027: 1926's records too")
check(gr('2028-01-03') == ['a', 'b', 'c', 'd'], "2028: 1927's")
check(ndlib.gramophone_crate(lib, 0)['k'] == 'gramophone' and len(lib['e']) == 4, 'the rest of the catalog kept, and the library itself unchanged')
real = ndlib.ROOT
try:
    ndlib.ROOT = pathlib.Path(tempfile.mkdtemp())
    (ndlib.ROOT / 'catalog').mkdir()
    for k, v in {'gramophone': lib, 'holiday': {'from': '2026-12-14', 'to': '2027-01-01', 'gramophone': {'e': lib['e']}}}.items():
        (ndlib.ROOT / 'catalog' / f'{k}.json').write_text(json.dumps(v))
    hc = ndlib.head_catalog(ndlib.date_week('2026-12-21'))
    check([e[0] for e in hc['gramophone']['e']] == ['a', 'b'] and [e[0] for e in hc['holiday']['gramophone']['e']] == ['a', 'b'],
          "head_catalog: the Gramophone and its holiday records without 1926's in a 2026 week")
    check([e[0] for e in ndlib.head_catalog(ndlib.date_week('2027-01-04'))['gramophone']['e']] == ['a', 'b', 'c'], "head_catalog: 1926's in the week of 4 Jan 2027")
finally:
    ndlib.ROOT = real

# 6925's rotation (audit A1, 2 Dec): shows stand in the order of a hash of their own Archive item and file, end to end,
# and each week takes those starting in its CRATE_HOURS, following on from the week before. So a show added to the
# library or taken out of it moves the others by its length and no more; under the old shuffle of the whole list, one
# show taken out before week 6 left that week 51 of its 224 planned shows and, over 18 weeks, 603 shows twice and
# 603 never.
import random  # noqa: E402
import subprocess  # noqa: E402
rnd = random.Random(42)
nlib = {'k': 'numbers', 'start': '2026-12-07', 'f': [], 'p': [{'i': f'item-{i}', 'g': 'n', 'e': [f'show-{i}-{j}.mp3|{rnd.randint(15, 180) * 60}|Station {i}|line' for j in range(rnd.randint(5, 30))]} for i in range(60)]}
k0, W = ndlib.date_week(nlib['start']), ndlib.CRATE_HOURS * 3600
T = sum(float(e.split('|')[1]) for p in nlib['p'] for e in p['e'])
nc = lambda lib, j: ndlib.numbers_crate(lib, k0 + j)
ids = lambda c: [(p['i'], e.split('|')[0]) for p in c['p'] for e in p['e']]
hours = lambda c: sum(float(e.split('|')[1]) for p in c['p'] for e in p['e']) / 3600
full, every = int(T // W), int(-(-T // W))  # weeks wholly inside one pass, and weeks to cover it
check(nc(nlib, -1) == {'k': 'numbers', 'p': [], 'f': []}, '6925 has no shows before its first week')
check(all(ndlib.CRATE_HOURS - 3 <= hours(nc(nlib, j)) <= ndlib.CRATE_HOURS + 3 for j in range(every)), "each week's crate holds CRATE_HOURS, give or take a show")
inpass = [s for j in range(full) for s in ids(nc(nlib, j))]
check(len(inpass) == len(set(inpass)), 'no show twice within a pass')
check({s for j in range(every) for s in ids(nc(nlib, j))} == {(p['i'], e.split('|')[0]) for p in nlib['p'] for e in p['e']}, 'every show comes round within a pass')
# The same rotation in any Python process: the order comes from hashlib, not from Python's salted hash().
digest = lambda seed: subprocess.run([sys.executable, '-c', 'import sys, json, hashlib; sys.path.insert(0, sys.argv[1]); import ndlib; lib = json.loads(sys.stdin.read()); '
                                      'print(hashlib.sha1(json.dumps([ndlib.numbers_crate(lib, ndlib.date_week(lib["start"]) + j) for j in range(4)]).encode()).hexdigest())',
                                      str(pathlib.Path(__file__).resolve().parent)], input=json.dumps(nlib), capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=seed)).stdout
check(digest('1') == digest('2') != '', "6925's rotation doesn't depend on Python's hash seed")
# One show taken out before week 6, at a few places in the order: the weeks already aired keep the old library. No show
# moves by more than a week; around the seam, a show or two (as many as the one taken out lasts) may now air twice in
# the pass or wait for the next one, against hundreds under the old shuffle.
weekof = lambda lib, n: {s: j for j in range(n) for s in ids(nc(lib, j))}
plan = weekof(nlib, full)
order = sorted(((p['i'], e) for p in nlib['p'] for e in p['e']), key=lambda t: ndlib.show_key(*t))
worst_move, worst_seam = 0, 0
for pick in (0, len(order) // 3, len(order) // 2, len(order) - 1):
    gone_i, gone_e = order[pick]
    lib2 = json.loads(json.dumps(nlib))
    for p in lib2['p']:
        if p['i'] == gone_i:
            p['e'].remove(gone_e)
    after = weekof(lib2, full)
    gone = (gone_i, gone_e.split('|')[0])
    worst_move = max([worst_move] + [abs(after[s] - j) for s, j in plan.items() if s in after])
    aired = [s for j in range(5) for s in ids(nc(nlib, j))] + [s for j in range(5, full) for s in ids(nc(lib2, j))]
    twice = len(aired) - len(set(aired))
    never = len({s for s in plan if s != gone} - set(aired)) - len({s for s in plan if s != gone} - set(plan))
    worst_seam = max(worst_seam, twice + never)
check(worst_move <= 1, f'taking a show out moves no other show by more than a week (worst {worst_move})')
check(worst_seam <= 12, f'taking a show out leaves a handful of shows twice or waiting at the seam (worst {worst_seam})')

# The old-time radio stations' crates (5 Dec): each series' share of the week's hours (none more than the cap, none
# less than the floor, nor more than it holds), the next of its episodes in air-date order after last week's, round
# and round; the station marked for the engine to play them in that order.
olib = {'k': 'whodunit', 's': [{'i': 'big', 'n': 'Big', 'e': [f'b{j:04d}.mp3|1800|B {j}|19{40 + j // 52:02d}-01-01' for j in range(2000)]},
                               {'i': 'mid', 'n': 'Mid', 'e': [f'm{j:03d}.mp3|1800|M {j}|1950-01-01' for j in range(300)]},
                               {'i': 'tiny', 'n': 'Tiny', 'e': [f't{j}.mp3|1800|T {j}|1955-01-01' for j in range(3)]}]}
sh = ndlib.otr_shares(olib)
H, CAP, FLOOR = ndlib.OTR_CRATE['hours'], ndlib.OTR_CRATE['cap'], ndlib.OTR_CRATE['floor']
check(abs(sh[0] - CAP * H) < 1e-9 and abs(sh[1] - CAP * H) < 1e-9 and sh[2] == 1.5 and sum(sh) <= H, f"crate shares: the big series capped at {CAP:.0%} of {H} hours, a small one whole ({sh})")
check(ndlib.otr_shares({'s': [{'n': 'A', 'e': ['a|60']}, {'n': 'X', 'e': [f'x{j}|1800' for j in range(3000)]}]})[0] == 1 / 60, 'a series shorter than the floor plays whole')
k1 = ndlib.date_week(ndlib.OTR_CRATE['from'])
w = [ndlib.otr_crate(olib, k1 + j) for j in range(3)]
check(all(c['o'] == k1 + j and c['k'] == 'whodunit' for j, c in enumerate(w)), "an old-time radio station's crate says it's in order ('o': its week)")
names = lambda c, n: [e.split('|')[0] for e in c['s'][n]['e']]
check(names(w[0], 0)[0] == 'b0000.mp3' and int(names(w[1], 0)[0][1:5]) == int(names(w[0], 0)[-1][1:5]) + 1, "a series' next week starts after this week's last episode")
check(names(w[0], 2) == names(w[2], 2) == ['t0.mp3', 't1.mp3', 't2.mp3'], 'a series within its share plays whole every week')
mid = [ndlib.otr_crate(olib, k1 + j) for j in range(12)]
seen = [x for c in mid for x in names(c, 1)]
check(set(seen) == {f'm{j:03d}.mp3' for j in range(300)} and seen.index('m000.mp3', 1) > 0, 'a series comes round again from its first episode, in order')
check(json.loads(json.dumps(olib))['s'][0]['e'][0].startswith('b0000'), 'the library itself unchanged')
check(ndlib.otr_crate(olib, k1 - 1)['s'] == w[0]['s'], "a week before the crates' first takes the first week's, from each series' start")
# A series in two sets (the Jack Benny Program, a set a season): one share, its episodes in air-date order across both.
two = {'k': 'laugh', 's': [{'i': 's1', 'n': 'JB', 'e': [f'a{j:02d}.mp3|1800|A|1946-{j % 12 + 1:02d}-01' for j in range(12)]},
                           {'i': 's2', 'n': 'JB', 'e': [f'b{j:02d}.mp3|1800|B|1947-{j % 12 + 1:02d}-01' for j in range(12)]},
                           {'i': 'o', 'n': 'Other', 'e': [f'o{j:03d}.mp3|1800|O|1950-01-01' for j in range(2000)]}]}
check(len(ndlib.otr_shares(two)) == 2, 'two sets of one series take one share')
# Two uploads of one series whose episodes interleave by date (even days in one, odd in the other): a week's share comes
# as runs of each set's episodes which, joined in order as the engine joins them, are the next stretch of the series in
# air-date order, round its end to its start.
day = lambda j: (datetime.date(1946, 1, 1) + datetime.timedelta(days=j)).isoformat()  # noqa: E731
mix = {'k': 'whodunit', 's': [{'i': 'A', 'n': 'Mix', 'e': [f'a{j:03d}.mp3|1800|A|{day(j)}' for j in range(0, 400, 2)]},
                              {'i': 'O', 'n': 'Other', 'e': [f'o{j:04d}.mp3|1800|O|1950-01-01' for j in range(2000)]},
                              {'i': 'B', 'n': 'Mix', 'e': [f'b{j:03d}.mp3|1800|B|{day(j)}' for j in range(1, 400, 2)]}]}
per = round(ndlib.otr_shares(mix)[0] * 2)  # episodes of Mix a week
ok = per < 400
for j in range(6):  # 90 a week: the fifth week rounds the end
    c = ndlib.otr_crate(mix, k1 + j)
    got = [int(e.split('|')[0][1:4]) for x in c['s'] if x['n'] == 'Mix' for e in x['e']]
    ok = ok and got == [(j * per + i) % 400 for i in range(per)] and {x['i'] for x in c['s'] if x['n'] == 'Mix'} == {'A', 'B'}
check(ok, f"a series in two sets: its runs joined are the next {per} of its episodes in air-date order, round the end to the start")
tw = ndlib.otr_crate(two, k1)
check([s['i'] for s in tw['s']][:2] == ['s1', 's2'] and len(tw['s'][0]['e']) == len(tw['s'][1]['e']) == 12, "a series wholly within its share: both sets' episodes")

print(f'{len(fails)} FAILURES' if fails else 'ALL SNAPSHOT TESTS PASSED')
sys.exit(1 if fails else 0)
