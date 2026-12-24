#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""research/wemp/clocks.py on four stand-in days of a show, made here: babble that never repeats (talk), with a station
jingle (one of the repository's) and a spot (one of its announcements) laid in at known times, a second of silence,
each day encoded differently and a few milliseconds out of step with the others, as a station's recordings are.
  - the jingle and the spots are found where they were laid in, in every day that has them, the jingle twice in one
    and a spot twice in one day alone (found in that day itself), each its own cluster; nothing in the babble recurs;
  - the silences are found; the levels and low-energy rates are a second each.
Needs ffmpeg and numpy.  python3 research/wemp/test_clocks.py
"""
import gzip, json, os, subprocess, sys, tempfile, wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import clocks  # noqa: E402

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)
        print('FAIL', msg)


SR = clocks.SR
rng = np.random.default_rng(20261211)


def sound(path):
    return clocks.decode(path)


def babble(secs):
    """Talk that never repeats: noise shaped by a voice's band, its level rising and falling four to six times a second."""
    n = int(secs * SR)
    x = rng.standard_normal(n).astype(np.float32)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= np.exp(-((np.log(np.maximum(f, 1) / 600)) ** 2) / 0.8)
    x = np.fft.irfft(X, n).astype(np.float32)
    t = np.arange(n) / SR
    env = np.clip(np.sin(2 * np.pi * rng.uniform(4, 6) * t + rng.uniform(0, 6)) + rng.uniform(0.2, 0.6), 0, None)
    x *= env
    return 0.25 * x / (np.abs(x).max() + 1e-9)


def write(path, x, kbps):
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as t:
        wav = t.name
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', wav, '-ar', '22050', '-b:a', f'{kbps}k', path], check=True)
    os.unlink(wav)


jingle = sound(os.path.join(ROOT, 'audio', 'jingles', 'whodunit', 'jingle-1.mp3'))
spot = sound(os.path.join(ROOT, 'audio', 'announcements', 'whodunit', 'legal-3.mp3'))
once = sound(os.path.join(ROOT, 'audio', 'announcements', 'whodunit', 'promo-dollar-ct.mp3'))  # a spot one day runs twice, no other (legal-1's has the jingle in it)
J, S, O = len(jingle) / SR, len(spot) / SR, len(once) / SR
CLIP, LONG = {'j': jingle, 's': spot, 'o': once}, {'j': J, 's': S, 'o': O}
# day: (bitrate, offset ms, [(what, at seconds)])
DAYS = [(64, 0, [('j', 30), ('s', 95), ('j', 200), ('q', 150)]),
        (128, 23, [('j', 60), ('s', 170), ('q', 240)]),
        (96, 41, [('j', 120), ('q', 30), ('o', 60), ('o', 210)]),
        (80, 12, [('s', 20), ('j', 250), ('m', 100)])]  # m: one song jumping to another at one level, 15 s each


def song(freqs, decay, secs):
    """A held chord: each note's harmonics, falling off by decay, at one level."""
    t = np.arange(int(secs * SR)) / SR
    x = sum(sum(decay ** k * np.sin(2 * np.pi * f * (k + 1) * t + k) for k in range(8) if f * (k + 1) < 3800) for f in freqs)
    x *= 1 + 0.2 * np.sin(2 * np.pi * 2 * t)  # a beat
    return (0.2 * x / np.sqrt(np.mean(x ** 2))).astype(np.float32)


SONGS = np.concatenate([song((220, 277, 330), 0.5, 15), song((392, 494, 587, 784), 0.85, 15)])
LEN = 300
with tempfile.TemporaryDirectory() as tmp:
    sample = {'shows': {'test': []}}
    for n, (kbps, ms, put) in enumerate(DAYS):
        x = babble(LEN)
        for what, at in put:
            i = int(at * SR)
            if what == 'q':
                x[i:i + SR] = 0
            elif what == 'm':
                x[i:i + len(SONGS)] = SONGS
            else:
                clip = CLIP[what]
                x[i:i + len(clip)] = clip[:len(x) - i]
        x = np.concatenate([np.zeros(int(ms * SR / 1000), np.float32), x])
        os.makedirs(os.path.join(tmp, 'in', f'item{n}'))
        write(os.path.join(tmp, 'in', f'item{n}', 'day.mp3'), x, kbps)
        sample['shows']['test'].append({'i': f'item{n}', 'f': 'day.mp3', 'd': LEN, 'dt': f'2010-01-0{n + 1}'})
    with open(os.path.join(tmp, 'sample.json'), 'w') as f:
        json.dump(sample, f)
    subprocess.run([sys.executable, os.path.join(HERE, 'clocks.py'), 'test', '--sample', os.path.join(tmp, 'sample.json'), '--local', os.path.join(tmp, 'in'),
                    '--out', os.path.join(tmp, 'out')], check=True, stdout=subprocess.DEVNULL)
    with gzip.open(os.path.join(tmp, 'out', 'clocks_test.json.gz'), 'rt') as f:
        got = json.load(f)
    md = open(os.path.join(tmp, 'out', 'clocks_test.md'), encoding='utf-8').read()

files = got['files']
check(all('error' not in x for x in files), f"a file failed: {[x.get('error') for x in files]}")
jc, sc, oc = set(), set(), set()
for (kbps, ms, put), x in zip(DAYS, files, strict=True):
    off = ms / 1000
    check(abs(x['secs'] - (LEN + off)) < 0.3 and len(x['lv']) == len(x['lef']) == int(x['secs']), f"{x['dt']}: {x['secs']} s, {len(x['lv'])} levels")
    check(len(x.get('chg', [])) == len(x['lv']), f"{x['dt']}: {len(x.get('chg', []))} changes for {len(x['lv'])} levels")
    for what, at in put:
        if what == 'm':  # the jump, and not the songs going on
            c, j = x['chg'], round(at + off + 15)
            top = max(range(at + 4, at + 27), key=lambda t: c[t])
            check(abs(top - j) <= 1 and c[top] >= 30, f"{x['dt']}: the songs' jump at {j} s: most change at {top} s, {c[top]}")
            check(max(c[t] for t in list(range(at + 4, at + 11)) + list(range(at + 20, at + 27))) < 10, f"{x['dt']}: a song going on changes: {c[at + 4:at + 27]}")
            continue
        if what == 'q':
            check(any(abs(s - (at + off)) < 0.3 and abs(t - (at + off + 1)) < 0.3 for s, t, _ in x['sil']), f"{x['dt']}: the silence at {at} s not found: {x['sil']}")
            continue
        L = LONG[what]
        hit = [r for r in x['rec'] if abs(r[0] - (at + off)) < 0.8 and abs(r[1] - (at + off + L)) < 0.8]
        check(len(hit) == 1, f"{x['dt']} ({kbps} kbps): the {dict(j='jingle', s='spot', o='spot of one day')[what]} at {at} s ({L:.1f} s) found as {hit}; all: {x['rec']}")
        dict(j=jc, s=sc, o=oc)[what].update(r[2] for r in hit)
    laid = [(at + off, at + off + LONG[w]) for w, at in put if w not in 'qm']
    stray = [r for r in x['rec'] if not any(r[0] < b and a < r[1] for a, b in laid)]
    check(not stray, f"{x['dt']}: babble found recurring: {stray}")
check(len(jc) == 1 and len(sc) == 1 and len(oc) == 1 and len(jc | sc | oc) == 3, f'a cluster each for the jingle ({jc}), the spot ({sc}) and the spot of one day ({oc})')
if len(jc) == 1:
    c = got['clusters'][str(next(iter(jc)))]
    check(c['files'] == 4 and c['times'] == 5, f"the jingle's cluster: {c}, not 4 files and 5 times")
check('## Where in the hour' in md and '| Cluster | Files |' in md, 'the summary')
lef = [v for x in files for v in x['lef']]
check(np.median(lef) > 20, f'babble rises and falls like talk: median low-energy rate {np.median(lef)}')
print(f'{len(fails)} FAILURES' if fails else 'clocks: all held')
sys.exit(1 if fails else 0)
