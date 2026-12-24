# How playback works

## Starting up

- The page's weeks (this week's schedule and any drafted after it) are files beside it, in `weeks/`, which its head
  asks for, so they come alongside the page; the radio starts once they're in (audit A3). A file that doesn't come is
  asked for again 2, 10 and 60 seconds on, then every five minutes, with a line at the top saying the radio is
  waiting for it.
- The Jukebox's records for each week come in a file of their own, in `jukebox/`, fetched once the page is up. Until
  this week's arrive, WJBX waits off the dial.
- A page left open asks for `version.json` every hour and whenever it comes back to the front. With a newer build out,
  a radio that's off loads it at once; one that's playing says so in a line at the top, and loads it when switched off
  (audit A2).

## The dial and the presets

- One pointer serves all three scales, as on a set with a single tuning capacitor: the band switch, or B, leaves it
  where it stands and reads the other scale there, so AM 640 is FM 89.4 and SW 6.195.
- Power first: with the set off, a preset key moves the pointer, and the set stays quiet until Power. The station rows
  and the Radio Log still switch on and tune in one tap.
- Each band has six keys. A press tunes; a hold, or Shift with the key's number, saves the dial's frequency there,
  with Undo under the keys for 10 seconds (and Ctrl+Z).
- Once a band's keys differ from the ones it came with, Reset and Share show under them. Reset puts the band's keys
  back, with Undo. Share makes a link, the page's address with `#FM=89.5,93.3,…` (each key's figure, an empty key
  blank), through a phone's share sheet or copied elsewhere. Opened, the link sets that band's keys, with Undo for 30
  seconds, and the address drops it; a link that isn't six frequencies or fewer, each where its band's dial reaches,
  is left alone.

## The carrier

- One audio element, the carrier, plays everything: programs, station IDs, interval signals and silence. It changes
  source between segments but never stops, and a second element loops silence underneath, so a phone never sees the
  page stop playing.
- Phone browsers can refuse to start a new player with the screen locked; this design gives them nothing new to
  start.
- While the page is hidden, the schedule runs off the players' progress events rather than timers.

## Keeping time

- On load, the page reads the server's time and corrects the device clock if it is more than 2 seconds off (plus half
  the round trip, which limits how well it can tell), so everyone tuned to a station hears the same moment.
- Tuning in seeks into the middle of a file, and that seek takes a few seconds to load on a phone, so the page aims it
  ahead by the median of this device's last five tune-in load times (3 seconds until it has one). Otherwise the
  station would run that far behind the schedule and lose the end of the program.
- A file more than 4 seconds off the schedule is sought back into step. Where a seek doesn't take (a server or a
  proxy that answers a range request with the whole file), the page tries three times, then plays the file on from
  where it is and says so once in its log, rather than seeking five times a second for the rest of the slot (audit
  A14; the playback check "a server that ignores ranges").

## A stretch out of a recording

840's shows stop for the station's own breaks and come back after them, so its recordings start at a second in their
middle many times a day (`src/page/08-bytes.js`; Matt's marks on KOTW's clips, 23 Dec 2026).

- A browser finds a second in an MP3 by a rough table at the file's head, or by the file's size alone. Of the 395
  recordings 840 cuts, 108 landed more than 0.3 s off in Chrome, some by most of a minute, and the page can't tell: a
  show came back in the middle of a sentence, or of a commercial.
- So the catalog gives such a stretch `by`: the byte each half minute of it starts at, from `tools/mp3_marks.py`, which
  reads a recording frame by frame on GitHub's servers (`library-survey.yml`'s `marks_` parts). The page asks the
  Archive for those bytes alone in the three minutes before the stretch is due, finds the frame its first second is in,
  and plays them to its last as a file of their own. It starts and stops on its second in every browser, and nothing
  past its end can sound.
- Tuned in to partway, it starts once enough has come to last until the rest has, and goes on with that from the same
  frame. Whether there is a rest it tells by the last frame that has come, not by the marks: a recording's last mark is
  its end, and that can be a few seconds after the one before it. The page took any two for half a minute apart until 24
  Dec 2026, so someone who tuned in as a tape ended could miss its last seconds.
- Three requests that fail, or a server that answers with the whole file, and the recording itself plays, from where the
  browser puts the second. So it does when the player won't have the sound; but WebKit on Linux refuses about one such
  file in seven for no reason and takes it when asked again (24 Dec 2026), so it's asked up to five times more.
- Its fade out is set once its end is less than 0.6 s away, never when it starts. Safari on a Mac says it's playing
  0.4 to 0.9 s before any sound comes, and keeps time from there on, so a fade out set at the start came that much too
  soon: KOTW's page of clips did that until 24 Dec 2026 (`research/kotw/late.js` measures it in Safari itself,
  `library-survey.yml`'s parts `late_1` and `late_2`).
