#!/usr/bin/env python3
"""6925's library, step 2: from details.json.gz (details.py), the station's catalog, catalog/numbers.json, and the
list for review, curate.md.

Matt's picks (1 Dec 2026): pirate shows with numbers stations between them, and the extras: other numbers
recordings, shortwave oddities, Sealord's pirate studio recordings and the 1960s British offshore stations.

Programs (p), each an Archive item's files, by group (g):
  n  North American shortwave pirates heard off the air: listeners' recordings, 15 minutes to 3 hours
  s  Sealord's studio recordings: the shows as the pirates made them
  u  1960s British offshore stations (Radio Caroline, Radio London, Radio 390 and the rest), heard off the air
Fills (f), what plays between programs, by kind (k):
  num  numbers stations: The Conet Project (Irdial-Discs), and listeners' recordings of others, picked by hand (NUMBERS)
  odd  other signals heard on the band: fishermen, utility and military voice, data, the unidentified
A program's entry is "file|seconds|station|line": line, what the page shows under the station's name (the frequency,
mode, date and time it was heard). A fill's is "file|seconds|title|line".
Held (held.json): stations and recordings that don't air. Matt's rule: nothing hateful, and not the stations
with sexual names. A screen of names and titles for hateful terms runs where its private term list is (SCREEN, outside
the repository); what it holds is listed in held.json by identifier and file only.
"""
import gzip, hashlib, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from airchecks import parse, tidy_station  # noqa: E402

MIN, MAX = 15 * 60, 3 * 3600  # a program
FMIN, FMAX = 8, 600           # a fill
SW = (2300, 30000)            # kHz
PIRATE_BAND = (6800, 7000)    # the North American pirates' home, 43 meters
SCREEN = os.environ.get('ND_SCREEN', os.path.expanduser('~/screen/terms.txt'))
START = '2026-12-07'          # the station's first schedule week (tools/ndlib.py numbers_crate)

# Listeners whose uploads are shortwave pirates heard off the air (their other uploads are sorted by what each file is)
SEALORD = ['ShortwavePirateRadio', 'ShortwavePirateRadioCont', 'Httparchive.orgdetailsShortwavePirateRadioCont2']
SEALORD_ODD = ['ShortwaveOddsSodsTransmissions', 'ShortwaveOddsSodsTransmissions2']
SEALORD_STUDIO = 'shortwave-pirate-radio-studio-recordings'
OFF_AIR = {'lucasnerite@gmail.com', 'beasley.leonard@gmail.com', 'thomas@swling.com', 'twitherspoon@alumni.lse.ac.uk', 'lexjenkins@hotmail.com',
           'angus.findlay@gmail.com', 'ba276@yahoo.com', 'bbbelcher@icloud.com', 'caylorman@gmail.com', 'chevyorangeradio@gmail.com',
           'david.w.barts@gmail.com', 'fabian@eb1tr.com', 'kb8qgf@gmail.com', 'lspencer3141@gmail.com', 'm_a_todd@comcast.net', 'shoomg@hotmail.com',
           'shortwaverecordings@email.com', 'sketch@cow.net', 'tgavaras@gmail.com', 'xfmshortwave@gmail.com', 'DJherbal-T@outlook.com'}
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
OFFSHORE_FROM = {'radiooverboard@mail.com', 'palfrey.kemp.foundation@gmail.com', 'richardlockton@outlook.com', 'peppertree5706@hotmail.com',
                 '208luxy@gmail.com', 'archiverecordings@gmail.com', 'robc@unbook.myzen.co.uk', 'kim.kparis@gmail.com', 'saltwaterradio@gmail.com',
                 'jack.mortimer@aol.com', 'me@yottatsa.name'}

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
XMAS = re.compile(r'christmas|xmas|x-mas|\bnoel\b|santa claus|\bsanta\b(?!\s+(cruz|fe|monica|barbara|ana|rosa|clara))|yule', re.I)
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


