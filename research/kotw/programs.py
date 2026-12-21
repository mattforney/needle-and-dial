#!/usr/bin/env python3
"""KOTW's programs: what the Internet Archive holds for a small-town, full-service radio day (the library survey's eighth
pass, Matt's go-ahead of 21 Dec 2026).

KOTW is 840's daytimer, licensed to Ottumwa, Iowa: news, sports, music, talk and local programs, sunrise to sunset
(docs/schedule.md). The earlier passes (research/library/survey.py: fullservice, dayprograms, dayservice, smalltown,
dayshows, features) read each kind's 400 most downloaded items, and counted the small stations' own collections by the
words in their titles. This pass lists those collections item by item, looks for the programs such a station carried by
name, and reads the ones worth a slot whole.

Runs on GitHub's servers, which can reach the Archive (library-survey.yml's kotw_ parts). Each part writes
research/library/kotw_<part>.json.gz, for a builder to read, and kotw_<part>.md, the summary:

  titles    every item in the small stations' collections: title, date, size, licence, and whether it's stream-only
  names     the programs a small-town daytimer carried, searched for by name: how many items, and the 100 most downloaded
  podcasts  American stations' own shows among the Archive's podcasts, counted by the station

    python3 research/kotw/programs.py PART [PART ...]

Licences are what the uploaders marked. Nothing here is checked for rights, and nothing is picked.
"""
import os
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'library'))
import survey as library  # noqa: E402  (its requests, its readings of an item, and where it writes)

library.UA = 'radio-program-survey/1.0'  # what the Archive is told is asking: the script, and no one's name

# The small stations' own collections in the Archive's Radio Station Archives (the fourth pass's station map), and two
# or three others there whose shows would suit a small station.
STATIONS = {
    'kdthradio': 'KDTH 1370, Dubuque, Iowa',
    'kornradio': 'KORN 1490 and KQRN, Mitchell, South Dakota',
    'kornamradio': 'KORN 1490, Mitchell, South Dakota (its second collection)',
    'wkacarchive': 'WKAC 1080, Athens, Alabama',
    'kbndarchive': 'KBND 1110, Bend, Oregon',
    'quicksie983': 'Quicksie 98.3, Elizabethtown, Kentucky',
    'wjzmarchive': 'WJZM 1400, Clarksville, Tennessee',
    'wjms-radio': 'WJMS',
    'kskqradio': 'KSKQ, Ashland, Oregon (community)',
    'crapfromthepast': 'Crap From the Past, KFAI, Minneapolis (community)',
    'danradiosports': 'Dan Radio Sports',
    'radiofreecrockett': 'Radio Free Crockett: Small Town, Big Vibes',
    'dougthethug': 'Doug the Thug, Minnesota (community)',
    'wmbcradio': 'WMBC',
    'wtfrarchive': 'WTFR',
    'greenlightradio': 'Green Light Radio, Colorado',
    'ksav-radio': 'KSAV',
}

# Call letters of small and middling stations around Ottumwa, as titles and creators would give them; those that are
# words, or mostly mean something else, are left out (WHO is asked for with its frequency or its city).
IOWA = ('KBIZ KLEE KTWA KRKN KOTM KIIC KMCD KILJ KBUR KCPS KOKX KXIC KCJJ KROS KSTT WDBQ KDTH KOEL KXEL KWLO KCRG WMT KMAQ KCII KGRN KCOB '
        'KFJB KASI KWBG KDLS KJAN KMA KOAK KCSI KSOM KVFD KWMT KLGA KGLO KRIB KCHA KDEC KNEI KCIM KDSN KSCJ KMNS KWSL KLEM KICD KILR KAYL KCHE '
        'KIWA KSOU KRNT KIOA KSO KCBC KWKY KRNQ KSIB KNIA KRLS KDMG KWPC KFMH KBOE KCOG KMGO KLYF KHAK').split()
