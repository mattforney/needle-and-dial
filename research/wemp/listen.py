#!/usr/bin/env python3
"""A listening page for the seventh pass's measurements (research/wemp/clocks.py): a few recordings of each WEMP show,
each a timeline of the stretches heard again on other days (a spot, a jingle, an ID, a bumper), every stretch with
buttons that play the moments around its start and its end from the Archive. For checking by ear what the measurements
say are breaks, before the shows' own clocks are built on them.

  python3 research/wemp/listen.py [--data research/library] [--out DIR]

writes DIR/index.html. The page plays each recording from archive.org's download address, as the radio does, so it
lives on the site (a branch preview's build writes it, tools/build.py --preview), not as an artifact, whose pages
can't play another site's audio.
"""
import argparse, collections, gzip, json, os, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# (show, its name, the days to list, a note): the recordings on the page. One leaves it once Matt has heard it and its
# clock is adjusted (his call of 17 Dec 2026): Imus's, Heather Wade's, RM World Travel's, Gordon Deal's, Hendrie's three
# nights and Limbaugh's have. Hendrie's six still on WEMP's clock went on at his call of 18 Dec 2026.
# A stretch of a kind his calls named, labelled in its row: what it was where he heard it
LABELS = {('imus', 18): 'the hour’s return cue', ('hendrie', 27): 'Hendrie’s sweeper',
          **{('hendrie', c): 'a bumper at one of 21 Dec 2009’s breaks' for c in (55, 63, 83, 100, 103, 104)}}
PICKS = [
    ('hendrie', 'The Phil Hendrie Show', ['2009-12-22'], 'Tue 22 Dec’s night: the sweeper marks each bottom-of-the-hour break; the others '
     'should come about 14 and 35 minutes in, mostly where music is marked.', 'music'),
    ('hendrie', 'The Phil Hendrie Show', ['2009-12-23'], 'Wed 23 Dec’s night: the sweeper marks each bottom-of-the-hour break; hour two has '
     'no music marked for its others.', 'music'),
    ('hendrie', 'The Phil Hendrie Show', ['2000-12-22'], 'Fri 25 Dec’s night, from the original run: nothing in it recurs on another night. '
     '1999’s breaks came about 10, 18 and 32 minutes into each hour.', 'music'),
    ('hendrie', 'The Phil Hendrie Show', ['2009-12-28'], 'Mon 28 Dec’s night: the sweeper marks each bottom-of-the-hour break; the others '
     'should be near the marks about 14 and 35 minutes in.', 'music'),
    ('hendrie', 'The Phil Hendrie Show', ['2009-12-29'], 'Tue 29 Dec’s night: the sweeper marks the bottom of hours two and three, music '
     'hour one’s; a bumper from 21 Dec’s 15:41 break plays in hour three at 33:48.', 'music'),
    ('hendrie', 'The Phil Hendrie Show', ['2002-01-04'], 'Fri 1 Jan’s night, from the original run: nothing in it recurs on another night. '
     '1999’s breaks came about 10, 18 and 32 minutes into each hour.', 'music'),
    ('leykis', 'The Tom Leykis Show', ['2003-12-26'], 'A best-of (its files say so): half-minute stretches in runs.'),
    ('leykis', 'The Tom Leykis Show', ['2004-12-13'], 'An ordinary day.'),
]
GAP = 45  # stretches this close are one
# Music, for a recording marked 'music' in PICKS: a break that nothing recurs at may still have its bumper music. A run
# of seconds under MUSIC_LEF percent low-energy frames (research/wemp/clocks.py's lef) through gaps of MUSIC_GAP,
# MUSIC_MIN seconds or longer, runs MUSIC_JOIN or less apart joined: the measure Midnight in the Desert's breaks were
# first found by. Marked where no stretch is within GAP of it.
MUSIC_LEF, MUSIC_GAP, MUSIC_MIN, MUSIC_JOIN = 18, 2, 8, 30


def url(item, name):
    return 'https://archive.org/download/' + urllib.parse.quote(item, safe='') + '/' + '/'.join(urllib.parse.quote(p, safe='') for p in name.split('/'))


def music(lef):
    """Where a recording's music is, from its low-energy rate a second: [[start, end), ...] in seconds."""
    runs, cur, last = [], None, None
    for t, v in enumerate(list(lef) + [None] * (MUSIC_GAP + 1)):
        if v is not None and v < MUSIC_LEF:
            cur, last = (t if cur is None else cur), t
        elif cur is not None and t - last > MUSIC_GAP:
            if last + 1 - cur >= MUSIC_MIN:
                if runs and cur - runs[-1][1] <= MUSIC_JOIN:
                    runs[-1][1] = last + 1
                else:
                    runs.append([cur, last + 1])
            cur = None
    return runs


