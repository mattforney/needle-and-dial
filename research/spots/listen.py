#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""What the spots picked for the breaks say, written down by a speech recognizer (audit A16, 22 Dec 2026).

The survey of 10 Dec 2026 (research/library/spots.json.gz) knows a commercial or an announcement by its item and its
file's name. Neither says whether it opens with a spoken slate ("Smokey Bear, thirty seconds"), is in Spanish, sends
people to one town's dealer or dates itself with a holiday, and nobody is going to sit through hundreds of them to find
out. So this plays each spot in research/spots/picks.json to a recognizer and prints its words, each stretch with the
second it starts and ends at, and the quiet stretches in its first ten seconds: a slate ends in one, so that's where
picks.json can start the spot instead (build.py).

The words go to the run's log and nowhere else: they are the advertisers', and nothing here needs them once a spot is
picked or left out. Telephone numbers are blotted even there.

    python3 research/spots/listen.py 2 6     # the second of six shares (library-survey.yml's spotwords_ parts)
    python3 research/spots/listen.py 2 6 WKLC-WV-Radio-Spots     # and of every spot in one of the survey's items, to pick from

The second is for a set whose files' names say little: WKLC's, 383 recordings of a West Virginia station's own commercials
of about 1999, half of them named "No title", which Matt gave KOTW's breaks on 10 Dec 2026 (its spotwklc_ parts).

Runs on GitHub's servers, which can reach the Archive and the recognizer's model. Needs ffmpeg and requirements/listen.txt.
"""
import gzip
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import archive  # noqa: E402

UA = 'radio-program-survey/1.0'
# Whisper small.en, distilled (MIT licence), as faster-whisper reads it, at one commit of its repository
MODEL, REVISION = 'Systran/faster-distil-whisper-small.en', 'ef77d90526ccd62cde3808ee70626a01e5cf83e4'
SR, PAUSE = 16000, 0.5
SHORT, LONG = 8, 125  # seconds: how long a spot runs (build.py)
OPENING, QUIET, SHORTEST = 10, 35, 0.25  # a spot's opening, in seconds; decibels under its loudest there; seconds
DIGIT = r'(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)'
PHONE = re.compile(r'(?<!\d)(?:\+?1[-. ,]{1,2})?(?:\(?\d{3}\)?[-. ,]{0,2})?\d{3}[-. ,]{1,2}\d{4}(?!\d)|(?<!\d)\d{7,11}(?!\d)|\b' + DIGIT + r'(?:[-, ]+' + DIGIT + r'){6,}\b', re.I)


def blot(text):
    return PHONE.sub('[number]', text)


def spots(item=None):
    """Every spot picked: its item, its file and its title; or every recording of an item of the survey's as long as a
    spot runs, picked or not."""
    if item:
        with gzip.open(os.path.join(os.path.dirname(HERE), 'library', 'spots.json.gz'), 'rt', encoding='utf-8') as f:
            read = [v['read'][item]['files'] for v in json.load(f)['kinds'].values() if item in v['read']]
        return [(item, x['name'], x['name'].rsplit('/', 1)[-1]) for x in read[0] if SHORT <= x['secs'] <= LONG and not x['private']]
    with open(os.path.join(HERE, 'picks.json'), encoding='utf-8') as f:
        return [(g['i'], e[0], e[1]) for g in json.load(f) for e in g['e']]


def audio(ident, name):
    """A recording as mono samples."""
    import numpy as np
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-user_agent', UA, '-i', archive.download_url(ident, name), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True, timeout=300)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def quiet(x):
    """The quiet stretches of a spot's opening, [start, end] in seconds."""
    import numpy as np
    n = SR // 50
    loud = [float(np.sqrt(np.mean(x[i:i + n] ** 2))) for i in range(0, min(len(x), OPENING * SR) - n + 1, n)]
    floor, out, at = max(loud, default=0) * 10 ** (-QUIET / 20), [], None
    for i, v in enumerate([*loud, 1.0]):
        if v < floor:
            at = i if at is None else at
        elif at is not None:
            if (i - at) / 50 >= SHORTEST:
                out.append([at / 50, i / 50])
            at = None
    return out


def main(k, of, item=None):
    from faster_whisper import WhisperModel
    model = WhisperModel(MODEL, revision=REVISION, device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)
    todo, t0, missed = spots(item)[k - 1::of], time.time(), 0
    for ident, name, title in todo:
        try:
            x = audio(ident, name)
            said, _ = model.transcribe(x, language='en', beam_size=1, condition_on_previous_text=False)
            words = ' '.join(f'[{s.start:.1f}-{s.end:.1f}] {blot(s.text.strip())}' for s in said)
            still = ' '.join(f'{a:.2f}-{b:.2f}' for a, b in quiet(x)) or 'none'
            print(f'## {ident} | {name} | {title} | {len(x) / SR:.1f} s | quiet {still} | {words}', flush=True)
        except Exception as e:  # noqa: BLE001  (a file gone, or one that won't decode: say so and go on)
            missed += 1
            print(f'## {ident} | {name} | {title} | not heard: {type(e).__name__}: {str(e)[:120]}', flush=True)
        time.sleep(PAUSE)
    print(f'{len(todo) - missed} of {len(todo)} heard in {time.time() - t0:.0f} s', flush=True)
    if missed > len(todo) / 2:
        sys.exit('most of them not heard')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4) or not all(a.isdigit() for a in sys.argv[1:3]) or not 1 <= int(sys.argv[1]) <= int(sys.argv[2]):
        sys.exit('which share, and of how many? listen.py 2 6 [ITEM]')
    main(int(sys.argv[1]), int(sys.argv[2]), *sys.argv[3:])
