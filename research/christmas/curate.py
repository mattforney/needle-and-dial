#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Christmas picks: from the survey (found.json), what each station plays from 14 Dec to New Year's Day.

Matt's calls (1 Dec 2026): 14 Dec to New Year's Day; a few holiday programs a day, building to Christmas Eve and
Christmas Day, each at most once a day; New Year's episodes on 31 Dec and 1 Jan; WJBX mixes its Christmas sides from
any year into Christmas Eve and Christmas Day; KAPO airs Apollo 8's Christmas Eve tape at its original hour.

Writes picks.json beside itself, for details.py (on GitHub's servers) to finish: the 78s' and concerts' files are
looked up there, and every new file measured.
  otr        per station and series: the episodes whose title is a holiday one, "file|seconds|title|date|kind",
             kind xm (Christmas) or ny (New Year's). A Christmas word counts whatever the date; a winter word (sleigh,
             snowman) or "holiday" only on an episode that aired from 1 Dec to 2 Jan; an airdate alone doesn't, since
             the survey can't tell a Christmas show from an ordinary one that aired that week.
  storytime  LibriVox's Christmas readings in English: stories (6 1/2 to 60 minutes, as Story Hour's run) and poems
             (under 5 minutes), "file|seconds|title|author" under their item
  gramophone the Christmas 78s to look up: one record per title and performer, the most played; and the hymns Matt
             keeps for Christmas (GRAMOPHONE_HYMNS), one of them a single side of an album, by its file
  tapers     the New Year's Eve concerts to look up, by the bands the station plays
  jukebox    WJBX's Christmas sides, from the library
"""
import json, os, re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
XMAS = re.compile(r"christmas|xmas|x-mas|santa claus|\bsantas?\b(?!\s+(fe|anita|barbara|monica|rosa|cruz|clara|ana|maria|catalina))|scrooge|nativity|yule|tiny tim|kringle|"
                  r"st\.? nick|\bnoel\b|wise men|\bmagi\b|bethlehem|manger|mistletoe|twas the night", re.I)
WINTER = re.compile(r"sleigh|snowman|reindeer|stocking|tinsel|eggnog|fruitcake|toyland|\belves\b|\belf\b|chimney|jingle|\bcarol(s|ers|ing)?\b|holiday", re.I)
NEWYEAR = re.compile(r"new year|\bnye\b", re.I)
# Not Christmas (5 Dec 2026, the library build): Santa as a saint's name in a place or a person's name (Rancho Santa
# Gertrudes, Santa Anna's Treasure), Annie Christmas (a river legend) and Jingles (Wild Bill Hickok's partner). A word
# that only may be Christmas (the Wise Men, a manger, Twelfth Night) counts in December, as a winter word does: This
# Is Your FBI's "The Two Wise Men" went out on 5 November.
NOT_XMAS = re.compile(r"\bsan(ta|to)?\s+(fe|anita|barbara|monica|rosa|cruz|clara|ana|anna|maria|catalina|teresa|gertrud\w*|ynez|inez|lucia|rita|paula|elena|isabel)\b|"
                      r"annie christmas|\bjingles\b", re.I)
def jukebox_side(title):
    """Whether a Jukebox side is one of its Christmas sides, by its title: those play on Christmas Eve and Christmas Day
    (picks), and, from 7 Dec 2026, only then (Matt's call, 6 Dec: tools/ndlib.py jukebox_crate keeps them out of the
    Jukebox's ordinary weeks)."""
    return bool((XMAS.search(title) or re.search(r'sleigh|toyland|mistletoe', title, re.I))
                and not re.search(r'santa lucia|comare santa|mangerico|allah', title, re.I))


WEAK = re.compile(r"wise (men|guys)|\bmagi\b|bethlehem|manger|\bnoel\b|twelfth night", re.I)


def kind_of(t, d):
    """xm (Christmas), ny (New Year's) or None, for an episode titled t and broadcast on d (YYYY-MM-DD or none)."""
    t = NOT_XMAS.sub(' ', t)
    inseason = bool(d) and (d[5:7] == '12' or (d[5:7] == '01' and d[8:10].isdigit() and int(d[8:10]) <= 2))
    if NEWYEAR.search(t): return 'ny'
    if XMAS.search(WEAK.sub(' ', t)): return 'xm'
    return 'xm' if inseason and (WEAK.search(t) or WINTER.search(t)) else None


def otr(found):
    out = {}
    for key in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh'):
        st, seen = [], set()  # one episode of a title a station: the same story again (Back for Christmas, three times) waits a year
        for s in found[key]['series']:
            eps = []
            for h in s.get('holiday', []):
                t, d = clean(h['title']), h['date'] or date_in(h['title']) or date_in(h['file'])
                if re.search(r'incomplete', t, re.I): continue
                kind = kind_of(t, d)
                if not kind or not 300 <= h['secs'] <= 3700: continue
                k = re.sub(r'\s*\(.*?\)\s*', ' ', t.lower())
                k = re.sub(r'\W+', ' ', k).strip()
                if k in seen: continue
                seen.add(k)
                eps.append(f"{h['file']}|{round(h['secs'])}|{t}|{d}|{kind}")
            if eps: st.append({'i': s['item'], 'n': s['series'], 'e': eps})
        out[key] = st
    return out


def clean(t):
    t = re.sub(r'\s*\(\d+-\d+\)\s*\d+\s*\d+m\d*s?$', '', t)        # Suspense's file notes: "(128-44) 28057 29m12s"
    t = re.sub(r'^[A-Za-z .&]*?\d{6}\s+\d{2,4}\s+', '', t)           # "Suspense 431223 071 Back for Christmas"
    t = re.sub(r'^[A-Za-z .&]*?\d{2,4}-\d{2}-\d{2}\s*(\(\d+\))?\s*', '', t)  # "Phil Harris 46-12-29 (014) ...", "JB 1950-01-01 ..."
    t = re.sub(r'\s*\(reused script\)', '', t, flags=re.I)                 # Gunsmoke's note on a script played again
    return re.sub(r'\s+', ' ', t).strip(' -_')


def date_in(t):
    m = re.search(r'(?<!\d)(\d{2}|\d{4})-(\d{2})-(\d{2})(?!\d)', t) or re.search(r'(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)', t)
    if not m or not (1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(3)) <= 31): return ''
    y = int(m.group(1)); y += 1900 if y < 100 else 0
    return f'{y:04d}-{m.group(2)}-{m.group(3)}' if 1930 <= y <= 1965 else ''


