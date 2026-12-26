#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Is next week's schedule on the live site? (audit O1, 2 Dec 2026)

Each week plays from its own snapshot (snapshots/YYYY-MM-DD.json), which the weekly Archive check drafts on
Saturday, commits to main and publishes. If any of that doesn't happen, the page keeps last week's: the Jukebox
repeats its year, 6925 its shows. This reads the live page and the snapshots on main and says which, if any, is
missing:

  undrafted    next week has no snapshot on main
  unpublished  main has a snapshot the live page doesn't carry, or carries an older draft of (the page names each
               week's draft by its snapshot file's hash, so a week drafted a second time isn't taken for published
               while the page still has the draft before: audit O11, 14 Dec 2026)
  unreadable   the live page couldn't be loaded or read
  silent       next week is drafted and on the site, but a station on the air by then has no lineup in it: WEMP or KOTW,
               whose weeks are drafted one at a time (tools/wemp_week.py, tools/kotw_week.py; audit O15, 21 Dec 2026)
  ok           next week is drafted and on the site

It runs on Saturday evening, Central (.github/workflows/site-check.yml), and after the Archive check republishes, and
the weekly check's backstop runs ask it what is still to do (--plan).

  python3 tools/site_check.py [--url URL] [--tries N --wait SECONDS] [--report dist/site-check.md]
                              [--page FILE] [--now ISO-TIME] [--snapshots DIR] [--plan]

Exits 0 when all is well and 1 when not. Under GitHub Actions it also sets the step outputs status, problems and
title. --plan prints only what a timed run of the Archive check should do (all, publish or none; backstop below) and
exits 0. --page reads a saved page instead of the live one, --now sets the time and --snapshots the folder: for tests.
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
from ndlib import SITE, SNAPSHOTS, date_week, no_lineup, snapshot_hash, week_date, week_index, week_start  # noqa: E402

URL = os.environ.get('SITE_URL', SITE['url'])  # src/site.json
OPEN = '<script id="catalog" type="application/json">'


def page_weeks(html):
    """The weeks whose snapshots a page carries, {Monday (YYYY-MM-DD): the draft's hash, or None for a page built before
    pages named their drafts}, or None if it carries no catalog. Since audit A3 each week is a file beside the page,
    which the page lists with its Monday; the publish that writes the page writes the files with it, and
    tools/test_engine.js checks every one is there before CI publishes. Since audit O11 the list names each week's draft
    too (snap: tools/build.py)."""
    if OPEN not in html:
        return None
    raw = html.split(OPEN, 1)[1].split('</script>', 1)[0]
    try:
        weeks = json.loads(raw)
    except ValueError:
        return None
    return {w['from']: w.get('snap') if isinstance(w.get('snap'), str) else None
            for w in weeks if isinstance(w, dict) and isinstance(w.get('from'), str)}


