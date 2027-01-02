# SPDX-License-Identifier: MPL-2.0
"""The site's pages beside the radio (6 Dec 2026, for the beta): About, Updates, Stations and the fine print. Each opens on a poster of
its own, the logo's building in the page's inks (DESIGN.md; "print", in src/stations.json), over its text on plain paper,
and each is static: its content policy lets nothing run but the line that puts it over the radio in the app (IN_APP), a few
on Updates that show each post from its day on (SHOW), one on Stations that puts Tune in where a new station's day was
(ON_AIR), the app's own, for its button (INSTALL), and the visit counter (src/count.js). tools/build.py writes them into
dist/ beside the radio's page.
A page's address is its file's name without .html (the owner, 31 Dec 2026), and GitHub Pages answers to either, so a link
shared with it still leads there.

  about.html      the owner's own words since 31 Dec 2026: why there's a Needle & Dial, how it works, where the programs come
                  from, whom to write to and for what, what AI made, where the code is, and a warning about what airs
  updates.html    src/updates.json's posts, newest first, each from its day on, and the way to its RSS feed (tools/feed.py)
  stations.html   the stations in dial order, each with its poster, what it plays and a way to tune in, and beside that its
                  sources: every Archive upload it plays, linked, with the credit and licence its card shows
                  (catalog/rights.json); the Jukebox's sides, too many to list, by their collection. After them come the
                  holidays' programs, by holiday and by station (HOLIDAYS), and the other credits. Until 31 Dec 2026 it
                  was Credits, with the sources alone (the owner: "The page will combine two functions: the station
                  directory and the credits")
  app.html        how to put the site on a phone or a computer as an app (docs/app.md), with a button for it where the browser
                  offers to. Until 31 Dec 2026 it stood under How it works, on the radio's page, which links it now
  privacy.html, terms-of-use.html  the privacy policy and the terms of use, each a page of its own since 31 Dec 2026, linked
                  in every page's foot with the part of About on taking a recording off the air (FOOT). Until then all three
                  stood at the end of the radio's page
  press.html      for whoever writes about the site (the owner, 1 Jan 2027): what it is in a line, in a few sentences and at
                  length, a few facts, which the build counts, and the pictures and the logo to save (PICTURES, LOGOS). In
                  the foot, after the fine print
  404.html        what GitHub Pages shows for an address the site doesn't have
  left-off.html, credits.html  send whoever opens them on to About and to Stations (MOVED)

And each station's own address, for a link to it (28 Dec 2026, the owner: "A link should be able to open one station"):

  640/index.html  needleanddial.com/640, by its number on the dial: it sends whoever opens it on to the radio, which starts
                  with the needle there (src/page/03-dial-memory.js), and tells a network that draws a picture of the link
                  what the station is, with a picture of its own (icons/links/, tools/icons.js)
"""
import base64
import collections
import datetime
import hashlib
import html
import json
import re
import shutil
import struct
from zoneinfo import ZoneInfo

import alerts
from ndlib import BEACON, COUNTS, FEED, NOTE, ROOT, SITE, TABLE, date_week, feed_link, follow, head_catalog, icon_links, lifted, logo, now, on_dial, poster_css, typeset, versioned, weather_week, week_date, week_index, week_start, with_counter

esc = html.escape
BANDS = ['AM', 'FM', 'SW']
PAGES = [('about', 'About'), ('updates', 'Updates'), ('stations', 'Stations'), ('app', 'The app'), ('privacy', 'Privacy policy'), ('terms-of-use', 'Terms of use'), ('press', 'Press')]  # by address
NAV, FINE = [*PAGES[:3], ('app', 'App')], PAGES[4:]  # those linked across the top of each page, and in its foot: the fine print, and Press
ARCHIVE = 'https://archive.org/details/'
NUMBER = dict(enumerate(['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen']))

PRINT = TABLE['print']