- KOTW's ball games have no `by`: at an hour or more a stretch, they're too much for a phone to hold. Nor does a
  recording that plays from its first second to its last with nothing stopping it, which needs none.
- Those end on their last second all the same, as every recording does (below).

## How a recording ends

- A recording fades out just as its sound ends, in the 0.3 s of quiet the levels leave after it (`fadeOutNearEnd`,
  `FADE`). The page then moves on, before the last half second of the file: a player sitting at its end is a stopped
  player, and a phone with its screen locked may not let a stopped one start again.
- More than a quarter of what airs in a week has next to no quiet after it: a 78 cut tight, a concert's track that runs
  on into the next, a talk show whose host's last word is its last sound (6,005 of the 20,554 recordings on the other
  thirteen stations in the week of 21 December 2026). Those fade over their last hundredths of a second and run out by
  themselves (`toLast`), as does whatever 840 plays with its seconds given (`rng`). Until 24 December 2026 the page left
  up to the last half second off them all, and with it the last word off many of KOTW's shows.
- Once the player has sought to a second in the file, as when a listener tunes in partway, its clock can be a second or
  more from the sound (above), and a fade by that clock takes the end off. So such a recording isn't faded then: it runs
  out by itself, up to 4 s past its slot (`byItself`, `finishing`), and only then is it cut, as any late one is. It's
  over when the player's `ended` event comes: in WebKit `el.ended` is true as soon as its clock is at the file's length.
- A file shorter than it's listed at runs out by itself too, and isn't taken for one that Safari says has ended when it
  hasn't, which is loaded again (`onEnded`): that rule goes by the length the file's own head gives.
- With a phone's screen locked (or its browser behind another app), a recording like that is still left up to half a
  second early, for the same reason. 840's shows aren't: they say their last word in that half second.
- The playback checks play made-up recordings to their ends. `library-survey.yml`'s parts `played_13` to `played_18`
  record a dozen of the Archive's as a branch's preview plays them, half from their start and half tuned in to partway,
  in the six browsers `played_1` to `played_6` use, and find the last second heard of each (`research/kotw/played.js
  --others`).

## Levels