# Stories that stand alone: collections of Christmas short works and single stories, one reading of each. Left out:
# readings in other languages, collections that only include a Christmas story or two, novels read a chapter at a
# time (they don't stand alone), and sung carol collections.
ENGLISH_SKIP = re.compile(r'wigilja|святочн|dostoyevsky|easter lily|la boh|little dramas|harper.s young|^short stories|christie.s christmas|little colonel|'
                          r'christmas, a story|ben pepper|no thoroughfare|davy and the goblin|bunch of keys|carol collection|the dead$|cricket on the hearth|thompson hall|'
                          r'christmas angel|good-will to dogs|outside of eden', re.I)


def storytime(found):
    items, titles = [], set()
    for d in found['storytime']['items']:  # most played first, so the first reading of a title is the one kept
        if ENGLISH_SKIP.search(str(d.get('title') or '')) or ENGLISH_SKIP.search(d['item']): continue
        tk = re.sub(r'\W+', ' ', re.sub(r'\(.*?\)|version \d+|, by .*$', '', str(d.get('title') or '').lower())).strip()
        if tk in titles: continue
        titles.add(tk)
        lic = str(d.get('license') or '')
        if lic and 'publicdomain' not in lic: continue
        stories, poems = [], []
        # A LibriVox poem item (".poem_librivox") is one poem read by many: its first reading is kept.
        secs = d['sections'][:1] if '.poem' in d['item'] else d['sections']
        for s in secs:
            t = s['title'] or s['file'].rsplit('/', 1)[-1].rsplit('.', 1)[0]
            line = f"{s['file']}|{round(s['secs'])}|{t}|"
            if 390 <= s['secs'] <= 3600: stories.append(line)
            elif 30 <= s['secs'] < 300: poems.append(line)
        if stories or poems: items.append({'i': d['item'], 'n': d.get('title'), 'a': d.get('creator'), 'stories': stories, 'poems': poems})
    return items


