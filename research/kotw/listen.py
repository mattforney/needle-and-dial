#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""What KOTW's candidate shows are: a few minutes of a few recordings of each, written down by a speech recognizer.

Many of the small stations' shows are known only by a host's name or by letters (WJZM's GMC, TWT and CIR), and whether a
show plays records, runs commercials or says whose town it's in decides if it suits KOTW. The owner can't hear them all (his
word of 18 Dec 2026), so this reads the last round in research/kotw/listen.json, a list of [what it is, the Archive's
item] (the rounds before it have been heard), takes the opening and two later stretches of each item's longest MP3, and
writes down what is said there, with how much of each stretch is speech: a stretch of music mostly isn't. A round may ask
more of an item in a third place: {"file": "..."}, one recording of a set, by its name; {"every": 360}, a closer
listen: a minute every so many seconds, and the last minute, which says whether a recording is whole; {"last": 600}, its
last so many seconds, every sentence with its time: where a ball game ends and something else on the tape begins;
{"parts": [[5460, 6180]]}, the same of some stretches of it, from and to in seconds; {"edges": [[892.0, 1025.3]]}, the
places KOTW stops it and brings it back: the words of the last seconds before each stop and of the first after each
return, which say whether someone is cut off or a commercial left in (null for the side of an opening or an end that
has none); {"words": [[424, 456]]}, stretches from and to in seconds, every word of them placed to a tenth of a second by a
larger recognizer, a line for each run of words with no pause in it, and how loud each half second is: where a break's
edges belong, which the end of a sentence alone doesn't say; {"sides": [[442.8, "stop"]]}, the edges of what a drafted
week plays, each heard for some seconds either side out of the bytes the radio itself loads it by (tools/mp3_marks.py):
every word's place and how loud each fiftieth of a second is, counted from the edge, and what's heard of what plays alone,
the last check before a week airs ("look" in place of "stop" or "return": where should this one go?); {"spelled": [[442.8,
"stop"]]}, the same edges spelled out: the letters heard either side of each, whole and as it airs, by a recognizer that
knows no words, since the others write a word they can tell must be coming even when its end, or all of it, is on the
other side of the cut (the owner heard hosts cut off at stops the others had passed, 24 Dec 2026), with how loud it is; {"apart": [[442.8,
"stop"]]}, the voices and the music there taken apart, how loud each is and what each second sounds like, speech, singing or
music: is the host's voice in front at a stop, or a song that hasn't ended (the owner heard five stops in the middle of one that
the others had passed, 24 Dec 2026)? {"around": [[424, 456]]}, stretches from and to in seconds with all of that at once, for a
break nobody has looked at yet: every word's place, the letters of the voices alone, how loud the voices and all the rest are
each 25th of a second, what it sounds like, and the voices and the rest drawn; {"pictures": [442.8]}, the sound for some seconds either side of each of those, drawn: where a
song really ends, or a voice runs on, which the words don't say (the owner heard two songs stopped short that way, 24 Dec 2026);
and {"through": true}, the whole recording heard, and its outline written down, for the show's clock: the first words of
each minute, the sentences that say where a show breaks, what time it is or what's coming, and the stretches with no
words in them.

The words go to the run's log and nowhere else. They are the broadcasters', their callers' and now and then a song's, and
nothing here needs them once a show is known, so none of them is committed. Telephone numbers are blotted even there: a
swap shop's callers give their own.

    python3 research/kotw/listen.py 2 6     # the second of six shares of the round (library-survey.yml's listen_ parts)
    python3 research/kotw/listen.py 2 6 research/pirates/listen.json     # of another list's last round, the pirates' (pirates_heard_)

Runs on GitHub's servers, which can reach the Archive and the recognizer's model. Needs ffmpeg and requirements/listen.txt.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'library'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'tools'))
import mp3_marks as MM  # noqa: E402
import survey as library  # noqa: E402  (its requests, and its readings of an item)

