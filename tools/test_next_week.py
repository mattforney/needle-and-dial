# SPDX-License-Identifier: MPL-2.0
"""Next week, drafted as the weekend job will draft it, then built and checked (audit T9, 8 Dec 2026).

CI checks the snapshots that are committed. The weekend job drafts next week's on Saturday, commits it to main, and
only then does that commit's own run check it. So a fault that shows only in a drafted week went unseen until it
turned main red after the draft and kept the site on the week before. In the week of 14 Dec, the first with the
Christmas programs, two such faults had been on main for two days with every run green (audit A9 and A10).

This copies the repository to a scratch folder and drafts there, with tools/snapshot.py: next week, afresh even when
main has a draft of it, as Saturday will draft it again (audit O10, 14 Dec 2026: a backstop GitHub started late drafted
the week of 21 Dec six days early, and this, skipping a week with a draft, never drafted it as Saturday would); and
while a first week of something lies within the next five weeks (Christmas and New Year's programs, the first ordinary
week after them, Easter's weeks, a station's first week, a setting of src/stations.json's schedule that starts, such as
the program blocks), every week up to it that has no snapshot yet, since each week's draft picks up from the one before.
A week of WEMP's or KOTW's that isn't in its catalog yet is drafted first (tools/wemp_week.py and tools/kotw_week.py
--missing), as the Sunday run will have drafted it by then (.github/workflows/library-survey.yml) or, failing that, the
weekend job will; a week drafted with a station on the air and no lineup for it fails here (audit O15, 21 Dec 2026).
A week past next week that has its draft, as a preview's week drawn ahead has, keeps it, but what comes into it is
worked out again from the week before it as drawn here, as after any redraw (docs/runbook.md, Redraw a week): with what
the old draft had, on 27 Dec 2026, a show from the end of one week came around again three hours into the next, and the
spacing check failed.
Then it builds the page with those weeks on it and runs the schedule and page-data checks. Nothing in the repository
changes. A draft here leaves out only the files catalog/review/held.json holds, not those the Archive check would; that
changes a draft's details, not its faults. Drafting ahead found, on 8 Dec, faults that would have turned the drafts of
21 and 28 Dec and 4 Jan red on their Saturdays.

It builds and checks them again for each of those first weeks after next week, with the clock (ND_NOW) at noon Eastern on
the Monday before it, so that it is next week to every check (audit T15, 21 Dec 2026). The checks read next week's
catalog by the clock, so a first week drafted here still met some of them only once the week before it began: on 21 Dec
the week of 4 Jan passed here, and would have failed them on main from the 28th, holding back every publish (audit O16).

    python3 tools/test_next_week.py              # in a scratch copy: CI
    python3 tools/test_next_week.py --in-place   # the tree as it is, its draft made: the weekend job, before it commits
"""
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ndlib import _SCHEDULE, ROOT, SEASONS, STARTS, date_week, load_snapshots, no_lineup, week_date, week_index, week_start  # noqa: E402

AHEAD = 5  # weeks: how far ahead a first week makes the weeks up to it drafted too
CHECKS = [['python3', 'tools/build.py', '--preview'], ['node', 'tools/test_engine.js'], ['python3', 'tools/test_page_data.py']]


def now_week():
    env = os.environ.get('ND_NOW')  # for tests, as in tools/snapshot.py
    return week_index(datetime.datetime.fromisoformat(env.replace('Z', '+00:00')) if env else datetime.datetime.now(datetime.timezone.utc))


def firsts(root):
    """The weeks something starts: Christmas and New Year's programs, the first ordinary week after them, the weeks of
    another season's days (Easter's), every station with a first week of its own, and every setting of the schedule that
    has one."""
    out = {date_week(v['from']) for v in _SCHEDULE.values() if isinstance(v, dict) and v.get('from')} | {date_week(v) for v in STARTS.values()}
    for name in SEASONS:
        p = root / 'catalog' / f'{name}.json'
        if p.exists():
            days = [datetime.date.fromisoformat(json.loads(p.read_text(encoding='utf-8'))[x]) for x in ('from', 'to')]
            first, last = (d - datetime.timedelta(days=d.weekday()) for d in days)
            out |= set(range(date_week(first.isoformat()), date_week(last.isoformat()) + 1))
    hol = root / 'catalog' / 'holiday.json'
    if hol.exists():
        h = json.loads(hol.read_text(encoding='utf-8'))
        out.add(date_week(h['from']))
        last = datetime.date.fromisoformat(h['to'])
        out.add(date_week((last + datetime.timedelta(days=7 - last.weekday())).isoformat()))
    return out


