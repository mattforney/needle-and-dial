# SPDX-License-Identifier: MPL-2.0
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

# The news (catalog/news.json, src/engine/06-talk.js newsBlock): a week carries its own seven days' newscasts, by the
# Eastern date they air, and the files they name; a week with none carries no news at all (head_catalog drops it).
NEWS = {'note': 'n', 'd': {dy: {'src': '1999' + dy[4:], 'p': {'nnd-top': f'{dy}-a.mp3|118', 'wempnews-wx': f'{dy}-b.mp3|55'}}
                         for dy in ('2027-01-10', '2027-01-11', '2027-01-14', '2027-01-17', '2027-01-18')}}
nw = ndlib.news_week(NEWS, ndlib.date_week('2027-01-11'))
check(sorted(nw['d']) == ['2027-01-11', '2027-01-14', '2027-01-17'] and nw['note'] == 'n' and nw['d']['2027-01-14'] == NEWS['d']['2027-01-14'], f'news: the week of 11 Jan carries its own days: {sorted(nw["d"])}')
check(ndlib.news_files({'news': nw}) == {'2027-01-11-a.mp3', '2027-01-11-b.mp3', '2027-01-14-a.mp3', '2027-01-14-b.mp3', '2027-01-17-a.mp3', '2027-01-17-b.mp3'}, 'news: the files a week names')
check(ndlib.news_week(NEWS, ndlib.date_week('2027-01-25'))['d'] == {} and ndlib.news_files({}) == set(), 'news: a week without any')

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
LEVELS, HELD, TAIL = {}, [], {}
snapshot.catalog_levels = lambda c: json.loads(json.dumps(LEVELS))
snapshot.held = lambda: list(HELD)
snapshot.tail = lambda k: json.loads(json.dumps(TAIL.get(k))) if TAIL.get(k) else None  # what came into week k (tools/tails.js)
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

    # A talk station on the air by a week with no lineup for it (WEMP's and KOTW's weeks are drafted one at a time) is
    # said, and the week drafted all the same; not before its first week, nor with a lineup (audit O15, 21 Dec 2026).
    def said(k, **lineups):
        err, talk = io.StringIO(), {key: {'k': key, 'sl': lineups.get(key, [{'a': 0}])} for key in ('wemp', 'kotw')}
        cat.update(talk)
        with contextlib.redirect_stderr(err):
            made = run('--week', ndlib.week_date(k), now='2027-01-01T12:00Z')
        for key in talk:
            del cat[key]
        (snapshot.SNAPSHOTS / f'{ndlib.week_date(k)}.json').unlink()
        return bool(made), err.getvalue()
    for key in ('wemp', 'kotw'):
        first, call = ndlib.date_week(ndlib.STARTS[key]), key.upper()
        made, text = said(first, **{key: []})
        check(made and f'{call} has no lineup for the week of {ndlib.week_date(first)}' in text and text.count('no lineup') == 1,
              f'a week with {call} on the air and no lineup says so, and is drafted: {made}, {text!r}')
        check(said(first) == (True, ''), f"{call}'s first week with its lineup says nothing: {said(first)}")
    first = min(ndlib.date_week(ndlib.STARTS[key]) for key in ('wemp', 'kotw'))
    check(said(first - 1, wemp=[], kotw=[]) == (True, ''), f'the week before their first says nothing: {said(first - 1, wemp=[], kotw=[])}')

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
    # The items a catalog names, however it names them: a field of a line, part of one, a short name; not one that shares
    # only its two ends with others.
    text = json.dumps({'a': ['a-long-item-name-1|x', 'http://x/another-long-item-name-2/f.mp3|9'], 'b': {'i': 'abc'}})
    names = ['a-long-item-name-1', 'a-long-item-name-2', 'abc', 'abd', 'another-long-item-name-2', 'nowhere-in-the-catalog']
    check(ndlib.named_in(text, names) == [n for n in names if n in text] == ['a-long-item-name-1', 'abc', 'another-long-item-name-2'], f'named_in finds the names in the text, as a search would: {ndlib.named_in(text, names)}')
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

