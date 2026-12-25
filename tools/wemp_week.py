#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's week, drafted from what aired before it: the weekly chain's step (Matt's go-ahead of 19 Dec 2026, "make WEMP's
week build itself").

  python3 tools/wemp_week.py 2027-01-11 [--data research/library] [--catalog catalog/wemp.json] [--check] [--drafts DIR]
  python3 tools/wemp_week.py --next [--missing] [...]

drafts the week of a Monday with tools/wemp_draft.py, tools/wemp_weekdays.py and tools/wemp_weekends.py, each from that
Monday alone, the weeks the catalog already holds before it taken as aired (their --aired): no show's day that aired
plays again, but Gordon Deal's, whose mornings start over once each has aired (wemp_points.OVER), and the week's Monday
midnight hour goes on with the Midnight in the Desert the week before aired on its Sunday. The week's slots, in time
order, go into the catalog under its Monday, replacing a draft of it there; its other weeks stay as they are. The shows'
clocks (sh) are the catalog's with the draft's over them, said so where they change.
research/wemp/week.md is the week's three drafts, for reading.

A week is drafted only from WEMP's first week on (src/stations.json, its "start"; --first stands in for it, for a preview
or a test), and not once it has a snapshot (snapshots/<Monday>.json) with a lineup of WEMP's: from then the week is fixed,
as the page has it. A snapshot drafted without one leaves the week open (audit O15): draft it, then draft the snapshot again.
Nor while the catalog holds a later week, drafted from this one as it was. --force drafts such a week all the same, for
a preview, which adds WEMP to a week with a snapshot with tools/snapshot.py --add wemp. --next:
next week, the Monday after this one (Eastern); a week it may not draft is said and left, with no error, so the weekly
chain can always call it. --missing drafts the week only where the catalog hasn't it, and otherwise says so with no error:
the Saturday chain's backstop for a Sunday run that never drafted it (.github/workflows/archive-check.yml; audit O15,
21 Dec 2026). --due says whether the week may be drafted now, and why not: exit 0 if it may, 1 if not.
--check drafts and checks without writing anything, any week: the measuring run's plan (research/wemp/week_plan.py
reads the drafts it keeps with --drafts DIR).

A day whose recordings have been listened through, and each of the show's own breaks in them checked (research/wemp/
breaks.json), is laid out on those, whatever it was drafted with (wemp_points.relaid()): a show stops only where it takes a
break itself, never in the middle of a sentence or a song. The report, and the run, say which days those are.

Before anything is written the week is checked: each slot within the week, none overlapping another, each with a show
the clocks know; no show's day that aired in a week before plays again (Art Bell's nights all one show, as are
Heather Wade's), but a day of a show that starts over, weeks enough after it last aired, and the Monday midnight hour,
which goes on with the Sunday night before it; and that hour is the one the week before aired on its Sunday, where the
catalog holds that week. A week that fails isn't written, and the run fails, saying why. Each piece is written with the
bytes it's loaded by (by, from tools/mp3_marks.py), so that it comes back from a break on its second; recordings not
marked yet are named.
"""
import argparse, datetime as dt, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import mp3_marks as MM  # noqa: E402  (the bytes a recording's stretches are loaded by)
import ndlib  # noqa: E402  (the schedule's weeks, counted as the page counts them)
import wemp_points as WP  # noqa: E402  (what a catalog has aired)

DRAFTS = ('weeknights', 'weekdays', 'weekends')
SUNDAY_SHOW = 'mitdbell'  # Art Bell's Midnight in the Desert: Sunday 10 PM to midnight, its third hour the next Monday's first
GROUPS = {'c2c': 'bell', 'mitdbell': 'bell', 'mitd': 'wade', 'nye': 'wade'}  # shows drawing on one store of days


def first_week():
    """WEMP's first week, from the station table ("start"), or None."""
    return ndlib.STARTS.get('wemp')


def has_lineup(path, station='wemp'):
    """Whether a week's snapshot is there and gives WEMP, or another talk station, any slot."""
    if not os.path.exists(path):
        return False
    with open(path, encoding='utf-8') as f:
        return bool((json.load(f).get('catalog', {}).get(station) or {}).get('sl'))


def dumps(cat):
    """The catalog of one of 840's two stations in its own layout: a spot for the breaks a line (fl, from
    research/spots/build.py, a run's days with it, w), a week's slots a line, a daytimer's sign-on and sign-off (so, sf)."""
    c = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    fill = ['{"i":' + c(g['i']) + ',"k":' + c(g['k']) + (',"w":' + c(g['w']) if g.get('w') else '') + ',"e":[\n' + ',\n'.join(map(c, g['e'])) + ']}' for g in cat.get('fl', [])]
    weeks = sorted(cat['weeks'].items())
    return ('{"k":' + c(cat['k']) + ',\n"sh":' + c(cat['sh']) + (',\n"fl":[\n' + ',\n'.join(fill) + ']' if fill else '')
            + ',\n"weeks":{\n' + ',\n'.join(c(w) + ':' + c(v) for w, v in weeks) + '\n}' + ''.join(f',\n"{k}":' + c(cat[k]) for k in ('so', 'sf') if k in cat) + '}\n')


