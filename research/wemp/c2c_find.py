#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where Art Bell's breaks were in his Coast to Coast AM recordings: his clock, measured (Matt's suggestion of 18 Dec 2026).

The Archive's recordings have their breaks cut out. Each break left bumper music behind, his going out and coming back,
and on the nights where that music lasts, it comes every 18 to 23 minutes of the recording: the bottom of the hour's
break, then the top of the next hour's, in turn, as on Premiere's clock (the clocks survey,
research/library/clocks_c2c.json.gz). So, for each night:
  music   each stretch of music at least 30 seconds long, past the show's opening: a break, at the longest pause in it,
          else its deepest dip, else where the music starts;
  filled  where those leave a gap of one or more breaks (the night's own spacing, else the nights' together), the
          longest stretch of music, at least 6 seconds, within 4 minutes of where a break would be, at the same point.
A night is measured when at least two in three of its breaks are music's, each is 17 to 25 minutes from the next (and the
last as near the end), and no more than 12 in 100 of its seconds are music-like (a recording whose talk the measure
can't tell from music can't be read this way); any other night keeps Coast to Coast AM's clock.

  python3 research/wemp/c2c_find.py [--data DIR] [--json OUT]

prints each night's breaks and the spacing between them; --json writes them, {date: {"breaks": [[second, how], ...],
"measured": true or false}}.

On 18 Dec 2026 (the 18 nights the beta plays and the 6 of the week of 4 January): a break every 20.8 minutes of
recording, the nights together; 7 nights measured (20 Dec 1995, 26 Dec 1996, 17 Dec 1997, 29 Dec 1998, 6 and 8 Jan 1999,
25 Dec 2002), their breaks 18.4 to 23.4 minutes apart. The others keep the clock: on most, too few of the breaks have music that lasts (some, none at all:
23 and 24 Dec 2006's; 14 Dec 1998's last hour has none), and 16 and 31 Dec 1999's and 4 Jan 2000's sound too much like
music throughout or break too often.
"""
import argparse, gzip, json, os, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MUSIC_LEF, MIN_RUN, GAP, JOIN = 22, 6, 4, 20  # low-energy share at most, seconds: a run, the gap in it, between runs
LONG, OPENING, WINDOW = 30, 180, 240  # seconds: a stretch that marks a break, the show's opening, the search either side


def runs(x, minlen=MIN_RUN):
    """Stretches of music: seconds whose low-energy share is low, gaps of up to 4 seconds bridged, stretches within 20
    seconds of each other joined."""
    out, cur, bad = [], None, 0
    for t, v in enumerate(x['lef'] + [None] * (GAP + 1)):
        if v is not None and v <= MUSIC_LEF:
            cur, bad = ([t, t] if cur is None else [cur[0], t]), 0
        elif cur is not None:
            bad += 1
            if bad > GAP:
                if cur[1] - cur[0] + 1 >= minlen:
                    out.append(tuple(cur))
                cur, bad = None, 0
    merged = []
    for a, b in out:
        if merged and a - merged[-1][1] <= JOIN:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def join_in(x, a, b):
    """The break in the music a..b: its longest pause, else its deepest dip of 3 dB or more, else its start."""
    ps = [(e - s, (s + e) / 2) for s, e, *_ in x.get('sil', []) if a + 2 <= s <= b - 2]
    if ps:
        return round(max(ps)[1]), 'pause'
    lv, best = x['lv'], None
    for t in range(a + 3, b - 2):
        w = lv[t - 3:t + 4]
        if len(w) == 7 and all(v is not None for v in w):
            dep = min(st.mean(w[:3]), st.mean(w[4:])) - w[3]
            if best is None or dep > best[0]:
                best = (dep, t)
    return (best[1], 'dip') if best and best[0] >= 3 else (a, 'start')


def spacing(anchors):
    gs = [b - a for a, b in zip(anchors, anchors[1:], strict=False) if 15 * 60 <= b - a <= 26 * 60]
    return st.median(gs) if len(gs) >= 2 else None


def breaks(x, period=None):
    """[(second, how), ...]: the night's breaks, in order."""
    rs = runs(x)
    found = [join_in(x, a, b) + ('music',) for a, b in rs if b - a + 1 >= LONG and b > OPENING]
    keep = []
    for t, how, src in found:  # two within half a spacing: the one at a pause, else the first
        if keep and t - keep[-1][0] < 9 * 60:
            if how == 'pause' and keep[-1][1] != 'pause':
                keep[-1] = (t, how, src)
            continue
        keep.append((t, how, src))
    p = spacing([t for t, *_ in keep]) or period
    if not p:
        return [(t, f'{src}, {how}') for t, how, src in keep]
    out, edges = [], [0] + [t for t, *_ in keep] + [len(x['lv'])]
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        m = round((hi - lo) / p) - 1 if i < len(edges) - 2 else int((hi - lo) / p - 0.3)
        for k in range(1, m + 1):
            want = lo + k * (hi - lo) / (m + 1) if i < len(edges) - 2 else lo + k * p
            near = [(b - a, a, b) for a, b in rs if abs((a + b) / 2 - want) <= WINDOW]
            if near:
                _n, a, b = max(near)
                t, how = join_in(x, a, b)
                out.append((t, f'filled, {how}'))
        if i < len(keep):
            out.append((keep[i][0], f'{keep[i][2]}, {keep[i][1]}'))
    return sorted(out)