# What came into a week (audit P7): a draft keeps the week before's tail, as tools/tails.js works it out; a changed one
# updates the draft; --tail works it out again for a drafted week, on the air or not, and changes nothing else.
with tempfile.TemporaryDirectory() as tmp:
    snapshot.SNAPSHOTS = ndlib.SNAPSHOTS = pathlib.Path(tmp, 'snapshots')
    snapshot.head_catalog = lambda week=None: {'one': {'k': 1}}
    LEVELS.clear()
    snapshot.catalog_levels = lambda c: {}
    HELD.clear()
    k = ndlib.date_week('2026-12-14')
    TAIL[k] = {'2026-12-14': {'whodunit': [['abc', 300], ['def', 9000]], 'storytime': []}}
    path = pathlib.Path(tmp, 'snapshots/2026-12-14.json')
    check(run('--week', '2026-12-14') == 'snapshots/2026-12-14.json' and json.loads(path.read_text()).get('before') == TAIL[k], 'a draft keeps what came into its week')
    check(path.read_text().endswith(',"before":{"2026-12-14":{\n"whodunit":[["abc",300],["def",9000]],\n"storytime":[]\n}}}\n'), 'one station a line, at the end: ' + repr(path.read_text()[-90:]))
    check(path.read_text() == ndlib.dump_snapshot(json.loads(path.read_text())), 'and the file reads back as written')
    check(run('--week', '2026-12-14') == '', 'the same tail writes nothing')
    TAIL[k]['2026-12-14']['whodunit'][0][1] = 360
    check(run('--week', '2026-12-14') == 'snapshots/2026-12-14.json' and json.loads(path.read_text())['before'] == TAIL[k], 'a changed tail updates the draft')
    old = json.loads(path.read_text())
    TAIL[k]['2026-12-14']['storytime'] = [['ghi', 60]]
    check(run('--tail', '2026-12-14', now='2026-12-15T12:00Z') == 'snapshots/2026-12-14.json', '--tail works it out again, on the air too')
    new = json.loads(path.read_text())
    check(new['before'] == TAIL[k] and dict(new, before=None) == dict(old, before=None), '--tail changes nothing else')
    check(run('--tail', '2026-12-14', now='2026-12-15T12:00Z') == '', '--tail again changes nothing')
    del TAIL[k]
    check(run('--tail', '2026-12-14', now='2026-12-15T12:00Z') == 'snapshots/2026-12-14.json' and 'before' not in json.loads(path.read_text()), '--tail: none to keep, none kept')
    for args in (('--tail', '2026-12-21'), ('--tail', '2026-12-14', '--week', '2026-12-14')):
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                run(*args, now='2026-12-15T12:00Z')
            check(False, '--tail should refuse ' + repr(args))
        except SystemExit:
            pass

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
    # Countdown serials (5 Dec): a week before the holiday's days that one of them plays in carries it alone.
    hol = {'from': '2026-12-14', 'to': '2027-01-01', 'gramophone': {'e': lib['e']}, 'rocket': {'s': [], 'c': [{'i': 'cd', 'n': 'CD', 'at': '16:00', 'from': '2026-12-07', 'e': ['x.mp3|900|X|1948-11-22']}]}}
    (ndlib.ROOT / 'catalog' / 'holiday.json').write_text(json.dumps(hol))
    early, held_week, before = (ndlib.head_catalog(ndlib.date_week(d)).get('holiday') for d in ('2026-12-07', '2026-12-14', '2026-11-30'))
    check(early is not None and set(early) == {'from', 'to', 'rocket'} and early['rocket'] == {'c': hol['rocket']['c']}, 'head_catalog: the week of 7 Dec carries the countdown serial alone')
    check(held_week is not None and 'gramophone' in held_week and 'c' in held_week['rocket'], "head_catalog: the holiday's first week carries it all, the countdown with it")
    check(before is None, 'head_catalog: a week before any of it carries none')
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
# less than the floor, nor more than it holds), the next of its episodes in air-date order from where the week before
# left it, round its end to its start; the station marked for the engine to play them in that order.
olib = {'k': 'whodunit', 's': [{'i': 'big', 'n': 'Big', 'e': [f'b{j:04d}.mp3|1800|B {j}|19{40 + j // 52:02d}-01-01' for j in range(2000)]},
                               {'i': 'mid', 'n': 'Mid', 'e': [f'm{j:03d}.mp3|1800|M {j}|1950-01-01' for j in range(300)]},
                               {'i': 'tiny', 'n': 'Tiny', 'e': [f't{j}.mp3|1800|T {j}|1955-01-01' for j in range(3)]}]}
