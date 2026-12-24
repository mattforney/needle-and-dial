#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Tom Leykis's station breaks found in the recordings Matt hasn't heard, from his calls on those he has.

Some of Leykis's recordings are KLSX airchecks, the station's breaks in them (commercials, traffic, news): 26 Dec
2003's first three hours, 29 Dec 2003's first, a few stray seconds at the end of 2 Jan 2004's third. The rest were
posted with the breaks already edited out, about 36 minutes of show an hour, as an aircheck's hour holds once its
breaks are cut. His notes of 19 Dec 2026 on 26 Dec 2003's first hour (research/wemp/leykis_heard.json) name each of
its breaks from its exact break point to where the recording returns to Leykis; his marks that afternoon on the
listening page's clips called every start and end this found on the other airchecks right (so they're his calls too,
each of those hours "whole", every break in it called), and two stretches of 29 Dec 2003's first hour, away from the
breaks it found, part of a break ("station" calls). From them, with the clocks survey's measures
(research/library/clocks_leykis.json.gz, research/wemp/clocks.py: what recurs across the show's files, the silences),
this learns:

  kinds    each recurring stretch of the whole hours: the station's (three quarters or more of it in his cuts), the
           show's (a quarter or less: Leykis's sweepers and bumpers, which also recur on the edited days), or an edge
           (between: one of his break points falls inside it, and where); and the station's for what he marked part of
           a break. A stretch those hours don't have is the station's if it recurs only on airchecks and is a spot's
           length (25 to 65 seconds) or sits within GAP of one of the station's stretches; the show's if it recurs on
           three days or more, one of them edited; else unknown.
  breaks   the station's stretches, GAP or less apart, are a break if a commercial or a stretch he marked is among them
           (a jingle alone isn't one, but for the station's last seconds or first in a recording), and a break that
           opens with the news (the stretch his "commercial/news break" opens with) holds as long after it as his did.
           A break begins inside an edge where his break point fell in it; else as long after a going-out stretch of
           the show (SHOW_LOOK or less before it) as his did; else at the first silence in the SIL_LOOK seconds before
           its first station stretch, else 10 seconds before; where that's a guess before a jingle, its commercials may
           come first and not recur, so the last pause in the talk before it (ALT_LOOK or less) is a clip to mark too.
           It ends where a stretch of the show starts (RETURN_LOOK or less after its last station stretch), else as
           long after its last stretch as his breaks ended after theirs: a short one (a jingle, a traffic report after
           it) or a spot. An aircheck's hour ends in the top of the hour's break, from a recurring stretch in its last
           TOP seconds.
  unsure   on an aircheck, a stretch that recurs only on airchecks, unknown, uncalled and away from every break found:
           the station's, maybe, in a break whose commercials don't recur.

On his own hour, each break left out in turn and found from the rest (19 Dec 2026): all five found; the starts 0, 2
and 14 seconds from his where the break opens with a commercial or a sweeper, but 6 and 72 seconds late where it opens
with the news or traffic, which don't recur; the ends 0 to 14 seconds from his. Of the twelve breaks it then found on
the other airchecks, he marked every start and end right, and two stretches it left unsure a break: from them it
found one more in 29 Dec 2003's first hour, 37:19 to 38:55, its start a guess, and he marked the last pause in the talk
before it, 35:38, a break and its end right, so that break runs from 35:38 to 38:56. Every break of the beta's airchecks
is his call now: none left to mark.

  python3 research/wemp/leykis_find.py --data DIR [--cuts] [--checks OUT]

