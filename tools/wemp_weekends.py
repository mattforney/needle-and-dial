#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""WEMP's weekends, a draft: Leo Laporte in the afternoons, RM World Travel and Rush Limbaugh in the evenings, Art Bell's
weekend shows, Heather Wade overnight, and the morning replays.

Matt's calls of 10 and 11 Dec 2026. WEMP's weekends, in Eastern time:
  Saturday 1 to 5 AM   Art Bell's Coast to Coast AM, Friday night's (tools/wemp_draft.py)
  Saturday 5 to 9 AM   the same night of Coast to Coast AM again, from the top: a replay
  Saturday 4 to 7 PM   The Tech Guy with Leo Laporte, a Saturday of its own
  Saturday 7 to 9 PM   RM World Travel with Robert & Mary Carey and Rudy Maxa, a Saturday of its own
  Saturday 9 PM to 1 AM  Art Bell, a Coast to Coast AM from an earlier year
  Sunday 1 to 5 AM     Heather Wade, Saturday night's
  Sunday 5 to 9 AM     the same night of Heather Wade again: a replay
  Sunday 4 to 7 PM     The Tech Guy, a Sunday of its own
  Sunday 7 to 10 PM    The Rush Limbaugh Show, Friday's three hours again (many of his affiliates aired a best-of
                       on weekends)
  Sunday 10 PM to 1 AM Art Bell's Midnight in the Desert, its three hours
  Monday 1 to 5 AM     Heather Wade, Sunday night's
The weekend's other hours are fill for now: WEMP is heard in them only before KOTW's sign-on and after its sign-off.

Sunday's Limbaugh is Friday's show again, its three hours (Matt's call of 12 Dec 2026; on his own points, Friday's are:
those hours' segments, due where they were). WEMP has him from 3 to 6 PM on weekdays, but 840 is KOTW's until its
sign-off (5:38 to 9:51 PM Eastern through the year), so WEMP's listeners hear at most the last twenty minutes of his
third hour: the rest is new to them on Sunday.

Sunday night is Art Bell's Midnight in the Desert from 10 PM to 1 AM (Matt's call of 12 Dec 2026, in place of
Dreamland: a two-hour show in under two hours of recording, where Midnight in the Desert ran three and the Archive has
more of it). The week turns at midnight on Sunday, so its three hours are two slots: its first two in Sunday's, 10 PM
to midnight, and its third in the next week's Monday midnight to 1 AM. Its recordings have the breaks cut out (2.2 to
2.6 hours of a three-hour show), so it plays on its own points (tools/wemp_points.py night()): each hour of the show an
hour of the slot, from where the hour begins in the recording (CLOCKS: measured by research/wemp/clocks.py where its
hours open; else its thirds), cut in three at its pauses, from :06 to :59. The first week's hour after midnight is the
third hour of the Midnight in the Desert of the Sunday before it, drafted for that alone, or, with --aired, the one the
week before aired.

