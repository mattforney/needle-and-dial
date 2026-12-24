# SPDX-License-Identifier: MPL-2.0
"""Moves the snapshots of weeks gone by out of the tree, to a branch of their own, with their pins (audit P7, 15 Dec
2026). A week's snapshot keeps what came into it (its tail, tools/snapshot.py), so no week needs an older snapshot to be
built, and the tree can keep only the last month: each week's snapshot is about 3 MB, toward the 200 MB that
tools/test_repo.py allows. Story Hour's nights of the weeks moved (its genre hours and author hour, from the program
blocks' first week) stay in snapshots/archived/nights.json, where ndlib.story_past finds them, as the weeks after play
on from them.

    python3 tools/snapshot_archive.py           # the snapshots of weeks that ended more than 31 days ago
    python3 tools/snapshot_archive.py --move    # commit them to the branch snapshots-archive, and take them out of the tree

--move commits to the local branch snapshots-archive (made the first time, holding only the snapshots moved), without
touching what is checked out, then takes the files out of the tree here (git rm). Push the branch
(git push origin snapshots-archive) and open a pull request for the rest. A snapshot stays while any week from the one
before this week on is built from it, and the oldest one left must keep its tail.
"""
import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import ndlib
from ndlib import date_week, load_snapshots, week_index

BRANCH = 'snapshots-archive'
DAYS = 31  # how long after its week ends a snapshot stays in the tree
DAY = datetime.timedelta(days=1)


def git(root, *args, env=None, data=None):
    return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, check=True, input=data, env=env).stdout.strip()


def old(now, days):
    """The snapshots of weeks that ended more than `days` days before `now` and that no week from the one before now's
    is built from: [(week, Monday)], oldest first."""
    k = week_index(now)
    snaps = load_snapshots()
    used = {w for w, _ in snaps if w <= k - 1}
    keep = max(used) if used else None  # the snapshot in effect for last week: the week before this one is built from it
    out = []
    for w, s in snaps:
        ends = datetime.datetime.fromisoformat(s['from'] + 'T00:00:00+00:00') + 7 * DAY
        if w < (keep if keep is not None else k) and now - ends > days * DAY:
            out.append((w, s['from']))
    return out


def refuse(now, moving):
    """Why these can't move, or None: the oldest snapshot left from the spacing's first week must keep its tail."""
    left = [(w, s) for w, s in load_snapshots() if s['from'] not in {d for _, d in moving}]
    if not left:
        return 'that would leave no snapshot'
    w, s = left[0]
    first = date_week(ndlib.TABLE['schedule']['spacing']['from'])
    if w >= first and not (s.get('before') or {}).get(s['from']):
        return f"snapshots/{s['from']}.json would be the oldest left, and it doesn't keep what came into its week: python3 tools/snapshot.py --tail {s['from']}"
    return None


def move(root, moving):
    """Commit the snapshots and their pins to BRANCH (a tree of its own), keep Story Hour's nights from them, and take
    them out of the tree here."""
    snaps = dict(load_snapshots())
    files = []
    for _, d in moving:
        files.append(f'snapshots/{d}.json')
        if (root / 'snapshots' / 'pins' / f'{d}.json').exists():
            files.append(f'snapshots/pins/{d}.json')
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(pathlib.Path(tmp, 'index')))
        parent = subprocess.run(['git', 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}'], cwd=root, capture_output=True, text=True).stdout.strip()
        if parent:
            git(root, 'read-tree', parent, env=env)
        for f in files:
            blob = git(root, 'hash-object', '-w', f)
            git(root, 'update-index', '--add', '--cacheinfo', f'100644,{blob},{f}', env=env)
        tree = git(root, 'write-tree', env=env)
        days = ', '.join(d for _, d in moving)
        commit = git(root, 'commit-tree', tree, *(['-p', parent] if parent else []), '-m', f'The snapshots of the weeks of {days}, and their pins, out of main (tools/snapshot_archive.py)')
        git(root, 'update-ref', f'refs/heads/{BRANCH}', commit, *([parent] if parent else []))
    nights = {d: snaps[w]['catalog']['storytime']['n'] for w, d in moving if (snaps[w]['catalog'].get('storytime') or {}).get('n')}
    if nights:
        p = root / 'snapshots' / 'archived' / 'nights.json'
        p.parent.mkdir(exist_ok=True)
        kept = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
        kept.update(nights)
        p.write_text('{\n' + ',\n'.join(json.dumps(d) + ':' + json.dumps(kept[d], ensure_ascii=False, separators=(',', ':')) for d in sorted(kept)) + '\n}\n', encoding='utf-8')
        git(root, 'add', str(p.relative_to(root)))
    git(root, 'rm', '-q', *files)
    return commit, files


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--days', type=int, default=DAYS, help=f'how long after its week ends a snapshot stays (default {DAYS})')
    ap.add_argument('--move', action='store_true', help='commit them to the branch snapshots-archive and take them out of the tree')
    a = ap.parse_args(argv)
    env = os.environ.get('ND_NOW')  # for tests, as in tools/snapshot.py
    now = datetime.datetime.fromisoformat(env.replace('Z', '+00:00')) if env else datetime.datetime.now(datetime.timezone.utc)
    moving = old(now, a.days)
    if not moving:
        print(f'no snapshot of a week that ended more than {a.days} days ago')
        return
    why = refuse(now, moving)
    if why:
        sys.exit(why)
    if not a.move:
        print('to move: ' + ', '.join(f'snapshots/{d}.json' for _, d in moving))
        return
    commit, files = move(ndlib.ROOT, moving)
    print(f'{BRANCH} at {commit[:7]}: {len(files)} files. Push it (git push origin {BRANCH}), then open a pull request for the tree.')


if __name__ == '__main__':
    main(sys.argv[1:])
