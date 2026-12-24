#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""6925's library, step 2: from details.json.gz (details.py), the station's catalog, catalog/numbers.json, and the
list for review, curate.md.

Matt's picks (1 Dec 2026): pirate shows with numbers stations between them, and the extras: other numbers
recordings, shortwave oddities, Sealord's pirate studio recordings and the 1960s British offshore stations.

Programs (p), each an Archive item's files, by group (g):
  n  North American shortwave pirates heard off the air: listeners' recordings, 15 minutes to 3 hours
  s  Sealord's studio recordings: the shows as the pirates made them
  o  the stations' own recordings: the shows as the pirates put them on the air, from their own copies (Kracker Radio's
     archive, Captain Ganja's, Radio Azteca's, Kirk Trummel's collections and others; Matt, 2 Dec)
  u  1960s British offshore stations (Radio Caroline, Radio London, Radio 390 and the rest), heard off the air
Fills (f), what plays between programs, by kind (k):
  num  numbers stations: The Conet Project (Irdial-Discs), and listeners' recordings of others, picked by hand (NUMBERS)
  odd  other signals heard on the band: fishermen, utility and military voice, data, the unidentified
A program's entry is "file|seconds|station|line": line, what the page shows under the station's name (the frequency,
mode, date and time it was heard). A fill's is "file|seconds|title|line".
Held (held.json): stations and recordings that don't air. Matt's rule (2 Dec): offensive content airs, for
authenticity, under a warning; what's held is decided case by case, by Matt, once he has listened, and what he clears
is listed under "cleared". A screen of names and titles for slurs runs on a private term list (SCREEN, outside the
repository: ~/screen/6925.txt, or ND_SCREEN); what it holds is listed in held.json by identifier and file only, until
Matt decides. Without the list the script stops, unless it is run with --no-screen, which builds without screening
(what held.json already holds stays held); curate.md says which it was.

  python3 research/numbers/curate.py [--no-screen]
  python3 research/numbers/curate.py --list      the measuring machines' list of files (no screen needed)
