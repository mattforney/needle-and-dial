#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where each half minute of an MP3 starts, in bytes, for the recordings a browser can't find a second in.

840's shows stop for the station's breaks and go on after them, so the radio starts a recording at a second in its middle.
A browser finds that second in an MP3 by the table in its first frame, a hundred marks for the whole file, each to the
nearest 256th of it, or, where there's none, by its size and its bitrate. Where the bitrate varies, or something other
than sound lies between its frames, it lands seconds off, up to a minute in a three-hour tape, and doesn't know it: of
the 395 recordings 840's first four drafted weeks play, Chrome was more than 0.3 s off in 108 (research/kotw/jumps.py,
24 Dec 2026). Shows came back in the middle of a sentence, or of a commercial. That's what Matt heard in KOTW's first
clips (23 Dec).

So the catalog says which bytes each stretch is (by, from give()), and the page asks the Archive for them alone and
finds the frame the second is in (src/page/08-bytes.js), the same in every browser. This makes the marks: it goes through
a recording's frames, each 1,152 samples (576 in the slower formats), so the n-th starts at a time that's known exactly.

A recording is marked when it's measured for its show's clock (marked(), from research/kotw/measure.py and
research/wemp/clocks.py), and a few of its marks are checked against the whole of it decoded (ffmpeg, numpy); where those
are out, every one is, and set right. Those measured before 24 Dec 2026, on GitHub's servers, which can reach the Archive
(library-survey.yml's marks_ parts), into research/library/marks_SHARE.json.gz, {"item/file": its marks}:

  python3 tools/mp3_marks.py SHARE SHARES [--sample FILE] [--local DIR]

Marks are kept as [the first's byte, then how many bytes on each next one is, the last being the end], or, where they're
even, [its byte, minus how many more there are, the bytes they span, how many bytes on the end is]. known() is them all.
"""
import argparse
import glob
import gzip
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'research', 'library')
MARK = 30  # seconds between two marks (src/page/08-bytes.js has the same)
TRUE = 0.05  # seconds a mark may be off

KBPS = {3: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320), 2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)}
HERTZ = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}  # by the header's version: MPEG 1, 2 and 2.5


def frame(b, p):
    """The frame of layer III whose header is at byte p: (its bytes, samples a second, samples in it), or None."""
    if p + 4 > len(b) or b[p] != 0xFF or b[p + 1] & 0xE6 != 0xE2:
        return None
    version, kbps, hertz = b[p + 1] >> 3 & 3, b[p + 2] >> 4, b[p + 2] >> 2 & 3
    if version == 1 or kbps in (0, 15) or hertz == 3:
        return None
    n, freq = 1152 if version == 3 else 576, HERTZ[version][hertz]
    return n // 8 * KBPS[3 if version == 3 else 2][kbps] * 1000 // freq + (b[p + 2] >> 1 & 1), freq, n


def tagged(b, p, size):
    """What a first frame that's no sound says: (its kind, its table of a hundred marks or None, the frames and the bytes
    it counts, the samples a player leaves out at the start), or None for a frame of sound."""
    head = bytes(b[p:p + size])
    for kind in (b'Xing', b'Info'):
        at = head.find(kind, 4, 48)
        if at > 0:
            flags, u = int.from_bytes(head[at + 4:at + 8], 'big'), at + 8
            read = []
            for bit in (1, 2):
                read.append(int.from_bytes(head[u:u + 4], 'big') if flags & bit else None)
                u += 4 if flags & bit else 0
            table = list(head[u:u + 100]) if flags & 4 else None
            u += (100 if flags & 4 else 0) + (4 if flags & 8 else 0)
            delay = (head[u + 21] << 4 | head[u + 22] >> 4) + 529 if len(head) > u + 23 and head[u:u + 4].strip(b'\0') else 0
            return kind.decode(), table, read[0], read[1], delay
    return ('VBRI', None, None, None, 0) if head[36:40] == b'VBRI' else None


def frames(b):
    """A recording's frames of sound: (the byte each starts at, how long one lasts, when the first starts, its first
    frame's tag, or None). Whatever lies between two is passed over, as a player passes over it."""
    p = 0
    while b[p:p + 3] == b'ID3':
        p += 10 + (b[p + 6] << 21 | b[p + 7] << 14 | b[p + 8] << 7 | b[p + 9])
    starts, first, tag = [], None, None
    while p < len(b) - 4:
        f = frame(b, p)
        if f is None or (first and f[1:] != first[1:]):
            # not a frame, or not one of this recording's: the next that is, with another right after it
            p = b.find(b'\xff', p + 1)
            while p >= 0:
                f = frame(b, p)
                if f and (first is None or f[1:] == first[1:]) and (p + f[0] >= len(b) - 4 or (then := frame(b, p + f[0])) and then[1:] == f[1:]):
                    break
                p = b.find(b'\xff', p + 1)
            if p < 0:
                break
        if first is None:
            first, tag = f, tagged(b, p, f[0])
            if tag:
                p += f[0]
                continue
        if p + f[0] > len(b):
            break  # its last frame, cut off
        starts.append(p)
        p += f[0]
    if not starts:
        raise ValueError('no sound of an MP3 in it')
    starts.append(min(p, len(b)) if p >= 0 else len(b))
    return starts, first[2] / first[1], -(tag[4] if tag else 0) / first[1], tag


def marks(b):
    """A recording's marks, one each MARK seconds and its end, as bytes from its start; and how far off a browser's jump
    into it can land, in seconds."""
    starts, long, zero, tag = frames(b)
    n = len(starts) - 1
    secs = zero + n * long
    whole = max(1, math.ceil((secs - long) / MARK))  # no mark within a frame of its end: that one is the end
    at = [starts[min(n - 1, max(0, round((k * MARK - zero) / long)))] for k in range(whole)] + [starts[n]]
    head, size, table = starts[0], len(b), tag[1] if tag and tag[0] == 'Xing' else None  # an Info tag's is of a steady bitrate
    worst = 0.0
    for k in range(1, 100):  # the byte Chrome goes to for a hundredth of it, and the second that's really there
        t, p = secs * k / 100, head + (table[k] / 256 * (tag[3] or size - head) if table else (size - head) * k / 100)
        lo, hi = 0, n  # the frame at byte p
        while lo < hi:
            mid = (lo + hi) // 2
            lo, hi = (mid + 1, hi) if starts[mid] < p else (lo, mid)
        worst = max(worst, abs(zero + lo * long - t))
    return at, round(worst, 1)


def packed(at, frame_bytes):
    """Marks as they're kept: the first, then how far on each next one is; or, where each is within a frame of where it
    would be if they were even, the first, minus how many more there are, and the bytes they span. The last, the end of the
    recording, isn't a whole half minute on, and stands apart in both."""
    n, span = len(at) - 2, at[-2] - at[0]
    if n > 2 and all(abs(at[0] + span * k / n - p) <= frame_bytes for k, p in enumerate(at[:-1])):
        return [at[0], -n, span, at[-1] - at[-2]]
    return [at[0], *(q - p for p, q in zip(at, at[1:], strict=False))]


def by_bytes(kept, a, b):
    """A stretch of a recording from second a to second b, for the catalog (by): [the number of the mark at or before a,
    its byte, how many bytes on each next one is, to the one at or after b], or, where they're even, [its number, its byte,
    minus how many more there are, the bytes they span]. kept: its marks as they're kept."""
    first = int(max(0, a - 0.3) // MARK)  # a little sooner: a frame's sound can lie in part in the few before it
    if len(kept) > 1 and kept[1] < 0:
        n, span, rest = -kept[1], *kept[2:]
        last, at = min(n, math.ceil(b / MARK)), lambda k: kept[0] + round(span * k / n)
        return [first, at(first), -(last - first), at(last) - at(first)] if last > first and b <= n * MARK else [first, at(first), *(at(k + 1) - at(k) for k in range(first, n)), rest]
    last = min(len(kept) - 1, math.ceil(b / MARK))
    return [first, sum(kept[:first + 1]), *kept[first + 1:last + 1]]


def give(slots, marked, most=math.inf):
    """Gives each piece of a week's slots, as the catalog has them, the bytes it's loaded by (by): those of recordings that
    are marked, but one played whole on its own points (due), which nothing stops, and any longer than `most` seconds."""
    for p in (p for s in slots for p in s['p']):
        file, secs, _, *cut = p['e'].split('|')
        a, b = map(float, cut or (0, secs))
        kept = marked.get(f"{p['i']}/{file}")
        if kept and b - a <= most and (a > 0 or b < float(secs) - 2 or 'due' not in p):
            p['by'] = by_bytes(kept, a, b)


def measured(data=DATA):
    """Every recording measured for a show's clock, as it was written down."""
    for path in sorted(p for kind in ('clocks', 'kotwclocks', 'wemptalk') for p in glob.glob(os.path.join(data, kind + '_*.json.gz'))):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            yield from (x for x in json.load(f)['files'] if 'error' not in x)


def known(data=DATA):
    """The recordings marked so far: {'item/file': their marks as they're kept}."""
    out = {}
    for path in sorted(glob.glob(os.path.join(data, 'marks_*.json.gz'))):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            out.update(json.load(f))
    return out | {f"{x['i']}/{x['f']}": x['by'] for x in measured(data) if x.get('by')}


def checked(path, b, at):
    """The marks as they are by the whole recording decoded, how far the worst was out before and after, and its seconds: a
    few of them looked at, or, where those are out, every one, each moved to the frame its sound is in."""
    sys.path.insert(0, os.path.join(ROOT, 'research', 'kotw'))
    import jumps  # noqa: PLC0415  (numpy, which only this needs)
    whole, (starts, long, _, _) = jumps.pcm(jumps.ffmpeg('-i', path)), frames(b)

    def off(k, p):
        """How much later in the recording than mark k the sound at byte p is; None where it can't be told."""
        r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'mp3', '-i', '-', '-ac', '1', '-ar', str(jumps.SR), '-f', 's16le', '-'], input=b[p:at[k + 1]], capture_output=True, check=False)
        got = jumps.find(whole, jumps.pcm(r.stdout)[jumps.SR:9 * jumps.SR], k * MARK + 1, (2, jumps.NEAR, jumps.FAR))  # right there first: a show can have the same sound twice
        return None if got is None else round(got - k * MARK - 1, 3)

    few = sorted({round((len(at) - 2) * x / 8) for x in range(8)})
    was = worst = max((x for k in few if (x := off(k, at[k])) is not None), key=abs, default=None)
    if was is not None and abs(was) > TRUE:
        at, moved, index = list(at), 0, {p: n for n, p in enumerate(starts)}
        for k in range(len(at) - 1):
            late = off(k, at[k])
            moved = moved if late is None else round(late / long)  # nothing to tell by, a silence: as the one before it
            at[k] = starts[min(len(starts) - 1, max(0, index[at[k]] - moved))]
        worst = max((x for k in few if (x := off(k, at[k])) is not None), key=abs, default=None)
    return at, was, worst, len(whole) / jumps.SR


