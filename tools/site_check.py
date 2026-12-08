#!/usr/bin/env python3
"""Is next week's schedule on the live site? (audit O1, 2 Dec 2026)

Each week plays from its own snapshot (snapshots/YYYY-MM-DD.json), which the weekly Archive check drafts on
Saturday, commits to main and publishes. If any of that doesn't happen, the page keeps last week's: the Jukebox
repeats its year, 6925 its shows. This reads the live page and the snapshots on main and says which, if any, is
missing:

  undrafted    next week has no snapshot on main
  unpublished  main has a snapshot the live page doesn't carry
  unreadable   the live page couldn't be loaded or read
  ok           next week is drafted and on the site

It runs on Saturday evening, Central (.github/workflows/site-check.yml), and after the Archive check republishes, and
the weekly check's backstop runs ask it what is still to do.

  python3 tools/site_check.py [--url URL] [--tries N --wait SECONDS] [--report dist/site-check.md]
                              [--page FILE] [--now ISO-TIME] [--snapshots DIR]

Exits 0 when all is well and 1 when not. Under GitHub Actions it also sets the step outputs status, problems and
title. --page reads a saved page instead of the live one, --now sets the time and --snapshots the folder: for tests.
"""
import argparse
import datetime
import json
import os
import pathlib
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndlib import SITE, SNAPSHOTS, week_date, week_index  # noqa: E402

URL = os.environ.get('SITE_URL', SITE['url'])  # src/site.json
OPEN = '<script id="catalog" type="application/json">'


def page_weeks(html):
    """The weeks whose snapshots a page carries (their Mondays, YYYY-MM-DD), or None if it carries no catalog. Since
    audit A3 each week is a file beside the page, which the page lists with its Monday; the publish that writes the
    page writes the files with it, and tools/test_engine.js checks every one is there before CI publishes."""
    if OPEN not in html:
        return None
    raw = html.split(OPEN, 1)[1].split('</script>', 1)[0]
    try:
        weeks = json.loads(raw)
    except ValueError:
        return None
    return sorted(w['from'] for w in weeks if isinstance(w, dict) and isinstance(w.get('from'), str))


def fetch(url):
    """The live page, fresh: a query string GitHub Pages' cache hasn't seen."""
    req = urllib.request.Request(f'{url}?site-check={int(time.time())}',
                                 headers={'User-Agent': 'needle-and-dial site check (github.com/mattforney/needle-and-dial)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def check(now, snaps, html):
    """(status, problems) for the page's HTML (None: it couldn't be loaded) against the snapshots on main."""
    k = week_index(now)
    this, nxt = week_date(k), week_date(k + 1)
    problems = []
    if nxt not in snaps:
        problems.append(f'Next week, from {nxt}, has no snapshot on main: the Archive check hasn\'t drafted it.')
    weeks = page_weeks(html) if html is not None else None
    if weeks is None:
        problems.append('The live page couldn\'t be loaded or carried no schedule.' if html is None else
                        'The live page carries no schedule (no catalog in it).')
        return ('undrafted' if nxt not in snaps else 'unreadable'), problems
    # The page carries the snapshot in effect this week and every one drafted after it.
    in_effect = max((s for s in snaps if s <= this), default=None)
    want = [s for s in snaps if (in_effect and s >= in_effect)]
    missing = [s for s in want if s not in weeks]
    if missing:
        problems.append('The live page doesn\'t carry ' + ', '.join(f'the snapshot from {s}' for s in missing) +
                        ': main hasn\'t been republished since ' + ('it was' if len(missing) == 1 else 'they were') + ' drafted.')
    status = 'undrafted' if nxt not in snaps else 'unpublished' if missing else 'ok'
    return status, problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--url', default=URL)
    ap.add_argument('--tries', type=int, default=1, help='load the page up to this many times while something is missing from it')
    ap.add_argument('--wait', type=float, default=60, help='seconds between tries')
    ap.add_argument('--report', default=str(pathlib.Path(__file__).resolve().parent.parent / 'dist' / 'site-check.md'))
    ap.add_argument('--page', help='read this saved page instead of the live one')
    ap.add_argument('--now', help='the time to check at (ISO 8601), instead of now')
    ap.add_argument('--snapshots', default=str(SNAPSHOTS))
    a = ap.parse_args(argv)
    now = datetime.datetime.fromisoformat(a.now) if a.now else datetime.datetime.now(datetime.timezone.utc)
    snaps = sorted(p.stem for p in pathlib.Path(a.snapshots).glob('*.json'))
    for t in range(max(1, a.tries)):
        try:
            html = pathlib.Path(a.page).read_text(encoding='utf-8') if a.page else fetch(a.url)
        except OSError as e:
            print(f'could not load {a.url}: {e}', file=sys.stderr)
            html = None
        status, problems = check(now, snaps, html)
        # Only what republishing can fix is worth waiting for: the page catching up with main.
        if status in ('ok', 'undrafted') or t == a.tries - 1:
            break
        print(f'{status}; trying again in {a.wait:.0f} s', file=sys.stderr)
        time.sleep(a.wait)
    nxt = week_date(week_index(now) + 1)
    title = (f'Next week ({nxt}) is drafted and on the site' if status == 'ok' else
             f'Next week ({nxt}) isn\'t on the site: ' + {'undrafted': 'not drafted', 'unpublished': 'not published',
                                                          'unreadable': 'the page couldn\'t be read'}[status])
    body = [f'# {title}', '', f'Checked {now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if now.tzinfo else now.isoformat()} against {a.url}.', '']
    body += [f'- {p}' for p in problems] or ['Every snapshot on main from this week on is on the live page.']
    if status == 'undrafted':
        body += ['', 'Run the Weekly Archive check by hand (Actions, Weekly Archive check, Run workflow): it drafts the week, commits it and republishes.']
    elif status != 'ok':
        body += ['', 'Run CI on main by hand (Actions, CI, Run workflow): it republishes the site from main.']
    body += ['', f'<!-- site-check:{status} -->']
    out = pathlib.Path(a.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('\n'.join(body) + '\n', encoding='utf-8')
    print('\n'.join(body[:1] + [b for b in body if b.startswith('- ')]))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'status={status}\nproblems={len(problems)}\ntitle={title}\n')
    return 0 if status == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
