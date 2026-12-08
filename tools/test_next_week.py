"""Next week, drafted as the weekend job will draft it, then built and checked (audit T9, 8 Dec 2026).

CI checks the snapshots that are committed. The weekend job drafts next week's on Saturday, commits it to main, and
only then does that commit's own run check it. So a fault that shows only in a drafted week went unseen until it
turned main red after the draft and kept the site on the week before. In the week of 14 Dec, the first with the
Christmas programs, two such faults had been on main for two days with every run green (audit A9 and A10).

This copies the repository to a scratch folder and drafts next week there with tools/snapshot.py, unless it has a
snapshot already. Then it builds the page with that week on it and runs the schedule checks and the page-data checks.
Nothing in the repository changes. A draft here leaves out only the files catalog/review/held.json holds, not those
the Archive check would; that changes a draft's details, not its faults.

    python3 tools/test_next_week.py              # in a scratch copy: CI
    python3 tools/test_next_week.py --in-place   # the tree as it is, its draft made: the weekend job, before it commits
"""
import datetime
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ndlib import ROOT, load_snapshots, week_date, week_index  # noqa: E402

CHECKS = [['python3', 'tools/build.py', '--preview'], ['node', 'tools/test_engine.js'], ['python3', 'tools/test_page_data.py']]


def now_week():
    env = os.environ.get('ND_NOW')  # for tests, as in tools/snapshot.py
    return week_index(datetime.datetime.fromisoformat(env.replace('Z', '+00:00')) if env else datetime.datetime.now(datetime.timezone.utc))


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
            weeks = [w for w in [k + 1] if w not in {w for w, _s in load_snapshots()}]
            if not weeks:
                print(f'the week of {week_date(k + 1)} is drafted already: CI checks it as it checks every snapshot')
                return 0
            print(f'drafting the week of {week_date(k + 1)}, in a scratch copy', flush=True)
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
