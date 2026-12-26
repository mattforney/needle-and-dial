# SPDX-License-Identifier: MPL-2.0
"""The site's pages beside the radio (6 Dec 2026, for the beta): About, Updates, Credits and What doesn't air. Each
is a sheet of kraft paper on the radio's dark table, as the label on the back of the set is (DESIGN.md: printed matter
below the cabinet, in ink, never lit), and each is static: its content policy lets nothing run but, on Updates, a few
lines that move an entry from Coming up to the updates on its day. tools/build.py writes them into dist/ beside the
radio's page.

  about.html      what Needle & Dial is, its stations, how the schedule works, where the sound comes from, what is
                  synthetic, what plays, and where the code is
  updates.html    src/updates.json: what's new, newest first, and what's coming (an entry dated after the build)
  credits.html    each station's sources: every Archive upload it plays, linked, with the credit and licence its
                  card shows (catalog/rights.json); the Jukebox's sides, too many to list, by their collection
  left-off.html   what doesn't air, and why, station by station, from the records the builds keep: counts and
                  reasons, never a title the private word list holds (Matt's call to come on how such a title shows)
"""
import base64
import collections
import datetime
import hashlib
import html
import json
import re

from ndlib import ROOT, SITE, TABLE, head_catalog, jukebox_christmas, now, on_dial, week_date, week_index

esc = html.escape
BANDS = [('AM', 'AM band'), ('FM', 'FM band'), ('SW', 'Shortwave')]
PAGES = [('about.html', 'About'), ('updates.html', 'Updates'), ('credits.html', 'Credits'), ('left-off.html', "What doesn't air")]
ARCHIVE = 'https://archive.org/details/'
NUMBER = dict(enumerate(['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen']))

CSS = """@font-face{font-family:Oswald;font-weight:200 700;font-display:swap;src:url(fonts/oswald-latin-wght-normal.woff2) format('woff2')}
@font-face{font-family:Newsreader;font-weight:200 800;font-display:swap;src:url(fonts/newsreader-latin-opsz-normal.woff2) format('woff2')}
@font-face{font-family:'Newsreader Fallback';src:local('Georgia');size-adjust:89%;ascent-override:82.6%;descent-override:29.8%;line-gap-override:0%}
@font-face{font-family:'Oswald Fallback';src:local('Arial Narrow'),local('ArialNarrow');size-adjust:97%;ascent-override:123%;descent-override:29.8%;line-gap-override:0%}
:root{color-scheme:dark;--serif:Newsreader,'Newsreader Fallback',Georgia,serif;--gothic:Oswald,'Oswald Fallback','Arial Narrow',sans-serif;
  --night:#0e0a08;--room-glow:#2b1c12;--ink:#f3e9d8;--muted:#b7a68c;--brass:#d2aa60;--glass-hot:#ffd27a;
  --kraft:#d4bf95;--kraft-ink:#2e2214;--kraft-ink2:#5a4428;--kraft-rule:#b69f74;--frame:#8a6a3f}
*{box-sizing:border-box;min-width:0}
html,body{margin:0;background:radial-gradient(1200px 700px at 50% -10%,var(--room-glow) 0%,var(--night) 60%);color:var(--ink);font:17px/1.5 var(--serif);min-height:100%}
a{color:var(--brass)}@media(hover:hover){a:hover{color:var(--glass-hot)}}
:focus-visible{outline:2px solid var(--glass-hot);outline-offset:2px}
.wrap{max-width:920px;margin:0 auto;padding:clamp(14px,3vw,32px) max(4vw,14px) 48px}
header.top{display:flex;align-items:baseline;gap:8px 22px;flex-wrap:wrap;margin-bottom:18px}
.home{font:500 20px/1.2 var(--gothic);letter-spacing:.06em;text-transform:uppercase;text-decoration:none;color:var(--brass)}
nav ul{display:flex;flex-wrap:wrap;gap:4px 18px;margin:0;padding:0;list-style:none}
nav a{font:500 15px/1.3 var(--gothic);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);text-decoration:none;display:inline-block;padding:10px 0}
nav a[aria-current="page"]{color:var(--ink);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:5px}
.sheet{position:relative;padding:24px 32px 18px;border-radius:6px 6px 0 0;background:var(--kraft);color:var(--kraft-ink)}
.sheet::before,.fine::before{content:"";position:absolute;inset:7px 7px 0;border:1px solid var(--frame);border-bottom:0;border-radius:3px 3px 0 0;pointer-events:none}
.sheet :focus-visible,.fine :focus-visible{outline-color:var(--kraft-ink)}
h1{font:500 clamp(28px,4vw,40px)/1.05 var(--gothic);margin:4px 0 12px;text-wrap:balance}
h2{font:500 20px/1.2 var(--gothic);letter-spacing:.06em;text-transform:uppercase;margin:30px 0 8px;padding-bottom:4px;border-bottom:2px solid var(--kraft-ink);text-wrap:balance}
h3{font:500 15px/1.3 var(--gothic);letter-spacing:.06em;text-transform:uppercase;margin:18px 0 4px}
p,li{text-wrap:pretty}p{margin:0 0 12px;max-width:68ch}
.sheet a{color:var(--kraft-ink);text-decoration-thickness:1px;text-underline-offset:3px}@media(hover:hover){.sheet a:hover{text-decoration-thickness:2px}}
.lede{font-size:19px;max-width:62ch}
.note{font-size:15px;color:var(--kraft-ink2)}
table{border-collapse:collapse;width:100%;margin:6px 0 14px;font-size:16px}
th,td{text-align:left;vertical-align:top;padding:7px 12px 7px 0;border-top:1px solid var(--kraft-rule)}
thead th{font:500 13px/1.3 var(--gothic);letter-spacing:.06em;text-transform:uppercase;border-top:0;color:var(--kraft-ink2)}
.call{font:600 16px/1.4 var(--gothic);letter-spacing:.03em;white-space:nowrap}
ul.plain{list-style:none;margin:0 0 12px;padding:0}ul.plain>li{padding:6px 0;border-top:1px solid var(--kraft-rule);font-size:16px;line-height:1.4}
ul.plain>li:last-child{border-bottom:1px solid var(--kraft-rule)}
.when{font:500 14px/1.3 var(--gothic);letter-spacing:.06em;text-transform:uppercase;color:var(--kraft-ink2);margin:22px 0 2px}
details{margin:4px 0 14px}summary{cursor:pointer;font:500 15px/1.3 var(--gothic);letter-spacing:.04em;padding:10px 0}
.count{font:600 16px/1.4 var(--gothic);white-space:nowrap}
.fine{position:relative;padding:12px 32px 22px;border-radius:0 0 6px 6px;background:var(--kraft);color:var(--kraft-ink2);font-size:15px;line-height:1.45;border-top:1px solid var(--kraft-rule)}
.fine::before{inset:0 7px 7px;border:1px solid var(--frame);border-top:0;border-radius:0 0 3px 3px}
.fine a{color:var(--kraft-ink)}
th.band{font:500 13px/1.3 var(--gothic);letter-spacing:.06em;text-transform:uppercase;color:var(--kraft-ink2);padding-top:16px}
.cleared{font-size:16px}
@media(max-width:600px){.sheet{padding:18px 20px 12px}.fine{padding:10px 20px 20px}
  table.dial,.dial tbody,.dial tr,.dial td,.dial th{display:block}.dial thead{display:none}
  .dial tr{padding:7px 0;border-top:1px solid var(--kraft-rule)}.dial td,.dial th{border:0;padding:0}
  .dial td.call,.dial td.nm{display:inline}.dial td.nm::before{content:"  "}.dial td.fmt{font-size:15px;color:var(--kraft-ink2)}}"""


