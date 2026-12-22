#!/usr/bin/env python3
"""Where KOTW's recordings stop: what of each is the show and what its own station's commercials and news, and the places
in it where KOTW can break in, found in the measurements (research/kotw/measure.py, on GitHub's servers).

A recording is another small station's air, or a podcast of it, some with that station's breaks left in. Matt can't hear
them all to mark where (his calls of 11 and 18 Dec 2026), so this reads each second for what it's likely to be: a
commercial that ran all week recurs in the group's other recordings; a commercial's words are an address, a price, a web
site; a host says a break is coming, and says hello after it. A break is where those add up (split()), its edges put at
the sentences on either side of it. The places to stop in what's left are a song's end and the pauses in the talk
(places()), each with what stopping there costs: 0 at the show's own breaks, to 10.

research/kotw/points.json has what it finds, a recording a line: {"item/file": {"d": its seconds, "cut": [[from, to],
...], the stretches that aren't the show, "at": [[seconds, cost], ...], where it may stop, "own": for a tape that keeps its
own clock, when it started, in seconds after midnight, by the times its hosts give (own())}}; tools/kotw_week.py lays the
week out from it. heard.json beside it has the calls made by ear or from the transcripts, which stand over these.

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
         'basketball', 'football', 'baseball', 'softball', 'volleyball', 'legion', 'sox'}
# Shows that are mostly records: a song's end is the place to stop.
RECORDS = {'bps', 'drjazz', 'jamboree', 'mostly', 'rhythm', 'swing', 'frank', 'dusty', 'countdown', 'appalachian', 'edge', 'cmt', 'solidgold', 'mintz', 'clay', 'standard', 'wpxn', 'bigbroadcast', 'riders',
           'wlng', 'maddaddy', 'kvik', 'kcln', 'wgqr', 'kinkel'}
NEWS = {'standard', 'wpxn', 'wlng', 'mintz'}  # tapes with a newscast in them, which KOTW's own takes the place of
# Tapes whose hosts give the time: those that keep their own clock on KOTW (tools/kotw_week.py's 'live'), and an evening's
# in several files, which play in the order of it.
OWN = {'gmc', 'standard', 'wpxn', 'mintz'}

# What a second is worth, as evidence that it isn't the show: talk; a stretch heard elsewhere in the group; near a
# commercial's words; near a newscast's, where the show has none of its own; music with nobody talking.
TALK, AGAIN, SELLS, READS = -0.25, 1.2, 1.0, 1.0
NEAR = 6  # seconds either side of a sentence that sells, or reads the news
TURN = 14.0  # what going to a break or coming back costs, so a word or two doesn't make one
CUED = 4.0  # and where the host says so
LEAST, APART = 20, 25  # the shortest break, and the shortest stretch of show between two
REJOIN = 45  # seconds from "we'll be right back" to "welcome back" where the break between was cut out of the file


def evidence(x, clusters, news=False):
    """What each second of a recording is worth (above), and what turning at each costs: (worth, to a break, back)."""
    n = int(x['secs']) + 1
    ev, away, back = [TALK] * n, [TURN] * n, [TURN] * n
    for a, b, c in x.get('rec', []):
        v = clusters.get(str(c), {})
        if b - a >= NEAR and (v.get('files', 0) >= 2 or v.get('times', 0) >= 2):
            for t in range(max(0, int(a)), min(n, int(b) + 1)):
                ev[t] = AGAIN
    for a, b, _, kinds, *_ in x.get('say', []):
        sells = 'a' in kinds and not set(kinds) & set('br')
        if sells or (news and 'n' in kinds):
            for t in range(max(0, int(a) - NEAR), min(n, int(b) + NEAR + 1)):
                ev[t] = max(ev[t], SELLS if sells else READS)
        if 'b' in kinds:  # it's going to a break: from its last word to a few seconds on
            for t in range(max(0, int(b) - 1), min(n, int(b) + 9)):
                away[t] = CUED
        if 'r' in kinds:  # it's back: from a few seconds before to its first word
            for t in range(max(0, int(a) - 8), min(n, int(a) + 2)):
                back[t] = CUED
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


def edges(x, a, b):
    """A break's edges put where the talk stops and starts again: after the show's last sentence before it, and before
    its first one after."""
    say, end = x.get('say', []), x['secs']
    before = [s for s in say if s[1] <= a + 6 and s[1] >= a - 12 and 'a' not in s[3]]
    cue = [s for s in before if 'b' in s[3]]
    a = (cue or before or [[0, a]])[-1][1] + 0.3 if a > 1 else 0.0
    after = [s for s in say if s[0] >= b - 10 and s[0] <= b + 10 and 'a' not in s[3]]
    cue = [s for s in after if 'r' in s[3]]
    b = (cue or after or [[b]])[0][0] - 0.3 if b < end - 2 else end
    return round(a, 1), round(b, 1)


def cuts(key, x, clusters):
    """The stretches of a recording that aren't the show, by its measurements."""
    if key in WHOLE:
        return []
    out = []
    for a, b in split(*evidence(x, clusters, key in NEWS)):
        a, b = edges(x, a, b)
        if out and a - out[-1][1] < APART:
            out[-1][1] = max(b, out[-1][1])
        elif b - a >= LEAST or a < 1 or b > x['secs'] - 1:
            out.append([a, b])
    return [c for c in out if c[1] - c[0] >= 3]


