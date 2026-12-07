#!/usr/bin/env python3
"""Puts a station's approved takes on the air: copies them from a recording (the voice-package branch, made by
tools/voices/package.py) into audio/announcements/, and lists them in its manifest with the day they were
approved. Takes not named stay out. A station already in the manifest has its entry replaced.

  python3 tools/voices/approve.py RECORDING_DIR STATION --takes legal-1,legal-2,... [--date YYYY-MM-DD]
  python3 tools/voices/approve.py RECORDING_DIR mission --takes all --date 2026-11-30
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
    a = ap.parse_args()
    rec = json.load(open(os.path.join(a.recording, 'manifest.json'), encoding='utf-8'))
    st = next((s for s in rec['stations'] if s['key'] == a.station), None)
    if not st:
        sys.exit(f'{a.station}: not in this recording')
    want = {c['id'] for c in st['clips']} if a.takes == 'all' else set(a.takes.split(','))
    unknown = want - {c['id'] for c in st['clips']}
    if unknown:
        sys.exit(f'{a.station}: no such takes: {", ".join(sorted(unknown))}')
    man = json.load(open(os.path.join(DEST, 'manifest.json'), encoding='utf-8'))
    clips = []
    for c in st['clips']:
        if c['id'] not in want:
            continue
        os.makedirs(os.path.join(DEST, os.path.dirname(c['file'])), exist_ok=True)
        shutil.copy2(os.path.join(a.recording, c['file']), os.path.join(DEST, c['file']))
        clips.append({k: v for k, v in dict(c, approved=a.date).items() if k in KEEP})
    entry = {k: v for k, v in st.items() if k != 'clips'}
    entry['clips'] = clips
    man['stations'] = [s for s in man['stations'] if s['key'] != a.station] + [entry]
    with open(os.path.join(DEST, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    print(f"{st['call']}: {len(clips)} takes approved {a.date} ({', '.join(c['id'] for c in clips)})")


if __name__ == '__main__':
    main()
