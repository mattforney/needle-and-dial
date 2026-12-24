#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where a browser really lands when it jumps to a second of a recording, against the second it was asked for.

The radio starts a stretch of a show by jumping into its recording, and stops it by the recording's clock. In an MP3 of
steady bitrate a jump is exact. In one whose bitrate varies a browser has only a table in the file's first frame to go
by, a hundred places each to the nearest 256th of the file, so it lands seconds off, up to half a minute in a long one,
and its clock stays wrong by as much from there on: the stop is wrong too. research/kotw/measure.py reads a recording
from its start, so its seconds are the true ones. That's why the first clips Matt heard (23 Dec 2026) stopped in the
middle of sentences that ended, by the measurements, where they should have.

For each recording in jumps.json, [item, file, [seconds asked for]], this downloads it once and says:
  - vbr: whether its bitrate varies, by the sizes of its frames; tag: its first frame's (Xing, Info, VBRI or none);
  - ask and off: how far from each second asked for the audio is that plays there, in seconds, plus for later in the
    recording, by ffmpeg's quick jump, the one Chrome and Edge are built on; and worst, the most at a dozen places
    through it;
  - browser: the same, played in Chrome itself, for the recordings marked to be (jumps.js);
  - other: the other copies of the same recording that the Archive has, and copies: where the bitrate varies, how far off
    a jump into each of them lands, by the first recording's clock.

  python3 research/kotw/jumps.py SHARE SHARES [--sample FILE] [--local DIR]

Runs on GitHub's servers, which can reach the Archive (library-survey.yml's jumps_ parts). Needs ffmpeg and numpy, and
for the browser node, playwright-core and Chrome.
"""
import argparse
import json
import os
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'radio-program-survey/1.0'
SR = 8000  # samples a second compared
HEAR = 6  # seconds heard at each place
NEAR, FAR = 100, 1200  # seconds either side looked in first, then where that finds nothing
SURE = 0.6  # how alike (1 is the same) before it's the same moment
PLACES = 12
COPIES = ('Ogg Vorbis', '64Kbps MP3', '128Kbps MP3', 'VBR MP3', 'MPEG-4 Audio')  # the kinds of copy tried in place of one whose bitrate varies


def ffmpeg(*args):
    return subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', *args, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=False).stdout


def pcm(raw):
    return np.frombuffer(raw[:len(raw) // 2 * 2], '<i2').astype(np.float32)


def find(whole, x, t, widths=(NEAR, FAR)):
    """The second of the recording x was heard at, looked for around t: None where nothing there is like it."""
    x = x - x.mean() if len(x) else x
    if len(x) < SR or not np.abs(x).max():
        return None
    for width in widths:
        a = max(0, int((t - width) * SR))
        w = whole[a:int((t + width) * SR) + len(x)]
        if len(w) <= len(x):
            return None
        n = 1 << (len(w) + len(x)).bit_length()
        c = np.fft.irfft(np.fft.rfft(w, n) * np.conj(np.fft.rfft(x, n)), n)[:len(w) - len(x) + 1]
        s = np.cumsum(np.concatenate([[0.0], w.astype(np.float64) ** 2]))
        like = c / np.sqrt(np.maximum(s[len(x):] - s[:-len(x)], 1) * float((x.astype(np.float64) ** 2).sum()))
        k = int(np.argmax(like))
        if like[k] >= SURE:
            return (a + k) / SR
    return None


def tag(path):
    """The first frame's tag, and how many bytes come before that frame."""
    with open(path, 'rb') as f:
        head = f.read(10)
        skip = 0
        if head[:3] == b'ID3':
            skip = 10 + (head[6] << 21 | head[7] << 14 | head[8] << 7 | head[9])
        f.seek(skip)
        first = f.read(4096)
    return next((k for k in ('Xing', 'Info', 'VBRI') if k.encode() in first), 'none'), skip


def files(item):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://archive.org/metadata/{urllib.parse.quote(item)}/files', headers={'User-Agent': UA}), timeout=60) as r:
                return json.load(r).get('result') or []
        except Exception as e:  # noqa: BLE001  (the Archive now and then doesn't answer: again, then without)
            print(f'  {item}: {e}', flush=True)
            time.sleep(5 * (k + 1))
    return []


def get(item, name, path):
    url = f'https://archive.org/download/{urllib.parse.quote(item)}/{urllib.parse.quote(name)}'
    subprocess.run(['curl', '-sSfL', '--retry', '4', '--retry-all-errors', '--max-time', '900', '-A', UA, '-o', path, url], check=True)


