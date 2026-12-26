#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Records each station's announcements (tools/voices/scripts.txt) in its chosen Kokoro voice.

One MP3 per line, levelled to the programs' loudness (-20 LUFS, peaks under -2 dBTP) so an ID sits at
the same level as what's around it, and a manifest with each line's text, kind, file and length, and where
its voice starts and ends (the page fits a line to its station break by where the voice ends). Runs in
a GitHub Action (.github/workflows/voice-package.yml), which can reach Kokoro's weights on Hugging Face: at the
commit tools/voices/model.py pins (audit D2), and each new take records what made it.

Approved takes (audio/announcements, with the text each was recorded from) are reused while a line's
station, voice and text are unchanged: Kokoro adds a little noise to every take, so a line recorded again
would not be the take that was approved. New lines are recorded with a seed from their voice and text,
so recording one again gives the same take.

  python3 tools/voices/package.py OUT_DIR [--only whodunit,tapers] [--speed 1.0]
  python3 tools/voices/package.py --check     # read and check the scripts only, no rendering
"""
import argparse, json, math, os, re, shutil, subprocess, sys, time, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
APPROVED = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'audio', 'announcements')
sys.path.insert(0, HERE)
from audition import SR, log, spoken, stations  # noqa: E402

LUFS, PEAK = -20.0, -2.0
PAD = 0.15  # seconds of silence kept before and after each recording
SCRIPTS = os.path.join(HERE, 'scripts.txt')
# The newscasts (Matt's calls of 10 Dec 2026, in the 840 doc), each read by its anchor in a block "== news KEY voice": not
# stations, so not in the station table. NND News Radio is the network both 840 stations carry; WEMP News and KOTW News are
# the stations' own, each with its weather read by its anchor. 'signs' is what a weather's close names: WEMP's the anchor
# and the station, KOTW's the station.
NEWS = {'nnd': {'name': 'NND News Radio', 'call': 'NND', 'anchor': 'Claire Whitmore'},
        'wempnews': {'name': 'WEMP News', 'call': 'WEMP', 'anchor': 'Joanna Sterling', 'signs': ('Joanna Sterling', 'News Talk eight-forty')},
        'kotwnews': {'name': 'KOTW News', 'call': 'KOTW', 'anchor': 'Dale Ostrander', 'signs': ('Hometown Radio, eight-forty, KOTW',)}}
HOURS = ['twelve', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven']
MINUTES = {'02': 'oh two', '04': 'oh four', '06': 'oh six', '31': 'thirty-one', '32': 'thirty-two', '34': 'thirty-four'}
TIMES = {'open': ('02', '31'), 'close': ('04', '32'), 'wxclose': ('06', '34')}  # WEMP News gives the time, Eastern, at these


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = [None, None, 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']


def said_year(year):
    """A year as an announcer says it: "nineteen seventy-seven", "two thousand five", "twenty-eleven", "twenty twenty-one"."""
    c, y = divmod(int(year), 100)
    two = ONES[y] if y < 20 else TENS[y // 10] + (f'-{ONES[y % 10]}' if y % 10 else '')
    if year[:3] == '200':
        return 'two thousand' + (f' {two}' if y else '')
    return f'nineteen {two}' if c == 19 else f"twenty{' ' if '-' in two else '-'}{two}"


def intro_problems(b):
    """What's wrong with a station's introductions, a town, a year and what's said after them, each recorded once and joined
    (src/engine/02-breaks.js introTake): a town's line stops at a comma, for the year to follow; a year's says its year in
    words and ends the sentence; and there's one for a show with no year ("aired archive")."""
    key, out = b['station']['key'], []
    of = {k: [L for L in b['lines'] if L['kind'] == k] for k in ('from', 'aired', 'after')}
    if any(of.values()) and not (of['from'] and any(L['name'] == 'archive' for L in of['aired'])):
        out.append(f'{key}: introductions need their towns ("from KEY:") and a line for a show with no year ("aired archive:")')
    out += [f"{key} {L['id']}: a town's line ends with a comma, for its year to follow" for L in of['from'] if not L['text'].endswith(',')]
    out += [f"{key} {L['id']}: ends the sentence, with a period" for L in of['aired'] + of['after'] if not L['text'].endswith('.')]
    out += [f"{key} {L['id']}: doesn't say its year, \"{said_year(L['name'])}\"" for L in of['aired']
            if L['name'] != 'archive' and not (re.fullmatch(r'(?:19|20)\d\d', L['name']) and L['text'].endswith(f" {said_year(L['name'])}."))]
    return out


