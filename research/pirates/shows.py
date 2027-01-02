# SPDX-License-Identifier: MPL-2.0
"""87.9's shows: Pirate Cat Radio's last year, show by show with the hours each kept, and the other pirates of the FM band
that share the station with it, read from their files' names.

Pirate Cat Radio of San Francisco recorded itself through its last year, 7 March 2010 to 16 February 2011: an item a show,
a file a broadcast, named by its day ("PunkPrescription-20110105.mp3"), each as long as its hours and ten seconds. The hours
aren't in most of the names. HOURS has them, as the shows' own DJs give them on the air; the items' descriptions, written
later, are sometimes an hour or two out. A show nobody gives the hour of took over from one that ended the week before, at the
same hour: Pigs to the Blotter from the Brood of the Mau Mau, then from the Show With No Name. The file's day is right where
the show's name isn't: "Wednesday6to8AM" was on on Tuesdays.

The others: Boulder's Green Light Radio, Santa Cruz's and Olympia's free radio, Austin's KAOS, and Pirate Cat's own earlier
years on 87.9. OTHERS says how each show's files are named, which day of the week it was on, and the hours that suit it.
Nothing is left out for what is said on it (the owner, 27 Dec 2026). The rest of the country's are in america.py.

Read by plan879.py and build.py, from the items amfm.py read whole (research/library/pirates_whole_*.json.gz).
"""
import datetime
import json
import os
import re

import ships

CAT = 'pirate-cat-radio-'
SHORTEST = 1500  # seconds: a shorter recording of a show isn't the show
LEAST = 60  # and a shorter stretch between two of dead air isn't kept
QUIET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quiet.json')

# Where each show is from: its station, and where that was
SOURCES = {
    'cat': ('Pirate Cat Radio', 'San Francisco'),
    'glr': ('Green Light Radio', 'Boulder, Colorado'),
    'kbfr': ('Boulder Free Radio', 'Colorado'),
    'frsc': ('Free Radio Santa Cruz', 'California'),
    'kaos': ('KAOS Radio', 'Austin, Texas'),
    'olympia': ('Free Radio Olympia', 'Washington'),
}

