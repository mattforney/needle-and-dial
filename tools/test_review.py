#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The review pages build (audit M1, 3 Dec 2026): python3 tools/test_review.py

tools/review/build.py makes every page in presets.json from small stand-in runs (an audition render, a recording,
a bed run, with silent stand-ins for their MP3s) and the jingles from the repository, and each page must come out
whole: every placeholder filled, its data readable, its MP3s beside it. A change to a manifest's shape, a template
or presets.json shows here before anyone needs the page. The news page's pieces are mixed as it's built, so it takes
ffmpeg and numpy: a pull request's run on GitHub fails without ffmpeg (audit T16: CI had none, and passed the page by).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / 'tools' / 'review' / 'build.py'
PRESETS = json.loads((ROOT / 'tools' / 'review' / 'presets.json').read_text(encoding='utf-8'))
fails = []


NODE = shutil.which('node')  # to read each page's scripts; CI has it


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL ' + what)


def run(*args):
    r = subprocess.run([sys.executable, str(BUILD), *map(str, args)], capture_output=True, text=True)
    check(r.returncode == 0, f'build.py {" ".join(map(str, args[:1]))} {" ".join(map(str, args[-2:]))}: {(r.stderr or r.stdout).strip()[-300:]}')
    return r.returncode == 0


def whole(out, what, data_pattern):
    page = (out / 'index.html').read_text(encoding='utf-8') if (out / 'index.html').exists() else ''
    check(page, f'{what}: no page')
    left = set(re.findall(r'__[A-Z_]+__', page)) | ({'/*MANIFEST*/null'} if '/*MANIFEST*/null' in page else set()) | ({'/*TAKES*/null'} if '/*TAKES*/null' in page else set())
    check(not left, f'{what}: placeholders left: {sorted(left)}')
    # each of its scripts reads as JavaScript: the wording put into them can't break one ("840's" did, 11 Dec 2026)
    for i, js in enumerate(re.findall(r'<script(?![^>]*\b(?:src=|type="application/json"))[^>]*>(.*?)</script>', page, re.S)):
        if NODE:
            f = out / f'.script-{i}.mjs'
            f.write_text(js, encoding='utf-8')
            r = subprocess.run([NODE, '--check', str(f)], capture_output=True, text=True)
            why = next((ln for ln in (r.stderr or '').splitlines() if 'Error' in ln), (r.stderr or '').strip()[:200])
            check(r.returncode == 0, f'{what}: script {i + 1} does not read: {why}')
            f.unlink()
    m = re.search(data_pattern, page, re.S)
    check(m and '<' not in m.group(1), f'{what}: a raw < in its data (audit S5)')
    try:
        json.loads(m.group(1))
    except Exception as e:
        check(False, f'{what}: its data does not read: {e}')
    return page