sh = ndlib.otr_shares(olib)
H, CAP, FLOOR = ndlib.OTR_CRATE['hours'], ndlib.OTR_CRATE['cap'], ndlib.OTR_CRATE['floor']
check(abs(sh[0] - CAP * H) < 1e-9 and abs(sh[1] - CAP * H) < 1e-9 and sh[2] == 1.5 and sum(sh) <= H, f"crate shares: the big series capped at {CAP:.0%} of {H} hours, a small one whole ({sh})")
check(ndlib.otr_shares({'s': [{'n': 'A', 'e': ['a|60']}, {'n': 'X', 'e': [f'x{j}|1800' for j in range(3000)]}]})[0] == 1 / 60, 'a series shorter than the floor plays whole')
small = {'s': [{'n': 'Big', 'e': [f'b{j}|1800' for j in range(200)]}, {'n': 'Small', 'e': [f's{j}|1800' for j in range(40)]}]}
check(ndlib.otr_shares(small) == [100.0, 20.0], "a station whose library is within the crate's hours has all of it, a series over a quarter of them too")
k1 = 10
names = lambda c, n: [e.split('|')[0] for x in c['s'] if x['n'] == n for e in x['e']]  # noqa: E731
c0 = ndlib.otr_crate(olib, k1)
check(c0['o'] == k1 and c0['k'] == 'whodunit', "an old-time radio station's crate says it's in order ('o': its week)")
check(names(c0, 'Big')[:2] == ['b0000.mp3', 'b0001.mp3'] and len(names(c0, 'Big')) == 90 and names(c0, 'Tiny') == ['t0.mp3', 't1.mp3', 't2.mp3'], 'with nothing from the week before, each series from its first episode, its share long')
c1 = ndlib.otr_crate(olib, k1 + 1, {'Big': ['after', 'big/b0059.mp3', '1941-01-01'], 'Mid': ['at', 'mid/m010.mp3', '1950-01-01'], 'Tiny': ['after', 'tiny/t1.mp3', '1955-01-01']})
check(names(c1, 'Big')[0] == 'b0060.mp3' and len(names(c1, 'Big')) == 90, "a series' share starts after the last episode the week before played")
check(names(c1, 'Mid')[0] == 'm010.mp3', 'a series the week before played none of starts at the one it was to play')
check(names(c1, 'Tiny') == ['t2.mp3', 't0.mp3', 't1.mp3'], 'a series within its share plays whole, from where it stopped, round its end to its start')
check(names(ndlib.otr_crate(olib, k1, {'Mid': ['after', 'mid/m299.mp3', '1950-01-01']}), 'Mid')[0] == 'm000.mp3', 'after its last episode, a series comes round to its first')
check(names(ndlib.otr_crate(olib, k1, {'Big': ['after', 'big/gone.mp3', '1945-06-01']}), 'Big')[0] == 'b0312.mp3', 'after an episode gone from the library, the first aired after it')
check(names(ndlib.otr_crate(olib, k1, {'Big': ['after', 'big/gone.mp3', '']}), 'Big')[0] == 'b0000.mp3', 'an undated episode gone: the series from its start')
check(json.loads(json.dumps(olib))['s'][0]['e'][0].startswith('b0000'), 'the library itself unchanged')
# A series in two sets (the Jack Benny Program, a set a season): one share, its episodes in air-date order across both.
two = {'k': 'laugh', 's': [{'i': 's1', 'n': 'JB', 'e': [f'a{j:02d}.mp3|1800|A|1946-{j % 12 + 1:02d}-01' for j in range(12)]},
                           {'i': 's2', 'n': 'JB', 'e': [f'b{j:02d}.mp3|1800|B|1947-{j % 12 + 1:02d}-01' for j in range(12)]},
                           {'i': 'o', 'n': 'Other', 'e': [f'o{j:03d}.mp3|1800|O|1950-01-01' for j in range(2000)]}]}
