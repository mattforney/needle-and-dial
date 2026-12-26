#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The list of files a measuring run works through, for .github/workflows/measure.yml (audit M4, 4 Dec 2026).

    python3 tools/measure_list.py LIBRARY

Writes dist/measure-list.json, in the form tools/loudness_survey.js measures from, for one library:
  catalog   every file the stations play, from catalog/ as it stands (Mission Control's tapes among them)
  numbers   6925's whole library (research/numbers/curate.py --list), not only a week's share
  jukebox   the Jukebox's whole library (catalog/jukebox.json), not only a year's records
  gramophone the Gramophone's whole library (catalog/gramophone.json): its rotation and its Sunday hour's sacred records,
            every year's, not only those that play now (6 Dec 2026: its records of 1926 play from 1 January)
  holiday   the Christmas and New Year's programs (research/christmas/details.py --list)
  otr       the old-time radio stations' whole libraries (catalog/), not only a week's crate: every episode of
            their series (5 Dec 2026), to measure ahead of the weeks that play them
  storytime Story Hour's whole library (catalog/storytime.json), not only a week's crate: every story, every reading
            of one until the measuring has chosen (5 Dec 2026), with the voice and floor that choose (vo); and its poems,
            every reading of one the same way (6 Dec)
  more      every copy of the series Matt asked to have, or have more of (research/library/more.json): those on the air
            and those in the uploads named, with the voice and floor that choose one of each episode (vo)
  spots     the commercials and announcements for WEMP's and KOTW's breaks (their catalogs' fl, from research/spots),
            which their weeks carry only once they're drafted
  kotw      the recordings of the weeks being drafted for KOTW (research/kotw/clocks_sample.json, tools/kotw_week.py's
            --sample); a ball game's with its pauses, where the legal ID stops it on the hour

Each library's list was made a different way in each of four copies of the measuring workflow; this is the one place.
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist', 'measure-list.json')
LIBRARIES = ('catalog', 'numbers', 'jukebox', 'gramophone', 'holiday', 'otr', 'storytime', 'more', 'spots', 'kotw')
OTR = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')


def run(*cmd):
    subprocess.run(cmd, cwd=ROOT, check=True)


def write(library):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if library == 'catalog':
        run('python3', 'tools/build.py')
        run('node', 'tools/loudness_survey.js', 'pick', 'all', OUT)
    elif library == 'numbers':
        run('python3', 'research/numbers/curate.py', '--list')
        shutil.copy(os.path.join(ROOT, 'dist', 'numbers-all.json'), OUT)
    elif library == 'holiday':
        run('python3', 'research/christmas/details.py', '--list')
        shutil.copy(os.path.join(ROOT, 'dist', 'holiday-all.json'), OUT)
    elif library == 'jukebox':
        lib = json.load(open(os.path.join(ROOT, 'catalog', 'jukebox.json'), encoding='utf-8'))
        files = [{'pool': 'juke', 'id': p[0], 'f': p[1], 'd': int(p[2]), 't': p[4]} for p in (e.split('|') for e in lib['e'])]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'jukebox', 'seed': 0, 'pools': {'juke': {'files': len(files)}}, 'files': files}, f)
    elif library == 'gramophone':
        lib = json.load(open(os.path.join(ROOT, 'catalog', 'gramophone.json'), encoding='utf-8'))
        pools = (('g78', 'e'), ('g78_sacred', 's'))
        files = [{'pool': pool, 'id': p[0], 'f': p[1], 'd': int(p[2]), 't': p[4]} for pool, key in pools for p in (e.split('|') for e in lib.get(key, []))]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'gramophone', 'seed': 0, 'pools': {k: {'files': sum(1 for x in files if x['pool'] == k)} for k, _ in pools}, 'files': files}, f)
    elif library == 'otr':
        files = []
        for key in OTR:
            lib = json.load(open(os.path.join(ROOT, 'catalog', f'{key}.json'), encoding='utf-8'))
            files += [{'pool': key, 'id': s['i'], 'f': p[0], 'd': int(p[1]), 't': p[2]} for s in lib['s'] for p in (e.split('|') for e in s['e'])]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'otr', 'seed': 0, 'pools': {k: {'files': sum(1 for x in files if x['pool'] == k)} for k in OTR}, 'files': files}, f)
    elif library == 'storytime':
        lib = json.load(open(os.path.join(ROOT, 'catalog', 'storytime.json'), encoding='utf-8'))
        files = [{'pool': 'stories', 'id': s['i'], 'f': p[0], 'd': int(p[1]), 't': p[2], 'vo': 1} for s in lib['s'] for p in (e.split('|') for e in s['e'])]
        files += [{'pool': 'poems', 'id': s['i'], 'f': p[0], 'd': int(p[1]), 't': p[2], 'vo': 1} for s in lib.get('p', []) for p in (e.split('|') for e in s['e'])]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'storytime', 'seed': 0, 'pools': {k: {'files': sum(1 for x in files if x['pool'] == k)} for k in ('stories', 'poems')}, 'files': files}, f)
    elif library == 'more':
        import gzip
        more = {k: v for k, v in json.load(open(os.path.join(ROOT, 'research', 'library', 'more.json'), encoding='utf-8')).items() if k != 'note'}
        found = {}
        for part in ('rocketsf', 'rocketfact'):
            path = os.path.join(ROOT, 'research', 'library', part + '.json.gz')
            if os.path.exists(path):
                found.update(json.load(gzip.open(path, 'rt', encoding='utf-8'))['items'])
        files = []
        for key, series in more.items():
            items = {n: (c['items'] if isinstance(c, dict) else c) for n, c in series.items()}
            lib = json.load(open(os.path.join(ROOT, 'catalog', f'{key}.json'), encoding='utf-8'))
            files += [{'pool': key, 'id': s['i'], 'f': p[0], 'd': int(p[1]), 't': p[2], 'vo': 1} for s in lib['s'] if s['n'] in items for p in (e.split('|') for e in s['e'])]
            seen = {(x['id'], x['f']) for x in files}
            files += [{'pool': key, 'id': i, 'f': e[0], 'd': int(e[1]), 't': e[2], 'vo': 1} for ids in items.values() for i in ids for e in (found.get(i) or {}).get('episodes', [])
                      if (i, e[0]) not in seen and e[1]]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'more', 'seed': 0, 'pools': {k: {'files': sum(1 for x in files if x['pool'] == k)} for k in more}, 'files': files}, f)
    elif library == 'spots':
        files, seen = [], set()  # KOTW shares some of WEMP's announcements: each file once
        for key in ('wemp', 'kotw'):
            lib = json.load(open(os.path.join(ROOT, 'catalog', f'{key}.json'), encoding='utf-8'))
            for g in lib['fl']:
                for f, secs, title, *_ in (e.split('|') for e in g['e']):
                    if (g['i'], f) not in seen:
                        seen.add((g['i'], f))
                        files.append({'pool': f'talkfill_{key}', 'id': g['i'], 'f': f, 'd': int(secs), 't': title})
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'spots', 'seed': 0, 'pools': {k: {'files': sum(1 for x in files if x['pool'] == k)} for k in ('talkfill_wemp', 'talkfill_kotw')}, 'files': files}, f)
    elif library == 'kotw':
        groups = json.load(open(os.path.join(ROOT, 'research', 'kotw', 'clocks_sample.json'), encoding='utf-8'))['groups']
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        from kotw_shows import SHOWS
        # a show taken out of KOTW's since its recordings were listed (WLBK's midday tape, 25 Dec 2026) needs no measuring
        files = [{'pool': 'talk_kotw', 'id': x['i'], 'f': x['f'], 'd': int(x['d']), 't': f"{SHOWS[x['sh']]['n']} {x['dt'] or ''}".strip(), **({'cm': 'spread'} if SHOWS[x['sh']].get('nn') else {})} for g in groups for x in g['files'] if x['sh'] in SHOWS]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'kotw', 'seed': 0, 'pools': {'talk_kotw': {'files': len(files)}}, 'files': files}, f)
    else:
        sys.exit(f'measure_list.py: no library {library!r}; one of {", ".join(LIBRARIES)}')
    n = len(json.load(open(OUT, encoding='utf-8'))['files'])
    print(f'{library}: {n} files in dist/measure-list.json')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    write(sys.argv[1])
