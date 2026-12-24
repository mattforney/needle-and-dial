#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""A show's sting, found under its host's voice, in every file of the beta's days of the show.

Matt's note of 12 Dec 2026: Limbaugh's going-to-commercial sting is still in his podcast hours, Rush talking over it:
in the first hour of 14 Dec 2009 at about 11:43, 19:02, 33:03 and 36:22, and closing the hour at 36:54. The 19:02 one
was the hard break for the affiliates' news at :30; the others floated; his last segment ended about a minute before
the top of the hour. Where the stings are, his breaks were, so they make his clock.

The sting is the same recording each time and the voice over it isn't, so the median of its known instances'
spectrograms, lined up, is the sting alone: the template. Each file is then searched for it: a spectro-temporal
correlation of the template with the file (log-mel bands from 100 to 3,800 Hz every 32 ms, each frame's mean across
the bands taken out, so loudness doesn't count, and each band's mean across the file, so the voice's usual spectrum
doesn't), its peaks the stings. A peak's r is the correlation (1 the template
itself), its z how far it stands above the file's own run of scores (median and MAD).

Run on GitHub's servers, which can reach the Archive (the library survey's stings_<show> parts), over the files of
research/wemp/clocks_sample.json; research/library/stings_<show>.json.gz has each file's peaks, .md a summary and how
the reference hour's peaks meet Matt's times.

  python3 research/wemp/stings.py SHOW [--sample FILE] [--local DIR] [--out DIR]

--local DIR reads each file from DIR/<item>/<file> instead of the Archive, and --ref gives a reference of its own (a
test's). Needs ffmpeg and numpy.
"""
import argparse, gzip, json, os, sys, tempfile, time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clocks as CK  # noqa: E402  (downloading and decoding, as the clocks survey does)

SR, WIN, HOP, BANDS = CK.SR, 512, 256, 40
FPS = SR / HOP  # 31.25 frames a second
LO, HI = 100.0, 3800.0
# Each show's reference: the file Matt listened to, where he heard the sting, and about how long it is.
REF = {'limbaugh': {'i': 'rush-limbaugh-radio-show-2009-12-14', 'f': 'rush-limbaugh-radio-show-2009-12-14-hour-1.mp3',
                    'at': [703, 1142, 1983, 2182, 2214], 'len': 5.0}}
SLACK = 1.5  # seconds either side of a heard time the sting may start
AGREE, BRIDGE = 0.25, 8  # the instances agree where the sting is; a dip of this many frames inside it is still it
PEAKS = 24  # the most peaks a file reports
APART = 12.0  # seconds between two peaks


def mel_bank():
    """A triangular mel filter bank over the FFT's bins: BANDS rows."""
    mel = lambda f: 2595 * np.log10(1 + f / 700)  # noqa: E731
    imel = lambda m: 700 * (10 ** (m / 2595) - 1)  # noqa: E731
    edges = imel(np.linspace(mel(LO), mel(HI), BANDS + 2))
    f = np.fft.rfftfreq(WIN, 1 / SR)
    B = np.zeros((BANDS, len(f)))
    for b in range(BANDS):
        lo, c, hi = edges[b:b + 3]
        B[b] = np.clip(np.minimum((f - lo) / (c - lo), (hi - f) / (hi - c)), 0, None)
    return B


BANK = mel_bank()


def features(x):
    """A recording's log-mel spectrogram, BANDS x frames: each frame's mean across the bands taken out, then each band's
    mean across the recording."""
    if len(x) < WIN:
        return np.zeros((BANDS, 0))
    frames = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP]
    win = np.hanning(WIN).astype(np.float32)
    out = np.empty((BANDS, len(frames)), np.float32)
    for s in range(0, len(frames), 8192):
        P = np.abs(np.fft.rfft(frames[s:s + 8192] * win)) ** 2
        out[:, s:s + len(P)] = (10 * np.log10(P @ BANK.T + 1e-10)).T
    out -= out.mean(0, keepdims=True)  # loudness out
    return out - out.mean(1, keepdims=True)  # and the voice's usual spectrum, so what's left is what sets a moment apart


