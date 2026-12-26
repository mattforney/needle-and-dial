#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Music beds for the stations' jingles: public-domain recordings from the Internet Archive with the
station's announcer over them. Runs in GitHub Actions (.github/workflows/beds.yml), which can reach
archive.org; the results go to the bed-audition branch.

  python tools/jingles/beds.py search OUT   searches the Archive for candidates (QUERIES below) and writes
                                            OUT/search.json and OUT/search.txt: each item's title, creator,
                                            date, licence and audio files
  python tools/jingles/beds.py render OUT   for each pick in tools/jingles/picks.json, cuts a bed from its
                                            recording (or from range [start, end] s of it, for a record of
                                            several sides) and mixes the station's first legal ID (a newscast's
                                            open) over it, two ways, and writes OUT/<station>/*.mp3 and
                                            OUT/manifest.json;
                                            a pick marked "analyze" only gets its silences and loudness
                                            second by second, in OUT/analysis/, to choose a range from
  python tools/jingles/beds.py jingles OUT  for each station in tools/jingles/jingles.json (the bed picked
                                            for it, and which way), mixes every legal ID of the station over
                                            that bed: OUT/jingles/<station>/jingle-N.mp3 for legal-N, and
                                            OUT/jingles/manifest.json, to copy into audio/jingles once heard
  python tools/jingles/beds.py sounders OUT for each newscast in tools/jingles/jingles.json (a bed picked 'for'
                                            its sounder), mixes each of its approved opens over that bed:
                                            OUT/sounders/<newscast>/<open>.mp3, and OUT/sounders/manifest.json,
                                            to copy into audio/sounders once heard

jingles and sounders take a recording's folder after OUT (the voice-package branch, tools/voices/package.py), to mix its
new takes of the IDs and opens before they're approved, so each is heard over its music, as it will air. What's kept goes
into audio/jingles and audio/sounders with tools/jingles/approve.py.

A bed has to be public domain in the US, both the recording and the music on it: a recording published in
1925 or earlier (its year on the Archive, checked against the label where the Archive has none), music
published in 1930 or earlier, or a recording released into the public domain (a CC0 or public-domain mark
on the Archive item) of music that is.

The two ways, each about 6 s, inside the 10 s a station break gives its recording:
  ending   backtimed: the bed ends where the recording does, on its last chord, rising to full level once
           the voice has finished; it comes in under the voice, so it never starts mid-phrase at full level
  opening  the recording's first bars at full level, then under the voice, then faded out
Every mix is the voice at the programs' -20 LUFS and the bed 18 dB under it, at most -20 LUFS where it
plays alone (and no louder than -20 LUFS over the whole excerpt, so a quiet last chord doesn't lift
everything before it), with a -2 dBTP ceiling.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'research'))
import archive  # noqa: E402  (the Archive requests every script makes, audit M4)
SR = 24000  # the announcements' own rate
UA = 'needle-and-dial-beds/1 (+https://github.com/mattforney/needle-and-dial)'

# What to look for, by station: the 78 rpm collection for music recorded in 1925 or earlier, and items
# released into the public domain (Musopen's recordings, NASA's sounds, CC0 netlabel releases). A station
# with its bed picked (tools/jingles/jingles.json) or its candidates chosen (picks.json) isn't searched.
QUERIES = {
    'whodunit': [
        'collection:78rpm AND title:("mountain king")',
        'collection:78rpm AND title:("danse macabre")',
        'collection:78rpm AND title:(marionette)',
        'collection:78rpm AND creator:(beethoven) AND title:(symphony)',
        'collection:78rpm AND title:("hungarian rhapsody")',
        'collection:78rpm AND title:(toccata)',
        'collection:78rpm AND title:("erl king" OR erlking OR "erl-king")',
        'collection:musopen',
    ],
    'rocket': [
        'collection:78rpm AND creator:(holst)',
        'collection:78rpm AND title:(planets OR neptune OR mars OR saturn OR jupiter OR uranus)',
        'collection:78rpm AND title:("sorcerer\'s apprentice" OR "sorcerers apprentice" OR "apprenti sorcier")',
        'collection:78rpm AND title:(zarathustra)',
        'collection:78rpm AND (title:(theremin) OR creator:(theremin))',
        'mediatype:audio AND (title:("plasma wave" OR "space sounds" OR "sounds of space" OR voyager) AND (creator:(nasa) OR licenseurl:*publicdomain*))',
    ],
    'gramophone': [
        'collection:78rpm AND title:("stars and stripes forever")',
        'collection:78rpm AND title:("washington post")',
        'collection:78rpm AND title:("el capitan" OR "semper fidelis" OR "liberty bell" OR "thunderer")',
        'collection:78rpm AND title:("national emblem" OR "double eagle" OR "colonel bogey")',
    ],
    'midnight': [
        'collection:78rpm AND title:("danse macabre")',
        'collection:78rpm AND title:("mountain king")',
        'collection:78rpm AND title:("valse triste")',
        'collection:78rpm AND title:("bald mountain" OR "bare mountain")',
        'collection:78rpm AND title:(toccata) AND (creator:(bach) OR title:(bach))',
        'collection:78rpm AND title:(witches OR "witch\'s" OR ghost OR ghosts OR spook OR spooks)',
    ],
    'saddle': [
        'collection:78rpm AND title:("william tell")',
        'collection:78rpm AND title:("light cavalry")',
        'collection:78rpm AND title:("poet and peasant")',
        'collection:78rpm AND title:("arkansaw traveler" OR "arkansas traveler" OR "arkansaw traveller" OR "arkansas traveller")',
        'collection:78rpm AND title:("turkey in the straw")',
        'collection:78rpm AND title:("red river valley" OR "home on the range" OR cowboy OR cowboys)',
    ],
    'laugh': [
        'collection:78rpm AND title:("whistler and his dog")',
        'collection:78rpm AND title:("kitten on the keys" OR "dizzy fingers" OR "nickel in the slot")',
        'collection:78rpm AND title:("laughing record")',
        'collection:78rpm AND title:("wooden soldiers")',
        'collection:78rpm AND title:("teddy bears picnic" OR "teddy bears\' picnic")',
        'collection:78rpm AND title:("livery stable")',
        'collection:78rpm AND title:(humoresque)',
    ],
    'storytime': [
        'collection:78rpm AND title:(traumerei OR träumerei)',
        'collection:78rpm AND title:("to a wild rose")',
        'collection:78rpm AND title:("spring song")',
        'collection:78rpm AND title:(narcissus)',
        'collection:78rpm AND title:("clair de lune")',
        'collection:78rpm AND title:(berceuse)',
    ],
    'nocturne': [
        'identifier:(musopen-chopin OR MusopenCollectionAsFlac OR musopen-mozart-marriage-of-figaro-compressed OR musopen-mozart-magic-flute-overture-compressed)',
        'collection:78rpm AND title:(nocturne) AND (creator:(chopin) OR title:(chopin))',
    ],
    'freeform': [
        'collection:netlabels AND licenseurl:*publicdomain*',
        'collection:netlabels AND licenseurl:*publicdomain* AND subject:(electronic OR ambient OR electronica OR downtempo)',
        'collection:netlabels AND licenseurl:*publicdomain* AND subject:(indie OR rock OR pop OR folk OR jazz)',
    ],
    # The stations to come (Matt's calls of 10 Dec 2026): contemporary-sounding beds, not 78s. KOTW, the Ottumwa
    # daytimer: folk or country. WEMP, the New York news/talk station, and the two newscasts' sounders (NND News Radio's
    # national news, WEMP News's local): news-sounding. And a modern recording of the national anthem, for KOTW's
    # sign-on and sign-off. The US military bands' recordings are works of the US government, public domain whatever
    # their year (GOV below); the music on them still has to be: a traditional tune, or a band member's own.
    'kotw': [
        'mediatype:audio AND (creator:("country current") OR title:("country current"))',
        'mediatype:audio AND creator:("air force band" OR "army band" OR "marine band" OR "navy band" OR "coast guard band" OR "army field band") AND '
        '(title:(bluegrass OR country OR breakdown OR reel OR hoedown OR fiddle OR traveler OR "soldier\'s joy" OR "turkey in the straw" OR "old joe clark" '
        'OR "salt creek" OR "blackberry blossom" OR "cripple creek") OR subject:(bluegrass OR country OR folk))',
        'collection:netlabels AND licenseurl:*publicdomain* AND subject:(folk OR country OR bluegrass OR americana OR acoustic OR banjo)',
        'mediatype:audio AND licenseurl:*publicdomain* AND (title:(bluegrass OR banjo OR fiddle OR "country") OR subject:(bluegrass OR banjo OR "country music"))',
    ],
    'wemp': [
        'mediatype:audio AND licenseurl:*publicdomain* AND (title:(news OR "news theme" OR newsroom OR headlines OR bulletin OR breaking OR newscast) OR '
        'subject:("news theme" OR "news music" OR jingle OR sting OR bumper OR "radio imaging"))',
        'collection:netlabels AND licenseurl:*publicdomain* AND subject:(electronic OR corporate OR cinematic OR orchestral OR soundtrack)',
        'mediatype:audio AND (description:freepd OR title:freepd OR subject:freepd)',
    ],
    'nnd': [
        'mediatype:audio AND creator:("herald trumpets" OR "air force band" OR "army band" OR "navy band" OR "marine band" OR "army field band") AND '
        '(title:(fanfare OR flourish OR sting OR "call to") OR subject:(fanfare))',
        'mediatype:audio AND licenseurl:*publicdomain* AND (title:(fanfare OR stinger OR sting OR sounder OR "news intro" OR "news open") OR subject:(fanfare OR sting))',
    ],
    'kotw-anthem': [
        'mediatype:audio AND title:("star spangled banner" OR "star-spangled banner" OR "national anthem") AND '
        'creator:(navy OR army OR "air force" OR marine OR "coast guard" OR "herald trumpets")',
    ],
    'tapers': [
        'collection:etree AND licenseurl:*publicdomain*',
        'collection:78rpm AND title:("dippermouth" OR "snake rag" OR "tiger rag" OR "royal garden blues")',
        'collection:78rpm AND title:("st. louis blues" OR "saint louis blues" OR "st louis blues")',
        'collection:78rpm AND title:("livery stable" OR "original dixieland")',
    ],
}
FIELDS = 'identifier,title,year,date,creator,licenseurl'

# Beyond the Archive, for the stations to come (10 Dec): Wikimedia Commons, which keeps the US military bands' own
# recordings with their sources and the reason each is public domain, searched with its API; and FreePD, whose
# recordings their makers released into the public domain (CC0). A Commons file counts only if its licence there
# is public domain or CC0.
COMMONS = {
    'kotw-anthem': ['"Star-Spangled Banner" band filetype:audio', '"Star Spangled Banner" instrumental filetype:audio'],
    'kotw': ['bluegrass filetype:audio', 'banjo band filetype:audio', '"Arkansas Traveler" filetype:audio', '"Soldier\'s Joy" filetype:audio',
             '"Turkey in the Straw" filetype:audio', '"Old Joe Clark" filetype:audio', 'fiddle "Air Force" filetype:audio',
             'country "Air Force Band" filetype:audio', 'Shenandoah band filetype:audio', '"Simple Gifts" band filetype:audio'],
    'wemp': ['fanfare "Air Force Band" filetype:audio', 'fanfare "Army Band" filetype:audio', 'fanfare "Navy Band" filetype:audio',
             'fanfare "Marine Band" filetype:audio', '"Herald Trumpets" filetype:audio', '"Ceremonial Brass" filetype:audio'],
}
COMMONS['nnd'] = COMMONS['wemp']
FREEPD = {'kotw': ['upbeat', 'world', 'misc', 'comedy'], 'wemp': ['epic', 'electronic', 'upbeat', 'scoring'], 'nnd': ['epic', 'electronic', 'scoring']}
COMMONS_API = 'https://commons.wikimedia.org/w/api.php?'
# What the page calls each set of picks for the stations to come, before any of them has a voice.
STANDIN = {'kotw': ('KOTW', 'Hometown Radio 840'), 'wemp': ('WEMP', 'News/Talk 840'), 'nnd': ('NND', 'NND News Radio'),
           'wempnews': ('WEMP', 'WEMP News'), 'kotw-anthem': ('KOTW', 'Sign-on and sign-off: the anthem')}


def get(url, tries=4):
    return archive.get(url, UA, tries=tries, timeout=60, pause=2, raw=True)  # the Archive drops connections now and then


def year_of(md):
    for k in ('year', 'date'):
        v = md.get(k)
        v = v[0] if isinstance(v, list) and v else v
        m = re.match(r'\s*(\d{4})', str(v or ''))
        if m:
            return int(m.group(1))
    return None


# A recording by one of the US military bands is a work of the US government, public domain whatever its year.
GOV = re.compile(r"\b(united states|u\.\s?s\.)\s+(navy|army|air force|marine|coast guard)\b|\b(navy|army|air force|marine|coast guard|army field) band\b|"
                 r"country current|herald trumpets|the president'?s own|pershing'?s own", re.I)


def public(md):
    lic = str(md.get('licenseurl') or '')
    cre = md.get('creator')
    cre = ' '.join(cre) if isinstance(cre, list) else str(cre or '')
    return 'publicdomain' in lic or bool(GOV.search(cre)), lic or ('US government work' if GOV.search(cre) else '')


def audio_files(files):
    """The item's playable audio: MP3s first, the Archive's own derivative before an uploaded one."""
    out = []
    for f in files:
        name, fmt = f.get('name', ''), f.get('format', '')
        if not re.search(r'mp3$', fmt, re.I) and not name.lower().endswith('.mp3'):
            continue
        try:
            length = float(f.get('length') or 0)
        except ValueError:
            m = re.match(r'(\d+):(\d+)', str(f.get('length')))
            length = int(m.group(1)) * 60 + int(m.group(2)) if m else 0
        out.append({'name': name, 'format': fmt, 'length': round(length, 1), 'source': f.get('source', '')})
    out.sort(key=lambda f: (f['name'].startswith('_'), f['source'] != 'derivative', f['name']))
    return out


def strip_html(x):
    import html
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', str(x or '')))).strip()


def commons_search(q):
    """Audio files on Wikimedia Commons for a search, with their licence, author, source and length."""
    url = COMMONS_API + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': q, 'gsrnamespace': 6,
                                                'gsrlimit': 50, 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata|metadata',
                                                'iiextmetadatafilter': 'LicenseShortName|Artist|ImageDescription|DateTimeOriginal|Credit|UsageTerms'})
    pages = json.loads(get(url)).get('query', {}).get('pages', {})
    out = []
    for pg in sorted(pages.values(), key=lambda p: p.get('index', 0)):
        ii = (pg.get('imageinfo') or [{}])[0]
        if not str(ii.get('mime', '')).startswith(('audio/', 'application/ogg')):
            continue
        em = {k: strip_html(v.get('value')) for k, v in (ii.get('extmetadata') or {}).items()}
        lic = em.get('LicenseShortName', '')
        length = None
        for m in ii.get('metadata') or []:
            if m.get('name') in ('length', 'playtime_seconds', 'duration'):
                try:
                    length = round(float(m.get('value')), 1)
                except (TypeError, ValueError):
                    pass
        out.append({'source': 'commons', 'identifier': pg['title'], 'title': pg['title'][5:], 'creator': em.get('Artist', ''),
                    'year': (re.match(r'\d{4}', em.get('DateTimeOriginal', '')) or [None])[0], 'license': lic,
                    'pd_mark': bool(re.search(r'public domain|^PD|CC0', lic, re.I)), 'credit': em.get('Credit', ''),
                    'notes': em.get('ImageDescription', '')[:400], 'url': ii.get('url'), 'page': ii.get('descriptionurl'),
                    'files': [{'name': pg['title'][5:], 'length': length or 0}]})
    return out


def freepd(cat):
    """FreePD's tracks in one category: its makers released every one into the public domain (CC0)."""
    page = get(f'https://freepd.com/{cat}.php').decode('utf-8', 'replace')
    out = []
    for m in re.finditer(r'(?:src|href)=["\']([^"\']*?/music/([^"\'/]+?)\.mp3)["\']', page):
        path, name = m.group(1), urllib.parse.unquote(m.group(2))
        after = strip_html(page[m.end():m.end() + 1500])[:300]
        out.append({'source': 'freepd', 'identifier': 'freepd:' + name, 'title': name, 'creator': (re.search(r'by ([A-Z][\w.]+(?: [A-Z][\w.]+)*)', after) or [None, ''])[1],
                    'year': None, 'license': 'CC0 (FreePD)', 'pd_mark': True, 'notes': after, 'category': cat,
                    'url': urllib.parse.urljoin('https://freepd.com/', urllib.parse.quote(urllib.parse.unquote(path), safe='/')), 'page': f'https://freepd.com/{cat}.php', 'files': [{'name': name + '.mp3', 'length': 0}]})
    return out


def search(out):
    os.makedirs(out, exist_ok=True)
    found, lines, seen = {}, [], set()
    # a station with its bed picked (jingles.json) or candidates chosen (picks.json) needs no search
    done = set()
    for name in ('jingles.json', 'picks.json'):
        jp = os.path.join(ROOT, 'tools', 'jingles', name)
        if os.path.exists(jp):
            done |= set(json.load(open(jp, encoding='utf-8')))
    for station, queries in QUERIES.items():
        if station in done:
            continue
        found[station] = []
        lines.append(f'== {station}')
        for q in queries:
            # advancedsearch, not the scrape API: on 28 Nov the scrape API answered every query with the same items
            url = 'https://archive.org/advancedsearch.php?' + urllib.parse.urlencode([('q', q)] + [('fl[]', f) for f in FIELDS.split(',')] + [('rows', 200), ('output', 'json'), ('sort[]', 'year asc')])
            try:
                items = json.loads(get(url)).get('response', {}).get('docs', [])
            except Exception as e:
                lines.append(f'-- {q}: search failed: {e}')
                continue
            lines.append(f'-- {q}: {len(items)} items')
            kept = 0
            for it in items:
                ident = it['identifier']
                y, (pd, lic) = year_of(it), public(it)
                if not pd and y is not None and y > 1925:
                    continue  # too late to be public domain, and not released into it
                if kept >= 25 or (station, ident) in seen:
                    continue
                seen.add((station, ident))
                kept += 1
                try:
                    meta = json.loads(get(f'https://archive.org/metadata/{urllib.parse.quote(ident)}'))
                except Exception as e:
                    lines.append(f'   {ident}: metadata failed: {e}')
                    continue
                md = meta.get('metadata', {})
                y2, (pd2, lic2) = year_of(md), public(md)
                files = audio_files(meta.get('files', []))
                rec = {'query': q, 'identifier': ident, 'title': md.get('title'), 'creator': md.get('creator'), 'year': y2 if y2 is not None else y,
                       'date': md.get('date'), 'publisher': md.get('publisher'), 'license': lic2 or lic, 'pd_mark': pd or pd2,
                       'external': md.get('external-identifier'), 'notes': (str(md.get('notes') or md.get('description') or ''))[:400], 'files': files[:12]}
                found[station].append(rec)
                cre = rec['creator'] if isinstance(rec['creator'], str) else '; '.join(rec['creator'] or [])
                lines.append(f"   {rec['year'] or '????'} {'PD ' if rec['pd_mark'] else ''}{ident} | {rec['title']} | {cre[:80]} | "
                             + ', '.join(f"{f['name'][:60]} ({f['length']:.0f}s)" for f in files[:3]))
                time.sleep(0.2)
    for station, queries in COMMONS.items():
        if station in done:
            continue
        found.setdefault(station, [])
        lines.append(f'== {station}: Wikimedia Commons')
        for q in queries:
            try:
                hits = commons_search(q)
            except Exception as e:
                lines.append(f'-- {q}: search failed: {e}')
                continue
            lines.append(f'-- {q}: {len(hits)} files')
            for rec in hits:
                if (station, rec['identifier']) in seen:
                    continue
                seen.add((station, rec['identifier']))
                rec['query'] = q
                found[station].append(rec)
                lines.append(f"   {'PD ' if rec['pd_mark'] else '-- '}{rec['title']} | {rec['creator'][:90]} | {rec['license']} | "
                             f"{rec['files'][0]['length'] if rec['files'] else '?'}s | {rec['notes'][:160]}")
            time.sleep(0.5)
    for station, cats in FREEPD.items():
        if station in done:
            continue
        found.setdefault(station, [])
        lines.append(f'== {station}: FreePD (CC0)')
        for cat in cats:
            try:
                hits = freepd(cat)
            except Exception as e:
                lines.append(f'-- {cat}: failed: {e}')
                continue
            lines.append(f'-- freepd {cat}: {len(hits)} tracks')
            for rec in hits:
                if (station, rec['identifier']) in seen:
                    continue
                seen.add((station, rec['identifier']))
                found[station].append(rec)
                lines.append(f"   PD {rec['title']} | {rec['creator']} | {rec['notes'][:200]}")
    with open(os.path.join(out, 'search.json'), 'w', encoding='utf-8') as f:
        json.dump(found, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'search.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


# ---- rendering ---------------------------------------------------------------------------------------
DUCK_DB, P_VOICE, OUTRO, INTRO, FADE_OUT, MAX_LEN = -18.0, 0.5, 2.0, 2.0, 1.2, 9.6
END_FADE = 0.3  # the ending way's last chord is let go over this, not cut: on a noisy record the music's end is
                # where its decay meets the groove noise, and a piano or a held chord is still sounding there


def decode(path, band=None):
    """Mono float32 at SR; band: (high-pass Hz, low-pass Hz) for a 78's narrow band and hiss."""
    import numpy as np
    af = ['aresample=resampler=soxr'] + ([f'highpass=f={band[0]}', f'lowpass=f={band[1]}'] if band else [])
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af', ','.join(af), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy()


def lufs(x):
    import pyloudnorm
    return pyloudnorm.Meter(SR).integrated_loudness(x.astype('float64')) if len(x) > SR * 0.5 else -70.0


def envelope_db(x, win=0.05):
    import numpy as np
    w = int(SR * win)
    n = len(x) // w
    r = np.sqrt(np.mean(x[:n * w].reshape(n, w) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(r), w


def music_span(x):
    """Where the music is, past the run-in and run-out grooves, whose surface noise on an old record can sit
    only 13 dB under the music: from the first to the last 50 ms within 12 dB of the loud passages (the 95th
    percentile), widened through the attack before (up to 0.3 s) and the last chord's decay after (up to
    3 s) until the level is down 30 dB or within 4 dB of that groove's noise. The level is a running median
    over 250 ms, so a click in the run-out isn't music. Also returns the run-out's noise relative to the
    music, when there is a run-out."""
    import numpy as np
    raw, w = envelope_db(x)
    db = np.array([np.median(raw[max(0, k - 2):k + 3]) for k in range(len(raw))])
    loud = float(np.percentile(db, 95))
    on = np.nonzero(db >= loud - 12)[0]
    i, j = int(on[0]), int(on[-1])
    head = float(np.median(db[:i])) if i > 4 else loud - 40
    tail = float(np.median(db[j + 1:])) if len(db) - j > 5 else None
    lim = max(loud - 30, head + 4)
    while i > 0 and db[i - 1] > lim and (on[0] - i + 1) * w / SR < 0.3:
        i -= 1
    lim = max(loud - 30, (tail if tail is not None else loud - 40) + 4)
    while j + 1 < len(db) and db[j + 1] > lim and (j + 1 - on[-1]) * w / SR < 3.0:
        j += 1
    return max(0.0, i * w / SR - 0.05), min(len(x) / SR, (j + 1) * w / SR + 0.1), loud, (None if tail is None else tail - loud)


def ramp(n, a, b):
    import numpy as np
    return np.linspace(a, b, max(1, n), dtype=np.float32)


def plan(kind, vspan):
    """Where things go in a jingle, in seconds: the voice file's start P, the length L, the intro, and the
    stretch where the bed plays at full level, by which it is levelled."""
    vs, ve = vspan
    if kind == 'ending':
        P = P_VOICE - vs
        L = min(MAX_LEN, P + ve + OUTRO)
        return P, L, 0.0, (P + ve + 0.45, L)
    intro = max(1.0, min(INTRO, MAX_LEN - (ve - vs) - FADE_OUT - 0.3))
    P = intro + 0.15 - vs
    return P, min(MAX_LEN, P + ve + FADE_OUT + 0.2), intro, (0.0, intro - 0.25)


def excerpt(bed, kind, L):
    import numpy as np
    n = int(L * SR)
    if kind == 'ending':
        return bed[-n:] if len(bed) >= n else np.pad(bed, (n - len(bed), 0))
    return bed[:n] if len(bed) >= n else np.pad(bed, (0, n - len(bed)))


def mix(voice, vspan, b, kind):
    """The jingle and the bed alone, as float32 arrays, for one way of using the bed: b is the bed's
    excerpt (excerpt()), already levelled."""
    import numpy as np
    duck = 10 ** (DUCK_DB / 20)
    vs, ve = vspan
    P, L, intro, _ = plan(kind, vspan)
    n = len(b)
    if kind == 'ending':
        g = np.full(n, duck, dtype=np.float32)
        i0 = int(0.4 * SR); g[:i0] = ramp(i0, 0, duck)  # in under the voice, never mid-phrase at full level
        r0, r1 = int((P + ve + 0.1) * SR), int((P + ve + 0.45) * SR)
        g[r0:r1] = ramp(r1 - r0, duck, 1.0); g[r1:] = 1.0
        fe = int(END_FADE * SR)
        g[-fe:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fe))).astype(np.float32)
        alone = b * np.concatenate([ramp(i0, 0, 1), np.ones(n - i0, dtype=np.float32)]) * np.concatenate([np.ones(n - fe, dtype=np.float32), g[-fe:]])
    else:
        g = np.ones(n, dtype=np.float32)
        d0, d1 = int((intro - 0.25) * SR), int(intro * SR)
        g[d0:d1] = ramp(d1 - d0, 1.0, duck); g[d1:] = duck
        f0 = int((P + ve + 0.1) * SR)
        g[f0:] = ramp(n - f0, duck, 0)
        fo = int(FADE_OUT * SR)
        alone = b * np.concatenate([np.ones(n - fo, dtype=np.float32), ramp(fo, 1, 0)])
    out = b * g
    v0, vv = int(P * SR), voice
    if v0 < 0:  # a take whose voice starts after P_VOICE: its first moments of silence go
        vv, v0 = voice[-v0:], 0
    vv = vv[: max(0, n - v0)]
    out[v0:v0 + len(vv)] += vv
    return out, alone


def write_mp3(x, path):
    import numpy as np
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = path + '.f32'
    np.asarray(x, dtype=np.float32).tofile(raw)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw,
                    '-af', f'alimiter=limit={10 ** (-2 / 20):.4f}:level=disabled', '-c:a', 'libmp3lame', '-b:a', '96k', path], check=True)
    os.remove(raw)


def analyze(x, c, out):
    """A long recording's silences (the gaps between a set's sides) and its loudness second by second."""
    import numpy as np
    db, w = envelope_db(x, 1.0)
    fine, w2 = envelope_db(x, 0.1)
    loud = float(np.percentile(fine, 95))
    gaps, run = [], 0
    for i, v in enumerate(fine):
        if v < loud - 30:
            run += 1
        else:
            if run >= 8:
                gaps.append([round((i - run) * 0.1, 1), round(i * 0.1, 1)])
            run = 0
    os.makedirs(os.path.join(out, 'analysis'), exist_ok=True)
    with open(os.path.join(out, 'analysis', c['id'] + '.json'), 'w') as f:
        json.dump({'identifier': c['identifier'], 'file': c['file'], 'seconds': round(len(x) / SR, 1), 'loud_db': round(loud, 1),
                   'gaps_over_0.8s': gaps, 'db_per_second': [round(float(v - loud), 1) for v in db]}, f)
    print('analyzed', c['id'], round(len(x) / SR), 's;', len(gaps), 'gaps:', gaps[:40])


def fetch(c, cache):
    """The pick's recording: from the Archive by its item and file, or from its url (Commons, FreePD)."""
    src = os.path.join(cache, re.sub(r'[^\w.-]+', '_', c['identifier'] + '__' + c['file']))
    if not os.path.exists(src):
        url = c.get('url') or 'https://archive.org/download/' + urllib.parse.quote(c['identifier']) + '/' + urllib.parse.quote(c['file'])
        with open(src, 'wb') as f:
            f.write(get(url))
    return src


def music_of(c, src):
    """The pick's music, from its first to its last sound (its range of a longer recording, if it has one)."""
    x = decode(src, band=(60, 7000) if c.get('band78', True) else None)
    if c.get('range'):
        x = x[int(c['range'][0] * SR):int(c['range'][1] * SR)]
    a, b, loud, tail = music_span(x)
    return x[int(a * SR):int(b * SR)], tail


def make(x, voice, vspan, kind):
    """A jingle and its bed alone: the voice over x cut the given way and levelled (see the top). The 'whole'
    way is a recording that airs entire (KOTW's anthem at sign-on and sign-off): all of it, at -20 LUFS."""
    if kind == 'whole':
        import numpy as np
        y = x * (10 ** ((-20 - lufs(x)) / 20))
        peak = float(np.max(np.abs(y))) or 1.0
        y = y * min(1.0, 10 ** (-2 / 20) / peak)  # a -2 dBFS sample ceiling, as the jingles keep
        return y, y
    P, L, intro, (w0, w1) = plan(kind, vspan)
    part = excerpt(x, kind, L)
    level = max(lufs(part[int(w0 * SR):int(w1 * SR)]), lufs(part))  # where it plays alone, and all of it: -20 LUFS at most
    return mix(voice, vspan, part * (10 ** ((-20 - level) / 20)), kind)


def takes(recording=None):
    """The stations' takes by station key, each clip with the folder its file is in ('at'): the approved ones, in
    audio/announcements, and over them the new ones of a recording not heard yet, where one is given ('new')."""
    own = os.path.join(ROOT, 'audio', 'announcements')
    stations = {}
    for at in filter(None, (own, recording)):
        for st in json.load(open(os.path.join(at, 'manifest.json'), encoding='utf-8'))['stations']:
            fresh = [{**c, 'at': at, **({} if at == own else {'new': True})} for c in st['clips'] if at == own or c.get('take') == 'new']
            before = stations.get(st['key'], {}).get('clips', [])
            ids = {c['id'] for c in fresh}
            stations[st['key']] = {**st, 'clips': [c for c in before if c['id'] not in ids] + fresh}
    return stations


def jingles(out, recording=None):
    """Every legal ID of each station in tools/jingles/jingles.json over its picked bed, but for a station
    whose jingles are already in audio/jingles, of whose IDs only a recording's new takes are mixed. A line too long to
    keep its bed's last chord inside a jingle's MAX_LEN gets none: the station airs it as the voice alone, in its turn
    (tools/build.py)."""
    picks = json.load(open(os.path.join(ROOT, 'tools', 'jingles', 'jingles.json'), encoding='utf-8'))
    stations = takes(recording)
    jm = os.path.join(ROOT, 'audio', 'jingles', 'manifest.json')
    stored = {s['key'] for s in json.load(open(jm, encoding='utf-8'))['stations']} if os.path.exists(jm) else set()
    legals = {k: [c for c in st['clips'] if c['kind'] == 'legal' and (k not in stored or c.get('new'))] for k, st in stations.items()}
    picks = {k: v for k, v in picks.items() if k not in stored or legals.get(k)}
    # A bed picked for something other than the legal IDs (a newscast's sounder, KOTW's anthem: its 'for'), or for a
    # station with no voice yet (840's two until their announcers are cast, 10 Dec 2026), waits: it is mixed once its
    # voice is recorded, by the step that makes its kind.
    later = [k for k, v in picks.items() if v.get('for') or k not in stations]
    for k in later:
        print(f"jingles: {k} waits ({picks[k].get('for') or 'its voice is not recorded yet'})")
    picks = {k: v for k, v in picks.items() if k not in later}
    if not picks:  # nothing to mix now, and no manifest to write
        print('jingles: nothing to mix now; every other station in jingles.json has its jingles in audio/jingles')
        return
    cache = os.path.join(tempfile.gettempdir(), 'beds-src')
    os.makedirs(cache, exist_ok=True)
    man = {'note': 'Each station\'s legal IDs over its music bed, made by tools/jingles/beds.py jingles; approved: the day a take was heard and kept.', 'stations': []}
    for key, c in picks.items():
        st = stations[key]
        x, _ = music_of(c, fetch(c, cache))
        entry = {'key': key, 'call': st['call'], 'name': st['name'], 'bed': {k: c[k] for k in c if k != 'band78'}, 'clips': []}
        for legal in legals[key]:
            P, L, _, _ = plan(c['way'], legal['voice'])
            whole = P + legal['voice'][1] + (OUTRO if c['way'] == 'ending' else FADE_OUT + 0.2)
            if whole > MAX_LEN + 0.005:
                entry.setdefault('voice_only', []).append({'legal': legal['id'], 'why': f"{whole:.2f} s with its bed, over the {MAX_LEN} s a jingle may run"})
                print(key, legal['id'], 'too long for a bed:', round(whole, 2), 's')
                continue
            voice = decode(os.path.join(legal['at'], legal['file']))
            jingle, _ = make(x, voice, legal['voice'], c['way'])
            n = legal['id'].split('-')[1]
            rel = f'{key}/jingle-{n}.mp3'
            write_mp3(jingle, os.path.join(out, 'jingles', rel))
            P = plan(c['way'], legal['voice'])[0]
            entry['clips'].append({'id': f'jingle-{n}', 'legal': legal['id'], 'text': legal['text'], 'file': rel, 'seconds': round(len(jingle) / SR, 2),
                                   'voice': [round(P + legal['voice'][0], 2), round(P + legal['voice'][1], 2)], 'lufs': round(float(lufs(jingle)), 1), 'approved': None})
            print(key, f'jingle-{n}', round(len(jingle) / SR, 2), 's')
        man['stations'].append(entry)
    with open(os.path.join(out, 'jingles', 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)


def sounders(out, recording=None):
    """Each newscast's opens over its sounder (Matt's picks of 10 Dec 2026, in the 840 doc; NND News Radio's of 21 Dec,
    as nobody names who wrote the fanfare it had before: audit D5): NND News Radio's tag over the end of its march, WEMP
    News' over the start of its drum cadence, the way its pick in tools/jingles/jingles.json names. A newscast is a news
    service in audio/announcements (fmt news: nnd, wempnews), its pick under the same key with what it's 'for'; every one
    of its approved opens is mixed, as a legal ID is over its jingle's bed, and keeps the take's id, so the page plays it
    in the take's place (tools/build.py). A newscast whose sounders are already in audio/sounders waits, but for a
    recording's new takes of its opens; so does one with no opens at all."""
    picks = json.load(open(os.path.join(ROOT, 'tools', 'jingles', 'jingles.json'), encoding='utf-8'))
    news = {k: s for k, s in takes(recording).items() if s.get('fmt') == 'news'}
    sm = os.path.join(ROOT, 'audio', 'sounders', 'manifest.json')
    stored = {s['key'] for s in json.load(open(sm, encoding='utf-8'))['stations']} if os.path.exists(sm) else set()
    cache = os.path.join(tempfile.gettempdir(), 'beds-src')
    os.makedirs(cache, exist_ok=True)
    man = {'note': "Each newscast's opens over its sounder, made by tools/jingles/beds.py sounders; approved: the day a take was heard and kept.", 'stations': []}
    for key, c in picks.items():
        if 'sounder' not in (c.get('for') or ''):
            continue
        opens = [x for x in (news[key]['clips'] if key in news else []) if x['kind'] == 'open' and (x.get('new') or x.get('approved') and key not in stored)]
        if not opens:
            print(f"sounders: {key} waits ({'its sounders are in audio/sounders' if key in stored else 'no opens approved yet, nor in a recording given'})")
            continue
        st = news[key]
        x, _ = music_of(c, fetch(c, cache))
        entry = {'key': key, 'call': st['call'], 'name': st['name'], 'bed': {k: c[k] for k in c if k not in ('band78', 'for')}, 'clips': []}
        for o in opens:
            P = plan(c['way'], o['voice'])[0]
            mixed, _ = make(x, decode(os.path.join(o['at'], o['file'])), o['voice'], c['way'])
            rel = f"{key}/{o['id']}.mp3"
            write_mp3(mixed, os.path.join(out, 'sounders', rel))
            entry['clips'].append({'id': o['id'], 'text': o['text'], 'file': rel, 'seconds': round(len(mixed) / SR, 2),
                                   'voice': [round(P + o['voice'][0], 2), round(P + o['voice'][1], 2)], 'lufs': round(float(lufs(mixed)), 1), 'approved': None})
            print(key, o['id'], round(len(mixed) / SR, 2), 's')
        man['stations'].append(entry)
    if not man['stations']:
        print('sounders: nothing to mix now')
        return
    os.makedirs(os.path.join(out, 'sounders'), exist_ok=True)
    with open(os.path.join(out, 'sounders', 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)


def render(out):
    picks = json.load(open(os.path.join(ROOT, 'tools', 'jingles', 'picks.json'), encoding='utf-8'))
    ann = json.load(open(os.path.join(ROOT, 'audio', 'announcements', 'manifest.json'), encoding='utf-8'))
    stations = {s['key']: s for s in ann['stations']}
    man = {'note': 'Bed candidates for the stations\' jingles, cut and mixed by tools/jingles/beds.py.', 'stations': []}
    cache = os.path.join(tempfile.gettempdir(), 'beds-src')  # the recordings themselves stay off the branch
    os.makedirs(cache, exist_ok=True)
    for key, cands in picks.items():
        if key in stations:  # its first legal ID or, for a news service (nnd, wempnews), its first approved open
            st = stations[key]
            legal = next(c for c in st['clips'] if (c['kind'] == 'open' and c.get('approved') if st.get('fmt') == 'news' else c['id'] == 'legal-1'))
            voice = decode(os.path.join(ROOT, 'audio', 'announcements', legal['file']))
        else:  # a station not voiced yet (the stations to come): its beds cut as they would be, under silence the length of an ID
            import numpy as np
            call, name = STANDIN.get(key, (key.upper(), key))
            st = {'call': call, 'name': name, 'voice': None}
            legal = {'id': 'legal-1', 'text': '(no voice yet)', 'voice': [0.3, 3.5]}
            voice = np.zeros(int(3.8 * SR), dtype=np.float32)
        entry = {'key': key, 'call': st['call'], 'name': st['name'], 'voice': st['voice'], 'legal': {'id': legal['id'], 'text': legal['text']}, 'beds': []}
        for c in cands:
            src = fetch(c, cache)
            if c.get('analyze'):
                analyze(decode(src, band=(60, 7000) if c.get('band78', True) else None), c, out)
                continue
            x, tail = music_of(c, src)
            rec = {**{k: c[k] for k in c if k not in ('band78', 'analyze', 'ways')}, 'seconds': round(len(x) / SR, 1), 'runout_db': None if tail is None else round(tail, 1), 'ways': []}
            for kind in c.get('ways', ('ending', 'opening')):
                jingle, alone = make(x, voice, legal['voice'], kind)
                base = f"{key}/{c['id']}-{kind}"
                write_mp3(jingle, os.path.join(out, base + '.mp3'))
                write_mp3(alone, os.path.join(out, base + '-bed.mp3'))
                rec['ways'].append({'kind': kind, 'file': base + '.mp3', 'bed': base + '-bed.mp3', 'seconds': round(len(jingle) / SR, 2), 'lufs': round(float(lufs(jingle)), 1)})
            entry['beds'].append(rec)
            print(key, c['id'], c['title'], rec['seconds'], 's', [(w['kind'], w['seconds'], w['lufs']) for w in rec['ways']])
        if entry['beds']:
            man['stations'].append(entry)
    with open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    mode, out, *more = sys.argv[1:]  # more: a recording's folder, for jingles and sounders
    {'search': search, 'render': render, 'jingles': jingles, 'sounders': sounders}[mode](out, *more)