def weeks_to_draft(k_now, drafted, starts):
    """Next week, drafted or not, and every week after it up to the latest first week within AHEAD of it that isn't."""
    nxt = k_now + 1
    last = max([k for k in starts if nxt <= k < nxt + AHEAD], default=nxt)
    return [k for k in range(nxt, last + 1) if k == nxt or k not in drafted]


def clocks(k_now, starts):
    """The clocks to check the drafted weeks at: None, the clock as it is, with next week next; and for each first week
    after that one within AHEAD, noon Eastern on the Monday before it."""
    nxt = k_now + 1
    return [None] + [f'{week_start(k - 1) + datetime.timedelta(hours=12):%Y-%m-%dT%H:%MZ}' for k in sorted(starts) if nxt < k < nxt + AHEAD]


def copy_tree(dst):
    """The repository as it stands, uncommitted changes too, without .git, dist/ or node_modules/ (linked instead)."""
    files = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8').split('\0')
    for f in files:
        src = ROOT / f
        if f and src.is_file():
            (dst / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst / f)
    if (ROOT / 'node_modules').exists():
        (dst / 'node_modules').symlink_to(ROOT / 'node_modules')


def run(cmd, cwd, clock=None):
    """A command in cwd, with the clock at `clock` if there is one (ND_NOW). A scratch copy has no .git: ND_REPO is the
    clone the build fetches the week's newscasts through (tools/news/store.py; audit O17)."""
    print('$', *([f'ND_NOW={clock}'] if clock else []), ' '.join(cmd), flush=True)
    return subprocess.run(cmd, cwd=cwd, env=dict(os.environ, ND_REPO=str(ROOT), **({'ND_NOW': clock} if clock else {}))).returncode == 0


def draft(k, root):
    """Week k's snapshot in root, WEMP's own week and KOTW's first where their catalogs haven't them, as the Saturday
    chain's backstop does (.github/workflows/archive-check.yml)."""
    return all(run(['python3', f'tools/{station}_week.py', week_date(k), '--missing'], root) for station in ('wemp', 'kotw')) and run(['python3', 'tools/snapshot.py', '--week', week_date(k)], root)


def tail(k, root):
    """What comes into week k, drafted before this, worked out again from the week before it as drawn here."""
    return run(['python3', 'tools/snapshot.py', '--tail', week_date(k)], root)


def silent(k, root):
    """The stations a drafted week has on the air with no lineup (ndlib.no_lineup)."""
    p = root / 'snapshots' / f'{week_date(k)}.json'
    return [st['call'] for st in no_lineup(json.loads(p.read_text(encoding='utf-8'))['catalog'], k)] if p.exists() else []


def main(argv):
    in_place = '--in-place' in argv
    k = now_week()
    with tempfile.TemporaryDirectory(prefix='next-week-') as tmp:
        root, at = ROOT if in_place else pathlib.Path(tmp), [None]
        if not in_place:
            copy_tree(root)
            starts = firsts(root)
            drafted = {w for w, _s in load_snapshots()}
            weeks, at = weeks_to_draft(k, drafted, starts), clocks(k, starts)
            # Next week from scratch: without its draft, the week in effect before it is what tools/snapshot.py
            # compares with, so it writes the draft Saturday would.
            (root / 'snapshots' / f'{week_date(k + 1)}.json').unlink(missing_ok=True)
            print(f'drafting, in a scratch copy: {", ".join(week_date(w) for w in weeks)}', flush=True)
            for w in sorted({*weeks, *(d for d in drafted if d > k + 1)}):
                if not (draft if w in weeks else tail)(w, root):
                    print(f'FAIL the week of {week_date(w)} would not draft')
                    return 1
                if silent(w, root):
                    print(f'FAIL the week of {week_date(w)} drafts with no lineup for {", ".join(silent(w, root))}: off the air all week (docs/runbook.md)')
                    return 1
        failed = [' '.join(c) + (f', with the clock at {clock}' if clock else '') for clock in at for c in CHECKS if not run(c, root, clock)]
    for c in failed:
        print('FAIL', c)
    print(f'{len(failed)} FAILURES on the drafted weeks' if failed else 'THE DRAFTED WEEKS PASS THEIR CHECKS')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
