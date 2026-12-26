# Review pages

The pages Matt listens to before a station's voice, takes or jingles go on the air (audit M1, 3 Dec 2026). Each is
one HTML file with its data inline and its MP3s beside it, written to a folder outside the repository, to be
published as an artifact or opened from a local server (a page opened as a file can't load its MP3s in every
browser). Nothing here writes into the repository.

| Page | Built from | Command |
|---|---|---|
| Voice audition: every voice reads the station's draft lines; cast one, mark lines to change | A render of `voices.yml` (the `voice-audition` branch) | `python3 tools/review/build.py audition RENDER_DIR OUT_DIR --station numbers` |
| Takes to approve: the cast voice's recording of every line, levelled for the air | A recording of `voice-package.yml` (the `voice-package` branch) | `python3 tools/review/build.py takes RECORDING_DIR OUT_DIR --station numbers` |
| Promo takes: every station's promos, openers and names, a timed line's four zones together, with how long a line runs with what joins it | A recording of `voice-package.yml` (the `voice-package` branch) | `python3 tools/review/build.py promos RECORDING_DIR OUT_DIR --preset blocks` |
| Please-stand-by takes: every station's `trouble:` line, on the same page (its preset names the kinds of line it shows) | A recording of `voice-package.yml` (the `voice-package` branch) | `python3 tools/review/build.py promos RECORDING_DIR OUT_DIR --preset standby` |
| Introductions: another town's shows as KOTW introduces them, each town and year joined as the radio joins them, every one heard at least once | A recording of `voice-package.yml` (the `voice-package` branch) | `python3 tools/review/build.py intros RECORDING_DIR OUT_DIR --preset kotw` |
| Jingle beds: records under each station's first legal ID | A run of `tools/jingles/beds.py render` (`beds.yml`, the `bed-audition` branch) | `python3 tools/review/build.py beds RUN_DIR OUT_DIR --preset jukebox` |
| Jingles: each legal ID over the chosen bed, take 1 to compare | `audio/jingles` in the repository | `python3 tools/review/build.py jingles OUT_DIR --preset jukebox` |
| Sounders: each newscast's opens over its sounder, labelled with the time each gives | A run of `tools/jingles/beds.py sounders` (`beds.yml`, the `bed-audition` branch) | `python3 tools/review/build.py sounders RUN_DIR OUT_DIR --preset 840` |
| A week's news: each day's copy and sources, and each piece as it airs, between its 7 o'clock open and close (`sample`: the 10 Dec doc's day; `kotw`: KOTW's newscast and weather alone) | The `news-audio` branch (`news.yml`), fetched with `python3 tools/news/store.py get STORE_DIR` | `python3 tools/review/build.py news STORE_DIR OUT_DIR --preset week --days 2027-01-11..2027-01-17` |
| Station breaks as aired: every take as the page composes a 10 s break, chime or jingle included | `audio/announcements` and the built page (`python3 tools/build.py` first) | `node tools/review/aired.js OUT_DIR [station,station]` |

A branch's files: `git fetch origin voice-audition && git worktree add /tmp/render FETCH_HEAD` (or `git archive
FETCH_HEAD | tar -x -C /tmp/render`). Each of those branches holds only its latest run.

## Wording

A page's wording (its title, the station's line, the lede, the summary it copies out) is in `presets.json`: for the
auditions and takes by station key (`numbers`, `mission`, `jukebox`, and `pilots` for the first audition), for the
beds and jingles by batch (`seven`, `jukebox`, and `pilots` for the first jingles). Built again from the same run,
each page comes out as it was when Matt used it.

A new station's page takes a file of the same shape as its nearest entry: `--copy tools/review/copy-NEWSTATION.json`
(for a takes page, keep `--station` too: it picks the station out of the recording). The templates:

- `audition.html`: one station's audition (6925's and Mission Control's). `audition-jukebox.html` adds the Jukebox's
  year lines; `audition-pilots.html` is the first audition, every pilot station on one page.
- `takes.html`: one station's takes (6925's). `takes-promos.html` is every station's promo takes on one page. `takes-years.html` adds a year line section (the Jukebox's);
  `takes-mission.html` is Mission Control's, its takes between the Quindar tones.
- `beds.html`, `jingles.html`, `aired.html`: any stations, in the order given. `sounders.html`: any newscasts, in the order given. `news.html`: any days of news, the pieces in the order they air; a mark stays with the recording it was made on (each piece's mix is named by its recording), so a piece recorded again comes back unmarked.

`python3 tools/test_review.py` builds every preset from small stand-in runs, and the jingles from the repository, and
CI runs it, so a change to a manifest's shape shows there first.

## Not here

- The private listening page of everything the word screens held (2 and 3 Dec). It was built from the private
  lists and that day's working files, and shows the held titles, so it stays outside the repository; a page drawn
  from `held.json` and the private lists alone would be a new tool.
- Two one-off experiments: the limiter A/B/C on Story Hour (WPGE) and the review of 64 filtered trims on 27 Nov
  (its outcome is in `research/loudness/remeasure/TRIMS.md`).
- The scripts the audit named as never saved are tools now: redrawing a drafted week with one station's catalog is
  `tools/snapshot.py --add` (A4), and the Jukebox's title screen is part of `research/jukebox/catalog.py`, with
  `tools/screen.py` to check the catalogs (S3).