def flabel(s):
    return f"{s['f']} AM" if s['band'] == 'AM' else f"{s['f'] / 1000:.3f} MHz" if s['band'] == 'SW' else f"{s['f']:.1f} FM"


def name_of(s):
    return s.get('tag') or s['name'] if s['name'] == s['call'] else s['name']


def stations(k):
    """The stations the pages list in schedule week k, in dial order: AM, FM and shortwave, each by frequency. Those on
    the dial by the start it goes by (ndlib.on_dial), and any whose first week is the next, with its date (since): a
    page built one week is read the next. Before (audit C9, 21 Dec 2026) the pages listed every station in the table,
    840's two weeks before their first."""
    return sorted((s for s in TABLE['stations'] if on_dial(s, k + 1)), key=lambda s: ([b for b, _ in BANDS].index(s['band']), s['f']))


def since(s, k):
    """The day a station listed before its first week comes on the air ('11 January 2027'), or None once it's on."""
    return None if on_dial(s, k) else taped(s['start'])


def years(k):
    """{pd}: the latest year whose recordings are in the US public domain in week k (src/page/02-weeks.js pdYear);
    {last}: the Gramophone's latest record in its crate that week."""
    pd = int(week_date(k)[:4]) - 101
    g = head_catalog(week=k).get('gramophone') or {'e': []}
    last = max((int(e.split('|')[3]) for e in g['e']), default=pd)
    return pd, last


def policy(page):
    """The page's content policy: its style block and any script by hash, fonts and pictures from the site, nothing else."""
    sha = lambda tag: ["'sha256-%s'" % base64.b64encode(hashlib.sha256(x.encode('utf-8')).digest()).decode()  # noqa: E731
                       for x in re.findall(rf'<{tag}>(.*?)</{tag}>', page, re.S)]
    scripts = sha('script')
    return "; ".join(["default-src 'none'", 'style-src ' + ' '.join(sha('style')), 'script-src ' + (' '.join(scripts) if scripts else "'none'"),
                      "img-src 'self'", "font-src 'self'", "base-uri 'none'", "form-action 'none'"])


