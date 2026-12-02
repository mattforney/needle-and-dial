#!/usr/bin/env python3
"""Christmas survey: what each station could play in December, for planning its Christmas programming.

Runs on GitHub's servers (the push workflow christmas-survey.yml), since the Archive isn't reachable from where the
station is planned. Writes beside itself:
  found.json   per station, the holiday candidates: for the drama and comedy stations, every Christmas and New Year
               episode in the full run of each of its series (the catalog holds about 50 of them), as
               "file|seconds|title|date" lines like the catalog's; for the others, candidate Archive items
  survey.md    the summary

What it looks at:
  whodunit, midnight, rocket, saddle, laugh  every episode file in each series item the station's catalog draws on
                                            (OTRR's singles), kept when its title is a holiday one, or it aired
                                            18 to 31 Dec or on New Year's Day (a Christmas show needn't say so)
  storytime    LibriVox's Christmas readings: collections of short works and poems, and single works
  gramophone   78s with a Christmas title, issued 1925 or earlier (the station's rule)
  nocturne     Musopen's recordings of Christmas music (Messiah, The Nutcracker and the like)
  freeform     netlabel releases in the public domain with a Christmas or winter title
  tapers       shows on 24, 25 or 31 Dec by the bands the station already plays
  jukebox, mission   from the catalogs here: the Jukebox's Christmas sides by year, Apollo 8's broadcast
"""
import json, os, re, time, urllib.parse, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
UA = 'needle-and-dial Christmas survey (https://github.com/mattforney/needle-and-dial)'
HOLIDAY = re.compile(r"christmas|xmas|x-mas|santa|scrooge|\bnoel\b|nativity|yule|\bcarol(s|ers|ing)?\b|tiny tim|wise men|\bmagi\b|bethlehem|manger|"
                     r"mistletoe|sleigh|reindeer|jingle|toyland|stocking|tinsel|new year|holiday|eggnog|fruitcake|snowman|chimney|\belf\b|\belves\b|kris kringle|st\.? nick", re.I)
DATE = re.compile(r'(?<![\d])((?:19)?\d{2})-(\d{2})-(\d{2})(?![\d])')


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as r:
                return json.load(r)
        except Exception:
            if k == tries - 1: raise
            time.sleep(3 * (k + 1))


def search(q, fields='identifier,title,creator,date,year,downloads,licenseurl,collection', rows=500):
    u = 'https://archive.org/advancedsearch.php?' + urllib.parse.urlencode({'q': q, 'fl[]': fields.split(','), 'rows': rows, 'output': 'json', 'sort[]': 'downloads desc'}, doseq=True)
    return get(u).get('response', {}).get('docs', [])


