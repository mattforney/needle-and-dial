#!/usr/bin/env python3
"""Builds the pages Matt reviews before a station's voice, takes or jingles go on the air (audit M1, 3 Dec 2026).

Each page is one HTML file with its data inline and its MP3s beside it, in OUT_DIR, which can be published as an
artifact or opened from a local server. Nothing it writes belongs in the repository. See tools/review/README.md.

  python3 tools/review/build.py audition RENDER_DIR OUT_DIR --station numbers     a voice audition (voices.yml)
  python3 tools/review/build.py takes RECORDING_DIR OUT_DIR --station numbers     takes to approve (voice-package.yml)
  python3 tools/review/build.py beds RUN_DIR OUT_DIR --preset jukebox             jingle beds (beds.yml)
  python3 tools/review/build.py jingles OUT_DIR --preset jukebox                  jingle takes, from audio/jingles

--station and --preset name the wording in tools/review/presets.json; a new station's page takes its wording from a
file of the same shape instead (--copy FILE.json).
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PRESETS = json.loads((HERE / 'presets.json').read_text(encoding='utf-8'))

# Kokoro's grades as its VOICES.md gives them (read 28 Nov 2026). The render parses them from the same file; its
# af_heart row is laid out unlike the others and came back blank, so this list fills gaps and checks the rest.
GRADES = dict(x.split(':') for x in '''af_heart:A af_alloy:C af_aoede:C+ af_bella:A- af_jessica:D af_kore:C+ af_nicole:B-
af_nova:C af_river:D af_sarah:C+ af_sky:C- am_adam:F+ am_echo:D am_eric:D am_fenrir:C+ am_liam:D am_michael:C+ am_onyx:D
am_puck:C+ am_santa:D- bf_alice:D bf_emma:B- bf_isabella:C bf_lily:D bm_daniel:D bm_fable:C bm_george:C bm_lewis:D+'''.split())


def inline(x):
    """Data for a page's script: JSON with every '<' escaped, so no text in it can end the script early, or keep its
    end from ending it (audit S5, as tools/build.py writes the radio's page)."""
    return json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def fill(template, words):
    """The template with each __NAME__ replaced by words[name], every placeholder filled but the data's (__DATA__)."""
    page = (HERE / 'templates' / template).read_text(encoding='utf-8')
    for k, v in words.items():
        page = page.replace(f'__{k.upper()}__', v)
    left = sorted(set(re.findall(r'__[A-Z_]+__', page)) - {'__DATA__'})
    if left:
        sys.exit(f'{template}: no wording for {", ".join(left)}')
    return page


def wording(kind, name, copy):
    if copy:
        return json.loads(pathlib.Path(copy).read_text(encoding='utf-8'))
    if not name:
        sys.exit(f'{kind}: name the wording ({", ".join(k for k in PRESETS[kind])}), or give a new one with --copy FILE.json')
    if name not in PRESETS[kind]:
        sys.exit(f'no {kind} wording for {name!r} in tools/review/presets.json ({", ".join(PRESETS[kind])}): give a new one with --copy FILE.json')
    return dict(PRESETS[kind][name])


def fresh(out):
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    return out


def audition(a):
    """Every voice reading the station's draft lines, from a render of voices.yml (the voice-audition branch)."""
    src, w = pathlib.Path(a.src), wording('audition', a.station, a.copy)
    m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    for v in m['voices']:
        g = GRADES.get(v['id'], '')
        if v.get('grade') and g and v['grade'] != g:
            print(f"grade differs for {v['id']}: render {v['grade']}, Kokoro's list {g}")
        v['grade'] = v.get('grade') or g
        v.pop('traits', None)
    out = fresh(a.out)
    for v in m['voices']:
        shutil.copy2(src / v['file'], out / v['file'])
    page = fill(w.pop('template', 'audition.html'), w)
    assert page.count('/*MANIFEST*/null') == 1
    (out / 'index.html').write_text(page.replace('/*MANIFEST*/null', inline(m)), encoding='utf-8')
    size = sum(f.stat().st_size for f in out.iterdir())
    print(f"{len(m['voices'])} voices, {len(m['lines'])} lines, {size / 1e6:.1f} MB in {out}")


def takes(a):
    """One station's takes to approve, from a recording of voice-package.yml (the voice-package branch)."""
    src, w = pathlib.Path(a.src), wording('takes', a.station, a.copy)
    m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    m['stations'] = [s for s in m['stations'] if s['key'] == a.station] or (m['stations'] if len(m['stations']) == 1 else [])
    if not m['stations']:
        sys.exit(f'no station {a.station!r} in {src}/manifest.json')
    s, out, template = m['stations'][0], fresh(a.out), w.pop('template', 'takes.html')
    if template == 'takes-mission.html':  # Mission Control's page reads the recording's manifest, its MP3s in its folder
        for c in s['clips']:
            (out / c['file']).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / c['file'], out / c['file'])
        page = fill(template, w)
        (out / 'index.html').write_text(page.replace('/*MANIFEST*/null', inline(m)), encoding='utf-8')
    else:
        for c in s['clips']:
            shutil.copy2(src / c['file'], out / os.path.basename(c['file']))
        data = {'voice': s['voice'], 'clips': [{'id': c['id'], 'kind': c['kind'], 'year': c.get('year'), 'text': c['text'],
                                                'file': os.path.basename(c['file']), 'end': c['seconds']} for c in s['clips']]}
        page = fill(template, w)
        assert page.count('/*TAKES*/null') == 1
        (out / 'index.html').write_text(page.replace('/*TAKES*/null', inline(data)), encoding='utf-8')
    print(len(s['clips']), 'takes in', out)


