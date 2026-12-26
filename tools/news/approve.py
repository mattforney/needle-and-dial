#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Puts a week's news on the air once Matt has read it (his call of 19 Dec 2026): lists each day's recorded pieces in
catalog/news.json, which the weekend job's snapshot of the week takes in (tools/ndlib.py news_week), and the build
fetches the files it names from the news-audio branch (tools/news/store.py).

A day goes in only whole and as its copy stands: every piece recorded from the copy now in news/ (its hash), none too
long for its slot. A day already listed is replaced.

  python3 tools/news/approve.py --days 2027-01-11..2027-01-17 [--store DIR] [--date YYYY-MM-DD]
"""
import argparse, datetime, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import newscopy  # noqa: E402
import store  # noqa: E402

CATALOG = os.path.join(newscopy.ROOT, 'catalog', 'news.json')
NOTE = ("Each day's news, by the Eastern date it airs: the date it's written as of (src), and its pieces (p), each "
        "'file|seconds|length': its recording on the news-audio branch, where its voice ends, and the time it takes in "
        "its break. Put here by tools/news/approve.py once Matt has read the day (docs/news.md).")


def problems_of(day, rec, copy):
    """Why a day's recording can't go on the air: a piece missing or too long, or recorded from other copy or none."""
    out = []
    if not rec:
        return ['not recorded']
    if rec['src'] != copy['src']:
        out.append(f"recorded as of {rec['src']}, the copy is as of {copy['src']}")
    for k in newscopy.pieces(copy):
        p = rec['pieces'].get(k)
        if not p:
            out.append(f'{k}: not recorded')
        elif p['copy'] != copy['p'][k]['hash']:
            out.append(f'{k}: recorded from other copy than news/{day}.md now holds: record it again')
        elif p.get('over'):
            out.append(f"{k}: {p['over']} s too long: cut it and record it again")
    out += [f'{k}: recorded, but news/{day}.md has no copy for it: record the day again' for k in rec['pieces'] if k not in copy['p']]
    return out


def entry(rec, date):
    """A day's entry: each piece's time as the takes around it now stand (they may have been approved since it was recorded)."""
    return {'src': rec['src'], 'p': {k: f"{p['file']}|{p['voice'][1]}|{newscopy.took(k, p['voice'][1])}" for k, p in rec['pieces'].items()}, 'approved': date}


def approve(days, manifest, date, catalog=CATALOG):
    """The days into catalog/news.json, or the reasons none went in."""
    bad = []
    for day in days:
        copy, cp = newscopy.read(day)
        bad += [f'{day}: {x}' for x in cp + problems_of(day, manifest['days'].get(day), copy)]
    if bad:
        return bad
    cur = json.load(open(catalog, encoding='utf-8')) if os.path.exists(catalog) else {}
    d = dict(cur.get('d', {}), **{day: entry(manifest['days'][day], date) for day in days})
    with open(catalog, 'w', encoding='utf-8') as f:
        json.dump({'note': NOTE, 'd': dict(sorted(d.items()))}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', required=True)
    ap.add_argument('--store', help='the news-audio branch, fetched (default: fetched now)')
    ap.add_argument('--date', default=datetime.date.today().isoformat(), help='the day Matt OK\'d it')
    a = ap.parse_args()
    days = newscopy.days_of(a.days)
    with tempfile.TemporaryDirectory() as t:
        where = a.store or t
        if not a.store:
            store.get_all(where)
        mp = os.path.join(where, 'manifest.json')
        manifest = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {'days': {}}
        bad = approve(days, manifest, a.date)
    if bad:
        sys.exit('\n'.join(['Nothing put on the air:'] + bad))
    print(f"catalog/news.json: {', '.join(days)} on the air, OK'd {a.date}")


if __name__ == '__main__':
    main()