def secs_of(v):
    try: return float(v or 0)
    except ValueError:
        m = re.match(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', v or '')
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0


def mp3s(ident):
    md = get('https://archive.org/metadata/' + urllib.parse.quote(ident))
    out = []
    for f in md.get('files', []):
        n = f.get('name', '')
        if not (n.lower().endswith('.mp3') or (f.get('format') or '').upper().endswith('MP3')): continue
        if f.get('source') == 'derivative' and any(x['name'].rsplit('.', 1)[0] == n.rsplit('.', 1)[0] for x in out): continue
        out.append({'name': n, 'title': f.get('title') or '', 'secs': round(secs_of(f.get('length')), 1)})
    return md.get('metadata', {}), out


def episode(series, f):
    """A file of a series item as the catalog writes it: its title (after the episode number in OTRR's names) and date."""
    base = f['name'].rsplit('/', 1)[-1].rsplit('.', 1)[0]
    m = DATE.search(base)
    date = ''
    if m:
        y = m.group(1)
        y = int(y) + (1900 if len(y) == 2 else 0)
        date = f'{y:04d}-{m.group(2)}-{m.group(3)}'
    title = f['title'] or re.sub(r'^.*?\(\d+\)\s*', '', base) or base
    if title == base and m: title = base[m.end():].strip(' -_') or base
    return {'file': f['name'], 'secs': f['secs'], 'title': title.strip(), 'date': date}


def holiday_why(ep):
    why = []
    if HOLIDAY.search(ep['title']) or HOLIDAY.search(ep['file']): why.append('title')
    if ep['date']:
        mo, d = int(ep['date'][5:7]), int(ep['date'][8:10])
        if (mo == 12 and d >= 18) or (mo == 1 and d == 1): why.append('date')
    return why


def drama(key):
    cat = json.load(open(os.path.join(ROOT, 'catalog', key + '.json')))
    out = []
    for s in cat['s']:
        try:
            _, files = mp3s(s['i'])
        except Exception as e:
            out.append({'series': s.get('n'), 'item': s['i'], 'error': str(e)[:200]}); continue
        eps = [episode(s, f) for f in files]
        hits = []
        for ep in eps:
            why = holiday_why(ep)
            if why and 60 <= ep['secs'] <= 3700:
                hits.append(dict(ep, why=why, line=f"{ep['file']}|{round(ep['secs'])}|{ep['title']}|{ep['date']}"))
        out.append({'series': s.get('n'), 'item': s['i'], 'episodes': len(eps), 'in_catalog': len(s.get('e', [])), 'holiday': sorted(hits, key=lambda h: h['date'] or '9')})
        print(key, s.get('n'), len(eps), 'episodes,', len(hits), 'holiday', flush=True)
        time.sleep(0.3)
    return out


def main():
    found = {}
    for key in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh'):
        found[key] = {'kind': 'series', 'series': drama(key)}

    # Story Hour: LibriVox's Christmas readings, with their sections.
    lv = search('collection:librivoxaudio AND (title:(christmas OR xmas OR yule OR "night before christmas") OR subject:(christmas))', rows=200)
    story = []
    for d in lv[:60]:
        try:
            md, files = mp3s(d['identifier'])
        except Exception: continue
        files = [f for f in files if '_64kb' in f['name'] or not any('_64kb' in x['name'] for x in files)]
        story.append({'item': d['identifier'], 'title': d.get('title'), 'creator': d.get('creator'), 'downloads': d.get('downloads'), 'license': d.get('licenseurl'),
                      'sections': [{'file': f['name'], 'secs': f['secs'], 'title': f['title']} for f in files][:120], 'hours': round(sum(f['secs'] for f in files) / 3600, 1)})
        time.sleep(0.2)
    found['storytime'] = {'kind': 'librivox', 'items': story}

    # The Gramophone: Christmas 78s issued 1925 or earlier.
    terms = ('christmas OR xmas OR "silent night" OR "holy night" OR "jingle bells" OR adeste OR noel OR "joy to the world" OR "hark the herald" OR '
             '"little town of bethlehem" OR "santa claus" OR "christmas eve" OR "night before christmas" OR "we three kings" OR "o come all ye faithful" OR '
             '"god rest ye" OR "good king wenceslas" OR "deck the hall" OR "first nowell" OR "it came upon the midnight clear" OR "away in a manger" OR yuletide')
    g78 = search(f'collection:78rpm AND title:({terms}) AND year:[1890 TO 1925]', rows=500)
    found['gramophone'] = {'kind': '78rpm', 'items': [{'item': d['identifier'], 'title': d.get('title'), 'creator': d.get('creator'), 'year': d.get('year'), 'downloads': d.get('downloads')} for d in g78]}
    print('gramophone', len(g78), 'Christmas 78s to 1925', flush=True)

    # Nocturne: Christmas music in the Musopen items the station draws on (catalog i and fi), by file name.
    noc = json.load(open(os.path.join(ROOT, 'catalog', 'nocturne.json')))
    XMUS = re.compile(r'christmas|weihnacht|natale|noel|nativity|messiah|nutcracker|casse|pastoral|advent|carol|magnificat|in dulci|sleigh|winter', re.I)
    files = []
    for ident in [noc.get('i'), noc.get('fi')]:
        if not ident: continue
        try: _, fl = mp3s(ident)
        except Exception: continue
        files += [{'item': ident, 'file': f['name'], 'secs': f['secs'], 'title': f['title']} for f in fl if XMUS.search(f['name']) or XMUS.search(f['title'])]
    found['nocturne'] = {'kind': 'musopen', 'items': files}
    print('nocturne', len(files), 'Christmas files in its Musopen items', flush=True)

    # Free Form: public-domain netlabel releases with a Christmas or winter title.
    ff = search('collection:netlabels AND licenseurl:*publicdomain* AND (title:(christmas OR xmas OR yule OR holiday OR winter OR snow OR december) OR subject:(christmas OR xmas OR holiday))', rows=300)
    found['freeform'] = {'kind': 'netlabels', 'items': [{'item': d['identifier'], 'title': d.get('title'), 'creator': d.get('creator'), 'year': d.get('year'), 'license': d.get('licenseurl'), 'downloads': d.get('downloads')} for d in ff]}
    print('freeform', len(ff), 'releases', flush=True)

    # The Taper's Section: Christmas and New Year's Eve shows by the bands it plays.
    tap = json.load(open(os.path.join(ROOT, 'catalog', 'tapers.json')))
    bands, shows = {}, []
    for s in tap['s']:
        try:
            md, _ = mp3s(s['i'])
        except Exception: continue
        c = md.get('creator'); c = c[0] if isinstance(c, list) else c
        if c: bands[c] = s['i']
        time.sleep(0.2)
    for band in bands:
        try: docs = search(f'collection:etree AND creator:"{band}"', fields='identifier,title,creator,date,downloads,collection', rows=5000)
        except Exception: docs = []
        for d in docs:
            md_ = str(d.get('date') or '')[5:10]
            if md_ in ('12-24', '12-25', '12-31') or re.search(r'new year|christmas|\bnye\b', str(d.get('title') or ''), re.I):
                shows.append({'band': band, 'item': d['identifier'], 'title': d.get('title'), 'date': d.get('date'), 'downloads': d.get('downloads'), 'collection': d.get('collection')})
        print('tapers', band, len(docs), 'shows', flush=True)
        time.sleep(0.3)
    found['tapers'] = {'kind': 'etree', 'bands': sorted(bands), 'items': shows}
    print('tapers', len(shows), 'shows from', len(bands), 'bands', flush=True)

    # Here: the Jukebox's Christmas sides, by year, and KAPO's Christmas Eve tape.
    jb = json.load(open(os.path.join(ROOT, 'catalog', 'jukebox.json')))
    sides = [e.split('|') for e in jb['e'] if HOLIDAY.search(e.split('|')[4])]
    found['jukebox'] = {'kind': 'here', 'by_year': dict(sorted(Counter(e[3] for e in sides).items())), 'sides': ['|'.join(e) for e in sides]}

    json.dump(found, open(os.path.join(HERE, 'found.json'), 'w'), ensure_ascii=False, indent=1)
    write_md(found)


def write_md(found):
    L = ['# Christmas survey', '', 'What each station could play in December (research/christmas/survey.py; details in found.json).', '']
    names = {'whodunit': 'WHOX Whodunit', 'midnight': 'WGHO Midnight', 'rocket': 'KRCT Rocket', 'saddle': 'KRIE Prairie', 'laugh': 'WHAH Laugh Line'}
    for key, nm in names.items():
        ser = found[key]['series']
        tot = sum(len(s.get('holiday', [])) for s in ser)
        L.append(f'## {nm}: {tot} holiday episodes'); L.append('')
        for s in ser:
            if 'error' in s: L.append(f"- {s['series']}: could not read {s['item']} ({s['error']})"); continue
            L.append(f"- **{s['series']}** ({s['episodes']} episodes in the run, {s['in_catalog']} in the catalog): {len(s['holiday'])}")
            for h in s['holiday'][:40]:
                L.append(f"  - {h['date'] or 'no date'} {h['title']} ({round(h['secs'] / 60)} min; {', '.join(h['why'])})")
        L.append('')
    st = found['storytime']['items']
    L += [f"## WPGE Story Hour: {len(st)} LibriVox Christmas items", '']
    L += [f"- {d['title']} ({d['hours']} h, {len(d['sections'])} sections, {d.get('downloads')} downloads)" for d in st]
    L.append('')
    g = found['gramophone']['items']
    L += [f"## WGPN The Gramophone: {len(g)} Christmas 78s issued 1925 or earlier", '']
    L += [f"- {d.get('year')} {d.get('title')} — {d.get('creator')}" for d in g[:80]]
    L.append('')
    it = found['nocturne']['items']
    L += [f'## WNOT Nocturne: {len(it)} Christmas files in its Musopen items', ''] + [f"- {d['file']} ({round(d['secs'] / 60)} min)" for d in it[:80]] + ['']
    it = found['freeform']['items']
    L += [f'## KFRF Free Form (public-domain netlabels): {len(it)} items', ''] + [f"- {d.get('title')} — {d.get('creator')} ({d.get('license') or 'no licence'})" for d in it[:60]] + ['']
    tp = found['tapers']
    L += [f"## KTPA The Taper's Section: {len(tp['items'])} shows on 24, 25 or 31 Dec, from {len(tp['bands'])} bands", '']
    L += [f"- {d.get('date', '')[:10]} {d.get('title')}" for d in tp['items'][:60]] + ['']
    jb = found['jukebox']
    L += [f"## WJBX The Jukebox: {len(jb['sides'])} Christmas sides", '', 'By year: ' + ', '.join(f'{y} {n}' for y, n in jb['by_year'].items()), '']
    open(os.path.join(HERE, 'survey.md'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
