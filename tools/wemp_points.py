#!/usr/bin/env python3
"""A show on its own points: its recordings cut where its own breaks were, each piece due, in seconds after the start
of its slot, where the show came back (src/engine/06-talk.js, "A show on its own points").

Matt's call of 11 Dec 2026: real clocks can't be had for shows long off the air, so measure the recordings and make
our own; the engine's change approved 12 Dec. Rush Limbaugh's first (Matt's notes of 12 Dec 2026). The Archive has his
show as his website's podcast, an hour a file, the breaks cut out, but his going-to-commercial sting is still in it
under his voice. research/wemp/stings.py found it in every file of the beta's days (research/library/stings_<show>
.json.gz, each file's best matches: the sting at r 0.55 to 0.86, nothing else above 0.25). An hour's file has it five
times, at each of his four breaks and closing the hour at the file's end (2005's second hour of 23 Dec four times).
Where a sting ends, his segment ended and a break began, so each stretch between two is a segment of his, played whole,
and the breaks go between them, his hour on the air as Matt remembers it:
  - the top of the hour's break, the news and spots, to :06;
  - his first segment from :06, then a break that floated;
  - the segment that ends with the sting nearest 19 minutes into the hour's file ends at :29:30, before the hard
    break for the affiliates' news at :30;
  - the segments after it, the hour's last ending at :59, about a minute before the top of the hour.
The breaks on either side of :30 are each alike, as long as the talk around them leaves (in his 2009 hours about 4:30
before it and 3:50 after); a break is a minute at least, so an hour whose talk the hour can't hold runs on into the next
top of the hour, where the engine stops it for the legal ID and the liner and goes on.

A slot's hour with no file of its own plays the day's first hours again, from the top, on their points.

Art Bell's Midnight in the Desert (Matt's call of 12 Dec 2026, Sunday 10 PM to 1 AM): its Archive recordings are the
three-hour show with the ads cut out, but his bumper music still in where each break was (research/wemp/clocks.py's
low-energy rate a second, under MUSIC_LEF for MUSIC_MIN seconds or more: in the nine of late 2015, music about 45 and
93 minutes in, where his hours turned, and between). night() makes its points: each hour of the show an hour of the
slot, from where its hour turns (seams_from: the break nearest each third of the recording, its music or a bumper or ID
it plays again; else the pause nearest the third), cut in three at its own breaks (the nearest each third of the hour,
within MARK_NEAR; else the pause nearest it), laid
out as an hour with no hard break: from :06, the last ending at :59, the two breaks between alike. A cut falls where
the music starts, so the music opens the segment after the break, as bumper music did.
"""
import gzip, json, os

TOP_BACK = 360  # the show comes back from the top of the hour's break at :06
HARD_END, LAST_END = 1770, 3540  # the segment before the hard break ends at :29:30, the hour's last at :59
HARD_AT, HARD_NEAR = 1140, 150  # the hard break's sting: the one nearest 19:00 into the hour's file, within 2:30 of it
R_MIN = 0.4  # a match this good is the sting
EDGE = 8  # a sting ending this near a file's start or end makes no break (the one closing the hour ends with the file)
MIN_BREAK = 60
HOUR = 3600
FPS = 8000 / 256  # research/wemp/stings.py's frames a second


def load(data_dir, show):
    """A show's stings, {(item, file): (seconds, peaks)}, and the sting's length in seconds; None without the survey."""
    path = os.path.join(data_dir, f'stings_{show}.json.gz')
    if not os.path.exists(path):
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        d = json.load(f)
    return {(r['i'], r['f']): (r['secs'], r['peaks']) for r in d['files'] if 'peaks' in r}, d['frames'] / FPS


def cuts(peaks, secs, length):
    """Where a file's segments end, seconds into it: each sting's end (its match's start and the sting's length), then
    the file's own end."""
    ends = sorted(round(t + length, 1) for t, r, *_ in peaks if r >= R_MIN)
    return [c for c in ends if EDGE <= c <= secs - EDGE] + [round(secs, 1)]


def hard_of(ends, length):
    """The segment the hard break follows: the index of the end nearest HARD_AT's sting, within HARD_NEAR; or None."""
    near = [(abs(c - length - HARD_AT), i) for i, c in enumerate(ends[:-1]) if abs(c - length - HARD_AT) <= HARD_NEAR]
    return min(near)[1] if near else None


def hour_dues(lens, hard):
    """Each segment's due, seconds after the top of its hour: lens the segments' lengths in order, hard the index of the
    one the hard break follows, or None (then the hour's last ends at :59, the breaks alike)."""
    groups = [(0, hard + 1, HARD_END), (hard + 1, len(lens), LAST_END)] if hard is not None else [(0, len(lens), LAST_END)]
    due, t = [], float(TOP_BACK)
    for g, (i, j, end) in enumerate(groups):
        if i >= j:
            continue
        gaps = (j - i - 1) + (1 if g else 0)  # the breaks before this group's segments: between them, and the hard one
        gap = max(MIN_BREAK, (end - t - sum(lens[i:j])) / gaps) if gaps else 0
        for k in range(i, j):
            if k > i or g:
                t += gap
            due.append(round(t))
            t += lens[k]
    return due


