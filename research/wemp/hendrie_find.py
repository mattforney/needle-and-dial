#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Phil Hendrie's breaks found without Matt hearing the night: a test of how far his calls carry, his shows from 2007 on
(another clock than 2006's and before, his note of 18 Dec 2026).

Each hour of the 2009 recordings has three breaks cut out of it, a join each: the first about 11 to 16 minutes in, the
bottom of the hour's about 20:20 to 20:55 after Hendrie's sweeper, the third about 29 to 38 minutes in. From his calls on
the nights he heard (research/wemp/hendrie_heard.json, his "break" calls only; the breaks found from them aren't
counted), with the clocks survey's measures (research/library/clocks_hendrie.json.gz):
  bottom  where the sweeper ends (the recurring stretch that ends 3 seconds before to 6 after his bottom breaks on most
          hours), at the deepest dip in the sound within the seconds his calls put between them;
  first, third
          a bumper: a recurring stretch that began or ended at one of his breaks, the break where it was; else a dip in
          the sound at least as deep, between music on both sides (low-energy shares no higher), with no pause near, as
          four in five of his breaks are, the deepest in the window his breaks fall in, a minute wider each way; else none.
A break is right within 2 seconds of his call.

  python3 research/wemp/hendrie_find.py --data DIR

prints the test forward (from his first night, on the others), with each night left out in turn (from the others), and
what the finder places on the 2009 hours he hasn't heard. With --checks OUT --nights D,D it writes, for those nights,
what the listening page asks Matt about: each break it places, to mark right or wrong, and where it places none, the
three likeliest seconds (the deepest dips with music on one side or both), to mark a break or not; a break he has
settled (his call, or one found that he marked right) gets no clip, and an hour with all three settled none at all.

On 18 Dec 2026, from his calls on 21, 22 and 23 Dec 2009 (24 breaks named): forward from the 21st, 10 right, 1 wrong
and 5 not placed of the 16 the 22nd and 23rd's calls name; each night left out in turn, 17 right, none wrong, 7 not
placed of 24. On the 21 hours of 2009 he hasn't heard (14 to 18 and 28 and 29 December) it places 15 bottom breaks, 8
first and 6 third, all three on 4 hours, one of them the 29th's, none the 28th's: most of their bumpers aren't among
those at his breaks, and their joins don't dip between music on both sides as cleanly. His shows of 2006 and before can't
be found this way at all: 1999's joins, where one song jumps to the next, don't dip or change level (his calls on 23
and 29 Dec 1999). The clocks survey's measure of what's playing (chg, added at his go-ahead of 18 Dec 2026) doesn't
find them either: the biggest change with music near, in each of the windows his 1999 breaks fall in, is 4 to 17
seconds from 14 of his 18 joins, at the join (within 3 seconds) on only 2, and farther on 2: too far to break on.
"""
import argparse, gzip, json, os, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOTTOM = (1140, 1320)  # 19:00 to 22:00: the bottom of the hour's break


def feats(x, t):
    """The sound at second t: how far it dips below the 5 seconds either side, pauses near not over t, and each side's
    mean low-energy share (music low, talk high)."""
    lv, lef = x['lv'], x['lef']
    if t < 8 or t > len(lv) - 9 or any(v is None for v in lv[t - 6:t + 7]):
        return None
    lb, la = [v for v in lef[t - 8:t] if v is not None], [v for v in lef[t + 1:t + 9] if v is not None]
    return {'t': t, 'depth': min(st.mean(lv[t - 6:t - 1]), st.mean(lv[t + 2:t + 7])) - lv[t],
            'pauses': sum(1 for a, b, *_ in x.get('sil', []) if (t - 8 <= a <= t + 8 or t - 8 <= b <= t + 8) and not (a <= t + 1 and b >= t - 1)),
            'lefb': st.mean(lb) if lb else 100, 'lefa': st.mean(la) if la else 100}


def deepest(x, lo, hi, ok=lambda f: True):
    fs = [f for t in range(int(lo), int(hi) + 1) if (f := feats(x, t)) and ok(f)]
    return max(fs, key=lambda f: f['depth']) if fs else None


def q(vals, p):
    vals = sorted(vals)
    return vals[min(len(vals) - 1, max(0, round(p * (len(vals) - 1))))]


def calls(heard_path):
    """His named breaks on each 2009 hour: {(item, file): [first, bottom, third]}, each (from, to) or None."""
    with open(heard_path, encoding='utf-8') as f:
        d = json.load(f)
    out = {}
    for i, fs in d.items():
        for fn, v in ({} if i == '_' else fs).items():
            if ' - 2009-' not in fn:
                continue
            bs = sorted((a, b) for a, b, c, _w in v['heard'] if c == 'break')
            bot = [b for b in bs if BOTTOM[0] <= b[1] <= BOTTOM[1]]
            out[(i, fn)] = [next((b for b in bs if b[1] < BOTTOM[0]), None), bot[0] if bot else None,
                            next((b for b in bs if b[1] > BOTTOM[1]), None)]
    return out


def settled(heard_path):
    """Each 2009 hour's breaks settled, his "break" calls and the breaks found that he marked right ("found"):
    {(item, file): [first, bottom, third]}, each (from, to) or None. The clips leave these out."""
    with open(heard_path, encoding='utf-8') as f:
        d = json.load(f)
    out = {}
    for i, fs in d.items():
        for fn, v in ({} if i == '_' else fs).items():
            if ' - 2009-' not in fn:
                continue
            bs = sorted((a, b) for a, b, c, _w in v.get('heard', []) + v.get('found', []) if c == 'break')
            bot = [b for b in bs if BOTTOM[0] <= b[1] <= BOTTOM[1]]
            out[(i, fn)] = [next((b for b in bs if b[1] < BOTTOM[0]), None), bot[0] if bot else None,
                            next((b for b in bs if b[1] > BOTTOM[1]), None)]
    return out


def model(train, X):
    """What his calls on the hours in train ({key: [first, bottom, third]}) teach."""
    m = {'win': {}, 'lib': set(), 'off': []}
    joins = {k: [None if c is None else c[1] for c in v] for k, v in train.items()}
    for i in (0, 2):
        js = [v[i] for v in joins.values() if v[i] is not None]
        m['win'][i] = (min(js) - 60, max(js) + 60)
    fs = [deepest(X[k], v[i] - 2, v[i] + 1) for k, v in joins.items() for i in (0, 2) if v[i] is not None]
    fs = [f for f in fs if f]
    m['gate'] = {'depth': q([f['depth'] for f in fs], 0.2) - 1, 'lefb': q([f['lefb'] for f in fs], 0.8) + 4,
                 'lefa': q([f['lefa'] for f in fs], 0.8) + 4}
    n = {}
    for k, v in joins.items():
        for c in {c for s, e, c in X[k].get('rec', []) if -3 <= v[1] - e <= 6}:
            n[c] = n.get(c, 0) + 1
    m['sweep'] = {c for c, k in n.items() if k >= max(2, len(train) // 2)}
    for k, v in joins.items():
        ends = [e for s, e, c in X[k].get('rec', []) if c in m['sweep'] and e <= v[1] + 3 and BOTTOM[0] <= e]
        if ends:
            m['off'].append(v[1] - max(ends))
        for i in (0, 2):
            for s, e, c in X[k].get('rec', []) if v[i] is not None else []:
                if c not in m['sweep'] and -3 <= s - v[i] <= 2:
                    m['lib'].add((c, 's', round(v[i] - s, 1)))
                elif c not in m['sweep'] and -2 <= v[i] - e <= 3:
                    m['lib'].add((c, 'e', round(v[i] - e, 1)))
    return m


def place(x, m):
    """The finder's three breaks for the hour x: [(second, how) or None, ...]."""
    out = [None, None, None]
    ends = [e for s, e, c in x.get('rec', []) if c in m['sweep'] and BOTTOM[0] <= e <= BOTTOM[1]]
    if ends and m['off']:
        e = max(ends)
        f = deepest(x, e + min(m['off']) - 1, e + max(m['off']) + 1, lambda f: f['depth'] >= 2)
        out[1] = (f['t'], 'sweeper') if f else None
    g = m['gate']
    for i in (0, 2):
        lo, hi = m['win'][i]
        at = [deepest(x, t - 3, t + 3) for c, side, off in m['lib'] for s, e, cc in x.get('rec', []) if cc == c
              and lo <= (t := (s if side == 's' else e) + off) <= hi]
        at = [f for f in at if f]
        if at:
            out[i] = (max(at, key=lambda f: f['depth'])['t'], 'bumper')
            continue
        f = deepest(x, lo, hi, lambda f: f['depth'] >= g['depth'] and not f['pauses'] and f['lefb'] <= g['lefb'] and f['lefa'] <= g['lefa'])
        out[i] = (f['t'], 'dip') if f else None
    return out


def unsure(x, m, i, n=3):
    """Where the finder places no break in window i: its n likeliest seconds."""
    lo, hi = m['win'].get(i, BOTTOM)
    fs = [f for t in range(int(lo), int(hi)) if (f := feats(x, t)) and f['depth'] >= 3 and f['pauses'] <= 1 and min(f['lefb'], f['lefa']) <= 35]
    out = []
    for f in sorted(fs, key=lambda f: -f['depth']):
        if all(abs(f['t'] - g['t']) > 20 for g in out):
            out.append(f)
    return out[:n]


def test(C, X, train_nights, test_nights):
    m = model({k: v for k, v in C.items() if X[k]['dt'] in train_nights}, X)
    got = {'right': 0, 'wrong': 0, 'none': 0}
    for k, v in C.items():
        if X[k]['dt'] in test_nights:
            for c, p in zip(v, place(X[k], m), strict=True):
                if c is not None:
                    got['none' if p is None else 'right' if c[0] - 2 <= p[0] <= c[1] + 2 else 'wrong'] += 1
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'))
    ap.add_argument('--checks')
    ap.add_argument('--nights', default='')
    a = ap.parse_args()
    with gzip.open(os.path.join(a.data, 'clocks_hendrie.json.gz'), 'rt', encoding='utf-8') as f:
        X = {(x['i'], x['f']): x for x in json.load(f)['files'] if 'error' not in x and x['dt'] >= '2007'}
    C = {k: v for k, v in calls(os.path.join(ROOT, 'research', 'wemp', 'hendrie_heard.json')).items() if k in X}
    nights = sorted({X[k]['dt'] for k in C})
    print(f'his 2009 nights: {", ".join(nights)}; {sum(c is not None for v in C.values() for c in v)} breaks named')
    print('forward, from', nights[0], 'on the rest:', test(C, X, set(nights[:1]), set(nights[1:])))
    tot = {'right': 0, 'wrong': 0, 'none': 0}
    for n in nights:
        r = test(C, X, set(nights) - {n}, {n})
        print(f'  {n} left out:', r)
        tot = {k: tot[k] + r[k] for k in tot}
    print('each night left out in turn:', tot)
    m = model(C, X)
    ms = lambda s: f'{int(s) // 60}:{int(s) % 60:02d}'
    if a.checks:
        names = {0: 'first', 1: 'bottom of the hour', 2: 'third'}
        done = settled(os.path.join(ROOT, 'research', 'wemp', 'hendrie_heard.json'))  # what he's settled: no clip for it
        out = []
        for k in sorted((k for k in X if X[k]['dt'] in a.nights.split(',')), key=lambda k: k[1]):
            items, have = [], done.get(k, [None] * 3)
            if all(have):
                continue
            for i, p in enumerate(place(X[k], m)):
                if have[i]:
                    continue
                if p:
                    items.append({'t': p[0], 'kind': 'placed', 'why': f"the {names[i]} break, from {'the sweeper' if p[1] == 'sweeper' else 'a bumper at one of your breaks' if p[1] == 'bumper' else 'a dip between music on both sides'}"})
                elif not unsure(X[k], m, i):
                    lo, hi = m['win'].get(i, BOTTOM)
                    items.append({'t': int(lo), 'end': int(hi), 'kind': 'none', 'why': f'the {names[i]} break: nothing likely found between {ms(lo)} and {ms(hi)}'})
                else:
                    items += [{'t': f['t'], 'kind': 'unsure', 'why': f"the {names[i]} break? a dip, music {'on both sides' if max(f['lefb'], f['lefa']) <= 35 else 'before it' if f['lefb'] <= 35 else 'after it'}"} for f in unsure(X[k], m, i)]
            if items:
                out.append({'i': k[0], 'f': k[1], 'dt': X[k]['dt'], 'secs': X[k]['secs'], 'items': sorted(items, key=lambda it: it['t'])})
        with open(a.checks, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
            f.write('\n')
    for k in sorted(set(X) - set(C), key=lambda k: (X[k]['dt'], k[1])):
        p = place(X[k], m)
        print(X[k]['dt'], k[1][-10:-4], ' | '.join(f'{ms(b[0])} {b[1]}' if b else '-' for b in p))


if __name__ == '__main__':
    main()
