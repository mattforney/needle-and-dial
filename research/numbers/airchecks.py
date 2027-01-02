# SPDX-License-Identifier: MPL-2.0
"""What a pirate aircheck's name says: the station, the frequency and mode it was heard on, and when (UTC).

Listeners name their recordings in a dozen ways; these are the ones in the Archive's pirate airchecks:
  DeadCatRadio6925Usb2211z-2228z05-23-09         Sealord: run together, the date MM-DD-YY last
  WDDR 6960 USB 0142z-0428z 08-07-22             Sealord, later
  Liquid Radio 6925 AM 2327 UTC 26 MAY 2024      most others since 2020
  Wolverine Radio 6.93506 MHz 16 Feb 12 0200 UTC SWLing Post
  Red Mercury Labs - 6.9251 MHz - 01:57 UTC Jan 27, 2013
  Wolverine-Radio_Angel-theme_6925U_3-20-11_0109z Canklecat: M-D-YY
  02/08/08 Mash Up Radio                         Ragnar Daneskjold: MM/DD/YY first
  BULL FROG RADIO-09-1994                        the North American Shortwave Pirates volumes
parse() returns what it finds of {st, khz, mode, utc, date}; date is YYYY-MM-DD, YYYY-MM or YYYY.
"""
import re

MON = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
MONTH = r'(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?'
# Words that stay as written when a run-together name is split and capitalized; short call-sign-like names go to capitals.
LOWER = {'of', 'and', 'on', 'in', 'via', 'for', 'to', 'de', 'la', 'el', 'del', 'from', 'with', 'then'}
NOT_CALL = {'weak', 'wild', 'pirate', 'radio', 'free', 'king', 'wave', 'wolf', 'kiss', 'echo', 'pirates', 'trance', 'twang', 'peace'}


def _yy(y):
    y = int(y)
    return y + (2000 if y < 70 else 1900) if y < 100 else y


def _date(y, m, d=None):
    y, m = _yy(y), int(m)
    if not (1 <= m <= 12 and 1960 <= y <= 2030) or (d is not None and not 1 <= int(d) <= 31):
        return None
    return f'{y:04d}-{m:02d}' + (f'-{int(d):02d}' if d is not None else '')


def split_words(s):
    """'DeadCatRadio' -> 'Dead Cat Radio'; 'Wolverine-Radio' -> 'Wolverine Radio'."""
    s = re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', s)
    s = re.sub(r'[_]+', ' ', s)
    s = re.sub(r'(?<=\w)-(?=\w)', ' ', s) if ' ' not in s.strip() or '-' in s and not re.search(r'\s-\s', s) else s
    return re.sub(r'\s+', ' ', s).strip(' -_.,')


def tidy_station(s):
    s = re.sub(r'\((?:tent|tentative)\.?\)|\(unscoped\)|\btent\.', '', s, flags=re.I)
    if '_' in s.strip('_ ') and not re.match(r'(?i)^(pirate|prate)_', s):
        s = s.strip('_ ').split('_')[0]  # Canklecat: Wolverine-Radio_Angel-theme -> Wolverine-Radio
    elif re.match(r'(?i)^(pirate|prate)_', s):
        s = '_'.join(s.split('_')[:3]) if s.lower().startswith('pirate_unid') else s.split('_', 2)[1] if s.count('_') > 1 else s
    shout = s.isupper() and len(s) > 5
    s = re.sub(r'^pirate radio:\s*', '', s, flags=re.I)
    s = split_words(s)
    words = s.split()
    if not words:
        return ''
    if len(words) == 1 and 2 < len(words[0]) <= 5 and words[0].isalpha() and words[0].lower() not in NOT_CALL:
        return words[0].upper()  # Wtcr -> WTCR
    out = []
    for k, w in enumerate(words):
        callish = bool(re.match(r'^[WKX][A-Z]{2,4}$|^\d+[A-Z]+$|^[A-Z]+\d+[A-Z]*$', w)) or (len(w) <= 3 and w.isupper() and w not in ('THE', 'OF', 'AND', 'ON'))
        if w.isupper() and len(w) > 1 and (callish or not shout) and not re.match(r'^(UNID|RADIO|SHORTWAVE|THE|OF|AND)$', w):
            out.append(w)  # KIPM, WTF, 77LJS, BOCHF
        elif k and (w.lower() in LOWER or (w.lower() in ('the', 'a') and out and out[-1] in LOWER)):
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:].lower() if w.isupper() or w.islower() else w[:1].upper() + w[1:])
    s = ' '.join(out)
    s = re.sub(r'\bUnid\b', 'UNID', s)
    s = re.sub(r'\bAm (Radio)\b', r'AM \1', s)
    return s


