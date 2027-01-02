#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""How many weeks are left of what's laid out, read or written by hand (audit O21, 29 Dec 2026).

840's two stations, their news and the twelve stations' weather are made some weeks ahead, by someone. When one of them runs
out no check fails: a week of KOTW's that nobody laid out is drafted from the catalog all the same, and half of it is the
interval signal; a week of WEMP's that nobody read stops its shows by the clock; and the news and the weather just aren't
there. So this counts, for each, the weeks after next week (which Saturday drafts) that are ready, one after another:

  KOTW's shows      weeks in catalog/kotw.json whose recordings' breaks are read (ndlib.by_hand)
  WEMP's shows      weeks whose programs, drafted now, stop at their own breaks as read (research/wemp/breaks.json). Its weeks
                    aren't in the catalog ahead, so each is drafted here to see, in a scratch catalog, five seconds a week
  840's news        catalog/news.json, a week with all its seven days
  the weather       catalog/weather.json, the same
  the pirates'      558's, 87.9's, 94.5's and 1562's catalogs (catalog/am558.json, fm879.json, fm945.json and am1562.json):
                    laid out months ahead (docs/weekly.md)
  the shops' tapes  107.9's (catalog/shoppers.json), the same
  the alerts        alerts/*.md, whose monthly tests and notices air on dates that somebody wrote there (docs/alerts.md)

  python3 tools/weeks_left.py [--now ISO-TIME] [--report dist/weeks-left.md]

Saturday's Archive check puts the list at the end of its report, and the site check that evening keeps an issue open while
fewer than LEAST weeks are left of anything (tools/watch_issue.sh). Under GitHub Actions it sets the step outputs status (ok,
or short) and title. It exits 0 whatever it finds.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import alerts  # noqa: E402
import kotw_week as KW  # noqa: E402
from ndlib import ROOT, STARTS, by_hand, date_week, now, week_date, week_index  # noqa: E402

LEAST = 3  # weeks left, of anything: with fewer the issue opens, three weeks before the last of them has aired
MOST = 8  # of WEMP's weeks, drafted to be counted: no more than these
# The stations whose weeks are laid out months ahead (research/pirates, research/dutch and research/shoppers), and where their steps are
LAID_OUT = {'am558': ('558', "The AM and FM pirates' weeks"), 'fm879': ('87.9', "The AM and FM pirates' weeks"), 'fm945': ('94.5', "The AM and FM pirates' weeks"), 'am1562': ('1562', "The AM and FM pirates' weeks"),
            'shoppers': ('107.9', "The shops' tapes")}
CATALOG = ROOT / 'catalog'


def read(name):
    return json.loads((CATALOG / f'{name}.json').read_text(encoding='utf-8'))


def left(ready, following, first=0, most=None):
    """The weeks ready one after another from `following`, the week after next, or from a station's first: how many, and the
    last of them (None for none). A station's next week not being ready leaves it none, whatever comes after."""
    k = max(following, first)
    if following > first and not ready(following - 1):
        return 0, None
    n = 0
    while (most is None or n < most) and ready(k + n):
        n += 1
    return n, k + n - 1 if n else None


def talk_ready(cat, points):
    """KOTW: whether a week is laid out by hand."""
    def ready(k):
        files = KW.recordings(cat['weeks'].get(week_date(k), []))
        return by_hand(sum(bool(points.get(f, {}).get('read')) for f in files), len(files))
    return ready


def wemp_ready(tmp, call=subprocess.run):
    """WEMP: whether a week, drafted after the weeks before it, stops at breaks someone has read. Asked for in order."""
    cat = pathlib.Path(tmp) / 'wemp.json'
    cat.write_text((CATALOG / 'wemp.json').read_text(encoding='utf-8'), encoding='utf-8')
    first, done = max([date_week(STARTS['wemp']), *map(date_week, json.loads(cat.read_text(encoding='utf-8'))['weeks'])]), {}

    def ready(k):
        for w in range(max([first, *(x + 1 for x in done)]), k + 1):  # each picks up from the one before, the catalog's last first
            p = call([sys.executable, str(ROOT / 'tools' / 'wemp_week.py'), week_date(w), '--catalog', str(cat), '--report', '', '--snapshots', str(tmp)],
                     cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', check=False)
            m = re.search(r'on their own breaks, as checked: (\d+) of (\d+)', p.stdout or '')
            done[w] = p.returncode == 0 and bool(m) and by_hand(int(m[1]), int(m[2]))
        return done.get(k, False)
    return ready


def days_ready(days):
    """The news and the weather: whether a week has all its seven days."""
    return lambda k: all((datetime.date.fromisoformat(week_date(k)) + datetime.timedelta(days=i)).isoformat() in days for i in range(7))


def alerts_ready(found):
    """The emergency alerts (tools/alerts.py): whether a week is no later than the last test or notice of any station whose copy
    gives them dates. A weekly test never runs out, and a year at once is plenty to count."""
    last = [week_index(max(a['airs'])) for _, a, _ in found if a['slug'] in ('test', 'notice') and a['airs']]
    return lambda k: all(k <= x for x in last)


def count(at, tmp):
    """[(what, where its steps are, weeks left, the last of them or None, whether there may be more), ...]"""
    k, start = week_index(at) + 2, lambda key: date_week(STARTS[key])
    cat = {n: read(n) for n in ('kotw', 'news', 'weather', *LAID_OUT)}
    talk = min(start('wemp'), start('kotw'))
    rows = [("KOTW's shows", 'docs/weekly.md, "KOTW\'s week"', talk_ready(cat['kotw'], KW.read_points()), start('kotw'), None),
            ("WEMP's shows", 'docs/weekly.md, "Where its shows stop"', wemp_ready(tmp), start('wemp'), MOST),
            ("840's news", 'docs/news.md', days_ready(cat['news']['d']), talk, None),
            ("the stations' weather", 'docs/weather.md, "The next batch"', days_ready(cat['weather']['d']), min(date_week(min(cat['weather']['d'])), k), None),
            *[(f"{name}'s shows", f'docs/weekly.md, "{steps}"', lambda w, key=key: bool(cat[key]['weeks'].get(week_date(w))), start(key), None) for key, (name, steps) in LAID_OUT.items()],
            ("the emergency alerts' dates", 'docs/alerts.md, "What airs"', alerts_ready(alerts.every()[0]), k, 52)]
    return [(what, where, *left(ready, k, first, most), most) for what, where, ready, first, most in rows]


def headline(rows):
    """The issue's title: what's short, and by how much."""
    short = {}
    for what, _, n, _, _ in rows:
        if n < LEAST:
            short.setdefault(n, []).append(what)
    if not short:
        return f'At least {LEAST} weeks after next week are ready, of everything made by hand'
    return 'Weeks running out: ' + '; '.join(f'{n} left of ' + (', '.join(x[:-1]) + ' and ' if x[1:] else '') + x[-1] for n, x in sorted(short.items()))


def report(rows, at):
    sunday = lambda k: datetime.date.fromisoformat(week_date(k)) + datetime.timedelta(days=6)  # noqa: E731
    out = [f'## {headline(rows)}', '',
           f"What's laid out, read or written by hand, after next week (from {week_date(week_index(at) + 1)}), which Saturday drafts (`tools/weeks_left.py`):", '']
    for what, where, n, last, most in rows:
        till = f', through Sunday {sunday(last).day} {sunday(last):%B %Y}' if last else ''
        out.append(f"- {'**' if n < LEAST else ''}{what[0].upper()}{what[1:]}: {n}{' or more' if n == most else ''} week{'' if n == 1 else 's'}{till}{'**' if n < LEAST else ''} ({where})")
    if any(n < LEAST for _, _, n, _, _ in rows):
        out += ['', "Nothing stops when these run out. A week of KOTW's or WEMP's that nobody has been through is drafted all the same: KOTW's is about half "
                "interval signal, and WEMP's shows stop by the clock. Days without their news or weather go without, and so do months without their emergency tests and notices."]
    return '\n'.join(out) + '\n'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--now', help='the time to count from (ISO 8601), instead of now')
    ap.add_argument('--report', default=str(ROOT / 'dist' / 'weeks-left.md'))
    a = ap.parse_args(argv)
    at = datetime.datetime.fromisoformat(a.now) if a.now else now()
    with tempfile.TemporaryDirectory(prefix='weeks-left-') as tmp:
        rows = count(at, tmp)
    text, title = report(rows, at), headline(rows)
    out = pathlib.Path(a.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8')
    print(text)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'status={"short" if any(n < LEAST for _, _, n, _, _ in rows) else "ok"}\ntitle={title}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
