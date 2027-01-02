#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The emergency alerts on the American stations but the pirates (docs/alerts.md), each as a station of the year it keeps gave
them. From 1997 on, the Emergency Alert System's: a test each month, and warnings the National Weather Service gave for its
town that year, at the minute they were given or, where 840 was the other station's then, while they still stood. From 1963,
the Emergency Broadcast System's weekly "This is only a test". From 1951, a notice of where to tune in an attack, which is
what CONELRAD was for. An alert breaks into whatever is on; the program runs on under it, unheard, and comes back where it
has got to (src/page/07-alerts.js), so no week's schedule knows of it.

The copy is alerts/KEY.md: what each alert is called, when it airs (Central time; or "weekly from" a day, a weekly test's; or
"none", which keeps it off the air) and what's said, a line a part:

  announcer: ...   the station's own announcer, in the voice that reads its IDs (tools/voices/scripts.txt)
  computer: ...    a computer's voice of the time, for the Weather Service's words: espeak-ng's until 2002, and then, as the
                   Service's own machines got better ones, a Kokoro voice no station has
  bells [n]        a teletype's bulletin bells, eight of them or n, where a real alert has its tones
  carrier          the transmitter off, on and off again, five seconds each, as a weekly test began until 1976: static, silence,
                   static

"say:" lines, above the first alert, give a voice names it gets wrong: in [[ ]] for espeak-ng, in / / for Kokoro's voices.

NEVER the real tones, or anything like them: not the bursts of data, nor the buzz of 853 and 960 Hz, nor a recording of
either (47 CFR 11.45). Each recording is measured for both as it's made (tones), and none goes in with them. The 1,000-cycle
tone of the 1960s and 1970s is left out as well.

  python3 tools/alerts.py                        # checks the copy
  python3 tools/alerts.py record OUT [--only kotw-test,...] [--again]
                                                 # the alerts not recorded as their copy stands, into OUT/audio/alerts/, with
                                                 # its manifest.json (.github/workflows/alerts.yml, which can reach Kokoro)
  python3 tools/alerts.py listen OUT             # hears each new one against its copy, with requirements/listen.txt
"""
import calendar, datetime, functools, hashlib, json, os, re, subprocess, sys, wave
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'weather'))
from reports import ORDINALS, said_year  # noqa: E402

COPY, AUDIO = os.path.join(ROOT, 'alerts'), os.path.join(ROOT, 'audio', 'alerts')
EASTERN, CENTRAL, PACIFIC = (ZoneInfo('America/' + x) for x in ('New_York', 'Chicago', 'Los_Angeles'))
# The stations that carry them: each as its announcer gives it, the year it keeps, which is its weather's (docs/weather.md),
# and its own time.
STATIONS = {
    'whodunit': ('WHOX, New York', 1954, EASTERN), 'midnight': ('WGHO, New York', 1965, EASTERN), 'rocket': ('KRCT, Los Angeles', 1954, PACIFIC),
    'saddle': ('KRIE, Los Angeles', 1954, PACIFIC), 'mission': ('KAPO, Houston', 1971, CENTRAL), 'freeform': ('KFRF, Los Angeles', 2010, PACIFIC),
    'tapers': ('KTPA, Los Angeles', 2007, PACIFIC), 'kotw': ('KOTW, Ottumwa', 1999, CENTRAL), 'wemp': ('WEMP, New York', 1999, EASTERN),
    'shoppers': ('WSVR, Garden City', 1992, EASTERN),  # no weather on it: the year most of Kmart's tapes are from
}
# What American stations had for emergencies, the newest first: since when, the system, what a station of those years airs here
# besides real warnings, what that has in it but its announcer, and whether it's weekly. In 1976 the Emergency Broadcast System's
# tests stopped taking the transmitter off and had its two tones instead, which have bells in their place.
EBS = 'Emergency Broadcast System'
SYSTEMS = (1997, 'Emergency Alert System', 'test', 'bells', False), (1976, EBS, 'test', 'bells', True), (1963, EBS, 'test', 'carrier', True), (1951, 'CONELRAD', 'notice', None, False)
MOST = 100  # seconds: the longest an alert may run
BACK, AHEAD = 8, 120  # days: how far either side of a build its page carries them (?at= goes no further ahead)
RATE = '64k'
ONLY = 'This is only a test.'


def system(key):
    """The system a station's year had, and what the station airs of it: a row of SYSTEMS, but for its first year."""
    return next(rest for since, *rest in SYSTEMS if STATIONS[key][1] >= since)