def recordings(data):
    out = []
    cache = {}
    for show, name, days, note, *more in PICKS:
        if show not in cache:
            with gzip.open(os.path.join(data, f'clocks_{show}.json.gz'), 'rt', encoding='utf-8') as f:
                cache[show] = json.load(f)
        d = cache[show]
        dates = collections.defaultdict(set)  # each recording's days
        for x in d['files']:
            for _s, _t, c in x.get('rec', []):
                dates[c].add(x['dt'])
        alldays = len({x['dt'] for x in d['files']})
        for x in d['files']:
            if x['dt'] not in days or 'error' in x:
                continue
            blocks = []
            for s, t, c in sorted(x['rec']):
                if blocks and s - blocks[-1][1] <= GAP:
                    blocks[-1][1] = max(blocks[-1][1], t)
                    blocks[-1][2].add(c)
                else:
                    blocks.append([s, t, {c}])
            rows = []
            for s, t, cs in blocks:
                n = max(len(dates[c]) for c in cs)
                rows.append([round(s, 1), round(t, 1), n, next((LABELS[(show, c)] for c in sorted(cs) if (show, c) in LABELS), '')])
            if 'music' in more:  # music on this day alone, away from every stretch
                rows = sorted(rows + [[float(a), float(b), 1, 'music'] for a, b in music(x['lef'])
                                      if all(b + GAP < s or t + GAP < a for s, t, _cs in blocks)])
            out.append({'show': name, 'day': x['dt'], 'file': x['f'], 'url': url(x['i'], x['f']), 'secs': x['secs'], 'note': note,
                        'days': alldays, 'rows': rows})
    return out