def speech(x, w=4):
    """Each second's share of low-energy frames, smoothed over w seconds either side: high where someone talks, low in
    music."""
    lef = x['lef']
    c = [0]
    for v in lef:
        c.append(c[-1] + v)
    return [(c[min(len(lef), t + w + 1)] - c[max(0, t - w)]) / (min(len(lef), t + w + 1) - max(0, t - w)) for t in range(len(lef))]


def places(key, x, away):
    """Where a recording may stop outside its cuts: [[seconds, cost], ...], one at most in ten seconds, the cheapest."""
    say, quiet, found = x.get('say', []), [(a, b) for a, b, *_ in x.get('sil', [])], []
    if key in RECORDS:
        sp = speech(x)
        for a, b in quiet:  # between two songs, or a song and the talk after it
            was, now = sp[max(0, int(a) - 8)], sp[min(len(sp) - 1, int(b) + 8)]
            song = was < 20
            found.append(((a + b) / 2, (0.5 if now < 20 else 1.5) if song else 6.0 if now < 20 else 4.0))
    for n, (p, q) in enumerate(zip(say, say[1:], strict=False)):  # a pause in the talk
        gap = q[0] - p[1]
        if gap < 0.5:
            continue
        # where the show's own break was, cut out by whoever posted it: "we'll be right back", and soon "welcome back"
        back = next((k for k in range(n + 1, min(n + 9, len(say))) if 'r' in say[k][3] and say[k][0] - p[1] < REJOIN), None)
        if 'b' in p[3] and back is not None:
            cost = 0.5
        else:
            cost = (3.0 if 'b' in p[3] else 7 - 3 * min(1, gap / 1.5)) + (2 if key in RECORDS else 0)
        found.append((at_quiet(quiet, p[1], q[0]), cost))
    if key not in RECORDS:
        found += [((a + b) / 2, 5.0) for a, b in quiet if b - a >= 0.5]
    out = []
    for t, c in sorted(found):
        if any(a - 5 < t < b + 5 for a, b in away) or t < 20 or t > x['secs'] - 20:
            continue
        if out and t - out[-1][0] < 10:
            if c < out[-1][1]:
                out[-1] = [round(t, 1), round(c, 1)]
        else:
            out.append([round(t, 1), round(c, 1)])
    return out


def at_quiet(quiet, a, b):
    """The middle of the longest silence between two sentences, one ending about a and the next starting about b (the
    recognizer's times are a few tenths out); without one, just after the first."""
    near = [(min(v, b + 0.4) - max(u, a - 0.4), max(u, a - 0.4), min(v, b + 0.4)) for u, v in quiet if v > a - 0.4 and u < b + 0.4]
    return (max(near)[1] + max(near)[2]) / 2 if near and max(near)[0] > 0.1 else a + min(0.4, (b - a) / 2)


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
    """The measured recordings, each with its group's clusters."""
    for path in sorted(glob.glob(os.path.join(data, 'kotwclocks_*.json.gz')), key=lambda p: int(re.search(r'_(\d+)\.', p)[1])):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            d = json.load(f)
        for x in d['files']:
            if 'error' not in x:
                yield x, d['clusters']


def points(x, clusters, heard=None):
    """A recording's line: its seconds, its cuts and its places to stop."""
    heard = heard or {}
    away = heard['cut'] if 'cut' in heard else cuts(x['sh'], x, clusters)
    at = heard.get('own', own(x) if x['sh'] in OWN else None)
    return {'d': x['secs'], 'cut': away, 'at': places(x['sh'], x, away), **({'own': at} if at is not None else {})}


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
    for x, clusters in measured(a.data):
        if a.show and x['sh'] != a.show:
            continue
        key = f"{x['i']}/{x['f']}"
        p = found[key] = points(x, clusters, heard.get(key))
        kept = p['d'] - sum(v - u for u, v in p['cut'])
        print(f"{x['sh']:11} {x.get('dt') or '':10} {x['f'][:44]:44} {hms(p['d']):>7}, {kept / p['d']:4.0%} the show; breaks " + (', '.join(f'{hms(u)}-{hms(v)}' for u, v in p['cut']) or 'none') + f"; {len(p['at'])} places to stop")
    if a.write:
        old = json.load(open(POINTS, encoding='utf-8')) if os.path.exists(POINTS) else {}
        with open(POINTS, 'w', encoding='utf-8') as f:
            f.write(dumps({**old, **found}))
    assert KS.SHOWS  # the keys above are its


if __name__ == '__main__':
    main()
