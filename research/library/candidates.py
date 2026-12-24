#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Library candidates: the library survey's findings (survey.py) sorted into what could go on each of the original ten
stations, for Matt to pick from (4 Dec 2026). It reads the survey's data beside it and the catalogs, and writes
candidates.json (every candidate with its counts and flags) and candidates.md (the summary).

What it sets aside, station by station, and why:

  old-time radio   an episode already on the air, or a second copy of one (the same air date); one not 22 to 33
                   minutes long (cut short, or not a half hour), except a serial's quarter-hour chapters; an
                   audition, rehearsal, promo or fragment; one part of a story in parts (they would play apart); a
                   Christmas or other holiday episode, or one aired 20 to 31 December (for the holiday programming)
  Story Hour       a story already on the air, or another reading of one; one under 5 or over 55 minutes; a
                   Christmas collection (for the holiday programming)
  the Taper's      a show that is stream-only or has private files; one under an hour
  Section
  Free Form        a track under 1½ or over 10 minutes; an album that isn't music (readings, podcasts)
  the Gramophone   a second copy of a record (the same title and performer), in the catalog or among the
                   candidates; a Christmas, New Year's or sacred record (for the Christmas programming); a pressing on
                   a label that reissued older records years later (American Music, Biltmore and others: copyright
                   before content); a sound-effects record. Its dates are the Archive's, as the catalog's are; a 1926
                   record waits for the week of 4 Jan 2027 (tools/ndlib.py)

Titles are screened against the private word list the Jukebox and the Gramophone share (~/screen/gramophone.txt, or
ND_LIBRARY_SCREEN): what it flags is held for Matt to hear, never printed unblotted. The Gramophone's performers go
through the troupe rule too. Without the list the script stops, unless run with --no-screen, which says so.

    python3 research/library/candidates.py [--no-screen]
