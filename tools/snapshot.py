# SPDX-License-Identifier: MPL-2.0
"""Drafts the frozen catalog for a coming schedule week.

Each week's schedule is built from a frozen copy of the catalog, so changes made during a week
(by hand, or files the Archive check drops) reach the air only when the next week starts.
snapshots/YYYY-MM-DD.json holds the catalog in effect from that Monday, 00:00 Eastern (Central before 7 Dec 2026); a week
with no file of its own keeps the one before. A snapshot is a draft until its Monday arrives,
and fixed after that.

    python3 tools/snapshot.py                         # next week, from catalog/
    python3 tools/snapshot.py --exclude-from dist/archive-check.json
    python3 tools/snapshot.py --week 2026-12-07       # a later Monday
    python3 tools/snapshot.py --add mission           # one station into next week's draft, the rest as drafted

--exclude-from holds out what the latest Archive check found broken (gone, missing, refused,
failed), files changed since they were measured (a week, while they're measured again: audit S7)
and stream-only items not yet approved; files that only changed length or couldn't be checked stay
in. Files in catalog/review/held.json are always held out. The draft carries the
per-file levels from catalog/levels.json (gain, and silence cut from each end) for the items it
plays, the load gap before each recording (ndlib.GAP) and, from the week of 7 Dec 2026, the longer
station break (ndlib.BREAK). Writes nothing when the draft matches the snapshot already in effect for
that week. Prints the file it wrote, or nothing.
A station whose first week has come and whose catalog has no lineup for the week is said on the error output (audit O15,
21 Dec 2026): the draft stands, and tools/site_check.py keeps an issue open until the week has one.

--add puts one station's catalog as it stands in catalog/ (the Jukebox's and 6925's: their records for that
week), with its levels, into a week already drafted, and leaves every other station's catalog and levels as
drafted: for a station that starts, or changes, after its week was drafted. Before this (audit A4, 2 Dec) the
week of 7 Dec was redrawn by hand five times with a script that was never saved.

From the spacing's first week (7 Dec 2026) a draft also keeps what each program station started in the last hours of
the week before (before: tools/tails.js, src/engine.js spacingBefore), so the week needs no older snapshot to be built
and old ones can leave the tree (audit P7, 15 Dec 2026). --tail works it out again for a week drafted, on the air or
not, and writes it where it has changed: after a week before it was redrawn, as tools/pins.js asks. Pin the week
again after (node tools/pins.js write).

    python3 tools/snapshot.py --tail 2026-12-21
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

from ndlib import GAP, ORDER, ROOT, SNAPSHOTS, TABLE, break_for, catalog_levels, date_week, dump_snapshot, head_catalog, held, in_effect, load_snapshots, no_lineup, week_date, week_index

HOLD = {'gone', 'missing', 'refused', 'failed', 'changed'}
SPACING = date_week(TABLE['schedule']['spacing']['from'])  # the spacing's first week


def tail(k):
    """What each program station started in the last hours of the week before week k, from the snapshots of the weeks
    before it (tools/tails.js --fresh), as a snapshot keeps it: {its Monday: {station: [[program, seconds], ...]}};
    None before the spacing's first week."""
    if k < SPACING:
        return None
    run = subprocess.run(['node', str(ROOT / 'tools' / 'tails.js'), str(k), str(k), '--fresh', '--dir', str(SNAPSHOTS)], capture_output=True, text=True, check=True)
    return json.loads(run.stdout) or None


def retail(k):
    """Week k's own snapshot with what came into it worked out again (--tail)."""
    snaps = dict(load_snapshots())
    if k not in snaps:
        sys.exit(f'{week_date(k)} has no snapshot of its own.')
    old = snaps[k]
    new = dict(old, before=tail(k))
    if not new['before']:
        del new['before']
    if new == old:
        return
    out = SNAPSHOTS / f'{week_date(k)}.json'
    out.write_text(dump_snapshot(new), encoding='utf-8')
    print(out.relative_to(SNAPSHOTS.parent))


def exclusions(path):
    check = json.loads(open(path, encoding='utf-8').read())
    pending = set(check.get('pending', []))
    hold = HOLD if check.get('holdChanged', True) else HOLD - {'changed'}  # too many changed at once: the Archive's doing
    keys = {r['id'] + '/' + r['f'] for r in check['results'] if r['status'] in hold or r['id'] in pending}
    return sorted(keys)


