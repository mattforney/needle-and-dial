#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Builds the pages the owner reviews before a station's voice, takes or jingles go on the air (audit M1, 3 Dec 2026).

Each page is one HTML file with its data inline and its MP3s beside it, in OUT_DIR, which can be published as an
artifact or opened from a local server. Nothing it writes belongs in the repository. See tools/review/README.md.

  python3 tools/review/build.py audition RENDER_DIR OUT_DIR --station numbers     a voice audition (voices.yml)
  python3 tools/review/build.py takes RECORDING_DIR OUT_DIR --station numbers     takes to approve (voice-package.yml)
  python3 tools/review/build.py promos RECORDING_DIR OUT_DIR --preset blocks       every station's promo takes (voice-package.yml)
  python3 tools/review/build.py promos RECORDING_DIR OUT_DIR --preset standby      every station's please-stand-by take (voice-package.yml)
  python3 tools/review/build.py intros RECORDING_DIR OUT_DIR --preset kotw         another town's shows, as they're introduced (voice-package.yml)
  python3 tools/review/build.py beds RUN_DIR OUT_DIR --preset jukebox             jingle beds (beds.yml)
  python3 tools/review/build.py jingles OUT_DIR --preset jukebox                  jingle takes, from audio/jingles
  python3 tools/review/build.py sounders RUN_DIR OUT_DIR --preset 840             newscasts' opens over their sounders (beds.yml)
  python3 tools/review/build.py news STORE_DIR OUT_DIR --preset week --days 2027-01-11..2027-01-17
                                                                                  a week's news, its copy and as it airs (news.yml)
  python3 tools/review/build.py weather SHELF_DIR OUT_DIR --preset batch --days 2027-01-11..2027-01-17
                                                                                  the stations' weather, day by day (weather.yml)