def parse(text):
    """The station, frequency (kHz), mode, time (HH:MM UTC) and date in an aircheck's name, as far as it gives them."""
    t = re.sub(r'\.mp3$', '', text.strip(), flags=re.I)
    t = t.replace('–', '-')
    out = {}
    # Frequency: 6.925 MHz, 6925 kHz / 6940k Hz, or 4-5 digits (with _1 or .1 tenths) followed by a mode
    m = re.search(r'(?<![\d.])(\d{1,2}\.\d{1,6})\s*m\s?hz', t, re.I)
    if m:
        out['khz'] = round(float(m.group(1)) * 1000, 2)
        fpos = m.start()
    else:
        m = (re.search(r'(?<![\d.])(\d{4,5})(?:[._](\d{1,3}))?\s*k\s?hz', t, re.I)
             or re.search(r'(?<![\d.:])(\d{4,5})(?:[._](\d{1,3}))?v?(?:\s?[-/&_]\s?\d{4,5}(?:\.\d+)?)*\s*(usb|lsb|am|fm|u|l|cw)(?![a-z])', t, re.I)
             or re.search(r'(?<=_)(\d{4,5})(?=_)', t)
             or re.search(r'(?<=[a-z]-)(?!19[6-9]\d|20[0-3]\d)(\d{4,5})(?=_)', t, re.I)  # Canklecat's Hello-Itasca-6925_7-3-12
             or re.search(r'(?<![\d.:])(\d{4,5})(?:[._](\d{1,3}))?v?(?=(?:usb|lsb|am|u)(?:[-_]?(?:usb|am))?\d)', t, re.I)
             or re.search(r'(?<=[a-z ])(?!19[6-9]\d\b|20[0-3]\d\b)(\d{4,5})(?:[._](\d{1,3}))?v?(?:-\d{4,5})*(?=\s|$)(?!\s*(?:utc|z\b))', t, re.I))
        if m and 1600 <= int(m.group(1)) <= 30000:
            g2 = m.group(2) if m.re.groups >= 2 else None
            out['khz'] = float(m.group(1) + ('.' + g2 if g2 else ''))
            fpos = m.start()
        else:
            m, fpos = None, None
    mm = re.search(r'(?<=\d)v?(?:\s?[-/&_]\s?\d{4,5}(?:\.\d+)?)*\s*(?:k\s?hz|m\s?hz)?\s*[-_ ]?\s*(am-usb|usb-am|usb|lsb|am|cw)(?![a-z])', t[fpos:] if fpos is not None else '', re.I) if fpos is not None else None
    if mm:
        out['mode'] = mm.group(1).upper()
    elif fpos is not None and re.match(r'\d{4,5}(?:[._]\d{1,3})?u(?![a-z])|\d{4,5}lsb', t[fpos:], re.I):
        out['mode'] = 'USB'
    # Time
    tm = (re.search(r'(?<!\d)([01]\d|2[0-3]):?([0-5]\d)(?:\.[0-5]\d)?\s*(?:utc|z\b|gmt)', t, re.I)  # 0124.26 UTC has its seconds
          or re.search(r'(?<!\d)([01]\d|2[0-3])([0-5]\d)z', t, re.I))
    if tm:
        out['utc'] = f'{tm.group(1)}:{tm.group(2)}'
    # Date
    pats = [
        # 23 Dec 2012, 23-Dec-12, and run together as some listeners write it, 23DEC12 (audit T6)
        (rf'(?<!\d)(\d{{1,2}})[ -]?{MONTH}[ -,]*(\d{{4}}|\d{{2}})(?!\d)', lambda g: _date(g[2], MON[g[1][:3].lower()], g[0])),
        (rf'{MONTH}\s+(\d{{1,2}}),?\s+(\d{{4}})', lambda g: _date(g[2], MON[g[0][:3].lower()], g[1])),
        (r'(?<!\d)(\d{2})-(\d{2})(?:_\d{2}(?:-\d{2})?)?-(\d{2})(?!\d)', lambda g: _date(g[2], g[0], g[1])),  # Sealord MM-DD-YY; a night
        # past midnight MM-DD_DD-YY, or MM-DD_MM-DD-YY into a new month (10-31_11-01-13: 31 Oct 2013, not 2001)
        (r'(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)', lambda g: _date(g[0], g[1], g[2])),                         # ISO
        (r'(?<!\d)(\d{1,2})[-/](\d{1,2})[-/](\d{2}|\d{4})(?!\d)', lambda g: _date(g[2], g[0], g[1])),          # M-D-YY, MM/DD/YY
        (rf'{MONTH}\s+(\d{{4}})', lambda g: _date(g[1], MON[g[0][:3].lower()])),
        (r'(?<!\d)(\d{2})-(19[6-9]\d|20[0-2]\d)(?!\d)', lambda g: _date(g[1], g[0])),                         # 09-1994
        (r'(?<![\d.])(19[6-9]\d|20[0-2]\d)(?![\d.])', lambda g: str(_yy(g[0]))),
    ]
    for p, f in pats:
        for dm in re.finditer(p, t, re.I):
            try:
                v = f(dm.groups())
            except (KeyError, ValueError):
                v = None
            if v:
                out['date'] = v
                break
        if 'date' in out:
            break
    # Station: what comes before the frequency, else before the first date or time; Ragnar's MM/DD/YY comes first
    head = t
    rd = re.match(r'^\s*(\d{1,2})/(\d{1,2})/(\d{2})\s+(.+)$', t)
    if rd:
        head = rd.group(4)
        head = re.split(r'\d{4,5}|\s\d{1,2}:\d{2}|\s\d{1,2}/\d', head)[0]
    elif fpos is not None:
        head = t[:fpos]
    else:
        cut = [x.start() for x in [re.search(r'(?<!\d)\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', t), re.search(r'\d{4}\s*(?:utc|z\b)', t, re.I),
                                   re.search(r'[-_ ]\d{2}[-_ ](?:19[6-9]\d|20[0-2]\d)\b', t),
                                   re.search(r'[-_ ](?:19[6-9]\d|20[0-2]\d)\b', t), re.search(r'(?<!\d)\d{1,2}\s?' + MONTH + r'\s?\d{2,4}', t, re.I),
                                   re.search(r'\d{4}-\d{2}-\d{2}', t)] if x]
        head = t[:min(cut)] if cut else t
    head = re.sub(r'(?i)\s*(?:\bon\b|\bvia\b)?\s*$', '', head)
    head = re.sub(r'[\s\-_,:]+(sw|shortwave)?[\s\-_,:]*$', lambda x: ' Shortwave' if x.group(1) and x.group(1).lower() == 'shortwave' else '', head, flags=re.I)
    st = tidy_station(head)
    if st:
        out['st'] = st
    return out


