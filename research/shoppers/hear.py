#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""What's on the shops' tapes: every recording of stores.py's list heard from start to end by a computer.

Most of them are an hour of songs without a word. So this takes each one down as sound, and writes out only what is spoken
on it: Kmart's announcements, a radio station's announcers, a store's own commercials. Of each recording it keeps:

  - how long it really is, and the seconds its sound starts and ends at;
  - how loud every five seconds of it are ('curve'), by which two copies of one tape know each other, whatever they're
    called (copies.py);
  - where there's nothing on it for a while ('dead');
  - the pauses between its songs ('gaps'), where the station can say its name, and where a tape of half a day is cut;
  - the stretches where somebody speaks ('spoken'), which the station's name must keep clear of, and how much of it is
    voices at all, sung or spoken ('voices');
  - how much like Christmas it sounds, every five minutes ('cheer'): December's tapes are for December;
  - where an emergency alert's own tones are on it ('alert'), which a station may not play, not even an old test's
    (docs/alerts.md).

Voice detection finds the voices, and YAMNet, which names what a second sounds like, tells the spoken from the sung. Only the
spoken go to the speech recognizer, and their words to the run's log, for reading, and nowhere else. Telephone numbers are
blotted even there.

    python3 research/shoppers/hear.py 2 24     # the second of 24 shares (library-survey.yml's shoppers_heard_ parts)
    python3 research/shoppers/hear.py try      # a short one of each kind, to see that it works (shoppers_heard_try)
    python3 research/shoppers/hear.py          # what the shares found goes into heard.json.gz

Runs on GitHub's servers, which can reach the recognizer's model: a share takes an hour or so. Each file is fetched whole,
once. Needs ffmpeg, curl and requirements/listen.txt.
"""
import concurrent.futures
import glob
import gzip
import heapq
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'kotw'))
import listen as ears  # noqa: E402  (the recognizer, and what names a sound)
import stores  # noqa: E402

SR, library = ears.SR, ears.library
# Whisper large-v3-turbo (MIT licence), which knows 99 languages (a few tapes are in Spanish or French), as faster-whisper reads it
MODEL, REVISION = 'mobiuslabsgmbh/faster-whisper-large-v3-turbo', '0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'
HEARD = os.path.join(HERE, 'heard.json.gz')
AHEAD = 2  # files fetched while another is heard
LONGEST = 4.4 * 3600  # seconds a share goes on for: a job has five hours, and what it found is saved at its end
BIG, MOST, WHOLE_DAY = 4 * 3600, 1500, 5400  # seconds of a recording past which it counts as a big one; seconds a file may take to come, and a big one
PIECE = 1800  # seconds decoded at a time: a tape of a day is more than a machine's memory holds
FRAME, EVERY = 0.05, 5  # seconds of sound measured at a time, and that share a mark of the curve
SHADES = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-'  # how loud: -63 dB below full scale and less, then a dB a step
SOFT, DEAD = 25, 8  # dB under a recording's usual level that count as nothing on it, and the seconds of that worth keeping
HUSH, DEEP, APART, MOST_GAPS = 0.3, 9, 15, 45  # seconds of a pause, dB it's quieter than the minutes around it, seconds between two, and how many an hour are kept
JOIN, LEAST = 1.5, 1.2  # seconds between two voices that are one stretch, and the shortest stretch worth a name
SPOKEN = 28  # hundredths of YAMNet's Speech, over its Singing, that a second of talk has (an announcement over music has less than one alone)
LONG_TALK = 600  # seconds of talk the recognizer gets at once
CHEER, GLANCE, CHEERS = ('Christmas music', 'Jingle bell'), 12, 300  # what Christmas sounds like to YAMNet, the seconds of each minute it's asked about, and how many seconds share a mark
# The tones of an emergency alert, two at a time, in Hz, how far either side of each its sound goes (a worn tape has the buzz
# a little off, and the codes' bursts are spread wide), and the seconds it lasts at least: the buzz, and the codes.
ALERTS = (((853, 960), 27, 3.0), ((1562.5, 2083.3), 250, 0.8))
THEIRS, EACH, LASTS = 0.8, 0.12, 0.2  # the share of the sound that's theirs, the share each has at least, and the seconds looked at together
TRIED = ('kmart', 'kmart-ads', 'kresge-training', 'gap', 'nrj', 'wger', 'aei')  # the kinds a first try hears one of, and seconds it runs at least
TRIED_LEAST = 480


def stamp(t):
    return f'{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:04.1f}' if t >= 3600 else f'{int(t // 60)}:{t % 60:04.1f}'


def known():
    """What has been heard so far: {item/file: what heard() keeps of it}."""
    if not os.path.exists(HEARD):
        return {}
    with gzip.open(HEARD, 'rt', encoding='utf-8') as f:
        return json.load(f)


def shares(of):
    """The files nobody has heard yet, each once, dealt to so many shares: the longest first, each to the share with the least
    to hear."""
    files, done = {}, known()
    for x in stores.listed():
        if f"{x['i']}/{x['f']}" not in done:
            files.setdefault((x['i'], x['f']), x)
    piles = [(0, n) for n in range(of)]
    dealt = [[] for _ in range(of)]
    for key, x in sorted(files.items(), key=lambda p: (-p[1]['d'], p[0])):
        secs, n = heapq.heappop(piles)
        dealt[n].append((key, x))
        heapq.heappush(piles, (secs + x['d'] + 120, n))
    return dealt


def tried():
    """The shortest recording of each kind in TRIED that's long enough to tell."""
    out = []
    for kind in TRIED:
        x = min((x for x in stores.listed() if x['st'] == kind and x['d'] >= TRIED_LEAST), key=lambda x: (x['d'], x['f']))
        out.append(((x['i'], x['f']), x))
    return out


