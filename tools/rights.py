#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Licences and credits for the cards (audit C3, 3 Dec 2026).

Every Archive item the page can play (its weeks, next week's, and the stations' catalogs) is looked up on the Internet
Archive for its licence (licenseurl) and its creator. catalog/rights.json keeps the items under a Creative Commons licence (CC0
aside): those licences ask whoever plays the work to credit its creator and to say which licence it is under, and the
page shows both on the item's card, with a link to the licence. Items under CC0 or a public-domain mark, and items
that state no licence, are counted in the file, not listed.

  python3 tools/rights.py          # needs the Archive (GitHub's servers): writes catalog/rights.json
  python3 tools/rights.py --check  # offline: rights.json is well formed, and lists only items the catalogs name

It runs in the weekly Archive check, so a card follows a licence changed on the Archive, and on any branch that
changes this file (rights.yml).
"""
import argparse, concurrent.futures as cf, datetime, json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'research'))
from scrub import EMAIL  # noqa: E402  (no e-mail address in the repository: audit S2)
import archive  # noqa: E402  (the Archive requests every script makes, audit M4)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from ndlib import head_catalog, in_effect, load_snapshots, now, week_index  # noqa: E402

OUT = os.path.join(ROOT, 'catalog', 'rights.json')
UA = 'needle-and-dial licences and credits (https://github.com/mattforney/needle-and-dial)'
AUDIO = re.compile(r'\.(mp3|flac|ogg|oga|wav|m4a|aiff?|shn)$', re.I)
NOT_STATIONS = {'measurements.json', 'levels.json', 'rights.json', 'jukebox.json', 'numbers.json'}  # the last two: their weeks


def _walker(ids):
    """Adds to ids every Archive item a catalog or snapshot names: by 'i' (Nocturne's interludes by 'fi'), and in the
    Jukebox's and the Gramophone's records (e, and the Gramophone's Sunday hour's, s), lines that start with the item,
    then the file."""
    def walk(x, key=None):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ('i', 'fi') and isinstance(v, str) and v:
                    ids.add(v)
                else:
                    walk(v, k)
        elif isinstance(x, list):
            for v in x:
                if isinstance(v, str) and key in ('e', 's'):
                    p = v.split('|')
                    if len(p) > 2 and AUDIO.search(p[1]) and not AUDIO.search(p[0]):
                        ids.add(p[0])
                else:
                    walk(v, key)
    return walk


def catalog_items():
    """Every Archive item the page can play: the weeks it carries (the snapshot in effect and any drafted after it),
    next week's as the snapshot tool would draft it, the holiday programs, and every other station's whole catalog.
    The Jukebox's and 6925's libraries are too big for a page, so their weeks stand for them."""
    ids = set()
    walk = _walker(ids)
    k = week_index(now())
    snaps = load_snapshots()
    cur = in_effect(snaps, k)
    for w, snap in snaps:
        if snap is cur or w > k:
            walk(snap)
    walk(head_catalog(left_off=False))  # the old-time radio stations' crates, each from its start: their catalogs below have them all
    for f in sorted(os.listdir(os.path.join(ROOT, 'catalog'))):
        if f.endswith('.json') and f not in NOT_STATIONS:
            walk(json.load(open(os.path.join(ROOT, 'catalog', f), encoding='utf-8')))
    return ids


def named_anywhere():
    """Every Archive item any catalog or snapshot names, the Jukebox's and 6925's whole libraries and past weeks too."""
    ids = set()
    walk = _walker(ids)
    for d in ('catalog', 'snapshots'):
        for f in sorted(os.listdir(os.path.join(ROOT, d))):
            if f.endswith('.json') and f not in ('measurements.json', 'levels.json', 'rights.json'):
                walk(json.load(open(os.path.join(ROOT, d, f), encoding='utf-8')))
    return ids


def licence(url):
    """(code, name, link) for a Creative Commons licence, or None for CC0, a public-domain mark or anything else.
    'http://creativecommons.org/licenses/by-nc-sa/3.0/us/' gives ('by-nc-sa/3.0/us', 'CC BY-NC-SA 3.0 US', ...)."""
    m = re.search(r'creativecommons\.org/licenses/([a-z+-]+)/(\d\.\d)(?:/([a-z]{2})\b)?', (url or '').lower())
    if not m:
        return None
    kind, ver, port = m.groups()
    word = {'sampling+': 'Sampling Plus', 'sampling': 'Sampling'}
    name = 'CC ' + '-'.join(word.get(p, p.upper()) for p in kind.split('-')) + ' ' + ver + (' ' + port.upper() if port else '')
    code = '/'.join(x for x in (kind, ver, port) if x)
    return code, name, f'https://creativecommons.org/licenses/{code}/'


def kind_of(url):
    u = (url or '').lower()
    if licence(u): return 'creative commons'
    if 'publicdomain/zero' in u: return 'cc0'
    if 'publicdomain/mark' in u: return 'public domain mark'
    if 'creativecommons.org/licenses/publicdomain' in u: return 'public domain dedication'  # Creative Commons' old one, before CC0
    return 'other licence' if u.strip() else 'no licence stated'


def credit(creator):
    """The creator as the Archive gives it, as one short line, with no e-mail address; '' if nothing is left."""
    v = ', '.join(map(str, creator)) if isinstance(creator, list) else str(creator or '')
    v = re.sub(r'<[^>]+>', ' ', v)
    v = re.sub(r'[(<\[]\s*[)>\]]', '', EMAIL.sub('', v))  # and the brackets an address leaves empty
    v = re.sub(r'\s+', ' ', v).strip(' ,;:-')
    return v[:77] + '…' if len(v) > 78 else v


def get(url, tries=5):
    return archive.get(url, UA, tries=tries, pause=4)


def lookup(ids):
    """identifier -> (licenseurl, creator), from each item's own metadata, six items at a time. (The Archive's search
    was tried first, 80 items a query: it answered for the first query and returned nothing for the rest.)"""
    out, t0 = {}, time.time()

    def read(i):
        try:
            return i, get('https://archive.org/metadata/' + urllib.parse.quote(i, safe='') + '/metadata', tries=4).get('result')
        except Exception as e:
            print(f'  {i}: {str(e)[:80]}', flush=True)
            return i, None

    with cf.ThreadPoolExecutor(6) as ex:
        for n, (i, m) in enumerate(ex.map(read, sorted(ids))):
            if isinstance(m, dict):
                out[i] = (m.get('licenseurl') or '', m.get('creator'))
            if n % 250 == 0:
                print(f'  {n}/{len(ids)} read, {time.time() - t0:.0f} s', flush=True)
    return out


def build(found, ids):
    lic, items, counts, other = {}, {}, {}, {}
    for i in sorted(ids):
        if i not in found:
            counts['not found'] = counts.get('not found', 0) + 1
            continue
        url, who = found[i]
        url = (url[0] if url else '') if isinstance(url, list) else url
        k = kind_of(url)
        counts[k] = counts.get(k, 0) + 1
        if k == 'other licence':
            other[url.strip()] = other.get(url.strip(), 0) + 1
        L = licence(url)
        if L:
            lic[L[0]] = [L[1], L[2]]
            c = credit(who)
            items[i] = [L[0], c] if c else [L[0]]
    counts['items'] = len(ids)
    return {
        'made': datetime.date.today().isoformat(),
        'note': 'Archive items under a Creative Commons licence (CC0 aside), with the licence and the credit their cards show '
                '(tools/rights.py). counts: every item the page can play, by what the Archive says of its licence; '
                'other licences: the licence links that are neither Creative Commons nor a public-domain mark, and how many items give each.',
        'counts': dict(sorted(counts.items())),
        'other licences': dict(sorted(other.items(), key=lambda kv: (-kv[1], kv[0]))),
        'licences': dict(sorted(lic.items())),
        'items': items,
    }


def check(path=OUT):
    """Offline: the file is well formed, every licence it uses is defined, and every item it lists is one a catalog or
    snapshot names (a week gone by leaves its items listed until the next lookup, which does no harm)."""
    d = json.load(open(path, encoding='utf-8'))
    names = named_anywhere()
    bad = [i for i in d['items'] if i not in names]
    undefined = sorted({v[0] for v in d['items'].values()} - set(d['licences']))
    addr = [i for i, v in d['items'].items() if len(v) > 1 and EMAIL.search(v[1])]
    for code, (name, link) in d['licences'].items():
        assert licence(link) and licence(link)[1] == name, (code, name, link)
    problems = ([f'{len(bad)} listed item(s) no catalog or snapshot names: {bad[:5]}'] if bad else []) + \
               ([f'licences used but not defined: {undefined}'] if undefined else []) + \
               ([f'an e-mail address in a credit: {addr[:3]}'] if addr else [])
    return d, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--check', action='store_true', help='check catalog/rights.json offline, and print its counts')
    a = ap.parse_args()
    if a.check:
        d, problems = check()
        print('rights.json:', d['made'], '|', ', '.join(f'{k} {v}' for k, v in d['counts'].items()), '|', len(d['items']), 'items with a licence to show')
        for p in problems: print('PROBLEM:', p)
        sys.exit(1 if problems else 0)
    ids = catalog_items()
    print(len(ids), 'Archive items the page can play', flush=True)
    found = lookup(ids)
    missing = len(ids) - len(found)
    if missing > 0.02 * len(ids):
        sys.exit(f'rights.py: the Archive answered for only {len(found)} of {len(ids)} items; catalog/rights.json left as it was')
    d = build(found, ids)
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write('\n')
    os.replace(tmp, OUT)
    print('catalog/rights.json:', ', '.join(f'{k} {v}' for k, v in d['counts'].items()))
    for code, (name, _) in d['licences'].items():
        n = sum(1 for v in d['items'].values() if v[0] == code)
        print(f'  {name}: {n} item{"s" if n != 1 else ""}')


if __name__ == '__main__':
    main()
