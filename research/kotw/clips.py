#!/usr/bin/env python3
"""The page of short clips to check KOTW's clocks by (Matt's calls of 11 and 18 Dec 2026: he can't hear every recording to
say where its breaks are, so the breaks are measured, and he hears short clips as spot checks). Each clip is one place a
drafted week stops a show or brings it back, as the listener has it: the last seconds before the stop, then the first
seconds after, without the commercials between. The clips run one after another; he marks any that's wrong, and the
marks are copied out as a list to paste back.

    python3 research/kotw/clips.py [--out DIR] [--weeks N]     # writes DIR/kotw.html, from catalog/kotw.json's last N weeks

One of each show, and more of those that stop the most: where its own station's break was cut out, where KOTW breaks in
at a song's or a sentence's end, and where a recording's own opening or end was cut. Which ones is chosen at random, the
same each time for a week.
The recordings play from the Archive, as the radio's do, so the page lives on the site (a branch preview's build writes
it, tools/build.py --preview, in listen/).
"""
import argparse
import calendar
import datetime as dt
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for d in ('research', 'research/spots', 'tools'):
    sys.path.insert(0, os.path.join(ROOT, d))
import archive  # noqa: E402
import kotw_shows as KS  # noqa: E402
import kotw_week as KW  # noqa: E402
import ndlib  # noqa: E402
import page  # noqa: E402  (the commercials' page, whose look this has)

BEFORE, AFTER = 8, 9  # seconds of a clip before the stop, and after the show's back
MOST = 40  # clips in all, about twelve minutes: one of every show, then more of those that stop the most
ORDER = ('cut', 'stop', 'open', 'cut', 'end')  # a show's clips, the likeliest to be wrong first
SAID = {'cut': 'Its own break, cut out', 'stop': 'KOTW breaks in here', 'open': 'Where it starts', 'end': 'Where it ends'}

