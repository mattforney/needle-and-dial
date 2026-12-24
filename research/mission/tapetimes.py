#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Each Mission Commentary tape's mission time, from NASA's commentary transcripts.

The tape log (commentary.json) gives most tapes the range of commentary numbers they hold ("Mission
Commentary 1-43"), but its mission times are often lost to the OCR (0:00, or missing). The transcripts
(texts/ASnn_PAO.txt.gz) head every page with the date, the time in Houston, the mission elapsed time (GET) and
the commentary number and page ("APOLLO 14 MISSION COMMENTARY 2/5/71 CST1215 GET117:52 372/2"). A header
counts when its GET and its Houston time agree (to 20 minutes, the Houston time taken to the mission clock as
it then read: Apollo 14, 16 and 17 set theirs forward in flight, timelines.CLOCK); each commentary number's
time is its earliest page's, kept only where the numbers run in order.

A tape then runs from its first commentary's time to the next tape's first commentary's (its own last one's
where the next is unknown). Writes tapetimes.json: per mission, per tape, the start and end in seconds of
mission clock and where they came from, and how many headers counted.

  python3 research/mission/tapetimes.py
"""
import datetime as dt, gzip, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timelines as T

ITEMS = {'Apollo 8': ('Apollo8', 'AS08'), 'Apollo 9': ('Apollo9', None), 'Apollo 10': ('Apollo10', 'AS10'), 'Apollo 11': ('Apollo11Audio', 'AS11'),
         'Apollo 12': ('Apollo12Audio', None), 'Apollo 14': ('Apollo14', 'AS14'), 'Apollo 15': ('Apollo15', 'AS15'),
         'Apollo 16': ('Apollo16', 'AS16'), 'Apollo 17': ('Apollo17', 'AS17')}
hms = lambda s: sum(int(x) * k for x, k in zip(s.split(':'), (3600, 60, 1), strict=False))  # h:mm or h:mm:ss

def to_clock(mission, real):
    return real + sum(add for at, add in T.CLOCK.get(mission, []) if real >= hms(at))

def parse_get(h):
    """The GET field: '91:26', '113:11 CET', 'GET9625', '5445 GET', 'GET 331300', '107:19:00', '139 02 GET'."""
    h = h.replace('CET', 'GET').replace('GFT', 'GET').replace('G.E.T.', 'GET').replace('get', 'GET')
    for pat in (r'GET\s*[:.]?\s*(-?\d{1,3})\s*[:.;]\s*(\d{2})(?:\s*[:.]\s*(\d{2}))?', r'(-?\d{1,3})\s*[:.;]\s*(\d{2})(?:\s*[:.]\s*(\d{2}))?\s*GET',
                r'GET\s*[:.]?\s*(-?\d{1,3})\s(\d{2})(?:\s(\d{2}))?\b', r'(-?\d{1,3})\s(\d{2})\s*GET'):
        m = re.search(pat, h)
        if m: g = m.groups() + (None,); return (-1 if g[0].startswith('-') else 1) * (abs(int(g[0])) * 3600 + int(g[1]) * 60 + int(g[2] or 0))
    m = re.search(r'GET\s*[:.]?\s*(\d{3,7})\b', h) or re.search(r'\b(\d{3,7})\s*GET', h)
    if not m: return None
    d = m.group(1)
    if len(d) in (6, 7): return int(d[:-4]) * 3600 + int(d[-4:-2]) * 60 + int(d[-2:])  # hhmmss, hhhmmss
    if len(d) in (3, 4, 5): return int(d[:-2]) * 3600 + int(d[-2:]) * 60            # hmm, hhmm, hhhmm
    return None

def parse_local(h, mission):
    """The date and Houston time, as true elapsed time from liftoff (CST is UTC-6, CDT UTC-5)."""
    m = re.search(r'(\d{1,2})\s*[/\-:]\s*(\d{1,2})\s*[/\-.]\s*(\d{2})\b', h)
    if not m: return None
    mo, da, yr = int(m.group(1)), int(m.group(2)), 1900 + int(m.group(3))
    rest = h[m.end():].replace('GET', ' GET ')
    zone = 5 if re.search(r'CDT|CD!', rest) else 6
    t = re.search(r'(?:CST|CDT|CS T|CSX|CD!|GST|est)\s*[:]?\s*(\d{1,2})\s*[:^]?\s*(\d{2})\s*([AaPp])?', rest) or re.search(r'(\d{1,2})\s*[:^]?\s*(\d{2})\s*([AaPp])?[mM]?\s*(?:CST|CDT|CS T|CSX|est)', rest)
    if not t: return None
    hh, mm, ap = int(t.group(1)), int(t.group(2)), (t.group(3) or '').lower()
    if ap == 'p' and hh < 12: hh += 12
    if ap == 'a' and hh == 12: hh = 0
    if hh > 23 or mm > 59: return None
    try: utc = dt.datetime(yr, mo, da, hh, mm) + dt.timedelta(hours=zone)
    except ValueError: return None
    launch = dt.datetime.strptime(T.LAUNCH[mission], '%Y-%m-%dT%H:%M:%SZ')
    return int((utc - launch).total_seconds())

def parse_mc(h):
    m = re.search(r'MC\s*[-\s]?\s*(\d{1,4})\b', h) or re.search(r'\b(\d{1,4})\s*/\s*[\dlI]{1,2}\s*$', h)
    return int(m.group(1)) if m else None

def headers(mission, code):
    """(commentary number, mission clock) from each page header whose GET and Houston time agree; and, apart,
    those with only one of the two (the Houston time taken to the mission clock)."""
    both, one = [], []
    for f in [code + '_PAO.txt.gz']:
        p = os.path.join(HERE, 'texts', f)
        if not os.path.exists(p): continue
        for line in gzip.open(p, 'rt', errors='replace'):
            if not re.search(r'COMM?ENTARY', line, re.I): continue
            h = re.sub(r'\s+', ' ', line.strip())
            mc, get, real = parse_mc(h), parse_get(h), parse_local(h, mission)
            if mc is None: continue
            clock = to_clock(mission, real) if real is not None else None
            if get is not None and clock is not None:
                if abs(clock - get) <= 1200: both.append((mc, get))
            elif get is not None or clock is not None: one.append((mc, get if get is not None else clock))
    return both, one

def placed(both, one):
    """The headers' times by commentary number: the heaviest chain in which time never goes back as the numbers
    go up, a header whose GET and Houston time agree weighing three times one with only one of them (so a
    misread number or time drops out); each number's time is its earliest page's in the chain."""
    pts = sorted([(mc, g, 3) for mc, g in both] + [(mc, g, 1) for mc, g in one])
    best, prev = [w for _, _, w in pts], [-1] * len(pts)
    for i, (mi, gi, wi) in enumerate(pts):
        for j in range(i):
            mj, gj, _ = pts[j]
            if mj <= mi and gj <= gi and best[j] + wi > best[i]: best[i], prev[i] = best[j] + wi, j
    i = max(range(len(pts)), key=lambda k: best[k]) if pts else -1
    m = {}
    while i >= 0:
        mc, g, _ = pts[i]; m[mc] = min(m.get(mc, g), g); i = prev[i]
    return dict(sorted(m.items()))

def at(mcmap, n):
    """Time of commentary n: its own, or between its known neighbours, in proportion."""
    if n in mcmap: return mcmap[n], 'transcript'
    lo = max((k for k in mcmap if k < n), default=None); hi = min((k for k in mcmap if k > n), default=None)
    if lo is None or hi is None: return None, None
    return round(mcmap[lo] + (mcmap[hi] - mcmap[lo]) * (n - lo) / (hi - lo)), 'between'

def main():
    log = json.load(open(os.path.join(HERE, 'commentary.json')))
    out = {}
    for mission, (item, code) in ITEMS.items():
        mcmap = placed(*headers(mission, code)) if code else {}
        tapes = []
        for t in log.get(item, []):
            m = re.search(r'(\d{1,4})\s*[-–]\s*(\d{1,4}|EOM)', t['desc']) or re.search(r'MC-?(\d{1,4})()', t['desc'])
            a, b = (int(m.group(1)), (int(m.group(2)) if m.group(2).isdigit() else None)) if m else (None, None)
            tapes.append({'tape': t['tape'], 'files': t['files'], 'desc': t['desc'], 'log': t['met'], 'mc': [a, b]})
        for x in tapes:
            s = at(mcmap, x['mc'][0]) if x['mc'][0] is not None else (None, None)
            x['start'], x['src'] = s
        for i, x in enumerate(tapes):
            nxt = next((y['start'] for y in tapes[i + 1:] if y['start'] is not None), None)
            own = at(mcmap, x['mc'][1])[0] if x['mc'][1] else None
            x['end'] = nxt if nxt is not None and (own is None or abs(nxt - own) < 3 * 3600) else own
        out[mission] = {'item': item, 'headers': len(mcmap), 'tapes': tapes}
        print(f"{mission:10} {len(mcmap):4} commentary numbers placed; tapes {len(tapes)}, placed {sum(1 for x in tapes if x['start'] is not None)}")
    json.dump(out, open(os.path.join(HERE, 'tapetimes.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
