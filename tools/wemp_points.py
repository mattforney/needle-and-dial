#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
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

Imus in the Morning (Matt's notes of 13 Dec 2026): its Archive recordings are KCAA's air, the station's news, traffic,
weather and spots in among the show. kcaa_labels() learns from Matt's calls on two mornings which recurring stretches
are KCAA's and which Imus's, kcaa_cuts() cuts each morning's KCAA, and cut_pieces() plays what's left due where it was.

Heather Wade's nights (Matt's notes of 13 and 16 Dec 2026): her breaks' commercials come in pods that recur from night to
night; pods_model() takes the pods from Matt's calls, pods_cuts() cuts the breaks he heard as he called them and lays the
pods over the others by loudness. Her Midnight in the Desert (his notes of 17 Dec 2026): the recording has her breaks cut
out, each a join where her bumper music going out is cut to the music coming back; joined() puts it on its own points
from the joins he heard, two segments an hour, laid out as night() lays an hour.

RM World Travel (Matt's notes of 17 Dec 2026): an hour a file (45:36), its three breaks of commercials at the same
seconds every week and a fourth cut out of the recording; pods_cuts() finds the commercials he cut in each Saturday's
hours, hour_points() lays an hour out on its own points.

Any show whose recordings have been listened through (24 Dec 2026): a show stops only where it takes a break itself, never
in the middle of a sentence or a song (Matt's marks on KOTW's clips, 23 and 24 Dec 2026), and of 56 of WEMP's stops 22
did. research/wemp/breaks.json has each recording's own breaks, from its last word before one to its first sound after it,
as checked with the voice and the music taken apart; on_breaks() lays a day out on them, whatever show it is.
"""
import datetime, gzip, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BREAKS = os.path.join(ROOT, 'research', 'wemp', 'breaks.json')  # each recording's own breaks, as checked
TOP_BACK = 360  # the show comes back from the top of the hour's break at :06
HARD_END, LAST_END = 1770, 3540  # the segment before the hard break ends at :29:30, the hour's last at :59
HARD_AT, HARD_NEAR = 1140, 150  # the hard break's sting: the one nearest 19:00 into the hour's file, within 2:30 of it
R_MIN = 0.4  # a match this good is the sting
EDGE = 8  # a sting ending this near a file's start or end makes no break (the one closing the hour ends with the file)
MIN_BREAK = 60
HOUR = 3600
AGAIN = ' (again, from the top)'  # what a piece's title says where the slot plays the show again
# A show that starts over once each of its days has aired, and the fewest weeks between a day's two airings. Anyone may play
# only 29 of Gordon Deal's weekday mornings, and the Archive has no other show for his hour (Matt's call of 25 Dec 2026).
OVER = {'deal': 4}
FPS = 8000 / 256  # research/wemp/stings.py's frames a second


def aired(path, monday, sunday_show):
    """What a catalog in catalog/wemp.json's form already holds before the week of `monday` (a date), taken as aired, so
    a week is drafted from what aired before it (tools/wemp_week.py): (used, sunday). used: {show: {date: week}}, the
    days of each show the weeks before have played, each with the Monday of the last week that played it; sunday: the
    date of the show `sunday_show` that the week before played on its Sunday night (the latest of its slots from Sunday
    on), whose next hour opens this week, '' if that week played none, None if the catalog doesn't hold that week. No
    path, or no file there, holds nothing."""
    if not path or not os.path.exists(path):
        return {}, None
    with open(path, encoding='utf-8') as f:
        weeks = json.load(f).get('weeks') or {}
    used, mon = {}, monday.isoformat()
    for wk, slots in sorted(weeks.items()):
        if wk < mon:
            for s in slots:
                if s.get('dt'):
                    used.setdefault(s['sh'], {})[s['dt']] = wk
    prev = weeks.get((monday - datetime.timedelta(days=7)).isoformat())
    if prev is None:
        return used, None
    sun = [s for s in prev if s['sh'] == sunday_show and s['a'] >= 6 * 86400 and s.get('dt')]
    return used, (max(sun, key=lambda s: s['a'])['dt'] if sun else '')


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


def joined(item, f, secs, title, joins, hours, per_hour=2):
    """A recording with the show's breaks cut out, on its own points from where Matt heard each break (joins, seconds
    into it): an hour of the show to an hour of the slot (hours, the slot's), its hours turning at every per_hour-th
    join, each segment ending at a join or the recording's end, laid out as hour_dues lays an hour with no hard break
    (from :06, the last ending at :59, the breaks between alike); a slot's hour past the show's plays its first again,
    from the top. None unless the joins make whole hours. Returns the catalog's pieces, due from the slot's start."""
    joins = sorted(float(j) for j in joins)
    if not joins or (len(joins) + 1) % per_hour or joins[-1] >= secs:
        return None
    ends = joins + [round(float(secs), 1)]
    n = len(ends) // per_hour
    out = []
    for h in range(hours):
        k = h % n
        seg = ends[k * per_hour:(k + 1) * per_hour]
        a = ends[k * per_hour - 1] if k else 0.0
        t = title + (AGAIN if h >= n else '')
        lens, x = [], a
        for c in seg:
            lens.append(c - x)
            x = c
        x = a
        for c, d in zip(seg, hour_dues(lens, None), strict=True):
            out.append({'i': item, 'e': f'{f}|{round(secs)}|{t}|{num(round(x, 1))}|{num(c)}', 'due': h * HOUR + d})
            x = c
    return out


def hour_points(item, f, secs, title, cut, joins, h):
    """An hour of a show in a file of its own (RM World Travel's) on its own points in hour h of the slot: the stretches
    cut leaves, the first from :06 and each due where it was after it, but for the breaks cut out of the recording
    (joins, seconds into it, where Matt heard them), which take what the hour lacks, alike, so its last stretch ends at
    :59. A cut from the file's start trims it: the hour opens at :06 with what follows (29 Dec 1999's Hendrie, whose
    first three minutes are off the air). The catalog's pieces."""
    joins = sorted(float(j) for j in joins or [] if 0 < j < secs)
    kept = kept_of(cut or [], secs)
    lead = kept[0][0] if kept and any(c0 <= 0 for c0, _c1 in cut or []) else 0.0
    pieces = []
    for a, b in kept:
        for j in joins:
            if a < j < b:
                pieces.append((a, j))
                a = j
        pieces.append((a, b))
    share = max(0.0, LAST_END - TOP_BACK - (secs - lead)) / len(joins) if joins else 0.0
    return [{'i': item, 'e': f'{f}|{round(secs)}|{title}|{num(round(a, 1))}|{num(round(b, 1))}',
             'due': round(h * HOUR + TOP_BACK + a - lead + share * sum(1 for j in joins if j <= a))} for a, b in pieces]


TALK = 2620  # seconds of a night's show an hour of the slot holds, about, as Coast to Coast AM's own clock left it
HALF, HALF_NEEDS = (1790, 1845), 200  # a break has the half hour's news if it's on before :31 and this long from :29:50 (src/engine/06-talk.js)
ON_TIME, SHORT = 1800, 90  # the talk before it ends by the half hour (Matt's note of 25 Dec 2026, on one that ran 40 seconds past it) where that leaves no break under this
LONGEST = 720  # seconds: no break is stretched past this for the half hour's news, or left longer in a recording of a station's own air


def load_breaks(path=BREAKS):
    """Each recording's own breaks, as checked: {(item, file): (seconds, [[stop, return], ...])}, how long it is and where it
    stops and comes back, seconds into it, one from 0 or to its end where it opens or closes on something else. {} without
    the file."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return {(i, fn): (v['d'], v['set']) for i, fs in json.load(f).items() if i != '_' for fn, v in fs.items()}


def dues_of(lens, news=True):
    """Each segment's due in its hour, from :06 to :59, its breaks and the top of the hour's after it as near alike as they
    come with one of them at the half hour, where its news goes, the talk before it over by ON_TIME where it can be; whatever
    the talk leaves where there's no room for that, or where it would take a break longer than LONGEST. None is shorter than
    MIN_BREAK, the hour running over. An hour with little talk ends sooner than :59, so that the top of the hour's break takes
    its share. With news False the half hour isn't looked to."""
    n, talk = len(lens) - 1, sum(lens)
    if n < 1:
        return [TOP_BACK] * len(lens)
    least_top = HOUR + TOP_BACK - LAST_END
    even = max(MIN_BREAK, min((HOUR - talk - least_top) / n, (HOUR - talk) / (n + 1)))
    want = max(even, least_top)  # and of the top of the hour's
    best = (True, float('inf'), [even] * n)
    for k in range(n if news else 0):  # the break after segment k at the half hour: those before it alike, and those after it
        after = n - k - 1
        for before in range(MIN_BREAK, HOUR, 10) if k else (0,):
            end = TOP_BACK + sum(lens[:k + 1]) + k * before
            if end > HALF[1]:
                break
            for half in range(int(-(-(max(HALF[0] - end, 0) + HALF_NEEDS) // 10)) * 10, HOUR, 10):
                left = HOUR - talk - k * before - half  # for the breaks after it and the top of the hour's
                if left < least_top + after * MIN_BREAK or half > max(LONGEST, even + 10):
                    break
                each = max(MIN_BREAK, min((even + left - want) / (1 + after), (left - least_top) / after)) if after else 0
                cost = k * (before - even) ** 2 + (half - even) ** 2 + after * (each - even) ** 2 + (left - after * each - want) ** 2
                gaps = [before] * k + [half] + [each] * after
                best = min(best, (end > ON_TIME or min(gaps) < SHORT, cost, gaps))
    due = [float(TOP_BACK)]
    for length, gap in zip(lens, best[2], strict=False):
        due.append(due[-1] + length + gap)
    return [round(d) for d in due]


def in_hours(lens, hours):
    """A night's segments shared out to its slot's hours, in order, and again from the top once it's over: each hour as near
    TALK as they come, none more than an hour takes with its breaks, and the night's end not lost if the hours can hold it.
    [[index, ...], ...], an index past the last segment's one heard again. None where a segment is too long for an hour."""
    most, n = LAST_END - TOP_BACK, len(lens)
    again = lens * (1 + hours * (most // max(1, int(sum(lens))) + 1))
    best = {0: (0.0, [])}  # segments used: (the cost, each hour's)
    for _ in range(hours):
        then = {}
        for i, (cost, had) in best.items():
            for j in range(i + 1, len(again) + 1):
                talk = sum(again[i:j])
                if talk + MIN_BREAK * (j - i - 1) > most:
                    break
                new = cost + (talk - TALK) ** 2
                if j not in then or new < then[j][0]:
                    then[j] = (new, [*had, list(range(i, j))])
        best = then
    if not best:
        return None
    lost = lambda j: min(sum(lens[j:]), TALK) if j < n else 0  # noqa: E731  (of the night's own end; a night far longer than its slot loses it anyway)
    return min((cost + lost(j) ** 2, had) for j, (cost, had) in best.items())[1]


def on_breaks(files, breaks, hours):
    """A day's recordings stopped only at the show's own breaks: files [(item, file, title)] in order, an hour of the show
    each, or one that is the whole of it; breaks as load_breaks() gives them; hours the slot's. An hour of the show to an hour
    of the slot, laid out by dues_of(); the slot's hours past the show's play it again, from the top. The catalog's pieces,
    or None where a recording's breaks haven't been checked, or leave a segment longer than an hour holds."""
    if not files or any((i, f) not in breaks for i, f, _title in files):
        return None
    kept = [[(i, f, secs, t, a, b) for a, b in kept_of(cut, secs)] for i, f, t in files for secs, cut in [breaks[i, f]]]
    if len(files) == 1 and hours > 1:
        night = kept[0]
        shared = in_hours([b - a for *_, a, b in night], hours)
        if not shared:
            return None
        plays = [[(night[k % len(night)], k >= len(night)) for k in group] for group in shared]
    else:
        plays = [[(x, h >= len(kept)) for x in kept[h % len(kept)]] for h in range(hours)]
    out = []
    for h, hour in enumerate(plays):
        for ((i, f, secs, t, a, b), again), due in zip(hour, dues_of([x[5] - x[4] for x, _ in hour]), strict=True):
            out.append({'i': i, 'e': f"{f}|{round(secs)}|{t}{AGAIN if again else ''}|{exact(a)}|{exact(b)}", 'due': h * HOUR + due})
    return out


IN_TIME = ('imus', 'nye')  # a station's air as it was, its breaks in it: what's left once they're cut keeps its place in the hour (spaced())
NIGHT_OF = {'mitdbell': 3}  # a night split between two slots, Sunday's from 10 PM and Monday's first hour: its hours


def spaced(pieces):
    """A recording's pieces at their own times in the hour (cut_pieces()), as they are, or, where a break between two would last
    longer than LONGEST, as where the station had half an hour of its own news and talk, each hour's own pieces with its
    breaks alike."""
    lens = [b - a for p in pieces for a, b in [map(float, p['e'].split('|')[3:5])]]
    if all(q['due'] - p['due'] - long <= LONGEST for p, q, long in zip(pieces, pieces[1:], lens, strict=False)):
        return pieces
    out = []
    for h in sorted({p['due'] // HOUR for p in pieces}):
        its = [(p, long) for p, long in zip(pieces, lens, strict=True) if p['due'] // HOUR == h]
        out += [dict(p, due=h * HOUR + due) for (p, _), due in zip(its, dues_of([long for _, long in its], news=False), strict=True)]
    return out


def relaid(slots, breaks):
    """A week's slots with each day whose recordings' own breaks have been checked (load_breaks()) laid out on them, in place
    of what it was drafted with: in the slots themselves. Returns the slots so laid."""
    done = []
    for s in slots:
        titles = {}
        for p in s['p']:
            f, _, t, *_ = p['e'].split('|')
            titles.setdefault((p['i'], f), t.replace(AGAIN, ''))
        files = [(*k, t) for k, t in titles.items()]
        hours = round((s['e'] - s['a']) / HOUR)
        if s['sh'] in IN_TIME:
            (i, f, title), known = files[0], len(files) == 1 and breaks.get(files[0][:2])
            own = spaced(cut_pieces(i, f, known[0], title, known[1], hours) or []) if known else None
        else:
            own = on_breaks(files, breaks, NIGHT_OF.get(s['sh'], hours))
        if own and s['sh'] in NIGHT_OF:
            first = (NIGHT_OF[s['sh']] - hours) * HOUR if s['a'] == 0 else 0
            own = [dict(x, due=x['due'] - first) for x in own if first <= x['due'] < first + hours * HOUR]
        if own:
            s['p'] = own
            done.append(s)
    return done


def long_breaks(slot, over=900):
    """The breaks of a day laid out by the second that last longer than over: [(seconds into the slot, seconds long), ...]. A
    show played straight through an hour with no stop of its own leaves one."""
    out, end = [], None
    for p in slot['p']:
        _, secs, _, *cut = p['e'].split('|')
        a, b = [float(x) if x else None for x in (*cut, '', '')[:2]]
        if end is not None and p['due'] - end > over:
            out.append((end, p['due'] - end))
        end = p['due'] + (float(secs) if b is None else b) - (a or 0)
    return out


def exact(x):
    """A position for a piece's line to the hundredth of a second, where a break was placed to it."""
    return f'{x:.2f}'.rstrip('0').rstrip('.')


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
        t = title + (AGAIN if h >= len(files) else '')
        a = 0.0
        for c, d in zip(ends, dues, strict=True):
            out.append({'i': item, 'e': f'{f}|{round(secs)}|{t}|{num(a)}|{num(c)}', 'due': h * HOUR + d})
            a = c
    return out


# Imus in the Morning as KCAA carried it (Matt's notes of 13 Dec 2026). The Archive's recordings of Imus are KCAA's air,
# two of his four hours from the top of KCAA's hour: its news, traffic, weather and spots at the top of each hour, to
# Imus's intro at about :06, and its breaks within the hour, its spots, traffic and two-minute news at the half hour.
# Matt heard the recurring stretches of two mornings (research/wemp/listen.py) and called each one KCAA's, to cut, or
# Imus's, to keep (research/wemp/imus_heard.json); his clock is where Imus's intro and outro bumpers are, the show
# between them, the breaks after his bumpers. The rest follows from where those are. A break begins where his bumper
# ends: what's between it and KCAA's first spot (the network's spots, KCAA's that nothing else repeats) is no more Imus
# than the spots are, and the stretch that KCAA's news fills between two of its spots goes with them:
KCAA_NEAR = 65  # a recurring stretch within a minute of KCAA's spot, with nothing of Imus's between, is KCAA's too ...
KCAA_SPOT, KCAA_TOUCH = 20, 3  # ... if it's a spot's length, or touches it
KCAA_REPEAT = 1800  # two mornings that share this much that no other has: one is the other's show again
KCAA_JOIN = 150  # KCAA's spots this near with nothing of Imus's between are one break (its traffic or news between two spots)
KCAA_SNAP = 6  # a cut's end goes to the start of Imus's next piece this near it
KCAA_BACK = 270  # a cut starts where Imus's last piece before KCAA's first spot ends, his outro bumper, if this near it
KCAA_LAST, KCAA_FROM = 330, 230  # the top of the hour cuts from KCAA's first spot after Imus's last before the hour, within
# 5:30 of it (his bumper at about :56, or a sounder at :57:20); none: from KCAA's first spot after :56:10
KCAA_INTRO = (240, 480)  # his intro, four to eight minutes into the hour ...
KCAA_LEAD = 1.0  # ... from a second before its match
KCAA_FRAG = 15  # a scrap shorter than this between two cuts goes with them
KCAA_QUIET, KCAA_KEEP = 1.5, 0.3  # a cut's edge goes into a pause this near it, taking all of it but this much


def heard_calls(path):
    """Matt's calls on the recordings he heard (research/wemp/*_heard.json): {(item, file): [[from, to, call, what], ...]}.
    A recording whose notes are held ("hold": why, until he's asked) isn't among them."""
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    return {(i, fn): v['heard'] for i, fs in d.items() if i != '_' for fn, v in fs.items() if not v.get('hold')}


def heard_through(path):
    """The recordings Matt heard through, not only the stretches research/wemp/listen.py showed him ("through": true in
    research/wemp/*_heard.json): {(item, file)}. On them, what he called to cut is cut (kcaa_cuts)."""
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    return {(i, fn) for i, fs in d.items() if i != '_' for fn, v in fs.items() if v.get('through') and not v.get('hold')}


def kcaa_labels(clk, heard):
    """Which of the clocks survey's recurring stretches (research/wemp/clocks.py's clusters, in clk: its clocks_imus) are
    Imus's and which KCAA's: {cluster: 'imus' | 'kcaa'}, and the clusters of Imus's intro. A cluster is as Matt called the
    most of the stretches he heard it in (one he called both ways as often is no one's), else KCAA's where it sits in
    KCAA's breaks (KCAA_NEAR, KCAA_SPOT, KCAA_TOUCH), else no one's; a repeated morning's own show is no one's."""
    files = [x for x in clk['files'] if 'rec' in x]
    days, lens, votes, intro = {}, {}, {}, set()
    for x in files:
        for s, t, c in x['rec']:
            days.setdefault(c, set()).add(x['dt'])
            lens.setdefault(c, []).append(t - s)
        calls = heard.get((x['i'], x['f']))
        for s, t, c in x['rec'] if calls else ():
            over = lambda k, s=s, t=t: max(0.0, min(t, k[1]) - max(s, k[0]))  # noqa: E731
            k = max(calls, key=over)
            if over(k) >= (t - s) / 2:
                v = votes.setdefault(c, [0, 0])
                v[k[2] == 'cut'] += 1
                if k[3] == 'intro':
                    intro.add(c)
    lab = {c: 'kcaa' if v[1] > v[0] else 'imus' for c, v in votes.items() if v[0] != v[1]}
    shared = {}
    for x in files:
        for s, t, c in x['rec']:
            if len(days[c]) == 2:
                k = tuple(sorted(days[c]))
                shared[k] = shared.get(k, 0) + t - s
    pairs = [set(k) for k, v in shared.items() if v > KCAA_REPEAT]
    nobody = {c for c in days if c in votes and c not in lab} | {c for c in days if c not in votes and any(days[c] <= p for p in pairs)}
    size = {c: sorted(v)[len(v) // 2] for c, v in lens.items()}
    while True:
        new = set()
        for x in files:
            items = sorted(x['rec'])
            for i, (s, t, c) in enumerate(items):
                if c in lab or c in nobody or c in new:
                    continue
                for side in (range(i - 1, -1, -1), range(i + 1, len(items))):
                    for j in side:
                        s2, t2, c2 = items[j]
                        gap = s - t2 if j < i else s2 - t
                        if gap > KCAA_NEAR or lab.get(c2) == 'imus':
                            break
                        if lab.get(c2) == 'kcaa' and (size[c] >= KCAA_SPOT or gap <= KCAA_TOUCH):
                            new.add(c)
                            break
        if not new:
            return lab, intro
        lab.update(dict.fromkeys(new, 'kcaa'))


def kcaa_cuts(x, lab, intro, heard=None, through=False):
    """A morning's cuts, [[from, to], ...] in seconds into its file (x: its clocks_imus entry), from kcaa_labels' lab and
    intro: the top of each hour, to a second before his intro (the first hour's from the file's start, the last's to its
    end); and KCAA's breaks, its spots within KCAA_JOIN of each other with nothing of Imus's between. Each from the end
    of Imus's last piece before KCAA's first spot, his outro bumper (with any tag on it), if within KCAA_BACK of the
    spot, to the start of his next piece, if within KCAA_SNAP after the last; each edge taking the pause beside it,
    but KCAA_KEEP of it. Where no intro of the 2010 mornings' is found, the hour ends where Matt heard Imus begin, if he
    did (heard: his calls on this morning, an intro kept), to the second: on 4 Jan 2013 KCAA's imaging was new and its
    top of the hour ran over his first seconds (Matt, 14 Dec 2026). On a morning he heard through (through), what he
    called to cut is cut too, joined to what it touches: on 4 Jan 2013, KCAA's sweepers beside its breaks and the spots
    it ran past them (15 Dec 2026). None if an hour's intro or its top's spots can't be found: then its clock isn't
    measured."""
    items, end = sorted(x.get('rec', [])), x['secs']
    imus = [[s, t] for s, t, c in items if lab.get(c) == 'imus']
    spots = [(s, t) for s, t, c in items if lab.get(c) == 'kcaa']
    for w in imus:  # what of no one's touches the end of Imus's piece goes with it (a tag on his bumper)
        for s, t, c in items:
            if c not in lab and w[1] - 0.5 <= s <= w[1] + KCAA_TOUCH:
                w[1] = max(w[1], t)
    back = lambda a: max([t for s, t in imus if a - KCAA_BACK <= t <= a + KCAA_SNAP and s < a], default=a)  # noqa: E731
    on = lambda z: min([s for s, t in imus if z - KCAA_SNAP <= s <= z + KCAA_SNAP and t > z], default=z)  # noqa: E731
    tops = []
    for h in range(0, int(end), HOUR):
        a = 0.0
        if h:
            last = [t for s, t in imus if h - KCAA_LAST <= s <= h - 30]
            first = [s for s, t in spots if (max(last) - 1 if last else h - KCAA_FROM) <= s <= h + 60]
            if not first:
                return None
            a = back(min(first))
        its = [s for s, t, c in items if c in intro and h + KCAA_INTRO[0] <= s <= h + KCAA_INTRO[1]]
        told = [k[0] for k in heard or () if k[2] == 'keep' and k[3] == 'intro' and h + KCAA_INTRO[0] <= k[0] <= h + KCAA_INTRO[1]]
        if its:
            z = max(a, min(its) - KCAA_LEAD)
        elif told:
            z = max(a, min(told))
        elif h + KCAA_INTRO[1] > end:
            z = end
        else:
            return None
        tops.append([a, z])
    runs = []
    for s, t in spots:
        if any(a - 1 <= s and t <= z + 1 for a, z in tops):
            continue
        if runs and s - runs[-1][1] <= KCAA_JOIN and not any(runs[-1][1] - 1 <= i0 and i1 <= s + 1 for i0, i1 in imus):
            runs[-1][1] = max(runs[-1][1], t)
        else:
            runs.append([s, t])
    said = [[k[0], min(k[1], end)] for k in heard or () if k[2] == 'cut'] if through else []  # what Matt called to cut
    out = []
    for w in sorted(tops + [[back(a), on(z)] for a, z in runs] + said):
        if out and w[0] - out[-1][1] < KCAA_FRAG:
            out[-1][1] = max(out[-1][1], w[1])
        else:
            out.append(list(w))
    sil = x.get('sil', [])
    for w in out:  # each edge into the pause beside it, all of it but KCAA_KEEP; never past the edge of Imus's own
        if w[0] > 0:
            lo = max([t for s, t in imus if t <= w[0] + 0.05], default=0.0)
            near = [p0 for p0, p1, *_ in sil if p0 < w[0] + KCAA_QUIET and p1 > w[0] - KCAA_QUIET and p1 - p0 > KCAA_KEEP and p0 + KCAA_KEEP >= lo]
            w[0] = min([w[0]] + [p0 + KCAA_KEEP for p0 in near])
        if w[1] < end:
            hi = min([s for s, t in imus if s >= w[1] - 0.05], default=end)
            near = [p1 for p0, p1, *_ in sil if p0 < w[1] + KCAA_QUIET and p1 > w[1] - KCAA_QUIET and p1 - p0 > KCAA_KEEP and p1 - KCAA_KEEP <= hi]
            w[1] = max([w[1]] + [p1 - KCAA_KEEP for p1 in near])
    return [[round(a, 1), round(min(b, end), 1)] for a, b in out]


def kcaa_load(data_dir, heard_path):
    """Each Imus morning's cuts, {(item, file): cuts or None}, from data_dir's clocks_imus.json.gz and Matt's calls; None
    without the survey."""
    path = os.path.join(data_dir, 'clocks_imus.json.gz')
    if not os.path.exists(path):
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        clk = json.load(f)
    heard, through = heard_calls(heard_path), heard_through(heard_path)
    lab, intro = kcaa_labels(clk, heard)
    return {(x['i'], x['f']): kcaa_cuts(x, lab, intro, heard.get((x['i'], x['f'])), (x['i'], x['f']) in through) for x in clk['files'] if 'rec' in x}


def kept_of(cut, secs):
    """What cut leaves of a file secs long: [(from, to), ...], each a second or more."""
    keep, a = [], 0.0
    for c0, c1 in sorted(cut):
        if c0 - a >= 1:
            keep.append((a, c0))
        a = max(a, c1)
    if secs - a >= 1:
        keep.append((a, secs))
    return keep


def cut_pieces(item, f, secs, title, cut, hours):
    """A recording on its own points once its breaks are cut (Imus's KCAA, Heather Wade's commercials): the stretches of
    file f (secs long) that cut leaves, each due where it was in its hour (the file starts at the top of an hour, as the
    slot does); its hours again from the top for the slot's hours past them (KCAA carried two of Imus's four). The
    catalog's pieces, or None without cuts."""
    keep = kept_of(cut, secs) if cut is not None else None
    if not keep:
        return None
    span = -(-keep[-1][1] // HOUR)  # the hours of the file that air
    out = []
    for n in range(-(-hours // int(span))):
        t = title + (AGAIN if n else '')
        out += [{'i': item, 'e': f'{f}|{round(secs)}|{t}|{exact(a)}|{exact(b)}', 'due': round(n * span * HOUR + a)}
                for a, b in keep if n * span * HOUR + a < hours * HOUR]
    return out


# Heather Wade's The Kingdom of Nye (Matt's notes of 13 and 16 Dec 2026): her recordings carry her breaks, twice an hour
# at about :27:30 and :57:30, seven a night: her bumper music out, three and a half to four minutes of commercials, her
# bumper music back. The commercials come in a few pods that recur from night to night, so the clocks survey finds
# each break as a recurring stretch, her bumpers at its ends. Matt heard every break of one night and some of others
# (research/wemp/wade_heard.json) and marked where each break's commercials begin and end: each stretch he cut is a pod.
# A break he heard is cut as he called it. pods_cuts() lays over each of the others the pod heard that matches it best,
# second by second, by the recording's loudness; placed, it's cut where Matt cut that pod. A break that no pod matches
# is cut from just after its stretch begins to just before it ends, by the tightest margins of the pods heard (POD_SAFE
# less, to be sure of the commercials).
POD_JOIN = 150  # a break's recurring stretches this near are one
POD_SLACK = 40  # a pod is looked for this far either side of a break's stretch
POD_R = 0.6  # the correlation of loudness that places a pod ...
POD_IN = 3  # ... inside the break's stretch, but for this much
POD_SAFE = 2  # a break that no pod matches: the pods' tightest margins, less this much
POD_SNAP = 1.5  # a cut this near a break's recurring stretch at both ends is the stretch, measured to the tenth


def called_cuts(calls):
    """What Matt's calls on a night cut: [[from, to], ...] in seconds, each stretch whole. A call names the seconds a thing
    is heard in, from the first to the last (1:27:00-1:30:39 then 1:30:40-1:30:59 is one stretch, to 1:31:00), and what he
    called to keep stays where a cut call takes it in too (2:57:51-3:01:57 cut but 3:01:55-3:01:57, her bumper music)."""
    cut = set()
    for a, b, call, _w in calls:
        if call == 'cut':
            cut.update(range(int(a), int(b) + 1))
    for a, b, call, _w in calls:
        if call == 'keep':
            cut.difference_update(range(int(a), int(b) + 1))
    out = []
    for s in sorted(cut):
        if out and s == out[-1][1]:
            out[-1][1] = s + 1
        else:
            out.append([s, s + 1])
    return out


def called_breaks(calls):
    """Where Matt heard a show's breaks in a recording that has them cut out: [seconds into it, ...], each "break" call
    naming the two seconds its join falls between ("24:11-24:12": at 24:12)."""
    return sorted(float(b) for a, b, call, _w in calls if call == 'break')


def pods_model(clk, heard):
    """What Matt heard of nights with recurring breaks, for pods_cuts(): the pods (each stretch he cut: its start, length
    and loudness, second by second), the clusters the breaks are (most of their seconds he heard in his cuts), and the
    tightest margins of a pod inside its break's stretch (lead, tail). None if no night of clk is heard."""
    nights = [(x, heard[(x['i'], x['f'])]) for x in clk['files'] if heard.get((x['i'], x['f'])) and 'rec' in x]
    if not nights:
        return None
    inside, total = {}, {}
    for x, calls in nights:
        cuts, spans = called_cuts(calls), called_cuts([[a, b, 'cut', w] for a, b, _c, w in calls])  # what he heard, once
        for s, t, c in x['rec']:
            for a, b in spans:  # judged where he heard it
                h0, h1 = max(s, a), min(t, b)
                if h1 > h0:
                    total[c] = total.get(c, 0) + h1 - h0
                    inside[c] = inside.get(c, 0) + sum(max(0, min(h1, d) - max(h0, e)) for e, d in cuts)
    breaks = {c for c in total if inside[c] >= total[c] / 2}
    pods, lead, tail = [], [], []
    for x, calls in nights:
        blocks = pod_blocks(x, breaks)
        for a, b in called_cuts(calls):
            pods.append((a, b - a, x['lv'][a:b]))
            for s, t in blocks:
                if s - POD_IN <= a and b <= t + POD_IN:
                    lead.append(a - s)
                    tail.append(t - b)
    return {'pods': pods, 'breaks': breaks, 'lead': max(0, min(lead, default=0)), 'tail': max(0, min(tail, default=0))}


def pod_blocks(x, breaks):
    """A recording's breaks: the stretches of its break clusters, joined within POD_JOIN."""
    out = []
    for s, t, c in sorted(x.get('rec', [])):
        if c not in breaks:
            continue
        if out and s - out[-1][1] <= POD_JOIN:
            out[-1][1] = max(out[-1][1], t)
        else:
            out.append([s, t])
    return out


def pod_fit(lv, pod, s, t):
    """Where pod (its start, length and loudness) fits best in lv around the break [s, t]: (correlation, start)."""
    _a, n, tpl = pod
    m0 = sum(tpl) / n
    d0 = [v - m0 for v in tpl]
    v0 = sum(v * v for v in d0)
    best = (0.0, None)
    for k in range(max(0, int(s) - POD_SLACK), min(len(lv) - n, int(t) + POD_SLACK - n) + 1):
        w = lv[k:k + n]
        m1 = sum(w) / n
        v1 = sum((v - m1) ** 2 for v in w)
        if v0 and v1:
            r = sum(a * (b - m1) for a, b in zip(d0, w, strict=True)) / (v0 * v1) ** 0.5
            if r > best[0]:
                best = (r, k)
    return best


def pods_cuts(x, model, calls=None, at=None):
    """A night's cuts, [[from, to], ...] in seconds into its file (x: its clocks survey entry): each break Matt heard as he
    called it (calls: his on this night), each of the others the pod heard that fits it best of those that fit (POD_R,
    inside its stretch but for POD_IN, and at least half as long as it, as a break's commercials are: a shorter one's
    fit is loudness alike by chance), else where its break was cut in the hour he heard (at: those cuts, for a show
    whose breaks come at the same seconds every week, RM World Travel's), else the stretch but for the pods' tightest
    margins; a cut within POD_SNAP of a break's recurring stretch at both ends is that stretch (a spot, as the survey
    measured it, Matt's notes going by the second); what he called to keep stays. None if no break is found: then its
    clock isn't measured."""
    blocks = pod_blocks(x, model['breaks'])
    if not blocks or 'lv' not in x:
        return None
    mine = called_cuts(calls or [])
    out = [[float(a), float(b)] for a, b in mine]
    for s, t in blocks:
        if any(a < t and s < b for a, b in mine):  # he heard this break
            continue
        fits = [f for f in (pod_fit(x['lv'], p, s, t) + (p[1],) for p in model['pods'] if 2 * p[1] >= t - s)
                if f[0] >= POD_R and f[1] is not None and s - POD_IN <= f[1] and f[1] + f[2] <= t + POD_IN]
        same = [[float(a), float(b)] for a, b in at or [] if a < t and s < b]
        if fits:
            _r, k, n = max(fits, key=lambda f: f[0])
            out.append([float(k), float(k + n)])
        elif same:
            out += same
        else:
            a, b = s + max(0, model['lead'] - POD_SAFE), t - max(0, model['tail'] - POD_SAFE)
            if b > a:
                out.append([round(a, 1), round(b, 1)])
    spots = [(s, t) for s, t, c in x['rec'] if c in model['breaks']]  # a stretch he cut, or its pod, that is a whole spot
    out = [next(([float(s), float(t)] for s, t in spots if abs(s - c0) <= POD_SNAP and abs(t - c1) <= POD_SNAP), [c0, c1]) for c0, c1 in out]
    keep = [(int(a), int(b) + 1) for a, b, call, _w in calls or [] if call == 'keep']
    for a, b in keep:  # a cut never takes what he called to keep
        out = [p for c0, c1 in out for p in ([c0, min(c1, a)], [max(c0, b), c1]) if p[1] - p[0] >= 1]
    return sorted(out)


def pods_load(data_dir, key, heard_path):
    """Each night's cuts, {(item, file): cuts or None}, from data_dir's clocks_KEY.json.gz and Matt's calls; None
    without the survey or a night heard."""
    path = os.path.join(data_dir, f'clocks_{key}.json.gz')
    if not os.path.exists(path):
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        clk = json.load(f)
    heard = heard_calls(heard_path)
    model = pods_model(clk, heard)
    return {(x['i'], x['f']): pods_cuts(x, model, heard.get((x['i'], x['f']))) for x in clk['files'] if 'rec' in x} if model else None
