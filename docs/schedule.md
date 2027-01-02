# How the schedule works

Each station's week is built from that week's catalog snapshot (see [weekly.md](weekly.md)), the same for every
listener. `tools/test_engine.js` checks every rule below for every week the page carries. Because the week is fixed,
the page's Radio Log can list every program on every station for the seven days ahead, by day and hour, with a
station's full playlist on request, and put any of them in the listener's calendar
([playback.md](playback.md#a-program-in-the-listeners-calendar)): as far as those days are drafted. A day of next week before Saturday drafts it says
"Next week's programs are posted on Saturday" instead of listing it from this week's catalog, whose crate stations'
episodes would be the wrong ones, and in a time zone west of Eastern, Sunday's listings stop at the week's turn
(audit A13, 14 Dec 2026).

## The week

- A week starts at Monday 00:00 Eastern time and follows daylight saving time, as US networks do. So the week with
  the second Sunday in March runs 167 hours, its 2 AM hour skipped, and the week with the first Sunday in November
  169, its 1 AM hour twice. Each week is built to its own length.
- Eastern time from 7 December 2026 (audit C4). The two weeks before started at 00:00 Central, and the second of them
  ran 167 hours, to 11 PM Sunday Central: the same schedule as drafted, its last hour cut.
- Every week starts on the hour, so every hour opens with the legal ID at :00, whatever the week's length.
- Rocket's two Christmas countdown serials (the owner's call, 5 Dec 2026) play a chapter a day, each on the month and day it
  first aired, the last on Christmas Eve: Jump Jump and the Ice Queen at 4 PM Eastern (weekdays from 22 Nov 1948) and
  Jonathan Thomas and His Christmas on the Moon at 5 PM (every day from 29 Nov 1938), right after the legal ID
  (`cdTargets` in `src/engine.js`; `c` in `catalog/holiday.json`). They joined on 5 Dec, so this year they start on
  7 Dec and play two chapters a day until they have caught up, Jonathan Thomas on the 14th and Jump Jump on the 15th.
- Holiday programs keep to Eastern days and hours: A Christmas Carol from 6 PM on Christmas Eve, the New Year's Eve
  concert's midnight track at midnight. Apollo 8's tape airs at 7:11 PM on 24 December, the moment it began in 1968
  (6:11 PM in Houston).
- A station's holiday programs play in one order for the season (the owner's call of 15 Dec 2026, `holLists` in
  `src/engine.js`): each day takes the next ones on from where the day before stopped, and when all of a kind
  (Christmas, New Year's) have played, the order starts again, the same. A day had drawn its own, so in the season's
  first week some played two and three times while others waited. The order ranks the programs by a hash of the
  station, the kind and the program, so one held out of a week leaves the others where they were. It starts on 16
  December (`HOL_ONE_ORDER`): the 14th and 15th keep the draws they aired with, and what they played comes last in
  the order, the least recently played first, as `catalog/holiday.json` records it (`aired`, which a rebuild keeps),
  so a later week whose programs differ (one held out) still knows what aired. On Christmas Eve and Christmas Day a
  station plays as many as fit in its hours; one the day had no room for waits for the next time round. Story Hour has
  about 85 Christmas slots in the season and 242 stories, so about a third of them air this year.
- A few classics play at set times instead (the owner's call of 15 Dec 2026, `HOL_SET` in `src/engine.js`): on Story
  Hour, The Fir-Tree, The Little Match Girl and The Tailor of Gloucester at 8 PM Eastern on the 21st, 22nd and 23rd;
  The Gift of the Magi at 10 PM on Christmas Eve, after A Christmas Carol, and A Visit from St. Nicholas at 11:55 PM;
  Christmas Every Day at 9 AM on Christmas Day. Each starts at its minute (on the hour, right after the legal ID) and
  plays once in the season: none is in the season's order, and the poem is no fill in its week. In that week a
  program that would run into one gives way to another that ends before it, a holiday one on the holiday's days,
  rather than leave the air to the fill (`tools/test_holiday.js` checks the times and the once).
- **Easter's programs** (the owner's call of 27 Dec 2026) are a season of their own, whose days move from year to year. The
  picks are in `research/easter/picks.json`, each with its day counted from Easter Sunday (-7 is Palm Sunday, -2 Good
  Friday), and `research/easter/build.py --year 2027` puts that year's dates to them in `catalog/easter.json`. A week
  whose days meet the season's carries it in its snapshot as its holiday programs (`season` in `tools/ndlib.py`), with
  tables of its own in place of Christmas's (`P.holWin` in `src/engine/04-holidays-blocks.js`):
  - Every program has a minute of its own (`set`), as Christmas's classics do, and plays once. The day's other programs
    are the station's own.
  - Easter Sunday also has shows that first aired on an Easter Sunday and never mention it (the owner's call of 27 Dec 2026):
    all of Jack Benny's on Laugh Line, in order from 9:06 AM; from the afternoon on, Gunsmoke, Challenge of the Yukon and
    Frontier Gentleman on Prairie, Johnny Dollar and The Saint on Whodunit, and The Shadow, Suspense and The Chase on
    Midnight; and on 6925 every pirate in its library heard on an Easter Sunday, 18 shows from 2009 to 2024. 6925's day
    is laid out in three runs, from midnight, 9 AM and 7 PM Eastern, each on the hour and each show a few minutes after
    the last: a show has to end before a set time, so one set alone leaves up to half an hour to the fill.
  - From Palm Sunday to the Saturday, each of Laugh Line's evenings has three to seven Easter comedies, many at the hours
    their networks gave them, and from Wednesday to Good Friday its afternoons have The Couple Next Door's.
  - Laugh Line's Easter Sunday is comedies from other Easters nearly all day (the owner's ask of 27 Dec 2026, for the series
    added in January 2027): the night's by year from midnight, 1934 to 1955; the morning's, from 7, and the evening's,
    after Benny, all about the day; and Fred Allen's full hour of 1942 to close it.
  - In 1948 Easter was on 28 March as in 2027, so that Holy Week's days of the week are the same, and its Easter shows
    air on their own dates, at the hours their networks gave them: Fibber McGee and Molly on Tuesday at 9:30 PM Eastern,
    say, and The Shadow on Easter Sunday at 5.
  - One that falls in an evening's block takes its slot, and the evening goes on around it (`held` in
    `tools/blocks.py`, `setSpans` in the engine). A marathon, or a window of Story Hour's kinds of story, that it runs
    into gives way whole; the children's hour goes round it as an evening does, with children's stories, and children's
    poems between them.
  - The Gramophone and the Jukebox play the day's records through that day's hours (`only`): Palm Sunday's, Good
    Friday's and Easter Sunday's, each on its own day. On the Gramophone those hours are its sacred records' (`sacred`),
    which fill what the day's own leave; Easter Sunday's have a sermon on a record too (the owner's call of 27 Dec 2026), the
    week's one.
  - On Easter Sunday a gap between programs opens with one of the season's records, or on Story Hour one of its poems
    (`fill`), and the station's own fill takes the rest: there are too few of them to go round.
  - What's kept for the season stays out of the crates and the rotations for two weeks either side of it (`near_season`),
    with Story Hour's other readings of its stories and Nocturne's other performances of its works, so no episode, story
    or work comes round just before its day or just after.
  - `tools/test_easter.js` checks the times, the once, and the evenings around them. `python3 tools/build.py --preview`
    makes a page that plays every pick (`listen/easter.html`).
- **A holiday's programs are listed on Stations**, every holiday's in the same way (the owner's rule of 31 Dec 2026, for
  the ones still to come too). They're all under one heading, Holiday programming. Each holiday has a menu of its own there,
  with its name on it, in the year's order, and Christmas and New Year's Day are apart though one catalog has both. In it,
  each station that airs any has its own under its name, in the dial's order: every recording, linked to its upload. So a
  listener can see which recording airs on which station.
  - `HOLIDAYS` in `tools/site_pages.py` has a line for each holiday, Independence Day, Halloween and Thanksgiving among
    them, and the page's sentence on them is written from it. When a holiday's programs are in a catalog, name that catalog
    in its line: the menu, the lists and their counts follow by themselves. A kind of station that a season hasn't had before
    (Mission Control, say) needs its lines written in `programs()` there.
  - A talk station (558, 87.9, 94.5, 840) has its holiday programs in its weeks with all its others, so its list is the shows
    made on the holiday, or named for it, that play around it.
  - `tools/test_site_pages.py` (5) stops a season that has no line, a list in another order, and a station whose
    recordings aren't all under its name.
- On the nights the clocks change, a program running through 2 AM plays all of it, once: the schedule runs on real
  time from the week's start, so the hour the clock skips cuts nothing off and the hour it repeats plays nothing
  again (`tools/test_engine.js` checks both weeks).
- The page shows every time in the listener's own time zone.
- `weekStart` in `src/engine.js` and `week_start` in `tools/ndlib.py` count the weeks; `tools/test_engine.js` checks
  them against each other and against the time-zone database for 30 years.

## Every station

- Every hour opens with the legal ID at :00.
- A program starts after a station break, on a minute its length allows, so it ends before the top of the hour:
  - up to 14:50 long: on a quarter hour
  - up to 29:50: on :00 or :30
  - up to 59:50: on :00
- On the five old-time radio stations, from the week of 4 January 2027, a program also starts late: right behind one that
  ran up to two minutes past its half hour or quarter hour, where it still ends before its own next mark (`schedule.late`
  in `src/stations.json`, and `late` on the station's line; `lateStart` in `src/engine.js`). It began with Laugh Line,
  and the owner had it switched on for the other four too (28 Dec 2026). Many of the old recordings run a few seconds over
  thirty minutes, and each left half an hour of records behind it: 33 hours of Laugh Line's first week, and 10
  with this; on the other four, 77 hours in all, and 35. The top of the hour is always on time, and so are the
  evenings' known marks. Rocket's hour of science goes by it too.
- The break is 10 seconds. From the week of 7 December it is 12 (a snapshot's `brk`), so the longest recorded
  announcements fit it with the load gap after them. Before a program those 2 seconds would push out of its slot (a
  29:49 episode would otherwise need a whole hour), it stays 10.
- Ads, 78s, poems, interludes or vault tracks fill the gaps, packed so nothing is faded out, and up to a minute of
  interval signal covers the rest. (6925's gaps are its own: below.)
- The five old-time radio stations' ads are `catalog/ads.json`'s: the 62 they've had since the first prototype and, in
  weeks drafted since 27 December 2026, 305 more commercials and public service announcements of the 1930s to 60s, picked
  in `research/spots/` from the library survey. One can be a stretch of a longer recording. A title opens with whose it
  is, then a colon, and no gap plays two of the same sponsor's. With this many, each airs about once or twice a week on a
  station.
- **The weather** (`src/engine/05-weather.js`; the owner's calls of 27 Dec 2026): from Monday 11 January 2027 the stations but
  6925 and 840's give their own city's weather, on the same date in the year of one of their shows, in their announcers'
  voices ([weather.md](weather.md)). It fills between shows, about once an hour where there's room, and whenever it's
  convenient on a station whose shows run an hour or more:
  - A report opens a gap, right after the show before it (or after the legal ID, in a gap that runs through the top of the
    hour), where the gap has room for it, none has aired yet in that hour of the clock, and the last was 40 minutes before
    or more. The ads or interludes after it are packed into what it leaves, so every show, break and legal ID starts when
    it would have without it.
  - The Gramophone, Free Form and the Jukebox have no gaps, so each of their hours is packed short by the report, which
    goes between two records, before the sweeper nearest the half hour.
  - Mission Control's sits between its Quindar tones, and the short pieces in its gap are packed again around it.
  - A station repeats the day's report all day, the day turning at midnight in its city.
  - In the week of 11 January that's all 168 hours on the Gramophone and the Jukebox, about 160 on Free Form, Story Hour,
    Nocturne and Rocket, 130 to 140 on Whodunit, Midnight and Prairie, about 100 on Laugh Line, 68 on the
    Taper's Section and 41 on Mission Control.
- **Spacing**: from the week of 7 December, a program doesn't start again within 12 hours of its last start on its
  station, where the station has another it could start instead (`schedule.spacing` in `src/stations.json`). Some
  libraries are small (37 works on Nocturne, the 130 or so hours Rocket plays by day), and without it a work could come
  back within the hour.
  - Each new round of a station's programs, or of a series' episodes, starts with half that weren't among the last
    round's final half.
  - It holds across the week boundary: the page's first week carries what each station started in the last 12 hours
    of the week before (`spacingBefore`, worked out by `tools/tails.js` when the page is built), so a program from late
    on a Sunday isn't played again early on the Monday. Each week's snapshot keeps that tail of the week before, from
    when it is drafted (`before`, audit P7), so a week is built from its own snapshot alone and older snapshots can
    leave the tree (`tools/snapshot_archive.py`); `tools/pins.js` checks that what a snapshot keeps is what the week
    before leaves.
  - Where every program the station could start next has played within 12 hours, the one that played longest ago goes.
    Over the eight weeks from 7 December that happens six times (four on KRCT, two on KTPA), never sooner than eight
    hours.

## The music stations

- The legal ID opens each hour.
- From 7 December a sweeper plays between records about every quarter hour: before the first record to start at or
  after :15, :30 and :45.
- The Gramophone plays a record from the first week of the 101st year after the one it came out in, when it's in the US
  public domain (the owner's cutoff of 4 Dec 2026; `gramophone_crate` in `tools/ndlib.py`): 1926's from the week of 4 January
  2027. Its catalog's years are the Archive's, which say when a record was made, and some made late in 1926 came out in
  1927. So 23 that did, or that nothing shows out by the end of 1926, carry 1927 and join in January 2028
  (`GRAMOPHONE_1927` in `research/library/build.py`, with how each is known; the owner's call of 27 Dec 2026).
- From the week of 4 January 2027, in the weeks of the program blocks, the Gramophone gives Sunday mornings from 8 to 9
  Eastern to its sacred records (the owner's call of 6 Dec 2026; `schedule.blocks.sacred` in `src/stations.json`): hymns,
  sacred songs, spirituals and liturgical music from 1901 to 1926, which play only then. They are those it held as
  sacred (one copy of each) and a hymn that was in its rotation, then every sacred record of the Great 78 Project's that
  the survey found (`research/library/survey.py sacred`) and the rules let in, by their subjects or a hymn's title
  (`gramophone_sacred` in `research/library/build.py`, through the Gramophone's word list): one record of each title
  and performer, the most downloaded copy, and every version of a title (the owner's call of 7 Dec), the versions sharing a
  mark, a line's eighth field. Christmas's are left to the Christmas programming, and Easter's to Easter's;
  Thanksgiving's and the Jewish holidays' are reserved for their seasons; a national anthem, an opera's or a stage
  work's aria, a love song or a song that only names a hymn stays out.
- The hour goes round them as Story Hour goes round its stories (`sacred_crate` in `tools/ndlib.py`). Each week's
  snapshot carries a crate of them, two and a half hours' worth (`SACRED_CRATE`, room for the schedule to fill the hour
  to the second), in the order of a hash of each entry, so one added or taken out leaves the rest in order; the engine
  plays the crate in its order (`blockSongs` on the Gramophone's line), and the next week's starts with what the week
  before didn't play (`crateLeftOff` in `src/engine.js`, through `tools/left_off.js`). A title with versions is one
  entry, and each turn plays its next version (the snapshot's `v`), so no two versions air in a week. An entry comes
  round about every 13 weeks, and 9 at the soonest, in a trial of 30 from 4 January. A block week's snapshot also
  carries the hour (`w`, worked out in Eastern time by `tools/blocks.py sacred_hours`); a week without it (a holiday
  week's) leaves the crate as it was. The measuring's `gramophone` library measures the records, every year's, with the
  rest of the Gramophone's.
- One record in the hour is a sermon: one a week and no more, on the holidays as in any other week (the owner's calls of 27
  Dec 2026; the rules above had kept sermons out). They're of 1898 to 1926.
  - The survey never looked for sermons, so they're picked by hand in `research/library/sermons.json`: `air`, those that
    take turns in the hour, in the order they take them, which keeps each preacher's weeks apart; `season`, those kept
    for a holiday; `readings`, a preacher's records that read Scripture or hold a service and don't preach, so they
    aren't counted; `songs`, a preacher's that are sung right through, which are among the hour's songs, the one of 1927
    from January 2028; `out`, those left out, each with why, the Jukebox's sides among them, which are left to that
    station (the owner's call, the same day). A speech recognizer hears each one right through before it airs
    (`research/library/sermons.py`, the survey workflow's `listen_sermons` part), and `heard` is the day it did.
    `python3 tools/build.py --preview` makes a page that plays them all (`listen/sermons.html`).
  - They share a mark, `sermon`, as a title's versions do. Every crate opens with the one up next (`sacred_crate`), and
    the engine plays it at the first break between records after 8:27 AM Eastern (`SERMON` in
    `src/engine/03-catalog.js`), so it falls about the half hour. Once it has aired, the next one listed is up.
  - A season's catalog may have its own, a record of its Gramophone's whose line ends with the same mark. It's that
    week's one, and the crate's waits a week: on Easter Sunday it's Easter's. Of several, one a week plays
    (`holTargets`), and none fills a gap on another station.
  - `tools/test_nights.js` counts them in every week of the year.

## The old-time radio stations

- Whodunit, Midnight, Rocket, Prairie and Laugh Line play every episode of the series the owner picked (5 Dec 2026, and the
  classics missing until then, 27 Dec), from about 530 hours on Rocket to about 3,960 on Laugh Line: more than a week
  holds, and more than a page should carry.
- So each week's snapshot takes a crate of each station's (`otr_crate` in `tools/ndlib.py`; `otrCrate` in
  `src/stations.json`): 180 hours of episodes, shared among its series by their hours on file, none more than a quarter
  of the 180 (its surplus shared among the others) and none less than an hour. A station with less than 180 hours to
  share out (Rocket, whose serials keep to its evenings) takes all of it. Rocket's hour of science has a share apart, twice
  the seven hours it can play in a week: with the fiction's, its 57 hours on file would crowd some of that out, and what's
  left would come round again within the week. A series is a name across its Archive sets: the Jack Benny Program's ten
  seasons, each a set, are one series.
- Each series' share is its next episodes in air-date order (undated ones after the dated), from where the week before
  left it, round from its last episode to its first. A week airs about 145 to 153 hours of programs, less than its
  crate, so when drafting a week the engine plays the week before as the page does (`tools/left_off.js`,
  `crateLeftOff` in `src/engine.js`) and finds, for each series, the last of its crate's episodes that week played:
  the week's share starts after it. A series the week before didn't reach starts where that week's share did. So no
  episode is skipped, a serial's chapters follow one another from week to week, and a series comes round again only
  once it has played through: on Rocket, where that's about what a week airs, about once a week. With late starts Rocket
  plays all the science fiction in its crate some hours before the week ends and starts it over, so a few shows air twice,
  six days apart; where the next week has no crate of its own, each series opens after what the week before ended on
  (`programStream` in `src/engine/05-rotation.js`), so none is back within hours.
- Within the week each series plays its share in that order, its sets' episodes as one run, and the station spreads its
  series through the week: each next episode comes from a series drawn by how many it has left, not the series just
  drawn while another has some. Christmas and New Year's programs play beside the crate and aren't counted in it.
- The episodes added on 5 Dec leave out those for a holiday (Christmas, New Year's, Easter with its Palm Sunday and Good
  Friday, Thanksgiving, Halloween, Valentine's, or anything broadcast from 20 to 31 December): the Christmas and New
  Year's ones are in the Christmas programming, and those picked for Easter in Easter's. The few the stations already played stay on the year round, as
  the owner asked.
- A series the owner asked to have, or have more of, beyond the OTRR's sets (`research/library/more.json`, 5 Dec) comes from
  the uploads named there: on Rocket, more 2000 Plus; Exploring Tomorrow, Tales of Tomorrow, Beyond Tomorrow, Tom
  Corbett and Space Cadet; and its nonfiction (below). Uploads of the broadcasts only: not copies mirrored from
  podcasts, which can carry a host's introduction, nor records or TV soundtracks.
  - The copies of one episode are one episode however they name it: by its title, the names in its brackets or after
    an "aka", its part ("Part 1", "001", "p1"), its number where the series' titles number episodes, and the aliases
    `more.json` gives where an upload renamed one ("No Way Out" and "Overpopulation"). Of them it keeps one, the
    cleanest by the measuring (the owner's call of 5 Dec, as Story Hour's readings are chosen), which measures every copy
    first (Measure a library, `more`), with the title and date of the first upload listed that has the episode.
  - A radio index's upload (an item a broadcast) goes by its catalogers' title and date: its files are named by
    hashes, and their tags sometimes name another show.
- Laugh Line's classic comedies (the owner's yes of 27 Dec 2026) are the ones the first survey missed, because it read the
  OTRR's sets alone: Fibber McGee and Molly, Burns and Allen, Bob Hope, Red Skelton, Fred Allen, Edgar Bergen and
  Charlie McCarthy, The Life of Riley, Ozzie and Harriet, My Favorite Husband and 31 more series, 8,227 broadcasts
  from every uploader the Archive has. `research/comedies/` picks them:
  - `series.json` gives each series its uploads, years and lengths, and `find.py` reads them
    (`research/library/comedies.md` says what there is). `copies.py` puts every copy of a broadcast together by the
    date it aired, and leaves out rehearsals, auditions, fragments, guest spots on other programs, podcasts, records
    and TV soundtracks, and copies with no date where a series has dated ones.
  - About one upload in twenty is under another day's date, and collectors keep a list of them
    (sites.google.com/site/otrerrors). `series.json` has the right date of each (`wrong`; `dates` for one file), and
    what else is put right by hand: a title (`titles`; `named` for one file), a daily serial dated by its episode's
    number, one a weekday (`counted`, The Goldbergs), or whose sets number it apart, matched by each recording's length
    (`right`, Easy Aces), a script that was done again years later (`again`), a date whose recordings are all of one
    broadcast though they share no words where they're heard (`one`), the slot a series had when most of its recordings
    are a part of one (`slot`, The Bickersons), and what stays out, with why (`out`): a star's summer stand-ins and
    vacation weeks, and other programs filed under the show's name.
  - `hear.py`, on GitHub's servers (`library-survey.yml`'s `comedyheard_` parts), measures the best few copies of each
    broadcast in three places and takes the one whose voices stand clearest of the noise. Two faults that measure can't
    hear count against a copy: a bit rate under 24 kb/s, which cuts the quiet between words to nothing and warbles the
    words, and sound recorded too loud for the file, which distorts. A whole broadcast goes before one with its
    commercials or its songs cut out, as the armed forces' copies have, unless the shorter one sounds far better. A
    speech recognizer then hears its opening and a minute from its middle, to tell whether it's the show it says it is,
    whether somebody of our own day introduces it, and whether two dates hold one recording (`alike.py`). Its later runs
    hear what's still in doubt: every copy of those, and of the dates named in `hear`, and the recording goes to the
    date most of its copies are under. The words stay in the run's log.
  - A copy's faults may lie between the places where it was measured, so what the measuring for loudness finds, from end
    to end, counts against it too (`hurt` in `hear.py`): bursts of noise from damaged spots, a file whose format changes
    partway, one that breaks off. After a measuring run, `hear.py` and `pick.py` are run again, and a sound copy takes
    its place (28 Dec 2026: 194 of them). Not one under 24 kb/s that wouldn't be the best otherwise, though: a burst is
    over in a moment, and a warble never is.
  - `doubles.py` reads those logs for the doubles that misses: a network's repeat, with a new opening, or a copy whose
    start is cut off. Kept once: NBC's repeats of Fibber McGee and Molly in 1955 and 1956, and a story told again every
    year in the same words (Lum and Abner's at Christmas).
  - `pick.py` writes the recording of each (`research/library/comedypicks.json.gz`), and `research/library/build.py otr`
    puts them in the catalog, less those for a holiday, which are kept for their seasons: one whose title names the day,
    in its season, and anything broadcast from 20 to 31 December but the chapters of a running story (`serial` in
    `series.json`: Lum and Abner, The Goldbergs), which would leave a hole in it every year. `holiday` there names by
    hand those only their words tell: a turkey shoot kept for Thanksgiving, a show of 30 December that has nothing of
    the season let go.
- The classic series missing from Whodunit, Midnight, Rocket and Prairie (the owner's yes of 27 Dec 2026), The Shadow,
  Superman, Sherlock Holmes, The Cisco Kid and 67 more, were found and picked the same way, by the same scripts run with
  `--classics` (`library-survey.yml`'s `classicheard_` parts), and so were five that were on already but not whole:
  Challenge of the Yukon, Melody Ranch, The Roy Rogers Show, Buck Rogers and Murder at Midnight.
  `research/classics/series.json` has their uploads, dates and titles, its `README.md` says what's in and what was left
  out, and `build.py otr` takes their recordings from `research/library/classicpicks.json.gz`. Of two copies that sound
  nearly alike, the one kept is the one that fits its half hour. Of the 5,985 that play all year, 65 went to a sound copy
  once they were measured from end to end, and 10 damaged ones stay, for want of a better. The measuring also says how long a
  recording really is, where its page has it wrong (`lengths` in `hear.py`), and a sound copy goes before a damaged one
  that's only a little clearer.
- A damaged recording gives way to a sound copy of the same broadcast on all five stations, and where the Archive has
  none it stays on the air as it is (the owner's yes, 28 Dec 2026). The measuring for loudness gives only a recording's
  highest peak, and a very loud one's goes as far past full scale with nothing wrong with it. So
  `research/comedies/damage.py` (`library-survey.yml`'s `damage_` parts) reads every copy of each suspect
  (`research/library/damaged.json`) from one end to the other: how long and how far it's past full scale, and how often
  the decoder could make nothing of a part. The one on the air and the best of the others are heard, and what's said in
  them compared, to be sure they're one broadcast.
  - The comedies' and the classics' picking goes by what it found (`faults` in `hear.py`). The other sets' swaps are in
    `research/library/swaps.json`, each with what was wrong with the first, and `build.py otr` makes them.
  - Of the comedies' 64 suspects 28 gave way, 13 only run loud or have one slight spot, and 23 are damaged in every copy
    there is, ten of them The Alan Young Show's. Of the other sets' 39, 21 gave way, 14 only run loud, and three more got a
    sound copy with the clearer ones below. That leaves one, Secrets of Scotland Yard's "Romantic Murderer", which breaks off.
- The other 110 series came from the OTRR's sets, many of them at 32 or 64 kb/s, and collectors have posted clearer
  transfers of a good few since: the Ron Bowser–John Dunning Project, the Suspense, Whistler, Big Story and Casey
  Projects, a set of Gunsmoke at 256 kb/s. The clearest copy of each show airs (the owner's yes, 28 Dec 2026), at Christmas and
  Easter too: 3,372 of the 13,399 gave way.
  - `research/comedies/clearer.py` finds them. `older.json` has each series' other sets, those with three of its shows or
    more, and how the radio index opens its titles. A show's copies are the files of its date there, and of its title.
  - Four shows of each series were measured first, in every copy, as `hear.py` does it (`library-survey.yml`'s `clearest_`
    parts), which left out the sets that sounded clearly worse than what was on. Then every show was, in its few most
    promising copies (the `clearer_` parts). A run takes up only what the earlier ones haven't settled.
  - A copy takes the place of the one on the air if it sounds clearly better (`MORE`), and by more than that if its bit rate
    is under 48 kb/s and the other's isn't, or if it lacks some of the show, its commercials for one (`CUT`); or if it's
    whole, or fits the clock, where the other isn't or doesn't, and sounds about as good. What collectors write in a file's
    name counts too (`NOTES`): a disc that skips, an opening that's missing, a station that played it again in 1974 with
    commercials of its own. One too long for the next show to wait for never does (`LATE`).
  - A speech recognizer first hears a minute of both, a third of the way in, and one nearer the end if that leaves it open,
    to be sure they're one broadcast, and the copy's opening, for a host of our own day. Where the two differ in length by 3
    in a hundred or more, the times of the words they share tell which runs slow or fast (`timed`; the `clearpace_` parts do
    it for those an earlier run heard without). The right speed is the one at which either copy comes nearer to a show's
    length, and a copy at another has to sound far better (`astray`).
  - `clearer.py --swaps` lists them in `research/library/clearer_swaps.json.gz`, and `build.py otr` and `build.py christmas`
    put them on the air, each under its set's title and date (Easter's are changed in `research/easter/picks.json`). A
    series goes on from the episode it had reached, whichever copy of it was on (`_otr_start` in `tools/ndlib.py`).
    `never` in `older.json` names a copy that isn't to be used, and why. One that a later list hasn't any more, say because
    measuring it found it damaged, is under `back` there, and the build puts the set's own recording on the air again.

- Those sets also hold broadcasts that the 110 series lacked, and they play too (the owner's yes, 29 Dec 2026): 498 in 53 of the
  series, 223 hours of them, from 4 January 2027. The Lone Ranger got 137, Duffy's Tavern 65, Philo Vance 45, Adventures in
  Research 35. Another 381 are listed for their holidays, Christmas most of all.
  - `research/comedies/lacking.py` lists them, from the settings in `research/older/series.json`: what none of a series' shows
    on the air shares a copy, a date or a title with. By file names some 1,700 looked so.
  - Many of those were on the air all the same, under another date or title: an uploader's slip, a cataloger's own words for a
    show that never had a title. So `hear.py --older` (`library-survey.yml`'s `olderheard_` parts) heard them and every show
    of their series beside them, some 14,000 in all, and `pick.py --older` goes by the words. Two that share their rarest
    words (`alike.py`) are one recording if those come at the same moments, and two performances of one script if they
    don't.
  - `through.py` (the `olderthrough_` parts) then heard each new one from start to end, for what two short stretches can't
    tell: a show with its opening cut, or a repeat behind another sponsor's commercials. Laid beside each other, one
    recording keeps its distance from the other from the first minute to the last, or drifts at one steady rate if it ran
    slow, while the distance between two performances wanders with the cast. `twins` in `series.json` has the pairs that
    turned out to be one, `through` the shows on the air to hear whole beside the new ones. In all, 729 were on the air
    already.
  - Left out, besides: other programs filed under a series' name; auditions, a television soundtrack and recordings that break
    off; what's too faint to follow; and what survives only as a later station played it, with that station's commercials
    (eight Lone Rangers of the 1970s, from Dallas).
  - The same listening found shows that were on the air twice, one recording under two dates. 45 have come off, and 21 more
    play from a recording of their own that another set had. What's said in it tells whose a recording is (`wrong`).
  - They're in `research/library/olderpicks.json.gz`: the new ones (`series`), a show's own recording where it had another's
    (`now`) and the shows that come off (`twice`), with what an earlier list had and this one hasn't (`back`, `undone`), so
    `build.py otr` can take it back. A show on the air that turns out to be a holiday's, whatever its title says, comes off
    by `holiday` in `series.json`.

## Rocket's hour of science

- Rocket plays period science programs in an hour of their own, 7 to 8 PM Eastern every evening (the owner's call, 5 Dec):
  Adventures in Research (Westinghouse, 1943 to 1955), Excursions in Science (General Electric), Science Magazine of
  the Air, Exploring the Unknown, The Human Adventure (its science and, the owner's call of 5 Dec, its history) and Men of
  Vision, about 57 hours.
  The fiction plays around it, never in it (`blocks` on Rocket's line in `src/stations.json`; a series in it is marked
  `b` in Rocket's catalog, from `more.json`'s `block`).
- The engine (`blockTargets` in `src/engine.js`) takes the block's episodes in its crate's order, each series' next,
  the series drawn as a crate's are, and puts each in at the first moment after the one before that the station's
  clock allows (a quarter hour's show on a quarter hour, a half hour's on a half hour, or late, right behind one that ran
  up to two minutes past its own mark), the first on the hour with the legal ID, as many as end within the hour; the
  fill takes the rest. Nothing else may start in the hour or run into it (`startFor`). The block's series are in the
  station's crate with the rest, and where a week left each of them (`crateLeftOff`) counts the block's plays, so the
  hour goes through them in order from week to week.


## Program blocks: the evenings, from 4 Jan 2027

From the week of 4 January 2027 (`schedule.blocks` in `src/stations.json`, the owner's calls of 6 Dec 2026 in the plan
"Program blocks for the spoken-word stations"), in every week without Christmas or New Year's programs, the
old-time radio stations' evenings play their series as they first aired, and Story Hour's evenings go to kinds of story
(below). `tools/blocks.py` works each week out, `tools/ndlib.py head_catalog` puts it in the week's snapshot (`n`, a
station's nights), and the engine plays each item at its time (`nightTargets` in `src/engine.js`); the rotation plays
the rest of the week as before, without what the blocks play that week. `python3 tools/blocks.py --week 2027-01-04`
prints a week's nights; `tools/test_blocks.py` checks a year of them, and with `tools/test_nights.js` that the engine
places every one and every station's week ends when it should.

- **Prime time** (Eastern; a window's `over` is how late a crowded night may run, a Sunday's no later than midnight,
  when its week ends: audit O16, 21 Dec 2026):

  | Station | Evening | Earlier |
  |---|---|---|
  | Whodunit | 6 to 11 PM | 5 to 6 PM, the daily serials: Perry Mason, I Love a Mystery, Dick Tracy, The Shadow of Fu Manchu |
  | Midnight | 9 PM to 1 AM | 5 to 6 PM: Chandu the Magician on weekdays, The Shadow on Sundays |
  | Rocket | 8 to 10 PM (after its hour of science) | 5 to 7 PM, for children: Superman, Space Patrol, Tom Corbett, Buck Rogers, Flash Gordon, Planet Man, Magic Island, The Blue Beetle |
  | Prairie | 8 to 11 PM | 5 to 8 PM, for children: The Lone Ranger, Challenge of the Yukon, The Cisco Kid, Wild Bill Hickok, Hopalong Cassidy, The Roy Rogers Show, Melody Ranch, Red Ryder, Tom Mix, Tennessee Jed, Bobby Benson, Straight Arrow, Sky King, The Silver Eagle, Lightning Jim |
  | Laugh Line | 7 to 10 PM | 5 to 7 PM, the daily fifteen-minute shows: Lum and Abner, Fibber McGee and Molly's daily run of 1953 to 1956, Vic and Sade, Easy Aces, The Goldbergs, The Couple Next Door, Bob and Ray, Beulah, Ethel and Albert |

- A night plays each series' next week of its first run: the episodes of one week, each on the weekday it first aired
  (from its air date), a week of the run a week, in air-date order. A series that moved nights moves with them; one at
  the end of its run rests as many weeks as it ran, its slots going back to the rotation, then starts again. A night's
  order is by length of run, longest first, after the known original slots (`fixed`): the Jack Benny Program at 7 PM
  on Sundays, The Lone Ranger at 7:30 on Mondays, Wednesdays and Fridays, Johnny Dollar's 1955 to 1956 serial at 8 on
  weeknights, and Laugh Line's at their network times of the 1946 to 1947 season: on Tuesdays, say, Amos 'n' Andy at
  9, Fibber McGee and Molly at 9:30, Bob Hope at 10 and Red Skelton at 10:30 (Jimmy Durante's is 10 on Fridays, his
  hour until 1946, since most of his recordings are too long to start at half past). Of the comedies added on 27 Dec,
  those whose night came only later in their run start it there (`begin`), with their earlier years after their last:
  Fibber McGee and Molly on 5 September 1939, with a season of Tuesdays at 9:30, not with two and a half years of
  Mondays. So does the Jack Benny Program, on 14 October 1934, the first of its Sundays at 7 (28 Dec), for a Sunday
  evening that's whole from the first week. The classics added to the other stations the same month have the hours of
  Radio Mirror's listings of 1940 to 1951: The Shadow at 5:30 on Sundays, Superman at 5:15 on weekdays (three a week
  until 1942), Sherlock Holmes at 8:30 on Mondays and Gang Busters at 9 on Saturdays; and some start partway, on the
  night or with the chapter they're known for: Sherlock Holmes in May 1944, on Mondays, and I Love a Mystery with "The
  Thing That Cries in the Night". A known slot that the show before it runs into, or that the clock's rules can't start
  it on, is given up for that night, and the show goes in with the rest: a recording a few seconds over 29:50 can't
  start at half past, as nearly all of Red Skelton's first season of Tuesdays are, so his run starts with the second, on
  15 September 1942.
- Whodunit's early hour may run on to 6:30, and the evening then starts when it ends. That takes a day with four serials,
  one of them too long for its quarter hour, or with one of I Love a Mystery's half hours: two in all of 2027.
- Whodunit alone has about 80 series, more than its evenings hold at once. So the big names and the newest series start
  with the blocks, and the others with short runs join on Mondays spread through the year (`later`, a date a series),
  each when the ones before it have made room; until then the rotation plays them. Only a serial waits altogether: The
  Shadow of Fu Manchu, until the serials' hour has room for its three chapters a week.
- A serial, or a series of fewer than 26 episodes (`short`), plays only in its slots (`slotOnly`), so no chapter turns
  up out of place, and so do Laugh Line's daily shows, whose quarter hours would leave gaps through the day. Rocket's
  Exploring Tomorrow, with 25 shows, plays in the rotation too (`stays`): the station has less than a week's shows, and
  without that series 30 of them would air twice within a week, where four do. Planet
  Man, a serial without dates, is a strip (`strips`), its chapters in order on weeknights, and so are Easy Aces, whose
  copies have numbers and no dates, Magic Island and Tennessee Jed, on weekdays, and The Blue Beetle, on Wednesdays
  and Fridays. An episode without a date, of a series that plays only in its slots, comes after the rest of its run, on
  the weekday the series aired most. A series without dates, most of them syndicated on disc, has a night of its own (`weekly`, the owner's call
  of 6 Dec), an episode a week in the library's order: Whodunit's Secrets of Scotland Yard, The Black Museum, The
  Adventures of Frank Race, Box 13, Bold Venture, Mystery Is My Hobby and That Hammer Guy; Midnight's Obsession, The
  Devil and Mr. O, The Weird Circle, The Sealed Book, Chet Chetter's Tales from the Morgue and Dark Venture; Prairie's
  Frontier Town, Lightning Jim, Frontier Fighters, Dr. Sixgun and Melody Ranch, whose undated half follows its dated
  one; Laugh Line's The Damon Runyon Theatre, Bright Star and Meet Corliss Archer.
- **Marathons.** Saturday and Sunday from 1 PM, each station plays one series for one to three hours by the length of
  its run (200 episodes or more, three; 100, two; 26, one), from where its last marathon ended, the series in turn,
  longest run first. A series' first marathon starts halfway through its run, so its marathons and its evenings don't
  play the same episodes for years, and a marathon passes over what that week's evenings play.
- **Placing them.** The engine's clock rules hold (a program of up to 14:50 on a quarter hour, up to 29:50 on the hour
  or half hour, up to 59:50 on the hour): the fixed items on their marks, then the rest in order, each in the first
  slot it fits from the night's start, so a crowded night sheds its least-run series, which the rotation plays anyway,
  never a serial or a short series. In a block week, a rotation program that would run into a night's exact time gives
  way to one of the others waiting that ends before it (`nightsOn` in `buildStation`), so the time before a night
  doesn't go to filler.


## Story Hour

- Story Hour reads every story of the LibriVox collections the survey found in each of its categories (the owner's picks,
  5 Dec 2026): general, science fiction, ghost and horror, children's, mystery and the rest, some 2,000 hours where
  it had 55 stories. Christmas's are in the Christmas programming. A file is a story of 5 to 55 minutes; a story read
  in parts (one file a part, "Part 1", "Part 2" in their titles) plays as one program, its parts back to back, and
  none of it if a part is missing or held. One that runs over the hour starts on the hour, its legal ID the break
  before it, and stops for the next between the two parts nearest the top of the hour. No word list screens it (the owner's
  call, 5 Dec); a writer of caricature dialect is held until the owner has heard one of his stories (Irvin S. Cobb's and
  Octavus Roy Cohen's he has).
- Where LibriVox has more than one reading of a story, Story Hour keeps one, the cleanest (the owner's call, 5 Dec): the
  measuring keeps each file's voice (the 95th percentile of its 100-millisecond levels) and floor (the 10th, the quiet
  between phrases), and the reading whose voice stands highest above its floor wins, 6 dB down for one that clips (a
  true peak of 0 dBFS). `python3 research/library/build.py storytime` builds the library from the survey and the
  measurements.
- Each week's snapshot takes a crate of it (`story_crate` in `tools/ndlib.py`; `storyCrate` in `src/stations.json`):
  180 hours of stories in an order fixed by the library alone (a hash of each story's first file, as 6925's shows), so
  a story added or taken out leaves the others in order. A week plays its crate in that order, a story each time, the
  one of the next six that can start soonest, and airs about 140 hours of it; drafting the next week, the engine plays
  the week before as the page does (`crateLeftOff`, `tools/left_off.js`), and the next crate is the stories that week
  didn't play, in order, then the next after its last. So no story is skipped and none plays twice before every story
  has played once: about fourteen weeks a pass. Christmas's stories and the poems play beside the crate.
- **Its evenings, from 4 Jan 2027** (`schedule.blocks.story`, the owner's calls of 6 Dec; `story_nights` in
  `tools/blocks.py`): children's stories 6 to 7 PM Eastern; science fiction 8 to 10 (Sundays 8 to 9); ghost and horror
  stories 10 PM to 2 AM; mysteries and detective stories Saturday and Sunday 2 to 5 PM; and Sundays at 9 PM an hour of
  one writer, a different one each week, from the writers with 15 stories or more, most hours first (41 of them, Arthur
  Conan Doyle first). A story's genre is its collection's (`g` in `catalog/storytime.json`, from
  `research/library/build.py`). Each genre's stories stand in a queue, round and round: a window takes, of the next
  twelve, the one that leaves the least air on Story Hour's clock (a story under an hour ends by the top of the hour, a
  part over it starts on the hour), less a minute for each pick a story has waited through, so none waits for ever; a
  played story goes to the back, so none comes back before all but eleven of its genre's others have played, and every
  one plays within the year. Each part goes into the snapshot with its time, and the engine plays it there. A story
  played in its genre's hours goes to the back of its writer's queue too, and the other way round; the rest of the day
  plays none of the genre stories, and none by a writer whose hour is within two weeks. The queues pick up from what
  the snapshots before aired (`story_past` in `tools/ndlib.py`), so a change to the catalog doesn't rewrite what
  played. The windows run 80 to 85% genre stories; poems fill most of the rest.
- The poems fill the minutes between stories, some 29 hours of Story Hour's week, and ride every week whole (the owner's
  call of 6 Dec, more poems): 639 from 29 of LibriVox's Short Poetry Collections (`research/library/survey.py poems`),
  the two Story Hour had first, then the most downloaded, until the pool holds 600 poems, so each plays about twice a
  week (it had 45, each about 21 times). A poem is a file of 20 seconds to 5 minutes, none for a holiday (the Christmas
  programming has its own) and none by a writer of dialect pieces the owner hasn't heard; one reading of each, the cleanest
  by the measuring, as the stories are chosen; the titles and poets the Archive's tags got wrong put right
  (`POEM_TITLES`, `POETS` in `research/library/build.py`). Its hymns, prayers and spirituals, and its Christmas poems,
  are the Christmas programming's (the owner's calls of 6 Dec, `POEMS_CHRISTMAS`): on Christmas Eve from noon and Christmas
  Day they fill Story Hour's minutes with the programming's other poems. Spenser's "Easter" is Easter's
  (`POEMS_LATER`), as the Gramophone's Easter Fantasia is.
- The children's hour, 6 to 7 PM Eastern on the nights of children's stories, plays only children's poems between its
  stories (the owner's call of 7 Dec): 163, his picks of 8 Dec from the survey's collections (`CHILDREN_POEMS` in
  `research/library/build.py`, the catalog's `pk`), poems from their poets' books for children and some whose style or
  subject fits them. The 119 the pool's collections didn't have came from the rest, every reading of each, the
  cleanest kept by the measuring. They play in the rest of Story Hour's hours too, as the other poems do.

## Stations with clocks of their own

- **Story Hour and Nocturne** start a piece on any five-minute mark from which it ends before the hour; Story Hour's
  story in parts that runs over the hour, on the hour.
- **KTPA's concerts** start on :00 or :30 and, like anything longer than an hour, run through the top of the hour,
  with the legal ID in the break between tracks or movements nearest it.
- **The soft legal ID**: from the week of 7 December, on KTPA and Nocturne (`softId` on their lines), a program that
  runs through the top of the hour no longer stops for the legal ID. The ID is read over it at :00 instead, the
  station's two plain legal IDs in turn (call letters and city, name and frequency), the voice alone, and the program
  plays straight through.
  - The recording playing at :00 carries the moment (`sid`: seconds into its slot, and its place in the week's run of
    legal IDs), and the page reads the ID over it there (`docs/playback.md`).
  - Such programs end sooner by the stops they no longer make, so KTPA's and Nocturne's weeks from then on schedule
    differently, the same for every listener; every other station's week is the same with it as without it.
  - Spoken word keeps its break: Story Hour's long readings, A Christmas Carol on Christmas Eve. A voice over a voice
    would be heard as neither.
  - On New Year's Eve the track with midnight in it, the band's countdown, has no voice over it: that hour's ID goes in
    the break after the track, as before.
- **6925**, on shortwave, keeps no clock, as a pirate wouldn't:
  - A show starts on any five-minute mark and runs through the hour as long as it lasts.
  - There is no legal ID: it identifies itself in its breaks, the one on the hour from its top-of-hour lines.
  - Numbers stations and other signals heard on the band fill the gaps between shows.
  - Its library outlasts a week many times over, so each week's snapshot takes the next 180 hours of shows in a fixed
    order. Each show's place comes from a hash of its own Archive item and file, so a show added to the library or
    taken out of it moves the others by its length and leaves their order alone.

## 87.9, 558, 94.5 and 1562: the pirates on FM and AM

The owner's calls of 27 Dec 2026: two stations, 87.9 and 558, named by their frequencies as 6925 is, on the air from Monday
4 January 2027; and of 1 Jan 2027, two more, 94.5 and 1562, from Monday 11 January.
87.9 FM is Pirate Cat Radio of San Francisco in its last year, with the pirates of other American cities: a few at first,
and more than forty others since 11 January. 558 AM is the
pirate ships and sea forts of the North Sea, 1964 to 1990, and took over the 1960s ships that 6925 had. 94.5 FM is the land
pirates of Britain and Ireland, from 1971 to today, at the frequency that Kool FM had in east London. 1562 AM is the pirates
who broadcast in Dutch, from 1961 to today: Radio Veronica, Radio Mi Amigo, Radio Monique and others at sea, then dozens on
land. It was Veronica's frequency in the 1960s and Mi Amigo's in the 1970s, and its announcer speaks Dutch. Nothing is left out
of any of them for what is said on it. Radio Caroline, Radio Northsea and Radio Atlantis had a service in each language, and
558 has both, so that each station is whole (the owner, 1 Jan 2027: "I'd like to have the entirety of bilingual programs on one
station or the other"): a tape in Dutch says so in its title (`nl` in `research/pirates/ships.py`).

- **Each keeps its own place's clock.** 558 and 94.5 are on London's, 1562 on Amsterdam's and 87.9 on San Francisco's, and each
  moves its clocks when its place does: in 2027, 87.9 on 14 March and 7 November, and the others on 28 March and 31 October.
  The schedule week still turns at midnight Eastern, so 558's and 94.5's start at 5 AM on Monday in London and 1562's at 6 AM in
  Amsterdam (an hour earlier in the two weeks of March when only America has moved) and 87.9's at 9 PM on Sunday in San Francisco. The page shows every time in the listener's own zone.
- **558: a tape is on at the hour it was made.** Most tapes' names give their hours, so the time a DJ gives is the time it
  is in London, except on the ships off Holland, which kept its time: an hour ahead in winter from 1971. Their tapes are set
  back that hour, and so are Caroline's from after she crossed to England where a name goes by Holland's clock (`hollands`
  in `ships.py`). A tape already under way when the one before it ends is joined in progress, as a listener turning the dial
  would. A tape without hours fills in where none with them is left, near the hours its DJs kept.
- **558: the days the ships are remembered for.** A tape of a station's first or last day, of the night a ship went down or
  of Christmas waits for its own date (`KEPT`, `DAYS` and `FEASTS` in `plan558.py`), and on that day it comes before any
  other. So 24 May is Laser 558's, with what survives of its first day, in 1984, and its birthday a year later for the rest;
  and John Peel's last night on Radio London starts at midnight on 14 August. The small hours count as the night before's,
  as the schedule's day goes from 5 AM to 5 AM in London. The same day's other tapes aren't on in the nine weeks before it.
- **558: one show, one tape.** The collectors copied each other's tapes, and a show can be on the Archive five times, under
  names that don't agree on its day. `copies.py` finds the copies by their sound, from the Archive's pictures of it: 394 of
  2,729 tapes were copies of others (28 Dec 2026), and 219 of the rest share a stretch with another. `ships.py` keeps the
  longest copy, or the one whose name says the most, with the day and the hours that most of them give, and two tapes that
  share a stretch aren't on within nine weeks of each other. When tapes are added, `copies.py` has to run again.
- **87.9: Pirate Cat's shows are on when they were**, by the day of the week and the hour. Its recordings run from 7 March
  2010 to 16 February 2011, and 2010's days of the week are 2027's, so from 8 March each show is on on its own date;
  January and February replay 2011's, and 18 February to 6 March, which nobody recorded, November's. The other cities' shows,
  and Pirate Cat's from other seasons, have the hours it left. A computer made its recordings at its shows' hours whether
  or not anybody was on the air: about 110 of them have next to nothing on them and aren't used, and the dead air on 220
  more is left out (`quiet.json`, which `quiet.py` reads from the Archive's own pictures of each recording's sound).
- **87.9: the rest of America's pirates** (the owner's ask of 2 Jan 2027, on from 11 January). WSQT of Washington, D.C., and
  WKOV and WSEX of Yonkers, New York, were left from 6925's survey, too few hours for a station. So the Archive was searched
  for the others that the site didn't have, and `research/pirates/america.json` lists what was found, tape by tape, by hand:
  492 programs of 42 stations, about 535 hours, from Yonkers in 1969 to Minneapolis in 2026. That's half of what a station of
  their own would take, and three of them were on 87.9 themselves: WSEX and WXMN of Yonkers in 1971, and Radio Valencia in
  San Francisco after Pirate Cat.
  - They share the hours that Pirate Cat leaves with its first guests, each at the hour it was made at by its own place's
    clock: WSQT's news from 5 PM, say. Each has a turn within the first year. Radio Valencia's two shows are on every week at
    the hours they had, *Baghdad by the Bay* on Thursdays from 8 PM and *Radio Coyote* on Fridays from 2 PM (`WEEKLY` in
    `plan879.py`).
  - Some days are laid out by hand (`opening.json`). An evening each of the first week is Yonkers' (Tuesday 12 January, its
    oldest tapes first), Detroit's and Milwaukee's. A tape of a day to remember is on on that day, or the nearest that's
    free: Radio Newyork International's first nights at sea in July, Radio Free America's only day in September. Brooklyn's
    WHOT has the Fourth of July and Halloween, with the marathons it ran on them, and Worcester's SBN New Year's Eve, its
    midnight at midnight.
  - A tape of several programs is cut where they change. Yonkers' oldest are cut out of The Pirate's Cove, a show on which
    one of its pirates played them years later. WTPS called itself WVKR of Evanston, Illinois, for a while, not to be found:
    those tapes are introduced as WTPS's.
  - Left out: shortwave pirates, which are 6925's; stations that were on the web alone; licensed stations' pieces about
    pirates; and more shows of Santa Cruz's and Olympia's, about 130 hours, since the station has both already.
- **94.5: each night has its own sound.** Few land pirates' tapes say what hour they were made at, so the station has a week of
  its own (`WEEK` in `plan945.py`), four hours at a time by London's clock. From 1 to 5 AM there, which is 8 PM to midnight
  Eastern, it's jungle on Mondays and Fridays, grime on Tuesdays, garage on Wednesdays, free radio's rock on Thursdays, rave on
  Saturdays and soul on Sundays. So that no night runs out of its own, each kind keeps as many tapes for its nights as they
  take, and no other hour has those (`NIGHTS`). By day it's mostly the drum and bass and the grime of the 2000s, with the
  Irish on Wednesdays and the free radio stations on Sunday mornings, when they were on. A tape with its hour is on at it on
  its own date, and Ireland's last ones, of 30 and 31 December 1988, all come back on those days. One made between 15 December
  and 6 January most likely wishes a merry Christmas or a happy New Year somewhere, so it's on from 10 December to 15 January
  alone (`FESTIVE`). Radio Free London's, which play more than they talk, wait only where they were heard to.
- **94.5: the list was made by hand** (`research/pirates/land.json`), from a search of the Archive, as the collectors name a tape
  in as many ways as there are collectors. It leaves out the stations while they held a license or were on the web alone (Kiss
  from 1990, Rinse from June 2010, Kool from 2012), clubs, and second copies, found by their sound as 558's are. One collector
  says what each tape is at its start and its end, and those seconds aren't on (`LABEL` in `land.py`).
- **1562: a tape is on at the hour it was made**, as on 558, by Amsterdam's clock. Nearly all the ships' tapes say their hours,
  and some days are on tape almost whole: those are heard whole, from a day of one station to an evening of another (`GIVEN`
  and `timed` in `research/dutch/plan.py`). A show that's on several tapes is on from its first (`APART`), and two of
  Veronica's marathons have days of their own: its day of the Rolling Stones on 22 January and 12 October, and its Top 1000
  from 27 to 31 July. The tapes of the pirates on land seldom say when they were made, and fill what the ships leave: the dance
  stations of Amsterdam and the Gooi the nights, and the folk music pirates of the east the evenings. A tape of a station's
  first or last day, or of a raid, waits for its own date (`DAYS`), as Christmas's do: Veronica's last day, 31 August 1974, is
  on whole on that date. Roulette's last weekend as a pirate is on the weekend nearest its own. One made between 15 December
  and 6 January is on from 10 December to 15 January alone (`FESTIVE`), as 94.5's are.
- **1562: one tape of half a day is several programs**, each in a slot of its own (`programs` in `fixes.json`). By the tape's
  clock the next begins on the hour, but that's up to two minutes off, as tapes were changed. So each is cut from the one
  before at the hour's own time signal, or else at a pause near it (`met` in `tapes.py`), from what a speech recognizer and its
  pauses gave of every tape (`hear.py`, `heard.json`). Where the words there show the place, a goodbye or the hour's news,
  `programs` has the second itself.
- **1562: the list is made from the collectors' names** for their recordings (`tapes.py`), with what was put right by hand
  (`fixes.json`). Second copies are out, found by their sound (`copies.py`), and so are the stations while they held a license
  (Veronica from 1975 on), a tribute of 2001 and the reunions. So is what a tape has with nobody on it: a ship's empty carrier
  or a receiver's hiss (`quiet.py`, and `dead` in `fixes.json`), or its own four hours over again (`to`).
- **Easter** (the owner's ask of 27 Dec 2026; Easter Sunday is 28 March in 2027). 558 replays Radio Caroline's Top 500 of Easter
  1984 from Good Friday to Easter Monday, each part at its own hour, with Friday's and Monday's on again that night, as
  Caroline ran Friday's. On Easter Sunday every tape but a short one was made on an Easter Sunday, from 1964 to 1984.
  Those hours are laid out by hand (`opening.json`), and the countdown's second hearing is the one exception to the nine
  weeks. 87.9 has Pirate Cat's own Easter weekend, 2 to 5 April 2010, a week early, and the weekend before it a week late
  (`EASTER` in `plan879.py`), with two of Boulder's Easter shows. A show named for Easter waits for Easter Sunday. 94.5 has other
  Easters' tapes from Good Friday to Easter Monday, 1973 to 2011, each on its own day, laid out by hand too, and 1562 those it
  has of 1974 to 1998 (`PUT` and `GIVEN` in its `plan.py`).
- **Their weeks are laid out ahead**, by `research/pirates/plan558.py`, `plan879.py` and `plan945.py`, and
  `research/pirates/build.py` makes the three catalogs from them; 1562's by `research/dutch/plan.py` and `build.py`. What airs in
  a week doesn't come back for nine, for seven on 94.5, or for five on 1562, whose ships left fewer tapes for each hour. A week
  that isn't laid out would be silence, as on 840: [the runbook](runbook.md#when-a-talk-station-has-no-lineup) says how to lay out more.
- **How a slot plays** (`free` on the stations' lines; `freeSlot` in `src/engine/06-talk.js`). All four are stations of type
  `talk` whose shows have no program clock. Each slot opens with a 12-second station break, in which the announcer says whose
  recording it is and when it aired; 87.9's own shows, Pirate Cat's, have the station's name instead. Then the recordings play
  straight through, over the top of the hour too, with no legal ID. A recording longer than its slot stops at its last
  pause in the slot's last two minutes (`TALK_FREE`). What's left over goes to the station's name, its short pieces (the
  ships' jingles and commercials, Boulder's drops, the land pirates' own: `research/pirates/pieces.json`, and
  `research/dutch/pieces.json`) and the interval signal.

## 840: the night station and the daytimer

The owner's calls of 9 Dec 2026. Both stations come on the dial on Monday 11 January 2027, the public beta's first day: WEMP by
night and KOTW by day (the owner's calls of 19 and 25 Dec 2026). Until then 840 is static. Each is on the air only in the weeks
drafted for it: a talk station's catalog holds its weeks (`weeks`, under each week's Monday), and a week with no draft
carries none of the station, not even a daytimer's sign-on and sign-off (`talk_week` in `tools/ndlib.py`).

- **Two stations on one frequency.** By night, 840 is WEMP, a New York clear channel in news and talk. By day it is
  KOTW, a full-service daytimer licensed to Ottumwa, Iowa: a Class D station on the clear channel, as real daytimers
  sat on WHAS's 840 and WABC's 770, off the air at night so the clear channel's skywave could come through. Both lean
  on programs of the 1990s and 2000s, with the 1970s to the 2020s to fill gaps.
- **The sun decides who has it.** KOTW signs on at the first whole minute at or after Ottumwa's sunrise and off at the
  last whole minute at or before its sunset, each day's own ("each day of programming should be timed to Ottumwa's
  actual sunrise and sunset that day"). From its sign-off to its next sign-on, 840 is WEMP's. The moments are the same
  for every listener (`sunAt`, `daytimerDay` and `daytimerOn` in `src/engine/06-sun.js`, NOAA's solar calculator's
  equations at Ottumwa's coordinates). `tools/test_sun.js` holds them to the owner's figures and to published tables for
  Ottumwa, and Central time to the time-zone database.
- **Grids.** WEMP's slots are in Eastern time, KOTW's in Central. The page shows both in the listener's own zone.
- **Program clocks** (built: `src/engine/06-talk.js`, a station of type `talk`). Each of WEMP's shows keeps its own
  clock at full length, since shows take different breaks and change them over the years. A clock is the breaks a
  show takes each hour:
  - **top:** the top of the hour's break, with the legal ID at :00 exactly. Every show gets one, named in its clock or
    not. Coast to Coast AM's runs :00 to :06.
  - **hard:** a fixed break, like Coast to Coast AM's at :29:50 and :57:50. The show stops at the pause in its talk
    nearest the mark, within a minute, and comes back at the mark plus the break's length, so the clock keeps time.
  - **float:** a floating break, like the network's from :08 and :38. The show stops at the first pause after the
    mark, within three minutes, and the break runs its length from there.

  A show stops and picks up where it left off, at the pauses its levels measure, as Mission Control's tapes do for
  the hour. A break is the week's fill (spots, PSAs and short features) with the station's liner as the show comes
  back. A station's catalog gives its shows and clocks, the grid's slots with each night's episode, and the fill.
  `tools/test_talk.js` holds a test week to the rules.

  **The spots** (the owner's call of 10 Dec 2026, built for audit A16). WEMP's breaks draw on two pools: its own, the
  commercials and public service announcements of the 1950s to 2003 picked in `research/spots/` from the library
  survey, and the old-time radio stations' first 62 commercials (`fill` in `src/stations.json`). A spot's title opens with whose
  it is, then a colon, and no stretch of spots plays two of the same sponsor's. One that opens with a slate (a voice
  naming the spot for the station's engineer, never meant for the air) starts past it. A week drafted keeps the spots it
  was drafted with, in its snapshot, and one with no draft carries none.
  KOTW's are its own alone: 71 of the commercials WKLC in West Virginia ran in 1999 (`picks_kotw.json`), and the
  announcements of WEMP's from 1977 on, nearer its years. A run of spots for one time of the year carries its days (`w`)
  and airs only on them: KOTW's Christmas commercials, from 20 November to 24 December.

  **The news** (built: `newsBlock` in `src/engine/06-talk.js`; the owner's calls of 10 Dec 2026, in the doc "840: WEMP and
  KOTW, imaging and a sample news day"). A station whose line in `src/stations.json` names its newscast (`news`: WEMP's
  `wempnews`) takes the day's news in its breaks. At the top of the hour, after the legal ID: NND News Radio 2:00, WEMP
  News 2:00, commercials, the weather 1:00, then the liner. At the half hour, in the break that holds it from :29:50
  (or from where a break starting later does, up to :31:00): the same with 1:00 of each. Those are the most each piece
  takes: its copy is written to run just under it, and it takes the time its recording needs, the commercials taking
  up the rest, so the weather still ends on its mark. Each day's newscasts are written as of midnight Eastern and air
  that day, from `catalog/news.json` (a week's days go into its snapshot: `tools/ndlib.py news_week`); the page plays
  each between its anchor's open and close, WEMP News' giving the time (:02, :04 and :06; :31, :32 and :34), and the
  build carries the files from the `news-audio` branch (how a day is written, recorded and put on the air:
  `docs/news.md`). So a break gets the news
  only where it holds the whole block at those times; a break that can't, and a day without news, keeps its fill, and
  the shows never move for it. In the draft of the week of 21 Dec 2026, most hours get both. The exceptions: the half
  hour's news fits no break in Heather Wade's, Midnight in the Desert's or RM World Travel's hours, and only 6 of
  Imus's 15; and the top of the hour's fits only about half of Heather Wade's hours, where her own breaks are short.

  **The daytimer's news** (built: `dayNews` in the same file; the owner's calls of 10 and 11 Dec 2026 for KOTW). A station
  whose line gives its newscast's times too (`newsAt`, Central, Monday to Friday) keeps a small-town station's order. At
  every top of the hour, after the legal ID: NND News Radio 2:00, about a minute of commercials, its own news 3:00 where
  the hour is one of its times (KOTW's 4 and 5 PM), its weather 1:00, and then whatever fill the program's break has room
  for. At its other times (6:45, 7:45, 8:45 AM and 12:15 PM) its own newscast airs in the break that holds it there, or
  in the first that starts within eight minutes after: a show is stopped only where it takes a break itself (the owner's marks
  on KOTW's first clips, 23 Dec 2026). A show marked `nn`, a ball game, carries none of it, as a real station's games
  preempt the network: the legal ID on the hour, and the news again once the game is over. A newscast that sign-on or
  sign-off would cut doesn't play. KOTW's line has named its newscast (`news`: `kotwnews`) since its start date went in;
  commercials take the news' place on a day that has none written.

  **A show on its own points** (the owner's calls of 11 and 12 Dec 2026: real clocks can't be had for shows long off the
  air, so measure the recordings and make our own). Where a slot's pieces carry `due`, the seconds after the slot's
  start at which each is due, the show takes its breaks where its own were, not on a clock: the drafter cuts its
  recordings at its own breaks and sets each piece due where the show came back. Each piece plays whole, the break
  before it running until it's due, the legal ID at each top of the hour in it; a piece that would run into a top of
  the hour stops at its pause nearest before it for the ID and the liner, and goes on. Rush Limbaugh's are the first
  (`tools/wemp_points.py`): his podcast hours have the breaks cut out but his going-to-commercial sting still in, under
  his voice, and `research/wemp/stings.py` finds it (five a file, four breaks and the hour's close). His first segment
  comes back at :06, the one before the hard break ends at :29:30 for the affiliates' news at :30, and the hour's last
  ends at :59, a minute before the top of the hour; the breaks on each side of :30 are alike. Imus in the Morning's
  (the owner's notes of 13 Dec 2026) are KCAA's air, two of his four hours with the station's news, traffic, weather and
  spots in among the show. The owner heard the recurring stretches of two mornings and called each one KCAA's or Imus's
  (`research/wemp/imus_heard.json`); `kcaa_labels()` learns from his calls which of the clocks survey's recurring
  stretches are which, KCAA's spreading to the recurring spots in its breaks on the other mornings, and `kcaa_cuts()`
  cuts each morning: KCAA's top of each hour, from the end of Imus's outro bumper about :56 to a second before his intro
  at about :06, and its breaks within the hour, from the end of his outro bumper to the end of KCAA's last spot (with
  its traffic or two-minute news between two spots), each edge taking the dead air beside it. What's left plays due
  where it was in its hour, so WEMP's breaks fall where KCAA's did; KCAA carried two of his four hours, so they play
  again from the top from 8 AM. A morning whose intro can't be found stays on the clock, unless the owner heard where Imus
  begins on it: then that hour's top ends there, to the second. 1 January 2010's recording isn't Imus at all (KCAA's
  own programming that day; the owner heard it), so 1 January takes 4 January 2013's, where 2010's intro turns up only once,
  at 1:34:12, never at :06: KCAA's imaging was new that year. The owner heard Imus begin at 6:26 and 1:06:12, his first
  seconds cut off as KCAA's breaks ran over (14 Dec 2026), so its hours end there, and KCAA's breaks are found as on the
  other mornings. He then heard the morning through (15 Dec): the eight breaks found are all KCAA's, and five stretches
  beside them too, its sweepers and the spots it ran past them (`research/wemp/imus_heard.json`, `through`). On a morning
  he heard through, what he called to cut is cut: 55 minutes of the 2 hours 5.
- **Coast to Coast AM only as Art Bell's show.** Each night is tied to one date, its Art Bell show's: 2026's calendar is
  1998's and 2027's is 1999's, so where the library allows, a night plays the show of the same date and weekday 28 years
  before. The day's news (written from that date's sources, for the owner's approval) and its weather (NOAA's records of
  that night and the next day) come from the same date: at the top of each hour and at the half hour (The news, above).
- **Weeknights, 1 to 5 AM Eastern, are Art Bell's** (the owner's calls of 10 Dec 2026: 1 to 6 AM, the hours his show aired in
  the 1990s; then 1 to 5, since the nights on the Archive don't fill five hours and a talk station's broadcast day
  begins at 5 AM): Monday to Friday nights, each block the morning after its night's date. `tools/wemp_draft.py` drafts them from
  the fourth survey's every night of Bell (`research/library/artbell.json.gz`): the show of the same date in the year
  sharing the calendar; else the same date in the nearest year; else the nearest date, up to three days off, that
  isn't another drafted night's own. A night counts if it is one recording of two hours or more, and none airs twice;
  one the Archive has under another night's date is left out (`ANOTHER_NIGHT`).
  Under Coast to Coast AM's clock the block holds 2 h 55 min of the show, so a typical night (2.7 h) runs about 13
  minutes short: it plays again from the top for what's left, as the clock's own repeated hour did, a stretch of its file
  (`"file|seconds|title|from|to"`, which `applyLevels` keeps within the recording's sound), and stops at its last
  break in the block. A night whose own breaks the clocks survey measures plays on them instead (the owner's check of 18
  Dec 2026: every break on 25 Dec 2002 and one of each other measured night, all right): his recordings have their
  breaks cut out, and where his bumper music lasts, a break comes every 21 minutes of recording, the bottom of the
  hour's and the top's in turn (`research/wemp/c2c_find.py`, from `research/library/clocks_c2c.json.gz`: a night is
  measured when two in three of its breaks are music's and each is 17 to 25 minutes from the next). Cut there, each
  hour's first part plays from :06 and its second from :34, where the clock's bottom break ends; the breaks between
  fill what the parts leave, and the clock's two floats go (`own_pieces()`). Of the beta's nights, 25 and 29 Dec play
  so, and Saturday 26 Dec's 1996 night; in the week on the air, 17 Dec had played on the clock, and Saturday 19 Dec's
  20 Dec 1995 went on his own breaks at the owner's word of 18 Dec 2026 (night), in `catalog/wemp.json` and the week's
  snapshot. `tools/test_wemp_draft.py` tests the draft;
  `research/wemp/weeknights.md` is the beta's three weeks.
- **WEMP's weekdays** (the owner's calls of 10 Dec 2026, night), Eastern: This Morning with Gordon Deal 5 to 6 AM, Imus in
  the Morning 6 to 10, Rush Limbaugh 3 to 6 PM (heard from KOTW's sign-off), Tom Leykis 6 to 10 PM, Phil Hendrie 10 PM to
  1 AM. `tools/wemp_weekdays.py` drafts them from the sixth survey pass's every day of each show
  (`research/library/<show>.json.gz`): the same date in a year sharing the calendar (1998's
  first, then 2009's and 2015's for 2026); else the same weekday within three days of the date, an original before a
  repeat, the year nearest 1998 first; else the same weekday at the nearest time of year the show has (Gordon Deal's
  playable mornings are June and July 2022's, 29 of them, so from the week of 15 February 2027 they start over: the same
  weekday's that aired longest ago, at least four weeks before; the owner's call of 25 Dec 2026, `wemp_points.OVER`). A day
  counts with at least the show's least of it and no more than its slot's hours and a quarter, no guest host named, and
  once. A day's recordings air whole but for the stretches
  `research/wemp/cuts.json` takes out (the owner's call of 12 Dec 2026: Tom Leykis's Christmas best-of of 26 Dec 2003 keeps
  the show and loses its ads; from his notes of 19 Dec 2026, each break of its first hour, from its exact break point to
  where the recording returns to Leykis, `research/wemp/leykis_heard.json`; and on the KLSX airchecks he hasn't heard,
  26 Dec 2003's other hours, 29 Dec 2003's first and the station's last seconds in 2 Jan 2004's third, the breaks
  `research/wemp/leykis_find.py` finds from his calls, where the station's commercials and jingles recur: every start
  and end of the twelve it found he marked right on the listening page that afternoon, and two stretches it left
  unsure a break, around which it found one more in 29 Dec 2003's first hour, which his marks that evening put at 35:38
  to 38:56: every break of the beta's airchecks is his call; the days posted with their breaks edited out have nothing
  to cut). Each file plays as long as the clocks survey
  measured it where it did (`research/library/clocks_<show>.json.gz`, each file decoded whole; the owner's call of 17 Dec
  2026), not as long as the Archive lists it: 1999's Hendrie hours run 11 seconds past their listed length and his Rose
  Parade of 1998 30, three of Leykis's days 10 to 15 seconds a file, and Limbaugh's hours end 4 seconds short of theirs;
  which day plays, and each show's clock, still go by the listed lengths. A show measured for its own points plays on them, each hour
  of its day an hour of the slot: Limbaugh's every beta day (from `research/library/stings_limbaugh.json.gz`), Imus's
  every beta day but 1 January (from `research/library/clocks_imus.json.gz`, its hours due where KCAA had them);
  Gordon Deal's from 22 to 24 December and from 28 December to 1 January (from `research/library/clocks_deal.json.gz`
  and the owner's calls of 17 Dec 2026 on 14 Jun, 20 Jun and 12 Jul 2022's, `research/wemp/deal_heard.json`): every kind of
  stretch he cut cut wherever it recurs, the same 72-second ad and closing 14 seconds on every morning among them; the
  two breaks cut out of the recording where he heard them, else after the ad and after the 8-second stretch that ended
  them on 14 June; from :06 each stretch due where it was, the two breaks taking what the hour lacks so its last
  stretch ends at :59. His mornings of 21 and 25 December lack the 8-second stretch, so they keep the clock, their
  commercials cut;
  Phil Hendrie's of 21, 22 and 23 Dec 2009, 23 Dec 1999 and 29 Dec 1999 on Monday 21, Tuesday 22, Wednesday 23,
  Thursday 24 and Wednesday 30 December (the owner's notes of 17 and 18 Dec 2026 on their three hours,
  `research/wemp/hendrie_heard.json`), and his of 28 and 29 Dec 2009 on Monday 28 and Tuesday 29 December (the owner's marks
  of 18 Dec 2026 on the listening page's clips, where its finder had placed their breaks or couldn't decide, and his
  marks and note that night on three hours' third breaks, the 29th's hour two's at 39:03-39:04, its segment running long), and his of 22 Dec 2000 and 4 Jan 2002 on Friday 25
  December and Friday 1 January (the owner's notes of 19 Dec 2026 on the music the listening page showed in their hours: nine
  breaks, where the music fades out and fades into a new song; the other nine found the same way, as he asked for 22 Dec
  2000's hour one, three an hour about 10, 20 and 30 minutes in, and all marked right on the page's clips that afternoon):
  an hour a file with
  its breaks cut out of the recording, in 1999 each a join where his bumper music going out jumps to the music coming
  back, in 2000 and 2002 where the music fades into a moment's silence and a new song starts, in 2009 where the music
  fades and a new song starts, the bottom of the hour's after his sweeper; from :06 each
  stretch due where it was, the three breaks an hour taking what the hour lacks so its closing bumper ends at :59, 29
  Dec 1999's first three minutes, off the air, trimmed. Four breaks the owner didn't name are found from what he did: 29 Dec
  1999's hour one's second, where he said the hour's second half begins; 21 Dec 2009's hour three's first, which he
  asked to be found from the hours before (at 11:47, the only second past those hours' openings, but for six of his eight
  break points, where the sound dips between music on both sides with no pause near); 22 Dec 2009's hour three's third
  (38:07-38:08, such a dip, between the bumper going out and the music coming back); and 23 Dec 2009's hour two's first
  (12:27-12:28, where the bumper he heard at 12:25 ends, the same 3 seconds whose end was 22 December's hour three's
  first break). All his shows from 2007 on (1 to 4 AM Eastern, a
  traditional talk show until his original format came back in 2009) ran on another clock than those of 2006 and
  before, the original run's (his notes of 18 Dec 2026). His nights not heard keep the clock;
  Heather Wade's nights of The Kingdom of Nye (from `research/library/clocks_wade.json.gz` and the owner's calls of 13 and
  16 Dec 2026, `research/wemp/wade_heard.json`: every break of one night, and on three others the breaks his first
  night's commercials didn't fit; his notes on 13 Dec 2018's are held): her breaks twice an hour, at about :27:30 and
  :57:30, their commercials cut (a break he heard as he called it, the others where the commercials he cut lie in
  them), what's left due where it was; her Midnight in the Desert night of 2 Jan 2018, its breaks cut out of the
  recording, on the joins the owner heard (his notes of 17 Dec 2026), an hour of hers to an hour of the slot from :06,
  her half-hour break between its two segments, the last ending at :59. Until a
  show's own clock is in hand, or the breaks in its recordings are (Where WEMP's shows stop, below), its clock is WEMP's
  breaks (the top, the bottom with the half hour's news, and 2:10 before the hour, as Coast to Coast AM's) and two
  floats from :12 and :42 that take the rest of the hour, so an hour holds what an hour of the show holds in its
  recordings, kept between 35 and 45 minutes. A short day plays again from the top, as Bell's nights do.
  `tools/test_wemp_weekdays.py` tests the draft; `research/wemp/weekdays.md` is the beta's three weeks.
- **WEMP's weekends** (the owner's calls of 10 and 11 Dec 2026), Eastern: The Tech Guy with Leo Laporte on both afternoons, 4
  to 7 PM; RM World Travel with Robert & Mary Carey and Rudy Maxa on Saturday 7 to 9 PM; Rush Limbaugh on Sunday 7 to 10
  PM, Friday's three hours again (the owner's call of 12 Dec 2026; WEMP's listeners hear at most the last twenty minutes of
  his weekday third hour, 840 being KOTW's until its sign-off; on his own points, Friday's segments); Art Bell on
  Saturday 9 PM to 1 AM, a Coast to Coast AM from an earlier year, and on Sunday 10 PM to 1 AM, his Midnight in the
  Desert (the owner's call of 12 Dec 2026, in place of Dreamland, a two-hour show in under two hours of recording: Midnight in
  the Desert ran three, and the Archive has more of it; the week turns at midnight, so its first two hours are Sunday's
  and its third is the next week's Monday midnight to 1 AM; the first week's that hour is the third hour of the Sunday
  before's, drafted for it alone); Heather Wade on Saturday and Sunday nights, 1 to 5 AM; and from 5 to 9 AM, Friday
  night's
  Bell again on Saturday and Saturday night's Heather Wade again on Sunday. `tools/wemp_weekends.py` drafts them from the
  fourth, fifth and seventh survey passes (`artbell`, `weekends` and `laporte` in `research/library/`) and the
  weeknights' and weekdays' drafts. Heather Wade's shows aired on weeknights, so a weekend night takes the episode of the
  nearest date: the same date in a year sharing the calendar, else within three days in any year, an original first, the
  year nearest 1998 first, else the nearest time of year; an episode counts at 2.5 hours or more, no more than the slot's
  hours and a quarter, with no flaw named in its title, and once. Bell's Saturday is the Coast to Coast AM of its date in
  the nearest earlier year than the one sharing the calendar, else within three days in those years; his Sunday the
  Midnight in the Desert of its date in a year sharing the calendar (he hosted it in 2015, 2026's twin, on weeknights),
  else of the nearest time of year, one recording of two hours to what its three hours hold; never a night the
  weeknights have. The Tech Guy's days and RM World Travel's Saturdays are matched as weekdays are. Heather Wade's
  recordings carry their own breaks; on her own points (above) WEMP's breaks take their place, and a night whose breaks
  weren't found plays whole, WEMP adding only its top of the hour. Midnight in the
  Desert's have the breaks cut out (2.2 to 2.6 hours of a three-hour show), so it plays on its own points
  (`tools/wemp_points.py` `night()`): each hour of the show an hour of the slot, from where the hour opens in the
  recording (`research/wemp/clocks.py` measured them; else its thirds), cut in three at its pauses nearest their
  places, the first from :06 and the last ending at :59, the two breaks between alike. RM World Travel's breaks come at
  the same seconds every week, so it plays on its own points from the owner's calls of 17 Dec 2026 on 21 Dec 2024's two hours
  (`research/wemp/maxa_heard.json`): each hour from :06, its stretches due where they were, WEMP's breaks where its
  three breaks of commercials are cut (in each Saturday's hours where the commercials he cut are found, else where his
  hour had them), and at the break cut out of the recording (38:47) what the hour lacks, so its last stretch ends at
  :59. The Tech Guy's clock is WEMP's breaks around what an hour of it holds. A replay is the same pieces, each titled "(replay)". `tools/test_wemp_weekends.py`
  tests the draft; `research/wemp/weekends.md` is the beta's three weekends.
- **Each week's draft** (`tools/wemp_week.py`; the owner's go-ahead of 19 Dec 2026). From WEMP's first week (its `start` in
  the station table), each week is drafted on its own, from the weeks before it in its catalog, taken as aired: the
  three drafts run from that Monday alone with them (`--aired`), so no show's day that aired plays again but Gordon
  Deal's (Art Bell's nights one store, Heather Wade's another), and the week's Monday midnight hour goes on with the
  Midnight in the Desert the week before aired on its Sunday. The week goes into `catalog/wemp.json` under its Monday
  once it passes its checks (each slot within the week, none overlapping another, each show with its clock, no day aired
  before but as above), and the weeks before are left as they were. A week isn't drafted again once its snapshot is, nor
  while a later week drafted from it
  is in the catalog. `research/wemp/week.md` is the last week drafted, for reading. Drafted one week at a time, a week's
  choices can differ from what one run over several weeks gives: the run picks the first week's Monday midnight hour
  after its own Sundays, and a week drafted alone picks it first, so its Sundays keep clear of it.
- **Nights with programs chosen for them** (`research/wemp/days.json`, `tools/wemp_days.py`): Holy Thursday to Easter Monday
  of 2027, by 1999's calendar, whose Easter is 4 April (the owner's OK of the lineup, 28 Dec 2026). Each is an hour or more of a
  day, in Eastern time, with its show, the date it aired and its recordings, one or several that follow one another; one
  with a date of its own has it on its card. They go over whatever was drafted for their hours, whole slots of it, once a
  week is drafted, so they can come from any year, and no other week is given one of their days, before them or after. One
  from 10 PM on a Sunday has its third hour in the next week, in place of Midnight in the Desert's. `tools/test_wemp_week.py`
  holds every one to its hours, and to having its breaks read.
- **Where WEMP's shows stop** (24 Dec 2026). The owner's marks on KOTW's clips, that day and the night before, gave the rule: a
  show never stops or comes back in the middle of a segment, a sentence, a song or a commercial. Of 56 of WEMP's stops
  heard that afternoon, 22 did. A show on a clock stops at the pause nearest a mark, often in the middle of a word, and
  two on points of their own, Midnight in the Desert and the Kingdom of Nye, had been cut where their breaks weren't. So
  a week's recordings are listened through before it airs, and each show stops only where it takes a break itself.
  - `research/wemp/breaks.json` has those places in each recording, as checked, to a hundredth of a second: [where the
    show stops, where it comes back], next to each other where the breaks are already cut out of the tape. Where a tape
    ends in the middle of a sentence, the show ends at its last break instead, or on the last line that's finished
    and followed by silence. [How they're found](weekly.md#where-its-shows-stop) is part of making the week.
  - A day whose recordings all have theirs is laid out on them, whatever its draft above made of it (`relaid()` in
    `tools/wemp_points.py`). The stretches between are shared out to the slot's hours, in order: an hour of the show to an
    hour where its recordings come an hour at a time, or else (one recording of a whole night, more of them than hours, or one
    longer than an hour) as near 43:40 of talk to each as they come, and from the top again where the show runs short. In each hour the first is due at :06 and the last ends by :59. The breaks between are
    a minute or more and as near alike as they can be with one at the half hour that holds its news, unless that one would
    then last over 12 minutes. The stretch before that break ends by :30:00 where the breaks before it can be shortened for
    it, none to under a minute and a half (the owner heard one of Hendrie's run to :30:40 on the 840 preview, 25 Dec 2026).
  - Imus's stretches and the Kingdom of Nye's keep their own times in the hour, KCAA's breaks and Heather Wade's becoming
    WEMP's, unless that would leave a break that long, as on 30 Dec 2010, when KCAA ran a quarter of an hour of
    its own news at a time: then each hour's breaks are alike.
  - A day with a recording not listened through yet stays as drafted. The run and `research/wemp/week.md` name each one.
  - A week's stops can be heard on a page of clips, as KOTW's can (Checking it, below): `listen/wemp.html` in the 840
    preview, about 40 of them, or those `research/wemp/clips.json` names on the preview's branch. Nobody has to mark it
    (How fine is fine enough, below).
- **KOTW's lineup** (the owner's calls of 9 to 12 Dec 2026, and of 22 Dec on the six questions in the doc "KOTW's daytime
  lineup"), Central: a small town's full-service station, made of other small towns' own shows, music for much of the
  day. `blocks()` in `tools/kotw_week.py` is the week, as the season and the sun have it, and `tools/kotw_shows.py` says
  which of the survey's recordings are each show's (`research/kotw/heard.md` is what each show is).
  - *Weekdays:* Good Morning Clarksville (WJZM, Clarksville, Tennessee, 2013 to 2016) to 9 AM, joined in progress at the
    sign-on; Dial a Deal, WKAC's swap shop (Athens, Alabama, 2010 and 2011), at 9; Your Town's interviews (KBND, Bend,
    Oregon) and the day's half hour at 10; the day's local hour at 11 (Valley Talk only from mid-April to September, the
    months all its recordings are from; till then WJZM's Mind Your Business and its chiropractor's hour, Maximize Your
    Health or True Health Talk, have its Tuesdays by turns, and a football coach or the kitchen its Thursdays); a farm report, Today in History, a local feature and Voices of the Tri-States (KDTH,
    Dubuque, Iowa) at noon; the day's records from 1 to 4, a
    kind a day (every other Monday tapes of other small towns' stations, 1993 to 2024, and every other Wednesday an old
    tape of a country station's first, 1991 to 2012); The Rest of the Story, KORN's sports (Mitchell, South Dakota) and
    60-Second Science at 4; Sports Talk (WJZM) on Monday and Thursday, the day's records on the others; and as the days
    lengthen, a radio play at 6, or an Iowa ball game on summer Tuesdays and Fridays.
  - *Saturday:* bluegrass, KDTH's high school coaches at 8 while their teams play (late August to 20 February), the
    swap shop, the kitchen, the garden, Tailgate Talk, the season's high school game at 1, and records after it.
    *Sunday:* Standard Time, church and gospel records from 8 to 10, old records, a game at 1 (from April to early
    October a White Sox broadcast of the 1970s, near the date it was played: the owner's call of 22 Dec 2026), then a
    countdown or more old records, by turns, and from March The Big Broadcast.
  - *Its first week on the air* (`FIRST`; the lineup doc, 22 Dec 2026) has tapes of stations much like it that are too
    few for a weekly place: from WLBK in DeKalb, Illinois, a full-service daytimer itself, a talk hour of October 1991
    (Tuesday at 11) and a charity auction of April 1990 (after Saturday's game); Nick and Tom's morning of 2005 on WSBS,
    Great Barrington, Massachusetts, before Monday's records; and a country morning of August 1991 from KRCS in Sturgis,
    South Dakota, before Wednesday's. WLBK's midday of May 1995 isn't there: its tape has each record cut to seconds.
  - *Days with programs chosen for them* (`research/kotw/days.json`): Holy Week and Easter Monday of 2027, by 1999's
    calendar, whose Easter is 4 April (the owner's OK of the lineup, 28 Dec 2026). A day there has blocks of its own, from and
    to, each with its shows and their episodes, by date or by a part of a recording's name; a show named alone has the
    episode the rules below pick. They take their hours from the day's usual blocks, which keep the rest; an hour of records
    may pass over a tape that fits it badly, but never one chosen for it; and no day before has a chosen episode, so the week
    still drafts itself in its turn. Eight of Easter's shows are from stations KOTW has
    nothing else of: `tools/kotw_shows.py` names their recordings one by one (`eps`).
  - *Left out:* little. A show airs whoever was on it, politicians, candidates and people with something to sell or a cure
    to argue for too (the owner, 25 Dec 2026, who brought back the interviews, the mornings and the hours of Ali Turner's that
    had been held back for that, and the chiropractor's show; and on the 26th a swap shop of February 2011 whose host
    reads that morning's storm warnings). Still out: Tennessee Valley Spotlight's years of three hosts (the owner took the
    hours Ali Turner does alone, from March 2019), WJZM's hour of hard news, a Bible call-in that's hard on other
    churches, a crude podcast, two shows that mourn someone who had just died, five of the 44 White Sox tapes, which
    aren't a whole game, and, on an entertainment lawyer's informal advice (26 Dec 2026), American Country Countdown and
    the Indianapolis 500. A recording is left out by a show's `skip` in `tools/kotw_shows.py`, or by `out` in
    `research/kotw/heard.json`, each with why.
- **Which episode airs** (`pick()`). The one dated nearest the day in the year, on its own weekday where it can be, so a
  show talks of the season it's heard in; a holiday's own shows stay with the holiday; one dated later in the month is
  kept for its own week, and one from before Christmas isn't played after it, where there's another (`apart()`); Today
  in History, whose host says what day it is, airs on that date alone (`today`), so a day it has none for goes without;
  and a set with no dates goes on in its order. What fills out an hour is from within 45 days of the day in the year
  (`SEASON`), or it isn't played: an interview is about what's coming up. So is a farm report, and a Chamber of Commerce
  note (`TIMELY`): there are 40 of the one and 46 of the other, and noon goes without rather than hear one again within
  four months. An interview from another time of year can be put in by hand once what's said in it has been read and
  none of it belongs to that season, as in the weeks of 15 and 22 February 2027, January having used up most of the
  winter's. Five of WPXN's 23 tapes cover its afternoon at their own hours; between those, one from the middle of the
  day plays as records do (`MIDDAY`). A show heard on several days of a week has its episodes given out together
  (`strips()`). None airs again until all of its show has, and four months on. Many a recording is on the Archive two or
  more times over, under other names or in other items: `tools/kotw_shows.py` keeps one of each.
- **Where a show stops** (the owner's calls of 11 and 18 Dec 2026: he can't hear every recording to set its breaks, so
  they're measured, and he hears short clips). Only where the show takes a break itself, never in the middle of a
  segment (his marks on the first clips, 23 Dec 2026): at its own station's breaks, cut out; at one that whoever posted
  the show had cut out already, its host saying "we'll be right back" and at once "welcome back"; and in a show of
  records, at a silence between two songs with nobody talking near it. A show of records can also be left for good
  after a song its host comes back from, since then nothing comes back in the middle (`last`); a show with no such place
  plays whole. `research/kotw/measure.py` measures each recording on GitHub's servers (`library-survey.yml`'s
  `kotwclocks_` parts): its level and its silences, how unlike the sound and the notes before each second are to those
  after it, what in it recurs in the station's other recordings, and from a speech recognizer when each sentence starts
  and ends, how surely it was heard and what kind of thing it says (a break coming, a price, a forecast, the time).
  The words themselves aren't kept, only a mark for each sentence by which the same one is known
  in another recording. `tools/kotw_points.py` finds from those what isn't the show (its own station's commercials and
  the network's news) and the places between songs, telling talk from singing by how surely the recognizer heard the
  words, how fast they came and the quiet between them (`spoken()`). Dead air isn't the show either (`dead()`): some tapes
  run on with nothing on them once their show is over, a bluegrass hour for two minutes and a half, and some have a hole
  where a break was wiped. Its findings are in `research/kotw/points.json`;
  `heard.json` beside it has the calls made from the transcripts or by ear, which stand over them: a recording's breaks
  (`set`, below, or `cut`, to a second or so, the finder's put aside), where it ends (`end`), its first second's own
  time of day (`own`), a talk show's day of nothing but records (`records`), a place to stop, or one not to (`at`), and
  why one is left out (`out`).
- **Its breaks, placed by the words.** The finder misses a break here and there, and puts an edge a sentence off often
  enough to hear, so the breaks of every show in a drafted week are read before it airs, in rounds of
  `research/kotw/listen.json` that GitHub's servers transcribe into the run's log. A round of `words` has every word of
  a stretch to a tenth of a second, and how loud each half second is: a break goes in `heard.json` as `set`, from right
  after the last word before it to right before the first word after it. A round of `sides` then hears each edge of the
  week out of the very bytes the radio loads it by (`docs/playback.md`), with the words and the loudness on either side
  of it, and an edge that clips a word or sits in a noise is moved into the quiet beside it. A recognizer of words says
  nothing of music, though, so a round of `pictures` has the sound 15 seconds either side of each edge, which
  `research/kotw/draw.py` draws from the run's logs, and every one is looked at (the owner's marks on the second clips, 24
  Dec 2026: songs and a host cut off a few seconds early, a jingle split in two). A stop waits for the last note of a
  song or a jingle and for all its host is saying, the time of day included; a return is at the start of the show's own
  music, or right before its first word. Even so, half the third clips he heard stopped a word or a note early (24 Dec
  2026): a recognizer of words writes one it can tell must be coming, whichever side of the cut it's on, and hears little
  under music. So a round of `spelled` has every edge written down by one that knows letters and no words, whole and as
  it airs: the last letter has to be before the stop with the sound gone quiet after it, and nothing new, a commercial's
  first sound or a sweeper's, may start before it. None of those says which is in front, a voice or the music, and five
  of the fourth clips still stopped in a song or a word short (24 Dec 2026). So a round of `apart` takes the voices and
  the instruments either side of each edge apart, with how loud each is and what each second sounds like, and every stop
  with anything sounding at it is looked at. It's right as the host's voice ends, even with the show's own music still
  playing under it (he passed five of the six such he heard). Where the host has named a record and it has started, the
  stop goes before the naming; and where the next thing cuts into a song, there's no stop there at all. An edge moved is
  heard, spelled out and taken apart again where it now is.
- **A stop wants quiet.** Six of the 16 clips on the fifth page (24 Dec 2026) still sounded cut short. In three, a jingle
  or a commercial starts right on the host's last word; in the others the host, or the station's own line, was going on.
  Of the 96 stops the owner had heard by then, 45 of the 53 with the whole sound at least 12 dB under the show for a tenth of
  a second before them passed, and 24 of the 43 without. So a stop goes where the host has finished, isn't going
  straight on, and there is such a quiet. Without one it's right only on a break announced and finished ("right back
  after this", the station's name). Where something starts on the last word, the stop goes after it, if that ends in a
  quiet: a station's own forecast or scores and the line after them air whole, then the show stops with nothing left out
  (a pair of the same second twice in `set`). Or there's no stop there, and the tape's own commercials air. A breath
  after the last word gives a cut away too. And the last word has to be over a tenth of a second or more before the
  stop, because the radio turns the sound down over its last 0.06 seconds: nearly every stop with less room was marked.
- **How fine is fine enough.** The owner's marks on the sixth page of clips (24 Dec 2026) came with a doubt that being this
  fine matters much. So those pages have ended: a stop that isn't sure by all of the above is dropped, not nudged, and
  one that sounds wrong on the air is fixed when it's named by its show and time.
- **A host who goes on hasn't taken a break.** The forecast, a score, the time or a prize, given between two records by
  the same voice, stays in, old as it is: the show was introduced with its town and year, and cutting in and out of
  someone's talk is what the owner hears as a mistake. A tape that itself cuts its host off is stopped a sentence sooner, if
  there's a real pause there; a stop moved into talk that runs on is worse than the tape's own. A station's jingle and
  what the host says over its last chord are one thing: a stop waits for both or comes before them, and no return lands
  partway through a jingle or a theme.
- **Its end.** A show plays to the last second of its recording, as measured, and its slot is as long as that takes. Until
  24 Dec 2026 the engine stopped a slot's last stretch up to a second before the slot was over and the drafter gave it up
  to 0.7 s short of the recording, so with the page's own fade nearly every KOTW show lost its last word or note on the
  radio; the page of clips has a show's breaks and not its end, and said nothing of it. So the last second of each
  recording is spelled out too. Where a tape cuts its own host off, or runs on into a commercial or another show, its end
  is a last pair in `set`, from there to the end of the recording.
- **What else is settled in reading them.** A morning show's local news, forecasts and commercials go with its breaks, and
  so does an old tape's own newscast (the owner, 25 Dec 2026): it was that week's news in that town, and some of it names private
  people in trouble with the police, in an accident or lately dead. So does a host giving out a home phone number.
  And so does the sponsor's minute in the middle of a short interview: nearly every Take Five (KBND, 2011) has the same
  bank's, and a day can have five of them. It stops where the host hands over to it, and is back at the first word after.
  Whatever else is part of the show stays in it: a quarrel, a joke, a guest's appeal, a coach's funeral in the sports,
  the show's own appeal for gifts, and the Christmas songs a show of late November plays (the owner, 26 Dec 2026: listeners
  know the site plays old radio). A show its station posted without its breaks isn't cut; but some of Your Town's have
  KBND's left in, so whatever reads like one there is marked (`ask`), and a week that plays it doesn't pass the test until
  someone has read it and settled it in `heard.json`.
- **How an hour is laid out** (`tools/kotw_layout.py`). The owner's rule: the news, a minute of commercials and the weather,
  "then adding commercials and fillers as necessary so the programming fits within hour-long blocks". Every stretch of a
  show gets the second it's due (`due`, above), with the hour's news, KOTW News' own times and the breaks between them:
  no break under 44 seconds or over five and a half minutes where it can be helped, no more than six in an hour, and no
  less than a minute of a show between two. A show too long for its hour goes without a stretch between two good places
  to stop, or without its end; one too short is filled out by a feature. A morning show and an all-day tape keep their
  own clocks, so the time a host gives is right to a few minutes (`live()`): what's between two of the tape's breaks
  plays whole, as near its own time as the news lets it, or not at all, so one already under way at the sign-on comes in
  after one of its breaks. A feature fills five minutes or more their breaks leave empty (one from near its own time of
  year, Your Town or KBND's five-minute Take Five first; pets for adoption or insects from any, where nothing else fits;
  no short one twice in half an hour nor over four times a day unless there'd be nothing else for minutes); a ball game
  plays whole, the legal ID alone on the hour, unless the sunset ends it. So does a church service, begun up to two
  minutes later than it could be, so that the ID comes in a pause of its own (an `at` in `research/kotw/heard.json`).
- **Introductions** (the owner's call of 22 Dec 2026). Those shows say their own call letters and run their own towns' local
  commercials, so the break before each one introduces it, every time: "From WKAC in Athens, Alabama, as it aired in
  2011." It's two recordings of KOTW's announcer, joined as a promo's parts are (`introTake` in
  `src/engine/02-breaks.js`): the town's (`from`, from the show's `fr` in the catalog) and the year's (`aired`, from the
  slot's date), or for a show with no date "by way of the Internet Archive"; and after the swap shop's, a third asking
  not to call (`after`, the show's `af`), as its callers gave their own phone numbers. `town()` in
  `tools/kotw_shows.py` says which shows have one: not a network's or a syndicated show, made to be heard anywhere. The
  lines are in `tools/voices/scripts.txt`, one for every town and year those shows have (`tools/test_kotw_week.py` holds
  the two together), and `tools/review/build.py intros` makes the page the owner hears them on; he approved all of them on
  23 Dec 2026. Where one is missing or not approved, as a new town's or year's is at first, the break has its sweeper.
- **Checking it.** `python3 tools/kotw_week.py MONDAY` drafts a week into `catalog/kotw.json` and writes
  `research/kotw/week.md`, for reading. `tools/test_kotw_week.py` holds a year of days to the rules and drafts three
  whole weeks, which `tools/test_kotw_air.js` plays through the engine, every stretch of every show to its second.
  `research/kotw/clips.py` makes the page the owner checks a week by, in a branch preview's build at `listen/kotw.html`: the
  seconds on either side of a few of each show's stops, one clip after another, each half loaded as the radio loads it.
  Once he has marked some, `clips.json` beside it, on the preview's branch, names the ones to hear next: those moved, or
  a show's end.
  Before he hears it, `research/kotw/aired.js` plays that page as published, and 840 itself at a few moments of the days
  ahead, in Chrome, Firefox and WebKit, from the Archive (`library-survey.yml`'s parts `aired_1` to `aired_4`); and
  `research/kotw/played.js` records what each half of each clip really sounds like in a browser, and the radio itself at
  a few of its stops and returns and through a few short shows, and finds it in the recording, to say to a twentieth of
  a second where it starts and stops (`played_1` to `played_6`, Edge and Chrome on Windows among them; `played_7` to
  `played_12` do the radio alone, and `played_25` to `played_30` the same in the last week the preview has drafted, before
  it airs). For WEMP's page and its shows it's `aired_5` to `aired_8`, and `played_19` to `played_24`.
- **840 on the page.** The station table marks KOTW `sun: "day"` and WEMP `sun: "night"`; `holds(S, t)` in
  `src/engine/06-sun.js` says which has 840 at a moment. The page's dial, seek, presets, rows and tuning see only the
  station that has it, so 840 changes hands on its own: a listener on 840 hears one station stop and the other start,
  and within two seconds the dial's call letters, the presets and the rows follow (`holdersCheck`). The Radio Log lists
  each one's programs only while it has 840.
- **The daytimer's day** (`frameDaytimer`, the station's week as heard). Off the air from each sunset to the next
  sunrise. Each day its sign-on (its announcement, then the national anthem) starts on the sign-on minute, its own week
  plays between, cut to fit, and its sign-off (announcement, anthem) ends on the sign-off minute. A recording cut at
  sign-on plays on from where it would be by then, as tuning in does, and a program cut so is listed from there; the
  sign-on and the sign-off are a listing each. Its catalog gives them (`so`, `sf`), each `"file|seconds|title"` from an
  Archive item. Until its announcer is cast, the anthem stands alone: the US Army Bands' recording, a work of the US
  government. In a week drafted for it, a daytimer with its sign-on and no programs yet is on the air with its legal ID
  each hour, the fill and the interval signal.
- **The skywave.** WEMP (`sky: true`) reaches the dial at night off the ionosphere, so its signal swells and sinks over
  seconds, from full strength to about 7 dB down, and a little static comes up as it sinks: slow sums of sines on the
  page's clock, the same moment for every listener (`skyFade` in the page). The recordings themselves are clean. Web
  Audio only; a phone that plays through the plain audio element hears it steady.
- **Still being built.** `tools/test_engine.js` lists both stations as still being built: the hours their grids leave
  empty play the fill, then the interval signal, past the minute the test allows other stations. Each comes off the
  list once it no longer applies, and the test says so. The holiday greetings (`tools/promos.py`) are for stations with
  a voice.

## Promos

- From 14 December 2026 (the owner's calls of 7 Dec, in the doc "Sweepers for the program blocks: scripts"), every other
  station break that would carry a sweeper may carry a promo for the station's programs instead, in the station's own
  voice (the `promo` lines in `tools/voices/scripts.txt`). It fits the break a sweeper would, so no program moves:
  `tools/test_promos.py` checks that every take, joined to its opener or to the station's longest name, fits a
  station break (`BREAK` less the load gap, with the take's tail). Some breaks between programs run shorter, and a
  promo too long for one plays the sweeper instead.
- `tools/promos.py` works out from each week's snapshot when each line may air (`pw` in the week's file beside the page),
  so a line names only what that week plays: the Christmas lines until their moments (A Christmas Carol's until 6 PM
  on Christmas Eve) and the seasonal ones until the Christmas programs end; in the week before the blocks, the lines
  with no day of their own, after the opener ("Starting January fourth."); in a block week, a "tonight" line from
  6 AM until its block on the days the block plays, so "today" is one day in all four zones, and another the same way
  for the earlier hours (`EARLY`: the children's shows, the daily serials, Chandu), the marathon lines until
  their start with the week's series, the writer of the week until Sunday's hour, Johnny Dollar's line in a week the
  serial plays all five weeknights, and a show's own on the days it plays at the hour it's known for (`KNOWN`): the
  Lone Ranger's at 7:30, The Shadow's at 5:30 on Sundays, Superman's at 5:15, Sherlock Holmes's at 8:30 on Mondays.
- `promoPass` in `src/engine.js` gives each such break to the line whose window holds it that aired longest ago, none
  again within four hours (`PROMO_SPACE`): the same for every listener.
- The page plays the take for the listener's clock (`promoTake`, `promoZone`): a line that names a time was recorded
  once for each mainland zone, Eastern's saying "Eastern", and the zone is the one whose offset from Eastern the
  listener's clock has then, so Arizona hears Mountain's in winter and Pacific's in summer, and everyone outside the
  four zones hears Eastern's. An opener goes before a line that needs it and a name after a line that ends in a colon,
  joined a breath apart (`PROMO_JOIN`). A station without every recording a promo needs plays its sweeper instead.

The schedule's settings (the weeks' start, the load gap, the break, the soft legal ID's first week, 6925's 180 hours,
the old-time radio stations' crates)
are in `src/stations.json`, each with a note, and each station's own rules (`clock`, `longForm`, `softId`, `blocks`, its
filler) are on its line there.
