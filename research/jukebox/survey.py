#!/usr/bin/env python3
"""National Jukebox survey: what the Library of Congress's National Jukebox recordings on the Internet Archive
hold, and how they're described, for planning the station.

Runs on GitHub's servers (the push workflow jukebox-survey.yml), since the Archive isn't reachable from where the
station is planned. Writes beside itself:
  items.json.gz   every item tagged National Jukebox: its search-engine fields (title, performer, date, subjects,
                  description, downloads, collections)
  sample.json     a sample's full metadata and playable files (about 25 items a year and the 60 most played):
                  every metadata field the item has, and its MP3s with their lengths
  survey.md       the summary
"""
import gzip, json, os, random, re, statistics, sys, time, urllib.parse, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from scrub import scrub  # noqa: E402
UA = 'needle-and-dial National Jukebox survey (https://github.com/mattforney/needle-and-dial)'
Q = 'mediatype:audio AND subject:"National Jukebox"'
FIELDS = 'identifier,title,creator,date,year,subject,description,downloads,item_size,collection,publisher,language,addeddate,uploader'


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as r:
                return scrub(json.load(r))  # no e-mail address saved (research/scrub.py, audit S2)
        except Exception:
            if k == tries - 1: raise
            time.sleep(3 * (k + 1))


def scrape(q, fields):
    out, cursor = [], None
    while True:
        u = 'https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode({'q': q, 'fields': fields, 'count': 10000, **({'cursor': cursor} if cursor else {})})
        d = get(u)
        out += d.get('items', [])
        cursor = d.get('cursor')
        print('scraped', len(out), 'of', d.get('total'), flush=True)
        if not cursor: return out


def text(v):
    v = ' '.join(v) if isinstance(v, list) else str(v or '')
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', v)).strip()


def secs_of(v):
    try: return float(v or 0)
    except ValueError:
        m = re.match(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', v or '')
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0


def full(ident):
    """Every metadata field of an item, and its files: the MP3s (with lengths) and the originals' formats."""
    md = get('https://archive.org/metadata/' + urllib.parse.quote(ident))
    files = md.get('files', [])
    mp3 = [{'name': f['name'], 'format': f.get('format'), 'secs': round(secs_of(f.get('length')), 1), 'size': int(f.get('size') or 0), 'source': f.get('source')}
           for f in files if (f.get('format') or '').upper().endswith('MP3') or f.get('name', '').lower().endswith('.mp3')]
    orig = sorted({f.get('format') or '' for f in files if f.get('source') == 'original'})
    m = {k: (text(v)[:1500] if k == 'description' else v) for k, v in md.get('metadata', {}).items()}
    return {'identifier': ident, 'metadata': m, 'mp3': mp3, 'originals': orig, 'is_dark': md.get('is_dark', False)}


def main():
    t0 = time.time()
    items = scrape(Q, FIELDS)
    for it in items:
        it['description'] = text(it.get('description'))[:1500]
    with gzip.open(os.path.join(HERE, 'items.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'query': Q, 'items': items}, f, separators=(',', ':'))

    # the sample: about 25 a year (seeded), and the 60 most played
    rnd = random.Random(1170)
    by_year = {}
    for it in items:
        y = str(it.get('year') or (str(it.get('date') or '')[:4]) or '?')
        by_year.setdefault(y, []).append(it)
    pick = {}
    for _year, xs in sorted(by_year.items()):
        for it in rnd.sample(xs, min(25, len(xs))): pick[it['identifier']] = it
    for it in sorted(items, key=lambda x: -(x.get('downloads') or 0))[:60]: pick[it['identifier']] = it
    sample = []
    for n, ident in enumerate(sorted(pick)):
        try: sample.append(full(ident))
        except Exception as e: sample.append({'identifier': ident, 'error': str(e)[:160]})
        if n % 100 == 0: print(f'metadata {n}/{len(pick)} {time.time() - t0:.0f} s', flush=True)
        time.sleep(0.15)
    json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'sample': sample}, open(os.path.join(HERE, 'sample.json'), 'w'), indent=1)

    # Summary
    L = []
    w = L.append
    w('# National Jukebox survey\n')
    w(f'Query `{Q}`, {time.strftime("%d %b %Y", time.gmtime())}: {len(items)} items.\n')
    pre = Counter(re.sub(r'-\d+.*$', '', it['identifier']) if re.match(r'loc-jukebox-\d', it['identifier']) else 'other' for it in items)
    w('Identifiers: ' + ', '.join(f'{k} {v}' for k, v in pre.most_common(5)) + '\n')
    w('## Years\n')
    yc = Counter(str(it.get('year') or str(it.get('date') or '')[:4] or '?') for it in items)
    w(' · '.join(f'{y}: {n}' for y, n in sorted(yc.items())) + '\n')
    w('## Collections\n')
    cc = Counter(c for it in items for c in (it.get('collection') if isinstance(it.get('collection'), list) else [it.get('collection')]) if c)
    w(' · '.join(f'{c} {n}' for c, n in cc.most_common(15)) + '\n')
    w('## Subjects (top 60)\n')
    sc = Counter(s for it in items for s in (it.get('subject') if isinstance(it.get('subject'), list) else [it.get('subject')]) if s)
    w(' · '.join(f'{s} ({n})' for s, n in sc.most_common(60)) + '\n')
    w('## Performers (top 60)\n')
    pc = Counter(c for it in items for c in (it.get('creator') if isinstance(it.get('creator'), list) else [it.get('creator')]) if c)
    w(' · '.join(f'{s} ({n})' for s, n in pc.most_common(60)) + '\n')
    w('## Publishers\n')
    bc = Counter(str(it.get('publisher') or '') for it in items)
    w(' · '.join(f'{s or "(none)"} ({n})' for s, n in bc.most_common(15)) + '\n')
    w('## Words in the descriptions\n')
    for pat in ['unissued', '(?<!un)issued', 'matrix', 'take', 'Victor', 'Columbia', 'OKeh', 'Zonophone', 'Edison', 'Berliner', 'recorded', 'Camden', 'New York', 'Red Seal']:
        w(f'- {pat}: {sum(1 for it in items if re.search(pat, it["description"], re.I))}')
    w('')
    dl = sorted((it.get('downloads') or 0) for it in items)
    w(f'Downloads: median {statistics.median(dl) if dl else 0}, top 1% from {dl[int(len(dl) * 0.99)] if dl else 0}\n')
    w('## Sample\n')
    ok = [s for s in sample if 'error' not in s]
    secs = [f['secs'] for s in ok for f in s['mp3'] if f['secs'] and f.get('format') in ('VBR MP3', 'MP3')]
    w(f'{len(ok)} of {len(sample)} items read; {sum(1 for s in ok if s["mp3"])} with MP3s; MP3s per item: {Counter(len(s["mp3"]) for s in ok).most_common(5)}')
    if secs: w(f'MP3 lengths: median {statistics.median(secs):.0f} s, 10th to 90th percentile {sorted(secs)[len(secs) // 10]:.0f} to {sorted(secs)[len(secs) * 9 // 10]:.0f} s')
    w('Originals: ' + ', '.join(f'{k} {v}' for k, v in Counter(o for s in ok for o in s['originals']).most_common(8)))
    w('Metadata fields: ' + ', '.join(f'{k} {v}' for k, v in Counter(k for s in ok for k in s['metadata']).most_common(60)))
    w(f'\n{time.time() - t0:.0f} s')
    open(os.path.join(HERE, 'survey.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
