#!/usr/bin/env python3
"""Numbers & Pirates survey: what the Internet Archive holds for a shortwave station of numbers stations and pirate
radio (the original survey's "Numbers & Pirates", SW 6.925 MHz), for planning it.

Runs on GitHub's servers (numbers-survey.yml), since the Archive isn't reachable from where the station is planned.
Writes beside itself:
  items.json.gz   the search-engine fields of every item found, by pool:
                    numbers   numbers-station recordings (the original survey's query: "numbers station", The Conet
                              Project, UVB-76 / The Buzzer)
                    pirates   the Pirate Radio Airchecks collection (pirateradioairchecks)
  sample.json     full metadata and MP3s (names, lengths, titles) of every numbers item, and of a sample of pirate
                  airchecks: 120 at random (seeded) and the 80 most played
  survey.md       the summary: counts, years, licences, collections, uploaders, the stations named in the pirate
                  titles and the frequencies in them, file lengths, and The Conet Project's tracks
"""
import gzip, json, os, random, re, statistics, sys, time, urllib.parse, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from scrub import scrub  # noqa: E402
UA = 'needle-and-dial Numbers & Pirates survey (https://github.com/mattforney/needle-and-dial)'
TERMS = '"numbers station" OR "numbers stations" OR "number station" OR "conet project" OR "UVB-76" OR "the buzzer"'
Q = {'numbers': f'mediatype:audio AND (subject:({TERMS}) OR title:({TERMS}) OR description:({TERMS}))',
     'pirates': 'mediatype:audio AND collection:pirateradioairchecks'}
FIELDS = 'identifier,title,creator,date,year,subject,description,downloads,item_size,collection,licenseurl,addeddate,uploader,publisher'


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as r:
                return scrub(json.load(r))  # no e-mail address saved (research/scrub.py, audit S2)
        except Exception:
            if k == tries - 1: raise
            time.sleep(3 * (k + 1))


def scrape(q):
    out, cursor = [], None
    while True:
        u = 'https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode({'q': q, 'fields': FIELDS, 'count': 10000, **({'cursor': cursor} if cursor else {})})
        d = get(u)
        out += d.get('items', [])
        cursor = d.get('cursor')
        if not cursor: return out


def text(v):
    v = ' '.join(map(str, v)) if isinstance(v, list) else str(v or '')
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', v)).strip()


