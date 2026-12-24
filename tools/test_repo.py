# SPDX-License-Identifier: MPL-2.0
"""Keeps the repository small (audit P2, 4 Dec 2026): python3 tools/test_repo.py

On 3 Dec the repository was 128 MB, and three quarters of it was audio clips that experiments had committed to
branches of their own (research/experiments/). The files on main came to 57 MB, and git keeps their history small:
catalog/measurements.json's 20 versions take 1.6 MB packed, since each week changes a few of its lines. So this
checks the files themselves:

1. Audio and video only in audio/ (the station breaks' takes and the jingles). Listening clips go to a branch the run
   replaces each time (save-results.yml's branch:), so they never pile up in the history.
2. No file over 5 MB, but catalog/measurements.json, under 25 MB (12 MB for some 26,000 files on 4 Dec). Bulky
   research data goes in as .json.gz, as research/*/details.json.gz does.
3. The files come to under 200 MB in all (120 MB until 8 Dec, when they were 88 MB: audit P4; each week's snapshot adds
   about 3 MB. A week's snapshot keeps the tail of the week before, so old ones can move to a branch of their own:
   tools/snapshot_archive.py, audit P7).
4. catalog/measurements.json keeps a measured file a line (Matt's call, 5 Dec): 23 MB a field a line for 48,000
   files, 17.6 MB so, and a week's change still a few lines. Not gzipped: git can't diff a compressed file, so each
   change would store a whole new copy, 3.5 MB, where now it stores a few KB. tools/loudness_survey.js writes it so.
5. catalog/levels.json has a budget of its own, 12 MB (audit P4, 8 Dec 2026: 4.2 MB, 83% of the 5 MB every file had,
   and growing with every library).

Any file at 80% of its limit, or the files at 80% of theirs, is a warning, so the pull request that brings a library
says so, not the weekend job's draft that crosses the line: when a limit goes, the run that fails is the one that
publishes next week. So are snapshots due to move to their branch, those of weeks that ended more than a month ago,
once there are four, a month's worth (audit P8, 21 Dec 2026: the tool was there, and nothing said when to run it). The
files counted are those a commit of the tree would hold: tracked, and new ones not ignored (a snapshot just drafted).
"""
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import snapshot_archive  # noqa: E402
from ndlib import now  # noqa: E402
MEDIA = ('.mp3', '.wav', '.flac', '.ogg', '.oga', '.m4a', '.aac', '.opus', '.mp4', '.mov', '.webm', '.mkv', '.aiff', '.aif')
MB = 1024 * 1024
LIMIT, TOTAL, WARN = 5 * MB, 200 * MB, 0.8
BUDGET = {'catalog/measurements.json': 25 * MB, 'catalog/levels.json': 12 * MB}
GHA = os.environ.get('GITHUB_ACTIONS') == 'true'

try:
    tracked = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8').split('\0')
except (OSError, subprocess.CalledProcessError):
    print('not a git checkout: nothing to check')
    sys.exit(0)
files = [f for f in tracked if f and (ROOT / f).is_file()]
fails, warns = [], []
for f in files:
    size = (ROOT / f).stat().st_size
    if f.lower().endswith(MEDIA) and not f.startswith('audio/'):
        fails.append(f'{f}: audio or video outside audio/ ({size / MB:.1f} MB); clips go to a branch the run replaces')
    if size > BUDGET.get(f, LIMIT):
        fails.append(f'{f}: {size / MB:.1f} MB, over its {BUDGET.get(f, LIMIT) / MB:.0f} MB; gzip it, or keep it off main')
    elif size > WARN * BUDGET.get(f, LIMIT):
        warns.append(('Close to a size limit', f'{f}: {size / MB:.1f} MB, {size / BUDGET.get(f, LIMIT):.0%} of its {BUDGET.get(f, LIMIT) / MB:.0f} MB'))
m = ROOT / 'catalog' / 'measurements.json'
if m.exists():
    text = m.read_text(encoding='utf-8')
    n = len(json.loads(text)['files'])
    if text.count('\n') != n + 2:
        fails.append(f'catalog/measurements.json: {text.count(chr(10))} lines for {n} files; it keeps a file a line (tools/loudness_survey.js dumpRecord)')
total = sum((ROOT / f).stat().st_size for f in files)
if total > TOTAL:
    fails.append(f'the files come to {total / MB:.0f} MB, over {TOTAL / MB:.0f} MB')
elif total > WARN * TOTAL:
    warns.append(('Close to a size limit', f'the files come to {total / MB:.0f} MB, {total / TOTAL:.0%} of {TOTAL / MB:.0f} MB'))
due = snapshot_archive.old(now(), snapshot_archive.DAYS)
if len(due) >= 4:
    warns.append(('Snapshots due to move', f"{', '.join(f'snapshots/{d}.json' for _, d in due)}: their weeks ended more than {snapshot_archive.DAYS} days ago; move them to their branch (docs/runbook.md, Old snapshots out of the tree)"))
for title, x in warns:
    print(f'::warning title={title}::{x}' if GHA else f'WARN {x}')
for x in fails:
    print('FAIL', x)
print(f'{len(files)} files, {total / MB:.1f} MB of {TOTAL / MB:.0f}; the largest {max(files, key=lambda f: (ROOT / f).stat().st_size)}; levels.json {(ROOT / "catalog/levels.json").stat().st_size / MB:.1f} MB of 12')
print(f'{len(fails)} FAILURES' if fails else 'ALL REPOSITORY CHECKS PASSED')
sys.exit(1 if fails else 0)