check(len(ndlib.otr_shares(two)) == 2, 'two sets of one series take one share')
tw = ndlib.otr_crate(two, k1)
check([s['i'] for s in tw['s']][:2] == ['s1', 's2'] and len(tw['s'][0]['e']) == len(tw['s'][1]['e']) == 12, "a series wholly within its share: both sets' episodes")
# Two uploads of one series whose episodes interleave by date (even days in one, odd in the other): a week's share comes
# as runs of each set's episodes which, joined in order as the engine joins them, are the series' next episodes in
# air-date order from where the week before stopped, whether it played all of its share or part, round the end.
day = lambda j: (datetime.date(1946, 1, 1) + datetime.timedelta(days=j)).isoformat()  # noqa: E731
mix = {'k': 'whodunit', 's': [{'i': 'A', 'n': 'Mix', 'e': [f'a{j:03d}.mp3|1800|A|{day(j)}' for j in range(0, 400, 2)]},
                              {'i': 'O', 'n': 'Other', 'e': [f'o{j:04d}.mp3|1800|O|1950-01-01' for j in range(2000)]},
                              {'i': 'B', 'n': 'Mix', 'e': [f'b{j:03d}.mp3|1800|B|{day(j)}' for j in range(1, 400, 2)]}]}
per = round(ndlib.otr_shares(mix)[0] * 2)  # episodes of Mix a week: 90
ok, mark, at = per < 400, None, 0
for j in range(6):  # all of the share, then 60 of it, by turns: the sixth week comes round the end
    c = ndlib.otr_crate(mix, k1 + j, {'Mix': mark} if mark else None)
    got = [int(e.split('|')[0][1:4]) for x in c['s'] if x['n'] == 'Mix' for e in x['e']]
    ok = ok and got == [(at + i) % 400 for i in range(per)] and {x['i'] for x in c['s'] if x['n'] == 'Mix'} == {'A', 'B'}
    last = got[(60 if j % 2 else per) - 1]
    mark, at = ['after', f"{'AB'[last % 2]}/{'ab'[last % 2]}{last:03d}.mp3", day(last)], (last + 1) % 400
check(ok and at < 100, f'a series in two sets: its runs joined are its next {per} episodes in air-date order, from where the week before stopped')
# Story Hour's crates (5 Dec): its stories in the order of their show_key, a week's crate the week before's unplayed
# stories then the next after its last, to STORY_HOURS; a story in parts whole, in one run, its parts in order.
slib = {'k': 'storytime', 'p': [{'i': 'poems', 'e': ['p1.mp3|60|P|A']}],
        's': [{'i': f'c{c:02d}', 'e': [f's{c:02d}{j:02d}.mp3|{900 + 60 * ((c * 7 + j) % 30)}|S {c}.{j}|W{c % 9}' for j in range(30)]} for c in range(40)]}
slib['s'][3]['e'][4:7] = [f'x{j}.mp3|1500|X, Part {j}|Parts|{j}/3' for j in (1, 2, 3)]
SH = ndlib.STORY_HOURS * 3600
skey = lambda c, u: f"{c['s'][u[0]]['i']}/{u[1][0].split('|')[0]}"  # noqa: E731
slist = lambda c: [skey(c, u) for u in ndlib.story_units(c)]  # noqa: E731
secs = lambda c: sum(float(e.split('|')[1]) for x in c['s'] for e in x['e'])  # noqa: E731
everyone = slist(slib)
s0 = ndlib.story_crate(slib, k1)
order = sorted(everyone, key=lambda x: ndlib.show_key(*x.split('/', 1)))
check(s0['o'] == k1 and s0['p'] == slib['p'] and slist(s0) == order[:len(slist(s0))] and SH <= secs(s0) < SH + 3600,
      "Story Hour's crate: with nothing from the week before, the first STORY_HOURS of its stories in show_key order, marked 'o', the poems whole")
inparts = [e.split('|')[0] for x in ndlib.story_crate(slib, k1, {'crate': ['c03/x1.mp3'], 'aired': []})['s'] for e in x['e'] if e.startswith('x')]
check(inparts == ['x1.mp3', 'x2.mp3', 'x3.mp3'] and len(slist(slib)) == 40 * 30 - 2, 'a story in parts is one story: its parts together, in order')
played, ok, k, weeks = {}, True, k1, 0
c, left = ndlib.story_crate(slib, k), None
while len(played) < len(everyone) and weeks < 60:  # weeks that play all of their crate but the last 30, 90 or none of it, by turns
    lst = slist(c)
    ok = ok and SH <= secs(c)
    if left:
        un = [x for x in left['crate'] if x not in set(left['aired'])]
        ok = ok and lst[:len(un)] == un and not set(left['aired']) & set(lst)
    n = len(lst) - (30, 90, len(lst))[weeks % 3]
    for x in lst[:n]:
        ok = ok and (x not in played or len(played) == len(everyone))  # none twice before every story's once
        played.setdefault(x, weeks)
    left = {'crate': lst, 'aired': lst[:n]}
    c, k, weeks = ndlib.story_crate(slib, k + 1, left), k + 1, weeks + 1
