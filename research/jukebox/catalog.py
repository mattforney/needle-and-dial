#!/usr/bin/env python3
"""Builds catalog/jukebox.json, the Jukebox's library: every side it can play, from the survey of the Archive's
copies of the Library of Congress's National Jukebox (items.json.gz) and their details (details.json.gz: the
Archive file and its length, the Library's primary performer and the issue).

Matt's calls (1 Dec 2026): it plays a year a week, 1900 to 1903 in one week and then a year at a time to 1924,
with 1925 in 1924's week (the station's weekly records are tools/ndlib.jukebox_crate); since 5 Dec, 1904 shares a
week with 1905 and 1906 with 1907, which alone were the four thinnest years, 20 to 24 hours each, and since 6 Dec
1908 with 1909 and 1920 with 1921, the next four, 24 to 31 hours each. Records in other
languages play; left out are the Library's "ethnic characterizations" genre (dialect and blackface caricature)
and the sides whose titles carry a slur or a minstrel-show word (held.json); comedy plays, with a note. Since 2 Dec
the sides of minstrel troupes and blackface acts are left out too, by the performer's name (TROUPE): their titles
are ordinary songs, but the records are minstrel shows.

The titles are screened against a private term list (SCREEN, outside the repository: ~/screen/jukebox.txt, or
ND_JUKEBOX_SCREEN), and any side it newly holds is added to held.json, by identifier only. Without the list the script
stops, unless it is run with --no-screen, which builds from held.json alone; it says which it did. The list is the
Gramophone's too (merged 2 Dec 2026), and it reads titles only: a group's own name is not a slur. A side Matt has
heard and wants on the air goes under "cleared" in held.json, and then neither the list, the genre nor TROUPE keeps it
off; one he has heard and holds goes under "heard", with his reason, and stays off whatever the list says (5 Dec: four
sides held for their lyrics, where the words that held their titles have left the list).

One take of each recording: a matrix the Jukebox has more than once (the same performance recorded again) keeps
its most played take. A file under 25 seconds (cut short) or over 10 minutes is left out, and so is one the measuring
run (catalog/measurements.json) found no sound in, or found cut off: shorter than 95% of its listed length. Each side: "Archive item|file|seconds|year|title|performer", the performer as the Library
names the side's primary performers ("Nora Bayes"), or nothing where it doesn't.

  python3 research/jukebox/catalog.py [--start 2026-12-07] [--no-screen]
"""
import argparse, gzip, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCREEN = os.environ.get('ND_JUKEBOX_SCREEN', os.path.expanduser('~/screen/jukebox.txt'))
# A minstrel troupe or blackface act, by the side's primary performers as the Library names them ("Minstrels [Victor
# Records group]", "Imperial Minstrels"). tools/screen.py checks the catalogs with the same rule.
TROUPE = re.compile(r'\b(minstrel|black ?face)', re.I)
GROUPS = ([('1900-03', 1900, 1903), ('1904-05', 1904, 1905), ('1906-07', 1906, 1907), ('1908-09', 1908, 1909)]
          + [(str(y), y, y) for y in range(1910, 1920)] + [('1920-21', 1920, 1921), ('1922', 1922, 1922), ('1923', 1923, 1923), ('1924-25', 1924, 1925)])


def subjects(x):
    v = x.get('subject')
    return [s.lower() for s in (v if isinstance(v, list) else [v or ''])]


def year_of(x):
    try:
        return int(str(x.get('year') or str(x.get('date') or '')[:4]))
    except ValueError:
        return 0


def label(x):
    s = subjects(x)
    return 'victor' if 'victor' in s else 'columbia' if 'columbia' in s else 'other'


def matrix(x, d):
    m = re.search(r'MATRIX/TAKE: (.*?) GENRE', x.get('description') or '') or ([None, d.get('matrix')] if d.get('matrix') else None)
    raw = (m[1] if m else '') or ''
    return (label(x), re.sub(r'/\d+\.?\s*$', '', raw.strip()).rstrip('.')) if raw else (label(x), x['identifier'])


def person(name):
    """"Bayes, Nora" as "Nora Bayes"; a group ("Victor Military Band") as it is."""
    name = re.sub(r'\s*\([^)]*\)\s*$', '', name.strip())
    if name.count(',') == 1 and not re.search(r'\b(band|orchestra|quartet|quartette|trio|chorus|company|ensemble|choir|sextet|duo)\b', name, re.I):
        last, first = (p.strip() for p in name.split(','))
        return f'{first} {last}'
    return name


def performers(d):
    """The side's primary performers, in the Library's spelling and capitals (its contributors list), joined."""
    if not d.get('primary'):
        return ''
    names = {}
    for c in d.get('contributors') or []:
        n = c.split(' -- ')[0].strip()
        names.setdefault(n.lower(), n)
    out = []
    for p in d['primary']:
        n = person(names.get(p.strip().lower(), p.strip().title()))
        if n and n not in out:
            out.append(n)
    return ' and '.join(out) if len(out) < 3 else ', '.join(out[:-1]) + ' and ' + out[-1]