def said_time(at):
    """A newscast's time, "702", as its anchor says it: "seven oh two"."""
    h, mm = int(at[:-2]), at[-2:]
    return f"{HOURS[h % 12]} {MINUTES[mm]}"


def news_problems(b):
    """What's wrong with a newscast's block: each open names the service and the anchor; each line with a time says it
    in words, and a newscast that gives the time has every half hour's opens, closes and weather closes, on a twelve-hour
    clock; its weather closes name who signs them."""
    S, n, out = b['station'], NEWS[b['station']['key']], []
    timed = {}
    for L in b['lines']:
        where = f"{S['key']} {L['id']}"
        if L['kind'] == 'open' and not (n['name'] in L['text'] and n['anchor'] in L['text']):
            out.append(f"{where}: an open names the service and its anchor (\"{n['name']}\", \"{n['anchor']}\")")
        if L.get('at'):
            timed.setdefault(L['kind'], set()).add(L['at'])
            if L['at'][-2:] not in MINUTES or not 1 <= int(L['at'][:-2]) <= 12:
                out.append(f"{where}: a time on a twelve-hour clock, at :02, :04, :06, :31, :32 or :34")
            elif said_time(L['at']) not in L['text']:
                out.append(f"{where}: doesn't say its time, \"{said_time(L['at'])}\"")
        missing = [x for x in n.get('signs', ()) if x not in L['text']] if L['kind'] == 'wxclose' else []
        if missing:
            out.append(f"{where}: the weather's close doesn't name {', '.join(missing)}")
    if timed:
        for kind, marks in TIMES.items():
            want = {f'{h}{mm}' for h in range(1, 13) for mm in marks}
            if timed.get(kind, set()) != want:
                out.append(f"{S['key']}: {kind} lines for every half hour, {len(want)}, not {len(timed.get(kind, ()))}")
    return out