"""
import argparse, gzip, hashlib, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from airchecks import keep_order, parse, same_show, tidy_station  # noqa: E402

MIN, MAX = 15 * 60, 3 * 3600  # a program
# Each station under one name (stations.json, audit T2): a show filed under a listener's spelling plays under the
# station's name, and holds match on that name.
_SJ = json.load(open(os.path.join(HERE, 'stations.json'), encoding='utf-8'))
STATION = {v: k for k, vs in _SJ['names'].items() for v in vs}
TITLE = _SJ.get('titles', {})  # a show's title caught up in a spelling: it goes to the line under the station's name
canon = lambda st: STATION.get(st, st)
FMIN, FMAX = 8, 600           # a fill
SW = (2300, 30000)            # kHz
PIRATE_BAND = (6800, 7000)    # the North American pirates' home, 43 meters
SCREEN = os.environ.get('ND_SCREEN', os.path.expanduser('~/screen/6925.txt'))
# The station's first schedule week, from the station table (src/stations.json; tools/ndlib.py numbers_crate)
START = next(s['start'] for s in json.load(open(os.path.join(ROOT, 'src', 'stations.json'), encoding='utf-8'))['stations'] if s['key'] == 'numbers')

# Uploaders are known by a hash of their address (research/scrub.py, audit S2): the repository is public.
# Listeners whose uploads are shortwave pirates heard off the air (their other uploads are sorted by what each file is)
SEALORD = ['ShortwavePirateRadio', 'ShortwavePirateRadioCont', 'Httparchive.orgdetailsShortwavePirateRadioCont2']
SEALORD_ODD = ['ShortwaveOddsSodsTransmissions', 'ShortwaveOddsSodsTransmissions2']
SEALORD_STUDIO = 'shortwave-pirate-radio-studio-recordings'
OFF_AIR = {'sha256:019717aae5b1', 'sha256:141144caa796', 'sha256:150f4e357b67', 'sha256:19d0f468bc1e', 'sha256:23b66c56b960', 'sha256:25a8f05c4ac9',
           'sha256:29fcb8f13d4b', 'sha256:5b75e39f09f1', 'sha256:5b943c886ab2', 'sha256:62045beec4bd', 'sha256:62f1d04ade40', 'sha256:82c0bb11ce40',
           'sha256:93b093090d42', 'sha256:96338d31bb44', 'sha256:b27649acddc1', 'sha256:bb5b4ead0ed5', 'sha256:c8e777e6a8ba', 'sha256:caf814afb659',
           'sha256:ccfa8c7e1a60', 'sha256:de4b5dc7dcb8', 'sha256:e7df2dc6f778'}
RAGNAR = ['2006OffAirPirates', '2007_Off_Air_Pirates_B', '2008offairpiraterecordings', '2010OffAirPirateRecordings', 'Pirate_Radio_Recordings_2007',
          'OffAirPirateRadioRecordings2007']
NASP = ['north-american-shortwave-pirates-v1', 'naspv2', 'naspv3']
CANKLECAT = ['CanklecatsShortwavePirateRadioCollection']  # a Texas listener's: all of it shortwave pirates, not all of it named with a frequency
# Not pirates, though filed with them: licensed shortwave stations and their shows about pirates, and broadcasters heard as DX
NOT_PIRATE = re.compile(r"pirate'?s cove|wbcq|timtron|radio clandestine|allan weiner worldwide|el prado|religious speech|golden instrumentals|"
                        r'radio miami|radio havana|voice of america|\bnhk\b|wwvh?\b|\bwrmi\b|china radio|\bcnr\b|kbs world|radio romania|voice of korea', re.I)
ODD = re.compile(r'pesk|fisher|utility|\bnet\b|military|\busaf\b|\beam\b|\bdata\b|\bfsk\b|\bsstv\b|\bft8\b|beacon|marker|jamm|buzzer|carrier|\bcw\b|morse|'
                 r'radar|over.?the.?horizon|\bhfgcs\b|skyking|aero|volmet|meteo|digital|\brtty\b|slider|croak|oddity|phonetics|tones?\b|unid_cw', re.I)
NUM = re.compile(r'number|\bhm ?0?1\b|\buvb|\bmdzhb\b|\b[esvmg]\s?0?\d\d?[a-z]?\b.*station|poacher|rhapsody|cherry ripe', re.I)

# 1960s British offshore stations: a keyword, and the name the page gives it (first match wins)
OFFSHORE = [(r'caroline\s*north', 'Radio Caroline North'), (r'caroline\s*south', 'Radio Caroline South'), (r'caroline\s*int', 'Radio Caroline International'),
            (r'caroline|\bcar\s?\d|spector', 'Radio Caroline'), (r'radio london|\blondon\b|\bbig l\b|perfumed garden|john peel', 'Radio London'),
            (r'\b390\b', 'Radio 390'), (r'\b270\b', 'Radio 270'), (r'\b355\b', 'Radio 355'), (r'radio city|\bcity\b', 'Radio City'),
            (r'scotland', 'Radio Scotland'), (r'swinging radio england|radio england|\bengland\b|\bsre\b', 'Swinging Radio England'),
            (r'britain', 'Britain Radio'), (r'essex', 'Radio Essex'), (r'sutch', 'Radio Sutch'), (r'invicta', 'Radio Invicta'),
            (r'\bking\b', 'KING Radio'), (r'atlanta', 'Radio Atlanta')]
NOT_BRITISH = re.compile(r'veronica|noordzee|rem eiland|dolfijn|\b227\b|\bsyd\b|mercur|radio nord\b|laser|voice of peace|\bbbc\b|hendrix|royal albert|'
                         r'pirate years|swinging 60|flashback|compilation|montage|tribute|years with|oldies|special with|jim.s diner|devlin|'
                         r'radio daze|retro ?radio|beatles|interview|story|promos|ads and promos|commercial', re.I)
OFFSHORE_FROM = {'sha256:03ec66b770ec', 'sha256:42a8cd12c96b', 'sha256:441a145a5dd9', 'sha256:47314479a2b5', 'sha256:48b6552c233d',
                 'sha256:54d1c89dc4cd', 'sha256:7c6b1a97fdb1', 'sha256:983a7acfff7c', 'sha256:d1414d3a5ff0', 'sha256:d214778af7dd',
                 'sha256:d5d5668df386'}

# The stations' own recordings (Matt, 2 Dec: "include on-air recordings"): the shows as the pirates put them on the air,
# from their own copies rather than a listener's receiver. Shortwave pirates' archives only, their stations mostly heard
# off the air in the library above too (an FM pirate's show in one, by its frequency, stays out). Archive item: the station its files are, or None where
# each file's name gives its own. In this order: a station's own archive first, so a copy also in a collection is the one
# left out as a duplicate.
OWN = {'kracker-radio': 'Kracker Radio', 'the-captains-bags': None, '14march1995radio-azteca': 'Radio Azteca',
       'WkndStudioArchive': 'WKND', 'WBNY2010': 'WBNY', 'VoiceOfNextThursday': 'Voice of Next Thursday', 'NorthwoodsRadio': 'Northwoods Radio',
       'voiceofcommunism': 'Voice of Communism', 'kirktrummelcollection': None, 'kirktrummelpiratearchivev1': None}
# Not here, though filed with the pirates: Wonderland's shows (WESU, a licensed college station in Middletown), and the
# 1970-71 airchecks of WKOV and WSEX, Yonkers pirates on AM 1615 and FM, not shortwave.
OWN_FROM = {'sha256:50e7281b29de'}  # a maildrop's uploads of pirates' studio audio: an item a show, its title the station
TODD = 'sha256:019717aae5b1'  # a listener whose titles begin "Pirate radio:"
# Where an archive holds several stations' shows, the one a file's name gives (first match wins; None: the match, in capitals)
OWN_STATION = [(r'\brji\b|jamba', 'Radio Jamba International'), (r'\b([wkcx]bzo)\b', None), (r'mike gaukin', 'Voice of Mike Gaukin'),
               (r'\bwpmr\b', 'WPMR'), (r'\bkraq\b', 'KRAQ'), (r'fat pig', 'Fat Pig Radio'), (r'alter ego', 'Voice of the Alter Ego'),
               (r'angry drill', 'Voice of the Angry Drill'), (r'radio free stubby', 'Radio Free Stubby'),
               (r'^rfe\b|free euphoria', 'Radio Free Euphoria'), (r'^votrm\b|maharishi', 'Voice of the Runaway Maharishi'),
               (r'^(6ycat|wpup|xbzo)\b', None), (r'microdot', 'Microdot Radio'), (r'gnob', 'Gnob Radio'), (r'^ganja\b', 'Captain Ganja'),
               (r'influenza', 'Voice of Influenza'), (r'^msr\b|mystery science', 'Mystery Science Radio'),
               (r'^rtm\b|radio time machine', 'Radio Time Machine'), (r'leibowitz|^unid 1$', 'Radio Leibowitz'),
               (r'quantum state lab', 'Quantum State Laboratory')]
FM_FREQ = re.compile(r'\b(8[89]|9\d|10[0-7])(\.\d+)?\s*mhz', re.I)
SEASON = r'(spring|summer|fall|autumn|winter)'
OWN_CAPS = {'fm', 'am', 'dj', 'id', 'ids', 'mda', 'dxer', 'jfk', 'usa', 'nffr', 'cvs', 'wbcq', 'irrs', 'ufo', 'tv', 'mlk', 'xam', 'rni', 'vmg', 'othr', 'wmpr', 'wbzo', 'cklw'}
# A few names the rules above can't read (an Archive item and file: the station, or None to keep it, and the show)
OWN_FIX = {'WBNY2010/ALFANSOMEMEMSTATION.mp3': (None, 'Al Fansome Memorial Station'), 'WBNY2010/BADFRIDAY.mp3': (None, 'Bad Friday'),
           'WBNY2010/MonkeyMyanMemorial122112.mp3': (None, 'Monkey Mayan Memorial'), 'WBNY2010/PirateWar2011VICTORYshow.mp3': (None, 'Pirate War Victory Show'),
           'WBNY2010/WBNYEASTER2010.mp3': (None, 'Easter'), 'WBNY2010/WBNYEASTER2012.mp3': (None, 'Easter'), 'WBNY2010/WBNYMDATELETHON2010.mp3': (None, 'MDA Telethon'),
           'WBNY2010/WBNYMONKEYDXERREVIEW2012.mp3': (None, 'Monkey DXer Review'), 'WBNY2010/WBNYPIRATEFEUD2010.mp3': (None, 'Pirate Feud'),
           'WBNY2010/WBNYSUPERSTATION2010.mp3': (None, 'Superstation'), 'WBNY2010/WRRR.mp3': ('WRRR', ''), 'WBNY2010/Wbny-mda-telethon2012.mp3': (None, 'MDA Telethon'),
           'the-captains-bags/MicrodotRadio-3(1995).mp3': (None, '#3 Trivia'), 'the-captains-bags/MicrodotRadio1(7-94).mp3': (None, '#1', '1994-07'),
           'the-captains-bags/RFE 11-11.mp3': (None, '11-11'), 'kracker-radio/2011-0731 rji \'\'radio\'\'.mp3': (None, '“Radio”'),
           'kirktrummelpiratearchivev1/Radio Doomsday, 4 Years to Life.mp3': (None, '4 Years to Life'),
           'kirktrummelcollection/(Radio Doomsday) 4 Years To Life.mp3': (None, '4 Years to Life'),
           'the-captains-bags/THE JOINT-KNBS-R.FREE EUPHORIA-1995.mp3': (None, 'The Joint, KNBS'),
           'the-captains-bags/XBZO - Cinco de Mayo 2011.mp3': (None, 'Cinco de Mayo', '2011-05-05'), 'unid-1/UNID 1.mp3': (None, 'Part 1'),
           'the-captains-bags/VoiceOfTheRunawayMaharishima.mp3': (None, '')}
OWN_NUMBERED = {'the-captains-bags', 'kirktrummelpiratearchivev1', 'kirktrummelcollection'}  # "Voice of Juliet, 2 Yes...": show 2

# Numbers stations other than The Conet Project: listeners' recordings, picked by hand from the survey's hits (curate.md
# lists them). Each with the station as the page names it, where the recording's own name doesn't.
NUMBERS = {
    'UVB76activity': 'UVB-76, “The Buzzer”', 'uvb76': 'UVB-76, “The Buzzer”', 'UVB76TheBuzzerWebsdrRecordingSt': 'UVB-76, “The Buzzer”',
    'UVB76TheBuzzerBreakdown25July2016': 'UVB-76, “The Buzzer”', 'BuzzerMorse6102010': 'UVB-76, “The Buzzer”', 'MDZhB': 'UVB-76, “The Buzzer”',
    '20220920-t-142759-z-4625000-am': 'UVB-76, “The Buzzer”', '201302031816zUVB76AM': 'UVB-76, “The Buzzer”', 'uvb-76-rc48': 'UVB-76, “The Buzzer”',
    'output_202611': 'UVB-76, “The Buzzer”', 'shortwave-numbers-stations': None, 'E062130z200520115731KhzUSB': 'E06, “English Man”',
    'E066792khz1800z9108345702Nov2015Mo': 'E06, “English Man”', 'HM0111.635018MHz': 'HM01, Cuba', 'HM0111.530014MHz31Dec151730Z': 'HM01, Cuba',
    'HM0111.530033MHz': 'HM01, Cuba', 'HM012200UTC10715khz': 'HM01, Cuba', 'spanish-numbers-station-hm-01.-sat.-2023-01-28-t-23-06-07-z-11635.0k-hz': 'HM01, Cuba',
    'cuban-numbers-station-and-sw-fax.-2019-07-24-t-09-03-00-z-9240.0k-hz': 'HM01, Cuba', 'hm-01-11635-am-1827.16-utc-28-aug-2023': 'HM01, Cuba',
    'e25_9450_1345_1350_20110521': 'E25', 'e25_9450_1345_1350_20110427': 'E25', 'e25_9450_1315_1320_20110428': 'E25', 'e25_9450_1316_1319_20110618': 'E25',
    'S06s202009156464': 'S06s, “Russian Lady”', 'S06s202009157242': 'S06s, “Russian Lady”', 's06s-2020-01-21': 'S06s, “Russian Lady”',
    's06s-13565khz-14nov13-0910utc': 'S06s, “Russian Lady”', 'm22numberstationjan22': 'M12', 'm12_dec_21_2020': 'M12', 'jan292020e07': 'E07, “English Man”',
    'e0720231': 'E07, “English Man”', 'NumberStationE07942kHz28Dec20141646UTC': 'E07, “English Man”', 'EnglishManShortwaveNumbersStation27May2012': 'E07, “English Man”',
    'xpb_sep1': 'XPB', 'xbp_sep1_1940': 'XPB', 'numbers-station-e-11-aka-oblique-warsaw-poland-12-13-2019': 'E11, “Oblique”',
    'websdr-recording-start-2026-07-09-t-19-00-56-z-7600.0k-hz-oblique-number-station': 'E11, “Oblique”', 'unid-numbers-2022-12-01-t-15-01-20-z-6952.000-usb': None,
    'v-32-farsi-numbers-station-94.159.134.215-2026-03-13-t-02-26-57-z-7841.90-usb': 'V32, Farsi', 'NumbersStation--6949Khz': None,
    'g-11-strich-6433khz-22-nov-2013-1325-utc': 'G11, “Strich”', 's-11a-cherta-6433khz-13-nov-2013-1020-utc': 'S11a, “Cherta”',
    '3756.0khz-the-pip-2022220-voice-message': '“The Pip”', 'TheLincolnshirePoacher': '“The Lincolnshire Poacher”', 'first-swedish-rhapsody': '“The Swedish Rhapsody”',
    '2002-10-12SpanishNumbersStation5880Khz0521Utc': None, 'GermanNumberStation': None, 'radio4all-50140': 'Taiwan military', 'radio4all-49488': 'Taiwan',
    'radio4all-54589': None, 'hawaiian-numbers-station-6950-usb-1829.06-utc-1-sep-2025-k-1-vl': '“Hawaiian Numbers”',
    'hawaiian-numbers-station-6950-usb-1909.41-utc-29-oct-2023-ab-1-kw': '“Hawaiian Numbers”', 'AUDIO10112KHzUSBNumbersStation14Feb20191404UTC': None,
    'V2aAttencion96135855KHzV2': 'V02a, “Atención”', 'xing-xing-guangbo-diantai-ve-3hls.proxy.kiwisdr.com-2026-03-16-t-23-58-26-z-19052.00-usb': 'V13, Star Star Broadcasting',
    'jammer-vs-the-buzzer-4625-usb-2126.55-utc-12-mar-2023-g-4-szm': 'UVB-76, “The Buzzer”', 'vc-01-chinese-robot-4978-usb-1549-utc-11-jan-2023': 'VC01, “Chinese Robot”',
}
# Other signals, picked by hand where the uploader's whole set isn't
ODDS = {'USAFEAMVoiceTransmission8.992MHz27June20160452UTC': 'US Air Force, HFGCS', 'usaf-message-from-chokerod.-partial.-sun.-2026-01-11-t-23-53-59-z-4724.0k-hz': 'US Air Force, HFGCS',
        'thealarmairhornrusmil': '“The Alarm”, Russian military', 'carrier.-recording-in-lsb.-wed.-2025-10-29-t-09-27-25-z-5715.7k-hz': None,
        '11435kHzoddity': None}
CONET = 'ird059'
# Christmas and New Year's shows (heard on the 24th or 25th of December, or the 31st or the 1st of January, the
# evening before UTC's midnight counting as the day before, or naming the holiday) wait for the holiday: they air on
# its days (catalog/holiday.json's window, as the other stations' holiday programs), not in a week in June.
XMAS = re.compile(r'christmas|xmas|x-mas|spliffmas|chrstmas|\bnoel\b|santa claus|\bsanta\b(?!\s+(cruz|fe|monica|barbara|ana|rosa|clara))|yule', re.I)
NEWYEAR = re.compile(r'new ?years?\b|\bnye\b|hogmanay', re.I)


def holiday_kind(text, date=None, utc=None):
    md = (date or '')[5:]
    early = bool(utc) and utc < '06:00'  # before 06:00 UTC: the evening before, in North America
    if XMAS.search(text) or md in ('12-24', '12-25') or (md == '12-26' and early): return 'xm'
    if NEWYEAR.search(text) or md in ('12-31', '01-01') or (md == '01-02' and early): return 'ny'
    return None
ACRONYM = {'cia', 'nato', 'mi5', 'mi6', 'dfd', 'dfc', 'nnn', 'yt', 'olx', 'm1', 'm1b', 'm2', 'm3', 'm3a', 'm3b', 'g3', 'iom', 'ys', 'el', 'rk', 'nu', 'md',
           'kg', 'pn', 'vo', 'hk', 'dm', 'xpb'}


def files(r):
    o = [f for f in r['mp3'] if f.get('source') == 'original']
    return [f for f in (o or [f for f in r['mp3'] if f.get('source') == 'derivative']) if not f.get('private') and f.get('secs')]


def lst(v):
    return v if isinstance(v, list) else [v] if v else []


YEARS = re.compile(r'(?<!\d)(19[5-9]\d|20[0-2]\d)(?!\d)')


def fill_from_item(a, ident, r):
    """What an off-air recording's own names lack, its Archive item may give (audit T6, 4 Dec 2026). For a recording
    alone in its item: the frequency, mode, time and date in the item's identifier, then a whole date (to the day) in
    the item's description, if the description names no other year. For one of a year's collection of off-air
    recordings (2008offairpiraterecordings): that year. Only these, never a station's name, so nothing new needs the
    screen; the descriptions of the collections are generic, and give nothing more."""
    md = r['metadata']
    if len(files(r)) == 1:
        for k, v in parse(ident).items():
            if k != 'st':
                a.setdefault(k, v)
        if 'date' not in a:
            desc = re.sub(r'<[^>]+>', ' ', ' '.join(str(x) for x in lst(md.get('description'))))
            d = parse(desc).get('date', '')
            if len(d) == 10 and set(YEARS.findall(desc)) <= {d[:4]}:
                a['date'] = d
    elif 'date' not in a:
        years = set(YEARS.findall(ident))
        if len(years) == 1 and re.search(r'off[\s_-]*air', ident + ' ' + str(md.get('title') or ''), re.I):
            a['date'] = years.pop()


def khz_text(k):
    return (f'{k:.2f}'.rstrip('0').rstrip('.') if k % 1 else f'{int(k)}') + ' kHz'


MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def date_text(d):
    if not d: return ''
    p = d.split('-')
    return ' '.join([str(int(p[2])) if len(p) > 2 else '', MONTHS[int(p[1]) - 1] if len(p) > 1 else '', p[0]]).strip()


def heard(a):
    """The line under a recording's station: '6925 kHz USB · 12 Oct 2013, 01:15 UTC'."""
    f = ' '.join(x for x in [khz_text(a['khz']) if a.get('khz') else '', a.get('mode', '')] if x)
    w = date_text(a.get('date')) + (', ' + a['utc'] + ' UTC' if a.get('utc') and a.get('date') else '')
    return ' · '.join(x for x in [f, w] if x)