NEIGHBORS = {
    'Missouri and Illinois': ('KTTN KIRX KMZU KWIX KRES KHMO KGRC WTAD WGIL WMOI WRAM WKEI WLPO WSMI WLDS WJPF WDWS WLBK WRMN KWTO KFEQ KFRU KTGR '
                              'KWOS KLIK KSIS KDRO KMMO KAAN KJPW KFVS KZIM KREI WCIL WGEM WDAN WVLN WFIW WTAX WMAY WJBC WZOE WGFA WPXN').split(),
    'Wisconsin and Minnesota': ('WPRE WRCO WDLB WFAW WCLO WBEV WTTN WIBA WTDY WAXX WBIZ WOMT WCUB WHBL KNUJ KDHL KAUS KTOE KWLM KLGR KMRS KDMA KWOA '
                                'KRFO KASM KBEW KFIL KAGE KWNO KROC KOLM KATE KSUM KYSM KNSP WJON KFAM KVBR KBUN KLIZ KKIN WELY WEBC KDAL').split(),
    'The Dakotas, Nebraska and Kansas': ('KWAT WNAX KOLT KTIC KTCH KJSK KRVN KORN KQRN KIJV KOKK KGIM KSDN KELO KSOO KCCR KGFX KOTA KBHB KFYR KXMR '
                                         'KFGO KOVC KSJB KDIX KNOX KMMJ KRGI KGFW KNCY KFAB KLIN KFOR KSAL KVGB KINA KNCK KLOE KXXX KGGF KIUL').split(),
}


def named(*names, more=''):
    """A search for any of these as a phrase in an item's title or its creator."""
    any_ = ' OR '.join(f'"{n}"' if re.search(r'\W', n) else n for n in names)
    return f'mediatype:audio AND (title:({any_}) OR creator:({any_})){" " + more if more else ""}'