check(ok and len(played) == len(everyone),
      f"Story Hour's crates over a pass: each week starts with the week before's unplayed stories, then the next; every story played once, none twice ({weeks} weeks)")
gone = ndlib.story_crate({**slib, 's': [x for x in slib['s'] if x['i'] != order[len(slist(s0)) - 1].split('/')[0]]}, k1 + 1, {'crate': slist(s0), 'aired': slist(s0)})
nxt = [x for x in order if x not in set(slist(s0)) and not x.startswith(order[len(slist(s0)) - 1].split('/')[0] + '/')]
check(slist(gone)[:3] == nxt[:3], "with the week before's last story gone from the library, the crate goes on from the last one still there")
# The Gramophone's Sunday-hour crates (ndlib.sacred_crate, 7 Dec): over a pass each entry plays once, none twice; a
# title with versions (their mark) one version a turn, the next one each turn, never two in a crate; a record in parts
# whole and in order; a week without the hour leaves the crate as it was; a version gone, the next one plays.
def sline(i, f, d, title, g='', pt=''):
    return '|'.join([i, f, str(d), '1915', title, 'Someone'] + ([pt, g] if g else [pt] if pt else []))


glines = [sline(f'it{n}', 'a.mp3', 180, f'Hymn {n}') for n in range(40)] + [sline(f'av{n}', 'a.mp3', 200, 'Ave Maria', g='avemaria') for n in range(4)]
glines += [sline(f'ab{n}', 'a.mp3', 190, 'Abide with Me', g='abidewithme') for n in range(3)]
glines += [sline('pt', 'p1.mp3', 300, 'Drama, part 1', pt='1/2'), sline('pt', 'p2.mp3', 300, 'Drama, part 2', pt='2/2')]
glib = {'k': 'gramophone', 'e': [], 's': glines}
gent = ndlib.sacred_entries(glines)
gkey = {ndlib._sacred_key(e): k for k, ls in gent.items() for e in ls}
order_av = [ndlib._sacred_key(e) for e in gent['g:avemaria']]
c, k, ok, seen, passed, heard = ndlib.sacred_crate(glib, 100), 100, True, set(), None, []
for weeks in range(36):
    lst = c['s']
    keys = list(dict.fromkeys(gkey[ndlib._sacred_key(e)] for e in lst))
    marks = [e.split('|')[7] for e in lst if len(e.split('|')) > 7]
    ok = ok and len(marks) == len(set(marks))  # one version of a title a crate
    if 'r:pt' in keys:  # the record in parts: both parts, in order, side by side
        i = [ndlib._sacred_key(e) for e in lst].index('pt/p1.mp3')
        ok = ok and [ndlib._sacred_key(e) for e in lst][i + 1] == 'pt/p2.mp3'
    n = min(len(keys), (10, 17, 25)[weeks % 3])
    played = keys[:n]
    for x in played:
        ok = ok and (x not in seen or len(seen) == len(gent))  # none twice before every entry's once
        seen.add(x)
    if passed is None and len(seen) == len(gent):
        passed = weeks + 1
    heard += [ndlib._sacred_key(e) for e in lst if e.split('|')[0].startswith('av') and gkey[ndlib._sacred_key(e)] in played]
    aired = [ndlib._sacred_key(e) for e in lst if gkey[ndlib._sacred_key(e)] in played]
    left = {'crate': [ndlib._sacred_key(e) for e in lst], 'aired': aired}
    c, k = ndlib.sacred_crate(glib, k + 1, left, c.get('v')), k + 1
check(ok and passed and len(heard) >= 8 and heard == [order_av[i % 4] for i in range(order_av.index(heard[0]), order_av.index(heard[0]) + len(heard))],
      f"the Gramophone's Sunday-hour crates: every entry once a pass ({passed} weeks), none twice, one version of a title a week, "
      f"the next one each turn ({len(heard)} Ave Marias), a record in parts whole and in order")