def measure(item, name, ask, browser, local):
    out = {'i': item, 'f': name}
    with tempfile.TemporaryDirectory() as d:
        path, all_files = os.path.join(d, 'a.mp3'), []
        if local:
            os.symlink(os.path.abspath(os.path.join(local, item, name)), path)
        else:
            all_files = files(item)
            get(item, name, path)
        me = next((f for f in all_files if f.get('name') == name), {})
        root = me.get('original') if me.get('source') == 'derivative' else name
        kin = [f for f in all_files if f.get('name') != name and (f.get('original') == root or f.get('name') == root) and f.get('name', '').lower().endswith(('.mp3', '.ogg', '.m4a', '.opus', '.flac', '.wav', '.aac', '.wma', '.aif', '.aiff'))]
        out['form'], out['other'] = me.get('format'), [[f.get('format'), f['name']] for f in kin]
        out['tag'], out['before'] = tag(path)
        sizes = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'packet=size', '-of', 'csv=p=0', path], capture_output=True, text=True, check=False).stdout.split()
        n = np.array([int(s.strip(',')) for s in sizes[2:-2] if s.strip(',').isdigit()])
        out['vbr'] = bool(len(n) and np.mean(np.abs(n - np.median(n)) <= 1) < 0.98)
        whole = pcm(ffmpeg('-i', path))
        out['secs'] = round(len(whole) / SR, 1)
        out['kbps'] = round(os.path.getsize(path) * 8 / 1000 / max(out['secs'], 1))

        def off(t, source=path, quick=True):
            at = find(whole, pcm(ffmpeg(*(['-fflags', '+fastseek'] if quick else []), '-ss', str(t), '-t', str(HEAR), '-i', source)), t)
            return None if at is None else round(at - t, 1)

        out['ask'], out['off'] = ask, [off(t) for t in ask]
        grid = [off(round((k + 0.5) * out['secs'] / PLACES, 1)) for k in range(PLACES)]
        out['worst'] = max((abs(x) for x in grid if x is not None), default=None)
        out['lost'] = sum(x is None for x in grid)
        for f in kin if out['vbr'] else []:
            if f.get('format') not in COPIES:
                continue
            o = os.path.join(d, 'copy' + os.path.splitext(f['name'])[1].lower())
            get(item, f['name'], o)
            out.setdefault('copies', []).append([f['format'], tag(o)[0], [off(round(out['secs'] * k, 1), o) for k in (0.15, 0.5, 0.85)]])
        if browser and ask:
            job = os.path.join(d, 'job.json')
            with open(job, 'w', encoding='utf-8') as f:
                json.dump({'file': path, 'ask': ask, 'rate': SR, 'secs': 4, 'out': d}, f)
            r = subprocess.run(['node', os.path.join(HERE, 'jumps.js'), job], capture_output=True, text=True, check=False, timeout=600)
            out['browser'] = []
            for k, t in enumerate(ask):
                p = os.path.join(d, f'{k}.pcm')
                at = find(whole, np.fromfile(p, '<f4') * 20000, t) if os.path.exists(p) else None
                out['browser'].append(None if at is None else round(at - t - float(open(os.path.join(d, f'{k}.late'), encoding='utf-8').read()), 1))
            if r.returncode:
                print('  the browser:', r.stderr.strip()[-300:], flush=True)
    return out


def main():
    ap = argparse.ArgumentParser(description='How far from a second a browser lands when it jumps there.')
    ap.add_argument('share', type=int)
    ap.add_argument('shares', type=int)
    ap.add_argument('--sample', default=os.path.join(HERE, 'jumps.json'))
    ap.add_argument('--local')
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        sample = json.load(f)
    todo, load = [[] for _ in range(a.shares)], [0] * a.shares  # the longest first, each to the share with least
    for x in sorted(sample, key=lambda x: -x.get('secs', 0)):
        k = load.index(min(load))
        todo[k].append(x)
        load[k] += x.get('secs', 0) + 120
    for x in todo[a.share - 1]:
        t = time.time()
        try:
            r = measure(x['i'], x['f'], x.get('ask', []), x.get('browser'), a.local)
        except Exception as e:  # noqa: BLE001  (one recording lost isn't the round)
            r = {'i': x['i'], 'f': x['f'], 'error': str(e)[:200]}
        print('JUMP ' + json.dumps(r, ensure_ascii=False, separators=(',', ':')), f'{time.time() - t:.0f}s', flush=True)


if __name__ == '__main__':
    main()
