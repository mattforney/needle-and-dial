"""Shared by build.py and snapshot.py: the station catalog, the weekly snapshot files, and what the build writes
into the page.

The schedule's settings come from the station table, src/stations.json, which the page's engine reads too (audit
M2 and M5): the weeks' start (EPOCH, Monday 23 Nov 2026, 00:00 US Central Standard Time, and from 7 Dec 2026
Monday 00:00 Eastern time, following daylight saving time: week_start), the load gap, the station break and its
first week, 6925's crate and the first weeks of the stations that start later.
"""
import base64
import datetime
import hashlib
import json
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLE = json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))
SITE = json.loads((ROOT / 'src' / 'site.json').read_text(encoding='utf-8'))  # the site's address, and whether it's listed
_SCHEDULE = TABLE['schedule']
STARTS = {st['key']: st['start'] for st in TABLE['stations'] if st.get('start')}  # a station's first week, if it starts later
ORDER = ['ads', 'gramophone', 'whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'storytime', 'tapers', 'freeform', 'nocturne', 'mission', 'jukebox', 'numbers', 'holiday']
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


def head_catalog(week=None):
    """The catalog as it stands in catalog/, one entry per station file. The Jukebox's library is far too big
    for a page, and it plays a year a week, so it stands as the records of schedule week `week` (by default next
    week, the one a snapshot drafted now is for): see jukebox_crate. The Gramophone's stands as the records that week
    may play: none still under copyright (gramophone_crate). An old-time radio station's, as that week's share of
    each series (otr_crate)."""
    out = {k: json.loads((ROOT / 'catalog' / f'{k}.json').read_text(encoding='utf-8')) for k in ORDER if (ROOT / 'catalog' / f'{k}.json').exists()}
    k = week_index(now()) + 1 if week is None else week
    if 'jukebox' in out:
        out['jukebox'] = jukebox_crate(out['jukebox'], k)
    if 'gramophone' in out:
        out['gramophone'] = gramophone_crate(out['gramophone'], k)
    for key in OTR:
        if key in out:
            out[key] = otr_crate(out[key], k)
    if 'holiday' in out and not holiday_in(out['holiday'], k):
        del out['holiday']  # Christmas and New Year's programs ride only in the weeks they play
    if 'holiday' in out and 'gramophone' in out['holiday']:
        out['holiday'] = dict(out['holiday'], gramophone=gramophone_crate(out['holiday']['gramophone'], k))
    if 'numbers' in out:
        lib = out['numbers']
        out['numbers'] = numbers_crate(lib, k)
        if 'holiday' in out and lib.get('h') and out['numbers']['p']:
            out['numbers']['h'] = lib['h']  # its Christmas and New Year's shows, with the other stations' holiday programs
    return out


def holiday_in(h, k):
    """Whether schedule week k meets the holiday's days (catalog/holiday.json: from, to)."""
    return week_date(k) <= h['to'] and week_date(k + 1) > h['from']


def jukebox_crate(lib, k):
    """The Jukebox's records for schedule week k: the year group the week falls on, a group a week from its first
    week (lib['start']), and none before that. A side recorded in year Y plays only from 1 January of Y+102: one
    first issued the year after it was recorded (late in 1925, say, for 1926) is in the US public domain from
    the 1 January 101 years after it was issued."""
    k0 = date_week(lib['start'])
    if k < k0:
        return {'k': 'jukebox', 'y': '', 'e': []}
    g = lib['groups'][(k - k0) % len(lib['groups'])]
    year = int(week_date(k)[:4])
    yr = lambda e: int(e.split('|')[3])
    return {'k': 'jukebox', 'y': g['y'], 'e': [e for e in lib['e'] if g['from'] <= yr(e) <= g['to'] and year >= yr(e) + 102]}


def gramophone_crate(lib, k):
    """The Gramophone's records for schedule week k: a record dated year Y plays only in a week that starts in Y+101
    or later. A sound recording published in Y is in the US public domain from 1 January of Y+101 (17 U.S.C. sec. 1401:
    100 years after publication, for those of 1923 to 1946), and the Gramophone takes a record's year as the year it
    was published, as its rights line says. So 1926's join in the week of 4 Jan 2027, the first to start in 2027
    (Matt's call, 4 Dec 2026); its Christmas and New Year's records go by the same rule."""
    year = int(week_date(k)[:4])
    return dict(lib, e=[e for e in lib['e'] if int(e.split('|')[3]) + 101 <= year])


# The old-time radio stations' episodes a week: every episode of their series runs to thousands of hours a station,
# far more than a week. The numbers are in src/stations.json.
OTR = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')
OTR_CRATE = _SCHEDULE['otrCrate']


def otr_shares(lib):
    """Each series' hours in a week's crate: OTR_CRATE's hours shared by the series' hours on file, none more than
    its cap of them (the rest shared again among the others) and none less than its floor, nor more than the series
    holds. A series is a name: the Jack Benny Program's ten seasons, each an Archive set, are one."""
    hours = [sum(float(e.split('|')[1]) for e in g) / 3600 for g in _otr_series(lib).values()]
    want, cap, fixed = float(OTR_CRATE['hours']), float(OTR_CRATE['cap']) * float(OTR_CRATE['hours']), {}
    while True:
        free = [n for n in range(len(hours)) if n not in fixed]
        left, pool = want - sum(fixed.values()), sum(hours[n] for n in free)
        over = [n for n in free if pool and left * hours[n] / pool > cap]
        if not over:
            break
        for n in over:
            fixed[n] = cap
    share = [fixed.get(n, (left * hours[n] / pool) if pool else 0) for n in range(len(hours))]
    return [min(h, max(x, float(OTR_CRATE['floor']))) for h, x in zip(hours, share, strict=True)]


def _otr_series(lib):
    """A station's series by name, each its episodes in air-date order across its Archive sets (undated ones after,
    in their own order), as (set's place, line) pairs' lines; _otr_places keeps the places."""
    return {n: [line for _p, line in pl] for n, pl in _otr_places(lib).items()}


def _otr_places(lib):
    by = {}
    for p, s in enumerate(lib['s']):
        by.setdefault(s['n'], []).extend((p, e) for e in s['e'])
    date = lambda e: (e.split('|') + ['', '', '', ''])[3] or '9999'  # noqa: E731
    return {n: sorted(pl, key=lambda x: (date(x[1]), x[0])) for n, pl in by.items()}


def otr_crate(lib, k):
    """An old-time radio station's episodes for schedule week k: each series' share of the crate (otr_shares), the
    next of its episodes in air-date order after week k-1's, round and round from OTR_CRATE's first week, so a series
    plays through in order, a week's share at a time. The station's catalog says so ('o': the week), and the engine
    plays them in that order. A series wholly within its share plays whole every week. A week before the first takes
    the first week's, so a week drafted early starts a series from its start, not its end. The station's series come in
    the library's order, each as runs of one set's episodes in the order they play: a series in several sets (the Jack
    Benny Program's seasons) is as many runs as its share crosses from one set to another, and the engine joins them."""
    k0 = date_week(OTR_CRATE['from'])
    runs = []
    for (_n, pl), share in zip(_otr_places(lib).items(), otr_shares(lib), strict=True):
        secs = [float(e.split('|')[1]) for _p, e in pl]
        total, want = sum(secs), share * 3600
        if want >= total:
            take = pl
        else:
            start = (max(k - k0, 0) * want) % total
            at, t = [], 0.0
            for d in secs:
                at.append(t)
                t += d
            take = [x for x, a in zip(pl, at, strict=True) if start <= a < start + want]
            take += [x for x, a in zip(pl, at, strict=True) if a < start + want - total]  # round the end to the start
        for p, e in take:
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
    """One station per line, and one Archive item's levels per line, so a diff shows what changed."""
    cat = snap['catalog']
    head = {'from': snap['from'], 'exclude': snap['exclude'], **{k: snap[k] for k in ('gap', 'brk') if snap.get(k)}}
    lines = [json.dumps(head, ensure_ascii=False, separators=(',', ':'))[:-1] + ',"catalog":{']
    lines += [json.dumps(k, ensure_ascii=False) + ':' + json.dumps(cat[k], ensure_ascii=False, separators=(',', ':')) + (',' if i < len(cat) - 1 else '') for i, k in enumerate(cat)]
    out = '\n'.join(lines) + '\n}'
    lv = snap.get('levels')
    if lv:
        ids = sorted(lv)
        out += ',"levels":{\n' + '\n'.join(json.dumps(i, ensure_ascii=False) + ':' + json.dumps(lv[i], ensure_ascii=False, separators=(',', ':')) + (',' if n < len(ids) - 1 else '') for n, i in enumerate(ids)) + '\n}'
    return out + '}\n'


def catalog_levels(cat, path=None):
    """The rows of catalog/levels.json (tools/levels.js) for the Archive items this catalog plays."""
    p = path or ROOT / 'catalog' / 'levels.json'
    if not p.exists():
        return {}
    items = json.loads(p.read_text(encoding='utf-8'))['items']
    text = json.dumps(cat, ensure_ascii=False)
    out = {i: items[i] for i in sorted(items) if json.dumps(i, ensure_ascii=False)[1:-1] in text}
    # 6925's items can hold hundreds of a listener's recordings, a few of them in a week's crate: their levels only
    if cat.get('numbers'):
        others = json.dumps({k: v for k, v in cat.items() if k != 'numbers'}, ensure_ascii=False)
        files = {}
        for x in cat['numbers']['p'] + cat['numbers']['f'] + cat['numbers'].get('h', []):
            files.setdefault(x['i'], set()).update(e.split('|')[0] for e in x['e'])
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


PLACEHOLDERS = ('__HEAD__', '__ENGINE__', '__CATALOG__', '__ANNOUNCE__', '__RIGHTS__', '__BUILD__', '__DEBUG__', '__PREVIEW__')


def head_tags(listed):
    """The head's tags that name the site's address (audit C5): its canonical address, and the address and picture a
    shared link shows, which must be whole addresses; and, on a page search engines should leave out, a noindex tag.
    The site's other tags (its description, icons, colour) are in the template."""
    url = SITE['url']
    assert re.fullmatch(r'https://[^\s"<>&]+/', url), url
    tags = [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">', f'<meta property="og:image" content="{url}icons/og.png">']
    return '\n'.join((['<meta name="robots" content="noindex">'] if not listed else []) + tags)


def fill_page(tpl, values):
    """The page template with each placeholder replaced by its value, all in one pass: what is written in (the
    engine, a catalog's titles) is never searched for placeholders itself, so a title that happens to read
    __DEBUG__ stays as it is. Every placeholder must be in the template once, and have a value."""
    assert sorted(values) == sorted(PLACEHOLDERS) and all(tpl.count(k) == 1 for k in PLACEHOLDERS), 'placeholders'
    return re.sub('|'.join(PLACEHOLDERS), lambda m: values[m.group(0)], tpl)


# Where the page may load from (audit S4): the site itself, and the Archive, whose downloads redirect to its storage
# hosts (ia800….us.archive.org). blob: is the page's own sounds (station IDs, chimes), made in the browser.
ARCHIVE = 'https://archive.org https://*.archive.org'


def content_policy(html):
    """The page's content policy (audit S4): its own inline scripts and style by their SHA-256 hashes, and nothing
    else that runs: no inline handler, no other inline script, no eval, no script from anywhere. Images and fonts from
    the site; media from the site, the page's own sounds and the Archive; connections to the site and the Archive.
    No <base>, no form posts. Each built page has its own, since each carries its own script."""
    sha = lambda text: "'sha256-%s'" % base64.b64encode(hashlib.sha256(text.encode('utf-8')).digest()).decode()  # noqa: E731
    scripts = [m.group(2) for m in re.finditer(r'<script\b([^>]*)>(.*?)</script>', html, re.S) if 'json' not in m.group(1)]
    styles = re.findall(r'<style>(.*?)</style>', html, re.S)
    assert scripts and styles, 'a page with no script or no style'
    return '; '.join([
        "default-src 'none'",
        'script-src ' + ' '.join(map(sha, scripts)),
        'style-src ' + ' '.join(map(sha, styles)),
        "img-src 'self'",
        "font-src 'self'",
        f"media-src 'self' blob: {ARCHIVE}",
        f"connect-src 'self' {ARCHIVE}",
        "base-uri 'none'",
        "form-action 'none'",
    ])


def with_policy(html):
    """The page with its content policy (content_policy) as a meta tag right after its charset, ahead of everything
    the policy governs; written last, once the page's scripts are whole."""
    charset = '<meta charset="utf-8">\n'
    assert html.startswith('<!DOCTYPE html>') and charset in html[:200], 'the charset is not where the policy goes'
    return html.replace(charset, charset + f'<meta http-equiv="Content-Security-Policy" content="{content_policy(html)}">\n', 1)