same = ndlib.sacred_crate(glib, k + 1, {'crate': [ndlib._sacred_key(e) for e in c['s']], 'aired': []}, c.get('v'))
check(same['s'] == c['s'] and same['v'] == c['v'], 'a week without the hour leaves the crate and the versions up next as they were')
up = c['v']['avemaria']
gone = ndlib.sacred_crate({**glib, 's': [e for e in glines if ndlib._sacred_key(e) != up]}, k + 1, None, c['v'])
later = [x for x in sorted(order_av, key=ndlib._hash) if x != up and ndlib._hash(x) > ndlib._hash(up)]
check(gone['v']['avemaria'] == (later[0] if later else order_av[0] if order_av[0] != up else order_av[1]), 'a version gone since: the next one in its order plays')
# Where a week left each series (tools/left_off.js, src/engine.js crateLeftOff): a week drafted from the crates as they
# stand, played as the page plays it, gives each series of each station a mark, after the last of its episodes the week
# played or at the first where it played none, and the next week's share of each starts there.
with tempfile.TemporaryDirectory() as d:
    w0 = ndlib.date_week('2026-12-14')
    cat = ndlib.head_catalog(w0, left_off=False)
    snap = {'from': ndlib.week_date(w0), 'exclude': [], 'gap': snapshot.GAP, 'brk': ndlib.break_for(w0), 'catalog': cat}
    pathlib.Path(d, snap['from'] + '.json').write_text(json.dumps(snap), encoding='utf-8')
    left = ndlib.otr_left_off(w0, d)
    good, after = set(left) == set(ndlib.OTR) | {'storytime', 'gramophone'}, 0
    gl = left.get('gramophone', {})
    check(gl.get('crate') == [ndlib._sacred_key(e) for e in cat['gramophone']['s']] and gl.get('aired') == [],
          "where the Gramophone's Sunday-hour crate left off: its records in order, none played before the blocks' first week")
    st = left.get('storytime', {})
    mine = slist(cat['storytime'])
    un = [x for x in st.get('crate', []) if x not in set(st.get('aired', []))]
    check(st.get('crate') == mine and 300 < len(st.get('aired', [])) < len(mine) and set(un) >= set(mine[len(st['aired']) + 6:]),
          f"where Story Hour's week left off: its crate's stories in order and those it played ({len(st.get('aired', []))} of {len(mine)}), the rest at the crate's end")
    nx = ndlib.story_crate(json.loads((ndlib.ROOT / 'catalog' / 'storytime.json').read_text(encoding='utf-8')), w0 + 1, st)
    check(slist(nx)[:len(un)] == un and not set(st['aired']) & set(slist(nx)), "and the next week's crate starts with the stories it didn't play, none it did")
    left = {k: v for k, v in left.items() if k not in ('storytime', 'gramophone')}
    for key in ndlib.OTR:
        lib = json.loads((ndlib.ROOT / 'catalog' / f'{key}.json').read_text(encoding='utf-8'))
        mine = {f"{x['i']}/{e.split('|')[0]}" for x in cat[key]['s'] for e in x['e']}
        marks = left.get(key, {})
        good = good and set(marks) == {x['n'] for x in cat[key]['s']} and all(m[1] in mine for m in marks.values())
        after += sum(m[0] == 'after' for m in marks.values())
        nxt = ndlib.otr_crate(lib, w0 + 1, marks)
        for n, (how, key2, _date) in marks.items():
            pl = ndlib._otr_places(lib)[n]
            i = [f"{lib['s'][p]['i']}/{e.split('|')[0]}" for p, e in pl].index(key2)
            first = next(f"{x['i']}/{x['e'][0].split('|')[0]}" for x in nxt['s'] if x['n'] == n)
            p, e = pl[(i + 1) % len(pl) if how == 'after' else i]
            good = good and first == f"{lib['s'][p]['i']}/{e.split('|')[0]}"
    check(good and after > 50, f"where a week left each series: every series marked ({after} after an episode it played), and the next week's share starts there")

