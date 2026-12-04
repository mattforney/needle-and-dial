#!/usr/bin/env python3
"""Mission Control survey: what NASA audio the Internet Archive has, how much of it a browser can play, and how
much of it is dead air.

Runs on GitHub's servers (the push workflow mission-survey.yml), since the Archive isn't reachable from where the
station is planned. Writes beside itself: survey.json (every item looked at, with its playable files), silence.json
(a dead-air profile of sample files, from ffmpeg) and survey.md (the summary).
"""
import json, os, re, statistics, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from scrub import scrub  # noqa: E402
UA = 'needle-and-dial Mission Control survey (https://github.com/mattforney/needle-and-dial)'

def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
                return scrub(json.load(r))  # no e-mail address saved (research/scrub.py, audit S2)
        except Exception:
            if k == tries - 1: raise
            time.sleep(2 * (k + 1))

def scrape(q, fields='identifier,title,date,downloads,item_size,collection'):
    out, cursor = [], None
    while True:
        u = 'https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode({'q': q, 'fields': fields, 'count': 10000, **({'cursor': cursor} if cursor else {})})
        d = get(u); out += d.get('items', []); cursor = d.get('cursor')
        if not cursor: return out

def kind(i, t=''):
    s = i + ' ' + str(t)
    if re.search(r'Space-to-Grounds?\.zip$', i, re.I): return 'iss-zip'
    if re.match(r'A11_T\d+', i): return 'a11-channel'
    if re.match(r'A13_', i): return 'a13-channel'
    if re.search(r'space ?story|special ?report|space ?note|NASA2\d\d', s, re.I): return 'nasa-radio'
    if re.match(r'apollo', i, re.I): return 'apollo'
    if re.match(r'sts-?\d+', i, re.I): return 'shuttle'
    if re.search(r'highlight|soundbite|launch', i, re.I): return 'highlights'
    if re.search(r'gemini|mercury', i, re.I): return 'gemini-mercury'
    if re.search(r'skylab', i, re.I): return 'skylab'
    if re.search(r'iss|expedition|exp\d\d', i, re.I): return 'iss'
    return 'other'

def secs_of(v):
    try: return float(v or 0)
    except ValueError:
        m = re.match(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', v or '')
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0

def audio(files):
    """The playable audio: one MP3 per recording (the VBR derivative where there is one), with its length."""
    by = {}
    for f in files:
        n, fmt = f.get('name', ''), (f.get('format') or '')
        if not ('mp3' in fmt.lower() or n.lower().endswith('.mp3')): continue
        stem = re.sub(r'(_vbr)?\.mp3$', '', n, flags=re.I)
        rank = 0 if fmt == 'VBR MP3' else 1
        if stem not in by or rank < by[stem][0]: by[stem] = (rank, f)
    out = []
    for _rank, f in by.values():
        out.append({'name': f['name'], 'format': f.get('format'), 'secs': round(secs_of(f.get('length')), 1), 'title': f.get('title') or '', 'size': int(f.get('size') or 0)})
    return sorted(out, key=lambda f: f['name'])

def meta(it):
    md = get('https://archive.org/metadata/' + urllib.parse.quote(it['identifier']))
    m = md.get('metadata', {})
    it['restricted'] = str(m.get('access-restricted-item', '')).lower() == 'true'
    it['license'] = m.get('licenseurl', '')
    it['desc'] = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(m.get('description', ''))))[:600]
    it['originals'] = sorted({(f.get('format') or '') for f in md.get('files', []) if f.get('source') == 'original' and re.search(r'audio|wav|flac|mp3|aiff|ogg', (f.get('format') or '') + f.get('name', ''), re.I)})
    it['files'] = audio(md.get('files', []))

def silence(item, f, cap):
    """Dead air in one file (its first cap seconds): the share under -45 dBFS for 20 s or more, the longest
    such stretch, and the stretches of 5 minutes or more."""
    url = 'https://archive.org/download/' + urllib.parse.quote(item) + '/' + urllib.parse.quote(f['name'])
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-t', str(cap), '-i', url, '-af', 'silencedetect=noise=-45dB:d=20', '-f', 'null', '-'],
                       capture_output=True, text=True, timeout=1800)
    gaps = [float(x) for x in re.findall(r'silence_duration: ([\d.]+)', p.stderr)]
    span = min(cap, f['secs'] or cap)
    return {'item': item, 'file': f['name'], 'secs': f['secs'], 'measured': span, 'silent': round(sum(gaps), 1), 'share': round(sum(gaps) / span, 3) if span else None,
            'longest': round(max(gaps), 1) if gaps else 0, 'long_gaps': [round(g) for g in gaps if g >= 300], 'gaps20': len(gaps), 'ok': p.returncode == 0, 'err': p.stderr[-300:] if p.returncode else ''}

