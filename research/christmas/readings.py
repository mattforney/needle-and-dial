#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Story Hour's Christmas readings that the programming has in more than one reading: which one to keep (Matt's call of
5 Dec 2026: of duplicate recordings, keep only one, the highest-quality one).

    python3 research/christmas/readings.py      # GitHub's servers (the Compare readings workflow): writes readings.json

It runs where the Archive is reachable. For each Story Hour item in the Christmas programming (picks.json's and
added.json's) it reads each file's author from the Archive's metadata (its creator tag, or its artist's), and groups the
readings of one work: one title, one author. It measures every reading in a group of two or more from the Archive's
file, through ffmpeg:
  speech   the level of the reading's voice: the 95th percentile of its 100 ms levels (dBFS, 80 Hz high-pass)
  quiet    the level between its phrases: their 10th percentile, room noise and hiss
  clean    speech less quiet, in dB: the higher, the cleaner the recording
  clipped  its peaks flattened at full scale (ffmpeg's flat factor over 0.5) or a true peak of 0 dBFS or more
The one kept is the cleanest, 6 dB counted against one that's clipped; on a tie, the first in the programming. Every
reading here is LibriVox's 64 kb/s MP3, so what tells them apart is the recording, not the encoding.

details.py keeps that one of each work and drops the others; and with the authors, poems that share a title but not a
poet (Burke's, Chesterton's and Coleridge's "A Christmas Carol") each stay.

readings.json: {"authors": {item: {file: author}}, "groups": [{"title", "author", "readings": [{"i", "f", ...}], "keep"}]}
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import archive  # noqa: E402  (the Archive requests every script makes, audit M4)
import details  # noqa: E402  (the readings as the programming titles them)

UA = 'needle-and-dial Christmas readings (https://github.com/mattforney/needle-and-dial)'
OUT = os.path.join(HERE, 'readings.json')
# Titles that are one work under other names: Clement C. Moore's poem.
SAME = re.compile(r'visit from (st|saint) nicholas|^twas the night before christmas|^the night before christmas$')


def title_key(t):
    """A reading's title as one work's: no track number, nothing in brackets, no punctuation or leading article."""
    t = re.sub(r'^\d{1,3}\s*[-–.]\s*', '', t or '').lower()
    t = re.sub(r'\s*-\s*read by.*$|\(.*?\)|\[.*?\]', '', t)
    t = re.sub(r"[^\w\s]", '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = 'a visit from st nicholas' if SAME.search(t) else t
    return re.sub(r'^(the|a|an) ', '', t)


def author_key(a):
    """An author as one person's: the surname, lower case ("L. Frank Baum", "Lyman Frank Baum" and "Baum, L. Frank"
    all baum)."""
    a = (a or '').lower()
    first, _, rest = a.partition(',')
    if rest and not re.match(r'\s*(jr|sr|lord|sir|the|ii|iii)\b', rest):  # "Moore, Clement C.": the surname first
        a = first
    words = [w for w in re.findall(r'[^\W\d_]+', a) if len(w) > 1]
    words = [w for w in words if w not in ('jr', 'sr', 'translated', 'by', 'and', 'trans', 'various', 'anonymous', 'unknown')]
    return words[-1] if words else ''


def readings():
    """Every Story Hour reading in the Christmas programming, titled as details.py titles it: (item, file, seconds,
    title, kind s or p), in its order."""
    picks = json.load(open(os.path.join(HERE, 'picks.json'), encoding='utf-8'))
    ap = os.path.join(HERE, 'added.json')
    added = json.load(open(ap, encoding='utf-8')) if os.path.exists(ap) else {}
    st = details.storytime(picks, added)
    return [(x['i'], e.split('|')[0], int(e.split('|')[1]), e.split('|')[2], kind) for kind in ('s', 'p') for x in st[kind] for e in x['e']]


def groups(rows, authors):
    """The works read more than once: [(title, author, [rows])], a story with stories, a poem with poems."""
    by = {}
    for r in rows:
        a = author_key((authors.get(r[0]) or {}).get(r[1], ''))
        by.setdefault((r[4], title_key(r[3]), a), []).append(r)
    return [(k[1], k[2], v) for k, v in by.items() if len(v) > 1 and k[1]]


def level(path):
    """The reading's 100 ms levels in dBFS, through an 80 Hz high-pass, mono at 16 kHz."""
    af = ('highpass=f=80,aresample=16000,asetnsamples=n=1600:p=0,'
          'astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level,'
          'ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-loglevel', 'error', '-i', path, '-ac', '1', '-af', af, '-f', 'null', '-'],
                       capture_output=True, text=True, check=True)
    out = []
    for m in re.finditer(r'RMS_level=(-?inf|-?[\d.]+)', r.stdout):
        out.append(-120.0 if 'inf' in m.group(1) else max(-120.0, float(m.group(1))))
    return out


def peaks(path):
    """Its true peak (EBU R128) and its flat factor (astats: how long its peaks sit at the top, clipping)."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af',
                        'ebur128=peak=true,astats=measure_perchannel=none:measure_overall=Flat_factor+Peak_level',
                        '-f', 'null', '-'], capture_output=True, text=True, check=True)
    log = r.stderr
    tp = re.findall(r'Peak:\s+(-?inf|-?[\d.]+) dBFS', log)
    flat = re.findall(r'Flat factor:\s+(-?inf|-?[\d.]+)', log)
    num = lambda v: None if not v or 'inf' in v[-1] else float(v[-1])  # noqa: E731
    return num(tp), num(flat)


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, round(p / 100 * (len(xs) - 1))))] if xs else None


def measure(item, f):
    """One reading's speech, quiet, clean and clipped, from the Archive's file."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'reading.mp3')
        with open(path, 'wb') as out:
            out.write(archive.get(f'https://archive.org/download/{item}/{f}', UA, raw=True))
        lv = level(path)
        body = lv[20:-20] if len(lv) > 100 else lv  # the reading, not the silence LibriVox leaves at each end
        tp, flat = peaks(path)
    speech, quiet = pct(body, 95), pct(body, 10)
    clipped = bool((flat is not None and flat > 0.5) or (tp is not None and tp >= 0))
    return {'speech': round(speech, 1), 'quiet': round(quiet, 1), 'clean': round(speech - quiet, 1), 'tp': tp, 'flat': flat, 'clipped': clipped}


def main():
    rows = readings()
    authors, t0 = {}, time.time()
    for item in sorted({r[0] for r in rows}):
        try:
            md = archive.metadata(item, UA)
        except Exception as e:  # noqa: BLE001  (an item that won't answer: its readings keep the title alone)
            print(f'{item}: no metadata ({type(e).__name__}: {e})'[:200], flush=True)
            continue
        authors[item] = {x['name']: str(x.get('creator') or x.get('artist') or '').strip() for x in md.get('files', [])
                         if str(x.get('name', '')).lower().endswith('.mp3')}
    print(f'authors of {len(authors)} items, {time.time() - t0:.0f} s', flush=True)
    out = []
    for title, author, rs in groups(rows, authors):
        g = {'title': rs[0][3], 'author': author, 'readings': []}
        for item, f, secs, _t, kind in rs:
            x = {'i': item, 'f': f, 'secs': secs, 'kind': kind}
            try:
                x.update(measure(item, f))
            except Exception as e:  # noqa: BLE001  (one that can't be measured is never the one kept)
                x['error'] = f'{type(e).__name__}: {e}'[:200]
            g['readings'].append(x)
            print(f"  {title[:40]:40} {item[:34]:34} {x.get('clean', '?')} dB clean, quiet {x.get('quiet', '?')}, tp {x.get('tp', '?')}{' CLIPPED' if x.get('clipped') else ''}", flush=True)
        ok = [x for x in g['readings'] if 'clean' in x]
        if ok:
            best = max(ok, key=lambda x: (x['clean'] - (6 if x['clipped'] else 0), -g['readings'].index(x)))
            g['keep'] = [best['i'], best['f']]
        out.append(g)
    json.dump({'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'authors': authors, 'groups': out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(out)} works read more than once; {sum(len(g["readings"]) for g in out)} readings measured; {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