YEARS_70S_ON = ' OR '.join(str(y) for y in range(1970, 2020))
GAME = '"radio broadcast" OR "radio broadcasts" OR "radio network" OR "radio call" OR radio OR wgn OR wmaq OR kmox OR wcco OR wlw OR wjr OR wtmj OR kmbz OR "play by play"'
# (use in the day, what's asked for, the search)
NAMES = [
    # Local
    ('Local', 'Ottumwa, in any field', 'mediatype:audio AND (title:ottumwa OR creator:ottumwa OR subject:ottumwa OR description:ottumwa)'),
    ('Local', 'Iowa stations, by call letters', named(*IOWA)),
    ('Local', 'WHO, Des Moines', named('who radio', '1040 who', 'who 1040', 'who des moines', 'newsradio 1040', 'the big show', more='AND (title:(iowa OR farm OR who OR moines) OR description:(iowa OR moines))')),
    ('Local', 'Iowa on the radio', 'mediatype:audio AND title:iowa AND (subject:radio OR title:radio OR collection:(radioprograms OR airchecks OR radiostationarchives))'),
    *(('Local', f'{k}: stations, by call letters', named(*v)) for k, v in NEIGHBORS.items()),
    ('Local', 'Hometown and small-town radio', 'mediatype:audio AND (title:("hometown radio" OR "small town radio" OR "small-town radio" OR "local radio" OR "daytimer" OR "full service radio") '
     'OR subject:("small town radio" OR "small market radio" OR "hometown radio"))'),
    ('Local', 'Radio homemakers and Kitchen-Klatter', 'mediatype:audio AND (title:("kitchen klatter" OR "kitchen-klatter" OR "radio homemaker" OR "radio homemakers" OR "evelyn birkby" OR '
     '"billie oakley" OR "leanna driftmier" OR "homemaker visit") OR subject:("kitchen klatter" OR "radio homemakers"))'),
    ('Local', 'Church services and Sunday mornings on small stations', 'mediatype:audio AND title:(radio OR broadcast) AND title:("church service" OR "worship service" OR "sunday morning service" OR "morning worship")'),
    ('Local', 'Letters to Santa', 'mediatype:audio AND title:("letters to santa" OR "santa calls" OR "calls from santa") AND NOT collection:oldtimeradio'),
    ('Local', 'Parades, fairs and auctions', 'mediatype:audio AND title:("county fair" OR "state fair" OR "radio auction" OR "tractor pull" OR "homecoming parade" OR "pancake day") AND (title:radio OR subject:radio OR collection:(airchecks OR radiostationarchives))'),
    # Farm and home
    ('Farm', 'Farm features and commentators', named('baxter black', 'american countryside', 'andrew mccrea', 'orion samuelson', 'max armstrong', 'agritalk', 'agri talk', 'ken root', 'farm journal', 'brownfield ag', 'pam jahnke',
                                                     'linder farm network', 'national farm report', 'farm bureau', 'successful farming', 'rfd illinois', 'market to market', 'closing market report', 'commodity week')),
    ('Farm', 'Farm and home hours, by subject', 'mediatype:audio AND subject:("farm radio" OR "farm broadcasting" OR "agricultural radio" OR "farm report" OR "farm news" OR "ag news")'),
    ('Home', 'Garden and home shows', named('garden show', 'gardening show', 'yard and garden', 'horticulture hotline', 'garden line', 'gardenline', 'plant doctor', 'the garden doctor', 'jerry baker', 'ralph snodsmith', 'on the house', 'home handyman')),
    ('Outdoors', 'Fishing and hunting shows', named('in-fisherman', 'in fisherman', 'outdoorsman', 'fishing report', 'hunting and fishing', 'outdoors radio', 'outdoor radio', 'bassmaster', 'tony dean', 'fishing show', 'outdoors show')),
    # Features and commentary
    ('Features', 'Earl Nightingale, Our Changing World', named('earl nightingale', 'our changing world')),
    ('Features', "Dick Orkin: Chickenman and The Tooth Fairy", named('chickenman', 'dick orkin', 'chicken man')),
    ('Features', "Reagan's radio commentaries", 'mediatype:audio AND title:reagan AND title:(commentary OR commentaries OR viewpoint OR "radio address")'),
    ('Features', 'Network commentators', named('osgood file', 'charles osgood', 'dan rather reporting', 'charles kuralt', 'andy rooney', 'walter cronkite', 'harry reasoner', 'first line report', 'douglas edwards', 'lowell thomas', 'jim hightower')),
    ('Features', 'Daily features', named('ripley\'s believe it or not', 'believe it or not', 'old farmers almanac', 'farmers almanac', 'ann landers', 'dear abby', 'heloise', 'stardate', 'earth and sky', 'point of law', 'mother earth news',
                                         'this day in history', 'today in history', 'earl pitts', 'engines of our ingenuity', 'joyce brothers')),
    # Talk
    ('Talk', 'Advice and call-in shows', named('bruce williams', 'dean edell', 'joy browne', 'clark howard', 'dave ramsey', 'kim komando', 'laura schlessinger', 'sally jessy raphael', 'the money show', 'car show', 'car doctor', 'car clinic',
                                               'computer america', 'mr fix it')),
    ('Talk', 'Midday talk hosts', named('chuck harder', 'for the people', 'ed schultz', 'neal boortz', 'gordon liddy', 'michael reagan', 'ken hamblin', 'oliver north', 'blanquita cullum', 'michael medved', 'dennis prager', 'mike gallagher',
                                        'glenn beck', 'thom hartmann', 'bill bennett', more='AND (subject:radio OR title:(radio OR show) OR collection:(radioprograms OR podcasts OR airchecks))')),
    ('Talk', 'Local talk and call-in', 'mediatype:audio AND title:("talk of the town" OR "party line" OR "open line" OR "sound off" OR "coffee talk" OR "coffee break" OR "coffee time" OR "town talk" OR "speak out" OR "call-in show" OR '
     '"community forum" OR "let\'s talk") AND (subject:radio OR title:radio OR collection:(radioprograms OR airchecks OR radiostationarchives))'),
    # Old-time radio as small stations reran it, and radio drama's 1970s revival
    ('Drama', 'When Radio Was and the like', named('when radio was', 'art fleming', 'stan freberg', 'chuck schaden', 'those were the days', 'radio spirits', 'imagination theatre', 'imagination theater', 'classic radio theater', 'wyatt cox',
                                                   'golden age of radio', 'the big broadcast')),
    ('Drama', "The 1970s' network drama", named('cbs radio mystery theater', 'radio mystery theater', 'cbsrmt', 'sears radio theater', 'mutual radio theater', 'zero hour', 'general mills radio adventure theater', 'cbs radio adventure theater',
                                                more='AND NOT title:(ringtone)')),
    # Music programs
    ('Music, country', 'Country countdowns', named('american country countdown', 'bob kingsley', 'country top 40', 'weekly country music countdown', 'crook and chase', 'crook & chase', 'nashville record review', 'country countdown', 'country music countdown')),
    ('Music, country', 'Live country and concert shows', named('live from gilleys', "live from gilley's", 'silver eagle', 'country closeup', 'country close-up', 'country close up', "country music's radio magazine", 'on a country road', 'lee arnold',
                                                             'country greats', 'solid gold country', 'ralph emery', 'nashville live', 'austin city limits')),
    ('Music, country', 'Public-service country shows', named('country crossroads', 'bill mack', 'country music time', 'country cooking', 'country cookin', 'nashville usa', 'army reserve presents', 'sounds of nashville', 'here\'s to veterans',
                                                          'heres to veterans', 'powerline', 'mastercontrol', 'master control', 'soundtrack five')),
    ('Music, country', 'Classic country hours', named('country oldies show', 'steve warren', 'classic country today', 'keith bilbrey', 'riders radio theater', 'rowdy yates', 'classic country', 'honky tonk', more='AND (subject:radio OR title:(radio OR show OR hour) OR collection:(radioprograms OR airchecks OR podcasts))')),
    ('Music, country', 'Barn dances and jamborees', named('renfro valley', 'renfro valley gatherin', 'wheeling jamboree', 'jamboree usa', 'midnite jamboree', 'midnight jamboree', 'grand ole opry', 'louisiana hayride', 'big d jamboree', 'ozark jubilee', 'woodsongs',
                                                        'iowa opry', 'barn dance')),
    ('Music, bluegrass', 'Bluegrass hours', 'mediatype:audio AND title:(bluegrass) AND (title:(show OR hour OR radio OR jamboree OR breakdown) OR subject:radio OR collection:(radioprograms OR podcasts OR airchecks))'),
    ('Music, standards', 'Big bands and standards', named('big band jump', 'don kennedy', 'music of your life', 'swingin years', "swingin' years", 'chuck cecil', 'make believe ballroom', 'sounds of sinatra', 'sid mark', 'the great sounds', 'ray otis',
                                                        'danny stiles', 'music museum', 'big band show', 'big band hour', 'big band sounds', 'rich conaty')),
    ('Music, polka', 'Polka and old-time', named('big joe polka', 'polka party', 'polka time', 'polka show', 'polka hour', 'polka jamboree', 'mollie b', 'jimmy sturr', 'polka parade', 'polka radio', 'old time music hour', 'dutchmen', 'whoopee john',
                                                 'frankie yankovic', 'polka')),
    ('Music, oldies', 'Oldies and countdown shows', named('dick bartley', 'supergold', 'cousin brucie', 'solid gold saturday night', 'rock roll and remember', 'rock, roll and remember', 'rock roll & remember', 'national music survey', 'dick clark',
                                                       'soundtrack of the sixties', 'soundtrack of the 60s', 'lost 45s', 'barry scott', 'countdown america', 'john leader', 'scott shannon', "rockin' america", 'rockin america', 'wolfman jack')),
    ('Music, oldies', "Casey Kasem's countdowns", named('casey kasem', 'american top 40', "casey's top 40", "casey's hot 20", 'american top 20', 'american top 10')),
    ('Music, oldies', 'Radio documentaries of pop', named('history of rock and roll', 'history of rock & roll', "history of rock 'n' roll", 'history of rock n roll', 'pop chronicles', 'john gilliland', 'elvis presley story', 'the elvis hour', 'golden years', 'time capsule',
                                                        more='AND (subject:radio OR title:(radio OR story OR chronicles OR history) OR collection:(radioprograms OR airchecks))')),
    ('Music, novelty', 'Dr. Demento', named('dr. demento', 'dr demento', 'doctor demento')),
    # Sundays
    ('Religious', 'Gospel music hours', named('gospel greats', 'paul heil', 'gospel jubilee', 'southern gospel', 'gospel hour', 'gospel train', 'gospel caravan', 'singing news', 'heavens jubilee', 'gospel singing jubilee',
                                              more='AND (subject:radio OR title:(radio OR show OR hour OR program OR jubilee) OR collection:(radioprograms OR airchecks OR radiostationarchives))')),
    ('Religious', 'Preachers and Bible programs', named('lutheran hour', 'back to the bible', 'hour of decision', 'thru the bible', 'vernon mcgee', 'haven of rest', 'baptist hour', 'radio bible class', 'chapel of the air', 'insight for living',
                                                        'old fashioned revival hour', 'charles fuller', 'theodore epp', 'warren wiersbe', "children's bible hour", 'childrens bible hour', 'voice of prophecy', 'the quiet hour', 'the protestant hour',
                                                        'sacred heart program', 'ave maria hour', 'billy graham')),
    ('Religious', 'Unshackled', named('unshackled', more='AND (creator:("pacific garden mission" OR unshackled) OR subject:(radio OR christian OR "pacific garden mission") OR description:"pacific garden")')),
    ('Religious', 'Choirs and quiet hours', named('music and the spoken word', 'mormon tabernacle choir', 'spoken word', 'hymn time', 'hymns of faith', 'hymn sing', 'old time gospel hour', more='AND (subject:radio OR title:(radio OR broadcast OR program))')),
    # Sports
    ('Sports', 'Baseball, 1970 on', f'mediatype:audio AND title:(cubs OR "white sox" OR cardinals OR royals OR twins OR brewers OR baseball OR "world series" OR nlcs OR alcs OR "all-star game") AND title:({GAME}) AND title:({YEARS_70S_ON})'),
    ('Sports', 'Baseball games, 1970 on, by date', 'mediatype:audio AND (title:(baseball OR "white sox" OR cubs OR cardinals OR royals OR twins OR brewers) OR subject:("baseball" OR "major league baseball" OR mlb)) AND subject:(radio OR broadcast OR "radio broadcast" OR "play by play") '
     'AND date:[1970-01-01 TO 2015-12-31]'),
    ('Sports', 'Harry Caray, Jack Buck, Bob Uecker and the rest', named('harry caray', 'jack buck', 'mike shannon', 'bob uecker', 'denny matthews', 'fred white', 'herb carneal', 'john gordon', 'jack brickhouse', 'vince lloyd', 'lou boudreau', 'pat hughes', 'ron santo', 'ernie harwell',
                                                                       'marty brennaman', 'joe nuxhall')),
    ('Sports', 'College football and basketball', f'mediatype:audio AND title:(hawkeyes OR "iowa state" OR cyclones OR nebraska OR huskers OR "notre dame" OR missouri OR "big ten" OR "big eight" OR drake OR "northern iowa" OR "rose bowl" OR "orange bowl" OR "cotton bowl") '
     f'AND title:(football OR basketball OR bowl OR game) AND title:({GAME} OR broadcast)'),
    ('Sports', 'Pro football on the radio', f'mediatype:audio AND title:(bears OR packers OR chiefs OR vikings OR "super bowl" OR nfl) AND title:({GAME} OR broadcast)'),
    ('Sports', 'High school baseball and softball', 'mediatype:audio AND title:(baseball OR softball) AND title:("high school" OR hs OR varsity OR sectional OR district OR regional OR substate OR "state tournament" OR legion OR "little league")'),
    ('Sports', 'High school football', 'mediatype:audio AND title:football AND title:("high school" OR hs OR varsity OR homecoming OR playoff OR playoffs OR "friday night")'),
    ('Sports', 'High school wrestling, volleyball, track and soccer', 'mediatype:audio AND title:(wrestling OR volleyball OR track OR soccer) AND title:("high school" OR hs OR varsity OR "state tournament" OR "dual meet" OR substate)'),
    ('Sports', 'Auto racing', named('indianapolis 500', 'indy 500', 'motor racing network', 'performance racing network', 'daytona 500', 'mrn radio', 'knoxville nationals', 'sprint car', 'nascar', more='AND (title:(radio OR broadcast OR race) OR subject:radio)')),
    # Music that is ours to play: the military's bands, whose recordings are public domain
    ('Music, free', "The military's country and bluegrass", named('silver wings', 'country current', 'six string soldiers', 'six-string soldiers', 'army field band', 'the volunteers', 'downrange', 'united states navy band country current',
                                                                more='AND (creator:(army OR navy OR "air force" OR marine OR military OR band) OR title:(army OR navy OR "air force" OR marine OR band) OR subject:(military OR "air force" OR army OR navy))')),
    ('Music, free', "The military's big bands", named('airmen of note', 'jazz ambassadors', 'navy commodores', 'the commodores', 'army blues', 'falconaires', 'jazz knights', 'noteables', 'dimensions in blue')),
    ('Music, free', "The military's bands, all", 'mediatype:audio AND creator:("united states air force" OR "u.s. air force" OR "us air force" OR "united states army" OR "u.s. army" OR "united states navy band" OR "u.s. navy band" OR "united states marine band" OR "coast guard band")'),
    ('Music, free', 'Country, bluegrass and folk under Creative Commons', 'mediatype:audio AND licenseurl:*creativecommons* AND subject:(country OR bluegrass OR americana OR honkytonk OR "country music" OR "old-time") AND subject:(music OR country OR album) AND NOT collection:(etree OR podcasts OR librivoxaudio)'),
    ('Music, free', 'Polka and brass under Creative Commons', 'mediatype:audio AND licenseurl:*creativecommons* AND (title:polka OR subject:polka) AND NOT collection:(podcasts OR librivoxaudio)'),
    ('Music, free', 'Bluegrass and country in the Live Music Archive', 'collection:etree AND subject:(bluegrass OR country OR "old time" OR americana)'),
]
FIELDS = 'identifier,title,creator,date,year,downloads,item_size,licenseurl,collection'
KEEP = 100  # of each search's items, the most downloaded, kept by title


