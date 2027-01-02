# SPDX-License-Identifier: MPL-2.0
"""94.5's tapes: the land pirates of Britain and Ireland, one by one, from the list in land.json.

What the ships did off the coast, these did from bedrooms, squats and the roofs of tower blocks: Radio Free London and the
Sunday stations of the 1970s, Radio Invicta and the soul stations after it, the Dread Broadcasting Corporation, Dublin's until
the law shut them at the end of 1988, then the rave, jungle, garage and grime that London's pirates played before anyone
licensed would. The collectors who posted them name a tape in as many ways as there are collectors, so the list was made
by hand (1 January 2027), from what a search of the Archive found: each row has the tape's station, its day and, for the
few that have it, its hour, and who's on it. Left out of it: stations while they held a license or were on the web alone
(Kiss from 1990, Rinse from June 2010, Kool from 2012), clubs, and second copies, which copies.py's way of telling tapes apart
by their sound found. Nothing is left out for what is said on it (the owner's call, 27 December 2026).

Read by plan945.py, which lays out the weeks, and build.py, which makes the catalog.

  python3 research/pirates/land.py     puts the true length of each tape that has been measured in the list
"""
import json
import math
import os

import shows

HERE = os.path.dirname(os.path.abspath(__file__))
SHORTEST, LONGEST = 480, 4 * 3600  # seconds: a shorter tape isn't a program, and a longer one is made two
LABEL = 'oldschoolradiorips-', 9, 13  # one collector's uploads, each of which opens and closes with a spoken label of his own, and how many seconds that takes
CHRISTMAS = '12-15', '01-06'  # a tape made between these days most likely wishes a merry Christmas or a happy New Year somewhere, so it's on around then alone
BY_EAR = {'rfl'}  # but for Radio Free London's, which play more than they talk, and Ireland's last days: of those, just the ones heard to say it, on land.json's list

