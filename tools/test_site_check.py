#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Tests tools/site_check.py, the check that next week's schedule is on the live site, against saved pages and a
folder of snapshots, at a fixed time: late on Sunday 6 Dec 2026 (Eastern), when next week is the one from 7 Dec.

  python3 tools/test_site_check.py
"""
import datetime, json, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ndlib import STARTS, date_week, snapshot_hash, week_date  # noqa: E402
from site_check import backstop  # noqa: E402

BODY = '{}'  # each test snapshot's file, unless a test gives another
DRAFT = snapshot_hash(BODY.encode())
SUNDAY = '2026-12-06T21:37:00-05:00'   # Sunday night, when the check runs (02:37 UTC): this week is 30 Nov's, next 7 Dec's
MONDAY = '2026-12-07T00:30:00-05:00'   # half an hour into the week of 7 Dec: next is 14 Dec's
CENTRAL = '2026-12-06T23:30:00-06:00'  # 11:30 PM Sunday Central: the last Central week ended at 11 (audit C4), so it's 7 Dec's
fails = []


def page(weeks, catalog=True, files=False, drafts=None):
    # files: as the page has been built since audit A3, each week a file beside it, the page holding its Monday and its name.
    # drafts: each week's draft as the page names it (snap, since audit O11): {Monday: hash, or None for none named};
    # by default every week's is main's, a snapshot of BODY.
    drafts = drafts or {}

    def entry(i, w):
        e = {'from': w, 'src': f'weeks/{i:016x}.json'} if files else {'from': w, 'catalog': {}}
        d = drafts.get(w, DRAFT)
        return dict(e, snap=d) if d else e
    body = json.dumps([entry(i, w) for i, w in enumerate(weeks)]) if catalog else ''
    return '<!DOCTYPE html><title>Needle &amp; Dial</title>' + (f'<script id="catalog" type="application/json">{body}</script>' if catalog else '') + '<script>/* engine */</script>'


def run(snaps, html, now=SUNDAY, bodies=None, plan=False):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / 'snapshots').mkdir()
        for s in snaps:
            (d / 'snapshots' / f'{s}.json').write_text((bodies or {}).get(s, BODY))
        args = [sys.executable, str(HERE / 'site_check.py'), '--now', now, '--snapshots', str(d / 'snapshots'), '--report', str(d / 'report.md')] + (['--plan'] if plan else [])
        if html is not None:
            (d / 'page.html').write_text(html)
            args += ['--page', str(d / 'page.html')]
        else:
            args += ['--page', str(d / 'missing.html')]
        out = d / 'out.txt'
        r = subprocess.run(args, capture_output=True, text=True, env={**os.environ, 'GITHUB_OUTPUT': str(out)})
        o = dict(line.split('=', 1) for line in out.read_text().splitlines() if '=' in line) if out.exists() else {}
        if plan:
            return r.returncode, r.stdout.strip()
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

# Main's draft of a week, not any draft of it (audit O11, 14 Dec 2026): a week drafted again whose commit's run failed
# leaves the draft before on the page, and the check, the backstops and the alarm took that for published.
REDRAFT = '{"from":"2026-12-07"}'
expect('a week drafted again, not republished', run(ALL, page(['2026-11-30', '2026-12-07'], files=True), bodies={'2026-12-07': REDRAFT}),
       1, 'unpublished', 'older draft of the week from 2026-12-07', 'Run CI on main')
expect('a week drafted again, and republished', run(ALL, page(['2026-11-30', '2026-12-07'], files=True, drafts={'2026-12-07': snapshot_hash(REDRAFT.encode())}),
                                                    bodies={'2026-12-07': REDRAFT}), 0, 'ok')
expect('this week drafted again, not republished', run(ALL, page(['2026-11-30', '2026-12-07'], files=True), bodies={'2026-11-30': '{"x":1}'}),
       1, 'unpublished', 'older draft of the week from 2026-11-30')
expect('a page that doesn\'t name its drafts', run(ALL, page(['2026-11-30', '2026-12-07'], files=True, drafts={'2026-11-30': '', '2026-12-07': ''})),
       1, 'unpublished', 'doesn\'t name its draft of the week from 2026-11-30, the week from 2026-12-07')


# A station on the air with no lineup next week (audit O15, 21 Dec 2026): WEMP or KOTW, from its first week
# (src/stations.json), when no run drafted its week. Everything else is on the site, so only this says it.
def drafted(**lineups):
    # a week's draft with a lineup for each of the two, but for those given here
    return json.dumps({'catalog': {key: {'k': key, 'sl': lineups.get(key, [{'a': 0}])} for key in ('wemp', 'kotw')}})


def night(monday):
    # late on the Sunday before a Monday, Eastern
    return f'{datetime.date.fromisoformat(monday) - datetime.timedelta(days=1)}T21:37:00-05:00'


def talk_page(monday, body):
    before = week_date(date_week(monday) - 1)
    return run([before, monday], page([before, monday], files=True, drafts={monday: snapshot_hash(body.encode())}), night(monday), bodies={monday: body})


for KEY in ('wemp', 'kotw'):
    CALL, FIRST = KEY.upper(), STARTS[KEY]
    expect(f"{CALL}'s first week with no lineup", talk_page(FIRST, drafted(**{KEY: []})), 1, 'silent', f'Next week ({FIRST}) is on the site with no lineup for {CALL}', 'off the air all week', 'docs/runbook.md')
    expect(f"{CALL}'s first week with its lineup", talk_page(FIRST, drafted()), 0, 'ok')
BEFORE, AFTER = week_date(date_week(min(STARTS['wemp'], STARTS['kotw'])) - 1), week_date(date_week(max(STARTS['wemp'], STARTS['kotw'])) + 1)
expect('a week with no catalog of theirs', talk_page(AFTER, '{"catalog":{}}'), 1, 'silent', 'no lineup for WEMP or KOTW')
expect('the week before their first', talk_page(BEFORE, drafted(wemp=[], kotw=[])), 0, 'ok')


# A timed run acts only within 48 hours of next week (audit O10, 14 Dec 2026): one GitHub started at 05:07 UTC on
# Monday 14 Dec, seven minutes into the week, took 21 Dec's for next week and drafted it six days early.
def utc(text):
    return datetime.datetime.fromisoformat(text).replace(tzinfo=datetime.timezone.utc)


for when, status, want in [('2026-12-14T05:07', 'undrafted', 'none'),      # the run that drafted 21 Dec's
                           ('2026-12-14T05:07', 'unpublished', 'none'),
                           ('2026-12-12T14:17', 'undrafted', 'all'),       # Saturday's first backstop, on time
                           ('2026-12-12T14:17', 'unpublished', 'publish'),
                           ('2026-12-12T14:17', 'unreadable', 'publish'),
                           ('2026-12-12T14:17', 'ok', 'none'),
                           ('2026-12-13T13:17', 'undrafted', 'all'),       # Saturday's second, 17 hours late
                           ('2026-12-14T04:59', 'undrafted', 'all'),       # a minute before the week turns
                           ('2026-12-12T05:00', 'undrafted', 'all'),       # 48 hours before it, to the minute
                           ('2026-12-12T04:59', 'undrafted', 'none'),      # a minute more
                           ('2026-12-10T12:00', 'undrafted', 'none'),     # a Thursday
                           ('2026-12-12T14:17', 'silent', 'none')]:       # for someone to look at: another run would draft the same
    if backstop(utc(when), status) != want:
        fails.append(f'backstop at {when} UTC, {status}: {backstop(utc(when), status)}, not {want}')
for name, got, want in [('--plan, Monday 05:07 UTC, next week undrafted', run(ALL + ['2026-12-14'], page(['2026-12-14']), '2026-12-14T05:07:00+00:00', plan=True), (0, 'none')),
                        ('--plan, Saturday, next week undrafted', run(ALL[:2], page(['2026-11-30']), '2026-12-05T14:17:00+00:00', plan=True), (0, 'all')),
                        ('--plan, Saturday, drafted, not republished', run(ALL, page(['2026-11-30']), '2026-12-05T14:17:00+00:00', plan=True), (0, 'publish'))]:
    if got != want:
        fails.append(f'{name}: {got}, not {want}')


# The site-check issue opens when the republish failed, whatever the page says (audit O11): tools/site_check_issue.sh
# with a stand-in gh that records what it's asked.
def issue(status, title, ci_run='', ci_result=''):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / 'dist').mkdir()
        (d / 'dist' / 'site-check.md').write_text('# report\n')
        (d / 'bin').mkdir()
        (d / 'bin' / 'gh').write_text('#!/usr/bin/env bash\nprintf \'%s\\n\' "$*" >> "$GH_LOG"\n')
        (d / 'bin' / 'gh').chmod(0o755)
        env = {**os.environ, 'PATH': f'{d / "bin"}:{os.environ["PATH"]}', 'GH_LOG': str(d / 'gh.log'), 'STATUS': status, 'TITLE': title,
               'CI_RUN': ci_run, 'CI_RESULT': ci_result, 'GITHUB_SERVER_URL': 'https://github.com', 'GITHUB_REPOSITORY': 'o/r'}
        r = subprocess.run(['bash', str(HERE / 'site_check_issue.sh')], cwd=d, env=env, capture_output=True, text=True)
        return r.returncode, (d / 'gh.log').read_text() if (d / 'gh.log').exists() else '', (d / 'dist' / 'site-check.md').read_text()


OK = 'Next week (2026-12-21) is drafted and on the site'
rc, log, report = issue('ok', OK, '123', 'failure')
if rc or f'issue create --title {OK}, but republishing ended: failure' not in log or 'actions/runs/123 (failure)' not in report:
    fails.append(f'republish failed, page ok: exit {rc}, gh: {log!r}')
rc, log, report = issue('ok', OK, '', 'failure')
if rc or 'issue create' not in log or 'that step ended: failure' not in report:
    fails.append(f'CI never started, page ok: exit {rc}, gh: {log!r}')
rc, log, _report = issue('ok', OK, '123', 'success')
if rc or 'issue create' in log:
    fails.append(f'republished, page ok: exit {rc}, gh: {log!r}')
rc, log, _report = issue('ok', OK)
if rc or 'issue create' in log:
    fails.append(f'the Live site check, page ok: exit {rc}, gh: {log!r}')
rc, log, _report = issue('unpublished', 'Next week (2026-12-21) isn\'t on the site: not published')
if rc or 'issue create --title Next week (2026-12-21) isn\'t on the site: not published' not in log:
    fails.append(f'not published: exit {rc}, gh: {log!r}')

for f in fails:
    print('FAIL', f)
print('SITE CHECK TESTS FAILED' if fails else 'ALL SITE CHECK TESTS PASSED')
sys.exit(1 if fails else 0)
