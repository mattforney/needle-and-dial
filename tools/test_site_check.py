#!/usr/bin/env python3
"""Tests tools/site_check.py, the check that next week's schedule is on the live site, against saved pages and a
folder of snapshots, at a fixed time: late on Sunday 6 Dec 2026 (Eastern), when next week is the one from 7 Dec.

  python3 tools/test_site_check.py
"""
import json, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
SUNDAY = '2026-12-06T21:37:00-05:00'   # Sunday night, when the check runs (02:37 UTC): this week is 30 Nov's, next 7 Dec's
MONDAY = '2026-12-07T00:30:00-05:00'   # half an hour into the week of 7 Dec: next is 14 Dec's
CENTRAL = '2026-12-06T23:30:00-06:00'  # 11:30 PM Sunday Central: the last Central week ended at 11 (audit C4), so it's 7 Dec's
fails = []


def page(weeks, catalog=True, files=False):
    # files: as the page has been built since audit A3, each week a file beside it, the page holding its Monday and its name
    body = json.dumps([({'from': w, 'src': f'weeks/{i:016x}.json'} if files else {'from': w, 'catalog': {}}) for i, w in enumerate(weeks)]) if catalog else ''
    return '<!DOCTYPE html><title>Needle &amp; Dial</title>' + (f'<script id="catalog" type="application/json">{body}</script>' if catalog else '') + '<script>/* engine */</script>'


def run(snaps, html, now=SUNDAY):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / 'snapshots').mkdir()
        for s in snaps:
            (d / 'snapshots' / f'{s}.json').write_text('{}')
        args = [sys.executable, str(HERE / 'site_check.py'), '--now', now, '--snapshots', str(d / 'snapshots'), '--report', str(d / 'report.md')]
        if html is not None:
            (d / 'page.html').write_text(html)
            args += ['--page', str(d / 'page.html')]
        else:
            args += ['--page', str(d / 'missing.html')]
        out = d / 'out.txt'
        r = subprocess.run(args, capture_output=True, text=True, env={**os.environ, 'GITHUB_OUTPUT': str(out)})
        o = dict(line.split('=', 1) for line in out.read_text().splitlines() if '=' in line) if out.exists() else {}
        return r.returncode, o, (d / 'report.md').read_text() if (d / 'report.md').exists() else ''


def expect(name, got, code, status, *words):
    rc, o, report = got
    ok = rc == code and o.get('status') == status and all(w in report for w in words)
    if not ok:
        fails.append(f'{name}: exit {rc}, status {o.get("status")}, report: {report[:300]}')


ALL = ['2026-11-23', '2026-11-30', '2026-12-07']
expect('next week drafted and published', run(ALL, page(['2026-11-30', '2026-12-07'])), 0, 'ok', 'Next week (2026-12-07) is drafted')
expect('drafted and published, its weeks in files beside the page', run(ALL, page(['2026-11-30', '2026-12-07'], files=True)), 0, 'ok', 'Next week (2026-12-07) is drafted')
expect('drafted, not republished, its weeks in files', run(ALL, page(['2026-11-30'], files=True)), 1, 'unpublished', 'from 2026-12-07')
expect('drafted, not republished', run(ALL, page(['2026-11-30'])), 1, 'unpublished', 'from 2026-12-07', 'Run CI on main')
expect('not drafted', run(ALL[:2], page(['2026-11-30'])), 1, 'undrafted', 'no snapshot on main', 'Run the Weekly Archive check')
expect('a page with no schedule', run(ALL, page([], catalog=False)), 1, 'unreadable', 'carries no schedule')
expect('a page that won\'t load', run(ALL, None), 1, 'unreadable', 'couldn\'t be loaded')
expect('an older snapshot missing too', run(ALL, page(['2026-12-07'])), 1, 'unpublished', 'from 2026-11-30')
# Into the new week: 7 Dec's is in effect and 14 Dec's is next.
expect('Monday: next is 14 Dec', run(ALL + ['2026-12-14'], page(['2026-12-07', '2026-12-14']), MONDAY), 0, 'ok', '2026-12-14')
expect('Monday: 14 Dec not drafted', run(ALL, page(['2026-12-07']), MONDAY), 1, 'undrafted', 'from 2026-12-14')
expect('11:30 PM Sunday Central: next is 14 Dec', run(ALL + ['2026-12-14'], page(['2026-12-07', '2026-12-14']), CENTRAL), 0, 'ok', '2026-12-14')
# A week with no snapshot of its own keeps the one before: the page needs only that one and later ones.
expect('this week keeps last week\'s snapshot', run(['2026-11-23', '2026-12-07'], page(['2026-11-23', '2026-12-07'])), 0, 'ok')

for f in fails:
    print('FAIL', f)
print('SITE CHECK TESTS FAILED' if fails else 'ALL SITE CHECK TESTS PASSED')
sys.exit(1 if fails else 0)