if __name__ == '__main__':
    tests = [
        'DeadCatRadio6925Usb2211z-2228z05-23-09', 'VoiceOfTheRunawayMaharishiMarathon6930Usb1926z-0037z02-12_13-11', 'Wtcr6925Usb0100z-0200z12-25-08',
        'CaptainRonShortwave6925_1Usb0042z-0114z11-18-10', 'TheCrystalShip5385_4Am2239z-2343z10-11-09', 'WDDR 6960 USB 0142z-0428z 08-07-22',
        'Sycko Radio 6935 AM 0234z-0240z 03-12-25', 'GrizzlyBearShortwave-coolAmRadioRelay18040Usb1607z-1737z09-22-12', 'UndercoverRadio6925Am-usb0227z-0229z11-02-12',
        'Liquid Radio 6925 AM 2327 UTC 26 MAY 2024', 'Captain Morgan Shortwave 6924.3 AM 0115 UTC 6 MAY 2024', 'WDOG 7380-7415 AM-USB 2307 UTC 23 SEP 2023',
        'Mix Radio International 25845-25848-25850-25855 2012 UTC 12 MAR 2023', 'KEAK The Spider (tent.) 6929.82v AM 1513 UTC 4 JUN 2023',
        'Wolverine Radio 6.93506 MHz 16 Feb 12 0200 UTC', 'Radio Casablanca 6940k Hz 17 April 15 0000 Z', 'Red Mercury Labs - 6.9251 MHz - 01:57 UTC Jan 27, 2013',
        'Hard Tack Radio 6.925 MHz 12 Apr 13 2310 Z', 'Wolverine-Radio_Angel-theme_6925U_3-20-11_0109z', 'KARR_metal_6925U_9-21-11_0200z_NR-to-isolate-buzz',
        'XFM_6960USB_9-3-11_0530z-0540z', '02/08/08 Mash Up Radio', 'Pan Global Radio 6925 usb 7/2/06Pan', 'TIER 09/09/06 00:53 utc', 'Channel Z 9/18/10',
        'BULL FROG RADIO-09-1994', 'WLIS-PIRATE IS PARTS 3&4-1995', 'Pee Wee Radio 6930 USB 0010 UTC 11 OCT 2020', 'UNID 6950 AM 0142 UTC 2 JUN 2023',
        'Radio Time Machine via Cloudsplitter Radio 6934.97 USB 2311 UTC 10 JUL 2023', 'Blue Ocean Radio 6925 USB 2012-09-06 0320z-0431z',
        'Jolly Roger Radio 6210 MHz 9 November 1980 2300 UTC', 'Radio Free 6955.0k Hz May 8, 2022', 'MysteryRadio00s', '77LJS 6930 USB 2039 UTC 17 AUG 2023',
        'Peepee Vagina Radio 6925 USB', 'RadioFreeWhatever6944_9Am0010z-0031z08-22-13', 'Eam6925Usb2353z-2355z02-22-13', 'Bochf6925Usb2341z-0023z08-30_31-13',
    ]
    for x in tests:
        print(f'{x[:60]:60} -> {parse(x)}')


