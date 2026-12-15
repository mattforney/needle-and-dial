"""Next week, drafted as the weekend job will draft it, then built and checked (audit T9, 8 Dec 2026).

CI checks the snapshots that are committed. The weekend job drafts next week's on Saturday, commits it to main, and
only then does that commit's own run check it. So a fault that shows only in a drafted week went unseen until it
turned main red after the draft and kept the site on the week before. In the week of 14 Dec, the first with the
Christmas programs, two such faults had been on main for two days with every run green (audit A9 and A10).

This copies the repository to a scratch folder and drafts there, with tools/snapshot.py: next week, afresh even when
main has a draft of it, as Saturday will draft it again (audit O10, 14 Dec 2026: a backstop GitHub started late drafted
the week of 21 Dec six days early, and this, skipping a week with a draft, never drafted it as Saturday would); and while
a first week of something lies within the next five weeks (Christmas and New Year's programs, the first ordinary week
after them, a setting of src/stations.json's schedule that starts, such as the program blocks), every week up to it
that has no snapshot yet, since each week's draft picks up from the one before. Then it builds
the page with those weeks on it and runs the schedule and page-data checks. Nothing in the repository changes. A draft
here leaves out only the files catalog/review/held.json holds, not those the Archive check would; that changes a
draft's details, not its faults. Drafting ahead found, on 8 Dec, faults that would have turned the drafts of 21 and
28 Dec and 4 Jan red on their Saturdays.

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
from ndlib import _SCHEDULE, ROOT, date_week, load_snapshots, week_date, week_index  # noqa: E402

AHEAD = 5  # weeks: how far ahead a first week makes the weeks up to it drafted too
CHECKS = [['python3', 'tools/build.py', '--preview'], ['node', 'tools/test_engine.js'], ['python3', 'tools/test_page_data.py']]


def now_week():
    env = os.environ.get('ND_NOW')  # for tests, as in tools/snapshot.py
    return week_index(datetime.datetime.fromisoformat(env.replace('Z', '+00:00')) if env else datetime.datetime.now(datetime.timezone.utc))


def firsts(root):
    """The weeks something starts: Christmas and New Year's programs, the first ordinary week after them, and every
    setting of the schedule that has a first week."""
    out = {date_week(v['from']) for v in _SCHEDULE.values() if isinstance(v, dict) and v.get('from')}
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


def run(cmd, cwd):
    print('$', ' '.join(cmd), flush=True)
    return subprocess.run(cmd, cwd=cwd).returncode == 0


def main(argv):
    in_place = '--in-place' in argv
    k = now_week()
    with tempfile.TemporaryDirectory(prefix='next-week-') as tmp:
        root = ROOT if in_place else pathlib.Path(tmp)
        if not in_place:
            copy_tree(root)
            weeks = weeks_to_draft(k, {w for w, _s in load_snapshots()}, firsts(root))
            # Next week from scratch: without its draft, the week in effect before it is what tools/snapshot.py
            # compares with, so it writes the draft Saturday would.
            (root / 'snapshots' / f'{week_date(k + 1)}.json').unlink(missing_ok=True)
            print(f'drafting, in a scratch copy: {", ".join(week_date(w) for w in weeks)}', flush=True)
            for w in weeks:
                if not run(['python3', 'tools/snapshot.py', '--week', week_date(w)], root):
                    print(f'FAIL the week of {week_date(w)} would not draft')
                    return 1
        failed = [' '.join(c) for c in CHECKS if not run(c, root)]
    for c in failed:
        print('FAIL', c)
    print(f'{len(failed)} FAILURES on the drafted weeks' if failed else 'THE DRAFTED WEEKS PASS THEIR CHECKS')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