def page(name, title, desc, body, listed):
    nav = '<ul>' + ''.join(f'<li><a href="{f}"' + (' aria-current="page"' if f == name else '') + f'>{esc(t)}</a></li>' for f, t in PAGES) + '</ul>'
    robots = '' if listed else '<meta name="robots" content="noindex">\n'
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Needle &amp; Dial</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#0e0a08">
<link rel="icon" href="icons/favicon.ico" sizes="32x32">
<link rel="icon" href="icons/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
{robots}<link rel="canonical" href="{esc(SITE['url'] + name)}">
<link rel="preload" href="fonts/newsreader-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/oswald-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header class="top"><a class="home" href="./">Needle &amp; Dial</a><nav aria-label="Pages">{nav}</nav></header>
<main class="sheet">
<h1>{esc(title)}</h1>
{body}
</main>
<footer class="fine">Needle &amp; Dial is not affiliated with the Internet Archive. Station call letters are fictional. <a href="./">Back to the radio</a> · <a href="https://archive.org/donate">Donate to the Internet Archive</a> · <a href="./#legal">Privacy, terms and takedowns</a>.</footer>
</div>
</body>
</html>
"""
    charset = '<meta charset="utf-8">\n'
    return out.replace(charset, charset + f'<meta http-equiv="Content-Security-Policy" content="{policy(out)}">\n', 1)


# ---- About -----------------------------------------------------------------------------------------------------------
def about(k, pd, last):
    listed, rows = stations(k), []
    news = ' and '.join(f"{esc(s['call'])}'s" for s in listed if s.get('news'))  # the stations whose newscasts are written for the site
    for band, label in BANDS:
        ss = [s for s in listed if s['band'] == band]
        rows.append(f'<tr><th class="band" colspan="3" scope="colgroup">{esc(label)}</th></tr>')
        rows += [f'<tr><td class="call">{esc(s["call"])} · {esc(flabel(s))}</td><td class="nm">{esc(name_of(s))}</td>'
                 f'<td class="fmt">{esc(s["fmt"].replace("{last}", str(last)))}{f" (from {since(s, k)})" if since(s, k) else ""}</td></tr>' for s in ss]
    written = (f" So are {news} newscasts: each day's are written as the news stood on the same date in 1999, from the reporting of the time, "
               "and the radio's card marks them as written for the site.") if news else ''
    return f"""<p class="lede">Needle &amp; Dial is a radio for the sound the Internet Archive keeps. Each of its stations keeps a format, as a real station does, and you tune them on a dial by hand.</p>
<h2>The stations</h2>
<table class="dial"><thead><tr><th scope="col">Station</th><th scope="col">Name</th><th scope="col">Format</th></tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table>
<h2>One schedule for everyone</h2>
<p>Every station runs on a fixed weekly schedule that each listener's browser works out from the same starting moment, so everyone tuned to a station hears the same program at the same second. Dramas start on the hour or the half hour, and station IDs, vintage commercials and short pieces fill the gaps between programs, with each station's legal ID near the top of every hour. A week's schedule is drawn up the Saturday before it starts, from what the Archive holds that day, and the Radio Log under the radio prints it.</p>
<h2>Where the sound comes from</h2>
<p>Every program and every record streams from its page on the Internet Archive, and the radio's card links each one to its page: the site itself serves only the stations' announcements, jingles and newscasts. The Archive's contributors uploaded the recordings: the Old Time Radio Researchers, LibriVox's volunteer readers, the Great 78 Project, the Library of Congress's National Jukebox, the Live Music Archive's tapers, musicians and labels who share their own recordings, NASA, and the listeners who taped pirate radio off the air. <a href="credits.html">Credits</a> names each station's sources. If you enjoy what you hear, <a href="https://archive.org/donate">give to the Archive</a>.</p>
<h2>What plays</h2>
<p>Recordings their uploaders shared, under the license each gives where there is one: the radio's card names it, with the credit it asks for. On the Jukebox and the Gramophone, records published in {pd} or earlier, which are out of copyright in the US. On Nocturne, works published in {pd + 5} or earlier, in recordings their performers put in the public domain or under Creative Commons.</p>
<p>The recordings are of their time, and some carry its attitudes. Some are kept off the air, by rules a person set and by a person who has listened to them: <a href="left-off.html">What doesn't air</a> counts them, station by station, and says why. 6925 plays pirate radio as it went out, and <a href="./#warnh">the radio's page warns</a> that some of it is crude or offensive.</p>
<h2>What's synthetic</h2>
<p>The stations' announcements, their legal IDs and the lines between programs, are read by synthetic voices made with Kokoro, an open text-to-speech model, from scripts written for the site.{written} Most stations read their legal ID over a few seconds of a public-domain record, the station's jingle, which <a href="credits.html#jingles">Credits</a> names. The chimes, the interval signals, Mission Control's Quindar tones and 6925's Morse code are tones the radio plays itself. Nothing else is made for the site: every {'other ' if news else ''}program and every piece of music is a recording from the Archive.</p>
<h2>When something's wrong</h2>
<p>Press Report by email on the radio's card while the recording plays: it writes an email to <a href="mailto:reports@needleanddial.com">reports@needleanddial.com</a> in your mail app with what was playing filled in. Without a mail app, write to that address with the station, the title and when it aired. To have a recording you hold the rights to taken off the air, write to <a href="mailto:takedown@needleanddial.com">takedown@needleanddial.com</a>, or see <a href="./#takedownh">If a recording shouldn't be here</a>. Questions and suggestions go to <a href="mailto:info@needleanddial.com">info@needleanddial.com</a>.</p>
<h2>The code</h2>
<p>Needle &amp; Dial's code is open source, under the <a href="https://mozilla.org/MPL/2.0/">Mozilla Public License 2.0</a>: anyone can read it, reuse it or suggest a change <a href="https://github.com/mattforney/needle-and-dial">on GitHub</a>. The license doesn't cover the announcements, jingles and newscasts, the site's name and logo, or the recordings, which belong to their owners.</p>"""