# A page's style: its inks first (page_inks), then the same type, paper and blocks of ink as the radio's page.
CSS = """@font-face{font-family:Archivo;font-weight:400 900;font-stretch:75% 125%;font-display:swap;src:url(fonts/archivo-latin.woff2) format('woff2')}
@font-face{font-family:Archivo;font-weight:400 900;font-display:swap;src:url(fonts/archivo-latin-ext.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0300-0303,U+0305-0307,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:Archivo;font-style:italic;font-weight:400 800;font-display:swap;src:url(fonts/archivo-italic-latin.woff2) format('woff2')}
@font-face{font-family:'Archivo Fallback';src:local('Arial'),local('Helvetica');size-adjust:98%;ascent-override:89.5%;descent-override:21.4%;line-gap-override:0%}
:root{--grain:url(posters/grain.webp);--soft:color-mix(in srgb,var(--key) 74%,var(--paper));--rule:color-mix(in srgb,var(--key) 35%,var(--paper));--tint:color-mix(in srgb,var(--key) 12%,var(--paper));--gut:max(2.4vw,14px);--side:max(var(--gut),(100% - 1240px)/2);--sans:Archivo,'Archivo Fallback',Arial,sans-serif}
*{box-sizing:border-box;min-width:0}
html{background:var(--flood);scrollbar-color:var(--key) var(--paper);overflow-x:clip} /* and body's: without this one a browser takes body's for the window's, which a finger drags sideways over the waves */
body{margin:0;background:var(--grain) var(--flood);color:var(--key);font:17px/1.55 var(--sans);overflow:clip;display:flex;flex-direction:column;min-height:100svh} /* clip: on a short page the waves go on below its end, and it scrolled there */
body>footer{flex:1 0 auto;align-content:start}
a{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}@media(hover:hover){a:hover{text-decoration-thickness:2px}}
:focus-visible{outline:3px solid var(--key);outline-offset:3px}
::selection{background:var(--key);color:var(--paper)}
/* The poster: the logo, the site's name and the pages across its top, the page's title and what it's about, and the logo's
   building on its floor, its waves going out over all of it: a screen of dots, turned as the press turns it, that shows
   through rings */
.top{position:relative;z-index:1;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 28px;padding:12px var(--side) 0}
.home{--m:60px;position:relative;display:flex;align-items:center;min-height:var(--m);padding-left:calc(var(--m) + 8px);font-weight:900;font-stretch:125%;font-size:30px;line-height:1;letter-spacing:-.03em;text-decoration:none}
.home::before{content:"";position:absolute;left:calc(var(--m)*-.075);top:0;width:var(--m);height:var(--m);background:var(--logo) center/contain no-repeat}
nav ul{display:flex;flex-wrap:wrap;gap:0 24px;margin:0;padding:0;list-style:none}
nav a{display:block;padding:11px 0;font-weight:700;font-size:16px;line-height:22px;text-decoration:none}
@media(hover:hover){nav a:hover{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:5px}}nav a[aria-current="page"]{text-decoration:underline;text-decoration-thickness:4px;text-underline-offset:6px}
.head{--art:clamp(300px,34vw,460px);position:relative;isolation:isolate;display:grid;align-content:end;min-height:var(--art);padding:clamp(28px,5vw,56px) var(--side) calc(var(--art)*.12 + 30px)}.head>*{max-width:calc(100% - var(--art) - 12px)}
.head::before,.head::after,.head .art{content:"";position:absolute;z-index:-1;pointer-events:none}
.head::after{inset:auto 0 0;height:calc(var(--art)*.12);background:var(--grain) var(--floor)}
.head .art{right:var(--side);bottom:0;z-index:0;width:var(--art);max-width:none;height:var(--art);background:var(--pic) center/contain no-repeat}
.head::before{--r:1250px;right:calc(var(--side) + var(--art)*.5 - var(--r));bottom:calc(var(--art)*.714 - var(--r));width:calc(2*var(--r));height:calc(2*var(--r));rotate:22deg;background:radial-gradient(circle,var(--wave) 2px,#0000 2.5px) 0 0/7px 7px;--rings:repeating-radial-gradient(circle,#0000 0 16px,#000 21px 25px,#0000 30px 46px),radial-gradient(closest-side,#000 10%,#0000);-webkit-mask:var(--rings);-webkit-mask-composite:source-in;mask:var(--rings);mask-composite:intersect}
h1{margin:0 0 18px;font-weight:900;font-stretch:125%;font-size:clamp(40px,7vw,92px);line-height:.95;letter-spacing:-.04em;text-wrap:balance}
.lede{max-width:min(34em,100% - var(--art) - 12px);margin:0;font-size:clamp(18px,1.7vw,21px);font-weight:500;line-height:1.4;text-wrap:pretty}.asof{margin:14px 0 0;font-weight:700;font-size:15px}
.getapp{justify-self:start;min-height:48px;margin:20px 0 0;padding:5px 18px;border:0;background:var(--key);color:var(--paper);font:800 17px/1.3 var(--sans);cursor:pointer;touch-action:manipulation}#say{margin:0;font-weight:800;font-size:18px}#say:not(:empty){margin-top:20px}
/* Its text, on plain paper: each part's heading beside what it heads */
.text{position:relative;background:var(--grain) var(--paper)}
.text>section{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:0 48px;width:min(1240px,100% - 2*var(--gut));margin-inline:auto;padding:38px 0 34px}.text>section+section{border-top:1px solid var(--rule)}.text>section[hidden]{display:none}.text>section>div{grid-column:2}#past{scroll-margin-top:56px}
h2,.text header{align-self:start;position:sticky;top:18px}.text header h2{position:static}h2{margin:0 0 12px;font-weight:900;font-stretch:118%;font-size:24px;line-height:1.08;letter-spacing:-.03em;text-wrap:balance}@media(min-width:1200px){h2{font-size:30px}}
h3{margin:0 0 4px;font-weight:800;font-stretch:108%;font-size:21px;line-height:1.25;letter-spacing:-.015em;text-wrap:balance}p+h3{margin-top:28px}h2[id],h3[id]{scroll-margin-top:24px}
p{margin:0 0 14px;max-width:54ch}p,li{text-wrap:pretty}
ul.plain{list-style:none;margin:0 0 16px;padding:0}ul.plain>li{padding:9px 0;border-top:1px solid var(--rule);font-size:16px;line-height:1.42}
.call{font-weight:800}code{font:700 .94em var(--sans)}code,a[href*="creativecommons.org/"]{white-space:nowrap}
.rss{margin:-6px 0 0}.rss a{display:inline-flex;align-items:center;gap:9px;min-height:48px;font-weight:700}.rss svg{flex:none;width:20px;height:20px;fill:currentColor}section:not([hidden])~section .rss{display:none} /* under the first heading in sight */
article{scroll-margin-top:20px;padding:26px 0 14px;border-top:1px solid var(--rule)}article:first-child,[hidden]+article{padding-top:0;border-top:0}article h3{max-width:526px}article h3+p{margin-top:8px}.when{margin:0 0 2px;font-weight:700;font-size:15px;color:var(--soft)}
picture{display:block;max-width:54ch;margin:12px 0 16px}.pic{display:block;max-width:54ch;margin:12px 0 16px}.pic picture{margin:0}@media(hover:hover){.pic:hover{translate:0 -2px}}picture img{display:block;width:100%;height:auto;outline:2px solid var(--rim);outline-offset:-2px}
/* The way to a new station, at the end of its post: a ticket to it, notched and perforated as the radio's own is. Its stub is
   the station's stamp, as the presets are, and past the perforation is what a press does. A frequency that two share has a
   stub for each, on a phone one over the other */
.tunes{display:flex;flex-wrap:wrap;gap:14px 16px;max-width:54ch;margin:20px 0 18px}.tune{--go:94px;flex:1 1 250px;max-width:362px;text-decoration:none}.tune:has(.stub+.stub){max-width:440px}
.tk{position:relative;display:flex;height:92px;--at:calc(100% - var(--go) + 1.5px);--cut:#0000 7.5px,#000 8px;-webkit-mask:radial-gradient(circle at var(--at) 0,var(--cut)),radial-gradient(circle at var(--at) 100%,var(--cut));-webkit-mask-composite:source-in;mask:radial-gradient(circle at var(--at) 0,var(--cut)),radial-gradient(circle at var(--at) 100%,var(--cut));mask-composite:intersect}
.tk::after{content:"";position:absolute;inset:0;z-index:3;--ring:#0000 7.5px,var(--rim) 8px 9.5px,#0000 10px;background:radial-gradient(circle at var(--at) 0,var(--ring)),radial-gradient(circle at var(--at) 100%,var(--ring));box-shadow:inset 0 0 0 2px var(--rim)} /* by night its cut edge, round the notches too */
.stub{position:relative;flex:1 1 0;background:var(--fl);color:var(--tx)}.stub::before{content:"";position:absolute;inset:0;z-index:2;background:var(--grain)}.stub b{position:absolute;left:12px;top:11px;width:calc(100% - 82px);max-width:104px;height:28px;overflow:hidden;color:transparent;background:var(--cl);-webkit-mask:var(--cal) 0 0/contain no-repeat;mask:var(--cal) 0 0/contain no-repeat}
.stub::after{content:"";position:absolute;right:6px;bottom:24px;width:64px;height:64px;background:var(--small) center bottom/contain no-repeat}
.stub span{position:absolute;z-index:1;left:12px;top:44px;font-weight:800;font-size:14px;line-height:18px}.stub span+span{inset:auto 0 0;padding:0 12px;background:var(--tx);color:var(--fl);font-weight:700;font-stretch:88%;line-height:24px;white-space:nowrap}
.go{flex:none;display:grid;place-items:center;width:var(--go);background:radial-gradient(circle,var(--fl) 1.2px,#0000 1.6px) 0 50%/3px 7px repeat-y,var(--grain) var(--tx);color:var(--fl);font-weight:800;font-size:18px}
@media(hover:hover){.tune:hover .tk{translate:0 -2px}}.tune:active .tk{translate:0 1px}@media(max-width:543px){.tune,.tune:has(.stub+.stub){max-width:none}}
@media(max-width:459px){.tune:has(.stub+.stub) .tk{display:grid;grid-template-columns:minmax(0,1fr) var(--go);height:auto}.tune:has(.stub+.stub) .stub{height:92px}.tune:has(.stub+.stub) .go{grid-area:1/2/3}}
summary{width:fit-content;min-height:48px;margin-bottom:8px;padding:11px 16px;background:var(--grain) var(--tint);box-shadow:inset 0 0 0 2px var(--rim);font-weight:700;cursor:pointer}
/* A holiday's list on Stations: each station's name stays in sight while its own programs go by under it */
.day h3{position:sticky;top:0;margin:0;padding:12px 0 8px;background:var(--grain) var(--paper);box-shadow:0 1px var(--rule)}.day ul+h3{margin-top:18px}.day .plain>li{padding-right:max(0px,100% - 62ch)}.day h3+.plain>li:first-child{border-top:0}.day li a{scroll-margin-top:60px} /* an upload of many recordings in lines no longer than 80 letters, under a rule right across */
/* On Press: what it is in a line, as large as the words on the poster; the facts, each beside its name, or under it on a
   phone; and what there is to save, right across the sheet: the radio on a computer beside it on a phone, which come out as
   tall as each other, and two and two after that; the logo in three pictures as tall as each other over the name on each of
   two grounds, the page's own and the other. The link that saves one covers all of it */
.short{font-size:21px;font-weight:500;line-height:1.4}.short+h3{margin-top:28px}
.facts{margin:0 0 6px}.facts>div{display:grid;grid-template-columns:7.5em minmax(0,1fr);gap:0 20px;padding:10px 0;border-top:1px solid var(--rule)}.facts>div:first-child,.plain.odd>li:first-child{padding-top:0;border:0}.facts dt{font-weight:800}.facts dd{margin:0;max-width:54ch;text-wrap:pretty}.plain.odd>li{padding-right:max(0px,100% - 60ch);font:inherit}
.text>section:has(.shots,.logos)>h2{position:static}.shots,.logos,.each{display:grid;gap:28px 24px;margin:22px 0 6px calc(-50% - 48px)}.each{margin:14px 0 6px}
.shots,.each{grid-template-columns:repeat(4,minmax(0,1fr))}.shots>*{grid-column:span 2}.shots>:first-child{grid-column:span 3}.shots>:nth-child(2){grid-column:auto}.shots>details{grid-column:1/-1}
.logos{grid-template-columns:40fr 21fr 21fr}.logos>:last-child{grid-column:span 2}.logos>:nth-child(2) img{aspect-ratio:1;padding:5%;object-fit:contain}.logos>:nth-child(n+4) img{height:150px;padding:24px;object-fit:contain}.logos>:last-child img{background:var(--key)}
.save{position:relative;margin:0}.save img{display:block;width:100%;height:auto;outline:1px solid var(--rule);outline-offset:-1px}.save figcaption{margin-top:9px;font-size:16px;line-height:1.35;text-wrap:pretty}.save a{font-weight:700}.save a::after{content:"";position:absolute;inset:0}.save span{display:block;margin-top:2px;font-size:15px;color:var(--soft)}
.save a:focus-visible{outline:0}.save a:focus-visible::after{outline:3px solid var(--key);outline-offset:3px}@media(hover:hover){.save:hover img{translate:0 -2px}.save:hover a{text-decoration-thickness:2px}}
/* A station on Stations: its poster, as On the dial has it, with its frequency along the foot, and beside that its name, what
   it plays and the way to it, on the ink of that foot. Its credits are beside them, or under them where there's no room */
[data-key]{--fl:var(--g);--tx:var(--k);--cl:var(--l);--small:var(--sday);--big:var(--day)}
.text:has(.rp)>section{grid-template-columns:minmax(0,2fr) minmax(0,3fr)}
header[data-key]{--w:clamp(112px,14vw,184px);display:grid;grid-template-columns:var(--w) minmax(0,1fr);grid-template-rows:auto auto minmax(0,1fr);gap:0 18px;align-items:start}header[data-key]>:not(.rp){grid-column:2}header[data-key] h2{margin-bottom:6px}header[data-key] p{margin-bottom:14px}
.rp{display:grid;grid-template-columns:minmax(0,1fr);grid-area:1/1/4;background:var(--grain) var(--fl);line-height:1;text-decoration:none}.rp::before{content:"";grid-area:1/1;aspect-ratio:10/13;background:var(--grain),var(--big) center/cover no-repeat}
.rp b{grid-area:1/1;justify-self:center;width:88%;aspect-ratio:2.9;margin-top:6.5%;overflow:hidden;color:transparent;background:var(--cl);-webkit-mask:var(--cal) center/contain no-repeat;mask:var(--cal) center/contain no-repeat}
.rp i{padding:.5em 2px .44em;background:var(--grain) var(--tx);color:var(--fl);text-align:center;font-style:normal;font-weight:800;font-stretch:118%;font-size:max(14px,var(--w)*.098);white-space:nowrap}
.to{justify-self:start;display:grid;align-content:center;min-height:48px;padding:5px 18px;background:var(--grain) var(--tx);box-shadow:inset 0 0 0 2px var(--rim);color:var(--fl);font-weight:800;font-size:17px;line-height:1.3;text-decoration:none}.to[hidden]{display:none}.from{font-weight:800}
@media(hover:hover){a.rp:hover,.to:hover{translate:0 -2px}}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.nb{white-space:nowrap}
footer{position:relative;display:flex;flex-wrap:wrap;align-items:baseline;gap:24px 72px;padding:34px var(--side) 52px;background:var(--grain) var(--key);color:var(--paper);font-size:15px;text-wrap:pretty}footer :focus-visible{outline-color:var(--paper)}.ways{flex:1 1 560px;margin-block:-11px}.ways ul{gap:0;max-width:620px;margin-left:-20px;clip-path:inset(-6px -6px -6px 14px)}.ways li{position:relative;padding-left:20px}.ways li::before{content:"·";position:absolute;left:8px;top:11px;line-height:22px} /* a dot between two links, and none at a line's start, where the clip has it. Seven are too many for one line beside the accounts, so they're in two: three, and then the fine print and Press */
.follow p{margin:0 0 12px;font-weight:800;font-size:18px}.follow div{display:flex;flex-wrap:wrap;justify-content:space-between;margin:0 -8px}
.follow a{display:grid;place-items:center;width:48px;height:48px;padding:0}.follow svg{width:32px;height:32px;fill:#fff}@media(hover:hover){.follow a:hover{background:color-mix(in srgb,#fff 18%,#0000)}}
@media(prefers-color-scheme:dark){.logos>:nth-child(4) img{background:var(--key)}.logos>:last-child img{background:none}:root{--soft:color-mix(in srgb,var(--key) 82%,var(--paper))}[data-key]{--fl:var(--k);--tx:var(--n);--cl:var(--n);--small:var(--snight);--big:var(--night)}footer{background:var(--grain) var(--flood);color:var(--key)}footer :focus-visible{outline-color:var(--key)}}
@media(display-mode:standalone){.app-out{display:none}}
@media(max-width:899px){.text>section,.text:has(.rp)>section{grid-template-columns:minmax(0,1fr);padding:30px 0 24px}.text>section>div{grid-column:1}#past{scroll-margin-top:108px}h2,.text header{position:static}.rss{margin-bottom:10px}header[data-key]{margin-bottom:18px}.shots,.logos{margin-left:0}}
@media(max-width:599px){.facts>div{display:block}.shots,.logos,.each{grid-template-columns:repeat(2,minmax(0,1fr));gap:24px 16px}.shots>*,.shots>:first-child,.shots>:nth-child(2),.logos>:first-child,.logos>:nth-child(4){grid-column:1/-1}.shots>:nth-child(2) img{width:min(240px,100%)}
  .top{padding-top:8px}.home{--m:46px;font-size:21px}.top ul{gap:0 min(18px,3.9vw)}nav a{font-size:15px}.top li:first-child{position:absolute;top:9px;right:var(--side)}
  .head{--art:66vw;min-height:0;padding:26px var(--side) calc(var(--art) + 4px)}.head>*{max-width:none}.head::before{--r:700px}}
@media(max-width:343px){header[data-key] h2{font-size:21px}} /* beside its poster, Gramophone is wider than what's left of the smallest phone's screen */
@media(forced-colors:active){.follow svg{fill:CanvasText}.head::before,.head::after{display:none}.head .art,.rp::before,.tk{forced-color-adjust:none}.rp b{aspect-ratio:auto;color:inherit;background:none;-webkit-mask:none;mask:none;text-align:center}}"""


def page_inks(name):
    """A page's own colours: its ground, its key ink, the paper, its waves (none on a silent page) and its floor by day; by
    night the ground's its key ink, as a station's is, its ground, lifted, letters it, and what lies on it has the cut
    edge of the stock (src/index.template.html)."""
    ground, first, second, key = PRINT['pages'][name]
    pic = lambda end: f'url(posters/page-{name}{end}.webp)'  # noqa: E731
    wave = lambda a, much: '#0000' if name in PRINT['silent'] else f'color-mix(in srgb,{a} {much}%,{first})'  # noqa: E731
    return (f':root{{color-scheme:light;--flood:{ground};--key:{key};--paper:{PRINT["paper"]};--rim:#0000;--wave:{wave(ground, 76)};--floor:{second};--logo:url(posters/mark.webp);--pic:{pic("")}}}'
            f'@media(prefers-color-scheme:dark){{:root{{color-scheme:dark;--flood:{key};--key:{lifted(ground)};--paper:color-mix(in srgb,var(--flood) 90%,var(--key));--rim:{PRINT["night"]};--wave:{wave(key, 70)};--floor:color-mix(in srgb,{key} 40%,{second});--logo:url(posters/mark-night.webp);--pic:{pic("-night")}}}}}\n')


def flabel(s):
    return f"{s['f']} AM" if s['band'] == 'AM' else f"{s['f'] / 1000:.3f} MHz" if s['band'] == 'SW' else f"{s['f']:.1f} FM"


def name_of(s):
    return s.get('tag') or s['name'] if s['name'] == s['call'] else s['name']


def heading(s):
    """A station as Stations heads what it has of it: its name and its place on the dial (the owner, 31 December 2026), which is
    all the name that a station named by its number has; and its call letters where two share one, as 840's do."""
    if s['name'] == s['call']:
        return s['call']
    return f"{s['name']} {s['f']:g}" + (f" {s['call']}" if s.get('sun') else '')