def run_drafts(monday, data, catalog, out):
    """The three drafts of the week of monday, the catalog's weeks before it as aired, into out."""
    common = ['--weeks', '1', '--out', out, '--aired', catalog]
    steps = [['wemp_draft.py', monday, '--data', os.path.join(data, 'artbell.json.gz'), '--clocks', data],
             ['wemp_weekdays.py', monday, '--data', data],
             ['wemp_weekends.py', monday, '--data', data, '--drafts', out]]
    for tool, *args in steps:
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', tool), *args, *common], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f'{tool} failed for the week of {monday}:\n{r.stderr.strip()[-3000:]}')


def checks(monday, slots, sh, history, sunday):
    """What's wrong with the week's slots, a line each: none if it may be written. history and sunday: wemp_points.aired()'s."""
    bad, k = [], ndlib.date_week(monday)
    length = int((ndlib.week_start(k + 1) - ndlib.week_start(k)).total_seconds())
    group = lambda s: GROUPS.get(s, s)  # noqa: E731
    before = {}
    for show, days in history.items():
        before.setdefault(group(show), set()).update(days)

    def over(s):
        """Whether the slot is a day of a show that starts over, weeks enough after the last week that played it."""
        n = WP.OVER.get(s['sh'])
        return bool(n) and dt.date.fromisoformat(monday) - dt.date.fromisoformat(history[s['sh']][s['dt']]) >= dt.timedelta(weeks=n)
    end = 0
    for s in slots:
        if not 0 <= s['a'] < s['e'] <= length:
            bad.append(f"{s['sh']} {s.get('dt')}: from {s['a']} to {s['e']} s, outside the week's {length} s")
        if s['a'] < end:
            bad.append(f"{s['sh']} {s.get('dt')}: starts at {s['a']} s, before the slot before it ends ({end} s)")
        end = max(end, s['e'])
        if s['sh'] not in sh:
            bad.append(f"{s['sh']}: no clock for the show")
        carried = s['a'] == 0 and s['sh'] == SUNDAY_SHOW
        if s.get('dt') and not carried and s['dt'] in before.get(group(s['sh']), ()) and not over(s):
            bad.append(f"{s['sh']} {s['dt']}: aired in a week before")
    head = next((s for s in slots if s['a'] == 0 and s['sh'] == SUNDAY_SHOW), None)
    if sunday and (not head or head.get('dt') != sunday):
        bad.append(f"Monday's midnight hour: {head and head.get('dt')}, not the third hour of {sunday}'s, aired the Sunday before")
    if sunday == '' and head:
        bad.append(f"Monday's midnight hour: {head.get('dt')}, though the Sunday before aired no Midnight in the Desert")
    return bad


def by_break(slots, own):
    """The report's list of the days whose recordings' own breaks have been checked, and of those that haven't."""
    day = lambda s: f"{(dt.date(2001, 1, 1) + dt.timedelta(seconds=s['a'])):%a} {s['a'] % 86400 // 3600:02d}:00 {s['sh']} {s.get('dt', '')}"  # noqa: E731
    rest = [s for s in slots if s not in own]
    return (['## On their own breaks', '',
             "Each of these stops only where the show takes a break itself, as checked with the voice and the music taken apart (`research/wemp/breaks.json`), "
             "whatever its draft below says: " + ('; '.join(f"{day(s)} ({len(s['p'])} stretches)" for s in own) or 'none') + '.', '']
            + (['Not checked yet, so laid out as drafted below: ' + '; '.join(day(s) for s in rest) + '.', ''] if rest else []))


