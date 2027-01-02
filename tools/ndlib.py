# SPDX-License-Identifier: MPL-2.0
"""Shared by build.py and snapshot.py: the station catalog, the weekly snapshot files, and what the build writes
into the page.

The schedule's settings come from the station table, src/stations.json, which the page's engine reads too (audit
M2 and M5): the weeks' start (EPOCH, Monday 23 Nov 2026, 00:00 US Central Standard Time, and from 7 Dec 2026
Monday 00:00 Eastern time, following daylight saving time: week_start), the load gap, the station break and its
first week, 6925's crate and the first weeks of the stations that start later.
"""
import base64
import datetime
import gzip
import hashlib
import json
import math
import os
import pathlib
import re
import subprocess
from functools import lru_cache

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLE = json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))
SITE = json.loads((ROOT / 'src' / 'site.json').read_text(encoding='utf-8'))  # the site's address, whether it's listed, and its accounts on other networks
_SCHEDULE = TABLE['schedule']
STARTS = {st['key']: st['start'] for st in TABLE['stations'] if st.get('start')}  # a station's first week, if it starts later
ORDER = ['ads', 'gramophone', 'whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'storytime', 'tapers', 'freeform', 'nocturne', 'mission', 'jukebox', 'numbers', 'am558', 'fm879', 'fm945', 'am1562', 'shoppers', 'wemp', 'kotw', 'news', 'weather', 'holiday']
EPOCH = datetime.datetime.fromisoformat(_SCHEDULE['epoch']['at'].replace('Z', '+00:00'))
WEEK = datetime.timedelta(days=7)
EASTERN = datetime.date.fromisoformat(_SCHEDULE['eastern']['from'])  # weeks from this Monday on Eastern time (audit C4)
SNAPSHOTS = ROOT / 'snapshots'
# Seconds of quiet before each recording, in which a phone loads it, and of station break before each program,
# from the week it starts: see their notes in src/stations.json.
GAP = _SCHEDULE['gap']['seconds']
BREAK, BREAK_FROM = _SCHEDULE['break']['seconds'], _SCHEDULE['break']['from']


def now():
    """The time now, or ND_NOW (for tests: 2026-12-01T12:00Z)."""
    env = os.environ.get('ND_NOW')
    return datetime.datetime.fromisoformat(env.replace('Z', '+00:00')) if env else datetime.datetime.now(datetime.timezone.utc)


def fields_of(o, out):
    """Every field of every string in o (a catalog), each line split at its bars, into the set out."""
    if isinstance(o, str):
        out.update(o.split('|'))
    elif isinstance(o, dict):
        for v in o.values():
            fields_of(v, out)
    elif isinstance(o, list):
        for v in o:
            fields_of(v, out)
    return out


def crate_levels(levels, crate, catalog):
    """A week's levels split for the page, its Jukebox records going to a file of their own (tools/build.py
    crates_out): the crate's (those of the items in crate) and the week's (the rest, and those of a crate item another
    station's catalog names too, a Christmas record the Gramophone plays at Christmas, say: audit A9, 8 Dec 2026)."""
    others = fields_of({k: v for k, v in catalog.items() if k != 'jukebox'}, set())
    return ({i: levels[i] for i in sorted(crate) if i in levels},
            {i: v for i, v in levels.items() if i not in crate or i in others})


def head_catalog(week=None, left_off=True):
    """The catalog as it stands in catalog/, one entry per station file. The Jukebox's library is far too big
    for a page, and it plays a year a week, so it stands as the records of schedule week `week` (by default next
    week, the one a snapshot drafted now is for): see jukebox_crate. The Gramophone's stands as the records that week
    may play: none still under copyright (gramophone_crate). An old-time radio station's, as that week's share of
    each series from where the week before left it (otr_crate, otr_left_off; left_off=False: each from its start,
    where only the items matter); Story Hour's as that week's crate of stories (story_crate), from where the week
    before left off the same way, and from the program blocks' first week its genre hours and author hour
    (blocks.story_nights, picking up from the snapshots of the weeks before: story_past)."""
    out = {k: json.loads((ROOT / 'catalog' / f'{k}.json').read_text(encoding='utf-8')) for k in ORDER if (ROOT / 'catalog' / f'{k}.json').exists()}
    k = week_index(now()) + 1 if week is None else week
    mine = season(k)
    if mine:
        out['holiday'] = mine  # Easter's week carries its programs where Christmas's carry theirs
    if 'jukebox' in out:
        out['jukebox'] = jukebox_crate(out['jukebox'], k)
    for key in ('nocturne', 'tapers'):
        if key in out:
            out[key] = without_works(out[key], near_season(k), key)
    crates = any(key in out for key in (*OTR, 'storytime')) or bool(out.get('gramophone', {}).get('s'))
    left = otr_left_off(k - 1) if left_off and crates else {}
    if 'gramophone' in out:
        out['gramophone'] = gramophone_crate(out['gramophone'], k)
        # Its Sunday-morning hour of sacred records (the owner's call of 6 Dec 2026): a crate of them a week (sacred_crate),
        # and in a week of program blocks their hours (w), as blocks.py works them out.
        if out['gramophone'].get('s'):
            import blocks  # noqa: PLC0415 (tools/blocks.py reads this module)
            w = blocks.sacred_hours(k, mine) if blocks.blocks_week(k) else []
            # one that a season plays too (Easter's four) waits, as an episode or a work of its does, that week and near it
            theirs = {_sacred_key(e) for e in ((near_season(k) or {}).get('gramophone') or {}).get('e', [])}
            lib = dict(out['gramophone'], s=[e for e in out['gramophone']['s'] if _sacred_key(e) not in theirs])
            out['gramophone'] = sacred_crate(lib, k, left.get('gramophone'), sacred_versions_before(k) if left_off else None,
                                             sum(e - a for a, e in w) / 3600 if w else 1.0)
            if w:
                out['gramophone']['w'] = w
    if any(key in out for key in (*OTR, 'storytime')):
        # Program blocks (tools/blocks.py) from their first week, in a week without Christmas or New Year's programs:
        # the evenings and the weekend marathons ('n'), and a crate without the series that play only in their slots
        # or the episodes the blocks play that week.
        import blocks  # noqa: PLC0415 (tools/blocks.py reads this module)
        # An evening goes round a season's programs at set times (Easter's), a marathon that would run into one gives way,
        # and the crate leaves out what they play, as it does the evenings', that week and in the two on either side.
        nights, near = blocks.blocks_week(k), near_season(k)
        for key in OTR:
            if key in out:
                lib = out[key]
                pb = break_for(k) or blocks.ID
                n = blocks.nights(key, lib, k, pb, blocks.set_spans(key, k, mine)) + blocks.clear_of(blocks.marathons(key, lib, k, pb), key, k, mine) if nights else []
                aired = {(p['i'], p['e']) for nt in n for p in nt['p']} | season_lines(near, key, lib)
                out[key] = otr_crate(blocks.crate_lib(key, lib, aired, k) if nights else lib, k, left.get(key))
                if n:
                    out[key]['n'] = n
        if 'storytime' in out:
            # Story Hour's genre hours and author hour ('n'), and a crate without the stories they play.
            lib = out['storytime']
            sn = blocks.clear_of(blocks.story_nights(lib, k, story_past(k) if left_off else None), 'storytime', k, mine) if nights else []
            theirs = season_lines(near, 'storytime', lib)
            if theirs:
                lib = dict(lib, s=[dict(c, e=[e for e in c['e'] if (c['i'], e) not in theirs]) for c in lib['s']])
            out['storytime'] = story_crate(blocks.story_lib(lib, k, sn) if nights else lib, k, left.get('storytime'))
            if sn:
                out['storytime']['n'] = sn
    for key in [x for x in out if isinstance(out[x], dict) and isinstance(out[x].get('weeks'), dict)]:
        out[key] = talk_week(out[key], k)
    if 'news' in out:
        out['news'] = news_week(out['news'], k)
        if not out['news']['d']:
            del out['news']  # a week with no newscasts carries none: its week as it was before the news
    if 'weather' in out:
        out['weather'] = weather_week(out['weather'], k)
        if not out['weather']['d']:
            del out['weather']  # nor does a week before the stations' weather
    if 'holiday' in out and not holiday_in(out['holiday'], k):
        del out['holiday']  # Christmas and New Year's programs ride only in the weeks they play
    elif 'holiday' in out and not holiday_in(out['holiday'], k, countdown=False):
        out['holiday'] = countdown_only(out['holiday'])  # a week before the holiday's days: its countdown serials alone
    if 'holiday' in out and 'gramophone' in out['holiday']:
        out['holiday'] = dict(out['holiday'], gramophone=gramophone_crate(out['holiday']['gramophone'], k))
    if 'nocturne' in out and (out.get('holiday', {}).get('nocturne') or {}).get('w'):
        # Nocturne's Christmas works play all year too (the owner's call of 5 Dec 2026), but in a week whose Christmas
        # schedule plays them they stay out of its regular list, which would bring one back within hours (audit A10,
        # 8 Dec 2026)
        def work(w, i):
            return w.get('i', i), tuple(t.split('|')[0] for t in w['t'])
        xmas = {work(w, None) for w in out['holiday']['nocturne']['w']}
        out['nocturne'] = dict(out['nocturne'], w=[w for w in out['nocturne']['w'] if work(w, out['nocturne']['i']) not in xmas])
    if 'numbers' in out:
        lib = out['numbers']
        out['numbers'] = without_shows(numbers_crate(lib, k), near_season(k))
        if 'holiday' in out and not mine and holiday_in(out['holiday'], k, countdown=False) and lib.get('h') and out['numbers']['p']:
            out['numbers']['h'] = lib['h']  # its Christmas and New Year's shows, with the other stations' holiday programs
    return out


def talk_week(lib, k):
    """A talk station's catalog for schedule week k (src/engine/06-talk.js): its grid's slots drafted week by week,
    under the Monday each week starts (weeks: {'YYYY-MM-DD': [slot, ...]}: WEMP's, tools/wemp_draft.py and the
    drafts after it), stand as that week's grid (sl); its shows and fill as they are. A station is on the air only in
    the weeks drafted for it: a week with no draft carries no slots, nor a daytimer's sign-on and sign-off (so, sf),
    which would put it on the air by themselves (src/engine/05-rotation.js onAir), nor the fill for its breaks (fl),
    which nothing would play. So 840's two stay off the dial until their first weeks are drafted (the owner's call of
    19 Dec 2026: WEMP first, KOTW after it). A run of spots with days of its own (w, "MM-DD" to "MM-DD") is in the weeks
    it has a day in, and the engine keeps it to those days."""
    first = datetime.date.fromisoformat(week_date(k))
    days = [(first + datetime.timedelta(days=i)).isoformat()[5:] for i in range(7)]
    drafted = week_date(k) in lib['weeks']
    out = {x: v for x, v in lib.items() if x != 'weeks' and (drafted or x not in ('so', 'sf', 'fl'))}
    if 'fl' in out:
        out['fl'] = [g for g in out['fl'] if not g.get('w') or any(g['w'][0] <= d <= g['w'][1] for d in days)]
    out['sl'] = lib['weeks'].get(week_date(k), [])
    return out


def on_dial(st, k):
    """Whether a station of the table has its place on the dial in schedule week k: from its first week (start), if it
    has one. A talk station without one isn't on yet: its weeks are drafted from there (talk_week)."""
    return date_week(st['start']) <= k if st.get('start') else st['type'] != 'talk'


def no_lineup(cat, k):
    """The talk stations on the dial by schedule week k whose catalog for it has no slot (talk_week): each would be off
    the air all week. WEMP's weeks are drafted one at a time (tools/wemp_week.py), and a week without its draft went by
    unsaid (audit O15, 21 Dec 2026)."""
    return [st for st in TABLE['stations'] if st['type'] == 'talk' and on_dial(st, k) and not (cat.get(st['key']) or {}).get('sl')]


def by_hand(read, of):
    """Whether someone has been through a week of a talk station's: the breaks of at least three quarters of what it plays are
    read (audit O21, 29 Dec 2026). KOTW's seven weeks laid out by hand for January and February 2027 had 82 to 100% of their
    recordings read; the weeks after them, drafted from the catalog alone, 9 to 29%."""
    return of > 0 and read >= 0.75 * of


def news_week(lib, k):
    """The news for schedule week k (catalog/news.json, src/engine/06-talk.js newsBlock): the days of the week, by the
    Eastern date they air on (d: 'YYYY-MM-DD' to the date the news is as of, src, and its pieces, p: 'file|seconds|length'
    under each piece's key: the file in audio/news/, the seconds where its voice ends, and the time the piece takes in its
    break, its open and close with it: tools/news/approve.py). A talk station's news is written a
    week ahead, and each week's read by the owner before it airs (his call of 19 Dec 2026); a day not in the catalog airs
    without news, its breaks filled as before."""
    first = datetime.date.fromisoformat(week_date(k))
    days = {(first + datetime.timedelta(days=i)).isoformat() for i in range(7)}
    return {x: v for x, v in lib.items() if x != 'd'} | {'d': {dy: v for dy, v in sorted(lib.get('d', {}).items()) if dy in days}}


def news_files(cat):
    """The files a week's news names (news_week), in audio/news/."""
    return {e.split('|')[0] for day in (cat.get('news') or {}).get('d', {}).values() for e in day.get('p', {}).values()}


def weather_week(lib, k):
    """The stations' weather for schedule week k (catalog/weather.json, src/engine/05-weather.js): the days of the week,
    by the date they air in each station's own city (d: 'YYYY-MM-DD' to a report a station: 'file|seconds|as of', the
    file in audio/news/, the seconds where its voice ends, and the date it's about: tools/weather/approve.py), and the
    Sunday before: a week opens at midnight Eastern, when it's still Sunday evening in Houston and Los Angeles."""
    first = datetime.date.fromisoformat(week_date(k))
    days = {(first + datetime.timedelta(days=i)).isoformat() for i in range(-1, 7)}
    d = {dy: v for dy, v in sorted(lib.get('d', {}).items()) if dy in days}
    return {x: v for x, v in lib.items() if x != 'd'} | {'d': d if any(dy >= first.isoformat() for dy in d) else {}}


def weather_files(cat):
    """The files a week's weather names (weather_week), in audio/news/."""
    return {e.split('|')[0] for day in (cat.get('weather') or {}).get('d', {}).values() for e in day.values()}


def holiday_in(h, k, countdown=True):
    """Whether schedule week k meets the holiday's days (catalog/holiday.json: from, to), or, unless countdown=False,
    a countdown serial's, from its own first day (a station's c)."""
    start = min([h['from']] + ([c['from'] for v in h.values() if isinstance(v, dict) for c in v.get('c', [])] if countdown else []))
    return week_date(k) <= h['to'] and week_date(k + 1) > start


SEASONS = ('easter',)  # the seasons' catalogs beside Christmas and New Year's (catalog/holiday.json), each with its own days


@lru_cache(maxsize=None)
def _season(name):
    p = ROOT / 'catalog' / f'{name}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def season(k):
    """The catalog of the season whose days schedule week k meets, or None: Easter's (catalog/easter.json, which
    research/easter/build.py writes), in the form of Christmas's with the tables the engine takes from it (its days, its
    programs at set times, its kind: src/engine/04-holidays-blocks.js). No week meets two, nor one and Christmas."""
    return next((h for h in map(_season, SEASONS) if h and holiday_in(h, k)), None)


def season_programs(h, key):
    """A station's programs in a season's catalog, by the name its set times give each (set: its first recording's
    item/file, the engine's holKey), each its recordings in order: {name: [(item, line)]}. A work's or a concert's are
    its movements or tracks."""
    c, out = (h or {}).get(key) or {}, {}
    for x in c.get('w', []) + (c.get('s', []) if key == 'tapers' else []):
        out[x['i'] + '/' + x['t'][0].split('|')[0]] = [(x['i'], e) for e in x['t']]
    for x in ([] if key == 'tapers' else c.get('s', [])) + c.get('p', []):
        out.update({x['i'] + '/' + e.split('|')[0]: [(x['i'], e)] for e in x['e']})
    return out


def season_lines(h, key, lib):
    """The lines of a station's library that a season's programs play, {(item, line)}: they leave its crates of the weeks
    around it, so none plays again within days. Story Hour's go with every other reading of the same story."""
    mine = season_programs(h, key)
    told = {_told(e) for x in mine.values() for _, e in x} if key == 'storytime' else set()
    return {(s['i'], e) for s in lib['s'] for e in s['e'] if s['i'] + '/' + e.split('|')[0] in mine or (told and _told(e) in told)} if mine else set()


def _told(e):
    """A story's title as its line gives it (file|seconds|title|writer), the same whoever reads it: no article, no case."""
    return re.sub(r'^(?:the|an?) ', '', re.sub(r'\W+', ' ', e.split('|')[2].lower()).strip())


def near_season(k):
    """The catalog of the season whose days schedule week k meets, or that of one within blocks.NEAR weeks of it, or None."""
    import blocks  # noqa: PLC0415 (tools/blocks.py reads this module)
    return next((h for d in range(blocks.NEAR + 1) for h in (season(k - d), season(k + d)) if h), None)


def without_works(lib, h, key):
    """Nocturne's library (its works, w) or the Taper's Section's (its concerts, s) without any that shares a recording with
    one a season plays at a set time, or that is the same work by another orchestra, for the weeks around it."""
    files, kind = {f"{i}/{e.split('|')[0]}" for x in season_programs(h, key).values() for i, e in x}, 'w' if key == 'nocturne' else 's'
    works = {(w['c'], w['n']) for w in h[key]['w']} if files and key == 'nocturne' else set()
    mine = lambda w: (w['c'], w.get('n')) in works or any(f"{w.get('i') or lib.get('i')}/{e.split('|')[0]}" in files for e in w['t'])  # noqa: E731
    return dict(lib, **{kind: [w for w in lib[kind] if not mine(w)]}) if files else lib


def without_shows(crate, h):
    """6925's crate of a week (numbers_crate) without the shows a season plays at set times, for the weeks around it. They
    leave the crate, not the library, so the rest keep their places in its rotation."""
    mine = season_programs(h, 'numbers')
    shows = [dict(p, e=[e for e in p['e'] if p['i'] + '/' + e.split('|')[0] not in mine]) for p in crate['p']] if mine else crate['p']
    return dict(crate, p=[p for p in shows if p['e']])


def countdown_only(h):
    """The holiday catalog of a week its countdown serials play in before the holiday's days: those alone."""
    return {k: v for k, v in h.items() if not isinstance(v, dict)} | {k: {'c': v['c']} for k, v in h.items() if isinstance(v, dict) and v.get('c')}


_JUKEBOX_SIDE = []


def jukebox_christmas(title):
    """Whether a Jukebox side is one of its Christmas sides: research/christmas/curate.py's own test, the one that
    picks the sides for Christmas Eve and Christmas Day (loaded under a name of its own, beside research/numbers'
    curate.py)."""
    if not _JUKEBOX_SIDE:
        import importlib.util  # noqa: PLC0415
        spec = importlib.util.spec_from_file_location('christmas_curate', ROOT / 'research' / 'christmas' / 'curate.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _JUKEBOX_SIDE.append(mod.jukebox_side)
    return _JUKEBOX_SIDE[0](title)


_HOLIDAY_ITEMS = []


def holiday_items():
    """Every field of every line catalog/holiday.json holds, for any station, its Archive items among them: the
    Christmas and New Year's programming's."""
    if not _HOLIDAY_ITEMS:
        p = ROOT / 'catalog' / 'holiday.json'
        _HOLIDAY_ITEMS.append(fields_of(json.loads(p.read_text(encoding='utf-8')), set()) if p.exists() else set())
    return _HOLIDAY_ITEMS[0]


def jukebox_crate(lib, k):
    """The Jukebox's records for schedule week k: the year group the week falls on, a group a week from its first
    week (lib['start']), and none before that. A side recorded in year Y plays only from 1 January of Y+102: one
    first issued the year after it was recorded (late in 1925, say, for 1926) is in the US public domain from
    the 1 January 101 years after it was issued. Its Christmas sides are kept for Christmas (the owner's call, 6 Dec 2026),
    and none plays in its year's ordinary weeks: those its title marks (jukebox_christmas), which catalog/holiday.json
    plays on Christmas Eve and Christmas Day, and every other item that file holds: the carols whose titles don't say
    Christmas ("Silent night", "Adeste fideles", "The first Nowell"; audit A12, 8 Dec 2026), which the Gramophone played
    at Christmas until the owner's calls of 8 Dec gave the Jukebox's sides back to the Jukebox, for its Christmas Eve and
    Christmas Day (research/christmas/details.py jukebox_sides_out). A record in parts (a line ending in its place in
    the set and the set's key, research/jukebox/catalog.py part_sets) plays whole in one week: its last side's year's,
    the year it was first whole (Galli-Curci's Mad Scene, 1917 and 1922, in 1922's), and not at all if a side can't."""
    k0 = date_week(lib['start'])
    if k < k0:
        return {'k': 'jukebox', 'y': '', 'e': []}
    g = lib['groups'][(k - k0) % len(lib['groups'])]
    year, xmas = int(week_date(k)[:4]), holiday_items()
    sets = {}
    for e in lib['e']:
        f = e.split('|')
        if len(f) > 7:
            sets.setdefault(f[7], []).append(f)
    yr = lambda f: max(int(x[3]) for x in sets[f[7]]) if len(f) > 7 else int(f[3])  # noqa: E731
    ok = lambda f: not jukebox_christmas(f[4]) and f[0] not in xmas  # noqa: E731
    whole = {key for key, fs in sets.items() if all(ok(x) for x in fs)}
    return {'k': 'jukebox', 'y': g['y'], 'e': [e for e in lib['e'] for f in [e.split('|')]
                                               if g['from'] <= yr(f) <= g['to'] and year >= yr(f) + 102 and ok(f) and (len(f) <= 7 or f[7] in whole)]}


def gramophone_crate(lib, k):
    """The Gramophone's records for schedule week k: a record dated year Y plays only in a week that starts in Y+101
    or later. A sound recording published in Y is in the US public domain from 1 January of Y+101 (17 U.S.C. sec. 1401:
    100 years after publication, for those of 1923 to 1946), and the Gramophone takes a record's year as the year it
    was published, as its rights line says. So 1926's join in the week of 4 Jan 2027, the first to start in 2027
    (the owner's call, 4 Dec 2026); its Christmas and New Year's records go by the same rule."""
    year = int(week_date(k)[:4])
    out = dict(lib, e=[e for e in lib['e'] if int(e.split('|')[3]) + 101 <= year])
    if 's' in lib:  # its sacred records, for the Sunday-morning hour, by the same rule
        out['s'] = [e for e in lib['s'] if int(e.split('|')[3]) + 101 <= year]
    return out


# Hours of the Gramophone's Sunday-hour records a week's crate holds for each hour of the block: room for the schedule
# to fill the hour to the second from them, as it fills any hour; what it doesn't play leads the next week's crate.
SACRED_CRATE = 2.5  # 1.5 left up to 41 s of an hour unfilled in a trial of 17 weeks; 2.5, 9 s at most
SERMONS = 'g:sermon'  # the entry of the sermons among them: the mark they share (research/library/build.py), as a title's versions share one


def _sacred_key(e):
    p = e.split('|')
    return p[0] + '/' + p[1]


def _hash(key):
    return hashlib.sha256(key.encode('utf-8')).hexdigest()


def sacred_entries(lines):
    """The Gramophone's Sunday-hour records as its rotation takes them, {key: lines}: a title with versions (their
    mark, a line's eighth field, research/library/build.py gramophone_sacred) one entry, 'g:' and the mark, its versions
    in the order of a hash of each (as show_key orders 6925's shows); the sermons one (SERMONS), in the order they're
    listed, which is by hand; a record in parts one, 'r:' and its item, its parts in order; any other record one, its
    item/file."""
    ent = {}
    for e in lines:
        p = e.split('|')
        key = 'g:' + p[7] if len(p) > 7 and p[7] else 'r:' + p[0] if len(p) > 6 and p[6] else p[0] + '/' + p[1]
        ent.setdefault(key, []).append(e)
    for key, ls in ent.items():
        if key != SERMONS:
            ls.sort(key=lambda e: _hash(_sacred_key(e)) if key.startswith('g:') else int(e.split('|')[6].split('/')[0]) if key.startswith('r:') else 0)
    return ent


def sacred_versions_before(k):
    """Each title's version up next as the week before's snapshot has them (its Gramophone's v), or None."""
    s = in_effect(load_snapshots(), k - 1)
    return ((s or {}).get('catalog', {}).get('gramophone') or {}).get('v')


def sacred_crate(lib, k, left=None, prev=None, hours=1.0):
    """The Gramophone's Sunday-hour records for schedule week k (lib: its catalog that week, gramophone_crate's), as
    story_crate takes Story Hour's stories. Its entries (sacred_entries) stand end to end in the order of a hash of
    each key, so one added or taken out leaves the rest in order, round and round. Week k's crate is every entry of
    the week before's crate it didn't play, in that crate's order, then the next in order after the week before's
    last, to SACRED_CRATE hours of records for each hour of the block (hours): `left`, otr_left_off's {'crate',
    'aired'} for the Gramophone the week before, by item/file. The engine plays a crate in its order, so each entry
    plays once a pass, none skipped and none twice, and a week without the hour (a holiday week's) leaves the crate
    as it was. A title with versions plays one a turn (the owner's call of 7 Dec 2026: every version kept, no two in a
    week): the one up next (prev: the week before's {mark: item/file}), and once it has played, the one after it in
    the title's order; a version gone since, the next one there. The catalog says so ('o': the week; 'v': each title's
    version up next). Without a week before from a crate, from the order's start, each title at its first version.

    One sermon airs a week (the owner's call of 27 Dec 2026), so they have no turn in that order: every crate opens with the
    one up next, as a title's version is, and the engine plays it halfway through the hour (buildWeek), or, in a week
    whose season has a sermon of its own (Easter's), not at all, and it stays up next."""
    ent = sacred_entries(lib.get('s', []))
    order = sorted((key for key in ent if key != SERMONS), key=_hash)
    of = {_sacred_key(e): key for key, ls in ent.items() for e in ls}
    aired = set(left.get('aired', [])) if left else set()
    v = {}
    for key, ls in ent.items():
        if not key.startswith('g:'):
            continue
        vs = [_sacred_key(e) for e in ls]
        up = (prev or {}).get(key[2:])
        if up not in vs:  # none yet, or one gone since: the next there after it (of the sermons, the first)
            later = [x for x in vs if up and key != SERMONS and _hash(x) > _hash(up)]
            up = later[0] if later else vs[0]
        hit = [x for x in vs if x in aired]  # it played the week before: the one after the version it played
        if hit:
            up = vs[(vs.index(hit[0]) + 1) % len(vs)]
        v[key[2:]] = up

    def lines_of(key):
        return [e for e in ent[key] if _sacred_key(e) == v[key[2:]]] if key.startswith('g:') else ent[key]

    pick, have, t, want = [], set(), 0.0, SACRED_CRATE * hours * 3600

    def add(key):
        nonlocal t
        pick.append(key)
        have.add(key)
        t += sum(float(e.split('|')[2]) for e in lines_of(key))

    if SERMONS in ent:
        add(SERMONS)
    start = 0
    if left:
        before = [key for key in dict.fromkeys(of[x] for x in left.get('crate', []) if x in of) if key != SERMONS]
        played = {of[x] for x in aired if x in of}
        for key in before:
            if key not in played:
                add(key)
        at = {key: n for n, key in enumerate(order)}
        start = (at[before[-1]] + 1) % len(order) if before and order else 0
    for n in range(len(order)):
        if t >= want:
            break
        key = order[(start + n) % len(order)]
        if key not in have:
            add(key)
    out = dict(lib, s=[e for key in pick for e in lines_of(key)], o=k)
    if v:
        out['v'] = dict(sorted(v.items()))
    return out


# The old-time radio stations' episodes a week: every episode of their series runs to thousands of hours a station,
# far more than a week. The numbers are in src/stations.json.
OTR = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')
OTR_CRATE = _SCHEDULE['otrCrate']


def otr_shares(lib):
    """Each series' hours in a week's crate: OTR_CRATE's hours shared by the series' hours on file, none more than
    its cap of them (the rest shared again among the others) and none less than its floor, nor more than the series
    holds. A station whose whole library is within the hours has all of it, each series whole, capped or not. A series
    is a name: the Jack Benny Program's ten seasons, each an Archive set, are one. The series of a block of the day
    (Rocket's hour of science, 'b') have a share apart, `block` times what the block can play in a week, by their hours
    alone: with the rest, theirs would take the room of shows that the week does play, and some of those would air twice
    in it."""
    series, theirs = _otr_series(lib), {s['n'] for s in lib['s'] if s.get('b')}
    hours = {n: sum(float(e.split('|')[1]) for e in g) / 3600 for n, g in series.items()}
    whole, cap = float(OTR_CRATE['hours']), float(OTR_CRATE['cap']) * float(OTR_CRATE['hours'])
    week = 7 * sum(b['hours'] for s in TABLE['stations'] if s['key'] == lib.get('k') for b in s.get('blocks', []))
    room = min(float(OTR_CRATE['block']) * week, sum(hours[n] for n in theirs))
    out = {}
    for ns, want, most, least in (([n for n in hours if n in theirs], room, room, 0), ([n for n in hours if n not in theirs], whole - room, cap, float(OTR_CRATE['floor']))):
        out.update(zip(ns, _shared([hours[n] for n in ns], want, most, least), strict=True))
    return [out[n] for n in hours]


def _shared(hours, want, cap, floor):
    """want hours shared among series by theirs, none more than cap of them nor less than floor (otr_shares)."""
    fixed = {}
    if sum(hours) <= want:
        return hours
    while True:
        free = [n for n in range(len(hours)) if n not in fixed]
        left, pool = want - sum(fixed.values()), sum(hours[n] for n in free)
        over = [n for n in free if pool and left * hours[n] / pool > cap]
        if not over:
            break
        for n in over:
            fixed[n] = cap
    share = [fixed.get(n, (left * hours[n] / pool) if pool else 0) for n in range(len(hours))]
    return [min(h, max(x, floor)) for h, x in zip(hours, share, strict=True)]


def _air(e):
    """An episode line's air date, for its place in its series; an undated one after the dated."""
    return (e.split('|') + ['', '', '', ''])[3] or '9999'


def _otr_series(lib):
    """A station's series by name, each its episodes in air-date order across its Archive sets (undated ones after,
    in their own order), as (set's place, line) pairs' lines; _otr_places keeps the places."""
    return {n: [line for _p, line in pl] for n, pl in _otr_places(lib).items()}


def _otr_places(lib):
    by = {}
    for p, s in enumerate(lib['s']):
        by.setdefault(s['n'], []).extend((p, e) for e in s['e'])
    return {n: sorted(pl, key=lambda x: (_air(x[1]), x[0])) for n, pl in by.items()}


def story_past(k):
    """Story Hour's genre hours and author hour as the snapshots of the block weeks before week k carry them (the
    nights the page played), or for a week whose snapshot has left the tree, as it was recorded then (archived_nights):
    {week: [night, ...]}, a week without blocks an empty list. blocks.story_nights picks up from them."""
    import blocks  # noqa: PLC0415 (tools/blocks.py reads this module)
    k0 = date_week(blocks.START)
    past = {date_week(d): n for d, n in archived_nights().items()}  # weeks whose snapshots have left the tree
    past.update({w: (s['catalog'].get('storytime') or {}).get('n', []) for w, s in load_snapshots()})
    return {w: n for w, n in past.items() if k0 <= w < k}


def archived_nights():
    """Story Hour's nights of the weeks whose snapshots tools/snapshot_archive.py moved to their branch, as they aired:
    {Monday: [night, ...]} (snapshots/archived/nights.json), so the weeks after them play on from them (story_past)."""
    p = SNAPSHOTS / 'archived' / 'nights.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def otr_left_off(week, snapshots=None):
    """Where each old-time radio station's series left off in schedule week `week`, the week as the page plays it from
    the snapshots (tools/left_off.js, src/engine.js crateLeftOff; `snapshots`, a folder of them, for a test): for each
    station whose week came from a crate, {series: ['after', item/file, air date]} for the last of its crate episodes
    the week played, or ['at', ...] for the first, where it played none; and where Story Hour's week came from a
    crate, 'storytime': {'crate': its stories in order, 'aired': those the week played}, each by its first file's
    item/file; and the Gramophone's Sunday-hour records the same way ('gramophone', each line's item/file). {} where no
    week came from a crate."""
    cmd = ['node', str(ROOT / 'tools' / 'left_off.js'), str(week)] + ([str(snapshots)] if snapshots else [])
    return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout or '{}')


@lru_cache(maxsize=1)
def _otr_better():
    """The recording each better copy on the old-time radio stations took the place of, both as item/file: the damaged ones'
    (research/library/swaps.json), those that have been posted clearer since (clearer_swaps.json.gz), and those that the
    picking of what the older series lacked found, a show's own recording where another's played among them (olderpicks.json.gz)."""
    lib = ROOT / 'research' / 'library'
    was = {'/'.join(x['now'][:2]): '/'.join(x['was']) for v in json.loads((lib / 'swaps.json').read_text(encoding='utf-8')).values() if isinstance(v, list) for x in v}
    found = json.loads(gzip.decompress((lib / 'clearer_swaps.json.gz').read_bytes()))
    for by in (x for part in ('back', 'year') for x in found.get(part, {}).values()):  # back: a copy taken off the air again since
        was.update({f'{r[3]}/{r[4]}': f'{r[0]}/{r[1]}' for rows in by.values() for r in rows})
    older = json.loads(gzip.decompress((lib / 'olderpicks.json.gz').read_bytes()))
    for r in (r for part in ('undone', 'now') for rows in older.get(part, {}).values() for r in rows):
        new, at = f'{r[3]}/{r[4]}', f'{r[0]}/{r[1]}'
        before = at
        while before in was and before != new:
            before = was[before]
        if before != new:  # its set's own, back in its place, leads nowhere
            was[new] = at
    return was


def _otr_recording(at):
    """An episode by the recording of it that its set has, whichever copy of it is on the air."""
    while at in _otr_better():
        at = _otr_better()[at]
    return at


def _otr_start(lib, pl, mark):
    """Where a series' share of a week starts, in its order (pl): after the episode the week before played last, or at
    the one it was to play first and didn't (otr_left_off's mark), in whichever copy; for an episode gone from the library
    since, the first aired after it (or on its day, for 'at'); without a mark, or a date to go by, the series' first."""
    if not mark:
        return 0
    how, key, date = mark
    for i, (p, e) in enumerate(pl):
        if _otr_recording(f"{lib['s'][p]['i']}/{e.split('|')[0]}") == _otr_recording(key):
            return (i + 1) % len(pl) if how == 'after' else i
    if not date:
        return 0
    later = [i for i, (_p, e) in enumerate(pl) if (_air(e) > date if how == 'after' else _air(e) >= date)]
    return later[0] if later else 0


def otr_crate(lib, k, left=None):
    """An old-time radio station's episodes for schedule week k: each series' share of the crate (otr_shares), the
    next of its episodes in air-date order from where the week before left it (`left`, otr_left_off's for the
    station), round from its end to its start; a series the week before had no crate for starts at its first. So a
    series plays through in order, as much of it each week as the week has room for, and picks up the week after where
    it stopped. A series within its share plays whole every week, from there. The station's catalog says so ('o': the
    week), and the engine plays them in that order. The station's series come in the library's order, each as runs of
    one set's episodes in the order they play: a series in several sets (the Jack Benny Program's seasons) is as many
    runs as its share crosses from one set to another, and the engine joins them."""
    left, runs = left or {}, []
    for (n, pl), share in zip(_otr_places(lib).items(), otr_shares(lib), strict=True):
        start, want, t = _otr_start(lib, pl, left.get(n)), share * 3600, 0.0
        for p, e in pl[start:] + pl[:start]:
            if t >= want:
                break
            t += float(e.split('|')[1])
            if runs and runs[-1][0] == p:
                runs[-1][1].append(e)
            else:
                runs.append((p, [e]))
    return {'k': lib['k'], 'o': k, 's': [dict(lib['s'][p], e=es) for p, es in runs]}


# 6925's shows a week: its library (about 3,000 hours) far outlasts a week, so each week takes the next CRATE_HOURS of
# it, in an order fixed by the library alone, the same for every listener; a week's worth with room to spare. All of
# the fills ride every week. The number is in src/stations.json.
CRATE_HOURS = _SCHEDULE['crate']['hours']


def show_key(ident, entry):
    """A show's place in 6925's rotation: a hash of its own Archive item and file. Unlike a shuffle of the whole list,
    it doesn't depend on the other shows, so one added to the library or taken out of it leaves the rest in order."""
    return hashlib.sha256((ident + '/' + entry.split('|')[0]).encode('utf-8')).hexdigest()


def numbers_crate(lib, k):
    """6925's shows for schedule week k, from its first week (lib['start']), none before it. The shows stand end to
    end in the order of their show_key, round and round; week k takes those that start in its CRATE_HOURS, which
    follow on from week k-1's. So every show is in one week's crate a pass, and a show added or removed moves the
    others by its length: a week changes only at its edges, by about as many shows as fit in that length."""
    k0 = date_week(lib.get('start', STARTS['numbers']))
    if k < k0:
        return {'k': 'numbers', 'p': [], 'f': []}
    shows = sorted(((n, e) for n, p in enumerate(lib['p']) for e in p['e']), key=lambda s: show_key(lib['p'][s[0]]['i'], s[1]))
    at, total = [], 0.0
    for _n, e in shows:
        at.append(total)
        total += float(e.split('|')[1])
    want = CRATE_HOURS * 3600
    start = ((k - k0) * want) % total if total else 0
    end = start + want
    pick = [s for s, t in zip(shows, at, strict=True) if start <= t < end or t < end - total]  # the second: round the end to the start
    by = {}
    for n, e in pick:
        by.setdefault(n, []).append(e)
    return {'k': 'numbers', 'p': [{'i': lib['p'][n]['i'], 'g': lib['p'][n]['g'], 'e': sorted(set(es), key=lib['p'][n]['e'].index)} for n, es in sorted(by.items())], 'f': lib['f']}


# Story Hour's stories a week: since its library grew to every category (the owner's picks, 5 Dec 2026), some 2,000 hours,
# a week takes STORY_HOURS of them, more than it has room for. The number is in src/stations.json.
STORY_HOURS = _SCHEDULE['storyCrate']['hours']


def story_units(lib):
    """Story Hour's stories as it plays them, in the library's order: (collection's index, [its lines]), a story or a
    story read in parts, its parts in order (each line marked n/of after the writer, research/library/build.py)."""
    out = []
    for n, s in enumerate(lib['s']):
        for e in s['e']:
            pt = (e.split('|') + [''] * 5)[4]
            k, of = (int(x) for x in pt.split('/')) if pt else (1, 1)
            if k > 1 and out and out[-1][0] == n and len(out[-1][1]) == k - 1 and (out[-1][1][0].split('|') + [''] * 5)[4].endswith(f'/{of}'):
                out[-1][1].append(e)
            else:
                out.append((n, [e]))
    return out


def story_crate(lib, k, left=None):
    """Story Hour's stories for schedule week k. The stories stand end to end in the order of their show_key (a hash
    of each story's first file, so one added or taken out leaves the rest in order), round and round. Week k's crate
    is every story of the week before's crate it didn't play, in that crate's order, then the next in order after
    the week before's last, to STORY_HOURS: `left`, otr_left_off's {'crate', 'aired'} for Story Hour the week before.
    The engine plays a crate in its order, so what a week leaves is the end of its crate, and a crate's last story is
    where the order has got to. So each story plays once a pass, none skipped and none twice, whatever room a week had
    (a Christmas week's programming takes some). Without a week before from a crate, from the order's start. A story
    in parts stays whole. The station's catalog says so ('o': the week). The poems ride every week."""
    units = story_units(lib)
    key = lambda u: f"{lib['s'][u[0]]['i']}/{u[1][0].split('|')[0]}"  # noqa: E731
    order = sorted(units, key=lambda u: show_key(lib['s'][u[0]]['i'], u[1][0]))
    at = {key(u): n for n, u in enumerate(order)}
    pick, have, t, want = [], set(), 0.0, STORY_HOURS * 3600

    def add(u):
        nonlocal t
        pick.append(u)
        have.add(key(u))
        t += sum(float(e.split('|')[1]) for e in u[1])

    start = 0
    if left:
        aired = set(left.get('aired', []))
        for x in left.get('crate', []):
            if x in at and x not in aired and x not in have:
                add(order[at[x]])
        last = [at[x] for x in left.get('crate', []) if x in at]
        start = (last[-1] + 1) % len(order) if last and order else 0
    for n in range(len(order)):
        if t >= want:
            break
        u = order[(start + n) % len(order)]
        if key(u) not in have:
            add(u)
    runs = []
    for u in pick:
        if runs and runs[-1][0] == u[0]:
            runs[-1][1].extend(u[1])
        else:
            runs.append((u[0], list(u[1])))
    return dict(lib, o=k, s=[dict(lib['s'][n], e=es) for n, es in runs])


def _nth_sunday(y, m, n):
    """The day of the month of month m's nth Sunday."""
    return 1 + (6 - datetime.date(y, m, 1).weekday()) % 7 + 7 * (n - 1)


def _daylight_time(monday):
    """Whether a Monday is on Eastern Daylight Time: after March's 2nd Sunday, before November's 1st (US, since 2007)."""
    y, m, d = monday.year, monday.month, monday.day
    return 3 < m < 11 or (m == 3 and d > _nth_sunday(y, 3, 2)) or (m == 11 and d < _nth_sunday(y, 11, 1))


def week_start(k):
    """When schedule week k starts (UTC): Monday 00:00 Eastern from EASTERN on, following daylight saving time, so a
    week runs 167 hours in March and 169 in November; before it, Monday 00:00 Central Standard Time (06:00 UTC), the
    last of those weeks ending an hour short. The page's engine (src/engine.js, weekStart) counts the same way."""
    monday = EPOCH.date() + k * WEEK
    if monday < EASTERN:
        return EPOCH + k * WEEK
    return datetime.datetime.combine(monday, datetime.time(4 if _daylight_time(monday) else 5), tzinfo=datetime.timezone.utc)


def sun_at(day, up, lat=41.0161, lon=-92.4114):
    """When the sun rises (up) or sets at Ottumwa, Iowa, on a date there: NOAA's equations, worked as the engine works
    them (src/engine/06-sun.js, sunAt)."""
    D, m = (day - datetime.date(1970, 1, 1)).days, 720.0  # m: minutes after 00:00 UTC of the day
    rad, deg = math.radians, math.degrees
    for _ in range(4):
        t = (D + 2440587.5 + m / 1440 - 2451545) / 36525  # Julian centuries from J2000
        L0, M = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360, 357.52911 + t * (35999.05029 - 0.0001537 * t)
        e, om = 0.016708634 - t * (0.000042037 + 0.0000001267 * t), 125.04 - 1934.136 * t
        C = math.sin(rad(M)) * (1.914602 - t * (0.004817 + 0.000014 * t)) + math.sin(rad(2 * M)) * (0.019993 - 0.000101 * t) + math.sin(rad(3 * M)) * 0.000289
        lam = L0 + C - 0.00569 - 0.00478 * math.sin(rad(om))
        eps = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60 + 0.00256 * math.cos(rad(om))
        dec, y = deg(math.asin(math.sin(rad(eps)) * math.sin(rad(lam)))), math.tan(rad(eps / 2)) ** 2
        eqt = 4 * deg(y * math.sin(2 * rad(L0)) - 2 * e * math.sin(rad(M)) + 4 * e * y * math.sin(rad(M)) * math.cos(2 * rad(L0))
                      - 0.5 * y * y * math.sin(4 * rad(L0)) - 1.25 * e * e * math.sin(2 * rad(M)))
        ha = deg(math.acos(math.cos(rad(90.833)) / (math.cos(rad(lat)) * math.cos(rad(dec))) - math.tan(rad(lat)) * math.tan(rad(dec))))
        m = 720 - 4 * (lon + (ha if up else -ha)) - eqt
    return datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=D, minutes=m)