def said_day(d):
    """A date as the announcer says it ("April eighth, nineteen ninety-nine") and as the page shows it."""
    return f'{d:%B} {ORDINALS[d.day - 1]}, {said_year(d.year)}', f'{d:%B} {d.day}, {d.year}'


def day_of(key, t):
    """The day in its station's year that an alert is of when it airs at t: the date there then (28 February for a 29th
    that year hadn't)."""
    _, year, zone = STATIONS[key]
    d = t.astimezone(zone).date()
    return d.replace(year=year, day=28 if (d.month, d.day) == (2, 29) and not calendar.isleap(year) else d.day)


def airings(key, a, since, until):
    """When an alert airs, from one time to another: the times its copy gives or, for a weekly test, a day and an hour of each
    week, as the rule of the time had it, "on an unscheduled basis between the hours of 8:30 a.m. and local sunset". They're
    drawn from the week's own date, so every build draws the same: at the half hour, when most of the old-time stations
    change programs, and by 3:30 PM, before the sun is down on any day of the year in New York or Houston."""
    if not a['weekly']:
        return [t for t in a['airs'] if since <= t <= until]
    out, day = [], since.astimezone(STATIONS[key][2]).date()
    monday = day - datetime.timedelta(day.weekday())
    while monday <= until.astimezone(STATIONS[key][2]).date():
        n = int(hashlib.sha256(f"{a['id']}, {monday}".encode()).hexdigest(), 16)
        day = monday + datetime.timedelta(n % 7)
        t = datetime.datetime.combine(day, datetime.time(8 + n // 7 % 8, 30), STATIONS[key][2])
        out += [t] if day >= a['weekly'] and since <= t <= until else []
        monday += datetime.timedelta(7)
    return out


def first(key, a):
    """The first time an alert airs, or None for one kept off the air."""
    if a['weekly']:  # its first week's draw, or the next's where that fell before it began
        since = datetime.datetime.combine(a['weekly'], datetime.time(), STATIONS[key][2])
        return airings(key, a, since, since + datetime.timedelta(14))[0]
    return min(a['airs'], default=None)


def read(key, path=None):
    """A station's copy: {'say': {name: phonemes}, 'alerts': [{id, airs, title, link, parts, of}]}, and what's wrong with it."""
    out, bad, cur = {'say': {}, 'alerts': []}, [], None
    with open(path or os.path.join(COPY, key + '.md'), encoding='utf-8') as f:
        lines = f.read().split('\n')
    for n, line in enumerate(lines, 1):
        m = re.fullmatch(r'(say|airs|title|link|announcer|computer): (\S.*)', line)
        weekly = m and m[1] == 'airs' and re.fullmatch(r'weekly from (\S+)', m[2])
        if line.startswith('## '):
            cur = {'id': f'{key}-{line[3:]}', 'slug': line[3:], 'airs': None, 'weekly': None, 'title': '', 'link': '', 'parts': []}
            out['alerts'].append(cur)
        elif not line or line.startswith(('# ', 'Sources: ')):
            continue
        elif m and m[1] == 'say' and not cur and (x := re.fullmatch(r'([\w ]+) (\[\[[^\]]+\]\]|/[^/]+/)', m[2])):
            out['say'][x[1]] = x[2]
        elif m and cur and m[1] == 'airs':
            try:
                cur['weekly'] = datetime.date.fromisoformat(weekly[1]) if weekly else None
                cur['airs'] = [] if weekly or m[2] == 'none' else [datetime.datetime.strptime(x, '%Y-%m-%d %H:%M').replace(tzinfo=CENTRAL) for x in m[2].split(', ')]
            except ValueError:
                bad.append(f'line {n}: airs: "2027-04-08 18:17", Central time, or several with a comma between; "weekly from 2027-01-05"; or "none"')
        elif m and cur and m[1] in ('title', 'link'):
            cur[m[1]] = m[2]
        elif m and cur and m[1] in ('announcer', 'computer'):
            cur['parts'].append([m[1], m[2]])
        elif cur and (b := re.fullmatch(r'bells(?: ([1-9]))?', line)):
            cur['parts'].append(['bells', int(b[1] or 8)])
        elif cur and line == 'carrier':
            cur['parts'].append(['carrier', 5])  # seconds
        else:
            bad.append(f'line {n}: not a line this knows: "{line[:60]}"')
    for a in out['alerts']:
        bad += [f"{a['id']}: {x}" for x in problems(key, a)]
    ids = [a['id'] for a in out['alerts']]
    return out, bad + [f'{i}: twice' for i in sorted({i for i in ids if ids.count(i) > 1})]


def problems(key, a):
    """What's wrong with an alert. A test says it's one, first and last. A warning or a notice says, before and after, what
    year it's from, a warning the day too, so that nobody takes it for today's; and a warning airs on its own day of the
    year, naming its weekday only where that's the day's now as well."""
    (call, year, zone), told, kinds = STATIONS[key], [t for k, t in a['parts'] if k == 'announcer'], {k for k, _ in a['parts'] if k != 'announcer'}
    name, own, sound, weekly = system(key)
    done = f'This concludes this test of the {name}.'
    if a['airs'] is None or not a['title'] or len(told) < 2:
        return ['it needs its times (airs), a title, and the announcer before and after']
    out = [] if call in told[0] else [f'its first words name the station, "{call}"']
    if any(t.minute == 0 for t in a['airs']):
        out.append("not on the hour, where the station's legal ID is")
    if a['slug'] in ('test', 'notice'):
        if a['slug'] != own or kinds != ({sound} if sound else set()):
            out.append(f"a station of {year} has a {own}, with its announcer and {sound or 'nothing else'} in it")
        if bool(a['weekly']) != weekly and (a['weekly'] or a['airs']):
            out.append('the Emergency Broadcast System\'s tests are weekly ("airs: weekly from 2027-01-05"), and nothing else is')
        if a['slug'] == 'test' and not (told[0].endswith(ONLY) and told[-1].endswith(done)):
            out.append(f'it begins with "{ONLY}" and ends with "{done}"')
        if a['slug'] == 'notice' and not (said_year(year) in told[0] and said_year(year) in told[-1] and f'of {year}' in a['title']):
            out.append(f'the announcer gives its year before and after ("{said_year(year)}"), and its title says it\'s "of {year}"')
        return out
    try:
        day = datetime.date.fromisoformat(a['slug'])
    except ValueError:
        return [*out, 'its name is "test" or "notice", or the day of its warning (1999-04-08)']
    words, shown = said_day(day)
    said, days = ' '.join(t for k, t in a['parts'] if k == 'computer'), [t.astimezone(zone).date() for t in a['airs']]
    if day.year != year or a['weekly'] or len(days) > 1 or any((d.month, d.day) != (day.month, day.day) for d in days):
        out.append(f"it airs once, on {day:%B} {day.day}, and is of {year}, its station's year")
    weekdays = set(calendar.day_name) & set(re.findall(r'\w+', ' '.join([*told, said])))
    if weekdays and (weekdays != {f'{day:%A}'} or any(d.weekday() != day.weekday() for d in days)):
        out.append(f"it names a weekday, which has to be its own, {day:%A}, and that of the day it airs on, or it names none")
    if words not in told[0] or words not in told[-1]:
        out.append(f'the announcer gives its day before and after ("{words}")')
    if f'{day.year}' not in said.split('. ')[0]:
        out.append(f"the computer's first sentence gives its day, with the year ({shown})")
    if 'bells' not in kinds:
        out.append("it has bells, in the place of an alert's tones")
    if f'of {day.year}' not in a['title'] or not a['link'].startswith('https://mesonet.agron.iastate.edu/'):
        out.append(f'its title says it\'s "of {day.year}", and its link goes to the bulletin at the Iowa Environmental Mesonet')
    return out


def every():
    """Every alert, by station: [(key, alert, the copy's "say")], or the reasons there's none."""
    out, bad = [], []
    for key, (_, _, zone) in STATIONS.items():
        if not os.path.exists(os.path.join(COPY, key + '.md')):  # a copy of the site without them (LICENSING.md)
            continue
        c, b = read(key)
        bad += [f'alerts/{key}.md: {x}' for x in b]
        out += [(key, a, c['say']) for a in c['alerts']]
        # The monthly tests keep the rule of their time (47 CFR 11.61): by day in odd months, from 8:30 AM until sunset, and by
        # night in even ones. So KOTW, which has 840 by day, tests in the odd ones and WEMP in the even.
        tests = [t.astimezone(zone) for a in c['alerts'] if a['slug'] == 'test' for t in a['airs']]
        bad += [f'{key}-test, {t:%Y-%m-%d}: a monthly test is by day in odd months, from 8:30 AM to 4 PM there, and by night in even ones'
                for t in tests if (datetime.time(8, 30) <= t.time() <= datetime.time(16)) != bool(t.month % 2)]
        if len({(t.year, t.month) for t in tests}) != len(tests):
            bad.append(f'{key}-test: two in a month')
    return out, bad


def spoken(text, say):
    """The computer's words as its voice should read them: its times and years as they're said ("1 oh 9", "2 A M",
    "19 99"), and the names it's given."""
    text = re.sub(r'\b(\d{1,2}):00\b', r'\1', text)
    text = re.sub(r'\b(\d{1,2}):0(\d)\b', r'\1 oh \2', text)
    text = re.sub(r'\b(\d{1,2}):(\d\d)\b', r'\1 \2', text)
    text = re.sub(r'\b([AP])M\b', r'\1 M', text)
    text = re.sub(r'\b19(\d\d)\b', r'19 \1', text)
    return named(text, say)


def named(text, say):
    """The names a voice is given, said so: espeak-ng's sounds as they are, Kokoro's in its own markup."""
    for name, ph in say.items():
        text = re.sub(rf'\b{re.escape(name)}\b', lambda _, name=name, ph=ph: ph if ph.startswith('[[') else f'[{name}]({ph})', text)
    return text


def read_as(kind, what, say):
    """A part as whoever reads it is given it. The espeak-ng voice's names aren't the announcer's."""
    if kind == 'computer':
        return spoken(what, say)
    return named(what, {n: ph for n, ph in say.items() if ph.startswith('/')}) if kind == 'announcer' else what


def machine(key):
    """The computer's voice a station's year had. The Weather Service's machines began in 1997 with one now called Perfect
    Paul, a robot's, which others nearer a person's took over from in 2002 (radioworld.com/?p=86980)."""
    return PAUL if STATIONS[key][1] < 2002 else LATER


def copy_hash(key, a, say, voice):
    """What an alert's recording is made from, in ten characters: its words as they're read, and its voices."""
    return hashlib.sha256(json.dumps([[k, read_as(k, x, say)] for k, x in a['parts']] + [voice, machine(key)], ensure_ascii=False).encode()).hexdigest()[:10]


def file_hash(path):
    if not os.path.exists(path):
        return ''
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def voices():
    """Each station's announcer: its voice, call letters and set pronunciations (tools/voices/scripts.txt)."""
    sys.path.insert(0, os.path.join(HERE, 'voices'))
    from package import read_scripts
    blocks = {b['station']['key']: b for b in read_scripts()[1]}
    return {key: {'voice': blocks[key]['voice'], 'call': blocks[key]['station']['call'], 'pron': {**read_scripts.pron, **blocks[key].get('pron', {})}} for key in STATIONS}


def manifest(where=AUDIO):
    p = os.path.join(where, 'manifest.json')
    if not os.path.exists(p):
        return {}
    with open(p, encoding='utf-8') as f:
        return json.load(f)['alerts']


def recorded(key, a, say, voice, have):
    """An alert's recording, if it's of its copy as it stands."""
    e = have.get(a['id'])
    return e if e and e['copy'] == copy_hash(key, a, say, voice) else None


def line_of(key, a):
    """The card's last line for an alert: that it isn't today's, or isn't real."""
    year = STATIONS[key][1]
    if a['slug'] == 'notice':
        return f'Not for today. In {year}, stations told listeners where to tune in an attack.'
    if a['slug'] == 'test':
        return f"The radio’s own, not the real system’s. Stations ran one a {'week' if a['weekly'] else 'month'} in {year}."
    return 'Not a warning for today. It’s from that day.'


def on_air(now, where=AUDIO):
    """For the page a build makes: each station's alerts from BACK days before now to AHEAD after it, in order, and the
    recordings they name. An alert whose recording isn't of its copy as it stands, or isn't the file that was measured
    and heard, stays off the air (the third part says which)."""
    alerts, bad = every()
    if bad:
        sys.exit('\n'.join(bad))
    have, who, out, files, waiting = manifest(where), voices(), {}, set(), []
    for key, a, say in alerts:
        e = recorded(key, a, say, who[key]['voice'], have)
        if not e or file_hash(os.path.join(where, e['file'])) != e['sha256']:
            waiting.append(a['id'])
            continue
        for t in airings(key, a, now - datetime.timedelta(BACK), now + datetime.timedelta(AHEAD)):
            files.add(e['file'])
            out.setdefault(key, []).append({'at': int(t.timestamp()), 'end': e['end'], 'f': f"audio/alerts/{e['file']}?v={e['sha256'][:10]}", 't': a['title'],
                                            'd': said_day(day_of(key, t))[1], 's': system(key)[0], 'l': line_of(key, a), **({'u': a['link']} if a['link'] else {})})
    return {k: sorted(x, key=lambda x: x['at']) for k, x in out.items()}, sorted(files), waiting


# ---------- the recordings ----------
PAUL = ['en-us', 156, 32, 3, 'highpass=f=220,lowpass=f=3600']  # the computer's voice: espeak-ng's language, words a minute, pitch and pause, and what a receiver leaves of it
LATER = ['am_echo', 1.0, 'highpass=f=250,lowpass=f=3800']  # and a later one's: Kokoro's voice, its speed and the receiver's
GAPS = {'bells': 0.35, 'announcer': 0.5, 'computer': 0.45, 'carrier': 0.6}  # seconds after each part
HISS = 0.032  # how loud the noise between stations is (RMS): some 8 dB under the announcer, who comes straight after it


def bells(n, rate, np, rng):
    """A teletype's bell, n times, with its keys clattering under it when it's a bulletin's (more than two)."""
    t = np.arange(int(rate * 0.5)) / rate
    one = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / k) for f, g, k in ((1240, 1, .16), (2890, .55, .10), (5150, .3, .05))) * np.minimum(1, t / 0.001)
    x = np.zeros(int(rate * (n * 0.21 + 0.6)))
    for i in range(n):
        a = int(i * 0.21 * rate)
        x[a:a + len(one)] += 0.28 * one
    at = 0.0
    while n > 2 and at < n * 0.21 + 0.4:
        k = np.arange(int(rate * 0.018))
        a = int(at * rate)
        x[a:a + len(k)] += 0.055 * rng.uniform(0.6, 1) * rng.normal(0, 1, len(k)) * np.exp(-k / (0.004 * rate))
        at += rng.uniform(0.085, 0.125)
    return x


