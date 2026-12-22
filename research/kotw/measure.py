#!/usr/bin/env python3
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
  - heard by the speech recognizer (listen.py), of which only when each sentence was said is kept, never what: say has
    [from, to, words, letters, clock] for each, the number of its words, a letter for each kind of thing it says (KINDS),
    and the time it gives where it gives one, in minutes after twelve.
The words go to the run's log and nowhere else, as listen.py's do: each sentence with a letter, and the first of each
minute, telephone numbers blotted. Times are seconds into the file. research/library/kotwclocks_<n>.json.gz has the rest.

  python3 research/kotw/measure.py N [--sample FILE] [--local DIR] [--out DIR]

--local DIR reads each file from DIR/<item>/<file> instead of the Archive (a test's). Needs ffmpeg and
requirements/listen.txt.
"""
import argparse
import gzip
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
import clocks  # noqa: E402  (WEMP's measurements)
import listen  # noqa: E402  (the recognizer)

clocks.UA = listen.UA
SHOWN = 16  # words of a sentence in the log
COARSE = {'lv': 2, 'lef': 5, 'chg': 10}  # what each second's figures are rounded to: decibels, percent and percent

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
    # Goodbye
    'g': re.compile(r"\bsee you (?:next|tomorrow|monday|again|then)\b|\b(?:until|till) (?:next|tomorrow)\b|\bso long\b|\bgood ?-?bye\b|\bsigning off\b"
                    r"|\bhave a (?:great|good|wonderful|nice|blessed) (?:day|weekend|week|one|afternoon|morning)\b"
                    r"|\bthat'?s (?:our|the|it for|all for) (?:the )?(?:show|today|time)", re.I),
}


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


def hear(listener, path, secs, start=0, stop=None):
    """What's said in a file from start to stop: each sentence's [from, to, words, letters, clock], and its line for the log."""
    stamp = lambda t: f'{int(t // 60)}:{int(t % 60):02d}'  # noqa: E731
    end, minute = min(secs, stop or secs), -1
    for at in range(int(start), int(end), listen.CHUNK):
        said, _ = listener.model.transcribe(listen.audio('', path, at, min(listen.CHUNK, end - at)), language='en', beam_size=1, condition_on_previous_text=False, vad_filter=True)
        for s in said:
            a, b, text = at + s.start, at + s.end, listen.blot(s.text.strip())
            kinds, clock = letters(text), clock_of(text)
            line = None
            if kinds or clock is not None or int(a // 60) > minute:
                line = f"[{stamp(a)} {kinds or '-'}{'' if clock is None else f' {clock // 60 or 12}:{clock % 60:02d}'}] {' '.join(text.split()[:SHOWN])}"
            minute = max(minute, int(a // 60))
            yield [round(a, 1), round(b, 1), len(text.split()), kinds] + ([] if clock is None else [clock]), line


def measure(files, listener=None, local=None):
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
                rec['lv'], rec['lef'] = clocks.per_second(x)
                rec['chg'], rec['sil'] = clocks.change(x), clocks.silences(clocks.levels(x))
                for k, n in COARSE.items():
                    rec[k] = [round(v / n) * n for v in rec[k]]
                fp, q = clocks.fingerprint(x)
                del x
                t1, rec['say'] = time.time(), []
                if listener:
                    for said, line in hear(listener, path, rec['secs'], s.get('from', 0), s.get('to')):
                        rec['say'].append(said)
                        if line:
                            print(line, flush=True)
                print(f"-- {rec['secs']:.0f} s: measured in {t1 - t0:.0f} s, heard in {time.time() - t1:.0f} s", flush=True)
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
    ap.add_argument('--local', help='read the files from here, not the Archive')
    ap.add_argument('--out', default=os.path.join(ROOT, 'research', 'library'))
    a = ap.parse_args()
    with open(a.sample, encoding='utf-8') as f:
        groups = json.load(f)['groups']
    if not 1 <= a.group <= len(groups):
        print(f'the sample has {len(groups)} groups: nothing to measure in {a.group}')
        return
    files, found = measure(groups[a.group - 1]['files'], listen.Listener(), a.local)
    os.makedirs(a.out, exist_ok=True)
    with gzip.open(os.path.join(a.out, f'kotwclocks_{a.group}.json.gz'), 'wt', encoding='utf-8') as f:
        json.dump({'group': groups[a.group - 1]['name'], 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'files': files, 'clusters': found}, f, ensure_ascii=False, separators=(',', ':'))
    print(f"\n{sum('error' not in x for x in files)} of {len(files)} measured, {len(found)} stretches that recur", flush=True)


if __name__ == '__main__':
    main()
