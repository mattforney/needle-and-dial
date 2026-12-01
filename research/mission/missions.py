#!/usr/bin/env python3
"""Mission Control, fourth pass: what it takes to add Apollo 8 to 17 beside Apollo 11.

Runs on GitHub's servers (the push workflow mission-missions.yml), which can reach the Archive. Writes beside itself:
  texts/      each mission's Mission Commentary transcript as the Archive's OCR read it (ASnn_PAO, and ASnn_PAC
              where the item has one), gzipped: every page is headed with the mission elapsed time (GET) and the
              commentary's number, which the tape log gives for each tape ("Mission Commentary 1-43")
  hum.json    three sample stretches of each mission's tapes (early, middle, late in the mission): how much of
              the sound is 60 Hz mains hum (the share of 100 ms frames it makes up most of, as Apollo 11's
              80%), and the pure tones in them (the Quindar tones, 2,525 and 2,475 Hz, show the speed is right)
"""
import collections, gzip, json, os, re, subprocess, time, urllib.parse, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'needle-and-dial Mission Control survey (https://github.com/mattforney/needle-and-dial)'
RATE = 16000
MISSIONS = ['Apollo8', 'Apollo9', 'Apollo10', 'Apollo11Audio', 'Apollo12Audio', 'Apollo14', 'Apollo15', 'Apollo16', 'Apollo17']

def fetch(url, binary=False):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=300) as r:
                b = r.read(); return b if binary else b.decode('utf-8', 'replace')
        except Exception:
            if k == 3: raise
            time.sleep(5 * (k + 1))

def texts():
    os.makedirs(os.path.join(HERE, 'texts'), exist_ok=True)
    got = {}
    for item in MISSIONS:
        meta = json.loads(fetch('https://archive.org/metadata/' + item))
        names = [f['name'] for f in meta.get('files', [])]
        want = [n for n in names if re.search(r'_(PAO|PAC)_djvu\.txt$', n)]
        got[item] = []
        for n in want:
            try:
                b = fetch('https://archive.org/download/' + item + '/' + urllib.parse.quote(n), binary=True)
                with gzip.open(os.path.join(HERE, 'texts', n.replace('_djvu.txt', '.txt.gz')), 'wb') as g: g.write(b)
                got[item].append({'file': n, 'bytes': len(b)})
            except Exception as e: got[item].append({'file': n, 'error': str(e)[:160]})
        print(item, got[item], flush=True)
    json.dump(got, open(os.path.join(HERE, 'texts', 'index.json'), 'w'), indent=1)

def pcm(item, name, start, dur):
    url = 'https://archive.org/download/' + urllib.parse.quote(item) + '/' + urllib.parse.quote(name)
    p = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-ss', str(start), '-t', str(dur), '-i', url, '-ac', '1', '-ar', str(RATE), '-f', 's16le', '-'],
                       capture_output=True, timeout=2400)
    return np.frombuffer(p.stdout, dtype=np.int16)

def analyse(x):
    """hum: the share of 100 ms frames (not near silent) in which 50 to 70 Hz holds most of the energy;
    tones: frequencies (to 10 Hz) of frames that are nearly a pure tone, most common first (as tracks.py)."""
    n = RATE // 10; w = np.hanning(n); hum = frames = 0; c = collections.Counter()
    for i in range(0, len(x) - n, n):
        f = x[i:i + n].astype(np.float64); rms = np.sqrt(np.mean(f * f)) / 32768
        if rms < 0.003: continue
        s = np.abs(np.fft.rfft(f * w)) ** 2; frames += 1
        if s[5:8].sum() / s.sum() > 0.5: hum += 1
        k = int(np.argmax(s[5:])) + 5
        if rms >= 0.01 and s[k - 2:k + 3].sum() / s.sum() > 0.6: c[int(round(k * RATE / n, -1))] += 1
    f = x.astype(np.float64) / 32768
    return {'level': round(float(20 * np.log10(np.sqrt(np.mean(f * f)) + 1e-9)), 1), 'frames': frames,
            'hum_share': round(hum / frames, 3) if frames else None, 'tones': c.most_common(6)}

def hum():
    tapes = json.load(open(os.path.join(HERE, 'commentary.json')))
    out = []
    for item in MISSIONS:
        files = [f['name'] for t in tapes.get(item, []) for f in t['files'] if f['secs'] > 3600]
        if not files: continue
        for name in [files[0], files[len(files) // 2], files[-1]]:
            try: r = dict({'item': item, 'file': name}, **analyse(pcm(item, name, 1800, 900)))
            except Exception as e: r = {'item': item, 'file': name, 'error': str(e)[:200]}
            print(json.dumps(r), flush=True)
            out.append(r)
    json.dump(out, open(os.path.join(HERE, 'hum.json'), 'w'), indent=1)

if __name__ == '__main__':
    texts()
    hum()
