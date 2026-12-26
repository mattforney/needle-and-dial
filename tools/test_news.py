#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The news's copy, its recordings and what goes on the air (tools/news/, docs/news.md): python3 tools/test_news.py

1. The copy: the sample day (news/2026-12-15.md, the 10 Dec doc's) reads whole; copy that's wrong says how (the date it's
   as of, a piece missing, its sources, a piece that isn't one, a pronunciation after the first piece). KOTW's two pieces
   go in together, its newscast from Monday to Friday, and a day it's on the air with neither says so.
2. Each piece's time: the most its stories can run leaves room for its longest open and close in its slot, from the takes
   and the engine's numbers, and a piece read to that takes its slot and no more. A take waiting to be approved counts.
3. The store (the news-audio branch): a recording replaces its days, old days go, and a file catalog/news.json names
   stays while its day might air; a pull request's run records only the days whose copy the store hasn't as it stands,
   and in them only the pieces that changed, keeping the rest as they are (record.py --keep). A newscast is fetched as
   its name says, from the branch or else the site's copy, through the clone ND_REPO names where the tree has no .git; a
   replaced recording stays while a drafted week names it.
5. How names are said: news/pron.txt for every day, a day's own winning, and the scripts'; a piece is recorded again when
   how a name in it is said changes, and only then.
4. Approval: a day goes on the air whole and as its copy stands, as 'file|seconds|length', the engine's format.
"""
import datetime, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'news'))
import approve  # noqa: E402
import newscopy  # noqa: E402
import store  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print('FAIL', msg)


# 1. The copy
SAMPLE = '2026-12-15'
c, bad = newscopy.read(SAMPLE)
check(not bad, f'news/{SAMPLE}.md: {bad}')
check(c['src'] == '1998-12-15' and set(c['p']) == set(newscopy.PIECES), f"the sample: as of {c['src']}, pieces {sorted(c['p'])}")
check(len(c['p']['nnd-top']['text'].split('\n')) == 4 and c['p']['nnd-top']['sources'].startswith('Palestine chronology'), 'the sample: NND News Radio\'s top of the hour, four stories and their sources')
check(all(len(p['hash']) == 12 for p in c['p'].values()), 'each piece hashed')
check(newscopy.air_src('2027-01-11') == datetime.date(1999, 1, 11) and datetime.date(1999, 1, 11).weekday() == datetime.date(2027, 1, 11).weekday(), '2027 airs 1999, the same weekdays')
check(newscopy.days_of('2027-01-11..2027-01-13, 2027-01-20') == ['2027-01-11', '2027-01-12', '2027-01-13', '2027-01-20'], 'days: a range and a day')
ok = '# Monday 11 January 1999\n\n' + ''.join(f'## {k}\n\nA story.\n\nSources: AP.\n\n' for k in newscopy.PIECES)
check(not newscopy.parse(ok, '2027-01-11')[1], f"a day's copy, every piece: {newscopy.parse(ok, '2027-01-11')[1]}")
for text, day, want in [
        (ok, '2027-01-12', 'as of 1999-01-11, but a day airing 2027-01-12'),
        (ok.replace('# Monday', '# Tuesday'), '2027-01-11', 'should be "# Weekday D Month YYYY"'),
        (ok.replace('## wempnews-wx', '## kotw-wx'), '2027-01-11', 'wempnews-wx: no stories'),
        (ok.replace('## kotwnews-wx\n\nA story.\n\nSources: AP.\n\n', ''), '2027-01-11', 'kotwnews-wx: no stories'),
        (ok.replace('## kotwnews-day\n\nA story.\n\nSources: AP.\n\n', ''), '2027-01-11', 'kotwnews-day: no stories'),
        (ok.replace('Monday 11', 'Saturday 16'), '2027-01-16', 'kotwnews-day: KOTW News is on from Monday to Friday'),
        (ok.replace('Sources: AP.\n\n## nnd-bottom', '## nnd-bottom'), '2027-01-11', 'nnd-top: no sources'),
        (ok.replace('## nnd-bottom', '## nnd-middle'), '2027-01-11', 'a piece is one of'),
        (ok + 'pron: Erez /ˈɛɹɛz/\n', '2027-01-11', 'before the first piece'),
        ('A story.\n\n' + ok, '2027-01-11', 'before the first piece'),
        (ok.replace('# Monday 11 January 1999\n\n', ''), '2027-01-11', 'no first line "# Monday 11 January 1999"')]:
    got = newscopy.parse(text, day)[1]
    check(any(want in x for x in got), f'copy that should say "{want}" says {got}')
# KOTW's pieces: both on a weekday, its weather alone at the weekend, or neither, which a day it's on the air says
five = ok.split('## kotwnews-day')[0]
for text, day, has, note in [(ok, '2027-01-11', 7, False), (ok.replace('Monday 11', 'Saturday 16').replace('## kotwnews-day\n\nA story.\n\nSources: AP.\n\n', ''), '2027-01-16', 6, False),
                             (five, '2027-01-11', 5, True), (five.replace('Monday 11', 'Sunday 10'), '2027-01-10', 5, False)]:
    got, bad = newscopy.parse(text, day)
    check(not bad and len(newscopy.pieces(got)) == has and newscopy.wanted(got, day) == newscopy.pieces(got) and bool(newscopy.unwritten(got, day)) == note,
          f"{day}: {has} pieces{', and KOTW News said to be unwritten' if note else ''}: {bad}, {newscopy.pieces(got)}, {newscopy.unwritten(got, day)}")
pr = newscopy.parse('# Monday 11 January 1999\npron: Erez /ˈɛɹɛz/\n\n' + ok.split('\n', 2)[2], '2027-01-11')
check(not pr[1] and pr[0]['pron'] == {'Erez': {'a': 'ˈɛɹɛz', 'b': 'ˈɛɹɛz'}}, f'a pronunciation for the day: {pr}')

# 2. Each piece's time
slots, join = newscopy.engine_numbers()
check(slots == {'top': 120.0, 'bottom': 60.0, 'wx': 60.0, 'day': 180.0} and join == 0.35, f'the engine: slots {slots}, takes joined {join} s apart')
have = newscopy.takes()
for k, (who, part) in newscopy.PIECES.items():
    opens, closes, missing = newscopy.around(k, have)
    timed = who == 'wempnews'  # WEMP News alone gives the time: a take an hour, and two for the weather's close
    check(not missing and len(opens) == (12 if timed and part != 'wx' else 1) and len(closes) == ((24 if part == 'wx' else 12) if timed else 1),
          f'{k}: joined between {len(opens)} opens and {len(closes)} closes{f", missing {missing}" if missing else ""}')
    most = newscopy.budget(k, have)
    check(0 < most < slots[part] - 5, f'{k}: its stories can run {most} s of its {slots[part]}')
    check(newscopy.took(k, most, have) <= slots[part] < newscopy.took(k, most + 0.2, have), f'{k}: read to {most} s it takes its slot, and past it more')
    check(newscopy.took(k, 30, have) < slots[part], f'{k}: a short reading takes less than its slot')
wemp_open = max(x['end'] for x in newscopy.around('wempnews-top', have)[0])
check(wemp_open > 8, f"WEMP News' opens are timed with their sounders ({wemp_open} s)")
with tempfile.TemporaryDirectory() as t:  # a new newscast's takes, not approved yet: its copy is timed between them
    real = newscopy.ROOT
    for f in ('announcements', 'sounders'):
        os.makedirs(os.path.join(t, 'audio', f))
    clip = {'id': 'open', 'kind': 'open', 'voice': [0.2, 5.0], 'seconds': 5.4, 'approved': None}
    st = {'stations': [{'key': 'kotwnews', 'clips': [clip, {**clip, 'id': 'close', 'kind': 'close'}, {**clip, 'id': 'legal-1', 'kind': 'legal'}]}]}
    pathlib.Path(t, 'audio/announcements/manifest.json').write_text(json.dumps(st))
    pathlib.Path(t, 'audio/sounders/manifest.json').write_text(json.dumps({'stations': [{'key': 'kotwnews', 'clips': [{'id': 'open', 'seconds': 7.9, 'approved': None}]}]}))
    newscopy.ROOT = t
    try:
        got = newscopy.takes()
    finally:
        newscopy.ROOT = real
    check(got == {'kotwnews': {'open': {'v0': 0, 'end': 7.9}, 'close': {'v0': 0.2, 'end': 5.0}}}, f'takes waiting to be approved are timed too, the open over its sounder: {got}')
    check(newscopy.around('kotwnews-day', got)[2] == [] and newscopy.around('kotwnews-wx', got)[2] == ['wxopen', 'wxclose'], "a take that isn't there is said to be missing")

# 3. The store
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    run, st, cat = t / 'run', t / 'store', t / 'news.json'
    run.mkdir()
    st.mkdir()

    def piece(f):
        return {'file': f, 'voice': [0.05, 50.0], 'took': 60.0, 'copy': 'x', 'text': 'A story.', 'sources': 'AP.'}
    (run / 'manifest.json').write_text(json.dumps({'made': {'model': 'k'}, 'days': {'2027-01-11': {'src': '1999-01-11', 'pieces': {'nnd-top': piece('new.mp3')}}}}))
    (run / 'new.mp3').write_bytes(b'n')
    for f in ('old.mp3', 'aired.mp3', 'replaced.mp3', 'later.mp3'):
        (st / f).write_bytes(b'o')
    (st / 'manifest.json').write_text(json.dumps({'days': {'2026-12-01': {'src': '1998-12-01', 'pieces': {'nnd-top': piece('old.mp3')}},
                                                           '2027-01-11': {'src': '1999-01-11', 'pieces': {'nnd-top': piece('aired.mp3'), 'nnd-bottom': piece('replaced.mp3')}},
                                                           '2027-01-12': {'src': '1999-01-12', 'pieces': {'nnd-top': piece('later.mp3')}}}}))
    cat.write_text(json.dumps({'d': {'2027-01-11': {'src': '1999-01-11', 'p': {'nnd-top': 'aired.mp3|50|60'}}}}))
    store.add(str(run), str(st), today=datetime.date(2027, 1, 5), catalog=str(cat), snapshots=str(t / 'none'))
    m = json.loads((st / 'manifest.json').read_text())
    files = sorted(p.name for p in st.glob('*.mp3'))
    check(sorted(m['days']) == ['2027-01-11', '2027-01-12'] and m['days']['2027-01-11']['pieces']['nnd-top']['file'] == 'new.mp3' and m['days']['2027-01-11']['made'] == {'model': 'k'},
          f"the store: the day recorded replaces its entry, the old day goes: {m['days'].keys()}")
    check(files == ['aired.mp3', 'later.mp3', 'new.mp3'], f'the store keeps the new recording, the one on the air and the later day: {files}')

# Where the build finds a newscast: on the news-audio branch, as its name says (its content's hash: audit S10, 21 Dec 2026),
# or else in the copy the site serves (gh-pages; audit A15). And in a scratch copy of the tree, which has no .git
# (tools/test_next_week.py), through the clone ND_REPO names (audit O17).
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)

    def named(day, body):
        return f'2027-01-{day}-nnd-top-{hashlib.sha256(body).hexdigest()[:10]}.mp3'

    def git(where, *a):
        subprocess.run(['git', '-C', str(t / where), '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True)
    kept, altered, lost, nowhere = (named(d, d.encode()) for d in ('11', '12', '13', '14'))
    for d in ('origin', 'clone', 'copy/tools/news', 'run'):
        (t / d).mkdir(parents=True)
    git('origin', 'init', '-q', '-b', store.BRANCH)
    (t / 'origin' / kept).write_bytes(b'11')
    (t / 'origin' / altered).write_bytes(b'someone else\'s')
    (t / 'origin' / 'unnamed.mp3').write_bytes(b'x')
    git('origin', 'add', '-A')
    git('origin', 'commit', '-q', '-m', 'the recordings')
    git('origin', 'checkout', '-q', '--orphan', store.SITE)
    git('origin', 'rm', '-rfq', '.')
    (t / 'origin' / 'audio' / 'news').mkdir(parents=True)
    for f, body in ((kept, b'11'), (altered, b'12'), (lost, b'13')):
        (t / 'origin' / 'audio' / 'news' / f).write_bytes(body)
    git('origin', 'add', '-A')
    git('origin', 'commit', '-q', '-m', 'the site')
    git('clone', 'init', '-q')
    git('clone', 'remote', 'add', 'origin', str(t / 'origin'))
    (t / 'copy' / 'tools' / 'news' / 'store.py').write_bytes((ROOT / 'tools' / 'news' / 'store.py').read_bytes())

    def fetched(names, repo):
        env = {k: v for k, v in os.environ.items() if k != 'ND_REPO'} | ({'ND_REPO': str(repo)} if repo else {})
        here = t / 'copy' / 'tools' / 'news'
        r = subprocess.run([sys.executable, '-c', f'import json, store; print(json.dumps(store.get({names!r}, "got")[0]))'], cwd=here, env=env, capture_output=True, text=True)
        got = {p.name: p.read_bytes() for p in (here / 'got').glob('*')} if (here / 'got').exists() else {}
        shutil.rmtree(here / 'got', ignore_errors=True)
        return json.loads(r.stdout.strip().split('\n')[-1]) if r.returncode == 0 else r.stderr, got, r.stdout
    miss, got, out = fetched([kept, altered, lost, nowhere, 'unnamed.mp3'], t / 'clone')
    check(miss == sorted([nowhere, 'unnamed.mp3']), f'only the newscast in neither place, and one whose name gives no hash, are missing: {miss}')
    check(got == {kept: b'11', altered: b'12', lost: b'13'}, f"each newscast fetched is the one its name was given for: {got}")
    check(f"{altered} on the {store.BRANCH} branch isn't the recording" in out and f"2 from the site's own copy, which the {store.BRANCH} branch hasn't" in out, f'what the branch lost or changed is said: {out}')
    miss, got, _ = fetched([kept], None)
    check(miss == [kept] and not got, f'a scratch copy with no clone to ask has no newscast: {miss}')

    # Housekeeping (audit A15): a take of the 14th's recorded and approved again leaves the week drafted before naming the
    # one it replaced, which stays until that week is over; and a day lost everywhere can be recorded again
    old, new = named('14', b'the first take'), named('14', b'the second')
    (t / 'snapshots').mkdir()
    (t / 'snapshots' / '2027-01-11.json').write_text(json.dumps({'from': '2027-01-11', 'catalog': {'news': {'d': {'2027-01-14': {'src': '1999-01-14', 'p': {'nnd-top': f'{old}|50|60'}}}}}}))
    (t / 'news.json').write_text(json.dumps({'d': {'2027-01-14': {'src': '1999-01-14', 'p': {'nnd-top': f'{new}|50|60'}}}}))
    (t / 'run' / 'manifest.json').write_text(json.dumps({'made': {'model': 'k'}, 'days': {'2027-01-20': {'src': '1999-01-20', 'pieces': {}}}}))
    for today, want in ((datetime.date(2027, 1, 17), [old, new]), (datetime.date(2027, 1, 18), [new])):
        st = t / f'store-{today}'
        st.mkdir()
        (st / old).write_bytes(b'the first take')
        (st / new).write_bytes(b'the second')
        (st / 'manifest.json').write_text(json.dumps({'days': {'2027-01-14': {'src': '1999-01-14', 'pieces': {'nnd-top': {'file': new}}}}}))
        store.add(str(t / 'run'), str(st), today=today, catalog=str(t / 'news.json'), snapshots=str(t / 'snapshots'))
        check(sorted(p.name for p in st.glob('*.mp3')) == sorted(want), f'{today}: the store keeps {len(want)}, the replaced take while the week that names it is not over: {[p.name for p in st.glob("*.mp3")]}')
    store.REPO, real = str(t / 'clone'), store.REPO
    try:
        for f, day, there in ((lost, '2027-01-13', True), (nowhere, '2027-01-14', False)):
            st = t / f'lost-{day}'
            st.mkdir()
            (t / 'news.json').write_text(json.dumps({'d': {day: {'src': '1999', 'p': {'nnd-top': f'{f}|50|60'}}}}))
            for again in (False, True):
                (t / 'run' / 'manifest.json').write_text(json.dumps({'days': {day if again else '2027-01-20': {'src': '1999', 'pieces': {}}}}))
                try:
                    store.add(str(t / 'run'), str(st), today=datetime.date(2027, 1, 12), catalog=str(t / 'news.json'), snapshots=str(t / 'none'))
                    stopped = False
                except SystemExit:
                    stopped = True
                check(stopped == (not there and not again) and (st / f).exists() == there, f"a recording the branch lost, {'on the site' if there else 'nowhere'}, {'its day recorded again' if again else 'another day recorded'}: {'stopped' if stopped else 'went on'}")
    finally:
        store.REPO = real

# What a pull request's run records: a day whose copy the store hasn't recorded as it stands, none it has, and in it
# only the pieces that changed
with tempfile.TemporaryDirectory() as t:
    rec = {'days': {SAMPLE: {'src': c['src'], 'made': {'model': 'k'}, 'pieces': {}}}}
    for k, p in c['p'].items():
        f = f'{SAMPLE}-{k}-0123456789.mp3'
        rec['days'][SAMPLE]['pieces'][k] = {'file': f, 'copy': p['hash'], 'text': p['text'], 'sources': p['sources'], 'voice': [0.05, 40.12],
                                            'speed': 1.0, 'most': 1, 'took': 1, 'over': 3}
        pathlib.Path(t, f).write_bytes(k.encode())
    pathlib.Path(t, 'manifest.json').write_text(json.dumps(rec))
    check(store.todo(t, [SAMPLE, '2026-12-14']) == [], 'todo: a day recorded as its copy stands, and a day with no copy, record nothing')
    check(set(store.recorded(t, SAMPLE, c)) == set(newscopy.PIECES), 'recorded: every piece of a day recorded as its copy stands')
    # Every piece kept: the recorder copies them as they are, with the time each takes worked out again, and loads no voice
    out = pathlib.Path(t, 'out')
    r = subprocess.run([sys.executable, str(ROOT / 'tools/news/record.py'), str(out), '--days', SAMPLE, '--keep', t], capture_output=True, text=True)
    got = json.loads((out / 'manifest.json').read_text()) if r.returncode == 0 else {}
    kept = got.get('days', {}).get(SAMPLE, {}).get('pieces', {})
    check(r.returncode == 0 and set(kept) == set(newscopy.PIECES) and all((out / e['file']).read_bytes() == k.encode() for k, e in kept.items()),
          f'record --keep: every piece kept as it is: {r.stderr[-300:]}')
    check(kept and all(e['took'] == newscopy.took(k, 40.12, have) and e['most'] == newscopy.budget(k, have) and 'over' not in e for k, e in kept.items()),
          f"record --keep: a kept piece's time worked out again: {[(k, e.get('took'), e.get('over')) for k, e in kept.items()]}")
    check('kokoro' not in r.stderr.lower() and got.get('made') is None, 'record --keep: no voice loaded when nothing is recorded')
    store.add(str(out), t, today=datetime.date(2026, 12, 20), catalog=os.path.join(t, 'none.json'), snapshots=os.path.join(t, 'none'))
    check(json.loads(pathlib.Path(t, 'manifest.json').read_text())['days'][SAMPLE]['made'] == {'model': 'k'}, 'the store: a day kept whole keeps the model it was made with')
    rec['days'][SAMPLE]['pieces']['wempnews-wx']['copy'] = 'changed'
    pathlib.Path(t, 'manifest.json').write_text(json.dumps(rec))
    check(store.todo(t, [SAMPLE]) == [SAMPLE], 'todo: a day whose copy changed is recorded again')
    check(set(newscopy.PIECES) - set(store.recorded(t, SAMPLE, c)) == {'wempnews-wx'}, 'recorded: the piece whose copy changed is the one recorded again')
    rec['days'][SAMPLE]['pieces']['wempnews-wx']['copy'] = c['p']['wempnews-wx']['hash']
    rec['days'][SAMPLE]['pieces']['nnd-old'] = rec['days'][SAMPLE]['pieces']['nnd-top']
    pathlib.Path(t, 'manifest.json').write_text(json.dumps(rec))
    check(store.todo(t, [SAMPLE]) == [SAMPLE], 'todo: a day with a piece recorded that its copy no longer has is written again without it')
    del rec['days'][SAMPLE]['pieces']['nnd-old']
    rec['days'][SAMPLE]['src'] = '1998-12-14'
    pathlib.Path(t, 'manifest.json').write_text(json.dumps(rec))
    check(store.todo(t, [SAMPLE]) == [SAMPLE], "todo: a day whose date line changed is written again (its pieces kept)")
    pathlib.Path(t, f'{SAMPLE}-nnd-top-0123456789.mp3').unlink()
    check('nnd-top' not in store.recorded(t, SAMPLE, c), "recorded: a piece whose file the store hasn't isn't kept")
    check(store.todo(os.path.join(t, 'none'), [SAMPLE]) == [SAMPLE], 'todo: a day the store has never had')

# 4. Approval
with tempfile.TemporaryDirectory() as t:
    cat = os.path.join(t, 'news.json')
    rec = {'src': c['src'], 'pieces': {k: {'file': f'{SAMPLE}-{k}-0123456789.mp3', 'copy': p['hash'], 'voice': [0.05, 40.12], 'took': 49.6}
                                       for k, p in c['p'].items()}}
    check(not approve.approve([SAMPLE], {'days': {SAMPLE: rec}}, '2026-12-20', cat), 'approval: a day recorded from its copy')
    got = json.load(open(cat, encoding='utf-8'))
    e = got['d'][SAMPLE]
    check(e['src'] == '1998-12-15' and e['approved'] == '2026-12-20' and e['p']['nnd-top'] == f'{SAMPLE}-nnd-top-0123456789.mp3|40.12|{newscopy.took("nnd-top", 40.12, have)}',
          f'approval: the entry, its time worked out as the takes now stand: {e}')
    check(open(cat, encoding='utf-8').read().endswith('}\n') and 'note' in got, 'approval: catalog/news.json, its note, a newline at the end')
    for change, want in [(lambda r: r['pieces']['wempnews-wx'].update(copy='other'), 'recorded from other copy'),
                         (lambda r: r['pieces']['nnd-bottom'].update(over=2.4), '2.4 s too long'),
                         (lambda r: r['pieces'].pop('nnd-top'), 'nnd-top: not recorded'),
                         (lambda r: r['pieces'].update({'nnd-old': r['pieces']['nnd-top']}), 'nnd-old: recorded, but')]:
        r2 = json.loads(json.dumps(rec))
        change(r2)
        before = open(cat, encoding='utf-8').read()
        got = approve.approve([SAMPLE], {'days': {SAMPLE: r2}}, '2026-12-21', cat)
        check(any(want in x for x in got) and open(cat, encoding='utf-8').read() == before, f'approval refused, "{want}": {got}')
    check(any('not recorded' in x for x in approve.approve([SAMPLE], {'days': {}}, '2026-12-21', cat)), 'approval: a day not recorded')

# 5. How names are said
common, bad = newscopy.shared()
check(not bad and {'Giuliani', 'LoBiondo'} <= set(common), f'news/pron.txt: {bad}, {sorted(common)}')
for k, p in c['p'].items():
    names = {'wempnews-top': {'Giuliani', 'LoBiondo'}, 'wempnews-bottom': {'Giuliani', 'LoBiondo'}, 'kotwnews-wx': {'Ottumwa'}}.get(k, set())
    check(set(p['pron']) == names, f"the sample's {k}: said with {sorted(p['pron'])}, not {sorted(names)}")
# A piece with no name to say keeps the hash it had before news/pron.txt (its recording stays as Matt heard it)
check(c['p']['nnd-top']['hash'] == hashlib.sha256(json.dumps([c['p']['nnd-top']['text'], []]).encode()).hexdigest()[:12] == '088f555b89d2',
      "the sample's nnd-top: the hash it was recorded with")
check(newscopy.applies('Giuliani', "Mayor Giuliani's office") and not newscopy.applies('Giuliani', 'the Giulianis') and newscopy.applies('Los Angeles', 'in Los Angeles.'),
      'a name is found as the voice finds it: a possessive, not inside a longer word, words together')
check(newscopy.voices()['wempnews'].get('Los Angeles'), "the scripts' pronunciations for every station are the anchors' too")
with tempfile.TemporaryDirectory() as t:
    copy_dir, real = pathlib.Path(t), (newscopy.COPY, newscopy.SHARED)
    newscopy.COPY, newscopy.SHARED = str(copy_dir), str(copy_dir / 'pron.txt')
    try:
        day = '2027-01-11'
        text = ok.replace('## nnd-top\n\nA story.', '## nnd-top\n\nMr. Arafat spoke at Erez.')
        (copy_dir / f'{day}.md').write_text(text, encoding='utf-8')
        h0 = newscopy.read(day)[0]['p']
        (copy_dir / 'pron.txt').write_text('# names\npron: Erez /ˈɛɹɛz/\npron: Arafat /ˈæɹəfæt/\n', encoding='utf-8')
        h1, b1 = newscopy.read(day)
        check(not b1 and h1['p']['nnd-top']['pron'] == {'Erez': {'a': 'ˈɛɹɛz', 'b': 'ˈɛɹɛz'}, 'Arafat': {'a': 'ˈæɹəfæt', 'b': 'ˈæɹəfæt'}}, f"news/pron.txt: a day's names said its way: {h1['p']['nnd-top']['pron']}")
        check(h1['p']['nnd-top']['hash'] != h0['nnd-top']['hash'] and all(h1['p'][k]['hash'] == h0[k]['hash'] for k in newscopy.PIECES if k != 'nnd-top'),
              'news/pron.txt: a piece is recorded again when a name in it is said differently, and only that piece')
        (copy_dir / f'{day}.md').write_text(text.replace('# Monday 11 January 1999\n', '# Monday 11 January 1999\npron: Erez /ɛɹˈɛz/\n'), encoding='utf-8')
        h2 = newscopy.read(day)[0]['p']['nnd-top']
        check(h2['pron']['Erez']['a'] == 'ɛɹˈɛz' and h2['pron']['Arafat']['a'] == 'ˈæɹəfæt' and h2['hash'] != h1['p']['nnd-top']['hash'], "a day's own pronunciation wins over news/pron.txt's")
        (copy_dir / 'pron.txt').write_text('pron: Erez\n', encoding='utf-8')
        check(any('news/pron.txt line 1' in x for x in newscopy.read(day)[1]), 'news/pron.txt: a line that isn\'t a pronunciation is a problem')
    finally:
        newscopy.COPY, newscopy.SHARED = real

# The recordings aren't committed: the build fetches them (tools/build.py news_audio)
check('audio/news/' in (ROOT / '.gitignore').read_text().split('\n'), '.gitignore: audio/news/, the recordings the build fetches')

print(f'{fail} failures' if fail else 'news: the copy, its time, the store, approval and how names are said check out')
sys.exit(1 if fail else 0)
