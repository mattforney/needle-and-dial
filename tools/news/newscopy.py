#!/usr/bin/env python3
"""The news's copy: a day a file, news/YYYY-MM-DD.md, named by the Eastern date it airs (docs/news.md).

Each day is written as of midnight Eastern on the same date 28 years before (2027's calendar is 1999's): its first line
says that date, and a section for each piece holds the stories its anchor reads, a paragraph each, and its sources,
which aren't read. The opens and closes around each piece are the approved takes (audio/announcements, and the
sounders under the opens, audio/sounders), so a piece's copy is its stories alone.

    # Monday 11 January 1999
    pron: Netanyahu /nˌɛtənjˈɑhu/

    ## nnd-top
    The first story.

    The second story.

    Sources: AP, 10 Jan · ...

A piece is its open, a breath, the stories, a breath, its close (src/page/06-sounds.js newsPick), and takes the time
that needs in its break, up to its slot (src/engine/06-talk.js newsBlock: 2:00 at the top of the hour, 1:00 at the half
hour and for the weather), the commercials taking up the rest. So the stories can run as long as the slot less the
longest open and close the piece can have (budget(), from the approved takes), and are written to run just under it;
the recorder (record.py) measures each piece and works out the time it takes (took()).

  python3 tools/news/newscopy.py [DAYS]     # check the copy: each day's pieces and their estimated length
"""
import datetime, hashlib, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COPY = os.path.join(ROOT, 'news')
YEARS = 28  # the Gregorian calendar repeats every 28 years from 1901 to 2099: 11 January 2027 is a Monday, as in 1999
# Each anchor's pace, words a minute, for an estimate before the copy is recorded: as the voices read the 10 Dec doc's
# sample day (20 Dec 2026), NND News Radio's 156 to 160, WEMP News' 169 to 181 for the stories and 195 for the weather.
WPM = {'nnd': 158, 'wempnews': 178}
MARGIN = 0.3  # seconds a piece keeps clear of the end of its slot
SHORT = 15  # seconds under the most a piece can take where the check says it's short (the rhythm of the clock, not a rule)
# The pieces a day has, by key: whose newscast (its anchor reads it), and which part of the break. The engine's keys
# (src/engine/06-talk.js newsBlock: the network's, then the station's own and its weather).
PIECES = {'nnd-top': ('nnd', 'top'), 'nnd-bottom': ('nnd', 'bottom'),
          'wempnews-top': ('wempnews', 'top'), 'wempnews-bottom': ('wempnews', 'bottom'), 'wempnews-wx': ('wempnews', 'wx')}
TIMED = {'top': ('02', '04'), 'bottom': ('31', '32')}  # WEMP News' opens and closes give the time (tools/voices/package.py)
WX_CLOSE = ('06', '34')
PRON = re.compile(r"pron:\s*([\w'\u2019 -]+?)\s+/([^/]+)/(?:\s+/([^/]+)/)?")


def engine_numbers():
    """The slots' lengths and the breath between joined takes (the page joins the takes: newsPick), from the engine, so
    they can't drift apart."""
    talk = open(os.path.join(ROOT, 'src', 'engine', '06-talk.js'), encoding='utf-8').read()
    breaks = open(os.path.join(ROOT, 'src', 'engine', '02-breaks.js'), encoding='utf-8').read()
    got = {k: re.search(rf'\b{k} = (\d+(?:\.\d+)?)', talk) for k in ('NEWS_TOP', 'NEWS_BOTTOM', 'NEWS_WX')}
    join = re.search(r'\bPROMO_JOIN = (\d+(?:\.\d+)?)', breaks)
    if not all(got.values()) or not join:
        sys.exit("newscopy.py: can't find NEWS_TOP, NEWS_BOTTOM, NEWS_WX in src/engine/06-talk.js or PROMO_JOIN in src/engine/02-breaks.js")
    return {'top': float(got['NEWS_TOP'][1]), 'bottom': float(got['NEWS_BOTTOM'][1]), 'wx': float(got['NEWS_WX'][1])}, float(join[1])