def daytimer_day(day):
    """KOTW's day on the air for a date in Ottumwa: its sign-on and sign-off (UTC), the first whole minute at or after
    sunrise and the last at or before sunset (src/engine/06-sun.js, daytimerDay)."""
    up, down = sun_at(day, True), sun_at(day, False)
    whole = up.replace(second=0, microsecond=0)
    return whole if whole == up else whole + datetime.timedelta(minutes=1), down.replace(second=0, microsecond=0)


def week_index(when):
    """Schedule week (0 = the week of EPOCH) containing a datetime."""
    k = (when - EPOCH) // WEEK
    while week_start(k) > when:
        k -= 1
    while week_start(k + 1) <= when:
        k += 1
    return k


def week_date(k):
    """The Monday a schedule week starts, as YYYY-MM-DD."""
    return (EPOCH.date() + k * WEEK).isoformat()


def date_week(text):
    """Schedule week for a YYYY-MM-DD Monday; ValueError for any other date."""
    days = (datetime.date.fromisoformat(text) - EPOCH.date()).days
    if days % 7:
        raise ValueError(f'{text} is not a Monday that starts a schedule week')
    return days // 7


def break_for(k):
    """The station break a snapshot for schedule week k carries: BREAK from BREAK_FROM on, else none (0)."""
    return BREAK if k >= date_week(BREAK_FROM) else 0