# Old snapshots out of the tree (tools/snapshot_archive.py, audit P7), in a scratch repository: those of weeks that
# ended over a month ago, not the one last week is built from; to a branch of their own with their pins, without
# touching what is checked out; Story Hour's nights kept for the weeks after; and not when the oldest left keeps no tail.
import snapshot_archive  # noqa: E402
real_root, real_snaps = ndlib.ROOT, ndlib.SNAPSHOTS
with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    sh = lambda *a: subprocess.run(['git', *a], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    sh('init', '-q', '-b', 'main')
    sh('config', 'user.email', 'tester')  # not an address: tools/test_privacy.py
    sh('config', 'user.name', 'Test')
    (root / 'snapshots' / 'pins').mkdir(parents=True)
    nights = [{'a': 1, 'e': 2, 'x': 'Nights', 'g': 'author', 'p': []}]
    for d, n in (('2026-12-07', None), ('2026-12-14', nights), ('2026-12-21', None), ('2026-12-28', None)):
        snap = {'from': d, 'exclude': [], 'catalog': {'storytime': {'n': n} if n else {}}, 'before': {d: {'storytime': [['k', 60]]}}}
        (root / 'snapshots' / f'{d}.json').write_text(ndlib.dump_snapshot(snap), encoding='utf-8')
        (root / 'snapshots' / 'pins' / f'{d}.json').write_text('{}\n')
    sh('add', '-A')
    sh('commit', '-q', '-m', 'snapshots')
    ndlib.ROOT, ndlib.SNAPSHOTS = root, root / 'snapshots'
    try:
        def arch(*args, now='2027-01-25T12:00:00Z'):
            os.environ['ND_NOW'] = now
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                snapshot_archive.main(list(args))
            return out.getvalue().strip()
        check(arch(now='2027-01-08T12:00:00Z').startswith('no snapshot'), 'archive: none before a month has passed')
        check(arch() == 'to move: snapshots/2026-12-07.json, snapshots/2026-12-14.json', 'archive: the weeks that ended over a month ago, not the one later weeks are built from: ' + arch())
        msg = arch('--move')
        files = sh('ls-tree', '-r', '--name-only', 'snapshots-archive').split()
        check(msg.startswith('snapshots-archive at ') and files == ['snapshots/2026-12-07.json', 'snapshots/2026-12-14.json', 'snapshots/pins/2026-12-07.json', 'snapshots/pins/2026-12-14.json'], 'archive: the snapshots and their pins on their branch: ' + repr(files))
        check(sh('rev-parse', '--abbrev-ref', 'HEAD') == 'main' and sorted(p.name for p in (root / 'snapshots').glob('*.json')) == ['2026-12-21.json', '2026-12-28.json'], 'archive: out of the tree, main still checked out')
        check(sh('status', '--porcelain').split('\n') == ['D  snapshots/2026-12-07.json', 'D  snapshots/2026-12-14.json', 'A  snapshots/archived/nights.json', 'D  snapshots/pins/2026-12-07.json', 'D  snapshots/pins/2026-12-14.json'], 'archive: the change staged for a pull request: ' + sh('status', '--porcelain'))
        check(json.loads((root / 'snapshots' / 'archived' / 'nights.json').read_text()) == {'2026-12-14': nights}, "archive: Story Hour's nights of the weeks moved, kept")
        check(ndlib.story_past(ndlib.date_week('2027-01-04') + 4) == {} and ndlib.archived_nights() == {'2026-12-14': nights}, 'story_past reads them (none here in the block weeks)')
        sh('commit', '-q', '-m', 'out')
        snap = json.loads((root / 'snapshots' / '2026-12-28.json').read_text())
        del snap['before']
        (root / 'snapshots' / '2026-12-28.json').write_text(ndlib.dump_snapshot(snap), encoding='utf-8')
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                arch('--move', now='2027-03-01T12:00:00Z')
            check(False, 'archive: should refuse to leave a snapshot without its tail as the oldest')
        except SystemExit as e:
            check('--tail 2026-12-28' in str(e) and len(sh('ls-tree', '-r', '--name-only', 'snapshots-archive').split()) == 4, 'archive: refused, with the way to keep the tail, and nothing moved: ' + str(e))
    finally:
        ndlib.ROOT, ndlib.SNAPSHOTS = real_root, real_snaps

print(f'{len(fails)} FAILURES' if fails else 'ALL SNAPSHOT TESTS PASSED')
sys.exit(1 if fails else 0)
