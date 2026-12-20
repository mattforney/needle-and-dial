#!/usr/bin/env python3
"""The weekly measuring run's plan (Matt's go-ahead of 18 Dec 2026): which of a coming week's WEMP recordings the clocks
survey (research/wemp/clocks.py) hasn't measured yet, added to its sample so the survey measures them before the week
is scheduled.

  python3 research/wemp/week_plan.py --week 2027-01-04 --drafts DIR [--sample research/wemp/clocks_sample.json] [--output F]

reads the week's three drafts in DIR (weeknights.json, weekdays.json, weekends.json, from own-clocks' tools/wemp_draft.py,
wemp_weekdays.py and wemp_weekends.py), adds each recording they play that the sample lacks to its show's list, writes
the sample back, and prints (or appends to F, as GitHub's step output) the survey parts with something new to measure.
A show's part measures all its recordings again, the old with the new, so its recurring stretches are found across
every week.
"""
import argparse, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOW = {'mitd': 'wade'}  # the catalog's show to the sample's, where they differ: Heather Wade's Midnight in the Desert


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--week', required=True, help='the Monday, YYYY-MM-DD')
    ap.add_argument('--drafts', required=True)
    ap.add_argument('--sample', default=os.path.join(ROOT, 'research', 'wemp', 'clocks_sample.json'))
    ap.add_argument('--output')
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        sample = json.load(f)
    new = plan(a.week, a.drafts, sample)
    with open(a.sample, 'w', encoding='utf-8') as f:
        f.write(dumps(sample))
    parts = ['clocks_' + s for s in sorted(new)]
    for s in sorted(new):
        print(f'{s}: {len(new[s])} new recordings')
    line = 'parts=' + json.dumps(parts)
    if a.output:
        with open(a.output, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    print(line)


if __name__ == '__main__':
    main()
