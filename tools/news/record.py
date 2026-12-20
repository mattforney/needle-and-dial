#!/usr/bin/env python3
"""Records the news: each day's pieces (news/YYYY-MM-DD.md, tools/news/newscopy.py) read by their anchors in the voices
cast for them (tools/voices/scripts.txt's "== news" blocks: NND News Radio's and WEMP News'), with the scripts'
pronunciations and the day's own.

A piece's stories are read a paragraph at a time, a breath between them, levelled as the takes are (-20 LUFS, peaks
under -2 dBTP) and kept at 64 kbit/s, which a voice alone needs. Its file is named by the day, the piece and its
content, so a piece recorded again is a new file. A piece that runs past the most its slot leaves it
(newscopy.budget) is read again a little quicker, up to SPEED_MOST; one still too long is listed as over, to cut. Each
piece is recorded with a seed from its voice and text, so recording it again gives the same reading.

Runs in a GitHub Action (.github/workflows/news.yml), which can reach Kokoro's weights on Hugging Face, and writes
OUT/<file>.mp3 and OUT/manifest.json: each day's pieces, with the text read, the copy's hash, the file, its length,
where its voice starts and ends, the speed, and the time the piece takes in its break (newscopy.took).

  python3 tools/news/record.py OUT --days 2027-01-11..2027-01-17
"""
import argparse, hashlib, json, os, sys, time, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'voices'))
sys.path.insert(0, HERE)
import newscopy  # noqa: E402
from audition import SR, log, trim  # noqa: E402
from package import NEWS, level, read_scripts, say, voiced  # noqa: E402

RATE = '64k'
LEAD, TAIL, BREATH = 0.05, 0.15, 0.45  # seconds of silence before the voice, after it, and between stories
SPEED_MOST = 1.06  # the quickest a piece is read to fit its slot: a little quicker than the voice's own pace


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--days', required=True, help='2027-01-11..2027-01-17, or days separated by commas')
    a = ap.parse_args()
    days = newscopy.days_of(a.days)
    _, blocks, problems = read_scripts()
    if problems:
        sys.exit('\n'.join(['tools/voices/scripts.txt:'] + problems))
    anchors = {b['station']['key']: b for b in blocks if b.get('news')}
    have, numbers = newscopy.takes(), newscopy.engine_numbers()
    copies = {}
    for day in days:
        if not os.path.exists(newscopy.path(day)):
            sys.exit(f'{day}: no copy, news/{day}.md')
        c, bad = newscopy.read(day)
        if bad:
            sys.exit('\n'.join([f'news/{day}.md:'] + bad))
        copies[day] = c
    import numpy as np
    import soundfile as sf
    import torch
    from model import Kokoro
    kokoro, t0 = Kokoro(), time.time()
    os.makedirs(a.out, exist_ok=True)
    manifest = {'note': 'Each day\'s news as recorded by tools/news/record.py: its pieces, for tools/news/approve.py to put on the air.',
                'made': kokoro.made, 'days': {}}

    def read_piece(text, voice, call, pron, speed):
        lang, parts = voice[0], []
        for para in text.split('\n'):
            torch.manual_seed(zlib.crc32(f'{voice}|{para}'.encode()))
            got = [r.audio.detach().cpu().numpy() if hasattr(r.audio, 'detach') else np.asarray(r.audio)
                   for r in kokoro.pipeline(lang)(say(para, call, pron, lang), voice=kokoro.voice(voice), speed=speed) if r.audio is not None]
            parts.append(trim(np.concatenate(got), np))
        gap = np.zeros(int(BREATH * SR), dtype=np.float32)
        body = [x for p in parts for x in (p, gap)][:-1]
        return np.concatenate([np.zeros(int(LEAD * SR), dtype=np.float32), *body, np.zeros(int(TAIL * SR), dtype=np.float32)])

    for day, c in copies.items():
        out = manifest['days'][day] = {'src': c['src'], 'pieces': {}}
        for key, (who, _) in newscopy.PIECES.items():
            p, b = c['p'][key], anchors[who]
            pron = {**read_scripts.pron, **b.get('pron', {}), **c['pron']}
            most, speed = newscopy.budget(key, have, numbers), 1.0
            for _ in range(3):
                audio = read_piece(p['text'], b['voice'], NEWS[who]['call'], pron, speed)
                wav = os.path.join(a.out, f'{day}-{key}.wav')
                sf.write(wav, audio, SR)
                tmp = os.path.join(a.out, f'{day}-{key}.mp3')
                raw = level(wav, tmp, RATE)
                os.remove(wav)
                v = voiced(tmp)
                if v[1] <= most or speed >= SPEED_MOST:
                    break
                speed = min(SPEED_MOST, round(speed * v[1] / (most - 0.5), 3))  # quicker, to end half a second inside
                log(f'  {day} {key}: {v[1]:.1f} s, past its {most:.1f}; again at {speed}')
            body = open(tmp, 'rb').read()
            name = f'{day}-{key}-{hashlib.sha256(body).hexdigest()[:10]}.mp3'
            os.replace(tmp, os.path.join(a.out, name))
            over = round(v[1] - most, 1) if v[1] > most else 0
            out['pieces'][key] = {'file': name, 'text': p['text'], 'sources': p['sources'], 'copy': p['hash'], 'voice_name': b['voice'],
                                  'seconds': round(len(audio) / SR, 2), 'voice': v, 'speed': speed, 'raw_lufs': round(raw, 1),
                                  'most': most, 'took': newscopy.took(key, v[1], have, numbers), **({'over': over} if over else {})}
            log(f"  {day} {key}: {v[1]:.1f} s of {most:.1f}" + (f' at {speed}' if speed != 1.0 else '') + (f', {over} s over: cut it' if over else ''))
        log(f'{day}: {sum(x["voice"][1] for x in out["pieces"].values()):.0f} s of news')
    with open(os.path.join(a.out, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    over = [f'{d} {k}' for d, x in manifest['days'].items() for k, p in x['pieces'].items() if p.get('over')]
    log(f'done in {time.time() - t0:.0f} s' + (f"; too long, to cut: {', '.join(over)}" if over else ''))


if __name__ == '__main__':
    main()