def when(r):
    """The date a row's title gives, else the item's own."""
    return library.any_date(library.text(r.get('title'))) or library.text(r.get('date'))[:10] or str(r.get('year') or '')


def row(r):
    """An item as the lists keep it: identifier, title, creator, date, downloads, size in MB, licensed, collections."""
    return [r['identifier'], library.text(r.get('title'))[:160], library.text(r.get('creator'))[:80], when(r), int(r.get('downloads') or 0), round(int(r.get('item_size') or 0) / 1e6, 1),
            int(bool(r.get('licenseurl'))), [c for c in library.lst(r.get('collection')) if not c.startswith('fav-')][:4]]


def years(rows):
    ys = sorted(int(r[3][:4]) for r in rows if r[3][:4].isdigit() and 1920 <= int(r[3][:4]) <= 2029)
    return f'{ys[0]}–{ys[-1]} (most {ys[len(ys) // 2]})' if ys else ''


def titles():
    """Every item in each small station's collection, by title, and what its titles say it holds."""
    data, L = {}, ["# KOTW's programs: the small stations' own collections, item by item", '',
                   "KOTW is a small-town, full-service daytimer in Ottumwa, Iowa. Its local half has to come from small stations' own recordings, which they keep in the Archive's Radio Station Archives, a collection each. Every item in the "
                   'collections below, by its title: its programs (a title without its dates and numbers), with how many items each has and their years. Nothing is read whole here, so the sizes are in gigabytes, not hours.', '',
                   '| Collection | Station | Items | Stream-only | Licensed | GB | Years (titles, else the items\' dates) |', '|---|---|---|---|---|---|---|']
    sections = []
    for c, station in STATIONS.items():
        try:
            rows = [row(r) for r in library.scrape(f'collection:{c} AND mediatype:audio', 'identifier,title,creator,date,downloads,item_size,licenseurl')]
            only = {r['identifier'] for r in library.scrape(f'collection:{c} AND mediatype:audio AND access-restricted-item:true', 'identifier')}
        except Exception as e:  # noqa: BLE001  (a collection the Archive won't list: say so and go on)
            data[c] = {'station': station, 'error': f'{type(e).__name__}: {e}'[:200]}
            L.append(f'| {c} | {station} | error: {library.cell(data[c]["error"], 80)} | | | | |')
            continue
        rows.sort(key=lambda r: (r[3], r[1]))
        data[c] = {'station': station, 'items': [r[:7] for r in rows], 'stream_only': sorted(only)}
        L.append(f'| {c} | {station} | {len(rows):,} | {len(only):,} | {sum(r[6] for r in rows):,} | {sum(r[5] for r in rows) / 1000:,.0f} | {years(rows)} |')
        by = defaultdict(list)
        for r in rows:
            by[library.series_stem(r[1])].append(r)
        sections += ['', f'## {station} ({c})', '', '| Program | Items | Years | GB | An item |', '|---|---|---|---|---|']
        sections += [f'| {library.cell(k, 60)} | {len(rs)} | {years(rs)} | {sum(r[5] for r in rs) / 1000:.1f} | {rs[0][0]} |' for k, rs in sorted(by.items(), key=lambda kv: -len(kv[1]))[:60]]
        print(f'{c}: {len(rows)} items', flush=True)
    library.write('kotw_titles', {'stations': data}, L + sections)