archive = library.archive
UA = 'radio-program-survey/1.0'
# Whisper small.en, distilled (MIT licence), as faster-whisper reads it, at one commit of its repository
MODEL, REVISION = 'Systran/faster-distil-whisper-small.en', 'ef77d90526ccd62cde3808ee70626a01e5cf83e4'
# and for the words just either side of a break, the full medium.en (MIT licence too), slower, and surer of a word's place
FINE, FINE_REVISION = 'Systran/faster-whisper-medium.en', 'a29b04bd15381511a9af671baec01072039215e3'
# and for whether a word at an edge is whole, HuBERT large, taught to spell what it hears from read English (Apache 2.0 licence):
# a letter, or none, for each fiftieth of a second, and no notion of which words there are
SPELLER, SPELLER_REVISION = 'Xenova/hubert-large-ls960-ft', '51ae75ea609cbcf2e9e6d3af4abac7a102f28656'
# and for whose sound it is at an edge, Hybrid Transformer Demucs (MIT licence), which takes voices and instruments apart, and
# YAMNet (Apache 2.0 licence), which says what each second sounds like
PARTER, PARTER_REVISION = 'StemSplitio/htdemucs-onnx', 'd54ed9eb60e258ea82131c6ee14578628816456a'
NAMER, NAMER_REVISION = 'audiomagic/yamnet-onnx', 'f25b741c2f0bdc6d7e6db24b5fddda23347dbafd'
SR = 16000
OPENING, STRETCH, LATER = 150, 75, (0.35, 0.7)  # seconds of the opening, seconds of each later stretch, and how far in those start
MINUTE = 60  # seconds of each stretch of a closer listen
EDGE = 10  # seconds heard on either side of a stop
SIDE, BESIDE, LOOK, ALONE = 12, 0.8, 4, 9  # and of one a drafted week has; how near it the sound's level is written down; and how much of what plays is heard alone
SPELLED, FADE, QUICK = 8, 0.06, 0.015  # seconds spelled out either side of an edge; how long before a stop the radio starts to turn it down, and how fast (src/page/08-carrier.js)
PARTED, HIFI, PIECE = (12, 6), 44100, 343980  # seconds taken apart before an edge and after it; and the samples a second, and how many at a time, that Demucs takes
ONCE, OVER = 75, 2  # the seconds of a stretch heard at once, since the speller's memory grows with their square (244 took all of a runner's, 26 Dec 2026); and how far each piece of a longer one runs into the next
KINDS, NAMED, EACH = ('Speech', 'Singing', 'Music'), (5.76, 3.84), 0.24  # what a second may sound like; the seconds before an edge and after it that are named, 0.96 at a time; and how far apart those start
DRAWN, BANDS, SHADES = 15, 32, '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-'  # seconds of a picture either side, its bands of pitch, and how loud each is: -92 dB below full scale and less, then 1.2 dB a step
CHUNK, WORDS, HUSH = 600, 12, 6  # a recording heard through: seconds asked for at a time, words kept of each minute, and the seconds without words worth a line
FEW = 2  # a recording with more stretches to hear than this is fetched whole first
SILENT = 0.001  # the loudest sample of a stretch with nothing on it at all, of 1: 60 dB below full scale
CUE = re.compile(r"\b(?:news|headlines|weather|forecast|o.?clock|welcome back|we.?re back|right back|be back|back (?:in|after|with|to)|break|pause|stay tuned|stay with us|coming up|brought to you|sponsor\w*|you.?re listening|time now|it.?s \w+[- ](?:after|past|till|before)|\d{1,2}:\d{2})\b", re.I)
FULLSTOP = re.compile(r"[.?!][\"')\]\u2019\u201d]*$")
SHORTENED = re.compile(r"[A-Z]\.|(?:[ap]\.m|[A-Z]\.[A-Z]|mr|mrs|ms|dr|st|jr|sr|vs|rev|sgt|capt|col|gen|lt|prof|sen|gov|rep|ft|mt|etc)\.|.*\.\.\.", re.I)  # a full stop that needn't end a sentence
APART = 0.25  # seconds between two words that end a run of them, in a stretch heard word by word
MARKED = 2.5  # and seconds of one after which the next word's time is given, whether or not a sentence ends there
BREATH, RUNS_ON = 0.5, 15  # seconds between two words that are a pause; and how long a sentence goes on without a full stop
DIGIT = r'(?:zero|oh|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)'
PHONE = re.compile(r'(?<!\d)(?:\+?1[-. ,]{1,2})?(?:\(?\d{3}\)?[-. ,]{0,2})?\d{3}[-. ,]{1,2}\d{4}(?!\d)|(?<!\d)\d{7,11}(?!\d)|(?<!\d)\d(?:[-. ]\d){6,}(?!\d)|\b' + DIGIT + r'(?:[-, ]+' + DIGIT + r'){6,}\b', re.I)
NUMERAL = re.compile(r'\d|\b' + DIGIT + r'\b', re.I)  # a word that could be part of one: no time goes in beside it, or the number would go unseen


def blot(text):
    return PHONE.sub('[number]', text)


