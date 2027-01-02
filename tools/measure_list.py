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
  fm945     all that 94.5 has laid out (catalog/fm945.json), not only its next weeks (pirates, below): the Archive guesses at
            the length of a recording that doesn't give its own, so a year of them is laid out on lengths that were measured
  shoppers  all of 107.9's tapes (research/shoppers/tapes.json) and the announcements between them, for the same reason
  america   87.9's other Americans, all of them (research/pirates/america.json), for the same reason; its short pieces too
  holiday   the Christmas and New Year's programs (research/christmas/details.py --list)
  easter    Easter's programs, records and poems (research/easter/build.py --list)
  otr       the old-time radio stations' whole libraries (catalog/), not only a week's crate: every episode of
            their series (5 Dec 2026), to measure ahead of the weeks that play them
  storytime Story Hour's whole library (catalog/storytime.json), not only a week's crate: every story, every reading
            of one until the measuring has chosen (5 Dec 2026), with the voice and floor that choose (vo); and its poems,
            every reading of one the same way (6 Dec)
  more      every copy of the series the owner asked to have, or have more of (research/library/more.json): those on the air
            and those in the uploads named, with the voice and floor that choose one of each episode (vo)
  spots     the commercials and announcements for WEMP's and KOTW's breaks (their catalogs' fl, from research/spots),
            which their weeks carry only once they're drafted, and the old-time radio stations' (catalog/ads.json's)
  kotw      the recordings of the weeks being drafted for KOTW (research/kotw/clocks_sample.json, tools/kotw_week.py's
            --sample), and those chosen for 840's Easter, WEMP's too (research/easter/kotw_sample.json, wemp_sample.json);
            a ball game's with its pauses, where the legal ID stops it on the hour
  pirates   what 87.9, 558, 94.5, 1562 and 107.9 play from this week to AHEAD weeks from now (catalog/fm879.json, am558.json
            and fm945.json, from research/pirates/build.py, am1562.json, from research/dutch/build.py, and shoppers.json, from
            research/shoppers/build.py), as a week of theirs is more than the Archive check could measure on its Saturday: a
            recording longer than its slot with its pauses, to stop at one; and their short pieces

Each library's list was made a different way in each of four copies of the measuring workflow; this is the one place.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist', 'measure-list.json')
LIBRARIES = ('catalog', 'numbers', 'jukebox', 'gramophone', 'fm945', 'shoppers', 'america', 'holiday', 'easter', 'otr', 'storytime', 'more', 'spots', 'kotw', 'pirates')
OTR = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')
AHEAD = 3  # weeks of the AM and FM pirates' and the shops' tapes to have measured before they come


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
    elif library == 'easter':
        run('python3', 'research/easter/build.py', '--list')
        shutil.copy(os.path.join(ROOT, 'dist', 'easter-all.json'), OUT)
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
        pools = {'talkfill_wemp': 'wemp', 'talkfill_kotw': 'kotw', 'otrads': 'ads'}
        for pool, key in pools.items():
            lib = json.load(open(os.path.join(ROOT, 'catalog', f'{key}.json'), encoding='utf-8'))
            for g in lib['fl']:
                for f, secs, title, *_ in (e.split('|') for e in g['e']):
                    if (g['i'], f) not in seen:
                        seen.add((g['i'], f))
                        files.append({'pool': pool, 'id': g['i'], 'f': f, 'd': int(secs), 't': title})
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'spots', 'seed': 0, 'pools': {k: {'files': sum(1 for x in files if x['pool'] == k)} for k in pools}, 'files': files}, f)
    elif library == 'kotw':
        listed = lambda *path: [x for g in json.load(open(os.path.join(ROOT, 'research', *path), encoding='utf-8'))['groups'] for x in g['files']]  # noqa: E731
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        from kotw_shows import SHOWS
        # a show taken out of KOTW's since its recordings were listed (WLBK's midday tape, 25 Dec 2026) needs no measuring
        files = [{'pool': 'talk_kotw', 'id': x['i'], 'f': x['f'], 'd': int(x['d']), 't': f"{SHOWS[x['sh']]['n']} {x['dt'] or ''}".strip(), **({'cm': 'spread'} if SHOWS[x['sh']].get('nn') else {})}
                 for x in listed('kotw', 'clocks_sample.json') + listed('easter', 'kotw_sample.json') if x['sh'] in SHOWS]
        files += [{'pool': 'talk_wemp', 'id': x['i'], 'f': x['f'], 'd': int(x['d']), 't': f"{x['sh']} {x['dt']}"} for x in listed('easter', 'wemp_sample.json')]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': 'kotw', 'seed': 0, 'pools': {k: {'files': sum(x['pool'] == k for x in files)} for k in ('talk_kotw', 'talk_wemp')}, 'files': files}, f)
    elif library == 'america':
        with open(os.path.join(ROOT, 'research', 'pirates', 'america.json'), encoding='utf-8') as f:
            tapes = {(ident, name): {'pool': 'talk_fm879', 'id': ident, 'f': name, 'd': int(secs), 't': title} for ident, name, secs, _, _, _, title, *_ in json.load(f)['tapes']}
        with open(os.path.join(ROOT, 'research', 'pirates', 'pieces.json'), encoding='utf-8') as f:
            short = [{'pool': 'talkfill_fm879', 'id': g['i'], 'f': e.split('|')[0], 'd': int(e.split('|')[1]), 't': e.split('|')[2]} for g in json.load(f)['fm879'] for e in g['e']]
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': library, 'seed': 0, 'pools': {'talk_fm879': {'files': len(tapes)}, 'talkfill_fm879': {'files': len(short)}}, 'files': [*tapes.values(), *short]}, f)
    elif library == 'shoppers':
        with open(os.path.join(ROOT, 'research', 'shoppers', 'tapes.json'), encoding='utf-8') as f:
            tapes = {(ident, name): {'pool': 'talk_shoppers', 'id': ident, 'f': name, 'd': int(secs), 't': title} for ident, name, secs, store, _, title, *_ in json.load(f)['tapes'] if store != 'kmart-ads'}
        with open(os.path.join(ROOT, 'research', 'shoppers', 'pieces.json'), encoding='utf-8') as f:
            short = {(g['i'], e.split('|')[0]): {'pool': 'talkfill_shoppers', 'id': g['i'], 'f': e.split('|')[0], 'd': int(e.split('|')[1]), 't': e.split('|')[2]} for g in json.load(f) for e in g['e']}
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': library, 'seed': 0, 'pools': {'talk_shoppers': {'files': len(tapes)}, 'talkfill_shoppers': {'files': len(short)}}, 'files': [*tapes.values(), *short.values()]}, f)
    elif library in ('pirates', 'fm945'):
        files, pools, today = {}, [], datetime.datetime.now(datetime.timezone.utc).date()
        near = {(today + datetime.timedelta(days=n)).isoformat() for n in range(-6, 7 * AHEAD + 1)}
        for key in ('fm879', 'am558', 'fm945', 'am1562', 'shoppers'):
            lib = json.load(open(os.path.join(ROOT, 'catalog', f'{key}.json'), encoding='utf-8'))
            if library not in ('pirates', key):
                continue  # one station's whole list, and no other's
            for pool, groups in ((f'talk_{key}', [s['p'] for w, slots in lib['weeks'].items() if w in near or library == key for s in slots]), (f'talkfill_{key}', [[{'i': g['i'], 'e': e} for e in g['e']] for g in lib['fl']])):
                pools.append(pool)
                for x in (x for g in groups for x in g):
                    f, secs, title, *_ = x['e'].split('|')
                    at = files.setdefault((x['i'], f), {'pool': pool, 'id': x['i'], 'f': f, 'd': int(secs), 't': title})
                    if x.get('cut'):
                        at['cm'] = 'spread'
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'made': library, 'seed': 0, 'pools': {k: {'files': sum(1 for x in files.values() if x['pool'] == k)} for k in pools}, 'files': list(files.values())}, f)
    else:
        sys.exit(f'measure_list.py: no library {library!r}; one of {", ".join(LIBRARIES)}')
    n = len(json.load(open(OUT, encoding='utf-8'))['files'])
    print(f'{library}: {n} files in dist/measure-list.json')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    write(sys.argv[1])
