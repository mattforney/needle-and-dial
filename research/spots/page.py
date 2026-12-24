#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The pages to hear the commercials and announcements for 840's breaks on, WEMP's and KOTW's (their catalogs' fl, from
build.py), each with a button that plays it as the station will, past its slate where it has one, and one that marks it
to leave out (audit A16, 22 Dec 2026). The marks stay in the browser and are copied out as a list to paste back.

    python3 research/spots/page.py [--out DIR]     # writes DIR/spots.html, WEMP's, and DIR/spots-kotw.html, KOTW's

The spots play from the Archive, as the radio's do, so the pages live on the site (a branch preview's build writes it,
tools/build.py --preview, in listen/) and not as artifacts, whose pages can't play another site's audio.
"""
import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'research'))
import archive  # noqa: E402

PAGE = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The spots for __CALL__'s breaks</title>
<meta name="robots" content="noindex">
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffe3dc,#1c1512);--card:light-dark(#fff6f2,#2a201b);--ink:light-dark(#1a1817,#f3e9e4);--mute:light-dark(#5e5450,#b8aaa3);--teal:light-dark(#0d7680,#4fb3bc);--claret:light-dark(#990f3d,#e0638f);--line:light-dark(#e8c6bc,#4a3a33)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif;overflow-x:clip;padding-bottom:150px}
main{max-width:1000px;margin:0 auto;padding:0 16px}
h1{font-weight:800;font-size:clamp(30px,5vw,44px);line-height:1.05;margin:28px 0 10px}
h2{font-weight:800;font-size:22px;line-height:1.2;margin:0}
p{max-width:70ch}.mute{color:var(--mute)}a{color:var(--teal)}
button,input{font:600 15px system-ui,sans-serif;min-height:44px;padding:0 14px;border-radius:8px;border:1px solid var(--teal);background:transparent;color:var(--teal)}
button{cursor:pointer}input{font:400 16px system-ui,sans-serif;color:var(--ink);background:var(--card);flex:1 1 16em}
button:focus-visible,input:focus-visible{outline:3px solid var(--claret);outline-offset:2px}
button.no{border-color:var(--claret);color:var(--claret)}button[aria-pressed=true]{background:var(--teal);color:var(--card)}button.no[aria-pressed=true]{background:var(--claret);color:var(--card)}
.tools{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:14px 0}
section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}
ul{list-style:none;margin:10px 0 0;padding:0}
li{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:8px;align-items:center;padding:6px 0;border-top:1px solid var(--line)}
li.on{background:light-dark(#d8eef0,#1d3a3d);margin:0 -10px;padding-inline:10px}li.out span{text-decoration:line-through;color:var(--mute)}
li small{display:block;color:var(--mute);font-size:14px}li[hidden]{display:none}
#bar{position:fixed;left:0;right:0;bottom:0;background:var(--ink);color:var(--bg);display:flex;gap:10px;align-items:center;padding:10px 16px;flex-wrap:wrap}
#bar button{border-color:var(--bg);color:var(--bg)}#bar button[aria-pressed=true]{background:var(--bg);color:var(--ink)}#now{flex:1 1 14em}
#out{display:block;width:100%;min-height:8em;font:14px/1.4 ui-monospace,monospace;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px}#out[hidden]{display:none}
@media(max-width:560px){li{grid-template-columns:auto auto minmax(0,1fr)}li>div{grid-column:1/-1}}
</style></head><body><main>
<h1>The spots for __CALL__'s breaks</h1>
<p>__SAID__ <b>Play</b> starts one and goes on to the next, so you can let them run and press <b>Leave out</b> on any you don't want. Your marks stay in this browser; <b>Copy my list</b> gives them to paste back.</p>
<p class="mute">They play from the Internet Archive, before __CALL__'s levels are applied, so some are louder than others here and won't be on the air.</p>
<div class="tools"><input id="find" type="search" placeholder="Find a sponsor, a name or a year" aria-label="Find a spot"><button type="button" id="copy">Copy my list</button><span id="count" role="status"></span></div>
<textarea id="out" readonly hidden aria-label="The spots to leave out"></textarea>
<div id="list"></div>
</main>
<div id="bar"><span id="now">Nothing playing</span><button type="button" id="pause">Pause</button><button type="button" id="next">Next</button><button type="button" id="drop" aria-pressed="false">Leave out</button></div>
<audio id="a" preload="none"></audio>
<script type="application/json" id="data">__DATA__</script>
<script>
{
const S = JSON.parse(document.getElementById('data').textContent), $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ms = (s) => Math.floor(s / 60) + ':' + String(Math.round(s) % 60).padStart(2, '0');
const STORE = '__KEY__-spots-1', KINDS = { ad: 'Commercials', psa: 'Public service announcements' };
let marks = {};
try { marks = JSON.parse(localStorage.getItem(STORE) || '{}') || {}; } catch (e) { marks = {}; }
const line = (x) => x.t + ' (' + [x.y, ms(x.d)].filter(Boolean).join(', ') + ')';
$('list').innerHTML = Object.entries(KINDS).map(([k, name]) => `<section><h2>${name}</h2><ul>${S.map((x, i) => (x.k !== k ? '' : `<li id="s${i}"><div><span>${esc(x.t)}</span><small>${esc([x.y, ms(x.d)].filter(Boolean).join(' · '))} · <a href="${esc(x.u)}">the file</a></small></div><button type="button" data-p="${i}">Play</button><button type="button" class="no" data-x="${i}" aria-pressed="false">Leave out</button></li>`)).join('')}</ul></section>`).join('');
const order = [...document.querySelectorAll('li')].map((li) => +li.id.slice(1)), a = $('a');
let on = -1;
const show = () => {
  S.forEach((x, i) => { const li = $('s' + i), out = !!marks[x.u]; li.classList.toggle('out', out); li.classList.toggle('on', i === on); li.querySelector('[data-x]').setAttribute('aria-pressed', String(out)); });
  const n = S.filter((x) => marks[x.u]).length;
  $('count').textContent = n ? n + ' to leave out' : 'None left out';
  $('drop').setAttribute('aria-pressed', String(on >= 0 && !!marks[S[on].u]));
};
const mark = (i) => { if (i < 0) return; const u = S[i].u; if (marks[u]) delete marks[u]; else marks[u] = 1; try { localStorage.setItem(STORE, JSON.stringify(marks)); } catch (e) { /* kept for this visit only */ } show(); };
const play = (i) => {
  on = i; show();
  if (i < 0) { a.pause(); $('now').textContent = 'Nothing playing'; return; }
  const x = S[i];
  a.src = x.u + (x.s ? '#t=' + x.s : '');
  $('now').textContent = 'Loading ' + x.t + '…'; $('pause').textContent = 'Pause';
  $('s' + i).scrollIntoView({ block: 'nearest' });
  a.play().catch(() => { if (on === i && a.paused) $('now').textContent = 'The browser kept it from playing: press Play again.'; });
};
const next = () => { const seen = order.filter((i) => !$('s' + i).hidden), at = seen.indexOf(on); play(at + 1 < seen.length ? seen[at + 1] : -1); };
document.addEventListener('click', (e) => { const p = e.target.closest('[data-p]'), x = e.target.closest('[data-x]'); if (p) play(+p.dataset.p); if (x) mark(+x.dataset.x); });
$('pause').addEventListener('click', () => { if (on < 0) { next(); return; } if (a.paused) { a.play(); $('pause').textContent = 'Pause'; } else { a.pause(); $('pause').textContent = 'Go on'; } });
$('next').addEventListener('click', next);
$('drop').addEventListener('click', () => mark(on));
a.addEventListener('loadedmetadata', () => { if (on >= 0 && S[on].s && a.currentTime < S[on].s) a.currentTime = S[on].s; });
a.addEventListener('timeupdate', () => {
  if (on < 0 || a.paused) return;
  if (S[on].e && a.currentTime >= S[on].e) { next(); return; } // it ends before its file does
  $('now').textContent = S[on].t + ' · ' + ms(Math.max(0, a.currentTime - S[on].s)) + ' of ' + ms(S[on].d);
});
a.addEventListener('ended', next);
a.addEventListener('error', () => { if (on >= 0) $('now').textContent = 'The Archive did not give ' + S[on].t + ' just now.'; });
$('find').addEventListener('input', () => { const q = $('find').value.trim().toLowerCase(); S.forEach((x, i) => { $('s' + i).hidden = !!q && !line(x).toLowerCase().includes(q); }); });
$('copy').addEventListener('click', () => {
  const list = order.filter((i) => marks[S[i].u]).map((i) => line(S[i])), out = $('out');
  out.value = list.length ? 'Leave these out of __CALL__\\u2019s breaks:\\n' + list.join('\\n') : 'Nothing marked yet.'; out.hidden = false; out.select();
  const said = (m) => { $('count').textContent = m; };
  try { navigator.clipboard.writeText(out.value).then(() => said('Copied ' + list.length), () => said('Select the text and copy it')); } catch (e) { said('Select the text and copy it'); }
});
show();
}
</script>
</body></html>
'''


def spots(key):
    """Each spot in a station's catalog: its kind, title, year (and days, where it has its own), seconds, address, where
    past its slate it starts, and where it ends if its file goes on."""
    with open(os.path.join(ROOT, 'catalog', f'{key}.json'), encoding='utf-8') as f:
        fill = json.load(f).get('fl', [])
    day = lambda x: datetime.date(2000, *map(int, x.split('-'))).strftime('%-d %b')  # noqa: E731
    out = []
    for g in fill:
        when = f"{day(g['w'][0])} to {day(g['w'][1])} only" if g.get('w') else ''
        for f, secs, title, year, *cut in (e.split('|') for e in g['e']):
            start, end = map(float, cut or (0, secs))
            out.append({'k': g['k'], 't': title, 'y': ', '.join(x for x in (year, when) if x), 'd': round(end - start), 'u': archive.download_url(g['i'], f), 's': start, 'e': end if end < float(secs) else 0})
    return sorted(out, key=lambda x: (x['t'].casefold(), x['y'], x['d']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'listen'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for key, name in (('wemp', 'spots.html'), ('kotw', 'spots-kotw.html')):
        rows = spots(key)
        n = {k: sum(1 for x in rows if x['k'] == k) for k in ('ad', 'psa')}
        said = f"{n['ad']} commercials and {n['psa']} public service announcements, {sum(x['d'] for x in rows) / 3600:.1f} hours in all."
        path = os.path.join(a.out, name)
        page = PAGE.replace('__CALL__', key.upper()).replace('__KEY__', key).replace('__SAID__', said)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(page.replace('__DATA__', json.dumps(rows, ensure_ascii=False).replace('<', '\\u003c')))
        print(path, said)


if __name__ == '__main__':
    main()
