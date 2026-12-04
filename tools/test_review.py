#!/usr/bin/env python3
"""The review pages build (audit M1, 3 Dec 2026): python3 tools/test_review.py

tools/review/build.py makes every page in presets.json from small stand-in runs (an audition render, a recording,
a bed run, with silent stand-ins for their MP3s) and the jingles from the repository, and each page must come out
whole: every placeholder filled, its data readable, its MP3s beside it. A change to a manifest's shape, a template
or presets.json shows here before anyone needs the page.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / 'tools' / 'review' / 'build.py'
PRESETS = json.loads((ROOT / 'tools' / 'review' / 'presets.json').read_text(encoding='utf-8'))
fails = []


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
