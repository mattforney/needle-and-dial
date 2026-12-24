#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Christmas details: turns the picks (picks.json, from curate.py, and added.json, Matt's picks of 5 Dec from the
library survey, from research/library/build.py christmas) into catalog/holiday.json, what each station plays from 14
Dec to New Year's Day, and lists its new files for measuring (dist/holiday-all.json).

Runs on GitHub's servers (christmas-details.yml), which can reach the Archive: the 78s' files and the concerts' tracks
are looked up there.
  gramophone  each record's MP3 (the item's first, as The Gramophone's, or the one side a pick names, under the
              pick's title and performer), its year as the Archive has it (1925 or earlier, else left out) and its
              length (one to seven minutes)
  tapers      New Year's Eve concerts by the station's bands that the Archive lets anyone download (no stream-only
              or restricted items), two to four hours long, the ten most played; with the track where midnight falls
              when its title says so ("Auld Lang Syne", "Countdown")
  the rest    as picked: episodes, LibriVox readings and the Jukebox's Christmas sides; KAPO's Apollo 8 tape is in its
              own catalog already
catalog/holiday.json: from, to (the window); aired, what each station's holiday days before the season's one order
(16 Dec 2026) played, in the order they aired, which the page's order puts last (src/engine.js holLists), kept from the
file as it stands; per station, lines in the station's own catalog form.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
import archive  # noqa: E402  (the Archive requests every script makes, audit M4)
UA = 'needle-and-dial Christmas details (https://github.com/mattforney/needle-and-dial)'
MIDNIGHT = re.compile(r'auld lang|countdown|midnight celebration|happy new year|new year', re.I)  # not "After Midnight", a song
# The Gramophone plays music: talking records (recitations, sketches) by their performers, and an item that's a
# compilation of many records, are left out of its Christmas ones.
TALKERS = re.compile(r'harry e\.? humphrey|edna bailey|len spencer|steve porter|cal stewart|beckenbaugh|uncle fritz', re.I)
SERIALS = {'A_Christmas_Carol'}  # read in parts that play whole and in order (on Christmas Eve)


def keep_records(lines):
    out, seen = [], set()
    for e in lines:
        p = e.split('|')
        if TALKERS.search(p[5]) or TALKERS.search(p[4]) or re.search(r'\d{4} to \d{4}|collection|compilation', p[4], re.I): continue
        k = (re.sub(r'\W+', ' ', re.sub(r'\(.*?\)', '', p[4].lower())).strip(), re.sub(r'\W+', ' ', p[5].lower()).strip())
        if k in seen: continue
        seen.add(k); out.append(e)
    return out


def nye_of(tracks):
    return next((i for i, t in enumerate(tracks) if MIDNIGHT.search(t.split('|')[2]) and not re.search(r'after midnight', t.split('|')[2], re.I)), None)


def get(url, tries=4):
    return archive.get(url, UA, tries=tries)


def secs_of(v):
    try: return float(v or 0)
    except ValueError:
        m = re.match(r'(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)', v or '')
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 0


def first(v):
    return (v[0] if isinstance(v, list) and v else v) or ''


def year_of(md):
    for k in ('year', 'date'):
        m = re.match(r'\s*(\d{4})', str(first(md.get(k))))
        if m: return int(m.group(1))
    return None


