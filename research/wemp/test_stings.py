#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""research/wemp/stings.py on stand-in hours of a show, made here: babble that never repeats (the host), a sting (one
of the repository's jingles) laid in under it at known times, the voice going on over it, as Limbaugh's did; one hour
the reference, its stings at times given a second or so out, as heard; the others encoded differently. A different
jingle laid in once is no sting.
  - the template lines up on the reference's stings within the slack, from times heard a little out;
  - every sting is found, within a second, matching the template far better (r 0.6 or more) than other music does,
    and nothing else is;
Needs ffmpeg and numpy.  python3 research/wemp/test_stings.py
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
rng = np.random.default_rng(20261212)


def babble(secs):
    """Talk that never repeats: noise shaped by a voice's band, its level rising and falling four to six times a second."""
    n = int(secs * SR)
    x = rng.standard_normal(n).astype(np.float32)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= np.exp(-((np.log(np.maximum(f, 1) / 600)) ** 2) / 0.8)
    x = np.fft.irfft(X, n).astype(np.float32)
    t = np.arange(n) / SR
    x *= np.clip(np.sin(2 * np.pi * rng.uniform(4, 6) * t + rng.uniform(0, 6)) + rng.uniform(0.2, 0.6), 0, None)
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


sting = clocks.decode(os.path.join(ROOT, 'audio', 'jingles', 'whodunit', 'jingle-1.mp3'))[: int(5.0 * SR)] * 0.6
other = clocks.decode(os.path.join(ROOT, 'audio', 'jingles', 'rocket', 'jingle-1.mp3'))[: int(5.0 * SR)] * 0.6  # another station's (Whodunit's three share a bed)
# hour: (bitrate, seconds, [(what, at)])
HOURS = [(64, 900, [('s', 120), ('s', 300), ('s', 520), ('s', 700), ('s', 860), ('s', 898.2)]),  # the last cut short by the file's end, as Limbaugh's 14 Dec closing sting is
         (96, 600, [('s', 90), ('s', 410), ('o', 250)]),
         (128, 600, [('s', 200), ('s', 520)])]
HEARD = [121.0, 299.2, 521.3, 700.8, 859.5, 898.4]  # the reference's stings as heard, a second or so out
with tempfile.TemporaryDirectory() as tmp:
    sample = {'shows': {'test': []}}
    for n, (kbps, secs, put) in enumerate(HOURS):
        x = babble(secs)
        for what, at in put:
            clip = sting if what == 's' else other
            i = int(at * SR)
            x[i:i + len(clip)] += clip[:len(x) - i]  # the host talks on over it
        os.makedirs(os.path.join(tmp, 'in', f'item{n}'))
        write(os.path.join(tmp, 'in', f'item{n}', 'hour.mp3'), x * 0.8, kbps)
        sample['shows']['test'].append({'i': f'item{n}', 'f': 'hour.mp3', 'd': secs, 'dt': f'2009-12-1{n}'})
    with open(os.path.join(tmp, 'sample.json'), 'w') as f:
        json.dump(sample, f)
    ref = {'i': 'item0', 'f': 'hour.mp3', 'at': HEARD, 'len': 5.0}
    subprocess.run([sys.executable, os.path.join(HERE, 'stings.py'), 'test', '--sample', os.path.join(tmp, 'sample.json'), '--local', os.path.join(tmp, 'in'),
                    '--out', os.path.join(tmp, 'out'), '--ref', json.dumps(ref)], check=True, stdout=subprocess.DEVNULL)
    with gzip.open(os.path.join(tmp, 'out', 'stings_test.json.gz'), 'rt') as f:
        got = json.load(f)
    md = open(os.path.join(tmp, 'out', 'stings_test.md'), encoding='utf-8').read()

inst = got['ref']['instances']
WANT = [120, 300, 520, 700, 860]
check(len(inst) == 6 and inst[5] is None and all(abs(a - b) <= 0.5 for a, b in zip(inst[:5], WANT, strict=True)) and max(inst[i] - WANT[i] for i in range(5)) - min(inst[i] - WANT[i] for i in range(5)) <= 0.15,
      f'the template lines up on the stings, all alike (the sting\'s soft start may put them a little late), and leaves out the one the file cuts short: {inst}')
for (kbps, secs, put), rec in zip(HOURS, sorted(got['files'], key=lambda r: r['i']), strict=True):
    found = [p for p in rec['peaks'] if p[1] >= 0.6]  # any music matches the template a little (r about 0.5); the sting, much more
    want = [at for w, at in put if w == 's' and at + 5.0 <= secs]  # a sting the file cuts short can't be matched whole
    for at in want:
        check(any(abs(p[0] - at) <= 1.0 for p in found), f"{rec['i']} ({kbps} kbps): the sting at {at} s not found: {found}")
    stray = [p for p in found if not any(abs(p[0] - at) <= 1.0 for w, at in put if w == 's')]
    check(not stray, f"{rec['i']}: peaks where there's no sting: {stray}")
check('sting, found under the voice' in md and 'not used: the file ends' in md, 'the summary')
print(f'{len(fails)} FAILURES' if fails else 'stings: all held')
sys.exit(1 if fails else 0)
