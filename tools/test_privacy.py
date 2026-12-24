#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""No e-mail address in the repository (audit S2, 3 Dec 2026): python3 tools/test_privacy.py

The repository is public, and the Archive's metadata names each item's uploader by e-mail address. The research
scripts save a hash of it instead (research/scrub.py), and this check reads every committed file, compressed ones
too, for an address that got through. A font's licence names its author, and GitHub Actions commits under its own
address; those stay. A file that fails: python3 research/scrub.py FILE.
"""
import gzip
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EMAIL = re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
ALLOWED = {b'github-actions@users.noreply.github.com',  # GitHub Actions' commits (.github/workflows)
           # the site's own addresses, forwarders Matt set up on 6 Dec 2026, published on purpose in the fine print
           b'info@needleanddial.com', b'reports@needleanddial.com', b'takedown@needleanddial.com'}
LICENCES = re.compile(r'^fonts/OFL[^/]*\.txt$')  # a font's licence names its author
MEDIA = ('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.woff', '.woff2', '.ttf', '.otf', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.pdf', '.xlsx', '.zip')

files = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.decode().split('\0')
found, read = [], 0
for name in files:
    if not name or name.lower().endswith(MEDIA) or LICENCES.match(name):
        continue
    path = ROOT / name
    if not path.is_file():
        continue
    data = path.read_bytes()
    if name.endswith('.gz'):
        try:
            data = gzip.decompress(data)
        except OSError:
            pass
    read += 1
    for m in EMAIL.finditer(data):
        if m.group(0) not in ALLOWED:
            found.append(f'{name}: {m.group(0)[:3].decode(errors="replace")}…@…')  # not the address itself: CI's log is public too
            break

for f in found:
    print('FAIL an e-mail address in ' + f)
print(f'{len(found)} FAILURES (python3 research/scrub.py FILE replaces them)' if found else f'ALL PRIVACY CHECKS PASSED: no e-mail address in {read} files')
sys.exit(1 if found else 0)
