#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""What a coming week of KOTW's needs measured before it's laid out, as research/wemp/week_plan.py finds for WEMP's.

  python3 research/kotw/unmeasured.py MONDAY WEEK.json [--output F] [--levels LIST]

writes the recordings KOTW's week would play (tools/kotw_week.py's draft, after any week before it that the catalog
hasn't yet) to WEEK.json, puts those nobody has measured at the end of clocks_sample.json, a station's together in groups
a job takes at once, and prints (or appends to F, as GitHub's step output) the library survey's parts that measure them:
research/kotw/measure.py hears each, for where it breaks and what each second sounds like (kotwclocks_<n>). A recording
measured before what each second sounds like was goes through once more for that. A week already in the catalog, as a
session laid it out, has nothing to measure. --levels adds every recording the week plays to LIST, WEMP's week's or a new
one, for tools/loudness_survey.js measure.
"""
import argparse
import glob
import gzip
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ndlib  # noqa: E402  (KOTW's first week)

GROUPS = os.path.join(ROOT, 'research', 'kotw', 'clocks_sample.json')
CATALOG = os.path.join(ROOT, 'catalog', 'kotw.json')
EACH = 5  # hours of new recordings in a group, at most: one part of the survey


def read(path):
    with (gzip.open if path.endswith('.gz') else open)(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def done():
    """The recordings measured, with what each of their seconds sounds like: {(item, file)}."""
    paths = glob.glob(os.path.join(ROOT, 'research', 'library', 'kotwclocks_*.json.gz'))
    return {(x['i'], x['f']) for p in paths for x in read(p)['files'] if 'like' in x}


def week(monday, sample):
    """The recordings a week would play, in tools/kotw_week.py's groups, written to the sample named: the weeks before it
    that the catalog hasn't yet are drafted first, and count as aired."""
    first, had = ndlib.date_week(ndlib.STARTS['kotw']), read(CATALOG)['weeks']
    weeks = [ndlib.week_date(k) for k in range(max([first, *(ndlib.date_week(w) + 1 for w in had)]), ndlib.date_week(monday) + 1)]
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'kotw_week.py'), *weeks, '--sample', sample], check=True, stdout=subprocess.DEVNULL)
    return read(sample)['groups']


def hours(xs):
    return sum(x.get('to', x['d']) - x.get('from', 0) for x in xs) / 3600


def grouped(plays, groups, measured):
    """What's to measure of the groups a week plays: ([(name, recordings), ...] to add to those there are, the numbers of the
    parts that measure them and any measured before their seconds were)."""
    at, new, parts = {(x['i'], x['f']): n for n, g in enumerate(groups, 1) for x in g['files']}, [], set()
    for g in plays:
        for x in g['files']:
            k = (x['i'], x['f'])
            if k not in at:
                if not new or new[-1][0] != g['name'] or hours([*new[-1][1], x]) > EACH:
                    new.append((g['name'], []))
                new[-1][1].append(x)
                at[k] = len(groups) + len(new)
            if k not in measured:
                parts.add(at[k])
    return new, sorted(parts)


def add(new):
    """The new groups at the end of clocks_sample.json, a recording a line, what's there before them as it was."""
    with open(GROUPS, encoding='utf-8') as f:
        was = f.read().rstrip()
    had = json.loads(was)['groups']
    rows = [f'{{"name":{json.dumps(name)},"hours":{round(hours(xs), 1)},"files":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in xs) + '\n]}' for name, xs in new]
    now = was.removesuffix(']}').rstrip() + ',\n' + ',\n'.join(rows) + '\n]}\n'
    got = json.loads(now)['groups']
    assert got[:len(had)] == had and len(got) == len(had) + len(new)
    with open(GROUPS, 'w', encoding='utf-8') as f:
        f.write(now)


def to_measure(monday, sample):
    """A week's recordings to the sample named, what's new among them into clocks_sample.json, and the parts that measure it."""
    new, parts = grouped(week(monday, sample), read(GROUPS)['groups'], done())
    if new:
        add(new)
    return [f'kotwclocks_{n}' for n in parts]


def listed(files, path):
    """The recordings a week plays, each once, added to a list for tools/loudness_survey.js measure."""
    d = read(path) if os.path.exists(path) else {'made': '', 'seed': 0, 'pools': {}, 'files': []}
    rows = [{'pool': 'kotw', 'id': i, 'f': f, 'd': int(secs), 't': t} for (i, f), (secs, t) in files.items()]
    d['pools']['kotw'] = {'files': len(rows), 'items': len({x['id'] for x in rows}), 'sampled': len(rows)}
    d['files'] += rows
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('monday', help='the week, its Monday: YYYY-MM-DD')
    ap.add_argument('sample', help="where to write the week's recordings")
    ap.add_argument('--output', help="GitHub's step output, for the parts (kotw_parts)")
    ap.add_argument('--levels', help="add the week's recordings to this list, for tools/loudness_survey.js measure")
    a = ap.parse_args()
    slots, parts, files = read(CATALOG)['weeks'].get(a.monday), [], {}
    if not ndlib.STARTS.get('kotw') or a.monday < ndlib.STARTS['kotw']:
        print(f"the week of {a.monday} isn't KOTW's yet (src/stations.json, its \"start\"): nothing to measure")
    elif slots is not None:
        print(f'the week of {a.monday} is in the catalog already: nothing to measure')
        for s in slots:
            for p in s['p']:
                file, secs, title = p['e'].split('|')[:3]
                files[p['i'], file] = float(secs), title
    else:
        parts = to_measure(a.monday, a.sample)
        files = {(x['i'], x['f']): (x['d'], x['dt'] or '') for g in read(a.sample)['groups'] for x in g['files']}
        print('to measure:', ' '.join(parts) or 'nothing new')
    if a.levels:
        rows = listed(files, a.levels)
        print(f"levels: {len(rows)} recordings the week plays, {round(sum(x['d'] for x in rows) / 3600)} hours")
    if a.output:
        with open(a.output, 'a', encoding='utf-8') as f:
            f.write('kotw_parts=' + json.dumps(parts) + '\n')


if __name__ == '__main__':
    main()