def records(picks):
    out = []
    for p in picks:
        try: meta = get('https://archive.org/metadata/' + urllib.parse.quote(p['item']))
        except Exception as e:
            print('record', p['item'], 'unreadable', e); continue
        md, files = meta.get('metadata', {}), meta.get('files', [])
        y = year_of(md)
        mp3 = sorted((f for f in files if f.get('name', '').lower().endswith('.mp3') and not f['name'].startswith('_')), key=lambda f: (len(f['name']), f['name']))
        if p.get('file'): mp3 = [f for f in mp3 if f['name'] == p['file']]  # one side of an album: that file
        if not mp3 or not y or y > 1925: continue
        f = mp3[0]
        d = round(secs_of(f.get('length')))
        if not 60 <= d <= 420: continue
        t = re.sub(r'\s+', ' ', str((p['title'] if p.get('file') else first(md.get('title'))) or p.get('title') or '')).strip()
        a = re.sub(r'\s+', ' ', str((p['creator'] if p.get('file') else first(md.get('creator'))) or p.get('creator') or '')).strip()
        out.append(f"{p['item']}|{f['name']}|{d}|{y}|{t}|{a}")
        time.sleep(0.2)
    out = keep_records(out)
    print('gramophone', len(out), 'of', len(picks), 'records kept', flush=True)
    return out


def concerts(picks):
    shows = []
    for p in sorted(picks, key=lambda p: -(p.get('downloads') or 0)):
        if len(shows) >= 10: break
        try: meta = get('https://archive.org/metadata/' + urllib.parse.quote(p['item']))
        except Exception: continue
        md, files = meta.get('metadata', {}), meta.get('files', [])
        if md.get('access-restricted-item') or any(f.get('private') for f in files) or 'stream_only' in str(md.get('collection')): continue
        mp3 = [f for f in files if f.get('name', '').lower().endswith('.mp3') and f.get('source') == 'derivative' and not f.get('name', '').lower().endswith('_64kb.mp3')]
        mp3 = mp3 or [f for f in files if f.get('name', '').lower().endswith('.mp3')]
        mp3.sort(key=lambda f: f['name'])
        tracks = [f"{f['name']}|{round(secs_of(f.get('length')))}|{re.sub(r'\s+', ' ', str(f.get('title') or f['name'].rsplit('.', 1)[0])).strip()}" for f in mp3 if secs_of(f.get('length')) > 20]
        total = sum(int(t.split('|')[1]) for t in tracks)
        if not tracks or not 2 * 3600 <= total <= 4 * 3600: continue
        nye = nye_of(tracks)
        shows.append({'i': p['item'], 'a': p['band'], 'd': str(first(md.get('date')))[:10], 'v': str(first(md.get('venue')) or ''), 'c': str(first(md.get('coverage')) or ''),
                      't': tracks, **({'nye': nye} if nye is not None else {})})
        print('tapers', p['band'], shows[-1]['d'], len(tracks), 'tracks', round(total / 3600, 1), 'h', 'midnight at track', nye, flush=True)
        time.sleep(0.3)
    return shows


def programs(H, picks, added=None):
    """The episodes and readings, which need nothing from the Archive: picks.json's, and added.json's after them (a
    series in both, its episodes together in date order)."""
    added = added or {}
    for key in picks['otr']:
        series = [dict(s, e=list(s['e'])) for s in picks['otr'][key]]
        for a in added.get('otr', {}).get(key, []):
            s = next((x for x in series if x['i'] == a['i']), None)
            if s is None:
                series.append(dict(a, e=list(a['e'])))
            else:
                s['e'] = sorted(s['e'] + a['e'], key=lambda e: (e.split('|')[3] or '9999', e))
        if series: H[key] = {'s': series}
        else: H.pop(key, None)
    for key, serials in added.get('countdown', {}).items():  # countdown serials (c): a chapter a day to Christmas Eve
        H[key] = dict(H.get(key, {'s': []}), c=serials)
    H['storytime'] = storytime(picks, added)
    return credited(tidy_stories(H))


