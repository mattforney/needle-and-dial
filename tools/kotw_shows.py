#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""KOTW's shows: which recordings the survey found for each, an episode a day, as the week's draft takes them
(tools/kotw_week.py).

The survey (research/kotw/programs.py, its lists in research/library/kotw_*.json.gz) sorted the stations' files by the
item each came in. A station put more than its show's file in an item, and one show under several items' names, so a
show here is what its file names say, wherever the file is: GMC and gmc for Good Morning Clarksville, st for Sports
Talk. research/kotw/heard.md has what each show is, from the samples read.

A show (SHOWS) has its name on the card, the station and town it's from, and its episodes: each a day's recording, or
a day's several in order, with the date it first aired where the survey found one. A show with no dates (The Rest of
the Story) keeps the order of its file names. Left out: a recording the Archive only streams to its lenders, a private
file, one too short or too long to be the show (its `len`), and one whose date is outside the show's years (`yrs`), a
digit wrong in its name. Of a day's copies of one show, the longest within those lengths plays.

  python3 tools/kotw_shows.py [KEY ...]

lists each show's episodes, their number, lengths and dates, for checking against the lineup.
"""
import datetime
import gzip
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'research', 'library')
WJZM, WKAC, KBND = 'WJZM in Clarksville, Tennessee', 'WKAC in Athens, Alabama', 'KBND in Bend, Oregon'
KDTH, KORN, WQXE = 'KDTH in Dubuque, Iowa', 'KORN in Mitchell, South Dakota', 'WQXE in Elizabethtown, Kentucky'
KSAV = 'KSAV, an internet station'
# Interviews with politicians, candidates' debates, ballot measures and party politics, which the local interview shows had
# too: they stay out. Many a file and its title give only the day, and who was on is in its item's description.
OFFICE = (r'(?i)senat|congress|legislat|politic|democrat|republican|\b(?:obama|romney|trump)\b|governor|sheriff|\bcandidate|debate|representative(?!s? of)|treasurer'
          r'|minority leader|ballot|ballor|measure|\belection|room ?tax|tax freedom|abortion|gun show|commissioner|mayor(?!eg)|council(?:or|man|woman)|city ?council|lt\.? ?gov|immigration'
          r'|conger|telfer|knopp|whisnant|walden|merkley|wyden|stiegler|chapman|baney|\bunger|de ?bone|endicott|capell|dennis ?luke|dave ?hu[nt]|tom ?greene')
# The Tennessee Valley Spotlight's hours with Ali Turner alone that are about people and places in Athens: each was read a minute
# in seven (research/kotw/listen.py), and those on politics, the pandemic or cures stay out (Matt's call of 22 Dec 2026).
TURNER = '''
2019-04-29 2019-05-06 2019-05-13 2019-05-20 2019-05-27 2019-06-02 2019-06-17 2019-07-08 2019-07-22 2019-08-19
2019-09-23 2019-11-04 2019-12-02 2019-12-09 2019-12-16 2020-01-06 2020-01-20 2020-02-03 2020-02-10 2020-02-24
2020-03-09 2020-04-13 2020-06-22 2020-07-13 2020-07-27 2020-08-10 2020-09-21 2020-10-12 2020-12-21 2021-01-04 2021-03-29
2021-04-12 2021-05-03 2021-05-10 2021-05-24 2021-05-31 2021-06-07 2021-06-14 2021-06-28 2021-07-12 2021-08-02
2021-08-09 2021-11-01 2021-11-22 2021-12-13 2021-12-20 2021-12-27
'''.split()
# Country Music Time, posted two to five times over by several people under other names: one good copy of each show, by its number
# or by the start of the code its file's name ends in (or is). The Navy's of 1951 and 1952, under the same name, aren't among them.
CMT = (r'^CountryMusicTime\d+\w*\.|^country_music_time_\d+\.|^(?:c743c2|f52893|a744f5|0e4d77)'
       r'| - (?:2266b7|55e42b|7d4620|0ee452|05b869|fb575a|74dff9|7ce50d|0af9b1|b33271|4d4f70|ad90c9|990761|3c2288|4509e2|0849ff|82bb27|50d64c|e8eb34)')
MONTHS = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}

# A show: its name; where it's from, as the card says it; the survey's lists its files are in (part, and the names of
# its shows there, or None for all of them); the file names that are its own, and any to leave out by its file's name or
# its item's title or description ('skip'), or 'id', the items it's in; the least and most minutes of an episode; 'yrs', the first and
# last year of it there; 'only', the days of it that play; 'up', its station put each up as it aired, so a file whose
# name gives no day, or one that can't be right, is its item's day ('yymmdd' where its names say the year first, 'month' where its items are a month's: day_of()); 'on', a
# file played as another day's, by its name or its item's too, most of them mistyped; 'days', the weekdays it aired on (0 Monday), and
# 'months', where a date tells an episode from another show of the same name;
# 'join', a day's several files one after another (True, by name; a pattern, by the number it finds in each: in_order()),
# or 'item', an item's; 'title', where its item's title or its file's name
# has an episode's own (card()); 'nn', a ball game, which carries none of the hour's news (src/engine/06-talk.js); and
# 'fr', its introduction's town where that isn't its station's call letters, or 'af', what's said after it (town()).
GAME = r'(?i)^(?:(?:boys |girls )?(?:high school|[bg]?hs)[^:]*: *)?(.+)$'  # a ball game's title: its teams, after what it is
SHOWS = {
    # Weekdays
    'gmc': dict(n='Good Morning Clarksville', of=WJZM, src=[('wjzm', None)], f=r'(?i)gmc', len=(90, 200), days=range(5),
                skip=r'010214|110816gmc01',  # that day's guest argues against vaccines; and 2016's election day
                on={'122413gmc.mp3': '2013-12-25',  # three hours of Christmas songs, and no talk: Christmas Day's
                    'wjzm092414gmc/wjzm092414gmc.mp3': '2014-03-24', 'wjzm0422116GMC.mp3': '2016-04-21', 'wjzm11913gmc.mp3': '2013-11-19',  # posted those days, mistyped
                    'wjzm110715gmc.mp3': '2015-01-07', 'wjzm010615gmc_201601/wjzm010615gmc.mp3': '2016-01-06'}),
    'dial': dict(n='Dial a Deal', of=WKAC, src=[('wkac', ['Classifieds'])], f=r'^Classifieds', len=(50, 63), days=range(5), af='dial'),
    'yourtown': dict(n='Your Town', of=KBND, src=[('kbnd', ['Your Town'])], f=r'.', up='yymmdd', len=(4, 32), days=range(5), join=True, yrs=(2010, 2014),
                     # one opens on the shooting in Tucson two days before, two argue over the state's pensions, and a set's listing doesn't say who's on
                     skip=OFFICE + r'|AmShow110110|\bpers\b|Your Town Archive'),
    'horses': dict(n='All About Horses', of=WKAC, src=[('wkac', None)], f=r'Horses|Swanner', len=(24, 34), days=[0]),
    'thrifty': dict(n='Two Thrifty Sisters', of=WKAC, src=[('wkac', ['Two Thrifty Sisters'])], f=r'Thrifty|^MorningShow', len=(20, 34)),
    'playaction': dict(n='The PlayAction Sports Report', of=WKAC, src=[('wkac', ['PlayAction Sports Report'])], f=r'Report', len=(20, 38)),
    'father': dict(n='Father Time', of=KDTH, src=[('kdth', ['Father Time (Father Andy)'])], f=r'Father', len=(6, 16)),
    'campbell': dict(n='Fort Campbell Fridays', of=WJZM, src=[('wjzm', None)], f=r'(?i)mwr\.mp3$', len=(18, 36), days=[4]),  # that day's Real Estate Radio (rer) is another show
    'mayor': dict(n='Monday Morning with the Mayor', of=WKAC, src=[('wkac', ['Monday Morning with the Mayor', 'Two Thrifty Sisters'])], f=r'Mayor', len=(45, 63),
                  on={'TwoThriftySisters09-07-10/MondayMorningWithTheMayor.mp3': '2010-09-06'}),  # Monday's, posted again
    'danw': dict(n='Dan Williams', of=WKAC, src=[('wkac', ['Classifieds', 'Dan Williams, Ken Creel, Ben Harrison, Jerrod Hester, Collin Daly, Jim Swanner, Allen Creasy'])],
                 f=r'Dan ?Williams|^MorningShow', len=(45, 63), days=[0]),
    'turner': dict(n='Tennessee Valley Spotlight', of=WKAC, src=[('wkac', ['WKAC Monday', 'Tennessee Valley Spotlight'])], f=r'(?i)Spotlight', len=(42, 61), only=TURNER,
                   on={'wkac-monday-12-14-20-and-12-21-20/Tennessee Valley Spotlight.mp3': '2020-12-21', 'tennessee-valley-spotlight-03-08-21-and-03-15-21/Tennessee Valley Spotlight.mp3': '2021-03-15',
                       'tennessee-valley-spotlight-12-20-21-and-122721/Tennessee Valley Spotlight.mp3': '2021-12-27'}),  # two weeks posted together, the second under its first's day
    'valley': dict(n='Valley Talk', of='KGAL in Lebanon, Oregon', src=[('features', ['KGAL Valley Talk, Oregon'])], f=r'.', len=(45, 63), yrs=(2012, 2012),
                   skip=OFFICE + r'|capital ?watch|petunia|initiative|town ?(?:hall|meeting)|lands back|misconduct|sidelines|vet ?talk|skin ?talk|real ?estate ?talk|sluggers|olson|cordier',
                   on={'060512KgalValleyTalkWingsOfFreedom_getInvolvedNow_evergreenHospice.mp3': '2012-06-05'}),  # its title has the day and the month the wrong way round
    'myb': dict(n='Mind Your Business', of=WJZM, src=[('wjzm', None)], f=r'(?i)myb|MindYourBusiness', len=(45, 70),
                skip=r'123015MYB',  # Veterans Day's again
                on={'wjzm010615myb.mp3': '2016-01-06'}),  # posted that day, last year's date in its name
    'coach': dict(n='The Cody Gross Show', of=WKAC, src=[('wkac', ['Cody Gross'])], f=r'.', up=1, len=(45, 63)),
    'markw': dict(n='Mark White', of=WKAC, src=[('wkac', ['Mark White'])], f=r'^Mark White', len=(24, 63)),
    'votts': dict(n='Voices of the Tri-States', of=KDTH, src=[('kdth', ['Voices of the Tri-States'])], f=r'.', len=(17, 27), days=range(5),
                  # posted that day or the next, under another year's date or a mistyped one
                  on={'VOTTS-APRIL 17, 20119.mp3': '2019-04-17', 'votts-january 15, 2019.mp3': '2020-01-15', 'vootts-dec24.mp3': '2021-12-24', 'votts-may42020.mp3': '2022-05-04',
                      'VOTTS-JUL220222.mp3': '2022-07-22', 'VOTTS-NOV220222.mp3': '2022-11-22'}),
    'sportstalk': dict(n='Sports Talk', of=WJZM, src=[('wjzm', None)], f=r'(?i)(?:\d|\b)st\.mp3$|SportsTalk', len=(90, 135), days=range(5), yrs=(2013, 2016),
                       on={'wjzm0316105st.mp3': '2015-03-16', 'wjzm031616st.mp3': '2016-05-16', 'SportsTalk11316.mp3': '2016-11-03'}),  # posted that day or the next, mistyped
    'kornsports': dict(n='KORN Sports', of=KORN, src=[('korn', ['KORN Sports, a month at a time'])], f=r'.', up='month', len=(3, 11)),
    'harvey': dict(n='The Rest of the Story', of='Paul Harvey', src=[('features', ['The Rest of the Story'])], f=r'^TROTS', len=(2, 6), order='name'),
    'history': dict(n='Today in History', of='Matt Greene', src=[('features', ['Today in History, Matt Greene'])], f=r'.', len=(2, 6), day='file', skip=r'(?i)trump|covid', title=r'(?i)^today in history[ -]+(.+)$'),
    'sears': dict(n='Sears Radio Theater', of='CBS', src=[('drama', ['Sears Radio Theater'])], f=r'^Sears', len=(30, 55), day='yymmdd', title=r'\(\d+\) (.+)\.mp3$'),
    'mutual': dict(n='Mutual Radio Theater', of='Mutual', src=[('drama', ['Mutual Radio Theater'])], f=r'(?i)^mutual', len=(30, 55), title=r'\d{4}-\d\d-\d\d (.+)$'),
    'mystery': dict(n='CBS Radio Mystery Theater', of='CBS', src=[('drama', ['CBS Radio Mystery Theater, the complete set'])], f=r'^CBSRMT', len=(35, 55), day='yymmdd', title=r'\(\d+\) (.+)\.mp3$'),
    # Weekday music, 1 to 4
    'wpxn': dict(n='Oldies and soft hits', of='WPXN in Paxton, Illinois', src=[('features', ['WPXN 104.9, Paxton, Illinois'])], f=r'(?i)wpxn', len=(180, 270), days=range(5)),
    'bps': dict(n='The Bluegrass Preservation Society', of='Gassaway, West Virginia', fr='bps', src=[('music', ['Bluegrass Preservation Society'])], f=r'.', len=(50, 63), order='name'),
    'jamboree': dict(n='The Country Jamboree', of='Berkeley, California', fr='jamboree', src=[('music', ['The Country Jamboree, Out of the Woods Radio'])], f=r'(?i)Jamboree', len=(24, 36), join=True, yrs=(2018, 2025)),
    'solidgold': dict(n='Solid Gold Country', of='Country records of the 1950s to the 1980s', src=[('music', ['Solid Gold Country'])], f=r'(?i)solid', len=(100, 180)),
    'cmt': dict(n='Country Music Time', of='the United States Air Force', src=[('music', ["Public-service country: Country Music Time, Country Cookin', Country Crossroads"])],
                f=CMT, len=(12, 16), order='name'),
    'drjazz': dict(n="Swingin' with Dr. Jazz", of='KCHW in Chewelah, Washington', src=[('music', ["The Dr. Jazz Hour and Swingin' with Dr. Jazz, KCHW"])], f=r'SWDJ|DJH', len=(52, 62), order='number', title=r'(?:DJH|SWDJ) \d+ (.+)$'),
    'mintz': dict(n='Rock and Roll Memory Time', of='WHAI in Greenfield, Massachusetts', src=[('music', ['Aaron Mintz on WHAI'])], f=r'(?i)whai', len=(30, 100), join=r'(?:\d+[ -]+){2}\d\d[ -]+(\d)[ab]?\b', days=[6], title=r'(?i)^WHAI Aaron Mintz (.+?)(?: Unscoped)?$'),
    # The other Mondays' oldies: tapes of other small towns' stations, their own breaks in them
    'wlng': dict(n='Oldies and soft hits', of='WLNG in Sag Harbor, New York', src=[('airchecks', None)], f=r'(?i)wlng', len=(35, 185), join=r'(?:pt\.? ?|10-19-99-)(\d)\b',
                 on={'Chris Buckhout, Brian Bannon, Scotty Hart, WLNG-FM Sag Harbor, NY June 2-6-15, 2015 (Unscoped).mp3': '2015-06-02',  # three days of a month
                     'Brian Bannon, Chuck Mackin, WLNG-FM Sag Harbor, NY June 23-24-30, 2015 (Unscoped).mp3': '2015-06-23'}),
    'maddaddy': dict(n='“Mad Daddy” Jack Corey', of='WKTX in Cortland, Ohio', src=[('airchecks', None)], f=r'(?i)mad daddy', len=(28, 95)),
    'kvik': dict(n='Oldies and soft hits', of='KVIK in Decorah, Iowa', src=[('features', ["Ottumwa's KOTM and Iowa's other airchecks"])], f=r'^FILE\d|^Cori Waters', len=(50, 65), order='name'),
    'kcln': dict(n='Oldies', of='KCLN in Clinton, Iowa', src=[('features', ["Ottumwa's KOTM and Iowa's other airchecks"])], f=r'^24\.mp3$', len=(230, 240)),
    'wgqr': dict(n='Beach music and oldies', of='WGQR in Elizabethtown, North Carolina', src=[('airchecks', None)], f=r'(?i)wgqr', len=(55, 85), join=r'(?:\d+[ -]+){2}\d\d[ -]+(\d)\b'),
    'kinkel': dict(n='Max Kinkel', of='WNNJ in Newton, New Jersey', src=[('airchecks', None)], f=r'^WNNJ.*Kinkel', len=(44, 95)),
    # Every other Wednesday's: tapes of country stations, their own breaks in them too. A day of 00 is a month's, no day given.
    'wxxq': dict(n='Hot country', of='WXXQ in Rockford, Illinois', src=[('airchecks', ['Country'])], f=r'(?i)^(?=.*wxxq).*uns?coped', len=(85, 130),
                 on={'AIRCHECK WXXQ FM 98.5 FM ROCKFORD, IL 8pm-midnight September 1996 UNSCOPED.mp3': '1996-09-00'}),
    'wow': dict(n='Radio Ranch', of='WOW in Omaha, Nebraska', fr='wow', src=[('airchecks', ['Country'])], f=r'\bWOW\b', len=(85, 100),
                on={"1991-08-00 WOW Omaha aircheck 'Radio Ranch' Country Music (92min).mp3": '1991-08-00'}),
    'krcs': dict(n='Country music', of='KRCS in Sturgis, South Dakota', src=[('airchecks', ['Country'])], f=r'KRCS', len=(85, 100)),
    'kbcw': dict(n='Real country', of='KBCW in Brooklyn Park, Minnesota', src=[('airchecks', ['Country'])], f=r'KBCW', len=(80, 90)),
    'wolt': dict(n='Country Earl', of='WOLT in Greer, South Carolina', src=[('airchecks', ['Country'])], f=r'WOLT', len=(75, 90), on={'WOLT Greer South Carolina - Country Earl.mp3': '2009-12-00'}),
    'kkow': dict(n='Classic country', of='KKOW in Pittsburg, Kansas', src=[('airchecks', ['Country'])], f=r'KKOW', len=(60, 70)),
    'kclc': dict(n='Bluegrass', of='KCLC in St. Charles, Missouri', src=[('airchecks', ['Country'])], f=r'KCLC', len=(175, 190),
                 on={'057-KCLC 10 June 2002 (Bluegrass Show).mp3': '2002-06-10', '058-KCLC 12 June 2002 (Bluegrass Show).mp3': '2002-06-12'}),
    # KOTW's first week's (tools/kotw_week.py, FIRST): tapes of two other towns' full-service stations, too few for a weekly place
    'wlbk': dict(n='Small-town radio', of='WLBK in DeKalb, Illinois', src=[('airchecks', ['Other formats, unscoped'])], f=r'(?i)wlbk.*middays', skip=r'\(SCOPED\)', len=(55, 100),
                 on={'WLBK-AM Dekalb Illinois May 1995 MIDDAYS Mark Charvat Full service AC radio .mp3': '1995-05-00'}),
    'partyline': dict(n='Partyline', of='WLBK in DeKalb, Illinois', src=[('airchecks', ['Other formats, unscoped'])], f=r'(?i)wlbk.*partyline', len=(55, 100),
                      on={'AIRCHECK WLBK 1360am Dekalb, IL October 1991 Partyline Show Topic Sycamore Pumpkin festival Dick Kliesch UNSCOPED.mp3': '1991-10-23'}),
    'auction': dict(n='The Radio Auction', of='WLBK in DeKalb, Illinois', src=[('airchecks', ['Other formats, unscoped'])], f=r'(?i)wlbk.*radio auction', len=(55, 100)),
    'wsbs': dict(n='Nick and Tom', of='WSBS in Great Barrington, Massachusetts', src=[('airchecks', ['Other formats, unscoped'])], f=r'^WSBS Nick', len=(50, 90)),
    # Saturday
    'clay': dict(n='Clay County Country Bluegrass', of='WNOI in Flora, Illinois', src=[('music', ['Clay County Country Bluegrass'])], f=r'.', len=(52, 68)),
    'coaches': dict(n='The Coaches Show', of=KDTH, src=[('kdth', ['Coaches Show and Key City College reports'])], f=r'(?i)^(?:HSCS|KCCS)|coach(?:es)? ?show', up=1, len=(48, 66),
                    on={'HSCS 08-27-2018.mp3': '2018-10-27', '1-8-21 COACH SHOW.mp3': '2022-01-08', '8-27-20COACHSHOW.mp3': '2022-08-27'}),  # posted the Monday after, mistyped
    'dialsat': dict(n='Dial a Deal', of=WKAC, src=[('wkac', ['Classifieds'])], f=r'^SaturdayClassifieds|^Classifieds', len=(50, 63), days=[5], af='dial'),
    'julia': dict(n='Cooking with Julia', of=KBND, src=[('kbnd', ['Cooking with Julia'])], f=r'.', up=1, len=(34, 62),
                  on={'130713Sienkos.mp3': '2013-07-13', '140118 TIM GARLING.mp3': '2014-01-18'}),  # as Your Town's
    'garden': dict(n='Garden Talk', of=KBND, src=[('kbnd', ['Garden Talk with Doug Stott'])], f=r'.', up=1, len=(40, 90), yrs=(2009, 2014),
                   on={'Gt103001Pod.mp3': '2010-10-30', 'GardenTalk02-25-11/Gt2-26-1.mp3': '2011-02-26'}),  # posted that day, and twice
    'tailgate': dict(n='Tailgate Talk', of=WKAC, src=[('wkac', ['Tailgate Talk'])], f=r'(?i)^tailgate ?talk', len=(55, 66), days=[5]),
    'cir': dict(n='Clarksville in Review', of=WJZM, src=[('wjzm', None)], f=r'(?i)cir\d*\.mp3$|^CIR', len=(95, 125), days=[5],
                on={'wjzm1211413cir.mp3': '2013-12-14'}),  # posted the Monday after, mistyped
    'edge': dict(n='Edge of Americana', of='WRIR in Richmond, Virginia', src=[('americana', ['Edge of Americana, WRIR'])], f=r'.', up=1, len=(100, 125), yrs=(2009, 2012), title=r'(?i)^Edge of Americana - (.+)$'),
    'quizbowl': dict(n='Quiz Bowl', of=KORN, src=[('korn', ['Quiz Bowl'])], f=r'.', len=(2, 13), order='name', title=r'(?i)(\w[\w ]* vs\.? [\w ]+?)(?= Q107| Quiz|$)'),
    'genmills': dict(n='General Mills Radio Adventure Theater', of='CBS', src=[('drama', ['General Mills (CBS) Radio Adventure Theater'])], f=r'.', len=(34, 50), yrs=(1977, 1978), title=r'(?:\d{4}-\d\d-\d\d|^\d{6} \d\d) (.+)$'),
    'riders': dict(n='Riders Radio Theater', of='Riders in the Sky', src=[('music', ['Riders Radio Theater'])], id=r'^riders-radio-theater$', f=r'.', skip=r'(?i)christmas', len=(24, 34), order='name',
                   title=r'^(?:\d+|Bonus Episode) (.+?)(?:\.mp3)?$'),  # the one item with all of it
    # Sunday
    'standard': dict(n='Standard Time', of='WDWS in Champaign, Illinois', src=[('features', ['WDWS 1400, Champaign, Illinois: Standard Time'])], f=r'WDWS1400', len=(170, 220), days=[6]),
    'haysmill': dict(n='Hays Mill Church of Christ', of=WKAC, src=[('wkac', ['Hays Mill'])], f=r'.', len=(20, 34), days=[6]),
    'moll': dict(n='Stephen Moll', of=WKAC, src=[('wkac', ['Stephen Moll'])], f=r'^Stephen', len=(20, 34), days=[6]),
    'newhope': dict(n='New Hope Church of Christ', of=WKAC, src=[('wkac', ['New Hope Church of Christ'])], f=r'(?i)new ?hope', len=(20, 34), days=[6]),
    'gospel': dict(n='The Gospel Hour', of='Oliver B. Greene', src=[('sundays', ['The Gospel Hour, Oliver B. Greene'])], f=r'(?i)sun', len=(24, 32), order='name'),
    'unshackled': dict(n='Unshackled', of='Pacific Garden Mission, Chicago', src=[('sundays', ['Unshackled'])], f=r'.', len=(24, 36)),
    'appalachian': dict(n='The Appalachian Sunday Morning', of='Danny Hensley, Claxton, Tennessee', fr='hensley', src=[('music', ['The Appalachian Sunday Morning, Danny Hensley'])], f=r'.', len=(105, 125), days=[6]),
    'mostly': dict(n='Mostly Music', of=KSAV, src=[('kskq', ['Mostly Music and the rest (KSAV)'])], f=r'(?i)^ksav-cummings-\d{4}1[0-7]', len=(52, 62)),
    'rhythm': dict(n="Rockin' in Rhythm", of=KSAV, src=[('kskq', ['Mostly Music and the rest (KSAV)'])], f=r'(?i)^ksav-cummings-\d{4}1[89]', len=(52, 62)),
    'swing': dict(n='The Swing Museum', of=KSAV, src=[('kskq', ['Mostly Music and the rest (KSAV)'])], id=r'^TheSwingMuseum', f=r'.', len=(52, 66), title=r'^(?!ksav)([A-Za-z-]+?)\d?-\d{6}'),
    'frank': dict(n='Perfectly Frank', of=KSAV, src=[('kskq', ['Mostly Music and the rest (KSAV)', 'Perfectly Frank (KSAV)'])], f=r'(?i)^ksav-pf', len=(52, 62)),
    'dusty': dict(n='Dusty Records', of=KSAV, src=[('kskq', ['Mostly Music and the rest (KSAV)'])], f=r'(?i)^ksav-dusty', len=(52, 62)),
    'countdown': dict(n='Classic Countdown', of=WJZM, src=[('wjzm', None)], f=r'(?i)^cc ?\d{4,8}(?:short)?\.mp3$', len=(28, 130), order='name'),
    'bigbroadcast': dict(n='The Big Broadcast', of=KDTH, src=[('kdth', ['Big Broadcast'])], f=r'(?i)bi[g ]*broadcast', len=(290, 345), days=[6], on={'BIGBROADCAST0401920.mp3': '2020-04-19'}),
    # The noon half hour, four o'clock, and what fills out an hour
    'farm': dict(n='The farm report', of='Pam Jahnke, Wisconsin', fr='farm', src=[('features', ["Pam Jahnke's farm reports, Wisconsin"])], f=r'.', up=1, len=(2, 11), skip=OFFICE),
    'bugs': dict(n="Let's Talk About Bugs, Amy!", of=WQXE, src=[('quicksie', ["Let's Talk About Bugs, Amy!"])], f=r'.', len=(3, 9)),
    'pets': dict(n='Furever Friends', of=WQXE, src=[('quicksie', ['Furever Friends (pets to adopt)'])], f=r'(?i)furever', up=1, len=(2, 7), on={'FUREVER FRIENDS 1-16-18.mp3': '2019-01-16'}),  # posted that day
    'chamber': dict(n='Chamber Matters', of=WQXE, src=[('quicksie', ['Chamber Matters'])], f=r'.', len=(2, 7)),
    'newsmakers': dict(n='Newsmakers', of='KQAD in Luverne, Minnesota', src=[('korn', ['Newsmakers'])], f=r'.', up=1, len=(6, 14), skip=OFFICE + r'|pipeline|violence|crisis|measles|lewis and clark'),
    'science': dict(n='60-Second Science', of='Scientific American', src=[('science', None)], f=r'^sciam', len=(1, 2)),
    # Games. KDTH calls baseball and basketball both HSBB: the month tells which.
    'basketball': dict(n='High school basketball', of=KDTH, src=[('kdth', ['High school basketball', 'KDTH: everything else'])], f=r'(?i)hs?g?bb|gbb|wendys|gwc', len=(70, 160), months=(11, 12, 1, 2, 3), nn=1, title=GAME,
                       on={'BHSBB 12-11-2015.MP3': '2015-12-11', 'HSBB 01-07-2020.mp3': '2020-01-07',  # their titles give another year
                           'HSBB 1-4-21.mp3': '2022-01-04', 'HSGBB 1-4-21.mp3': '2022-01-04', 'HSBB 1-7-21.mp3': '2022-01-07'}),  # and these their names: posted days later
    'football': dict(n='High school football', of=KDTH, src=[('kdth', ['High school football', 'KDTH: everything else'])], f=r'(?i)hsfb', len=(140, 210), months=(8, 9, 10, 11), nn=1, title=GAME),
    'baseball': dict(n='High school baseball', of=KDTH, src=[('kdth', ['High school baseball', 'High school basketball', 'KDTH: everything else'])], f=r'(?i)bb', len=(100, 205), months=(5, 6, 7), nn=1, title=GAME,
                     on={'BHSBB 07-26-2018.mp3': '2016-07-26',  # posted three days after that
                         'BBB 07-29-2010.mp3': '2020-07-29'}),  # and this three weeks
    'softball': dict(n='High school softball', of=KDTH, src=[('kdth', ['High school softball'])], f=r'(?i)hssb|ghsbb', len=(80, 140), months=(5, 6, 7), nn=1, title=GAME),
    'volleyball': dict(n='High school volleyball', of=KORN, src=[('korn', ['High school volleyball'])], f=r'.', up=1, on={'Mitchell vs Yankton set 1 09-12.MP3': '2014-09-12', 'MheVsBv10908Game1.mp3': '2008-10-09', 'Mitchell vs Pierre 2nd Set 9-2-18.mp3': '2018-09-22'}, len=(55, 130), join='item', nn=1, title=GAME,
                       skip=r'Huron.*/MheVs\.Pierre11-08|/MitchellVsSufuRooseveltVb\.mp3|/MheVsPierre11-08-08Game1Part1|/POSTMATCH #[24]'),  # another game's, or the same set twice
    'legion': dict(n='Baseball', of=KORN, src=[('korn', ['Baseball: high school, Legion, state amateur'])], f=r'.', up=1, len=(80, 175), join='item', nn=1, title=GAME),
    # The 1970s White Sox (Matt's call of 22 Dec 2026), all 44 heard: 39 whole, one too faint to follow, three that stop
    # before the last out, and a tape with halves of two games.
    'sox': dict(n='Chicago White Sox baseball', of='the 1970s', fr='sox', src=[('games', ['Chicago White Sox games, the 1970s'])], f=r'.', skip=r'1978 04-13|1974 09-20|1978 04-15|1972 08-20|1977 04-09', len=(95, 200), nn=1,
                title=r'^\d{4} \d\d-\d\d (.+)\.mp3$'),
}


def survey(part, data=DATA):
    """A survey list's shows, by name; for 'science', the one item of 60-Second Science, from the survey that found it
    (features.json.gz), an episode's date in its title."""
    if part == 'science':
        with gzip.open(os.path.join(data, 'features.json.gz'), 'rt', encoding='utf-8') as f:
            read = json.load(f)['kinds']["Scientific American's 60-Second Science"]['read']
        return {'60-Second Science': {'items': [{'id': i, 'files': [[x['name'], round(x['secs']), said_day(x['title']), int(x['private'])] for x in v['files']]} for i, v in read.items()]}}
    with gzip.open(os.path.join(data, f'kotw_{part}.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)['shows']


def said_day(text):
    """The date a title gives in words (Episode 1001 July 23, 2010), YYYY-MM-DD; None where there's none."""
    m = re.search(r'(?i)(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d\d?),? (\d{4})', text)
    return f'{m[3]}-{MONTHS[m[1].lower()]:02d}-{int(m[2]):02d}' if m else None


def file_day(name, how):
    """The day in a file's name, YYYY-MM-DD, where the survey's own date isn't it: 'yymmdd', a set's 79-02-05; 'file',
    Today in History's Fri-Apr-01-2016 (its title's date is the event's). None where there's none."""
    if how == 'yymmdd':
        m = re.search(r'\b(\d\d)-(\d\d)-(\d\d)\b', name)
        return f'19{m[1]}-{m[2]}-{m[3]}' if m else None
    m = re.search(r'(?i)(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[-_ ](\d\d?)[-_ ](\d{4})', name)
    return f'{m[3]}-{MONTHS[m[1].lower()]:02d}-{int(m[2]):02d}' if m else None


def natural(s):
    """A file name's sort key, its numbers as numbers."""
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', s)]


def plain(name):
    """A file's name without its folder, its spaces and its marks, to tell the same recording posted twice."""
    return re.sub(r'[\W_]+', '', re.sub(r'^.*/|\.\w+$', '', name)).lower()


def inning(name):
    """Which of a game's files one is: (the first of the sets, games or innings its name says it has, its part of it), each
    0 where it says none, as a game's first file often doesn't. Set12 and 1st-3rd Innings are 1, Gm3pt2 (3, 2); the talk
    after the game is last."""
    if re.search(r'(?i)^(?:post ?(?:game|match)|reaction)', name):
        return 99, 0
    n, out = r'(\d|one|two|three|four|five)', []
    for ways in ((rf'\b{n}(?:st|nd|rd|th)[^a-z]*(?:\d(?:st|nd|rd|th)[^a-z]*)*(?:set|inn)', rf'(?:set|game|gm|match|inn(?:ings?)?)s?[\W_]*{n}(?!-\d\d?-\d\d(?!-))', r'\b(\d)-\d inn'),
                 (rf'(?:part|pt)[\W_]*{n}', r'\d[pm](\d)\b', r'\bm(\d)\b', r' #(\d)\.')):
        m = next((m for w in ways for m in [re.search('(?i)' + w, name)] if m), None)
        out.append(0 if not m else int(m[1]) if m[1].isdigit() else ('one', 'two', 'three', 'four', 'five').index(m[1].lower()) + 1)
    return tuple(out)


def same(p, q):
    """Whether two items have the same files: their names, and as long to a couple of seconds."""
    return len(p) == len(q) and all(a[1] == b[1] and abs(a[2] - b[2]) <= 2 for a, b in zip(p, q, strict=True))


def in_order(recs, part=True):
    """A day's several files as one episode, in order: by their names, or by the number `part` finds in each, those
    without one last (or first, where no other is the first). The same file posted twice plays once, and so does one posted
    again under another name, as long to the second (but two sides of a tape are as long as each other); and of two sets
    of a day, numbered alike, the longer."""
    stem = lambda r: re.sub(r'[\W_]+', ' ', re.sub(r'^.*/|\.\w+$', '', r[1])).strip().lower()  # noqa: E731
    out = []
    for r in sorted(recs, key=lambda r: natural(stem(r))):
        if not any(abs(r[2] - x[2]) <= 2 and re.sub(r' \d$', '', stem(r)) == re.sub(r' \d$', '', stem(x)) or round(r[2]) == round(x[2]) and r[2] < 1800 for x in out):
            out.append(r)
    if part is True:
        return out
    found = {r[1]: int(m[1]) for r in out for m in [re.search(part, r[1].lower())] if m}
    number = lambda r: found.get(r[1], 99 if min(found.values(), default=0) < 2 else 1)  # noqa: E731
    of = lambda r: stem((0, re.sub(part, ' ', r[1].lower())))  # noqa: E731  (which set it's in: its name without the date and the number)
    best = {n: max({of(r) for r in out if number(r) == n}, key=lambda x: sum(r[2] for r in out if of(r) == x)) for n in {number(r) for r in out}}
    return sorted((r for r in out if of(r) == best[number(r)]), key=number)


# A date in a title: "Mitchell vs Huron Volleyball: October 4, 2016", "volleyball 090513"
DATE = rf'(?i)[\s,:-]*\b(?:{"|".join(MONTHS)})[a-z]*\.?,? \d{{1,2}}\b(?:,? (?:19|20)\d{{0,2}}\b)?[\s,:-]*|[\s,:-]+(?:\d{{6}}|20\d\d)$|\s*\((?:-\d+)+\)'


def teams(own):
    """A game's title without its station's letters for the sport ("BHSBB", "KDTH HS Football:") and its date, which the
    card gives beside it; none where nothing else is left."""
    own = re.sub(r'(?i)^[\W\d]*(?:KDTH\W+)?(?:[BG]?HS[BFGS]{1,2}B?(?![A-Z])|[BGS]B(?=\))|(?:Dubuque )?(?:HS|High School)(?: Boys| Girls)? (?:Basket|Foot|Base|Soft)ball)\W*', '', own)
    own = re.sub(r':(?=\w)', ': ', re.sub(DATE, ', ', own).strip(' ,'))
    return '' if re.fullmatch(r'(?i)[\W\d]*(?:game)?[\W\d]*', own) else re.sub(r'(?<=\w )At\b', 'at', own)


def card(key, file, said=''):
    """What the card calls an episode: its own title, a play's, a talk's subject, a game's teams, from its item's title
    (said) or its file's name, without its date; else where the show is from."""
    s, small = SHOWS[key], ('at', 'vs', 'vs.', 'of', 'and', 'the', 'in')
    for text in (said, file) if s.get('title') else ():
        m = re.search(s['title'], text.replace('_', ' '))
        own = m and re.sub(r'(?i)\(?\b\d{1,2}[-/. ]\d{1,2}[-/. ]\d{2,4}\b\)?|\(fixed\)|\.mp3$', '', m[1]).strip(' -.,:')
        if own and own.endswith('Goldscri'):  # its set's file names stop at 30 letters
            own += 'pt'
        own = own and (teams(own) if s.get('nn') else re.sub(r'^\d (?=\d?[A-Z])|^\d\d - | for$', '', own))  # a tape's number, and "Edge of Americana for 7/21/2009"
        if own and re.sub(DATE, '', own) in ('', s['n']):
            continue
        if own and ' ' not in own:  # BillieHoliday-LesterYoung
            own = re.sub(r'(?<=[a-z])-(?=[A-Z])', ' and ', re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', own)).replace('Lens Horne', 'Lena Horne')
        if own and own.isupper():  # HEMPSTEAD AT SENIOR
            own = ' '.join(w.lower() if w.lower() in small else w if len(w) < 3 or re.search(r'\d', w) else w.capitalize() for w in own.split())
        if own and re.search(r'[A-Za-z][a-z]', own) and not re.fullmatch(r'(?i)[\d ]*unscoped', own):
            own = re.sub(r'(?<=\w )Vs(?=\.? )', 'vs', re.sub(r' \((\d)\)$', r' (Game \1)', own))
            return re.sub(r' {2,}', ' ', own)
    return f"From {s['of']}" if ' in ' in s['of'] else s['of']


def town(key):
    """How KOTW introduces a show from another town (Matt's call of 22 Dec 2026): its town's line in tools/voices/scripts.txt
    ("from KEY:"), its station's call letters or its own (fr), and the line said after the year, if any (af). None for a
    show made to be heard anywhere, which introduces itself: a network's, a syndicated one's."""
    s = SHOWS[key]
    call = re.match(r'([KW][A-Z]{3})\b', s['of'])
    return (s.get('fr') or call[1].lower(), s.get('af')) if s.get('fr') or call else None


def starts(key, name):
    """When a tape that keeps its own clock starts, minutes after midnight, Central: from its name (WPXN's and WDWS's
    ..0559CST), or the show's own hour (Good Morning Clarksville's 6:00). None for one that doesn't say."""
    if key == 'gmc':
        return 360
    m = re.search(r'(?i)(\d\d)(\d\d)c[sd]t', name)
    return int(m[1]) * 60 + int(m[2]) if m else None


def aired_on(day):
    """The date in an episode's day; the middle of the month where only that is known (1996-09-00)."""
    return datetime.date.fromisoformat(re.sub('-00$', '-15', day))


def weekday(day):
    return datetime.date.fromisoformat(day).weekday()


def us_days(name):
    """The dates written in a name month first with one mark between: 9-07-13, 10-08-2019, 09 17 13."""
    out = []
    for m, _, d, y in re.findall(r'(?<!\d)(?=(\d{1,2})([-_. /])(\d{1,2})\2(20\d\d|\d\d)(?!\d))', name):
        if 1 <= int(m) <= 12 and 1 <= int(d) <= 31:
            out.append(f'20{y[-2:]}-{int(m):02d}-{int(d):02d}')
    return out


def day_of(s, it, file, day):
    """A file's day, and whether a name gives it. As the survey read it; of a show with 'up', as its name says month first,
    where that's no later than the day its item went up (a set's number before the date can pass for its month), or else
    that day, or its item's own date. With 'up' as 'yymmdd', a show whose files' names say the year first (AmShow110217,
    which the survey can take for 2 Nov 2017) and whose titles are often mistyped: the survey's day where its item went
    up within ten days of it, or else the name's or the survey's within 45, or else the day it went up. As 'month', a set
    of a month's, its title saying which (December 2015 KORN Sports) and a file's name only the day (Sports Update Dec 17),
    for which the survey took the last one before it went up: that day of that month."""
    full = lambda d: bool(d and re.fullmatch(r'(?:19|20)\d\d-\d\d-\d\d', d))  # noqa: E731
    day = day if full(day) else None
    if s.get('up') == 'month':
        of, on = (re.search(rf'(?i)\b({"|".join(MONTHS)})[a-z]*\.? {n}\b', x) for n, x in ((r'(20\d\d)', it.get('title') or ''), (r'(\d\d?)', file)))
        return (f'{of[2]}-{MONTHS[of[1].lower()]:02d}-{int(on[2]):02d}' if of and on else day), True
    up = next((d for d in (it.get('date'), it.get('uploaded')) if full(d)), None) if s.get('up') else None
    if not up:
        return day, True
    went = datetime.date.fromisoformat(up)
    if s['up'] == 'yymmdd':
        m = re.search(r'(?<!\d)(\d\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)', file)
        for found, most in ((day, 10), (m and f'20{m[1]}-{m[2]}-{m[3]}', 45), (day, 45)):
            if found and -3 <= (went - datetime.date.fromisoformat(found)).days <= most:
                return found, True
        return up, False
    last = (went + datetime.timedelta(days=3)).isoformat()  # some went up a day or two before they aired
    for found in (us_days(file), [day or ''], us_days(f"{it['id']} {it.get('title', '')}")):
        found = [d for d in found if d and d <= last]
        if found:
            return max(found), True
    return up, False


def episodes(key, surveys=None):
    """A show's episodes, in order: {'dt': its day or None, 'p': [(item, file, seconds), ...], 'secs': their sum}."""
    s, surveys = SHOWS[key], {} if surveys is None else surveys
    lo, hi = (60 * x for x in s['len'])
    days, loose, whole, posted = {}, [], [], {}
    for part, names in s['src']:
        if part not in surveys:
            surveys[part] = survey(part)
        shows = surveys[part]
        for name in names or list(shows):
            for it in (shows.get(name) or {}).get('items', []):
                if it.get('stream_only') or it.get('error') or not re.search(s.get('id', ''), it['id']):
                    continue
                if s.get('join') == 'item':
                    fs = [f for f in it.get('files', []) if not (len(f) > 3 and f[3]) and re.search(s['f'], f[0]) and not (s.get('skip') and re.search(s['skip'], f"{it['id']}/{f[0]}"))]
                    p = [(it['id'], f[0], f[1]) for f in sorted(fs, key=lambda f: (inning(f[0]), natural(f[0])))]
                    if lo <= sum(r[2] for r in p) <= hi and not any(same(p, e['p']) for e in whole):  # a game posted twice, once
                        day = s.get('on', {}).get(fs[0][0]) or day_of(s, it, fs[0][0], next((f[2] for f in fs if f[2]), None))[0]
                        whole.append({'dt': day, 'p': p, 'secs': sum(r[2] for r in p)})
                    continue
                for f in it.get('files', []):
                    file, secs, day = f[0], f[1], f[2]
                    if (len(f) > 3 and f[3]) or not re.search(s['f'], file) or (s.get('skip') and re.search(s['skip'], f"{file} {it.get('title', '')} {it.get('about') or ''}")):
                        continue
                    if s.get('day'):
                        day = file_day(file, s['day'])
                    on = s.get('on', {}).get(file) or s.get('on', {}).get(f"{it['id']}/{file}")
                    day, named = (on, True) if on else day_of(s, it, file, day)
                    if s.get('days') is not None and (not day or weekday(day) not in s['days']):
                        continue
                    if s.get('only') and day not in s['only']:
                        continue
                    if s.get('yrs') and day and not s['yrs'][0] <= int(day[:4]) <= s['yrs'][1]:
                        continue
                    if s.get('months') and (not day or int(day[5:7]) not in s['months']):
                        continue
                    if not lo <= secs <= hi:
                        continue
                    rec = (it['id'], file, secs)
                    if day and named and not s.get('order'):
                        if rec not in days.setdefault(day, []):
                            days[day].append(rec)
                    elif day and not s.get('order'):  # several of its items may have gone up in a day, or one twice
                        if not any(e['dt'] == day and abs(e['secs'] - secs) <= 2 for e in whole):
                            whole.append({'dt': day, 'p': [rec], 'secs': secs})
                    elif not any(abs(r - secs) <= 0.1 * secs for r in posted.setdefault(plain(file), [])):  # posted twice, once
                        posted[plain(file)].append(secs)
                        loose.append(rec)
    again = {}  # a file posted under several days (a gospel hour's, on eleven more Sundays) is one recording, its name's day's or the first's
    for day in sorted(days):
        for r in days[day]:
            if sum(c.isdigit() for c in r[1]) >= 6:
                again.setdefault((os.path.basename(r[1]), r[2]), []).append(day)
    again = {k: next((d for d in us_days(k[0]) if d in v), v[0]) for k, v in again.items()}
    for day in days:
        days[day] = [r for r in days[day] if again.get((os.path.basename(r[1]), r[2]), day) == day]
    for day in [d for d in days if days[d]]:
        p = in_order(days[day], s['join']) if s.get('join') else [max(days[day], key=lambda r: r[2])]
        whole = [e for e in whole if e['dt'] != day or abs(e['secs'] - sum(r[2] for r in p)) > 2] + [{'dt': day, 'p': p, 'secs': sum(r[2] for r in p)}]
    out = sorted((e for e in whole if e['dt']), key=lambda e: e['dt']) + [e for e in whole if not e['dt']]
    loose.sort(key=lambda r: natural(re.sub(r'^.*/', '', r[1]) if s.get('order') != 'number' else re.sub(r'^\d+-\d+-', '', r[1])))
    out += [{'dt': None, 'p': [r], 'secs': r[2]} for r in loose]
    return out


def main():
    surveys, m = {}, lambda x: f'{x // 60}:{x % 60:02d}'
    for key in sys.argv[1:] or SHOWS:
        eps = episodes(key, surveys)
        L = sorted(e['secs'] for e in eps)
        dates = [e['dt'] for e in eps if e['dt']]
        print(f"{key:13} {SHOWS[key]['n'][:40]:40} {len(eps):5}"
              + (f"  {m(L[0]):>7} {m(int(statistics.median(L))):>7} {m(L[-1]):>7}" if L else '')
              + (f'  {dates[0]} to {dates[-1]}' if dates else ''))


if __name__ == '__main__':
    main()