def snapshot_hash(body):
    """A week's draft, named by its snapshot file's bytes as committed. The build writes it beside each week the page
    carries (snap), and tools/site_check.py compares it with main's, so a week drafted a second time doesn't read as
    published while the page still carries the draft before (audit O11, 14 Dec 2026)."""
    return hashlib.sha256(body).hexdigest()[:16]


def load_snapshots():
    """[(week, snapshot)] for every snapshots/YYYY-MM-DD.json, oldest first."""
    out = []
    for p in sorted(SNAPSHOTS.glob('*.json')):
        snap = json.loads(p.read_text(encoding='utf-8'))
        if snap.get('from') != p.stem:
            raise ValueError(f'{p.name} says it starts {snap.get("from")}')
        out.append((date_week(p.stem), snap))
    return out


def in_effect(snaps, k):
    """The snapshot that schedules week k: the latest one starting at or before it."""
    before = [s for w, s in snaps if w <= k]
    return before[-1] if before else (snaps[0][1] if snaps else None)


def dump_snapshot(snap):
    """One station per line, and one Archive item's levels per line, so a diff shows what changed; and what came into
    the week, one station a line (before: tools/snapshot.py)."""
    cat = snap['catalog']
    head = {'from': snap['from'], 'exclude': snap['exclude'], **{k: snap[k] for k in ('gap', 'brk') if snap.get(k)}}
    lines = [json.dumps(head, ensure_ascii=False, separators=(',', ':'))[:-1] + ',"catalog":{']
    lines += [json.dumps(k, ensure_ascii=False) + ':' + json.dumps(cat[k], ensure_ascii=False, separators=(',', ':')) + (',' if i < len(cat) - 1 else '') for i, k in enumerate(cat)]
    out = '\n'.join(lines) + '\n}'
    lv = snap.get('levels')
    if lv:
        ids = sorted(lv)
        out += ',"levels":{\n' + '\n'.join(json.dumps(i, ensure_ascii=False) + ':' + json.dumps(lv[i], ensure_ascii=False, separators=(',', ':')) + (',' if n < len(ids) - 1 else '') for n, i in enumerate(ids)) + '\n}'
    bf = snap.get('before')
    if bf:
        out += ',"before":{' + ','.join(json.dumps(d) + ':{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ':' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for k, v in bf[d].items()) + '\n}' for d in sorted(bf)) + '}'
    return out + '}\n'


