#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's weeknights, 1 to 5 AM Eastern: Art Bell's Coast to Coast AM, each night the show of the same date.

Matt's calls of 9 and 10 Dec 2026: WEMP, News/Talk 840, New York, is a news and talk station at night; the 1 to 5 AM
block on weeknights is Art Bell's (first 1 to 6, the hours his show aired in the 1990s; cut to 1 to 5 on 10 Dec, since
the nights on the Archive don't fill five hours and a talk station's broadcast day begins at 5 AM); and each night is matched to a night of his
show by date, 2026's calendar being 1998's and 2027's being 1999's. A weeknight is Monday to Friday night, its block
the next morning (the show of Monday 14 December 1998 airs from 1 AM Tuesday), as Coast to Coast AM ran.

Each night's show, from the survey's every night of Bell on the Archive (research/library/artbell.json.gz, the
fourth pass's artbell part):
  1. the same date in the year sharing the calendar (1998 for 2026, 1999 for 2027);
  2. else the same date in another year: the nearest year first (the era matters more than the weekday), then the
     same weekday, Coast to Coast AM before Dreamland or Somewhere in Time;
  3. else the nearest date, up to three days off, in the year sharing the calendar, but not another drafted night's
     own date.
A night counts if it is one recording of two hours or more (a shorter one is a fragment of a night; a night in
several files isn't measured file by file yet), and no show airs twice in the draft.

Under Coast to Coast AM's clock an hour of air holds 43:40 of the show, so the block holds 2 h 55 min: a typical
night (2.7 h) runs out about 13 minutes early. For what's left, the show plays again from the top, as the clock's own
2 AM Pacific hour repeated its 10 PM hour (\"file|seconds|title|from|to\", src/engine/03-catalog.js): about half an
hour of it for a typical night, more for a short one. The engine stops the show at its last break in the block.

  python3 tools/wemp_draft.py 2026-12-14 --weeks 3 [--data research/library/artbell.json.gz] [--out DIR]

writes DIR/weeknights.json (the catalog's shows and each week's slots, sh and sl, in the night station's form) and
DIR/weeknights.md (the nights, for reading). With --aired CATALOG (catalog/wemp.json's form), the weeks it holds before
the first Monday count as aired: none of Art Bell's nights they played is drafted again (tools/wemp_week.py). Nothing here goes on the air: WEMP's catalog needs its fill, its
recordings' levels and the word screens first.
"""
import argparse, datetime as dt, gzip, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'research', 'wemp'))
import ndlib  # noqa: E402  (the schedule's weeks, counted as the page counts them)
import c2c_find  # noqa: E402  (Art Bell's breaks, measured)
import wemp_points as WP  # noqa: E402  (what a catalog has aired)

# Coast to Coast AM's clock (Premiere Networks, effective 12 Oct 2011; Matt's upload of 9 Dec 2026), [at, len, kind]
# in seconds after the hour, as src/engine/06-talk.js reads a clock.
C2C_CLOCK = [[0, 360, 'top'], [480, 120, 'float'], [1790, 250, 'hard'], [2280, 120, 'float'], [3470, 130, 'hard']]
PER_HOUR = 3600 - sum(b[1] for b in C2C_CLOCK)  # 2,620 s of the show an hour
BLOCK = (1, 5)  # 1 to 5 AM Eastern (Matt's call of 10 Dec 2026; 1 to 6 before)
HOLDS = (BLOCK[1] - BLOCK[0]) * PER_HOUR  # the show's seconds the block holds: 10,480
FULL = 2 * 3600  # a recording shorter than this is a fragment of a night
SPARE = 900  # the first hour again runs this much past what the block holds, so the engine ends it at a break
SHOW_ORDER = ['Coast to Coast AM', 'Dreamland', 'Somewhere in Time']
EASTERN = dt.timezone(dt.timedelta(hours=-5))  # the block's hours: standard time; a weeknight block never spans a change
EDT = dt.timezone(dt.timedelta(hours=-4))
BELL_SHOWS = ('c2c', 'mitdbell')  # the catalog's shows from his nights here: weeknights and Saturdays, Sundays' Midnight in the Desert


def twin(year):
    """The 1990s year sharing year's calendar: its 1 January's weekday and its length."""
    leap = lambda y: y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)  # noqa: E731
    same = [y for y in range(1990, 2003) if dt.date(y, 1, 1).weekday() == dt.date(year, 1, 1).weekday() and leap(y) == leap(year)]
    return min(same, key=lambda y: abs(y - 1998))


def topic(fname):
    """The night's guests or subject, from its file name: what follows the date, the host and the show's name."""
    base = re.sub(r'\.(mp3|ogg|m4a)$', '', os.path.basename(fname), flags=re.I).replace('_', ' ')
    if ' ' not in base:  # words joined with hyphens: Art-Bell-SIT-Michio-Kaku-...
        base = base.replace('-', ' ')
    base = re.sub(r'^\d{4}[-. ]\d{2}[-. ]\d{2}\s*-*\s*', '', base)
    show = r'(coast to coast a\.?m\.?|coast to coast|c2c(am)?|dreamland|somewhere in time|sit)'
    for _ in range(3):  # "Art Bell - SIT - ...", "Coast to Coast AM with Art Bell - ..."
        base = re.sub(rf'^({show}(\s+with)?\s+)?art\s+bell\s*[-:]*\s*|^{show}\s*[-:]*\s*', '', base, flags=re.I)
    base = re.sub(r'\s+', ' ', base).strip(' -')
    if base and base == base.lower():
        base = ' '.join(w if len(w) < 3 and w in ('a', 'of', 'to', 'in', 'on', 'vs', 'an') else w[:1].upper() + w[1:] for w in base.split())
    return base or 'Coast to Coast AM'


def usable(best, key, used):
    b = best.get(key)
    return bool(b) and len(b['files']) == 1 and b['secs'] >= FULL and not b.get('stream') and key not in used


def own(night):
    """The night's own date in the year sharing its calendar."""
    return f'{twin(night.year)}-{night:%m-%d}'


def pick(night, best, used, reserved=frozenset()):
    """The show for the night of date night (2026 or later): (its date's key, how it matched), or None. A date that is
    another drafted night's own (reserved) isn't taken as a near date."""
    y = twin(night.year)
    key = f'{y}-{night:%m-%d}'
    if usable(best, key, used):
        return key, f'same date, {y}'
    md = f'-{night:%m-%d}'
    others = [k for k in best if k.endswith(md) and usable(best, k, used)]
    if others:
        def rank(k):
            d = dt.date.fromisoformat(k)
            show = best[k]['show']
            return (abs(d.year - y), d.weekday() != night.weekday(), SHOW_ORDER.index(show) if show in SHOW_ORDER else 9, k)
        k = min(others, key=rank)
        same_day = dt.date.fromisoformat(k).weekday() == night.weekday()
        return k, f"same date, {k[:4]}" + (', same weekday' if same_day else '')
    base = dt.date(y, night.month, night.day)
    for off in (1, -1, 2, -2, 3, -3):
        k = (base + dt.timedelta(days=off)).isoformat()
        if k not in reserved and usable(best, k, used):
            return k, f'{abs(off)} day{"s" if abs(off) > 1 else ""} {"later" if off > 0 else "earlier"}, {y}'
    return None


def block_start(night):
    """When the night's block starts: 1 AM Eastern the morning after its date."""
    morning = night + dt.timedelta(days=1)
    k = ndlib.week_index(dt.datetime.combine(morning, dt.time(12), tzinfo=dt.timezone.utc))
    tz = EDT if ndlib._daylight_time(dt.date.fromisoformat(ndlib.week_date(k))) else EASTERN
    return dt.datetime.combine(morning, dt.time(BLOCK[0]), tzinfo=tz), k


# Art Bell's own breaks (Matt's check of 18 Dec 2026: every break on 25 Dec 2002 and a break of each other measured night
# right): a measured night's recording cut where its breaks were, the bottom of the hour's and the top's in turn, each
# hour's first part due at :06 after the top and its second at :34, where the clock's bottom break ends; the breaks
# between fill what the parts leave. The clock's two floats go: his recordings break twice an hour.
HALVES = (360, 2040)


def own_breaks(clocks_dir):
    """{(item, file): (breaks, seconds)}: the nights research/wemp/c2c_find.py measures, from clocks_c2c.json.gz in
    clocks_dir (the clocks survey's); {} without it."""
    path = os.path.join(clocks_dir, 'clocks_c2c.json.gz')
    if not os.path.exists(path):
        return {}
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return c2c_find.measured_nights([x for x in json.load(f)['files'] if 'error' not in x])


def own_pieces(item, f, title, breaks, secs, hours):
    """A block of hours on the night's own breaks: its parts, each due at :06 or :34 of its hour, again from the top as
    the block needs."""
    cuts = [0] + [int(t) for t in breaks] + [int(secs)]
    parts = list(zip(cuts, cuts[1:], strict=False))
    p = []
    for n in range(2 * hours):
        a, b = parts[n % len(parts)]
        again = ' (again, from the top)' if n >= len(parts) else ''
        p.append({'i': item, 'e': f'{f}|{int(secs)}|{title}{again}|{a}|{b}', 'due': (n // 2) * 3600 + HALVES[n % 2]})
    return p


def draft(monday, weeks, best, measured=None, history=None):
    """history: {show: {date, ...}}, what the weeks before have played (wemp_points.aired()): Bell's nights among them
    aren't drafted again."""
    used, out, rows = {d for k in BELL_SHOWS for d in (history or {}).get(k, ())}, {}, []
    nights = [monday + dt.timedelta(days=7 * w + n) for w in range(weeks) for n in range(5)]
    reserved = {own(x) for x in nights}
    for w in range(weeks):
        for n in range(5):  # Monday to Friday nights
            night = monday + dt.timedelta(days=7 * w + n)
            start, k = block_start(night)
            got = pick(night, best, used, reserved - {own(night)})
            if not got:
                rows.append({'night': night.isoformat(), 'show': None})
                continue
            key, how = got
            used.add(key)
            b = best[key]
            f, secs, t = b['files'][0], b['secs'], topic(b['files'][0])
            p = [{'i': b['id'], 'e': f'{f}|{secs}|{t}'}]
            again = 0
            ob = (measured or {}).get((b['id'], f))
            if ob:  # on his own breaks
                p = own_pieces(b['id'], f, t, ob[0], ob[1], BLOCK[1] - BLOCK[0])
            elif secs < HOLDS:  # from the top again, as much as the block needs
                again = min(secs, HOLDS - secs + SPARE)
                p.append({'i': b['id'], 'e': f'{f}|{secs}|{t} (again, from the top)|0|{again}'})
            a = int((start - ndlib.week_start(k)).total_seconds())
            sl = {'a': a, 'e': a + (BLOCK[1] - BLOCK[0]) * 3600, 'sh': 'c2c', 'dt': key, 'p': p}
            out.setdefault(ndlib.week_date(k), []).append(sl)
            rows.append({'night': night.isoformat(), 'block': start.isoformat(), 'show': b['show'], 'date': key, 'how': how, 'topic': t,
                         'hours': round(secs / 3600, 2), 'again_min': round(again / 60), 'item': b['id'], 'own': len(ob[0]) if ob else 0})
    return {'sh': {'c2c': {'n': 'Coast to Coast AM', 'a': 'Art Bell', 'c': C2C_CLOCK}}, 'weeks': out}, rows


def markdown(rows, monday, weeks):
    lines = [f'# WEMP weeknights, 1 to 5 AM Eastern: a draft from {monday.isoformat()}, {weeks} week{"s" if weeks > 1 else ""}', '',
             "Made by `tools/wemp_draft.py` from the fourth survey's every night of Art Bell on the Archive. Each weeknight's block, the "
             "morning after the night's date, plays the show of the same date in the year sharing the calendar where there is one, "
             f"else the nearest match. Under Coast to Coast AM's clock the block holds {round(HOLDS / 60) // 60} h {round(HOLDS / 60) % 60} min of the show; "
             "a night that runs short plays again from the top to fill it, as the clock's own repeated hour did. A night whose breaks "
             "the clocks survey measures (`research/wemp/c2c_find.py`; Matt's check of 18 Dec 2026) plays on Art Bell's own breaks "
             "instead: cut where they were, the bottom of the hour's and the top's in turn, each hour's first part from :06 and "
             "its second from :34.", '',
             '| Night | Show | Aired | How it matches | Guests or subject | Hours | Again from the top | Breaks |', '|---|---|---|---|---|---|---|---|']
    for r in rows:
        night = dt.date.fromisoformat(r['night'])
        if not r['show']:
            lines.append(f"| {night:%a %d %b %Y} | none found | | | | | | |")
            continue
        aired = dt.date.fromisoformat(r['date'])
        lines.append(f"| {night:%a %d %b %Y} | {r['show']} | {aired:%a %d %b %Y} | {r['how']} | {r['topic'].replace('|', '/')} | {r['hours']} | "
                     f"{str(r['again_min']) + ' min' if r['again_min'] else '—'} | {'his own, ' + str(r['own']) if r.get('own') else 'the clock'} |")
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('monday', help='the Monday of the first week, YYYY-MM-DD')
    ap.add_argument('--weeks', type=int, default=1)
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library', 'artbell.json.gz'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'research', 'wemp'))
    ap.add_argument('--clocks', default=os.path.join(ROOT, 'research', 'library'), help="clocks_c2c.json.gz, the clocks survey's, is here")
    ap.add_argument('--aired', help="a catalog whose weeks before the first Monday count as aired (catalog/wemp.json's form)")
    a = ap.parse_args()
    monday = dt.date.fromisoformat(a.monday)
    if monday.weekday():
        sys.exit(f'{a.monday} is not a Monday')
    best = json.load(gzip.open(a.data, 'rt', encoding='utf-8'))['best']
    cat, rows = draft(monday, a.weeks, best, own_breaks(a.clocks), WP.aired(a.aired, monday, BELL_SHOWS[1])[0])
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'weeknights.json'), 'w', encoding='utf-8') as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, 'weeknights.md'), 'w', encoding='utf-8') as f:
        f.write(markdown(rows, monday, a.weeks))
    print(markdown(rows, monday, a.weeks))


if __name__ == '__main__':
    main()