def names():
    """The programs a small-town daytimer carried, each searched for by name."""
    data, L = {}, ["# KOTW's programs: what such a station carried, searched for by name", '',
                   "Local stations of Ottumwa's kind and the syndicated programs they carried, by name: how many items the Archive has, and the most downloaded of them by title. A name can find things that aren't the program, so the "
                   'titles are there to tell. Nothing is read whole here.', '',
                   '| Use | What | Items | Of the 100 most downloaded: years | Licensed | Most downloaded |', '|---|---|---|---|---|---|']
    sections = []
    for use, label, q in NAMES:
        try:
            n, rows = library.found_count(q), [row(r) for r in library.search(q, FIELDS, rows=KEEP)]
        except Exception as e:  # noqa: BLE001  (a query the Archive refuses: say so and go on)
            data[label] = {'use': use, 'query': q, 'error': f'{type(e).__name__}: {e}'[:200]}
            L.append(f'| {use} | {label} | error: {library.cell(data[label]["error"], 80)} | | | |')
            continue
        data[label] = {'use': use, 'query': q, 'found': n, 'items': rows}
        L.append(f'| {use} | {label} | {n:,} | {years(rows)} | {sum(r[6] for r in rows)} | {"; ".join(library.cell(r[1], 50) for r in rows[:3])} |')
        sections += ['', f'## {label} ({use})', '', f'{n:,} items. The 40 most downloaded:', '', '| Item | Title | Creator | Date | MB | Licensed | Collections |', '|---|---|---|---|---|---|---|']
        sections += [f'| {r[0]} | {library.cell(r[1], 70)} | {library.cell(r[2], 30)} | {r[3]} | {r[5]:,.0f} | {"yes" if r[6] else ""} | {", ".join(r[7][:2])} |' for r in rows[:40]]
        print(f'{label}: {n} items', flush=True)
        time.sleep(library.PAUSE)
    library.write('kotw_names', {'searches': data}, L + sections)