# Hymns Matt heard among the records left out of The Gramophone by hand on 25 Nov and kept for Christmas only (3 Dec),
# though their titles don't say Christmas: item, title, performer, year, and for one side of an item whose other sides
# play all year, its file (its title then the record's own, not the item's).
GRAMOPHONE_HYMNS = [
    ('78_jesus-my-lord-my-god-my-all_john-mccormack_gbia0044042a', 'Jesus, My Lord, My God, My All', 'John McCormack', 1918),
    ('78_take-the-name-of-jesus-with-you_harrison-and-anthony_gbia0018315a', 'Take the Name of Jesus With You', 'Harrison and Anthony', 1900),
    ('78_hosanna-in-the-highest_haydn-quartette_gbia0362657a', 'Hosanna In The Highest', 'Haydn Quartette', 1898),
    ('78_holy-holy-holy-lord-god-almighty_the-calvary-choir-and-the-choir-of-boys-of-st_gbia0078059a', 'Holy, Holy, Holy! Lord God Almighty!',
     'The Calvary Choir and the Choir of Boys of St. Andrews Church, N. Y.', 1917),
    ('78_nearer-my-god-to-thee_trinity-mixed-quartette_gbia0330097a', 'NEARER MY GOD TO THEE', 'TRINITY MIXED QUARTETTE', 1921),
    # Rossini's Domine Deus, sung by Caruso: side 1 of a 1920 Victrola album the Archive files as "CARMEN"; Caruso's
    # other sides on it play all year (Matt's call, 3 Dec)
    ('78_carmen-volumes-i-and-ii_enrico-caruso-rossini_gbia8006672', 'Domine Deus (Praise Forever to God, the Father)', 'Enrico Caruso', 1920,
     '01 - Domine Deus (Praise Forever to God, the Fa.mp3'),
]


def gramophone(found):
    best = {}
    for d in found['gramophone']['items']:
        k = (re.sub(r'\W+', ' ', str(d.get('title')).lower()).strip(), re.sub(r'\W+', ' ', str(d.get('creator')).lower()).strip())
        if k not in best or (d.get('downloads') or 0) > (best[k].get('downloads') or 0): best[k] = d
    out = [{'item': d['item'], 'title': d.get('title'), 'creator': d.get('creator'), 'year': d.get('year')} for d in best.values()]
    have = {x['item'] for x in out}
    return out + [dict({'item': h[0], 'title': h[1], 'creator': h[2], 'year': h[3]}, **({'file': h[4]} if len(h) > 4 else {}))
                  for h in GRAMOPHONE_HYMNS if h[0] not in have]


def tapers(found):
    return [d for d in found['tapers']['items'] if str(d.get('date') or '')[5:10] == '12-31' and d['band'] != 'Grateful Dead']


def main():
    found = json.load(open(os.path.join(HERE, 'found.json')))
    picks = {'otr': otr(found), 'storytime': storytime(found), 'gramophone': gramophone(found), 'tapers': tapers(found),
             'jukebox': [s for s in found['jukebox']['sides'] if int(s.split('|')[3]) <= 1924 and jukebox_side(s.split('|')[4])]}
    json.dump(picks, open(os.path.join(HERE, 'picks.json'), 'w'), ensure_ascii=False, indent=1)
    for key, st in picks['otr'].items():
        n = defaultdict(int)
        for s in st:
            for e in s['e']: n[e.rsplit('|', 1)[1]] += 1
        print(f"{key:9} Christmas {n['xm']:3}  New Year {n['ny']:3}  ({', '.join(f'{s['n']} {len(s['e'])}' for s in st)})")
    print('storytime', len(picks['storytime']), 'items;', sum(len(x['stories']) for x in picks['storytime']), 'stories,', sum(len(x['poems']) for x in picks['storytime']), 'poems')
    print('gramophone', len(picks['gramophone']), 'records to look up; tapers', len(picks['tapers']), "New Year's Eve shows; jukebox", len(picks['jukebox']), 'sides')


if __name__ == '__main__':
    main()