BODY = '''<h1>Where KOTW’s shows stop</h1>
<p>__SAID__ Each clip is a place KOTW stops a show and brings it back: its last __BEFORE__ seconds, a short silence where KOTW’s commercials will be, then its first __AFTER__ seconds. <b>Play</b> starts one and goes on to the next, so you can let them run and mark only what’s wrong.</p>
<p class="mute"><b>Bad stop</b>: it cuts someone off, or a commercial is heard before it. <b>Bad return</b>: it comes in late, or a commercial is heard after it. Your marks stay in this browser; <b>Copy my list</b> gives them to paste back.</p>
<div class="tools"><button type="button" id="copy">Copy my list</button><span id="count" role="status"></span></div>
<textarea id="out" readonly hidden aria-label="The clips marked wrong"></textarea>
<div id="list"></div>
</main>
<div id="bar"><span id="now">Nothing playing</span><button type="button" id="pause">Pause</button><button type="button" id="next">Next</button><button type="button" id="m0" aria-pressed="false">Bad stop</button><button type="button" id="m1" aria-pressed="false">Bad return</button></div>
<audio id="a" preload="none"></audio>
<script type="application/json" id="data">__DATA__</script>
<script>
{
const S = JSON.parse(document.getElementById('data').textContent), $ = (id) => document.getElementById(id), a = $('a');
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ms = (s) => (s >= 3600 ? Math.floor(s / 3600) + ':' + String(Math.floor(s % 3600 / 60)).padStart(2, '0') : Math.floor(s / 60)) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
const STORE = 'kotw-clips-__WEEK__', WORDS = ['bad stop', 'bad return'];
let marks = {};
try { marks = JSON.parse(localStorage.getItem(STORE) || '{}') || {}; } catch (e) { marks = {}; }
const shows = [...new Set(S.map((x) => x.n))];
$('list').innerHTML = shows.map((n) => `<section><h2>${esc(n)}</h2><ul>${S.map((x, i) => (x.n !== n ? '' : `<li id="s${i}" class="four"><div><span>${esc(x.w)}</span><small>${esc(x.k)}, ${[...new Set([x.a && ms(x.a[1]), x.b && ms(x.b[0])].filter(Boolean))].join(' to ')} in <a href="${esc(x.u)}">the recording</a>${x.o ? ' · ' + esc(x.o) : ''}</small></div><button type="button" data-p="${i}">Play</button>${[x.a, x.b].map((p, j) => (p ? `<button type="button" class="no" data-x="${i}" data-j="${j}" aria-pressed="false">${j ? 'Bad return' : 'Bad stop'}</button>` : '<i></i>')).join('')}</li>`)).join('')}</ul></section>`).join('');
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
const start = () => { a.currentTime = span()[0]; a.play().catch(() => { if (on >= 0 && a.paused) $('now').textContent = 'The browser kept it from playing: press Play again.'; }); };
const play = (i) => {
  clearTimeout(wait); on = i; show();
  if (i < 0) { a.pause(); $('now').textContent = 'Nothing playing'; return; }
  const x = S[i];
  part = x.a ? 0 : 1; $('pause').textContent = 'Pause'; $('now').textContent = 'Loading ' + x.n + '…';
  $('s' + i).scrollIntoView({ block: 'nearest' });
  if (a.dataset.u !== x.u) { a.dataset.u = x.u; a.src = x.u; a.addEventListener('loadedmetadata', () => { if (on === i) start(); }, { once: true }); a.load(); } else start();
};
const next = () => play(on + 1 < S.length ? on + 1 : -1);
const over = () => { // this part is done: the silence, then the return, or the next clip
  a.pause(); const i = on, more = part === 0 && S[on].b;
  $('now').textContent = S[on].n + (more ? ' · KOTW’s break' : '');
  wait = setTimeout(() => { if (on !== i) return; if (more) { part = 1; start(); } else next(); }, more ? 900 : 1500);
};
document.addEventListener('click', (e) => { const p = e.target.closest('[data-p]'), x = e.target.closest('[data-x]'); if (p) play(+p.dataset.p); if (x) mark(+x.dataset.x, +x.dataset.j); });
$('pause').addEventListener('click', () => { if (on < 0) { next(); return; } clearTimeout(wait); if (a.paused) { a.play(); $('pause').textContent = 'Pause'; } else { a.pause(); $('pause').textContent = 'Go on'; } });
$('next').addEventListener('click', next);
[0, 1].forEach((j) => $('m' + j).addEventListener('click', () => mark(on, j)));
a.addEventListener('timeupdate', () => {
  if (on < 0 || a.paused) return;
  if (a.currentTime >= span()[1]) { over(); return; }
  $('now').textContent = S[on].n + ' · ' + (part ? 'back' : 'stopping in ' + Math.ceil(span()[1] - a.currentTime));
});
a.addEventListener('ended', () => { if (on >= 0) over(); });
a.addEventListener('error', () => { if (on >= 0) $('now').textContent = 'The Archive did not give ' + S[on].n + ' just now.'; });
$('copy').addEventListener('click', () => {
  const list = S.flatMap((x, i) => [0, 1].filter((j) => marked(i, j)).map((j) => `${x.n}, ${x.w}: ${WORDS[j]} (${ms(j ? x.b[0] : x.a[1])} in ${x.f})`)), out = $('out');
  out.value = list.length ? 'KOTW’s clips:\\n' + list.join('\\n') : 'KOTW’s clips: none wrong.'; out.hidden = false; out.select();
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


def clips(cat, weeks):
    """The clips of the catalog's last weeks: {'n': show, 'k': what it is, 'w': when KOTW stops it, 'a': [from, to] before
    the stop, 'b': after the show's back, either None where the recording's own opening or end was cut}."""
    found = {}
    for monday in sorted(cat.get('weeks', {}))[-weeks:]:
        zero = ndlib.week_start(ndlib.date_week(monday))
        for s in cat['weeks'][monday]:
            if KS.SHOWS[s['sh']].get('nn'):
                continue
            plays = [(p['i'], *p['e'].split('|'), p['due']) for p in s['p']]
            for n, (item, file, secs, _, a, b, due) in enumerate(plays):
                a, b, then = float(a), float(b), plays[n + 1] if n + 1 < len(plays) else None
                base = {'n': KS.SHOWS[s['sh']]['n'], 'i': item, 'f': file, 'dt': s.get('dt')}
                at = lambda x, z=zero, s0=s['a']: (z + dt.timedelta(seconds=s0 + x)).astimezone(KW.CENTRAL)  # noqa: E731
                if n == 0 and a > 5:
                    found.setdefault((s['sh'], 'open'), []).append({**base, 'at': at(due), 'a': None, 'b': [a, a + AFTER]})
                if then and then[:2] == (item, file):
                    to = float(then[4])
                    found.setdefault((s['sh'], 'cut' if to > b + 3 else 'stop'), []).append({**base, 'at': at(due + b - a), 'a': [max(0, b - BEFORE), b], 'b': [to, to + AFTER]})
                elif b < float(secs) - 5 and (not then or then[:2] != (item, file)):
                    found.setdefault((s['sh'], 'end'), []).append({**base, 'at': at(due + b - a), 'a': [max(0, b - BEFORE), b], 'b': None})
    out, rng, queues, stops = [], random.Random(max(cat.get('weeks', {}), default='')), {}, {}
    for (key, kind), xs in sorted(found.items()):
        stops[key] = stops.get(key, 0) + len(xs)
        rng.shuffle(xs)
        episodes = {}
        for x in xs:  # of different episodes, first
            episodes.setdefault(x['f'], x)
        queues.setdefault(key, {})[kind] = [*episodes.values()]
    shows = sorted(queues, key=lambda key: (-stops[key], key))
    for kind in ORDER:
        for key in shows:
            if queues[key].get(kind) and (len(out) < MOST or not any(k == key for k, _, _ in out)):
                out.append((key, kind, queues[key][kind].pop(0)))
    out = [(list(KS.SHOWS).index(key), x['at'], {
        'id': f"{x['f']}@{x['a'][1] if x['a'] else x['b'][0]:g}", 'n': x['n'], 'k': SAID[kind], 'w': x['at'].strftime('%A %-d %b, %-I:%M %p'), 'o': f"first aired {day(x['dt'])}" if x['dt'] else '',
        'u': archive.download_url(x['i'], x['f']), 'f': x['f'], 'a': x['a'], 'b': x['b']}) for key, kind, x in out]
    return [x for _, _, x in sorted(out, key=lambda x: x[:2])]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'listen'))
    ap.add_argument('--catalog', default=os.path.join(ROOT, 'catalog', 'kotw.json'))
    ap.add_argument('--weeks', type=int, default=2)
    a = ap.parse_args()
    with open(a.catalog, encoding='utf-8') as f:
        cat = json.load(f)
    rows = clips(cat, a.weeks)
    secs = sum(p[1] - p[0] for x in rows for p in (x['a'], x['b']) if p) + 2 * len(rows)
    said = f"{len(rows)} clips from {len({x['n'] for x in rows})} shows, about {round(secs / 60)} minutes in all." if rows else 'None yet: no week of KOTW’s is drafted.'
    head = page.PAGE[:page.PAGE.index('<h1>')].replace("The spots for __CALL__'s breaks", 'Where KOTW’s shows stop').replace('</style>', 'li.four{grid-template-columns:minmax(0,1fr) 64px 100px 112px}@media(max-width:560px){li.four{grid-template-columns:64px 100px 112px}}button:disabled{opacity:.45;cursor:default}\n</style>')
    body = BODY.replace('__SAID__', said).replace('__BEFORE__', str(BEFORE)).replace('__AFTER__', str(AFTER)).replace('__WEEK__', max(cat.get('weeks', {}), default='none'))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'kotw.html'), 'w', encoding='utf-8') as f:
        f.write(head + body.replace('__DATA__', json.dumps(rows, ensure_ascii=False).replace('<', '\\u003c')))
    print(os.path.join(a.out, 'kotw.html'), said)


if __name__ == '__main__':
    main()
