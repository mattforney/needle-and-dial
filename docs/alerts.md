# Emergency alerts

The American stations break into their programs for emergency alerts, each as a station of the year it keeps would have
(the owner's idea and calls of 29 Dec 2026: KOTW and WEMP first, then the seven others that kept such a system, and each new one
with its station). A station's year is the one its weather goes by ([weather.md](weather.md)); 840's is 1999. Aisle Seven has no
weather, and keeps 1992, the year most of Kmart's tapes are from. The first alert is Free Form's, on Tuesday 5 January 2027, at
12:25 PM Central.

An alert breaks into whatever is on. The program goes silent and runs on under it, unheard, and when the alert is over it
comes back where it has got to, as on a live station. So no week's schedule, break or pin knows of the alerts, and a
listener who misses one has missed nothing of the program but what the alert covered.

The pirates (558, 87.9, 94.5, 1562 and 6925) have none, since no pirate carries the government's alerts, and neither will a station
from outside the United States. Laugh Line, The Gramophone, Story Hour, Nocturne and The Jukebox keep years before there was
any such system. How the system works is in the assessment the owner went by,
[Emergency alerts on the American stations](https://claude.ai/artifact/L9iyAqVM7oKYq82eXuqPF8).

## What airs

| Its year | The system then | What a station airs |
|---|---|---|
| 1997 on | Emergency Alert System | a test once a month, and real warnings the National Weather Service gave for its town that year, each on its date |
| 1963 to 1996 | Emergency Broadcast System | the weekly "This is only a test" |
| 1951 to 1963 | CONELRAD | a short notice, once a month, of where to tune in an attack |
| before 1951 | none | nothing |

The times are Central:

| Station | Alert | Airs |
|---|---|---|
| Free Form (2010) | Monthly test | Tue 5 January 2027, then the last Tuesday of each month: 12:25 PM in odd months, 6:25 AM in even ones |
| The Taper's Section (2007) | Monthly test | the same days, six minutes later |
| KOTW (1999) | Monthly test | the second Wednesday of January, March, May, July, September and November, 10:18 AM |
| WEMP (1999) | Monthly test | the second Wednesday of February, April, June, August, October and December, 9:18 PM |
| Midnight (1965) | Weekly test | once a week from 5 January, on a day and at an hour that change; the first, Wed 6 January, 9:30 AM |
| Mission Control (1971) | Weekly test | the same; the first, Fri 8 January, 9:30 AM |
| Aisle Seven (1992) | Weekly test | the same, from its first day, 11 January; the first, Sat 16 January, 10:30 AM |
| Whodunit (1954) | Civil Defense notice | the first Wednesday of each month, 7:30 PM |
| Rocket (1954) | Civil Defense notice | the first Thursday of each month, 7:30 PM |
| Prairie (1954) | Civil Defense notice | the first Friday of each month, 7:30 PM (January's is the 8th) |
| WEMP | Flood warning, Bergen County, New Jersey | Mon 18 January 2027, 6:38 PM |
| Free Form | Tornado warning, Long Beach | Tue 19 January 2027, 2:37 PM |
| Free Form | Flash flood warning, the hills the Station Fire burned | Sat 6 February 2027, 5:16 AM |
| KOTW | Tornado warning, Wapello County, Iowa | Thu 8 April 2027, 6:17 PM |
| KOTW | Severe thunderstorm warning, Wapello County, Iowa | Fri 4 June 2027, 2:01 PM |
| WEMP | Severe thunderstorm warning, Brooklyn and Queens | Fri 27 August 2027, 12:16 AM |
| The Taper's Section | Tornado warning, near Palmdale | Wed 1 September 2027, 6:32 PM |
| WEMP | Flood warning, New York City and its suburbs (Floyd) | Thu 16 September 2027, 7:20 PM |
| The Taper's Section | Severe thunderstorm warning, Santa Monica | Wed 22 September 2027, 12:39 AM, which is the 21st in Los Angeles |
| Free Form | Severe thunderstorm warning, Lancaster, California | Tue 19 October 2027, 9:57 PM |

**The warnings** air on their own dates, a minute after the Weather Service issued them. Floyd's is the exception: it came
while 840 was KOTW's, so WEMP repeats it that evening, while it still stood. 2027 has the calendar of 1999, 1954, 1965,
1971 and 2010, so those stations' weekdays are right too. It hasn't 2007's, so The Taper's Section names none.

**The monthly tests** keep the rule of their time (47 CFR 11.61): by day in odd months and by night in even ones. On 840
that gives KOTW the odd months and WEMP the even. Los Angeles's are on the days and at the minutes the county's own really
were from September 2002, but for January's, which is early so that it's in the alerts' first week. The days and minutes of
840's are the radio's own. The dates are in the copy, to the end of 2027: `tools/weeks_left.py` says when they're running out.

**The weekly tests** came "on an unscheduled basis between the hours of 8:30 a.m. and local sunset" (47 CFR 73.951 of 1963), so
the day and the hour are drawn from each week's date (`airings` in `tools/alerts.py`): at the half hour, from 8:30 AM to 3:30
PM there. Every build draws the same ones, and they never run out. The words are the FCC's own. On Midnight and Mission Control
the static before the second half is the transmitter going off, on and off again, which is how the test told other stations to
listen. In 1976 two tones took its place, so Aisle Seven has bells there.

**The notices** are in the radio's own words, since no transcript was found of the spots every station was sent in 1953. What
they say is true of 1954: in an attack, television and FM would have left the air, and AM too but for stations at 640 and 1240. They
say "if" all through, and their year first and last. They're at the half hour, as one program gives way to the next.

There are no alerts for the whole country. None was ever given for a real emergency in any of those years, and a made-up one
could frighten somebody.

## A new station's alerts

Every new American station but a pirate gets alerts like these, if they're appropriate to it. That's a standing order (the owner,
29 December 2026), so they're planned with the station, and nobody has to ask for them. Which ones goes by the year the
station keeps, as in the first table above. If it isn't plain that they suit a station, the owner decides. The owner hears each one
before it airs.

1. A line in `STATIONS`, in `tools/alerts.py`: the station as its announcer says it, its year and its time zone. The rest, the
   system, the rules for the copy and what the card says, follows from the year.
2. Its copy, `alerts/KEY.md`, by the nearest station's: Free Form's, Midnight's or Whodunit's. Real warnings are at the
   [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/), back to 1986. A station of 1986 to 1996 could have them
   too, read by its announcer, since the Weather Service's machines began in 1997: the rules in `problems` would have to
   allow that.
3. The recordings and a page to hear them on, below.

`tools/test_alerts.py` fails while a station whose weather keeps a year with a system has no alerts, or alerts of another
year or city than its weather's.

## The real tones are never played

A real alert opens with bursts of data and a buzz of 853 and 960 Hz, and the FCC allows neither on the air outside a real
emergency or a real test, nor a recording of them, nor an imitation (47 CFR 11.45). Whether that reaches a station on the
internet isn't settled, and the radio keeps to it either way: the sounds are there to make people act, and receivers listen
for them. In their place are a teletype's bulletin bells, which the FCC says are fine, as sirens and klaxons are (DA 19-758,
and FCC 19-88, paragraph 32). The words of a test may be said. The 1,000-cycle tone that followed the static in a weekly
test is left out too, though no receiver listens for it now.

The recorder measures every alert it makes for both of the real tones and stops if one has more of them than speech and
bells do (`tones` in `tools/alerts.py`).

## A station's copy

One file a station, `alerts/KEY.md`:

```
## 1999-04-08
airs: 2027-04-08 18:17
title: Tornado warning of 1999, Wapello County, Iowa
link: https://mesonet.agron.iastate.edu/wx/afos/...

bells
announcer: We interrupt this program. This is KOTW, Ottumwa. It's Thursday, April eighth, nineteen ninety-nine, and ...
computer: The National Weather Service in Des Moines has issued a tornado warning for southeastern Wapello County, ...
bells 2
announcer: That was the National Weather Service's tornado warning of April eighth, nineteen ninety-nine. ...
```

- An alert is a `test`, a `notice`, or the day of a warning.
- `airs` is Central time, several with commas between; or `weekly from 2027-01-05`, for the Emergency Broadcast System's
  tests; or `none`.
- The announcer is the station's own, and gives the station, the day and the year before a warning, and whose it was and the
  day again after it. The title has the year too, and is short enough for the two lines it gets on the radio's card
  (`tools/test_controls.js` sees that it is). Nobody should take one for today's.
- The computer's voice reads the Weather Service's own words, shortened to under a minute, as machines read them on the
  Service's own radio from 1997. Until 2002 that's espeak-ng's, a robot's. The Service changed to voices nearer a person's
  that year, so from then on it's one of Kokoro's that no station has (`machine`).
- `carrier` is the static of a weekly test before 1976: five seconds of it, five of silence, five of it again. `SYSTEMS` in
  `tools/alerts.py` has what each year's test has in it.
- `say:` lines at the top of the file give the voices the names they get wrong, in `[[ ]]` for espeak-ng, and in `/ /` for
  Kokoro's, the announcer's among them.
- `link` is the bulletin itself, at the Iowa Environmental Mesonet, and the radio's card links to it.
- `Sources:` says what the copy was checked against. Nothing reads it but people.

`python3 tools/alerts.py` checks every file.

## Recording them

Pushing a change to the copy, on any branch but `main`, records whatever isn't recorded as its copy now stands (Record the
emergency alerts, `alerts.yml`): the announcers in their Kokoro voices, then the whole mixed, levelled, measured for the real
tones, and heard against its copy by a speech recognizer. The recordings and their `manifest.json` are committed to
`audio/alerts/` on the same branch a few minutes later. The commit starts no checks of its own, so push once more, or run CI
by hand, before merging. To record one again with its copy unchanged, run the workflow by hand with its name.