Each file plays from its level entry (`catalog/levels.json`, frozen into each week's snapshot), where it has one:

- It starts past any silence at its head, keeping 0.3 s of it, and the schedule gives it its true length less the
  silence at its tail.
- Its gain brings it toward −20 LUFS, turning down as far as needed and turning up until its true peak would pass
  −1 dBTP by 6 dB.
- Before the gain, a high-pass at 20 Hz takes out any DC offset or rumble below hearing. One LibriVox reading sits a
  third of full scale below zero, and the limiter, acting on that offset, made it thump.
- A limiter after the gain takes those peaks, which in a quiet 78 or a reading are mostly clicks and consonants. It
  is the browser's own, set to −2 dBFS (it lets the sharpest clicks about 1.5 dB past that), reacting in 1 ms with
  6 ms of look-ahead and letting go over 100 ms, with its built-in makeup gain taken back out, so it changes nothing
  below its threshold.
- A program in parts (a work's movements, a concert's tracks) has one gain for the whole of it, so its quiet
  movements stay quiet, and is trimmed only at its very start and end, so the pauses between movements stay as
  recorded.
- Direct audio has no limiter, so a file that leans on it takes its second, lower gain there (turning up only as far
  as the volume dial leaves room, since a player's volume stops at 1), as it does with `?limiter=0`.
- On iPhone and iPad, where a page can't set the volume at all, the Volume dial stays at its default, dimmed, and a
  tap says to use the phone's buttons.

## When a recording fails

If a recording won't load after two retries eight seconds apart, or ends more than a minute early, the station fills
the rest of its slot with its own filler (78s and ads, poems, interludes, vault tracks, songs, or on 840 its breaks'
commercials and announcements) instead of the interval signal, skipping any filler that won't load either.

If the whole Archive is out of reach (three recordings failing within three minutes, a quick check that can't reach
it, or the device offline), the card says so, the station plays its interval signal, and the radio tries the program
again every 30 seconds. Once that has gone on for a minute, the station's announcer says its name and dial and "We're
experiencing technical difficulties. Please stand by." (its `trouble:` take in `tools/voices/scripts.txt`), and again
every three minutes until the Archive answers (Matt's call of 10 Dec 2026). The take comes from this site, and the
tuned station's is readied in memory a few seconds after it's tuned in, since by the time it's needed the device may
be off the network. A retry that falls due while it's being said waits until it ends.

## Station breaks

- Station breaks are in each station's own recorded voice (`audio/announcements`): a legal ID, with the call letters
  and city of license, at the top of the hour, and a sweeper, with the station's name and frequency, at every other
  break.
- Each break takes the station's recordings of its kind in turn, from the first that fits it, judged by where the
  recording's voice ends rather than by the silence after it.
- The page decodes the recording and adds the station's chime after the voice, when the break has room for all of it,
  into one WAV for the whole break, so the carrier still changes source just once a break. Each break is readied while
  what comes before it plays, the one that opens a week too: the page looks for it among the next week's first pieces
  once it has that week, never asking for a week early to do so (14 Dec 2026).
- A break that isn't ready (tuned in just before it) plays its recording straight from its file, and a station with no
  recording that fits, or one that won't load, plays the chime alone.
- A promo (`docs/schedule.md`) plays the take for the listener's own clock. One with an opener before it or a name
  after it is two recordings joined into one WAV (`annJoin`), readied ahead like any break; not ready when its break
  comes, it gives way to the station's sweeper, logged as such. KOTW's introduction before another town's show, its town
  and its year, is made and gives way the same.
- A station with jingles (`audio/jingles`: its legal IDs over a public-domain record that comes in under the voice and
  rises for the record's last chord) takes its legal IDs in turn at the top of the hour, each as its jingle, or as the
  voice alone for a line too long for its bed or whose jingle awaits approval. A jingle needs its whole length to fit
  the break, and no chime follows it.

## The soft legal ID

From the week of 7 December, a program of music on KTPA or Nocturne that runs through the top of the hour has the
legal ID read over it at :00 instead of stopping for it (`docs/schedule.md`).

- The take is one of the station's two plain legal IDs, in turn, the voice alone: never the third with its slogan, and
  never a jingle, whose bed would be music over music.
- Through Web Audio (desktops and Android) the voice is mixed into the program, which dips 10 dB under it from the
  take's start until its voice ends, then comes back up. The take is fetched and decoded in the minute before, and the
  voice and the dip are set on the audio clock eight seconds ahead, so they come on time with the screen locked too.
- On an iPhone, which plays the carrier straight, the voice comes from a player of its own over the music undipped:
  Safari doesn't let a page set a player's volume. The power tap starts that player, as it does the keep-alive, so the
  phone lets it play later with the screen locked.
- Tuned in after :00, the voice joins where it has got to, if a second and a half of it is left. Tuned away, paused or
  switched off, it stops, and the music comes back up.
- Recordings shared under a NoDerivatives license have the ID read over them too: on Nocturne, 205 of its 337 works,
  from 36 of its 83 uploads, are CC BY-NC-ND (`catalog/rights.json`). The audit of 8 Dec 2026 (C7) asked whether a
  station voice mixed over such a recording in the listener's browser makes an adaptation of it. Matt's call, the same
  day, on an entertainment lawyer's informal advice: it doesn't. The ID leaves the recording itself unchanged, and the
  dip and the separate voice make plain that they are two things. Nothing changes for them; the Taper's Section's
  concerts carry no Creative Commons license (each band's taping policy is the term there).
- `tools/check_log.js` reports the soft legal IDs in a debug log: how each played, and any the browser refused or that
  weren't ready in time.

## iPhone and iPad

- The carrier plays directly instead of through Web Audio, because Web Audio stops when the screen locks there.
- iPhone also pauses a station that is still loading when the screen locks. If the silent second player is still
  going, the page starts the station again by itself (up to three tries within 20 seconds); otherwise the station
  waits for play on the lock screen or an unlock.

## The debug log, and switches for testing

- Add `?debug=1` to the address to show an event log at the bottom of the page. It survives reloads and keeps the last
  3,000 lines, enough for a long locked-phone test; Clear empties it, and Copy or Share sends the whole log for a bug
  report.
- The page writes its own failures into it too: an error nothing caught, with the line and function it came from, and
  a promise that failed with nothing to catch it (one that repeats is counted rather than written each time).
- `python3 tools/build.py --debug` also writes `dist/index-debug.html`, which shows the log without the address
  change, for phones.
- `?audio=direct` or `?audio=webaudio` forces either audio path for testing, `?keepalive=0` turns the silent second
  player off, and `?limiter=0` turns the limiter off (with the lower gains). With `?audio=direct` a computer reads the
  soft legal ID as an iPhone does, from a player of its own over the music undipped.
- `?softid=1` puts the soft legal ID in every week, to hear it before its first week, and `?softid=0` keeps it out of
  every week, to hear the ID in the track break as before. Either way this page's KTPA and Nocturne then run on a
  schedule of their own, not everyone else's.
- `?debug=1&days=n` plays the schedule n days on, to hear a later week before it airs, and
  `?debug=1&at=<time>` plays it from that moment, within 60 days either way.
- `?selftest=1` measures the limiter, the high-pass and the fades in the browser at hand and copies the results.