def named_in(text, items):
    """The items of a list whose names come anywhere in text (a catalog, as JSON): most are a whole field of one of its
    lines. A search of the whole text for each of the 23,000 with levels took 7 s a week; one is searched for only where
    its first and last twelve characters are both in the text (22 Dec 2026)."""
    fields, runs = set(re.split(r'["|]', text)), {text[j:j + 12] for j in range(len(text) - 11)}
    names = ((i, json.dumps(i, ensure_ascii=False)[1:-1]) for i in items)
    return [i for i, q in names if q in fields or ((len(q) < 12 or (q[:12] in runs and q[-12:] in runs)) and q in text)]


def catalog_levels(cat, path=None):
    """The rows of catalog/levels.json (tools/levels.js) for the Archive items this catalog plays."""
    p = path or ROOT / 'catalog' / 'levels.json'
    if not p.exists():
        return {}
    items = json.loads(p.read_text(encoding='utf-8'))['items']
    text = json.dumps(cat, ensure_ascii=False)
    out = {i: items[i] for i in named_in(text, sorted(items))}
    # 6925's items can hold hundreds of a listener's recordings, a few of them in a week's crate, and Story Hour's
    # collections dozens of stories, a few of them in a week's (its crate's, its genre hours' and author hour's): their
    # levels only, where no other station plays the item
    for key, parts in (('numbers', ('p', 'f', 'h')), ('storytime', ('s', 'p'))):
        if not cat.get(key):
            continue
        others = json.dumps({k: v for k, v in cat.items() if k != key}, ensure_ascii=False)
        files = {}
        for x in [x for p in parts for x in cat[key].get(p, [])]:
            files.setdefault(x['i'], set()).update(e.split('|')[0] for e in x['e'])
        for nt in cat[key].get('n', []) if key == 'storytime' else []:  # Story Hour's genre hours and author hour
            for q in nt['p']:
                files.setdefault(q['i'], set()).add(q['e'].split('|')[0])
        for i, fs in files.items():
            if i in out and json.dumps(i, ensure_ascii=False)[1:-1] not in others:
                out[i] = {f: v for f, v in out[i].items() if f in fs}
    return out


