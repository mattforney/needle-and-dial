#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The emergency alerts (tools/alerts.py, docs/alerts.md): python3 tools/test_alerts.py. How the page plays one is
tools/test_playback.js's.

1. The copy, alerts/*.md, reads whole and keeps its rules, and copy that breaks one is caught: a warning without its year, on
   another day, or naming a weekday that isn't the day's; a test that doesn't say it is one, or is by day in a month whose
   tests were by night; a notice that doesn't say what year it's from; what a station's year didn't have; one on the hour.
2. The stations: the year each keeps is its weather's, its city too, and every American station whose year had a system has
   alerts, but the pirates.
3. The air: each alert, a year of the weekly ones with them, is on its own station while that has its frequency, from its
   first second to its last, with the top of the hour and its legal ID clear of it, and no other alert within the hour.
4. The weekly tests: one a week, at the half hour from 8:30 AM to 3:30 PM there, the same whenever a build asks.
5. The recordings: each alert has one, of its copy as it stands, the very file that was measured and heard, with none of
   an alert's real tones in it, no longer than an alert may be. What a recognizer heard otherwise in it is kept with it.
6. What measures the tones knows them: made here, in memory, both kinds are far past what a recording may have, and the
   static of a transmitter going off is well under it.
7. The page's list: the alerts near the day it's built, in order, each with its day in its station's year, its system and
   that it isn't today's; one whose copy has changed since it was recorded, or whose file isn't the one recorded, isn't on it.
8. The computer's words: times and years as they're said, and names as each voice is told them.
"""
import datetime, hashlib, itertools, json, os, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import alerts  # noqa: E402
import reports  # noqa: E402

fail = 0


def check(ok, msg):
    global fail
    if not ok:
        fail += 1
        print('FAIL', msg)


# 1. The copy
found, bad = alerts.every()
check(found and not bad, f'the copy: {bad}')
TEST = f"""## test
airs: 2027-01-13 10:18
title: Monthly test

announcer: This is KOTW, Ottumwa, with a test. {alerts.ONLY}
bells
announcer: This concludes this test of the Emergency Alert System.
"""
WEEKLY = f"""## test
airs: weekly from 2027-01-05
title: Weekly test

announcer: This is WGHO, New York. {alerts.ONLY}
carrier
announcer: This concludes this test of the Emergency Broadcast System.
"""
LATER = WEEKLY.replace('WGHO, New York', 'WSVR, Garden City').replace('carrier', 'bells')  # from 1976, when the tests had tones
NOTICE = """## notice
airs: 2027-01-06 19:30
title: Civil Defense notice of 1954

announcer: This is WHOX, New York, with the notice for nineteen fifty-four.
announcer: That was the notice for nineteen fifty-four.
"""
WARNING = """## 1999-04-08
airs: 2027-04-08 18:17
title: Tornado warning of 1999, Wapello County, Iowa
link: https://mesonet.agron.iastate.edu/wx/afos/

bells
announcer: This is KOTW, Ottumwa. It's Thursday, April eighth, nineteen ninety-nine.
computer: A tornado warning, until 6:50 PM, Thursday, April 8th, 1999. Go to the basement.
bells 2
announcer: That was the warning of April eighth, nineteen ninety-nine.
"""


def read(copy, key='kotw'):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, key + '.md')
        pathlib.Path(p).write_text(copy, encoding='utf-8')
        return alerts.read(key, p)[1]


NONE = [(WARNING.replace('2027-04-08 18:17', 'none'), 'kotw'), (WEEKLY.replace('weekly from 2027-01-05', 'none'), 'midnight')]  # kept off the air
for copy, key in [(TEST, 'kotw'), (WARNING, 'kotw'), (WEEKLY, 'midnight'), (LATER, 'shoppers'), (NOTICE, 'whodunit'), *NONE]:
    check(read(copy, key) == [], f'copy as it should be: {read(copy, key)}')
for copy, old, new, want in [
    (TEST, alerts.ONLY, 'Stand by.', 'begins with'), (TEST, 'Alert System', 'Broadcast System', 'ends with'), (TEST, '10:18', '10:00', 'on the hour'), (TEST, 'KOTW, Ottumwa', 'radio', 'name the station'),
    (TEST, 'airs: 2027-01-13 10:18\n', '', 'needs its times'), (TEST, 'bells\n', '', 'bells in it'), (TEST, 'bells\n', 'bells\ncomputer: A flood.\n', 'bells in it'), (TEST, 'bells\n', 'buzz\n', 'not a line'),
    (TEST, '2027-01-13 10:18', 'weekly from 2027-01-13', 'are weekly'), (TEST, '2027-01-13 10:18', 'weekly', 'airs: "2027'), (TEST, '## test', '## notice', 'has a test'),
    (WARNING, '2027-04-08', '2027-04-09', 'it airs once'), (WARNING, '2027-04-08', '2028-04-08', 'names a weekday'), (WARNING, 'Thursday, April 8th', 'Friday, April 8th', 'names a weekday'), (WARNING, '18:17', '18:17, 2027-04-08 18:40', 'it airs once'),
    (WARNING, '1999. Go', '. Go', 'with the year'), (WARNING, 'of 1999', 'now', 'title'), (WARNING, 'bells', 'carrier', 'it has bells'), (WARNING, '## 1999-04-08', '## 1998-04-08', 'is of 1999'),
    (WARNING, 'of April eighth, nineteen ninety-nine', 'you just heard', 'before and after'), (WARNING, "It's Thursday, April eighth, nineteen ninety-nine.", 'Stand by.', 'before and after'), (WARNING, '## 1999-04-08', '## tornado', 'its name is'),
    (WEEKLY, 'weekly from 2027-01-05', '2027-01-05 09:30', 'are weekly'), (WEEKLY, 'carrier', 'bells', 'carrier in it'), (WEEKLY, 'Broadcast System', 'Alert System', 'ends with'),
    (LATER, 'bells', 'carrier', 'bells in it'), (LATER, 'weekly from 2027-01-05', '2027-01-05 09:30', 'are weekly'),
    (NOTICE, 'of 1954', '', 'of 1954'), (NOTICE, 'That was the notice for nineteen fifty-four.', 'Thank you.', 'before and after'), (NOTICE, 'announcer: That', 'bells\nannouncer: That', 'nothing else in it'), (NOTICE, '## notice', '## test', 'has a notice'),
]:
    assert old in copy, old
    got = read(copy.replace(old, new), {TEST: 'kotw', WARNING: 'kotw', WEEKLY: 'midnight', LATER: 'shoppers', NOTICE: 'whodunit'}[copy])
    check(any(want in x for x in got), f'"{new or old}" should be caught ({want}): {got}')

# 2. The stations
TABLE = {s['key']: s for s in json.loads((ROOT / 'src' / 'stations.json').read_text(encoding='utf-8'))['stations']}
for key, (name, year, _) in alerts.STATIONS.items():
    call, city = name.split(', ')
    check(TABLE[key]['call'] == call and (ROOT / 'alerts' / f'{key}.md').read_text(encoding='utf-8').startswith(f'# {call} {city}: '), f'{key}: {name} isn\'t what the stations\' table or its copy calls it')
    if (ROOT / 'weather' / f'{key}.md').exists():
        c, _ = reports.read(key)
        check((c['city'], c['year']) == (city, str(year)), f"{key}: its alerts are {city}'s of {year}, and its weather {c['city']}'s of {c['year']}")
for path in sorted((ROOT / 'weather').glob('*.md')):  # a station whose year had a system, without alerts: alerts.md, "A new station's alerts"
    c, _ = reports.read(path.stem)
    check(path.stem in alerts.STATIONS or not c['year'].isdigit() or int(c['year']) < alerts.SYSTEMS[-1][0], f"{path.stem} keeps {c['year']}, and has no emergency alerts")

# 3. The air, to the end of 2027 for the weekly ones
END = datetime.datetime(2028, 1, 1, tzinfo=alerts.CENTRAL)
airs = sorted((int(t.timestamp()), key, a['id']) for key, a, _ in found for t in alerts.airings(key, a, datetime.datetime(2026, 12, 1, tzinfo=alerts.CENTRAL), END))
check({x[2] for x in airs} == {a['id'] for key, a, _ in found if a['weekly'] or a['airs']}, 'an alert with times that never airs')
js = """const { STATIONS, holds } = require('./src/engine.js');
console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([at, key]) => { const S = STATIONS.find((x) => x.key === key); return holds(S, at) && holds(S, at + %d); })));""" % alerts.MOST
r = subprocess.run(['node', '-e', js, json.dumps(airs)], cwd=ROOT, capture_output=True, text=True, check=True)
for (at, key, name), on in zip(airs, json.loads(r.stdout), strict=True):
    check(on, f"{name}: {key} hasn't its frequency then ({datetime.datetime.fromtimestamp(at, alerts.CENTRAL):%Y-%m-%d %H:%M} Central)")
    check(at % 3600 >= 30 and at % 3600 + alerts.MOST <= 3570, f'{name}: too near the top of the hour, where the legal ID is')
for key in alerts.STATIONS:
    check(all(b[0] - a[0] > 3600 for a, b in itertools.pairwise(x for x in airs if x[1] == key)), f'{key}: two alerts within an hour')

# 4. The weekly tests
for key, a, _ in found:
    if a['weekly']:
        zone, since = alerts.STATIONS[key][2], datetime.datetime(2027, 1, 4, tzinfo=alerts.CENTRAL)
        ts = [t.astimezone(zone) for t in alerts.airings(key, a, since, since + datetime.timedelta(7 * 120))]
        weeks = [t.date() - datetime.timedelta(t.weekday()) for t in ts]
        check(len(set(weeks)) == len(ts) >= 118 and all(t.minute == 30 and 8 <= t.hour <= 15 for t in ts), f"{a['id']}: not one a week, by day: {ts[:4]}")
        check(len({t.weekday() for t in ts}) == 7 and len({t.hour for t in ts}) == 8, f"{a['id']}: the same days or hours again and again")
        check([t for n in range(7 * 120) for t in alerts.airings(key, a, since + datetime.timedelta(n), since + datetime.timedelta(n + 1, -1))] == ts, f"{a['id']}: another time, asked on another day")
        check(ts[0].date() >= a['weekly'] and ts[0] == alerts.first(key, a), f"{a['id']}: before its first day, or not its first: {ts[0]}")
check(alerts.day_of('midnight', datetime.datetime(2028, 2, 29, 12, tzinfo=alerts.CENTRAL)) == datetime.date(1965, 2, 28), 'a 29 February in a year that had none')

# 5. The recordings
have, who = alerts.manifest(), alerts.voices()
for key, a, say in found:
    e = alerts.recorded(key, a, say, who[key]['voice'], have)
    check(e, f"{a['id']}: no recording of its copy as it stands. A push of alerts/{key}.md to a branch records it (.github/workflows/alerts.yml); docs/alerts.md")
    if e:
        check(alerts.file_hash(os.path.join(alerts.AUDIO, e['file'])) == e['sha256'], f"{e['file']}: not the file that was measured and heard")
        check(e['end'] <= alerts.MOST and all(x <= y for x, y in zip(e['tones'], alerts.TONES, strict=True)), f"{a['id']}: {e['end']} s, tones {e['tones']}")
        check('off' in e, f"{a['id']}: not heard against its copy yet")
check(set(have) <= {a['id'] for _, a, _ in found} and {f for f in os.listdir(alerts.AUDIO) if f != 'manifest.json'} == {e['file'] for e in have.values()}, 'audio/alerts/: a recording no alert has, or one missing')

# 6. The tones: the buzz, and data bursts of nothing, as numbers that are never made a sound
try:
    import numpy as np
except ImportError:
    np = None
    check(os.environ.get('GITHUB_EVENT_NAME') != 'pull_request', 'no numpy here (requirements/review.txt), so what measures the tones goes unchecked')
if np is not None:
    t, rng = np.arange(16000) / 16000, np.random.default_rng(1)
    buzz = 0.2 * (np.sin(2 * np.pi * 853 * t) + np.sin(2 * np.pi * 960 * t))
    data = 0.3 * np.sin(2 * np.pi * np.cumsum(np.where(rng.integers(0, 2, 521), 2083.3, 1562.5)[(t * 520.83).astype(int)]) / 16000)
    talk = 0.2 * np.sin(2 * np.pi * 180 * t) * (1 + np.sin(2 * np.pi * 4 * t)) + 0.05 * rng.normal(0, 1, 16000)
    got = [alerts.tones(x, 16000, np) for x in (buzz, data, talk, alerts.carrier(5, 16000, np, rng))]
    check(got[0][0] > 1.8 * alerts.TONES[0] and got[1][1] > 1.8 * alerts.TONES[1] and all(x < y / 2 for g in got[2:] for x, y in zip(g, alerts.TONES, strict=True)), f'the tones measured: {got}')

# 7. The page's list
with tempfile.TemporaryDirectory() as t:
    made = {}
    for key, a, say in found:
        pathlib.Path(t, a['id'] + '.mp3').write_bytes(a['id'].encode())
        made[a['id']] = {'file': a['id'] + '.mp3', 'sha256': hashlib.sha256(a['id'].encode()).hexdigest(), 'copy': alerts.copy_hash(key, a, say, who[key]['voice']), 'end': 30.0}
    pathlib.Path(t, 'manifest.json').write_text(json.dumps({'alerts': made}), encoding='utf-8')
    day = datetime.datetime(2027, 4, 9, 12, tzinfo=alerts.CENTRAL)
    lists, files, waiting = alerts.on_air(day, t)
    check(not waiting and [x['at'] for x in lists['kotw']] == [int(datetime.datetime(*d, tzinfo=alerts.CENTRAL).timestamp()) for d in ((2027, 4, 8, 18, 17), (2027, 5, 12, 10, 18), (2027, 6, 4, 14, 1), (2027, 7, 14, 10, 18))], f'the list on 9 April: {lists}')
    first = lists['kotw'][0]
    check(first['d'] == 'April 8, 1999' and '1999' in first['t'] and first['u'].startswith('https://') and first['end'] == 30.0 and first['f'].startswith('audio/alerts/kotw-1999-04-08.mp3?v=') and 'u' not in lists['kotw'][1], f'an alert on the list: {first}')
    tells = {k: (x[-1]['d'][-4:], x[-1]['s'], x[-1]['l']) for k, x in lists.items()}
    check(tells['kotw'] == ('1999', 'Emergency Alert System', 'The radio’s own, not the real system’s. Stations ran one a month in 1999.') and first['l'].startswith('Not a warning for today.')
          and tells['mission'] == ('1971', 'Emergency Broadcast System', 'The radio’s own, not the real system’s. Stations ran one a week in 1971.') and tells['saddle'][:2] == ('1954', 'CONELRAD') and tells['saddle'][2].startswith('Not for today. In 1954,'), f'what the card says of them: {tells}')
    late = alerts.on_air(datetime.datetime(2027, 9, 20, tzinfo=alerts.CENTRAL), t)[0]['tapers']
    check([x['d'] for x in late if 'u' in x] == ['September 21, 2007'], f"a warning past midnight Central, on its own day in Los Angeles: {[x['d'] for x in late]}")
    check(files == sorted({x['f'].split('?')[0].split('/')[-1] for xs in lists.values() for x in xs}), f'the files that go with it: {files}')
    pathlib.Path(t, 'kotw-1999-04-08.mp3').write_bytes(b'another')
    made['kotw-test']['copy'] = 'older'
    pathlib.Path(t, 'manifest.json').write_text(json.dumps({'alerts': made}), encoding='utf-8')
    lists, files, waiting = alerts.on_air(day, t)
    check(waiting == ['kotw-test', 'kotw-1999-04-08'] and [x['t'][:6] for x in lists['kotw']] == ['Severe'], f'another file, and copy changed since: {waiting}, {lists}')

# 8. The computer's words
said = alerts.spoken('At 1:09, until 2:00 AM and 6:50 PM, August 27th, 1999, near Agency and La Cañada.', {'Agency': '[[x]]', 'La Cañada': '/y/'})
check(said == 'At 1 oh 9, until 2 A M and 6 50 P M, August 27th, 19 99, near [[x]] and [La Cañada](/y/).', said)
said = alerts.read_as('announcer', 'Conelrad, near Agency.', {'Agency': '[[x]]', 'Conelrad': '/y/'})
check(said == '[Conelrad](/y/), near Agency.', said)  # espeak-ng's sounds are nothing to the announcer's voice
check(alerts.machine('kotw') is alerts.PAUL and alerts.machine('tapers') is alerts.LATER and alerts.LATER[0] not in {v['voice'] for v in who.values()}, "the computer's voices, by the year")

print(f'{fail} failures' if fail else f'alerts: {len(found)}, {len(airs)} times on the air, their copy, recordings and stations as they should be')
sys.exit(1 if fail else 0)
