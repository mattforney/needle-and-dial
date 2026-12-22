# The stations to come: what the Archive has

The third pass of the survey (9 Dec 2026), for Matt's calls of that day:
- Night-time skywave stations: distant clear-channel stations in news and talk.
- A daytimer: a small-town full-service station (news, sports, music programs, talk, local programs, gospel on Sunday mornings).

No years were left out. The full tables are in `nightnews.md`, `nighttalk.md`, `dayprograms.md` and `dayservice.md`, and the data is in their `.json.gz` files. Those of the night station's own passes (`nightnews`, `nighttalk`, `nighthosts`, `newstalk` and `mornings`, 7.4 MB) left the tree on 22 Dec 2026, WEMP's lineup being drawn from the later ones (audit P8): `git show 1e089bb:research/library/nightnews.json.gz > nightnews.json.gz` gives one back.

How to read the numbers:
- **What was read.** Each kind's 400 most downloaded items were read whole, every file, and grouped into series by creator, or by title without its dates and numbers. Reading every item of the broadest kinds would take days: the newscast search alone matches 318,007 items.
- **Hours in sets** counts every file, so a broadcast that sits in three overlapping sets counts three times.
- **Dated broadcasts** counts the distinct air dates in the file names. Each date contributes its longest file, so its hours are a floor on what is unique. Files without full dates in their names are left out of it.
- **Years** are where the dated broadcasts fall: first to last, and where the middle half of them sits.
- **Licence marks** are whatever the uploaders chose. Nothing here is checked for rights, and nothing is picked.

## The night-time stations: news and talk

**Talk**

| Series | Years | Dated broadcasts | Hours in sets | Notes |
|---|---|---|---|---|
| Art Bell: Coast to Coast AM, Dreamland, Somewhere in Time, Dark Matter, Midnight in the Desert | 1993–2016, most 1997–2004 | about 1,600, at least 4,000 hours | 16,453 for the kind, both eras together | Coast to Coast AM's owners have sold his shows to subscribers since September 2019 (the Art Bell Vault, part of Coast Insider at $6.95 a month). 12 of the 400 items carry licence marks. |
| Coast to Coast AM after Bell: George Noory, Ian Punnett, George Knapp | 2003–2016, most 2005–08 | about 1,350, at least 1,800 hours | | Premiere Networks' show, still on the air. Many are split into hour files, so the floor is low. |
| Phil Hendrie | 1991–2013, most 2001–09 | 3,644, at least 5,300 hours | about 13,800 | Hendrie sells his own archive (the Backstage Pass, 30,000 hours and more). No licence marks. |
| Jean Shepherd | 1953–77, most 1966–74 | 1,078, at least 810 hours | about 2,700 | WOR's late-night voice. 43 of the 166 items are marked public domain by their uploaders. |
| Bob and Ray | 1948–76, most 1951–60 | 366, at least 118 hours | about 340 | 147 of the 172 items carry their uploaders' CC BY-NC-ND marks. |
| Long John Nebel | 1956–74, most 1958 | 28, at least 69 hours | about 135 | |
| Joe Pyne, Bob Grant, Tom Snyder, Bruce Williams, Jim Bohannon, Joey Reynolds | 1960s–2000s | almost none dated | about 65 together | Thin. Bob Grant, WABC's long-time host, has about 10 hours. |
| NBC Monitor | 1955–69 | | about 10 | |

**News**