def secs_of(v):
    try: return float(v or 0)
    except ValueError:
        m = re.match(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', v or '')
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0


def full(ident):
    md = get('https://archive.org/metadata/' + urllib.parse.quote(ident))
    files = md.get('files', [])
    mp3 = [{'name': f['name'], 'title': f.get('title') or '', 'secs': round(secs_of(f.get('length')), 1), 'size': int(f.get('size') or 0), 'source': f.get('source'), 'private': bool(f.get('private'))}
           for f in files if (f.get('format') or '').upper().endswith('MP3') or f.get('name', '').lower().endswith('.mp3')]
    m = {k: (text(v)[:1500] if k == 'description' else v) for k, v in md.get('metadata', {}).items()}
    return {'identifier': ident, 'metadata': m, 'mp3': mp3, 'restricted': bool(m.get('access-restricted-item')), 'is_dark': md.get('is_dark', False)}


def lst(v):
    return v if isinstance(v, list) else [v] if v else []


STATION = re.compile(r'^(.*?)(?:\s*[-–:,|(]\s*|\s+)(?:\d{3,5}(?:\.\d+)?\s*k?hz|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|aircheck)', re.I)
FREQ = re.compile(r'(\d{4,5}(?:\.\d+)?)\s*k?hz|(\d{1,2}\.\d{2,3})\s*mhz', re.I)


def main():
    t0 = time.time()
    pools = {k: scrape(q) for k, q in Q.items()}
    for xs in pools.values():
        for it in xs: it['description'] = text(it.get('description'))[:1000]
    with gzip.open(os.path.join(HERE, 'items.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'queries': Q, 'pools': pools}, f, separators=(',', ':'))
    print({k: len(v) for k, v in pools.items()}, flush=True)

    rnd = random.Random(6925)
    pick = {it['identifier'] for it in pools['numbers']}
    pir = pools['pirates']
    pick |= {it['identifier'] for it in rnd.sample(pir, min(120, len(pir)))}
    pick |= {it['identifier'] for it in sorted(pir, key=lambda x: -(x.get('downloads') or 0))[:80]}
    sample = []
    for n, ident in enumerate(sorted(pick)):
        try: sample.append(full(ident))
        except Exception as e: sample.append({'identifier': ident, 'error': str(e)[:160]})
        if n % 50 == 0: print(f'metadata {n}/{len(pick)} {time.time() - t0:.0f} s', flush=True)
        time.sleep(0.15)
    json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'sample': sample}, open(os.path.join(HERE, 'sample.json'), 'w'), indent=1)
    by = {s['identifier']: s for s in sample}

    L = []
    w = L.append
    w('# Numbers & Pirates survey\n')
    for k, xs in pools.items():
        w(f'## {k}: {len(xs)} items\n')
        w(f'Query `{Q[k]}`\n')
        yc = Counter(str(it.get('year') or str(it.get('date') or '')[:4] or '?') for it in xs)
        w('Years: ' + ' · '.join(f'{y} {n}' for y, n in sorted(yc.items())) + '\n')
        w('Licences: ' + ' · '.join(f'{l or "(none)"} {n}' for l, n in Counter(str(it.get('licenseurl') or '') for it in xs).most_common(12)) + '\n')
        w('Collections: ' + ' · '.join(f'{c} {n}' for c, n in Counter(c for it in xs for c in lst(it.get('collection'))).most_common(15)) + '\n')
        w('Uploaders: ' + ' · '.join(f'{c} {n}' for c, n in Counter(str(it.get('uploader') or '') for it in xs).most_common(12)) + '\n')
        w('Creators: ' + ' · '.join(f'{c} {n}' for c, n in Counter(c for it in xs for c in lst(it.get('creator'))).most_common(30)) + '\n')
        w('Subjects: ' + ' · '.join(f'{c} {n}' for c, n in Counter(str(c).lower() for it in xs for c in lst(it.get('subject'))).most_common(40)) + '\n')
        ok = [by[it['identifier']] for it in xs if it['identifier'] in by and 'error' not in by[it['identifier']]]
        secs = [f['secs'] for s in ok for f in s['mp3'] if f['secs'] and f['source'] == 'original'] or [f['secs'] for s in ok for f in s['mp3'] if f['secs']]
        if ok:
            w(f'Sampled {len(ok)}: with MP3s {sum(1 for s in ok if s["mp3"])}, restricted {sum(1 for s in ok if s["restricted"])}, private files {sum(1 for s in ok if any(f["private"] for f in s["mp3"]))}')
            w(f'MP3s per item: {Counter(len([f for f in s["mp3"] if f["source"] == "original"]) for s in ok).most_common(6)}')
            if secs: w(f'MP3 lengths: median {statistics.median(secs):.0f} s, 10th to 90th percentile {sorted(secs)[len(secs) // 10]:.0f} to {sorted(secs)[len(secs) * 9 // 10]:.0f} s; {sum(secs) / 3600:.0f} h in the sample\n')
        w('Most played:')
        for it in sorted(xs, key=lambda x: -(x.get('downloads') or 0))[:25]:
            s = by.get(it['identifier'], {})
            h = sum(f['secs'] for f in s.get('mp3', []) if f['source'] == 'original') / 3600 if s.get('mp3') else 0
            w(f"- {it['identifier']} | {text(it.get('title'))[:70]} | {it.get('date', '')[:10]} | {it.get('downloads')} dl | {it.get('licenseurl') or 'no licence'}" + (f' | {h:.1f} h' if h else ''))
        w('')
    pt = [text(it.get('title')) for it in pir]
    st = Counter(m.group(1).strip(' -_') for t in pt for m in [STATION.match(t)] if m and m.group(1).strip())
    w('## Pirate stations named in the titles (top 60)\n')
    w(' · '.join(f'{s} {n}' for s, n in st.most_common(60)) + '\n')
    fq = Counter((m.group(1) or str(round(float(m.group(2)) * 1000))) for t in pt for m in FREQ.finditer(t))
    w('## Frequencies in the pirate titles (kHz, top 30)\n')
    w(' · '.join(f'{f} {n}' for f, n in fq.most_common(30)) + '\n')
    w('## The Conet Project\n')
    for s in sample:
        if 'conet' in str(s.get('metadata', {}).get('title', '')).lower() or s['identifier'] == 'ird059':
            md = s.get('metadata', {})
            w(f"### {s['identifier']}: {md.get('title')} ({md.get('licenseurl') or 'no licence'}; uploader {md.get('uploader')}; {len(s['mp3'])} MP3s)")
            w(f"Description: {str(md.get('description', ''))[:600]}\n")
            for f in [f for f in s['mp3'] if f['source'] == 'original'][:200]: w(f"- {f['name']} | {f['title']} | {f['secs']:.0f} s")
            w('')
    w(f'\n{time.time() - t0:.0f} s')
    open(os.path.join(HERE, 'survey.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L[:80]))


if __name__ == '__main__':
    main()