def mp3(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'ID3')


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    # an audition render: two voices, two lines
    va = tmp / 'va'
    for v in ('af_bella', 'bf_isabella'):
        mp3(va / f'{v}.mp3')
    (va / 'manifest.json').write_text(json.dumps({
        'voices': [{'id': 'af_bella', 'file': 'af_bella.mp3', 'grade': '', 'traits': ['x'], 'clips': []},
                   {'id': 'bf_isabella', 'file': 'bf_isabella.mp3', 'grade': 'C', 'clips': []}],
        'lines': [{'id': 'legal-1', 'kind': 'legal', 'text': 'Sixty-nine twenty-five.'}, {'id': 'sweeper-1', 'kind': 'sweeper', 'text': 'Pirate radio.'}],
        'stations': [{'key': 'numbers', 'call': '6925', 'f': '6925'}]}), encoding='utf-8')
    for st in PRESETS['audition']:
        if st == 'note':
            continue
        out = tmp / f'aud-{st}'
        if run('audition', va, out, '--station', st):
            whole(out, f'audition {st}', r'const M = (.*?);\n')
            check((out / 'af_bella.mp3').exists(), f'audition {st}: the MP3s are not beside the page')
    # a recording: one station's takes, a year line among them
    vp = tmp / 'vp'
    clips = [{'kind': 'legal', 'id': 'legal-1', 'text': 'Sixty-nine twenty-five.', 'file': 'X/legal-1.mp3', 'seconds': 4.2, 'voice': [0.3, 3.4]},
             {'kind': 'sweeper', 'id': 'sweeper-1', 'text': 'Pirate radio.', 'file': 'X/sweeper-1.mp3', 'seconds': 3.1, 'voice': [0.3, 2.9]},
             {'kind': 'sweeper', 'id': 'year-1910', 'year': '1910', 'text': 'Records from 1910.', 'file': 'X/year-1910.mp3', 'seconds': 3.0, 'voice': [0.3, 2.8]}]
    for st in PRESETS['takes']:
        if st == 'note':
            continue
        sc = [dict(c, file=c['file'].replace('X/', st + '/')) for c in clips]
        for c in sc:
            mp3(vp / c['file'])
        (vp / 'manifest.json').write_text(json.dumps({'stations': [{'key': st, 'call': 'TEST', 'name': 'Test', 'voice': 'bf_isabella', 'clips': sc}]}), encoding='utf-8')
        out = tmp / f'takes-{st}'
        if run('takes', vp, out, '--station', st):
            whole(out, f'takes {st}', r'const (?:M|D) = (.*?);\n')
    # a recording with promos: a timed line's four zones, an opener, a frame and a name
    vq = tmp / 'vq'
    pc = [{'kind': 'promo', 'id': f'promo-tonight-{z}', 'promo': 'tonight', 'zone': z, 'text': f'Tonight {z}. Test, one.', 'file': f'whodunit/promo-tonight-{z}.mp3', 'seconds': 6.0, 'voice': [0.3, 5.6]} for z in ('et', 'ct', 'mt', 'pt')]
    pc += [{'kind': 'opener', 'id': 'opener', 'text': 'Starting January fourth.', 'file': 'whodunit/opener.mp3', 'seconds': 2.0, 'voice': [0.3, 1.7]},
           {'kind': 'promo', 'id': 'promo-shows', 'promo': 'shows', 'text': 'The </script> shows. Test, one.', 'file': 'whodunit/promo-shows.mp3', 'seconds': 5.0, 'voice': [0.3, 4.6]},
           {'kind': 'promo', 'id': 'promo-saturday-et', 'promo': 'saturday', 'zone': 'et', 'text': 'Test, one. Saturday at one Eastern:', 'file': 'whodunit/promo-saturday-et.mp3', 'seconds': 3.0, 'voice': [0.3, 2.6]},
           {'kind': 'name', 'id': 'name-dragnet', 'name': 'dragnet', 'text': 'Three hours of Dragnet.', 'file': 'whodunit/name-dragnet.mp3', 'seconds': 2.0, 'voice': [0.3, 1.6]},
           {'kind': 'legal', 'id': 'legal-1', 'text': 'Test, one.', 'file': 'whodunit/legal-1.mp3', 'seconds': 3.0, 'voice': [0.3, 2.6]}]
    # and a station with no promos but its please-stand-by, for the batch of those (the standby preset)
    sb = [{'kind': 'legal', 'id': 'legal-1', 'text': 'KFRF Los Angeles. Free Form, one.', 'file': 'freeform/legal-1.mp3', 'seconds': 3.0, 'voice': [0.3, 2.6]},
          {'kind': 'trouble', 'id': 'trouble', 'text': "Free Form, one. We're experiencing technical difficulties. Please stand by.", 'file': 'freeform/trouble.mp3', 'seconds': 5.0, 'voice': [0.3, 4.7]}]
    for c in pc + sb:
        mp3(vq / c['file'])
    (vq / 'manifest.json').write_text(json.dumps({'stations': [{'key': 'whodunit', 'call': 'WHOX', 'name': 'Whodunit', 'voice': 'am_adam', 'clips': pc},
                                                              {'key': 'freeform', 'call': 'KFRF', 'name': 'Free Form', 'voice': 'af_bella', 'clips': sb}]}), encoding='utf-8')
    for p in PRESETS['promos']:
        if p == 'note':
            continue
        out = tmp / f'promos-{p}'
        if PRESETS['promos'][p].get('kinds') and 'promo' not in PRESETS['promos'][p]['kinds']:
            if run('promos', vq, out, '--preset', p):
                d = json.loads(re.search(r'const D = (.*?);\n', whole(out, f'promos {p}', r'const D = (.*?);\n'), re.S).group(1))
                got = [(s['key'], [(g['key'], g['label'], [t['id'] for t in g['takes']]) for g in s['groups']]) for s in d['stations']]
                kinds = PRESETS['promos'][p]['kinds']
                want = [(k, [(g, lab, ids) for g, lab, ids in groups if g in kinds]) for k, groups in (
                    ('whodunit', [('legal', 'Legal IDs', ['legal-1'])]),
                    ('freeform', [('legal', 'Legal IDs', ['legal-1']), ('trouble', 'Please stand by', ['trouble'])]))]
                want = [(k, gs) for k, gs in want if gs]
                check(got == want, f'promos {p}: only the kinds it names: {got}')
                check((out / 'freeform' / 'trouble.mp3').exists() == ('trouble' in kinds) and (out / 'freeform' / 'legal-1.mp3').exists() == ('legal' in kinds),
                      f'promos {p}: the MP3s beside the page')
            continue
        if run('promos', vq, out, '--preset', p):
            page = whole(out, f'promos {p}', r'const D = (.*?);\n')
            d = json.loads(re.search(r'const D = (.*?);\n', page, re.S).group(1))
            check([s['key'] for s in d['stations']] == ['whodunit'], f'promos {p}: a station with no promos on the page')
            g = {x['key']: x for x in d['stations'][0]['groups']}
            check(list(g) == ['tonight', 'opener', 'shows', 'saturday', 'name'] and len(g['tonight']['takes']) == 4, f'promos {p}: the lines and their zones: {list(g)}')
            check(g['saturday']['note'] == 'With its longest name after it: up to 4.6 s' and g['opener']['note'] == 'Before its longest line: up to 6.6 s', f'promos {p}: the joined lengths: {g["saturday"]["note"]!r}, {g["opener"]["note"]!r}')
            check((out / 'whodunit' / 'name-dragnet.mp3').exists() and not (out / 'whodunit' / 'legal-1.mp3').exists(), f'promos {p}: the MP3s beside the page')
    # a bed run: every preset's stations, one bed each
    ba = tmp / 'ba'
    stations = []
    for k in sorted({k for p, w in PRESETS['beds'].items() if p != 'note' for k in w['stations']}):
        mp3(ba / k / 'a-legal.mp3')
        mp3(ba / k / 'a-bed.mp3')
        stations.append({'key': k, 'call': k.upper(), 'name': k, 'voice': 'am_adam', 'legal': {'text': 'This is ' + k},
                         'beds': [{'id': 'a', 'title': 'A </script> record', 'creator': 'Someone', 'year': 1914, 'label': 'Victor', 'rights': 'public domain',
                                   'identifier': '78_a', 'ways': [{'kind': 'ending', 'seconds': 9.1, 'file': f'{k}/a-legal.mp3', 'bed': f'{k}/a-bed.mp3'}]}]})
    (ba / 'manifest.json').write_text(json.dumps({'stations': stations}), encoding='utf-8')
    for p in PRESETS['beds']:
        if p == 'note':
            continue
        out = tmp / f'beds-{p}'
        if run('beds', ba, out, '--preset', p):
            page = whole(out, f'beds {p}', r'<script id="data" type="application/json">(.*?)</script>')
            check(page.count('</script>') == page.count('<script'), f'beds {p}: a title ended its script early')
    # the jingles, from the repository
    for p in PRESETS['jingles']:
        if p == 'note':
            continue
        out = tmp / f'jingles-{p}'
        if run('jingles', out, '--preset', p):
            whole(out, f'jingles {p}', r'<script id="data" type="application/json">(.*?)</script>')
    # the newscasts' sounders, from a stand-in run of beds.py sounders: each open labelled with its time, twelve first
    so = tmp / 'so'
    news = []
    for k, ids in (('nnd', ['open']), ('wempnews', ['open-131', 'open-1202', 'open-702'])):
        for i in ids:
            mp3(so / 'sounders' / k / f'{i}.mp3')
        news.append({'key': k, 'call': k.upper(), 'name': k, 'bed': {'identifier': 'File:A.mp3', 'page': 'https://commons.wikimedia.org/wiki/File:A.mp3', 'title': 'A </script> fanfare',
                     'creator': 'A band', 'year': 1995, 'rights': 'public domain', 'way': 'ending' if k == 'nnd' else 'opening'},
                     'clips': [{'id': i, 'text': f'Test, {i}.', 'file': f'{k}/{i}.mp3', 'seconds': 8.5, 'voice': [2.1, 7.2], 'approved': None} for i in ids]})
    (so / 'sounders').mkdir(parents=True, exist_ok=True)
    (so / 'sounders' / 'manifest.json').write_text(json.dumps({'stations': news}), encoding='utf-8')
    for p in PRESETS['sounders']:
        out = tmp / f'sounders-{p}'
        if run('sounders', so, out, '--preset', p):
            m = re.search(r'<script id="data" type="application/json">(.*?)</script>', whole(out, f'sounders {p}', r'<script id="data" type="application/json">(.*?)</script>'), re.S)
            got = [(s['key'], [t['label'] for t in s['takes']]) for s in json.loads(m.group(1))] if m else []
            check(got == [('nnd', ['Open']), ('wempnews', ['12:02', '1:31', '7:02'])], f'sounders {p}: each open by its time, twelve first: {got}')
    # a week's news, from a stand-in of the news-audio branch: the sample day's pieces in the order they air, each
    # between its open and close (it mixes them: ffmpeg, where there is one), on KOTW's page its own two alone
    if shutil.which('ffmpeg'):
        sys.path.insert(0, str(ROOT / 'tools' / 'news'))
        import newscopy
        ns, c = tmp / 'ns', newscopy.read('2026-12-15')[0]
        ns.mkdir()
        rec = {}
        for k, p in c['p'].items():
            f = f'2026-12-15-{k}-0123456789.mp3'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=2', '-ar', '24000', '-ac', '1', str(ns / f)], check=True)
            rec[k] = {'file': f, 'text': p['text'] + ' </script>', 'sources': 'older sources', 'copy': p['hash'], 'voice': [0.05, 2.0], 'took': 12.0, 'speed': 1.0}
        (ns / 'manifest.json').write_text(json.dumps({'days': {'2026-12-15': {'src': '1998-12-15', 'pieces': rec}}}), encoding='utf-8')
        air = ['nnd-top', 'wempnews-top', 'wempnews-wx', 'nnd-bottom', 'wempnews-bottom', 'kotwnews-day', 'kotwnews-wx']
        shows = {'sample': air[:5], 'week': air, 'kotw': air[5:]}
        check(set(shows) == set(PRESETS['news']), f"the news pages: {sorted(PRESETS['news'])}")
        for p in PRESETS['news']:
            out = tmp / f'news-{p}'
            if run('news', ns, out, '--preset', p, '--days', '2026-12-15'):
                m = re.search(r'<script id="data" type="application/json">(.*?)</script>', whole(out, f'news {p}', r'<script id="data" type="application/json">(.*?)</script>'), re.S)
                d = json.loads(m.group(1)) if m else {'days': [{'pieces': []}]}
                got = [x['key'] for x in d['days'][0]['pieces']]
                check(got == shows.get(p), f'news {p}: the pieces in the order they air: {got}')
                check([k for b in d.get('breaks', []) for k in b['keys']] == got, f"news {p}: a break for each, headed: {d.get('breaks')}")
                check(all((out / x['file']).stat().st_size > 1000 for x in d['days'][0]['pieces']), f'news {p}: each piece mixed with its open and close')
                check(all(x['file'] == f"2026-12-15/{x['rec'][11:]}" and x['rec'] == rec[x['key']]['file'] for x in d['days'][0]['pieces']),
                      f"news {p}: each piece's mix named by its recording, so one recorded again is new to the browser and its marks start over")
                check(all(x['sources'] == c['p'][x['key']]['sources'] for x in d['days'][0]['pieces']), f'news {p}: the sources as the copy has them now')
                for k, says in (('wempnews-top', 'seven oh two'), ('kotwnews-day', "I'm Dale Ostrander")):
                    wt = next((x for x in d['days'][0]['pieces'] if x['key'] == k), None)
                    check(wt is None or (wt['sounder'] and says in wt['open'] and wt['len'] > 12), f"news {p}: {k} opens over its sounder, \"{says}\": {(wt or {}).get('open')}")
                for x in (x for x in d['days'][0]['pieces'] if x['key'].endswith('-wx')):
                    check('forecast' in x['open'].lower() and not x['sounder'], f"news {p}: {x['key']} opens as the weather does, not the news: {x['open']}")
        # another town's shows as KOTW introduces them, and the land pirates' tapes as 94.5 does, from a stand-in recording of
        # their lines: every town or pirate, every year and what's said after them heard, a breath apart (it mixes them too),
        # and 94.5's own lines before them. 87.9 was on the air when more came, so only what it hasn't said yet is there
        sys.path.insert(0, str(ROOT / 'tools' / 'voices'))
        import package
        blocks = {b['station']['key']: b['lines'] for b in package.read_scripts()[1]}
        vi = tmp / 'vi'
        vi.mkdir()
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=2', '-ar', '24000', '-ac', '1', str(vi / 'tone.mp3')], check=True)
        said = {'glr', 'kbfr', 'frsc', 'kaos', 'olympia', 'ny', 'archive', *map(str, range(2006, 2020))}
        for key in ('kotw', 'fm945', 'fm879'):
            (vi / 'manifest.json').write_text(json.dumps({'stations': [{'key': key, 'call': key.upper(), 'name': 'A stand-in', 'voice': 'af_river',
                                                                        'clips': [dict(L, file='tone.mp3', seconds=2.0, voice=[0.2, 1.8], take='approved' if L.get('name') in said else 'new') for L in blocks[key]]}]}), encoding='utf-8')
            out = tmp / f'intros-{key}'
            if run('intros', vi, out, '--preset', key):
                d = json.loads(re.search(r'const D = (.*?);\n', whole(out, f'intros {key}', r'const D = (.*?);\n'), re.S).group(1))
                takes = {g['key']: g['takes'] for g in d['stations'][0]['groups']}
                heard = {i for ts in takes.values() for t in ts for i in t['id'].split('+')}
                want = {L['id'] for L in blocks[key] if key == 'fm945' or L['kind'] in ('from', 'aired', 'after')}
                if PRESETS['intros'][key].get('new'):
                    want = {L['id'] for L in blocks[key] if L['kind'] in ('from', 'aired') and L['name'] not in said}
                    check(all(want & set(t['id'].split('+')) for ts in takes.values() for t in ts), f'intros {key}: nothing there that was all said before')
                    heard &= want
                check(heard == want, f'intros {key}: every town, year and line after them is heard: {sorted(heard ^ want)}')
                check(len(takes['town']) == len({t['id'].split('+')[0] for t in takes['town']}), f'intros {key}: a row for each town first')
                check(takes['town'][0]['end'] == 3.6 and all((out / t['file']).stat().st_size > 1000 for ts in takes.values() for t in ts), f"intros {key}: its parts joined, their voices a breath apart: {takes['town'][0]['end']} s")
    else:
        check(os.environ.get('GITHUB_EVENT_NAME') != 'pull_request', "news: no ffmpeg on this runner, so its page goes unchecked (.github/workflows/ci.yml installs it)")
        print(('::warning::' if os.environ.get('GITHUB_ACTIONS') else '') + 'news: no ffmpeg here, so its page is left unbuilt')
    # the stations' weather, from a stand-in of the weather-audio branch: a day's report for every station, each about its own
    # date, with what NOAA recorded on it, and one recorded from older words marked so
    sys.path.insert(0, str(ROOT / 'tools' / 'weather'))
    import reports
    ws, day, keys = tmp / 'ws', '2027-01-11', reports.stations()
    ws.mkdir()
    for k in keys:
        c = reports.read(k)[0]
        (ws / f'wx-{k}-{day}-0123456789.mp3').write_bytes(b'ID3' + k.encode())
        (ws / f'{k}.json').write_text(json.dumps({'days': {day: {'as': c['days'][day]['as'], 'file': f'wx-{k}-{day}-0123456789.mp3', 'text': c['days'][day]['text'] + ' </script>',
                                                                 'copy': 'older' if k == 'rocket' else reports.hash_of(c, day), 'voice': [0.05, 17.4]}}}), encoding='utf-8')
    for p in PRESETS['weather']:
        out = tmp / f'weather-{p}'
        if run('weather', ws, out, '--preset', p, '--days', day):
            m = re.search(r'<script id="data" type="application/json">(.*?)</script>', whole(out, f'weather {p}', r'<script id="data" type="application/json">(.*?)</script>'), re.S)
            d = json.loads(m.group(1)) if m else {'days': [{'reports': []}], 'stations': []}
            got = {x['key']: x for x in d['days'][0]['reports']}
            check(sorted(got) == sorted(keys) == sorted(s['key'] for s in d['stations']), f'weather {p}: a report for every station: {sorted(got)}')
            sound = (out / d['days'][0]['file']).read_bytes() if d['days'][0].get('file') else b''
            check(all(sound[x['at'][0]:sum(x['at'])] == b'ID3' + k.encode() and x['source'].startswith("NOAA's record: high ") for k, x in got.items()) and all((out / s['stamp']).is_file() for s in d['stations']), f'weather {p}: its recordings, figures and stamps')
            check([k for k, x in got.items() if x['stale']] == ['rocket'], f"weather {p}: a report recorded from older words says so, and only that: {[k for k, x in got.items() if x['stale']]}")
            check(got.get('whodunit', {}).get('date') == '11 January 1954' and '5.4 in. of snow' in got['whodunit']['source'], f"weather {p}: each with its own date and figures: {got.get('whodunit')}")
    # the emergency alerts: every one with a time to air, in that order, each part's words with its place in the recording
    import alerts
    for p in PRESETS['alerts']:
        out = tmp / f'alerts-{p}'
        if run('alerts', out, '--preset', p):
            m = re.search(r'<script id="data" type="application/json">(.*?)</script>', whole(out, f'alerts {p}', r'<script id="data" type="application/json">(.*?)</script>'), re.S)
            d = json.loads(m.group(1)) if m else {'alerts': [], 'stations': {}}
            mine = [(alerts.first(k, x), x) for k, x, _ in alerts.every()[0] if k in PRESETS['alerts'][p]['stations']]
            want = [x['id'] for t, x in sorted((m for m in mine if m[0]), key=lambda m: m[0])]
            check([x['id'] for x in d['alerts']] == want and all((out / x['file']).is_file() and (out / d['stations'][x['key']]['stamp']).is_file() for x in d['alerts']), f"alerts {p}: each alert, with its recording and its station's stamp: {[x['id'] for x in d['alerts']]}")
            check(all(q['text'] and 0 <= q['at'][0] < q['at'][1] <= x['len'] + 1 for x in d['alerts'] for q in x['parts']) and all(x['id'].endswith(('-test', '-notice')) != bool(x['link']) for x in d['alerts']), f'alerts {p}: the words, their places and the bulletins')
    # a new station's wording from a file
    copy = tmp / 'copy.json'
    copy.write_text(json.dumps({k: v for k, v in PRESETS['beds']['jukebox'].items()}), encoding='utf-8')
    out = tmp / 'beds-copy'
    if run('beds', ba, out, '--copy', copy):
        whole(out, 'beds from --copy', r'<script id="data" type="application/json">(.*?)</script>')
    r = subprocess.run([sys.executable, str(BUILD), 'beds', str(ba), str(tmp / 'x'), '--preset', 'nonesuch'], capture_output=True, text=True)
    check(r.returncode != 0 and 'no beds wording' in (r.stderr + r.stdout), 'an unknown preset should stop the build, naming the ones there are')

n = sum(len([k for k in v if k != 'note']) for k, v in PRESETS.items() if isinstance(v, dict))
print(f'{len(fails)} FAILURES' if fails else f'ALL REVIEW-PAGE CHECKS PASSED: {n} presets built')
sys.exit(1 if fails else 0)