def conet_title(t):
    t = re.sub(r'^tcp d\d \d+ |\s*irdial\s*$', '', t.strip(), flags=re.I)
    words = [w.upper() if w.lower() in ACRONYM else w for w in t.split()]
    s = ' '.join(words)
    return s[:1].upper() + s[1:]


def screen_terms():
    """The private screen: one pattern a line, each matched at the start of a word, any case ('#' starts a note).
    None if there is no list, or nothing in it."""
    if not os.path.exists(SCREEN):
        return None
    terms = [x.strip() for x in open(SCREEN, encoding='utf-8') if x.strip() and not x.startswith('#')]
    return re.compile(r'\b(' + '|'.join(terms) + r')', re.I) if terms else None

WEEKDAY = r'\b(mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)(day)?\b'
FULLMONTH = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']


def uk_date(t):
    """A British collector's date, day first (14.8.67, 16 07 1967), or year first (1967 08 14, 19670814), or US-style where the
    day can't be a month (5 24 64); 00 for an unknown day or month. YYYY-MM-DD, YYYY-MM or YYYY."""
    t = t or ''
    m = re.search(r'spector(\d{2})(\d{2})(\d{2})', t, re.I)  # Jack Spector's tapes: MMDDYY
    if m: return f'19{m.group(3)}-{m.group(1)}-{m.group(2)}'
    m = re.search(r'(?<!\d)(196\d)[ ._-]?(0\d|1[0-2])[ ._-]?(0\d|[12]\d|3[01])(?!\d)', t)
    if m:
        y, mo, d = m.groups()
        return y + ('' if mo == '00' else '-' + mo + ('' if d == '00' else '-' + d))
    m = re.search(r'(?<![\d.])([0-3]?\d)[ ._/-]?([01]?\d)[ ._/-]?(196\d)(?!\d)', t)
    if m and 0 <= int(m.group(2)) <= 12:
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        return y + ('' if mo == 0 else f'-{mo:02d}' + ('' if d == 0 or d > 31 else f'-{d:02d}'))
    m = re.search(r'(?<![\d.])(\d{1,2})[ ./-](\d{1,2})[ ./-](6\d)(?![\d])', t)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), '19' + m.group(3)
        d, mo = (b, a) if b > 12 else (a, b)
        if 1 <= mo <= 12 and 1 <= d <= 31: return f'{y}-{mo:02d}-{d:02d}'
    m = re.search(r'(?<!\d)(\d{1,2})(?:st|nd|rd|th)?\s+(' + '|'.join(FULLMONTH) + r'|' + '|'.join(x.lower() for x in MONTHS) + r')\.?\s+(196\d)', t, re.I)
    if m: return f'{m.group(3)}-{([x[:3] for x in FULLMONTH].index(m.group(2)[:3].lower()) + 1):02d}-{int(m.group(1)):02d}'
    m = re.search(r'\b(' + '|'.join(FULLMONTH) + r'|' + '|'.join(x.lower() for x in MONTHS) + r')\.?\s+(196\d)', t, re.I)
    if m: return f'{m.group(2)}-{([x[:3] for x in FULLMONTH].index(m.group(1)[:3].lower()) + 1):02d}'
    m = re.search(r'(?<!\d)(196\d)(?!\d)', t)
    return m.group(1) if m else None