--station and --preset name the wording in tools/review/presets.json; a new station's page takes its wording from a
file of the same shape instead (--copy FILE.json).
"""
import argparse
import datetime
import functools
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PRESETS = json.loads((HERE / 'presets.json').read_text(encoding='utf-8'))

# Kokoro's grades as its VOICES.md gives them (read 28 Nov 2026). The render parses them from the same file; its
# af_heart row is laid out unlike the others and came back blank, so this list fills gaps and checks the rest.
GRADES = dict(x.split(':') for x in '''af_heart:A af_alloy:C af_aoede:C+ af_bella:A- af_jessica:D af_kore:C+ af_nicole:B-
af_nova:C af_river:D af_sarah:C+ af_sky:C- am_adam:F+ am_echo:D am_eric:D am_fenrir:C+ am_liam:D am_michael:C+ am_onyx:D
am_puck:C+ am_santa:D- bf_alice:D bf_emma:B- bf_isabella:C bf_lily:D bm_daniel:D bm_fable:C bm_george:C bm_lewis:D+'''.split())


def inline(x):
    """Data for a page's script: JSON with every '<' escaped, so no text in it can end the script early, or keep its
    end from ending it (audit S5, as tools/build.py writes the radio's page)."""
    return json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def js_quoted(v):
    """Words for inside a single-quoted string in a page's script: backslashes, quotes and line ends escaped, and '<', so
    no words can end the string or the script ("840's announcers" ended the picks' string, 11 Dec 2026)."""
    return (v.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n').replace('\r', '\\r')
            .replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029'))


def fill(template, words):
    """The template with each __NAME__ replaced by words[name], every placeholder filled but the data's (__DATA__): as
    written in the page's HTML, escaped inside a quoted string of its script ('__KEY__', '__PICKS__...')."""
    page = (HERE / 'templates' / template).read_text(encoding='utf-8')
    for k, v in words.items():
        page = page.replace(f"'__{k.upper()}__", "'" + js_quoted(v)).replace(f'__{k.upper()}__', v)
    left = sorted(set(re.findall(r'__[A-Z_]+__', page)) - {'__DATA__'})
    if left:
        sys.exit(f'{template}: no wording for {", ".join(left)}')
    return page


def wording(kind, name, copy):
    if copy:
        return json.loads(pathlib.Path(copy).read_text(encoding='utf-8'))
    if not name:
        sys.exit(f'{kind}: name the wording ({", ".join(k for k in PRESETS[kind])}), or give a new one with --copy FILE.json')
    if name not in PRESETS[kind]:
        sys.exit(f'no {kind} wording for {name!r} in tools/review/presets.json ({", ".join(PRESETS[kind])}): give a new one with --copy FILE.json')
    return dict(PRESETS[kind][name])


def fresh(out):
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    return out


def on_air():
    """What each voice is on already, as tools/voices/scripts.txt has it cast: {'bm_daniel': ['Rocket 900'], ...}."""
    names = {s['key']: s['name'] if s['name'] == str(s['f']) else f"{s['name']} {s['f']}" for s in json.loads((ROOT / 'src/stations.json').read_text(encoding='utf-8'))['stations']}
    out = {}
    for news, key, voice in re.findall(r'^== (news )?(\w+) (\w+)', (ROOT / 'tools/voices/scripts.txt').read_text(encoding='utf-8'), re.M):
        out.setdefault(voice, []).append('840’s news' if news else names.get(key, key))
    return out


def audition(a):
    """Every voice reading the station's draft lines, from a render of voices.yml (the voice-audition branch). Each says what it's
    on already: the owner asked for that, to choose by (1 Jan 2027)."""
    src, w, taken = pathlib.Path(a.src), wording('audition', a.station, a.copy), on_air()
    m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    for v in m['voices']:
        v['on'] = taken.get(v['id'], [])
        g = GRADES.get(v['id'], '')
        if v.get('grade') and g and v['grade'] != g:
            print(f"grade differs for {v['id']}: render {v['grade']}, Kokoro's list {g}")
        v['grade'] = v.get('grade') or g
        v.pop('traits', None)
    out = fresh(a.out)
    for v in m['voices']:
        shutil.copy2(src / v['file'], out / v['file'])
    page = fill(w.pop('template', 'audition.html'), w)
    assert page.count('/*MANIFEST*/null') == 1
    (out / 'index.html').write_text(page.replace('/*MANIFEST*/null', inline(m)), encoding='utf-8')
    size = sum(f.stat().st_size for f in out.iterdir())
    print(f"{len(m['voices'])} voices, {len(m['lines'])} lines, {size / 1e6:.1f} MB in {out}")


def takes(a):
    """One station's takes to approve, from a recording of voice-package.yml (the voice-package branch)."""
    src, w = pathlib.Path(a.src), wording('takes', a.station, a.copy)
    m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    m['stations'] = [s for s in m['stations'] if s['key'] == a.station] or (m['stations'] if len(m['stations']) == 1 else [])
    if not m['stations']:
        sys.exit(f'no station {a.station!r} in {src}/manifest.json')
    s, out, template = m['stations'][0], fresh(a.out), w.pop('template', 'takes.html')
    if template == 'takes-mission.html':  # Mission Control's page reads the recording's manifest, its MP3s in its folder
        for c in s['clips']:
            (out / c['file']).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / c['file'], out / c['file'])
        page = fill(template, w)
        (out / 'index.html').write_text(page.replace('/*MANIFEST*/null', inline(m)), encoding='utf-8')
    else:
        for c in s['clips']:
            shutil.copy2(src / c['file'], out / os.path.basename(c['file']))
        data = {'voice': s['voice'], 'clips': [{'id': c['id'], 'kind': c['kind'], 'year': c.get('year'), 'text': c['text'],
                                                'file': os.path.basename(c['file']), 'end': c['seconds']} for c in s['clips']]}
        page = fill(template, w)
        assert page.count('/*TAKES*/null') == 1
        (out / 'index.html').write_text(page.replace('/*TAKES*/null', inline(data)), encoding='utf-8')
    print(len(s['clips']), 'takes in', out)


def beds(a):
    """Records under each station's first legal ID, from a run of tools/jingles/beds.py render (the bed-audition branch)."""
    run, w = pathlib.Path(a.src), wording('beds', a.preset, a.copy)
    man = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
    out, order, st = fresh(a.out), w.pop('stations'), []
    for s in man['stations']:
        if s['key'] not in order:
            continue
        bs = []
        for b in s['beds']:
            ways = []
            for x in b['ways']:
                for k in ('file', 'bed'):
                    dst = out / x[k]
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(run / x[k], dst)
                ways.append({'kind': x['kind'], 'len': x['seconds'], 'file': x['file'], 'bed': x['bed']})
            bs.append({'id': b['id'], 'title': b['title'], 'by': b['creator'] + (f", {b['year']}" if b.get('year') else ''), 'label': b['label'],
                       'rights': b['rights'], 'url': b.get('page') or 'https://archive.org/details/' + b['identifier'], 'ways': ways})
        st.append({'key': s['key'], 'call': s['call'], 'name': s['name'], 'voice': s['voice'], 'legal': s['legal']['text'], 'beds': bs})
    st.sort(key=lambda x: order.index(x['key']))
    page = fill('beds.html', w)
    (out / 'index.html').write_text(page.replace('__DATA__', inline(st)), encoding='utf-8')
    print('wrote', sum(len(s['beds']) for s in st), 'beds for', len(st), 'stations in', out)


def jingles(a):
    """Each station's jingle takes over its bed, from audio/jingles, take 1 to compare."""
    w = wording('jingles', a.preset, a.copy)
    keys = w.pop('stations')
    man = json.loads((ROOT / 'audio/jingles/manifest.json').read_text(encoding='utf-8'))
    ann = {s['key']: s for s in json.loads((ROOT / 'audio/announcements/manifest.json').read_text(encoding='utf-8'))['stations']}
    table = {s['key']: s for s in json.loads((ROOT / 'src/stations.json').read_text(encoding='utf-8'))['stations']}
    music = lambda k: k in table and table[k].get('type') == 'music'
    out, st = fresh(a.out), []
    for s in sorted((x for x in man['stations'] if x['key'] in keys), key=lambda x: keys.index(x['key'])):
        an, b, ts = ann[s['key']], s['bed'], []
        for c in s['clips']:
            dst = out / c['file']
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'audio/jingles' / c['file'], dst)
            ts.append({'id': c['id'], 'n': int(c['id'].split('-')[1]), 'text': c['text'], 'file': c['file'], 'len': c['seconds'], 'voice': c['voice'], 'kept': c['approved']})
        st.append({'key': s['key'], 'call': s['call'], 'name': s['name'], 'dial': an['f'], 'voice': an['voice'], 'music': music(s['key']),
                   'voice_only': [v['legal'] for v in s.get('voice_only', [])],
                   'bed': {'title': b['title'], 'by': b['creator'], 'year': b.get('year'), 'rights': b['rights'], 'url': b.get('page') or 'https://archive.org/details/' + b['identifier']},
                   'takes': ts})
    page = fill('jingles.html', w)
    assert page.count('__DATA__') == 1
    (out / 'index.html').write_text(page.replace('__DATA__', inline(st)), encoding='utf-8')
    print('wrote', out / 'index.html', sum(len(s['takes']) for s in st), 'takes')