def held(path=None):
    """Files kept off the air by hand (catalog/review/held.json): an upheld report, a damaged file."""
    p = path or ROOT / 'catalog' / 'review' / 'held.json'
    return sorted(json.loads(p.read_text(encoding='utf-8'))['files']) if p.exists() else []


def script_json(obj):
    """obj as JSON to write inside one of the page's script elements (audit S5). Every '<' is written as \\u003c, so
    no string in it, an Archive title say, can end the element early or open the HTML comment ('<!--' then
    '<script') that keeps a later '</script>' from ending it and swallows the rest of the page. U+2028 and U+2029
    are escaped too, for the places the page reads as code. JSON.parse and JavaScript read each escape back as the
    character."""
    return (json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
            .replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029'))


def engine_source():
    """The schedule engine as the page carries it: src/engine/*.js joined in their names' order into one script (audit
    M7, 8 Dec 2026), as src/engine.js joins them for the tools."""
    parts = sorted(p for p in (ROOT / 'src' / 'engine').glob('*.js') if re.fullmatch(r'\d\d-[a-z-]+\.js', p.name))
    return ''.join(p.read_text(encoding='utf-8') for p in parts)


def page_source():
    """The page's own script as the page carries it: src/page/*.js joined in their names' order (audit M9, 15 Dec 2026),
    each without its first line (its name and what it holds), and the last newline left to the template's own line."""
    out = ''
    for p in sorted(p for p in (ROOT / 'src' / 'page').glob('*.js') if re.fullmatch(r'\d\d-[a-z-]+\.js', p.name)):
        head, _, body = p.read_text(encoding='utf-8').partition('\n')
        assert head.startswith(f'// src/page/{p.name}'), f'src/page/{p.name}: its first line should name it'
        out += body
    return out[:-1] if out.endswith('\n') else out


def typeset(html):
    """A page's own words with a printer's apostrophes and quotes, for the keyboard's: in the text between its tags, never
    in a tag, a comment, a script or a style. One before a word is for what's left out in 'n' (Amos 'n' Andy) and in a decade
    (the '70s) alone, and one after a * or a ) is after a title or a link (*Gunsmoke*'s, [558](558)'s, in src/updates.json).
    A recording's title keeps its own, since it comes escaped (&#x27;)."""
    curl = lambda x: re.sub(r'"([^"\n]+)"', r'“\1”', re.sub(r"(?<=[\w*)])'|^'(?=s\b)|'(?=(?:n|\d0s)\b)", '’', x))  # noqa: E731
    return ''.join(x if x.startswith('<') else curl(x) for x in re.split(r'(<!--.*?-->|<(?:script|style)\b.*?</(?:script|style)>|<[^>]*>)', html, flags=re.S))


def page_template():
    """src/index.template.html with the page's own script written in where it says __PAGE__ (page_source): the page
    tools/build.py fills, and the page's code as the tools that read it read it."""
    tpl = typeset((ROOT / 'src' / 'index.template.html').read_text(encoding='utf-8'))
    assert tpl.count('__PAGE__') == 1, 'the template should hold __PAGE__ once'
    return tpl.replace('__PAGE__', page_source())


# The source's comments stay out of what's served (audit P10, 29 Dec 2026): they were 57 KB of the page's 204, compressed,
# which every first visit downloaded. Whoever reads the page's code finds it with them where its first lines say, in src/.
def bare(code):
    """A script without its comments: those on lines of their own, and those after a line's code (two slashes with a space
    on each side). tools/test_page_data.py holds what's left to the same code, token for token, so a string or a pattern
    that this took for a comment fails there."""
    return re.sub(r'(?m)^[ \t]*//.*\n|^[ \t]*/\*(?s:.*?)\*/[ \t]*\n|[ \t]+// .*$', '', code)


def lean(html):
    """The page's template as it's served: its scripts bare, and its styles' and its own comments left out where each ends
    its line. The first, which says whose the source is and where, stays."""
    html = re.sub(r'(<script>)(.*?)(</script>)', lambda m: m[1] + bare(m[2]) + m[3], html, flags=re.S)
    html = re.sub(r'(<style>)(.*?)(</style>)', lambda m: m[1] + re.sub(r'(?ms)^[ \t]*/\*.*?\*/[ \t]*\n|[ \t]+/\*[^\n]*?\*/[ \t]*$', '', m[2]) + m[3], html, flags=re.S)
    return re.sub(r'(?ms)^<!--(?! SPDX-License-Identifier).*?-->\n', '', html)


PLACEHOLDERS = ('__HEAD__', '__POSTERS__', '__ENGINE__', '__CATALOG__', '__ANNOUNCE__', '__RIGHTS__', '__ALERTS__', '__POPUPS__', '__FOLLOW__', '__BUILD__', '__DEBUG__', '__KEEP__', '__LISTENERS__', '__FAULTS__', '__PREVIEW__')


def lifted(ink):
    """A poster's ground as it letters the page by night: lifted toward the night's paper (print, in src/stations.json)."""
    (a, b), t = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (ink, TABLE['print']['night'])), TABLE['print']['lift']
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(a, b, strict=True))