def uk_who(t):
    """Who's on, as a collector's name for the tape gives it: 'Tony Blackburn, Fab 40'."""
    s = t if ' ' in t.strip() else re.sub(r'[-_]+', ' ', t)
    s = re.sub(r'\{.*?\}|\(.*?\)|\[.*?\]|\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\bsre\b', ' ', s)
    s = re.sub(r'(?i)\bfab\s*40\b', 'Fab Forty', s)
    s = re.sub(r'(?i)^#?\s*[\d.]+\s*-?\s*|\b(car|rni)\s*\d+(\s*[abc]\b)?', ' ', s)
    s = re.sub(r'(?i)\b(radio|r)\b\.?|caroline|london|\bbig l\b|north|south|international|\bint\b|swinging|\b(390|270|355|227|city|scotland|england|britain|essex|'
               r'sutch|invicta|king|atlanta)\b|\b\d{2,3}\s?m\b|aircheck|pirate|offshore|unscoped|scoped|tightly|copy|remastered|restore version|reconstruction|'
               r'some edits|gaps|studio|superb|niet uitgezonden|\bpart\b|\bpt\b|\bmins?\b|\b\d+k\b|\buk\b|\bu\b|eap production|feat\.?', ' ', s)
    s = re.sub(WEEKDAY, ' ', s, flags=re.I)
    s = re.sub(r'(?i)\b(' + '|'.join(FULLMONTH) + r'|' + '|'.join(x.lower() for x in MONTHS) + r')\b\.?', ' ', s)
    s = re.sub(r'\b\d+(st|nd|rd|th)?\b|[_/]+|\s-\s|\s-$|^-\s|!+|\.+(?=\s|$)', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip(' -&,.\'')
    if s.isupper() or s.islower(): s = ' '.join(w.capitalize() if len(w) > 2 or s.islower() else w for w in s.split())
    s = re.sub(r'(?i)(\s+(on|at|with|and|the|from|of|in|for|to))+$', '', s).replace('Fab Forty', 'Fab 40')
    return s[:60]



def own_parse(t, monthyear=False, dmy=False):
    """A pirate's own file name: its date (YYYY-MM-DD, YYYY-MM or YYYY), the date as the page gives it, and the rest of
    the name, the show. monthyear: "10-94" is October 1994 (WKND's names), not a show number."""
    t = re.sub(r'\.mp3$', '', t, flags=re.I)
    t = re.sub(r'_+', ' ', t)
    if ' ' not in t.strip():  # WkndDogKissingShow1995: words from the capitals
        t = re.sub(r'(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z][a-z])', ' ', t)
    mon = '|'.join(FULLMONTH + ['sept'] + [x.lower() for x in MONTHS])
    month = lambda w: [x[:3] for x in FULLMONTH].index(w[:3].lower()) + 1
    date = shown = None
    def cut(m):
        return (t[:m.start()] + ' ' + t[m.end():]).strip()
    if (m := re.search(r'(?<!\d)(19[6-9]\d|20[0-2]\d)-?(0[1-9]|1[0-2])-?([0-3]\d)(?!\d)', t)):  # 2005-1031, 2009-07-12, 20140218
        date, t = f'{m[1]}-{m[2]}-{m[3]}', cut(m)
        t = re.sub(r'^[\s-]*\d{4}\b', '', t)  # a time after the date: 2007-0728-0108-...
    elif (m := re.search(r'(?<![\d.#])(\d{1,2})-(\d{1,2})-(\d{4}|\d{2})(?![\d.])', t)) and 1 <= int(m[1]) <= 12 and 1 <= int(m[2]) <= 31:
        y = m[3] if len(m[3]) == 4 else ('19' if int(m[3]) > 40 else '20') + m[3]
        date, t = f'{y}-{int(m[1]):02d}-{int(m[2]):02d}', cut(m)
    elif (m := re.search(r'(?<!\d)(0[1-9]|1[0-2])([0-3]\d)(\d{2})$', t)):  # MonkeyMyanMemorial122112, Radio Time Machine 101823
        date, t = f'20{m[3]}-{m[1]}-{m[2]}', cut(m)
    elif (m := re.search(r'(?<!\d)(19[6-9]\d|20[0-2]\d)[ -](0[1-9]|1[0-2])(?![\d-])', t)):  # MSR 2023-06
        date, t = f'{m[1]}-{m[2]}', cut(m)
    elif dmy and (m := re.search(r'(?<!\d)(\d{1,2})\s+(' + mon + r')\.?\s+(19[6-9]\d|20[0-2]\d)', t, re.I)) and int(m[1]) <= 31:
        date, t = f'{m[3]}-{month(m[2]):02d}-{int(m[1]):02d}', cut(m)
    elif (m := re.search(r'(#\s*\d+\s+)(\d{1,2})\s+(' + mon + r')\.?\s+(19[6-9]\d|20[0-2]\d)', t, re.I)):
        date, t = f'{m[4]}-{month(m[3]):02d}-{int(m[2]):02d}', (t[:m.start()] + ' ' + m[1] + t[m.end():]).strip()
    elif (m := re.search(r'\b(' + mon + r')[a-z]*\.?,?\s*(19[6-9]\d|20[0-2]\d)(?!\d)', t, re.I)):
        date, t = f'{m[2]}-{month(m[1]):02d}', cut(m)
    elif (m := re.search(r'\b' + SEASON + r'\s+(19[6-9]\d|20[0-2]\d)(?!\d)', t, re.I)):
        date, shown, t = m[2], f'{m[1].capitalize()} {m[2]}', cut(m)
    elif monthyear and (m := re.search(r'(?<!\d)(1[0-2]|0?[1-9])-(\d{2})(?!\d)', t)):
        date, t = ('19' if int(m[2]) > 40 else '20') + m[2] + f'-{int(m[1]):02d}', cut(m)
    elif (m := re.search(r'(?<!\d)(19[6-9]\d|20[0-2]\d)(?!\d)', t)):
        date, t = m[1], cut(m)
    return date, shown or date_text(date), t


def own_show(t, st, numbered=False):
    """What's left of a pirate's own file name once the date is out: the show, without the station's name."""
    s = re.sub(r'^\s*\(.*?\)|\(new\)|\bleveled\b|\bfinal( edit)?\b|\(\d\)|^\W+', ' ', t, flags=re.I)
    words = [re.escape(w) for w in re.findall(r"[\w']+", st)]
    for pat in ([r'\b' + r'\W*'.join(words) + r'\b'] if words else []) + [r'^\s*(rfe|votrm|msr|rtm|nwr|vont|wknd|wbny|rji|kracker( radio)?|krackers?|r\.?)\b',
                                                                             r'\b(radio jamba international|kracker radio|rji)\b', r'^\s*\(.*?\)']:
        s = re.sub(pat, ' ', s, flags=re.I)
    s = re.sub(r'\boff air\b', ' ', s, flags=re.I)
    s = re.sub(r'\s*[-,]\s*|\s+', ' ', s).strip(' -,.')
    s = re.sub(r'^#(?!\d)\s*', '', s)
    if s and (s.islower() or s.isupper()):
        s = ' '.join(w.upper() if w.lower() in OWN_CAPS or re.search(r'\d', w) and re.search(r'[a-z]', w, re.I) else w
                     if re.search(r'\d', w) or len(w) < 3 and s.isupper() else w.capitalize() for w in s.split())
    s = re.sub(r"^'s\b\s*", '', s)
    fq = re.search(r'\b(\d{4,5})(usb|lsb|am|u|l)\b', s, re.I)  # 6925u: the frequency it went out on
    if fq:
        s = (s[:fq.start()] + s[fq.end():]).strip()
    s = re.sub(r'#0+(?=\d)', '#', s)
    if numbered and (m := re.match(r'(\d{1,2})\s+(?=\S)', s)):
        s = '#' + str(int(m[1])) + ' ' + s[m.end():]
    s = '#' + str(int(s)) if re.fullmatch(r'\d{1,3}', s) else s
    if fq:
        mode = {'u': 'USB', 'l': 'LSB'}.get(fq[2].lower(), fq[2].upper())
        s = ' · '.join(x for x in [f'{fq[1]} kHz {mode}', s] if x)
    return s


def main(no_screen=False):
    # The screen fails closed (audit S3, 2 Dec): a missing list stops the build rather than skipping the screen quietly.
    hate = None if no_screen else screen_terms()
    if not no_screen and not hate:
        sys.exit(f'curate.py: no screen list at {SCREEN} (or nothing in it). Set ND_SCREEN to where the list is, or run with '
                 '--no-screen to build without screening: what held.json holds stays held, but recordings new to this build go unchecked.')
    d = json.load(gzip.open(os.path.join(HERE, 'details.json.gz'), 'rt', encoding='utf-8'))
    items, groups = d['items'], d['groups']
    held_path = os.path.join(HERE, 'held.json')
    held = json.load(open(held_path)) if os.path.exists(held_path) else {'stations': {}, 'files': {}}
    hold_st = {canon(k).lower(): v for k, v in held['stations'].items()}
    cleared = held.get('cleared', {})  # Matt's decisions to air what a rule or the screen held
    progs, fills, hols, report = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    seen = set()

    def screened(ident, f, *names):
        """Whether the private screen holds this recording; its key in held.json is a hash, so no screened name is committed."""
        k = ident + '#' + hashlib.sha1((ident + '/' + f['name']).encode()).hexdigest()[:12]
        if k in cleared:
            return False
        if k in held['files'] or (hate and hate.search(' '.join([*names, f['name'], f.get('title') or '']))):
            held['files'].setdefault(k, 'screened: a slur in its name; held until Matt listens')
            report['held'].append((ident, k, '(screened)', held['files'][k], round(f['secs'] / 60)))
            return True
        return False

    def add_prog(g, ident, f, st, line, hk=None):
        title = TITLE.get(st)
        st = canon(st)
        if title: line = ' · '.join(x for x in [title, line] if x)
        key = (re.sub(r'\W', '', st.lower()), line.split(' · ')[-1])
        if screened(ident, f, st, line): return
        if hold_st.get(st.lower()) or held['files'].get(ident + '/' + f['name']):
            report['held'].append((ident, f['name'], st, hold_st.get(st.lower()) or held['files'].get(ident + '/' + f['name']), round(f['secs'] / 60)))
            return
        if g == 'n' and ',' in key[1] and key in seen:
            report['duplicate'].append((ident, f['name'], st, line)); return
        seen.add(key)
        entry = f"{f['name']}|{round(f['secs'])}|{st}|{line}"
        if hk: hols[(g, ident, hk)].append(entry)
        else: progs[(g, ident)].append(entry)

    def add_fill(k, ident, f, title, line):
        if FMIN <= f['secs'] <= FMAX and not screened(ident, f, title, line) and not hold_st.get(canon(title).lower()):
            fills[(k, ident)].append(f"{f['name']}|{round(f['secs'], 1)}|{title}|{line}")

    # --- North American pirates, off the air
    pirate_names = set()
    cands = []
    for ident in SEALORD + RAGNAR + NASP + CANKLECAT:
        for f in files(items[ident]):
            cands.append((ident, f, 'all-sw'))
    for ident in groups['pirates']:
        r = items[ident]
        if ident in SEALORD + RAGNAR + NASP + CANKLECAT or ident in NUMBERS or ident in ODDS: continue
        if r['metadata'].get('uploader') in OFF_AIR:
            for f in files(r): cands.append((ident, f, 'check'))
    parsed = []
    for ident, f, how in cands:
        r = items[ident]
        title = str(r['metadata'].get('title') or '')
        names = ([title] if len(files(r)) == 1 and title else []) + [x for x in [f.get('title'), f['name']] if x]
        if r['metadata'].get('uploader') == TODD:
            names = [re.sub(r'(?i)^pr?ir?ate radio:?\s*', '', x) for x in names]
        if ident in RAGNAR: names = [x for x in [f.get('title'), f['name']] if x]
        # a name that identifies the station beats one that calls it unidentified (a listener's later rename: Unid_... to Turtlehead-Radio_...)
        score = lambda a: sum(1 for k in ('khz', 'date', 'utc', 'mode') if a.get(k)) + (0.5 if a.get('st') and not re.match(r'(?i)unid', a['st']) else 0)
        name = max(names, key=lambda x: score(parse(x)))
        if ident in NASP:
            base = re.sub(r'(\.mp3)+$', '', f['name'], flags=re.I)
            a = {'st': tidy_station(re.split(r'-|#', base)[0]) or tidy_station(base), **({'date': m.group(1)} if (m := re.search(r'(19[89]\d|200[0-2])', base)) else {})}
        else:
            a = parse(name)
            for other in names:  # what the chosen name lacks, another may give
                for k, v in parse(other).items(): a.setdefault(k, v)
            fill_from_item(a, ident, r)
        parsed.append((ident, f, how, name, a))
        if a.get('khz') and PIRATE_BAND[0] <= a['khz'] < PIRATE_BAND[1] and a.get('st'): pirate_names.add(a['st'].lower())
    for ident, f, how, name, a in parsed:
        raw = re.sub(r'^UNID\b', 'Unidentified', a.get('st') or 'Unidentified')
        st = 'Unidentified pirate' if raw == 'Unidentified' else raw
        text = ' '.join([name, f['name']])
        if NOT_PIRATE.search(text): report['not a pirate'].append((ident, f['name'], st)); continue
        if ODD.search(text) and not re.search(r'radio|shortwave', st, re.I):
            add_fill('odd', ident, f, raw, heard(a)); continue
        if NUM.search(text) and not re.search(r'radio', st, re.I):
            add_fill('num', ident, f, raw if raw != 'Unidentified' else 'Unidentified numbers station', heard(a)); continue
        sw = a.get('khz') and SW[0] <= a['khz'] <= SW[1]
        if not sw and re.search(r'(?i)\bmw\b|medium ?wave', ' '.join([text, st])):
            # heard on medium wave, though filed with the shortwave pirates (Sealord's Greek MW pirates; found by
            # tools/test_builders.py, 3 Dec): AM pirates wait for a station of their own
            report['not shortwave'].append((ident, f['name'], name[:70])); continue
        if how == 'check':
            if not sw: report['not shortwave'].append((ident, f['name'], name[:70])); continue
            if not (PIRATE_BAND[0] <= a['khz'] < PIRATE_BAND[1] or st.lower() in pirate_names or 'pirate' in text.lower()):
                report['off the pirate band'].append((ident, f['name'], name[:70])); continue
        elif a.get('khz') and not sw:
            report['not shortwave'].append((ident, f['name'], name[:70])); continue
        if not MIN <= f['secs'] <= MAX:
            (report['short'] if f['secs'] < MIN else report['long']).append((ident, f['name'], round(f['secs'] / 60))); continue
        line = heard(a) if ident not in NASP else ' · '.join(x for x in ['Heard ' + date_text(a['date']) if a.get('date') else '', 'North American Shortwave Pirates'] if x)
        add_prog('n', ident, f, st, line, holiday_kind(' '.join([st, name, f['name']]), a.get('date'), a.get('utc')))

    # --- Sealord's studio recordings
    sealord_studio = []
    for f in files(items[SEALORD_STUDIO]):
        if not MIN <= f['secs'] <= MAX: continue
        base = re.sub(r'\.mp3$', '', f['name'], flags=re.I)
        st, _, show = base.partition(' - ')
        y = re.search(r'\b(19[89]\d|20[0-2]\d)\b', base)
        show = re.sub(r'\b(19[89]\d|20[0-2]\d)\b', '', show).strip(' -,')
        sealord_studio.append((tidy_station(st) if st.isupper() and len(st) > 5 else st.strip(), f, show, y.group(1) if y else None))
        add_prog('s', SEALORD_STUDIO, f, tidy_station(st) if st.isupper() and len(st) > 5 else st.strip(),
                 ' · '.join(x for x in ['Studio tape', show, y.group(1) if y else ''] if x), holiday_kind(base))

    # --- The stations' own recordings
    own_seen = defaultdict(list)  # station, letters only: [(minutes, show number, date, title words)]

    def own_dup(st, f, show, date):
        """Whether another copy of this show is already in (the same station, within two and a half minutes, nothing
        telling them apart), and if not, notes it."""
        k = re.sub(r'[^a-z0-9]', '', st.lower().replace('labratory', 'laboratory'))
        mins, num = f['secs'] / 60, (re.match(r'#?\s*0*(\d{1,3})\b', show) or [None, None])[1]
        words = set(re.findall(r'[a-z]{4,}', show.lower()))
        num = num or (re.search(r'\b(\d{1,2})$', show) or [None, None])[1]  # "Mind Control Experiment 1"
        for m2, n2, d2, w2 in own_seen[k]:
            if abs(mins - m2) > (4 if date and date == d2 and words & w2 else 2.5):
                continue
            if num and n2:
                if num == n2: return True  # a show's number, and its length: a rerun or another copy
                continue
            same = date and d2 and (date.startswith(d2) or d2.startswith(date))  # 2006-04 and 2006-04-29: the same date
            if (date and d2 and not same) or (bool(num) != bool(n2) and date == d2 and len(date or '') == 10):  # another day, or a day's part 2
                continue
            if same or words & w2 or not words or not w2:
                return True
        own_seen[k].append((mins, num, date, words))
        return False

    for st0, f, show, y in sealord_studio:  # Sealord's studio tapes come first: a copy of one elsewhere is the duplicate
        own_dup(st0, f, show, y)
    item_days = defaultdict(list)
    own_ids = list(OWN) + sorted(i for i in groups['pirates'] if items[i]['metadata'].get('uploader') in OWN_FROM and i not in OWN)
    for ident in own_ids:
        r = items.get(ident)
        if not r: continue
        fs = files(r)
        title = re.sub(r'\s+', ' ', str(r['metadata'].get('title') or '')).strip()
        for f in fs:
            single = len(fs) == 1 and title
            base = title if single else f['title'] if ident == 'WkndStudioArchive' and f.get('title') else f['name']
            base = re.sub(r'^(Wonderland|Pirate.s Cove)\s*:?\s*', '', base) if single else base
            if not MIN <= f['secs'] <= MAX:
                (report['short'] if f['secs'] < MIN else report['long']).append((ident, f['name'], round(f['secs'] / 60))); continue
            if FM_FREQ.search(base):
                report['own: an FM pirate'].append((ident, f['name'])); continue
            date, shown, rest = own_parse(base, monthyear=ident == 'WkndStudioArchive', dmy=bool(single))
            if not date and single:
                date, shown, _ = own_parse(f['name'])
            low = rest.lower().strip()
            st = None
            for pat, nm in OWN_STATION:
                if (m := re.search(pat, low)):
                    st = nm or m.group(1).upper()
                    break
            if not st and OWN.get(ident):
                st = OWN[ident]
            if not st:
                rr = rest.strip(' -')
                m = re.match(r'\((.*?)\)', rr) or re.match(r'([^,]+),', rr) or re.match(r'([WKCX][A-Z]{2,3})\b', rr) or re.match(r'(.*?\bradio\b(?:\s+\d{3,4}\b)?)', rr, re.I)
                st = (m.group(1) if m else re.sub(r'[\s\d#-]+$', '', rr)).strip()
            fix = OWN_FIX.get(ident + '/' + f['name'])
            st = fix[0] or st if fix else st
            if fix and len(fix) > 2:
                date, shown = fix[2], date_text(fix[2])
            show = fix[1] if fix else own_show(rest, st, ident in OWN_NUMBERED)
            if ident == 'kracker-radio' and not fix and f.get('title') and ' ' in f['title']:  # its titles say more than its names
                tt = re.sub(r'\s*-?\s*(\w+ \d{1,2}, \d{4}|\d{1,2}/\d{1,2}/\d{2,4})$', '', f['title'])
                show = own_show(own_parse(tt)[2], st) or show
            if date: show = re.sub(r'\s*\b' + date[:4] + r'\b', '', show).strip()  # the year, said once
            a = parse(base)
            if a.get('khz') and SW[0] <= a['khz'] <= SW[1] and re.search(r'\d{4,5}(\.\d+)?\s?(u|l|am|usb|lsb|khz)\b', base, re.I):
                # the pirate's own recording of the broadcast, off its own receiver
                line = ' · '.join(x for x in [' '.join(x for x in [khz_text(a['khz']), a.get('mode', '')] if x),
                                              (shown or '') + (', ' + a['utc'] + ' UTC' if a.get('utc') and shown else '')] if x)
            else:
                line = ' · '.join(x for x in [show, shown] if x)
            same_day = [m2 for d2, m2 in item_days[ident] if date and len(date) == 10 and d2 == date]
            if any(abs(f['secs'] / 60 - m2) <= 1.5 for m2 in same_day):  # the same day's show twice in one archive, under two names
                report['duplicate'].append((ident, f['name'], st, line)); continue
            item_days[ident].append((date, f['secs'] / 60))
            if own_dup(st, f, show, date or a.get('date')):
                report['duplicate'].append((ident, f['name'], st, line)); continue
            add_prog('o', ident, f, st, line, holiday_kind(' '.join([base, title if single else '']), date if date and len(date) == 10 else None))

    # --- 1960s British offshore stations
    offs = set(groups['offshore']) | {i for i in groups['pirates'] if items[i]['metadata'].get('uploader') in OFFSHORE_FROM}
    uk_seen = set()
    for ident in sorted(offs):
        r = items[ident]
        title = str(r['metadata'].get('title') or '')
        if r['metadata'].get('uploader') not in OFFSHORE_FROM:
            report['offshore: not from a listed collector'].append((ident, title[:70])); continue
        fs = files(r)
        for f in fs:
            own = f.get('title') or re.sub(r'\.mp3$', '', f['name'].split('/')[-1])
            name = title if len(fs) == 1 else own
            text = name + ' ' + (title if len(fs) > 1 else '') + ' ' + ident
            if NOT_BRITISH.search(name + ' ' + (title if len(fs) == 1 else '')): report['offshore: left out'].append((ident, name[:70])); continue
            when = uk_date(name) or uk_date(title if len(fs) == 1 else '') or uk_date(ident.replace('-', ' '))
            if not when or not when.startswith('196'): report['offshore: no 1960s date'].append((ident, name[:70])); continue
            stn = next((n for pat, n in OFFSHORE if re.search(pat, text, re.I)), None)
            if not stn: report['offshore: no station'].append((ident, name[:70])); continue
            if not MIN <= f['secs'] <= MAX:
                (report['short'] if f['secs'] < MIN else report['long']).append((ident, f['name'], round(f['secs'] / 60))); continue
            who = uk_who(name if not re.match(r'^spector\d+$', name) else 'Jack Spector')
            k = (stn, when, who.lower(), round(f['secs'] / 60))
            if k in uk_seen: report['duplicate'].append((ident, f['name'], stn, when)); continue
            uk_seen.add(k)
            add_prog('u', ident, f, stn, ' · '.join(x for x in [date_text(when), who] if x), holiday_kind(name, when))

    # --- Numbers stations
    for f in files(items[CONET]):
        add_fill('num', CONET, f, conet_title(f.get('title') or f['name']), 'The Conet Project · Irdial-Discs')
    for ident, nm in NUMBERS.items():
        r = items.get(ident)
        if not r: report['numbers: missing'].append((ident,)); continue
        for f in files(r):
            a = parse(str(r['metadata'].get('title') or '') if len(files(r)) == 1 else (f.get('title') or f['name']))
            title = nm or a.get('st') or tidy_station(str(r['metadata'].get('title')))
            add_fill('num', ident, f, title, heard(a) or 'Heard on shortwave')
    # --- Other signals
    for ident in SEALORD_ODD:
        for f in files(items[ident]):
            a = parse(f.get('title') or f['name'])
            add_fill('odd', ident, f, a.get('st') or 'Unidentified', heard(a))
    for f in files(items['mephitis-radio-dump']):
        if f['name'].startswith('Misc and UNID Data/'):
            nm = re.sub(r'^\d{4}-\d{2}-\d{2}( \d{4}z)?\s*', '', f['name'].split('/')[-1][:-4])
            a = parse(f['name'].split('/')[-1])
            add_fill('odd', 'mephitis-radio-dump', f, tidy_station(re.split(r'\s\d{3,5}', nm)[0]) or nm, heard(a))
    for ident, nm in ODDS.items():
        r = items[ident]
        for f in files(r):
            a = parse(str(r['metadata'].get('title') or f['name']))
            add_fill('odd', ident, f, nm or a.get('st') or 'Unidentified', heard(a))
    for f in [f for f in files(items['unid-7.31-mhz-28-may-2025-2040-utc']) if re.match(r'the alarm|uvb-76', f['name'], re.I)]:
        a = parse(f.get('title') or f['name'])
        (add_fill('num', 'unid-7.31-mhz-28-may-2025-2040-utc', f, 'UVB-76, “The Buzzer”', heard(a)) if f['name'].lower().startswith('uvb')
         else add_fill('odd', 'unid-7.31-mhz-28-may-2025-2040-utc', f, '“The Alarm”, Russian military', heard(a)))

    # --- After measuring: a file the Archive has only the start of (it measures under 95% of its listed length), or
    # that wouldn't play, is left out (as the Jukebox's 971 cut-off sides and the Christmas 78s), and a fill too quiet
    # for the levels to bring up (under -40 LUFS: a faint signal in the noise)
    mp = os.path.join(ROOT, 'catalog', 'measurements.json')
    M = {(m['id'], m['f']): m for m in json.load(open(mp))['files']} if os.path.exists(mp) else {}
    def playable(i, e, why):
        m = M.get((i, e.split('|')[0]))
        if not m: return True
        bad = ('no sound: ' + str(m['error'])[:60] if m.get('error') else 'cut off: plays %d s of %d' % (m['dur'], float(e.split('|')[1])) if m.get('dur', 1e9) < 0.95 * float(e.split('|')[1])
               else 'too quiet to bring up: %.1f LUFS' % m['I'] if why == 'fill' and m.get('I') is not None and m['I'] < -40 else '')
        if bad: report['measured: ' + why].append((i, e.split('|')[0], bad))
        return not bad
    for key in list(progs): progs[key] = [e for e in progs[key] if playable(key[1], e, 'program')]
    for key in list(hols): hols[key] = [e for e in hols[key] if playable(key[1], e, 'program')]
    hols = {k: v for k, v in hols.items() if v}
    for key in list(fills): fills[key] = [e for e in fills[key] if playable(key[1], e, 'fill')]
    progs = {k: v for k, v in progs.items() if v}
    fills = {k: v for k, v in fills.items() if v}

    # --- The same show twice (3 Dec; airchecks.same_show): one tape in two collections, a cleaned copy beside its
    # original, or two listeners' recordings of one broadcast. One copy stays: a studio tape, then the station's own
    # copy, then a listener's, and after that airchecks.keep_order.
    shows = sorted(({'s': 0, 'o': 1}.get(key[0], 2), keep_order(e), key, e) for d in (progs, hols) for key, es in d.items() for e in es)
    by_st, by_stem, drop = defaultdict(list), defaultdict(list), set()
    for *_, key, e in shows:
        f, st = e.split('|')[0], e.split('|')[2]
        stem = re.sub(r'[^a-z0-9]', '', re.sub(r'(?:[_ -]?cleaned|_64kb|\.mp3)+$', '', f.lower()))
        twin = next((k for k in by_st[st] + by_stem[stem] if same_show(k[1], e)), None)
        if twin:
            drop.add((key, e))
            report['duplicate'].append((key[1], f, st, e.split('|')[3], 'the same show as ' + twin[0][1] + '/' + twin[1].split('|')[0]))
        else:
            by_st[st].append((key, e))
            by_stem[stem].append((key, e))
    progs = {k: [e for e in v if (k, e) not in drop] for k, v in progs.items()}
    hols = {k: [e for e in v if (k, e) not in drop] for k, v in hols.items()}
    progs, hols = {k: v for k, v in progs.items() if v}, {k: v for k, v in hols.items() if v}

    # --- Write
    cat = {'k': 'numbers', 'p': [{'i': i, 'g': g, 'e': e} for (g, i), e in sorted(progs.items(), key=lambda x: (x[0][0], x[0][1]))],
           'f': [{'i': i, 'k': k, 'e': e} for (k, i), e in sorted(fills.items())],
           'h': [{'i': i, 'g': g, 'k': k, 'e': e} for (g, i, k), e in sorted(hols.items(), key=lambda x: (x[0][2], x[0][0], x[0][1]))]}
    with open(os.path.join(ROOT, 'catalog', 'numbers.json'), 'w', encoding='utf-8') as fh:
        fh.write('{"k":"numbers","start":"' + START + '",\n"p":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in cat['p']) + '],\n"f":[\n'
                 + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in cat['f']) + '],\n"h":[\n'
                 + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in cat['h']) + ']}\n')
    json.dump({**held, 'files': dict(sorted(held['files'].items()))}, open(held_path, 'w'), indent=1, ensure_ascii=False)
    if hate:  # no screened name in the committed report
        for k, rows in report.items():
            report[k] = [tuple('[screened name]' if isinstance(x, str) and hate.search(x) else x for x in r) for r in rows]
    write_report(cat, report, hate)


