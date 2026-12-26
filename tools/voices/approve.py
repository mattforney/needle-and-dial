#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Puts a station's approved takes on the air: copies them from a recording (the voice-package branch, made by
tools/voices/package.py) into audio/announcements/, and lists them in its manifest with the day they were
approved. Takes not named stay out. A station already in the manifest has its entry replaced.

With --waiting they go in with no day, waiting to be heard: the build keeps them off the air, but a new newscast's first
copy can be recorded and heard between its own opens and closes (tools/news/newscopy.py takes). Run it again without, once
they're approved.

  python3 tools/voices/approve.py RECORDING_DIR STATION --takes legal-1,legal-2,... [--date YYYY-MM-DD]
  python3 tools/voices/approve.py RECORDING_DIR mission --takes all --date 2026-11-30
  python3 tools/voices/approve.py RECORDING_DIR kotwnews --takes all --waiting
"""
import argparse, datetime, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEST = os.path.join(ROOT, 'audio', 'announcements')
KEEP = ('id', 'kind', 'year', 'promo', 'zone', 'name', 'text', 'file', 'seconds', 'voice', 'approved', 'spoken', 'made')  # made: the model, its commit, kokoro (audit D2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('recording')
    ap.add_argument('station')
    ap.add_argument('--takes', required=True, help='comma-separated take ids, or "all"')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--waiting', action='store_true', help='recorded, and not approved yet')
    a = ap.parse_args()
    if a.waiting:
        a.date = None
    rec = json.load(open(os.path.join(a.recording, 'manifest.json'), encoding='utf-8'))
    st = next((s for s in rec['stations'] if s['key'] == a.station), None)
    if not st:
        sys.exit(f'{a.station}: not in this recording')
    want = {c['id'] for c in st['clips']} if a.takes == 'all' else set(a.takes.split(','))
    unknown = want - {c['id'] for c in st['clips']}
    if unknown:
        sys.exit(f'{a.station}: no such takes: {", ".join(sorted(unknown))}')
    man = json.load(open(os.path.join(DEST, 'manifest.json'), encoding='utf-8'))
    # A take the recording reused (approved before, its station, voice and text unchanged) keeps the day it was approved.
    before = {c['id']: c for s in man['stations'] if s['key'] == a.station for c in s['clips']}
    clips = []
    for c in st['clips']:
        if c['id'] not in want:
            continue
        os.makedirs(os.path.join(DEST, os.path.dirname(c['file'])), exist_ok=True)
        shutil.copy2(os.path.join(a.recording, c['file']), os.path.join(DEST, c['file']))
        b = before.get(c['id'], {})
        day = b['approved'] if c.get('take') == 'approved' and b.get('approved') and b.get('spoken') == c.get('spoken') else a.date
        clips.append({k: v for k, v in dict(c, approved=day).items() if k in KEEP})
    entry = {k: v for k, v in st.items() if k != 'clips'}
    entry['clips'] = clips
    at = next((i for i, s in enumerate(man['stations']) if s['key'] == a.station), None)  # in its place, so the file changes only where it did
    if at is None:
        man['stations'].append(entry)
    else:
        man['stations'][at] = entry
    with open(os.path.join(DEST, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    print(f"{st['call']}: {len(clips)} takes {f'approved {a.date}' if a.date else 'waiting to be approved'} ({', '.join(c['id'] for c in clips)})")


if __name__ == '__main__':
    main()