The owner hears each new one before its pull request is merged, on a page that `tools/review/build.py alerts` makes. In the
manifest, `off` is what the recognizer heard otherwise than it's written, for a person to go through: most are spellings.

## On the page

The build puts the alerts near its own date on the page, from 8 days before to 120 after, and only those whose recording is
of their copy as it stands, and is the file that was measured (`on_air`). The build's log names any it leaves out.

The page plays an alert as it plays the [soft legal ID](playback.md#the-soft-legal-id), by the same code, with the program at
nothing in place of 10 dB down (`src/page/07-alerts.js`, `07-soft-id.js`). It's fetched in the minute before. One that isn't
there in time joins when it comes, and if it never does, the program is never silenced. Tuned in partway, an alert is joined
where it has got to. While it's on, the card, the browser's tab, the phone's lock screen, a screen reader and a problem report
say what it is, its date in the station's year and that year's system, and that it's not for today, or not real. The Radio
Log doesn't list alerts, as no station's listings did.

In a debug log it's a line, `alert: KOTW “Monthly test”, in 7.9 s, the program silent under it`, and `tools/check_log.js`
reports on them.

## Keeping one off the air

If something like it is really happening, in Los Angeles, Iowa, New York or anywhere else in the news, an old warning is the
last thing to play, and in a war so is a notice of where to tune in an attack. Change its `airs` line to `none` in the
station's file in `alerts/` and merge that: the page has no more of it once the site is published. For a single test or
notice, take its date out of the line. A weekly test stops with `none`, or for a while with a later `weekly from`. None of
these needs a new recording.

## What the checks hold

`tools/test_alerts.py`: the copy's rules; that each station's year and city are its weather's; that each alert falls while its
own station has its frequency, clear of the top of the hour and its legal ID; that the weekly tests are one a week, by day;
that each has its recording, without the real tones; and what the build puts on the page. `tools/test_playback.js`: an alert
over a record, through Web Audio and as an iPhone plays it, from its first word to its last, tuned in to partway, with a
recording that won't load, and with one that isn't through at its time, as when a phone's player began it late.