| Series | Years | Dated broadcasts | Hours in sets | Notes |
|---|---|---|---|---|
| Wartime and postwar network news: Robert Farrell's set, WA4CZD's, WWII News by year, American History Through the Eyes of Radio, AFN and AFRS news of 1944, Words at War | 1936–68, most 1940–46 | 1,309, at least 456 hours | about 1,640 | Network news, copyrighted. Robert Farrell's set (608 h) is marked public domain by its uploader, as are 14 of the 28 WWII News items. |
| Commentators: Murrow, Kaltenborn, Winchell, Pearson, Lowell Thomas | median 1941 | 68 | about 66, across 400 items | Single broadcasts, scattered. |
| America's Town Meeting of the Air | 1935–49 | | about 66 | Plus the University of Chicago Round Table (about 10 h) and Invitation to Learning (3 h). |
| Paul Harvey | to 2007, most 1987 by the years in the titles | none with full dates | 190 | 27 items of 3,038 files, averaging under four minutes. Copyrighted. |
| Voice of America | newscasts 2014–24; features 2008–15 | | 215 of newscasts, 131 of features | 2,599 five-minute newscasts: ready-made top-of-the-hour news for a modern night station. A US government work; all 111 newscast items are marked public domain. The features are slow-English Learning English programs, mostly marked CC BY-NC-ND by their uploaders. |
| Free Speech Radio News | 2004–13, most 2007–11 | 2,307, at least 1,099 hours (about half an hour each) | about 1,900 | The main set has no licence mark; five small uploads are CC BY-NC-SA. |
| Democracy Now! | 1996–2013, most 2005–07 | 367, at least 348 hours | about 370 | The show has licensed its own content CC BY-NC-ND (non-commercial, no derivatives) since November 2008; most of these uploads are older. |
| Armed Forces Radio | 1942–57, most 1944–50 | 1,145, at least 565 hours | about 2,300, plus about 430 of Vietnam-era AFVN | Mostly music and variety: One Night Stand's dance-band remotes and Jubilee (about 97 h together), Command Performance; some news. Federal productions; 43 items are marked public domain, but the music in them may not be. |

## The daytimer: full service

