"""Tests for the weekly snapshot tool, in a scratch folder: python3 tools/test_snapshot.py"""
import contextlib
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


# Week arithmetic: Mondays 00:00 Central from EPOCH.
check(ndlib.date_week('2026-11-23') == 0 and ndlib.date_week('2026-11-30') == 1 and ndlib.week_date(5) == '2026-12-28', 'week dates')
try:
    ndlib.date_week('2026-11-24')
    check(False, 'a Tuesday is not a schedule Monday')
except ValueError:
    pass
check(ndlib.break_for(ndlib.date_week('2026-11-30')) == 0 and ndlib.break_for(ndlib.date_week(ndlib.BREAK_FROM)) == ndlib.BREAK == 12 and ndlib.break_for(9) == 12, 'the longer station break from the week of 7 Dec')
check(ndlib.in_effect([(0, 'a'), (2, 'b')], 1) == 'a' and ndlib.in_effect([(0, 'a'), (2, 'b')], 2) == 'b' and ndlib.in_effect([(3, 'c')], 1) == 'c' and ndlib.in_effect([], 1) is None, 'in_effect')

# What an Archive check holds out: broken files and unapproved stream-only items, nothing else.
with tempfile.TemporaryDirectory() as tmp:
    report = pathlib.Path(tmp, 'check.json')
    report.write_text(json.dumps({'pending': ['so'], 'results': [
        {'id': 'a', 'f': '1.mp3', 'status': 'ok'}, {'id': 'a', 'f': '2.mp3', 'status': 'gone'}, {'id': 'a', 'f': '3.mp3', 'status': 'missing'},
        {'id': 'b', 'f': '1.mp3', 'status': 'refused'}, {'id': 'b', 'f': '2.mp3', 'status': 'failed'}, {'id': 'b', 'f': '3.mp3', 'status': 'length'},
        {'id': 'c', 'f': '1.mp3', 'status': 'unchecked'}, {'id': 'so', 'f': 'x.mp3', 'status': 'ok'}]}))
    check(snapshot.exclusions(report) == ['a/2.mp3', 'a/3.mp3', 'b/1.mp3', 'b/2.mp3', 'so/x.mp3'], 'exclusions: ' + repr(snapshot.exclusions(report)))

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

print(f'{len(fails)} FAILURES' if fails else 'ALL SNAPSHOT TESTS PASSED')
sys.exit(1 if fails else 0)