def corr(X, T):
    """The correlation of template T (bands x n, mean 0, norm 1) with X at each frame offset: len(X) - n + 1 values."""
    n, m = T.shape[1], X.shape[1]
    if m < n:
        return np.zeros(0)
    size = 1 << int(np.ceil(np.log2(m + n)))
    num = np.zeros(m - n + 1)
    for b in range(BANDS):
        num += np.fft.irfft(np.fft.rfft(X[b], size) * np.conj(np.fft.rfft(T[b], size)), size)[:m - n + 1]
    c1, c2 = np.concatenate([[0], np.cumsum(X.sum(0))]), np.concatenate([[0], np.cumsum((X ** 2).sum(0))])
    s1, s2 = c1[n:] - c1[:-n], c2[n:] - c2[:-n]
    var = np.maximum(s2 - s1 ** 2 / (BANDS * n), 1e-9)
    return num / np.sqrt(var)


def normed(T):
    T = T - T.mean()
    return T / (np.linalg.norm(T) + 1e-12)


def template(X, at, length):
    """The sting alone, from its instances near the heard times: each lined up on the first (within twice SLACK of it),
    and the frames where the instances agree (their mean correlation with each other at least AGREE; the voice over each
    differs, so it doesn't agree, and the sting does) taken as the sting, the longest run of them; the template is the
    instances' median over those frames. An instance the file cuts short (a sting closing the file) isn't used. Returns
    the template and each instance's start, seconds into the file (None for one not used)."""
    n, sl = int(round(length * FPS)), int(round(2 * SLACK * FPS))  # a wide window: the sting may run longer than heard
    first = int(round(at[0] * FPS))
    base = X[:, first - sl:first + n + sl]
    starts, wins = [], []
    for t in at:
        k = int(round(t * FPS))
        best, bk = None, k
        for d in range(-sl, sl + 1):  # where this instance lines up best with the first
            a = k + d - sl
            if a < 0 or a + base.shape[1] > X.shape[1]:
                continue
            c = float((normed(X[:, a:a + base.shape[1]]) * normed(base)).sum())
            if best is None or c > best:
                best, bk = c, k + d
        if best is None:  # no whole window here: the file starts or ends inside it
            starts.append(None)
            continue
        starts.append(bk - sl)
        wins.append(X[:, bk - sl:bk + n + sl])
    if len(wins) < 2:
        raise ValueError('fewer than two whole instances of the sting at the heard times')
    W = np.stack(wins)  # instances x bands x frames
    Z = W - W.mean(1, keepdims=True)
    Z /= np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9
    k = len(wins)
    agree = (np.einsum('ibf,jbf->f', Z, Z) - k) / (k * (k - 1))  # each frame's mean correlation between instances
    agree = np.convolve(agree, np.ones(5) / 5, mode='same')
    ok = agree >= AGREE
    runs, a = [], None
    for f, v in enumerate(np.concatenate([ok, [False]])):
        if v and a is None:
            a = f
        elif not v and a is not None:
            runs.append([a, f])
            a = None
    merged = []
    for r in runs:  # a few frames' dip inside the sting is still the sting
        if merged and r[0] - merged[-1][1] <= BRIDGE:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    if not merged:
        raise ValueError('the instances agree nowhere: no sting at the heard times')
    a, b = max(merged, key=lambda r: r[1] - r[0])
    M = np.median(W[:, :, a:b], axis=0)
    return normed(M), [None if s is None else round((s + a) / FPS, 2) for s in starts]