def stations(k):
    """The stations the pages tell of in schedule week k, in dial order: AM, FM and shortwave, each by frequency, and 840's two
    as the day has them, KOTW and then WEMP. Those on the dial by the start it goes by (ndlib.on_dial), and any whose first week is the next, with its date (since): a
    page built one week is read the next. Before (audit C9, 21 Dec 2026) the pages listed every station in the table,
    840's two weeks before their first."""
    return sorted((s for s in TABLE['stations'] if on_dial(s, k + 1)), key=lambda s: (BANDS.index(s['band']), s['f'], s.get('sun') == 'night'))


def since(s, k):
    """The day a station listed before its first week comes on the air ('January 11, 2027'), or None once it's on."""
    return None if on_dial(s, k) else datetime.date.fromisoformat(s['start']).strftime('%B %-d, %Y')


def weather_by(k):
    """Whether the stations' weather (catalog/weather.json) airs in schedule week k or the next: the pages tell of it from
    the week before its first, as they list a station."""
    p = ROOT / 'catalog' / 'weather.json'
    lib = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    return any(weather_week(lib, w)['d'] for w in (k, k + 1))


def alerts_on(k):
    """Whether a station listed in schedule week k gives emergency alerts by then or in the week after (tools/alerts.py,
    docs/alerts.md): the pages tell of them from the week before the first, as they list a station."""
    listed = {s['key'] for s in stations(k)}
    firsts = [alerts.first(key, a) for key, a, _ in alerts.every()[0] if key in listed]
    return any(t and week_index(t) <= k + 1 for t in firsts)


def speaks_dutch(k):
    """Whether 1562 is listed in schedule week k: its announcer is Kitten TTS's, where the other voices are Kokoro's."""
    return any(s['key'] == 'am1562' for s in stations(k))


def years(k):
    """{pd}: the latest year whose recordings are in the US public domain in week k (src/page/02-weeks.js pdYear);
    {last}: the Gramophone's latest record in its crate that week."""
    pd = int(week_date(k)[:4]) - 101
    g = head_catalog(week=k).get('gramophone') or {'e': []}
    last = max((int(e.split('|')[3]) for e in g['e']), default=pd)
    return pd, last


def policy(page):
    """The page's content policy: its style block and any script by hash, fonts, pictures and the app's details
    (tools/app.py) from the site, and the visit counter's script, if the page has one (ndlib.with_counter), which may send
    the visit where it does; nothing else."""
    sha = lambda tag: ["'sha256-%s'" % base64.b64encode(hashlib.sha256(x.encode('utf-8')).digest()).decode()  # noqa: E731
                       for x in re.findall(rf'<{tag}>(.*?)</{tag}>', page, re.S)]
    counts = BEACON in page
    scripts = sha('script') + ([BEACON] if counts else [])
    return "; ".join(["default-src 'none'", 'style-src ' + ' '.join(sha('style')), 'script-src ' + (' '.join(scripts) if scripts else "'none'"), *([f'connect-src {COUNTS}'] if counts else []),
                      "img-src 'self'", "font-src 'self'", "manifest-src 'self'", "base-uri " + ("'self'" if '<base ' in page else "'none'"), "form-action 'none'"])


def sections(body):
    """A page's text in its parts: each heading, if it has one, and what it heads. One with something of its own under it is
    in a header with that (Updates, Stations)."""
    parts = re.findall(r'(<header\b.*?</header>|<h2\b.*?</h2>)?\s*(.*?)\s*(?=<header\b|<h2\b|\Z)', body, re.S)
    return '\n'.join(f'<section>{head}\n<div>{text}</div></section>' for head, text in parts if head or text)


# In the app a page lies over the radio (src/page/02-pages.js), so one the app is opened on, by a link from elsewhere, gives
# way to the radio, which puts it there. Without that the app would have no radio in it: its links back open another window.
# The .html, which nobody sees, tells the radio that it's a page, not a place on its own.
IN_APP = "if(top===self&&matchMedia('(display-mode: standalone)').matches)location.replace('./#%s.html')"


def top(name):
    """The top of a page: the logo and the site's name, which lead to the radio, and the way to each of the pages. The radio's
    own window is named radio (src/page/13-controls.js): with one open, playing, the links back go to it (page), by a place on
    its page, so that it isn't loaded again and plays on; with none, they open it. In the app the way to its own page, which
    says how to install it, is left out."""
    links = ''.join(('<li class="app-out">' if f == 'app' else '<li>') + f'<a href="{f}"' + (' aria-current="page"' if f == name else '') + f'>{esc(typeset(t))}</a></li>' for f, t in NAV)
    return f'<header class="top"><a class="home" href="./#radio">Needle &amp; Dial</a><nav aria-label="Pages"><ul><li><a href="./#radio">Radio</a></li>{links}</ul></nav></header>'


# What a page's foot has, in the owner's words (31 Dec 2026): the ways back to the radio, to a tip for the Archive or for the
# site, and to the fine print, which is its two pages and what About has on taking a recording off the air; and after them
# Press, for the few who look for one (1 Jan 2027). The radio's page has those four in its own foot, after what it says there.
FOOT = [('./#radio', 'Back to the radio'), ('https://archive.org/donate', 'Donate to the Internet Archive'), ('https://ko-fi.com/needleanddial', 'Tip Needle &amp; Dial'),
        *FINE[:2], ('about#takedown', 'Takedown requests'), *FINE[2:]]


def foot(name=''):
    """The foot of a page (name, if it's one of those the foot links), and the ways to follow the site."""
    links = ''.join(f'<li><a href="{f}"' + (' aria-current="page"' if f == name else '') + f'>{t}</a></li>' for f, t in FOOT)
    return f'<footer><nav class="ways" aria-label="More of Needle &amp; Dial"><ul>{links}</ul></nav>\n{follow()}</footer>'


def page(name, title, desc, body, listed, live):
    """One page: its poster, with its title and what comes before its first heading, then its text. One that isn't among PAGES
    (404) is shown for an address at any depth, so its links start at the site's root. Its inks go by "lost": a name that's
    a number would come first in the page's station table (JSON.parse), wherever it stands in src/stations.json. On the live
    site (live, not a branch's preview) it counts its visits, as the radio's page does (ndlib.with_counter)."""
    lost = name not in dict(PAGES)
    key = 'lost' if lost else name
    posters = poster_css() + '\n' if ' data-key="' in body else ''  # the stations', where it shows them
    lede, text = [*re.split(r'\s*(?=<header\b|<h2\b)', body, maxsplit=1), ''][:2]
    robots = '' if listed else '<meta name="robots" content="noindex">\n'
    canonical = f'<link rel="canonical" href="{esc(SITE["url"] + name)}">\n'
    ground, _, _, ink = PRINT['pages'][key]
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{'<base href="/">' if lost else f'<script>{IN_APP % name}</script>{chr(10)}'}<title>{esc(typeset(dict(PAGES).get(name, title)))} · Needle &amp; Dial</title>
<meta name="description" content="{esc(typeset(desc))}">
<meta name="theme-color" content="{ground}" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="{ink}" media="(prefers-color-scheme: dark)">
{icon_links()}
{feed_link()}
<link rel="manifest" href="app.webmanifest">
{robots}{'' if lost else canonical}<link rel="preload" href="fonts/archivo-latin.woff2" as="font" type="font/woff2" crossorigin>
<style>{page_inks(key)}{posters}{CSS}</style>
</head>
<body>
{top(name)}
<main>
<div class="head"><h1>{esc(typeset(title))}</h1>
{typeset(lede)}<i class="art"></i></div>
<div class="text">
{sections(typeset(text))}
</div>
</main>
{foot(name)}
</body>
</html>
"""
    if not lost:  # which no radio opened, so its links stay in its own window
        out = out.replace('href="./#', 'target="radio" href="./#')
    if live:
        out = with_counter(out)
    charset = '<meta charset="utf-8">\n'
    return out.replace(charset, charset + f'<meta http-equiv="Content-Security-Policy" content="{policy(out)}">\n', 1)


# ---- About -----------------------------------------------------------------------------------------------------------
def serial(xs, last='and'):
    """'a, b, and c', as the owner writes a list; one that isn't on the air yet comes empty and is left out."""
    xs = [x for x in xs if x]
    return f"{', '.join(xs[:-1])}, {last} {xs[-1]}" if len(xs) > 2 else f' {last} '.join(xs)


def about(k, pd):
    """The owner's own words (31 Dec 2026), as schedule week k has the site: the news, the weather and the alerts are named
    from the week before the first of each, as a station is listed (stations, weather_by, alerts_on)."""
    news, wx, alarms = any(s.get('news') for s in stations(k)), weather_by(k), alerts_on(k)
    back = serial(['commercials', 'jingles', news and 'top-of-the-hour news', alarms and 'emergency alerts'])
    between = serial(['commercials', 'station IDs', 'jingles', wx and 'weather', news and 'news'])
    ours = serial(['Station IDs', 'announcements', 'jingles', news and 'newscasts', wx and 'weather', alarms and 'alerts'])
    voiced = serial(['Station announcements', 'sweepers', news and 'newscasts', wx and 'weather reports'])
    sources = ((' Newscasts are generated from historical reporting, while weather reports are written from NOAA records.' if news and wx else '')
               + (' Emergency alerts on some stations are generated with Kokoro or eSpeak NG using National Weather Service data. Real alert tones are never used.' if alarms else ''))
    models = serial(['Kokoro', speaks_dutch(k) and 'Kitten TTS'])
    dms = serial([f'<a href="{s["url"]}">{s["name"]}</a>' for s in SITE['social']], 'or')
    return f"""<p class="lede">Needle &amp; Dial is radio the way you remember it. <a href="./#dial">Its stations</a> broadcast classic dramas, 78s, pirate radio, and more 24/7 via the Internet Archive, and you tune them in on a radio that works like the ones everyone used to own.</p>
<h2>Why we made Needle &amp; Dial</h2>
<p>Radio is the most influential, pervasive medium that humanity has ever created, more powerful than TV, more powerful than even the Internet. Since its invention, radio has brought news and entertainment to the most remote corners of the globe, places where TV and broadband aren't available. The radio is where generations of Americans and people across the world got informed and entertained. It's where they turn for guidance in emergencies, even to this day. When the power goes out after a natural disaster, you can't rely on cell service, Wi-Fi, or your local TV station. You <i>can</i> rely on radio.</p>
<p>And we missed it. We think you did, too.</p>
<p>Needle &amp; Dial brings the classic radio experience into the modern era: a dial and a world of stations for you to discover. From the Westerns and detective stories your grandparents grew up with to offbeat shortwave pirate broadcasts to classical music to the AM radio your mom listened to when she picked you up from school, we have it all. We even brought back the {back}.</p>
<p>If you miss the experience of discovering something new on a college station, dialing into distant AM flamethrowers on a late-night road trip, or just relaxing to a ball game with your family, Needle &amp; Dial is for you.</p>
<h2>How it works</h2>
<p>Every station runs on a weekly schedule that your browser works out from the same starting moment, so if you and your neighbor have the same station on, you're at the same point in the same show. You can't rewind, skip ahead, or pick an episode. Between program segments, {between} fill the gaps.</p>
<p>The radio works like a real one: you turn it on, twist the dial, and switch between AM, FM, and shortwave. It also has programmable presets and a program guide for every station.</p>
<p><a href="app">We also have an app</a> for phones and computers, and we offer <a href="{FEED}">an RSS feed</a> for our Updates page.</p>
<p>Needle &amp; Dial is 100 percent free. There are no ads (aside from the vintage ones that we include for authenticity), nothing to sign up for, and nothing to buy, just like the Internet was in the before times.</p>
<h2>Where our programming comes from</h2>
<p>Our programs, commercials, public service announcements, and records stream from the Internet Archive; none of them are hosted on this site. When one of them plays, the radio links to its page on the Archive, below its title. You can see the <a href="stations">full list of credits</a>. {ours} are the only things served by us. See the “<a href="#ai-disclosure">AI disclosure</a>” section below.</p>
<p>We are not affiliated with or endorsed by the Internet Archive, but our site wouldn't be possible without the tireless work of its archivists and volunteers. If you like what you hear on our stations, <a href="https://archive.org/donate">please consider giving them a donation</a>.</p>
<p>Needle &amp; Dial is curated and managed by one person who does it out of their passion for radio. If you'd like to chip in for server, maintenance, and development costs, you can <a href="https://ko-fi.com/needleanddial">tip Needle &amp; Dial</a>. The site will always remain free to all, but we greatly appreciate your support.</p>
<h2>Contact us</h2>
<h3>When something's wrong</h3>
<p>Recordings are sometimes removed from the Archive. Needle &amp; Dial checks the catalog once a week and drops missing files from the schedule, but some slip through the cracks. If a recording is missing or not working properly, press "Report by email" to tell us, or email us directly at <a href="mailto:reports@needleanddial.com">reports@needleanddial.com</a>. You can also DM us on {dms}.</p>
<h3 id="takedown">Takedown requests</h3>
<p>If you hold the rights to a recording and want it taken off the air, email us at <a href="mailto:takedown@needleanddial.com">takedown@needleanddial.com</a>. Include the station, the title, and when it aired, and we'll take it off the schedule. Please note that recordings are hosted on the Internet Archive, not on our servers, with the exception of content listed under "AI disclosure." To remove your content from the Archive, <a href="https://help.archive.org/help/how-do-i-request-to-remove-something-from-archive-org/">contact them</a>.</p>
<h3>All other inquiries</h3>
<p>If you have questions, suggestions, bug reports, or anything else, email us at <a href="mailto:info@needleanddial.com">info@needleanddial.com</a> or hit us up on {dms}.</p>
<h2>Privacy and terms of use</h2>
<p>Needle &amp; Dial has no signups, no advertising, and no cookies. We count visits to the site, but we can't tell who you are. You can read our <a href="privacy">privacy policy</a> and <a href="terms-of-use">terms of use</a> in full.</p>
<h2 id="ai-disclosure">AI disclosure</h2>
<p>Needle &amp; Dial was built with Claude Code, Anthropic's AI coding tool. The code and design were created by Opus 5.5 and Opus 5.6. Fable 5.2 is used for code audits, while some Internet searches are conducted by Haiku 5.5. You can see <a href="https://github.com/Stargazer-Media/needle-and-dial/blob/main/credits/README.md">a full breakdown of what each model has contributed</a>.</p>
<p>{voiced} are read by AI voices made with {models} from original scripts written by Claude.{sources}</p>
<p>Most station IDs are read over public-domain recordings. Chimes, interval signals, Quindar tones on Mission Control 1200, and Morse code on 6925 are tones the radio plays itself.</p>
<h2>The code</h2>
<p>Needle &amp; Dial's code is open source and licensed under the <a href="https://mozilla.org/MPL/2.0/">Mozilla Public License 2.0</a>: anyone can read it, reuse it, or suggest a change on <a href="https://github.com/Stargazer-Media/needle-and-dial">GitHub</a>. The license doesn't cover the announcements, jingles, newscasts, weather reports, and alerts; the site's name and logo; or the recordings, which belong to their owners.</p>
<h2 id="content-warning">Content warning</h2>
<p>Our stations air unfiltered and unexpurgated recordings from the Internet Archive. Programming reflects the era in which it was created and may be crude or offensive. Listen at your own discretion.</p>
<p>There are two exceptions: we've left some recordings out of The Jukebox 1170 and The Gramophone 1340. You can read <a href="https://github.com/Stargazer-Media/needle-and-dial/blob/main/docs/screens.md">what's left out and why</a>.</p>"""


