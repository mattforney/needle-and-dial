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

tools/test_pages.py tests it.
"""
import pathlib
import re
import shutil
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
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
