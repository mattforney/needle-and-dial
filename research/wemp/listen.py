#!/usr/bin/env python3
"""A listening page for the seventh pass's measurements (research/wemp/clocks.py): a few recordings of each WEMP show,
each a timeline of the stretches heard again on other days (a spot, a jingle, an ID, a bumper), every stretch with
buttons that play the moments around its start and its end from the Archive. For checking by ear what the measurements
say are breaks, before the shows' own clocks are built on them. Above them, short clips to mark (Matt's go-ahead of 18
Dec 2026, so he needn't hear whole recordings): each break a finder places, right or wrong, and where it can't decide,
its likeliest spots, a break or not; the marks are kept in the browser and copied out to paste back.

  python3 research/wemp/listen.py [--data research/library] [--out DIR]

writes DIR/index.html. The page plays each recording from archive.org's download address, as the radio does, so it
lives on the site (a branch preview's build writes it, tools/build.py --preview), not as an artifact, whose pages
can't play another site's audio.
"""
import argparse, collections, gzip, json, os, random, re, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# (show, its name, the days to list, a note): the recordings on the page. One leaves it once Matt has heard it and its
# clock is adjusted (his call of 17 Dec 2026): Imus's, Heather Wade's, RM World Travel's, Gordon Deal's, Hendrie's five
# nights and Limbaugh's have. Hendrie's six then on WEMP's clock went on at his call of 18 Dec 2026; his 28 and 29 Dec
# 2009 moved to the clips to mark (research/wemp/hendrie_checks.json, own-clocks' research/wemp/hendrie_find.py --checks).
# His marks of 18 Dec 2026 settled 25 Dec 2002's every break (CHECK_C2C, the night checked whole) and one of each other
# measured night (CHECKED_C2C), and placed Hendrie's 28 and 29 Dec but for three hours' third breaks, which his marks
# and note later that night settled. Hendrie's 22 Dec 2000 and 4 Jan 2002 left at his notes of 19 Dec 2026 on their music,
# their hours on their own breaks (own-clocks' research/wemp/hendrie_heard.json); the breaks he didn't name, found the
# same way, came on as clips, and his marks that afternoon called all nine right. Leykis's 26 Dec 2003 and 13 Dec 2004 left
# at his notes of 19 Dec 2026 on the first's first hour: the breaks own-clocks' research/wemp/leykis_find.py finds from
# them on the KLSX airchecks he hasn't heard are clips to mark (research/wemp/leykis_checks.json, its --checks), and the
# days posted with their breaks edited out, 13 Dec 2004's among them, have none to hear. His marks that afternoon called
# every start and end it found right, and two stretches it left unsure a break, and his marks that evening settled the
# break it then found around those two, 35:38 to 38:56: no clips are left.
# A night the measuring run measures from now on comes on with one of its breaks, at random (SAMPLE), to keep checking.
CHECK_C2C = []
CHECKED_C2C = {'1995-12-20', '1996-12-26', '1997-12-17', '1998-12-29', '1999-01-06', '1999-01-08', '2002-12-25'}
SAMPLE = 1  # from each measured night not yet checked, this many of its breaks, at random (the same ones each build)
C2C_HOW = {'pause': 'the longest pause in his bumper music', 'dip': 'the deepest dip in his bumper music',
           'start': 'where his bumper music starts'}
# A stretch of a kind his calls named, labelled in its row: what it was where he heard it
LABELS = {('imus', 18): 'the hour’s return cue', ('hendrie', 27): 'Hendrie’s sweeper',
          **{('hendrie', c): 'a bumper at one of 21 Dec 2009’s breaks' for c in (55, 63, 83, 100, 103, 104)}}
PICKS = []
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