def main():
    items = scrape('collection:nasaaudiocollection AND mediatype:audio')
    for it in items: it['kind'] = kind(it['identifier'], it.get('title'))
    by = {}
    for it in items: by.setdefault(it['kind'], []).append(it)
    top = lambda k, n: sorted(by.get(k, []), key=lambda x: -(x.get('downloads') or 0))[:n]
    look = [it for it in items if it['kind'] not in ('iss-zip', 'a11-channel', 'a13-channel')] + top('a11-channel', 8) + top('a13-channel', 8) + top('iss-zip', 2)
    # NASA's own radio series and Apollo audio held outside the NASA collection
    outside = scrape('mediatype:audio AND NOT collection:nasaaudiocollection AND (title:("space story") OR title:("nasa special report") OR title:("space note") OR title:("mission commentary") OR (title:(apollo) AND (subject:(nasa) OR title:(nasa))))')
    for it in outside: it['kind'] = 'outside-' + kind(it['identifier'], it.get('title')); it['outside'] = True
    look += sorted(outside, key=lambda x: -(x.get('downloads') or 0))[:120]
    t0 = time.time()
    for n, it in enumerate(look):
        try: meta(it)
        except Exception as e: it['error'] = str(e)[:120]
        if n % 100 == 0: print(f'{n}/{len(look)} {time.time() - t0:.0f} s', flush=True)
        time.sleep(0.1)
    json.dump({'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'items': items, 'outside': outside}, open(os.path.join(HERE, 'survey.json'), 'w'), indent=1)

    # Dead air: the median-length file of each of the six most-played missions, their longest file's first
    # three hours, and samples of NASA's radio series, the highlight reels and a control-room channel tape.
    sample = []
    for it in top('apollo', 6):
        fs = sorted([f for f in it.get('files', []) if f['secs'] > 600], key=lambda f: f['secs'])
        if fs: sample += [(it['identifier'], fs[len(fs) // 2], 14400), (it['identifier'], fs[-1], 10800)]
    for k in ('nasa-radio', 'highlights', 'a11-channel', 'shuttle', 'gemini-mercury'):
        for it in top(k, 2):
            fs = sorted([f for f in it.get('files', []) if f['secs'] > 60], key=lambda f: f['secs'])
            if fs: sample.append((it['identifier'], fs[len(fs) // 2], 10800))
    prof, t1 = [], time.time()
    for item, f, cap in sample:
        if time.time() - t1 > 1500: break
        try: prof.append(silence(item, f, cap)); print('silence', item, f['name'], prof[-1]['share'], flush=True)
        except Exception as e: prof.append({'item': item, 'file': f['name'], 'error': str(e)[:160]})
    json.dump(prof, open(os.path.join(HERE, 'silence.json'), 'w'), indent=1)

    # Summary
    def row(its):
        seen = [x for x in its if 'files' in x]; secs = [f['secs'] for x in seen for f in x['files'] if f['secs']]
        return f"{len(its)} | {len(seen)} | {sum(len(x['files']) for x in seen)} | {sum(secs) / 3600:.0f} | {(statistics.median(secs) / 60 if secs else 0):.1f} min | {(max(secs) / 3600 if secs else 0):.1f} h | {sum(1 for x in seen if x.get('restricted'))} | {sum(x.get('downloads') or 0 for x in its):,}"
    L = [f"# Mission Control survey ({time.strftime('%Y-%m-%d', time.gmtime())})", '', 'NASA audio on the Internet Archive (`collection:nasaaudiocollection`), by kind of item, and NASA radio series held elsewhere.', '',
         '| Kind | Items | Looked at | MP3 files | Hours | Median file | Longest file | Restricted | Downloads |', '|---|---|---|---|---|---|---|---|---|']
    for k, its in sorted(by.items(), key=lambda kv: -len(kv[1])): L.append(f'| {k} | ' + row(its) + ' |')
    ob = {}
    for it in outside: ob.setdefault(it['kind'], []).append(it)
    for k, its in sorted(ob.items(), key=lambda kv: -len(kv[1])): L.append(f'| {k} | ' + row(its) + ' |')
    L += ['', '## Dead air in sample files (under -45 dBFS for 20 s or more)', '', '| Item | File | Length | Measured | Silent | Longest gap | Gaps of 5+ min |', '|---|---|---|---|---|---|---|']
    for p in prof:
        if 'error' in p: L.append(f"| {p['item']} | {p['file']} | error: {p['error'][:80]} | | | | |"); continue
        L.append(f"| {p['item']} | {p['file'][:50]} | {p['secs'] / 3600:.2f} h | {p['measured'] / 3600:.2f} h | {100 * (p['share'] or 0):.0f}% | {p['longest'] / 60:.1f} min | {len(p['long_gaps'])} |")
    L += ['', '## Items, most downloaded first', '', '| Item | Kind | Title | Year | Files | Hours | Median | Originals | Restricted | Downloads |', '|---|---|---|---|---|---|---|---|---|---|']
    for it in sorted([x for x in items + outside if 'files' in x], key=lambda x: -(x.get('downloads') or 0))[:250]:
        secs = [f['secs'] for f in it['files'] if f['secs']]
        L.append(f"| {it['identifier'][:48]} | {it['kind']} | {str(it.get('title', ''))[:60]} | {str(it.get('date', ''))[:4]} | {len(it['files'])} | {sum(secs) / 3600:.1f} | {(statistics.median(secs) / 60 if secs else 0):.1f} min | {', '.join(it.get('originals', []))[:30]} | {'yes' if it.get('restricted') else ''} | {it.get('downloads') or 0:,} |")
    open(os.path.join(HERE, 'survey.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L[:24]))

if __name__ == '__main__': main()
