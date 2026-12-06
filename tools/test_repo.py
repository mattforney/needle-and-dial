"""Keeps the repository small (audit P2, 4 Dec 2026): python3 tools/test_repo.py

On 3 Dec the repository was 128 MB, and three quarters of it was audio clips that experiments had committed to
branches of their own (research/experiments/). The files on main came to 57 MB, and git keeps their history small:
catalog/measurements.json's 20 versions take 1.6 MB packed, since each week changes a few of its lines. So this
checks the files themselves:

1. Audio and video only in audio/ (the station breaks' takes and the jingles). Listening clips go to a branch the run
   replaces each time (save-results.yml's branch:), so they never pile up in the history.
2. No file over 5 MB, but catalog/measurements.json, under 25 MB (12 MB for some 26,000 files on 4 Dec). Bulky
   research data goes in as .json.gz, as research/*/details.json.gz does.
3. The files come to under 120 MB in all, about twice what they are.
4. catalog/measurements.json keeps a measured file a line (Matt's call, 5 Dec): 23 MB a field a line for 48,000
   files, 17.6 MB so, and a week's change still a few lines. Not gzipped: git can't diff a compressed file, so each
   change would store a whole new copy, 3.5 MB, where now it stores a few KB. tools/loudness_survey.js writes it so.
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEDIA = ('.mp3', '.wav', '.flac', '.ogg', '.oga', '.m4a', '.aac', '.opus', '.mp4', '.mov', '.webm', '.mkv', '.aiff', '.aif')
MB = 1024 * 1024
LIMIT, TOTAL = 5 * MB, 120 * MB
BUDGET = {'catalog/measurements.json': 25 * MB}

try:
    tracked = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8').split('\0')
except (OSError, subprocess.CalledProcessError):
    print('not a git checkout: nothing to check')
    sys.exit(0)
files = [f for f in tracked if f and (ROOT / f).is_file()]
fails = []
for f in files:
    size = (ROOT / f).stat().st_size
    if f.lower().endswith(MEDIA) and not f.startswith('audio/'):
        fails.append(f'{f}: audio or video outside audio/ ({size / MB:.1f} MB); clips go to a branch the run replaces')
    if size > BUDGET.get(f, LIMIT):
        fails.append(f'{f}: {size / MB:.1f} MB, over its {BUDGET.get(f, LIMIT) / MB:.0f} MB; gzip it, or keep it off main')
m = ROOT / 'catalog' / 'measurements.json'
if m.exists():
    text = m.read_text(encoding='utf-8')
    n = len(json.loads(text)['files'])
    if text.count('\n') != n + 2:
        fails.append(f'catalog/measurements.json: {text.count(chr(10))} lines for {n} files; it keeps a file a line (tools/loudness_survey.js dumpRecord)')
total = sum((ROOT / f).stat().st_size for f in files)
if total > TOTAL:
    fails.append(f'the files come to {total / MB:.0f} MB, over {TOTAL / MB:.0f} MB')
for x in fails:
    print('FAIL', x)
print(f'{len(files)} files, {total / MB:.1f} MB; the largest {max(files, key=lambda f: (ROOT / f).stat().st_size)}')
print(f'{len(fails)} FAILURES' if fails else 'ALL REPOSITORY CHECKS PASSED')
sys.exit(1 if fails else 0)