# ---- Updates ---------------------------------------------------------------------------------------------------------
MOVE = """(() => { const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date());
  const soon = document.getElementById('soon'), past = document.getElementById('past');
  if (!soon || !past) return;
  [...soon.querySelectorAll('article')].filter((a) => a.dataset.date <= today).forEach((a) => past.prepend(a));
  if (!soon.querySelector('article')) document.getElementById('soonh').closest('section').hidden = true; })();"""


def updates(today):
    """src/updates.json's entries: those dated after `today` under Coming up, soonest first, the rest newest first.
    MOVE keeps it so after the build, on the reader's day."""
    entries = json.loads((ROOT / 'src' / 'updates.json').read_text(encoding='utf-8'))['entries']
    fmt = lambda d: datetime.date.fromisoformat(d).strftime('%-d %B %Y')  # noqa: E731
    item = lambda e: (f'<article data-date="{e["date"]}"><p class="when"><time datetime="{e["date"]}">{fmt(e["date"])}</time></p>'  # noqa: E731
                      f'<h3>{esc(e["title"])}</h3><p>{esc(e["text"])}</p></article>')
    soon = sorted((e for e in entries if e['date'] > today), key=lambda e: e['date'])
    past = sorted((e for e in entries if e['date'] <= today), key=lambda e: e['date'], reverse=True)
    out = '<p class="lede">What\'s new on the dial, newest first.</p>'
    out += ('<section' + ('' if soon else ' hidden') + '><h2 id="soonh">Coming up</h2><div id="soon">' + ''.join(item(e) for e in soon) + '</div></section>')
    out += '<section><h2>Updates</h2><div id="past">' + ''.join(item(e) for e in past) + '</div></section>'
    return out + f'<script>{MOVE}</script>'


# ---- Credits ---------------------------------------------------------------------------------------------------------
def catalog(key):
    p = ROOT / 'catalog' / f'{key}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def few(xs, others, n=2):
    """'A', 'A and B', 'A, B and C', or 'A, B and 3 others'."""
    if len(xs) <= n + 1:
        return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
    return f"{', '.join(xs[:n])} and {len(xs) - n} {others}"


def short(xs, n=2):
    xs = list(dict.fromkeys(x for x in xs if x))
    return ', '.join(xs[:n]) + (f' and {len(xs) - n} more' if len(xs) > n else '')


SURNAME = {'Ralph Vaughan Williams': 'Vaughan Williams', 'Antônio Carlos Gomes': 'Carlos Gomes'}


def surname(c):
    return SURNAME.get(c, c.split()[-1])


def works_label(ws):
    """An upload of Nocturne's: its work, or how many works by whom, and who plays them."""
    if len(ws) == 1:
        w = ws[0]
        return f"{surname(w['c'])}: {w['n']} ({w['p']})"
    cs = list(dict.fromkeys(surname(w['c']) for w in ws))
    ps = list(dict.fromkeys(w['p'] for w in ws))
    return f"{len(ws)} works by {few(cs, 'other composers')}, played by {few(ps, 'others')}"


def taped(d):
    try:
        return datetime.date.fromisoformat(d).strftime('%-d %B %Y')
    except (TypeError, ValueError):
        return d