# Pirate Cat's shows: (what it's called, the hour it was on, by San Francisco's clock). Where a show moved, the hour is by the
# day of the week it was on (0 is Monday).
HOURS = {
    'pcrnewsmonday': ('Pirate Cat Radio News', 6), 'pcrnewswednesday': ('Pirate Cat Radio News', 6), 'pcrnewsfriday': ('Pirate Cat Radio News', 6),
    'thisistheweekthatis': ('This Is the Week That Is', 8), 'shotinthearm': ('Shot in the Arm', 10), 'voodooidol': ('Brood of the Mau Mau', 14),
    'pcrinternsmonday': ('The Pirate Cat interns', 0), 'pcrinternstuesday': ('The Pirate Cat interns', 0), 'pcrinternsthursday': ('The Pirate Cat interns', 0), 'pcrinternsfriday': ('The Pirate Cat interns', 0),
    'pigstotheblotter': ('Pigs to the Blotter', {0: 14, 2: 20}), 'notesfromtheunderground': ('Notes From the Underground', 16), 'tinyantenna': ('Tiny Antenna', 18),
    'thejivehive': ('The Jive Hive', 22), 'postpunk': ('Post-Punk for Post-Punks', 22), 'mrzip': ('The Post Modern Post', 22),
    'tuesday6to8am': ('Tuesday, 6 to 8 AM', 6), 'wednesday6to8am': ('Tuesday, 6 to 8 AM', 6), 'thepregameritual': ('The Pregame Ritual', 6), 'tuesday12to2pm': ('Tuesday, noon to 2 PM', 12),
    'tuesday2to4pm': ('Tuesday, 2 to 4 PM', 14), 'unicornuniverse': ('Unicorn Universe', 14), 'setuppunch': ('Set Up Punch', 16), 'tuesday4to6pm': ('Tuesday, 4 to 6 PM', 16),
    'tuesday6to8pm': ('Tuesday, 6 to 8 PM', 18), 'neat': ('Neat Neat Noise', 18), 'noise': ('Neat Neat Noise', 18), 'thefuzzandthefog': ('The Fuzz and the Fog', 18),
    'nocturna': ('Nocturna', 0), 'wednesday12to2am': ('Wednesday, midnight to 2 AM', 0), 'morningwood': ('The Morning Wood', 8), 'wednesday8to10am': ('Wednesday, 8 to 10 AM', 8), 'passerby': ('The Passerby', 10),
    'punkprescription': ('Punk Prescription', 14), 'wednesday6to8pm': ('Wednesday, 6 to 8 PM', 18), 'starbuck': ('Starbuck', 18), 'showwithnoname': ('The Show With No Name', 20), 'wednesday10to12pm': ('Wednesday, 10 PM to midnight', 22),
    'thursday6to8am': ('Thursday, 6 to 8 AM', 6), 'prettygoodnotmuch': ('Pretty Good Not Much', 8), 'thursday10to12am': ('Thursday, 10 PM to midnight', 22), 'thursday2to4pm': ('Thursday, 2 to 4 PM', 14), 'thewaitingroom': ('The Waiting Room', 14),
    'scooterstalin': ('Opiates for the Masses', 14), 'soundsfromthestreet': ('Sounds From the Street', 16), 'thursday10to12pm': ('Thursday, 10 PM to midnight', 22), 'spacesinbetween': ('Spaces In Between', 22),
    'theleaguesf': ('The League of Pissed Off Voters', 18), 'pixiesbordello': ('Pixie’s Bordello', 20),
    'psionic': ('Psionic Dehiscence', 0), 'stranger': ('Stranger in a Strange Land', 2), 'saturday12to2pm': ('Saturday, noon to 2 PM', 12), 'saturday2to4pm': ('Saturday, 2 to 4 PM', 14),
    'torrentialdissonance': ('Torrential Dissonance', 16), 'torrentialdissonance2': ('Torrential Dissonance', 18), 'torrentialdissonance3': ('Torrential Dissonance', 18),
    'saturday8to10pm': ('Saturday, 8 to 10 PM', 20), 'sanguine': ('Sanguine Soul', {5: 20, 6: 15}), 'saturday10to12pm': ('Saturday, 10 PM to midnight', 22),
    'sunday12to2am': ('Sunday, midnight to 2 AM', 0), 'welcometolalaland': ('Welcome to La La Land', 8), 'officehours': ('Office Hours', 9), 'sunday9to11am': ('Sunday, 9 to 11 AM', 9), 'radiogravy': ('Radio Gravy', 8),
    'sunday10to11am': ('Sunday, 10 to 11 AM', 10), 'sunday11to1pm': ('Sunday, 11 AM to 1 PM', 11), 'thephonographicfunhouse': ('The Phonographic Funhouse', 11), 'newmusicshowcase': ('New Music Showcase', None),
    'soundbites': ('Sound Bites', 15), 'sunday3to5pm': ('Sunday, 3 to 5 PM', 15), 'progressiveprogressions': ('Progressive Progressions', 17), 'sunday5to6pm': ('Sunday, 5 to 6 PM', 17), 'technoforscience': ('Techno for Science', 17),
    'telepathicopera': ('Telepathic Opera', 18), 'nocturnavolume2': ('Nocturna, Volume 2', 20),
}

# A show that moved: its hour from a day on. Torrential Dissonance ran from 4 to 8 PM until it had two hours more, from 2 PM.
MOVED = {'torrentialdissonance': (datetime.date(2010, 5, 29), 14), 'torrentialdissonance2': (datetime.date(2010, 5, 29), 16)}

# Where nothing gives a show's hour, those that are free on its day and likely for it
LIKELY = {'newmusicshowcase': (22, 6, 4)}