def sentences(segments):
    """What the recognizer heard, its segments with each word's time, as sentences: [when the first word starts, when the
    last ends, the text, how sure it was of the words (0 to 1), whether the sentence is over there]. Its segments stop
    where it lost count as often as where the speaker stopped, so a sentence runs on through them to a full stop with a
    new one after it; one without is broken off at a pause between two of them, or once it has gone on a while."""
    words = [(w, k == len(s.words) - 1) for s in segments for k, w in enumerate(s.words or ())]
    out, run = [], []
    for k, (w, last) in enumerate(words):
        run.append(w)
        text, then = w.word.strip(), words[k + 1][0] if k + 1 < len(words) else None
        pause = then.start - w.end if then else HUSH
        over = bool(FULLSTOP.search(text)) and (then is None or not then.word.strip()[:1].islower()) and (pause >= BREATH or not SHORTENED.fullmatch(text))
        if over or then is None or (last and (pause >= BREATH or w.end - run[0].start >= RUNS_ON)):
            out.append([run[0].start, w.end, ''.join(x.word for x in run).strip(), sum(x.probability for x in run) / len(run), over])
            run = []
    return out


def stretches(secs, every=0):
    """Where to listen: (start, seconds) of the opening and, in a recording long enough, of the later stretches."""
    out = [(0, min(OPENING, secs))]
    if every:
        end = int(secs) - MINUTE
        return out + [(t, MINUTE) for t in range(every, end - MINUTE, every)] + ([(end, MINUTE)] if end > OPENING else [])
    return out + [(round(secs * at), STRETCH) for at in LATER if secs * at > OPENING and secs * at + STRETCH < secs]