# Readings not in English, from LibriVox's multilingual Christmas collections: Story Hour plays English (Matt's call of
# 5 Dec 2026), by their titles and authors. Veni Emmanuel stays: a Latin title on a hymn known in English, and nothing
# here says which it's read in.
NOT_ENGLISH = {
    ('christmasshortworks2022_2212_librivox', 'cswc2022_drekonig_rosegger_64kb.mp3'),  # Dreikönig (German)
    ('christmas_short_works_collection_2021_2112_librivox', 'cswc2021_malchikukhrista_dostoyevsky_sap_64kb.mp3'),  # Мальчик у Христа на елке (Russian)
    ('christmas_short_works_collection_2021_2112_librivox', 'cswc2021_sognodelnatale_panzini_hmpsk_64kb.mp3'),  # Il sogno del natale (Italian)
    ('christmas_short_works_collection_2021_2112_librivox', 'cswc2021_yalynka_kotsiubynsky_sap_64kb.mp3'),  # Ялинка (Ukrainian)
    ('christmas_2006_librivox', 'evangelio_segun_san_lucas_02_anon_krs_64kb.mp3'),  # Evangelio según San Lucas (Spanish)
    ('christmasshortworks2022_2212_librivox', 'cswc2022_neigeatraverslabrume_verlaine_64kb.mp3'),  # La neige à travers la brume (French)
    ('christmasshortworks2022_2212_librivox', 'cswc2022_weihnacht_david_64kb.mp3'),  # Weihnacht (German)
    ('christmasshortworks2022_2212_librivox', 'cswc2022_yalynka_lototsky_64kb.mp3'),  # Ялинка (Ukrainian)
    ('christmas_short_works_collection_2021_2112_librivox', 'cswc2021_liventiscinque_belli_p_64kb.mp3'),  # li ventiscinqe novemmre (Romanesco)
    ('christmas_short_works_collection_2021_2112_librivox', 'cswc2021_lukas2_luther_loa_64kb.mp3'),  # Lukas 2 (German)
    ('christmas_short_works_collection_2021_2112_librivox', 'cswc2021_noel_gautier_ss_64kb.mp3'),  # Noël (French)
    ('cswc_2020_2012_librivox', 'cswc20_urare_pann_lf_64kb.mp3'),  # Urare (Romanian)
    ('cswc_2023_2312_librivox', 'cswc2023_christbaum_baumbach_64kb.mp3'),  # Christbaum (German)
    ('cswc_2023_2312_librivox', 'cswc2023_noel_desbordesvalmore_64kb.mp3'),  # Noël (French)
    ('csw17_1712_librivox', 'csw17_amargaritadebayle_dario_pdg_64kb.mp3'),  # A Margarita Debayle (Spanish)
    ('csw17_1712_librivox', 'csw17_marijosgiesme_maironis_tp_64kb.mp3'),  # Marijos giesmė (Lithuanian)
    ('csw17_1712_librivox', 'csw17_pace_goga_lf_64kb.mp3'),  # Pace (Romanian)
    ('christmasshortworks2025_2512_librivox', 'christmas2025_hirten_loa_64kb.mp3'),  # Die Hirten (German)
}


def storytime(picks, added=None):
    """Story Hour's holiday readings, picks.json's and added.json's, every reading in English (NOT_ENGLISH), titles
    tidied (tidy_titles)."""
    st = picks['storytime'] + (added or {}).get('storytime', [])
    en = lambda x, key: [e for e in x[key] if (x['i'], e.split('|')[0]) not in NOT_ENGLISH]  # noqa: E731
    out = {'s': [dict({'i': x['i'], 'n': x['n'], 'a': x['a'], 'e': en(x, 'stories')}, **({'serial': True} if x['i'] in SERIALS else {})) for x in st if en(x, 'stories')],
           'p': [{'i': x['i'], 'n': x['n'], 'e': en(x, 'poems')} for x in st if en(x, 'poems')]}
    return tidy_titles(out)


