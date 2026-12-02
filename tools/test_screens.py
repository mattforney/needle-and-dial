#!/usr/bin/env python3
"""The catalog builders' slur screens fail closed (audit S3, 2 Dec 2026): with their private term list missing, 6925's
research/numbers/curate.py and the Jukebox's research/jukebox/catalog.py stop with an error that names --no-screen,
before they write anything. (Their lists stay outside the repository, so this runs without them.)

  python3 tools/test_screens.py
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
for script, env, outs in [('research/numbers/curate.py', 'ND_SCREEN', ['catalog/numbers.json', 'research/numbers/curate.md', 'research/numbers/held.json']),
                          ('research/jukebox/catalog.py', 'ND_JUKEBOX_SCREEN', ['catalog/jukebox.json', 'research/jukebox/held.json'])]:
    before = {f: os.stat(os.path.join(ROOT, f)).st_mtime_ns for f in outs}
    r = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, env: os.path.join(ROOT, 'no-such-dir', 'terms.txt')}, timeout=600)
    if r.returncode == 0:
        fails.append(f'{script} ran without its screen list')
    elif '--no-screen' not in r.stderr:
        fails.append(f'{script} stopped without saying how to build unscreened: {r.stderr.strip()[-200:]}')
    touched = [f for f in outs if os.stat(os.path.join(ROOT, f)).st_mtime_ns != before[f]]
    if touched:
        fails.append(f'{script} wrote {", ".join(touched)} before stopping')
for f in fails:
    print('FAIL', f)
print('SCREEN TESTS FAILED' if fails else 'ALL SCREEN TESTS PASSED')
sys.exit(1 if fails else 0)
