#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Branch previews on the site (audit O2, 4 Dec 2026).

The Preview a branch workflow (.github/workflows/preview.yml) builds a branch and publishes it to preview/<slug>/ on
gh-pages, beside the live site, and puts the link on the branch's pull request. CI's publish replaces gh-pages with
main's build each time; before it does, it keeps each preview whose branch is still on GitHub and drops the rest. So a
preview lasts until its branch is deleted, which on merge is at once ("Automatically delete head branches").

  python3 tools/pages.py slug BRANCH               the preview's folder for a branch: its name with anything but
                                                   letters, digits, '.', '_' and '-' made '-', at most 80 characters
  python3 tools/pages.py keep OLD NEW BRANCHES     copies OLD/preview/<slug>/ to NEW/preview/<slug>/ for each branch
                                                   named in the file BRANCHES (one a line), and says which it kept
                                                   and which it dropped

  python3 tools/pages.py newer VERSION SHA          exits 0, saying so, when the site's version.json (VERSION) names a
                                                   commit main has after SHA: a publish of SHA would put an older build
                                                   over a newer one (audit O7); 1 otherwise. Run in a clone with main's
                                                   recent history.
  python3 tools/pages.py live SHA [SECONDS]        asks the live site for its version.json, past the cache, every ten
                                                   seconds for up to SECONDS (300), and exits 0 once it names SHA or a
                                                   commit main has after it; 1 if it never does (audit O13: GitHub Pages
                                                   deploys gh-pages in a run of its own, which can fail). The site is
                                                   src/site.json's, or SITE_URL's. Run in a clone with main's history.
  python3 tools/pages.py size DIR [MB]             says how big the site in DIR is, its previews apart, and warns (a
                                                   GitHub warning line) when it passes MB, 500 by default, half
                                                   GitHub's limit for a site (audit P6)

tools/test_pages.py tests it.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent

SAFE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}')


def slug(branch):
    """The preview folder's name for a branch, or '' for a name with nothing to make one from."""
    s = re.sub(r'[^A-Za-z0-9._-]+', '-', branch).strip('-._')[:80].rstrip('-._')
    return s if SAFE.fullmatch(s) else ''


def keep(old, new, branches):
    """Copies the previews in old/preview/ whose branches are listed into new/preview/; returns (kept, dropped)."""
    want = {slug(b) for b in branches} - {''}
    src, dst = pathlib.Path(old) / 'preview', pathlib.Path(new) / 'preview'
    kept, dropped = [], []
    for d in sorted(src.iterdir()) if src.is_dir() else []:
        if not d.is_dir() or d.is_symlink() or not SAFE.fullmatch(d.name):
            continue
        if d.name in want:
            shutil.copytree(d, dst / d.name, symlinks=True, dirs_exist_ok=False)
            kept.append(d.name)
        else:
            dropped.append(d.name)
    return kept, dropped


def built_from(version):
    """The commit a site was built from, as its version.json names it ({"build": "9efe4ec 2026-12-08 03:51Z"}), or ''."""
    try:
        b = json.loads(version).get('build', '')
    except (ValueError, AttributeError):
        return ''
    m = re.match(r'([0-9a-f]{7,40})\b', b if isinstance(b, str) else '')
    return m.group(1) if m else ''


def newer(repo, site, ours):
    """Whether main has the site's commit after ours (ours its ancestor, not the same): a publish of ours would then put
    an older build over a newer one, as two merges a minute apart once did (audit O7, 8 Dec 2026)."""
    def git(*a):
        return subprocess.run(['git', '-C', str(repo), *a], capture_output=True, text=True)
    if not site:
        return False
    full = [git('rev-parse', '--verify', '--quiet', x + '^{commit}').stdout.strip() for x in (site, ours)]
    return all(full) and full[0] != full[1] and git('merge-base', '--is-ancestor', full[1], full[0]).returncode == 0


def site_url():
    """The live site's address, from SITE_URL or src/site.json, ending in '/'."""
    url = os.environ.get('SITE_URL') or json.loads((ROOT / 'src' / 'site.json').read_text(encoding='utf-8'))['url']
    return url if url.endswith('/') else url + '/'