def fetched(item, name, path, most):
    """A whole file, kept at path while it's heard. One that all but stops coming is asked for again after a minute and a half."""
    subprocess.run(['curl', '-sfL', '--retry', '4', '--retry-all-errors', '--retry-delay', '15', '--speed-limit', '20000', '--speed-time', '90', '--max-time', str(most), '-A', ears.UA, '-o', path, ears.archive.download_url(item, name)], check=True)


def pieces(path):
    """A recording as samples, some at a time: (the second they start at, the samples)."""
    import numpy as np
    with subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], stdout=subprocess.PIPE) as p:
        at = 0
        while raw := p.stdout.read(2 * SR * PIECE):
            x = np.frombuffer(raw[:len(raw) // 2 * 2], np.int16).astype(np.float32) / 32768
            yield at, x
            at += len(x) / SR


def smooth(level, k):
    """Each frame's level with the k around it, in dB."""
    import numpy as np
    return 10 * np.log10(np.convolve(level, np.ones(k) / k, 'same') + 1e-10)


def runs(on, least):
    """The stretches of a row of yes and no that are yes for so many frames: (first, one past the last)."""
    import numpy as np
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(np.int8), [0]])))
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2], strict=True) if b - a >= least]


def shape(level):
    """What a recording's loudness says, from the power of each of its frames: its curve, its usual level, where its sound
    starts and ends, where there's nothing on it, and its pauses, [the second in the middle, how long, how many dB down]."""
    import numpy as np
    n = int(EVERY / FRAME)
    fives = 10 * np.log10(level[:len(level) // n * n].reshape(-1, n).mean(axis=1) + 1e-10)
    usual = float(np.median(fives)) if len(fives) else -90.0
    soft = smooth(level, int(HUSH / FRAME))
    sound = runs(soft > usual - SOFT, int(0.5 / FRAME))
    first, last = (sound[0][0], sound[-1][1]) if sound else (0, len(level))
    dead = [(a, b) for a, b in runs(soft <= usual - SOFT, int(DEAD / FRAME)) if a > first and b < last]
    second = int(1 / FRAME)
    near = soft[:len(soft) // second * second].reshape(-1, second).max(axis=1)  # the loudest of each second
    around = np.array([np.median(near[max(0, t - 60):t + 61]) for t in range(len(near))]) if len(near) else np.zeros(0)
    down = np.repeat(around, second) - soft[:len(around) * second]
    gaps, taken = [], np.zeros(len(down), bool)
    for at in np.argsort(-down)[:len(down) // 20]:
        if len(gaps) >= MOST_GAPS * max(1, len(down) * FRAME / 3600) or down[at] < DEEP:
            break
        if at < first or at > last or taken[max(0, at - int(APART / FRAME)):at + int(APART / FRAME)].any():
            continue
        taken[at] = True
        a = b = int(at)
        while a > first and down[a - 1] > down[at] / 2:
            a -= 1
        while b < min(last, len(down) - 1) and down[b + 1] > down[at] / 2:
            b += 1
        gaps.append([round((a + b + 1) / 2 * FRAME, 1), round((b - a + 1) * FRAME, 1), round(float(down[at]))])
    return {'usual': round(usual, 1), 'start': round(first * FRAME, 1), 'end': round(last * FRAME, 1), 'dead': [[round(a * FRAME, 1), round(b * FRAME, 1)] for a, b in dead], 'gaps': sorted(gaps),
            'curve': ''.join(SHADES[max(0, min(63, int(round(v)) + 63))] for v in fives)}


class Namer(ears.Namer):
    """What each second of a tape is like, and how much like Christmas."""

    def __init__(self):
        import csv

        from huggingface_hub import hf_hub_download
        super().__init__()
        with open(hf_hub_download(ears.NAMER, 'yamnet_class_map.csv', revision=ears.NAMER_REVISION), encoding='utf-8', newline='') as f:
            self.cheer = [n for n, r in enumerate(csv.DictReader(f)) if r['display_name'] in CHEER]

    def christmas(self, x):
        """How much like Christmas each five minutes of these samples sounds, in hundredths: the most of any glance at them."""
        import numpy as np
        out = []
        for at in range(0, len(x), CHEERS * SR):
            looks = [x[a:a + GLANCE * SR] for a in range(at, min(len(x), at + CHEERS * SR), 60 * SR)]
            out.append(max((round(100 * float(self.namer.run(None, {'waveform': y.astype(np.float32)})[0][:, self.cheer].max(axis=1).mean())) for y in looks if len(y) >= SR), default=0))
        return out


def alerts(x, at):
    """Where an emergency alert's tones are in these samples, as seconds of the recording that they start 'at'."""
    import numpy as np
    n = int(LASTS * SR)
    sound = np.abs(np.fft.rfft(x[:len(x) // n * n].reshape(-1, n) * np.hanning(n).astype(np.float32), axis=1)) ** 2
    hz, out = np.fft.rfftfreq(n, 1 / SR), []
    everything = sound[:, hz >= 100].sum(axis=1) + 1e-3
    for (low, high), wide, least in ALERTS:
        a, b = (sound[:, abs(hz - f) <= wide].sum(axis=1) / everything for f in (low, high))
        out += [[round(at + c * LASTS, 1), round(at + d * LASTS, 1)] for c, d in runs((a + b >= THEIRS) & (a >= EACH) & (b >= EACH), int(least / LASTS))]
    return sorted(out)


def voices(x):
    """The stretches of these samples with a voice in them, speaking or singing, in samples."""
    from faster_whisper.vad import get_speech_timestamps
    out = []
    for s in get_speech_timestamps(x):
        if out and s['start'] - out[-1][1] < JOIN * SR:
            out[-1][1] = s['end']
        else:
            out.append([s['start'], s['end']])
    return [s for s in out if s[1] - s[0] >= LEAST * SR]


def spoken(namer, x, at):
    """The seconds of a stretch of voices where someone speaks, not sings, as stretches of the recording that starts at 'at'."""
    speech, singing, _ = namer.seconds(x)
    on = [s >= SPOKEN and s > g for s, g in zip(speech, singing, strict=True)]
    out = []
    for t, yes in enumerate(on):
        if yes and out and t - out[-1][1] <= 3:
            out[-1][1] = t + 1
        elif yes:
            out.append([t, t + 1])
    return [[round(at + max(0, a - 0.5), 1), round(at + min(len(x) / SR, b + 0.5), 1)] for a, b in out if b - a >= 2]


def words(model, x, start):
    """What is said in a stretch, a line a sentence, each with the second it starts at and the one it ends at."""
    said, info = model.transcribe(x, language=None, beam_size=2, temperature=(0.0, 0.4), condition_on_previous_text=False, vad_filter=True, word_timestamps=True)
    found = [f'{stamp(start + a)}-{stamp(start + b)} {ears.blot(text)}' for a, b, text, *_ in ears.sentences(said)]
    return found, info.language


def heard(path, model, namer):
    """One recording: what's kept of it, and its lines for the log."""
    import numpy as np
    n, levels, voiced, talk, lines, cheer, alert = int(FRAME * SR), [], 0.0, [], [], [], []
    for at, x in pieces(path):
        whole = len(x) // n * n
        levels.append((x[:whole].reshape(-1, n) ** 2).mean(axis=1))
        cheer += namer.christmas(x)
        alert += alerts(x, at)
        for a, b in voices(x):
            voiced += (b - a) / SR
            for c, d in spoken(namer, x[a:b], at + a / SR):
                near = talk and c - talk[-1][1] <= 2
                if near:
                    talk[-1][1] = d
                else:
                    talk.append([c, d])
                for p in np.arange(c, d, LONG_TALK):
                    y = x[max(0, int((p - at - 0.3) * SR)):int((min(d, p + LONG_TALK) - at + 0.3) * SR)]
                    said, tongue = words(model, y, max(at, p - 0.3))
                    lines += [f"  {'' if tongue == 'en' else f'({tongue}) '}{s}" for s in said]
    level = np.concatenate(levels) if levels else np.zeros(0)
    secs = len(level) * FRAME
    return {'secs': round(secs, 1), **shape(level), 'voices': round(voiced / max(1, secs), 3), 'spoken': talk, 'cheer': cheer, 'alert': alert}, lines


def main(todo, name):
    """Hears the files of todo, [((item, file), its row of the list)], and writes down what it found."""
    from faster_whisper import WhisperModel
    model = WhisperModel(MODEL, revision=REVISION, device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)
    namer, got, t0, coming = Namer(), {}, time.time(), {}
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(AHEAD) as pool:
        for n, ((item, file), x) in enumerate(todo):
            if time.time() - t0 > LONGEST:
                print(f'{len(todo) - n} left for the next run', flush=True)
                break
            print(f"{n + 1}/{len(todo)} {time.time() - t0:.0f} s | {x['st']} {x['day']} | {x['t']} | {item}/{file}", flush=True)
            for m in range(n, min(n + AHEAD, len(todo))):
                if m not in coming:
                    coming[m] = pool.submit(fetched, *todo[m][0], os.path.join(folder, f'{m}.mp3'), WHOLE_DAY if todo[m][1]['d'] > BIG else MOST)
            path = os.path.join(folder, f'{n}.mp3')
            try:
                coming[n].result()
                one, lines = heard(path, model, namer)
            except Exception as e:  # noqa: BLE001  (a file that won't come, or won't play: the next run asks again)
                print(f'  [{type(e).__name__} {str(e)[:200]}]', flush=True)
                continue
            finally:
                if os.path.exists(path):
                    os.unlink(path)
            got[f'{item}/{file}'] = one
            print(f"  {stamp(one['secs'])} long, sound from {stamp(one['start'])} to {stamp(one['end'])}, {one['voices']:.0%} voices, {sum(b - a for a, b in one['spoken']):.0f} s of it spoken, {len(one['gaps'])} pauses, Christmas {'-'.join(map(str, one['cheer']))}" + ''.join(f', nothing from {stamp(a)} to {stamp(b)}' for a, b in one['dead'][:6]) + ''.join(f', AN ALERT\'S TONES from {stamp(a)} to {stamp(b)}' for a, b in one['alert']), flush=True)
            print('\n'.join(lines), flush=True)
        for job in coming.values():
            job.cancel()
    library.write(f'shoppers_heard_{name}', {'files': got}, [f'# The shops’ tapes, heard: {name}', '', f'{len(got):,} files.'])


def gather():
    """heard.json.gz, with what the shares found."""
    found = known()
    for path in sorted(glob.glob(os.path.join(os.path.dirname(HERE), 'library', 'shoppers_heard_*.json.gz'))):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            found |= json.load(f)['files']
    with open(HEARD, 'wb') as raw, gzip.GzipFile('', 'wb', 9, raw, mtime=0) as f:  # the same bytes each time it's the same
        f.write(json.dumps(dict(sorted(found.items())), ensure_ascii=False, separators=(',', ':')).encode())
    missing = sorted({f"{x['i']}/{x['f']}" for x in stores.listed()} - set(found))
    print(len(found), 'files heard,', len(missing), 'not yet')
    print('\n'.join(missing[:60]))


if __name__ == '__main__':
    if len(sys.argv) == 1:
        sys.exit(gather())
    if sys.argv[1] == 'try':
        sys.exit(main(tried(), 'try'))
    if len(sys.argv) != 3 or not all(a.isdigit() for a in sys.argv[1:]) or not 1 <= int(sys.argv[1]) <= int(sys.argv[2]):
        sys.exit('which share, and of how many? hear.py 2 24')
    main(shares(int(sys.argv[2]))[int(sys.argv[1]) - 1], sys.argv[1])