def uploads(key, c):
    """{item: [what of it the station plays]} for a station's library, in the order it lists them. One entry may
    instead be the line's whole label, as (link text, what follows it)."""
    out = {}
    add = lambda i, what: out.setdefault(i, []).append(what)  # noqa: E731
    if key in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh'):
        for s in c['s']:
            add(s['i'], s.get('n') or s['i'])
    elif key == 'storytime':
        for s in c['s'] + c.get('p', []):
            if s.get('n'):  # a book or a collection by its name (the holiday programs')
                add(s['i'], f"{s['n']} ({s['a']})" if s.get('a') else s['n'])
                continue
            for e in s['e']:
                p = e.split('|')
                add(s['i'], f"{p[2]} ({p[3]})" if len(p) > 3 and p[3] else p[2])
    elif key == 'tapers':
        for s in c['s']:
            add(s['i'], ', '.join(x for x in (s['a'], taped(s['d']), s.get('v')) if x))
    elif key == 'freeform':
        for s in c['s']:
            add(s['i'], (s['al'], s['a']) if s.get('al') else (s['a'], ''))
    elif key == 'nocturne':
        by = {}
        for w in c['w']:
            by.setdefault(w.get('i', c['i']), []).append(w)
        for i, ws in by.items():
            add(i, (works_label(ws), ''))
        if c.get('fi'):
            add(c['fi'], (f"Chopin's complete works: {len(c['f'])} pieces, played between the others", ''))
    elif key == 'mission':
        for m in c['m']:
            add(m['i'], f"{m['n']}, the mission's tapes")
        for x in c.get('p', []) + c.get('s', []):
            add(x['i'], x.get('x') or x['i'])
    elif key == 'gramophone':
        for e in c['e']:
            p = e.split('|')
            add(p[0], f"{p[4]}, {p[5]} ({p[3]})" if p[5] else f"{p[4]} ({p[3]})")
    elif key == 'numbers':
        for x in c['p'] + c['f'] + c.get('h', []):
            for e in x['e']:
                add(x['i'], e.split('|')[2])
    elif 'weeks' in c:  # a talk station's (ndlib.talk_week): each show, by its name and its host or where it's from, and the days of it that air
        days = {}
        for slot in (x for _, w in sorted(c['weeks'].items()) for x in w):
            show = c['sh'][slot['sh']]
            by = ', ' + show['of'] if 'a' not in show else '' if show['a'].split()[-1] in show['n'] else ' with ' + show['a']
            for p in slot['p']:
                days.setdefault((p['i'], show['n'] + by), set()).add(slot.get('dt') or '')
        for (i, show), ds in days.items():
            on = short([taped(d) for d in sorted(ds)])
            add(i, show + (': ' + on if on else ''))
        for x in c.get('so', []) + c.get('sf', []):  # a daytimer's sign-on and sign-off
            for e in x['e']:
                add(x['i'], e.split('|')[2])
        spots = {}  # and what its breaks play: whose commercials and announcements, and of which years
        for g in c.get('fl', []):
            spots.setdefault((g['i'], g['k']), []).extend(e.split('|') for e in g['e'])
        for (i, k), es in spots.items():
            what = {'ad': 'commercial', 'psa': 'public service announcement'}[k]
            ys = sorted({p[3] for p in es if p[3]})
            when = f", {' to '.join(dict.fromkeys((ys[0], ys[-1])))}" if ys else ''
            add(i, (f'{what.capitalize()}s' if len(es) > 1 else f'A {what}') + f"{when}: {short([p[2].split(': ')[0] for p in es], 3)}")
    return out


def same(a, b):
    k = lambda x: re.sub(r'\W+', '', x).casefold()  # noqa: E731
    return k(a) == k(b)


def credit_line(i, whats, rights):
    """An upload's line: what of it plays, linked to its page; then, if it carries a Creative Commons license, the
    credit its card shows (unless the line already names it) and the license, linked to its deed."""
    if isinstance(whats[0], tuple):
        label, by = whats[0]
    else:
        label, by = short(whats, 2) if len(whats) > 1 else whats[0], ''
    out = f'<li><a href="{ARCHIVE}{esc(i)}">{esc(label)}</a>' + (f', by {esc(by)}' if by else '')
    r = rights['items'].get(i)
    if r:
        name, deed = rights['licences'][r[0]]
        who = r[1] if len(r) > 1 else ''
        if who and not same(who, by) and not same(who, label):
            out += f' · {esc(who)}'
        out += f' · <a href="{esc(deed)}">{esc(name)}</a>'
    return out + '</li>'