| Kind | What there is | Years | Hours | Notes |
|---|---|---|---|---|
| Baseball | Classic Baseball on the Radio (three overlapping sets, the largest holding 797 games), the Yankees, Dodgers, Giants, White Sox | 1934–79, most 1960–70 | 865 game dates, at least 2,185 hours; about 6,300 in sets | Copyrighted broadcasts. Afternoon games suit a daytimer. |
| Local sports | High school football from small AM stations: WNPV 1440 (Lansdale, Pennsylvania; 218 h), WMNZ 1050, WDIS 1170, KDTH, KORN, and DLC Media's Washington High School games | 1964–2026, most 2012–20 | about 530, about 500 of it football | WNPV's and DLC's uploads are CC BY-NC-ND. Real small-town AM play-by-play. |
| Country music programs | The Grand Ole Opry (one uploader's four sets, 160 h), Pat O'Daniel and His Hillbilly Boys (35 h), Log Cabin Jamboree, Country Style U.S.A. and Melody Roundup (about 40 h together). Modern: WAMU's Dick Spottswood show (74 h, 2003–06): classic bluegrass, country, string bands and gospel | 1936–50; 2003–06 | about 310 | The Opry sets are undated and marked public domain by their uploader. |
| Gospel | The Golden Gate Quartet Sings (20 h); WBYW-FM's Sunday Morning Gospel Jubilee (Grand Rapids, 1993, 11 h), a real station's Sunday-morning block; Connemara Community Radio's Faithful Friends Gospel Music Hour (197 h, 2017–21); Momma T's Gospel Hour (69 h, 2022–26); Southern Gospel Today (17 h, 2018) | 1993; 2017–26 | about 310 | International Gospel Hour (82 h) is sermons, and Family Theater (about 435 h, 1947–57) is Catholic drama. The Golden Gate and Connemara uploads are marked CC BY-NC-ND, Southern Gospel Today's BY-NC-SA. The Gramophone's own sacred records could fill Sunday mornings too. |
| Government transcriptions | Proudly We Hail (Army and Air Force recruiting, 1946–57, on as many as 1,300 stations; about 320 h in overlapping sets), Guest Star (Treasury savings bonds, about 160 h, 1947–60), Treasury Star Parade (42 h, 1942–44), This Is Civil Defense (about 30 h, 1950s) | 1942–60 | about 560 | Public-service programs that small stations really aired. Federal productions; the music in them may not be public domain. The kind's biggest hit, Family Theater, isn't one. |
| Farm | Almost all of it is one community station's Farm Talk (KSKQ, 2014–21). Vintage: about an hour (a 1947 Farm and Garden Program, one National Farm and Home Hour of 1949) | | about 70 | |
| Homemaker and morning shows | Almost none usable: Arthur Godfrey (about 9 h, 1950–72). The modern hits are BBC breakfast shows (stream-only) and community radio | | | |
| Public service announcements | Two sets of 1937–50 transcriptions (18 h, marked public domain by their uploader), This Is Civil Defense, NAB spots of 1988 | | about 25 | |
| Swap shops and call-in shows | Almost none: KDKA's tribute to its Party Line (1971, 2.7 h); WDEV's Trading Post during the station's 90th-anniversary special (2021, 0.9 h) | | about 4 | |
| Airchecks, and today's stations recorded | Mostly big-market talk (Opie and Anthony, about 10,800 h), college and community radio, and stations abroad (Radio Ceylon, Elche, Cairo) | | | Nothing like a small-town full-service day. |

## What it comes to

- **The night stations** have two deep eras:
  - **1940s to 70s:** wartime and postwar news (about 1,300 dated broadcasts), Armed Forces Radio's music and variety (about 1,100), Jean Shepherd (about 1,100 shows), Bob and Ray, and Long John Nebel.
  - **1990s to 2000s:** Art Bell (about 1,600 shows), Coast to Coast AM after him (about 1,350), Phil Hendrie (about 3,600), Free Speech Radio News (about 2,300) and Democracy Now!, with VOA's five-minute newscasts (2014–24) for the top of the hour.

  The later era is the deeper library: about 6,600 dated talk shows against about 1,500. But its two biggest talk libraries are also their owners' products today: Coast to Coast AM sells Art Bell's shows, and Hendrie sells his own archive. That makes them the likeliest of these to be taken down.
- **The daytimer**'s programs exist in either era:
  - **Vintage:** baseball, barn dances, government transcriptions and Sunday gospel.
  - **Modern:** high school football, bluegrass and gospel hours, and a farm talk show.

  Its local half (farm and market reports, a swap shop, homemaker talk, the community calendar) barely exists on the Archive at all. It would be ours to write and voice, as the stations' promos are.

## The fourth pass (10 Dec): Art Bell's nights, the night talk, spots, the daytimer's programs

For Matt's calls of 9 Dec: WEMP, News/Talk 840, New York, at night; KOTW, Hometown Radio 840, Ottumwa, by day; both leaning on the 1990s and 2000s. The tables are in `artbell.md`, `nighthosts.md`, `spots.md`, `smalltown.md` and `dayshows.md`. Hours in sets overlap where uploaders' sets do.

**Art Bell, every night.** 5,198 items, every one read.
- 1,606 nights are Bell's: dated, and either named for him or before 2003 (when George Noory took the weeknights) and named for no one. Another 986 are other hosts', and 3,632 from 2003 on name no host.
- 1,493 of his nights are one file. The median runs 2.7 h; half run 2.4 to 2.9 h, and 269 run over 3 h.
- Most fall in 1996–2002, 127 to 192 nights a year (48 in 2000, the year he stepped away). 1998 has 152 and 1999 has 135.
- The same date in the year sharing the calendar: 17 of December's nights in 1998 (for 2026), 12 of January's in 1999 (for 2027). Every date of the year has a Bell night in some year, but one day in June.
- One item, The Ultimate Ultimate Art Bell Collection, holds 1,010 of the nights (2,563 h).

**Night talk beyond Bell.**
- Deep: Tom Leykis (about 2,250 h in sets, 1990–2012, most from his KLSX years); Rush Limbaugh (628 h, 2005–17); Opie and Anthony (1,156 h in this pass's sample, 1998–2002); Leo Laporte's The Tech Guy (504 h, 2004–09, 98 items with a licence); Heather Wade (1,973 h, 2015–24, licensed); Car Talk (about 950 h, NPR's).
- Thin: Bob Grant (about 9 h of best-ofs), David Brudnoy on WBZ, Bruce Williams (8 h), Ray Briem (7 h), Joey Reynolds, Larry King and Jim Bohannon (a few hours each); Frank Morano on WCCO (82 h, 2025); WWL's Road Gang with Dave Nemo (about 10 h, 1978–98).
- Not for the air: Jeff Rense's archive (428 h) comes with a white nationalist's program from his network, and Tom Metzger's items are his own.
- Network news since the 1970s: nothing commercial in quantity, only NPR's hourly newscasts (576 h, 2009–20) and VOA's. NND News Radio is ours to write.
- Sports: Jim Rome (44 h, 2005–12) and WFAN in fragments; play-by-play since the 1970s, almost none.

**Spots and fillers.**
- 1940s–50s: Old Radio Adverts (374 spots, 1955–57, marked public domain), Radio Commercials Shows (213, 1948–58), two 1940s–50s sets (124).
- 1960s–80s: the Ad Council's PSAs (about 360, 1963–89, Smokey Bear among them), Coca-Cola's pop commercials (107), psychedelic-era promos and spots (516, most from 1967), a 1975 aircheck's spots (29).
- 1990s: WKLC's local commercials, West Virginia, 1999 (355 spots): the one small-town set of the era.
- Features: Paul Harvey (about 190 h of The Rest of the Story and News and Comment); 60-Second Science (2,209 spots, Scientific American's).
- NOAA Weather Radio (about 1,900 h, 2015–26), public domain.

**The daytimer's programs.**
- Small stations' own archives: KDTH, Dubuque, Iowa (2016–23: high school football 58 items, basketball 92, baseball 63); KORN, Mitchell, S.D. (2001–25: basketball 585, football 181, baseball 109); WKAC, Athens, Ala. (2012–25: church services, high school sports, talk); KICK-FM's morning show, Beer for Breakfast (294 h, 2008–12, licensed); Quicksie 98.3, Kentucky (1,450 news items, mostly 2021); KBND, Bend, Ore. (news 293, talk 163, 2010–13); KSKQ's farm talk (272 items).
- Syndicated: Paul Harvey; Sunday's religious hours (Turning Point 1,052 h, 2004–21; Back to the Bible 170 h; Thru the Bible 110 h; Unshackled and Focus on the Family, 22 h each); American Country Countdown (130 h, 2020–21); Rick Dees (about 2,000 h, 1982–2026); Casey Kasem (about 41 h); the Grand Ole Opry (160 h of the old shows, 19 h of 2025–26).
- Thin: swap shops (about 4 h), farm networks (one item), obituaries and calendars (one 1963–77 set, 8 h), weekend sports (two Indy 500 broadcasts).

**What it changes.**
- WEMP's weeknights, 1 to 6 AM: Bell's nights can fill the block by date. Under Coast to Coast AM's clock five hours hold 3 h 38 min of program, so a typical night's show runs about an hour short; the clock's own answer was to repeat an hour.
- WEMP's evenings and weekends, by depth: Leykis, a Rush replay, Laporte on weekends, Heather Wade late on weekends, Opie and Anthony. Rights case by case.
- KOTW: Iowa high school sports exist (KDTH, 2016–23), and a small town's commercials of 1999 (WKLC). News, weather, farm markets and the community calendar stay ours to write.

## The fifth pass (10 Dec, evening)

Matt's calls that evening set WEMP's weekdays (Eastern): Rush Limbaugh to 6 PM, Tom Leykis 6 to 10, Phil Hendrie 10 to 1,
Art Bell 1 to 5. Weekends: Leo Laporte in the late afternoon, and Art Bell's weekend nights. The fifth pass looked for
what fills the rest: WEMP's mornings (5 to 9 AM), weekend specialty hours, and the features KOTW takes (`mornings.md`,
`weekends.md`, `features.md`). A stream-only item can't be played by the page, so it counts for nothing here.

**WEMP's mornings.**
- The 5 AM hour's network newsmagazines of the era (First Light, America in the Morning) aren't on the Archive. This
  Morning with Gordon Deal has 255 shows, all from 2015 and all stream-only. WSJ This Morning has 34 playable half-hours,
  2021–22.
- Morning shows: Imus in the Morning has 137 shows, 2010–18, about 1.8 h each as KCAA carried them; WNBC's Imus of
  1971–72 adds 50 h, and the 1980s a few hours of airchecks. Glenn Beck has 184 shows, 2018–21, about 2 h each (it aired
  9 to noon). Bob & Tom has 45 items, mostly bits. New York's own mornings beyond Imus: Curtis and Kuby, 1.3 h.
- All-news: VOA's newscasts and Free Speech Radio News are public or nonprofit, so they stay off WEMP.

**WEMP's weekends.**
- Specialty shows are thin. Rudy Maxa's travel show has 370 items, 2011–25, of which about 80 are playable. The Money
  Pit, Denver's Money Talk and the BBC's gardening shows are stream-only. Car Talk is deep but NPR's.
- Late nights: Heather Wade, 1,764 h, 2018–24, licensed; Art Bell's Midnight in the Desert, 237 h, 2015–16; Bell's
  1990s Dreamland and Somewhere in Time are in the fourth pass's artbell part. Coast to Coast AM after Bell (3,219 h,
  1999–2009, most of it George Noory's) stays off, by Matt's call of 9 Dec.

**KOTW's features.**
- Paul Harvey: The Rest of the Story runs to about 620 files of about four minutes, enough for one a day for more than a
  year and a half. Whole noon editions of News and Comment (about 15 minutes) are only 9; there are 140 files of four to
  seven minutes, and some 3,800 of two to four, which may be newscasts in parts. A daily Harvey newscast needs a
  closer read of those.
- 60-Second Science: 2,579 spots in one item (Scientific American's), enough for one a day for about seven years.

**A correction to the fourth pass.** KICK-FM's morning show isn't an American station's: its items are CKIC-FM's,
Red River College's campus station in Winnipeg (Matt's note of 10 Dec). KOTW's local programs are KDTH's, KORN's,
WKAC's and KBND's.

## The sixth pass (11 Dec): WEMP's weekday shows, read whole

Matt's calls of 10 Dec (night) set WEMP's weekday mornings: This Morning with Gordon Deal 5 to 6 AM Eastern, Imus in the
Morning 6 to 10. With Rush Limbaugh to 6 PM, Tom Leykis 6 to 10 and Phil Hendrie 10 to 1, the sixth pass read every item
each show's search finds and found each day's show by its date, as the fourth did Art Bell's nights (`deal.md`,
`imus.md`, `limbaugh.md`, `leykis.md`, `hendrie.md`). It also asked whether the Archive gives a stream-only file to anyone
(`downloads.md`).

**What plays.** Days the Archive gives anyone, and what a day holds:
- Limbaugh: 3,054 days, 2005 to 2017, nearly every weekday of those years; three files a day of about 36 minutes, his
  hours without their breaks.
- Leykis: 1,237 days, 2003 to 2009, most of 2004 to 2008; four files a day of about 36 minutes. 49 are named as repeats.
- Hendrie: 3,685 days, 1996 to 2013, nearly every weekday from 1999; a day is one file of about two hours, or three of
  about 39 minutes. One "day" of ten hours under 2 January 1998 is a set misdated.
- Imus: 2,010 days, 2010 to 2018: KCAA's podcast of the show, one file a day of about two hours (an hour from 2015). WNBC's
  airchecks of 1971 to 1977 add about 30.
- Gordon Deal: 34 days, 14 June to 22 July 2022, about 34 minutes each, in the Archive's podcast collection. His 2015 shows
  (255) and four of 2021 and 2022 are stream-only.

**Stream-only, tested.** A HEAD request on each file's download address, as the radio asks for a file: the Archive asks
for a sign-in (401) or refuses (403) wherever the file itself is private, as Gordon Deal's 2015 and 2021 shows, The
Money Pit's and Rudy Maxa's older ones are. No rule of ours can play those. Where only the item is marked stream-only and
its file isn't private (KDMT's hours, the BBC's gardening show), the Archive gives the file (200), so those could be
approved by the stream-only list (`catalog/review/stream-only.json`). KDMT's items are hour-long captures of a Denver
business-talk station's air, its IDs and ads included, not one money show; the BBC's stay off WEMP as public
broadcasting.

**Drafted.** `tools/wemp_weekdays.py` (on the wemp-weekdays branch) matches each weekday on the air to a day of its show:
the same date in a year sharing the calendar (Limbaugh's and Hendrie's 2009 for 2026), else the same weekday within three
days, else the same weekday at the nearest time of year (Gordon Deal's summer of 2022). Every weekday of the beta's three
weeks has its five shows.