def takes():
    """The approved opens and closes, by newscast and id: how far into each its voice starts (v0) and the take or its
    sounder ends (end), as the page joins them (tools/build.py announcements)."""
    out = {}
    m = json.load(open(os.path.join(ROOT, 'audio', 'announcements', 'manifest.json'), encoding='utf-8'))
    for st in m['stations']:
        for c in st['clips']:
            if c.get('approved') and c['kind'] in ('open', 'close', 'wxopen', 'wxclose'):
                out.setdefault(st['key'], {})[c['id']] = {'v0': c['voice'][0], 'end': c['voice'][1]}
    sp = os.path.join(ROOT, 'audio', 'sounders', 'manifest.json')
    for st in json.load(open(sp, encoding='utf-8'))['stations'] if os.path.exists(sp) else []:
        for c in st['clips']:
            if c.get('approved') and c['id'] in out.get(st['key'], {}):
                out[st['key']][c['id']] = {'v0': 0, 'end': c['seconds']}  # the open over its music, played whole
    return out


def around(key, have):
    """The opens and closes a piece can be joined between: every half hour's, for a newscast that gives the time."""
    who, part = PIECES[key]
    t = have.get(who, {})
    if part == 'wx':
        opens, closes = ['wxopen'], [f'wxclose-{h}{m}' for h in range(1, 13) for m in WX_CLOSE]
    else:
        o, c = TIMED[part]
        opens, closes = [f'open-{h}{o}' for h in range(1, 13)], [f'close-{h}{c}' for h in range(1, 13)]
    if not all(x in t for x in opens):
        opens = ['open'] if part != 'wx' else opens  # NND News Radio's are the same all day
    if not all(x in t for x in closes):
        closes = ['close'] if part != 'wx' else closes
    missing = [x for x in opens + closes if x not in t]
    return [t[x] for x in opens], [t[x] for x in closes], missing


def around_most(key, have, numbers):
    """What a piece adds to its stories at most: its longest open, the two breaths and its longest close."""
    opens, closes, missing = around(key, have)
    if missing:
        sys.exit(f"{key}: the takes around it aren't approved: {', '.join(missing)}")
    return max(x['end'] for x in opens) + 2 * numbers[1] + max(x['end'] - x['v0'] for x in closes)


def budget(key, have=None, numbers=None):
    """The longest a piece's stories can run, to where the voice ends in their file: its slot, less its longest open and
    close and the breaths between, and a margin."""
    have, numbers = takes() if have is None else have, numbers or engine_numbers()
    return math.floor((numbers[0][PIECES[key][1]] - around_most(key, have, numbers) - MARGIN) * 100) / 100


def took(key, end, have=None, numbers=None):
    """The time a piece takes in its break (catalog/news.json's length, src/engine/06-talk.js newsBlock), its stories'
    voice ending at end: with its longest open and close, to a tenth of a second up."""
    have, numbers = takes() if have is None else have, numbers or engine_numbers()
    return math.ceil((around_most(key, have, numbers) + end + MARGIN) * 10) / 10


def air_src(day):
    """The date a day's news is as of, for the date it airs."""
    d = datetime.date.fromisoformat(day)
    return d.replace(year=d.year - YEARS)