def main():
    picks = json.load(open(os.path.join(HERE, 'picks.json')))
    ap = os.path.join(HERE, 'added.json')
    added = json.load(open(ap, encoding='utf-8')) if os.path.exists(ap) else None
    H = {'from': '2026-12-14', 'to': '2027-01-01',
         'note': "What the stations play from 14 Dec to New Year's Day (research/christmas). Episodes: file|seconds|title|date|kind, kind xm (Christmas) or ny (New Year's)."}
    cp = os.path.join(ROOT, 'catalog', 'holiday.json')
    aired = json.load(open(cp, encoding='utf-8')).get('aired') if os.path.exists(cp) else None
    if aired: H['aired'] = aired  # what aired is a record, not built: kept as it stands
    programs(H, picks, added)
    H['gramophone'] = {'e': records(picks['gramophone'])}
    H['tapers'] = {'s': concerts(picks['tapers'])}
    H['jukebox'] = {'e': picks['jukebox']}
    mp = os.path.join(ROOT, 'catalog', 'measurements.json')
    if os.path.exists(mp): drop_cut(H, json.load(open(mp)))  # a 78 already measured and found cut off stays out
    jukebox_sides_out(H)  # the Jukebox's sides are its own at Christmas (Matt's call, 8 Dec 2026)
    os.makedirs(os.path.join(ROOT, 'catalog'), exist_ok=True)
    json.dump(H, open(os.path.join(ROOT, 'catalog', 'holiday.json'), 'w'), ensure_ascii=False, indent=1)
    measure_list(H)


# A reading whose title on the Archive is its file's name, where the book's name won't do: the 2007 collection's
# Gift of the Magi, which as "the_gift_of_the_magi_henry_pb.mp3" got past the comparison of readings and played beside
# the one it kept (the Saturday check of 12 Dec 2026; Matt's call of 15 Dec: one of them goes).
TITLE_FIXES = {('christmas_short_works_2007_0712_librivox', 'gift_of_the_magi_henry_pb.mp3_64kb.mp3'): 'The Gift of the Magi'}


def tidy_titles(st):
    """A reading titled only by its file name takes its book's name (and its part, of several), or its own title where
    TITLE_FIXES has it; a title loses the track number LibriVox's files lead with ("02 - The Animals' Christmas Tree", 5
    Dec)."""
    name = {s['i']: s.get('n') for s in st['s']}
    stem = re.compile(r'^[\w\-]+$')
    for kind in ('s', 'p'):
        for s in st[kind]:
            book = s.get('n') or name.get(s['i']) or s['i']
            book = re.sub(r',\s*by .*$', '', str(book)).strip()
            for i, e in enumerate(s['e']):
                p = e.split('|')
                if (s['i'], p[0]) in TITLE_FIXES:
                    p[2] = TITLE_FIXES[(s['i'], p[0])]
                elif stem.match(p[2]) and ('_' in p[2] or p[2].lower() == p[2]):
                    p[2] = book if len(s['e']) == 1 or kind == 'p' else f'{book}, part {i + 1} of {len(s["e"])}'
                p[2] = re.sub(r'^\d{1,3}\s*[-–.]\s*', '', p[2]).strip() or p[2]
                s['e'][i] = '|'.join(p)
    return st


def tidy_stories(H):
    """Story Hour's holiday readings, one reading of each work, story or poem: the one readings.json keeps
    (readings.py: the cleanest recording, by title and author, Matt's call of 5 Dec), or before it, one poem of each
    title."""
    st = H['storytime']
    rp = os.path.join(HERE, 'readings.json')
    if os.path.exists(rp):  # one reading of each work, the cleanest (readings.py, Matt's call of 5 Dec)
        drop = {(x['i'], x['f']) for g in json.load(open(rp, encoding='utf-8'))['groups'] if g.get('keep')
                for x in g['readings'] if [x['i'], x['f']] != g['keep']}
        for kind in ('s', 'p'):
            for s in st[kind]:
                s['e'] = [e for e in s['e'] if (s['i'], e.split('|')[0]) not in drop]
    else:  # before it: one poem of each title
        seen = set()
        for s in st['p']:
            keep = []
            for e in s['e']:
                k = re.sub(r'\W+', ' ', re.sub(r'^\d+\s*-\s*|\s*-\s*read by.*$', '', e.split('|')[2].lower())).strip()
                if k in seen: continue
                seen.add(k); keep.append(e)
            s['e'] = keep
    st['s'] = [s for s in st['s'] if s['e']]
    st['p'] = [s for s in st['p'] if s['e']]
    return H


