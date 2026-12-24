#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Mission Control, third pass: which of Apollo 13's seven tracks carries the commentary, and whether the files
play at the right speed; and a speech detector tried on tapes whose talk is known.

Runs on GitHub's servers (the push workflow mission-tracks.yml). For each sample (the first stretch of a file):
  speech   the share of seconds with speech in them (WebRTC's voice-activity detector, mode 2, on 30 ms frames;
           a second counts when a third of its frames do), and the longest run of seconds without
  quindar  the pure tones the file holds: CAPCOM's Quindar tones are 2,525 Hz (key down) and 2,475 Hz (release),
           so a file played at the wrong speed shows them shifted by the same factor
Writes tracks.json beside itself.
"""
import collections, json, os, subprocess, urllib.parse
import numpy as np, webrtcvad

HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 16000

def pcm(item, name, start, dur):
    url = 'https://archive.org/download/' + urllib.parse.quote(item) + '/' + urllib.parse.quote(name)
    p = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-ss', str(start), '-t', str(dur), '-i', url, '-ac', '1', '-ar', str(RATE), '-f', 's16le', '-'],
                       capture_output=True, timeout=2400)
    return np.frombuffer(p.stdout, dtype=np.int16)

def speech(x):
    vad, n = webrtcvad.Vad(2), int(RATE * 0.03)
    flags = np.array([vad.is_speech(x[i * n:(i + 1) * n].tobytes(), RATE) for i in range(len(x) // n)], dtype=bool)
    per = int(round(1 / 0.03))
    secs = np.array([flags[i:i + per].mean() >= 1 / 3 for i in range(0, len(flags) - per + 1, per)])
    runs, r = [], 0
    for s in list(secs) + [True]:
        if s:
            if r: runs.append(r)
            r = 0
        else: r += 1
    return {'secs': int(len(secs)), 'speech_share': round(float(secs.mean()), 3) if len(secs) else 0, 'longest_quiet': max(runs) if runs else 0,
            'quiet_2m': sum(1 for q in runs if q >= 120), 'by_10min': [round(float(secs[i:i + 600].mean()), 2) for i in range(0, len(secs), 600)]}

def tones(x):
    """Frequencies (to 10 Hz) of 100 ms frames that are nearly a pure tone and not quiet, most common first."""
    n = RATE // 10; w = np.hanning(n); c = collections.Counter()
    for i in range(0, len(x) - n, n):
        f = x[i:i + n].astype(np.float64); rms = np.sqrt(np.mean(f * f)) / 32768
        if rms < 0.01: continue
        s = np.abs(np.fft.rfft(f * w)) ** 2; k = int(np.argmax(s[5:])) + 5
        if s[k - 2:k + 3].sum() / s.sum() > 0.6: c[int(round(k * RATE / n, -1))] += 1
    return c.most_common(8)

def level(x):
    f = x.astype(np.float64) / 32768
    return round(float(20 * np.log10(np.sqrt(np.mean(f * f)) + 1e-9)), 1)

def main():
    samples = [('Apollo13Audio', f'405-AAA_TRACK-{k}.mp3', 0, 3600) for k in range(1, 8)] + [
        ('Apollo13Audio', f'414-AAA_TRACK-{k}.mp3', 0, 1800) for k in range(1, 7)] + [
        ('Apollo11Audio', '160-AAA.mp3', 0, 3600), ('Apollo11Audio', '180-AAA.mp3', 0, 3600), ('Apollo17', '787-AAA.mp3', 0, 3600),
        ('NASA222_Apollo13', 'NASA 222 cleaned-levelated.mp3', 0, 1800), ('NasaAudioHighlightReels', 'Apollo11Highlights.mp3', 0, 1800)]
    out = []
    for item, name, st, dur in samples:
        try:
            x = pcm(item, name, st, dur)
            r = {'item': item, 'file': name, 'from': st, 'level': level(x), 'tones': tones(x)}; r.update(speech(x))
        except Exception as e: r = {'item': item, 'file': name, 'error': str(e)[:200]}
        print(json.dumps({k: r.get(k) for k in ('file', 'level', 'speech_share', 'longest_quiet', 'tones')}), flush=True)
        out.append(r)
    json.dump(out, open(os.path.join(HERE, 'tracks.json'), 'w'), indent=1)

if __name__ == '__main__': main()