# ---- Press ------------------------------------------------------------------------------------------------------------
# What a writer can save (icons/press/), each with its name there, its caption, and what's in it, for who can't see it, but for
# what was on, which is another program each time they're taken. needle-and-dial-NAME is the file, and NAME.webp the small copy
# that the page shows. tools/app_pictures.js takes those of the radio, and tools/icons.js prints those of the logo.
PICTURES = [
    ('computer', 'Rocket 900, the science fiction station, on a computer',
     'Needle & Dial on a computer. KRCT in slanted letters with speed lines, 900 AM, Rocket, beside a drawing of a rocket on its launch pad, on orange. Under them are the dial with its red needle, a card that says what’s on, six presets that look like postage stamps, and the tuning knob.'),
    ('phone', 'Laugh Line 1240 on a phone',
     'Needle & Dial on a phone. WHAH in fat red letters, 1240 AM, Laugh Line, over a drawing of a fun house with a grinning face, on yellow. Under them are the dial, a card that says what’s on, the switches, the tuning knob, and six presets.'),
    ('night', 'Midnight 760 in dark mode',
     'Needle & Dial in its night colors. WGHO in pale dripping letters, 760 AM, Midnight, beside a drawing of a crooked haunted house, on a purple so dark that it’s nearly black.'),
    ('static', 'Between two stations, where there’s only static',
     'Needle & Dial at 1464 AM, where there’s no station. The poster for Story Hour 1500 has come apart into red, green, and black dots, and the card says that there’s nothing on this frequency.'),
    ('stations', 'Each station has a poster and a building of its own',
     'The AM stations’ posters in two rows, with what’s on under them: a ship that’s a radio, a diner under a fedora, a haunted house, a skyscraper, a rocket, a cowboy boot, a jukebox, a dish antenna, a fun house, a gramophone, a house with an open book for a roof, and a windmill.'),
    ('log', 'The Radio Log, the week’s listings for every station',
     'The Radio Log on blue: a button for each of the next seven days, and three columns of programs, each with its time and its station’s call letters.'),
]
LOGOS = [
    ('street', 'The name and the logo, with five of the stations',
     'Needle & Dial: Radio from the Internet Archive. The name in big dark letters on green, over a street of five small buildings, a diner under a fedora, a haunted house, a rocket, a jukebox, and a fun house, and beside it the logo, a red tower with a ring on top, standing through a long, low house.'),
    ('logo', 'The logo alone, for any background', 'The logo: a red tower with a ring on top, standing through a long, low house whose windows are the marks of a dial.'),
    ('square', 'A square, for an icon', 'The logo on green, with a radio’s waves going out from the ring.'),
    ('for-light', 'With the name, for a light background', 'The logo beside the name Needle & Dial in dark letters.'),
    ('for-dark', 'With the name, for a dark background', 'The logo beside the name Needle & Dial in cream letters.'),
]


def pixels(path):
    """A picture's width and height, as its own file has them: a PNG's, or a JPEG's."""
    b = (ROOT / path).read_bytes()
    if b.startswith(b'\x89PNG'):
        return struct.unpack('>II', b[16:24])
    at = 2
    while b[at + 1] not in (0xC0, 0xC2):  # past the parts that come before the one with its size
        at += 2 + int.from_bytes(b[at + 2:at + 4], 'big')
    return struct.unpack('>HH', b[at + 5:at + 9])[::-1]


def recordings(key):
    """What a station has to play, without the commercials in its breaks: each recording, by its upload and its file, and its
    seconds. Its catalog has one as a line, its file and its seconds first, under its upload; or, for the records, each of them
    an upload, as a line with that before the two."""
    c = catalog(key) or {}
    if key in ('gramophone', 'jukebox'):
        lines = [e.split('|', 1) for e in c['e'] + c.get('s', [])]
    else:
        lots = [x for part in 'wmspfh' for x in c.get(part, []) if isinstance(x, dict)]
        lines = [(x.get('i', c.get('i')), e) for x in lots for e in x.get('e', []) + x.get('t', [])]
        lines += [(c['fi'], e) for e in c['f']] if 'fi' in c else []  # a concert's tracks; or Nocturne's between works, which are one upload's
        lines += [(p['i'], p['e']) for week in c.get('weeks', {}).values() for slot in week for p in slot['p']]
    return {(item, line.split('|')[0]): float(line.split('|')[1]) for item, line in lines}


def library(k):
    """How many recordings the stations listed in schedule week k have between them, how many hours they'd last end to end, and
    the year of the oldest, which is one of the Gramophone's."""
    every = {}
    for s in stations(k):
        every |= recordings(s['key'])
    return len(every), sum(every.values()) / 3600, min(int(e.split('|')[3]) for e in catalog('gramophone')['e'])


def to_save(file, show, alt, caption, name=''):
    """A picture, as the page shows it (show), over its caption, which is the link that saves the file: a press on any of it
    does (.save a::after). Under that, what the file is and how large, or nothing where the words before it say that and the
    file is saved by another name than its own (name)."""
    w, h = pixels(file)
    what = '' if name else f'<span>{file.rsplit(".", 1)[1].upper()}, {w} × {h}</span>'
    return (f'<figure class="save"><img src="{show}" width="{w}" height="{h}" loading="lazy" alt="{esc(alt)}">'
            f'<figcaption><a href="{file}" download{f'="{name}"' if name else ""}>{esc(caption)}</a>{what}</figcaption></figure>')


def press(k):
    """For writers who find the site by themselves (the owner, 29 Dec 2026), in schedule week k's terms, as About is. What it
    counts it counts itself, a thousand at a time. A new station, or a feature a writer would tell of, is put in by hand, its
    line and the pictures it's in (the owner, 2 Jan 2027; docs/adding-a-station.md, "Say it's new"). What's only so once 840,
    1562 and 87.9's pirates from around the country are on the air is left out until the week before."""
    there = stations(k)
    on, by, (many, hours, first) = {s['key'] for s in there}, collections.Counter(s['band'] for s in there), library(k)
    news, wx = any(s.get('news') for s in there), weather_by(k)
    pirates = {run['sh'] for monday, week in catalog('fm879')['weeks'].items() if monday <= week_date(k + 1) for run in week}  # heard on 87.9 by then
    between = serial(['commercials', 'station IDs', 'jingles', wx and 'weather', news and 'news'])
    voiced = serial(['station announcements', news and 'newscasts', wx and 'weather reports'])
    facts = [
        ('Name', 'Needle &amp; Dial, with an ampersand. A station goes by its name and its number, with no comma: Whodunit 640.'),
        ('Address', 'needleanddial.com. Add a station\'s number to go straight to it: needleanddial.com/640.'),
        ('Dates', 'Public beta: January&nbsp;11, 2027. Official launch: February&nbsp;1, 2027.'),
        ('Stations', f'{len(there)} in all, with {by["AM"]} on AM, {by["FM"]} on FM, and {by["SW"]} on shortwave. Their call letters are fictional.'),
        ('Recordings', f'More than {many // 1000},000, the oldest from {first}. Played end to end, they\'d last more than {NUMBER[int(hours // 8766)].lower()} years.'),
        ('Source', 'The Internet Archive, which isn\'t affiliated with Needle &amp; Dial.'),
        ('Price', 'Free, with nothing to sign up for. The only ads are vintage.'),
        ('Works on', 'Phones, tablets, and computers, in a browser or <a href="app">as an app</a>.'),
        ('Made by', 'One person, who curates and manages it out of a passion for radio.'),
        ('AI', f'Needle &amp; Dial was built with Claude Code, Anthropic\'s AI coding tool, which also made the artwork, in Blender and not with an image generator. The {voiced} are read by AI voices. The programs, records, and commercials are real recordings. There\'s more in our <a href="about#ai-disclosure">AI disclosure</a>.'),
        ('Code', 'Open source, under the Mozilla Public License 2.0, <a href="https://github.com/Stargazer-Media/needle-and-dial">on GitHub</a>.'),
    ]
    odd = [
        {'kotw', 'wemp'} <= on and 'Two stations share 840 AM, and the sun decides which one you hear. KOTW in Ottumwa, Iowa, signs off at sunset, and WEMP in New York comes in.',
        news and wx and 'The newscasts on 840 cover the same date in 1999. Story Hour 1500 gives New York\'s weather from 1915, when P.&nbsp;G.&nbsp;Wodehouse was writing there.',
        f'Mission Control 1200 plays NASA\'s tapes of {NUMBER[len(catalog("mission")["m"])].lower()} Apollo missions, all six Moon landings among them.',
        any('speech-at-gettysburg' in e for e in catalog('gramophone')['e']) and 'One of the oldest records on The Gramophone 1340 is the Gettysburg Address, read aloud in 1898.',
        'The Jukebox 1170 plays the records of 1900 to 1925, a year a week.',
        'am1562' in on and '1562 AM is in Dutch, and its announcer speaks nothing else.',
        {'wkov', 'tree'} <= pirates and '87.9 FM has tapes of a Yonkers teenager\'s pirate station from 1970, and of one that broadcast from fifty feet up a redwood in Berkeley in 1998.',
        'Between two stations, the poster on the screen comes apart into static.',
        'Programs start on time, whether or not you\'re there, so the Radio Log can put one on your own calendar.',
        'No server runs the schedule. Your browser works out from the clock what\'s on and how far in it is.',
    ]
    ours = lambda name, caption, alt, kind: to_save(f'icons/press/needle-and-dial-{name}.{kind}', f'icons/press/{name}.webp', alt, caption)  # noqa: E731
    each = [to_save(f'icons/links/{f}.jpg', f'icons/links/{f}.jpg', f'{" and ".join(s["call"] for s in at)}, {flabel(at[0])}: its poster, lettered for a link to it.', ' and '.join(heading(s) for s in at), f'needle-and-dial-{f}.jpg')
            for f, at in addresses(k).items()]
    return f"""<p class="lede">If you're writing about Needle &amp; Dial, this page is for you: what it is, a few facts, and pictures and a logo to go with your words. Use whatever you like. If something's missing, email us at <a href="mailto:info@needleanddial.com">info@needleanddial.com</a>.</p>
<h2>What it is</h2>
<h3>In a line</h3>
<p class="short">Needle &amp; Dial is radio the way you remember it: a free website with a dial you turn yourself and stations that are always on.</p>
<h3>In a few sentences</h3>
<p>Needle &amp; Dial is a website that works like the radios everyone used to own. Its stations broadcast classic shows, old records, whole concerts, and more from the Internet Archive 24/7. You turn a dial to find them, with static in between, and you get whatever's on, already in progress. It's free, with no ads (aside from the vintage ones) and nothing to sign up for.</p>
<h3>At length</h3>
<p>Needle &amp; Dial brings the classic radio experience into the modern era: a dial and a world of stations to discover, from the Westerns and detective stories your grandparents grew up with to pirate radio, classical music, and the Apollo missions. The radio works like a real one. You turn it on, twist the dial, and switch between AM, FM, and shortwave.</p>
<p>Every station runs on a weekly schedule, and it doesn't wait for you. Tune in at 8:10, and you've missed the first ten minutes. You can't rewind, skip ahead, or pick an episode. Between programs, {between} fill the gaps.</p>
<p>The programs, records, and commercials stream from the Internet Archive. Needle &amp; Dial is curated and managed by one person who does it out of their passion for radio.</p>
<h2>Facts</h2>
<dl class="facts">{''.join(f'<div><dt>{t}</dt><dd>{d}</dd></div>' for t, d in facts)}</dl>
<h2>Worth a mention</h2>
<ul class="plain odd">{''.join(f'<li>{x}</li>' for x in odd if x)}</ul>
<h2>Pictures</h2>
<p>Press a picture to save it. You can use these in anything about Needle &amp; Dial without asking. If you need a credit, use “Needle &amp; Dial.”</p>
<div class="shots">{''.join(ours(*x, 'jpg') for x in PICTURES)}
<details><summary>A picture of each station</summary><p>Each is a JPG, 1200 × 630.</p><div class="each">{''.join(each)}</div></details></div>
<h2>Logo</h2>
<p>The logo is a needle and a dial, drawn as a building. The needle is a red tower, and it stands through the dial, a long, low house whose windows are its marks. You can use it the same way as the pictures, but please don't redraw it, recolor it, or crop it.</p>
<div class="logos">{''.join(ours(*x, 'jpg' if x[0] == 'street' else 'png') for x in LOGOS)}</div>"""