def carrier(n, rate, np, rng):
    """What a receiver gave as its station's transmitter went off, on and off again, n seconds each, which told the others to
    listen: the noise between stations, which swells as the set turns itself up to look for one; silence; the noise again."""
    size, out = int(n * rate), []
    for _ in range(2):
        f, t = np.fft.rfftfreq(size, 1 / rate), np.arange(size) / rate
        x = rng.normal(0, 1, size) + np.where(rng.random(size) < 14 / rate, rng.normal(0, 22, size), 0)  # a hiss, and crackles
        x = np.fft.irfft(np.fft.rfft(x) / np.sqrt((1 + (120 / np.maximum(f, 1)) ** 4) * (1 + (f / 3200) ** 6)), size)
        x *= (1 - np.exp(-t / 0.22)) * np.minimum(1, (n - t) / 0.012) * (1 + 0.18 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6)))
        out += [0.2 * np.tanh(HISS / 0.2 * x / np.sqrt(np.mean(x ** 2))), np.zeros(size)]  # no crackle past a fifth of the most
    return np.concatenate(out[:3])


def pcm(args, np, rate, given=None):
    r = subprocess.run(['ffmpeg', '-v', 'error', *args, '-ac', '1', '-ar', str(rate), '-f', 'f32le', '-'], input=given, capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).astype(float)


