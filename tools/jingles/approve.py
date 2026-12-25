#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Puts heard jingles and sounders on the air: copies a station's from a run of tools/jingles/beds.py (the bed-audition
branch) into audio/jingles or audio/sounders, and lists them in its manifest with the day they were approved. One it had
already is replaced; the station's others stay as they are. With --waiting they go in with no day, as
tools/voices/approve.py's takes do: off the air until they're approved.

  python3 tools/jingles/approve.py RUN_DIR jingles kotw [--date YYYY-MM-DD]
  python3 tools/jingles/approve.py RUN_DIR sounders kotwnews --waiting
"""
import argparse, datetime, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('kind', choices=('jingles', 'sounders'))
    ap.add_argument('station')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--waiting', action='store_true', help='mixed, and not approved yet')
    a = ap.parse_args()
    src, dest = os.path.join(a.run, a.kind), os.path.join(ROOT, 'audio', a.kind)
    made = json.load(open(os.path.join(src, 'manifest.json'), encoding='utf-8'))
    st = next((s for s in made['stations'] if s['key'] == a.station), None)
    if not st:
        sys.exit(f'{a.station}: no {a.kind} in this run')
    man = json.load(open(os.path.join(dest, 'manifest.json'), encoding='utf-8'))
    clips = [dict(c, approved=None if a.waiting else a.date) for c in st['clips']]
    for c in clips:
        os.makedirs(os.path.join(dest, os.path.dirname(c['file'])), exist_ok=True)
        shutil.copy2(os.path.join(src, c['file']), os.path.join(dest, c['file']))
    at = next((i for i, s in enumerate(man['stations']) if s['key'] == a.station), None)
    if at is None:
        man['stations'].append({**st, 'clips': clips})
    else:
        new = {c['id']: c for c in clips}
        had = man['stations'][at]['clips']
        man['stations'][at]['clips'] = [new.pop(c['id'], c) for c in had] + list(new.values())
    with open(os.path.join(dest, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f"{st['call']}: {len(clips)} {a.kind} {'waiting to be approved' if a.waiting else f'approved {a.date}'} ({', '.join(c['id'] for c in clips)})")


if __name__ == '__main__':
    main()
