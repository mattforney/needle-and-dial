#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The sound around each place KOTW stops a show or brings it back, drawn to be looked at, from the logs of a round of
`pictures` (research/kotw/listen.py). A transcript says nothing of music, so a stop can be right by its words and still
cut off a song's last note, or split a jingle in two (Matt's marks on the second clips, 24 Dec 2026).

    gh api repos/OWNER/REPO/actions/jobs/JOB/logs > JOB.log      # one for each share of the round
    python3 research/kotw/draw.py *.log [--out DIR] [--span 6]   # writes DIR/pictures.html

Time runs left to right and pitch upward, and the brighter, the louder; the green line is the stop or the return. The
words heard there are under each picture, if the same logs have a round of `sides` or a look at that second. A stop
belongs after a song's or a jingle's last note has died and its host's last word; a return, where the show's own music
starts or right before its first word.
"""
import argparse
import base64
import html
import json
import os
import re
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BANDS, SHADES, PER = 32, '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-', 20  # as listen.py draws them: bands of pitch, 1.2 dB a shade, columns a second
RANGE = 52 / 1.2  # shades from black to the brightest: 52 dB under the picture's loudest
LINE = re.compile(r'\[(\d+):([\d.]+) (picture|stop|return|look) ?([\d.]*)\] (.+)$')
STYLE = '''body{font:14px/1.4 system-ui,sans-serif;margin:16px;max-width:1280px}figure{margin:0 0 18px}figcaption{margin-bottom:3px}
.p{position:relative}.p img{display:block;width:100%;height:128px;image-rendering:pixelated}.p i{position:absolute;top:-3px;bottom:-3px;width:1px;background:#0c0;outline:1px solid #fff}
.t,.w{position:relative;height:15px;font-size:11px;color:#555}.w{height:42px;color:#808}.t span,.w span{position:absolute;white-space:nowrap}'''


def png(rows, palette):
    """An image of palette indices, a row of bytes at a time from the top."""
    part = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))  # noqa: E731
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', len(rows[0]), len(rows), 8, 3, 0, 0, 0)) + part(b'PLTE', b''.join(palette)) + part(
        b'IDAT', zlib.compress(b''.join(b'\0' + r for r in rows))) + part(b'IEND', b'')


def colour(v):
    """Black through purple and orange to pale yellow, for 0 to 1."""
    return bytes(int(255 * min(1, max(0, c))) for c in (1.6 * v - 0.1, 1.6 * v - 0.55, 0.35 + 0.9 * v if v < 0.4 else 0.71 - 1.1 * (v - 0.4) if v < 0.75 else 1.2 * (v - 0.45)))


def read(paths):
    """({(recording, second): (what, the shades of its columns, seconds of them before the edge)}, {the same: the words heard,
    each [when it starts, when it ends, the word] in hundredths of a second from the edge}) of some logs."""
    drawn, said, on = {}, {}, None
    for p in paths:
        with open(p, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = re.sub(r'^\d{4}-\d\d-\d\dT[\d:.]+Z ', '', line.rstrip('\n'))
                if line.startswith('## '):
                    on = [x.strip() for x in line[3:].split(' | ')]
                m = LINE.match(line)
                if not m or not on or len(on) < 5:
                    continue
                at = (f'{on[1]}/{on[3]}', round(60 * int(m[1]) + float(m[2]), 2))
                if m[3] == 'picture':
                    drawn[at] = (on[0], [SHADES.index(c) for c in m[5]], float(m[4]))
                else:
                    said[at] = json.loads(m[5])['w']
    return drawn, said


def figure(at, what, shades, before, words, span):
    """One picture, `span` seconds either side of the edge, with the recording's own time under it and the words."""
    first, n = round((before - span) * PER), 2 * span * PER
    column = lambda k: shades[k * BANDS:(k + 1) * BANDS] if 0 <= k < len(shades) // BANDS else [0] * BANDS  # noqa: E731
    columns = [column(first + k) for k in range(n)]
    top = sorted(x for c in columns for x in c)[int(0.995 * n * BANDS)]
    image = png([bytes(c[b] for c in columns) for b in reversed(range(BANDS))], [colour(min(1, max(0, (k - top + RANGE) / RANGE))) for k in range(len(SHADES))])
    left = lambda s: f'{100 * (s + span) / (2 * span):.2f}%'  # noqa: E731
    times = ''.join(f'<span style="left:{left(s - at[1])}">{s // 60}:{s % 60:02d}</span>' for s in range(max(0, int(at[1] - span) + 1), int(at[1] + span) + 1))
    heard = ''.join(f'<span style="left:{left(w[0] / 100)};top:{13 * (k % 3)}px">{html.escape(w[2])}</span>' for k, w in enumerate(x for x in words if abs(x[0]) < 100 * span))
    return (f'<figure><figcaption><b>{html.escape(what)}</b>, {html.escape(at[0].split("/", 1)[1])}, {int(at[1] // 60)}:{at[1] % 60:05.2f}</figcaption><div class="p">'
            f'<img alt="" src="data:image/png;base64,{base64.b64encode(image).decode()}"><i style="left:50%"></i></div><div class="t">{times}</div><div class="w">{heard}</div></figure>')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('logs', nargs='+')
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'listen'))
    ap.add_argument('--span', type=int, default=6, help='seconds either side of the edge')
    a = ap.parse_args()
    drawn, said = read(a.logs)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, 'pictures.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>The sound where KOTW’s shows stop</title><style>{STYLE}</style>')
        f.write('\n'.join(figure(at, *drawn[at], said.get(at, []), a.span) for at in sorted(drawn)))
    print(f'{path}: {len(drawn)} drawn, {sum(at in said for at in drawn)} with their words')


if __name__ == '__main__':
    main()
