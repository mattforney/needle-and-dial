#!/usr/bin/env python3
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

tools/test_pages.py tests it.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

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
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