PAGE = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Where WEMP's shows break</title>
<meta name="claude:search" content="A listening page for checking where measurements found breaks in WEMP's talk-show recordings. Each recording is a timeline with the stretches heard again on other days marked; buttons play the moments around each stretch's start or end from the Internet Archive. Like a radio editor's cue sheet.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400;600;800&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffe3dc,#1c1512);--card:light-dark(#fff6f2,#2a201b);--ink:light-dark(#1a1817,#f3e9e4);--mute:light-dark(#5e5450,#b8aaa3);--teal:light-dark(#0d7680,#4fb3bc);--claret:light-dark(#990f3d,#e0638f);--line:light-dark(#e8c6bc,#4a3a33)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Libre Franklin",system-ui,sans-serif;overflow-x:clip;padding-bottom:84px}
main{max-width:1240px;margin:0 auto;padding:0 16px}
h1{font-weight:800;font-size:clamp(32px,5vw,48px);line-height:1.05;margin:28px 0 10px}
h2{font-weight:800;font-size:22px;line-height:1.2;margin:0 0 4px}
p{max-width:70ch}.mute{color:var(--mute)}
button{font:600 15px "Libre Franklin",system-ui,sans-serif;min-height:44px;padding:0 14px;border-radius:8px;border:1px solid var(--teal);background:transparent;color:var(--teal);cursor:pointer}
button:focus-visible{outline:3px solid var(--claret);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body><main>
<h1>Where WEMP's shows break, by ear</h1>
<p>Each bar is one recording. The marks on it are stretches heard again on other days (a spot, a jingle, an ID, a bumper), which is what the measurements take for the show's breaks. <b>In</b> plays from four seconds before a stretch begins, <b>out</b> from eight before it ends. Fourteen seconds each.</p>
<p class="mute">The recordings play from the Internet Archive. A stretch's "days" is how many of the beta's days of the show have it. A claret mark is a stretch named in its row, of a kind heard at a break before, or music heard on that day alone, where a break that nothing else marks may be.</p>
<style>
section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}
.bar{position:relative;height:44px;margin:12px 0 6px;border-radius:6px;background:light-dark(#f3d3c9,#3a2d27);overflow:hidden}
.bar i{position:absolute;top:0;bottom:0;background:var(--teal);opacity:.85}
.bar i.cue{background:var(--claret);opacity:1}
.bar b{position:absolute;top:0;bottom:0;width:1px;background:var(--ink);opacity:.35}
.ticks{position:relative;height:18px;font-size:13px;color:var(--mute)}.ticks span{position:absolute;transform:translateX(-50%)}
table{border-collapse:collapse;width:100%;margin-top:8px}th,td{text-align:start;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:middle}th{font-size:13px;color:var(--mute);font-weight:600}
td.k{white-space:nowrap;font-variant-numeric:tabular-nums}td.btn{white-space:nowrap}td.btn button{margin-inline-end:6px}
details summary{cursor:pointer;color:var(--teal);font-weight:600;min-height:44px;display:flex;align-items:center}
#player{position:fixed;left:0;right:0;bottom:0;background:var(--ink);color:var(--bg);display:flex;gap:12px;align-items:center;padding:10px 16px;flex-wrap:wrap}
#player button{border-color:var(--bg);color:var(--bg)}#now{flex:1;min-width:12em}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal}.stack td:empty{display:none}}
</style>
<div id="list"></div>
</main>
<div id="player"><span id="now">Nothing playing</span><button id="stop" type="button">Stop</button></div>
<audio id="a" preload="none"></audio>
<script type="application/json" id="data">__DATA__</script>
<script>
{
const R = JSON.parse(document.getElementById('data').textContent);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const hms = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
const list = document.getElementById('list');
list.innerHTML = R.map((r, i) => {
  const ticks = []; for (let t = 0; t <= r.secs; t += (r.secs > 5400 ? 1800 : 600)) ticks.push(t);
  const marks = r.rows.map(([s, t, n, cue]) => `<i class="${cue ? 'cue' : ''}" style="left:${(100 * s / r.secs).toFixed(3)}%;width:${Math.max(0.25, 100 * (t - s) / r.secs).toFixed(3)}%" title="${hms(s)}–${hms(t)}"></i>`).join('');
  const lines = ticks.map((t) => `<b style="left:${(100 * t / r.secs).toFixed(3)}%"></b>`).join('');
  const rows = r.rows.map(([s, t, n, cue], j) => `<tr><td class="k">${hms(s)}–${hms(t)}</td><td class="k">${Math.round(t - s)} s</td><td>${n} of ${r.days}${cue ? ' · ' + esc(cue) : ''}</td><td class="btn"><button type="button" data-r="${i}" data-t="${Math.max(0, s - 4)}" data-w="in ${hms(s)}">In</button><button type="button" data-r="${i}" data-t="${Math.max(0, t - 8)}" data-w="out ${hms(t)}">Out</button></td></tr>`).join('');
  return `<section><h2>${esc(r.show)} · ${esc(r.day)}</h2><p class="mute">${esc(r.note)} ${hms(r.secs)} long; <a href="${esc(r.url)}">the file</a>.</p>
    <div class="bar">${lines}${marks}</div><div class="ticks">${ticks.map((t) => `<span style="left:${(100 * t / r.secs).toFixed(3)}%">${hms(t)}</span>`).join('')}</div>
    <details${i < 2 ? ' open' : ''}><summary>${r.rows.length} stretches</summary><table class="stack"><thead><tr><th>Stretch</th><th>Length</th><th>Days with it</th><th>Listen</th></tr></thead><tbody>${rows}</tbody></table></details></section>`;
}).join('');
const a = document.getElementById('a'), now = document.getElementById('now');
let stopAt = null, label = '';
const play = (src, t, what) => {
  clearTimeout(stopAt);
  label = what;
  const go = () => { a.currentTime = t; a.play().catch(() => { now.textContent = 'The browser kept it from playing: press again.'; }); stopAt = setTimeout(() => a.pause(), 14000); };
  if (a.dataset.src !== src) { a.dataset.src = src; a.src = src; now.textContent = 'Loading ' + what + '…'; a.addEventListener('loadedmetadata', go, { once: true }); a.load(); } else go();
};
list.addEventListener('click', (e) => { const b = e.target.closest('button[data-r]'); if (!b) return; const r = R[+b.dataset.r]; play(r.url, +b.dataset.t, r.show + ', ' + r.day + ', ' + b.dataset.w); });
a.addEventListener('timeupdate', () => { if (!a.paused) now.textContent = label + ' · at ' + hms(a.currentTime); });
a.addEventListener('error', () => { now.textContent = 'The Archive did not give the file just now.'; });
document.getElementById('stop').addEventListener('click', () => { clearTimeout(stopAt); a.pause(); now.textContent = 'Stopped'; });
}
</script>
</body></html>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(ROOT, 'research', 'library'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'listen'))
    a = ap.parse_args()
    recs = recordings(a.data)
    os.makedirs(a.out, exist_ok=True)
    data = json.dumps(recs, ensure_ascii=False).replace('<', '\\u003c')
    with open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE.replace('__DATA__', data))
    print(os.path.join(a.out, 'index.html'), sum(len(r['rows']) for r in recs), 'stretches in', len(recs), 'recordings')


if __name__ == '__main__':
    main()
