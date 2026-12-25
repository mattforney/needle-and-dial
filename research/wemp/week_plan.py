#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The weekly measuring run's plan (Matt's go-ahead of 18 Dec 2026): which of a coming week's WEMP recordings the clocks
survey (research/wemp/clocks.py) hasn't measured yet, added to its sample so the survey measures them before the week
is scheduled.

  python3 research/wemp/week_plan.py --week 2027-01-04 --drafts DIR [--sample research/wemp/clocks_sample.json] [--output F]
                                     [--levels LIST] [--days] [--talk research/wemp/talk_sample.json]

reads the week's three drafts in DIR (weeknights.json, weekdays.json, weekends.json: tools/wemp_week.py --check --drafts
DIR, the week drafted from the weeks before it in catalog/wemp.json), adds each recording they play that the sample
lacks to its show's list, writes the sample back, and prints (or appends to F, as GitHub's step output) the survey parts
with something new to measure: a show's clocks part, and for Limbaugh his stings' too (research/wemp/stings.py measures
the sample's files of his). A show's part measures all its recordings again, the old with the new, so its recurring
stretches are found across every week. --levels LIST writes every recording the week plays as a list for
tools/loudness_survey.js measure, so each is measured for its level before the week is scheduled (the Archive check
measures only next week's, and WEMP's recordings run for hours); --days adds to F the days each show plays the week
(leykis_days=D,D and so on), for the finders' clips, but for those whose own breaks have been read (research/wemp/breaks.json):
nobody has to hear clips of them. --talk SAMPLE adds the recordings nobody has listened through yet to
that sample, in groups, and their parts to the rest: research/kotw/measure.py hears each (the survey's wemptalk_<n>
parts), for where its host goes to a break and comes back from one. A week before WEMP's first adds none: it never airs.
"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ndlib  # noqa: E402  (WEMP's first week)
import wemp_points as WP  # noqa: E402  (the recordings' own breaks, as checked)

SHOW = {'mitd': 'wade'}  # the catalog's show to the sample's, where they differ: Heather Wade's Midnight in the Desert
STINGS = {'limbaugh'}  # shows whose stings research/wemp/stings.py finds (the library survey's stings_<show> parts)
TALK_HOURS = 4.2  # hours of recordings, about, that one job listens through


def dumps(d):
    """The sample in its own layout: a show's recordings a line each."""
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    return ('{"note":' + j(d['note']) + ',\n"shows":{\n' + ',\n'.join(j(k) + ':[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in v) + ']'
                                                                     for k, v in d['shows'].items()) + '\n}}\n')


def plan(week, drafts, sample):
    have = {(r['i'], r['f']) for v in sample['shows'].values() for r in v}
    new = {}
    for n in ('weeknights', 'weekdays', 'weekends'):
        with open(os.path.join(drafts, n + '.json'), encoding='utf-8') as f:
            d = json.load(f)
        for s in d['weeks'].get(week, []):
            for p in s.get('p', []):
                f_, secs = p['e'].split('|')[:2]
                if (p['i'], f_) in have:
                    continue
                have.add((p['i'], f_))
                show = SHOW.get(s['sh'], s['sh'])
                row = {'i': p['i'], 'f': f_, 'd': int(float(secs)), 'dt': s.get('dt', '')}
                if not new.get(show):
                    row['why'] = f'the weekly measuring run: the week of {week}'
                new.setdefault(show, []).append(row)
    for show, rows in new.items():
        sample['shows'].setdefault(show, []).extend(rows)
    return new


def week_slots(week, drafts):
    """The week's slots, from its three drafts."""
    out = []
    for n in ('weeknights', 'weekdays', 'weekends'):
        with open(os.path.join(drafts, n + '.json'), encoding='utf-8') as f:
            out += json.load(f)['weeks'].get(week, [])
    return out


def levels_list(week, slots):
    """Every recording the week plays, once, as tools/loudness_survey.js measure reads a list."""
    files, seen = [], set()
    for s in slots:
        for p in s.get('p', []):
            f_, secs, title = (p['e'].split('|') + ['', ''])[:3]
            if (p['i'], f_) not in seen:
                seen.add((p['i'], f_))
                files.append({'pool': 'wemp', 'id': p['i'], 'f': f_, 'd': int(float(secs)), 't': title})
    return {'made': week, 'seed': 0, 'pools': {'wemp': {'files': len(files), 'items': len({x['id'] for x in files}), 'sampled': len(files)}}, 'files': files}