# The same show twice (3 Dec): one tape in two collections, a cleaned copy beside its original, or two listeners'
# recordings of one broadcast. research/numbers/curate.py keeps one of each; tools/test_builders.py checks the catalog.
_stem = lambda f: re.sub(r'[^a-z0-9]', '', re.sub(r'(?:[_ -]?cleaned|_64kb|\.mp3)+$', '', f.lower()))
_day = lambda line: (m.group(1) if (m := re.search(r'\b(\d{1,2} [A-Z][a-z]{2} \d{4})\b', line)) else None)
_start = lambda line: (int(m.group(1)) * 60 + int(m.group(2)) if (m := re.search(r'\b(\d{2}):(\d{2}) UTC', line)) else None)


def same_show(a, b):
    """Whether two of 6925's catalog entries ("file|seconds|station|line") are one show twice: one file in two
    collections (the same name, extension, _64kb and "cleaned" aside, and a length within 1%), whatever each calls its
    station; or, for the same station and a length within 3%, the same file name or the same day with start times
    within ten minutes."""
    fa, sa, sta, la = a.split('|')[:4]
    fb, sb, stb, lb = b.split('|')[:4]
    da, db = float(sa), float(sb)
    if _stem(fa) == _stem(fb) and len(_stem(fa)) >= 8 and abs(da - db) <= 0.01 * max(da, db):
        return True
    if sta != stb or abs(da - db) > 0.03 * max(da, db):
        return False
    if _stem(fa) == _stem(fb):
        return True
    ta, tb = _start(la), _start(lb)
    return bool(_day(la)) and _day(la) == _day(lb) and ta is not None and tb is not None and min(abs(ta - tb), 1440 - abs(ta - tb)) <= 10


def keep_order(e):
    """Which copy of a show stays, after the kind of recording (research/numbers/curate.py: a studio tape, then the
    station's own copy, then a listener's): the original before a cleaned copy, then the line that says more (a
    frequency, a date, a time), then the longer recording."""
    f, secs, _, line = e.split('|')[:4]
    return ('cleaned' in f.lower(), -(len([x for x in line.split(' · ') if x]) + (_start(line) is not None)), -float(secs))