"""
import argparse
import gzip
import json
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from screen import TROUPE, Screen  # noqa: E402

LIST = os.environ.get('ND_LIBRARY_SCREEN', os.path.expanduser('~/screen/gramophone.txt'))
SEASON = re.compile(r'\b(christmas|xmas|x-mas|santa|noel|yule|new year|easter|thanksgiving|hallowe.?en|valentine|holiday)', re.I)
NOT_EP = re.compile(r'\b(audition|rehearsal|promo|preview|trailer|incomplete|partial|excerpt|fragment|sample|aircheck|interview|announcement|bloopers?|outtakes?|missing|unaired)\b', re.I)
PART = re.compile(r'\b(part|pt\.?|chapter|chap\.?)\s*(\d+|one|two|three|four|five|six|i{1,3}|iv|v|vi)\b|\bep\.?\s*\d+\b', re.I)
SACRED = re.compile(r'\b(christmas|new year|hymn|sacred|religious|gospel|easter|carol)', re.I)
# Labels that pressed older records years later (1930s to 1950s): their discs are later publications, which Matt's
# screening principles keep off whatever the date the Archive gives (copyright before content).
REISSUE = {'American Music', 'Biltmore', "International Record Collectors' Club", 'Hot Record Society', 'Signature', 'Regal Zonophone',
           'Montgomery Ward', 'Commodore', 'UHCA', 'Jazz Information', 'Circle', 'Riverside', 'Herwin'}


def load(part):
    with gzip.open(os.path.join(HERE, part + '.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)


def catalog(key):
    with open(os.path.join(ROOT, 'catalog', key + '.json'), encoding='utf-8') as f:
        return json.load(f)


def compact(s):
    return re.sub(r'[^a-z0-9]+', '', str(s or '').lower())


class Flags:
    """The word list, or none (--no-screen): flagged(text) and blot(text)."""

    def __init__(self, path):
        self.screen = Screen(__import__('pathlib').Path(path)) if path else None

    def flagged(self, text):
        return bool(self.screen and self.screen.find(re.sub(r'[-_]', ' ', text)))

    def blot(self, text):
        return self.screen.blot(text) if self.screen else text


# ---- old-time radio ------------------------------------------------------------------------------------------------
SERIAL = {'OTRR_Planet_Man_Ver2_Singles'}  # plays in order (src/engine.js serial); its chapters run a quarter hour


def otr(F):
    d = load('otr')
    out = {}
    for st in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh'):
        cur = catalog(st)
        used = {s['i']: {e.split('|')[0] for e in s['e']} for s in cur['s']}
        rows = []
        for i, s in d['sets'].items():
            if st not in s['stations'] or 'episodes' not in s or not s['episodes']:
                continue
            on = used.get(i, set())
            serial = i in SERIAL
            keys_on = set()
            for e in s['episodes']:
                if e[0] in on:
                    keys_on.add(e[3] if len(e[3]) == 10 else compact(e[2]))
            why, seen, ok, held, seasonal = Counter(), set(), [], [], []
            for name, secs, title, date in sorted(s['episodes'], key=lambda e: (e[3] or '9', e[0])):
                key = date if len(date) == 10 else compact(title)
                text = f'{title} {name}'
                if name in on:
                    why['on the air'] += 1
                elif not ((600 <= secs <= 800) if serial else (22 * 60 <= secs <= 33 * 60)):
                    why['not a whole half hour' if not serial else 'not a whole chapter'] += 1
                elif NOT_EP.search(text):
                    why['audition, promo or fragment'] += 1
                elif not serial and PART.search(title):
                    why['one part of a story in parts'] += 1
                elif SEASON.search(text) or (len(date) == 10 and date[5:7] == '12' and date[8:] >= '20'):
                    why['holiday'] += 1
                    seasonal.append([name, secs, title, date])
                elif key in keys_on or key in seen:
                    why['a second copy'] += 1
                elif F.flagged(title):
                    why['held by the word list'] += 1
                    held.append(F.blot(title))
                else:
                    seen.add(key)
                    ok.append([name, secs, title, date])
            years = sorted(e[3][:4] for e in ok if e[3])
            rows.append({'set': i, 'title': s.get('title', ''), 'current': i in used, 'on': len(on), 'usable': len(ok), 'serial': serial,
                         'years': f'{years[0]}–{years[-1]}' if years else '', 'downloads': s.get('downloads') or 0,
                         'minutes': round(statistics.median([e[1] for e in ok]) / 60) if ok else 0, 'why': dict(why), 'held': held,
                         'seasonal': len(seasonal), 'episodes': ok, 'holiday': seasonal})
        out[st] = sorted(rows, key=lambda r: (not r['current'], -r['usable']))
    return out


# ---- Story Hour --------------------------------------------------------------------------------------------------
# Writers of stories in caricature dialect, held for Matt to hear one before any goes on (his screening principles);
# and writers whose stories sometimes carry slurs the titles don't show, for the screen of the stories' own words.
DIALECT = re.compile(r'(joel chandler harris|thomas nelson page|octavus roy cohen|hugh wiley|e\. ?k\. means|harris dickson|roark bradford|'
                     r'irwin russell|ruth mcenery stuart|ambrose e\. gonzales|virginia frazer boyle|irvin s\. cobb)', re.I)
WORDS = re.compile(r'(lovecraft|kipling|joseph conrad|jack london|mark twain|paul laurence dunbar|charles w\. chesnutt|thomas dixon|'
                   r'sax rohmer|edgar rice burroughs|john buchan|h\. rider haggard)', re.I)


def family(title):
    t = title.lower()
    for k, rx in [('Christmas', r'christmas|holiday'), ("Children's", r'child|kid|nursery|fairy|bedtime|animal'),
                  ('Ghost and horror', r'ghost|horror|weird|haunt|spook|vampire|halloween'), ('Science fiction', r'science fiction|sci-?fi'),
                  ('Mystery and detective', r'myster|detective|crime|sherlock'), ('Humor', r'humou?r|comic|funny'),
                  ('General short stories', r'short stor|story collection|short works|stories')]:
        if re.search(rx, t):
            return k
    return 'Other'


def storytime(F):
    d = load('storytime')
    cur = catalog('storytime')
    on = {e.split('|')[0] for s in cur['s'] for e in s['e']}
    told = {(compact(e.split('|')[2]), compact(e.split('|')[3])) for s in cur['s'] for e in s['e']}
    fams = defaultdict(lambda: {'collections': [], 'stories': [], 'why': Counter(), 'held': [], 'dialect': [], 'words': Counter()})
    seen = set(told)
    for i, c in sorted(d['collections'].items(), key=lambda kv: -(kv[1].get('downloads') or 0)):
        if 'stories' not in c:
            continue
        f = fams[family(c['title'])]
        f['collections'].append({'id': i, 'title': c['title'], 'downloads': c.get('downloads') or 0, 'current': c.get('current', False)})
        for name, secs, title, author, _album in c['stories']:
            key = (compact(title), compact(author))
            if name in on:
                f['why']['on the air'] += 1
            elif not 300 <= secs <= 3300:
                f['why']['under 5 or over 55 minutes'] += 1
            elif key in seen:
                f['why']['another reading of a story'] += 1
            elif F.flagged(title):
                f['why']['held by the word list'] += 1
                f['held'].append(F.blot(title))
            elif DIALECT.search(author):
                f['why']['a writer of dialect stories'] += 1
                f['dialect'].append(f'{title} ({author})')
            else:
                seen.add(key)
                if WORDS.search(author):
                    f['words'][author] += 1
                f['stories'].append([i, name, secs, title, author])
    out = {}
    for k, f in fams.items():
        authors = Counter(s[4] for s in f['stories'] if s[4])
        out[k] = {'collections': f['collections'], 'usable': len(f['stories']), 'hours': round(sum(s[2] for s in f['stories']) / 3600),
                  'authors': authors.most_common(12), 'why': dict(f['why']), 'held': f['held'], 'dialect': f['dialect'],
                  'screen_words': sum(f['words'].values()), 'stories': f['stories']}
    return out


# ---- Nocturne ------------------------------------------------------------------------------------------------------
def nocturne():
    d = load('nocturne')
    cur = catalog('nocturne')
    items = d['items']
    big = items.get(cur['i'], {})
    on_files = {t.split('|')[0] for w in cur['w'] for t in w['t']}
    missing = [[folder, [t for t in tracks if t[0] not in on_files]] for folder, tracks in big.get('works', {}).items()]
    missing = [m for m in missing if m[1]]
    chopin_now = {e.split('|')[0] for e in cur['f']}
    full = items.get('musopen-chopin-complete-works-flac', {})
    more_chopin = [t for tracks in full.get('works', {}).values() for t in tracks if os.path.basename(t[0]) not in chopin_now]
    return {'kickstarter_folders': len(big.get('works', {})), 'on_air_works': len(cur['w']), 'tracks_not_on_air': missing,
            'chopin_now': len(cur['f']), 'chopin_complete': sum(len(t) for t in full.get('works', {}).values()),
            'chopin_complete_hours': round(sum(t[1] for tracks in full.get('works', {}).values() for t in tracks) / 3600, 1),
            'chopin_more': len(more_chopin), 'chopin_licence': full.get('licenseurl', '')}


# ---- The Taper's Section -------------------------------------------------------------------------------------------
# Acts whose sets are known for profanity: marked for Matt's call, not held (no rule on it yet).
EXPLICIT = {'Tenacious D', 'Butthole Surfers', 'Supersuckers', 'Hank Williams III', 'Ween'}


def tapers():
    d = load('tapers')
    cur = catalog('tapers')
    now = {s['i'] for s in cur['s']}
    shows = []
    why = Counter()
    for i, s in d['shows'].items():
        if 'tracks' not in s:
            why['no answer'] += 1
            continue
        mins = sum(t[1] for t in s['tracks']) / 60
        if i in now:
            why['on the air'] += 1
        elif s['restricted'] or s['private']:
            why['stream-only'] += 1
        elif mins < 60:
            why['under an hour'] += 1
        else:
            shows.append({'id': i, 'artist': s['artist'], 'date': s['date'], 'venue': s['venue'], 'city': s['coverage'], 'minutes': round(mins),
                          'tracks': len(s['tracks']), 'source': s['source'], 'downloads': s.get('downloads') or 0,
                          'sbd': bool(re.search(r'\b(sbd|soundboard|board|matrix|mtx)\b', s['source'] + ' ' + i, re.I)),
                          'explicit': s['artist'] in EXPLICIT, 'artist_on_air': any(c['a'] == s['artist'] for c in cur['s'])})
    return {'why': dict(why), 'shows': sorted(shows, key=lambda x: -x['downloads'])}


# ---- Free Form -----------------------------------------------------------------------------------------------------
NOT_MUSIC = re.compile(r'(poetry|spoken|reading|podcast|speech|audiobook|lecture|interview|radio show|field recording|conceptual writing|dictionary)', re.I)


def freeform(F):
    d = load('freeform')
    cur = catalog('freeform')
    now = {a['i'] for a in cur['s']}
    albums, why = [], Counter()
    for i, a in d['albums'].items():
        if 'tracks' not in a:
            why['no answer'] += 1
            continue
        fit = [t for t in a['tracks'] if 90 <= t[1] <= 600]
        subj = ' '.join(a['subject'])
        if i in now:
            why['on the air'] += 1
        elif NOT_MUSIC.search(subj + ' ' + a['album']):
            why['not music'] += 1
        elif len(fit) < 3:
            why['fewer than three tracks of 1½ to 10 minutes'] += 1
        elif 'creativecommons.org' not in a['licenseurl']:
            why['no Creative Commons licence'] += 1
        else:
            albums.append({'id': i, 'artist': a['artist'], 'album': a['album'], 'licence': re.sub(r'^https?://creativecommons\.org/(licenses|publicdomain)/', '', a['licenseurl']).strip('/'),
                           'subject': a['subject'][:6], 'tracks': len(fit), 'minutes': round(sum(t[1] for t in fit) / 60), 'downloads': a.get('downloads') or 0,
                           'explicit': a['explicit'] or bool(re.search(r'explicit|porn', subj, re.I)), 'held': [F.blot(t[2]) for t in fit if F.flagged(t[2] or '')]})
    return {'why': dict(why), 'albums': sorted(albums, key=lambda x: -x['downloads'])}


# ---- The Gramophone ----------------------------------------------------------------------------------------------
def gramophone(F):
    d = load('gramophone')
    cur = catalog('gramophone')
    have = {(compact(e.split('|')[4]), compact(e.split('|')[5])) for e in cur['e']}
    per = Counter(compact(e.split('|')[5]) for e in cur['e'])
    keep, why, held, troupe, season = [], Counter(), [], [], []
    for i, r in sorted(d['records'].items(), key=lambda kv: -(kv[1].get('downloads') or 0)):
        if not r.get('files'):
            why['no file of 100 to 330 seconds'] += 1
            continue
        perf = r['creator']
        subj = ' '.join(r['subject'])
        if (compact(r['title']), compact(perf)) in have:
            why['a second copy of a record'] += 1
        elif r['publisher'] in REISSUE:
            why['a later reissue'] += 1
        elif 'sound effect' in r['publisher'].lower() + ' ' + subj.lower():
            why['a sound-effects record'] += 1
        elif SACRED.search(r['title'] + ' ' + subj):
            why['Christmas, New Year’s or sacred'] += 1
            season.append(i)
        elif F.flagged(r['title']):
            why['held by the word list'] += 1
            held.append([i, F.blot(r['title']), r['date'][:4]])
        elif TROUPE.search(perf):
            why['held by the troupe rule'] += 1
            troupe.append([i, F.blot(r['title']), perf, r['date'][:4]])
        else:
            have.add((compact(r['title']), compact(perf)))  # one copy of each
            keep.append({'id': i, 'title': r['title'], 'performer': perf, 'year': r['date'][:4], 'label': r['publisher'], 'downloads': r.get('downloads') or 0,
                         'file': r['files'][0][0], 'secs': r['files'][0][1], 'subject': r['subject'][:4], 'cleared': r.get('cleared', False),
                         'already': per[compact(perf)]})
    return {'why': dict(why), 'records': keep, 'held': held, 'troupe': troupe, 'seasonal': season,
            'years': dict(sorted(Counter(r['year'] for r in keep).items()))}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--no-screen', action='store_true', help='build without the word list, and say so')
    a = ap.parse_args(argv)
    if not a.no_screen and not os.path.exists(LIST):
        sys.exit(f'no word list at {LIST} (or ND_LIBRARY_SCREEN): run with --no-screen to go without, which leaves titles unscreened')
    F = Flags(None if a.no_screen else LIST)
    out = {'screened': not a.no_screen, 'otr': otr(F), 'storytime': storytime(F), 'nocturne': nocturne(), 'tapers': tapers(),
           'freeform': freeform(F), 'gramophone': gramophone(F)}
    with gzip.open(os.path.join(HERE, 'candidates.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump(out, f, separators=(',', ':'), ensure_ascii=False)
    L = ['# Library candidates', '', 'Screened by the word list.' if out['screened'] else 'NOT SCREENED (--no-screen).', '']
    for st, rows in out['otr'].items():
        L += [f'## {st}', '', '| Set | Now | Usable | Years | Min | Held | Holiday | Set aside |', '|---|---|---|---|---|---|---|---|']
        L += [f"| {r['set']} | {r['on'] or ''} | {r['usable']} | {r['years']} | {r['minutes']} | {len(r['held'])} | {r['seasonal']} | "
              f"{', '.join(f'{k} {v}' for k, v in r['why'].items() if k != 'on the air')} |" for r in rows]
        L.append('')
    L += ['## Story Hour', '', '| Kind | Collections | Usable stories | Hours | Held | Dialect writers | Most stories by |', '|---|---|---|---|---|---|---|']
    L += [f"| {k} | {len(f['collections'])} | {f['usable']} | {f['hours']} | {len(f['held'])} | {len(f['dialect'])} | {', '.join(f'{a} {n}' for a, n in f['authors'][:6])} |"
          for k, f in sorted(out['storytime'].items(), key=lambda kv: -kv[1]['usable'])]
    n = out['nocturne']
    L += ['', '## Nocturne', '', f"Kickstarter folders {n['kickstarter_folders']}, on the air {n['on_air_works']}; tracks not on the air: {n['tracks_not_on_air']}; "
          f"Chopin now {n['chopin_now']}, complete works {n['chopin_complete']} ({n['chopin_complete_hours']} h), {n['chopin_more']} more", '']
    t = out['tapers']
    L += ['## The Taper’s Section', '', f"{len(t['shows'])} shows can play; set aside: {t['why']}", '']
    fr = out['freeform']
    L += ['## Free Form', '', f"{len(fr['albums'])} albums can play; set aside: {fr['why']}", '']
    g = out['gramophone']
    L += ['## The Gramophone', '', f"{len(g['records'])} records can play; set aside: {g['why']}; years {g['years']}", '']
    L += ['Held by the word list (blotted): ' + '; '.join(f'{x[1]} ({x[2]})' for x in g['held']), '']
    L += ['Held by the troupe rule: ' + '; '.join(f'{x[1]} by {x[2]} ({x[3]})' for x in g['troupe']), '']
    with open(os.path.join(HERE, 'candidates.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print('\n'.join(L[:12]))


if __name__ == '__main__':
    main(sys.argv[1:])