def credits(k, pd):
    listed = stations(k)
    rights = json.loads((ROOT / 'catalog' / 'rights.json').read_text(encoding='utf-8'))
    out = ['<p class="lede">Every recording on the dial comes from the <a href="https://archive.org/">Internet Archive</a>, uploaded by the people and collections below. '
           'Each upload is linked to its page; where it carries a Creative Commons license, the credit and the license follow it, as on the radio\'s card.</p>']
    for s in listed:
        c = catalog(s['key'])
        if not c:
            continue
        out.append(f'<h2 id="{esc(s["key"])}">{esc(s["call"])} · {esc(name_of(s))}</h2><p>{esc(s["rights"].replace("{pd}", str(pd)))}{f" On the air from {since(s, k)}." if since(s, k) else ""}</p>')
        if s['key'] == 'jukebox':
            out.append(f'<p>{len(c["e"]):,} sides, each its own upload: the copies of the Library of Congress\'s <a href="https://www.loc.gov/collections/national-jukebox/">National Jukebox</a> '
                       'that the <a href="https://archive.org/details/hessel-digital-library">Hessel Digital Library</a> put in the Archive\'s 78 rpm collection, with the Library\'s details of each record. '
                       'The radio\'s card links each side to its page.</p>')
            continue
        ups = uploads(s['key'], c)
        if not ups:
            continue
        lines = [credit_line(i, w, rights) for i, w in ups.items()]
        out.append(f'<details><summary>{len(ups):,} upload{"s" if len(ups) != 1 else ""}</summary><ul class="plain">' + ''.join(lines) + '</ul></details>')
    ads = catalog('ads')
    if ads:
        out.append(f'<h2 id="ads">Commercials</h2><p>Vintage commercials between the programs, from the Archive\'s <a href="{ARCHIVE}{esc(ads["i"])}">Old Time Radio Advertisements</a> collection.</p>')
    jm = ROOT / 'audio' / 'jingles' / 'manifest.json'
    beds = {st['key']: st['bed'] for st in (json.loads(jm.read_text(encoding='utf-8'))['stations'] if jm.exists() else [])
            if st.get('bed') and any(c.get('approved') for c in st['clips']) and any(s['key'] == st['key'] for s in listed)}
    if beds:
        # A bed from the Archive links to its item; 840's, from Wikimedia Commons, to their file's page there.
        lines = [f'<li><span class="call">{esc(st["call"])}</span> <a href="{esc(beds[st["key"]].get("page") or ARCHIVE + beds[st["key"]]["identifier"])}">{esc(beds[st["key"]]["title"])}</a>, '
                 + esc(', '.join(str(x) for x in (beds[st['key']]['creator'], beds[st['key']].get('year')) if x)) + '</li>' for st in listed if st['key'] in beds]
        out.append(f'<h2 id="jingles">Jingles</h2><p>{NUMBER.get(len(beds), str(len(beds)))} stations read their legal IDs over a few seconds of a public-domain recording, '
                   'which the site mixes with the voice and serves itself:</p><ul class="plain">' + ''.join(lines) + '</ul>')
    # The newscasts' sounders (audio/sounders, tools/jingles/beds.py sounders): each newscast's bed, once one of its
    # opens over it is approved, and a station with newscasts is listed.
    sm = ROOT / 'audio' / 'sounders' / 'manifest.json'
    sb = [st for st in (json.loads(sm.read_text(encoding='utf-8'))['stations'] if sm.exists() else []) if any(c.get('approved') for c in st['clips'])]
    if sb and any(s.get('news') for s in listed):
        lines = [f'<li><span class="call">{esc(st["name"])}</span> <a href="{esc(st["bed"].get("page") or ARCHIVE + st["bed"]["identifier"])}">{esc(st["bed"]["title"])}</a>, '
                 + esc(', '.join(str(x) for x in (st['bed']['creator'], st['bed'].get('year')) if x)) + '</li>' for st in sb]
        out.append('<h2 id="sounders">Sounders</h2><p>840\'s newscasts open over a few seconds of a public-domain recording, '
                   'which the site mixes with the anchor\'s voice and serves itself:</p><ul class="plain">' + ''.join(lines) + '</ul>')
    hol = catalog('holiday') or {}
    seen = set()
    for s in listed:
        c = catalog(s['key'])
        if c and s['key'] != 'jukebox':
            seen.update(uploads(s['key'], c))
    extra = {}
    for key, v in hol.items():
        if not isinstance(v, dict):
            continue
        if key == 'nocturne':
            ups = uploads('nocturne', {'w': v['w'], 'i': '', 'fi': '', 'f': []})
            ups.pop('', None)
        elif key in ('gramophone', 'jukebox'):
            ups = uploads('gramophone', v) if key == 'gramophone' else {}
        elif key == 'tapers':
            ups = uploads('tapers', v)
        elif key == 'storytime':
            ups = uploads('storytime', v)
        else:
            ups = uploads('whodunit', {'s': v.get('s', []) + v.get('c', [])})
        for i, w in ups.items():
            if i not in seen:
                extra.setdefault(i, []).extend(w)
    if extra:
        out.append('<h2 id="holiday">Christmas and New Year\'s</h2><p>The holiday programs the stations add from 14 December to New Year\'s Day, beyond the uploads above.</p>'
                   f'<details><summary>{len(extra):,} uploads</summary><ul class="plain">' + ''.join(credit_line(i, w, rights) for i, w in extra.items()) + '</ul></details>')
    out.append('<h2>Voices and type</h2><p>The announcers are synthetic voices made with <a href="https://huggingface.co/hexgrad/Kokoro-82M">Kokoro</a> (Apache 2.0). '
               'The page\'s typefaces are Limelight, Oswald and Newsreader, under the SIL Open Font License.</p>')
    return '\n'.join(out)


# ---- What doesn't air ------------------------------------------------------------------------------------------------
def read(*p):
    q = ROOT.joinpath(*p)
    return json.loads(q.read_text(encoding='utf-8')) if q.exists() else {}


def li(n, many, one):
    """A count, and what it counts: `one` for one, `many` for more."""
    return f'<li><span class="count">{n:,}</span> {esc(many if n != 1 else one)}</li>' if n else ''


def also(*lines):
    """What a station plays that a rule would have kept off, or plays only in its season."""
    lines = [x for x in lines if x]
    return '<p>Among the ones that play:</p><ul class="plain">' + ''.join(lines) + '</ul>' if lines else ''


