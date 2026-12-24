#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The Jukebox's record details: who performs on each side (apart from its composers and lyricists, which the
Archive's copies list together), its issue number, and the Archive file the station plays, with its length.

Runs on GitHub's servers (jukebox-details.yml), which can reach both sources:

  python3 research/jukebox/details.py loc                 the Library of Congress's National Jukebox collection,
                                                          many items a request: its search results carry each
                                                          side's primary performer (contributor_primary) and every
                                                          contributor's role. Writes loc.json.gz.
  python3 research/jukebox/details.py archive --shard i/n  each Archive item's MP3 and its length, for the items
                                                          in items.json.gz. Writes archive-<i>.json.
  python3 research/jukebox/details.py merge               joins them into details.json.gz, one row a side.

The Library's item API (loc.gov/item/jukebox-N/?fo=json) has the same fields but rate-limits a GitHub runner
after one request (Cloudflare 1015, 1 Dec 2026); its search results came through, so they're paged politely.
"""
import glob, gzip, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'needle-and-dial Jukebox details (https://github.com/mattforney/needle-and-dial)'
LOC = 'https://www.loc.gov/collections/national-jukebox/'


def fetch(url, tries=6, wait=120):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or k == tries - 1: raise
            print(f'  HTTP {e.code}, waiting {wait * (k + 1)} s', flush=True)
            time.sleep(wait * (k + 1))
        except Exception as e:
            if k == tries - 1: raise
            print(f'  {str(e)[:80]}, waiting 20 s', flush=True)
            time.sleep(20)


def loc():
    """Every item in the Library's collection: id, title, date, primary performers, contributors with roles,
    genre, language and the description (which names the issue: "Victor 18615. Matrix/Take: B-23205/1.").
    The search pages no further than about 8,000 results (page 9 of 1,000 is a 404, 1 Dec 2026), so it asks a
    year at a time, none of which holds more than about 1,700."""
    out, t0, total = {}, time.time(), None
    for year in list(range(1900, 1926)) + [None]:  # None: the whole collection once more, for anything undated
        page = 1
        while True:
            q = {'fo': 'json', 'c': 1000, 'sp': page, 'at': 'results,pagination'}
            if year: q['dates'] = f'{year}/{year}'
            try:
                d = fetch(LOC + '?' + urllib.parse.urlencode(q))
            except urllib.error.HTTPError as e:
                if e.code == 404: break  # past the last page the search will give
                raise
            new = 0
            for r in d.get('results', []):
                m = re.search(r'jukebox-(\d+)', r.get('id') or r.get('url') or '')
                if not m or 'jukebox-' + m.group(1) in out: continue
                it = r.get('item') or {}
                out['jukebox-' + m.group(1)] = {
                    'title': r.get('title'), 'date': r.get('date'),
                    'primary': r.get('contributor_primary') or [],
                    'contributors': it.get('contributors') or [],
                    'genre': r.get('subject_genre') or [], 'language': r.get('language') or [],
                    'description': r.get('description') or [],
                }
                new += 1
            pg = d.get('pagination') or {}
            if year is None: total = pg.get('of')
            print(f'{year or "all"} page {page}: {new} new, {len(out)} in all, {time.time() - t0:.0f} s', flush=True)
            save(out, total)  # what it has so far, should the run stop
            time.sleep(12)
            if not pg.get('next') or (year is None and page >= 8): break  # the undated pass stops at the search's limit
            page += 1
    save(out, total)
    print('done:', len(out), 'items of', total, ';', sum(1 for x in out.values() if x['primary']), 'with a primary performer')


def save(out, total):
    with gzip.open(os.path.join(HERE, 'loc.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'total': total, 'items': out}, f, separators=(',', ':'))


def secs_of(v):
    try: return float(v or 0)
    except ValueError:
        m = re.match(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', v or '')
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0


def archive(shard):
    i, n = map(int, shard.split('/'))
    items = json.load(gzip.open(os.path.join(HERE, 'items.json.gz'), 'rt'))['items']
    ids = sorted(x['identifier'] for x in items if x['identifier'].startswith('loc-jukebox-'))[i::n]
    out, t0 = {}, time.time()
    for k, ident in enumerate(ids):
        try:
            md = fetch('https://archive.org/metadata/' + urllib.parse.quote(ident), tries=4, wait=30)
            fs = [f for f in md.get('files', []) if (f.get('format') or '').upper().endswith('MP3') or f.get('name', '').lower().endswith('.mp3')]
            fs.sort(key=lambda f: (f.get('format') != 'VBR MP3', f.get('name')))
            m = md.get('metadata', {})
            out[ident] = {'f': fs[0]['name'] if fs else None, 'secs': round(secs_of(fs[0].get('length')), 1) if fs else 0,
                          'bytes': int(fs[0].get('size') or 0) if fs else 0, 'loc': m.get('external-identifier'),
                          'matrix': m.get('matrix'), 'dark': md.get('is_dark', False)}
        except Exception as e:
            out[ident] = {'error': str(e)[:120]}
        if k % 250 == 0: print(f'{k}/{len(ids)} {time.time() - t0:.0f} s', flush=True)
        time.sleep(0.1)
    json.dump(out, open(os.path.join(HERE, f'archive-{i}.json'), 'w'), separators=(',', ':'))
    print('done:', len(out), 'items,', sum(1 for x in out.values() if 'error' in x), 'errors')


def merge():
    lp = os.path.join(HERE, 'loc.json.gz')
    loc_items = json.load(gzip.open(lp, 'rt'))['items'] if os.path.exists(lp) else {}
    arc = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'archive-*.json'))): arc.update(json.load(open(p)))
    rows = {}
    for ident, a in arc.items():
        m = re.match(r'loc-jukebox-(\d+)', ident)
        L = loc_items.get('jukebox-' + m.group(1)) if m else None
        rows[ident] = dict(a, **({'primary': L['primary'], 'contributors': L['contributors'], 'issue': next((d for d in L['description'] if re.search(r'Matrix/Take', d)), ''),
                                  'genre': L['genre'], 'loc_title': L['title']} if L else {}))
    with gzip.open(os.path.join(HERE, 'details.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'rows': rows}, f, separators=(',', ':'))
    ok = [r for r in rows.values() if 'error' not in r]
    print(f'{len(rows)} sides: {len(ok)} read; {sum(1 for r in ok if r.get("f"))} with an MP3; {sum(1 for r in ok if r.get("primary"))} with a primary performer; '
          f'{sum(1 for r in ok if r.get("issue"))} with an issue line; {sum(1 for r in rows.values() if "error" in r)} errors')
    for p in glob.glob(os.path.join(HERE, 'archive-*.json')): os.remove(p)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'loc': loc()
    elif cmd == 'archive': archive(sys.argv[sys.argv.index('--shard') + 1])
    elif cmd == 'merge': merge()
    else: sys.exit(__doc__)
