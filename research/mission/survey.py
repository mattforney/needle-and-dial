#!/usr/bin/env python3
"""Mission Control survey: what NASA mission audio the Internet Archive has, and how much of it a browser can play.

Runs on GitHub's servers (the push workflow mission-survey.yml), since the Archive isn't reachable from where the
station is planned. Writes survey.json (every item looked at) and survey.md (the summary) beside itself.
"""
import json, os, re, statistics, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'needle-and-dial Mission Control survey (https://github.com/mattforney/needle-and-dial)'

def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if k == tries - 1: raise
            time.sleep(2 * (k + 1))

def scrape(q, fields='identifier,title,date,downloads,item_size,collection'):
    out, cursor = [], None
    while True:
        u = 'https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode({'q': q, 'fields': fields, 'count': 10000, **({'cursor': cursor} if cursor else {})})
        d = get(u); out += d.get('items', []); cursor = d.get('cursor')
        if not cursor: return out

def kind(i):
    if re.search(r'Space-to-Grounds?\.zip$', i, re.I): return 'iss-zip'
    if re.match(r'A11_T\d+', i): return 'a11-channel'
    if re.match(r'A13_T\d+|A13_', i): return 'a13-channel'
    if re.match(r'apollo', i, re.I): return 'apollo'
    if re.match(r'sts-?\d+', i, re.I): return 'shuttle'
    if re.search(r'highlight|soundbite|launch', i, re.I): return 'highlights'
    if re.search(r'gemini|mercury', i, re.I): return 'gemini-mercury'
    if re.search(r'iss|expedition', i, re.I): return 'iss'
    return 'other'

def audio(files):
    """The playable audio files: one MP3 per recording, with its length."""
    mp3 = [f for f in files if 'mp3' in (f.get('format') or '').lower() or f.get('name', '').lower().endswith('.mp3')]
    out = []
    for f in mp3:
        try: s = float(f.get('length') or 0)
        except ValueError:
            m = re.match(r'(?:(\d+):)?(\d+):(\d+)', f.get('length') or ''); s = (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))) if m else 0
        out.append({'name': f['name'], 'format': f.get('format'), 'secs': round(s, 1), 'title': f.get('title') or ''})
    return out

def main():
    items = scrape('collection:nasaaudiocollection AND mediatype:audio')
    for it in items: it['kind'] = kind(it['identifier'])
    by = {}
    for it in items: by.setdefault(it['kind'], []).append(it)
    # Metadata for everything but the ISS zip files and the Apollo channel tapes (a sample of those).
    look = [it for it in items if it['kind'] not in ('iss-zip', 'a11-channel', 'a13-channel')]
    look += sorted(by.get('a11-channel', []), key=lambda x: -(x.get('downloads') or 0))[:6] + sorted(by.get('a13-channel', []), key=lambda x: -(x.get('downloads') or 0))[:6]
    look = look[:450]
    for n, it in enumerate(look):
        try:
            md = get('https://archive.org/metadata/' + urllib.parse.quote(it['identifier']))
            m = md.get('metadata', {})
            it['restricted'] = str(m.get('access-restricted-item', '')).lower() == 'true'
            it['license'] = m.get('licenseurl', '')
            it['desc'] = re.sub(r'<[^>]+>', ' ', str(m.get('description', '')))[:300]
            it['files'] = audio(md.get('files', []))
        except Exception as e:
            it['error'] = str(e)[:120]
        if n % 50 == 0: print(f'{n}/{len(look)}', flush=True)
        time.sleep(0.15)
    # Other collections: Apollo and NASA audio outside the NASA collection, top by downloads.
    other = scrape('mediatype:audio AND (title:(apollo) OR subject:(apollo) OR subject:(nasa)) AND NOT collection:nasaaudiocollection', fields='identifier,title,date,downloads,collection')
    other = sorted(other, key=lambda x: -(x.get('downloads') or 0))[:60]
    json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'items': items, 'other': other}, open(os.path.join(HERE, 'survey.json'), 'w'), indent=1)

    # Summary
    L = [f"# Mission Control survey ({time.strftime('%Y-%m-%d', time.gmtime())})", '', 'NASA audio on the Internet Archive (`collection:nasaaudiocollection`), by kind of item.', '',
         '| Kind | Items | Looked at | Audio files | Hours | Median file | Longest file | Downloads |', '|---|---|---|---|---|---|---|---|']
    for k, its in sorted(by.items(), key=lambda kv: -len(kv[1])):
        seen = [x for x in its if 'files' in x]; secs = [f['secs'] for x in seen for f in x['files'] if f['secs']]
        L.append(f"| {k} | {len(its)} | {len(seen)} | {sum(len(x['files']) for x in seen)} | {sum(secs) / 3600:.0f} | {(statistics.median(secs) / 60 if secs else 0):.1f} min | {(max(secs) / 3600 if secs else 0):.1f} h | {sum(x.get('downloads') or 0 for x in its):,} |")
    L += ['', '## Items looked at, most downloaded first', '', '| Item | Kind | Title | Year | Files | Hours | Median | Restricted | Downloads |', '|---|---|---|---|---|---|---|---|---|']
    for it in sorted([x for x in items if 'files' in x], key=lambda x: -(x.get('downloads') or 0))[:150]:
        secs = [f['secs'] for f in it['files'] if f['secs']]
        L.append(f"| {it['identifier']} | {it['kind']} | {str(it.get('title', ''))[:60]} | {str(it.get('date', ''))[:4]} | {len(it['files'])} | {sum(secs) / 3600:.1f} | {(statistics.median(secs) / 60 if secs else 0):.1f} min | {'yes' if it.get('restricted') else ''} | {it.get('downloads') or 0:,} |")
    L += ['', '## Outside the NASA collection (top 60 by downloads)', '', '| Item | Title | Collections | Downloads |', '|---|---|---|---|']
    for it in other:
        L.append(f"| {it['identifier']} | {str(it.get('title', ''))[:70]} | {', '.join((it.get('collection') or [])[:3]) if isinstance(it.get('collection'), list) else it.get('collection', '')} | {it.get('downloads') or 0:,} |")
    open(os.path.join(HERE, 'survey.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L[:14]))

if __name__ == '__main__': main()
