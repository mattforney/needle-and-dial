#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The weekly measuring run's plan (Matt's go-ahead of 18 Dec 2026): which of a coming week's WEMP recordings the clocks
survey (research/wemp/clocks.py) hasn't measured yet, added to its sample so the survey measures them before the week
is scheduled.

  python3 research/wemp/week_plan.py --week 2027-01-04 --drafts DIR [--sample research/wemp/clocks_sample.json] [--output F]
                                     [--levels LIST] [--days F]

reads the week's three drafts in DIR (weeknights.json, weekdays.json, weekends.json: tools/wemp_week.py --check --drafts
DIR, the week drafted from the weeks before it in catalog/wemp.json), adds each recording they play that the sample
lacks to its show's list, writes the sample back, and prints (or appends to F, as GitHub's step output) the survey parts
with something new to measure: a show's clocks part, and for Limbaugh his stings' too (research/wemp/stings.py measures
the sample's files of his). A show's part measures all its recordings again, the old with the new, so its recurring
stretches are found across every week. --levels LIST writes every recording the week plays as a list for
tools/loudness_survey.js measure, so each is measured for its level before the week is scheduled (the Archive check
measures only next week's, and WEMP's recordings run for hours); --days adds to F the days each show plays the week
(leykis_days=D,D and so on), for the finders' clips.
"""
import argparse, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOW = {'mitd': 'wade'}  # the catalog's show to the sample's, where they differ: Heather Wade's Midnight in the Desert
STINGS = {'limbaugh'}  # shows whose stings research/wemp/stings.py finds (the library survey's stings_<show> parts)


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--week', required=True, help='the Monday, YYYY-MM-DD')
    ap.add_argument('--drafts', required=True)
    ap.add_argument('--sample', default=os.path.join(ROOT, 'research', 'wemp', 'clocks_sample.json'))
    ap.add_argument('--output')
    ap.add_argument('--levels', help='write every recording the week plays here, for tools/loudness_survey.js measure')
    ap.add_argument('--days', action='store_true', help="add each show's days in the week to the output (leykis_days=D,D, ...)")
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        sample = json.load(f)
    new = plan(a.week, a.drafts, sample)
    with open(a.sample, 'w', encoding='utf-8') as f:
        f.write(dumps(sample))
    parts = ['clocks_' + s for s in sorted(new)] + ['stings_' + s for s in sorted(new) if s in STINGS]
    for s in sorted(new):
        print(f'{s}: {len(new[s])} new recordings')
    lines = ['parts=' + json.dumps(parts)]
    slots = week_slots(a.week, a.drafts)
    if a.days:
        shows = sorted({s['sh'] for s in slots})
        lines += [f"{sh}_days=" + ','.join(sorted({s['dt'] for s in slots if s['sh'] == sh and s.get('dt')})) for sh in shows]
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