def main():
    d = json.load(gzip.open(os.path.join(HERE, 'details.json.gz'), 'rt', encoding='utf-8'))
    items, groups = d['items'], d['groups']
    held_path = os.path.join(HERE, 'held.json')
    held = json.load(open(held_path)) if os.path.exists(held_path) else {'stations': {}, 'files': {}}
    hold_st = {k.lower(): v for k, v in held['stations'].items()}
    hate = screen_terms()
    progs, fills, hols, report = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    seen = set()

    def screened(ident, f, *names):
        """Whether the private screen holds this recording; its key in held.json is a hash, so no screened name is committed."""
        k = ident + '#' + hashlib.sha1((ident + '/' + f['name']).encode()).hexdigest()[:12]
        if k in held['files'] or (hate and hate.search(' '.join([*names, f['name'], f.get('title') or '']))):
            held['files'][k] = 'hateful (screened)'
            report['held'].append((ident, k, '(screened)', 'hateful (screened)', round(f['secs'] / 60)))
            return True
        return False

    def add_prog(g, ident, f, st, line, hk=None):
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
        if FMIN <= f['secs'] <= FMAX and not screened(ident, f, title, line) and not hold_st.get(title.lower()):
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
        if r['metadata'].get('uploader') == 'm_a_todd@comcast.net':
            names = [re.sub(r'(?i)^pr?ir?ate radio:?\s*', '', x) for x in names]
        if ident in RAGNAR: names = [x for x in [f.get('title'), f['name']] if x]
        score = lambda a: sum(1 for k in ('khz', 'date', 'utc', 'mode') if a.get(k)) + (0.5 if a.get('st') else 0)
        name = max(names, key=lambda x: score(parse(x)))
        if ident in NASP:
            base = re.sub(r'(\.mp3)+$', '', f['name'], flags=re.I)
            a = {'st': tidy_station(re.split(r'-|#', base)[0]) or tidy_station(base), **({'date': m.group(1)} if (m := re.search(r'(19[89]\d|200[0-2])', base)) else {})}
        else:
            a = parse(name)
            for other in names:  # what the chosen name lacks, another may give
                for k, v in parse(other).items(): a.setdefault(k, v)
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
    for f in files(items[SEALORD_STUDIO]):
        if not MIN <= f['secs'] <= MAX: continue
        base = re.sub(r'\.mp3$', '', f['name'], flags=re.I)
        st, _, show = base.partition(' - ')
        y = re.search(r'\b(19[89]\d|20[0-2]\d)\b', base)
        show = re.sub(r'\b(19[89]\d|20[0-2]\d)\b', '', show).strip(' -,')
        add_prog('s', SEALORD_STUDIO, f, tidy_station(st) if st.isupper() and len(st) > 5 else st.strip(),
                 ' · '.join(x for x in ['Studio tape', show, y.group(1) if y else ''] if x), holiday_kind(base))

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

    # --- Write
    cat = {'k': 'numbers', 'p': [{'i': i, 'g': g, 'e': e} for (g, i), e in sorted(progs.items(), key=lambda x: (x[0][0], x[0][1]))],
           'f': [{'i': i, 'k': k, 'e': e} for (k, i), e in sorted(fills.items())],
           'h': [{'i': i, 'g': g, 'k': k, 'e': e} for (g, i, k), e in sorted(hols.items(), key=lambda x: (x[0][2], x[0][0], x[0][1]))]}
    with open(os.path.join(ROOT, 'catalog', 'numbers.json'), 'w', encoding='utf-8') as fh:
        fh.write('{"k":"numbers","start":"' + START + '",\n"p":[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in cat['p']) + '],\n"f":[\n'
                 + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in cat['f']) + '],\n"h":[\n'
                 + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in cat['h']) + ']}\n')
    json.dump({'stations': held['stations'], 'files': dict(sorted(held['files'].items()))}, open(held_path, 'w'), indent=1, ensure_ascii=False)
    if hate:  # no screened name in the committed report
        for k, rows in report.items():
            report[k] = [tuple('[screened name]' if isinstance(x, str) and hate.search(x) else x for x in r) for r in rows]
    write_report(cat, report)


def write_report(cat, report):
    L = []
    w = L.append
    hrs = lambda es: sum(float(e.split('|')[1]) for e in es) / 3600
    w('# 6925: the library\n')
    for g, label in [('n', 'North American pirates, off the air'), ('s', 'Studio tapes (Sealord)'), ('u', '1960s British offshore stations')]:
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
    print('\n'.join(l for l in L if l.startswith('## ')))


def measure_list():
    """The measuring machines' list (numbers-measure.yml): every file in catalog/numbers.json as committed."""
    cat = json.load(open(os.path.join(ROOT, 'catalog', 'numbers.json')))
    pool = {'n': 'pirates', 's': 'studio', 'u': 'offshore'}
    files = [{'pool': pool[p['g']], 'id': p['i'], 'f': e.split('|')[0], 'd': round(float(e.split('|')[1])), 't': e.split('|')[2]} for p in cat['p'] for e in p['e']]
    files += [{'pool': x['k'], 'id': x['i'], 'f': e.split('|')[0], 'd': round(float(e.split('|')[1])), 't': e.split('|')[2]} for x in cat['f'] for e in x['e']]
    files += [{'pool': 'holiday', 'id': p['i'], 'f': e.split('|')[0], 'd': round(float(e.split('|')[1])), 't': e.split('|')[2]} for p in cat.get('h', []) for e in p['e']]
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    json.dump({'made': 'numbers', 'seed': 0, 'pools': {}, 'files': files}, open(os.path.join(ROOT, 'dist', 'numbers-all.json'), 'w'))
    print(len(files), 'files,', round(sum(x['d'] for x in files) / 3600), 'hours', flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--list']:
        measure_list()
    else:
        main()