def peaks(r, apart=APART, most=PEAKS):
    """The highest scores at least `apart` seconds from each other: [(frame, r)], best first."""
    out, gap = [], int(apart * FPS)
    order = np.argsort(-r)
    taken = np.zeros(len(r), bool)
    for i in order:
        if len(out) >= most:
            break
        if taken[i]:
            continue
        out.append((int(i), float(r[i])))
        taken[max(0, i - gap):i + gap + 1] = True
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('show')
    ap.add_argument('--sample', default=os.path.join(CK.ROOT, 'research', 'wemp', 'clocks_sample.json'))
    ap.add_argument('--local')
    ap.add_argument('--out', default=os.path.join(CK.ROOT, 'research', 'library'))
    ap.add_argument('--ref', help='a reference of its own, as JSON (a test\'s): {"i", "f", "at", "len"}')
    a = ap.parse_args()
    if a.ref:
        REF[a.show] = json.loads(a.ref)
    if a.show not in REF:
        sys.exit(f'no reference for {a.show}: one of {" ".join(REF)}')
    ref = REF[a.show]
    with open(a.sample, encoding='utf-8') as f:
        sample = json.load(f)['shows'][a.show]
    files = [s for s in sample if (s['i'], s['f']) != (ref['i'], ref['f'])]
    files.insert(0, {'i': ref['i'], 'f': ref['f'], 'dt': next((s['dt'] for s in sample if s['i'] == ref['i']), ''), 'ref': True})
    feats, out = {}, []
    with tempfile.TemporaryDirectory() as tmp:
        for n, s in enumerate(files):
            t0 = time.time()
            try:
                path = os.path.join(a.local, s['i'], s['f']) if a.local else os.path.join(tmp, 'f')
                if not a.local:
                    CK.download(s['i'], s['f'], path)
                x = CK.decode(path)
                feats[n] = features(x)
                out.append({'i': s['i'], 'f': s['f'], 'dt': s['dt'], 'secs': round(len(x) / SR, 1)})
                del x
            except (OSError, ValueError, CK.subprocess.CalledProcessError) as e:
                out.append({'i': s['i'], 'f': s['f'], 'dt': s['dt'], 'error': f'{type(e).__name__}: {str(e)[:200]}'})
            print(f"{n + 1}/{len(files)} {s['dt']} {s['f']} in {time.time() - t0:.0f} s", flush=True)
    if 0 not in feats:
        sys.exit('the reference file could not be read')
    T, inst = template(feats[0], ref['at'], ref['len'])
    for n, rec in enumerate(out):
        if n not in feats:
            continue
        r = corr(feats[n], T)
        med = float(np.median(r))
        mad = float(np.median(np.abs(r - med))) * 1.4826 + 1e-9
        rec['peaks'] = [[round(i / FPS, 1), round(v, 3), round((v - med) / mad, 1)] for i, v in peaks(r)]
        rec['median'], rec['mad'] = round(med, 4), round(mad, 4)
    res = {'show': a.show, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'ref': dict(ref, instances=inst),
           'frames': int(T.shape[1]), 'files': out}
    os.makedirs(a.out, exist_ok=True)
    with gzip.open(os.path.join(a.out, f'stings_{a.show}.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump(res, f, separators=(',', ':'))
    mm = lambda s: f'{int(s) // 60}:{int(s) % 60:02d}'  # noqa: E731
    L = [f"# {a.show}'s sting, found under the voice", '', f"Template: the median of the sting at {', '.join(mm(t) for t in ref['at'])} in {ref['f']} "
         f"(lined up at {', '.join('not used: the file ends' if t is None else mm(t) for t in inst)}), {T.shape[1] / FPS:.1f} s. Each file's twelve best matches, in time order: where, and r (the correlation; other music reaches about 0.5).", '']
    for rec in out:
        if 'error' in rec:
            L.append(f"- {rec['dt']} {rec['f']}: {rec['error']}")
            continue
        top = sorted(rec['peaks'][:12])
        L.append(f"- {rec['dt']} {rec['f']} ({mm(rec['secs'])}): " + ', '.join(f'{mm(t)} r{v:.2f}' for t, v, _z in top))
    with open(os.path.join(a.out, f'stings_{a.show}.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