def poster_css():
    """The stations' posters for a page's style: the paper they're printed on, and on whatever carries a station's key (a
    preset, a row of the list) its ground and key ink (inks, in src/stations.json), the ink its call letters are in (lead,
    there: its first colour, or its second), its ground as it letters the page by night, and its pictures (posters/,
    printed by tools/posters.py): the wall's poster and the preset's by day and by night, and the call letters. The
    template says which are shown when."""
    pics = {'day': '', 'night': '-night', 'sday': '-stamp', 'snight': '-stamp-night'}
    return '\n'.join([f':root{{--stock:{TABLE["print"]["paper"]};--stock-n:{TABLE["print"]["night"]}}}'] + [
        f'[data-key="{s["key"]}"]{{--g:{s["inks"][0]};--k:{s["inks"][3]};--l:{s["inks"][s.get("lead", 1)]};--n:{lifted(s["inks"][0])};'
        + ''.join(f'--{v}:url(posters/{s["key"]}{end}.webp);' for v, end in pics.items())
        + f'--cal:url(posters/{s["key"]}-call.svg)}}' for s in TABLE['stations']])


def page_css():
    """For the radio's page, the inks of each of the site's other pages (print, in src/stations.json), as poster_css has the
    stations': in the app, one coming in over the radio has its own ground from the start (src/page/02-pages.js)."""
    return '\n'.join(f'[data-key="{name}"]{", [data-key=%s]" % json.dumps(FEED) if name == "updates" else ""}{{--g:{ground};--k:{key};--n:{lifted(ground)}}}' for name, (ground, _, _, key) in TABLE['print']['pages'].items())