# Each station: its name, where it was, and the kind of station it was, which says when its tapes are on (plan945.py). One that
# changed has the kinds by the year they end in.
STATIONS = {
    # free radio: rock, oldies and talk, mostly on Sundays, from 1971
    'rfl': ('Radio Free London', 'London', 'free'),
    'thameside': ('Thameside Radio', 'London', 'free'),
    'jackie': ('Radio Jackie', 'London', 'free'),
    'kaleidoscope': ('Radio Kaleidoscope', 'London', 'free'),
    'clockwork': ('Clockwork Wireless', 'London', 'free'),
    'mono': ('London Mono Radio', 'London', 'free'),
    'corina': ('Radio Corina', 'London', 'free'),
    'westessex': ('West Essex Radio', 'Essex', 'free'),
    'acr': ('Alternative Community Radio', 'England', 'free'),
    'emr': ('EMR', 'England', 'free'),
    'sun': ('Sun Radio', 'London', 'free'),
    'translondon': ('Translondon Radio', 'London', 'free'),
    'rlu': ('Radio London Underground', 'London', 'free'),
    'ses': ('South East Sound', 'London', 'free'),
    'andromeda': ('Andromeda Radio', 'Manchester', 'free'),
    'atlantis': ('Radio Atlantis', 'Merseyside', 'free'),
    'city': ('Radio City', 'London', 'free'),
    'enoch': ('Radio Enoch', 'the English Midlands', 'free'),
    'breakfast': ('Breakfast Pirate Radio', 'London', 'free'),
    # soul, jazz-funk and hip-hop
    'invicta': ('Radio Invicta', 'London', 'soul'),
    'jfm': ('JFM', 'London', 'soul'),
    'solar': ('Solar Radio', 'London', 'soul'),
    'starpoint': ('Starpoint Radio', 'London', 'soul'),
    'lwr': ('LWR', 'London', 'soul'),
    'kiss': ('Kiss FM', 'London', 'soul'),
    'powerjam': ('Powerjam 92', 'London', 'soul'),
    'rawb': ('R.A.W. Radio', 'Bristol', 'soul'),
    'ftp': ('FTP Radio', 'Bristol', 'soul'),
    # reggae
    'dbc': ('Dread Broadcasting Corporation', 'London', 'reggae'),
    'jbc': ('JBC', 'London', 'reggae'),
    'unityh': ('Unity FM', 'Huddersfield', 'reggae'),
    'station': ('Station FM', 'London', 'reggae'),
    # Ireland
    'nova': ('Radio Nova', 'Dublin', 'ireland'),
    'sunshineam': ('Sunshine Radio', 'Dublin', 'ireland'),
    'sunshine': ('Sunshine 101', 'Dublin', 'ireland'),
    'q102': ('Q102', 'Dublin', 'ireland'),
    'southcoast': ('South Coast Radio', 'Cork', 'ireland'),
    'eri': ('ERI', 'Cork', 'ireland'),
    'laois': ('Radio Laois', 'County Laois', 'ireland'),
    'metro': ('Metro Radio', 'Dublin', 'ireland'),
    'valleri': ('Radio Valleri', 'Dublin', 'ireland'),
    'power': ('Power FM', 'Dublin', 'ireland'),
    'styc': ('STYC Radio', 'Dublin', 'ireland'),
    'cbc': ('Community Broadcasting Cooperative', 'Dublin', 'ireland'),
    'capitol': ('Capitol Radio', 'Dublin', 'ireland'),
    'glasnevin': ('Glasnevin North Community Radio', 'Dublin', 'ireland'),
    'donnybrook': ('Radio Donnybrook', 'Dublin', 'ireland'),
    'ringsend': ('Radio Ringsend', 'Dublin', 'ireland'),
    'kissm': ('Kiss FM', 'Monaghan', 'ireland'),
    'kits': ('KITS', 'Monaghan', 'ireland'),
    'heartbeat': ('Heartbeat FM', 'Dublin', 'ireland'),
    'bigm': ('Big M Radio', 'Castleblayney', 'ireland'),
    'boyneside': ('Boyneside Radio North', 'Carrickcarnon', 'ireland'),
    'rainbow': ('Rainbow Radio', 'Carrickcarnon', 'ireland'),
    'rnorth': ('Radio North', 'Carndonagh', 'ireland'),
    'rwest': ('Radio West', 'Mullingar', 'ireland'),
    'wabc': ('WABC', 'County Donegal', 'ireland'),
    'wlr': ('WLR', 'Waterford', 'ireland'),
    'zee': ('Zee 103', 'Omeath', 'ireland'),
    'ireland': ('Ireland’s pirates', 'Dublin', 'ireland'),
    # acid house and rave
    'centreforce': ('Centreforce FM', 'London', 'rave'),
    'obsession': ('Obsession FM', 'London', 'rave'),
    'sunrise': ('Sunrise FM', 'London', 'rave'),
    'fantasy': ('Fantasy FM', 'London', 'rave'),
    'friends': ('Friends FM', 'London', 'rave'),
    'dance': ('Dance FM', 'London', 'rave'),
    'lightning': ('Lightning FM', 'London', 'rave'),
    'hardcore': ('Hardcore FM', 'London', 'rave'),
    'greenapple': ('Green Apple', 'London', 'rave'),
    'rave': ('Rave FM', 'London', 'rave'),
    'ravenott': ('Rave FM', 'Nottingham', 'rave'),
    'loveenergy': ('Love Energy', 'Manchester', 'rave'),
    'soulnation': ('Soul Nation', 'Manchester', 'rave'),
    'sting': ('Sting FM', 'Manchester', 'rave'),
    'dreaml': ('Dream FM', 'Leeds', 'rave'),
    'dream107': ('Dream FM', 'Buckinghamshire', 'rave'),
    'trance105': ('Trance FM', 'England', 'rave'),
    'energy': ('Energy FM', 'Weymouth', 'rave'),
    # jungle, and the drum and bass it became
    'kool': ('Kool FM', 'London', {2002: 'jungle', 9999: 'dnb'}),
    'rinse': ('Rinse FM', 'London', {1998: 'jungle', 2002: 'garage', 9999: 'grime'}),
    'rush': ('Weekend Rush', 'London', {1991: 'rave', 9999: 'jungle'}),
    'don': ('Don FM', 'London', 'jungle'),
    'rude': ('Rude FM', 'London', {2004: 'jungle', 9999: 'dnb'}),
    'eruption': ('Eruption FM', 'London', 'jungle'),
    'cyndicut': ('Cyndicut FM', 'London', {2002: 'jungle', 9999: 'dnb'}),
    'format': ('Format FM', 'London', 'jungle'),
    'unity': ('Unity FM', 'Romford', 'jungle'),
    'pressure': ('Pressure FM', 'London', 'jungle'),
    'future': ('Future FM', 'England', 'jungle'),
    'kik': ('Kik FM', 'England', 'jungle'),
    'addiction': ('Addiction FM', 'London', 'jungle'),
    'shadow': ('Shadow FM', 'London', 'jungle'),
    'vision': ('Vision FM', 'London', 'jungle'),
    'visiond': ('Vision FM', 'Dudley', 'dnb'),
    'chillin': ('Chillin’ FM', 'London', {1999: 'jungle', 9999: 'garage'}),
    'flex': ('Flex FM', 'London', 'garage'),
    'freshl': ('Fresh FM', 'Leicester', 'jungle'),
    'pulse': ('Pulse FM', 'London', 'jungle'),
    'ruud': ('Ruud Awakening', 'London', 'jungle'),
    'defection': ('Defection FM', 'England', 'jungle'),
    'destiny': ('Destiny FM', 'Oxford', 'dnb'),
    # garage
    'dejavu': ('Déjà Vu FM', 'London', {2002: 'garage', 9999: 'grime'}),
    'freek': ('Freek FM', 'London', 'garage'),
    'ice': ('Ice FM', 'London', {1993: 'rave', 9999: 'garage'}),
    'magic': ('Majik FM', 'London', 'garage'),
    'mission': ('Mission FM', 'London', 'garage'),
    'upfront': ('Upfront FM', 'London', 'garage'),
    'passion': ('Passion FM', 'London', 'garage'),
    'force': ('Force FM', 'Essex', 'garage'),
    'y2k': ('Y2K FM', 'Essex', 'garage'),
    'shine': ('Shine FM', 'London', 'garage'),
    'taste': ('Taste FM', 'England', 'garage'),
    'trust': ('Trust FM', 'Essex', 'garage'),
    'vybe': ('Vybe FM', 'London', 'garage'),
    'charge': ('Charge FM', 'Essex', 'garage'),
    'delight': ('Delight FM', 'London', 'garage'),
    'flashback': ('Flashback FM', 'London', 'garage'),
    'freedom': ('Freedom FM', 'England', 'garage'),
    'pleasure': ('Pleasure FM', 'England', 'garage'),
    'remedy': ('Remedy FM', 'England', 'garage'),
    'flava': ('Flava FM', 'London', 'garage'),
    # grime, and the dubstep and funky house beside it
    'heat': ('Heat FM', 'London', 'grime'),
    'rawblaze': ('Raw Blaze', 'London', 'grime'),
    'rawuk': ('Raw UK', 'London', 'grime'),
    'freeze': ('Freeze FM', 'London', 'grime'),
    'axe': ('Axe FM', 'London', 'grime'),
    'ontop': ('On Top FM', 'London', 'grime'),
    'manic': ('Manic FM', 'England', 'grime'),
    'major': ('Major FM', 'England', 'grime'),
    'lush': ('Lush FM', 'England', 'grime'),
    'silkcity': ('Silk City', 'London', 'grime'),
    'silk': ('Silk FM', 'England', 'grime'),
    'mystic': ('Mystic FM', 'England', 'grime'),
    'utz': ('UTZ FM', 'England', 'grime'),
    'blazin': ('Blazin’ FM', 'London', 'grime'),
    'live': ('Live FM', 'London', 'grime'),
    # some of those still at it
    'pointblank': ('Point Blank FM', 'London', 'now'),
    'select': ('Select UK', 'London', 'now'),
    'origin': ('Origin UK', 'London', 'now'),
    'visionuk': ('Vision Radio UK', 'London', 'now'),
    'citylock': ('CityLock Radio', 'London', 'now'),
    'digitalsoul': ('Digital Soul Radio', 'London', 'now'),
    'londonswax': ('London’s Wax', 'London', 'now'),
    'sdance': ('S-Dance', 'London', 'now'),
}