# The Archive's author tags on LibriVox's Christmas readings, put right where a tag has a slip a listener would see.
AUTHOR_FIXES = {
    'Alfred Dommett': 'Alfred Domett', 'Christina Rosetti': 'Christina Rossetti', 'Francois Coppee': 'François Coppée',
    'Hans Christian Anderson': 'Hans Christian Andersen', 'Jogn Challing': 'John Challing',
    'John Thomas Terrrington': 'John Thomas Terrington', 'Paul Lawrence Dunbar': 'Paul Laurence Dunbar',
    'Willam Osborn Stoddard': 'William Osborn Stoddard',
    'Adapted From The Russian': 'adapted from the Russian', 'From The Neopolitan': 'from the Neapolitan',
    'Bible': 'the Bible', 'World English Bible': 'the World English Bible',
}
SCRIPTURE = re.compile(r'^(\w+ \d+:\d+(?:\s*[-–]\s*\d+)?)\s*\((.+)\)$')  # "Matthew 2:1-12 (Douay-Rheims)"
# Readings whose file's author tag on the Archive names another reading's writer, credited as LibriVox's catalog page
# for the collection credits them (the Saturday check of 12 Dec 2026, Matt's call of 15 Dec; checked against the pages by
# the library survey's christmaswriters, 15 Dec). The tags of 2019's collection give William Henry Bishop, who wrote
# its "A Christmas Crime", to three of its other readings.
WRITER_FIXES = {
    ('csw_2019_1912_librivox', 'csw19_christmascakes_fewell_bbs_64kb.mp3'): 'Alice Urquhart Fewell',
    ('csw_2019_1912_librivox', 'csw19_christmasideas_brownfield_bbs_64kb.mp3'): 'Marion Brownfield',
    ('csw_2019_1912_librivox', 'csw19_snap-dragons_ewing_mnm_64kb.mp3'): 'Juliana Horatia Gatty Ewing',
    ('cswc_2020_2012_librivox', 'cswc20_snowboundchristmas_burr_mk_64kb.mp3'): 'Frances Burr Cole',
}


def credit(tag, book, poem):
    """A reading's author as Story Hour credits it, from its file's tag on the Archive (Matt's report of 8 Dec 2026: the
    stories of LibriVox's Christmas collections showed as by "Various", and those of 2006 and 2007 with no one: "The
    Conscience Pudding ()"). A tag that is a file name's ("irving_w") gives way to the book's author; "Unknown" is
    credited Anonymous, as a work whose author isn't known usually is; a passage of scripture to the Bible, its verses
    and translation after it; a collection's name, or "Various" on one poem, credits no one."""
    a = re.sub(r'\s+', ' ', tag or '').strip()
    if a and ' ' not in a and ('_' in a or a == a.lower()):
        return book or ''
    if a == 'Unknown':
        return 'Anonymous'
    m = SCRIPTURE.match(a)
    if m:
        return f'the Bible ({m.group(1)}, {m.group(2)})'
    if re.search(r'\bcollection\b', a, re.I) or (poem and a == 'Various'):
        return ''
    return AUTHOR_FIXES.get(a, a)


def credited(H):
    """Story Hour's Christmas readings, each by its own author: one WRITER_FIXES names by its writer there; a reading
    whose line names none takes its file's, as the Archive tags it (readings.json's, which readings.py reads there: its
    creator tag, or its artist's), through credit. A line that names its author keeps it."""
    rp = os.path.join(HERE, 'readings.json')
    authors = json.load(open(rp, encoding='utf-8')).get('authors', {}) if os.path.exists(rp) else {}
    for kind in ('s', 'p'):
        for s in H['storytime'][kind]:
            for i, e in enumerate(s['e']):
                p = e.split('|')
                if (s['i'], p[0]) in WRITER_FIXES:
                    p += [''] * (4 - len(p))
                    p[3] = WRITER_FIXES[(s['i'], p[0])]
                    s['e'][i] = '|'.join(p)
                    continue
                tag = authors.get(s['i'], {}).get(p[0])
                if (len(p) > 3 and p[3]) or tag is None:
                    continue
                p += [''] * (4 - len(p))
                p[3] = credit(tag, s.get('a') or '', kind == 'p')
                s['e'][i] = '|'.join(p)
    return H