def jukebox_xmas():
    """The line under the Jukebox's list: its Christmas sides, which play, but only on Christmas Eve and Day."""
    lib = read('catalog', 'jukebox.json')
    n = sum(1 for e in lib.get('e', []) if jukebox_christmas(e.split('|')[4]))
    if not n:
        return ''
    return (f"<p>Its {n:,} Christmas sides play only on Christmas Eve and Christmas Day.</p>" if n > 1 else
            "<p>Its one Christmas side plays only on Christmas Eve and Christmas Day.</p>")


def left_off():
    jl, jh = read('research', 'jukebox', 'left-out.json'), read('research', 'jukebox', 'held.json')
    jb = jl.get('left out', {})
    gh, nh, lh = read('research', 'gramophone', 'held.json'), read('research', 'numbers', 'held.json'), read('research', 'library', 'held.json')
    hand = read('catalog', 'review', 'held.json').get('files', {})
    why = list((gh.get('why') or {}).values())
    kind = lambda w: ('copyright' if re.match(r'(?i)copyright|matt\'s call, 3 dec: left out for copyright', w) else  # noqa: E731
                      'parts' if w.startswith('One part of a record') else 'listen' if w.startswith('For Matt to hear') else
                      'copy' if w.startswith('A second copy') else 'broken' if w.startswith('Broken') else 'content')
    k = {x: sum(1 for w in why if kind(w) == x) for x in ('copyright', 'parts', 'listen', 'copy', 'broken', 'content')}
    # Records kept for their season, by the season the reason names, and whether the holiday programs play them yet.
    hol = {e.split('|')[0] for e in ((catalog('holiday') or {}).get('gramophone') or {}).get('e', [])}
    season = collections.Counter((w.split(':')[0], i.split('/')[0] in hol) for i, w in (gh.get('reserved') or {}).items())
    sacred = sum(n for (w, h), n in season.items() if w == 'Sacred' and not h)
    xmas = sum(n for (w, h), n in season.items() if h)
    other = sorted(w.replace(' only', '') for (w, h), n in season.items() if w not in ('Sacred',) and not h for _ in range(n))
    out = ["<p class=\"lede\">Some recordings don't air on Needle &amp; Dial: some by rules a person set, some after a person has listened to them. "
           "This page counts them, station by station, and says why, so anyone can check the choices.</p>",
           "<p>Titles are first checked against a private list of slurs and minstrel-show words. A title it flags is held for a listen, and a person who has "
           "heard the recording either clears it, and it plays as it is, or holds it. The list stays private, and the titles held for what they say "
           "aren't printed here.</p>",
           '<h2>The Jukebox</h2>',
           f"<p>The Archive holds {jl.get('sides', 0):,} sides from the National Jukebox, and {jl.get('plays', 0):,} of them play. The rest are left off:</p>" if jl else '',
           '<ul class="plain">',
           li(jb.get('caricature', 0), 'sides the Library of Congress files under “ethnic characterizations”: dialect and blackface caricature.',
              'side the Library of Congress files under “ethnic characterizations”: dialect and blackface caricature.'),
           li(jb.get('title', 0), 'sides whose titles carry a slur or a minstrel-show word.', 'side whose title carries a slur or a minstrel-show word.'),
           li(jb.get('troupe', 0), 'sides by minstrel troupes and blackface acts, whatever their titles say.', 'side by a minstrel troupe or a blackface act, whatever its title says.'),
           li(jb.get('heard', 0), 'sides held after a listen, for offensive lyrics.', 'side held after a listen, for offensive lyrics.'),
           li(jb.get('cut off', 0), 'files the Archive has only the start of, cut off partway.', 'file the Archive has only the start of, cut off partway.'),
           li(jb.get('another take', 0), 'second takes of a side that plays: the most played take airs.', 'second take of a side that plays: the most played take airs.'),
           li(jb.get('Easter', 0), 'Easter records, kept for Easter programs, as the Gramophone keeps its own.', 'Easter record, kept for Easter programs, as the Gramophone keeps its own.'),
           li(jb.get('part alone', 0), "parts of records in parts whose other parts the Library's collection doesn't have: none of a record plays without the rest.",
              "part of a record in parts whose other parts the Library's collection doesn't have: none of it plays without the rest."),
           li(jb.get('no sound', 0) + jb.get('length', 0) + jb.get('no file', 0) + jb.get('gone', 0), 'files that are silent, missing, or too short or long to be a whole side.',
              'file that is silent, missing, or too short or long to be a whole side.'),
           '</ul>',
           jukebox_xmas(),
           also(li(len(jh.get('cleared') or {}), 'sides the word list or the genre would have held, cleared after a listen.',
                   'side the word list or the genre would have held, cleared after a listen.')),
           '<h2>The Gramophone</h2>',
           f"<p>The Gramophone's library holds {len((catalog('gramophone') or {}).get('e', [])):,} records. These are kept off the air:</p>",
           '<ul class="plain">',
           li(k['content'], 'records held for an offensive title, offensive lyrics, or a title in dialect.', 'record held for an offensive title, offensive lyrics, or a title in dialect.'),
           li(k['listen'], 'records waiting for a listen, most of them songs that may be sung in dialect.', 'record waiting for a listen: a song that may be sung in dialect.'),
           li(k['copyright'], "records that are, or may still be, under US copyright: recorded or issued later than the Archive's date says, or with a label too worn to read.",
              "record that is, or may still be, under US copyright: recorded or issued later than the Archive's date says, or with a label too worn to read."),
           li(k['parts'], "parts of records in parts whose other parts aren't in the same upload: none of a record plays without the rest.",
              "part of a record in parts whose other parts aren't in the same upload: none of it plays without the rest."),
           li(k['copy'], 'second copies of records that play.', 'second copy of a record that plays.'),
           li(k['broken'], "records whose file at the Archive is broken: mostly silence.", "record whose file at the Archive is broken: mostly silence."),
           li(sacred, 'hymns and other sacred records, kept off the everyday schedule for a program of sacred music.',
              'hymn or other sacred record, kept off the everyday schedule for a program of sacred music.'),
           li(len(other), 'records kept for programs in their own seasons: ' + ' and '.join(f"{'an' if w[0] in 'AEIOU' else 'a'} {w} record" for w in other) + '.',
              f"{'an' if other[0][0] in 'AEIOU' else 'a'} {other[0]} record, kept for a program in its season." if other else ''),
           '</ul>',
           also(li(len(gh.get('cleared') or {}), 'records cleared after a listen, which the word list, or a likely dialect lyric, had held.',
                   'record cleared after a listen, which the word list, or a likely dialect lyric, had held.'),
                li(xmas, "Christmas records that play only in the Christmas and New Year's programs, from 14 December to New Year's Day.",
                   "Christmas record that plays only in the Christmas and New Year's programs, from 14 December to New Year's Day.")),
           '<h2>6925</h2>',
           '<p>Nothing is held. 6925 plays pirate radio as it went out, offensive content included, under <a href="./#warnh">a warning on the radio\'s page</a>. '
           + (f"Recordings the word list flags get a listen first; {len(nh.get('cleared') or {}):,} have been heard and cleared." if nh.get('cleared') else '') + '</p>',
           '<h2>Free Form and the Taper\'s Section</h2>',
           '<p>Every title is checked against the same word list. ' + ('None is held.' if not lh.get('ids') else f"{len(lh.get('ids')):,} are held.") + '</p>',
           '<h2>The old-time radio stations and Story Hour</h2>',
           '<p>Whodunit, Midnight, Rocket, Prairie, Laugh Line and Story Hour play the series and collections a person picked, with no word list. '
           'Their Christmas and New Year\'s episodes wait for the holiday programs. Story Hour keeps to stories of 5 to 55 minutes; a story by a writer known '
           'for dialect stories waits for a listen before it airs; and where volunteers read the same story more than once, the cleanest reading plays.</p>',
           '<h2>Nocturne</h2>',
           '<p>A work plays only if it was published early enough to be in the US public domain, and the same goes for an arrangement or an orchestration, '
           'unless a US military band made it: a federal work, in the public domain from the start. '
           'Shostakovich\'s orchestration of Mussorgsky\'s Songs and Dances of Death, made in 1962, stays off, and so does a Khovanshchina prelude from the same concert, '
           'most likely in his orchestration of 1959.</p>']
    if hand:
        names = {x['i']: x['n'] for key in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh') for x in (catalog(key) or {}).get('s', []) if x.get('n')}
        out.append('<h2>Taken off by hand</h2><p>Files taken off the air one by one, and why:</p><ul class="plain">'
                   + ''.join(f'<li><a href="{ARCHIVE}{esc(f.split("/")[0])}">{esc(names.get(f.split("/")[0], f.split("/")[0]))}</a>: {esc(r)}</li>' for f, r in hand.items()) + '</ul>')
    out.append('<h2>Recordings the Archive only streams</h2><p>A recording the Archive lets people stream but not download stays off the air until a person has reviewed it.</p>'
               '<h2>Something missing from this page?</h2><p>If you think a recording that plays should be on this page, press Report by email on the radio\'s card while it plays.</p>')
    return '\n'.join(x for x in out if x)


def write_pages(dist, listed=None):
    """The four pages, listed for search engines as src/site.json says, or as `listed` says: tools/build.py keeps a
    branch preview's out (audit C5)."""
    k = week_index(now())
    pd, last = years(k)
    listed = SITE['listed'] if listed is None else listed
    today = now().date().isoformat()
    pages = {
        'about.html': page('about.html', 'About Needle & Dial', 'What Needle & Dial is: radio stations of the Internet Archive\'s sound, on one schedule every listener shares.', about(k, pd, last), listed),
        'updates.html': page('updates.html', 'Updates', "What's new on Needle & Dial.", updates(today), listed),
        'credits.html': page('credits.html', 'Credits', 'Where every recording on Needle & Dial comes from, station by station.', credits(k, pd), listed),
        'left-off.html': page('left-off.html', "What doesn't air", 'What Needle & Dial keeps off the air, and why, station by station.', left_off(), listed),
    }
    for name, body in pages.items():
        (dist / name).write_text(body, encoding='utf-8')
    return {n: len(b.encode()) for n, b in pages.items()}