def pieces(start, end):
    """A stretch as it's heard, whole or in equal pieces short enough for a runner: (start, end) of each."""
    n = max(1, -(-(end - start - OVER) // (ONCE - OVER)))
    each = (end - start - OVER) / n
    return [(start + k * each, start + (k + 1) * each + OVER) for k in range(int(n))]


def audio(ident, name, start, secs):
    """A stretch of a recording as mono samples, asked of the Archive for that stretch alone."""
    import numpy as np
    url = name if os.path.isfile(name) else archive.download_url(ident, name)
    agent = [] if os.path.isfile(name) else ['-user_agent', UA]
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', *agent, '-ss', str(start), '-t', str(secs), '-i', url, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True, timeout=300)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


class Listener:
    def __init__(self, model=MODEL, revision=REVISION):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(model, revision=revision, device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)

    def hear(self, x):
        """What a stretch says, and the share of it that is speech."""
        from faster_whisper.vad import get_speech_timestamps
        speech = sum(s['end'] - s['start'] for s in get_speech_timestamps(x)) / max(1, len(x))
        said, _ = self.model.transcribe(x, language='en', beam_size=1, condition_on_previous_text=False)
        return ' '.join(s.text.strip() for s in said), speech


def outline(listener, ident, name, secs, start=0, every=False):
    """A recording heard through from start, a line at a time: [minutes:seconds] and the first words of each minute, a
    sentence that marks a break, the time or what's next (starred), and each stretch without words, or with no sound at
    all; or every sentence."""
    stamp = lambda t: f'{int(t // 60)}:{t % 60:04.1f}' if every else f'{int(t // 60)}:{int(t % 60):02d}'  # noqa: E731
    minute, last = -1, float(start)
    for at in range(int(start), int(secs), CHUNK):
        x = audio(ident, name, at, min(CHUNK, secs - at))
        said, _ = listener.model.transcribe(x, language='en', beam_size=1, condition_on_previous_text=False, vad_filter=True, word_timestamps=True)
        for a, b, text, *_ in sentences(said):
            a, b, text = at + a, at + b, blot(text)
            if a - last >= HUSH:
                yield f'[{stamp(last)} to {stamp(a)}, no words]'
            if CUE.search(text):
                yield f'[{stamp(a)}*] {text}'
            elif every:
                yield f'[{stamp(a)}] {text}'
            elif int(a // 60) > minute:
                yield f'[{stamp(a)}] {" ".join(text.split()[:WORDS])}'
            minute, last = max(minute, int(a // 60)), b
        if len(x) and abs(x).max() < SILENT:
            yield f'[{stamp(at)} to {stamp(at + len(x) / SR)}, silent]'
    if secs - last >= HUSH:
        yield f'[{stamp(last)} to {stamp(secs)}, no words]'


def edge(listener, ident, name, stop, back):
    """A line for one place KOTW stops a recording and brings it back: when, and the words on either side with the share of
    those seconds that is speech."""
    stamp = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'  # noqa: E731
    sides = [None if stop is None else (max(0, stop - EDGE), min(EDGE, stop)), None if back is None else (back, EDGE)]
    heard = [listener.hear(audio(ident, name, *x)) if x else None for x in sides]
    return f"[{stamp(stop) if stop is not None else 'opens'} > {stamp(back) if back is not None else 'ends'}] " + ' || '.join(f'({x[1]:.0%}) {blot(x[0])}' if x else '-' for x in heard)


def fetched(ident, name, folder):
    """Where a whole recording is, once it's been fetched: asked for a stretch in the middle of an MP3 on the Archive, ffmpeg
    reads it from the start, each time."""
    path = os.path.join(folder, 'whole')
    subprocess.run(['curl', '-sSfL', '--retry', '4', '--retry-all-errors', '--max-time', '1500', '-A', UA, '-o', path, archive.download_url(ident, name)], check=True)
    return path


def decoded(ident, name, folder):
    """A whole recording as samples, played through from its start, so a second in it is that second whatever its bitrate
    does (a jump into an MP3 of varying bitrate can land elsewhere: research/kotw/jumps.py)."""
    import numpy as np
    path, raw = os.path.join(folder, 'recording'), os.path.join(folder, 'samples')
    subprocess.run(['curl', '-sSfL', '--retry', '4', '--retry-all-errors', '--max-time', '900', '-A', UA, '-o', path, archive.download_url(ident, name)], check=True)
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', raw], check=True)
    return np.memmap(raw, np.int16, 'r')


def closely(model, x, start, end):
    """A stretch of a recording's samples to the word: its loudness each half second, in decibels below full scale, then a
    line for each run of words, from when its first starts to when its last ends, and in it <when> the next sentence starts,
    or the next word in one that has gone on for MARKED seconds."""
    import numpy as np
    stamp = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'  # noqa: E731
    y, half = np.array(x[int(start * SR):int(end * SR)], np.float32) / 32768, SR // 2
    yield f'[{stamp(start)} loud] ' + ' '.join(f'{-20 * np.log10(max(1e-4, float(np.sqrt(np.mean(y[k:k + half] ** 2))))):.0f}' for k in range(0, len(y) - half + 1, half))
    said, _ = model.transcribe(y, language='en', beam_size=5, condition_on_previous_text=False, word_timestamps=True)
    words, run = [w for s in said for w in s.words or ()], []
    for w, then in zip(words, [*words[1:], None], strict=False):  # none, in a stretch of nothing but music
        run.append(w)
        if then is None or then.start - w.end >= APART:
            text, last = '', run[0].start
            for v, u in zip(run, [*run[1:], None], strict=True):
                text += v.word
                if u and (FULLSTOP.search(v.word) or u.start - last >= MARKED) and not (NUMERAL.search(v.word) or NUMERAL.search(u.word)):
                    text, last = f'{text} <{stamp(start + u.start)}>', u.start
            yield f'[{stamp(start + run[0].start)}-{stamp(start + w.end)}] {blot(text.strip())}'
            run = []


def nearby(ident, name, kept, start, end, folder, rate=SR, sides=1):
    """A stretch of a recording as samples, from the bytes it lies between by its marks (kept) and no others, which is how
    the radio loads one: a mark that's wrong shows here as it would on the air. It goes no further than the recording does,
    which can be half a minute past the length the Archive lists. With two sides, left and right are kept apart."""
    import numpy as np
    n, at, *on = MM.by_bytes(kept, start, end)
    size, path, zero = on[1] if on[0] < 0 else sum(on), os.path.join(folder, 'stretch'), n * MM.MARK
    subprocess.run(['curl', '-sSfL', '--retry', '4', '--retry-all-errors', '--max-time', '300', '-A', UA, '-r', f'{at}-{at + size - 1}', '-o', path, archive.download_url(ident, name)], check=True)
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'mp3', '-i', path, '-ac', str(sides), '-ar', str(rate), '-f', 's16le', '-'], capture_output=True, check=True, timeout=300)
    x = np.frombuffer(r.stdout, np.int16).reshape(-1, sides)[int((start - zero) * rate):int((end - zero) * rate)].astype(np.float32) / 32768
    return x.T if sides > 1 else x[:, 0]


def side(model, x, before, kind):
    """What's heard around an edge that is `before` seconds into these samples: {"w": its words, each [when it starts, when
    it ends, the word], "l": the level of each fiftieth of a second nearest it, "c": the words of the last seconds before a
    stop or the first after a return with the rest taken away, as they air, so a word cut short shows}, times in hundredths
    of a second from the edge, levels in decibels below full scale. Numbers are blotted where a telephone number is among
    them."""
    import numpy as np
    said, _ = model.transcribe(x, language='en', beam_size=5, condition_on_previous_text=False, word_timestamps=True)
    words = [w for s in said for w in s.words or ()]
    hide = blot(''.join(w.word for w in words)) != ''.join(w.word for w in words)
    at, beside = int(before * SR), LOOK if kind == 'look' else BESIDE
    alone = {'stop': x[max(0, at - ALONE * SR):at], 'return': x[at:at + ALONE * SR]}.get(kind)
    step, near = SR // 50, np.pad(x, SR)[int((before - beside + 1) * SR):int((before + beside + 1) * SR)]
    return {**({} if alone is None else {'c': blot(' '.join(s.text.strip() for s in model.transcribe(alone, language='en', beam_size=5, condition_on_previous_text=False)[0]))}),
            'w': [[round(100 * (w.start - before)), round(100 * (w.end - before)), '#' if hide and NUMERAL.search(w.word) else w.word.strip()] for w in words],
            'l': [round(-20 * float(np.log10(max(1e-4, np.sqrt(np.mean(near[k:k + step] ** 2)))))) for k in range(0, len(near) - step + 1, step)]}


class Speller:
    """Speech put down as letters with no words to go by, so one cut short is spelled short."""

    def __init__(self):
        import onnxruntime
        from huggingface_hub import hf_hub_download
        with open(hf_hub_download(SPELLER, 'vocab.json', revision=SPELLER_REVISION), encoding='utf-8') as f:
            self.letters = {n: c for c, n in json.load(f).items()}
        self.model = onnxruntime.InferenceSession(hf_hub_download(SPELLER, 'onnx/model.onnx', revision=SPELLER_REVISION), providers=['CPUExecutionProvider'])

    def spell(self, x):
        """The words of some samples, each [when its first letter is heard, when its last is, its letters, how sure it was
        of the one it was least sure of (0 to 1)]."""
        import numpy as np
        y = (x - x.mean()) / (x.std() + 1e-7)
        given = {i.name: y[None].astype(np.float32) if i.name == 'input_values' else np.ones((1, len(y)), np.int64) for i in self.model.get_inputs()}
        out = self.model.run(None, given)[0][0].astype(np.float64)
        sure = np.exp(out - out.max(-1, keepdims=True))
        return spelled(out.argmax(-1), 1 / sure.sum(-1), self.letters)


def spelled(heard, sure, letters):
    """Words out of the letter heard each fiftieth of a second: one that stays is one letter, and | parts two words."""
    words, last = [[]], None
    for k, n in enumerate(heard):
        c = letters[int(n)]
        if c == '|':
            words.append([])
        elif c == last and len(c) == 1:
            words[-1][-1][1:] = [k, max(words[-1][-1][2], sure[k]), c]
        elif len(c) == 1:
            words[-1].append([k, k, sure[k], c])
        last = c
    return [[w[0][0] / 50, w[-1][1] / 50 + 0.02, ''.join(x[3] for x in w), min(x[2] for x in w)] for w in words if w]


def edge_spelled(speller, x, before, kind):
    """What's spelled out around an edge that is `before` seconds into these samples: {"s": the words either side of it, "c":
    the same of what plays alone, turned down as the radio does it, with a second of nothing where the rest would be, "l":
    the level of each fiftieth of a second for LOOK seconds either side}, times and levels as side() gives them."""
    import numpy as np
    at, beside = int(before * SR), int(LOOK * SR)
    alone, fade, none = (x[:at] if kind == 'stop' else x[at:]).copy(), int(FADE * SR), np.zeros(SR, np.float32)
    if kind == 'stop':
        alone[-fade:] *= np.exp(-np.arange(fade) / SR / QUICK)
    whole, cut = speller.spell(x), speller.spell(np.concatenate((alone, none) if kind == 'stop' else (none, alone)))
    first = 0 if kind == 'stop' else at - SR  # where what plays alone starts, among the samples
    put = lambda words, off: [[round(100 * (a + off - before)), round(100 * (b + off - before)), blot(w), round(100 * p)] for a, b, w, p in words]  # noqa: E731
    near, step = np.pad(x, beside)[at:at + 2 * beside], SR // 50
    return {'s': put(whole, 0), 'c': put(cut, first / SR),
            'l': [round(-20 * float(np.log10(max(1e-4, np.sqrt(np.mean(near[k:k + step] ** 2)))))) for k in range(0, len(near) - step + 1, step)]}


class Namer:
    """What each second of a sound is like: someone speaking, singing, music."""

    def __init__(self):
        import csv

        import onnxruntime
        from huggingface_hub import hf_hub_download
        self.namer = onnxruntime.InferenceSession(hf_hub_download(NAMER, 'yamnet.onnx', revision=NAMER_REVISION), providers=['CPUExecutionProvider'])
        with open(hf_hub_download(NAMER, 'yamnet_class_map.csv', revision=NAMER_REVISION), encoding='utf-8', newline='') as f:
            named = [r['display_name'] for r in csv.DictReader(f)]
        self.kinds = [named.index(k) for k in KINDS]

    def seconds(self, x, every=120):
        """How much each second of these samples sounds like each of KINDS, in hundredths, a list for each."""
        import numpy as np
        n = -(-len(x) // SR)
        heard = np.zeros((n, len(KINDS)))
        for at in range(0, n, every):
            got = self.namer.run(None, {'waveform': np.pad(x[at * SR:(at + every + 1) * SR].astype(np.float32), (0, SR))})[0][:, self.kinds]
            for k, row in enumerate(got):  # it hears 0.96 s, from every 0.48
                t = int(at + 0.48 * (k + 1))
                if t < min(n, at + every):
                    heard[t] = np.maximum(heard[t], row)
        return np.round(100 * heard).astype(int).T.tolist()


class Parter(Namer):
    """A sound's voices and its instruments told apart, and what each second of it sounds like."""

    def __init__(self):
        import onnxruntime
        from huggingface_hub import hf_hub_download
        super().__init__()
        self.parter = onnxruntime.InferenceSession(hf_hub_download(PARTER, 'htdemucs.onnx', revision=PARTER_REVISION), providers=['CPUExecutionProvider'])

    def apart(self, x):
        """Left and right samples as two sounds, (the voices, all the rest), taken a piece at a time, each fading into the next."""
        import numpy as np
        lap = PIECE // 4
        shape = np.minimum(1, np.minimum(np.arange(1, PIECE + 1), np.arange(PIECE, 0, -1)) / lap)
        out, weight = np.zeros((2, x.shape[1])), np.zeros(x.shape[1])
        for at in range(0, max(1, x.shape[1] - lap), PIECE - lap):
            piece = x[:, at:at + PIECE]
            n = piece.shape[1]
            *rest, voices = self.parter.run(None, {'mix': np.pad(piece, ((0, 0), (0, PIECE - n)))[None].astype(np.float32)})[0][0]  # drums, bass, everything else, voices
            out[:, at:at + n] += np.stack([voices.mean(0), sum(rest).mean(0)])[:, :n] * shape[:n]
            weight[at:at + n] += shape[:n]
        return out / weight

    def names(self, x):
        """How much each 0.96 s of these samples, EACH after the last, sounds like each of KINDS, in hundredths."""
        import numpy as np
        two = [self.namer.run(None, {'waveform': x[int(late * SR):].astype(np.float32)})[0][:, self.kinds] for late in (0, EACH)]  # it goes 0.48 s at a time itself
        rows = [row for pair in zip(*two, strict=False) for row in pair]
        return [[round(100 * float(p)) for p in row] for row in rows]


def edge_apart(parter, x, before):
    """What's in front around an edge that is `before` seconds into these samples (left and right, HIFI a second): {"v": how
    loud the voices are each 25th of a second, "m": the same of all the rest, "k": what each 0.96 s sounds like, EACH after
    the last, from NAMED seconds before the edge to as many after it, "a": the same of the voices alone, "pv" and "pm": the
    two drawn, as picture() does it}."""
    import numpy as np
    parts = [slower(y) for y in parter.apart(x)]
    first, last = int((before - NAMED[0]) * SR), int((before + NAMED[1]) * SR)
    near = lambda y: np.pad(y, (max(0, -first), max(0, last - len(y))))[max(0, first):max(0, first) + last - first]  # noqa: E731
    return {**{k: levels(y) for k, y in zip('vm', parts, strict=True)},
            'k': parter.names(near(slower(x.mean(0)))), 'a': parter.names(near(parts[0])), 'pv': picture(parts[0]), 'pm': picture(parts[1])}


def slower(y):
    """Samples taken HIFI a second, SR a second."""
    import numpy as np
    n = round(len(y) * SR / HIFI)
    return np.fft.irfft(np.fft.rfft(y)[:n // 2 + 1], n) * n / len(y)


def levels(y, per=25):
    """How loud samples are, per times a second, in decibels below full scale."""
    import numpy as np
    step = SR // per
    return [round(-20 * float(np.log10(max(1e-4, np.sqrt(np.mean(y[j:j + step] ** 2)))))) for j in range(0, len(y) - step + 1, step)]


def heard_apart(model, speller, parter, x, start):
    """All that's heard in a stretch of a recording (left and right samples, HIFI a second, from `start` seconds into it),
    where a show goes to a break or comes back from one: {"w": its words, each [when it starts, when it ends, the word],
    "s": the letters of its voices alone, the same, "v" and "m": how loud the voices are, and all the rest, each 25th of a
    second, "k": what each 0.96 s sounds like, EACH after the last, and "a": the same of the voices alone}; and the voices
    and the rest drawn, as picture() does it: where one tune is cut into another, which their levels alone may not show."""
    voices, rest = (slower(y) for y in parter.apart(x))
    mix = slower(x.mean(0)).astype(voices.dtype)
    said, _ = model.transcribe(mix.astype('float32'), language='en', beam_size=5, condition_on_previous_text=False, word_timestamps=True)
    words = [w for s in said for w in s.words or ()]
    hide = blot(''.join(w.word for w in words)) != ''.join(w.word for w in words)
    shown = lambda w: '#' if hide and NUMERAL.search(w) else w.strip()  # noqa: E731
    return {'w': [[round(start + w.start, 2), round(start + w.end, 2), shown(w.word)] for w in words],
            's': [[round(start + a, 2), round(start + b, 2), shown(w)] for a, b, w, _sure in speller.spell(voices.astype('float32'))],
            'v': levels(voices), 'm': levels(rest), 'k': parter.names(mix), 'a': parter.names(voices)}, picture(voices), picture(rest)


def picture(x):
    """The sound of some samples drawn: 20 columns a second, each its BANDS bands of pitch from 60 Hz to 7,600, low to high,
    evenly spaced as the ear has them, a character of SHADES each."""
    import numpy as np
    size, step = 1024, SR // 20
    ear, hz = lambda f: 2595 * np.log10(1 + f / 700), np.fft.rfftfreq(size, 1 / SR)
    at = np.interp(np.linspace(ear(60), ear(7600), BANDS + 2), ear(hz), np.arange(len(hz)))
    bands = np.array([np.interp(np.arange(len(hz)), at[k:k + 3], (0, 1, 0), 0, 0) for k in range(BANDS)])
    y, window = np.pad(x, (size // 2, size)), np.hanning(size)
    power = np.array([np.abs(np.fft.rfft(y[k:k + size] * window)) ** 2 for k in range(0, len(x), step)]) @ bands.T / (size / 4) ** 2
    return ''.join(SHADES[k] for k in np.clip((10 * np.log10(power + 1e-12) + 92) / 1.2, 0, 63).astype(int).flat)


def longest(md, named=''):
    """An item's longest recording that anyone may play, or the one of this name, or the longest of those with it in theirs."""
    can = [f for f in library.once(library.files(md)) if not f['private'] and named in f['name']]
    return max(can, key=lambda f: (f['name'] == named, f['secs'])) if can else None


def main(k, of, rounds=None):
    with open(rounds or os.path.join(HERE, 'listen.json'), encoding='utf-8') as f:
        todo = json.load(f)[-1][k - 1::of]
    listener, fine, speller, parter, t0 = None, None, None, None, time.time()
    for what, ident, *more in todo:
        ask = more[0] if more else {}
        try:
            md = archive.metadata(ident, UA, post=library.scrub)
            f = longest(md, ask.get('file', ''))
            if not f:
                print(f'\n## {what} | {ident} | nothing in it plays', flush=True)
                continue
            print(f'\n## {what} | {ident} | {library.item(md)["title"][:90]} | {f["name"][:90]} | {int(f["secs"] // 60)}:{int(f["secs"] % 60):02d}', flush=True)
            if ask.get('words'):
                fine = fine or Listener(FINE, FINE_REVISION).model
                with tempfile.TemporaryDirectory() as folder:
                    x = decoded(ident, f['name'], folder)
                    for start, end in ask['words']:
                        for line in closely(fine, x, max(0, start), min(end, len(x) / SR)):
                            print(line, flush=True)
                continue
            if ask.get('sides'):
                fine, kept = fine or Listener(FINE, FINE_REVISION).model, MM.known()[f"{ident}/{f['name']}"]
                with tempfile.TemporaryDirectory() as folder:
                    for t, kind in ask['sides']:
                        start = max(0, t - SIDE)
                        print(f'[{int(t // 60)}:{t % 60:05.2f} {kind}] {json.dumps(side(fine, nearby(ident, f["name"], kept, start, t + SIDE, folder), t - start, kind), ensure_ascii=False)}', flush=True)
                continue
            if ask.get('spelled'):
                speller, kept = speller or Speller(), MM.known()[f"{ident}/{f['name']}"]
                with tempfile.TemporaryDirectory() as folder:
                    for t, kind in ask['spelled']:
                        start = max(0, t - SPELLED)
                        print(f'[{int(t // 60)}:{t % 60:05.2f} {kind} spelled] {json.dumps(edge_spelled(speller, nearby(ident, f["name"], kept, start, t + SPELLED, folder), t - start, kind), ensure_ascii=False)}', flush=True)
                continue
            if ask.get('apart'):
                parter, kept = parter or Parter(), MM.known()[f"{ident}/{f['name']}"]
                with tempfile.TemporaryDirectory() as folder:
                    for t, kind in ask['apart']:
                        start = max(0, t - PARTED[0])
                        x = nearby(ident, f['name'], kept, start, t + PARTED[1], folder, HIFI, 2)
                        print(f'[{int(t // 60)}:{t % 60:05.2f} {kind} apart {t - start:.2f}] {json.dumps(edge_apart(parter, x, t - start))}', flush=True)
                continue
            if ask.get('around'):
                fine, speller, parter = fine or Listener(FINE, FINE_REVISION).model, speller or Speller(), parter or Parter()
                kept = MM.known()[f"{ident}/{f['name']}"]
                with tempfile.TemporaryDirectory() as folder:
                    for start, end in (p for a, b in ask['around'] for p in pieces(max(0, a), b)):
                        x = nearby(ident, f['name'], kept, start, end, folder, HIFI, 2)
                        got, *drawn = heard_apart(fine, speller, parter, x, start)
                        end = start + x.shape[1] / HIFI
                        at = f'{int(start // 60)}:{start % 60:05.2f} to {int(end // 60)}:{end % 60:05.2f}'
                        print(f'[{at} apart] {json.dumps(got, ensure_ascii=False, separators=(",", ":"))}\n[{at} voices] {drawn[0]}\n[{at} rest] {drawn[1]}', flush=True)
                continue
            if ask.get('pictures'):
                kept = MM.known()[f"{ident}/{f['name']}"]
                with tempfile.TemporaryDirectory() as folder:
                    for t in ask['pictures']:
                        start = max(0, t - DRAWN)
                        print(f'[{int(t // 60)}:{t % 60:05.2f} picture {t - start:.2f}] {picture(nearby(ident, f["name"], kept, start, t + DRAWN, folder))}', flush=True)
                continue
            listener = listener or Listener()
            if ask.get('edges'):
                for stop, back in ask['edges']:
                    print(edge(listener, ident, f['name'], stop, back), flush=True)
                continue
            if ask.get('through') or ask.get('last') or ask.get('parts'):
                wanted = ask.get('parts') or [(0 if ask.get('through') else max(0, int(f['secs']) - ask['last']), f['secs'])]
                with tempfile.TemporaryDirectory() as folder:
                    name = fetched(ident, f['name'], folder) if len(wanted) > FEW or ask.get('through') and f['secs'] > CHUNK * FEW else f['name']
                    for start, end in wanted:
                        for line in outline(listener, ident, name, min(end, f['secs']), start, every=not ask.get('through')):
                            print(line, flush=True)
                continue
            for start, secs in stretches(f['secs'], ask.get('every', 0)):
                said, speech = listener.hear(audio(ident, f['name'], start, secs))
                print(f'[{int(start // 60)}:{int(start % 60):02d}, {speech:.0%} speech] {blot(said)}', flush=True)
        except Exception as e:  # noqa: BLE001  (an item gone, or a file that won't decode: say so and go on)
            print(f'[{what}, {ident}, not heard: {type(e).__name__}: {str(e)[:120]}]', flush=True)
        time.sleep(library.PAUSE)
    print(f'\n{len(todo)} heard in {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4) or not all(a.isdigit() for a in sys.argv[1:3]) or not 1 <= int(sys.argv[1]) <= int(sys.argv[2]):
        sys.exit('which share, and of how many? listen.py 2 6')
    main(int(sys.argv[1]), int(sys.argv[2]), *sys.argv[3:])
