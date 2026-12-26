#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where KOTW's recordings stop: what of each is the show and what its own station's commercials and news, and the places
in it where KOTW can break in, found in the measurements (research/kotw/measure.py, on GitHub's servers).

A recording is another small station's air, or a podcast of it, some with that station's breaks left in. Matt can't hear
them all to mark where (his calls of 11 and 18 Dec 2026), so this reads each second for what it's likely to be: a
commercial that ran all week recurs in the group's other recordings; a commercial's words are an address, a price, a web
site; a host says a break is coming, and says hello after it. A break is where those add up (split()), its edges put at
the sentences on either side of it.

KOTW stops a show only where the show takes a break itself, and never in the middle of a segment (Matt's marks on its
first clips, 23 Dec 2026): at those breaks, at one that whoever posted the show cut out ("we'll be right back", and at
once "welcome back"), and in a show of records at the silence between two songs with nobody talking near it (places()).

research/kotw/points.json has what it finds, a recording a line: {"item/file": {"d": its seconds, "cut": [[from, to],
...], the show's own breaks: the stretches that aren't the show, or the one moment where one was already cut out, "at":
[[seconds, kind], ...], the other places it may stop, 'song' between two songs, or 'last' after a song its host comes
back from, where it can be left for the day but not come back to; "own": for a tape that keeps its own clock, when it
started, in seconds after midnight, by the times its hosts give (own()), "ask": [[from, to], ...], in a show posted
without its station's breaks, what reads like one left in all the same (doubts()), "out": it doesn't air,
"read": its breaks were placed by someone who read the words around them}}; tools/kotw_week.py lays the week out from it. heard.json beside it has the calls made by ear or from the
transcripts, which stand over these: "set", all of a show's own breaks, each from its last word before it to its first
after it, placed by the words themselves (research/kotw/listen.py's "words") and used as they are ("part": some of them
are still the finder's, in a part that hasn't aired); "cut", the same read to a second or so, which go to the sentences
nearest; "own" as here; "out", why it doesn't air; "end", where a tape's own show is over and it runs on into something else; "records",
a talk show's day of nothing but records, or the other way round; and "at", places to stop in place of the finder's
within ten seconds of them, or where it may not stop near (null for the kind).

  python3 tools/kotw_points.py [--data DIR] [--show KEY] [--write]
"""
import argparse
import glob
import gzip
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kotw_shows as KS  # noqa: E402

DATA = os.path.join(ROOT, 'research', 'library')
POINTS = os.path.join(ROOT, 'research', 'kotw', 'points.json')
HEARD = os.path.join(ROOT, 'research', 'kotw', 'heard.json')

# Shows posted without their station's breaks: all of the recording is the show. A ball game keeps its own, whole.
WHOLE = {'bps', 'drjazz', 'jamboree', 'mostly', 'rhythm', 'swing', 'frank', 'dusty', 'countdown', 'appalachian', 'edge', 'cmt', 'solidgold', 'harvey', 'science', 'history', 'bugs', 'pets', 'chamber', 'farm',
         'newsmakers', 'father', 'yourtown', 'votts', 'garden', 'julia', 'riders', 'quizbowl', 'sears', 'mutual', 'mystery', 'genmills', 'unshackled', 'gospel', 'moll', 'haysmill', 'newhope', 'kornsports',
         'basketball', 'football', 'baseball', 'softball', 'volleyball', 'legion', 'sox',
         'clay'}  # its host thanks each sponsor for "that good word", so the spots belong to it
# Of those, one whose station left its breaks in some: a stretch that reads like one, this many seconds or longer, is for
# someone to read (doubts()), since a banker's advice does too.
ASKED, DOUBT = {'yourtown'}, 60
# Shows that are mostly records: a song's end is the place to stop.
RECORDS = {'bps', 'drjazz', 'jamboree', 'mostly', 'rhythm', 'swing', 'frank', 'dusty', 'countdown', 'appalachian', 'edge', 'cmt', 'solidgold', 'mintz', 'clay', 'standard', 'wpxn', 'bigbroadcast', 'riders',
           'wlng', 'maddaddy', 'kvik', 'kcln', 'wgqr', 'kinkel', 'wxxq', 'wow', 'krcs', 'kbcw', 'wolt', 'kkow', 'kclc', 'wsbs'}
NEWS = {'standard', 'wpxn', 'wlng', 'mintz', 'wow', 'krcs', 'wsbs'}  # tapes with a newscast in them, which KOTW's own takes the place of
# Tapes whose hosts give the time: those that keep their own clock on KOTW (tools/kotw_week.py's 'live'), and an evening's
# in several files, which play in the order of it.
OWN = {'gmc', 'standard', 'wpxn', 'mintz'}

# What a second is worth, as evidence that it isn't the show: talk; a stretch heard elsewhere in the group; a commercial's
# words, or a newscast's where the show has none of its own.
TALK, AGAIN, SELLS, READS = -0.25, 1.2, 1.0, 1.0
LONE = 0.45  # a commercial's words with none near them: a guest's phone number, or a price in the talk
PATTER = {'dial', 'dialsat', 'thrifty'}  # shows that are prices and phone numbers themselves: a commercial's words tell nothing there
NEAR = 6  # seconds either side of a sentence that sells, or reads the news
CAST = 300  # seconds between two sentences of a newscast's words within which all of it is the newscast
PAIR = 25  # seconds from one such sentence to the next that make each other likelier
COMMON, NEXT = 60, 30  # a mark on more sentences than this is a figure of speech; and seconds between two sentences in common that make one recording
JOINED = 4  # seconds between two stretches heard elsewhere that are one run of them
RUN, SAME = 15, 480  # the shortest run that is a commercial by itself; and one this long is the show itself, posted twice
SONG = 90  # and one this long with nobody selling anything in it is a song two tapes have
THEME = 45  # seconds from either end of a recording within which a run is the show's own opening or closing
TURN = 14.0  # what going to a break or coming back costs, so a word or two doesn't make one
CUED = 4.0  # and where the host says so
HELLO = 9.0  # and where someone says hello, as a host coming back does, and every caller
LEAST, BRIEF = 20, 50  # the shortest break; and one shorter than this has to have been heard elsewhere, or be the host's word
APART = {'valley': 125}  # the shortest stretch of show between two breaks, seconds: 25, or a show's own (Valley Talk's
# station puts a network's commentary between two halves of a break)
BOTTOM = {'turner': (1380, 1800)}  # a show whose station had the state's news between the halves of its break at the bottom of
# the hour, and when that break's halves begin, seconds in: what's between them isn't the show either
PAIRED, BETWEEN = 0.5, (45, 360)  # what's between "we'll be back" and "we're back", this many seconds apart, is likelier a break,
FILLED, BARE = 0.3, 130  # where at least this much of it already looks like one, and no stretch longer than this (seconds) doesn't
CLOSE = 10  # seconds between two places to stop, at least
PAUSED, FEW, SUNG = 6, 6, 40  # seconds between two sentences that end a run of talk; words in one, at least; and seconds without talk that are a song
CLEAR, MOSTLY = 3.7, 2.0  # what a run's words score as talk (spoken()) in a show of records, where a sung verse scores up to 3.6; and in any other
SPEAKS, OPENS = 3.5, 20  # and the first sentence of someone back after a song, within this many seconds of the run's first: a sung line can come before it
OTHER, ANOTHER = 75, 110  # how unlike the sound either side is, and its notes, together, where a song gives way to talk; and where one gives way to another with no silence
LIKE = 0.72  # how much quiet there is between its syllables, of what the recording's surest talk has, for a sound to be talk
GAP, ENDING, SUNGLIKE = 0.7, 9, 0.9  # the shortest silence between two songs, since a singer pauses too; and so many seconds before it, whose quiet is less than this much of the talk's, are the song and not a host naming the next
REJOIN = 45  # seconds from "we'll be right back" to "welcome back" where the break between was cut out of the file
FAINT, NOTHING = -60, -76  # a second's level, dB, that nobody hears; and one with nothing on the tape
RUNS_OUT, HOLE = 3, 5  # the seconds in a row of the first that are dead air at either end of a tape; and, most of them the second, inside it
DIED_AWAY = -30  # a song that's over is this faint in its last second; one a hole cuts off isn't


def twins(recordings):
    """What each recording has in common with others of its station, or with itself a minute or more on, by its sentences'
    marks (research/kotw/measure.py's mark()), whatever group each was measured in: {'item/file': [[from, to], ...]}. One
    sentence in common is a host's habit; two or more, as many seconds apart in both, are a recording: a commercial, a
    promo, the network's news. Not what's sung: two tapes can have the same song."""
    by, hits, found = {}, [], {}
    for n, x in enumerate(recordings):
        for s, (_, _, mark), talk in zip(x['say'], x['how'], spoken(x), strict=True):
            if mark and talk > 0:
                by.setdefault((KS.SHOWS[x['sh']]['of'], mark), []).append((n, s[0], s[1]))
    for same in by.values():
        for k, (n, a, b) in enumerate(same if len(same) <= COMMON else []):
            hits += [(n, m, c - a, a, b, c, d) for m, c, d in same[k + 1:] if (m != n or c - a >= 60) and abs((d - c) - (b - a)) <= 2]
    hits.sort()
    lines = []  # the hits of two recordings at one offset, or of one with itself
    for h in hits:
        if lines and lines[-1][-1][:2] == h[:2] and h[2] - lines[-1][-1][2] <= 0.7:
            lines[-1].append(h)
        else:
            lines.append([h])
    for line in lines:
        run = []
        for h in [*sorted(line, key=lambda h: h[3]), None]:
            if run and (h is None or h[3] - run[-1][4] > NEXT):
                if len({r[3] for r in run}) > 1:
                    for n, a, b in ((run[0][0], run[0][3], run[-1][4]), (run[0][1], run[0][5], run[-1][6])):
                        found.setdefault(n, []).append([a, b])
                run = []
            if h:
                run.append(h)
    return {f"{recordings[n]['i']}/{recordings[n]['f']}": sorted(v) for n, v in found.items()}


def again(x, clusters, also=()):
    """The runs of a recording heard elsewhere in its group, or more than once in it, and those of its words heard in
    others of its station (also: twins()'): [[from, to], ...]. A hum or a tone that recurs in hundreds of scraps isn't
    one, nor is the show's own opening or closing."""
    sizes, runs, sells = {}, [], [s[0] for s in x.get('say', []) if 'a' in s[3]]
    for a, b, c in x.get('rec', []):
        sizes.setdefault(c, []).append(b - a)
    known = [(a, b, clusters.get(str(c), {}), c) for a, b, c in x.get('rec', [])] + [(a, b, None, None) for a, b in also]
    for a, b, v, c in sorted(known, key=lambda r: r[:2]):
        if v is not None and ((v.get('files', 0) < 2 and v.get('times', 0) < 2) or (v.get('times', 0) > 100 and statistics.mean(sizes[c]) < 12)):
            continue
        if b - a >= SONG and not any(a - 2 <= t <= b for t in sells):
            continue
        if runs and a - runs[-1][1] <= JOINED:
            runs[-1][1] = max(b, runs[-1][1])
        else:
            runs.append([a, b])
    return [r for r in runs if NEAR <= r[1] - r[0] < SAME and r[1] > THEME and r[0] < x['secs'] - THEME]


def evidence(x, clusters, news=False, also=()):
    """What each second of a recording is worth (above), and what turning at each costs: (worth, to a break, back)."""
    n = int(x['secs']) + 1
    ev, away, back = [TALK] * n, [TURN] * n, [TURN] * n
    for a, b in again(x, clusters, also):
        for t in range(max(0, int(a)), min(n, int(b) + 1)):
            ev[t] = AGAIN if b - a >= RUN else AGAIN / 2
    say = x.get('say', [])
    sells = [] if x['sh'] in PATTER else [s for s in say if 'a' in s[3] and not set(s[3]) & set('br')]
    for k, s in enumerate(sells):
        near = (k and s[0] - sells[k - 1][1] <= PAIR) or (k + 1 < len(sells) and sells[k + 1][0] - s[1] <= PAIR)
        for t in range(max(0, int(s[0]) - NEAR), min(n, int(s[1]) + NEAR + 1)):
            ev[t] = max(ev[t], SELLS if near else LONE)
    reads = [s for s in say if news and 'n' in s[3]]
    for s, then in zip(reads, [*reads[1:], None][:len(reads)], strict=True):
        for t in range(int(s[0]), min(n, int(then[1] if then and then[0] - s[1] <= CAST else s[1]) + NEAR + 1)):
            ev[t] = max(ev[t], READS)
    for a, b, _, kinds, *_ in say:
        if 'b' in kinds:  # it's going to a break: from its last word to a few seconds on
            for t in range(max(0, int(b) - 1), min(n, int(b) + 9)):
                away[t] = CUED
        if set(kinds) & set('rh'):  # it's back: from a few seconds before to its first word
            for t in range(max(0, int(a) - 8), min(n, int(a) + 2)):
                back[t] = min(back[t], CUED if 'r' in kinds else HELLO)
    seems = [e > 0 for e in ev]
    for k, went in enumerate(say):
        if 'b' not in went[3]:
            continue
        came = next((s for s in say[k + 1:] if 'r' in s[3] and s[0] - went[1] >= BETWEEN[0]), None)
        if came is None or came[0] - went[1] > BETWEEN[1]:
            continue
        a, b = int(went[1]), int(came[0])
        bare = max((len(r) for r in ''.join('x' if e else '-' for e in seems[a:b]).split('x')), default=0)
        if sum(seems[a:b]) >= FILLED * (b - a) and bare <= BARE:
            for t in range(a, b):
                ev[t] = max(ev[t], ev[t] + PAIRED if ev[t] < 0 else ev[t])
    return ev, away, back


def split(ev, away, back):
    """The stretches of a recording that aren't the show: [(from, to), ...], whole seconds, the likeliest reading of the
    evidence (Viterbi's algorithm, over a show and a break)."""
    show, brk = 0.0, -TURN / 2  # a recording may open in a break
    came = []
    for e, a, b in zip(ev, away, back, strict=True):
        to_brk, to_show = show - a, brk - b
        came.append((to_brk > brk, to_show > show))
        show, brk = max(show, to_show) - e, max(brk, to_brk) + e
    out, on, end = [], brk > show, len(ev)
    for t in range(len(ev) - 1, -1, -1):
        turned = came[t][0] if on else came[t][1]
        if turned:
            if on:
                out.append((t, end))
            else:
                end = t
            on = not on
    if on:
        out.append((0, end))
    return out[::-1]


def begins(x, k):
    """Where a recording can come back to the show at sentence k: the quiet before it. Where the one before it is long
    over, that's a silence in the last second or so, which a first word the recognizer missed can come after ("That
    was"), or just before the first word it heard; and just before that where one runs into the other."""
    a, before = x['say'][k][0], x['say'][k - 1][1] if k else 0.0
    if a - 1.2 <= before <= a:
        return round(min(before, a - 0.1), 1)
    hush = next(((u + v) / 2 for u, v, *_ in x.get('sil', []) if u >= before and a - 1.2 <= v <= a + 0.2), a - 0.2)
    return round(max(0.0, min(hush, a - 0.1)), 1)


def over(x, k):
    """Where a recording can stop after sentence k: the quiet after its last word, not so near the next one's first word
    that the start of it is heard."""
    end = x['say'][k][1]
    return round(min(end, x['say'][k + 1][0] - min(0.2, x['how'][k][0] / 2)), 1) if k + 1 < len(x['say']) else end


def edges(x, a, b):
    """A break's edges, whole seconds, put where the talk stops and starts again: after the show's last sentence before it,
    the one that says a break is coming where one does, and before its first after it, where someone says they're back."""
    say, how, end = x.get('say', []), x.get('how', []), x['secs']
    out, near = [a, b], lambda t, at, back, on: at - back <= t <= at + on
    before = [k for k, s in enumerate(say) if near(s[1], a, 14, 8)]
    if a <= 1:
        out[0] = 0.0
    elif before:
        cue = [k for k in before if 'b' in say[k][3] and 'a' not in say[k][3]]
        cue = [k for n, k in enumerate(cue) if n == 0 or not any('a' in s[3] for s in say[cue[n - 1] + 1:k])]
        k = cue[-1] if cue else max(before, key=lambda k: min(1.0, how[k][0]) - abs(say[k][1] - a) / 6 - 2 * ('a' in say[k][3]) - 1.5 * ('u' in say[k][3]))
        out[0] = over(x, k)
    after = [k for k, s in enumerate(say) if near(s[0], b, 10, 12)]
    if b >= end - 2:
        out[1] = end
    elif after:
        k = max(after, key=lambda k: 3 * ('r' in say[k][3]) + 1.5 * ('h' in say[k][3]) - 2 * ('a' in say[k][3]) + (min(1.0, how[k - 1][0]) if k else 1) - abs(say[k][0] - b) / 6)
        out[1] = begins(x, k)
    return round(out[0], 1), round(out[1], 1)


def snapped(x, a, b, reach=2.0):
    """A break set by hand, its edges put at the end of the sentence and the start of the one nearest them: its times were
    read from a transcript, to a second or so. Not a sentence begun only then, or over by then, which is on the other
    side of it, nor a line of a song, which can end anywhere, unless it's right there."""
    say, talk = x.get('say', []), spoken(x)
    near = [k for k, s in enumerate(say) if abs(s[1] - a) <= (reach if talk[k] > 0 else 0.5) and s[0] < a - 0.5]
    ends = [over(x, k) for k in near if 'u' not in say[k][3]] or [over(x, k) for k in near]
    starts = [begins(x, k) for k, s in enumerate(say) if abs(s[0] - b) <= (reach if talk[k] > 0 else 0.5) and s[1] > b + 0.5]
    return [min(ends, key=lambda t: abs(t - a), default=a) if a > 0 else a, min(starts, key=lambda t: abs(t - b), default=b) if b < x['secs'] else b]


def cuts(key, x, clusters, also=()):
    """The stretches of a recording that aren't the show: none of one posted whole."""
    return [] if key in WHOLE else breaks(key, x, clusters, key in NEWS, also)


def doubts(x, clusters, also=()):
    """The stretches of a recording posted whole that read like its station's commercials or news all the same, for
    someone to read and put in heard.json: as cuts, or none."""
    return [c for c in breaks(x['sh'], x, clusters, True, also) if c[1] - c[0] >= DOUBT] if x['sh'] in ASKED else []


def breaks(key, x, clusters, news=False, also=()):
    """The stretches of a recording that aren't the show, by its measurements: a newscast's among them (news)."""
    out, runs, (first, last) = [], again(x, clusters, also), BOTTOM.get(key, (0, 0))
    for a, b in split(*evidence(x, clusters, news, also)):
        heard = sum(max(0, min(b, v) - max(a, u)) for u, v in runs)
        said = any('b' in s[3] and abs(s[1] - a) < 12 for s in x.get('say', [])) or any('r' in s[3] and abs(s[0] - b) < 12 for s in x.get('say', []))
        if a > 1 and b < x['secs'] - 1 and (b - a < LEAST or (b - a < BRIEF and heard < (b - a) / 2 and not said)):
            continue
        a, b = edges(x, a, b)
        if out and (a - out[-1][1] < APART.get(key, 25) or first <= out[-1][0] < a <= last):
            out[-1][1] = max(b, out[-1][1])
        else:
            out.append([a, b])
    return [c for c in out if c[1] - c[0] >= 3]


def quiets(x):
    """How much quiet there is between the syllables of each of a recording's sentences, how fast its words come, and the
    first of those as the surest and fastest have it, since a tape's hiss fills that in."""
    say, how = x.get('say', []), x.get('how', [])
    low = [statistics.mean(x['lef'][int(s[0]):int(s[1]) + 1] or [0]) for s in say]
    pace = [s[2] / max(0.5, s[1] - s[0]) for s in say]
    surest = sorted(v for v, r, s, h in zip(low, pace, say, how, strict=True) if h[1] >= 85 and r >= 2.2 and s[2] >= 4)
    return low, pace, max(1, surest[int(0.6 * (len(surest) - 1))]) if surest else 45


def spoken(x):
    """How much each of a recording's sentences is like someone talking (over 0) and not singing (under it), to about 6: the
    recognizer is surer of its words, they come faster, and there's more quiet between their syllables."""
    low, pace, usual = quiets(x)
    return [min(2, max(-2, (h[1] - 78) / 8)) + min(2, max(-2, (r - 1.8) / 0.5)) + min(2.5, max(-2.5, (v / usual - LIKE) / 0.1)) for v, r, h in zip(low, pace, x.get('how', []), strict=True)]


def music(x, a, b, like=LIKE):
    """Whether what's between two times, with no words heard in it, is music, and not talk the recognizer missed."""
    return statistics.mean(x['lef'][max(0, int(a) + 1):max(0, int(b))] or [0]) < like * quiets(x)[2]


def talks(x, least=MOSTLY):
    """The runs of talk in a recording: [[its first sentence, its last], ...], with no more than PAUSED seconds between two
    of its sentences, whose words score at least this on average; not one of a word or two, which a song has too."""
    say, runs, score = x.get('say', []), [], spoken(x)
    for k, v in enumerate(score):
        if v <= 0:
            continue
        if runs and say[k][0] - say[runs[-1][1]][1] <= PAUSED:
            runs[-1][1] = k
        else:
            runs.append([k, k])
    words = lambda p, q: sum(s[2] for s in say[p:q + 1])  # noqa: E731
    return [[p, q] for p, q in runs if words(p, q) >= FEW and sum(score[k] * say[k][2] for k in range(p, q + 1)) >= least * words(p, q)]


def unlike(x, t):
    """How unlike what's before a second and after it are, in sound and in notes together (research/kotw/measure.py's mix and key)."""
    near = slice(max(0, int(t) - 1), int(t) + 2)
    return max(x['mix'][near], default=0) + max(x['key'][near], default=0)


def comes_back(x, p, q, was, score):
    """The sentence a host comes back with after a song (over since `was`, at the earliest), in a run of talk, its first
    sentence to its last: the first who's surely talking, where the sound changes; or one before that, less surely heard
    over the song's last notes, where it changes more. None where nobody surely is."""
    say = x['say']
    first = [k for k in range(p, q + 1) if say[k][0] - say[p][0] <= OPENS and score[k] >= SPEAKS]
    if not first:
        return None
    k = next((k for k in first if unlike(x, say[k][0]) >= OTHER), first[0])
    while k > p and score[k - 1] > 1 and say[k][0] - say[k - 1][1] < 0.8 and unlike(x, say[k - 1][0]) >= max(OTHER, unlike(x, say[k][0])):
        k -= 1
    t0 = int(max(was, say[p][0] - 8))
    change = [a + b for a, b in zip(x['mix'][t0:int(say[k][0])], x['key'][t0:int(say[k][0])], strict=True)]
    most = max(change, default=0)
    if most >= max(ANOTHER, unlike(x, say[k][0]) + 30):
        return next(j for j, s in enumerate(say) if s[0] >= max(was, t0 + change.index(most) - 2.5))
    return k


def places(x, away, records=False):
    """Where a recording may stop outside its cuts, by kind: [[seconds, kind], ...]. 'own', a break of its own that whoever
    posted it cut out: "we'll be right back", and soon "welcome back" or a good morning, with or without a pause between.
    'song', the silence between two songs, with nobody talking near it. 'last', the silence after a song its host comes back
    from, whose next words are about that song: a show can be left there for the day, but not stopped and gone on with.
    Nowhere else, however long the pause: that's the middle of a segment. records: it's mostly those."""
    say, quiet, found = x.get('say', []), [q[:2] for q in x.get('sil', [])], []
    runs, score = talks(x, CLEAR if records else MOSTLY), spoken(x)
    for p, q in runs:
        for k in range(p, q):
            # the last such words before it: "you're listening to" the show, "we'll be right back" once more, doesn't count
            soon = [v for v in say[k + 1:k + 24] if v[0] - say[k][1] < REJOIN and set(v[3]) & set('brh')] if 'b' in say[k][3] else []
            if soon and set(soon[0][3]) & set('rh') and not any('b' in v[3] and v[0] - soon[0][1] < 15 for v in soon[1:]):
                found.append((0, at_return(x, quiet, say[k][1], soon[0][0]), 'own'))
    for n, (p, q) in enumerate(runs):
        was = say[runs[n - 1][1]][1] if n else 0.0
        if say[p][0] - was >= SUNG and (records or music(x, was, say[p][0])):  # a song, and someone talking after it
            k = comes_back(x, p, q, was, score)
            t = 0 if k is None else begins(x, k)
            if t and unlike(x, say[k][0]) >= OTHER and any(u - 0.3 <= t <= v + 0.3 for u, v in quiet):
                found.append((2, t, 'last'))
    for a, b in quiet:  # between two songs, with nobody heard near: in a talk show, for the length of one, as a word can be missed
        before, after = max((s[1] for s in say if s[0] < a), default=0.0), min((s[0] for s in say if s[0] > a), default=x['secs'])
        if b - a < GAP or not music(x, a - ENDING, a, SUNGLIKE):  # a singer's pause; or a host who has just said what's next
            continue
        if before + 1 <= a and after - 1.5 >= b and (records or (after - before >= SUNG and music(x, before, after))):
            other = unlike(x, (a + b) / 2)
            if other >= ANOTHER or (b - a >= 1 and other >= OTHER):
                found.append((1, (a + b) / 2, 'song'))
    out = []
    for _, t, kind in sorted(found):  # its own breaks before the others
        if not any(a - 5 < t < b + 5 for a, b in away) and 20 <= t <= x['secs'] - 20 and all(abs(t - u) >= CLOSE for u, _ in out):
            out.append([round(t, 1), kind])
    return sorted(out)


def dead(x):
    """A recording's dead air: [[from, to], ...]. A tape can run on for minutes once its show is over, and have a hole in it
    where a break was wiped or it was turned over. Not a soft song, which is faint for as long and has something in it; nor a
    hole in the middle of a song, which would only have the show stop there, and which someone has to read. The levels are a
    second's each, so whatever's heard is outside these, by a tenth of a second or more."""
    out, a, level = [], None, x['lv']
    for t in range(len(level) + 1):
        if t < len(level) and level[t] <= FAINT:
            a = t if a is None else a
        elif a is not None:
            if a == 0 or t == len(level):
                if t - a >= RUNS_OUT:
                    out.append([a and a + 0.2, x['secs'] if t == len(level) else t - 0.1])
            elif t - a >= HOLE and statistics.median(level[a:t]) <= NOTHING and (x['sh'] not in RECORDS or level[a - 1] <= DIED_AWAY):
                out.append([a + 0.2, t - 0.1])
            a = None
    return out


def together(away, more):
    """A recording's breaks, and stretches that aren't the show either, those already in a break left out."""
    out = []
    for a, b in sorted([*away, *more]):
        if out and a <= out[-1][1] and b > out[-1][0]:
            out[-1][1] = max(b, out[-1][1])
        else:
            out.append([a, b])
    return out


def at_quiet(quiet, a, b):
    """The middle of the longest silence between two sentences, one ending about a and the next starting about b (the
    recognizer's times are a few tenths out); without one, just after the first."""
    near = [(min(v, b + 0.4) - max(u, a - 0.4), max(u, a - 0.4), min(v, b + 0.4)) for u, v in quiet if v > a - 0.4 and u < b + 0.4]
    return (max(near)[1] + max(near)[2]) / 2 if near and max(near)[0] > 0.1 else a + min(0.4, (b - a) / 2)


def at_return(x, quiet, a, b):
    """Where a show whose break was cut out goes from its host's last words before it, over about a, to the first after it,
    begun about b: at the jingle it comes back with, a run heard elsewhere too; at the longest silence; or as the host
    comes back, where neither tells."""
    jingle = min((u for u, *_ in x.get('rec', []) if a - 0.5 <= u <= b + 0.5), default=None)
    if jingle is not None:
        return max(a, jingle)
    return at_quiet(quiet, a, b) if any(u < b + 0.4 and v > a - 0.4 and v - u >= 0.3 for u, v in quiet) else b


def own(x):
    """When a tape started, seconds after midnight, by the times its hosts give: what most of them agree on, within three
    minutes. Of a tape whose name or show gives its start, only times within three quarters of an hour of it count; one
    without is an evening's. A time misheard, or a score heard as one, agrees with nothing. None where fewer than three
    agree, or two on a tape of an hour or less."""
    named, at = KS.starts(x['sh'], x['f']), []
    for a, *_, c in (s for s in x.get('say', []) if len(s) > 4):
        t = c * 60 + 30 - a  # a time said is up to a minute old
        t = t % 43200 + 43200 if named is None else t + 43200 * round((named * 60 - t) / 43200)
        if named is None or abs(t - named * 60) <= 2700:
            at.append(t)
    agree = max(([u for u in at if t <= u <= t + 180] for t in at), key=len, default=[])
    return round(statistics.median(agree)) if len(agree) >= (3 if x['secs'] > 3600 else 2) else None


def measured(data=DATA):
    """The measured recordings, each with its group's clusters; none of a show KOTW no longer has."""
    for path in sorted(glob.glob(os.path.join(data, 'kotwclocks_*.json.gz')), key=lambda p: int(re.search(r'_(\d+)\.', p)[1])):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            d = json.load(f)
        for x in d['files']:
            if 'error' not in x and x['sh'] in KS.SHOWS:
                yield x, d['clusters']


def points(x, clusters, heard=None, also=()):
    """A recording's line: its seconds, its own breaks and the other places it may stop. also: what of it others have
    (twins()). heard: what's been settled by hand."""
    heard = heard or {}
    if 'set' in heard:
        away = [list(c) for c in heard['set']]
    else:
        away = [snapped(x, a, b) for a, b in heard['cut']] if 'cut' in heard else cuts(x['sh'], x, clusters, also)
        if 'end' in heard:  # its tape runs on into something else
            end, _ = snapped(x, heard['end'], x['secs'])
            away = [[a, min(b, end)] for a, b in away if a < end] + [[end, round(x['secs'], 1)]]
    away = together(away, dead(x))
    zero = heard.get('own', own(x) if x['sh'] in OWN else None)
    ask = [] if 'set' in heard or 'cut' in heard else doubts(x, clusters, also)
    at = places(x, away, heard.get('records', x['sh'] in RECORDS))
    for t, kind in heard.get('at', []):
        at = sorted([p for p in at if abs(p[0] - t) >= CLOSE] + ([[t, kind]] if kind else []))
    if 'set' not in heard:  # else they're there, those cut out too
        away = sorted([*away, *([t, t] for t, kind in at if kind == 'own')])
    at = [p for p in at if p[1] != 'own']
    return {'d': x['secs'], 'cut': away, 'at': at, **({'own': zero} if zero is not None else {}), **({'ask': ask} if ask else {}), **({'out': True} if heard.get('out') else {}), **({'read': True} if 'set' in heard and 'part' not in heard else {})}


def dumps(found):
    return '{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}:{json.dumps(v, separators=(",", ":"))}' for k, v in sorted(found.items())) + '\n}\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--data', default=DATA)
    ap.add_argument('--show', help='only this show')
    ap.add_argument('--write', action='store_true', help='write research/kotw/points.json, the lines there already kept')
    a = ap.parse_args()
    heard = json.load(open(HEARD, encoding='utf-8')) if os.path.exists(HEARD) else {}
    found, hms = {}, lambda s: f'{int(s) // 60}:{int(s) % 60:02d}'
    known = list(measured(a.data))
    shared = twins([x for x, _ in known])
    for x, clusters in known:
        if a.show and x['sh'] != a.show:
            continue
        key = f"{x['i']}/{x['f']}"
        p = found[key] = points(x, clusters, heard.get(key), shared.get(key, ()))
        kept = p['d'] - sum(v - u for u, v in p['cut'])
        print(f"{x['sh']:11} {x.get('dt') or '':10} {x['f'][:44]:44} {hms(p['d']):>7}, {kept / p['d']:4.0%} the show; breaks " + (', '.join(f'{hms(u)}-{hms(v)}' for u, v in p['cut']) or 'none')
              + (f"; to read: {', '.join(f'{hms(u)}-{hms(v)}' for u, v in p['ask'])}" if 'ask' in p else '') + ''.join(f'; {n} {said}' for kind, said in (('song', 'silences between songs'), ('last', 'songs to leave it after'))
                                                                                                                         if (n := sum(k == kind for _, k in p['at']))) + ('; left out' if 'out' in p else ''))
    if a.write:
        old = json.load(open(POINTS, encoding='utf-8')) if os.path.exists(POINTS) else {}
        with open(POINTS, 'w', encoding='utf-8') as f:
            f.write(dumps({**old, **found}))
    assert KS.SHOWS  # the keys above are its


if __name__ == '__main__':
    main()