def quiet():
    """The recordings with dead air on them, and from which second to which: {'item/file': [[from, to], ...]} (quiet.py)."""
    with open(QUIET, encoding='utf-8') as f:
        kept = json.load(f)
    return {k: sorted(kept['hum'].get(k, []) + kept['dead'].get(k, [])) for k in {**kept['hum'], **kept['dead']}}


def sounding(ident, name, secs, dead, start=0):
    """The stretches of a recording with something on them, from a start in it to `secs`: [[item, file, from, to], ...]."""
    out, t = [], start
    for a, z in [*dead.get(f'{ident}/{name}', []), [secs, secs]]:
        if min(a, secs) - t >= LEAST or not out and a >= secs > t:
            out.append([ident, name, t, min(a, secs)])
        t = max(t, min(z, secs))
    return out


def cat():
    """Pirate Cat Radio's last year: a broadcast each, with its day and its hour (None where nothing has said it yet), and
    the stretches of its recording with something on them. A computer made the recordings at the shows' hours, whether or not
    anybody was on the air: one with less than SHORTEST left is left out."""
    out, dead, fixed = [], quiet(), ships.fixes('shows')
    for ident, item in sorted(ships.whole().items()):
        show = ident[len(CAT):]
        if not ident.startswith(CAT) or show not in HOURS:
            continue
        title, hour = HOURS[show]
        for name, secs, _, private in item['files']:
            m = re.search(r'-(20\d\d)(\d\d)(\d\d)\.mp3$', name)
            if private or secs < SHORTEST or not m:
                continue
            day, parts = datetime.date(*map(int, m.groups())), sounding(ident, name, secs, dead)
            on = MOVED[show][1] if show in MOVED and day >= MOVED[show][0] else hour.get(day.weekday()) if isinstance(hour, dict) else hour
            if lasts(parts) >= SHORTEST:
                out.append({'src': 'cat', 'show': show, 't': fixed.get(f'{ident}/{name}', {}).get('title', title), 'day': day.isoformat(), 'on': on, 'parts': parts, 'd': lasts(parts), 'secs': secs})
    return sorted(out, key=lambda x: (x['day'], x['on'] if x['on'] is not None else 99, x['show']))


MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
NAMED = [(re.compile(p, re.I), order) for p, order in (
    (r'(20[01]\d)[-_. ]([01]?\d)[-_. ]([0-3]?\d)(?!\d)', 'ymd'), (r'(20[01]\d)([01]\d)([0-3]\d)(?!\d)', 'ymd'), (r'(?<!\d)([01]?\d)[-_. ]([0-3]?\d)[-_. ](20[01]\d)(?!\d)', 'mdy'), (r'(?<!\d)([01]?\d)[-_. ]([0-3]?\d)[-_. ]([01]\d)(?!\d)', 'mdy'),
    (r'(?<!\d)([01]\d)([0-3]\d)(20[01]\d|[01]\d)(?!\d)', 'mdy'), (r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[ _.-]*(\d{1,2})[a-z]*[ _.,-]*(20[01]\d)', 'bdy'), (r'(0\d)(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)(\d\d)(?!\d)', 'ybd'))]


def dated(name):
    """The day an American name gives, month first, or None."""
    for pattern, order in NAMED:
        if (m := pattern.search(name)):
            part = {k: m.group(n + 1).lower() for n, k in enumerate(order)}
            month = int(part['m']) if 'm' in part else MONTHS.index(part['b'][:3]) + 1
            try:
                return datetime.date(int(part['y']) % 2000 + 2000, month, int(part['d']))
            except ValueError:
                pass
    return None


NIGHT, EVENING, LATE, MORNING, DAY, ANY = range(0, 6), range(18, 24), (22, 23, 0, 1, 2, 3, 4, 5), range(6, 12), range(9, 18), range(24)
# The other shows: the items they're in and the files that are the show, what it's called, its station, the hours that suit it,
# and the day of the week it was on, for files that don't say. A show in several files is one broadcast where `whole` finds the
# same letters in their names. Later rows only get what earlier ones left.
OTHERS = [
    # Pirate Cat's own years on 87.9
    (r'stranger_mutiny_radio', r'(?:StrangerInAStrangeLand-(?:2008|2009|20100[123])|MassDebate|LongPlaya|Psionic-2008)', 'Stranger in a Strange Land', 'cat', NIGHT, 5, None),
    (r'BaghdadByTheBay', r'Baghdad[-_](?:\d\d_\d\d_09|2009)', 'Baghdad by the Bay', 'cat', EVENING, 3, None),
    (r'RushHourOnTheEventHorizon06', r'.', 'Rush Hour on the Event Horizon', 'cat', range(15, 20), 0, None),
    (r'PirateCatRadio-theBlurtAndErnoShow', r'.', 'The Blurt and Erno Show', 'cat', LATE, None, r'^'),
    (r'SfLeagueOfPissedOffVotersRadio', r'.', 'The League of Pissed Off Voters', 'cat', DAY, 4, None),
    # Boulder
    (r'Rocky_Flats_Presents', r'.', 'Rocky Flats Presents', 'glr', EVENING, 1, None),
    (r'noxslanding_kglrfm|NoxLanding(?:12-2-09|7-22-09)', r'.', 'Nox’s Landing', 'glr', LATE, None, None),
    (r'Soundmanbackstagekglrfm', r'(?!.*Drop)', 'Backstage With the Soundman', 'glr', EVENING, 3, None),
    (r'saturdaynightspecial_kglrfm', r'.', 'Saturday Night Special', 'glr', EVENING, 5, None),
    (r'Qball_and_Sox_Show_kglrfm', r'.', 'Qball and Sox', 'glr', MORNING, 5, None),
    (r'Cannaculture', r'.', 'Canna-Culture', 'glr', DAY, 2, None),
    (r'dotshow', r'.*(?:dot|show)', 'Dot’s Diner', 'glr', DAY, 5, None),
    (r'PaganDemons_kglrfm', r'Pagan', 'Pagan Demons', 'glr', LATE, None, None),
    (r'P\.O\.L\.Radio', r'.', 'P.O.L. Radio', 'glr', LATE, None, None),
    (r'STC_Box_of_Rock_kglrfm', r'.*SNS', 'Saturday Night Special', 'glr', EVENING, 5, None),
    (r'STC_Box_of_Rock_kglrfm|STC_covers', r'(?!Another)', 'S.T.C.’s Box of Rock', 'glr', DAY, None, None),
    (r'2014.*BoxOfRock', r'.', 'S.T.C.’s Box of Rock', 'kbfr', EVENING, 5, None),
    (r'TheFrameGame', r'(?!.*INTRO)', 'The Frame Game', 'glr', range(12, 24), None, None),
    (r'OneMoreSaturdayAfternoon_kglr', r'OMSA|One More', 'One More Saturday Afternoon', 'glr', DAY, 5, None),
    (r'Hairs_House_KGLRFM', r'HairHouse', 'Hair’s House', 'glr', LATE, None, None),
    (r'(?i)(?:the)?network(?!First)', r'.', 'The Network', 'glr', EVENING, 6, None),
    (r'(?i)anything_goes', r'.', 'Anything Goes', 'glr', EVENING, 6, None),
    (r'cylahseastershow', r'.', 'Cylah’s Easter Show', 'glr', DAY, 6, None),
    (r'LotusAndRocky|RockyAndLotus', r'.', 'Lotus and Rocky, live', 'glr', EVENING, 4, None),
    (r'kglrsoundtracksundays', r'(?!The Hobbit|12 Monkeys Mashup2)', 'Soundtrack Sundays', 'glr', DAY, 6, r'12 Monkeys|Blazing|[Bb]oondock|FightClub|Oh Brother|Spawn|Lebowski'),
    (r'kglrfm_local_recordings', r'(?:Big Love|Elana Brody - live|Eric Michelson|RogueSoundTues|Summa live|Harold Liller|Wandering Monks|the mthds live|signal live)', 'Bands in the studio', 'glr', DAY, None, r'the mthds'),
    # Santa Cruz
    (r'(?i)NightRide-', r'.', 'Night Ride', 'frsc', (*range(18, 24), *range(0, 6)), 6, r'^'),
    (r'(?i)MindsEar\d', r'.', 'The Mind’s Ear', 'frsc', LATE, None, None),
    (r'(?i)OtherSideOfTheTracks|DavidLynchSoundtracks|SpyFilmSamples|FolkHorror|ThereminsInFilm', r'.', 'Other Side of the Tracks', 'frsc', EVENING, None, None),
    (r'EarthFirstRadio', r'.', 'Earth First! Radio', 'frsc', DAY, 3, None),
    # Olympia
    (r'(?i)0707TheRogueUnit|the-?rogue-?unit', r'.', 'The Rogue Unit', 'olympia', LATE, None, r'^'),
]
SAME = 90  # seconds: two files of one show and day this near in length are the same broadcast, posted twice
# A show made for a holiday waits for it, and a last show for its day: what its name says, the days of the year that one made on
# them is taken to be about it, and the days it can be on
HOLIDAYS = [(re.compile(p, re.I), made, on) for p, made, on in (
    (r'hallow', ((10, 28), (10, 31)), ((10, 25), (11, 1))), (r'thanksgiv', ((11, 22), (11, 28)), ((11, 20), (11, 28))),
    (r'x-?mas|christmas|stockingful', ((12, 14), (12, 25)), ((12, 10), (12, 26))), (r'new.?year', ((12, 26), (1, 1)), ((12, 26), (1, 3))),
    (r'jul(?:y|)\D?4(?:th)?(?!\d)|fourth of july|KAOS7409', ((7, 2), (7, 5)), ((7, 1), (7, 7))), (r'final show', None, ((10, 15), (10, 29))))]


EASTER = re.compile(r'easter(?!n)', re.I)  # and one named for Easter waits for it


def easter(year):
    """Easter Sunday of a year, by the Gregorian rule, as research/easter/find.py has it."""
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    n = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    month, day = divmod(h + n - 7 * ((a + 11 * h + 22 * n) // 451) + 114, 31)
    return datetime.date(year, month, day + 1)


def made(x):
    """The day a broadcast was made, or None where no more than its month or its year is known."""
    return datetime.date.fromisoformat(x['day']) if len(x['day']) == 10 else None


def letters(title):
    return re.sub(r'\W|_', '', title.lower())


def within(day, days):
    """Whether a day of the year, (month, day), is one of a run of them, which may go over the new year."""
    first, last = days
    return first <= day <= last if first <= last else day >= first or day <= last


def waits(x):
    """The days of the year a show is kept for, ((month, day), (month, day)), or None. Of the country's other pirates
    (america.py) only what is called after a holiday is: WSQT's news of 20 December isn't about Christmas."""
    own = not x.get('listed')
    words = ' '.join([x['t'], *(f'{p[0]} {p[1]}' for p in x['parts'][:3] if own)])
    day = (made(x).month, made(x).day) if own and made(x) else None
    return next((on for p, _, on in HOLIDAYS if p.search(words)), None) or next((on for _, days, on in HOLIDAYS if day and days and within(day, days)), None)


def lasts(parts):
    return sum(p[3] - p[2] for p in parts)


def others():
    """The other shows' broadcasts, once each: like Pirate Cat's, with the hours that suit them ('suits') and, where it's
    known, the day of the week they were on ('wd'), and 'own' for one whose name says the day."""
    taken, out, dead = set(), [], quiet()
    for items, files, title, source, suits, weekday, whole in OTHERS:
        for ident, item in sorted(ships.whole().items()):
            if not re.match(items, ident):
                continue
            named, groups = dated(item['title']) or dated(re.sub(r'(?<=[a-z])(?=\d)|(?<=\d)(?=[A-Z])', ' ', ident)), {}
            for name, secs, _, private in item['files']:
                base = name.split('/')[-1]
                if private or f'{ident}/{name}' in taken or not re.match(files, base):
                    continue
                taken.add(f'{ident}/{name}')
                m = re.search(whole, base) if whole else None
                key = m.group(0).lower() if m else base
                if not any(b == base and abs(d - secs) < 5 for b, d, _ in groups.get(key, [])):  # some are there twice, in two folders
                    groups.setdefault(key, []).append((base, secs, sounding(ident, name, secs, dead)))
            for parts in ([p for _, _, stretches in files_ for p in stretches] for files_ in groups.values()):
                if not parts:
                    continue
                day = dated(parts[0][1].split('/')[-1]) or (named if len(groups) == 1 or whole else None)
                out.append({'src': source, 'show': re.sub(r'\W', '', title.lower()), 't': title, 'day': day.isoformat() if day else '', 'wd': weekday if weekday is not None and re.search('Saturday|Sunday', title) else day.weekday() if day else weekday, 'suits': tuple(suits), 'parts': parts, 'd': lasts(parts), 'own': re.search('Saturday|Sunday', title) is not None})
    kept = {}
    for x in out:
        if x['d'] < SHORTEST:
            continue
        twin = next((y for y in kept.get(x['show'], []) if abs(y['d'] - x['d']) <= SAME and (y['day'] == x['day'] and x['day'] or file(y) == file(x))), None)
        if twin is None:
            kept.setdefault(x['show'], []).append(x)
        elif not twin['day'] and x['day']:
            twin.update(x)
    return [x for shown in kept.values() for x in shown]


def file(x):
    return letters(x['parts'][0][1].split('/')[-1])


# The sessions whose names don't come out right from their uploads' titles
BANDS = {
    '': 'Interviews from the Old Settler’s Music Festival, 2009',
    'Clyde & Clems Whiskey Business': 'Clyde & Clem’s Whiskey Business',
    'Down Here Band 1-1-08': 'Down Here Band',
    'Fat Man and Little Boy:The Atomic Duo': 'Fat Man and Little Boy: the Atomic Duo',
    'JAH ROOTS - Live In Austin': 'Jah Roots',
    'Mike and The Moonpies': 'Mike & The Moonpies',
    'Smooth & Demented-The Early': 'Smooth & Demented: the early recordings',
    'Sons of Perdition-live from Hole in the Wall': 'Sons of Perdition, live from the Hole in the Wall',
    'South Austin Jug Band 2008': 'South Austin Jug Band',
    'The Down Here Band': 'Down Here Band',
}


def sessions():
    """The bands who played for Austin's KAOS while it was on 95.9 FM, until the FCC took its transmitter on 28 October 2010:
    a session each, its songs in the order they were played. Each fills what a show leaves of its hours."""
    out = []
    for ident, item in sorted(ships.whole().items()):
        if not re.search(r'(?i)kaos', ident + item['title']) or not item['uploaded'] or item['uploaded'] >= '2010-10-28' or 'pirate-cat' in ident:
            continue
        parts = [[ident, name, 0, secs] for name, secs, _, private in item['files'] if not private and secs >= 20]
        if not parts:
            continue
        band = re.sub(r'\s*(?:\.\.\.|-|–|:)?\s*\(?\b(?:l+ive|interview\w*)?\s*(?:on|from|at|for)?\s*(?:free radio )?KAOS\b.*$', '', item['title'], flags=re.I).strip(' -.…')
        out.append({'src': 'kaos', 'show': 'kaossessions', 't': BANDS.get(band, band).replace("'", '’'), 'day': '', 'posted': item['uploaded'], 'wd': None, 'suits': tuple(ANY), 'parts': parts, 'd': lasts(parts)})
    return out
