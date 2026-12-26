#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The news's copy: a day a file, news/YYYY-MM-DD.md, named by the Eastern date it airs (docs/news.md).

Each day is written as of midnight Eastern on the same date 28 years before (2027's calendar is 1999's): its first line
says that date, and a section for each piece holds the stories its anchor reads, a paragraph each, and its sources,
which aren't read. The opens and closes around each piece are the station's takes (audio/announcements, and the
sounders under the opens, audio/sounders), so a piece's copy is its stories alone. NND News Radio's and WEMP News' five
pieces are every day's; KOTW's two, its newscast from Monday to Friday and its weather every day, go in together
(wanted()).

    # Monday 11 January 1999
    pron: Netanyahu /nˌɛtənjˈɑhu/

    ## nnd-top
    The first story.

    The second story.

    Sources: AP, 10 Jan · ...

How a name is said: tools/voices/scripts.txt's "pron:" lines for every station and the anchor's own (voices()), then
news/pron.txt's for every day, then the day's own before its first piece, each winning over the one before. A piece's
hash is of its stories and how the names in them are said, so a recording is known to be of the copy as it stands
(tools/news/store.py todo) and a name said differently records it again.

A piece is its open, a breath, the stories, a breath, its close (src/page/06-sounds.js newsPick), and takes the time
that needs in its break, up to its slot (src/engine/06-talk.js newsBlock and dayNews: 2:00 at the top of the hour, 1:00 at
the half hour and for the weather, 3:00 for KOTW's newscast), the commercials taking up the rest. So the stories can run as
long as the slot less the longest open and close the piece can have (budget(), from the takes), and are written to run just under it;
the recorder (record.py) measures each piece and works out the time it takes (took()).

  python3 tools/news/newscopy.py [DAYS]     # check the copy and news/pron.txt: each day's pieces and their estimated length
"""
import datetime, hashlib, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COPY = os.path.join(ROOT, 'news')
SHARED = os.path.join(COPY, 'pron.txt')  # how names are said, for every day
YEARS = 28  # the Gregorian calendar repeats every 28 years from 1901 to 2099: 11 January 2027 is a Monday, as in 1999
# Each anchor's pace, words a minute, for an estimate before the copy is recorded: as the voices read the 10 Dec doc's
# sample day (20 Dec 2026), NND News Radio's 156 to 160, WEMP News' 169 to 181 for the stories and 195 for the weather;
# and KOTW News' first week (25 Dec 2026), 175 to 186 for its newscasts and 184 to 210 for its weather.
WPM = {'nnd': 158, 'wempnews': 178, 'kotwnews': 181}
MARGIN = 0.3  # seconds a piece keeps clear of the end of its slot
SHORT = 15  # seconds under the most a piece can take where the check says it's short (the rhythm of the clock, not a rule)
# The pieces a day has, by key: whose newscast (its anchor reads it), and which part of the break. The engine's keys
# (src/engine/06-talk.js newsBlock: the network's, then the station's own and its weather; dayNews: the daytimer's one
# newscast a day, and its weather).
PIECES = {'nnd-top': ('nnd', 'top'), 'nnd-bottom': ('nnd', 'bottom'),
          'wempnews-top': ('wempnews', 'top'), 'wempnews-bottom': ('wempnews', 'bottom'), 'wempnews-wx': ('wempnews', 'wx'),
          'kotwnews-day': ('kotwnews', 'day'), 'kotwnews-wx': ('kotwnews', 'wx')}
KOTW, KOTW_FROM = ('kotwnews-day', 'kotwnews-wx'), '2027-01-11'  # its own pieces, and its first day on the air
TIMED = {'top': ('02', '04'), 'bottom': ('31', '32')}  # WEMP News' opens and closes give the time (tools/voices/package.py)
WX_CLOSE = ('06', '34')
SLOTS = {'top': 'NEWS_TOP', 'bottom': 'NEWS_BOTTOM', 'wx': 'NEWS_WX', 'day': 'NEWS_DAY'}  # the engine's names for the slots
PRON = re.compile(r"pron:\s*([\w'\u2019 -]+?)\s+/([^/]+)/(?:\s+/([^/]+)/)?")


def engine_numbers():
    """The slots' lengths and the breath between joined takes (the page joins the takes: newsPick), from the engine, so
    they can't drift apart."""
    talk = open(os.path.join(ROOT, 'src', 'engine', '06-talk.js'), encoding='utf-8').read()
    breaks = open(os.path.join(ROOT, 'src', 'engine', '02-breaks.js'), encoding='utf-8').read()
    got = {part: re.search(rf'\b{k} = (\d+(?:\.\d+)?)', talk) for part, k in SLOTS.items()}
    join = re.search(r'\bPROMO_JOIN = (\d+(?:\.\d+)?)', breaks)
    if not all(got.values()) or not join:
        sys.exit(f"newscopy.py: can't find {', '.join(SLOTS.values())} in src/engine/06-talk.js or PROMO_JOIN in src/engine/02-breaks.js")
    return {part: float(m[1]) for part, m in got.items()}, float(join[1])


def takes():
    """The opens and closes, by newscast and id: how far into each its voice starts (v0) and the take or its sounder ends
    (end), as the page joins them (tools/build.py announcements). One still waiting to be approved counts too (its approved
    is null): a new newscast's first copy is then recorded and heard between its takes, and all of it approved together.
    The build keeps such a take off the air."""
    out = {}
    m = json.load(open(os.path.join(ROOT, 'audio', 'announcements', 'manifest.json'), encoding='utf-8'))
    for st in m['stations']:
        for c in st['clips']:
            if c['kind'] in ('open', 'close', 'wxopen', 'wxclose'):
                out.setdefault(st['key'], {})[c['id']] = {'v0': c['voice'][0], 'end': c['voice'][1]}
    sp = os.path.join(ROOT, 'audio', 'sounders', 'manifest.json')
    for st in json.load(open(sp, encoding='utf-8'))['stations'] if os.path.exists(sp) else []:
        for c in st['clips']:
            if c['id'] in out.get(st['key'], {}):
                out[st['key']][c['id']] = {'v0': 0, 'end': c['seconds']}  # the open over its music, played whole
    return out


def around(key, have):
    """The opens and closes a piece can be joined between: every half hour's, for a newscast that gives the time (WEMP
    News), and otherwise the one it has all day (NND News Radio's, KOTW News')."""
    who, part = PIECES[key]
    t = have.get(who, {})
    o, c = TIMED.get(part, ('', ''))
    timed = ([f'open-{h}{o}' for h in range(1, 13)], [f'close-{h}{c}' for h in range(1, 13)]) if o else ([], [])
    if part == 'wx':
        timed = [], [f'wxclose-{h}{m}' for h in range(1, 13) for m in WX_CLOSE]
    all_day = ('wxopen', 'wxclose') if part == 'wx' else ('open', 'close')
    opens, closes = (ids if any(x in t for x in ids) else [one] for ids, one in zip(timed, all_day, strict=True))
    missing = [x for x in opens + closes if x not in t]
    return [t[x] for x in opens if x in t], [t[x] for x in closes if x in t], missing


def around_most(key, have, numbers):
    """What a piece adds to its stories at most: its longest open, the two breaths and its longest close."""
    opens, closes, missing = around(key, have)
    if missing:
        sys.exit(f"{key}: the takes around it aren't in audio/announcements: {', '.join(missing)}")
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


def pron_line(line):
    """A "pron:" line's words and phonemes, American and British ({'a', 'b'}), or None."""
    m = PRON.fullmatch(line)
    return (m[1], {'a': m[2], 'b': m[3] or m[2]}) if m else None


def shared():
    """news/pron.txt: how names are said in every day's news, and its problems."""
    out, problems = {}, []
    if not os.path.exists(SHARED):
        return out, problems
    for n, raw in enumerate(open(SHARED, encoding='utf-8'), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        got = pron_line(line) if line.startswith('pron:') else None
        if got:
            out[got[0]] = got[1]
        else:
            problems.append(f'news/pron.txt line {n}: "{line}" should be "pron: Words /phonemes/"')
    return out, problems


def voices():
    """The scripts' pronunciations for each anchor's voice: every station's, then the newscast's own block's
    (tools/voices/scripts.txt, as the takes are read)."""
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'voices'))
    from package import read_scripts  # noqa: PLC0415
    _, blocks, problems = read_scripts()
    if problems:
        sys.exit('\n'.join(['tools/voices/scripts.txt:'] + problems))
    return {b['station']['key']: {**read_scripts.pron, **b.get('pron', {})} for b in blocks if b.get('news')}