def write_report(cat, report, hate):
    L = []
    w = L.append
    hrs = lambda es: sum(float(e.split('|')[1]) for e in es) / 3600
    w('# 6925: the library\n')
    w('Screened: every name and title was checked against the private screen list.\n' if hate else
      '**Not screened**: built with --no-screen, so recordings new to this build were not checked for slurs '
      '(what held.json already held stays held). Run again with the list before this goes on the air.\n')
    for g, label in [('n', 'North American pirates, off the air'), ('s', 'Studio tapes (Sealord)'), ('o', "The stations' own recordings"),
                     ('u', '1960s British offshore stations')]:
        ps = [p for p in cat['p'] if p['g'] == g]
        es = [e for p in ps for e in p['e']]
        w(f'## {label}: {len(es)} recordings, {hrs(es):.0f} hours, {len(ps)} Archive items\n')
        sc = Counter(e.split('|')[2] for e in es)
        w(f'{len(sc)} stations. Most: ' + ' · '.join(f'{s} {n}' for s, n in sc.most_common(40)) + '\n')
        if g != 'n':
            for p in ps:
                for e in p['e']: w(f"- {e.split('|')[2]} — {e.split('|')[3]} ({float(e.split('|')[1]) / 60:.0f} min) `{p['i']}`")
            w('')
    for k, label in [('xm', 'Christmas shows, for the holiday'), ('ny', "New Year's shows, for the holiday")]:
        hs = [p for p in cat['h'] if p['k'] == k]
        es = [e for p in hs for e in p['e']]
        w(f'## {label}: {len(es)} recordings, {hrs(es):.0f} hours\n')
        for p in hs:
            for e in p['e']: w(f"- {e.split('|')[2]} — {e.split('|')[3]} ({float(e.split('|')[1]) / 60:.0f} min) `{p['i']}`")
        w('')
    for k, label in [('num', 'Numbers stations'), ('odd', 'Other signals')]:
        fs = [x for x in cat['f'] if x['k'] == k]
        es = [e for x in fs for e in x['e']]
        w(f'## {label}: {len(es)} recordings, {hrs(es):.1f} hours\n')
        for x in fs:
            ts = Counter(e.split('|')[2] for e in x['e'])
            w(f"- `{x['i']}`: {len(x['e'])}, " + ', '.join(f'{t} ({n})' if n > 1 else t for t, n in ts.most_common(12)))
        w('')
    for k, rows in report.items():
        w(f'## Not used: {k} ({len(rows)})\n')
        for r in rows[:400]: w('- ' + ' | '.join(map(str, r)))
        w('')
    open(os.path.join(HERE, 'curate.md'), 'w').write('\n'.join(L) + '\n')
    print(L[1].strip())
    print('\n'.join(l for l in L if l.startswith('## ')))