# ---- The app ----------------------------------------------------------------------------------------------------------
# Only browsers built on Chromium offer to install the site (Chrome, Edge, Brave, Samsung's), and only where the app isn't
# there already. The offer is kept for the button, which shows once there's one to press for; each is good for one press, and
# turned down, the browser may have made another by then. Where the browser takes the tab into the app's own window, that
# window would have no radio in it, as with a page the app is opened on (IN_APP): it goes to the radio.
INSTALL = """(() => { const get = document.getElementById('get'), app = matchMedia('(display-mode: standalone)'); let offer = null;
  const offered = (e) => { offer = e; get.hidden = !e; };
  addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); offered(e); });
  get.addEventListener('click', async () => { const e = offer; if (!e) return; offer = null; try { await e.prompt(); await e.userChoice; } catch (err) { console.warn(err); } if (!offer) offered(null); });
  addEventListener('appinstalled', () => { offered(null); document.querySelector('.text').hidden = true; document.getElementById('say').textContent = 'Needle & Dial is installed, with your other apps. You can close this tab.'; });
  app.addEventListener('change', () => { if (app.matches && top === self) location.replace('./'); }); })();"""


def the_app():
    return f"""<p class="lede">Needle &amp; Dial can be an app on your home screen, dock, or taskbar: the same radio, in a window of its own, without the browser's bars. It installs straight from this site, no app store needed.</p>
<button type="button" class="getapp" id="get" hidden>Install the app</button><p id="say" role="status"></p>
<h2>Android</h2>
<p>Open your browser's menu and press Install app or Add to home screen.</p>
<h2>iPhone and iPad</h2>
<p>In Safari, press Share, then Add to Home Screen. You may have to scroll down or press View More to see it. Where there's no Share button, it's in the menu beside the address.</p>
<h2>Windows, or any computer with Chrome or Edge</h2>
<p>Press the install button at the right end of the address bar, or look for Install in the browser's menu.</p>
<h2>Mac with Safari</h2>
<p>In the File menu, choose Add to Dock.</p>
<h2>Your presets</h2>
<p>On an iPhone or iPad, and in Safari on a Mac, the app starts with the presets the radio came with, not the ones you've saved in the browser.</p><script>{INSTALL}</script>"""


# ---- The fine print ---------------------------------------------------------------------------------------------------
# Each has the day its words last changed, by hand: both say that they get a new one when they do.
def privacy():
    return """<p class="lede">Needle &amp; Dial has nothing to sign up for or sign in to. It has no advertising and no cookies. We count visits to the site, but we can't tell who you are.</p><p class="asof">As of January 2, 2027.</p>
<h2>Counting visits</h2>
<p>We count visits with <a href="https://www.cloudflare.com/web-analytics/">Cloudflare Web Analytics</a>, which sets no cookies and keeps nothing on your device. When you open a page, Cloudflare notes which page it was, the site that led you there, your country, your browser, operating system, and type of device, and how fast the page loaded. We see only totals: how many visits there were and where they came from, but not who made them or what they listened to.</p>
<h2>Counting listeners</h2>
<p>While the radio is on, it tells a small program of ours which station it's tuned to, so that the card can say how many are listening there. The program runs at Cloudflare. When you change the station or turn the radio off, it forgets what you were listening to.</p>
<p>The program does keep totals for each station, hour by hour: how long people listened, how many times they tuned in, and the most who were listening at once. We use these totals to see which stations people listen to and when. They don't say who you are, and they aren't deleted.</p>
<h2>Error reports</h2>
<p>When something fails, the radio tells the same program what it was, which version of the site you have, and your browser and operating system. If it's a recording that won't load, that includes its name and the station it was on. The program adds one to a count for the day, and deletes the count after 30 days. We use these counts only to fix what's broken. They don't say who you are, and they're public, like the site's code.</p>
<p>If your browser blocks any of this, the radio works just the same.</p>
<h2>What stays on your device</h2>
<p>Your browser keeps a few settings in its local storage, such as the station you were tuned to, the volume, and your presets, so that the radio comes back as you left it. It also notes when you first came here and which announcements you've closed (so that you see only new ones), as well as how long your recent tune-ins took to load (so that the radio lands on the schedule).</p>
<p>If you turn on the event log, your browser keeps that, too. If you install the app, the app keeps a copy of the site's pages, pictures, and schedule, so that it can open without a connection.</p>
<p>None of this leaves your device unless you share it yourself, by sending us the event log or by sharing your presets as a link, which carries only their frequencies. To remove all of it, clear the site's data in your browser and delete the app, if you have it.</p>
<h2>Who sees your IP address</h2>
<p>As with any website, the services that host this one see your IP address. GitHub serves the site and logs visitors' IP addresses for security, whether or not they have a GitHub account (<a href="https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages">GitHub Pages</a>, <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">GitHub's privacy statement</a>). The Internet Archive serves the recordings you hear. If you're signed in to the Archive in the same browser, it may tie them to your account (<a href="https://archive.org/about/terms.php">the Archive's terms and privacy policy</a>). Cloudflare sees your IP address when it counts your visit, and says it discards it without storing it (<a href="https://developers.cloudflare.com/web-analytics/faq/">Cloudflare's questions and answers</a>). It also sees it while the radio is on, since that's where listeners are counted, and when an error is reported (<a href="https://www.cloudflare.com/privacypolicy/">Cloudflare's privacy policy</a>). Our program there never looks at it.</p>
<h2>Reports</h2>
<p>"Report by email" on the radio writes an email to reports@needleanddial.com in your mail app, with details of what was playing filled in. Nothing is sent until you send it, and it's treated like any mail to the site's addresses, below.</p>
<h2>Email</h2>
<p>Mail to the site's addresses, such as <a href="mailto:info@needleanddial.com">info@needleanddial.com</a>, is forwarded to the person who runs the site. They see your address and what you write, use them only to answer you and to act on what you report, and don't share them.</p>
<h2>Changes</h2>
<p>If the site starts doing anything new with data, this policy changes first, with a new date.</p>"""


def terms():
    return """<p class="lede">Needle &amp; Dial is a free, non-commercial radio site. It plays recordings from the Internet Archive on a weekly schedule, charges nothing, and carries no advertising.</p><p class="asof">As of January 1, 2027.</p>
<h2>The recordings belong to their owners</h2>
<p>Needle &amp; Dial doesn't host them: each one streams from its page on the Internet Archive, and the radio's card links to that page. Where the Archive lists a license, the card names it, with the credit the license asks for. Listening here gives you no rights in a recording. To use one any other way, follow its license or ask whoever holds the rights.</p>
<h2>What you'll hear</h2>
<p>The recordings are of their time, and some carry its attitudes. The commercials among them are old ones, and nobody pays for them to play. The pirate stations play pirate radio as it went out: some of it is crude or offensive, and Needle &amp; Dial endorses none of it. The newscasts and the weather are of a date gone by, which the card gives. An emergency alert is a test, or a notice or a warning from years ago, and says so. There's never one here for today: for that, go by your local stations and your phone. The newscasts, weather, alerts, and station announcements are all read by AI-generated voices.</p>
<h2>As is</h2>
<p>The site comes as it is, with no promise that it will be up, that a recording will play, or that the schedule will stay the same. A recording can drop off the air when the Archive removes it or when we take it down.</p>
<h2>Rights holders</h2>
<p>If a recording here is yours and you want it off the air, see <a href="about#takedown">Takedown requests</a>.</p>
<h2>Privacy</h2>
<p>We count visits to the site, how many are listening to each station, and the errors the radio runs into, all without cookies. The <a href="privacy">privacy policy</a> says what's counted, what stays on your device, and who sees your IP address.</p>
<h2>Questions</h2>
<p>Write to <a href="mailto:info@needleanddial.com">info@needleanddial.com</a>.</p>
<h2>Changes</h2>
<p>These terms can change. The date above says when they last did.</p>"""


# ---- Updates ---------------------------------------------------------------------------------------------------------
# A post waits for 12:01 AM on its day, by New York's clock (the owner, 29 Dec 2026), and its pop-up with it: a new station has been
# on the air for a minute by then. A day's go live together (the day after: "if there are multiple posts scheduled for a day,
# publish them all at 12:01 am Eastern"). The page has each from the build before, out of sight, and SHOW shows it in its time,
# however long ago the site was last built. One that's under Coming up until then goes from there.
LIVE = 60  # seconds into its day
SHOW = """(() => { const now = Date.now() / 1000, soon = document.getElementById('soon');
  for (const post of document.querySelectorAll('article')) { const due = post.dataset.live <= now; if (post.closest('#past')) post.hidden = !due; else if (due) post.remove(); }
  if (soon && !soon.querySelector('article')) soon.closest('section').hidden = true; })();"""


POP_DAYS = 1  # how long an update's pop-up goes on showing, from its day: a day at most (the owner, 28 Dec 2026)


def read_updates():
    return json.loads((ROOT / 'src' / 'updates.json').read_text(encoding='utf-8'))['entries']