def add(station, k):
    """Week k's draft with `station`'s catalog and levels as they stand now, every other station's as drafted."""
    snaps = dict(load_snapshots())
    if k not in snaps:
        sys.exit(f'{week_date(k)} has no draft of its own: draft it first (tools/snapshot.py --week {week_date(k)}).')
    head = head_catalog(k)
    if station not in head:
        sys.exit(f'catalog/{station}.json has nothing for the week of {week_date(k)}.')
    old = snaps[k]
    cat = dict(old['catalog'], **{station: head[station]})
    cat = {s: cat[s] for s in ORDER if s in cat} | {s: v for s, v in cat.items() if s not in ORDER}
    others = json.dumps({s: v for s, v in cat.items() if s != station}, ensure_ascii=False)
    plays = lambda i: json.dumps(i, ensure_ascii=False)[1:-1] in others
    levels = {i: v for i, v in old.get('levels', {}).items() if plays(i)}  # the other stations' as drafted, shared items too
    levels.update({i: v for i, v in catalog_levels({station: head[station]}).items() if i not in levels})
    draft = dict(old, catalog=cat, levels=dict(sorted(levels.items())), exclude=sorted(set(old['exclude']) | set(held())))
    if not draft['levels']:
        del draft['levels']
    if draft == old:
        return
    out = SNAPSHOTS / f'{week_date(k)}.json'
    out.write_text(dump_snapshot(draft), encoding='utf-8')
    print(out.relative_to(SNAPSHOTS.parent))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--week', help='the Monday (YYYY-MM-DD) the snapshot starts; default: next week')
    ap.add_argument('--exclude-from', help="an Archive check's dist/archive-check.json")
    ap.add_argument('--add', metavar='STATION', help="only this station's catalog (a file in catalog/, by name: mission, jukebox, numbers…) and levels, into the week's draft")
    ap.add_argument('--tail', metavar='MONDAY', help='work out again what came into this drafted week (the spacing across the week before it), on the air or not')
    a = ap.parse_args(argv)
    if a.tail:
        if a.add or a.exclude_from or a.week:
            sys.exit('--tail changes only what came into a drafted week; give it alone.')
        return retail(date_week(a.tail))
    if a.add and a.exclude_from:
        sys.exit('--add takes one station into a drafted week as it stands; draft the whole week to apply an Archive check.')
    env = os.environ.get('ND_NOW')  # for tests, as in build.py
    now = week_index(datetime.datetime.fromisoformat(env.replace('Z', '+00:00')) if env else datetime.datetime.now(datetime.timezone.utc))
    k = date_week(a.week) if a.week else now + 1
    if k <= now:
        sys.exit(f'{week_date(k)} has started; a snapshot on air is fixed.')
    if a.add:
        return add(a.add, k)
    cat = head_catalog(k)  # the Jukebox's records for week k
    for st in no_lineup(cat, k):
        print(f"{'::warning::' if os.environ.get('GITHUB_ACTIONS') else ''}{st['call']} has no lineup for the week of {week_date(k)} (catalog/{st['key']}.json): drafted so, it is off the air all week (docs/runbook.md)", file=sys.stderr)
    draft = {'from': week_date(k), 'exclude': sorted(set(exclusions(a.exclude_from) if a.exclude_from else []) | set(held())), 'gap': GAP, 'brk': break_for(k), 'catalog': cat, 'levels': catalog_levels(cat)}
    snaps = load_snapshots()
    prior = in_effect([(w, s) for w, s in snaps if w < k], k)  # what week k gets without a file of its own
    existing = next((s for w, s in snaps if w == k), None)
    same = lambda s: bool(s) and s['exclude'] == draft['exclude'] and s.get('gap', 0) == draft['gap'] and s.get('brk', 0) == draft['brk'] and s['catalog'] == draft['catalog'] and s.get('levels', {}) == draft['levels']
    before = tail(k)  # what came into the week (audit P7); a week the one before stands in for has none of its own
    if before:
        draft['before'] = before
    out = SNAPSHOTS / f"{draft['from']}.json"
    if same(prior):
        # The week would schedule exactly as the one before it: no file needed, and an older draft would only differ.
        if existing:
            out.unlink()
            print(f'removed {out.relative_to(SNAPSHOTS.parent)}')
        return
    if same(existing) and existing.get('before') == draft.get('before'):
        return
    SNAPSHOTS.mkdir(exist_ok=True)
    out.write_text(dump_snapshot(draft), encoding='utf-8')
    print(out.relative_to(SNAPSHOTS.parent))


if __name__ == '__main__':
    main(sys.argv[1:])