def read_scripts(path=SCRIPTS):
    """Blocks of lines per station, checked against the rules at the top of scripts.txt: a known station
    and voice; every line giving the station's name and frequency; every legal ID also giving the call
    letters followed straight away by the city of license."""
    by_key = {S['key']: S for S in stations()}
    city, out, cur, problems, pron = None, [], None, [], {}
    for n, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('city:'):  # before the first station, the default; in a station's block, its own
            if cur:
                cur['city'] = line.split(':', 1)[1].strip()
            else:
                city = line.split(':', 1)[1].strip()
        elif line.startswith('pron:'):
            # "pron: Los Angeles /American/ /British/": the second is optional, for British voices. Before the
            # first station, for every station; in a station's block, for that station alone
            m = re.fullmatch(r"pron:\s*([\w'\u2019 -]+?)\s+/([^/]+)/(?:\s+/([^/]+)/)?", line)
            if m:
                (cur.setdefault('pron', {}) if cur else pron)[m.group(1)] = {'a': m.group(2), 'b': m.group(3) or m.group(2)}
            else:
                problems.append(f'line {n}: "{line}" should be "pron: Words /phonemes/" or "pron: Words /American/ /British/"')
        elif line.startswith('== news '):
            parts = line[8:].split()
            if len(parts) != 2 or parts[0] not in NEWS or not re.fullmatch(r'[ab][fm]_\w+', parts[1]):
                problems.append(f'line {n}: "{line}" should be "== news KEY voice", KEY one of {", ".join(NEWS)}')
                cur = None
                continue
            S = {'key': parts[0], 'band': '', 'f': '', 'call': NEWS[parts[0]]['call'], 'name': NEWS[parts[0]]['name'], 'fmt': 'news', 'say': ''}
            cur = {'station': S, 'voice': parts[1], 'freq': '', 'lines': [], 'news': True}
            out.append(cur)
        elif cur and cur.get('news') and re.match(r'(open|close|wxopen|wxclose)(?: \d{3,4})?:', line):  # a newscast's, at a time or not
            head, text = (x.strip() for x in line.split(':', 1))
            p = head.split()
            cur['lines'].append({'kind': p[0], **({'at': p[1]} if len(p) > 1 else {}), 'text': text})
        elif line.startswith('== '):
            parts = line[3:].split()
            if len(parts) < 3 or parts[0] not in by_key or not re.fullmatch(r'[ab][fm]_\w+', parts[1]):
                problems.append(f'line {n}: "{line}" should be "== station-key voice frequency"')
                cur = None
                continue
            cur = {'station': by_key[parts[0]], 'voice': parts[1], 'freq': ' '.join(parts[2:]), 'lines': []}
            out.append(cur)
        elif cur and re.match(r'(legal|sweeper|trouble|signon|signoff):', line):  # trouble: the please-stand-by; signon, signoff: a daytimer's, one each
            kind, text = (x.strip() for x in line.split(':', 1))
            cur['lines'].append({'kind': kind, 'text': text})
        elif cur and re.match(r'year [\w-]+:', line):  # a sweeper for one year's week only (the Jukebox plays a year a week)
            head, text = (x.strip() for x in line.split(':', 1))
            cur['lines'].append({'kind': 'sweeper', 'year': head.split()[1], 'text': text})
        elif cur and re.match(r'promo [a-z0-9-]+(?: (?:et|ct|mt|pt))?:', line):  # a promo, once per mainland zone if it names a time
            head, text = (x.strip() for x in line.split(':', 1))
            p = head.split()
            cur['lines'].append({'kind': 'promo', 'promo': p[1], **({'zone': p[2]} if len(p) > 2 else {}), 'text': text})
        elif cur and re.match(r'(opener|(?:name|from|aired|after) [a-z0-9-]+):', line):  # said before a promo (opener) or after one ending in a colon (name); an introduction's town, its year, and what's said after them
            head, text = (x.strip() for x in line.split(':', 1))
            p = head.split()
            cur['lines'].append({'kind': p[0], **({'name': p[1]} if len(p) > 1 else {}), 'text': text})
        else:
            problems.append(f'line {n}: not a station, a legal ID, a sweeper, a stand-by, a year\'s line, a promo, an opener, a name, an introduction\'s or a newscast\'s line: "{line}"')
    if not city:
        problems.append('no "city:" line')
    for b in out:
        b.setdefault('city', city)
        if b.get('news'):
            seen = set()
            for L in b['lines']:
                L['id'] = L['kind'] + (f"-{L['at']}" if L.get('at') else '')
                if L['id'] in seen:
                    problems.append(f"{b['station']['key']} {L['id']}: a second line with this id")
                seen.add(L['id'])
            problems += news_problems(b)
            continue
        S, k = b['station'], {'legal': 0, 'sweeper': 0}
        name = S['name'].replace('\u2019', "'").replace('/', ' ')  # WEMP's News/Talk is said News Talk
        seen, zones = set(), {}
        for L in b['lines']:
            if L.get('year'):
                L['id'] = f"year-{L['year']}"
            elif L['kind'] == 'promo':
                L['id'] = f"promo-{L['promo']}" + (f"-{L['zone']}" if L.get('zone') else '')
                zones.setdefault(L['promo'], []).append(L.get('zone'))
            elif L['kind'] == 'opener':
                L['id'] = 'opener'
            elif L['kind'] in ('name', 'from', 'aired', 'after'):
                L['id'] = f"{L['kind']}-{L['name']}"
            elif L['kind'] in ('trouble', 'signon', 'signoff'):
                L['id'] = L['kind']
            else:
                k[L['kind']] += 1
                L['id'] = f"{L['kind']}-{k[L['kind']]}"
            where = f"{S['key']} {L['id']}"
            if L['id'] in seen:
                problems.append(f'{where}: a second line with this id')
            seen.add(L['id'])
            if L['kind'] in ('opener', 'name', 'from', 'aired', 'after'):  # said beside a promo, which names the station, or before another town's show
                continue
            # A station named for its frequency (6925, a pirate) has no call letters or city of license: its top-of-hour
            # ID gives the name, which is the frequency, the way pirates identify; the frequency rule below covers both.
            pirate = S['name'] == S['call']
            if L['kind'] == 'legal' and not pirate and not re.search(rf"\b{S['call']} {re.escape(b['city'] or '')}\b", L['text']):
                problems.append(f"{where}: a legal ID needs \"{S['call']} {b['city']}\", the call letters followed by the city")
            if not pirate and name.lower() not in L['text'].replace('\u2019', "'").lower():  # "on the Jukebox" names The Jukebox
                problems.append(f"{where}: no station name (\"{name}\")")
            if b['freq'].lower() not in L['text'].lower():
                problems.append(f"{where}: no frequency (\"{b['freq']}\")")
        for p, zs in zones.items():  # a promo that names a time is read once for each mainland zone, Eastern's saying so
            if sorted(zs, key=str) != sorted(['et', 'ct', 'mt', 'pt']) and zs != [None]:
                problems.append(f"{S['key']} promo-{p}: either one line with no time in it, or one each for et, ct, mt and pt")
            elif zs != [None] and 'Eastern' not in next(L['text'] for L in b['lines'] if L.get('promo') == p and L.get('zone') == 'et'):
                problems.append(f"{S['key']} promo-{p}-et: the Eastern line should say \"Eastern\", for listeners outside the four zones")
        problems += intro_problems(b)
        if not k['legal']:
            problems.append(f"{S['key']}: no legal ID")
    read_scripts.pron = pron
    return city, out, problems