def kind(station, day):
    """What kind of station one was on a day (YYYY, longer, or "1990s"): free, soul, reggae, ireland, rave, jungle, dnb, garage,
    grime or now. A tape without its year is taken for one of its station's last."""
    k = STATIONS[station][2]
    return k if isinstance(k, str) else next(what for until, what in k.items() if int(day[:4] or 9998) <= until)


def listed():
    """The list as it's kept (land.json)."""
    with open(os.path.join(HERE, 'land.json'), encoding='utf-8') as f:
        return json.load(f)


def lengths():
    """How long each recording is, in seconds, by 'item/file'."""
    return {f'{ident}/{name}': secs for ident, name, secs, *_ in listed()['tapes']}


def measured(pool='talk_fm945'):
    """How long each recording really is, in seconds, and how much of that is silence at its end, by 'item/file', for those
    that have been measured for loudness. The Archive guesses at the length of one that doesn't give its own."""
    with open(os.path.join(HERE, '..', '..', 'catalog', 'measurements.json'), encoding='utf-8') as f:
        return {f"{x['id']}/{x['f']}": (x['dur'], x['tail_silent']) for x in json.load(f)['files'] if x.get('pool') == pool and x.get('dur')}


def tapes():
    """Every tape, as plan945.py and build.py take them: its station and kind, its day and hour (seconds after midnight in
    London, None where nothing gives it), who's on it, the stretches of its recordings with something on them, how long they
    last, the tapes that share a stretch with it, and whether it's one for Christmas and New Year's. A program that came in
    several parts is one tape."""
    kept, dead, out, of = listed(), shows.quiet(), [], {}
    for ident, name, secs, st, day, at, title, *part in kept['tapes']:
        what = kind(st, day)
        if day.endswith('s'):  # only its decade is known
            day, title = '', f'{title} ({day})'
        head, tail = LABEL[1:] if ident.startswith(LABEL[0]) else (0, 0)
        part, last, parts = part[0] if part else 0, out[-1] if out else {}, shows.sounding(ident, name, secs - tail, dead, head)
        if part > 1 and (last['part'], last['st'], last['day'], last['t']) == (part - 1, st, day, title) and shows.lasts(last['parts'] + parts) <= LONGEST:
            last['parts'] += parts
            last['part'] = part
        else:
            on = int(at[:2]) * 3600 + int(at[3:]) * 60 if at else None
            festive = len(day) == 10 and not CHRISTMAS[1] < day[5:] < CHRISTMAS[0] and what != 'ireland' and st not in BY_EAR
            out.append({'st': st, 'kind': what, 'day': day, 'on': on, 't': title, 'parts': parts, 'part': part, 'twins': set(), 'festive': festive})
        of[f'{ident}/{name}'] = out[-1]
    for x in out:
        x['d'], x['key'] = shows.lasts(x['parts']), '/'.join(x['parts'][0][:2])
    for a, b in kept['twins']:
        of[a]['twins'].add(of[b]['key'])
        of[b]['twins'].add(of[a]['key'])
    for a in kept['festive']:
        of[a]['festive'] = True
    return [x for x in out if x['d'] >= SHORTEST]


def true(path, pool):
    """Ends each tape of a list (this one's, or america.py's) that's been measured where its sound does. Where a program is over
    sooner, quiet.json has what comes after it."""
    real, changed = measured(pool), 0
    with open(path, encoding='utf-8') as f:
        text = f.read()
    for row in json.loads(text)['tapes']:
        secs, silent = real.get('/'.join(row[:2]), (row[2], 0))
        ends = math.ceil(secs - silent + .5) if silent > 1 and not row[0].startswith(LABEL[0]) else math.floor(secs)
        if abs(ends - row[2]) > 2:
            was, now = (json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in (row, [*row[:2], ends, *row[3:]]))
            assert text.count(was) == 1, was
            text, changed = text.replace(was, now), changed + 1
            print(f'{row[2]:6} -> {ends:5}  {row[1]}')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print(changed, 'lengths put right')


if __name__ == '__main__':
    true(os.path.join(HERE, 'land.json'), 'talk_fm945')