def versioned(path):
    """A picture's address, ending in what's in it as an announcement's does (tools/build.py). For the icons: a browser
    keeps a tab's for days, and an installed app's until its address changes (docs/app.md)."""
    return f'{path}?v={hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:10]}'


def icon_links():
    """The site's icons in a page's head (icons/, printed by tools/logo.py): a browser's tab's, and the one an iPhone puts
    on its home screen."""
    return '\n'.join(f'<link rel="{rel}" href="{versioned("icons/" + f)}"{more}>' for rel, f, more in (
        ('icon', 'favicon.ico', ' sizes="32x32"'), ('icon', 'icon.svg', ' type="image/svg+xml"'), ('apple-touch-icon', 'apple-touch-icon.png', '')))


def head_tags(listed):
    """The head's tags that the build writes in: the site's icons, its feed, and those that name its address (audit C5), which are
    its canonical address, and the address and picture a shared link shows, which must be whole addresses; and, on a
    page search engines should leave out, a noindex tag. The site's other tags (its description, colour) are in the
    template."""
    url = SITE['url']
    assert re.fullmatch(r'https://[^\s"<>&]+/', url), url
    tags = [icon_links(), feed_link(), f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">', f'<meta property="og:image" content="{url}icons/share.jpg">']
    return '\n'.join((['<meta name="robots" content="noindex">'] if not listed else []) + tags)


FEED = 'feed.xml'  # the Updates page's posts, for an RSS reader (tools/feed.py)


def feed_link():
    """The feed, in every page's head, where a reader that's given the site's address looks for it."""
    return f'<link rel="alternate" type="application/rss+xml" title="Needle &amp; Dial" href="{FEED}">'


def logo(name):
    """Another network's logo, or RSS's (src/logos), as it's written into a page. Whatever it's on says what it is."""
    return (ROOT / 'src' / 'logos' / f'{name.lower()}.svg').read_text(encoding='utf-8').strip().replace('<svg ', '<svg aria-hidden="true" ', 1)


def follow():
    """Follow Needle & Dial, in the footer of the radio's page and of each page beside it: the site's RSS feed, on the left
    (the owner, 29 Dec 2026), and its accounts on other networks (social, in src/site.json), each opening in a tab of its own, so
    the radio plays on. Each is its logo, and the link gives its name to a screen reader. The pages' styles print all of them
    in white, the one colour the three networks each allow (DESIGN.md). The feed is the site's own, so its tab keeps hold of
    the radio's, and its way back goes there (tools/site_pages.py, page)."""
    assert all(re.fullmatch(r'https://[^\s"<>&]+', s['url']) for s in SITE['social']), SITE['social']
    links = ''.join(f'<a href="{url}" target="_blank" rel="{rel}" aria-label="{name}">{logo(name)}</a>'
                    for name, url, rel in [('RSS', FEED, 'opener'), *((s['name'], s['url'], 'noopener') for s in SITE['social'])])
    return f'<nav class="follow" aria-labelledby="followh"><p id="followh">Follow Needle &amp; Dial</p><div>{links}</div></nav>'


def fill_page(tpl, values):
    """The page template with each placeholder replaced by its value, all in one pass: what is written in (the
    engine, a catalog's titles) is never searched for placeholders itself, so a title that happens to read
    __DEBUG__ stays as it is. Every placeholder must be in the template once, and have a value."""
    assert sorted(values) == sorted(PLACEHOLDERS) and all(tpl.count(k) == 1 for k in PLACEHOLDERS), 'placeholders'
    return re.sub('|'.join(PLACEHOLDERS), lambda m: values[m.group(0)], tpl)


# Where the page may load from (audit S4): the site itself, and the Archive, whose downloads redirect to its storage
# hosts (ia800….us.archive.org). blob: is the page's own sounds (station IDs, chimes), made in the browser.
ARCHIVE = 'https://archive.org https://*.archive.org'
# And, on a page that counts its visits, the counter's script at Cloudflare, and where that sends each one.
BEACON, COUNTS = 'https://static.cloudflareinsights.com/beacon.min.js', 'https://cloudflareinsights.com'
NOTE = 'needle-dial.from'  # what the page at a station's address leaves the counter, for a moment (tools/site_pages.py, address_page)


def with_counter(html):
    """A page of the live site with the visit counter at the end of its head (src/count.js, with what it needs written in),
    if the site has one (analytics, in src/site.json). Its content policy, written after this, goes by it."""
    if not SITE['analytics']:
        return html
    assert re.fullmatch(r'[0-9a-f]{32}', SITE['analytics']), 'analytics, in src/site.json, is not a token as Cloudflare writes one'
    src = bare((ROOT / 'src' / 'count.js').read_text(encoding='utf-8'))
    assert src.count('__COUNT__') == 1 and '</head>' in html, 'nowhere to write the counter'
    told = {'site': SITE['url'].rstrip('/'), 'token': SITE['analytics'], 'script': BEACON, 'note': NOTE}
    return html.replace('</head>', f"<script>\n{src.replace('__COUNT__', script_json(told)).strip()}\n</script>\n</head>", 1)


def fault_script(build, live):
    """What tells the site of a failure on a listener's device (src/faults.js, docs/faults.md), for the head of the radio's
    page, with what it needs written in: where to (faults, in src/site.json; a preview's own, apart from the site's), the site's
    address and the build's commit; or with null, if the site takes no reports."""
    src = bare((ROOT / 'src' / 'faults.js').read_text(encoding='utf-8'))
    assert src.count('__TO__') == 1, 'nowhere to write where the reports go'
    return src.replace('__TO__', script_json({'at': SITE['faults'] if live else SITE['faults'].replace('.', '-preview.', 1), 'site': SITE['url'].rstrip('/'), 'build': build.split()[0]} if SITE['faults'] else None)).strip()


def content_policy(html):
    """The page's content policy (audit S4): its own inline scripts and style by their SHA-256 hashes, and nothing
    else that runs: no inline handler, no other inline script, no eval, and no script from anywhere but the visit
    counter's, on a page that has one (with_counter). Images and fonts from the site; media from the site, the page's own
    sounds and the Archive; connections to the site and the Archive, to where the counter sends a visit, and, on the
    radio's page, to where the listeners are counted (src/page/10-company.js) and where it reports a failure (fault_script). The
    app's details and its worker (tools/app.py), and the site's other pages, which lie over the radio in the app
    (src/page/02-pages.js), from the site. No <base>, no form posts. Each built page has its own,
    since each carries its own script."""
    sha = lambda text: "'sha256-%s'" % base64.b64encode(hashlib.sha256(text.encode('utf-8')).digest()).decode()  # noqa: E731
    scripts = [m.group(2) for m in re.finditer(r'<script\b([^>]*)>(.*?)</script>', html, re.S) if 'json' not in m.group(1)]
    styles = re.findall(r'<style>(.*?)</style>', html, re.S)
    assert scripts and styles, 'a page with no script or no style'
    counts, company = BEACON in html, re.search(r'const COMPANY = \{"at": ?"(wss://[a-z0-9.-]+)/"', html)
    assert bool(company) == bool(SITE['listeners'] and 'const COMPANY = ' in html), 'listeners, in src/site.json, is not an address as the page needs it: wss://…/'
    faults = re.search(r'const TO = \{"at": ?"(https://[a-z0-9.-]+/[a-z]+)"', html)
    assert bool(faults) == bool(SITE['faults'] and 'const TO = ' in html), 'faults, in src/site.json, is not an address as the page needs it: https://…/faults'
    return '; '.join([
        "default-src 'none'",
        'script-src ' + ' '.join([*map(sha, scripts), *([BEACON] if counts else [])]),
        'style-src ' + ' '.join(map(sha, styles)),
        "img-src 'self'",
        "font-src 'self'",
        f"media-src 'self' blob: {ARCHIVE}",
        f"connect-src 'self' {ARCHIVE}" + (f' {COUNTS}' if counts else '') + (f' {company.group(1)}' if company else '') + (f' {faults.group(1)}' if faults else ''),
        "frame-src 'self'",
        "manifest-src 'self'",
        "worker-src 'self'",
        "base-uri 'none'",
        "form-action 'none'",
    ])


def with_policy(html):
    """The page with its content policy (content_policy) as a meta tag right after its charset, ahead of everything
    the policy governs; written last, once the page's scripts are whole."""
    charset = '<meta charset="utf-8">\n'
    assert html.startswith('<!DOCTYPE html>') and charset in html[:200], 'the charset is not where the policy goes'
    return html.replace(charset, charset + f'<meta http-equiv="Content-Security-Policy" content="{content_policy(html)}">\n', 1)