def sounders(a):
    """Each newscast's opens over its sounder, from a run of tools/jingles/beds.py sounders (beds.yml, the bed-audition
    branch): a rack a newscast, each open labelled with the time it gives."""
    sys.path.insert(0, str(ROOT / 'tools' / 'voices'))
    from package import NEWS  # noqa: PLC0415 (the newscasts' names and anchors)
    w = wording('sounders', a.preset, a.copy)
    keys = w.pop('newscasts')
    run = pathlib.Path(a.src) / 'sounders'
    man = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
    ann = {s['key']: s for s in json.loads((ROOT / 'audio/announcements/manifest.json').read_text(encoding='utf-8'))['stations']}
    out, st = fresh(a.out), []
    for s in sorted((x for x in man['stations'] if x['key'] in keys), key=lambda x: keys.index(x['key'])):
        b, ts = s['bed'], []
        for c in s['clips']:
            dst = out / c['file']
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(run / c['file'], dst)
            at = c['id'].split('-')[1] if '-' in c['id'] else ''
            ts.append({'id': c['id'], 'label': at_label(at) or 'Open', 'at': int(at) % 1200 if at else -1, 'text': c['text'], 'file': c['file'], 'len': c['seconds'], 'voice': c['voice'], 'kept': c['approved']})
        ts.sort(key=lambda t: t['at'])  # twelve o'clock first, as the newscasts' script has them
        st.append({'key': s['key'], 'call': s['call'], 'name': NEWS[s['key']]['name'], 'anchor': NEWS[s['key']]['anchor'], 'voice': ann[s['key']]['voice'],
                   'bed': {'title': b['title'], 'by': b['creator'], 'year': b.get('year'), 'rights': b['rights'], 'way': {'ending': 'its ending', 'opening': 'its opening'}.get(b['way'], b['way']),
                           'url': b.get('page') or 'https://archive.org/details/' + b['identifier']},
                   'takes': ts})
    page = fill('sounders.html', w)
    assert page.count('__DATA__') == 1
    (out / 'index.html').write_text(page.replace('__DATA__', inline(st)), encoding='utf-8')
    print('wrote', out / 'index.html', sum(len(s['takes']) for s in st), 'takes')


HOUR = 7  # the hour whose takes a review plays the news between: WEMP News gives the time (7:02, 7:31)
PIECE_NAMES = {'top': 'Top of the hour', 'bottom': 'The half hour', 'wx': 'The weather', 'day': "The day's newscast"}
# The breaks a news page shows, in the order they air: what each is headed, and its pieces
BREAKS = [('At the top of the hour, after the legal ID', ('nnd-top', 'wempnews-top', 'wempnews-wx')),
          ('At the half hour, the weather after it again', ('nnd-bottom', 'wempnews-bottom')),
          ("KOTW's own, while the sun is up", ('kotwnews-day', 'kotwnews-wx'))]


