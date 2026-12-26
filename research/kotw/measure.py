#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""KOTW's recordings measured for its clocks: where each show took its own breaks, and where it may stop for KOTW's.

KOTW plays other small stations' shows, and every hour of its own has its news, commercials and weather (Matt's calls of
11 Dec 2026), so a recording is cut where its own breaks were and plays around KOTW's. He can't hear them all to say where
(his calls of 11 and 18 Dec), so this measures them, and the drafter (tools/kotw_week.py) lays each out from what's here.

Run on GitHub's servers, which can reach the Archive (the library survey's kotwclocks_<n> parts): the recordings of
group n in clocks_sample.json, one station's as far as they fit, each downloaded once and
  - measured as WEMP's shows are (research/wemp/clocks.py, whose names these are): its level and low-energy rate each
    second (lv, lef), how much what's playing changes (chg), its silences (sil), and what in it recurs in the group's
    other recordings or later in itself (rec): a commercial that ran all week, a jingle, a show's theme. The seconds'
    figures are rounded (COARSE), which halves the file: a week is some 70 hours;
  - marked, so the radio can play a stretch of it by its bytes, on its second in every browser (by: tools/mp3_marks.py);
  - for its songs, compared over a longer stretch: how unlike the 12 seconds before each second are to the 12 from it, in
    their sound (mix, chg's measure) and in their notes (key), whole percent. A song's own verses and solos are in one
    key, played by one band; the next song seldom is both;
  - told apart, each second by what it sounds like, speech, singing or music, in hundredths (like: listen.py's Namer; from
    24 Dec 2026): the music a host goes to a break over, under his voice too, which the low-energy rate can't tell;
  - heard by the speech recognizer (listen.py), of which only when each sentence was said is kept, never what: say has
    [from, to, words, letters, clock] for each: when its first word starts, the quietest moment between its last word and
    the next sentence's first, where a show can stop after it; the number of its words; a letter for each kind of thing
    it says (KINDS) and how it stands to its neighbours (ASKS, UNDONE, GOES_ON); and the time it gives where it gives
    one, in minutes after twelve. how has [the pause after it in seconds, how sure the recognizer was of its words in
    percent, its mark] for each: it's surer of talk than of singing; and two sentences with the same words have the same
    mark (mark()), so a commercial that ran on another day is known by them, whatever group that day was measured in.
The words go to the run's log and nowhere else, as listen.py's do: each sentence with a letter, and the first of each
minute, telephone numbers blotted. Times are seconds into the file. research/library/kotwclocks_<n>.json.gz has the rest.

  python3 research/kotw/measure.py N [--sample FILE] [--as NAME] [--more] [--local DIR] [--out DIR]

WEMP's recordings are listened through by it too, for where their hosts go to a break and come back (24 Dec 2026):
--sample research/wemp/talk_sample.json --as wemptalk, for research/library/wemptalk_<n>.json.gz. --local DIR reads each
file from DIR/<item>/<file> instead of the Archive (a test's). Needs ffmpeg and requirements/listen.txt.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), 'wemp'))
sys.path.insert(2, os.path.join(ROOT, 'tools'))
import clocks  # noqa: E402  (WEMP's measurements)
import listen  # noqa: E402  (the recognizer)
import mp3_marks  # noqa: E402  (which byte each half minute starts at)

clocks.UA = listen.UA
SHOWN = 16  # words of a sentence in the log
COARSE = {'lv': 2, 'lef': 5, 'chg': 10, 'mix': 5, 'key': 5, 'like': 5}  # what each second's figures are rounded to: decibels, and percent
WIDE = 12  # seconds compared either side of each for mix and key
NOTES = (200, 2000)  # the notes compared, in hertz

NUM = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve'.split())}
MINS = {**NUM, 'fifteen': 15, 'quarter': 15, 'a quarter': 15, 'twenty': 20, 'twenty-five': 25, 'twenty five': 25, 'half': 30}
_hour = r'(1[0-2]|[1-9]|' + '|'.join(list(NUM)[1:]) + r')'
_mins = r'([1-5]?\d|' + '|'.join(sorted(MINS, key=len, reverse=True)) + r')'
CLOCKS = (  # the ways a host gives the time
    re.compile(r'\b(1[0-2]|[1-9])[:.]([0-5]\d)\b'),
    re.compile(r"\b(?:it'?s|it is|time is|time now|now|right at|about|at|and) (1[0-2]|[1-9])([0-5]\d)\b(?![,.]?\d)", re.I),
    re.compile(_mins + r'(?: minutes?)? (after|past|before|till|til|to|until) ' + _hour + r'\b', re.I),
    re.compile(_hour + r" o'?clock\b", re.I),
)

# What a sentence is, by its words: the letters kept for it.
KINDS = {
    # The show is going to a break
    'b': re.compile(r"\b(?:tak(?:e|ing)|took|need|got|go|going|gonna|time for|pause|headed|head|slip|get)\b[^.?!]{0,40}\bbreak\b"
                    r"|\b(?:be|come|coming|comes?) (?:right |straight )?back\b|\b(?:right|straight) back\b|\bback (?:in (?:a|just)|shortly|soon)\b"
                    r"|\b(?:hear|words?|messages?) from (?:our|some|one|a|the|these)\b|\bstay (?:tuned|with us|right there|where you)"
                    r"|\bdon'?t (?:you )?go (?:away|anywhere)|\bstick around|\bpay (?:some|the|a few) bills"
                    r"|\b(?:more|continue|return)\b[^.?!]{0,30}\bafter (?:this|these|the break)", re.I),
    # It's back from one
    'r': re.compile(r"\bwelcome back|\b(?:we'?re|we are|i'?m|and|now) back\b(?! (?:and forth|then|home|when))"
                    r"|\bback (?:in )?(?:with (?:more|us|you|our)|to (?:more|our|the show|the program|good morning)|on (?:the|our)|here (?:on|at|with|in)|at (?:our|the)|in (?:our|the studio|we))\b"
                    r"|\byou'?re (?:listening|tuned) (?:to|in)|\bthanks for (?:joining|listening|tuning)|\bgood morning,? clark", re.I),
    # Hello, as a host coming back says, and to every caller
    'h': re.compile(r"\bgood (?:morning|afternoon|evening)\b(?!,? clark)|\bhello\b|\byou'?re on (?:the|with)\b", re.I),
    # A commercial's words
    'a': re.compile(r"\[number\]|\bdot ?com\b|\w\.(?:com|org|net)\b|\bwww\b|\blocated\b|\bopen (?:monday|daily|seven|tuesday|24|every)"
                    r"|\b(?:call|visit|stop by|stop in|come (?:see|by|in|on))\b[^.?!]{0,30}\b(?:today|us|our|at|now)\b"
                    r"|\bfree (?:estimate|delivery|quote|checking|inspection|consultation|installation)|(?:\bpercent|%) off\b|\bfinancing\b|\bfdic\b"
                    r"|\bequal (?:housing|opportunity)|\bpaid (?:for|political)|\b(?:locally|family)[- ]owned|\bsince (?:19|20)\d\d"
                    r"|\b(?:savings?|discounts?|warranty|guaranteed?|insurance|dealership|showroom|specials)\b|\b(?:special|low|lowest|great) prices?\b"
                    r"|\bbrought to you\b|\bsponsor|\$\d|\bhighway \d+|\b\d+ [A-Z]\w+ (?:street|avenue|road|drive|boulevard|highway|parkway)\b", re.I),
    # A newscast's
    'n': re.compile(r"\b(?:abc|cbs|nbc|fox|cnn|ap|usa|srn|tennessee|alabama|oregon) (?:radio )?(?:news|network|radio)\b|\bnews ?radio\b|\bnewsroom\b"
                    r"|\btop stor(?:y|ies)\b|\bin the news\b|\bheadlines\b|\bnewscast\b|\bnews (?:time|update|break)\b"
                    r"|\bi'?m [A-Z]\w+ [A-Z]\w+,? (?:abc|cbs|nbc|fox|cnn|ap)\b", re.I),
    # A forecast's
    'w': re.compile(r"\bforecast\b|\bhighs?(?: today| tomorrow)? (?:near|of|in|around|will|about)\b|\blows?(?: tonight)? (?:near|of|in|around|about)\b"
                    r"|(?:\bpercent|%) chance\b|\bchance of (?:rain|snow|showers|thunder)|\b(?:partly|mostly) (?:cloudy|sunny)\b|\bdegrees\b|\bwind chill\b", re.I),
    # An office or an election: interviews with politicians stay out (tools/kotw_shows.py)
    'o': re.compile(r"\bmayor\b|\bsenat(?:e|or)\b|\bcongress|\bgovernor\b|\blawmaker|\blegislat|\bstate (?:house|rep\b|representative)|\brepresentative[- ]elect|\bsupervisors?\b(?! of)"
                    r"|\b(?:county|city) (?:board|commission|council)|\bcommissioners?\b|\bcouncil ?(?:man|woman|member|person)|\balder(?:man|woman)|\bsheriff\b|\bcandidate|\belect(?:ed|ion|ions)\b"
                    r"|\bcampaign(?:ed|ing| trail)|\b(?:my|his|her|your|their|political|presidential|election) campaign"
                    r"|\brepublican|\bdemocrat|\bconservatives?\b|\bliberals?\b|\bcaucus|\bballot|\bvoters?\b|\bvote for\b|\bpolitic", re.I),
    # Goodbye
    'g': re.compile(r"\bsee you (?:next|tomorrow|monday|again|then)\b|\b(?:until|till) (?:next|tomorrow)\b|\bso long\b|\bgood ?-?bye\b|\bsigning off\b"
                    r"|\bhave a (?:great|good|wonderful|nice|blessed) (?:day|weekend|week|one|afternoon|morning)\b"
                    r"|\bthat'?s (?:our|the|it for|all for) (?:the )?(?:show|today|time)", re.I),
}

# How a sentence stands to its neighbours: a question, whose answer comes next; one that isn't over where the recognizer
# broke it off, or that the next goes on from in the same breath; and one that goes on from the one before it.
ASKS, UNDONE, GOES_ON = 'q', 'u', 'c'
GOING_ON = re.compile(r"(?:and|but|or|so|because|'?cause|which|who|that'?s|then|yeah|yes|yep|no|right|well|exactly|uh|um|oh|okay|absolutely|sure)\b", re.I)


def clock_of(text):
    """The time a sentence gives, in minutes after twelve (0 to 719); None if it gives none."""
    num = lambda w, t: int(w) if w.isdigit() else t[w.lower()]  # noqa: E731
    for k, rx in enumerate(CLOCKS):
        m = rx.search(text)
        if not m:
            continue
        if k < 2:
            return int(m[1]) % 12 * 60 + int(m[2])
        if k == 2:
            x, h = num(m[1], MINS), num(m[3], NUM) % 12 * 60
            return (h + (x if m[2].lower() in ('after', 'past') else -x)) % 720
        return num(m[1], NUM) % 12 * 60
    return None


def letters(text):
    return ''.join(k for k, rx in KINDS.items() if rx.search(text))


def mark(text, run=4):
    """A sentence's mark, from 1 to 16 million, 0 for one of under four words: the least of the numbers its runs of four
    words make, so most sentences heard twice have the same one, a word or two misheard in one or not."""
    words = re.sub(r"[^a-z0-9 ]", '', text.lower()).split()
    return min((int(hashlib.blake2b(' '.join(words[k:k + run]).encode(), digest_size=3).hexdigest(), 16) or 1 for k in range(len(words) - run + 1)), default=0)


def quietest(lev, a, b):
    """The quietest moment from a to b, seconds, by the level of each tenth of one (clocks.levels)."""
    i, j = max(1, int(a * 10)), min(len(lev) - 1, int(b * 10) + 1)
    if j <= i:
        return a
    near = [lev[k - 1] + 2 * lev[k] + lev[k + 1] for k in range(i, j)]
    return (i + int(np.argmin(near))) / 10 + 0.05


def unlike(x, w=WIDE):
    """How unlike the w seconds before each second are to the w from it, whole percent: (in their sound, in their notes),
    1 less the correlation of the two stretches' means. Their sound is clocks.change's, the shape of the spectrum; their
    notes are how the energy of each quarter second falls on the scale's twelve, whatever the octave."""
    n, per = len(x) // clocks.SR, 4
    if n < 2 * w + 1:
        return [0] * n, [0] * n
    frame = clocks.SR // per
    X, win = x[:n * clocks.SR].reshape(n * per, frame), np.hanning(frame).astype(np.float32)
    hz = np.arange(clocks.CHG_NFFT // 2 + 1) * clocks.SR / clocks.CHG_NFFT
    bins = np.nonzero((hz >= NOTES[0]) & (hz <= NOTES[1]))[0]
    note = np.round(12 * np.log2(hz[bins] / 440)).astype(int) % 12
    onto = np.zeros((len(bins), 12), np.float32)
    onto[np.arange(len(bins)), note] = 1
    sound, notes = np.empty((len(X), len(clocks.CHG_EDGES) - 1)), np.empty((len(X), 12))
    for a in range(0, len(X), 4096):
        P = np.abs(np.fft.rfft(X[a:a + 4096] * win, clocks.CHG_NFFT)) ** 2
        c = np.cumsum(P, axis=1)
        sound[a:a + 4096] = np.log10(c[:, clocks.CHG_EDGES[1:] - 1] - c[:, clocks.CHG_EDGES[:-1] - 1] + 1e-9)
        q = P[:, bins] @ onto
        notes[a:a + 4096] = q / (q.sum(1, keepdims=True) + 1e-9)
    out, t = [], np.arange(w, n - w + 1)
    for F in (sound - sound.mean(1, keepdims=True), notes):
        C = np.vstack([np.zeros(F.shape[1]), np.cumsum(F.reshape(n, per, -1).mean(1), axis=0)])
        A, B = C[t] - C[t - w], C[t + w] - C[t]
        A, B = A - A.mean(1, keepdims=True), B - B.mean(1, keepdims=True)
        v = np.zeros(n + 1)
        v[t] = 100 * (1 - (A * B).sum(1) / (np.sqrt((A * A).sum(1) * (B * B).sum(1)) + 1e-12))
        out.append(np.round(v[:n]).astype(int).tolist())
    return tuple(out)


def voiced(x, every=60, lap=3):
    """The stretches of a sound with a voice in them, [from, to, from, to, ...] in seconds, by the recognizer's own
    detector, started afresh each minute: run on through ten, it stops hearing the talk that comes after a few of music."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    found, every, lap = [], every * listen.SR, lap * listen.SR
    for at in range(0, len(x), every):
        for s in get_speech_timestamps(x[max(0, at - lap):at + every], VadOptions(min_speech_duration_ms=200)):
            a, b = (max(0, at - lap) + v for v in (s['start'], s['end']))
            if found and a - found[-1][1] <= 2 * listen.SR:
                found[-1] = [min(a, found[-1][0]), max(b, found[-1][1])]
            else:
                found.append([a, b])
    return [round(v / listen.SR, 2) for f in found for v in f]


def told(model, x, voices, least=30):
    """What's said in the voiced stretches of a sound, sentence by sentence (listen.sentences). The recognizer fails outright
    where it thinks it has heard words in a scrap too short to time them (one of WKAC's hours, 25 Dec 2026): then each half
    is heard by itself, down to `least` seconds, and only the piece with the scrap in it goes unheard."""
    try:
        return listen.sentences(model.transcribe(x, language='en', beam_size=1, condition_on_previous_text=False, clip_timestamps=voices, word_timestamps=True)[0])
    except IndexError:
        half, middle = len(voices) // 4 * 2, round(sum(voices[:2]) / 2, 2)
        if half:
            return told(model, x, voices[:half]) + told(model, x, voices[half:])
        return told(model, x, [voices[0], middle]) + told(model, x, [middle, voices[1]]) if voices[1] - voices[0] > least else []


def hear(listener, path, secs, lev, start=0, stop=None):
    """What's said in a file from start to stop: each sentence's [from, to, words, letters, clock], how it was said, and its
    line for the log."""
    stamp = lambda t: f'{int(t // 60)}:{int(t % 60):02d}'  # noqa: E731
    end, minute = min(secs, stop or secs), -1
    for at in range(int(start), int(end), listen.CHUNK):
        x = listen.audio('', path, at, min(listen.CHUNK, end - at))
        voices = voiced(x)
        if not voices:
            continue
        said = told(listener.model, x, voices)
        for k, (a, b, text, sure, over) in enumerate(said):
            text, then = listen.blot(text), said[k + 1] if k + 1 < len(said) else None
            pause = min(9.9, max(0.0, then[0] - b if then else min(listen.CHUNK, end - at) - b))
            a, b = at + a, at + b
            kinds, clock = letters(text), clock_of(text)
            line = None
            if kinds or clock is not None or int(a // 60) > minute:
                line = f"[{stamp(a)} {kinds or '-'}{'' if clock is None else f' {clock // 60 or 12}:{clock % 60:02d}'}] {' '.join(text.split()[:SHOWN])}"
            minute = max(minute, int(a // 60))
            kinds += (ASKS if text.endswith('?') else '') + ('' if over else UNDONE) + (GOES_ON if GOING_ON.match(text) or not text[:1].isupper() else '')
            yield ([round(a, 1), round(quietest(lev, b - 0.1, b + min(pause, 1.5) + 0.1), 1), len(text.split()), kinds] + ([] if clock is None else [clock]),
                   [round(pause, 1), round(100 * sure), mark(text)], line)


def like(namer, path, secs):
    """What each second of a file sounds like, speech, singing and music, in hundredths, a list for each."""
    parts = [namer.seconds(listen.audio('', path, at, min(listen.CHUNK, secs - at))) for at in range(0, int(secs), listen.CHUNK)]
    return [[round(v / COARSE['like']) * COARSE['like'] for part in parts for v in part[k]] for k in range(len(listen.KINDS))]


def measure(files, listener=None, local=None, namer=None):
    """The group's recordings measured, and the recurrences' clusters."""
    out, fps, quiet = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        for n, s in enumerate(files):
            rec, t0 = {k: s[k] for k in ('sh', 'dt', 'i', 'f') if k in s}, time.time()
            print(f"\n## {n + 1}/{len(files)} {s['sh']} {s.get('dt') or ''} | {s['i']} | {s['f']}", flush=True)
            try:
                path = os.path.join(local, s['i'], s['f']) if local else os.path.join(tmp, 'f')
                if not local:
                    clocks.download(s['i'], s['f'], path)
                x = clocks.decode(path)
                rec['secs'] = round(len(x) / clocks.SR, 1)
                rec['by'], marks = mp3_marks.marked(path)
                rec['lv'], rec['lef'] = clocks.per_second(x)
                lev = clocks.levels(x)
                rec['chg'], rec['sil'] = clocks.change(x), clocks.silences(lev)
                rec['mix'], rec['key'] = unlike(x)
                for k, n in COARSE.items():
                    if k in rec:
                        rec[k] = [round(v / n) * n for v in rec[k]]
                fp, q = clocks.fingerprint(x)
                del x
                if namer:
                    rec['like'] = like(namer, path, rec['secs'])
                t1, rec['say'], rec['how'] = time.time(), [], []
                if listener:
                    for said, how, line in hear(listener, path, rec['secs'], lev, s.get('from', 0), s.get('to')):
                        rec['say'].append(said)
                        rec['how'].append(how)
                        if line:
                            print(line, flush=True)
                print(f"-- {rec['secs']:.0f} s: measured in {t1 - t0:.0f} s, heard in {time.time() - t1:.0f} s; {marks}", flush=True)
            except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError, RuntimeError) as e:
                rec['error'] = f'{type(e).__name__}: {str(e)[:200]}'
                fp, q = np.zeros(0, np.uint32), np.zeros(0, bool)
                print(f"-- not measured: {rec['error']}", flush=True)
            fps.append(fp)
            quiet.append(q)
            out.append(rec)
    recur, clusters = clocks.recurrences(fps, quiet)
    for i, x in enumerate(out):
        if 'error' not in x:
            x['rec'] = recur.get(i, [])
    return out, {str(c): v for c, v in sorted(clusters.items())}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('group', type=int, help='the group of the sample, from 1')
    ap.add_argument('--sample', default=os.path.join(HERE, 'clocks_sample.json'))
    ap.add_argument('--as', dest='name', default='kotwclocks', help="what the measurements' file is called, before the group's number")
    ap.add_argument('--more', action='store_true', help='add to a group already heard what its measurements lack, and hear it again only if some of it was not')
    ap.add_argument('--local', help='read the files from here, not the Archive')
    ap.add_argument('--out', default=os.path.join(ROOT, 'research', 'library'))
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        groups = json.load(f)['groups']
    if not 1 <= a.group <= len(groups):
        print(f'the sample has {len(groups)} groups: nothing to measure in {a.group}')
        return
    group, path, kept = groups[a.group - 1]['files'], os.path.join(a.out, f'{a.name}_{a.group}.json.gz'), None
    if a.more and os.path.exists(path):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            kept = json.load(f)
        if [(x['i'], x['f']) for x in kept['files']] != [(x['i'], x['f']) for x in group] or any('say' not in x for x in kept['files']):
            kept = None  # another group's, or one not all of it heard
    if kept:
        files, found = kept['files'], kept['clusters']
        for x in files:
            if 'like' not in x:
                with tempfile.TemporaryDirectory() as tmp:
                    clocks.download(x['i'], x['f'], os.path.join(tmp, 'f'))
                    x['like'] = like(listen.Namer(), os.path.join(tmp, 'f'), x['secs'])
                print(f"## {x['i']} | {x['f']}: what each second sounds like, added", flush=True)
    else:
        files, found = measure(group, listen.Listener(), a.local, listen.Namer())
    os.makedirs(a.out, exist_ok=True)
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        json.dump({'group': groups[a.group - 1]['name'], 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'files': files, 'clusters': found}, f, ensure_ascii=False, separators=(',', ':'))
    print(f"\n{sum('error' not in x for x in files)} of {len(files)} measured, {len(found)} stretches that recur", flush=True)


if __name__ == '__main__':
    main()