Heather Wade's episodes come from the fifth survey pass (DATA/weekends.json.gz, research/library/survey.py's weekends
part): her own uploads, a recording a night, under CC BY-NC-ND. Her shows aired on weeknights, so a weekend night takes
the episode of the nearest date:
  1. the same date in a year that shares the calendar (2026 has none of hers; 2027's 2021 has a few);
  2. else the nearest date within three days, in any year: an original before a replay, then the year nearest 1998
     (WEMP's era; of two as near, the later), then the nearest date;
  3. else the nearest time of year she has.
An episode counts if it's at least FULL long and no more than the slot's hours and a quarter, no flaw is named in its
title (incomplete, truncated, minutes of audio missing, the show or an interview ended early), and it isn't drafted
already. Her early 2018 nights are Midnight in the Desert's; from that summer her show is The Kingdom of Nye.

Art Bell's weekend shows come from the fourth pass's every night of his (DATA/artbell.json.gz), as his weeknights do,
and never a night the weeknights' draft has: Saturday evening's is the Coast to Coast AM of its date in the nearest year
before the one sharing its calendar, else within three days of it in those years (the nearest year, then the nearest
date). Sunday's is the Midnight in the Desert of its date in a year sharing the calendar (he hosted it in 2015, which
shares 2026's, but on weeknights), else of the nearest time of year he has. A night counts as one recording, of two
hours or more, and for Midnight in the Desert no more than MITD_MAX, what its three hours hold on its points.

The Tech Guy's days come from the seventh pass (DATA/laporte.json.gz): a weekend day is matched as a weekday is, and
counts with at least FULL of it the Archive gives anyone and no more than its slot's hours and a quarter.

Rudy Maxa's Saturdays come from the same pass: RM World Travel's two hours, a file each (45:36) in an item each, from
May 2024 to March 2025 that the Archive gives anyone. A Saturday is matched as a weekday is (tools/wemp_weekdays.py), and
counts if both its hours are there.

The clocks, until each show's own is measured from its recordings: Heather Wade's recordings run about as long as her
show did, her own breaks in them, twice an hour at about :27:30 and :57:30. Where the clocks survey finds them
(DATA/clocks_wade.json.gz; Matt's calls, research/wemp/wade_heard.json, give where each pod of commercials begins
and ends, and a break he heard is cut as he called it: tools/wemp_points.py pods_cuts()), her commercials are cut and
what's left plays due where it was, so WEMP's breaks fall where hers did. A recording with her breaks cut out of it (her
Midnight in the Desert of 2 Jan 2018) plays on its own points where Matt heard each break ("break" in
research/wemp/wade_heard.json: tools/wemp_points.py joined()): an hour of hers to an hour of the slot, from :06, her
half-hour break between its two segments, the last ending at :59. A night whose breaks weren't found plays whole, WEMP
adding only its top of the hour (6:00, the legal ID and the news). Midnight in the Desert is on its own points (above).
RM World Travel is on its own points too, its breaks at the same seconds every week: Matt's calls on one Saturday's two
hours (research/wemp/maxa_heard.json) cut its commercials in every Saturday's (maxa_points()), each hour from :06 with
its stretches due where they were, the break cut out of the recording taking what the hour lacks (tools/wemp_points.py
hour_points()); a Saturday whose breaks weren't found has WEMP's breaks around what an hour of it holds, as The Tech
Guy's days do, as the weekdays' do; Coast to Coast AM and Limbaugh keep theirs.
A replay is the same pieces again, each marked "(replay)" in its title, from the top of its slot; the pieces that
play the show again from the top keep their own title.

  python3 tools/wemp_weekends.py 2026-12-14 --weeks 3 --data DIR [--drafts research/wemp] [--out DIR]

reads DIR's weekends.json.gz, artbell.json.gz and laporte.json.gz (a show without its survey is left out, and said so),
the clocks surveys' clocks_mitdbell.json.gz and clocks_wade.json.gz (without them, those shows play whole),
the weeknights' and weekdays' drafts (DRAFTS/weeknights.json, DRAFTS/weekdays.json) for Friday's Bell and
Limbaugh, and writes OUT/weekends.json (the shows and each week's weekend slots, as catalog/wemp.json has them) and
OUT/weekends.md (the weekends, for reading). With --aired CATALOG (catalog/wemp.json's form), the weeks it holds before
the first Monday count as aired (tools/wemp_week.py): no night or day they played is drafted again, and the first
week's hour after midnight goes on with the Midnight in the Desert the week before played on its Sunday (none, if it
played none; if the catalog doesn't hold that week, one drafted for that alone, as without it). Nothing here goes on the air: WEMP's catalog needs its fill, its recordings'
levels and the word screens first.
"""
import argparse, datetime as dt, gzip, json, os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ndlib  # noqa: E402  (the schedule's weeks, counted as the page counts them)
import wemp_draft as WN  # noqa: E402  (Bell's weeknights: his nights' titles, clock and calendar twins)
import wemp_weekdays as WD  # noqa: E402  (the weekdays' matching rules and clocks)
import wemp_points as WP  # noqa: E402  (a show on its own points)

SAT, SUN = 5, 6  # days after Monday
NIGHT = (1, 5)  # Heather Wade's nights and the replays' first block: 1 to 5 AM Eastern
REPLAY = (5, 9)  # the replays: 5 to 9 AM Eastern
EVENING = (19, 21)  # Rudy Maxa on Saturday: 7 to 9 PM Eastern
LIMBAUGH_SUN = (19, 22)  # Limbaugh on Sunday: 7 to 10 PM Eastern, Friday's three hours again
AFTERNOON = (16, 19)  # The Tech Guy: 4 to 7 PM Eastern
BELL_SAT = (21, 25)  # Art Bell, an earlier year's: Saturday 9 PM to 1 AM Eastern
BELL_SUN = (22, 25)  # Midnight in the Desert: Sunday 10 PM to 1 AM Eastern, the hour after midnight the next week's
MITD = ('mitdbell', 'Midnight in the Desert', 'Art Bell')
MITD_FULL = 2 * 3600  # the least of a Midnight in the Desert that counts
MITD_MAX = 3 * (WP.LAST_END - WP.TOP_BACK - (WP.PARTS - 1) * WP.MIN_BREAK)  # the most its three hours hold: 2:33:00
LAPORTE_FULL = 90 * 60  # the least of a day of The Tech Guy that counts
LAPORTE = ('laporte', 'The Tech Guy', 'Leo Laporte')
WADE_FULL = int(2.5 * 3600)  # the least of a night that counts
MAXA_FULL = 80 * 60  # both of RM World Travel's hours
TOP = [[0, 360, 'top']]  # WEMP's top of the hour, all it adds to a show whose recordings carry their own breaks
WADE_SHOWS = {'mitd': 'Midnight in the Desert', 'nye': 'The Kingdom of Nye'}
MAXA = ('maxa', 'RM World Travel', 'Robert & Mary Carey and Rudy Maxa')
# A flaw the uploader names in an episode's title (not "Missing Time", a night's subject)
FLAW = re.compile(r'incomplete|truncated|missing \d+ ?min|ends? (?:the )?(?:show|interview) early', re.I)
REPEAT = re.compile(r'\b(?:replay|rebroadcast|best of|encore|rerun)\b', re.I)
# The uploader's spellings, corrected where the title goes on the air
FIX = {'Stattery': 'Slattery', 'Eceti': 'ECETI', 'Eperienced': 'Experienced', 'Conciousness': 'Consciousness',
       'Soltice': 'Solstice', 'Foklore': 'Folklore', 'Openlines': 'Open Lines', 'Lines-': 'Lines -'}
SMALL = {'a', 'an', 'and', 'at', 'by', 'for', 'in', 'of', 'on', 'or', 'the', 'to', 'vs', 'with', 'from'}


def eastern(day, hour):
    """Wall-clock hour of day in New York, as a UTC datetime: daylight time from 2 AM on March's second Sunday to 2 AM
    on November's first (US, since 2007); of an hour that comes twice, the first."""
    y = day.year
    wall = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=hour)
    dst = dt.datetime(y, 3, ndlib._nth_sunday(y, 3, 2), 2) <= wall < dt.datetime(y, 11, ndlib._nth_sunday(y, 11, 1), 2)
    return (wall - dt.timedelta(hours=-4 if dst else -5)).replace(tzinfo=dt.timezone.utc)


def week_of(monday):
    """The schedule week that starts on a Monday."""
    return ndlib.week_index(dt.datetime.combine(monday, dt.time(12), tzinfo=dt.timezone.utc))


def span(monday, days, h0, h1):
    """A slot's place in the week from monday: seconds from the week's start to h0 and h1 o'clock Eastern, days after
    Monday (a Sunday slot across a change of the clocks runs an hour short or long, as the air does)."""
    k, day = week_of(monday), monday + dt.timedelta(days=days)
    start = ndlib.week_start(k)
    return int((eastern(day, h0) - start).total_seconds()), int((eastern(day, h1) - start).total_seconds())


def episode_title(name):
    """An episode's title from its file name: what follows the date and the uploader's notes, words capitalized."""
    base = os.path.basename(name)
    while re.search(r'\.mp3$', base, re.I):
        base = base[:-4]
    base = re.sub(r'^\d{8}\s*', '', base)
    for note in (r'MITD', r'NIA', r'TKON on LNM', r'Kicked Off LNM', r'Archive Version'):  # the uploader's notes before the subject
        base = re.sub(rf'^(?:-\s*)?{note}\s*-+\s*', '', base.strip())
    base = re.sub(r'^-\s*', '', base.strip())
    words = []
    for i, w in enumerate(base.replace('_', ' ').split()):
        w = FIX.get(w, w)
        words.append(w if (i and w.lower() in SMALL) or not w[:1].islower() else w[:1].upper() + w[1:])
    return re.sub(r'\s*-+\s*', ' - ', ' '.join(words)).strip(' -')


def wade_days(survey):
    """Heather Wade's nights from the fifth pass ({date: day}, as the sixth pass's days are): the longest recording of
    each date (a second one is an extra hour), playable or not, with its show and title."""
    days = {}
    for kind in survey['kinds'].values():
        for i, x in (kind.get('read') or {}).items():
            if 'error' in x or 'heather wade' not in (x['item'].get('creator') or '').lower():
                continue
            for f in x['files']:
                m = re.search(r'(?:^|/)(20\d\d)(\d\d)(\d\d)\b', f['name'])
                if not m:
                    continue
                d = f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
                if d in days and days[d]['files'][0][1] >= f['secs']:
                    continue
                mitd = bool(re.search(r'\bMITD\b', f['name'])) or f.get('creator') == WADE_SHOWS['mitd']
                days[d] = {'id': i, 'files': [[f['name'], f['secs'], episode_title(f['name']), bool(f['private'] or x['item'].get('restricted'))]],
                           'sh': 'mitd' if mitd else 'nye', 'flaw': bool(FLAW.search(f['name'])), 'repeat': bool(REPEAT.search(f['name'])), 'guest': False}
    return days


def maxa_days(survey):
    """RM World Travel's Saturdays from the fifth pass ({date: day}): its two hours, a and b, each its own item."""
    parts = {}
    for kind in survey['kinds'].values():
        for i, x in (kind.get('read') or {}).items():
            if 'error' in x:
                continue
            for f in x['files']:
                m = re.search(r'rmaxa_sat_(\d{4})(\d\d)(\d\d)([ab])\.mp3$', f['name'])
                if m:
                    parts.setdefault(f'{m.group(1)}-{m.group(2)}-{m.group(3)}', {})[m.group(4)] = [i, f['name'], f['secs'], bool(f['private'] or x['item'].get('restricted'))]
    days = {}
    for d, p in parts.items():
        hours = [p[h] for h in 'ab' if h in p]
        # a day as the weekdays' are, its files in order; each piece names its own item
        days[d] = {'id': hours[0][0], 'ids': [h[0] for h in hours], 'files': [[h[1], h[2], '', h[3]] for h in hours],
                   'whole': len(hours) == 2, 'guest': False, 'repeat': False}
    return days


def maxa_points(data, heard_path):
    """RM World Travel's cuts and joins for each hour the clocks survey measured ({(item, file): (cuts, joins)}): Matt's
    calls on one Saturday's two hours (research/wemp/maxa_heard.json), the commercials he cut laid as pods over each
    hour's breaks, else cut where the same hour of his (a, b) had them, and the break cut out of the recording at his
    second in every hour of its letter, its breaks coming at the same seconds every week. None without the survey or his
    calls."""
    path = os.path.join(data, 'clocks_maxa.json.gz')
    if not os.path.exists(path):
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        clk = json.load(f)
    heard = WP.heard_calls(heard_path)
    model = WP.pods_model(clk, heard)
    if not model:
        return None
    letter = {fn[-5]: calls for (_i, fn), calls in heard.items()}  # ...rmaxa_sat_20241221a.mp3: hour a
    out = {}
    for x in clk['files']:
        calls = letter.get(x['f'][-5])
        cuts = WP.pods_cuts(x, model, heard.get((x['i'], x['f'])), WP.called_cuts(calls) if calls else None)
        out[(x['i'], x['f'])] = (cuts, WP.called_breaks(calls) if calls else [])
    return out


def counts_night(b, most):
    """Whether one of Heather Wade's nights counts."""
    return bool(b) and not b['files'][0][3] and WADE_FULL <= b['files'][0][1] <= most and not b['flaw']


def pick_night(night, best, used, most):
    """Heather Wade's episode for the weekend night of date night: (its date, how it matched), or None."""
    ok = lambda k: k not in used and counts_night(best.get(k), most)  # noqa: E731
    for y in WD.twins(night.year):
        k = f'{y}-{night:%m-%d}'
        if ok(k):
            return k, f'same date, {y}'
    near = []
    for k in best:
        if not ok(k):
            continue
        d = dt.date.fromisoformat(k)
        try:
            off = (d - dt.date(d.year, night.month, night.day)).days
        except ValueError:  # 29 February in a year without one
            continue
        if abs(off) <= 3:
            near.append((best[k]['repeat'], abs(d.year - WD.ERA), -d.year, abs(off), k, off))
    if near:
        rep, _, _, _, k, off = min(near)
        d = dt.date.fromisoformat(k)
        return k, f'{d:%A} {d.day} {d:%b %Y}' + (f', {abs(off)} day{"s" if abs(off) > 1 else ""} {"later" if off > 0 else "earlier"}' if off else ', the same date') + (', a replay' if rep else '')
    doy = lambda d: (d - dt.date(d.year, 1, 1)).days  # noqa: E731
    far = [(best[k]['repeat'], min(abs(doy(dt.date.fromisoformat(k)) - doy(night)), 365 - abs(doy(dt.date.fromisoformat(k)) - doy(night))),
            abs(int(k[:4]) - WD.ERA), k) for k in best if ok(k)]
    if not far:
        return None
    _, gap, _, k = min(far)
    return k, f'{dt.date.fromisoformat(k):%d %b %Y}: the nearest time of year she has, {gap} days off'


def near_off(d, night):
    """How many days d falls from night's date in d's own season: across New Year too (30 December is three days before
    2 January)."""
    offs = []
    for y in (d.year - 1, d.year, d.year + 1):
        try:
            offs.append((d - dt.date(y, night.month, night.day)).days)
        except ValueError:  # 29 February in a year without one
            continue
    return min(offs, key=abs) if offs else 999


def bell_counts(b, key, used, show, full):
    """Whether one of Art Bell's nights counts: one recording of the show, at least full long, not stream-only, not
    drafted already."""
    return bool(b) and key not in used and b.get('show') == show and len(b['files']) == 1 and b['secs'] >= full and not b.get('stream')


def pick_earlier(night, best, used):
    """Saturday evening's Art Bell for the night of date night: (the date of a Coast to Coast AM from a year before the
    one sharing night's calendar, how it matched), or None."""
    y = WN.twin(night.year)
    ok = lambda k: int(k[:4]) < y and bell_counts(best.get(k), k, used, 'Coast to Coast AM', WN.FULL)  # noqa: E731
    for yy in range(y - 1, 1979, -1):
        k = f'{yy}-{night:%m-%d}'
        if ok(k):
            return k, f'same date, {yy}'
    near = [(y - int(k[:4]), abs(off), k, off) for k in best if ok(k) and abs(off := near_off(dt.date.fromisoformat(k), night)) <= 3]
    if not near:
        return None
    _, _, k, off = min(near)
    return k, f'{k[:4]}, {abs(off)} day{"s" if abs(off) > 1 else ""} {"later" if off > 0 else "earlier"}'


def pick_mitd(night, best, used):
    """Sunday's Midnight in the Desert for the Sunday of date night: (a date, how it matched), or None."""
    ok = lambda k: bell_counts(best.get(k), k, used, MITD[1], MITD_FULL) and best[k]['secs'] <= MITD_MAX  # noqa: E731
    for y in WD.twins(night.year):
        if ok(k := f'{y}-{night:%m-%d}'):
            return k, f'same date, {y}'
    far = [(abs(near_off(dt.date.fromisoformat(k), night)), k) for k in best if ok(k)]
    if not far:
        return None
    gap, k = min(far)
    return k, f'{dt.date.fromisoformat(k):%a %d %b %Y}: the nearest time of year he has, {gap} days off'


def hours_of(clocks, item, f, secs):
    """Where a night's hours begin in its recording, its own breaks (where its music starts, or a recording it plays
    again, a bumper or an ID) and its pauses, from the clocks survey's measure of the show: (seams, how many were heard,
    marks, pauses), or Nones without it."""
    rec = next((x for x in (clocks or {}).get('files', []) if x['i'] == item and x['f'] == f and 'lef' in x), None)
    if not rec:
        return None, 0, (), None
    marks = []
    for m in sorted({float(a) for a, _b in WP.music(rec['lef'])} | {float(a) for a, _b, _c in rec.get('rec', [])}):
        if not marks or m - marks[-1] > WP.MUSIC_JOIN:  # one break: its music and what plays again in it, from its start
            marks.append(m)
    seams, heard = WP.seams_from([(m, m) for m in marks], secs, pauses=rec['sil'])
    return seams, heard, marks, rec['sil']


def mitd_title(f):
    """A Midnight in the Desert's title, from its file name: its guests or subject."""
    return re.sub(r'^MITD\s*-\s*', '', WN.topic(f))


def mitd_night(b, clocks=None):
    """A Sunday night's Midnight in the Desert on its own points: its three hours' pieces, due from Sunday 10 PM, and a
    row for the summary. clocks: research/wemp/clocks.py's measure of the show, for where its hours open and its pauses."""
    f, secs = b['files'][0], b['secs']
    seams, heard, marks, pauses = hours_of(clocks, b['id'], f, secs)
    p = WP.night(b['id'], f, secs, mitd_title(f), seams, pauses, marks=marks)
    cuts = [float(x['e'].split('|')[4]) for x in p][:-1]
    row = {'title': mitd_title(f), 'show': MITD[1], 'hours': round(secs / 3600, 2), 'heard': heard, 'measured': pauses is not None,
           'seams': seams or [round(secs * h / 3, 1) for h in range(3)], 'at_music': sum(1 for c in cuts if c in marks)}
    return p, row


def day_pieces(b, aired, room):
    """A day's files the Archive gives anyone, in order, titled by the day and part, then again from the top as much
    as room needs past them: the weekdays' pieces (tools/wemp_weekdays.py)."""
    fs, secs = WD.playable(b)
    p = [{'i': b['id'], 'e': f'{f[0]}|{round(f[1])}|{WD.title(aired, i, len(fs))}'} for i, f in enumerate(fs)]
    need = round(min(secs, room - secs + WD.SPARE)) if secs < room else 0
    for i, f in enumerate(fs):
        if need <= 0:
            break
        take = min(round(f[1]), need)
        p.append({'i': b['id'], 'e': f'{f[0]}|{round(f[1])}|{WD.title(aired, i, len(fs))} (again, from the top)' + (f'|0|{take}' if take < round(f[1]) else '')})
        need -= take
    return p, secs


def again_pieces(i, f, secs, title, need):
    """The pieces that play a show's recording again from the top, up to need seconds: [(item, "file|secs|title|0|to")]."""
    take = min(round(secs), need)
    return [{'i': i, 'e': f'{f}|{round(secs)}|{title} (again, from the top)' + (f'|0|{take}' if take < round(secs) else '')}] if take > 0 else []


def replayed(p):
    """A slot's pieces as a replay: the same, each marked so in its title but those playing the show again from the top
    (a piece on its own points keeps its due)."""
    out = []
    for x in p:
        f = x['e'].split('|')
        if '(again, from the top)' not in f[2]:
            f[2] += ' (replay)'
        out.append(dict(x, e='|'.join(f)))
    return out


def stretch(x):
    """The stretch of its file a piece plays: (from, to) in seconds."""
    f = x['e'].split('|')
    return (float(f[3]), float(f[4])) if len(f) >= 5 else (0.0, float(f[1]))


def heard(p):
    """The seconds of sound in pieces."""
    return sum(b - a for a, b in map(stretch, p))


def draft(monday, weeks, survey, nights, weekdays, artbell=None, laporte=None, clocks=None, wade_cuts=None, wade_joins=None, maxa_pts=None, own_c2c=None,
          history=None, sunday=None):
    """The weekend slots of the weeks from monday: the catalog's shows and each week's slots, a row a slot, and what's
    left out for want of a survey. artbell: the fourth pass's best night of each date; laporte: the seventh pass's best
    day of each date of The Tech Guy; clocks: the clocks survey's measure of Midnight in the Desert; wade_cuts: each of
    Heather Wade's nights' breaks, as wemp_points.pods_load() finds them ({(item, file): cuts or None}); wade_joins:
    where Matt heard her breaks in a recording that has them cut out ({(item, file): [seconds, ...]}); maxa_pts: RM
    World Travel's hours' cuts and joins, as maxa_points() finds them; history, sunday: what the weeks before played, and
    the Midnight in the Desert the week before played on its Sunday ('' none, None no week before), wemp_points.aired()'s."""
    wade, maxa = wade_days(survey), maxa_days(survey)
    history = history or {}
    used = {d for k in WADE_SHOWS for d in history.get(k, ())}
    used_maxa, used_lap = set(history.get(MAXA[0], ())), set(history.get(LAPORTE[0], ()))
    sh, out, rows, said, carry = {}, {}, [], {}, {}
    used_bell = {s['dt'] for wk in (nights.get('weeks') or {}).values() for s in wk}  # none of the weeknights' again
    used_bell |= {d for k in WN.BELL_SHOWS for d in history.get(k, ())}  # nor any night the weeks before played
    if artbell is None:
        said['bell'] = "no survey of Art Bell's nights"
    lclock = None
    if laporte is None:
        said['laporte'] = 'no survey of The Tech Guy yet'
    else:
        ph = WD.per_hour(laporte, *AFTERNOON, LAPORTE_FULL)
        if ph:
            lclock = WD.clock(ph)
            sh[LAPORTE[0]] = {'n': LAPORTE[1], 'a': LAPORTE[2], 'c': lclock}
            said['laporte'] = f'{ph / 60:.1f} min an hour in its recordings'
        else:
            said['laporte'] = 'no day of The Tech Guy counts' 
    wroom = (NIGHT[1] - NIGHT[0]) * WD.holds(TOP)  # what a night of Heather Wade's holds
    mhours = [f[1] for b in maxa.values() if b['whole'] and not any(f[3] for f in b['files']) for f in b['files']]
    mclock = WD.clock(round(statistics.median(mhours))) if mhours else None
    if mclock:
        sh[MAXA[0]] = {'n': MAXA[1], 'a': MAXA[2], 'c': mclock}
    maxa_ok = {k: b for k, b in maxa.items() if b['whole']}
    for w in range(weeks):
        mon = monday + dt.timedelta(days=7 * w)
        wk, slots = mon.isoformat(), []
        # Heather Wade: Sunday night (the week's Monday 1 to 5 AM), then Saturday night (Sunday 1 to 5 AM)
        for night, days in ((mon - dt.timedelta(days=1), 0), (mon + dt.timedelta(days=SAT), SUN)):
            a, e = span(mon, days, *NIGHT)
            got = pick_night(night, wade, used, (NIGHT[1] - NIGHT[0]) * 3600 * 1.25)
            if not got:
                rows.append({'slot': 'wade', 'week': wk, 'night': night.isoformat(), 'date': None})
                continue
            d, how = got
            used.add(d)
            b = wade[d]
            f, secs, t = b['files'][0][0], b['files'][0][1], b['files'][0][2]
            cut = (wade_cuts or {}).get((b['id'], f))  # her breaks found: what's left due where it was
            joins = None if cut else (wade_joins or {}).get((b['id'], f))  # her breaks cut out where Matt heard them: its own points
            p = WP.cut_pieces(b['id'], f, secs, t, cut, NIGHT[1] - NIGHT[0]) if cut else None
            p = p or (WP.joined(b['id'], f, secs, t, joins, NIGHT[1] - NIGHT[0]) if joins else None)
            p = p or [{'i': b['id'], 'e': f'{f}|{round(secs)}|{t}'}] + again_pieces(b['id'], f, secs, t, round(min(secs, wroom - secs + WD.SPARE)) if secs < wroom else 0)
            sh.setdefault(b['sh'], {'n': WADE_SHOWS[b['sh']], 'a': 'Heather Wade', 'c': TOP})
            slots.append({'a': a, 'e': e, 'sh': b['sh'], 'dt': d, 'p': p})
            rows.append({'slot': 'wade', 'week': wk, 'night': night.isoformat(), 'date': d, 'how': how, 'title': t, 'show': WADE_SHOWS[b['sh']],
                         'hours': round(secs / 3600, 2), 'item': b['id']}
                        | ({'own': len(p), 'cut_min': round(sum(z - a for a, z in cut) / 60), 'breaks': len(cut), 'cuts': cut, 'again_min': 0} if cut and 'due' in p[0] else
                           {'own': len(p), 'joins': joins, 'again_min': 0} if joins and 'due' in p[0] else
                           {'again_min': round(sum(int(x['e'].split('|')[4]) if x['e'].count('|') == 4 else int(x['e'].split('|')[1]) for x in p[1:]) / 60)}))
            if days == SUN:  # Sunday 5 to 9 AM: the same night again
                ra, re_ = span(mon, SUN, *REPLAY)
                slots.append({'a': ra, 'e': re_, 'sh': b['sh'], 'dt': d, 'p': replayed(p)})
                rows.append({'slot': 'wade replay', 'week': wk, 'night': night.isoformat(), 'date': d, 'title': t, 'show': WADE_SHOWS[b['sh']]})
        # Saturday 5 to 9 AM: Friday night's Coast to Coast AM again
        fri = next((s for s in nights.get('weeks', {}).get(wk, []) if s['a'] == span(mon, SAT, *NIGHT)[0]), None)
        if fri:
            ra, re_ = span(mon, SAT, *REPLAY)
            slots.append({'a': ra, 'e': re_, 'sh': fri['sh'], 'dt': fri['dt'], 'p': replayed(fri['p'])})
            rows.append({'slot': 'bell replay', 'week': wk, 'date': fri['dt'], 'title': fri['p'][0]['e'].split('|')[2]})
        else:
            rows.append({'slot': 'bell replay', 'week': wk, 'date': None})
        # Saturday 7 to 9 PM: RM World Travel
        sat = mon + dt.timedelta(days=SAT)
        got = WD.pick(sat, maxa_ok, MAXA_FULL, (EVENING[1] - EVENING[0]) * 3600 * 1.25, used_maxa) if mclock else None
        if got:
            d, how = got
            used_maxa.add(d)
            b, aired = maxa[d], dt.date.fromisoformat(d)
            a, e = span(mon, SAT, *EVENING)
            pts = [(maxa_pts or {}).get((b['ids'][n], f[0])) for n, f in enumerate(b['files'])]
            own = all(q and q[0] is not None for q in pts)  # each hour's breaks found: on its own points
            p = ([q for n, f in enumerate(b['files']) for q in WP.hour_points(b['ids'][n], f[0], f[1], WD.title(aired, n, len(b['files'])), *pts[n], n)]
                 if own else [{'i': b['ids'][n], 'e': f"{f[0]}|{round(f[1])}|{WD.title(aired, n, len(b['files']))}"} for n, f in enumerate(b['files'])])
            slots.append({'a': a, 'e': e, 'sh': MAXA[0], 'dt': d, 'p': p})
            rows.append({'slot': 'maxa', 'week': wk, 'day': sat.isoformat(), 'date': d, 'how': how, 'hours': round(sum(f[1] for f in b['files']) / 3600, 2)}
                        | ({'own': len(p), 'cuts': [q[0] for q in pts], 'joins': [q[1] for q in pts]} if own else {}))
        else:
            rows.append({'slot': 'maxa', 'week': wk, 'day': sat.isoformat(), 'date': None})
        # Sunday 7 to 10 PM: Friday's three hours of Limbaugh again (on his own points, those hours' segments)
        fri = next((s for s in weekdays.get('weeks', {}).get(wk, []) if s['sh'] == 'limbaugh' and s['a'] == (4 * 24 + 15) * 3600), None)
        hours, three = LIMBAUGH_SUN[1] - LIMBAUGH_SUN[0], None
        if fri and any('due' in x for x in fri['p']):
            three = [x for x in fri['p'] if x.get('due', 0) < hours * 3600]
        elif fri and len(fri['p']) >= hours:
            three = fri['p'][:hours]
        if three:
            a, e = span(mon, SUN, *LIMBAUGH_SUN)
            slots.append({'a': a, 'e': e, 'sh': 'limbaugh', 'dt': fri['dt'], 'p': replayed(three)})
            rows.append({'slot': 'limbaugh', 'week': wk, 'date': fri['dt'], 'hours': round(heard(three) / 3600, 2), 'own': sum('due' in x for x in three)})
        else:
            rows.append({'slot': 'limbaugh', 'week': wk, 'date': None})
        # Saturday and Sunday 4 to 7 PM: The Tech Guy
        for days in (SAT, SUN):
            day = mon + dt.timedelta(days=days)
            got = WD.pick(day, laporte, LAPORTE_FULL, WD.most_of(*AFTERNOON), used_lap) if lclock else None
            if not got:
                rows.append({'slot': 'laporte', 'week': wk, 'day': day.isoformat(), 'date': None})
                continue
            d, how = got
            used_lap.add(d)
            a, e = span(mon, days, *AFTERNOON)
            p, secs = day_pieces(laporte[d], dt.date.fromisoformat(d), (AFTERNOON[1] - AFTERNOON[0]) * WD.holds(lclock))
            slots.append({'a': a, 'e': e, 'sh': LAPORTE[0], 'dt': d, 'p': p})
            rows.append({'slot': 'laporte', 'week': wk, 'day': day.isoformat(), 'date': d, 'how': how, 'hours': round(secs / 3600, 2),
                         'again_min': round(sum(int(x['e'].split('|')[4]) if x['e'].count('|') == 4 else int(x['e'].split('|')[1]) for x in p if 'again' in x['e']) / 60)})
        if artbell is not None:
            # Saturday 9 PM to 1 AM: Art Bell, a Coast to Coast AM from an earlier year
            sat = mon + dt.timedelta(days=SAT)
            got = pick_earlier(sat, artbell, used_bell)
            if got:
                d, how = got
                used_bell.add(d)
                b = artbell[d]
                f, secs, t = b['files'][0], b['secs'], WN.topic(b['files'][0])
                sroom = (BELL_SAT[1] - BELL_SAT[0]) * WN.PER_HOUR
                p = [{'i': b['id'], 'e': f'{f}|{secs}|{t}'}] + ([{'i': b['id'], 'e': f'{f}|{secs}|{t} (again, from the top)|0|{min(secs, sroom - secs + WN.SPARE)}'}] if secs < sroom else [])
                ob = (own_c2c or {}).get((b['id'], f))
                if ob:  # on his own breaks (tools/wemp_draft.py's own_pieces())
                    p = WN.own_pieces(b['id'], f, t, ob[0], ob[1], BELL_SAT[1] - BELL_SAT[0])
                a, e = span(mon, SAT, *BELL_SAT)
                slots.append({'a': a, 'e': e, 'sh': 'c2c', 'dt': d, 'p': p})
                sh.setdefault('c2c', {'n': 'Coast to Coast AM', 'a': 'Art Bell', 'c': WN.C2C_CLOCK})
                rows.append({'slot': 'bell saturday', 'week': wk, 'day': sat.isoformat(), 'date': d, 'how': how, 'title': t, 'hours': round(secs / 3600, 2),
                             'own': len(ob[0]) if ob else 0})
            else:
                rows.append({'slot': 'bell saturday', 'week': wk, 'day': sat.isoformat(), 'date': None})
            # Sunday 10 PM to midnight: Dreamland, or Midnight in the Desert; the hour after midnight is the next week's
            # Sunday 10 PM to midnight: Midnight in the Desert's first two hours; its third is the next week's, Monday
            # midnight to 1 AM
            sun = mon + dt.timedelta(days=SUN)
            got = pick_mitd(sun, artbell, used_bell)
            if got:
                used_bell.add(got[0])
                p, row = mitd_night(artbell[got[0]], clocks)
                sh.setdefault(MITD[0], {'n': MITD[1], 'a': MITD[2], 'c': TOP})
                a, e = span(mon, SUN, BELL_SUN[0], 24)
                slots.append({'a': a, 'e': e, 'sh': MITD[0], 'dt': got[0], 'p': [x for x in p if x['due'] < (24 - BELL_SUN[0]) * 3600]})
                rows.append(dict(row, slot='bell sunday', week=wk, day=sun.isoformat(), date=got[0], how=got[1]))
                carry[w + 1] = (got[0], p, row)
            else:
                rows.append({'slot': 'bell sunday', 'week': wk, 'day': sun.isoformat(), 'date': None})
        if slots:
            out[wk] = slots
    if artbell is not None and weeks and sunday:
        # The first week's hour after midnight: the third hour of the one the week before aired on its Sunday
        if sunday not in artbell:
            raise SystemExit(f'the Midnight in the Desert aired the Sunday before {monday}, {sunday}, is not in the survey of his nights')
        p, row = mitd_night(artbell[sunday], clocks)
        carry[0] = (sunday, p, row)
    elif artbell is not None and weeks and sunday is None:
        # The first week's hour after midnight: the third hour of the Sunday before's, drafted for that alone (after the
        # weeks' own, so theirs are as they'd be without it)
        before = monday - dt.timedelta(days=1)
        got = pick_mitd(before, artbell, used_bell)
        if got:
            used_bell.add(got[0])
            p, row = mitd_night(artbell[got[0]], clocks)
            carry[0] = (got[0], p, dict(row, day=before.isoformat(), how=got[1]))
    for w, (d, p, row) in sorted(carry.items()):
        if w >= weeks:
            continue
        mon = monday + dt.timedelta(days=7 * w)
        wk = mon.isoformat()
        sh.setdefault(MITD[0], {'n': MITD[1], 'a': MITD[2], 'c': TOP})
        a, e = span(mon, 0, 0, BELL_SUN[1] - 24)
        late = (24 - BELL_SUN[0]) * 3600
        after = [dict(x, due=x['due'] - late) for x in p if x['due'] >= late]
        out.setdefault(wk, []).append({'a': a, 'e': e, 'sh': MITD[0], 'dt': d, 'p': after})
        rows.append({'slot': 'bell after midnight', 'week': wk, 'date': d, 'title': row['title'], 'show': row['show'],
                     'from': stretch(after[0])[0], 'sunday': row.get('day'), 'how': row.get('how')})
    for wk in out:
        out[wk].sort(key=lambda s: s['a'])
    if any(r['slot'] == 'limbaugh' and r['date'] for r in rows):
        sh['limbaugh'] = weekdays['sh']['limbaugh']
    return {'sh': sh, 'weeks': out}, rows, said


def markdown(cat, rows, said, monday, weeks):
    hm = lambda s: f'{s // 60}:{s % 60:02d}'  # noqa: E731
    day = lambda d: f'{dt.date.fromisoformat(d):%a %d %b %Y}'  # noqa: E731
    L = [f"# WEMP's weekends: a draft from {monday.isoformat()}, {weeks} week{'s' if weeks > 1 else ''}", '',
         "Made by `tools/wemp_weekends.py`. The Tech Guy has the afternoons, 4 to 7 PM Eastern, each day matched as a weekday is; "
         "RM World Travel has Saturday 7 to 9 PM and Rush Limbaugh Sunday 7 to 10 PM, Friday's three hours again; Art Bell has "
         "Saturday 9 PM to 1 AM, a Coast to Coast AM from an earlier year, and Sunday 10 PM to 1 AM, a Midnight in the Desert on "
         "its own points (its third hour after midnight is the next week's); Heather "
         "Wade has Saturday and Sunday nights, 1 to 5 AM, each the episode of the nearest date (her shows aired on weeknights); "
         "and Friday night's Coast to Coast AM and Saturday night's Heather Wade play again from 5 to 9 AM.", '']
    L += [f'- {k}: {v}.' for k, v in sorted(said.items())]
    for key in ('laporte', 'maxa', 'limbaugh', 'c2c', 'mitd', 'nye'):
        if key in cat['sh']:
            c = cat['sh'][key]['c']
            L.append(f"- {cat['sh'][key]['n']} ({cat['sh'][key]['a']}): " + ', '.join(f'{b[2]} {hm(b[0])} for {hm(b[1])}' for b in c) +
                     f'; {WD.holds(c) / 60:.1f} min of the show an hour.')
    L += ['', '## The Tech Guy, Saturday and Sunday 4 to 7 PM', '', '| Day | Show of | How it matches | Hours | Again from the top |', '|---|---|---|---|---|']
    for r in (r for r in rows if r['slot'] == 'laporte'):
        L.append(f"| {day(r['day'])} | " + (f"{day(r['date'])} | {r['how']} | {r['hours']} | {str(r['again_min']) + ' min' if r['again_min'] else '—'} |" if r['date'] else 'none | | | |'))
    L += ['', '## RM World Travel, Saturday 7 to 9 PM', '', '| Saturday | Show of | How it matches | Hours | Played |', '|---|---|---|---|---|']
    for r in (r for r in rows if r['slot'] == 'maxa'):
        cut = f"on its own points: {', '.join(f'{sum(b - a for a, b in c) / 60:.1f}' for c in r['cuts'])} min cut" if r.get('own') else "on WEMP's clock"
        L.append(f"| {day(r['day'])} | " + (f"{day(r['date'])} | {r['how']} | {r['hours']} | {cut} |" if r['date'] else 'none found | | | |'))
    own = [r for r in rows if r['slot'] == 'maxa' and r.get('own')]
    if own:
        ms = lambda x: f'{int(x) // 60}:{int(x) % 60:02d}'  # noqa: E731
        L += ['', "On its own points (`tools/wemp_weekends.py`'s `maxa_points()`, `tools/wemp_points.py`'s `hour_points()`, from "
              "Matt's calls on 21 Dec 2024's two hours, `research/wemp/maxa_heard.json`): each hour from :06, its stretches due "
              "where they were, WEMP's breaks where its commercials are cut, and at the break cut out of the recording what the "
              "hour lacks, so its last stretch ends at :59. Cut, minutes and seconds into each hour, and the break cut out:", '']
        L += [f"- {day(r['day'])}: " + '; '.join(f"hour {n + 1} " + ', '.join(f'{ms(a)}–{ms(b)}' for a, b in c) + ''.join(f', break at {ms(j)}' for j in js)
                                                for n, (c, js) in enumerate(zip(r['cuts'], r['joins'], strict=True))) for r in own]
    L += ['', "## The Rush Limbaugh Show, Sunday 7 to 10 PM: Friday's three hours again", '', "| Week of | Friday's show of | Hours | Played |", '|---|---|---|---|']
    for r in (r for r in rows if r['slot'] == 'limbaugh'):
        L.append(f"| {r['week']} | " + (f"{day(r['date'])} | {r['hours']} | {'on his own points, ' + str(r['own']) + ' segments' if r.get('own') else 'on the clock'} |" if r['date'] else 'none | | |'))
    L += ['', '## Art Bell, Saturday 9 PM to 1 AM and Sunday 10 PM to 1 AM', '',
          "A Saturday's Coast to Coast AM whose breaks the clocks survey measures plays on Art Bell's own breaks "
          "(`tools/wemp_draft.py`'s `own_pieces()`); the others, on Coast to Coast AM's clock.", '',
          '| Day | Show | Night of | Title | How it matches | Hours | Breaks |', '|---|---|---|---|---|---|---|']
    for r in (r for r in rows if r['slot'] in ('bell saturday', 'bell sunday')):
        show = r.get('show', 'Coast to Coast AM')
        brk = ('his own, ' + str(r['own'])) if r.get('own') else ('the clock' if r['slot'] == 'bell saturday' else 'its own points')
        L.append(f"| {day(r['day'])} | " + (f"{show} | {day(r['date'])} | {r['title']} | {r['how']} | {r['hours']} | {brk} |" if r['date'] else 'none | | | | | |'))
    hms = lambda x: f'{int(x) // 3600}:{int(x) % 3600 // 60:02d}:{int(x) % 60:02d}'  # noqa: E731
    L += ['', "Midnight in the Desert plays on its own points: each hour of the show an hour of the slot, from :06 to :59, its "
          "hours turning and its segments ending where its bumper music starts (the clocks survey's measure), else at its "
          "thirds and its pauses:", '',
          '| Sunday | Night of | Its hours begin | Turns heard | Segments ending at its music |', '|---|---|---|---|---|']
    for r in (r for r in rows if r['slot'] == 'bell sunday' and r.get('date')):
        L.append(f"| {day(r['day'])} | {day(r['date'])} | {', '.join(hms(x) for x in r['seams'])} | "
                 f"{str(r['heard']) + ' of 2' if r['measured'] else 'not measured: its thirds'} | {str(r['at_music']) + ' of 8' if r['measured'] else '—'} |")
    L += ['', "Its third hour is the next week's Monday midnight to 1 AM:", '', '| Monday | Its third hour | Night of | From |', '|---|---|---|---|']
    for r in (r for r in rows if r['slot'] == 'bell after midnight'):
        L.append(f"| {day(r['week'])} | {r['title']}{' (the Sunday before the first week, drafted for this hour: ' + r['how'] + ')' if r.get('sunday') else ''} | "
                 f"{day(r['date'])} | {hms(r['from'])} |")
    L += ['', "## Heather Wade, Saturday and Sunday nights, 1 to 5 AM", '', '| Night | Episode | Show | How it matches | Hours | Again from the top |', '|---|---|---|---|---|---|']
    for r in (r for r in rows if r['slot'] == 'wade'):
        n = dt.date.fromisoformat(r['night'])
        again = (f"— (its own points: {r['own']} stretches, her {r['breaks']} breaks cut, {r['cut_min']} min)" if r.get('cuts') else
                 f"— (its own points: {r['own']} segments, her {len(r['joins'])} breaks as Matt heard them)" if r.get('joins') else
                 str(r['again_min']) + ' min' if r['again_min'] else '—')
        L.append(f"| {n:%a %d %b %Y} | " + (f"{r['title']} | {r['show']} | {r['how']} | {r['hours']} | {again} |" if r['date'] else 'none found | | | | |'))
    own = [r for r in rows if r['slot'] == 'wade' and r.get('cuts')]
    if own:
        hms = lambda x: f'{int(x) // 3600}:{int(x) % 3600 // 60:02d}:{int(x) % 60:02d}'  # noqa: E731
        L += ['', "Her nights on their own points (`tools/wemp_points.py`'s `pods_cuts()`, from Matt's calls in "
              "`research/wemp/wade_heard.json`: a break he heard as he called it, the others where the commercials he cut lie in "
              "them): each break's commercials cut, what's left due where it was, so WEMP's breaks "
              "fall where hers did. A night whose breaks weren't found keeps WEMP's top of the hour. The cuts, from and to, "
              "hours, minutes and seconds into the file:", '']
        L += [f"- {dt.date.fromisoformat(r['date']):%a %d %b %Y}: " + ', '.join(f'{hms(a)}–{hms(z)}' for a, z in r['cuts']) for r in own]
    joined = [r for r in rows if r['slot'] == 'wade' and r.get('joins')]
    if joined:
        hms = lambda x: f'{int(x) // 3600}:{int(x) % 3600 // 60:02d}:{int(x) % 60:02d}'  # noqa: E731
        L += ['', "Her recordings with her breaks cut out, on their own points (`tools/wemp_points.py`'s `joined()`, from where "
              "Matt heard each break, `research/wemp/wade_heard.json`): an hour of hers to an hour of the slot, from :06, her "
              "half-hour break between its two segments, the last ending at :59, WEMP's top of the hour where hers was. Her "
              "breaks, hours, minutes and seconds into the file, each hour turning at the second of a pair:", '']
        L += [f"- {dt.date.fromisoformat(r['date']):%a %d %b %Y}: " + ', '.join(f"{hms(j)}{' (the hour)' if k % 2 else ''}" for k, j in enumerate(r['joins']))
              for r in joined]
    L += ['', '## The replays, 5 to 9 AM', '', '| Week of | Saturday: Coast to Coast AM | Sunday: Heather Wade |', '|---|---|---|']
    for w in range(weeks):
        wk = (monday + dt.timedelta(days=7 * w)).isoformat()
        b = next((r for r in rows if r['slot'] == 'bell replay' and r['week'] == wk), {})
        h = next((r for r in rows if r['slot'] == 'wade replay' and r['week'] == wk), {})
        L.append(f"| {wk} | {(b['title'] + ', ' + b['date']) if b.get('date') else 'none'} | {(h['title'] + ', ' + h['date']) if h.get('date') else 'none'} |")
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('monday', help='the Monday of the first week, YYYY-MM-DD')
    ap.add_argument('--weeks', type=int, default=1)
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'), help="the fifth survey pass's weekends.json.gz is here")
    ap.add_argument('--drafts', default=os.path.join(ROOT, 'research', 'wemp'), help='weeknights.json and weekdays.json are here')
    ap.add_argument('--out', default=os.path.join(ROOT, 'research', 'wemp'))
    ap.add_argument('--aired', help="a catalog whose weeks before the first Monday count as aired (catalog/wemp.json's form)")
    a = ap.parse_args()
    monday = dt.date.fromisoformat(a.monday)
    if monday.weekday():
        sys.exit(f'{a.monday} is not a Monday')
    history, sunday = WP.aired(a.aired, monday, MITD[0])
    with gzip.open(os.path.join(a.data, 'weekends.json.gz'), 'rt', encoding='utf-8') as f:
        survey = json.load(f)
    more = {}
    for name in ('artbell', 'laporte'):
        path = os.path.join(a.data, name + '.json.gz')
        if os.path.exists(path):
            with gzip.open(path, 'rt', encoding='utf-8') as f:
                more[name] = json.load(f)['best']
    drafts = {}
    for name in ('weeknights', 'weekdays'):
        with open(os.path.join(a.drafts, name + '.json'), encoding='utf-8') as f:
            drafts[name] = json.load(f)
    clocks = None
    path = os.path.join(a.data, f'clocks_{MITD[0]}.json.gz')
    if os.path.exists(path):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            clocks = json.load(f)
    heard = os.path.join(ROOT, 'research', 'wemp', 'wade_heard.json')
    wade_cuts = WP.pods_load(a.data, 'wade', heard)
    wade_joins = {k: j for k, calls in WP.heard_calls(heard).items() if (j := WP.called_breaks(calls))}
    maxa_pts = maxa_points(a.data, os.path.join(ROOT, 'research', 'wemp', 'maxa_heard.json'))
    cat, rows, said = draft(monday, a.weeks, survey, drafts['weeknights'], drafts['weekdays'], more.get('artbell'), more.get('laporte'), clocks,
                            wade_cuts, wade_joins, maxa_pts, own_c2c=WN.own_breaks(a.data), history=history, sunday=sunday)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'weekends.json'), 'w', encoding='utf-8') as f:
        json.dump(cat, f, ensure_ascii=False, indent=1)
    md = markdown(cat, rows, said, monday, a.weeks)
    with open(os.path.join(a.out, 'weekends.md'), 'w', encoding='utf-8') as f:
        f.write(md + '\n')
    print(md)


if __name__ == '__main__':
    main()