@functools.lru_cache(maxsize=None)
def pcm(f):
    """A recording as float samples at the takes' rate, mono."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 'f32le', '-ac', '1', '-ar', '24000', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def mixed(parts, path):
    """Recordings as one MP3, each from its second: [(at, file), ...]."""
    import numpy as np
    parts = [(int(t * 24000), pcm(f)) for t, f in parts]
    mix = np.zeros(max(i + len(x) for i, x in parts), dtype=np.float32)
    for i, x in parts:
        mix[i:i + len(x)] += x
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '96k', str(path)],
                   input=np.clip(mix, -1, 1).tobytes(), check=True)


def news(a):
    """A week's news as the owner reads and hears it before it airs (docs/news.md): each day's pieces, the copy and its sources,
    and each piece between its open and close as the page joins them (src/page/06-sounds.js newsPick), at HOUR's takes,
    from the news-audio branch (tools/news/store.py get STORE_DIR). A page shows every newscast's pieces, or the ones its
    wording names ("newscasts"), each day with what it says of when they air ("airs")."""
    sys.path.insert(0, str(ROOT / 'tools' / 'news'))
    sys.path.insert(0, str(ROOT / 'tools' / 'voices'))
    import newscopy  # noqa: PLC0415
    from package import NEWS as SERVICES  # noqa: PLC0415
    days = newscopy.days_of(a.days)
    d0, d1 = (datetime.date.fromisoformat(x) for x in (days[0], days[-1]))
    span = f'{d0.day} {d0:%B}' if d0 == d1 else f'{d0.day} to {d1.day} {d1:%B}' if d0.month == d1.month else f'{d0.day} {d0:%B} to {d1.day} {d1:%B}'
    w = {k: v.replace('{days}', span).replace('{first}', days[0]) if isinstance(v, str) else v for k, v in wording('news', a.preset, a.copy).items()}
    only, airs = w.pop('newscasts', None), w.pop('airs', '')
    src, out = pathlib.Path(a.src), fresh(a.out)
    rec = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))['days']
    ann = {s['key']: s for s in json.loads((ROOT / 'audio/announcements/manifest.json').read_text(encoding='utf-8'))['stations']}
    snd = {}
    sp = ROOT / 'audio/sounders/manifest.json'
    for st in json.loads(sp.read_text(encoding='utf-8'))['stations'] if sp.exists() else []:
        snd.update({(st['key'], c['id']): c for c in st['clips']})  # one still waiting to be approved too, to be heard with its news
    slots, join = newscopy.engine_numbers()
    take = lambda who, i: next(c for c in ann[who]['clips'] if c['id'] == i)  # noqa: E731
    ids = {'top': ('open-702', 'close-704'), 'bottom': ('open-731', 'close-732'), 'wx': ('wxopen', 'wxclose-706')}
    order = [k for _, keys in BREAKS for k in keys if not only or newscopy.PIECES[k][0] in only]
    out_days = []
    for day in days:
        r = rec.get(day)
        if not r:
            sys.exit(f'{day}: not on the news-audio branch: record it first (news.yml)')
        copy, bad = newscopy.read(day)
        lost = [k for k in order if k in copy['p'] and k not in r['pieces']]
        if lost:
            sys.exit(f"{day}: {', '.join(lost)} not on the news-audio branch: record the day first (news.yml)")
        pieces = []
        for key in (k for k in order if k in r['pieces']):
            p, (who, part) = r['pieces'][key], newscopy.PIECES[key]
            o, c = ids[part] if who == 'wempnews' else ('wxopen', 'wxclose') if part == 'wx' else ('open', 'close')
            pre, post = take(who, o), take(who, c)
            pre_file = ROOT / 'audio/sounders' / snd[(who, o)]['file'] if (who, o) in snd else ROOT / 'audio/announcements' / pre['file']
            pre_end = snd[(who, o)]['seconds'] if (who, o) in snd else pre['voice'][1]
            at_body = pre_end + join
            at_post = at_body + p['voice'][1] + join - post['voice'][0]
            rel = f"{day}/{p['file'][len(day) + 1:]}"  # named by its recording, so one recorded again is a new file to the browser
            mixed([(0, pre_file), (at_body, src / p['file']), (at_post, ROOT / 'audio/announcements' / post['file'])], out / rel)
            stale = p['copy'] != copy['p'][key]['hash']
            pieces.append({'key': key, 'name': SERVICES[who]['name'], 'when': PIECE_NAMES[part], 'anchor': SERVICES[who]['anchor'], 'voice': p.get('voice_name', ''),
                           'open': pre['text'], 'close': post['text'], 'sounder': (who, o) in snd, 'text': p['text'].split('\n'),
                           'sources': copy['p'].get(key, p)['sources'], 'file': rel, 'rec': p['file'], 'opens': round(pre_end, 2), 'stories': round(p['voice'][1] - p['voice'][0], 1), 'took': p['took'], 'slot': slots[part],
                           'speed': p.get('speed', 1.0), 'over': p.get('over', 0), 'stale': stale, 'len': round(at_post + post['voice'][1], 1)})
        d, s = datetime.date.fromisoformat(day), datetime.date.fromisoformat(r['src'])
        out_days.append({'day': day, 'airs': f"{d.strftime('%A')} {d.day} {d.strftime('%B %Y')}", 'src': f"{s.strftime('%A')} {s.day} {s.strftime('%B %Y')}",
                         'problems': bad, 'pieces': pieces})
    page = fill('news.html', w)
    assert page.count('__DATA__') == 1
    breaks = [{'title': title, 'keys': [k for k in keys if k in order]} for title, keys in BREAKS]
    (out / 'index.html').write_text(page.replace('__DATA__', inline({'airs': airs, 'breaks': breaks, 'days': out_days})), encoding='utf-8')
    print('wrote', out / 'index.html', sum(len(d['pieces']) for d in out_days), 'pieces for', len(out_days), 'days')


def recorded(f):
    """What NOAA recorded on a day (weather/facts.json), in a line to read a report beside."""
    amount = lambda v, what: [] if not v else [f'a trace of {what}' if v == 'T' else f'{v:g} in. of {what}']  # noqa: E731
    sky = lambda x: next(w for w, most in (('clear', 1), ('partly cloudy', 4), ('mostly cloudy', 7), ('overcast', 8)) if int(x.split('/')[0]) <= most)  # noqa: E731
    out = [f"high {f['hi']}, low {f['lo']}" + (f", {f['night']} that night" if f['night'] != '?' else '')]
    out += [', '.join(wet)] if (wet := amount(f['rain'], 'rain or melted snow' if f['snow'] else 'rain') + amount(f['snow'], 'snow')) else ['dry']
    for part, h in list(zip(('overnight', 'morning', 'afternoon', 'evening'), f.get('hours', []), strict=False))[1:3]:  # the daytime
        way, mean, most = h[1].split()
        out.append(f'{part} {sky(h[0])}, ' + ('calm' if way == 'calm' else f'wind {way} {mean}' + (f' to {most}' if most != mean else '') + ' mph') + (f', {h[2]}' if h[2] else ''))
    return "NOAA's record: " + '; '.join(out) + '.'


def weather(a):
    """The stations' weather as the owner reads and hears it before it airs (docs/weather.md): the days asked for, each
    station's report as its announcer reads it, the date it's about and what NOAA recorded then, from the weather-audio
    branch (tools/weather/shelf.py get SHELF_DIR). In the site's own look, a ticket a report in its station's inks. A day's
    recordings go in one file, end to end, each report with its first byte and its length: an artifact holds 512 files at
    most, which is six weeks of twelve stations."""
    sys.path.insert(0, str(ROOT / 'tools' / 'weather'))
    import reports  # noqa: PLC0415
    days = reports.days_of(a.days)
    w = {k: v.replace('{first}', days[0]) for k, v in wording('weather', a.preset, a.copy).items()}
    src, out = pathlib.Path(a.src), fresh(a.out)
    facts = json.loads((ROOT / 'weather' / 'facts.json').read_text(encoding='utf-8'))['d']
    long_date = lambda d: f'{d.day} {d:%B %Y}'  # noqa: E731
    table = {s['key']: s for s in json.loads((ROOT / 'src/stations.json').read_text(encoding='utf-8'))['stations']}
    keys = [k for k in table if k in reports.stations()]
    copies, rec = {k: reports.read(k)[0] for k in keys}, {k: json.loads((src / f'{k}.json').read_text(encoding='utf-8'))['days'] for k in keys}
    out_days = []
    for day in days:
        lost = [k for k in keys if day in copies[k]['days'] and day not in rec[k]]
        if lost:
            sys.exit(f"{day}: {', '.join(lost)} not on the weather-audio branch: record them first (weather.yml)")
        rows, sound = [], b''
        for k in (k for k in keys if day in copies[k]['days']):
            r, c, d = rec[k][day], copies[k], datetime.date.fromisoformat(copies[k]['days'][day]['as'])
            body = (src / r['file']).read_bytes()
            rows.append({'key': k, 'place': c['city'], 'date': long_date(d), 'text': r['text'], 'source': recorded(facts[c['record']][d.isoformat()]),
                         'at': [len(sound), len(body)], 'rec': r['file'], 'len': round(r['voice'][1], 1), 'stale': r['copy'] != reports.hash_of(c, day)})
            sound += body
        if not rows:
            sys.exit(f'{day}: no station has a report for it')
        d, name = datetime.date.fromisoformat(day), f'wx/{day}-{hashlib.sha256(sound).hexdigest()[:8]}.mp3'
        (out / 'wx').mkdir(exist_ok=True)
        (out / name).write_bytes(sound)
        out_days.append({'day': day, 'airs': f'{d:%A} {long_date(d)}', 'file': name, 'reports': rows})
    (out / 'stamps').mkdir()
    for k in keys:
        shutil.copy2(ROOT / 'posters' / f'{k}-stamp.webp', out / 'stamps' / f'{k}.webp')
    stations = [{'key': k, 'call': table[k]['call'], 'name': table[k]['name'], 'inks': table[k]['inks'], 'stamp': f'stamps/{k}.webp'} for k in keys]
    page = fill('weather.html', w)
    assert page.count('__DATA__') == 1
    (out / 'index.html').write_text(page.replace('__DATA__', inline({'stations': stations, 'days': out_days})), encoding='utf-8')
    files = [f for f in out.rglob('*') if f.is_file()]
    print('wrote', out / 'index.html', sum(len(d['reports']) for d in out_days), 'reports for', len(out_days), f'days: {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB')


def alerts(a):
    """The emergency alerts as the owner hears them before they air (docs/alerts.md): each recording in audio/alerts/ of the
    wording's stations, in the order they first air, with its words part by part, lit as they're heard, and the bulletin a
    warning is from."""
    sys.path.insert(0, str(ROOT / 'tools'))
    import alerts as al  # noqa: PLC0415
    w, (found, bad), have, who = wording('alerts', a.preset, a.copy), al.every(), al.manifest(), al.voices()
    mine = w.pop('stations')
    found = [f for f in found if f[0] in mine]
    lost = [x['id'] for k, x, say in found if not al.recorded(k, x, say, who[k]['voice'], have)]
    if bad or lost:
        sys.exit('\n'.join(bad) or f"{', '.join(lost)}: not recorded as the copy stands (.github/workflows/alerts.yml)")
    out = fresh(a.out)
    table = {s['key']: s for s in json.loads((ROOT / 'src/stations.json').read_text(encoding='utf-8'))['stations']}
    day, hour, rows = (lambda t: f'{t:%B} {t.day}'), (lambda t: f'{t:%I:%M %p} Central'.lstrip('0')), []
    for t, k, x in sorted(((al.first(k, x), k, x) for k, x, _ in found if al.first(k, x)), key=lambda f: f[0]):
        e, t, left = have[x['id']], t.astimezone(al.CENTRAL), sorted(x['airs'])[1:]
        when = f'{t:%A}, {day(t)}, {t.year}, {hour(t)}'
        if x['weekly']:
            when += ', then once a week, at an hour nobody can foretell'
        elif left:
            when += f", then {len(left)} time{'s' if left[1:] else ''} more that year, the next on {day(left[0])} at {hour(left[0])}"
        name = f"{x['id']}-{e['sha256'][:8]}.mp3"
        shutil.copy2(pathlib.Path(al.AUDIO) / e['file'], out / name)
        rows.append({'id': x['id'], 'key': k, 'title': x['title'], 'airs': f'Airs {when}.', 'link': x['link'], 'file': name, 'rec': e['sha256'][:8], 'len': e['end'],
                     'parts': [{'kind': kind, 'text': {'bells': f'{what} of them', 'carrier': f'Off, on and off again, {what} seconds each'}.get(kind, what), 'at': at[1:]} for (kind, what), at in zip(x['parts'], e['parts'], strict=True)]})
    stations = {}
    for k in {r['key'] for r in rows}:
        shutil.copy2(ROOT / 'posters' / f'{k}-stamp.webp', out / f'{k}.webp')
        stations[k] = {'call': table[k]['call'], 'name': table[k]['name'], 'inks': table[k]['inks'], 'stamp': f'{k}.webp'}
    page = fill('alerts.html', w)
    assert page.count('__DATA__') == 1
    (out / 'index.html').write_text(page.replace('__DATA__', inline({'stations': stations, 'alerts': rows})), encoding='utf-8')
    print('wrote', out / 'index.html', len(rows), 'alerts')


def english(*clips):
    """The English of a line in another language, which scripts.txt has beside it; nothing for one in English."""
    return {'en': ' '.join(c['en'] for c in clips)} if all(c.get('en') for c in clips) else {}


def read_by(*stations):
    """The models that read a recording's lines, by name: "Kokoro", or the Dutch station's."""
    return ' and '.join(sorted({'Kitten TTS 2 Mini' if s['voice'].startswith('d') else 'Kokoro' for s in stations}))


def heard_once(pairs):
    """Introductions, (town, year) pairs that some show has, in which every town and every year is heard: a year of its own
    for each town, then a town for each year left over, the ones heard least."""
    by_town = {t: sorted(y for u, y in pairs if u == t) for t in sorted({t for t, _ in pairs}, key=lambda t: sum(u == t for u, _ in pairs))}
    of = {}  # the town each year is heard with

    def seat(town, tried):
        for y in by_town[town]:
            if y not in tried:
                tried.add(y)
                if y not in of or seat(of[y], tried):
                    of[y] = town
                    return True
        return False
    alone = [(t, by_town[t][0]) for t in by_town if not seat(t, set())]  # more towns than years to go round
    rest, times = [], {t: 1 for t in by_town}
    for y in sorted({y for _, y in pairs} - set(of)):
        t = min((t for t, z in pairs if z == y), key=lambda t: (times[t], t))
        times[t] += 1
        rest.append((t, y))
    return [(t, y) for y, t in of.items()] + alone, rest


def intros(a):
    """A station's introductions to shows from other towns, or to other stations' tapes, joined as the page joins them
    (src/engine/02-breaks.js introTake), from a recording of voice-package.yml (the voice-package branch): every town's
    line, every year's and every line said after them at least once, each with one that some show of the station's has: KOTW's
    by tools/kotw_shows.py, a pirate station's by the weeks in its catalog. Where the wording has a heading for them
    ("line"), the station's other lines come first. Where it says "new", for a station that's on the air already, only
    what isn't in use yet is there to hear: a new town, or a new year."""
    sys.path.insert(0, str(ROOT / 'tools'))
    import kotw_shows as shows  # noqa: PLC0415
    import ndlib  # noqa: PLC0415
    src, w = pathlib.Path(a.src), wording('intros', a.preset, a.copy)
    s = next(x for x in json.loads((src / 'manifest.json').read_text(encoding='utf-8'))['stations'] if x['key'] == a.preset)
    takes = {(c['kind'], c['name']): c for c in s['clips'] if c['kind'] in ('from', 'aired', 'after')}
    engine = ndlib.engine_source()
    near, apart = (float(re.search(rf'\b{n} = ([\d.]+)', engine)[1]) for n in ('INTRO_JOIN', 'PROMO_JOIN'))
    pairs, asks, surveys, new = set(), {}, {}, None
    if a.preset != 'kotw':
        cat = json.loads((ROOT / 'catalog' / f'{a.preset}.json').read_text(encoding='utf-8'))
        pairs = {(cat['sh'][p['sh']]['fr'], (p.get('dt') or 'archive')[:4 if p.get('dt') else None]) for week in cat['weeks'].values() for p in week if 'fr' in cat['sh'][p['sh']]}
    for key in shows.SHOWS if a.preset == 'kotw' else ():
        town, after = shows.town(key) or (None, None)
        for e in shows.episodes(key, surveys) if town else ():
            pairs.add((town, e['dt'][:4] if e['dt'] else 'archive'))
            if after:
                asks[after] = (town, e['dt'][:4])
    if w.pop('new', False):
        new = {k for k, c in takes.items() if c.get('take') != 'approved'}
        pairs = {(t, y) for t, y in pairs if {('from', t), ('aired', y)} & new}
    towns, years = heard_once(pairs)
    if new:
        years = [(t, y) for t, y in years if ('aired', y) in new]
    out = fresh(a.out)

    def take(town, year, after=None):
        parts, at = [], 0.0
        for kind, name, gap in (('from', town, 0), ('aired', year, near), ('after', after, apart)):
            if name:
                c = takes[kind, name]
                start = max(0, at + gap - c['voice'][0]) if parts else 0
                parts.append((start, c))
                at = start + c['voice'][1]
        rel = f"{a.preset}/{'-'.join(filter(None, (town, year, after)))}.mp3"
        mixed([(t, src / c['file']) for t, c in parts], out / rel)
        return {'id': '+'.join(c['id'] for _, c in parts), 'zone': f"{town.upper()} + {year}", 'text': ' '.join(c['text'] for _, c in parts), **english(*(c for _, c in parts)), 'file': rel, 'end': round(at, 2)}
    order = [c['name'] for c in s['clips'] if c['kind'] == 'from']
    groups = [('town', sorted(towns, key=lambda x: order.index(x[0]))), ('year', years), ('ask', [(*asks[k], k) for k in sorted(asks)])]
    with ThreadPoolExecutor(os.cpu_count()) as pool:  # a pirate station has over a hundred, each of them two runs of ffmpeg or three
        gs = [{'key': k, 'label': w.pop(k), 'note': '', 'takes': list(pool.map(lambda x: take(*x), xs))} for k, xs in groups if xs]
    if 'line' in w:
        own = [c for c in s['clips'] if c['kind'] not in ('from', 'aired', 'after')]
        for c in own:
            (out / a.preset).mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / c['file'], out / a.preset)
        gs.insert(0, {'key': 'line', 'label': w.pop('line'), 'note': '', 'takes': [{'id': c['id'], 'zone': c['id'], 'text': c['text'], **english(c), 'file': f"{a.preset}/{os.path.basename(c['file'])}", 'end': c['seconds']} for c in own]})
    page = fill('takes-promos.html', {**w, 'model': read_by(s)})
    assert page.count('/*TAKES*/null') == 1
    (out / 'index.html').write_text(page.replace('/*TAKES*/null', inline({'stations': [{'key': s['key'], 'call': s['call'], 'name': s['name'], 'voice': s['voice'], 'groups': gs}]})), encoding='utf-8')
    print(sum(len(g['takes']) for g in gs), 'introductions in', out)


