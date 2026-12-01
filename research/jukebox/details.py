#!/usr/bin/env python3
"""The Jukebox's record details from the Library of Congress: who performs on each side, apart from its
composers and lyricists, which the Archive's copies list together.

Runs on GitHub's servers (jukebox-details.yml). With --probe it only looks: a few items from the Library's JSON
API (loc.gov/item/jukebox-N/?fo=json) and the National Jukebox data package (data.labs.loc.gov/jukebox), printing
the fields that name people and their roles, to see which source to use.
"""
import json, re, sys, time, urllib.request

UA = 'needle-and-dial Jukebox details (https://github.com/mattforney/needle-and-dial)'


def fetch(url, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json, text/html;q=0.9'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.headers.get('content-type', ''), r.read()
        except urllib.error.HTTPError as e:
            if k == tries - 1: return e.code, '', e.read()[:500]
        except Exception as e:
            if k == tries - 1: return 0, '', str(e).encode()
        time.sleep(3 * (k + 1))


def people(o, path='', out=None):
    """Every field, anywhere in the JSON, whose name suggests people or roles, with its value."""
    out = [] if out is None else out
    if isinstance(o, dict):
        for k, v in o.items():
            p = f'{path}.{k}' if path else k
            if re.search(r'contrib|creator|perform|composer|role|name|artist|lyric|conduct', k, re.I) and not isinstance(v, (dict,)):
                out.append((p, json.dumps(v, ensure_ascii=False)[:400]))
            people(v, p, out)
    elif isinstance(o, list):
        for i, v in enumerate(o[:5]): people(v, f'{path}[{i}]', out)
    return out


def probe2():
    # The collection's search results, many items a request, if they carry the roles; and the data package's size
    u = 'https://www.loc.gov/collections/national-jukebox/?fo=json&c=5&at=results,pagination'
    st, ct, body = fetch(u)
    print(f'== {u}: HTTP {st} {ct} {len(body)} bytes')
    if st == 200 and 'json' in ct:
        d = json.loads(body)
        print('   pagination:', json.dumps(d.get('pagination', {}))[:300])
        r = (d.get('results') or [{}])[0]
        print('   result keys:', sorted(r))
        for p, v in people(r)[:30]: print('  ', p, '=', v)
    else:
        print('  ', body[:300])
    for u in ['https://data.labs.loc.gov/jukebox/metadata.csv', 'https://data.labs.loc.gov/jukebox/metadata.json']:
        req = urllib.request.Request(u, headers={'User-Agent': UA}, method='HEAD')
        try:
            with urllib.request.urlopen(req, timeout=60) as r: print(f'== {u}: HTTP {r.status}, {r.headers.get("content-length")} bytes')
        except Exception as e: print(f'== {u}: {e}')
    st, ct, body = fetch('https://data.labs.loc.gov/jukebox/sample-data/metadata.json')
    print(f'== sample-data/metadata.json: HTTP {st} {len(body)} bytes')
    if st == 200:
        d = json.loads(body)
        x = d[0] if isinstance(d, list) else d
        print('   first record:', json.dumps(x, ensure_ascii=False)[:1500])


def probe():
    for n in ['jukebox-24786', 'jukebox-29837', 'jukebox-1051']:  # Over There (Nora Bayes; Caruso), The Village Choir
        st, ct, body = fetch(f'https://www.loc.gov/item/{n}/?fo=json')
        print(f'== loc.gov {n}: HTTP {st} {ct} {len(body)} bytes')
        if st == 200 and 'json' in ct:
            d = json.loads(body)
            print('   top-level keys:', sorted(d)[:40])
            for p, v in people(d.get('item', d))[:40]: print('  ', p, '=', v)
        else:
            print('  ', body[:300])
        time.sleep(4)
    for u in ['https://data.labs.loc.gov/jukebox/', 'https://data.labs.loc.gov/jukebox/README.html']:
        st, ct, body = fetch(u)
        print(f'== {u}: HTTP {st} {ct} {len(body)} bytes')
        links = sorted(set(re.findall(rb'href="([^"#]+)"', body)))
        print('   links:', [l.decode(errors='replace') for l in links][:60])
        time.sleep(2)


if __name__ == '__main__':
    if '--probe2' in sys.argv: probe2()
    elif '--probe' in sys.argv: probe()
    else: sys.exit('only --probe so far')
