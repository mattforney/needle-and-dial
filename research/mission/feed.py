#!/usr/bin/env python3
"""Mission Control, second pass: NASA's tape log, and how much of the mission feed is talk.

Runs on GitHub's servers (the push workflow mission-feed.yml). Writes beside itself:
  tapelog_djvu.txt  the OCR text of NASA's audio archive metadata list (every tape: mission, description,
                    GMT and mission elapsed time at its start and end), from the Apollo 11 item
  texts.json        which text files (tape logs, PAO transcripts) each mission item carries
  talk.json         per sample file: the share of seconds with someone talking, and the quiet stretches,
                    from each second's loudness against the file's own noise floor (ffmpeg)
"""
import concurrent.futures as cf, json, os, re, statistics, subprocess, tempfile, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'needle-and-dial Mission Control survey (https://github.com/mattforney/needle-and-dial)'

def fetch(url, binary=False):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120) as r:
                b = r.read(); return b if binary else b.decode('utf-8', 'replace')
        except Exception:
            if k == 3: raise
            time.sleep(3 * (k + 1))

def per_second(item, name, cap):
    """Each second's RMS level (dBFS), the file's first cap seconds."""
    url = 'https://archive.org/download/' + urllib.parse.quote(item) + '/' + urllib.parse.quote(name)
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as t: out = t.name
    af = f"aresample=8000,asetnsamples=n=8000:p=0,astats=metadata=1:reset=1,ametadata=mode=print:key=lavfi.astats.Overall.RMS_level:file={out}"
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-t', str(cap), '-i', url, '-ac', '1', '-af', af, '-f', 'null', '-'], capture_output=True, text=True, timeout=3000)
    vals = []
    for m in re.finditer(r'RMS_level=(\S+)', open(out).read()):
        v = m.group(1); vals.append(-120.0 if 'inf' in v else float(v))
    os.unlink(out)
    if not vals: raise RuntimeError('no levels: ' + p.stderr[-200:])
    return vals

def talk(vals):
    """Talk: a second louder than the noise floor (the 10th percentile) by 10 dB or by a third of the way
    to the loud end (95th percentile), whichever is more; a second next to one also counts (breaths, pauses
    between words). Quiet stretches are runs of seconds that don't count."""
    s = sorted(v for v in vals if v > -110) or [-120.0]
    q = lambda p: s[min(len(s) - 1, int(p * len(s)))]
    floor, loud = q(0.10), q(0.95)
    thr = floor + max(10.0, (loud - floor) / 3)
    hot = [v > thr for v in vals]
    act = [hot[i] or (i > 0 and hot[i - 1]) or (i + 1 < len(hot) and hot[i + 1]) for i in range(len(hot))]
    runs, n = [], 0
    for a in act + [True]:
        if a:
            if n: runs.append(n)
            n = 0
        else: n += 1
    return {'secs': len(vals), 'floor': round(floor, 1), 'median': round(q(0.5), 1), 'loud': round(loud, 1), 'threshold': round(thr, 1),
            'talk_share': round(sum(act) / len(act), 3), 'quiet_30s': sum(1 for r in runs if r >= 30), 'quiet_2m': sum(1 for r in runs if r >= 120),
            'quiet_5m': sum(1 for r in runs if r >= 300), 'longest_quiet': max(runs) if runs else 0,
            'quiet_in_runs_2m_plus': round(sum(r for r in runs if r >= 120) / len(vals), 3),
            'by_10min': [round(sum(act[i:i + 600]) / len(act[i:i + 600]), 2) for i in range(0, len(act), 600)]}

def main():
    meta = json.loads(fetch('https://archive.org/metadata/Apollo11Audio'))
    names = [f['name'] for f in meta['files']]
    log = next(n for n in names if re.search(r'Metadata_djvu\.txt$', n))
    open(os.path.join(HERE, 'tapelog_djvu.txt'), 'w').write(fetch('https://archive.org/download/Apollo11Audio/' + urllib.parse.quote(log)))
    texts = {}
    for item in ['Apollo1', 'Apollo4Audio', 'Apollo7', 'Apollo8', 'Apollo9', 'Apollo10', 'Apollo11Audio', 'Apollo12Audio', 'Apollo13Audio', 'Apollo14', 'Apollo15', 'Apollo16', 'Apollo17',
                 'Apollo-soyuzTestProgram', 'ApolloSoyuzTestProgramastpAudio', 'Gemini7-6', 'Gemini8', 'Skylab1-2', 'Skylab3', 'Skylab4', 'STS-1', 'NasaAudioHighlightReels']:
        try:
            m = json.loads(fetch('https://archive.org/metadata/' + item))
            texts[item] = [{'name': f['name'], 'size': int(f.get('size') or 0)} for f in m.get('files', []) if re.search(r'\.(txt|pdf)$', f['name'], re.I)]
        except Exception as e: texts[item] = {'error': str(e)[:120]}
    json.dump(texts, open(os.path.join(HERE, 'texts.json'), 'w'), indent=1)
    print('tape log and text lists saved', flush=True)

    sample = [('Apollo11Audio', f'{n}-AAA.mp3', 14400) for n in (155, 160, 165, 170, 175, 180, 185)] + [
        ('Apollo17', '787-AAA.mp3', 14400), ('Apollo8', '004-AAA.mp3', 14400), ('Apollo12Audio', '364-AAA.mp3', 14400),
        ('Apollo13Audio', '405-AAA_TRACK-1.mp3', 10800), ('Gemini7-6', '2019.mp3', 14400), ('STS-1', '605-AAB.mp3', 14400),
        ('Skylab1-2', '088-AAB.mp3', 14400), ('NASA222_Apollo13', 'NASA 222 cleaned-levelated.mp3', 14400),
        ('NasaAudioHighlightReels', 'Apollo11Highlights.mp3', 14400), ('NasaAudioHighlightReels', 'Apollo15Highlights.mp3', 14400)]
    res = []
    def one(a):
        item, name, cap = a
        try: r = talk(per_second(item, name, cap))
        except Exception as e: r = {'error': str(e)[:200]}
        r.update({'item': item, 'file': name}); print('talk', item, name, r.get('talk_share'), r.get('longest_quiet'), flush=True); return r
    with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(one, sample))
    json.dump(res, open(os.path.join(HERE, 'talk.json'), 'w'), indent=1)

if __name__ == '__main__': main()