ZONES = {'et': 'Eastern', 'ct': 'Central', 'mt': 'Mountain', 'pt': 'Pacific'}
NEWS = {'open': "The newscast's open", 'close': "The newscast's close", 'wxopen': "The weather's open", 'wxclose': "The weather's close"}


def at_label(at):
    """A newscast line's time, "702", as the page shows it: "7:02"."""
    return f'{int(at[:-2])}:{at[-2:]}' if at else ''
PROMOS = {'season': 'The season', 'serials': 'Christmas serials', 'science': 'Hour of science', 'carol': 'A Christmas Carol',
          'apollo': 'Apollo Eight', 'nye': "New Year's Eve", 'newyear': "New Year's Day", 'opener': 'Opener',
          'shows': 'The shows', 'more': 'More of the shows', 'tonight': 'Tonight', 'dollar': 'Johnny Dollar',
          'cadets': 'Young space cadets', 'buckaroos': 'Young buckaroos', 'quarters': 'Daily quarter hours',
          'chapters': 'Detective serials', 'ranger': 'The Lone Ranger', 'holmes': 'Sherlock Holmes', 'shadow': 'The Shadow',
          'chandu': 'Chandu the Magician', 'superman': 'Superman', 'kinds': 'Every kind of story', 'children': "Children's stories",
          'scifi': 'Science fiction', 'ghosts': 'Ghost stories', 'mysteries': 'Mysteries', 'writer': 'Writer of the week',
          'sacred': 'Sacred hour', 'saturday': 'Saturday marathon', 'sunday': 'Sunday marathon', 'name': 'Names',
          'trouble': 'Please stand by', 'legal': 'Legal IDs', 'sweeper': 'Sweepers', 'signon': 'Sign-on', 'signoff': 'Sign-off'}