def popups():
    """The updates that show themselves in a box over the radio, once each (popup, in src/updates.json; the page's
    part of it is src/page/19-popup.js), newest first, those past showing left out. Two of a day share the box, in the
    file's order, as their posts are on Updates. Each has its name (id), which a browser keeps once its box has been
    closed; when it shows from and until, in seconds since 1970, from 12:01 AM Eastern on its day (LIVE); its title, the
    update's unless it has its own, and its words; its stations; and its link, words and a place on the page, if it has
    one."""
    out = []
    for e in read_updates():
        if isinstance(e.get('popup'), dict):  # one of its own; a name there is another update's, which speaks for this one too
            p, day = e['popup'], datetime.date.fromisoformat(e['date'])
            into = datetime.timedelta(days=day.weekday())  # its week's Monday to it: the clocks change after a Sunday's midnight
            at = int((week_start(date_week((day - into).isoformat())) + into).timestamp()) + LIVE
            out.append({'id': p['id'], 'at': at, 'until': at + POP_DAYS * 86400, 'title': typeset(p.get('title') or e['title']), 'text': typeset(p['text']),
                        'stations': p.get('stations', []), **({'link': p['link']} if 'link' in p else {})})
    return sorted((p for p in out if p['until'] > now().timestamp()), key=lambda p: -p['at'])


def address(to):
    """A link's address as an update has it: a number is a station's on the dial, and opens the radio there (LINK, in
    src/page/03-dial-memory.js), and a network's name is the site's account on it (social, in src/site.json)."""
    return f'./#{to}' if re.fullmatch(r'\d{2,5}(\.\d)?', to) else next((a['url'] for a in SITE['social'] if a['name'] == to), to)


def marked(text):
    """A line of an update as src/updates.json has it, in HTML: *a show's title* is in italics, and [words](address) is a
    link."""
    html = re.sub(r'\*([^*]+)\*', r'<i>\1</i>', esc(typeset(text)))
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{address(m[2])}">{m[1]}</a>', html)


def unmarked(text):
    """The same line as plain text, for where there's no HTML."""
    return re.sub(r'\*([^*]+)\*', r'\1', text)


def prose(text):
    """A post's paragraphs (its text, or a list of them)."""
    return [marked(x) for x in ([text] if isinstance(text, str) else text)]


def picture(post):
    """A post's picture, if it has one: icons/posts/, by day and by night (tools/icons.js prints them), and what's in it, for
    who can't see it (alt). One that looks as if it can be pressed, as RSS's logo does, goes somewhere (to)."""
    if 'picture' not in post:
        return ''
    name, alt, to = post['picture']['name'], esc(typeset(post['picture']['alt'])), post['picture'].get('to')
    html = (f'<picture><source media="(prefers-color-scheme:dark)" srcset="icons/posts/{name}-night.webp">'
            f'<img src="icons/posts/{name}.webp" width="{PICTURE[0]}" height="{PICTURE[1]}" loading="lazy" alt="{alt}"></picture>')
    return f'<a class="pic" href="{address(to)}">{html}</a>' if to else html


PICTURE = 1200, 600  # px


def tickets(post):
    """The way to each new station that a post announces (stations), at its end (the owner, 29 Dec 2026): for each number on the dial
    that, the link's words where there's no ticket (the feed's), and the stations there, 840's two at one."""
    on = {}
    for s in (next(s for s in TABLE['stations'] if s['key'] == key) for key in post.get('stations', [])):
        on.setdefault(f"{s['f']:g}", []).append(s)
    who = lambda s: name_of(s) if s.get('free') else f"{s['call']}, {name_of(s)}"  # noqa: E731
    return [(f, f'Tune in to {flabel(there[0])}: {" and ".join(map(who, there))}', there) for f, there in on.items()]


def ticket_office(post):
    """Those tickets on the page. Its call letters are a picture of them over their text, as on a poster, and a pirate's that's
    named for its frequency has only AM or FM under that."""
    stub = lambda s: f'<span class="stub" data-key="{s["key"]}"><b>{esc(s["call"])}</b> <span>{esc(flabel(s).removeprefix(s["call"] + " "))}</span> <span>{esc(typeset(name_of(s)))}</span></span> '  # noqa: E731
    out = ''.join(f'<a class="tune" href="./#{f}"><span class="tk">{"".join(map(stub, there))}<span class="go" data-key="{there[-1]["key"]}">Tune in</span></span></a>' for f, _, there in tickets(post))
    return f'<div class="tunes">{out}</div>' if out else ''


def article(post, more='', way=ticket_office):
    """A post as Updates has it, and what a browser shows of the feed (tools/feed.py): its day, its title, its picture, its words
    and the way to its station (way)."""
    day = datetime.date.fromisoformat(post['date']).strftime('%B %-d, %Y')
    return (f'<article{more}><p class="when"><time datetime="{post["date"]}">{day}</time></p>'
            f'<h3>{marked(post["title"])}</h3>{picture(post)}{"".join(f"<p>{x}</p>" for x in prose(post["text"]))}{way(post)}</article>')


def live_at(day, nth=0):
    """When a day's posts go live, in UTC: at 12:01 AM in New York (LIVE), but each a second after the one under it (nth, from the
    bottom), as an RSS reader puts them in order by their times."""
    clock = datetime.datetime.combine(datetime.date.fromisoformat(day), datetime.time()) + datetime.timedelta(seconds=LIVE + nth)
    return clock.replace(tzinfo=ZoneInfo('America/New_York')).astimezone(datetime.timezone.utc)


def posts(entries):
    """src/updates.json's posts, the entries with a text, newest first, and a day's in the file's order. Each has when it goes
    live (live), and its place on Updates (at), the address that the feed gives it too (tools/feed.py): its day, and with
    others of that day under it, a number. So a post keeps its place when another goes in above it, or its words change, and
    a reader that has shown it doesn't take it for a new one."""
    out, had = [], collections.Counter()
    for e in reversed([e for e in entries if 'text' in e]):
        day, nth = e['date'], had[e['date']]
        out.append(dict(e, live=live_at(day, nth), at=day + (f'-{nth + 1}' if nth else '')))
        had[day] += 1
    return sorted(out, key=lambda e: e['live'], reverse=True)


def updates(t, entries):
    """The posts. One that goes live after t is out of sight until then, but for one that says "soon": true, which is under
    Coming up in the meantime, the soonest first, without a ticket, as its station can't be had yet. SHOW keeps it so
    after the build. A pop-up's More in Updates goes to past, so on its day it opens on that day's news. Under the first
    heading in sight is the way to the feed (the owner, 29 Dec 2026), which each has, as the first goes once nothing is coming
    up."""
    news = posts(entries)
    ahead = sorted((e for e in news if e['live'] > t and e.get('soon')), key=lambda e: e['date'])
    live = lambda e: f' data-live="{e["live"].timestamp():.0f}"'  # noqa: E731
    head = lambda title: f'<header><h2>{title}</h2><p class="rss"><a href="{FEED}">{logo("RSS")}Follow by RSS</a></p></header>'  # noqa: E731
    return ('<p class="lede">What\'s new on the dial.</p>'
            + (head('Coming up') + '<div id="soon">' + ''.join(article(e, live(e), way=lambda e: '') for e in ahead) + '</div>' if ahead else '')
            + head('So far') + '<div id="past">' + ''.join(article(e, live(e) + f' id="{e["at"]}"' + (' hidden' if e['live'] > t else '')) for e in news) + f'</div><script>{SHOW}</script>')


# ---- Stations --------------------------------------------------------------------------------------------------------
def catalog(key):
    p = ROOT / 'catalog' / f'{key}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def few(xs, others, n=2):
    """'A', 'A and B', 'A, B and C', or 'A, B and 3 others'."""
    if len(xs) <= n + 1:
        return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
    return f"{', '.join(xs[:n])} and {len(xs) - n} {others}"


def short(xs, n=2):
    """'A, B and 3 more', or 'A; B; and 3 more' where one has a comma of its own, as a date does."""
    xs = list(dict.fromkeys(x for x in xs if x))
    to = ';' if len(xs) > 1 and any(',' in x for x in xs[:n]) else ''
    return f'{to or ","} '.join(xs[:n]) + (f'{to} and {len(xs) - n} more' if len(xs) > n else '')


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
    """A recording's date in words, the month first (the owner, 31 December 2026), or its month where the day isn't known
    ("1998-04-00", "1998-04")."""
    try:
        if d and re.fullmatch(r'\d{4}-(?!00)\d\d(-00)?', d):
            return datetime.date.fromisoformat(d[:7] + '-01').strftime('%B %Y')
        return datetime.date.fromisoformat(d).strftime('%B %-d, %Y')
    except (TypeError, ValueError):
        return d


def days_of(ds):
    """A show's days in an upload: the first, and the other or how many more."""
    ds = list(dict.fromkeys(taped(d) for d in sorted(ds) if d))
    if len(ds) < 3:
        return (', and ' if ds and ',' in ds[0] else ' and ').join(ds)
    return f'{ds[0]}, and {len(ds) - 1} more'


def of_whom(show, station):
    """What follows a talk station's show's name: whose it is, or where it's from. Of a shop whose tapes play (107.9), its name
    says enough, and a day of radio among them was somewhere."""
    if station.get('tapes'):
        return ', ' + show['a'] if 'a' in show and 'w' not in show else ''
    return ', ' + show['a'] if station.get('free') else ', ' + show['of'] if 'a' not in show else '' if show['a'].split()[-1] in show['n'] else ' with ' + show['a']


def whole(title):
    """A tape's title without which part of it a recording is: "The May tape, part 2"."""
    return re.sub(r', (?:part|track|side|hour) \d.*', '', title)


def uploads(key, c):
    """{item: [what of it the station plays]} for a station's library, in the order it lists them. One entry may
    instead be the line's whole label, as (link text, what follows it)."""
    out = {}
    add = lambda i, what: out.setdefault(i, []).append(what)  # noqa: E731
    if key in ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh'):
        for s in c['s']:  # a set by its series; an upload of one broadcast, as a radio index's are, by that broadcast too
            n = s.get('n') or s['i']
            add(s['i'], f"{n}: {s['e'][0].split('|')[2]}" if len(s['e']) == 1 else n)
    elif key == 'storytime':
        for s in c['s'] + c.get('p', []):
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
        for x in c['p'] + c['f']:
            for e in x['e']:
                add(x['i'], e.split('|')[2])
    elif 'weeks' in c:  # a talk station's (ndlib.talk_week): each show, by its name and its host or where it's from, and the days of it that air
        days, st = {}, next((s for s in TABLE['stations'] if s['key'] == key), {})  # a pirate's shows (87.9, 558) are other pirates', each with where it was
        for slot in (x for _, w in sorted(c['weeks'].items()) for x in w):
            show = c['sh'][slot['sh']]
            for p in slot['p']:
                name = show['n'] + of_whom(show, st) + (f": {whole(p['e'].split('|')[2])}" if st.get('tapes') else '')  # a shop's, by the tape's name too
                days.setdefault((p['i'], name), set()).add(p.get('dt') or slot.get('dt') or '')  # a recording may have a date of its own
        for (i, show), ds in days.items():
            on = days_of(ds)
            add(i, show + ((f' ({on})' if st.get('tapes') else ': ' + on) if on else ''))
        for x in c.get('so', []) + c.get('sf', []):  # a daytimer's sign-on and sign-off
            for e in x['e']:
                add(x['i'], e.split('|')[2])
        for i, whose in spots(c.get('fl', []), 'short piece' if st.get('free') else 'announcement' if st.get('tapes') else 'commercial'):  # and what its breaks play
            add(i, whose)
    elif key == 'ads':  # the old-time radio stations' commercials
        for i, whose in spots([{'i': c['i'], 'k': 'ad', 'e': c['e']}] + c.get('fl', [])):
            add(i, whose)
    return out


def spots(runs, ad='commercial'):
    """A line for each upload of the commercials and announcements for a station's breaks: whose they are, and of which
    years where that's known."""
    by = {}
    for g in runs:
        by.setdefault((g['i'], g['k']), []).extend(e.split('|') for e in g['e'])
    out = []
    for (i, k), es in by.items():
        what = {'ad': ad, 'psa': 'public service announcement'}[k]
        ys = sorted({p[3] for p in es if len(p) > 3 and p[3]})
        when = f", {' to '.join(dict.fromkeys(taped(y) for y in (ys[0], ys[-1])))}" if ys else ''
        whose = [p[2].split(': ')[0] for p in es if len(p) > 2]
        out.append((i, (f'{what.capitalize()}s' if len(es) > 1 else f"A{'n' if what[0] == 'a' else ''} {what}") + when + (f': {short(whose, 3)}' if whose else '')))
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
    return f'<li><a href="{ARCHIVE}{esc(i)}">{esc(label)}</a>' + (f', by {esc(by)}' if by else '') + licensed(i, rights, by, label) + '</li>'