def fetch(url):
    """The live page, fresh: a query string GitHub Pages' cache hasn't seen."""
    req = urllib.request.Request(f'{url}?site-check={int(time.time())}',
                                 headers={'User-Agent': 'needle-and-dial site check (github.com/mattforney/needle-and-dial)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def check(now, snaps, html, drafts=None, silent=()):
    """(status, problems) for the page's HTML (None: it couldn't be loaded) against the snapshots on main, given by
    their Mondays (snaps) and their drafts' hashes ({Monday: hash}, drafts); silent: the stations on the air next week
    that its snapshot gives no lineup."""
    drafts = drafts or {}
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
    # A week the page carries counts only as main's draft of it: a week drafted again, whose commit's CI run failed,
    # leaves the draft before on the page (audit O11, 14 Dec 2026).
    unnamed = [s for s in want if s in weeks and s in drafts and weeks[s] is None]
    older = [s for s in want if s in weeks and s in drafts and weeks[s] is not None and weeks[s] != drafts[s]]
    if older:
        problems.append('The live page carries an older draft of ' + ', '.join(f'the week from {s}' for s in older) +
                        ' than main\'s: main hasn\'t been republished since ' + ('it was' if len(older) == 1 else 'they were') + ' drafted again.')
    if unnamed:
        problems.append('The live page doesn\'t name its draft of ' + ', '.join(f'the week from {s}' for s in unnamed) +
                        ' (it was built before pages named their drafts), so it can\'t be told from main\'s.')
    if silent:
        problems.append(f'Next week, from {nxt}, has no lineup for {" or ".join(silent)}: off the air all week.')
    status = 'undrafted' if nxt not in snaps else 'unpublished' if missing or older or unnamed else 'silent' if silent else 'ok'
    return status, problems


BACKSTOP_HOURS = 48


def backstop(now, status):
    """What a timed run of the Archive check, a backstop for a Saturday the weekly task doesn't start it, should do:
    all (the check and a draft), publish (republish main) or none. Only within BACKSTOP_HOURS of next week's start: a
    run GitHub starts after the week has turned counts "next week" from then and found the week after undrafted, so on
    Monday 14 Dec 2026 at 05:07 UTC, seven minutes into the week, one ran the whole check and drafted 21 Dec's six days
    early (audit O10). A week with a silent station needs someone to see why (docs/runbook.md), not another run."""
    if week_start(week_index(now) + 1) - now > datetime.timedelta(hours=BACKSTOP_HOURS):
        return 'none'
    return {'ok': 'none', 'silent': 'none', 'undrafted': 'all'}.get(status, 'publish')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--url', default=URL)
    ap.add_argument('--tries', type=int, default=1, help='load the page up to this many times while something is missing from it')
    ap.add_argument('--wait', type=float, default=60, help='seconds between tries')
    ap.add_argument('--report', default=str(pathlib.Path(__file__).resolve().parent.parent / 'dist' / 'site-check.md'))
    ap.add_argument('--page', help='read this saved page instead of the live one')
    ap.add_argument('--now', help='the time to check at (ISO 8601), instead of now')
    ap.add_argument('--snapshots', default=str(SNAPSHOTS))
    ap.add_argument('--plan', action='store_true', help='print only what a timed run of the Archive check should do')
    a = ap.parse_args(argv)
    now = datetime.datetime.fromisoformat(a.now) if a.now else datetime.datetime.now(datetime.timezone.utc)
    files = sorted(pathlib.Path(a.snapshots).glob('*.json'))
    snaps = [p.stem for p in files]
    drafts = {p.stem: snapshot_hash(p.read_bytes()) for p in files}
    nxt = week_date(week_index(now) + 1)
    silent = [st['call'] for p in files if p.stem == nxt for st in no_lineup(json.loads(p.read_text(encoding='utf-8')).get('catalog', {}), date_week(nxt))]
    for t in range(max(1, a.tries)):
        try:
            html = pathlib.Path(a.page).read_text(encoding='utf-8') if a.page else fetch(a.url)
        except OSError as e:
            print(f'could not load {a.url}: {e}', file=sys.stderr)
            html = None
        status, problems = check(now, snaps, html, drafts, silent)
        # Only what republishing can fix is worth waiting for: the page catching up with main.
        if status in ('ok', 'undrafted', 'silent') or t == a.tries - 1:
            break
        print(f'{status}; trying again in {a.wait:.0f} s', file=sys.stderr)
        time.sleep(a.wait)
    title = (f'Next week ({nxt}) is drafted and on the site' if status == 'ok' else
             f'Next week ({nxt}) is on the site with no lineup for {" or ".join(silent)}' if status == 'silent' else
             f'Next week ({nxt}) isn\'t on the site: ' + {'undrafted': 'not drafted', 'unpublished': 'not published',
                                                          'unreadable': 'the page couldn\'t be read'}[status])
    body = [f'# {title}', '', f'Checked {now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if now.tzinfo else now.isoformat()} against {a.url}.', '']
    body += [f'- {p}' for p in problems] or ['Every snapshot on main from this week on is on the live page.']
    if status == 'undrafted':
        body += ['', 'Run the Weekly Archive check by hand (Actions, Weekly Archive check, Run workflow): it drafts the week, commits it and republishes.']
    elif status == 'silent':
        body += ['', 'docs/runbook.md, "When WEMP or KOTW has no lineup", says what to do before the week starts.']
    elif status != 'ok':
        body += ['', 'Run CI on main by hand (Actions, CI, Run workflow): it republishes the site from main.']
    body += ['', f'<!-- site-check:{status} -->']
    out = pathlib.Path(a.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('\n'.join(body) + '\n', encoding='utf-8')
    if a.plan:
        print(backstop(now, status))
        return 0
    print('\n'.join(body[:1] + [b for b in body if b.startswith('- ')]))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'status={status}\nproblems={len(problems)}\ntitle={title}\n')
    return 0 if status == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