def applies(words, text):
    """Whether a pronunciation is for words in the text, as the voice's markup finds them (tools/voices/package.py say)."""
    return re.search(rf"(?<![\w\[]){re.escape(words)}(?![\w\]])", text) is not None


def air_src(day):
    """The date a day's news is as of, for the date it airs."""
    d = datetime.date.fromisoformat(day)
    return d.replace(year=d.year - YEARS)


def pieces(c):
    """The pieces a day's copy has, in the order of PIECES."""
    return [k for k in PIECES if k in c['p']]


def wanted(c, day):
    """The pieces a day's copy has to have: NND News Radio's and WEMP News' five, and KOTW's too once it has either of them:
    its newscast from Monday to Friday, and its weather every day."""
    own = KOTW[1:] if datetime.date.fromisoformat(day).weekday() > 4 else KOTW
    return [k for k in PIECES if k not in KOTW or (k in own and any(x in c['p'] for x in KOTW))]


def unwritten(c, day):
    """What to say of a day that KOTW is on the air with none of its news written: not a problem, as its breaks fill with
    commercials, but worth knowing."""
    return '' if day < KOTW_FROM or any(k in c['p'] for k in KOTW) else "no KOTW News: its copy isn't written, so commercials take its place"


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
            got = pron_line(line)
            if got and cur is None:
                out['pron'][got[0]] = got[1]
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
    for k in wanted(out, day):
        p = out['p'].get(k)
        if not p or not p['text']:
            problems.append(f'{k}: no stories')
        elif not p['sources']:
            problems.append(f'{k}: no sources')
    if KOTW[0] in out['p'] and KOTW[0] not in wanted(out, day):
        problems.append(f'{KOTW[0]}: KOTW News is on from Monday to Friday')
    return out, problems