def parse(text, day):
    """A day's copy: {'src', 'pron', 'p': {key: {'text': paragraphs joined by newlines, 'sources'}}}, and its problems."""
    out, problems, cur, rest = {'src': None, 'pron': {}, 'p': {}}, [], None, []

    def flush():  # the lines since the last blank line or heading: a story, or the piece's sources
        if not rest:
            return
        para = ' '.join(rest)
        rest.clear()
        if cur is None:
            problems.append(f'"{para[:60]}": before the first piece')
        elif re.match(r'Sources?:', para):
            out['p'][cur]['sources'] = (out['p'][cur]['sources'] + ' ' + para.split(':', 1)[1].strip()).strip()
        else:
            out['p'][cur]['text'] = (out['p'][cur]['text'] + '\n' + para).strip()

    for line in (x.strip() for x in text.replace('\r\n', '\n').split('\n')):
        if not line:
            flush()
        elif line.startswith('# ') and out['src'] is None and cur is None:
            flush()
            m = re.fullmatch(r'# (\w+) (\d{1,2}) (\w+) (\d{4})', line)
            try:
                d = datetime.datetime.strptime(' '.join(m.groups()[1:]), '%d %B %Y').date() if m else None
            except ValueError:
                d = None
            if not d or d.strftime('%A') != m[1]:
                problems.append(f'"{line}" should be "# Weekday D Month YYYY", the date the news is as of')
                d = None
            out['src'] = d.isoformat() if d else ''
        elif line.startswith('pron:'):
            flush()
            m = PRON.fullmatch(line)
            if m and cur is None:
                out['pron'][m[1]] = {'a': m[2], 'b': m[3] or m[2]}
            else:
                problems.append(f'"{line}" should be "pron: Words /phonemes/", before the first piece')
        elif line.startswith('## '):
            flush()
            cur = line[3:].strip()
            if cur not in PIECES:
                problems.append(f'"{line}": a piece is one of {", ".join(PIECES)}')
            elif cur in out['p']:
                problems.append(f'{cur}: a second section for it')
            out['p'].setdefault(cur, {'text': '', 'sources': ''})
        else:
            rest.append(line)
    flush()
    want = air_src(day).isoformat()
    if out['src'] is None:
        problems.append(f'no first line "# {air_src(day).strftime("%A %-d %B %Y")}"')
    elif out['src'] and out['src'] != want:
        problems.append(f'as of {out["src"]}, but a day airing {day} is written as of {want}')
    for k in PIECES:
        p = out['p'].get(k)
        if not p or not p['text']:
            problems.append(f'{k}: no stories')
        elif not p['sources']:
            problems.append(f'{k}: no sources')
    return out, problems


def path(day):
    return os.path.join(COPY, f'{day}.md')


def read(day):
    """A day's copy from news/, with a hash of what its anchors read, for knowing a recording is of it."""
    text = open(path(day), encoding='utf-8').read()
    out, problems = parse(text, day)
    for p in out['p'].values():
        p['hash'] = hashlib.sha256(json.dumps([p['text'], sorted(out['pron'].items())], ensure_ascii=False).encode()).hexdigest()[:12]
    return out, problems


def days_of(spec):
    """Days from "2027-01-11..2027-01-17", "2027-01-11,2027-01-13" or a mix."""
    out = []
    for part in filter(None, re.split(r'[\s,]+', spec)):
        a, _, b = part.partition('..')
        d0 = datetime.date.fromisoformat(a)
        d1 = datetime.date.fromisoformat(b) if b else d0
        out += [(d0 + datetime.timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]
    return sorted(set(out))


def words(text):
    return len(re.findall(r"[\w'’-]+", text))


def main():
    spec = ' '.join(sys.argv[1:])
    days = days_of(spec) if spec else sorted(f[:-3] for f in os.listdir(COPY) if re.fullmatch(r'\d{4}-\d\d-\d\d\.md', f)) if os.path.isdir(COPY) else []
    have, numbers, bad = takes(), engine_numbers(), 0
    for day in days:
        if not os.path.exists(path(day)):
            print(f'{day}: no copy (news/{day}.md)')
            bad += 1
            continue
        c, problems = read(day)
        print(f"{day}, as of {c['src']}:")
        for k in PIECES:
            p = c['p'].get(k)
            if not p or not p['text']:
                continue
            wpm = WPM[PIECES[k][0]]
            most, est = budget(k, have, numbers), words(p['text']) / wpm * 60
            say = 'long: cut' if est > most + 4 else 'short: add' if est < most - SHORT else 'about right'
            print(f"  {k}: {words(p['text'])} words, about {est:.0f} s at {wpm} a minute, of at most {most:.0f} s ({say}: about {most * wpm / 60:.0f} words fill it)")
        for x in problems:
            print('  problem:', x)
        bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
