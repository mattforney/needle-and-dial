#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's shows measured for their clocks: where each show's own breaks fall in its recordings, and what in them isn't
the show (a station's local breaks, its spots), from the beta's days of each show.

Matt's calls of 11 Dec 2026: real clocks can't be had for shows no longer on the air, so measure the recordings and make
our own; and Imus in the Morning's recordings are KCAA's air, its local news, traffic, weather and spots in them, so find
those, for the show to stop and start around them and play only Imus.

Run on GitHub's servers, which can reach the Archive (the library survey's clocks_<show> parts): each file of the show
in research/wemp/clocks_sample.json, downloaded once, decoded to 8 kHz mono and measured:
  lv    its level each second, dBFS, in whole numbers
  lef   each second's share of quiet 20 ms frames (under half the second's mean energy), in percent: talk has many, the
        gaps between syllables, music few (Scheirer and Slaney's low-energy rate)
  sil   its silences: 0.3 s or more under -50 dBFS, or 25 dB under the file's median level: [from, to, its lowest dBFS]
  chg   how much what's playing changes at each second, in whole percent: 1 less the correlation of the sound's make-up
        (its spectrum's shape, log energy in 24 bands from 100 to 3,900 Hz less their mean, so loudness doesn't count)
        over the 3 seconds before and the 3 from it; a song jumping to another changes it at once, a song going on or a
        voice little (Matt's go-ahead of 18 Dec 2026: Hendrie's 1999 joins jump from song to song at one level, which
        lv and lef can't see). 0 where the seconds compared run off the file
  rec   what in it recurs, in another of the show's files or later in itself: [from, to, cluster]. Matched by audio
        fingerprint (Haitsma and Kalker's: 32 bits for each frame of 0.37 s, every 50 ms, from 33 bands between 300 and
        3,400 Hz), so only the same recording heard twice matches: a station's jingles and IDs, a spot that ran all week,
        a show's theme and bumpers; never talk.
  by    which byte each half minute of it starts at, so the radio can play a stretch by its bytes, on its second in every
        browser (tools/mp3_marks.py)
Times are seconds into the file. The fingerprints stay on the machine. research/library/clocks_<show>.json.gz has the
measurements and each cluster's files and length; clocks_<show>.md summarizes them: each file's recurring stretches,
and the minute of the hour where those and the longer silences fall, all files together.

  python3 research/wemp/clocks.py SHOW [--sample FILE] [--local DIR] [--out DIR]

--local DIR reads each file from DIR/<item>/<file> instead of the Archive (a test's). Needs ffmpeg and numpy.
"""
import argparse, collections, gzip, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(ROOT, 'tools'))
import mp3_marks  # noqa: E402  (which byte each half minute starts at)

SR = 8000  # decoded to 8 kHz mono: talk's band, and fast
LV = 800  # level frames: 100 ms
FRAME, HOP, NFFT = 2960, 400, 4096  # fingerprint frames: 0.37 s every 50 ms
FPS = SR / HOP  # fingerprint frames a second
EDGES = np.round(np.geomspace(300, 3400, 34) / SR * NFFT).astype(int)  # 33 bands' FFT bins
KEY = 0xFFFFFF  # the bits looked up: 24 of the 32, so a copy a little out of step still meets its match often
GROUP = 32  # a key shared by more frames than this is too common to say anything (a tone, a hum)
SELF = int(60 * FPS)  # a stretch recurs in its own file only a minute or more later
RUN = int(5 * FPS)  # hits of one alignment this close are one candidate
HITS = 3  # hits a candidate needs
BER = 0.25  # a match: a quarter of the bits or fewer differ, over WIN frames
WIN = int(1.5 * FPS)
SHORTEST = 2.0  # seconds: a shorter match is chance
EXTEND = int(30 * FPS)  # how far past its hits a match is followed at a time
SIL_DB, SIL_REL, SIL_MIN = -50.0, 25.0, 3  # silence: under -50 dBFS, or 25 dB under the median, for 3 level frames
CHG_FRAME, CHG_NFFT, CHG_W = SR // 4, 2048, 3  # what's playing: 0.25 s frames, and the seconds compared either side
CHG_EDGES = np.round(np.geomspace(100, 3900, 25) / SR * CHG_NFFT).astype(int)  # 24 bands' FFT bins
UA = 'needle-and-dial clocks survey (https://github.com/mattforney/needle-and-dial)'


def download(item, name, dest, tries=4):
    """A file from the Archive to dest, streamed; retried on a dropped connection or a busy answer."""
    url = 'https://archive.org/download/' + urllib.parse.quote(item, safe='') + '/' + '/'.join(urllib.parse.quote(p, safe='') for p in name.split('/'))
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120) as r, open(dest, 'wb') as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        return
                    f.write(b)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or k == tries - 1:
                raise
        except OSError:
            if k == tries - 1:
                raise
        time.sleep(10 * (k + 1))


def decode(path):
    """A file's sound, 8 kHz mono, as floats in [-1, 1]."""
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype='<i2').astype(np.float32) / 32768.0


def levels(x):
    """The power of each 100 ms, dBFS."""
    n = len(x) // LV
    X = x[:n * LV].reshape(n, LV)
    return 10 * np.log10(np.einsum('ij,ij->i', X, X) / LV + 1e-10)


def per_second(x):
    """Each second's level (dBFS) and low-energy rate (percent of its 20 ms frames under half its mean energy)."""
    n = len(x) // SR
    X = x[:n * SR].reshape(n, 50, SR // 50)
    e = np.einsum('ijk,ijk->ij', X, X) / (SR // 50)
    lv = 10 * np.log10(e.mean(1) + 1e-10)
    lef = (e < 0.5 * e.mean(1, keepdims=True)).mean(1) * 100
    return np.round(lv).astype(int).tolist(), np.round(lef).astype(int).tolist()


def change(x):
    """How much what's playing changes at each second (the docstring's chg), whole percent."""
    n = len(x) // SR
    out = np.zeros(n)
    if n < 2 * CHG_W + 1:
        return out.astype(int).tolist()
    X = x[:n * SR].reshape(n * 4, CHG_FRAME)
    win = np.hanning(CHG_FRAME).astype(np.float32)
    L = np.empty((len(X), len(CHG_EDGES) - 1))
    for a in range(0, len(X), 4096):
        c = np.cumsum(np.abs(np.fft.rfft(X[a:a + 4096] * win, CHG_NFFT)) ** 2, axis=1)
        L[a:a + 4096] = np.log10(c[:, CHG_EDGES[1:] - 1] - c[:, CHG_EDGES[:-1] - 1] + 1e-9)
    S = L.reshape(n, 4, -1).mean(1)
    C = np.vstack([np.zeros(S.shape[1]), np.cumsum(S - S.mean(1, keepdims=True), axis=0)])
    t = np.arange(CHG_W, n - CHG_W + 1)
    A, B = (C[t] - C[t - CHG_W]) / CHG_W, (C[t + CHG_W] - C[t]) / CHG_W
    A, B = A - A.mean(1, keepdims=True), B - B.mean(1, keepdims=True)
    out[t] = 100 * (1 - (A * B).sum(1) / (np.sqrt((A * A).sum(1) * (B * B).sum(1)) + 1e-12))
    return np.round(out).astype(int).tolist()


def silences(db):
    """Stretches of silence in a file's 100 ms levels: [from, to, lowest dBFS]."""
    thr = max(SIL_DB, float(np.median(db)) - SIL_REL)
    q = np.concatenate([[False], db < thr, [False]])
    d = np.diff(q.astype(np.int8))
    a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
    return [[round(s * LV / SR, 1), round(e * LV / SR, 1), round(float(db[s:e].min()), 1)] for s, e in zip(a, b, strict=True) if e - s >= SIL_MIN]


def fingerprint(x):
    """32 bits for each 0.37 s frame every 50 ms (frame i starts at sample (i + 1) * HOP), and whether it's quiet."""
    if len(x) < FRAME + 2 * HOP:
        return np.zeros(0, np.uint32), np.zeros(0, bool)
    frames = np.lib.stride_tricks.sliding_window_view(x, FRAME)[::HOP]
    win = np.hanning(FRAME).astype(np.float32)
    E = np.empty((len(frames), 33), np.float64)
    quiet = np.empty(len(frames), bool)
    for s in range(0, len(frames), 2048):
        F = frames[s:s + 2048]
        P = np.abs(np.fft.rfft(F * win, NFFT)) ** 2
        c = np.cumsum(P, axis=1)
        E[s:s + len(F)] = c[:, EDGES[1:] - 1] - c[:, EDGES[:-1] - 1]
        quiet[s:s + len(F)] = np.einsum('ij,ij->i', F, F) / FRAME < 1e-5  # under -50 dBFS
    D = E[:, :-1] - E[:, 1:]
    B = (D[1:] - D[:-1]) > 0
    fp = (B.astype(np.uint64) << np.arange(32, dtype=np.uint64)).sum(1).astype(np.uint32)
    return fp, quiet[1:] | quiet[:-1]


def bits(a):
    """How many bits are set in each of an array of uint32."""
    if hasattr(np, 'bitwise_count'):  # numpy 2
        return np.bitwise_count(a).astype(np.int32)
    return np.unpackbits(np.ascontiguousarray(a).view(np.uint8).reshape(-1, 4), axis=1).sum(1).astype(np.int32)


def moving_mean(v, w):
    """The mean of v over w values centred on each, fewer at the ends (no zeros counted in)."""
    c = np.concatenate([[0.0], np.cumsum(v)])
    i = np.arange(len(v))
    lo, hi = np.maximum(0, i - w // 2), np.minimum(len(v), i + w - w // 2)
    return (c[hi] - c[lo]) / (hi - lo)


def candidates(fps, quiet):
    """Alignments where two files (or one, a minute or more apart) share fingerprint keys: (fa, fb, d, from, to) in
    frames of fa, d the offset into fb, each with HITS or more hits within RUN of each other."""
    keys, fid, pos = [], [], []
    for i, (fp, q) in enumerate(zip(fps, quiet, strict=True)):
        p = np.nonzero(~q)[0]
        keys.append(fp[p] & KEY)
        fid.append(np.full(len(p), i, np.int64))
        pos.append(p.astype(np.int64))
    if not keys:
        return []
    k, f, p = np.concatenate(keys), np.concatenate(fid), np.concatenate(pos)
    o = np.argsort(k, kind='stable')
    k, f, p = k[o], f[o], p[o]
    cut = np.nonzero(np.diff(k))[0] + 1
    starts, ends = np.concatenate([[0], cut]), np.concatenate([cut, [len(k)]])
    size = ends - starts
    A, B = [], []
    for n in range(2, GROUP + 1):
        g = starts[size == n]
        if not len(g):
            continue
        idx = g[:, None] + np.arange(n)[None, :]
        i, j = np.triu_indices(n, 1)
        A.append(idx[:, i].ravel())
        B.append(idx[:, j].ravel())
    if not A:
        return []
    a, b = np.concatenate(A), np.concatenate(B)
    fa, pa, fb, pb = f[a], p[a], f[b], p[b]
    swap = (fb < fa) | ((fb == fa) & (pb < pa))  # each pair once, the earlier first
    fa, pa, fb, pb = np.where(swap, fb, fa), np.where(swap, pb, pa), np.where(swap, fa, fb), np.where(swap, pa, pb)
    d = pb - pa
    keep = (fa != fb) | (d >= SELF)
    fa, pa, fb, d = fa[keep], pa[keep], fb[keep], d[keep]
    o = np.lexsort((pa, d, fb, fa))
    fa, pa, fb, d = fa[o], pa[o], fb[o], d[o]
    new = np.concatenate([[True], (fa[1:] != fa[:-1]) | (fb[1:] != fb[:-1]) | (d[1:] != d[:-1]) | (pa[1:] - pa[:-1] > RUN)])
    run = np.cumsum(new) - 1
    count = np.bincount(run)
    first = np.nonzero(new)[0]
    last = np.concatenate([first[1:], [len(pa)]]) - 1
    ok = count >= HITS
    return list(zip(fa[first][ok].tolist(), fb[first][ok].tolist(), d[first][ok].tolist(), pa[first][ok].tolist(), pa[last][ok].tolist(), strict=True))


def follow(fps, fa, fb, d, a0, a1):
    """A candidate followed out to where the match ends: [(from, to)] in frames of fa (to fb at from + d), the best of
    d - 1, d and d + 1 (a copy a fraction of a frame out of step), or none."""
    A, B = fps[fa], fps[fb]
    best = None
    for dd in (d - 1, d, d + 1):
        lo, hi = max(0, a0 - EXTEND, -dd), min(len(A), a1 + 1 + EXTEND, len(B) - dd)
        if hi - lo < WIN:
            continue
        while True:  # follow a match that reaches the window's edge further
            err = bits(A[lo:hi] ^ B[lo + dd:hi + dd]).astype(np.float64) / 32
            sm = moving_mean(err, WIN)
            m = sm < BER
            grow = False
            if m[0] and lo > max(0, -dd):
                lo, grow = max(max(0, -dd), lo - EXTEND), True
            if m[-1] and hi < min(len(A), len(B) - dd):
                hi, grow = min(min(len(A), len(B) - dd), hi + EXTEND), True
            if not grow:
                break
        q = np.concatenate([[False], m, [False]])
        e = np.diff(q.astype(np.int8))
        segs = [(lo + s, lo + t) for s, t in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0], strict=True) if t - s >= SHORTEST * FPS and lo + t > a0 and lo + s <= a1]
        score = sum(t - s for s, t in segs)
        if segs and (best is None or score > best[0]):
            best = (score, dd, segs)
    return (best[1], best[2]) if best else (d, [])


def recurrences(fps, quiet):
    """What recurs in a show's files: for each file, its recurring stretches [from, to, cluster] in seconds, and each
    cluster's files and median length."""
    occ = []  # (file, from, to) in frames
    edges = []
    for fa, fb, d, a0, a1 in candidates(fps, quiet):
        dd, segs = follow(fps, fa, fb, d, a0, a1)
        for s, t in segs:
            occ.append((fa, s, t))
            occ.append((fb, s + dd, t + dd))
            edges.append((len(occ) - 2, len(occ) - 1))
    parent = list(range(len(occ)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j):
        ri, rj = root(i), root(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)

    for i, j in edges:
        join(i, j)
    by_file = collections.defaultdict(list)
    for n, (f, s, t) in enumerate(occ):
        by_file[f].append((s, t, n))
    stretches = {}
    for f, lst in by_file.items():
        lst.sort()
        merged = []
        for s, t, n in lst:  # overlapping occurrences in a file are one stretch, matched however many ways
            if merged and s < merged[-1][1] - 0.5 * min(t - s, merged[-1][1] - merged[-1][0]):
                join(n, merged[-1][2])
                merged[-1][1] = max(merged[-1][1], t)
            else:
                merged.append([s, t, n])
        stretches[f] = merged
    ids, out, files, lens = {}, {}, collections.defaultdict(set), collections.defaultdict(list)
    for f, merged in stretches.items():
        for s, t, n in merged:
            c = ids.setdefault(root(n), len(ids) + 1)
            files[c].add(f)
            lens[c].append((t - s) / FPS)
    for f, merged in stretches.items():
        out[f] = [[round((s + 1) * HOP / SR + FRAME / 2 / SR, 1), round((t + 1) * HOP / SR + FRAME / 2 / SR, 1), ids[root(n)]] for s, t, n in merged]
    clusters = {c: {'files': len(files[c]), 'times': len(lens[c]), 'secs': round(float(np.median(lens[c])), 1)} for c in files}
    return out, clusters


def mmss(s):
    s = int(round(s))
    return f'{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}' if s >= 3600 else f'{s // 60}:{s % 60:02d}'


def markdown(show, files, clusters):
    L = [f"# WEMP's clocks, measured: {show}", '', f'{len(files)} files, {sum(x.get("secs", 0) for x in files) / 3600:.1f} hours, measured by '
         '`research/wemp/clocks.py`. A stretch that recurs is the same recording heard again (a jingle, an ID, a spot, a theme or bumper); '
         'its cluster numbers the recording, and the clusters below say in how many files each is heard.', '']
    big = sorted(clusters.items(), key=lambda kv: (-kv[1]['files'], -kv[1]['times']))[:60]
    L += ['## The recordings that recur most', '', '| Cluster | Files | Times | Seconds |', '|---|---|---|---|']
    L += [f"| {c} | {v['files']} | {v['times']} | {v['secs']} |" for c, v in big]
    hist = collections.Counter()
    shush = collections.Counter()
    for x in files:
        for s, _t, c in x.get('rec', []):
            if clusters[c]['files'] >= 3:
                hist[int(s // 60) % 60] += 1
        for s, t, _db in x.get('sil', []):
            if t - s >= 1.0:
                shush[int(s // 60) % 60] += 1
    L += ['', '## Where in the hour (minutes into each file, mod 60)', '', 'Starts of stretches heard in three files or more, and silences of a second or more, all files together.', '',
          '| Minute | Recurring | Silences |', '|---|---|---|']
    L += [f'| {m:02d} | {hist[m]} | {shush[m]} |' for m in range(60)]
    L += ['', '## Each file', '']
    for x in files:
        if 'error' in x:
            L.append(f"- {x['dt']} {x['f']}: {x['error']}")
            continue
        rec = [r for r in x['rec'] if clusters[r[2]]['files'] >= 2 or clusters[r[2]]['times'] >= 2]
        L.append(f"- {x['dt']} {x['f']} ({mmss(x['secs'])}): " + (', '.join(f'{mmss(s)}–{mmss(t)} #{c}' for s, t, c in rec[:60]) or 'nothing recurs') +
                 (f' … {len(rec) - 60} more' if len(rec) > 60 else '') + f"; {sum(1 for s, t, _ in x['sil'] if t - s >= 1)} silences of 1 s or more")
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('show')
    ap.add_argument('--sample', default=os.path.join(ROOT, 'research', 'wemp', 'clocks_sample.json'))
    ap.add_argument('--local')
    ap.add_argument('--out', default=os.path.join(ROOT, 'research', 'library'))
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        sample = json.load(f)['shows']
    if a.show not in sample:
        sys.exit(f'no show {a.show}: one of {" ".join(sample)}')
    files, fps, quiet = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        for n, s in enumerate(sample[a.show]):
            rec = {'i': s['i'], 'f': s['f'], 'dt': s['dt']}
            t0 = time.time()
            try:
                path = os.path.join(a.local, s['i'], s['f']) if a.local else os.path.join(tmp, 'f')
                if not a.local:
                    download(s['i'], s['f'], path)
                x = decode(path)
                db = levels(x)
                lv, lef = per_second(x)
                fp, q = fingerprint(x)
                rec.update(secs=round(len(x) / SR, 1), lv=lv, lef=lef, sil=silences(db), chg=change(x), by=mp3_marks.marked(path)[0])
                fps.append(fp)
                quiet.append(q)
                del x
            except (OSError, subprocess.CalledProcessError, urllib.error.URLError, ValueError) as e:
                rec['error'] = f'{type(e).__name__}: {str(e)[:200]}'
                fps.append(np.zeros(0, np.uint32))
                quiet.append(np.zeros(0, bool))
            files.append(rec)
            print(f"{n + 1}/{len(sample[a.show])} {s['dt']} {s['f']}: {rec.get('secs', rec.get('error'))} in {time.time() - t0:.0f} s", flush=True)
    t0 = time.time()
    rec, clusters = recurrences(fps, quiet)
    print(f'recurrences: {len(clusters)} clusters in {time.time() - t0:.0f} s', flush=True)
    for i, x in enumerate(files):
        if 'error' not in x:
            x['rec'] = rec.get(i, [])
    out = {'show': a.show, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'files': files,
           'clusters': {str(c): v for c, v in sorted(clusters.items())}}
    os.makedirs(a.out, exist_ok=True)
    with gzip.open(os.path.join(a.out, f'clocks_{a.show}.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(a.out, f'clocks_{a.show}.md'), 'w', encoding='utf-8') as f:
        f.write(markdown(a.show, files, clusters) + '\n')


if __name__ == '__main__':
    main()