def beds(a):
    """Records under each station's first legal ID, from a run of tools/jingles/beds.py render (the bed-audition branch)."""
    run, w = pathlib.Path(a.src), wording('beds', a.preset, a.copy)
    man = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
    out, order, st = fresh(a.out), w.pop('stations'), []
    for s in man['stations']:
        if s['key'] not in order:
            continue
        bs = []
        for b in s['beds']:
            ways = []
            for x in b['ways']:
                for k in ('file', 'bed'):
                    dst = out / x[k]
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(run / x[k], dst)
                ways.append({'kind': x['kind'], 'len': x['seconds'], 'file': x['file'], 'bed': x['bed']})
            bs.append({'id': b['id'], 'title': b['title'], 'by': b['creator'] + (f", {b['year']}" if b.get('year') else ''), 'label': b['label'],
                       'rights': b['rights'], 'url': 'https://archive.org/details/' + b['identifier'], 'ways': ways})
        st.append({'key': s['key'], 'call': s['call'], 'name': s['name'], 'voice': s['voice'], 'legal': s['legal']['text'], 'beds': bs})
    st.sort(key=lambda x: order.index(x['key']))
    page = fill('beds.html', w)
    (out / 'index.html').write_text(page.replace('__DATA__', inline(st)), encoding='utf-8')
    print('wrote', sum(len(s['beds']) for s in st), 'beds for', len(st), 'stations in', out)


def jingles(a):
    """Each station's jingle takes over its bed, from audio/jingles, take 1 to compare."""
    w = wording('jingles', a.preset, a.copy)
    keys = w.pop('stations')
    man = json.loads((ROOT / 'audio/jingles/manifest.json').read_text(encoding='utf-8'))
    ann = {s['key']: s for s in json.loads((ROOT / 'audio/announcements/manifest.json').read_text(encoding='utf-8'))['stations']}
    table = {s['key']: s for s in json.loads((ROOT / 'src/stations.json').read_text(encoding='utf-8'))['stations']}
    music = lambda k: k in table and table[k].get('type') == 'music'
    out, st = fresh(a.out), []
    for s in sorted((x for x in man['stations'] if x['key'] in keys), key=lambda x: keys.index(x['key'])):
        an, b, ts = ann[s['key']], s['bed'], []
        for c in s['clips']:
            dst = out / c['file']
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'audio/jingles' / c['file'], dst)
            ts.append({'id': c['id'], 'n': int(c['id'].split('-')[1]), 'text': c['text'], 'file': c['file'], 'len': c['seconds'], 'voice': c['voice'], 'kept': c['approved']})
        st.append({'key': s['key'], 'call': s['call'], 'name': s['name'], 'dial': an['f'], 'voice': an['voice'], 'music': music(s['key']),
                   'voice_only': [v['legal'] for v in s.get('voice_only', [])],
                   'bed': {'title': b['title'], 'by': b['creator'], 'year': b.get('year'), 'rights': b['rights'], 'url': 'https://archive.org/details/' + b['identifier']},
                   'takes': ts})
    page = fill('jingles.html', w)
    assert page.count('__DATA__') == 1
    (out / 'index.html').write_text(page.replace('__DATA__', inline(st)), encoding='utf-8')
    print('wrote', out / 'index.html', sum(len(s['takes']) for s in st), 'takes')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split('\n\n', 1)[1])
    sub = ap.add_subparsers(dest='kind', required=True)
    for kind, fn, src in [('audition', audition, 'RENDER_DIR'), ('takes', takes, 'RECORDING_DIR'), ('beds', beds, 'RUN_DIR'), ('jingles', jingles, None)]:
        p = sub.add_parser(kind)
        if src:
            p.add_argument('src', metavar=src)
        p.add_argument('out', metavar='OUT_DIR')
        p.add_argument('--station' if kind in ('audition', 'takes') else '--preset', dest='station' if kind in ('audition', 'takes') else 'preset',
                       help="the wording in presets.json: a station's key, or a batch's name")
        p.add_argument('--copy', help="a new page's wording, a JSON file shaped like its entry in presets.json")
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)