def measured(x, bs):
    lef = [v for v in x['lef'] if v is not None]
    if not bs or sum(v <= MUSIC_LEF for v in lef) > 0.12 * len(lef):
        return False
    ts = [t for t, _how in bs] + [len(x['lv'])]
    return 3 * sum(h.startswith('music') for _t, h in bs) >= 2 * len(bs) and all(17 * 60 <= b - a <= 25 * 60 for a, b in zip(ts, ts[1:], strict=False))


def period_of(files):
    """The spacing of the breaks music marks, on all the nights together (seconds), or None."""
    found = [[t for t, how in breaks(x) if how.startswith('music')] for x in files]
    gs = [b - a for ts in found for a, b in zip(ts, ts[1:], strict=False) if 15 * 60 <= b - a <= 26 * 60]
    return st.median(gs) if gs else None


def measured_nights(files):
    """{(item, file): (breaks, seconds)}: each measured night's breaks, seconds into it, and its decoded length (the
    drafts place Coast to Coast AM on them, tools/wemp_draft.py's own_pieces())."""
    period, out = period_of(files), {}
    for x in files:
        bs = breaks(x, period)
        if measured(x, bs):
            out[(x['i'], x['f'])] = ([t for t, _how in bs], x['secs'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'))
    ap.add_argument('--json')
    a = ap.parse_args()
    with gzip.open(os.path.join(a.data, 'clocks_c2c.json.gz'), 'rt', encoding='utf-8') as f:
        files = sorted((x for x in json.load(f)['files'] if 'error' not in x), key=lambda x: x['dt'])
    period = period_of(files)
    hm = lambda s: f'{int(s) // 3600}:{int(s) % 3600 // 60:02d}:{int(s) % 60:02d}'
    print(f'the nights together: a break every {period / 60:.1f} minutes of recording')
    out = {}
    for x in files:
        bs = breaks(x, period)
        ok = measured(x, bs)
        out[x['dt']] = {'breaks': [[t, how] for t, how in bs], 'measured': ok}
        gaps = [f'{(b - a) / 60:.1f}' for (a, _), (b, _) in zip(bs, bs[1:], strict=False)]
        print(f"{x['dt']} {hm(x['secs'])} {'measured' if ok else 'clock   '} {len(bs)} breaks:", ', '.join(f'{hm(t)} ({how})' for t, how in bs),
              '| minutes apart:', ' '.join(gaps))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(out, f, separators=(',', ':'))
            f.write('\n')


if __name__ == '__main__':
    main()