def live_version(url):
    """The live site's version.json, fresh: a query string GitHub Pages' cache hasn't seen; '' if it can't be had."""
    req = urllib.request.Request(f'{url}version.json?pages-check={time.time_ns()}',
                                 headers={'User-Agent': 'needle-and-dial publish check (github.com/mattforney/needle-and-dial)'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode('utf-8', 'replace')
    except OSError:
        return ''


def serves(repo, version, ours):
    """Whether a live version.json shows our build: our commit, or one main has after it (a later publish landed first)."""
    site = built_from(version)
    if not site:
        return False
    if ours.startswith(site):
        return True
    return newer(repo, site, ours)


def live(repo, ours, seconds, url=None, pause=10):
    """Waits for the live site to serve our build; returns (served, what it last said)."""
    url, end, last = url or site_url(), time.time() + seconds, ''
    while True:
        last = live_version(url)
        if serves(repo, last, ours):
            return True, last.strip()
        if time.time() + pause > end:
            return False, last.strip()
        time.sleep(pause)


def size(d):
    """The site in folder d: (bytes, files) in all and in its previews (preview/), .git left out."""
    total = files = pbytes = pfiles = 0
    for p in pathlib.Path(d).rglob('*'):
        if p.is_symlink() or not p.is_file() or '.git' in p.relative_to(d).parts:
            continue
        n = p.stat().st_size
        total, files = total + n, files + 1
        if p.relative_to(d).parts[0] == 'preview':
            pbytes, pfiles = pbytes + n, pfiles + 1
    return total, files, pbytes, pfiles


def main(argv):
    if len(argv) == 2 and argv[0] == 'slug':
        s = slug(argv[1])
        if not s:
            print(f'no preview folder can be named for {argv[1]!r}', file=sys.stderr)
            return 1
        print(s)
        return 0
    if len(argv) == 4 and argv[0] == 'keep':
        branches = [b.strip() for b in pathlib.Path(argv[3]).read_text(encoding='utf-8').splitlines() if b.strip()]
        kept, dropped = keep(argv[1], argv[2], branches)
        print('previews kept: ' + (', '.join(kept) or 'none') + '; dropped, their branches gone: ' + (', '.join(dropped) or 'none'))
        return 0
    if len(argv) == 3 and argv[0] == 'newer':
        site = built_from(pathlib.Path(argv[1]).read_text(encoding='utf-8')) if pathlib.Path(argv[1]).exists() else ''
        if newer('.', site, argv[2]):
            print(f'the site has {site}, which main has after {argv[2][:7]}: not publishing over it')
            return 0
        return 1
    if len(argv) in (2, 3) and argv[0] == 'live':
        seconds = float(argv[2]) if len(argv) == 3 else 300
        ok, said = live('.', argv[1], seconds)
        if ok:
            print(f'the site serves {argv[1][:7]} or later: {said}')
            return 0
        print(f'::error title=Not on the site::after {seconds:.0f} s the site still says {said or "nothing"}, not {argv[1][:7]}: GitHub Pages '
              'has not deployed it (Actions, pages-build-deployment). Re-run this job to publish again.')
        return 1
    if len(argv) in (2, 3) and argv[0] == 'size':
        limit = float(argv[2]) if len(argv) == 3 else 500
        total, files, pbytes, pfiles = size(argv[1])
        mb = lambda n: n / 1e6  # noqa: E731
        print(f'the site: {mb(total):.1f} MB in {files} files; the live site {mb(total - pbytes):.1f} MB, its previews {mb(pbytes):.1f} MB in {pfiles} files')
        if mb(total) > limit:
            print(f'::warning title=Site size::the site is {mb(total):.0f} MB, past {limit:.0f} MB (GitHub allows a site 1 GB); its previews are '
                  f'{mb(pbytes):.0f} MB of it. A preview goes when its branch is deleted (docs/runbook.md).')
        return 0
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
