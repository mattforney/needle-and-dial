#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The pages of short clips to check KOTW's clocks by, and WEMP's (Matt's calls of 11 and 18 Dec 2026: he can't hear every
recording to say where its breaks are, so the breaks are measured, and he hears short clips as spot checks). Each clip is
one place a drafted week stops a show or brings it back, as the listener has it: the last seconds before the stop, then the
first seconds after, without the commercials between. The clips run one after another; he marks any that's wrong, and the
marks are copied out as a list to paste back.

    python3 research/kotw/clips.py [--out DIR] [--weeks N]     # writes DIR/kotw.html, from catalog/kotw.json's last N weeks
    python3 research/kotw/clips.py --station wemp              # DIR/wemp.html, from catalog/wemp.json's last

One of each show, and more of those that stop the most: where its own station's break was cut out, where whoever posted it
had cut the break out already, between two songs of a show of records, and where a recording's own opening or end was cut.
Which ones is chosen at random, the same each time for a week, unless research/kotw/clips.json (WEMP's: research/wemp/)
names them for it: {the last week's Monday: {a heading: [["item/file", the second it stops or, where it only starts, comes
back], ...]}}, for a page of the places that have moved since he last heard them. It stays with the drafted weeks, on their
preview's branch.
Each half of a clip is loaded and played the way the radio does it, by its own bytes (src/page/08-bytes.js, whose loading
is copied into the page), so what's heard is what would air: a browser sent to a second of a recording can land seconds
away from it (Matt's marks on the first clips, 23 Dec 2026). A stretch the catalog has no bytes for has no clip.
The recordings come from the Archive, as the radio's do, so the page lives on the site (a branch preview's build writes
it, tools/build.py --preview, in listen/).
"""
import argparse
import calendar
import datetime as dt
import hashlib
import json
import os
import random
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for d in ('research', 'research/spots', 'tools'):
    sys.path.insert(0, os.path.join(ROOT, d))
import archive  # noqa: E402
import kotw_shows as KS  # noqa: E402
import kotw_week as KW  # noqa: E402
import mp3_marks as MM  # noqa: E402
import ndlib  # noqa: E402
import page  # noqa: E402  (the commercials' page, whose look this has)
import wemp_points as WP  # noqa: E402

BEFORE, AFTER = 8, 9  # seconds of a clip before the stop, and after the show's back
STATIONS = {  # its call letters, the clock its shows are listed by, that clock's name on its page where it isn't Matt's own, and the last weeks its page covers
    'kotw': ('KOTW', KW.CENTRAL, '', 2),
    'wemp': ('WEMP', ZoneInfo('America/New_York'), ' Eastern', 1),
}
MOST = 40  # clips in all, about twelve minutes: one of every show, then more of those that stop the most
PRE = 0.15  # seconds: a stretch's bytes start this long before it, as the radio's do
ORDER = ('cut', 'gap', 'song', 'open', 'cut', 'end', 'part')  # a show's clips, the likeliest to be wrong first
SAID = {'cut': 'Its own break, cut out', 'gap': 'Its own break, already cut out when it was posted', 'song': 'Between two songs', 'part': 'Its own break, with a part of the show left out after it', 'open': 'Where it starts', 'end': 'Where it’s left', 'over': 'Its end'}
with open(os.path.join(ROOT, 'src', 'page', '08-bytes.js'), encoding='utf-8') as _f:
    LOADING = _f.read().split("// ---- the radio's own part")[0].rstrip()

BODY = '''<h1>Where __CALL__’s shows stop</h1>
<p>__SAID__ Each clip is a place __CALL__ stops a show and brings it back: its last __BEFORE__ seconds, a short silence where __CALL__’s commercials will be, then its first __AFTER__ seconds. <b>Play</b> starts one and goes on to the next, so you can let them run and mark only what’s wrong.</p>
<p class="mute"><b>Bad stop</b>: it cuts someone off, it isn’t where the show takes a break, or a commercial is heard before it. <b>Bad return</b>: it comes in late, or a commercial is heard after it. Your marks stay in this browser; <b>Copy my list</b> gives them to paste back.</p>
<div class="tools"><button type="button" id="copy">Copy my list</button><span id="count" role="status"></span></div>
<textarea id="out" readonly hidden aria-label="The clips marked wrong"></textarea>
<div id="list"></div>
</main>
<div id="bar"><span id="now">Nothing playing</span><button type="button" id="pause">Play</button><button type="button" id="next">Next</button><button type="button" id="m0" aria-pressed="false">Bad stop</button><button type="button" id="m1" aria-pressed="false">Bad return</button></div>
<audio id="a" preload="none"></audio>
<script type="application/json" id="data">__DATA__</script>
<script>
{
__LOADING__
const S = JSON.parse(document.getElementById('data').textContent), $ = (id) => document.getElementById(id), a = $('a');
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ms = (s) => (s >= 3600 ? Math.floor(s / 3600) + ':' + String(Math.floor(s % 3600 / 60)).padStart(2, '0') : Math.floor(s / 60)) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
const STORE = '__PAGE__-clips-__ID__', WORDS = ['bad stop', 'bad return'];
let marks = {};
try { marks = JSON.parse(localStorage.getItem(STORE) || '{}') || {}; } catch (e) { marks = {}; }
const head = (x) => x.g || x.n, shows = [...new Set(S.map(head))]; // a show's name over its clips, or the heading they were given
$('list').innerHTML = shows.map((n) => `<section><h2>${esc(n)}</h2><ul>${S.map((x, i) => (head(x) !== n ? '' : `<li id="s${i}" class="four"><div><span>${esc(x.g ? x.n + ', ' + x.w : x.w)}</span><small>${esc(x.k)}, ${[...new Set([x.a && ms(x.a[1]), x.b && ms(x.b[0])].filter(Boolean))].join(' to ')} in <a href="${esc(x.u)}">the recording</a>${x.o ? ' · ' + esc(x.o) : ''}</small></div><button type="button" data-p="${i}">Play</button>${[x.a, x.b].map((p, j) => (p ? `<button type="button" class="no" data-x="${i}" data-j="${j}" aria-pressed="false">${j ? 'Bad return' : 'Bad stop'}</button>` : '<i></i>')).join('')}</li>`)).join('')}</ul></section>`).join('');
let on = -1, part = 0, wait = null;
const marked = (i, j) => !!(marks[S[i].id] || [])[j];
const show = () => {
  S.forEach((x, i) => { $('s' + i).classList.toggle('on', i === on); $('s' + i).querySelectorAll('[data-x]').forEach((b) => b.setAttribute('aria-pressed', String(marked(i, +b.dataset.j)))); });
  const n = S.filter((x, i) => marked(i, 0) || marked(i, 1)).length;
  $('count').textContent = n ? n + ' marked wrong' : 'None marked wrong';
  [0, 1].forEach((j) => { const has = on >= 0 && !!(j ? S[on].b : S[on].a); $('m' + j).disabled = !has; $('m' + j).setAttribute('aria-pressed', String(has && marked(on, j))); });
};
const mark = (i, j) => { if (i < 0) return; const m = (marks[S[i].id] || [0, 0]).slice(); m[j] = m[j] ? 0 : 1; marks[S[i].id] = m; try { localStorage.setItem(STORE, JSON.stringify(marks)); } catch (e) { /* kept for this visit only */ } show(); };
const span = () => (part ? S[on].b : S[on].a);
// The sound of a clip's half: its bytes, asked for once, and let go of when the clips have moved on
const got = new Map(), half = (i, j) => { const x = S[i], p = x && (j ? x.b : x.a), k = i + '/' + j; if (!p) return null; if (!got.has(k)) got.set(k, loadBytes(x.u, j ? x.q : x.p, Math.max(0, p[0] - __PRE__), p[1])); return got.get(k); };
let ctx = null, gain = null, at = 0, ending = false; // at: the second of the recording that what's playing starts at; ending: its fade out is set
const when = (s) => ctx.currentTime + Math.max(0, s - at - a.currentTime); // when the recording's second s is heard, by the player's clock
const fadeIn = () => { // just before its first moment, as the radio's is
  const g = gain.gain, from = span()[0]; ending = false;
  g.cancelScheduledValues(0); g.setValueAtTime(a.currentTime + at < from - 0.03 ? 0 : 1, ctx.currentTime); g.setTargetAtTime(1, when(from - 0.03), 0.015);
};
// And out just before its last, set only once that's near, as the radio's is: Safari's engine on a Mac says it's playing 0.4 s
// before any sound comes, and a fade out set then came that much too soon (24 Dec 2026)
const fadeOut = () => { const to = span()[1]; if (ending || to - at - a.currentTime > 0.6) return; ending = true; gain.gain.setTargetAtTime(0, when(to - 0.06), 0.015); };
const start = () => { // this half, once its bytes are here
  clearTimeout(wait); const i = on, j = part, L = half(i, j), [from, to] = span();
  if (!tendBytes(L)) { got.delete(i + '/' + j); $('now').textContent = 'The Archive did not give ' + S[i].n + ' just now. Press Play to try again.'; $('pause').textContent = 'Play'; return; }
  if (!L.done) { $('now').textContent = 'Loading ' + S[i].n + '…'; wait = setTimeout(start, 100); return; }
  const c = cutBytes(L, Math.max(0, from - __PRE__), to); if (a.src.startsWith('blob:')) URL.revokeObjectURL(a.src);
  if (!c) { $('now').textContent = 'No sound was found in ' + S[i].n + '.'; return; }
  if (!ctx) { ctx = new AudioContext(); gain = ctx.createGain(); ctx.createMediaElementSource(a).connect(gain).connect(ctx.destination); }
  ctx.resume(); gain.gain.cancelScheduledValues(0); gain.gain.setValueAtTime(0, ctx.currentTime);
  at = c.from; a.src = c.url; $('pause').textContent = 'Pause';
  a.play().catch(() => { if (on === i && a.paused) $('now').textContent = 'The browser kept it from playing: press Play again.'; });
  half(i, 1); half(i + 1, 0); half(i + 1, 1); // what comes next, ahead
  for (const [k, x] of got) if (Math.abs(parseInt(k, 10) - i) > 1) { stopBytes(x); got.delete(k); }
};
const play = (i) => {
  clearTimeout(wait); a.pause(); on = i; show();
  if (i < 0) { $('now').textContent = 'Nothing playing'; $('pause').textContent = 'Play'; return; }
  part = S[i].a ? 0 : 1; $('s' + i).scrollIntoView({ block: 'nearest' }); start();
};
const next = () => play(on + 1 < S.length ? on + 1 : -1);
const over = () => { // this half is done: the silence, then the return, or the next clip
  const i = on, more = part === 0 && S[on].b;
  $('now').textContent = S[on].n + (more ? ' · __CALL__’s break' : '');
  wait = setTimeout(() => { if (on !== i) return; if (more) { part = 1; start(); } else next(); }, more ? 900 : 1500);
};
document.addEventListener('click', (e) => { const p = e.target.closest('[data-p]'), x = e.target.closest('[data-x]'); if (p) play(+p.dataset.p); if (x) mark(+x.dataset.x, +x.dataset.j); });
$('pause').addEventListener('click', () => { if (on < 0) { next(); return; } clearTimeout(wait); if (!a.paused) { a.pause(); $('pause').textContent = 'Go on'; } else if (a.src && !a.ended) { a.play(); $('pause').textContent = 'Pause'; } else start(); });
$('next').addEventListener('click', next);
[0, 1].forEach((j) => $('m' + j).addEventListener('click', () => mark(on, j)));
a.addEventListener('playing', fadeIn);
a.addEventListener('pause', () => { if (gain && !a.ended) gain.gain.cancelScheduledValues(0); });
a.addEventListener('timeupdate', () => { if (on < 0 || a.paused) return; fadeOut(); $('now').textContent = S[on].n + ' · ' + (part ? 'back' : 'stopping in ' + Math.max(0, Math.ceil(span()[1] - at - a.currentTime))); });
a.addEventListener('ended', () => { if (on >= 0) over(); });
a.addEventListener('error', () => { if (on >= 0) $('now').textContent = S[on].n + ' would not play.'; });
$('copy').addEventListener('click', () => {
  const list = S.flatMap((x, i) => [0, 1].filter((j) => marked(i, j)).map((j) => `${x.n}, ${x.w}: ${WORDS[j]} (${ms(j ? x.b[0] : x.a[1])} in ${x.f})`)), out = $('out');
  out.value = list.length ? '__CALL__’s clips:\\n' + list.join('\\n') : '__CALL__’s clips: none wrong.'; out.hidden = false; out.select();
  const said = (m) => { $('count').textContent = m; };
  try { navigator.clipboard.writeText(out.value).then(() => said('Copied'), () => said('Select the text and copy it')); } catch (e) { said('Select the text and copy it'); }
});
show();
}
</script>
</body></html>
'''


def day(date):
    """A catalog's date as the page says it: "24 December 2014", or "December 2009" for one whose day isn't known (-00)."""
    y, m, d = map(int, date.split('-'))
    return f"{d or ''} {calendar.month_name[m]} {y}".strip()


def clip(kind, x, marked):
    """One place found by clips(), as the page has it."""
    return {
        'id': f"{x['f']}@{x['a'][1] if x['a'] else x['b'][0]:g}", 'n': x['n'], 'k': SAID[kind], 'w': x['at'].strftime('%A %-d %b, %-I:%M %p') + x['z'], 'o': f"first aired {day(x['dt'])}" if x['dt'] else '',
        'u': archive.download_url(x['i'], x['f']), 'f': x['f'], 'a': x['a'], 'b': x['b'],
        **{k: MM.by_bytes(marked[f"{x['i']}/{x['f']}"], max(0, x[h][0] - PRE), x[h][1]) for k, h in (('p', 'a'), ('q', 'b')) if x[h]}}


def clips(cat, weeks, points, marked, named=None, station='kotw'):
    """The clips of the catalog's last weeks: {'n': show, 'k': what it is, 'w': when the station stops it, 'a': [from, to]
    before the stop, 'b': after the show's back, either None where the recording's own opening or end was cut, 'p' and 'q':
    the bytes of each (tools/mp3_marks.py), 'g': its heading, where `named` gives the clips ({heading: [[recording, second]]})}."""
    shows, (_, zone, clock, _) = KS.SHOWS if station == 'kotw' else cat['sh'], STATIONS[station]
    found = {}
    song = lambda k, t: any(abs(t - x[0]) < 0.3 for x in points.get(k, {}).get('at', []) if x[1] in ('song', 'last'))  # noqa: E731
    near = lambda k, a, b: b > a + 3 and any(abs(a - x[0]) < 0.3 and abs(b - x[1]) < 0.3 for x in points.get(k, {}).get('cut', []))  # noqa: E731
    for monday in sorted(cat.get('weeks', {}))[-weeks:]:
        zero = ndlib.week_start(ndlib.date_week(monday))
        for s in cat['weeks'][monday]:
            if 'due' not in s['p'][0] or shows[s['sh']].get('nn') and not named:  # on the clock, its stops anywhere; or of no interest
                continue
            plays = [(p['i'], *p['e'].split('|'), p['due'], p.get('by')) for p in s['p']]
            for n, (item, file, secs, _, a, b, due, by) in enumerate(plays):
                a, b, then = float(a), float(b), plays[n + 1] if n + 1 < len(plays) else None
                base = {'n': shows[s['sh']]['n'], 'i': item, 'f': file, 'dt': s.get('dt'), 'z': clock}
                at = lambda x, z=zero, s0=s['a']: (z + dt.timedelta(seconds=s0 + x)).astimezone(zone)  # noqa: E731
                if named and (not then or then[:2] != (item, file)) and not (by and b < float(secs) - 5):
                    found.setdefault((s['sh'], 'over'), []).append({**base, 'at': at(due + b - a), 'a': [max(0, b - BEFORE), b], 'b': None})  # a show's end, if it's asked for
                if not by:
                    continue  # it plays whole, or was drafted before a stretch had its bytes
                if n == 0 and a > 5:
                    found.setdefault((s['sh'], 'open'), []).append({**base, 'at': at(due), 'a': None, 'b': [a, a + AFTER]})
                if then and then[:2] == (item, file) and float(then[4]) >= b:  # not one that plays again from the top
                    to = float(then[4])
                    key = f'{item}/{file}'
                    kind = 'cut' if near(key, b, to) else 'part' if to > b + 3 else 'song' if song(key, b) else 'gap'
                    found.setdefault((s['sh'], kind), []).append({**base, 'at': at(due + b - a), 'a': [max(0, b - BEFORE), b], 'b': [to, to + AFTER]})
                elif b < float(secs) - 5:
                    found.setdefault((s['sh'], 'end'), []).append({**base, 'at': at(due + b - a), 'a': [max(0, b - BEFORE), b], 'b': None})
    if named:
        where = {(f"{x['i']}/{x['f']}", round(x['a'][1] if x['a'] else x['b'][0], 2)): (key, kind, x) for (key, kind), xs in found.items() for x in reversed(xs)}  # its first airing
        missing = [w for ws in named.values() for w in ws if (w[0], round(w[1], 2)) not in where]
        if missing:
            sys.exit('clips.json names places these weeks don’t stop: ' + '; '.join(f'{k} at {t}' for k, t in missing))
        return [{**clip(*where[w[0], round(w[1], 2)][1:], marked), 'g': head} for head, ws in named.items() for w in ws]
    out, rng, queues, stops = [], random.Random(max(cat.get('weeks', {}), default='')), {}, {}
    for (key, kind), xs in sorted(found.items()):
        stops[key] = stops.get(key, 0) + len(xs)
        rng.shuffle(xs)
        episodes = {}
        for x in xs:  # of different episodes, first
            episodes.setdefault(x['f'], x)
        queues.setdefault(key, {})[kind] = [*episodes.values()]
    for kind in ORDER:
        for key in sorted(queues, key=lambda key: (-stops[key], key)):
            if queues[key].get(kind) and (len(out) < MOST or not any(k == key for k, _, _ in out)):
                out.append((key, kind, queues[key][kind].pop(0)))
    out = [(list(shows).index(key), x['at'], clip(kind, x, marked)) for key, kind, x in out]
    return [x for _, _, x in sorted(out, key=lambda x: x[:2])]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'listen'))
    ap.add_argument('--station', choices=STATIONS, default='kotw')
    ap.add_argument('--catalog', help="the station's, if not the one in catalog/")
    ap.add_argument('--weeks', type=int, help="how many, if not as many as the station's page covers")
    ap.add_argument('--named', help="the file that names the clips of a week, if not the station's clips.json in research/")
    a = ap.parse_args()
    call, *_, weeks = STATIONS[a.station]
    with open(a.catalog or os.path.join(ROOT, 'catalog', f'{a.station}.json'), encoding='utf-8') as f:
        cat = json.load(f)
    named, names = {}, a.named or os.path.join(ROOT, 'research', a.station, 'clips.json')
    if os.path.exists(names):
        with open(names, encoding='utf-8') as f:
            named = json.load(f)
    points = KW.read_points() if a.station == 'kotw' else {f'{item}/{file}': {'cut': breaks} for (item, file), (_, breaks) in WP.load_breaks().items()}
    rows = clips(cat, a.weeks or weeks, points, MM.known(), named.get(max(cat.get('weeks', {}), default='')), a.station)
    secs = sum(p[1] - p[0] for x in rows for p in (x['a'], x['b']) if p) + 2 * len(rows)
    said = f"{len(rows)} clips from {len({x['n'] for x in rows})} shows, about {round(secs / 60)} minutes in all." if rows else f'None yet: no week of {call}’s is drafted.'
    head = page.PAGE[:page.PAGE.index('<h1>')].replace("The spots for __CALL__'s breaks", f'Where {call}’s shows stop').replace('</style>', 'li.four{grid-template-columns:minmax(0,1fr) 64px 100px 112px}@media(max-width:560px){li.four{grid-template-columns:64px 100px 112px}}button:disabled{opacity:.45;cursor:default}\n</style>')
    body = BODY.replace('__SAID__', said).replace('__BEFORE__', str(BEFORE)).replace('__AFTER__', str(AFTER)).replace('__PRE__', str(PRE)).replace('__CALL__', call).replace('__PAGE__', a.station).replace('__LOADING__', LOADING)
    body = body.replace('__ID__', hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:10])  # new clips, no marks yet
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f'{a.station}.html'), 'w', encoding='utf-8') as f:
        f.write(head + body.replace('__DATA__', json.dumps(rows, ensure_ascii=False).replace('<', '\\u003c')))
    print(os.path.join(a.out, f'{a.station}.html'), said)


if __name__ == '__main__':
    main()