OPENED = ('shows', 'kinds', 'children', 'scifi', 'ghosts', 'sacred')  # the lines an opener goes before
JOIN = 0.35  # seconds between two recordings played as one line, as the page joins them
PROMO_SEARCH = ("A listening page for a radio site's recorded promo announcements, station by station. "
                "Each line plays in up to four time-zone versions, "
                "with buttons to approve a take or mark it for a redo with a note, and a summary to copy. A review sheet for voice-over takes.")  # what the page is, for the artifacts' search


def promos(a):
    """Every station's promo takes, openers and names, from a recording of voice-package.yml (the voice-package branch):
    a timed line's four zones together, and how long a line runs with what the page joins to it (an opener before,
    a name after), against the 12-second break."""
    src, w = pathlib.Path(a.src), wording('promos', a.preset, a.copy)
    kinds = w.pop('kinds', ['promo', 'opener', 'name'])  # a batch of another kind of line, every station's (the stand-by: trouble)
    m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    out, st = fresh(a.out), []
    for s in m['stations']:
        cl = [c for c in s['clips'] if c['kind'] in kinds]
        if not cl:
            continue
        groups = {}
        for c in cl:
            dst = out / c['file']
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / c['file'], dst)
            g = c.get('promo') or c['kind']
            groups.setdefault(g, []).append({'id': c['id'], 'zone': ZONES.get(c.get('zone'), '') or at_label(c.get('at')), 'text': c['text'], **english(c), 'file': c['file'],
                                             'end': (c.get('voice') or [0, c['seconds']])[1]})
        longest = {g: max(t['end'] for t in ts) for g, ts in groups.items()}
        gs = []
        for g, ts in groups.items():
            note = ''
            if g in ('saturday', 'sunday', 'writer') and 'name' in groups:
                note = f"With its longest name after it: up to {longest[g] + JOIN + longest['name']:.1f} s"
            elif g == 'opener':
                after = [longest[x] for x in OPENED if x in groups]
                note = f"Before its longest line: up to {ts[0]['end'] + JOIN + max(after):.1f} s" if after else ''
            gs.append({'key': g, 'label': PROMOS.get(g) or NEWS.get(g, g), 'note': note, 'takes': ts})
        st.append({'key': s['key'], 'call': s['call'], 'name': s['name'], 'voice': s['voice'], 'groups': gs})
    page = fill('takes-promos.html', {'search': PROMO_SEARCH, **w, 'model': read_by(*st)})
    assert page.count('/*TAKES*/null') == 1
    (out / 'index.html').write_text(page.replace('/*TAKES*/null', inline({'stations': st})), encoding='utf-8')
    print(sum(len(t['takes']) for s in st for t in s['groups']), 'takes for', len(st), 'stations in', out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split('\n\n', 1)[1])
    sub = ap.add_subparsers(dest='kind', required=True)
    for kind, fn, src in [('audition', audition, 'RENDER_DIR'), ('takes', takes, 'RECORDING_DIR'), ('beds', beds, 'RUN_DIR'), ('jingles', jingles, None), ('promos', promos, 'RECORDING_DIR'), ('intros', intros, 'RECORDING_DIR'), ('sounders', sounders, 'RUN_DIR'),
                          ('news', news, 'STORE_DIR'), ('weather', weather, 'SHELF_DIR'), ('alerts', alerts, None)]:
        p = sub.add_parser(kind)
        if src:
            p.add_argument('src', metavar=src)
        p.add_argument('out', metavar='OUT_DIR')
        p.add_argument('--station' if kind in ('audition', 'takes') else '--preset', dest='station' if kind in ('audition', 'takes') else 'preset',
                       help="the wording in presets.json: a station's key, or a batch's name")
        p.add_argument('--copy', help="a new page's wording, a JSON file shaped like its entry in presets.json")
        if kind in ('news', 'weather'):
            p.add_argument('--days', required=True, help='2027-01-11..2027-01-17, or days separated by commas')
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)