def computer(text, say, with_, rate, np, rng, read):
    """The Weather Service's words in a computer's voice of the time, as a receiver gave them: espeak-ng's, or one of
    Kokoro's (read reads that)."""
    if with_ is PAUL:
        lang, words, pitch, gap, band = PAUL
        wav = subprocess.run(['espeak-ng', '-v', lang, '-s', str(words), '-p', str(pitch), '-g', str(gap), '--stdout', spoken(text, say)], capture_output=True, check=True).stdout
        x = pcm(['-i', '-', '-af', band], np, rate, wav)
    else:
        voice, speed, band = with_
        x = pcm(['-f', 'f32le', '-ar', str(rate), '-ac', '1', '-i', '-', '-af', band], np, rate, read(spoken(text, say), voice=voice, speed=speed).astype(np.float32).tobytes())
    on = np.nonzero(np.abs(x) > 0.003)[0]
    x = x[on[0]:on[-1] + 1]
    return x + rng.normal(0, 0.0011, len(x))


def loud(x, rate, np):
    """A part's loudness, in LUFS."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(rate), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr.decode())[-1])


def tones(x, rate, np):
    """How much of a sound, at the most in any quarter second that isn't silence, is an alert's real tones: the share that
    853 and 960 Hz each have at least of, the buzz, and the share that 1,562.5 and 2,083.3 Hz do, which the bursts of data
    switch between. The real ones measure about 0.5 and 0.2 (tools/test_alerts.py), speech and bells under 0.12 and 0.04."""
    n = rate // 4
    f, w, most = np.fft.rfftfreq(n, 1 / rate), np.hanning(n), [0.0, 0.0]
    for i in range(0, len(x) - n, n // 2):
        p = np.abs(np.fft.rfft(x[i:i + n] * w)) ** 2
        if p.sum() > 1e-3 * n:
            has = [float(p[np.abs(f - hz) <= 12].sum() / p.sum()) for hz in (853, 960, 1562.5, 2083.3)]
            most = [max(most[0], min(has[:2])), max(most[1], min(has[2:]))]
    return [round(m, 3) for m in most]


TONES = [0.25, 0.08]  # the most of either (tones) that a recording may have


def record(out, only=(), again=False):
    alerts, bad = every()
    if bad:
        sys.exit('\n'.join(bad))
    who, have = voices(), manifest()
    import numpy as np
    from package import SR, level, read_out, voiced
    where, kokoro, made = os.path.join(out, 'audio', 'alerts'), None, {}
    os.makedirs(where, exist_ok=True)
    for key, a, say in alerts:
        v = who[key]
        e = recorded(key, a, say, v['voice'], have)
        if (only and a['id'] not in only) or (e and not again):
            if a['id'] in have:
                made[a['id']] = have[a['id']]
            continue
        if kokoro is None:
            from model import Kokoro
            kokoro = Kokoro()
        rng, at, parts, marks = np.random.default_rng(7), 0.15, [], []
        read = functools.partial(read_out, kokoro, call=v['call'], pron=v['pron'])
        for kind, what in a['parts']:
            if kind == 'bells':
                x = bells(what, SR, np, rng)
            elif kind == 'carrier':
                x = carrier(what, SR, np, rng)
            elif kind == 'computer':
                x = computer(what, say, machine(key), SR, np, rng, read)
            else:
                x = read(read_as(kind, what, say), voice=v['voice']).astype(float)
            if kind in ('announcer', 'computer'):
                x = x * 10 ** ((-20 - loud(x, SR, np)) / 20)
            parts.append((at, x))
            marks.append([kind, round(at, 2), round(at + len(x) / SR, 2)])
            at += len(x) / SR + GAPS[kind]
        mix = np.zeros(int((at + 0.3) * SR))
        for t, x in parts:
            i = int(t * SR)
            mix[i:i + len(x)] += x
        wav, mp3 = os.path.join(where, a['id'] + '.wav'), os.path.join(where, a['id'] + '.mp3')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
        level(wav, mp3, RATE)
        os.remove(wav)
        end, has = round(voiced(mp3)[1] + 0.2, 2), tones(pcm(['-i', mp3], np, 16000), 16000, np)
        if end > MOST or any(x > y for x, y in zip(has, TONES, strict=True)):
            sys.exit(f"{a['id']}: {end} s, of {MOST} at the most; an alert's real tones in it, {has}, of {TONES} at the most")
        made[a['id']] = {'file': a['id'] + '.mp3', 'sha256': file_hash(mp3), 'copy': copy_hash(key, a, say, v['voice']), 'end': end, 'parts': marks, 'tones': has, 'voice': v['voice'],
                         'made': {**kokoro.made, 'espeak-ng': subprocess.run(['espeak-ng', '--version'], capture_output=True, text=True, check=True).stdout.split('Data')[0].split(':')[-1].strip()}}
        print(f"{a['id']}: {end} s, {marks}, tones {has}", flush=True)
    save(where, {a['id']: made[a['id']] for _, a, _ in alerts if a['id'] in made})


NOTE = "The emergency alerts' recordings, made by tools/alerts.py from alerts/*.md (docs/alerts.md): what each was made from, where it ends, its parts, and the most of an alert's real tones in it, which stays near none."


def save(where, made):
    with open(os.path.join(where, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump({'note': NOTE, 'alerts': made}, f, ensure_ascii=False, indent=1)
        f.write('\n')


def listen(out):
    """Hears each recording that's new against its copy, as the stations' weather is heard (tools/weather/listen.py): the
    words heard that aren't the copy's are kept with it (off), for a person to go through."""
    sys.path.insert(0, os.path.join(HERE, 'weather'))
    from listen import MODEL, REVISION, alike, decode, off
    from faster_whisper import WhisperModel
    where = os.path.join(out, 'audio', 'alerts')
    made, model = manifest(where), WhisperModel(MODEL, revision=REVISION, device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)
    for _, a, _ in every()[0]:
        e = made.get(a['id'])
        if e and 'off' not in e:
            heard = ' '.join(s.text for s in model.transcribe(decode(os.path.join(where, e['file'])), language='en', beam_size=5, condition_on_previous_text=False)[0])
            e['off'] = [x for x in off(' '.join(t for k, t in a['parts'] if k in ('announcer', 'computer')), heard) if not alike(*x)]
            print(f"{a['id']}: heard {heard}\n  otherwise: {e['off']}", flush=True)
    save(where, made)


def main():
    a = sys.argv[1:]
    if not a:
        alerts, bad = every()
        if bad:
            sys.exit('\n'.join(bad))
        print(len(alerts), 'alerts, their copy as it should be:', ', '.join(f"{x['id']} ({'weekly' if x['weekly'] else len(x['airs'])})" for _, x, _ in alerts))
    elif a[0] == 'record' and len(a) > 1:
        only = a[a.index('--only') + 1].split(',') if '--only' in a else ()
        record(a[1], only, '--again' in a)
    elif a[0] == 'listen' and len(a) == 2:
        listen(a[1])
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