def checks(data):
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    with open(os.path.join(here, 'c2c_breaks.json'), encoding='utf-8') as f:
        cb = json.load(f)
    with gzip.open(os.path.join(data, 'clocks_c2c.json.gz'), 'rt', encoding='utf-8') as f:
        c2c = {x['dt']: x for x in json.load(f)['files']}
    for day in CHECK_C2C:
        x, bs = c2c[day], cb[day]['breaks']
        items = [{'t': t, 'kind': 'placed', 'why': ('the bottom of hour ' + str(n // 2 + 1) if n % 2 == 0 else 'the top of hour ' + str(n // 2 + 2))
                  + ': ' + C2C_HOW[how.split(', ')[1]] + ('' if how.startswith('music') else ', where a break would be')} for n, (t, how) in enumerate(bs)]
        out.append({'show': 'Coast to Coast AM with Art Bell', 'day': day, 'part': '', 'url': url(x['i'], x['f']), 'secs': x['secs'],
                    'note': f'His breaks, measured: every one of this night’s {len(bs)} where his bumper music lasts, about 21 minutes apart. '
                            'If they’re right, his other measured nights go on their own breaks the same way.', 'items': items})
    for day, v in sorted(cb.items()):
        if day in CHECK_C2C or day in CHECKED_C2C or not v['measured']:
            continue
        x = c2c[day]
        picks = sorted(random.Random(day).sample(range(len(v['breaks'])), SAMPLE))
        items = [{'t': v['breaks'][n][0], 'kind': 'placed', 'why': ('the bottom of hour ' + str(n // 2 + 1) if n % 2 == 0 else 'the top of hour ' + str(n // 2 + 2))
                  + ': ' + C2C_HOW[v['breaks'][n][1].split(', ')[1]] + ', one of this night’s at random'} for n in picks]
        out.append({'show': 'Coast to Coast AM with Art Bell', 'day': day, 'part': '', 'url': url(x['i'], x['f']), 'secs': x['secs'],
                    'note': 'Another measured night: one of its breaks, at random.', 'items': items})
    with open(os.path.join(here, 'hendrie_checks.json'), encoding='utf-8') as f:
        for h in json.load(f):
            out.append({'show': 'The Phil Hendrie Show', 'day': h['dt'], 'part': h['f'].rsplit(' - ', 1)[-1].removesuffix('.mp3'),
                        'url': url(h['i'], h['f']), 'secs': h['secs'], 'items': h['items'],
                        'note': h.get('note') or 'From your calls on 21 to 23 Dec 2009: the breaks the finder places, and where it can’t decide, its likeliest spots.'})
    with open(os.path.join(here, 'leykis_checks.json'), encoding='utf-8') as f:
        for h in json.load(f):
            hr = re.search(r'(?i)_hr(\d)', h['f'])
            out.append({'show': h.get('show', 'The Tom Leykis Show'), 'day': h['dt'], 'part': f'Hour {hr.group(1)}' if hr else '',
                        'url': url(h['i'], h['f']), 'secs': h['secs'], 'items': h['items'], 'note': h['note']})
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
<p>First, clips to mark: the breaks the finders place, and the spots they can’t decide. Then, as before, whole recordings: each bar is one recording. The marks on it are stretches heard again on other days (a spot, a jingle, an ID, a bumper), which is what the measurements take for the show's breaks. <b>In</b> plays from four seconds before a stretch begins, <b>out</b> from eight before it ends. Fourteen seconds each.</p>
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
button[aria-pressed=true]{background:var(--teal);color:var(--card)}button.no[aria-pressed=true]{background:var(--claret);border-color:var(--claret)}
.tally{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:10px 0}#out[hidden]{display:none}#out{display:block;width:100%;min-height:7em;font:14px/1.4 ui-monospace,monospace;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal}.stack td:empty{display:none}}
</style>
<div id="checks"></div>
<h2 style="margin-top:28px">Whole recordings</h2>
<div id="list"></div>
</main>
<div id="player"><span id="now">Nothing playing</span><button id="stop" type="button">Stop</button></div>
<audio id="a" preload="none"></audio>
<script type="application/json" id="data">__DATA__</script>
<script type="application/json" id="cdata">__CHECKS__</script>
<script>
{
const R = JSON.parse(document.getElementById('data').textContent);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const hms = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
const list = document.getElementById('list');
list.innerHTML = !R.length ? '<p class="mute">None right now: the clips above take their place.</p>' : R.map((r, i) => {
  const ticks = []; for (let t = 0; t <= r.secs; t += (r.secs > 5400 ? 1800 : 600)) ticks.push(t);
  const marks = r.rows.map(([s, t, n, cue]) => `<i class="${cue ? 'cue' : ''}" style="left:${(100 * s / r.secs).toFixed(3)}%;width:${Math.max(0.25, 100 * (t - s) / r.secs).toFixed(3)}%" title="${hms(s)}–${hms(t)}"></i>`).join('');
  const lines = ticks.map((t) => `<b style="left:${(100 * t / r.secs).toFixed(3)}%"></b>`).join('');
  const rows = r.rows.map(([s, t, n, cue], j) => `<tr><td class="k">${hms(s)}–${hms(t)}</td><td class="k">${Math.round(t - s)} s</td><td>${n} of ${r.days}${cue ? ' · ' + esc(cue) : ''}</td><td class="btn"><button type="button" data-r="${i}" data-t="${Math.max(0, s - 4)}" data-w="in ${hms(s)}">In</button><button type="button" data-r="${i}" data-t="${Math.max(0, t - 8)}" data-w="out ${hms(t)}">Out</button></td></tr>`).join('');
  return `<section><h2>${esc(r.show)} · ${esc(r.day)}</h2><p class="mute">${esc(r.note)} ${hms(r.secs)} long; <a href="${esc(r.url)}">the file</a>.</p>
    <div class="bar">${lines}${marks}</div><div class="ticks">${ticks.map((t) => `<span style="left:${(100 * t / r.secs).toFixed(3)}%">${hms(t)}</span>`).join('')}</div>
    <details${i < 2 ? ' open' : ''}><summary>${r.rows.length} stretches</summary><table class="stack"><thead><tr><th>Stretch</th><th>Length</th><th>Days with it</th><th>Listen</th></tr></thead><tbody>${rows}</tbody></table></details></section>`;
}).join('');
const K = JSON.parse(document.getElementById('cdata').textContent);
const box = document.getElementById('checks');
const STORE = 'wemp-checks-5'; // a new key for each round of clips, so last round's marks don't count
let marks = {};
try { marks = JSON.parse(localStorage.getItem(STORE) || '{}') || {}; } catch (e) { marks = {}; }
const keep = () => { try { localStorage.setItem(STORE, JSON.stringify(marks)); } catch (e) { /* kept for this visit only */ } };
const kid = (g, it) => g.day + '|' + g.part + '|' + it.t;
const WORDS = { placed: [['right', 'Right'], ['wrong', 'Wrong']], unsure: [['break', 'A break'], ['no', 'Not a break']] };
const total = K.reduce((n, g) => n + g.items.filter((it) => it.kind !== 'none').length, 0);
box.innerHTML = !K.length ? `<section><h2>Clips to mark</h2><p>None right now. A night the weekly measuring run measures comes on here with one of its breaks to check.</p></section>` : `<section><h2>Clips to mark</h2><p>Each clip plays 20 seconds: ten before the spot, ten after. Mark a break the finder placed <b>right</b> or <b>wrong</b>; a spot it couldn’t decide, <b>a break</b> or <b>not a break</b>. Your marks stay in this browser; when you’re done, copy them and paste them to me.</p>
  <div class="tally"><span id="count"></span><button type="button" id="copy">Copy my marks</button></div><textarea id="out" readonly hidden aria-label="Your marks"></textarea></section>` +
  K.map((g, i) => `<section><h2>${esc(g.show)} · ${esc(g.day)}${g.part ? ' · ' + esc(g.part) : ''}</h2><p class="mute">${esc(g.note)} ${hms(g.secs)} long; <a href="${esc(g.url)}">the file</a>.</p>
    <table class="stack"><thead><tr><th>Spot</th><th>Why there</th><th>Listen</th><th>Mark</th></tr></thead><tbody>${g.items.map((it, j) => it.kind === 'none'
      ? `<tr><td class="k" data-l="Between">${hms(it.t)}–${hms(it.end)}</td><td colspan="3" data-l="Nothing found">${esc(it.why)}: if you hear the break there, tell me where.</td></tr>`
      : `<tr><td class="k" data-l="Spot">${hms(it.t)}</td><td data-l="Why there">${esc(it.why)}</td><td class="btn" data-l="Listen"><button type="button" data-c="${i}" data-j="${j}">Play</button></td><td class="btn" data-l="Mark">${WORDS[it.kind].map(([v, w]) => `<button type="button" class="${v === 'wrong' || v === 'no' ? 'no' : ''}" data-m="${i}" data-j="${j}" data-v="${v}" aria-pressed="${marks[kid(g, it)] === v}">${w}</button>`).join('')}</td></tr>`).join('')}</tbody></table></section>`).join('');
const count = () => { if (!K.length) return; document.getElementById('count').textContent = K.reduce((n, g) => n + g.items.filter((it) => marks[kid(g, it)]).length, 0) + ' of ' + total + ' marked'; };
count();
const a = document.getElementById('a'), now = document.getElementById('now');
let stopAt = null, label = '';
const play = (src, t, what, secs = 14) => {
  clearTimeout(stopAt);
  label = what;
  const go = () => { a.currentTime = t; a.play().catch(() => { now.textContent = 'The browser kept it from playing: press again.'; }); stopAt = setTimeout(() => a.pause(), secs * 1000); };
  if (a.dataset.src !== src) { a.dataset.src = src; a.src = src; now.textContent = 'Loading ' + what + '…'; a.addEventListener('loadedmetadata', go, { once: true }); a.load(); } else go();
};
list.addEventListener('click', (e) => { const b = e.target.closest('button[data-r]'); if (!b) return; const r = R[+b.dataset.r]; play(r.url, +b.dataset.t, r.show + ', ' + r.day + ', ' + b.dataset.w); });
box.addEventListener('click', (e) => {
  const p = e.target.closest('button[data-c]');
  if (p) { const g = K[+p.dataset.c], it = g.items[+p.dataset.j]; play(g.url, Math.max(0, it.t - 10), g.show + ', ' + g.day + (g.part ? ', ' + g.part : '') + ', ' + hms(it.t), 20); return; }
  const m = e.target.closest('button[data-m]');
  if (m) {
    const g = K[+m.dataset.m], it = g.items[+m.dataset.j], k = kid(g, it);
    if (marks[k] === m.dataset.v) delete marks[k]; else marks[k] = m.dataset.v;
    m.closest('td').querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(marks[k] === b.dataset.v)));
    keep(); count(); return;
  }
  if (e.target.closest('#copy')) {
    const lines = [];
    K.forEach((g) => g.items.forEach((it) => { const v = marks[kid(g, it)]; if (v) lines.push(`${g.show}, ${g.day}${g.part ? ', ' + g.part : ''}, ${hms(it.t)}: ${({ right: 'right', wrong: 'wrong', break: 'a break', no: 'not a break' })[v]}`); }));
    const out = document.getElementById('out');
    out.value = lines.join('\\n') || 'Nothing marked yet.'; out.hidden = false; out.select();
    try { navigator.clipboard.writeText(out.value).then(() => { now.textContent = 'Copied ' + lines.length + ' marks'; }, () => { now.textContent = 'Select the text and copy it'; }); } catch (err) { now.textContent = 'Select the text and copy it'; }
  }
});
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
    ks = checks(a.data)
    cdata = json.dumps(ks, ensure_ascii=False).replace('<', '\\u003c')
    with open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE.replace('__DATA__', data).replace('__CHECKS__', cdata))
    print(os.path.join(a.out, 'index.html'), sum(len(k['items']) for k in ks), 'clips in', len(ks), 'groups;',
          sum(len(r['rows']) for r in recs), 'stretches in', len(recs), 'recordings')


if __name__ == '__main__':
    main()