def measure_list():
    """The measuring machines' list (measure.yml, through tools/measure_list.py): every file in catalog/numbers.json as committed."""
    cat = json.load(open(os.path.join(ROOT, 'catalog', 'numbers.json')))
    pool = {'n': 'pirates', 's': 'studio', 'o': 'own', 'u': 'offshore'}
    files = [{'pool': pool[p['g']], 'id': p['i'], 'f': e.split('|')[0], 'd': round(float(e.split('|')[1])), 't': e.split('|')[2]} for p in cat['p'] for e in p['e']]
    files += [{'pool': x['k'], 'id': x['i'], 'f': e.split('|')[0], 'd': round(float(e.split('|')[1])), 't': e.split('|')[2]} for x in cat['f'] for e in x['e']]
    files += [{'pool': 'holiday', 'id': p['i'], 'f': e.split('|')[0], 'd': round(float(e.split('|')[1])), 't': e.split('|')[2]} for p in cat.get('h', []) for e in p['e']]
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    json.dump({'made': 'numbers', 'seed': 0, 'pools': {}, 'files': files}, open(os.path.join(ROOT, 'dist', 'numbers-all.json'), 'w'))
    print(len(files), 'files,', round(sum(x['d'] for x in files) / 3600), 'hours', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description="Writes 6925's library, catalog/numbers.json, and curate.md, the list for review.")
    ap.add_argument('--list', action='store_true', help="write the measuring machines' list of files (dist/numbers-all.json) and stop")
    ap.add_argument('--no-screen', action='store_true', help='build without the private screen list: new recordings go unchecked for slurs')
    a = ap.parse_args()
    if a.list:
        measure_list()
    else:
        main(no_screen=a.no_screen)