def marked(path):
    """A recording's marks as they're kept, or None where they can't be made or can't be right, and how they came out. It
    never fails: a recording without them is measured all the same, and played from its own file."""
    try:
        with open(path, 'rb') as f:
            b = f.read()
        at, off = marks(b)
        at, was, worst, secs = checked(path, b, at)
        good, kept = worst is not None and abs(worst) <= 2 * TRUE, packed(at, max(frame(b, p)[0] for p in at[:-1]))
    except Exception as e:  # noqa: BLE001  (whatever it is, the recording's clock is worth having)
        return None, f'no marks: {type(e).__name__}: {str(e)[:200]}'
    return kept if good else None, (f'{len(at) - 1} marks{", even" if kept[1] < 0 else ""}, {secs:.0f} s; a browser\'s jump is off by up to {off} s, a mark by {worst}'
                                    f'{f", {was} before" if was != worst else ""}{"" if good else ", which is no use"}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('share', type=int)
    ap.add_argument('shares', type=int)
    ap.add_argument('--sample', help='the recordings, [{"i": item, "f": file, "secs": its length}]; those measured and not marked yet without it')
    ap.add_argument('--local', help='a directory of the recordings, item/file, in place of the Archive')
    a = ap.parse_args()
    if a.sample:
        with open(a.sample, encoding='utf-8') as f:
            sample = json.load(f)
    else:
        done = known()
        sample = list({key: x for x in measured() if (key := f"{x['i']}/{x['f']}") not in done}.values())
    sample.sort(key=lambda x: (-x.get('secs', 0), x['i'], x['f']))
    todo, load = [[] for _ in range(a.shares)], [0] * a.shares  # the longest first, each to the share with least
    for x in sample:
        k = load.index(min(load))
        todo[k].append(x)
        load[k] += x.get('secs', 0) + 120
    found, wrong = {}, 0
    for x in todo[a.share - 1]:
        t, key = time.time(), f"{x['i']}/{x['f']}"
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(a.local, x['i'], x['f']) if a.local else os.path.join(d, 'a.mp3')
            try:
                if not a.local:
                    subprocess.run(['curl', '-sSfL', '--retry', '4', '--retry-all-errors', '--max-time', '900', '-A', 'radio-program-survey/1.0', '-o', path,
                                    f"https://archive.org/download/{urllib.parse.quote(x['i'])}/{urllib.parse.quote(x['f'])}"], check=True)
                m, said = marked(path)
            except Exception as e:  # noqa: BLE001  (one recording lost isn't the share)
                print(f'{key}: {str(e)[:200]}', flush=True)
                wrong += 1
                continue
        print(f'{key}: {said}; {time.time() - t:.0f} s', flush=True)
        wrong += m is None
        if m:
            found[key] = m
    out = os.path.join(DATA, f'marks_{a.share}.json.gz')
    if os.path.exists(out):  # with those of the rounds before
        with gzip.open(out, 'rt', encoding='utf-8') as f:
            found = json.load(f) | found
    with open(out, 'wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as f:
        f.write(json.dumps(dict(sorted(found.items())), ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    print(f'{len(found)} recordings marked, {wrong} not', flush=True)


if __name__ == '__main__':
    main()
