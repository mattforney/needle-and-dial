#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""What a round of listening heard near each likely break (the `around` of research/kotw/listen.py), and the places in it
where one thing stops and another starts: a quiet spell, or a join where one sound is cut into another. Each has the seconds
to stop and come back at, what's on either side of it, and the measures by which breaks.py learns which are a show's own
breaks (docs/weekly.md, "Where its shows stop"). Needs numpy.
"""
import json
import re

SHADES = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-'  # research/kotw/listen.py's, quiet to loud, 1.2 dB each
BANDS, COLUMNS, FRAMES = 32, 20, 25  # its pictures' bands of pitch, their columns a second, and its levels a second
STAMP = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ')
SHOWS = ['c2c', 'deal', 'hendrie', 'imus', 'laporte', 'leykis', 'limbaugh', 'maxa', 'mitd', 'mitdbell', 'nye']
CUES = [  # what's said before a break or after it
    r"\b(be|come|we're|we'll|get|right) back\b|right back|back (after|with|in|to)\b|when we (come|return)|return(ing)? (in|with|after)",
    r"stay (tuned|with|right|where)|don't go (away|any)|hang on|hold on|stick around|coming up|up next|next hour|after (this|these|the)\b",
    r"coast to coast|art bell|high desert|kingdom of ny|premiere|midnight in the|heather wade|dark matter|rush limbaugh|e ?i ?b|excellence in|imus|kcaa|"
    r"phil hen|gordon deal|this morning|america'?s first|rm world|rudy maxa|tom leykis|tom like|leykis show|like is show|tech guy|leo laporte|kfi|more stimulating|talk radio",
    r"# # #|800|call|dial|e-?mail|website|dot com|\.com",
    r"good ?bye|good night|see you|talk to you|so long|bye",
    r"welcome back|good (morning|evening|afternoon)|here (i am|we are)|once again|back (now|to)|i'm (art|phil|gordon|leo|tom|heather|rush|robert|rudy)|glad (to|you)|you'?re listening"]
OWN = 2  # which of those is the shows' own names and stations, WEMP's; and KOTW's shows have these, other towns' stations
TOWNS = (r"clarksville|w ?j ?z ?m|athens|limestone county|w ?k ?a ?c|dubuque|k ?d ?t ?h|tri-?states|k ?b ?n ?d|\bbend\b|central oregon|greenfield|w ?h ?a ?i|champaign|w ?d ?w ?s|w ?p ?x ?n|"
         r"sag harbor|w ?l ?n ?g|sycamore|de ?kalb|w ?l ?b ?k|sturgis|k ?r ?c ?s|great barrington|w ?s ?b ?s|mitchell|k ?o ?r ?n|flora|w ?n ?o ?i|americana|jamboree|dr\.? jazz|unshackled|"
         r"appalachian|countdown|preservation|tailgate|garden talk|spotlight|thrifty|father time|coach(es)? show|news ?/? ?talk|am radio|you'?re listening|tuned to")


def clock(text):
    """Seconds, from '1:02:03.45', '62:03.45' or '3723.45'."""
    return sum(float(x) * 60 ** n for n, x in enumerate(reversed(text.split(':'))))


def stamp(t):
    return f'{int(t // 60)}:{t % 60:05.2f}'


def heard(paths):
    """Every stretch in a round's logs: {'sh': its show, 'key': (item, file), 'a', 'b': from and to, 'w': its words, 'v', 'm':
    how far under full scale the voices and the rest are, FRAMES a second, 'k': how much it sounds like speech, singing and
    music, four a second, 'pv', 'pm': the voices and the rest drawn, in decibels}."""
    import numpy as np
    shade, out, key, show = {c: k * 1.2 for k, c in enumerate(SHADES)}, {}, None, None
    for p in paths:
        with open(p, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = STAMP.sub('', line.rstrip('\n'))
                if line.startswith('## '):
                    show, item, *_, name, _length = (x.strip() for x in line[3:].split(' | '))
                    show, key = show.removeprefix('wemp-'), (item, name)
                elif m := re.match(r'\[([\d:.]+) to ([\d:.]+) (apart|voices|rest)\] (.*)$', line):
                    at = (key, clock(m[1]), clock(m[2]))
                    if m[3] == 'apart':
                        x = json.loads(m[4])
                        out[at] = {'sh': show, 'key': key, 'a': at[1], 'b': at[2], 'w': x['w'], 'v': np.array(x['v'], float), 'm': np.array(x['m'], float), 'k': np.array(x['k'], float)}
                    else:
                        out[at]['p' + m[3][0].replace('r', 'm')] = np.array([shade[c] for c in m[4]]).reshape(-1, BANDS)
    return [x for x in out.values() if 'pm' in x]


def level(x):
    """How loud a stretch is, the voices and the rest together, each frame: decibels, under 0."""
    import numpy as np
    return 10 * np.log10(10 ** (-x['v'] / 10) + 10 ** (-x['m'] / 10))


def quiets(loud, least=3, down=14):
    """The quiet spells of a stretch, [(first frame, frame it's over by, how far down)]: at least this many frames, this many
    decibels under the louder of the second and a half before and the one after."""
    import numpy as np
    n, reach, wide = len(loud), 38, 34
    around = np.percentile(np.lib.stride_tricks.sliding_window_view(np.pad(loud, reach, constant_values=-80), wide), 70, axis=1)
    usual = np.maximum(around[:n], around[np.minimum(np.arange(n) + reach + 4, len(around) - 1)])
    out, k, low = [], 0, loud < usual - down
    while k < n:
        j = k
        while j < n and low[j]:
            j += 1
        if j - k >= least:
            out.append((k, j, float(usual[k:j].max() - np.median(loud[k:j]))))
        k = max(j, k + 1)
    return out


def joins(x, least=1.8, most=30):
    """The seconds of a stretch where its sound changes for good, [(second, how many times the usual change)]: what's drawn
    either side of a moment set against each other, over a moment and over seconds, the music by itself too."""
    import numpy as np

    def change(drawn, seconds):  # at each column's start: the bands' levels after it against those before it
        w, n, run = round(seconds * COLUMNS), len(drawn), np.vstack([np.zeros(BANDS), np.cumsum(np.maximum(drawn, 18.), 0)])
        at = np.arange(3, n - 3)
        lo, hi, out = np.maximum(0, at - w), np.minimum(n, at + w), np.zeros(n)
        out[3:n - 3] = np.abs((run[at] - run[lo]) / (at - lo)[:, None] - (run[hi] - run[at]) / (hi - at)[:, None]).mean(1)
        return out

    n = min(len(x['pv']), len(x['pm']))
    rest = x['pm'][:n]
    both = 10 * np.log10(10 ** (x['pv'][:n] / 10) + 10 ** (rest / 10))
    curve = .6 * change(both, .15) + change(both, .5) + .8 * change(rest, 1) + .8 * change(rest, 2)
    usual, out = float(np.median(curve)) + 1e-6, []
    for _ in range(most):
        k = int(np.argmax(curve))
        if curve[k] < least * usual:
            break
        out.append((x['a'] + k / COLUMNS, float(curve[k] / usual)))
        curve[max(0, k - 6):k + 7] = -1
    return sorted(out)


def voiced(x):
    """When someone's talking in a stretch: [(from, to)] in seconds, a pause under a third of a second bridged."""
    import numpy as np
    on, out, k = x['v'] <= np.percentile(np.minimum(x['v'], x['m']), 20) + 14, [], 0
    while k < len(on):
        j = k
        while j < len(on) and on[j:j + 8].any():
            j += 1
        if j - k >= 4:
            out.append((x['a'] + k / FRAMES, x['a'] + j / FRAMES))
        k = max(j, k + 1)
    return out


def places(x):
    """Where one thing may stop and another start in a stretch, in order: {'a', 'b': from and to (the same at a join), 'quiet':
    whether it's a quiet spell, 's': how far down it goes, or how great the change, 'through': whether a voice goes on across
    it, 'gone', 'next': the seconds from the last voice to it and from it to the next, 'last': no voice after it, 'mb', 'ma':
    how much the 3 seconds before and after sound like music, of 100, 'lb', 'la', 'la3': how loud it is right before, right
    after and in the seconds after, against the stretch's loud}."""
    import numpy as np
    loud, talk, start = level(x), voiced(x), x['a']
    top, still = float(np.percentile(loud, 80)), quiets(loud)
    at = [(start + k / FRAMES, start + j / FRAMES, True, s) for k, j, s in still]
    at += [(t, t, False, s) for t, s in joins(x) if not any(a - .15 <= t <= b + .15 for a, b, _, _ in at)]

    def how_loud(a, b):
        got = loud[max(0, round((a - start) * FRAMES)):max(0, round((b - start) * FRAMES))]
        return round(float(np.median(got)) - top) if len(got) else round(-80 - top)

    def music(a, b):
        got = x['k'][max(0, round((a - start) * 4)):max(0, round((b - start) * 4)), 2]
        return round(float(got.mean())) if len(got) else 0

    out = []
    for a, b, quiet, s in sorted(at):
        before, after = [v for v in talk if v[0] < a - .05], [v for v in talk if v[1] > b + .15]
        out.append({'a': round(a, 2), 'b': round(b, 2), 'quiet': quiet, 's': round(s, 1), 'through': any(v[0] < a - .3 and v[1] > b + .3 for v in talk),
                    'gone': round(max(0, a - before[-1][1]), 2) if before else 9, 'next': round(max(0, after[0][0] - b), 2) if after else round(x['b'] - b, 2), 'last': not after,
                    'mb': music(a - 3, a), 'ma': music(b, b + 3), 'lb': how_loud(a - 1.2, a - .05), 'la': how_loud(b + .05, b + 1.2), 'la3': how_loud(b + .5, b + 3)})
    return out


def said(x, p):
    """The words of the 14 seconds before a place, and of the 16 after it."""
    text = lambda ws: ' '.join(str(w[2]) for w in ws)  # noqa: E731
    return text(w for w in x['w'] if p['a'] - 14 < w[1] <= p['a'] + .35), text(w for w in x['w'] if p['b'] - .35 <= w[0] < p['b'] + 16)


def closer(x, t, reach=6):
    """The seconds either side of a moment, as lines to read: its words with where each starts, then how far under full scale
    the voices are and the rest is, the loudest of each 0.12 s (speech is about 15 to 35, a silence 60 to 80)."""
    a, b = max(t - reach, x['a']), min(t + reach, x['b'])
    out = [' '.join(f'{w[2]}<{stamp(w[0])}>' for w in x['w'] if a - .3 <= w[0] <= b)]
    first, last = round((a - x['a']) * FRAMES), min(len(x['v']), round((b - x['a']) * FRAMES))
    for k in range(first, last - 2, 60):
        steps = range(k, min(k + 60, last - 2), 3)
        out += [f"{stamp(x['a'] + k / FRAMES) if y == 'v' else '':>10} {name} {' '.join(f'{x[y][q:q + 3].min():2.0f}' for q in steps)}" for y, name in (('v', 'voices'), ('m', '  rest'))]
    return out


def spells(x, first, last):
    """The quiet spells between two moments of a stretch, as lines to read, with the words either side: those after a finished
    line, and any of a third of a second or more. Fainter and shorter ones than places() takes are among them, because a host's
    pause before a jingle can be a tenth of a second and only 8 decibels down."""
    out = []
    for k, j, down in quiets(level(x), least=2, down=8):
        p = {'a': x['a'] + k / FRAMES, 'b': x['a'] + j / FRAMES}
        before, after = said(x, p)
        if first <= p['a'] <= last and (before[-1:] in ('.', '?', '!') or p['b'] - p['a'] > .33):
            out.append(f"{stamp(p['a'])} to {stamp(p['b'])}, {down:.0f} dB down | {' '.join(before.split()[-9:])} || {' '.join(after.split()[:9])}")
    return out


def measures(x, p, its):
    """A place's measures, for learning by: its own, how it compares with the stretch's others (its), what's said, the show."""
    empty = lambda q: min(q['gone'], 12) + min(q['next'], 30) + q['b'] - q['a']  # noqa: E731  (seconds with nobody talking)
    near = [q for q in its if q is not p and abs(q['a'] - p['a']) < 3]
    before, after = (t.lower() for t in said(x, p))
    texts = (' '.join(before.split()[-8:]), before, ' '.join(after.split()[:12]), after)
    cues = CUES if x['sh'] in SHOWS else [*CUES[:OWN], TOWNS, *CUES[OWN + 1:]]
    return [round(float(v), 2) for v in (
        p['quiet'], not p['quiet'], p['s'] * p['quiet'], p['s'] * (not p['quiet']), min(p['b'] - p['a'], 8), p['through'], min(p['gone'], 12), min(p['next'], 30), empty(p),
        p['mb'], p['ma'], p['lb'], p['la'], p['la3'], p['last'],
        sum(empty(q) > empty(p) + .01 for q in its), max([q['s'] for q in near if not q['quiet']], default=0), max([q['s'] for q in near if q['quiet']], default=0),
        max(q['b'] - q['a'] for q in its) - (p['b'] - p['a']), len(near),
        *(bool(re.search(cue, t)) for cue in cues for t in texts), *(x['sh'] == s for s in SHOWS))]


def settle(x, p):
    """The seconds to stop and to come back at. In a quiet spell the show stops 0.15 s after it starts and comes back 0.06
    before it ends. At a join it's a hundredth either side of the moment the levels themselves change most, or of the middle
    of the dip between, within 0.12 s of where the drawing has it."""
    import numpy as np
    if p['quiet']:
        stop = min(p['a'] + .15, p['b'] - .03)
        return round(stop, 2), round(max(p['b'] - .06, stop), 2)
    loud, k0 = level(x), round((p['a'] - x['a']) * FRAMES)
    k0 = min(max(k0, 5), len(loud) - 5)
    dips = [k for k in range(k0 - 3, k0 + 3) if min(loud[k - 1], loud[k + 1]) - loud[k] >= 8]
    if dips:
        t = x['a'] + (min(dips, key=lambda k: loud[k]) + .5) / FRAMES
    else:
        turn = lambda k: sum(abs(np.minimum(y[k:k + 2], 60).mean() - np.minimum(y[k - 2:k], 60).mean()) for y in (x['v'], x['m']))  # noqa: E731
        t = x['a'] + max(range(k0 - 3, k0 + 4), key=turn) / FRAMES
    return round(t - .01, 2), round(t + .01, 2)
