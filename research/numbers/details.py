#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""6925's library, step 1: every candidate recording's files, looked up on the Archive.

Runs on GitHub's servers (numbers-details.yml). Reads the survey (items.json.gz, sample.json) and writes
details.json.gz beside itself: for each candidate item, its metadata (trimmed) and its MP3s (name, title,
length, size, original or derived, private), by group:
  pirates   every item in the Pirate Radio Airchecks collection (the survey's pool)
  offshore  1960s British offshore stations (Radio Caroline, Radio London, Radio 390 and the rest): items
            naming one, from anywhere on the Archive, that give a year from 1964 to 1969
  numbers   the survey's numbers-station items, and more found by the stations' own names (HM01, UVB-76,
            the Lincolnshire Poacher, the Swedish Rhapsody and others)
  own       stations' own recordings found since, in none of those groups, each read by itself with --add
Curation (curate.py) works from this file alone, so it runs anywhere.

  python3 research/numbers/details.py                 read every candidate again (but for group own, which stays as it is)
  python3 research/numbers/details.py --add ITEM...   read these items alone, and put them in group own
"""
import concurrent.futures as cf, gzip, json, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from survey import get, scrape, text, secs_of  # noqa: E402

OFFSHORE = ['radio caroline', 'radio london', 'wonderful radio london', 'big l', 'radio 390', 'radio scotland', 'swinging radio england',
            'britain radio', 'radio 270', 'radio essex', 'radio sutch', 'radio invicta', 'king radio', 'radio 355', 'radio 227',
            'radio england', 'radio city', 'radio atlanta', 'radio victor', 'radio 199', 'offshore radio', 'pirate radio', 'perfumed garden']
OQ = ' OR '.join(f'"{s}"' for s in OFFSHORE)
Q_OFFSHORE = f'mediatype:audio AND (title:({OQ}) OR subject:({OQ}))'
SIXTIES = re.compile(r'\b(196[4-9])\b|\b\d{1,2}[-/.]\d{1,2}[-/.](6[4-9])\b|\b(6[4-9])[-/.]\d{1,2}[-/.]\d{1,2}\b|\b\'(6[4-9])\b')
NAMES = ['HM01', 'HM 01', 'UVB76', 'UVB 76', 'MDZhB', 'lincolnshire poacher', 'swedish rhapsody', 'cherry ripe', 'the pip', 'squeaky wheel',
         'spy station', 'spy numbers', 'cuban numbers', 'estacion de numeros', 'estación de números', 'number stations', 'atencion numbers']
NQ = ' OR '.join(f'"{s}"' for s in NAMES)
Q_NUMBERS = f'mediatype:audio AND (title:({NQ}) OR subject:({NQ}))'
KEEP = ['title', 'creator', 'date', 'year', 'subject', 'description', 'licenseurl', 'uploader', 'collection', 'addeddate', 'access-restricted-item', 'publisher', 'notes', 'source']


def item(ident):
    for k in range(4):
        try:
            md = get('https://archive.org/metadata/' + urllib.parse.quote(ident))
            break
        except Exception as e:
            if k == 3: return {'identifier': ident, 'error': str(e)[:160]}
            time.sleep(4 * (k + 1))
    m = md.get('metadata', {})
    keep = {k: (text(m[k])[:800] if k in ('description', 'notes') else m[k]) for k in KEEP if k in m}
    mp3 = [{'name': f['name'], 'title': f.get('title') or '', 'secs': round(secs_of(f.get('length')), 1), 'size': int(f.get('size') or 0),
            'source': f.get('source'), 'format': f.get('format'), **({'private': True} if f.get('private') else {})}
           for f in md.get('files', []) if (f.get('format') or '').upper().endswith('MP3') or f.get('name', '').lower().endswith('.mp3')]
    return {'identifier': ident, 'metadata': keep, 'mp3': mp3, **({'dark': True} if md.get('is_dark') else {})}


def add(idents):
    """Reads a few items by themselves into details.json.gz, the rest of it as it was."""
    path = os.path.join(HERE, 'details.json.gz')
    d = json.load(gzip.open(path, 'rt', encoding='utf-8'))
    for i in idents:
        r = item(i)
        if 'error' in r or not r['mp3']:
            sys.exit(f"details.py: nothing read of {i}: {r.get('error') or 'it has no MP3s'}")
        d['items'][i] = r
        print(i, len(r['mp3']), 'MP3s')
    d['groups']['own'] = sorted({*d['groups'].get('own', []), *idents})
    write(path, d)


def write(path, d):
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        json.dump(d, f, separators=(',', ':'), ensure_ascii=False)


def main():
    t0 = time.time()
    survey = json.load(gzip.open(os.path.join(HERE, 'items.json.gz'), 'rt', encoding='utf-8'))
    path = os.path.join(HERE, 'sample.json')  # what the survey read whole, if it has just run: out of the tree since (audit P9)
    known = {s['identifier']: s for s in json.load(open(path))['sample'] if 'error' not in s} if os.path.exists(path) else {}
    groups = {'pirates': [it['identifier'] for it in survey['pools']['pirates']]}

    off = scrape(Q_OFFSHORE)
    hit = [it for it in off if SIXTIES.search(' '.join([text(it.get('title')), text(it.get('date')), str(it.get('year') or ''), text(it.get('description'))[:600]]))]
    groups['offshore'] = sorted({it['identifier'] for it in hit} - set(groups['pirates']))
    print(f'offshore: {len(off)} items name a station, {len(hit)} give a 1960s year, {len(groups["offshore"])} outside the pirate collection', flush=True)

    more = scrape(Q_NUMBERS)
    nums = {it['identifier'] for it in survey['pools']['numbers']} | {it['identifier'] for it in more}
    groups['numbers'] = sorted(nums)
    print(f'numbers: {len(survey["pools"]["numbers"])} from the survey, {len(more)} by the stations\' names, {len(nums)} in all', flush=True)

    want = sorted({i for g in groups.values() for i in g})
    out = {}
    todo = [i for i in want if i not in known]
    for i in want:
        if i in known:  # the survey's full read: trim it as item() does
            s = known[i]
            m = s['metadata']
            out[i] = {'identifier': i, 'metadata': {k: (text(m[k])[:800] if k in ('description', 'notes') else m[k]) for k in KEEP if k in m},
                      'mp3': [{k: v for k, v in f.items() if k != 'private' or v} for f in s['mp3']]}
    print(f'{len(want)} items, {len(out)} read by the survey, {len(todo)} to read', flush=True)
    with cf.ThreadPoolExecutor(6) as ex:
        for n, r in enumerate(ex.map(item, todo)):
            out[r['identifier']] = r
            if n % 200 == 0: print(f'  {n}/{len(todo)} {time.time() - t0:.0f} s', flush=True)
    errs = [i for i, r in out.items() if 'error' in r]
    if errs:  # one more pass, slowly
        for i in errs: out[i] = item(i); time.sleep(1)
    path = os.path.join(HERE, 'details.json.gz')
    if os.path.exists(path):  # the items read by themselves (--add) stay
        before = json.load(gzip.open(path, 'rt', encoding='utf-8'))
        groups['own'] = before['groups'].get('own', [])
        out = {**{i: before['items'][i] for i in groups['own']}, **out}
    write(path, {'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'queries': {'offshore': Q_OFFSHORE, 'numbers': Q_NUMBERS}, 'groups': groups, 'items': out})
    print(f'done: {len(out)} items, {sum(1 for r in out.values() if "error" in r)} unread, {time.time() - t0:.0f} s')


if __name__ == '__main__':
    add(sys.argv[2:]) if sys.argv[1:2] == ['--add'] else main()