def licensed(i, rights, *said):
    """The end of an upload's line, if it carries a Creative Commons license: its creator, unless the line has said so, and the
    license, linked to its deed."""
    r = rights['items'].get(i)
    if not r:
        return ''
    (name, deed), who = rights['licences'][r[0]], r[1] if len(r) > 1 else ''
    return (f' · {esc(who)}' if who and not any(same(who, x) for x in said) else '') + f' · <a href="{esc(deed)}">{esc(name)}</a>'


# ---- The holidays -----------------------------------------------------------------------------------------------------
# What the stations add for the holidays, in one part of Stations: a menu a holiday, in the year's order, and in each menu a list a
# station, in dial order, so that it says which recording airs where (the owner, 31 December 2026: "merge the Christmas, New
# Year's, Easter, and other holiday programming into a single heading", "noting which recording airs on each station"). The
# same goes for every holiday to come ("future holiday programming lists are organized in the same fashion as the existing
# ones"): docs/schedule.md has the rule, and tools/test_site_pages.py holds the page to it.
def easter(y):
    """Easter Sunday of a year, by the Gregorian rule, as research/easter/find.py has it."""
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    n = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    month, day = divmod(h + n - 7 * ((a + 11 * h + 22 * n) // 451) + 114, 31)
    return datetime.date(y, month, day + 1)


def each(*days):
    return lambda y: {datetime.date(y, m, d) for m, d in days}


# The holidays with programs of their own, in the year's order; the sentence over the menus names them all. One whose programs
# have been chosen gets its menu and its lists by naming their catalog here (a season, as Easter's: ndlib.SEASONS).
# Each: its place on the page; its name; its programs' catalog, or None until they're chosen, and their kind there, where one
# catalog has two holidays'; its days, in any year; and the words that a talk station's show about it has in its name.
HOLIDAYS = [
    ('new-years', "New Year's Day", 'holiday', 'ny', each((12, 31), (1, 1)), r"New Year"),
    ('easter', 'Easter', 'easter', None, lambda y: {easter(y) + datetime.timedelta(n) for n in range(-3, 2)}, r'Easter(?!n)|Good Friday|Crucifixion|Resurrection|Shroud of Turin|Jesus'),  # Holy Thursday to Easter Monday
    ('independence-day', 'Independence Day', None, None, each((7, 4)), r'Independence Day|(Fourth of|4th of) July|July 4'),
    ('halloween', 'Halloween', None, None, each((10, 31)), r"Hallow"),
    ('thanksgiving', 'Thanksgiving', None, None, lambda y: {datetime.date(y, 11, 28 - datetime.date(y, 11, 3).weekday())}, r'Thanksgiving'),  # the fourth Thursday of November
    ('christmas', 'Christmas', 'holiday', 'xm', each((12, 24), (12, 25)), r'Christmas|Xmas'),
]
OTR = ('whodunit', 'midnight', 'rocket', 'saddle', 'laugh')
MONTH = {m[:3]: m for m in ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')}


def heard(x):
    """When a pirate's show was heard, from its line on the radio's card, the frequency and the hour left out: "6925 kHz USB ·
    31 Dec 2024, 00:42 UTC" is December 31, 2024."""
    x = ', '.join(' '.join(p.split()) for p in re.sub(r', \d\d:\d\d UTC', '', x).split(' · ') if 'kHz' not in p).replace('Heard ', 'heard in ')
    x = re.sub(r'\b(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})\b', lambda m: f'{MONTH[m[2]]} {m[1]}, {m[3]}', x)
    return re.sub(r'\b([A-Z][a-z]{2}) (\d{4})\b', lambda m: f'{MONTH.get(m[1], m[1])} {m[2]}', x)


def heard_on(x):
    """The same as a year, a month and a day, to sort by: 9999 where it has no year."""
    day = re.search(r'\b(\d{1,2}) ([A-Z][a-z]{2}) \d{4}\b', x)
    return (re.findall(r'\b(?:19|20)\d\d\b', x) or ['9999'])[-1], [*MONTH].index(day[2]) if day and day[2] in MONTH else 0, int(day[1]) if day else 0


def told(name, recs):
    """What a line says after its name: its recordings, each with its year or its writer, which comes once and first where all
    of several have the same, and not at all where the name has it. A lone recording with the name's own title isn't told twice."""
    recs = list(dict.fromkeys(recs))
    of = {w for _, w in recs}
    if len(recs) == 1 and recs[0][0] in ('', name):
        return f', {recs[0][1]}' if not recs[0][0] else f' ({recs[0][1]})' if recs[0][1] else ''
    if len(of) == 1 and (len(recs) > 1 or next(iter(of)) in name):
        w = of.pop()
        return ('' if not w or w in name else f' ({w})') + ': ' + '; '.join(t for t, _ in recs)
    return ': ' + '; '.join(f'{t} ({w})' if w and t else t or w for t, w in recs)


def book(titles):
    """The book that several titles are chapters or parts of ("The Story of a Candy Rabbit, chapter 2: The Rabbit's New Home"),
    and each without it; or None and the titles."""
    cut = [re.fullmatch(r'(.+?), ((?:chapter|part) \d.*)', t) for t in titles]
    return (cut[0][1], [m[2] for m in cut]) if len(cut) > 1 and all(cut) and len({m[1] for m in cut}) == 1 else (None, titles)


SMALL = {'a', 'an', 'and', 'at', 'by', 'for', 'from', 'in', 'of', 'on', 'or', 'the', 'to', 'with'}


def cased(t, every=False):
    """A title or a name with its words in capitals, or every one in small letters, as the others are written: "COLIN O'MORE"
    is Colin O'More, and "church of the ascension choir" Church of the Ascension Choir. Initials and Part II stay."""
    def word(m):
        w, low = m[0], m[0].lower()
        if low in SMALL and re.search(r'[\w,;-] ?$', t[:m.start()]) and t[m.end():m.end() + 1] != '.':
            return low
        if not (w.isupper() or re.match('Mc[A-Z]', w) or every) or re.fullmatch('[IVXO]+', w):
            return w
        return re.sub(r"^(mc|[dlo]['’])?(\w)", lambda c: (c[1] or '').capitalize() + c[2].upper(), low)
    return re.sub(r"[^\W\d_]+(?:['’][^\W\d_]+)*", word, t) if every or any(len(w) > 3 and w.isupper() for w in re.findall(r'[^\W\d_]+', t)) else t


def plainly(title, by):
    """An old record's title and artists as its list has them, where the Archive's record of it has a disc's number ("216042 A
    Christmas Eve [r 14575926]"), capitals, or every name in small letters and the last one first ("porter, steve ; …")."""
    title = re.sub(r'^\d+ [AB] (.+?) \[r \d+\]$', r'\1', title)
    if by and by == by.lower() and re.search('[a-z]', by) and not re.search(r'\d', by):
        who = [cased(' '.join(reversed(re.sub(r' \[.*?\]', '', x).split(', '))), True) for x in by.split(' ; ')]
        by = ' and '.join(who) if len(who) < 3 else f"{', '.join(who[:-1])}, and {who[-1]}"
    return cased(title), cased(by)


def programs(key, c, kind=None):
    """What a station adds for a holiday, from its part of the season's catalog: {(name, upload): what the line says after the
    name}, each name a series, a book, a record, a work, a band or a pirate. kind is the holiday's in Christmas and New
    Year's one catalog, where most are Christmas's unless they say, and every concert is New Year's Eve's."""
    lines, recs = {}, {}
    mine = lambda p, at=99: kind in (None, (p[at] if len(p) > at else '') or 'xm')  # noqa: E731
    if key in OTR:
        for s in c.get('s', []) + c.get('c', []):
            for p in (e.split('|') for e in s['e']):
                if mine(p, 4):
                    recs.setdefault((s['n'], s['i']), []).append((p[2], p[3]))
    elif key == 'storytime' and mine([]):
        for s in c['s'] + c.get('p', []):
            es = [e.split('|') for e in s['e']]
            name, titles = book([re.sub(r' - Read by \w+$', '', p[2]) for p in es])
            for p, title in zip(es, titles, strict=True):
                name = s.get('n') or name
                if name:
                    recs.setdefault((name, s['i']), []).append((title, p[3]))
                else:
                    lines[p[2], s['i']] = f' ({p[3]})'
    elif key in ('gramophone', 'jukebox'):
        for p in (e.split('|') for e in c['e']):
            if mine(p, 7 if key == 'gramophone' else 8):
                title, by = plainly(p[4], p[5])
                lines[title, p[0]] = (f', {by}' if by else '') + f' ({p[3]})'
    elif key == 'nocturne' and mine([]):
        for w in c['w']:
            lines[f"{surname(w['c'])}: {w['n']}", w['i']] = f" ({w['p']})"
    elif key == 'tapers' and kind != 'xm':
        for s in c['s']:
            lines[s['a'], s['i']] = ''.join(f', {x}' for x in (taped(s['d']), s.get('v')) if x)
    elif key == 'numbers':
        for x in c['p']:
            for p in sorted((e.split('|') for e in x['e']), key=lambda p: heard_on(p[3])):
                if kind in (None, x.get('k')):
                    recs.setdefault((p[2], x['i']), []).append(('', heard(p[3])))
    if key in OTR:  # a series' recordings in order of their dates, and their years
        recs = {n: [(t, d[:4]) for t, d in sorted(rs, key=lambda r: r[1] or '9')] for n, rs in recs.items()}
    return lines | {(name, i): told(name, rs) for (name, i), rs in recs.items()}


def on_the_day(s, c, days, named):
    """A talk station's programs for a holiday, which are in its weeks with all its others: the shows made on the holiday, or
    named for it, that it plays within a week or so of it. In the form of programs()."""
    recs = {}
    for week, slots in sorted(c['weeks'].items()):
        for slot in slots:
            on = datetime.date.fromisoformat(week) + datetime.timedelta(slot['a'] // 86400)
            if not any(abs((on - d).days) <= 8 for y in (on.year, on.year + 1) for d in days(y)):
                continue
            show = c['sh'][slot['sh']]
            for p in slot['p']:
                made, title = p.get('dt') or slot.get('dt') or '', p['e'].split('|')[2]
                if re.search(named, f"{show['n']} {title}") or re.fullmatch(r'\d{4}-(?!00)\d\d-(?!00)\d\d', made) and datetime.date.fromisoformat(made) in days(int(made[:4])):
                    recs.setdefault((show['n'] + ('' if s.get('free') else of_whom(show, s)), p['i']), []).append((title, taped(made)))
    return {(name, i): told(name, rs) for (name, i), rs in recs.items()}


def holidays(k, rights):
    """Stations' part on the holidays: a sentence that names them, and a menu for each that has its programs."""
    names = [x[1] for x in HOLIDAYS]
    out = [f"""<h2 id="holiday">Holiday programming</h2><p>Beyond what's listed above, Needle &amp; Dial airs themed programming for these American holidays: {', '.join(names[:-1])}, and {names[-1]}. Each has its own list, sorted by station, once its programs are chosen.</p>"""]
    for at, name, season, kind, days, named in HOLIDAYS:
        added, lists, ups = season and catalog(season) or {}, [], set()
        for s in stations(k) if added else []:
            c, lines = catalog(s['key']) or {}, {}
            if 'weeks' in c:
                lines = on_the_day(s, c, days, named)
            elif s['key'] == 'numbers' and 'numbers' not in added:  # its Christmas and New Year's shows are in its own catalog
                lines = programs('numbers', {'p': c.get('h', [])}, kind)
            elif s['key'] in added:
                lines = programs(s['key'], added[s['key']], kind)
            if lines:
                ups |= {i for _, i in lines}
                order = sorted(lines.items(), key=lambda x: (re.sub(r'^\W*(the |an? )?', '', x[0][0].casefold()), x[1], x[0][1]))
                same = {}  # the uploads whose lines would say the same: each says which of them it is
                for (n, i), rest in order:
                    same.setdefault((n, rest), []).append(i)
                lists.append(f'<h3>{esc(typeset(heading(s)))}</h3><ul class="plain">' + ''.join(
                    f'<li><a href="{ARCHIVE}{esc(i)}">{esc(n)}</a>{esc(rest)}{f", {at + 1} of {len(ids)}" if len(ids) > 1 else ""}{licensed(i, rights, n)}</li>'
                    for (n, rest), ids in same.items() for at, i in enumerate(ids)) + '</ul>')
        if lists:
            out.append(f'<details class="day" id="{at}"><summary>{esc(typeset(name))}: {len(ups):,} uploads</summary>' + ''.join(lists) + '</details>')
    return ''.join(out)


# A station listed before its first week says when it comes on the air, and ON_AIR puts the way to it there from that moment,
# however long ago the site was last built, as SHOW does a post on Updates.
ON_AIR = "for (const day of document.querySelectorAll('[data-from]')) if (day.dataset.from <= Date.now() / 1000) { day.nextElementSibling.hidden = false; day.remove(); }"


def entry(s, k, last):
    """A station as the directory has it: its poster, with its frequency along the foot, as On the dial's are on the radio's
    page; and beside that its name and its number (heading), what it plays, and the way to it or, before its first week, its day. The poster is the
    way to it too, for a hand: a screen reader and the Tab key have the one link, and the heading says what's on the poster."""
    at, day, name = f'./#{s["f"]:g}', since(s, k), esc(typeset(heading(s)))
    poster = f'<b>{esc(s["call"])}</b><i>{esc(flabel(s))}</i>'
    poster = f'<div class="rp" aria-hidden="true">{poster}</div>' if day else f'<a class="rp" href="{at}" tabindex="-1" aria-hidden="true">{poster}</a>'
    where = flabel(s) if s['name'] == s['call'] else s['band'] if s.get('sun') else f'{s["call"]} {s["band"]}'
    wait = f'<p class="from" data-from="{int(week_start(date_week(s["start"])).timestamp())}">On the air from <span class="nb">{day}</span></p>' if day else ''
    return (f'<header data-key="{esc(s["key"])}">{poster}<h2 id="{esc(s["key"])}">{name}<span class="sr">, {esc(where)}</span></h2><p>{esc(typeset(s["fmt"].replace("{last}", str(last))))}</p>'
            f'{wait}<a class="to" href="{at}"{" hidden" if day else ""}>Tune in<span class="sr"> to {name}</span></a></header>')


def directory(k, pd, last):
    listed = stations(k)
    rights = json.loads((ROOT / 'catalog' / 'rights.json').read_text(encoding='utf-8'))
    out = ['<p class="lede">Here\'s every station on the dial, what it plays, and where its recordings come from. They stream from the <a href="https://archive.org/">Internet Archive</a>, '
           'and each station lists the uploads it plays, with the credit and the license of any that has them. The radio shows both as each one plays. <a href="#holiday">Holiday programming</a> and the <a href="#ads">other credits</a>, from commercials to jingles, come after the stations.</p>']
    for s in listed:
        c = catalog(s['key'])
        if not c:
            continue
        out.append(f'{entry(s, k, last)}<p>{esc(s["rights"].replace("{pd}", str(pd)))}{" " + esc(s["note"]) if s.get("note") else ""}</p>')
        if s['key'] == 'jukebox':
            out.append(f'<p>{len(c["e"]):,} sides, each its own upload: the copies of the Library of Congress\'s <a href="https://www.loc.gov/collections/national-jukebox/">National Jukebox</a> '
                       'that the <a href="https://archive.org/details/hessel-digital-library">Hessel Digital Library</a> put in the Archive\'s 78 rpm collection, with the Library\'s details of each record. '
                       'The radio links each side to its page.</p>')
            continue
        ups = uploads(s['key'], c)
        if not ups:
            continue
        lines = [credit_line(i, w, rights) for i, w in ups.items()]
        out.append(f'<details><summary>{len(ups):,} upload{"s" if len(ups) != 1 else ""}</summary><ul class="plain">' + ''.join(lines) + '</ul></details>')
    ads = catalog('ads')
    if ads:
        ups = uploads('ads', ads)
        out.append('<h2 id="ads">Commercials</h2><p>Vintage commercials between the programs on the old-time radio stations, most of them from the 1940s to the ’60s.</p>'
                   f'<details><summary>{len(ups):,} uploads</summary><ul class="plain">' + ''.join(credit_line(i, w, rights) for i, w in ups.items()) + '</ul></details>')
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
    if weather_by(k):
        out.append('<h2 id="weather">The weather</h2><p>The weather reports are written for the site from the public-domain records of the '
                   '<a href="https://www.ncei.noaa.gov/">National Centers for Environmental Information</a>, part of NOAA: its Global Historical Climatology Network Daily and Integrated Surface Database.</p>')
    if alerts_on(k):
        out.append('<h2 id="alerts">The emergency alerts</h2><p>The warnings are the National Weather Service\'s own, in the public domain and shortened for the air, '
                   'from the bulletins kept by the <a href="https://mesonet.agron.iastate.edu/">Iowa Environmental Mesonet</a> at Iowa State University. '
                   'The tests use the words the FCC and Los Angeles County gave stations for theirs. '
                   'The computer\'s voices are made with <a href="https://github.com/espeak-ng/espeak-ng">eSpeak NG</a> and Kokoro.</p>')
    out.append(holidays(k, rights))
    faces = [f'{esc(s["call"])}\'s are {esc(s["face"])}' for s in listed]
    apache = [f for f in ('Special Elite', 'Permanent Marker') if any(s['face'] == f for s in listed)]
    out.append('<h2>Voices and type</h2><p>The announcers are AI-generated voices made with <a href="https://huggingface.co/hexgrad/Kokoro-82M">Kokoro</a> (Apache 2.0)'
               + (', and 1562\'s with <a href="https://huggingface.co/KittenML/kitten-tts-2-mini">Kitten TTS</a> (Apache 2.0)' if speaks_dutch(k) else '') + '.</p>'
               '<p>The site is set in Archivo. The call letters on each station\'s poster are drawn from a typeface of their own: ' + ', '.join(faces[:-1]) + f', and {faces[-1]}. '
               f'All are under the SIL Open Font License but {" and ".join(apache)}, which {"are" if apache[1:] else "is"} under the Apache License 2.0.</p>'
               f'<script>{ON_AIR}</script>')
    return re.sub(rf"\b({'|'.join(MONTH.values())}) (?=\d{{1,2}}, \d{{4}}\b)", '\\1\N{NO-BREAK SPACE}', '\n'.join(out))  # a line of a list never ends between a date's month and its day


# ---- A station's address ---------------------------------------------------------------------------------------------
def addresses(k):
    """Each address, by its number on the dial, with the stations there: those the pages list in week k (stations), 840's
    two at one, the day's first."""
    on = {}
    for s in stations(k):
        on.setdefault(f"{s['f']:g}", []).append(s)
    return on


# In a folder, so that the address answers with a slash after it and without, and one with a point in it is no file's.
ADDRESS = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>%(go)s</script><title>%(title)s · Needle &amp; Dial</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="noindex">
<link rel="canonical" href="%(url)s%(f)s/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Needle &amp; Dial">
<meta property="og:url" content="%(url)s%(f)s/">
<meta property="og:title" content="%(title)s · Needle &amp; Dial">
<meta property="og:description" content="%(desc)s">
<meta property="og:image" content="%(url)s%(pic)s">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="%(alt)s">
<meta name="twitter:card" content="summary_large_image">
<style>:root{color-scheme:light dark}html{background:%(ground)s;color:%(key)s;font:600 20px/1.4 Archivo,Arial,sans-serif}body{max-width:34em;margin:12vh auto;padding:0 24px}h1{font-size:44px;line-height:1.1}a{color:inherit}@media(prefers-color-scheme:dark){html{background:%(key)s;color:%(lit)s}}</style>
</head>
<body>
<h1>%(title)s</h1>
<p>%(desc)s</p>
<p><a href="../#%(f)s">Open the radio there</a></p>
</body>
</html>
"""


def address_page(f, there, last, live):
    """The page at a station's address: nobody sees it for longer than it takes to open the radio, unless their browser runs
    no scripts, and then it has a link there. In the station's inks, as the radio will be. Where visits are counted, it leaves
    the radio's page a note of where its visitor came from, which a browser would give as this page (src/count.js)."""
    s, more = there[0], len(there) > 1
    ground, _, _, key = s['inks']
    calls, at = ' and '.join(x['call'] for x in there), f'{f} shortwave' if s['band'] == 'SW' else flabel(s)
    title = f'{calls if more else name_of(s)}, {at}'
    says = [x['fmt'].replace('{last}', str(last)) for x in there]
    words = {'f': f, 'url': SITE['url'], 'pic': versioned(f'icons/links/{f}.jpg'), 'title': title, 'desc': '. '.join([*says, 'Tune in on Needle & Dial, radio from the Internet Archive.']),
             'alt': f"The station{'s’ posters' if more else '’s poster'}: {at if s.get('free') else f'{calls}, {at}'}, with the needle there on the dial."}
    go = (f"try{{sessionStorage.setItem('{NOTE}',document.referrer)}}catch(e){{}}" if live and SITE['analytics'] else '') + f"location.replace('../#{f}')"
    return ADDRESS % {**{k: esc(typeset(v)) for k, v in words.items()}, 'go': go, 'ground': ground, 'key': key, 'lit': lifted(ground)}


# Two pages the site had until 31 Dec 2026, and where each sends whoever has its address: What doesn't air counted what's kept
# off the air, station by station. The code says it (docs/screens.md), so About links that instead (the owner). And Credits
# became Stations.
MOVED = {'left-off': 'about', 'credits': 'stations'}
SENDS = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'">
<meta http-equiv="refresh" content="0; url=%(to)s">
<meta name="robots" content="noindex">
<title>%(title)s · Needle &amp; Dial</title>
</head>
<body><p><a href="%(to)s">%(title)s</a></p></body>
</html>
"""


def write_pages(dist, live=True):
    """Writes the pages into dist, and returns the bytes of each; live is False for a branch's preview, which counts no visits."""
    k = week_index(now())
    pd, last = years(k)
    listed = SITE['listed']
    pages = {
        'about': page('about', 'About Needle & Dial', 'Needle & Dial is radio the way you remember it, broadcasting classic radio dramas, 78s, and more via the Internet Archive.', about(k, pd), listed, live),
        'updates': page('updates', 'Updates', "What's new on Needle & Dial.", updates(now(), read_updates()), listed, live),
        'stations': page('stations', 'Stations', 'The stations on Needle & Dial: what each one plays, how to tune in, and where its recordings come from.', directory(k, pd, last), listed, live),
        'app': page('app', 'The app', 'How to put Needle & Dial on your phone or computer as an app.', the_app(), listed, live),
        'privacy': page('privacy', 'Privacy policy', 'What Needle & Dial counts, what it keeps on your device, and who sees your IP address: its privacy policy.', privacy(), listed, live),
        'terms-of-use': page('terms-of-use', 'Terms of use', 'The terms of use of Needle & Dial, a free radio site that plays recordings from the Internet Archive.', terms(), listed, live),
        'press': page('press', 'Press', 'For anyone writing about Needle & Dial: what it is, a few facts, and pictures and a logo to use.', press(k), listed, live),
        '404': page('404', 'Nothing on this frequency', 'A page that isn\'t here.',
                    '<p class="lede">You\'ve been misled. There\'s nothing here. <a href="./#radio">Turn back to the radio</a>, or try one of the pages above.</p>', False, live),
    }
    for old in [d for d in dist.iterdir() if d.is_dir() and re.fullmatch(r'[\d.]+', d.name)]:
        shutil.rmtree(old)
    for f, there in addresses(k).items():
        out = address_page(f, there, last, live)
        (dist / f).mkdir()
        (dist / f / 'index.html').write_text(out.replace('<meta charset="utf-8">\n', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{policy(out)}">\n', 1), encoding='utf-8')
    for name, body in pages.items():
        (dist / f'{name}.html').write_text(body, encoding='utf-8')
    for name, to in MOVED.items():
        (dist / f'{name}.html').write_text(SENDS % {'to': to, 'title': dict(PAGES)[to]}, encoding='utf-8')
    return {n: len(b.encode()) for n, b in pages.items()}