def markdown(monday, tmp, changed, slots, own):
    parts = [f'# WEMP, the week of {monday}', '',
             'Drafted by `tools/wemp_week.py` from the weeks before it in `catalog/wemp.json`, taken as aired. '
             + (f"The shows' clocks changed: {', '.join(changed)}." if changed else "The shows' clocks are as they were."), '', *by_break(slots, own)]
    for n in DRAFTS:
        with open(os.path.join(tmp, n + '.md'), encoding='utf-8') as f:
            parts += [f.read().strip().replace('\n# ', '\n## ').replace('# ', '## ', 1), '']
    return '\n'.join(parts).rstrip() + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('monday', nargs='?', help='the week, its Monday: YYYY-MM-DD')
    ap.add_argument('--next', action='store_true', help='next week, the Monday after this one (Eastern)')
    ap.add_argument('--missing', action='store_true', help="draft the week only where the catalog hasn't it")
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'), help="the surveys' results (research/library)")
    ap.add_argument('--catalog', default=os.path.join(ROOT, 'catalog', 'wemp.json'))
    ap.add_argument('--snapshots', default=os.path.join(ROOT, 'snapshots'))
    ap.add_argument('--report', default=os.path.join(ROOT, 'research', 'wemp', 'week.md'))
    ap.add_argument('--first', help="WEMP's first week, in place of src/stations.json's")
    ap.add_argument('--check', action='store_true', help='draft and check, writing nothing')
    ap.add_argument('--due', action='store_true', help='say whether the week may be drafted now: exit 0 if so, else 1')
    ap.add_argument('--force', action='store_true', help='draft a week that has its snapshot (a preview)')
    ap.add_argument('--drafts', help='keep the three drafts in this folder')
    ap.add_argument('--breaks', default=WP.BREAKS, help="the recordings' own breaks, as checked")
    a = ap.parse_args()
    if bool(a.monday) == a.next:
        ap.error('a Monday, or --next')
    monday = ndlib.week_date(ndlib.week_index(ndlib.now()) + 1) if a.next else a.monday
    try:
        ndlib.date_week(monday)
    except ValueError as e:
        ap.error(str(e))

    def leave(why):
        if a.next or a.missing:  # the weekly chain's call: said, and no error
            print(f'WEMP, the week of {monday}: {why}; nothing drafted')
            sys.exit(0)
        sys.exit(f'the week of {monday}: {why}')
    first = a.first or first_week()
    if not a.check:
        if not first:
            leave("WEMP's first week isn't set (src/stations.json, its \"start\")")
        if monday < first:
            leave(f"before WEMP's first week, {first}")
        if has_lineup(os.path.join(a.snapshots, monday + '.json')) and not a.force:
            leave('it has its snapshot, so it is fixed')
    with open(a.catalog, encoding='utf-8') as f:
        cat = json.load(f)
    if a.missing and monday in cat['weeks']:
        leave('the catalog has it')
    later = sorted(w for w in cat['weeks'] if w > monday)
    if later and not a.check and not a.force:
        leave(f"the catalog holds a later week, drafted from this one as it was ({', '.join(later)})")
    if a.due:
        print(f'WEMP, the week of {monday}: may be drafted')
        return
    day = dt.date.fromisoformat(monday)
    history, sunday = WP.aired(a.catalog, day, SUNDAY_SHOW)
    with tempfile.TemporaryDirectory() as tmp:
        run_drafts(monday, a.data, a.catalog, tmp)
        drafts = {}
        for n in DRAFTS:
            with open(os.path.join(tmp, n + '.json'), encoding='utf-8') as f:
                drafts[n] = json.load(f)
        sh = dict(cat['sh'])
        for d in drafts.values():
            sh.update(d['sh'])
        changed = sorted(x for x in sh if cat['sh'].get(x) != sh[x])
        slots = sorted((s for d in drafts.values() for s in d['weeks'].get(monday, [])), key=lambda s: s['a'])
        own = WP.relaid(slots, WP.load_breaks(a.breaks))
        bad = checks(monday, slots, sh, history, sunday)
        if a.drafts:
            os.makedirs(a.drafts, exist_ok=True)
            for n in DRAFTS:
                for x in ('json', 'md'):
                    shutil.copyfile(os.path.join(tmp, f'{n}.{x}'), os.path.join(a.drafts, f'{n}.{x}'))
        report = markdown(monday, tmp, changed, slots, own)
    print(f"  on their own breaks, as checked: {len(own)} of {len(slots)}" + ('' if len(own) == len(slots) else f"; not checked: {', '.join(sorted({s['sh'] + ' ' + s.get('dt', '') for s in slots if s not in own}))}"))
    for s in own:
        for at, long in WP.long_breaks(s):
            print(f"  a break of {long / 60:.0f} minutes, {at / 60:.0f} into {s['sh']} {s.get('dt', '')}: does that hour have no stop of the show's own? (research/wemp/breaks.json)")
    shows = {}
    for s in slots:
        shows[s['sh']] = shows.get(s['sh'], 0) + 1
    print(f"WEMP, the week of {monday}: {len(slots)} slots ({', '.join(f'{k} {v}' for k, v in sorted(shows.items()))})"
          + (f"; the clocks of {', '.join(changed)} change" if changed else '')
          + (f"; the weeks before it in the catalog, {', '.join(sorted(w for w in cat['weeks'] if w < monday))}, taken as aired" if history else ''))
    MM.give(slots, MM.known(a.data))
    if bare := sorted({f"{p['i']}/{p['e'].split('|')[0]}" for s in slots for p in s['p'] if 'by' not in p and 'due' not in p}):
        print(f"  not marked, so a browser may come back from a break some seconds off in them (tools/mp3_marks.py): {', '.join(bare)}")
    if bad:
        sys.exit('not written:\n  ' + '\n  '.join(bad))
    if a.check:
        print('checked: nothing written')
        return
    cat = dict(cat, sh=sh, weeks=dict(cat['weeks'], **{monday: slots}))
    with open(a.catalog, 'w', encoding='utf-8') as f:
        f.write(dumps(cat))
    if a.report:
        with open(a.report, 'w', encoding='utf-8') as f:
            f.write(report)
    print(f'written: {os.path.relpath(a.catalog, ROOT)}' + (f', {os.path.relpath(a.report, ROOT)}' if a.report else ''))


if __name__ == '__main__':
    main()
