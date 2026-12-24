#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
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


# Titles whose accented letters the Library's records lost (each one a U+FFFD, or a "?"), as the sides' own labels give them:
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
    # Three more, lost to a "?" rather than a U+FFFD (audit T14, 14 Dec 2026), each by its matrix in the Discography:
    'loc-jukebox-24956-karnawa-owy': 'Karnawałowy',                                      # Victor B-20392 (Discography: Karnawałowy mazur)
    'loc-jukebox-27329-jesienne-wietrzyki-val-ik': 'Jesienne wietrzyki waleczyk',          # Victor B-21280 (Discography), Victor 72201's own
                                                                                          # title: the Library's "val?ik" leaves the letter unknown
    'loc-jukebox-72280-vide-sk-vih-k': 'Videňský Švihák',                                 # Victor B-31562 (Discography: Vienna dandy)
}


# Sets the Library's titles don't number all through, found by their discs (the survey's issue numbers) and the
# Discography of American Historical Recordings (DAHR), each side in playing order (Matt's call, 9 Dec 2026: add a
# record's missing parts where the Archive has them, and play its parts together, in order). A set of two years' sides
# plays in the later year's week, the year it was first whole (tools/ndlib.py jukebox_crate).
SETS = [
    # Columbia A1688, its two sides: "Tangled tunes, part 1" and "Tangled tunes" (matrices 28910 and 28965)
    ('loc-jukebox-747773-tangled-tunes-tangled-tunes-part-1', 'loc-jukebox-747772-tangled-tunes'),
    # Columbia A1652, its two sides: the Trovatore duet, part 1, and its end with Cesare Formichi (11300 and 11301)
    ('loc-jukebox-747877-mira-d-acerbe-lagrime-il-trovatore-mira-d-acerbe-lacrime-par', 'loc-jukebox-747806-mira-d-acerbe-lagrime'),
    # Victor 35680: La Scala's 1915 Cavalleria rusticana, its parts 1 and 2 by DAHR's series title: the Prelude with the
    # Siciliana, then the Prelude's end
    ('loc-jukebox-266440-prelude-and-siciliana', 'loc-jukebox-266441-prelude-part-2'),
    # Victor 35681: the same opera's chorus of villagers, in two parts (3017c and 3018c)
    ('loc-jukebox-266442-introduction-and-chorus-of-villagers', 'loc-jukebox-266443-chorus-of-villagers-part-2'),
    # Victor 35686 and 35685: the Easter hymn as Victor issued the La Scala set, its part 1 a 1919 Victor recording
    # (C-22529) with La Scala's 1915 part 2 (3030c)
    ('loc-jukebox-185931-easter-hymn-part-1', 'loc-jukebox-266961-easter-hymn-part-2'),
    # Victor 74509 (1917) and 634 (1922): Galli-Curci's Mad Scene from Lucia, "Il dolce suono" then "Mad scene, part 2"
    # (Spargi d'amaro pianto, B-26595)
    ('loc-jukebox-20110-il-dolce-suono', 'loc-jukebox-62842-mad-scene-part-2'),
]
# Easter records wait for Easter programming, as the Gramophone's do (Matt's call, 9 Dec 2026): a title the Gramophone's
# rule calls Easter's (research/library/build.py SACRED_EASTER, copied here as it stands: test_builders checks they
# agree), and Cavalleria rusticana's Easter hymn by its first words, and the Easter antiphon. Not a patriotic song's
# "resurrection" (the Gramophone reads the rule only among its sacred records; the Jukebox has no sacred list).
EASTER = re.compile(r"\beaster\b|^the palms\b|\(the palms\)|les rameaux|palm sunday|resurrection|\bis ris(e|en)\b|crucifix|stri[fv]e is o.er|"
                    r"jesus lives|christ arose|wsta[łl] pan|jezus [źż]yje|st\.? luke 23|^hosanna\W*$"
                    r"|inneggiamo|regina c[ao]e?li", re.I)
NOT_EASTER = re.compile(r'resurrection of ukraine', re.I)


def easter(title):
    return bool(EASTER.search(title or '')) and not NOT_EASTER.search(title or '')


# A side the Library credits to the wrong performer: the Mad Scene's first part, to Clement Barone, the flute obbligato.
CREDIT = {'loc-jukebox-20110-il-dolce-suono': 'Amelita Galli-Curci'}
# Sides gone from the Archive, by the weekly check, with no other copy there to play instead (Matt's call of 15 Dec
# 2026: replace a gone recording if the Archive has another copy, drop it if not). The check holds a gone file out of
# every week it drafts; this leaves it out of the library.
GONE = {
    # Ave Maria (Gounod), Florence Hayward, Victor 4251 (B-2179, 30 Jan 1905): gone on 12 Dec 2026; the library survey's
    # copies part (15 Dec) found no other copy of it on the Archive, the Great 78 Project's included
    'loc-jukebox-247316-ave-maria',
}