def screen_terms():
    """The private screen: one pattern a line, each matched at the start of a word, any case ('#' starts a note).
    None if there is no list, or nothing in it."""
    if not os.path.exists(SCREEN):
        return None
    terms = [x.strip() for x in open(SCREEN, encoding='utf-8') if x.strip() and not x.startswith('#')]
    return re.compile(r'\b(' + '|'.join(terms) + r')', re.I) if terms else None


def clean(t):
    return re.sub(r'\s+', ' ', str(t or '').replace('|', '/')).strip()


# Titles whose accented letters the Library's records lost (each one a U+FFFD), as the sides' own labels give them:
# from the Discography of American Historical Recordings (adp.library.ucsb.edu) by matrix number, which keeps them,
# where noted, and otherwise only the lost letter put back (audit T6, 4 Dec 2026). The Library's wording stands
# otherwise ("March héroïque", not the Discography's "Marche héroïque").
LOST = {
    'loc-jukebox-249475-boh-me-valtzer-di-musetta': 'Bohème : Valtzer di musetta',       # Victor B-3824
    'loc-jukebox-124581-rom-o-et-juliette-valse': 'Roméo et Juliette valse',              # Victor B-4305
    'loc-jukebox-126740-march-h-ro-que': 'March héroïque',                                # Victor C-6446 (Discography)
    'loc-jukebox-130310-n-rodin-kalop': 'Národin kalop',                                  # Victor B-10337 (Discography)
    'loc-jukebox-244964-d-o-de-la-equitaci-n': 'Dúo de la equitación',                    # Victor H-91 (Discography)
    'loc-jukebox-6322-m-xico-espa-a': 'México España',                                    # Victor 101-Z
    'loc-jukebox-23870-serenato-com-gentil': "Serenato : Com'è gentil",                   # Victor B-19974
    'loc-jukebox-28623-allra-k-raste-min': 'Allra käraste min',                           # Victor B-21715
    'loc-jukebox-29019-d-dola': 'Dodola',                                                 # Victor C-21883 (Discography)
    'loc-jukebox-32106-dans-p-logen': 'Dans på logen',                                    # Victor B-22752
    'loc-jukebox-63411-tele-van-av-ros': 'Tele van a város',                              # Victor B-26766 (Discography)
    'loc-jukebox-70939-emilia-kering': 'Emilia (Keringő)',                                # Victor B-30618 (Discography: Emily (Waltz))
    'loc-jukebox-71549-hunc-ut-a-l-ny-p-risban': 'Huncut a lány Párisban',                # Victor B-31029 (Discography: Parisban huncut a lany!)
}


