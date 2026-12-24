#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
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

And the shows worth a slot, read whole, item by item: each show's episodes, their days and lengths, and which of them the
Archive gives anyone (a stream-only item or a private file can't play on the radio):

  kdth korn wkac kbnd wjzm quicksie kskq   each station's own shows, told apart by their titles
  music drama features sundays games       the programs the names search found, and small stations' own recordings
  airchecks                                music hours as American stations played them, 1980 to 2015

And one more way in, shows their makers post for any station to air:

  offered   the A-Infos Radio Project's (radio4all.net), counted by the series, and the ones that would suit sampled
  americana one of those the lineup took, Edge of Americana, read whole

    python3 research/kotw/programs.py PART [PART ...]

Licences are what the uploaders marked. Nothing here is checked for rights, and nothing is picked.
"""
import datetime
import os
import re
import statistics
import sys
import time
import urllib.parse
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'library'))
import survey as library  # noqa: E402  (its requests, its readings of an item, and where it writes)

library.UA = 'radio-program-survey/1.0'  # what the Archive is told is asking: the script, and no one's name

# The small stations' own collections in the Archive's Radio Station Archives (the fourth pass's station map), and two
# or three others there whose shows would suit a small station. (WTFR's, which the first run listed too, is left out: it's a
# white-supremacist network's, and nothing in it is for any station here.)
STATIONS = {
    'kdthradio': 'KDTH 1370, Dubuque, Iowa',
    'kornradio': 'KORN 1490 and KQRN, Mitchell, South Dakota',
    'kornamradio': 'KORN 1490, Mitchell, South Dakota (its second collection)',
    'wkacarchive': 'WKAC 1080, Athens, Alabama',
    'kbndarchive': 'KBND 1110, Bend, Oregon',
    'quicksie983': 'Quicksie 98.3, Elizabethtown, Kentucky',
    'wjzmarchive': 'WJZM 1400, Clarksville, Tennessee',
    'wjms-radio': 'WWOZ, New Orleans (community)',
    'kskqradio': 'KSKQ, Ashland, Oregon (community)',
    'crapfromthepast': 'Crap From the Past, KFAI, Minneapolis (community)',
    'danradiosports': 'Dan Radio Sports (in French)',
    'radiofreecrockett': 'Radio Free Crockett: Small Town, Big Vibes',
    'dougthethug': 'Doug the Thug, Minnesota (community)',
    'wmbcradio': 'WMBC',
    'greenlightradio': 'Green Light Radio, Denver (music)',
    'ksav-radio': 'KSAV (Internet radio: standards and big bands)',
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


# --- The shows worth a slot, read whole -------------------------------------------------------------------------------
#
# What the lists above can't say: how long an episode is, how many days a show has, and whether the radio can play it.
# Each part reads every one of its items' metadata and tells its episodes' days, from the item's title or its files'
# names. The stations write a day in every way there is ("VOTTS MAY 122022", "wjzm092016sop", "1110 KBND Your Town
# 2/13/12: ...", "Classifieds 12-11-10", "votts-jul22"), so the survey's any_date, which reads the Archive's own 98-03-12
# as a year first, won't do here: day_in reads them as an American station writes them, month first.
MONTH = r'(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
ISO = re.compile(r'(?<!\d)((?:19|20)\d\d)[-._ ]?(0[1-9]|1[0-2])[-._ ]?(0[1-9]|[12]\d|3[01])(?:\d{4})?(?!\d)')  # and its hour (KSKQ's 202009291000)
NAMED = re.compile(r'(?<![a-z])' + MONTH + r'[a-z]{0,6}[\s.,_:-]*(\d{1,2})(?:st|nd|rd|th)?(?:\s?-\s?\d{1,2})?[\s,._-]*((?:19|20)\d\d)(?!\d)')  # [a-z]{0,6}: KDTH's "Novermber"
NUMBERS = re.compile(r'(?<!\d)(\d{1,2})\s?[-/._ ]\s?(\d{1,2})\s?[-/._ ]\s?((?:19|20)\d\d|\d\d)(?!\d)')
RUN = re.compile(r'(?<!\d)(\d\d)(\d\d)((?:19|20)\d\d)(?!\d)|(?<!\d)(\d\d)(\d\d)[-._ ]?(\d\d)(?:\d|\d{3})?(?!\d)|(?<!\d)(\d)(\d\d)(\d\d)(?!\d)')  # 09212018, 092018 (and WJZM's 100213101), 92616
NO_YEAR = re.compile(r'(?<![a-z])' + MONTH + r'[\s.,_-]*(\d{1,2})(?:st|nd|rd|th)?(?![\d:])')
MONTH_YEAR = re.compile(r'(?<![a-z])' + MONTH + r'[\s,._-]+((?:19|20)\d\d)(?!\d)')
MONTH_OF = {m: i + 1 for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'))}


def real(y, m, d):
    """The day, if the calendar has it, as YYYY-MM-DD; a two-digit year from 40 up is the 1900s'."""
    y = int(y)
    try:
        return datetime.date(y if y > 99 else y + (1900 if y >= 40 else 2000), int(m), int(d)).isoformat()
    except ValueError:
        return ''


def day_in(s, uploaded=''):
    """The day a title or a file's name gives, as YYYY-MM-DD; a day without its year ("votts-jul22") is the last one by
    the day it was uploaded. Else the month or the year it gives, or ''."""
    s = re.sub(r'votts|(?:mon|tue|wed|thu|fri|sat|sun)(?=' + MONTH + r')', ' ', str(s or '').lower())  # words run into the month: VOTTSJUL, tihpodcastFriMar062020
    for m in ISO.finditer(s):
        if real(*m.groups()):
            return real(*m.groups())
    for m in NAMED.finditer(s):
        if real(m[3], MONTH_OF[m[1][:3]], m[2]):
            return real(m[3], MONTH_OF[m[1][:3]], m[2])
    for m in NUMBERS.finditer(s):
        if real(m[3], m[1], m[2]):
            return real(m[3], m[1], m[2])
    for m in RUN.finditer(s):
        a, b, c = [g for g in m.groups() if g]
        if real(c, a, b) or real(a, b, c):  # month first, else KBND's year first (130213)
            return real(c, a, b) or real(a, b, c)
    if len(uploaded) == 10:
        for m in NO_YEAR.finditer(s):
            for y in (int(uploaded[:4]), int(uploaded[:4]) - 1):
                d = real(y, MONTH_OF[m[1][:3]], m[2])
                if d and d <= uploaded:
                    return d
    m = MONTH_YEAR.search(s)
    if m:
        return f'{m[2]}-{MONTH_OF[m[1][:3]]:02d}'
    m = re.search(r'(?<!\d)(19[2-9]\d|20[0-2]\d)(?!\d)', s)
    return m[1] if m else ''


FILES_KEPT = 2500  # of one item, at most: a few hold thousands


def read_whole(md):
    """An item as these parts keep it: its episodes (one take of each track) with their days, and whether it plays."""
    it, up = library.item(md), library.text(md.get('metadata', {}).get('publicdate'))[:10]
    takes, whole = library.once(library.files(md)), day_in(it['title'], up)
    eps = []
    for f in takes[:FILES_KEPT]:
        own = day_in(re.sub(r'(_vbr)?\.mp3$', '', f['name'].split('/')[-1], flags=re.I), up)
        # Several files in an item, each by its own name; one, by the item's title, which says more
        day = (own if len(own) >= len(whole) else whole) if len(takes) > 1 else (whole if len(whole) >= len(own) else own)
        eps.append([f['name'], round(f['secs']), day, int(f['private'])])
    return {'title': it['title'][:140], 'date': it['date'][:10], 'uploaded': up, 'stream_only': it['restricted'], 'licensed': bool(it['licenseurl']), 'files': eps, 'more': max(0, len(takes) - FILES_KEPT),
            'about': it['description'][:300], 'tags': sorted({t for f in takes[:3] for t in (f['title'], f['album'], f['artist']) if t})[:6]}


def length(secs):
    return f'{secs // 3600}:{secs % 3600 // 60:02d}:{secs % 60:02d}' if secs >= 3600 else f'{secs // 60}:{secs % 60:02d}'


def tally(items):
    """What a show's items come to: its episodes the radio can play, their hours and lengths, and the days they're from."""
    eps = [e for r in items if 'files' in r and not r['stream_only'] for e in r['files'] if not e[3] and e[1] >= 20]
    secs, days = sorted(e[1] for e in eps), sorted({e[2] for e in eps if len(e[2]) == 10})
    on = Counter(datetime.date.fromisoformat(d).strftime('%a') for d in days)
    return {'items': len(items), 'errors': sum('error' in r for r in items), 'stream_only': sum(bool(r.get('stream_only')) for r in items), 'licensed': sum(bool(r.get('licensed')) for r in items),
            'episodes': len(eps), 'hours': round(sum(secs) / 3600, 1), 'median': round(statistics.median(secs)) if secs else 0, 'low': secs[len(secs) // 10] if secs else 0, 'high': secs[len(secs) * 9 // 10] if secs else 0,
            'days': len(days), 'first': days[0] if days else '', 'last': days[-1] if days else '', 'weekdays': {d: on[d] for d in ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun') if on[d]}}


def whole(part, heading, note, shows):
    """Reads each show's items whole and writes them: shows is a list of (use, name, how many items were found, identifiers)."""
    idents = list(dict.fromkeys(i for *_, ids in shows for i in ids))
    got = library.fetch(idents, part, read_whole)
    data = {}
    L = [f"# KOTW's programs: {heading}", '', note, '',
         "An episode is a recording the radio can play: an MP3 of 20 seconds or more, neither stream-only nor private. Its day is the one its title or its file's name gives. Typical lengths are the middle one, and the tenth and "
         'the ninetieth in a hundred. Licences are what the uploaders marked; nothing here is checked for rights, and nothing is picked.', '',
         '| Use | Show | Items (read) | Episodes | Hours | Typical length | Days | From | To | On | Licensed | Stream-only |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    abouts = []
    for use, name, found, ids in shows:
        items = [{'id': i, **got[i]} for i in ids]
        t = tally(items)
        data[name] = {'use': use, 'found': found, 'tally': t, 'items': items}
        L.append(f'| {use} | {library.cell(name, 70)} | {found:,}{f" ({len(ids):,})" if len(ids) != found else ""} | {t["episodes"]:,} | {t["hours"]:,} | {length(t["median"])} ({length(t["low"])} to {length(t["high"])}) | {t["days"]:,} | '
                 f'{t["first"]} | {t["last"]} | {" ".join(f"{d} {n}" for d, n in t["weekdays"].items())} | {t["licensed"]:,} | {t["stream_only"]:,} |')
        says = Counter(r['about'] for r in items if r.get('about')).most_common(3)
        tags = Counter(x for r in items for x in r.get('tags', [])).most_common(5)
        abouts += ['', f'**{library.cell(name, 90)}**: ' + '; '.join([f'"{library.cell(a, 260)}" ({n})' for a, n in says] + [f'tagged {library.cell(x, 60)} ({n})' for x, n in tags] or ['nothing said'])]
        print(f'{name}: {t["episodes"]} episodes, {t["hours"]} h', flush=True)
    library.write(f'kotw_{part}', {'shows': data}, L + ['', '## What their items say of them'] + abouts)


# Each station's shows, told apart by their titles: the first pattern that fits a title (in lower case) has it, and an
# empty pattern takes what's left.
STATION_SHOWS = {
    'kdth': (('kdthradio',), 'KDTH 1370, Dubuque, Iowa', [
        ('Talk', 'Voices of the Tri-States', r'vo+t+s?\b|votts|vtts|otts july|tts may|voices of the tri'),
        ('Religious', 'Father Time (Father Andy)', r'father time'),
        ('To hear', 'Big Broadcast', r'big ?bo?ro?adcast'),
        ('Health', 'Hartig Drug For Your Health', r'hartig|for your health'),
        ('Sports talk', "Coaches Show and Key City College reports", r'coach|key city|kccr|kccs|kccb|kcc?fb|hscs|preview show|preseason'),
        ('Sports', 'High school football', r'hsfb|football'),
        ('Sports', 'High school softball', r'softball|hssb|\bsb\b'),
        ('Sports', 'High school baseball', r'baseball|bsb'),
        ('Sports', 'High school basketball', r'basketball|bball|h?sg?bb|kcbb|wendy'),
        ('Everything else', "KDTH: everything else", ''),
    ]),
    'korn': (('kornradio', 'kornamradio'), 'KORN 1490, Mitchell, South Dakota (its two collections)', [
        ('Quiz', 'Quiz Bowl', r'quiz\s*bowl|bowl match|sodak 16 quiz'),
        ('Local government', 'Inside State Government', r'inside state gov|^isg\b'),
        ('Religious', 'Pathways to Peace', r'pathways to peace'),
        ('Talk', "Let's Talk (the mayor, Joe Childs and others)", r"let'?s talk|^lt\b|^joe childs"),
        ('Talk', 'Newsmakers', r'newsmakers?'),
        ('Talk', "Interviews with AAA's Shawn Steward and others, one at a time", r'steward|madc|avera|interview'),
        ('News', 'KORN News, a month at a time', r'korn news|news report|midday news'),
        ('Sports talk', 'KORN Sports, a month at a time', r'korn sports'),
        ('Sports talk', 'The Sports Block and The Sports Lounge', r'sports (?:block|lounge)|^segment|vandrovec|kolbe nelson|gaskins|travis kriens'),
        ('Sports talk', '5th Quarter Show', r'5th quarter|fifth quarter|quarter show'),
        ('Sports talk', 'Coaches shows', r'coach'),
        ('Talk', 'Taking Time with Travis', r'taking time'),
        ('Local government', 'Forums and debates', r'forum|debate|candidate|legislat|cracker ?barrel'),
        ('Sports', 'High school football', r'football'),
        ('Sports', 'High school volleyball', r'volleyball'),
        ('Sports', 'High school wrestling', r'wrestling'),
        ('Sports', 'Baseball: high school, Legion, state amateur', r'baseball|legion|amateur'),
        ('Sports', 'Softball', r'softball'),
        ('Sports', 'High school basketball', r'basketball|\b[gb]bb\b|sodak|classic'),
        ('Matches, sport not said', "KORN: matches whose titles don't say the sport", r'\bvs\b|\bat\b|\bversus\b'),
        ('Everything else', 'KORN: everything else', ''),
    ]),
    'wkac': (('wkacarchive',), 'WKAC 1080, Athens, Alabama', [
        ('Swap shop?', 'Classifieds', r'classified'),
        ('Sports talk', 'Tailgate Talk', r'tailgate talk'),
        ('Talk', 'WKAC Monday', r'wkac monday'),
        ('Farm and home', 'All About Horses', r'about horses'),
        ('Talk', 'Tennessee Valley Spotlight', r'valley spotlight'),
        ('Local government', 'Monday Morning with the Mayor', r'with the mayor'),
        ('Home', 'Two Thrifty Sisters', r'thrifty sisters'),
        ('Sports talk', 'PlayAction Sports Report', r'play ?action'),
        ('Sports talk', 'Coaches shows', r"coach"),
        ('Religious', 'New Hope Church of Christ', r'new hope'),
        ('Religious', 'Stephen Moll', r'moll\b'),
        ('Religious', 'Hays Mill', r'hays mill'),
        ('Religious', 'Other churches and ministries', r'intimacy with|lifeline|sandlin|crossroads|heart of the matter|church|ministr|baptist|gospel|vincent'),
        ('To hear', 'Mark White', r'mark white'),
        ('To hear', 'Cody Gross', r'cody gross'),
        ('To hear', 'Dan Williams, Ken Creel, Ben Harrison, Jerrod Hester, Collin Daly, Jim Swanner, Allen Creasy', r'dan williams|ken creel|ben harrison|hester|collin daly|swanner|creasy'),
        ('Sports', 'High school games', r'\bvs?\b|athens|limestone|ardmore|clements|elkmont|tanner|clemens|\babs\b|lauderdale|football|basketball|baseball|softball'),
        ('Everything else', 'WKAC: everything else', ''),
    ]),
    'kbnd': (('kbndarchive',), 'KBND 1110, Bend, Oregon', [
        ('Home', 'Cooking with Julia', r'julia'),
        ('Farm and home', 'Garden Talk with Doug Stott', r'garden'),
        ('Features', 'Central Oregon Insights', r'insights'),
        ('Arts', 'Heart of the Arts', r'heart of the arts'),
        ('Features', 'Take Five', r'take\s*(?:five|5)'),
        ('Talk', 'Your Town', r'[yt]?our ?t?o[wqe]+n|\byt\b'),
        ('Sports talk', 'KBND Sports', r'sports'),
        ('News', "KBND's newscasts", r'news'),
        ('Everything else', 'KBND: everything else', ''),
    ]),
    'wjzm': (('wjzmarchive',), 'WJZM 1400, Clarksville, Tennessee (its shows are named by letters)', [
        ('To hear', 'GMC', r'gmc'), ('To hear', 'ST, Sports Talk', r'(?<![a-z])st(?![a-z])|sports? ?talk'), ('To hear', 'TWT', r'twt'), ('To hear', 'CIR', r'(?<![a-z])cir(?![a-z])'), ('To hear', 'LONG', r'(?<![a-z])long'),
        ('Talk', 'MYB, Mind Your Business', r'myb|mind your business'), ('To hear', 'Grace', r'grace'), ('To hear', 'MWR', r'mwr'), ('To hear', 'TLOR', r'tlo?r'), ('Music', 'CC, a countdown a year', r'(?<![a-z])cc|classic ?countdown'),
        ('To hear', 'BTB', r'btb'), ('To hear', 'CA', r'(?<![a-z])ca(?![a-z])'), ('To hear', 'AP', r'(?<![a-z])ap(?![a-z])'), ('To hear', 'RR', r'(?<![a-z])rr(?![a-z])'), ('To hear', 'JPS', r'jps'), ('To hear', 'TRR', r'trr'),
        ('To hear', 'SOC', r'(?<![a-z])soc(?![a-z])'), ('Religious?', 'The Spirit', r'the ?spirit'), ('To hear', 'DD', r'(?<![a-z])dd(?![a-z])'), ('Sports talk', 'SSS, Saturday Sports Splash', r'sss|sports splash'),
        ('To hear', 'OR', r'(?<![a-z])or(?![a-z])'), ('To hear', 'Top Spot', r'tsp|top ?spot'), ('To hear', 'SOP', r'(?<![a-z])sop(?![a-z])'), ('Sports', 'Clarksville High games', r'chs|prep|vs'), ('Music', 'Countdowns of artists and years', r'greatest|pops|gaoat'),
        ('Everything else', 'WJZM: everything else', ''),
    ]),
    'quicksie': (('quicksie983',), 'Quicksie 98.3, Elizabethtown, Kentucky: its features that would suit another town', [
        ('Features', "Let's Talk About Bugs, Amy!", r'bugs'), ('Features', 'Random Facts', r'random fact'), ('Features', 'Feel Good Story of the Day', r'feel good'), ('Features', 'Showtime with Scott (the movies)', r'showtime|movie preview'),
        ('Features', 'Furever Friends (pets to adopt)', r'furever|animal shelter'), ('Features', 'Weekly Ramble with A.J. Brammer', r'ramble'), ('Features', 'Crime Stoppers', r'crime ?stopper'), ('Local', 'Chamber Matters', r'chamber matters'),
        ('Local', 'Community Forum, United Way, CASA', r'community forum|united way|casa of|\bcasa\b'), ('Local', 'The county fair', r'county fair|state fair'), ('Religious', 'Praise & Shine', r'praise & shine|praise and shine'),
    ]),
    'kskq': (('kskqradio', 'ksav-radio'), "KSKQ, Ashland, Oregon (community) and KSAV: the shows that would suit", [
        ('Farm', 'Farm Talk (KSKQ)', r'farm talk'), ('Music, standards', 'Perfectly Frank (KSAV)', r'perfectly frank|ksav pf|sinatra'), ('Music, standards', 'Mostly Music and the rest (KSAV)', r'mostly music|dave white|real good radio|dusty records|swing museum|eight to the bar|rockin'),
    ]),
}


def station(part):
    """A station's own shows, read whole."""
    collections, name, shows = STATION_SHOWS[part]
    rows = [(r['identifier'], library.text(r.get('title')).lower()) for c in collections for r in library.scrape(f'collection:{c} AND mediatype:audio', 'identifier,title')]
    by = defaultdict(list)
    for ident, title in sorted(rows):
        k = next((i for i, (_, _, pattern) in enumerate(shows) if re.search(pattern, title)), None)
        if k is not None:
            by[k].append(ident)
    whole(part, f'{name}, read whole', f"{name}: every item of the shows below, told apart by their titles ({sum(map(len, by.values())):,} of its {len(rows):,}).", [(use, show, len(by[i]), by[i]) for i, (use, show, _) in enumerate(shows) if by[i]])


# The programs the names search found, and small stations' own recordings: a search, or the items themselves.
A = 'mediatype:audio AND '
FOUND = {
    'music': ("music programs, read whole", [
        ('Music, bluegrass', "Music for the Mountain Bluegrass, Chip Colcord", A + 'collection:musicforthemountain'),
        ('Music, bluegrass', 'Bluegrass Preservation Society', ['bluegrass-radio-show']),
        ('Music, bluegrass', 'Clay County Country Bluegrass', A + 'title:"clay county country bluegrass"'),
        ('Music, old-time', 'Old Time Music Hour, Bill Smedley', A + 'collection:old-time-music-hour'),
        ('Music, country', 'Riders Radio Theater', A + 'title:"riders radio theater"'),
        ('Music, country', 'American Country Countdown', A + 'title:"american country countdown" AND NOT title:theme'),
        ('Music, country', 'Solid Gold Country', A + 'title:"solid gold country"'),
        ('Music, country', 'The Ralph Emery Show', A + 'title:"ralph emery"'),
        ('Music, country', 'Silver Eagle', A + 'title:"silver eagle" AND (subject:radio OR collection:radioprograms OR title:radio)'),
        ('Music, country', 'Public-service country: Country Music Time, Country Cookin\', Country Crossroads', A + 'title:("country music time" OR "country cookin" OR "country crossroads") AND NOT collection:album_recordings'),
        ('Music, country', 'Live from Gilley\'s, on the radio', A + "title:(\"live from gilley's\" OR \"live from gilleys\") AND NOT collection:album_recordings"),
        ('Music, polka', 'Polka programs, three sets', ['polka-audycje-radiowe-0', 'polka-audycje-radiowe-1', 'polka-audycje-radiowe-2']),
        ('Music, polka', 'Polka shows by name', A + 'title:("polka party" OR "polka show" OR "polka hour" OR "polka parade" OR "polka time" OR "polka jamboree") AND (subject:radio OR collection:(radioprograms OR radioshowarchive OR airchecks))'),
        ('Music, standards', 'The Sounds of Sinatra, Sid Mark', A + 'title:"sounds of sinatra"'),
        ('Music, standards', 'Big Band Jump, Don Kennedy', A + 'title:"big band jump"'),
        ('Music, standards', 'Music of Your Life', A + 'title:"music of your life"'),
        ('Music, oldies', "Dick Clark's National Music Survey and Rock, Roll and Remember", A + 'title:("national music survey" OR "rock roll and remember" OR "rock roll & remember") AND NOT collection:album_recordings'),
        ('Music, oldies', 'Dick Bartley, Cousin Brucie and the oldies shows', A + 'title:("dick bartley" OR "cousin brucie" OR "solid gold saturday night" OR "true oldies channel" OR "america\'s greatest hits" OR "lost 45s") AND (subject:radio OR collection:(radioprograms OR airchecks))'),
        ('Music, free', "The Air Force's Silver Wings and the Navy's Country Current", A + 'title:("silver wings" OR "country current") AND (creator:(navy OR "air force" OR band) OR title:(navy OR "air force"))'),
        ('Music, free', "The Airmen of Note", A + '(title:"airmen of note" OR creator:"airmen of note")'),
        # Shows their makers post for any station (kotw_offered), and a small-town host's own Sundays of oldies.
        ('Music, gospel', 'The Appalachian Sunday Morning, Danny Hensley', A + 'title:"appalachian sunday morning"'),
        ('Music, gospel', 'The Gospel Gold Radio Hour, Danny Hensley', A + 'title:"gospel gold radio hour"'),
        ('Music, bluegrass', "Today's Bluegrass, Danny Hensley", A + 'creator:"danny hensley" AND title:bluegrass'),
        ('Music, bluegrass', 'Roots of My Heritage, Danny Hensley', A + 'title:"roots of my heritage"'),
        ('Music, country', 'The Country Jamboree, Out of the Woods Radio', A + 'title:"country jamboree" AND creator:"out of the woods radio"'),
        ('Music, folk', 'Out of the Woods, Chip Colcord', A + 'title:"out of the woods" AND creator:"out of the woods radio"'),
        ('Music, standards', "The Dr. Jazz Hour and Swingin' with Dr. Jazz, KCHW", A + 'creator:"kchw fm" AND title:jazz AND NOT title:electronic'),
        ('Music, odd records', 'Radio Thrift Shop, Frederick Moe', A + 'title:"radio thrift shop"'),
        ('Music, variety', 'Sagebrush Variety Show', A + 'title:"sagebrush variety show"'),
        ('Music, oldies', 'Aaron Mintz on WHAI', A + 'title:"aaron mintz"'),
    ]),
    'drama': ("radio drama for a daytimer's afternoons, read whole", [
        ('Nostalgia', 'When Radio Was', A + 'title:"when radio was"'),
        ('Drama', 'CBS Radio Mystery Theater, the complete set', ['cbsrmt-74-02-08-33-conspiracy-to-defraud']),
        ('Drama', 'CBS Radio Mystery Theater as WBBM aired it, 1978 and 1979', ['CbsRadioMysteryTheaterWbbm1978', 'CBSRadioMysteryTheater1979WBBM']),
        ('Drama', 'General Mills (CBS) Radio Adventure Theater', A + 'title:("general mills radio adventure theater" OR "cbs radio adventure theater" OR "radio adventure theater")'),
        ('Drama', 'Sears Radio Theater', ['OTRR_Sears_Radio_Theater_Singles']),
        ('Drama', 'Mutual Radio Theater', A + 'title:"mutual radio theater"'),
        ('Drama', 'The Zero Hour', A + 'title:"zero hour" AND collection:(oldtimeradio OR radioprograms)'),
        ('Drama', 'Imagination Theatre', A + 'title:("imagination theatre" OR "imagination theater")'),
    ]),
    'features': ("features, farm shows and small stations' own hours, read whole", [
        ('Features', 'Today in History, Matt Greene', A + '(collection:todayinhistory OR creator:"matt greene") AND title:"today in history"'),
        ('Features', 'The Rest of the Story', ['whipped-cream-delight']),
        ('Features', 'Chickenman', ['chickenman-complete']),
        ('Features', 'Burning Rubber Racing Report', A + 'title:"burning rubber"'),
        ('Farm', "Pam Jahnke's farm reports, Wisconsin", A + 'creator:"pam jahnke"'),
        ('Farm', 'Farm shows by name', A + 'title:("farm report" OR "farm show" OR "farm hour" OR "farm talk" OR "ag report" OR "farm news" OR "farm and home" OR "farm & home") AND (subject:radio OR collection:(radioprograms OR radioshowarchive OR airchecks OR podcasts)) AND NOT collection:(kskqradio OR oldtimeradio)'),
        ('Iowa', "WHO's Iowa Notebook", A + 'title:"iowa notebook"'),
        ('Iowa', "Ottumwa's KOTM and Iowa's other airchecks", A + 'collection:airchecks AND title:(ottumwa OR "ia" OR iowa OR dubuque OR "des moines" OR davenport OR waterloo OR "cedar rapids" OR burlington OR "mason city" OR "sioux city") AND NOT title:(ontario OR belgium)'),
        ('Swap shop', 'Trading posts, swap shops and party lines', A + 'title:("trading post" OR "swap shop" OR "swap and shop" OR tradio OR "party line" OR "telephone time" OR "dial a deal" OR "radio auction") AND collection:(airchecks OR radiostationarchives OR radioprograms OR radioshowarchive OR opensource_audio)'),
        ('Local', 'WPXN 104.9, Paxton, Illinois', A + 'creator:wpxn'),
        ('Local', 'WDWS 1400, Champaign, Illinois: Standard Time', A + 'creator:wdws'),
        ('Local', 'WZOE, Princeton, Illinois: Open Line', A + 'title:wzoe'),
        ('Local', 'WMWV, North Conway, New Hampshire, 1996', A + 'title:wmwv'),
        ('Local', 'KGAL Valley Talk, Oregon', A + '(title:kgal OR title:"valley talk" OR creator:kgal)'),
        ('Local', 'Garage Logic at the fair', A + 'title:"garage logic" AND (title:fair OR identifier:garage_logic_at_the_fair*)'),
    ]),
    'sundays': ("Sunday programs, read whole", [
        ('Religious', "Let's Talk Catholic, Fr. Scott Lawler", ['LetsTalkCatholic']),
        ('Religious', 'Back to the Bible', A + 'title:("back to the bible") AND NOT collection:(librivoxaudio OR album_recordings)'),
        ('Religious', 'Thru the Bible, J. Vernon McGee', A + '(title:("thru the bible") OR creator:"vernon mcgee")'),
        ('Religious', 'Unshackled', A + 'title:unshackled AND (creator:("pacific garden mission" OR unshackled) OR subject:(radio OR christian OR "pacific garden mission") OR description:"pacific garden" OR collection:(radioprograms OR oldtimeradio OR cloister))'),
        ('Religious', 'The Voice of Prophecy', A + 'title:("voice of prophecy" OR "voice-of-prophecy")'),
        ('Religious', 'International Gospel Hour', ['international-gospel-hour-356343']),
        ('Religious', 'The Gospel Hour, Oliver B. Greene', A + 'creator:"the gospel hour"'),
        ('Religious', "The Children's Bible Hour", A + 'title:("children\'s bible hour" OR "childrens bible hour")'),
        ('Religious', 'The Lutheran Hour', A + 'title:"lutheran hour"'),
        ('Religious', 'Music and the Spoken Word', A + 'title:"music and the spoken word"'),
        ('Gospel music', 'Sunday Morning Gospel Jubilee, WBYW, 1993', A + '(title:wbyw OR title:"sunday morning gospel jubilee")'),
        ('Gospel music', "Momma T's Gospel Hour", A + 'title:("momma t\'s" OR "momma ts")'),
        ('Gospel music', 'Southern gospel programs', A + 'title:("southern gospel") AND (title:(radio OR show OR hour OR today OR program) OR subject:radio) AND NOT collection:(album_recordings OR librivoxaudio OR etree)'),
        ('Gospel music', 'The Gospel Greats, Paul Heil', A + '(title:"gospel greats" OR creator:"paul heil")'),
    ]),
    'games': ("games for the daytime, read whole", [
        ('Baseball', 'Chicago White Sox games, the 1970s', ['chicago-ws-1970s']),
        ('Baseball', 'Old games in sets', ['cbotrarchive', 'vintagebaseballradio', 'classicmlbbaseballradio']),
        ('High school and youth', "Rob Adams's games, Connecticut", A + 'collection:rob-adams-archive'),
        ('High school and youth', 'Middle Tennessee Sports', A + 'creator:"middle tennessee sports"'),
        ('High school and youth', 'DLC Media, Washington, Indiana', A + 'creator:"dlc media"'),
        ('High school and youth', 'WNPV, Lansdale, Pennsylvania', A + 'creator:wnpv'),
        ('High school and youth', 'Golden West Media', A + 'creator:"golden west media"'),
        ('High school and youth', 'Ted Leroux, Wisconsin', A + 'creator:"ted leroux"'),
        ('High school and youth', 'WMNZ, Montezuma, Georgia', A + '(creator:wmnz OR title:wmnz)'),
        ('Racing', 'The Indianapolis 500 on the radio', A + 'title:("indianapolis 500" OR "indy 500") AND (title:(radio OR broadcast OR race) OR subject:radio)'),
    ]),
    # A show the lineup took from kotw_offered, which read only a few of its hours.
    'americana': ("a show offered to stations, read whole", [
        ('Music, old-time', 'Edge of Americana, WRIR', A + 'collection:radio4all_net AND title:"edge of americana"'),
    ]),
}
MOST = 700  # of one show's items, at most: past that, every second or third, evenly


def found(part):
    """The programs found by name, read whole."""
    heading, asked = FOUND[part]
    shows = []
    for use, name, q in asked:
        try:
            ids = q if isinstance(q, list) else sorted(r['identifier'] for r in library.scrape(q, 'identifier', most=20000))
        except Exception as e:  # noqa: BLE001  (a query the Archive refuses, or one that matches nearly everything: say so and go on)
            print(f'{name}: {type(e).__name__}: {e}', flush=True)
            ids = []
        shows.append((use, name, len(ids), [ids[i * len(ids) // MOST] for i in range(MOST)] if len(ids) > MOST else ids))
    whole(part, heading, 'What the search by name found (research/library/kotw_names.md), read whole.', shows)


# A daytimer's music hours, as stations played them: the airchecks with an American station's call letters, from 1980 to
# 2015, that give their format as one a small full-service station had, or say they're unscoped (the songs left in).
AIR_YEARS = range(1980, 2016)
FORMATS = re.compile(r'country|oldies|gold|nostalgia|standards|music of your life|full[ -]?service|adult contemporary|\bmor\b|easy listening|beautiful|big band|hometown|farm|classic hits|memories|swap|tradio|bluegrass|gospel|polka', re.I)
UNSCOPED = re.compile(r'un-?scoped|unedited|full (?:hour|show)|complete', re.I)


def airchecks():
    """Every aircheck of a kind a small station played, by title; and the unscoped ones and the long ones, read whole."""
    rows = []
    for r in library.scrape('collection:airchecks AND mediatype:audio', 'identifier,title,creator,date,item_size,licenseurl'):
        t = library.text(r.get('title'))
        day = day_in(t) or library.text(r.get('date'))[:10]
        if CALL_LETTERS.search(t) and day[:4].isdigit() and int(day[:4]) in AIR_YEARS and (FORMATS.search(t) or UNSCOPED.search(t)):
            rows.append([r['identifier'], t[:140], library.text(r.get('creator'))[:60], day, round(int(r.get('item_size') or 0) / 1e6, 1), int(bool(r.get('licenseurl')))])
    rows.sort(key=lambda r: -r[4])
    kept = [r for r in rows if UNSCOPED.search(r[1]) or r[4] >= 40][:1500]
    use = {r[0]: ('Country' if re.search(r'country|bluegrass', r[1], re.I) else 'Oldies, gold and standards' if re.search(r'oldies|gold|nostalgia|standards|music of your|big band|classic hits|memories', r[1], re.I)
                  else 'Gospel and polka' if re.search(r'gospel|polka', r[1], re.I) else 'Other formats, unscoped') for r in kept}
    print(f'airchecks: {len(rows)} of the kind, {len(kept)} to read whole', flush=True)
    whole('airchecks', "music hours as stations played them, 1980 to 2015: the airchecks", f"{len(rows):,} of the Archive's airchecks have an American station's call letters, a year from 1980 to 2015, and either a format a small full-service station had or the "
          f"word unscoped (the songs left in); the {len(kept):,} that are unscoped or of 40 MB or more are read whole.", [('Music hours', k, sum(v == k for v in use.values()), sorted(i for i, v in use.items() if v == k)) for k in sorted(set(use.values()))])


# Shows made for any station to air: the A-Infos Radio Project (radio4all.net), where their makers post them for stations
# to take. The Archive keeps them an item a show, titled "SERIES - EPISODE".
OFFERED_Q = 'collection:radio4all_net AND mediatype:audio'
SUITS = re.compile(r'country|bluegrass|blue grass|old[- ]?time|\bfolk|americana|\broots|honky|western swing|polka|oldies|golden|vintage|nostalgi|big band|\bswing|standards|crooner|gospel|hymn|\bfarm|garden|rural|\bbarn|jamboree|'
                   r'hometown|heartland|\b78s?\b|vinyl|jukebox|\bpicking|banjo|fiddle|celtic|radio theat|old radio', re.I)
SERIES_SHOWS, SERIES_READ, SHOWS_READ = 12, 90, 6  # a series has at least this many shows; of those that would suit, the longest this many are read, this many shows of each


def offered():
    """The series posted for any station to air, by how many shows each has; and of those that would suit KOTW, how long a show runs."""
    by = defaultdict(list)
    for r in library.scrape(OFFERED_Q, 'identifier,title,creator,date,subject,item_size,licenseurl'):
        title = library.text(r.get('title'))
        by[title.split(' - ')[0].strip()[:90]].append((library.text(r.get('date'))[:10], r['identifier'], title, r))
    rows = []
    for name, shows in by.items():
        if len(shows) < SERIES_SHOWS:
            continue
        shows.sort(key=lambda x: x[:2])
        makers, subjects = (Counter(library.text(x)[:60] for *_, r in shows for x in library.lst(r.get(k)) if library.text(x)) for k in ('creator', 'subject'))
        says = ' '.join([name, *(m for m, _ in makers.most_common(2)), *(t for t, n in subjects.most_common(12) if n * 4 >= len(shows))])
        suits = bool(SUITS.search(says)) or sum(bool(SUITS.search(t)) for *_, t, _ in shows) * 3 >= len(shows)
        days = [d for d, *_ in shows if d]
        rows.append({'series': name, 'makers': [m for m, _ in makers.most_common(2)], 'shows': len(shows), 'first': days[0] if days else '', 'last': days[-1] if days else '', 'licensed': sum(bool(r.get('licenseurl')) for *_, r in shows),
                     'mb': round(statistics.median(int(r.get('item_size') or 0) for *_, r in shows) / 1e6, 1), 'subjects': [t for t, _ in subjects.most_common(6)], 'suits': suits,
                     'items': [[i, t[:140], d] for d, i, t, _ in shows] if suits else []})
    rows.sort(key=lambda r: -r['shows'])
    print(f'{sum(map(len, by.values()))} shows, {len(rows)} series of {SERIES_SHOWS} or more, {sum(r["suits"] for r in rows)} that would suit', flush=True)
    asked = {r['series']: [r['items'][k * len(r['items']) // SHOWS_READ][0] for k in range(SHOWS_READ)] for r in [r for r in rows if r['suits']][:SERIES_READ]}
    got = library.fetch(list(dict.fromkeys(i for ids in asked.values() for i in ids)), 'offered', read_whole)
    for r in rows:
        if r['series'] in asked:
            r['read'] = [{'id': i, **got[i]} for i in asked[r['series']]]
            r['tally'] = tally(r['read'])

    def line(r):
        t = r.get('tally')
        long = f'{length(t["median"])} ({length(t["low"])} to {length(t["high"])}); {t["episodes"]} files in {t["items"]} items' if t else ''
        return (f'| {library.cell(r["series"], 60)} | {library.cell("; ".join(r["makers"]), 50)} | {r["shows"]:,} | {r["first"]} | {r["last"]} | {r["licensed"]:,} | {r["mb"]:,} | {long} | {library.cell("; ".join(r["subjects"]), 90)} |')
    head = ['| Series | Maker | Shows | From | To | Licensed | MB a show | Length of those read | Subjects |', '|---|---|---|---|---|---|---|---|---|']
    library.write('kotw_offered', {'series': rows}, [
        "# KOTW's programs: shows their makers post for any station to air", '',
        f"The A-Infos Radio Project (radio4all.net) is where the makers of radio shows post them for stations to take, and the Archive keeps a copy. Its series of {SERIES_SHOWS} shows or more: first those whose name, maker, subjects or "
        f'titles say they would suit a small-town daytimer (country, bluegrass, folk, oldies, standards, gospel, farm and garden), with the length of {SHOWS_READ} shows of each, then the 150 longest of the rest. Dates are the items\' own. '
        'Nothing is checked for rights, and nothing is picked.', '', '## Would suit', '', *head, *(line(r) for r in rows if r['suits']), '', '## The rest', '', *head, *(line(r) for r in [r for r in rows if not r['suits']][:150])])


PARTS = {'titles': titles, 'names': names, 'podcasts': podcasts, **{k: (lambda k=k: station(k)) for k in STATION_SHOWS}, **{k: (lambda k=k: found(k)) for k in FOUND}, 'airchecks': airchecks, 'offered': offered}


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