# A record in parts plays whole: its parts back to back, and none without the others (Matt's principle of 3 Dec 2026,
# from the Gramophone; joinParts in src/engine.js). Each Library of Congress side is its own item, so a set's sides are
# found by their titles: the same work, numbered part 1 to part n with none missing or twice, by the same performer in
# the same year. The work is the title's last comma-separated part once its number is off: "La gallina (Turkey-trot),
# Turkey-trot dance medley (Part 2)" is part 2 of "Turkey-trot dance medley". A side whose other parts the library
# doesn't have (Rhapsody in Blue's two are both here; the Mad Scene's part 2 is alone) is left as it is here.
PART_OF = re.compile(r'(?:,\s*|\s*\(\s*|\s+)(?:part|pt\.?)\s*(\d+|[ivx]+)\s*\)?\s*\.?\s*$', re.I)
ROMAN = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6, 'vii': 7, 'viii': 8, 'ix': 9, 'x': 10}


def part_of(title):
    """(work, n) for a title ending in its part's number ("…, part 2", "… (Part 1)", "…, pt. 1", "…, part III"), else None."""
    m = PART_OF.search(title or '')
    if not m:
        return None
    n = int(m[1]) if m[1].isdigit() else ROMAN.get(m[1].lower())
    work = re.sub(r'[^\w]+', ' ', title[:m.start()].split(',')[-1]).strip().lower()
    return (work, n) if n and work else None


def part_sets(lines, sets=SETS):
    """{identifier: (n, of, key)} for each side of a whole set among catalog lines ("id|f|secs|year|title|performer"):
    two or more sides of one work by one performer in one year, numbered 1 to n, and each of `sets` whose sides are all
    there. key: the identifier of its part 1."""
    groups, have = {}, set()
    for line in lines:
        i, _, _, y, t, a = line.split('|')[:6]
        have.add(i)
        w = part_of(t)
        if w:
            groups.setdefault((y, a, w[0]), []).append((w[1], i))
    out = {}
    for sides in groups.values():
        sides.sort()
        if len(sides) > 1 and [n for n, _ in sides] == list(range(1, len(sides) + 1)):
            for n, i in sides:
                out[i] = (n, len(sides), sides[0][1])
    for sides in sets:
        if all(i in have for i in sides):
            for n, i in enumerate(sides, 1):
                out[i] = (n, len(sides), sides[0])
    return out


def lone_parts(lines, marked, sets=SETS):
    """The sides held as parts alone: titled as a part ("…, part 2") but in no whole set, and those of `sets` with a side
    missing (none of a record plays without the rest)."""
    have = {line.split('|')[0] for line in lines}
    out = {line.split('|')[0] for line in lines if part_of(line.split('|')[4]) and line.split('|')[0] not in marked}
    for sides in sets:
        if not all(i in have for i in sides):
            out |= {i for i in sides if i in have}
    return out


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
    why = {'caricature': 0, 'heard': 0, 'title': 0, 'troupe': 0, 'no file': 0, 'no sound': 0, 'length': 0, 'cut off': 0, 'year': 0, 'another take': 0,
           'Easter': 0, 'part alone': 0, 'gone': 0}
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
        if x['identifier'] in GONE:
            why['gone'] += 1; continue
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
    e = sorted((y, x['identifier'], f"{x['identifier']}|{d['f']}|{round(d['secs'])}|{y}|{clean(LOST.get(x['identifier']) or d.get('loc_title') or x.get('title'))}|{clean(CREDIT.get(x['identifier']) or performers(d))}") for x, d, y in best.values())
    # A set's sides end their lines with their place in it and its key ("|1/2|loc-jukebox-70342-…"), as the Gramophone's
    # do with the first of those (one Archive item holds a whole set there, so its identifier is the key).
    kept = [(y, i, row) for y, i, row in e if not easter(row.split('|')[4])]
    why['Easter'] = len(e) - len(kept)
    e = kept
    sets = part_sets([row for _, _, row in e])
    alone = lone_parts([row for _, _, row in e], sets)
    why['part alone'] = len(alone)
    e = [(y, i, row + ('|%d/%d|%s' % sets[i] if i in sets else '')) for y, i, row in e if i not in alone]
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
                            'second take of a side that plays; Easter, kept for Easter programming, if there is some, as the Gramophone\'s Easter '
                            "records are (Matt's call, 9 Dec 2026); part alone, one part of a record in parts whose other parts the library "
                            "doesn't have (Matt's call, 9 Dec 2026: none of a record plays without the rest); gone, gone from the Archive with "
                            "no other copy there (Matt's call, 15 Dec 2026)."),
                   'sides': len(items), 'plays': len(lib['e']), 'left out': dict(why)}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    by = {}
    for y, _, _ in e:
        g = next(g for g, f, t in GROUPS if f <= y <= t)
        by[g] = by.get(g, 0) + 1
    print(f"{len(lib['e'])} sides of {len(items)}; left out: " + ', '.join(f'{k} {v}' for k, v in why.items()))
    print('with a performer:', sum(1 for r in lib['e'] if r.split('|')[5]), '; by week: ' + ' '.join(f'{g}:{n}' for g, n in by.items()))
    print(f'records in parts: {len(sets)} sides in {len({k for _, _, k in sets.values()})} sets, played whole; {len(alone)} parts alone, held')


if __name__ == '__main__':
    main()