def main():
    ap = argparse.ArgumentParser()
    first = next(s['start'] for s in json.load(open(os.path.join(ROOT, 'src', 'stations.json'), encoding='utf-8'))['stations'] if s['key'] == 'jukebox')
    ap.add_argument('--start', default=first, help="the Monday of the Jukebox's first week (its first year group); default: its start in src/stations.json")
    ap.add_argument('--no-screen', action='store_true', help='build from held.json alone, without the private screen list: new sides go unchecked')
    a = ap.parse_args()
    # The screen fails closed (audit S3, 2 Dec): a missing list stops the build rather than skipping the screen quietly.
    hate = None if a.no_screen else screen_terms()
    if not a.no_screen and not hate:
        sys.exit(f'catalog.py: no screen list at {SCREEN} (or nothing in it). Set ND_JUKEBOX_SCREEN to where the list is, or run '
                 'with --no-screen to build from held.json alone: sides it holds stay out, but sides new to the survey go unchecked.')
    items = [x for x in json.load(gzip.open(os.path.join(HERE, 'items.json.gz'), 'rt'))['items'] if x['identifier'].startswith('loc-jukebox-')]
    rows = json.load(gzip.open(os.path.join(HERE, 'details.json.gz'), 'rt'))['rows']
    hp = os.path.join(HERE, 'held.json')
    hj = json.load(open(hp))
    held = set(hj['ids'])
    heard = set(hj.get('heard', {}))  # Matt's decisions, after listening, to hold a side, whatever the list says
    cleared = hj.get('cleared', {})  # Matt's decisions, after listening, to air a side a rule or the screen held
    if hate:  # the Archive's title and the Library's, as the first screen read them (1 Dec)
        new = sorted(x['identifier'] for x in items if x['identifier'] not in held | heard and x['identifier'] not in cleared
                     and hate.search(str(x.get('title') or '') + ' ' + str((rows.get(x['identifier']) or {}).get('loc_title') or '')))
        if new:
            held.update(new)
            json.dump({**hj, 'ids': sorted(held)}, open(hp, 'w'), indent=1, ensure_ascii=False)
        print(f'screened: every title checked against the private list; {len(new)} more side{"s" if len(new) != 1 else ""} held')
    else:
        print('NOT SCREENED (--no-screen): sides new to the survey were not checked for slurs; held.json alone kept sides out')
    # A file the measuring run (.github/workflows/measure.yml) found no sound in: not a recording we can play.
    mp = os.path.join(ROOT, 'catalog', 'measurements.json')
    # Its length as measured, where it has been: a file can be far shorter than the Archive lists it (1.5 s of silence).
    meas = {(m['id'], m['f']): m for m in (json.load(open(mp))['files'] if os.path.exists(mp) else []) if m.get('pool') == 'juke'}
    dead = {k for k, m in meas.items() if m.get('error')}
    why = {'caricature': 0, 'heard': 0, 'title': 0, 'troupe': 0, 'no file': 0, 'no sound': 0, 'length': 0, 'cut off': 0, 'year': 0, 'another take': 0}
    best = {}
    for x in items:
        d = rows.get(x['identifier']) or {}
        ok = x['identifier'] in cleared
        if 'ethnic characterizations' in subjects(x) and not ok:
            why['caricature'] += 1; continue
        if x['identifier'] in heard:
            why['heard'] += 1; continue
        if x['identifier'] in held and not ok:
            why['title'] += 1; continue
        if TROUPE.search(performers(d)) and not ok:
            why['troupe'] += 1; continue
        if not d.get('f') or not d.get('secs') or d.get('dark') or 'error' in d:
            why['no file'] += 1; continue
        if (x['identifier'], d['f']) in dead:
            why['no sound'] += 1; continue
        if not 25 <= d['secs'] <= 600:  # a file cut short (2 s of an oratorio, 16 s of a cakewalk), or one 15 minutes long
            why['length'] += 1; continue
        # A file the Archive has only the start of: shorter as measured than as listed, and nearly always cut at a
        # 4 KB boundary, with no run-out (970 of the measured files; a whole file measures within 5% of its listing).
        m = meas.get((x['identifier'], d['f']))
        if m and m.get('dur') and m['dur'] < 0.95 * d['secs']:
            why['cut off'] += 1; continue
        y = year_of(x)
        if not 1900 <= y <= 1925:
            why['year'] += 1; continue
        k = matrix(x, d)
        if k in best:
            why['another take'] += 1
            o = best[k][0]
            if ((x.get('downloads') or 0), -int(re.match(r'loc-jukebox-(\d+)', x['identifier'])[1])) <= ((o.get('downloads') or 0), -int(re.match(r'loc-jukebox-(\d+)', o['identifier'])[1])):
                continue
        best[k] = (x, d, y)
    e = sorted((y, x['identifier'], f"{x['identifier']}|{d['f']}|{round(d['secs'])}|{y}|{clean(LOST.get(x['identifier']) or d.get('loc_title') or x.get('title'))}|{clean(performers(d))}") for x, d, y in best.values())
    lib = {'k': 'jukebox', 'start': a.start,
           'note': "The Jukebox's library (research/jukebox/catalog.py): a year a week, from start; tools/ndlib.jukebox_crate gives a week's records.",
           'groups': [{'y': g, 'from': f, 'to': t} for g, f, t in GROUPS],
           'e': [row for _, _, row in e]}
    with open(os.path.join(ROOT, 'catalog', 'jukebox.json'), 'w', encoding='utf-8') as f:
        f.write('{' + ','.join(f'"{k}":' + json.dumps(lib[k], ensure_ascii=False, separators=(',', ':')) for k in ('k', 'start', 'note', 'groups')))
        f.write(',"e":[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in lib['e']) + '\n]}\n')
    # What the build left out, and why, for the site's list of what doesn't air (tools/site_pages.py): counts only, so
    # no title the screen holds is written out.
    with open(os.path.join(HERE, 'left-out.json'), 'w', encoding='utf-8') as f:
        json.dump({'note': ('Sides the Jukebox build (catalog.py) leaves out, by reason, for the site\'s list of what doesn\'t air: '
                            'caricature, the Library\'s "ethnic characterizations" genre; heard, held after Matt listened; title, a slur or a '
                            'minstrel-show word in the title (held.json); troupe, minstrel troupes and blackface acts, by performer; the rest, '
                            'files that are missing, silent, cut off at the Archive, too short or long, of a year outside 1900 to 1925, or a '
                            'second take of a side that plays.'),
                   'sides': len(items), 'plays': len(lib['e']), 'left out': dict(why)}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    by = {}
    for y, _, _ in e:
        g = next(g for g, f, t in GROUPS if f <= y <= t)
        by[g] = by.get(g, 0) + 1
    print(f"{len(lib['e'])} sides of {len(items)}; left out: " + ', '.join(f'{k} {v}' for k, v in why.items()))
    print('with a performer:', sum(1 for r in lib['e'] if r.split('|')[5]), '; by week: ' + ' '.join(f'{g}:{n}' for g, n in by.items()))


if __name__ == '__main__':
    main()