# Radio stations among the podcasts: a creator that says it's radio, then only those with an American station's call
# letters or a place on the dial.
PODCASTS_Q = 'mediatype:audio AND collection:podcasts AND creator:(radio OR am OR fm OR newsradio OR newstalk OR "news talk" OR "talk radio" OR broadcasting)'
PAGES = 60  # of 10,000 items each, at most
CALL_LETTERS = re.compile(r'(?<![A-Za-z])[KW][A-Z]{2,3}(?![A-Za-z])')
ON_THE_DIAL = re.compile(r'\b(?:[5-9]\d0|1[0-7]\d0)\s?(?:AM|a\.m\.)|\bAM\s?(?:[5-9]\d0|1[0-7]\d0)\b|\b(?:8[89]|9\d|10[0-7])\.\d(?:\s?FM)?\b')


def podcasts():
    """American stations' own shows among the Archive's podcasts, by creator."""
    by, cursor, total = defaultdict(lambda: {'items': 0, 'years': Counter(), 'titles': [], 'first': ''}), None, 0
    for _ in range(PAGES):
        d = library.get('https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode(
            {'q': PODCASTS_Q, 'fields': 'identifier,title,creator,date', 'count': 10000, **({'cursor': cursor} if cursor else {})}))
        for r in d.get('items', []):
            total += 1
            who = library.text(r.get('creator'))[:80]
            if not (CALL_LETTERS.search(who) or ON_THE_DIAL.search(who)):
                continue
            c = by[who]
            c['items'] += 1
            c['first'] = c['first'] or r['identifier']
            if when(r)[:4].isdigit():
                c['years'][int(when(r)[:4])] += 1
            if len(c['titles']) < 8:
                c['titles'].append(library.text(r.get('title'))[:100])
        cursor = d.get('cursor')
        print(f'podcasts: {total:,} of {d.get("total")} items, {len(by)} stations', flush=True)
        if not cursor:
            break
    rows = sorted(by.items(), key=lambda kv: -kv[1]['items'])
    L = ["# KOTW's programs: stations' own shows among the podcasts", '',
         f"Every podcast item whose creator says it's radio ({total:,} items), kept where the creator gives an American station's call letters or a place on the dial: {len(rows):,} creators. Many of the Archive's podcasts are stream-only, "
         'which the radio can\'t play; that isn\'t counted here.', '', '| Creator | Items | Years (most) | An item | Titles |', '|---|---|---|---|---|']
    for who, c in rows[:400]:
        ys = sorted(c['years'].elements())
        L.append(f'| {library.cell(who, 60)} | {c["items"]:,} | {f"{ys[0]}–{ys[-1]} ({ys[len(ys) // 2]})" if ys else ""} | {c["first"]} | {library.cell("; ".join(c["titles"][:3]), 140)} |')
    library.write('kotw_podcasts', {'query': PODCASTS_Q, 'read': total, 'creators': {k: {**v, 'years': dict(v['years'])} for k, v in rows}}, L)


PARTS = {'titles': titles, 'names': names, 'podcasts': podcasts}


def main(asked):
    bad = [a for a in asked if a not in PARTS]
    if bad or not asked:
        sys.exit(f'{"unknown part " + ", ".join(bad) if bad else "which part"}? One or more of {" ".join(PARTS)}')
    for a in asked:
        t0 = time.time()
        PARTS[a]()
        print(f'{a}: {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