def talk(slots, sample):
    """The recordings a week's slots play that nobody has listened through yet, added to the sample in groups a job takes at
    once, each one show's, a day's recordings together. The new groups' numbers, from 1."""
    have = {(r['i'], r['f']) for g in sample['groups'] for r in g['files']}
    shows, first = {}, len(sample['groups']) + 1
    for s in sorted(slots, key=lambda s: s['a']):
        for p in s.get('p', []):
            f_, secs = p['e'].split('|')[:2]
            if (p['i'], f_) not in have:
                have.add((p['i'], f_))
                days = shows.setdefault(s['sh'], {})
                days.setdefault(s.get('dt', ''), []).append({'sh': s['sh'], 'dt': s.get('dt', ''), 'i': p['i'], 'f': f_, 'd': int(float(secs))})
    long = lambda rows: sum(r['d'] for r in rows) / 3600  # noqa: E731
    for sh, days in sorted(shows.items()):
        groups = []
        for rows in days.values():
            if groups and long(groups[-1] + rows) <= TALK_HOURS:
                groups[-1] += rows
            else:
                groups.append(rows)
        sample['groups'] += [{'name': f"{sh}, {', '.join(dict.fromkeys(r['dt'] for r in g))}", 'hours': round(long(g), 1), 'files': g} for g in groups]
    return list(range(first, len(sample['groups']) + 1))


def talk_dumps(d):
    """The sample of recordings to listen through, a recording a line."""
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    return ('{"note": ' + j(d['note']) + ',\n"groups": [' + ',\n'.join(
        f'{{"name": {j(g["name"])}, "hours": {g["hours"]}, "files": [\n' + ',\n'.join(j(r) for r in g['files']) + ']}' for g in d['groups']) + ']}\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--week', required=True, help='the Monday, YYYY-MM-DD')
    ap.add_argument('--drafts', required=True)
    ap.add_argument('--sample', default=os.path.join(ROOT, 'research', 'wemp', 'clocks_sample.json'))
    ap.add_argument('--output')
    ap.add_argument('--levels', help='write every recording the week plays here, for tools/loudness_survey.js measure')
    ap.add_argument('--days', action='store_true', help="add each show's days in the week to the output (leykis_days=D,D, ...)")
    ap.add_argument('--talk', help='add the recordings nobody has listened through to this sample, and their parts to the rest')
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        sample = json.load(f)
    new = plan(a.week, a.drafts, sample)
    with open(a.sample, 'w', encoding='utf-8') as f:
        f.write(dumps(sample))
    parts = ['clocks_' + s for s in sorted(new)] + ['stings_' + s for s in sorted(new) if s in STINGS]
    for s in sorted(new):
        print(f'{s}: {len(new[s])} new recordings')
    slots = week_slots(a.week, a.drafts)
    if a.talk and a.week >= ndlib.STARTS.get('wemp', a.week):
        with open(a.talk, encoding='utf-8') as f:
            heard = json.load(f)
        groups = talk(slots, heard)
        with open(a.talk, 'w', encoding='utf-8') as f:
            f.write(talk_dumps(heard))
        parts += [f'wemptalk_{n}' for n in groups]
        print(f'to listen through: {len(groups)} groups')
    lines = ['parts=' + json.dumps(parts)]
    if a.days:
        own = WP.load_breaks()
        unread = [s for s in slots if s.get('dt') and not all((p['i'], p['e'].split('|')[0]) in own for p in s['p'])]
        lines += [f'{sh}_days=' + ','.join(sorted({s['dt'] for s in unread if s['sh'] == sh})) for sh in sorted({s['sh'] for s in slots})]
    if a.levels:
        lv = levels_list(a.week, slots)
        with open(a.levels, 'w', encoding='utf-8') as f:
            json.dump(lv, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print(f"levels: {len(lv['files'])} recordings the week plays, {round(sum(x['d'] for x in lv['files']) / 3600)} hours")
    if a.output:
        with open(a.output, 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