def drop_cut(H, meas):
    """After measuring: a 78 whose file measures under 95% of its listed length is one the Archive has only the
    start of (as the Jukebox's 971), and is left out."""
    M = {(m['id'], m['f']): m for m in meas['files']}
    H['gramophone']['e'] = [e for e in H['gramophone']['e'] if not ((M.get(tuple(e.split('|')[:2])) or {}).get('dur', 1e9) < 0.95 * int(e.split('|')[2]))]
    return H


def jukebox_sides_out(H):
    """The National Jukebox's sides are the Jukebox's at Christmas too, not the Gramophone's (Matt's calls of 8 Dec 2026:
    the two stations' Christmas lineups differ, and 67 of the Gramophone's 260 Christmas records were Jukebox sides).
    The Jukebox plays every one of them on Christmas Eve and Christmas Day: those its own Christmas list had, and the 28
    carols whose titles don't say Christmas ("Silent night", "Adeste fideles"), which go onto its list, in year order
    with the rest. As Christmas sides they stay out of its ordinary weeks (tools/ndlib.py jukebox_crate, which keeps
    out every item this file holds)."""
    side = lambda e: e.split('|')[0].startswith('loc-jukebox-')  # noqa: E731
    have = {tuple(e.split('|')[:2]) for e in H['jukebox']['e']}
    add = [e for e in H['jukebox'].get('kept', []) + [e for e in H['gramophone']['e'] if side(e)] if tuple(e.split('|')[:2]) not in have]
    add = list(dict.fromkeys(add))  # once each
    H['jukebox'] = dict({k: v for k, v in H['jukebox'].items() if k != 'kept'}, e=sorted(H['jukebox']['e'] + add, key=lambda e: int(e.split('|')[3])))
    H['gramophone'] = dict(H['gramophone'], e=[e for e in H['gramophone']['e'] if not side(e)])
    return H


def measure_list(H):
    files = []
    for key in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh'):
        for s in H.get(key, {}).get('s', []) + H.get(key, {}).get('c', []):
            files += [{'pool': key, 'id': s['i'], 'f': e.split('|')[0], 'd': int(e.split('|')[1]), 't': e.split('|')[2]} for e in s['e']]
    for kind, pool in (('s', 'stories'), ('p', 'poems')):
        for s in H['storytime'][kind]:
            files += [{'pool': pool, 'id': s['i'], 'f': e.split('|')[0], 'd': int(e.split('|')[1]), 't': e.split('|')[2]} for e in s['e']]
    files += [{'pool': 'g78', 'id': e.split('|')[0], 'f': e.split('|')[1], 'd': int(e.split('|')[2]), 't': e.split('|')[4]} for e in H['gramophone']['e']]
    for s in H['tapers']['s']:
        files += [{'pool': 'shows', 'id': s['i'], 'f': t.split('|')[0], 'd': int(t.split('|')[1]), 't': t.split('|')[2]} for t in s['t']]
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    json.dump({'made': 'holiday', 'seed': 0, 'pools': {}, 'files': files}, open(os.path.join(ROOT, 'dist', 'holiday-all.json'), 'w'))
    print(len(files), 'files to measure', flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--list']:  # the measuring machines: the list from catalog/holiday.json as committed
        measure_list(json.load(open(os.path.join(ROOT, 'catalog', 'holiday.json'))))
    else:
        main()