def path(day):
    return os.path.join(COPY, f'{day}.md')


def read(day, said=None):
    """A day's copy from news/, each piece with the pronunciations for the names in it (its anchor's from the scripts,
    news/pron.txt's, the day's own, each winning over the one before) and a hash of its stories and those, for knowing
    a recording is of the copy as it stands."""
    text = open(path(day), encoding='utf-8').read()
    out, problems = parse(text, day)
    common, bad = shared()
    said = voices() if said is None else said
    out['pron'] = {**common, **out['pron']}
    for k, p in out['p'].items():
        every = {**said.get(PIECES.get(k, ('',))[0], {}), **out['pron']}
        p['pron'] = {w: ph for w, ph in every.items() if applies(w, p['text'])}
        p['hash'] = hashlib.sha256(json.dumps([p['text'], sorted(p['pron'].items())], ensure_ascii=False).encode()).hexdigest()[:12]
    return out, problems + bad


def days_of(spec):
    """Days from "2027-01-11..2027-01-17", "2027-01-11,2027-01-13" or a mix."""
    out = []
    for part in filter(None, re.split(r'[\s,]+', spec)):
        a, _, b = part.partition('..')
        d0 = datetime.date.fromisoformat(a)
        d1 = datetime.date.fromisoformat(b) if b else d0
        out += [(d0 + datetime.timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]
    return sorted(set(out))


def copy_days(since=''):
    """The days news/ has copy for, from since on."""
    if not os.path.isdir(COPY):
        return []
    return sorted(f[:-3] for f in os.listdir(COPY) if re.fullmatch(r'\d{4}-\d\d-\d\d\.md', f) and f[:-3] >= since)


def words(text):
    return len(re.findall(r"[\w'’-]+", text))


def main():
    spec = ' '.join(sys.argv[1:])
    days = days_of(spec) if spec else copy_days()
    have, numbers, said = takes(), engine_numbers(), voices()
    _, bad = shared()
    for x in bad:
        print('problem:', x)
    bad = len(bad)
    for day in days:
        if not os.path.exists(path(day)):
            print(f'{day}: no copy (news/{day}.md)')
            bad += 1
            continue
        c, problems = read(day, said)
        problems = [x for x in problems if not x.startswith('news/pron.txt')]  # said once, above
        print(f"{day}, as of {c['src']}:")
        for k in pieces(c):
            p = c['p'][k]
            if not p['text']:
                continue
            wpm = WPM[PIECES[k][0]]
            most, est = budget(k, have, numbers), words(p['text']) / wpm * 60
            say = 'long: cut' if est > most + 4 else 'short: add' if est < most - SHORT else 'about right'
            print(f"  {k}: {words(p['text'])} words, about {est:.0f} s at {wpm} a minute, of at most {most:.0f} s ({say}: about {most * wpm / 60:.0f} words fill it)")
        if unwritten(c, day):
            print('  note:', unwritten(c, day))
        for x in problems:
            print('  problem:', x)
        bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