prints the test and what it finds on every recording with a break; --cuts writes the breaks into research/wemp/cuts.json
(his calls, and the breaks found that his calls don't settle), the stretches the weekday draft takes out of each
recording; --checks OUT writes the listening page's clips (research/wemp/listen.py's checks): on the beta's days, or
those --days D,D names (the weekly measuring run's: the week's), the start and end of each break found that his calls
don't settle, and the unsure stretches.
"""
import argparse, collections, gzip, json, os, statistics as st, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import wemp_points as WP  # noqa: E402

HEARD = os.path.join(ROOT, 'research', 'wemp', 'leykis_heard.json')
CUTS = os.path.join(ROOT, 'research', 'wemp', 'cuts.json')
SPOT = (25, 65)    # seconds: a recurring stretch this long is a commercial (30 or 60), the show's own sweepers being shorter
GAP = 75           # station stretches this close are one break
EDGE_LOOK = 90     # an edge anchors a break whose first station stretch is this close after it
SHOW_LOOK = 20     # a stretch of the show this close before a break is its going-out sweeper
RETURN_LOOK = 60   # a stretch of the show this close after a break's last station stretch is where Leykis returns
SIL_LOOK = 25      # else a break begins at the first silence this close before its first station stretch
TOP = 90           # an aircheck's hour ends in the top of the hour's break, from a recurring stretch this close to its end
EDGE_OF_FILE = 60  # a break this close to the start or end of its file runs to it
ALT_LOOK = 150     # where a break's start is a guess before a jingle, the last pause in the talk this close before it
# The beta's days of the show (research/wemp/weekdays.md), the clips' days
BETA = {'2003-12-26', '2003-12-29', '2004-01-02', '2004-12-13', '2004-12-14', '2004-12-15', '2004-12-16', '2004-12-17',
        '2004-12-20', '2004-12-22', '2004-12-28', '2004-12-29', '2004-12-30', '2005-12-20', '2005-12-22'}


def fmt(s):
    return f'{int(s) // 60}:{int(s) % 60:02d}'


def load(data):
    with gzip.open(os.path.join(data, 'clocks_leykis.json.gz'), 'rt', encoding='utf-8') as f:
        return [x for x in json.load(f)['files'] if 'error' not in x and 'lv' in x]


def overlap(a, b, cuts):
    return sum(max(0, min(b, c1) - max(a, c0)) for c0, c1 in cuts)


def learn(files, calls, whole, hide=None):
    """What his calls say (the module's docstring): {kind: {cluster: station|show|edge}, edge_at: {cluster: seconds into
    it}, news: {cluster}, news_after, after_show, tail_short, tail_spot}, from the hours whose every break is called
    (whole), and a station's kind for the stretches he marked part of a break anywhere. hide: (key, from, to), a stretch
    of a heard recording to learn nothing from (the test's break left out)."""
    hidden = lambda k, a, b: hide and k == hide[0] and a < hide[2] and b > hide[1]  # noqa: E731
    cutsby = {k: WP.called_cuts(v) for k, v in calls.items() if k in whole}
    ins, tot, edge_at = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for x in files:
        k = (x['i'], x['f'])
        for s, t, c in x['rec'] if k in cutsby else []:
            if hidden(k, s, t):
                continue
            ins[c] += overlap(s, t, cutsby[k])
            tot[c] += t - s
            edge_at[c] += [c0 - s for c0, _c1 in cutsby[k] if s < c0 < t]
    kind = {c: 'station' if ins[c] >= 0.75 * tot[c] else 'show' if ins[c] <= 0.25 * tot[c] else 'edge' for c in tot}
    marked = set()
    for x in files:  # what he marked part of a break, where he hasn't called its start and end
        for a, b, call, _w in calls.get((x['i'], x['f']), []):
            if call == 'station':
                marked |= {c for s, t, c in x['rec'] if s < b + 1 and t > a and kind.get(c, 'station') == 'station'}
    kind.update({c: 'station' for c in marked})
    news, news_after, after_show, tail_short, tail_spot = set(), [], [], [], []
    for x in files:
        k = (x['i'], x['f'])
        if k not in cutsby:
            continue
        for a, b, call, what in calls[k]:
            if call == 'cut' and 'news' in what and not hidden(k, a, b + 1):
                first = min(((s, c) for s, t, c in x['rec'] if a <= s < b + 1 and kind.get(c) == 'station'), default=None)
                if first:
                    news.add(first[1])
                    news_after.append(b + 1 - first[0])
        for c0, c1 in cutsby[k]:
            inside = sorted((s, t, c) for s, t, c in x['rec'] if c0 - 1 <= s < c1 and kind.get(c) == 'station')
            if hidden(k, c0, c1) or not inside or c1 >= x['secs'] - 1:
                continue
            going = [t for s, t, c in x['rec'] if kind.get(c) == 'show' and t <= c0 and inside[0][0] - t <= SHOW_LOOK]
            if going:
                after_show.append(c0 - max(going))
            last = inside[-1]
            if not any(kind.get(c) in ('show', 'edge') and last[1] <= s <= last[1] + RETURN_LOOK for s, _t, c in x['rec']):
                (tail_short if last[1] - last[0] < 10 else tail_spot).append(c1 - last[1])
    med = lambda v, d: st.median(v) if v else d  # noqa: E731
    return {'kind': kind, 'marked': marked, 'edge_at': {c: st.median(v) for c, v in edge_at.items() if v}, 'news': news,
            'news_after': max(news_after, default=0), 'after_show': med(after_show, 6.0), 'tail_short': med(tail_short, 30.0),
            'tail_spot': med(tail_spot, 4.0)}


def kinds(files, M):
    """Each recording's recurring stretches, [from, to, cluster, kind], and the airchecks among the recordings."""
    kind = M['kind']
    air = {(x['i'], x['f']) for x in files if any(kind.get(c) == 'station' for _s, _t, c in x['rec'])
           or sum(1 for s, t, _c in x['rec'] if SPOT[0] <= t - s <= SPOT[1]) >= 2}
    occ, near = collections.defaultdict(list), set()
    for x in files:
        sta = [(s, t) for s, t, c in x['rec'] if kind.get(c) == 'station']
        for s, t, c in x['rec']:
            occ[c].append(((x['i'], x['f']), x['dt']))
            if any(s - t2 <= GAP and s2 - t <= GAP for s2, t2 in sta):
                near.add(c)

    def k(c, s, t):
        if c in kind:
            return kind[c]
        only_air = all(o[0] in air for o in occ[c])
        if only_air and (SPOT[0] <= t - s <= SPOT[1] or c in near):
            return 'station'
        if len({o[1] for o in occ[c]}) >= 3 and not only_air:
            return 'show'
        return 'unknown-air' if only_air else 'unknown'
    return {(x['i'], x['f']): sorted([s, t, c, k(c, s, t)] for s, t, c in x['rec']) for x in files}, air


def breaks(x, rec, M, aircheck):
    """The station's breaks in a recording: [[from, to, how it begins, how it ends], ...], seconds into it."""
    runs = []
    for s, t, c, kd in rec:
        if kd != 'station':
            continue
        news_on = runs and runs[-1][4] is not None and s <= runs[-1][4] + M['news_after']
        sure = SPOT[0] <= t - s <= SPOT[1] or c in M['marked']  # a commercial, or what he marked part of a break
        if runs and (s - runs[-1][1] <= GAP or news_on):
            runs[-1][1], runs[-1][3], runs[-1][5] = max(runs[-1][1], t), (s, t, c), runs[-1][5] or sure
            if runs[-1][4] is None and c in M['news']:  # the news's opening, after a jingle before it
                runs[-1][4] = s
        else:
            runs.append([s, t, (s, t, c), (s, t, c), s if c in M['news'] else None, sure])
    secs = x['secs']
    # A jingle alone isn't a break, but for the station's last seconds in a recording or its first: a break has a commercial
    runs = [r for r in runs if r[5] or r[0] < EDGE_OF_FILE or r[1] > secs - EDGE_OF_FILE]
    if aircheck and secs >= 50 * 60:  # the top of the hour's break, which an aircheck's hour ends in
        tail = [r for r in rec if r[3] in ('station', 'unknown-air', 'unknown') and r[0] >= secs - TOP]
        if tail and not any(r[1] >= tail[0][0] - GAP for r in runs):
            runs.append([tail[0][0], secs, tuple(tail[0][:3]), tuple(tail[-1][:3]), None, True])
    out = []
    for s0, e0, first, last, _news, _sure in sorted(runs):
        edge = [r for r in rec if r[3] == 'edge' and r[2] in M['edge_at'] and r[0] < s0 and s0 - r[1] <= EDGE_LOOK]
        going = [r for r in rec if r[3] == 'show' and r[1] <= s0 and s0 - r[1] <= SHOW_LOOK]
        sil = [q for q in x['sil'] if s0 - SIL_LOOK <= q[0] < s0]
        if edge:
            start, how = edge[-1][0] + M['edge_at'][edge[-1][2]], f'as far into the sweeper at {fmt(edge[-1][0])} as your break point was'
        elif going:
            start, how = min(going[-1][1] + M['after_show'], s0), f'{M["after_show"]:.0f} s after the sweeper at {fmt(going[-1][0])}'
        elif sil:
            start, how = sil[0][1], 'at a pause just before its first commercial or jingle'
        else:
            start, how = max(0.0, s0 - 10), '10 s before its first commercial or jingle'
        # Where that's a guess before a jingle, its commercials may come before it, not recurring: the last pause in the talk
        alt = None
        if not (edge or going or sil) and first[1] - first[0] < 10:
            alt = max((q[1] for q in x['sil'] if q[1] <= s0 and s0 - q[1] <= ALT_LOOK and q[1] - q[0] >= 0.3), default=None)
        if start < EDGE_OF_FILE:
            start, how = 0.0, 'from the start of the file'
        back = [r for r in rec if r[3] in ('show', 'edge') and e0 <= r[0] <= e0 + RETURN_LOOK]
        short = last[1] - last[0] < 10
        if e0 >= secs - 1:
            end, why = secs, 'to the end of the file'
        elif back:
            end, why = back[0][0], 'where a stretch of the show starts'
        else:
            end = e0 + (M['tail_short'] if short else M['tail_spot'])
            why = (f'{M["tail_short"]:.0f} s after its last jingle, for the traffic report after it' if short
                   else f'{M["tail_spot"]:.0f} s after its last commercial')
        if secs - end < EDGE_OF_FILE:
            end, why = secs, 'to the end of the file'
        out.append([round(start, 1), round(end, 1), how, why, alt and round(alt, 1)])
    return out


def unsure(x, rec, found, aircheck, occ, calls):
    """An aircheck hour's stretches (one of 50 minutes or more, the station's breaks in it) that recur only on airchecks,
    on another recording too, unknown, away from every break found and not yet called."""
    if not aircheck or x['secs'] < 50 * 60:
        return []
    called = [(a, b + 1) for a, b, _c, _w in calls.get((x['i'], x['f']), [])]
    return [r for r in rec if r[3] == 'unknown-air' and len(occ[r[2]]) >= 2 and not any(b[0] - GAP <= r[0] <= b[1] + GAP for b in found)
            and not any(a < r[1] and r[0] < b for a, b in called)]


def recordings_of(files):
    """Each cluster's recordings."""
    occ = collections.defaultdict(set)
    for x in files:
        for _s, _t, c in x['rec']:
            occ[c].add((x['i'], x['f']))
    return occ


def scan(files, calls, whole, hide=None):
    M = learn(files, calls, whole, hide)
    K, air = kinds(files, M)
    found = {k: breaks(x, K[k], M, k in air) for x in files for k in [(x['i'], x['f'])]}
    return M, K, air, found


def open_breaks(x, calls, whole, found):
    """The breaks found in a recording that his calls don't settle: none where every break is called, else those that
    overlap no break he called."""
    k = (x['i'], x['f'])
    if k in whole:
        return []
    called = WP.called_cuts(calls.get(k, []))
    return [b for b in found[k] if not any(c0 < b[1] and b[0] < c1 for c0, c1 in called)]


def cuts_of(x, calls, whole, found):
    """What a recording loses: the breaks he called (or marked right), and those found that his calls don't settle."""
    k = (x['i'], x['f'])
    called = [[float(a), float(min(b, x['secs']))] for a, b in WP.called_cuts(calls.get(k, []))]
    return sorted(called + [[b[0], b[1]] for b in open_breaks(x, calls, whole, found)])


def test(files, calls, whole):
    """Each break of the hours whose every break is called, left out in turn and found from the rest:
    [(key, his from, to, found from, to or None)]."""
    out = []
    for k in sorted(whole):
        x = next(x for x in files if (x['i'], x['f']) == k)
        for c0, c1 in WP.called_cuts(calls[k]):
            _M, _K, _air, found = scan(files, calls, whole, hide=(k, c0 - 30, c1 + 30))
            near = [b for b in found.get(k, []) if b[1] > c0 - 60 and b[0] < c1 + 60]
            b = min(near, key=lambda b: abs(b[0] - c0) + abs(b[1] - c1), default=None)
            out.append((k, c0, min(c1, x['secs']), b and b[0], b and b[1]))
    return out


def write_cuts(files, calls, whole, found):
    """research/wemp/cuts.json's Leykis recordings (cuts_of())."""
    with open(CUTS, encoding='utf-8') as f:
        d = json.load(f)
    leykis = {x['i'] for x in files}
    d = {k: v for k, v in d.items() if k not in leykis}
    by = collections.defaultdict(dict)
    for x in sorted(files, key=lambda x: (x['i'], x['f'])):
        cuts = cuts_of(x, calls, whole, found)
        if cuts:
            by[x['i']][x['f']] = cuts
    d['_'] = ("Stretches of a recording that don't air, [from, to] in seconds, by item and file (tools/wemp_weekdays.py). Tom "
              "Leykis's KLSX airchecks, the station's breaks in them (Matt's call of 12 Dec 2026: his Christmas best-of of 26 Dec "
              "2003 keeps its show and loses its ads): each break as Matt called it, or as research/wemp/leykis_find.py found it "
              "from his calls and he marked its start and end right (his notes and marks of 19 Dec 2026, "
              "research/wemp/leykis_heard.json); where his calls don't settle a break, as it finds it, its start and end clips on "
              "the listening page to mark.")
    d.update(by)
    with open(CUTS, 'w', encoding='utf-8') as f:
        f.write('{"_": ' + json.dumps(d['_'], ensure_ascii=False) + ',\n')
        items = [k for k in d if k != '_']
        for n, i in enumerate(items):
            f.write(json.dumps(i) + ': {\n' + ',\n'.join(json.dumps(fn) + ': ' + json.dumps(v) for fn, v in d[i].items()) + '\n}'
                    + (',' if n < len(items) - 1 else '') + '\n')
        f.write('}\n')


def checks(files, K, air, found, calls, whole, days=BETA):
    """The listening page's clips: on the days (the beta's), the start and end of each break found that his calls don't
    settle (and where its start is a guess before a jingle, the last pause in the talk before it), and the unsure
    stretches."""
    out, occ = [], recordings_of(files)
    for x in sorted(files, key=lambda x: (x['dt'], x['f'])):
        k = (x['i'], x['f'])
        if x['dt'] not in days or k in whole:
            continue
        items, bs = [], open_breaks(x, calls, whole, found)
        for a, b, how, why, alt in bs:
            if alt is not None and alt < a - 10:
                items.append({'t': round(alt), 'kind': 'unsure', 'why': f'the break already on here? the last pause in the talk before it, '
                              f'{round(a - alt)} s before the start the scan gives it; its commercials don’t recur'})
            if a > 0:
                items.append({'t': round(a), 'kind': 'placed', 'why': f'the break’s start? {how}'})
            if b < x['secs']:
                items.append({'t': round(b), 'kind': 'placed', 'why': f'Leykis back? {why}'})
        for s, t, _c, _kd in unsure(x, K[k], found[k], k in air, occ, calls):
            items.append({'t': round(s), 'kind': 'unsure', 'why': f'a break the scan missed? {round(t - s)} s here recur only on KLSX’s airchecks, '
                          'away from the breaks it found'})
        if items:
            n = len(bs)
            out.append({'show': 'The Tom Leykis Show', 'i': x['i'], 'f': x['f'], 'dt': x['dt'], 'secs': x['secs'],
                        'note': (('A break' if n == 1 else f'{n} breaks') + ' the scan found from your notes and marks that they don’t settle '
                                 'yet: its start and end. Is each right? Where one’s wrong, tell me where it is.' if n else
                                 'Nothing the scan found to cut, but a stretch that recurs only on KLSX’s airchecks.'),
                        'items': sorted(items, key=lambda it: it['t'])})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'), help='where clocks_leykis.json.gz is')
    ap.add_argument('--cuts', action='store_true', help='write the breaks into research/wemp/cuts.json')
    ap.add_argument('--checks', help="write the listening page's clips here")
    ap.add_argument('--days', help="the clips' days, D,D (YYYY-MM-DD), in place of the beta's")
    a = ap.parse_args()
    files = load(a.data)
    calls = WP.heard_calls(HEARD)
    with open(HEARD, encoding='utf-8') as f:
        whole = {(i, fn) for i, fs in json.load(f).items() if i != '_' for fn, v in fs.items() if v.get('whole')}
    print('Each break of the hours whose every break is called, left out in turn and found from the rest:')
    for k, c0, c1, f0, f1 in test(files, calls, whole):
        print(f'  {k[1]} {fmt(c0)}-{fmt(c1)}: ' + (f'found {fmt(f0)}-{fmt(f1)}, its start {f0 - c0:+.0f} s, its end {f1 - c1:+.0f} s' if f0 is not None else 'not found'))
    M, K, air, found = scan(files, calls, whole)
    occ = recordings_of(files)
    print(f'From all his calls: the news break holds {M["news_after"]:.0f} s after its opening; a break begins '
          f'{M["after_show"]:.0f} s after a going-out sweeper; it ends {M["tail_short"]:.0f} s after a last jingle, {M["tail_spot"]:.0f} s after a last commercial.')
    for x in sorted(files, key=lambda x: (x['dt'], x['f'])):
        k = (x['i'], x['f'])
        cuts, ob = cuts_of(x, calls, whole, found), open_breaks(x, calls, whole, found)
        u = unsure(x, K[k], found[k], k in air, occ, calls)
        if cuts or u:
            print(f"{x['dt']} {x['f']}{' (every break called)' if k in whole else ' (some called)' if k in calls else ''}"
                  f"{' (the beta)' if x['dt'] in BETA else ''}: " + ', '.join(f'{fmt(c0)}-{fmt(c1)}' for c0, c1 in cuts)
                  + f'; {fmt(x["secs"] - sum(c1 - c0 for c0, c1 in cuts))} of show left'
                  + (f"; found, not yet settled: {', '.join(f'{fmt(b[0])}-{fmt(b[1])}' for b in ob)}" if ob and k in calls else '')
                  + (f"; unsure: {', '.join(fmt(r[0]) for r in u)}" if u else ''))
    if a.cuts:
        write_cuts(files, calls, whole, found)
    if a.checks:
        with open(a.checks, 'w', encoding='utf-8') as f:
            json.dump(checks(files, K, air, found, calls, whole, set(filter(None, a.days.split(','))) if a.days is not None else BETA), f,
                      ensure_ascii=False, indent=1)
            f.write('\n')


if __name__ == '__main__':
    main()