PARTS = 3  # a night's show hour in three segments
MUSIC_LEF, MUSIC_GAP, MUSIC_MIN, MUSIC_JOIN = 18, 2, 8, 30  # music: seconds under 18% low-energy frames, through gaps of 2 s,
# 8 s or more, joined where 30 s or less apart
MARK_NEAR = 360  # a segment ends at the show's own break within six minutes of its place ...
EDGE_MIN = 300  # ... but not within five minutes of its hour's start or end, or of the hour's other cut
SEAM_WINDOW = (300, 180)  # an hour turns at the music at most five minutes before its third of the recording, three after
PAUSE_NEAR = 90  # a segment's end moves to the pause nearest its place, within this many seconds (research/wemp/clocks.py
# measures a pause, under -50 dBFS or 25 dB under the file's median, for a third of a second or more)


def snap(at, pauses, near=PAUSE_NEAR):
    """The middle of the pause nearest at, within near seconds of it, else at: pauses [from, to, ...] in seconds."""
    mids = [(abs((a + b) / 2 - at), (a + b) / 2) for a, b, *_ in pauses or () if abs((a + b) / 2 - at) <= near]
    return round(min(mids)[1] if mids else at, 1)


def music(lef):
    """Where a recording's music is, from its low-energy rate a second (research/wemp/clocks.py's lef, percent):
    [start, end) in seconds: runs through gaps of MUSIC_GAP, MUSIC_MIN or longer, joined where MUSIC_JOIN or less apart."""
    runs, cur, last = [], None, None
    for t, v in enumerate(list(lef) + [None] * (MUSIC_GAP + 1)):
        if v is not None and v < MUSIC_LEF:
            cur, last = (t if cur is None else cur), t
        elif cur is not None and t - last > MUSIC_GAP:
            if last + 1 - cur >= MUSIC_MIN:
                if runs and cur - runs[-1][1] <= MUSIC_JOIN:
                    runs[-1][1] = last + 1
                else:
                    runs.append([cur, last + 1])
            cur = None
    return [tuple(r) for r in runs]


def seams_from(blocks, secs, hours=3, pauses=()):
    """Where each hour of a night's show begins in its recording: at the start of the break (music, a bumper) nearest
    each of its thirds within SEAM_WINDOW, else at the pause nearest the third. Returns the seams and how many were heard."""
    seams, heard = [0.0], 0
    for h in range(1, hours):
        at = secs * h / hours
        near = [a for a, _b in blocks if -SEAM_WINDOW[0] <= a - at <= SEAM_WINDOW[1]]
        heard += bool(near)
        seams.append(float(min(near, key=lambda a: abs(a - at))) if near else snap(at, pauses))
    return seams, heard


def night(item, f, secs, title, seams=None, pauses=(), hours=3, marks=()):
    """A night's show on its own points, one recording of it an hour of the show to an hour of the slot: seams where
    its hours begin, seconds into it (measured; else even), each hour cut in PARTS at its own breaks nearest their
    places (marks, seconds into it), else at its pauses, each segment due as hour_dues lays out an hour with no hard
    break. Returns the catalog's pieces, due from the slot's start."""
    starts = list(seams) if seams else [secs * h / hours for h in range(hours)]
    ends = starts[1:] + [secs]
    out = []
    for h, (a, b) in enumerate(zip(starts, ends, strict=True)):
        cuts = []
        for k in range(1, PARTS):
            at = a + (b - a) * k / PARTS
            ok = [m for m in marks if abs(m - at) <= MARK_NEAR and min(m - a, b - m) >= EDGE_MIN and all(abs(m - c) >= EDGE_MIN for c in cuts)]
            cuts.append(round(float(min(ok, key=lambda m: abs(m - at))), 1) if ok else snap(at, pauses))
        cuts = sorted(cuts) + [round(b, 1)]
        lens, x = [], a
        for c in cuts:
            lens.append(c - x)
            x = c
        x = a
        for c, d in zip(cuts, hour_dues(lens, None), strict=True):
            out.append({'i': item, 'e': f'{f}|{round(secs)}|{title}|{num(round(x, 1))}|{num(c)}', 'due': h * HOUR + d})
            x = c
    return out


def num(x):
    """A position for a piece's line: whole seconds bare, else a tenth."""
    return str(int(x)) if float(x) == int(x) else f'{x:.1f}'


def pieces(item, files, stings, hours):
    """A day's recordings on the show's own points, as the catalog's pieces: files [(file, seconds, title)] the day's,
    an hour each, in order; stings what load() gives; hours the slot's. Each piece is a segment, "file|seconds|title|
    from|to" from item, due seconds after the slot's start. None if a file's stings weren't measured."""
    if not files or not stings:
        return None
    found, length = stings
    out = []
    for h in range(hours):
        n = h % len(files)
        f, secs, title = files[n]
        got = found.get((item, f))
        if not got:
            return None
        end = min(got[0], secs)
        ends = cuts(got[1], end, length)
        lens, a = [], 0.0
        for c in ends:
            lens.append(c - a)
            a = c
        dues = hour_dues(lens, hard_of(ends, length))
        t = title + (' (again, from the top)' if h >= len(files) else '')
        a = 0.0
        for c, d in zip(ends, dues, strict=True):
            out.append({'i': item, 'e': f'{f}|{round(secs)}|{t}|{num(a)}|{num(c)}', 'due': h * HOUR + d})
            a = c
    return out
