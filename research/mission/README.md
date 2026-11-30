# Mission Control research

The groundwork for the Mission Control station, gathered on 30 November 2026. The Archive can't be reached from
where the station is planned, so the scripts run on GitHub's servers (push workflows on the mission-control branch)
and commit what they find.

| File | What it is |
|---|---|
| `survey.py` | Every item in the Archive's NASA Audio collection (and NASA radio series held elsewhere): its playable MP3 files and their lengths. Workflow: `mission-survey.yml` |
| `survey.json`, `survey.md` | Its results, and the summary by kind of item |
| `silence.json` | Dead air in ten sample commentary tapes: stretches under -45 dBFS of 20 s or more (there were none; the tapes carry hiss throughout) |
| `feed.py` | Fetches NASA's tape log and lists the text files (tape logs, PAO transcripts) each mission item carries. Workflow: `mission-feed.yml` |
| `tapelog_djvu.txt` | NASA's audio archive tape log, as the Archive's OCR read it: every tape's mission, description, and mission elapsed time at its start and end |
| `texts.json` | The text files each mission item carries |
| `tapelog.py` | Parses the tape log and matches each Apollo mission's Mission Commentary tapes to the Archive's files |
| `commentary.json` | Its result: each mission's commentary tapes, in order, with their mission elapsed times and files |
| `tracks.py`, `tracks.json` | Apollo 13's tracks, and samples of other tapes: speech by WebRTC's voice-activity detector, and the pure tones each holds (the Quindar tones show whether a file plays at the right speed). Workflow: `mission-tracks.yml` |

What it shows:

- Mission Commentary is NASA's public-affairs feed: the Public Affairs Officer's commentary ("This is Apollo
  Control...") with the air-to-ground, the feed NASA supplied to radio and television.
- About 1,100 hours of it is on the Archive for Apollo 8 to 17. Apollo 8, 10, 11, 12, 14 and 17 are complete or
  missing one to three tapes; 9, 15 and 16 are partial; Apollo 7 has none. Apollo 13's 22 tapes are seven-track
  tapes stored as one file per track, and which track carries the commentary (and whether the files play at the
  right speed: each track file runs about 6.6 hours for a tape that covers 3 to 6 hours of the mission) is still
  to be checked.
- NASA's tapes already leave out most of the quiet. Apollo 11's 34 tapes hold 100 hours of audio for a mission of
  195 hours, and the cuts are mostly the crew's rest periods: tape 158-AAA covers mission elapsed time 10:16 to
  23:51 in 3.2 hours of audio.
- Programs to go between tapes: 49 NASA highlight reels of 10 minutes or more (45 hours: Mercury, Gemini, each
  Apollo mission, Skylab, ASTP and about 30 Shuttle missions, most of those an hour long), about 25 reels of NASA's
  own radio programs (NASA Special Report and The Space Story, about 15 hours once the duplicate versions are set
  aside), press conferences, and Apollo 11's onboard recordings.
- Rights: NASA's recordings are US-government works; the Apollo 11 item carries the Public Domain Mark. Not NASA's,
  and left out: the Apollo 13 parody, a novelty record, and a modern podcast.

A first try at measuring how much of each tape is talk (`talk.json`, since removed) compared each second's level
with the file's noise floor. It undercounted talk badly on noisy tapes, where speech sits only a few dB above the
hiss (it scored a produced NASA radio program as 0% talk), so its numbers weren't used. Finding the pauses for
station breaks needs a proper speech detector, which comes with the build.

From the track check (`tracks.json`):

- Apollo 11's tapes play at the right speed: their Quindar tones sit at 2,480 and 2,530 Hz (to the nearest 10 Hz).
- They carry strong 60 Hz mains hum: in 160-AAA and 180-AAA it makes up most of the sound in about 80% of
  tenth-of-a-second frames. A high-pass filter around 150 Hz takes it out; the page could apply one on desktop and
  Android, but on iPhone, where it plays files straight, the hum would stay. Phone speakers barely reproduce 60 Hz;
  headphones do.
- Apollo 13's seven-track tapes don't follow one layout: on 405-AAA, track 4 is a 1 kHz control tone, tracks 2 and
  7 are near silent, and no track shows the Quindar tones where they belong (track 6 has a tone near 1,720 Hz,
  which would fit the tones played at about two-thirds speed). Finding the commentary track needs a listen.
- WebRTC's detector hears hum and tones as speech (it scored 180-AAA, mostly hum, at 100% and the 1 kHz tone track
  at 95%), so the break finder needs the hum filtered out first, or a detector that copes with noise.

