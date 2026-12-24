#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Parse NASA's audio archive tape log (tapelog_djvu.txt, the Archive's OCR of the PDF) and match each Apollo
mission's Mission Commentary tapes to the files on the Archive (survey.json). Writes commentary.json beside itself
and prints the coverage by mission.

The OCR is rough: tape numbers lose digits to look-alike letters (4 → A, 6 → b, 2 → Z), and some times are missing.
Tape numbers are repaired before matching; times that don't parse are left out (null).
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MISSIONS = {'A/7': 'Apollo7', 'A/8': 'Apollo8', 'A/9': 'Apollo9', 'A/10': 'Apollo10', 'A/11': 'Apollo11Audio', 'A/12': 'Apollo12Audio',
            'A/13': 'Apollo13Audio', 'A/14': 'Apollo14', 'A/15': 'Apollo15', 'A/16': 'Apollo16', 'A/17': 'Apollo17'}
FIX = str.maketrans({'A': '4', 'b': '6', 'Z': '2', 'l': '1', 'I': '1', 'O': '0', 'o': '0', 'S': '5', 'B': '8'})

def records(lines):
    two = re.compile(r'^\d{2}$'); tid = re.compile(r'^[0-9A-Za-z/\\\-_]{3,16}$')
    starts = [i for i in range(len(lines) - 4) if tid.match(lines[i]) and all(two.match(lines[i + k]) for k in (1, 2, 3)) and len(lines[i + 4]) <= 8]
    for k, i in enumerate(starts):
        body = lines[i + 5:(starts[k + 1] if k + 1 < len(starts) else len(lines))]
        yield {'tape': lines[i], 'date': f'19{lines[i + 1]}-{lines[i + 2]}-{lines[i + 3]}', 'mission': lines[i + 4], 'desc': body[0] if len(body) > 6 else '', 'met': body[-4:-2]}

def tape_id(s):
    m = re.match(r'^(.{3})-(.*)$', s)
    return m.group(1).translate(FIX) + '-' + m.group(2).upper().replace('/\\/\\', 'AA') if m else s

def met(s):
    """Mission elapsed time in seconds from 'hh:mm' or 'hhh:mm:ss'; None for anything else (T-minus, OCR losses)."""
    m = re.match(r'^(\d{1,3}):(\d\d)(?::(\d\d))?$', s.strip())
    if not m: return None
    h, mi, se = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(se or 0)

def main():
    lines = [l.strip() for l in open(os.path.join(HERE, 'tapelog_djvu.txt')) if l.strip()]
    recs = list(records(lines))
    survey = json.load(open(os.path.join(HERE, 'survey.json')))
    items = {x['identifier']: x for x in survey['items']}
    out = {}
    for code, iid in MISSIONS.items():
        files = {}
        for f in items.get(iid, {}).get('files', []):
            files.setdefault(re.sub(r'(_TRACK-\d+)?\.mp3$', '', f['name']), []).append(f)
        tapes = []
        for r in recs:
            if r['mission'] != code or not re.search(r'commentary|historical mc', r['desc'], re.I): continue
            t = tape_id(r['tape']); fs = files.get(t, [])
            tapes.append({'tape': t, 'desc': re.sub(r'\s*1/4"\s*', ' ', r['desc']).strip(), 'date': r['date'], 'met': [met(x) for x in r['met']],
                          'files': [{'name': f['name'], 'secs': f['secs']} for f in fs]})
        out[iid] = tapes
        have = [t for t in tapes if t['files']]
        hours = sum(t['files'][0]['secs'] for t in have) / 3600 if code != 'A/13' else 0
        print(f"{code:5} {len(tapes):3} commentary tapes in the log, {len(have):3} on the Archive, {hours:6.1f} h" + (' (seven-track tapes, one file per track)' if code == 'A/13' else ''))
    json.dump(out, open(os.path.join(HERE, 'commentary.json'), 'w'), indent=1)

if __name__ == '__main__': main()