def say(text, call, pron=None, lang='a', others=False):
    """The text as the voice should read it: words with a set pronunciation (the scripts' "pron:" lines,
    in the voice's accent) in Kokoro's markup for one, and the call letters spelled out, as on the page's
    own IDs; any station's (others) in a line that names one from another town."""
    for words, ph in (pron or {}).items():
        text = re.sub(rf"(?<![\w\[])({re.escape(words)})(?![\w\]])", rf"[\1](/{ph[lang]}/)", text)
    return spoken(re.sub(r'\b[KW][A-Z]{2,3}\b' if others else rf'\b{call}\b', lambda m: ' '.join(m[0]), text))


def level(wav, mp3, rate='96k'):
    """Two-pass loudness normalisation to LUFS, as one fixed gain (linear), then MP3 (the news's at a lower rate:
    tools/news/record.py)."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', f'loudnorm=I={LUFS}:TP={PEAK}:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True, check=True)
    m = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    af = (f"loudnorm=I={LUFS}:TP={PEAK}:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']},aresample={SR}")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', af, '-ac', '1', '-c:a', 'libmp3lame', '-b:a', rate, mp3], check=True)
    return float(m['input_i'])


def voiced(mp3):
    """Where the voice is in a recording: [start, end], in seconds into the file, the first and the last
    5 ms whose peak is above -50 dBFS. Each take carries some silence at both ends."""
    import numpy as np
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.abs(np.frombuffer(pcm, dtype=np.int16).astype(np.float32)) / 32768
    w = SR // 200
    on = np.nonzero(x[:len(x) // w * w].reshape(-1, w).max(axis=1) > 10 ** (-50 / 20))[0]
    if not len(on):
        raise ValueError(f'{mp3}: no voice in it')
    return [math.floor(on[0] * w / SR * 100) / 100, math.ceil((on[-1] + 1) * w / SR * 100) / 100]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?')
    ap.add_argument('--only', default='')
    ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    city, blocks, problems = read_scripts()
    for b in blocks:
        log(f"{b['station']['call']} {b['city']}, {b['station']['name']}, {b['voice']}: {len(b['lines'])} lines")
    if problems:
        sys.exit('\n'.join(['scripts.txt:'] + problems))
    if a.check:
        return
    import numpy as np
    import soundfile as sf
    import torch
    from model import Kokoro
    try:
        approved = json.load(open(os.path.join(APPROVED, 'manifest.json'), encoding='utf-8'))
        # only approved takes, and only while the line would still be read the same way: its text, and
        # how that text is said (a "pron:" line changed since would make the take out of date)
        takes = {(st['key'], st['voice'], c['id'], c['spoken']): c for st in approved['stations'] for c in st['clips'] if c.get('approved') and c.get('spoken')}
    except FileNotFoundError:
        takes = {}
    only = set(filter(None, a.only.split(',')))
    kokoro, manifest, t0 = None, {'city': city, 'lufs': LUFS, 'speed': a.speed, 'stations': []}, time.time()
    for b in blocks:
        S, v = b['station'], b['voice']
        if only and S['key'] not in only:
            continue
        lang = v[0]
        os.makedirs(os.path.join(a.out, S['key']), exist_ok=True)
        clips = []
        for L in b['lines']:
            L['spoken'] = say(L['text'], S['call'], {**read_scripts.pron, **b.get('pron', {})}, lang, L['kind'] == 'from')
            kept = takes.get((S['key'], v, L['id'], L['spoken']))
            if kept and a.speed == 1.0:
                rel = f"{S['key']}/{L['id']}.mp3"
                shutil.copy2(os.path.join(APPROVED, kept['file']), os.path.join(a.out, rel))
                clips.append({**L, 'file': rel, 'seconds': kept['seconds'], 'voice': voiced(os.path.join(a.out, rel)), 'take': 'approved', **({'made': kept['made']} if kept.get('made') else {})})
                log(f"  {S['call']} {L['id']}: the approved take")
                continue
            torch.manual_seed(zlib.crc32(f"{v}|{L['text']}".encode()))
            if kokoro is None:  # the model, once a line needs recording (all approved: none needed)
                kokoro = Kokoro()
            parts, ps = [], []
            for r in kokoro.pipeline(lang)(L['spoken'], voice=kokoro.voice(v), speed=a.speed):
                if r.audio is not None:
                    parts.append(r.audio.detach().cpu().numpy() if hasattr(r.audio, 'detach') else np.asarray(r.audio))
                ps.append(r.phonemes)
            pad = np.zeros(int(PAD * SR), dtype=np.float32)
            audio = np.concatenate([pad, *parts, pad])
            wav, rel = os.path.join(a.out, S['key'], L['id'] + '.wav'), f"{S['key']}/{L['id']}.mp3"
            sf.write(wav, audio, SR)
            raw = level(wav, os.path.join(a.out, rel))
            os.remove(wav)
            clips.append({**L, 'file': rel, 'seconds': round(len(audio) / SR, 2), 'voice': voiced(os.path.join(a.out, rel)), 'raw_lufs': round(raw, 1), 'phonemes': ' '.join(ps), 'take': 'new', 'made': kokoro.made})
            log(f"  {S['call']} {L['id']}: {len(audio) / SR:.1f} s, {raw:.1f} LUFS before levelling · {' '.join(ps)}")
        manifest['stations'].append({'key': S['key'], 'call': S['call'], 'name': S['name'], 'band': S['band'], 'f': S['f'], 'fmt': S['fmt'], 'voice': v, 'freq': b['freq'], 'city': b['city'], 'clips': clips})
    with open(os.path.join(a.out, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    log(f'done in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
