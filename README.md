# Needle & Dial

Radio stations built from the Internet Archive's audio. Turn a vintage-style dial across AM, FM and shortwave: old-time radio, 78s, live concerts, stories, pirate radio and more. Every station runs on a shared weekly schedule, so everyone tuned to a station hears the same moment.

Prototype. Not affiliated with the Internet Archive. Station call letters are fictional.

## Docs

This README says what the project is and how to build and test it. How each part works, and what to do when it goes
wrong, are in `docs/` (audit M3):

| Doc | What it covers |
|---|---|
| [`docs/runbook.md`](docs/runbook.md) | When the live site goes wrong: roll back a bad build, redraw a week, when the weekend's job fails, act on a takedown or a report (audit O5) |
| [`docs/adding-a-station.md`](docs/adding-a-station.md) | Adding a station, as a checklist, from its call letters to the Monday it airs |
| [`docs/schedule.md`](docs/schedule.md) | How the schedule works: the rules every station's week keeps, as a list |
| [`docs/playback.md`](docs/playback.md) | How playback works: starting up, the carrier, keeping time, levels, station breaks, iPhone, and the debug log and switches for testing |
| [`docs/weekly.md`](docs/weekly.md) | Every Saturday: the Archive check, the measuring and next week's snapshot, and how a week's schedule is frozen |
| [`docs/screens.md`](docs/screens.md) | The word screens on four catalogs: the private lists, the builders, the check, and screening a branch in a Codespace |
| [`docs/workflows.md`](docs/workflows.md) | The workflows and their token, the jobs started by hand, and branch previews on the site (audit O2) |

## What's here

| Path | What it is |
|---|---|
| `docs/` | How each part works and what to do when it goes wrong (above) |
| `src/index.template.html` | The app's page: interface and audio. `tools/build.py` writes the schedule engine, the station table and the page's own script into it, so the built page is still one file |
| `src/page/` | The page's own script, in parts by concern (audit M9): the debug log, the weeks and their files, the dial's memory, the clock, the cards' words, the station's sounds, the soft legal ID, the carrier, the outage, the tick and the sleep timer, the lock screen, the dial, the controls, the presets, the Report link, the rendering, the Radio Log, the events, the self-test and the start. The build joins them in their names' order where the template says `__PAGE__` (`ndlib.page_source`; `tools/page_source.js` for the tools), each without its first line, which names it |
| `src/engine.js` | The schedule engine: each station's week, the same for every listener, built from the week's catalog snapshot. Its parts, by concern, are `src/engine/*.js` (the basics and every feature's first week, station breaks and promos, the catalog, Christmas and the blocks, the rotation, Mission Control's feed, the weeks and the scheduler), one script joined in their names' order: the page carries them so joined, and the tools load them so with `require('../src/engine.js')` (audits M2, M7). A function named in the docs as in `src/engine.js` is in one of its parts |
| `src/stations.json` | The stations (one a line) and the schedule's settings, each with a note: the weeks' start, the load gap, the station break and its first week, 6925's crate, the old-time radio stations' crates, Story Hour's crate, and the first weeks of the stations that start later. The engine and the Python tools (`tools/ndlib.py`) both read it, so each is set in one place |
| `catalog/` | One JSON file per station, listing the Archive items it plays |
| `src/site.json` | The site's address, and whether search engines may list it: `true` from the launch on 1 January 2027, so the live page and the site's pages may be listed, while a branch preview and a debug copy carry a noindex tag (audit C5) |
| `icons/` | The site's icon (`icon.svg`; `favicon.ico` and `apple-touch-icon.png` drawn from it) and the picture a shared link shows (`og.png`), drawn in Chrome by `tools/icons.js` |
| `tools/build.py` | Builds `dist/index.html` and, beside it in `dist/weeks/`, this week's snapshot and any later drafts, a file each named by its content, holding what the stations share, and in `dist/parts/` each station's records, a file of their own, with each item's levels packed as a list (`tools/pack_levels.js`): the page fetches them as it starts and plays each station once its own file is in, a later week only once the clock or the Radio Log needs it (audits A3, P5; `tools/page_weeks.js` puts a week back together for the checks); plus `dist/catalog.json` (the catalog as it stands) and `dist/version.json` (the build, which an open page checks every hour and loads when it's newer) |
| `tools/ci.js` | Everything CI runs, in CI's order, as one list: `npm run ci` runs it, and CI runs `npm run ci` (audit T7), so a pass here is a pass there; `npm test` runs it without the three checks that need Chrome |
| `tools/lint.js` | ESLint's recommended rules over every JavaScript file and the page's own script (`eslint.config.mjs`), and Ruff's pyflakes and bugbear rules over the Python (`ruff.toml`): both must be clean (audit T5) |
| `tools/promos.py` | When each station's promos may air in a week, from its snapshot (`python3 tools/promos.py 2027-01-04` prints a week's); `tools/build.py` puts them in each week's file, and `tools/test_promos.py` checks them, and that every line and name they can ask for is recorded |
| `tools/test_engine.js` | Audits each week of schedule for every station: no gaps or overlaps, the legal ID at every top of the hour, programs on the minutes their station's clock allows, nothing running through the hour except long-form programs, nothing faded, week boundaries intact |
| `tools/measure_list.py` | The files a measuring run works through, for each library (the catalog as it stands, 6925's and the Jukebox's whole libraries, the holiday programs, the old-time radio stations' whole libraries), for `.github/workflows/measure.yml`, the one measuring workflow (audit M4); `node tools/loudness_survey.js plan` says how many are left and on how many machines |
| `tools/archive_check.js` | The weekly Archive check: confirms every catalog file still exists, still downloads, hasn't turned stream-only, keeps its length and is still the file that was measured (`tools/test_archive_check.js` tests it offline) |
| `tools/rights.py` | Looks up every catalog item's license and creator on the Archive and writes `catalog/rights.json`: the items under a Creative Commons license (CC0 aside), whose cards name the license, with a link to it, and credit the creator. The weekly Archive check runs it, and so does any branch that changes it (`rights.yml`); `tools/test_rights.py` tests it offline |
| `tools/site_check.py` | Reads the live page and the snapshots on main and says whether next week's schedule is drafted and published (`tools/test_site_check.py` tests it) |
| `tools/pages.py` | Branch previews on the site (audit O2): names a branch's folder under `preview/`, and carries the previews of branches still on GitHub into each publish (`tools/test_pages.py` tests it; see `docs/workflows.md`) |
| `tools/check_log.js` | Checks a phone's debug log against the locked-phone half of Gate B: every program change and how long it took, every stop and how long the sound was gone, heartbeat gaps, and a verdict; with verdicts too on record timing and on the station breaks (what each played, and any the page couldn't ready in time) (`tools/test_check_log.js` tests it) |
| `snapshots/` | The frozen catalog each schedule week uses, one file per Monday it starts (`tools/snapshot.py` drafts them; `tools/test_snapshot.py` tests it), and in `pins/` each week's pin: a hash of every station's week, which CI holds the engine to (`tools/pins.js`). An old-time radio station's week is a crate of its episodes that starts each series where the week before left it, and Story Hour's a crate of its stories that starts with those the week before didn't play, both of which `tools/left_off.js` finds by playing that week as the page does |
| `catalog/review/stream-only.json` | Stream-only Archive items you've approved to keep, each with a one-line reason |
| `catalog/measurements.json` | Each catalog file's loudness, true peak, silence at each end and true length, measured once by `tools/loudness_survey.js` (the weekly Archive check adds new and changed files), a file a line, and the SHA-1 of the file it measured |
| `catalog/levels.json` | Per-file levels: a gain toward −20 LUFS (and, for a file that leans on the limiter, a lower one for when it's off) and the silence to cut from each end, from `tools/levels.js` and the measurements |
| `tools/limiter_check.js` | Runs chosen files through Chrome's own limiter, offline, at the page's settings and a few others: how much of each it works on, how far it lets peaks out, what it costs in loudness. The run happens on GitHub's servers; the 27 Nov check of the 50 files that lean on it most is in `research/loudness/limiter/` |
| `catalog/review/held.json` | Files kept off the air by hand (a damaged file, an upheld report), each with a reason; every snapshot holds them out |
| `tools/test_playback.js` | Plays the built page in headless Chrome across record changes, with the screen "locked" and a browser that is strict about background audio; and checks the page against damaged saved settings, a title with markup in it, its own failures, and its weeks or the Jukebox's records failing to load. `ND_BROWSER=firefox` or `webkit` runs it in that engine |
| `.github/ISSUE_TEMPLATE/report.yml` | The repository's report form, for anyone with a GitHub account; the Report link on the radio's card writes an email to reports@ instead (`tools/test_report_form.js` checks the form against GitHub's form schema, and the lines the email fills in) |
| `tools/callsigns.py` | Checks every station's call letters against the FCC's records of US broadcast stations (AM, FM, low-power FM, full-power, Class A and low-power TV), so the footer's "call letters are fictional" stays true; the Call-sign check workflow runs it on the 3rd of each month, and `--extra` checks candidates for a rename |
| `tools/voices/` | The stations' announcements: `scripts.txt` (each station's legal IDs and sweepers, and the rules they keep to), `package.py` (records them in each station's Kokoro voice on GitHub's servers, levelled to −20 LUFS, keeping approved takes while their text stands), `audition.py` (the voice audition) and `model.py` (Kokoro's model at a pinned commit, through the kokoro release `requirements/voices.txt` pins; each take records both, audit D2) |
| `audio/announcements/` | The approved takes, one MP3 per line, and `manifest.json`: each line's text, file, length, where its voice starts and ends, and the day it was approved. `tools/build.py` puts the approved ones on the page and in `dist/audio/` |
| `tools/jingles/` | The jingle beds. `beds.py search` finds public-domain music on the Archive for each station; `render` mixes the candidates in `picks.json` under the station's first legal ID for an audition; `jingles` mixes each station's legal IDs over the bed picked in `jingles.json`. The Jingle beds workflow runs it on GitHub's servers (archive.org is out of reach elsewhere) and pushes what it made to the `bed-audition` branch |
| `audio/jingles/` | The jingles, one MP3 per legal ID, and `manifest.json`: the bed (the record, its rights, how it sits under the voice), each jingle's text, length, where its voice starts and ends, and the day it was approved. `tools/build.py` puts the approved ones on the page and in `dist/audio/` |
| `tools/analyze.js` | Lists every media URL in the catalog (`dist/urls.txt`) and prints break statistics |
| `tools/audit/` | The code audit's measurements, for later audits to repeat: axe-core in full, the injection test, schedules across time zones, the page's cost in Chrome, catalog text, lint (see its README) |
| `tools/review/` | The pages Matt reviews before a voice, takes or jingles go on the air: voice auditions, takes to approve, jingle beds, jingles and station breaks as aired; see its README |
| `tools/screen.py` | Checks the four catalogs built with a word screen (6925, the Jukebox, the Gramophone, the commercials) against their private lists; see `docs/screens.md` |
| `research/prototype/` | How the first stations' catalogs were made on 25 Nov, in the browser, and which were screened |
| `requirements/` | The Python packages GitHub's runners install, each `.txt` a lock compiled from its `.in` with every file pinned by hash |
| `tools/hashcheck.py` | Prints a size and hash for each station catalog |
| `research/ia-survey/` | The survey of Internet Archive audio that future stations draw on |
| `research/library/` | The library survey (4 Dec): what the Archive holds to add to the original ten stations, from the sources each plays now, for Matt to pick from: `survey.py`, run on GitHub's servers (`library-survey.yml`), writes a summary (`<part>.md`) and the data (`<part>.json.gz`) for each part; `candidates.py` sorts it into what could go on each station (`candidates.md`, `candidates.json.gz`), and `build.py` makes Matt's picks of 5 Dec into catalogs: the Christmas programming's additions (`christmas`), the Gramophone's records, Free Form's albums, the Taper's Section's concerts and Nocturne's Chopin (`gramophone freeform tapers nocturne`), every episode of the old-time radio series he picked (`otr`), with series from other uploads where `more.json` names them (Rocket's science fiction and its hour of science), each added to its station's catalog as it stands, and Story Hour's every category, one reading of each story by the measuring (`storytime`), with the word list or, as CI runs it, `--no-screen` and the holds recorded |
| `research/archive.py` | The Archive requests every survey and lookup script makes, in one place (audit M4): each retried on what passes (a timeout, a dropped connection, 429 and 5xx, as long as a Retry-After asks) and not on any other error, the scrape API's cursor loop and the advanced search; each script names itself in its user agent. `tools/test_archive_lib.py` tests it offline |
| `research/experiments/` | The workflows of November's one-off experiments (the remeasure, the trim and limiter clips, Safari and the CBS ad), kept as a record when their branches went on 4 Dec: the branches held 99 MB of audio clips, three quarters of the repository (audit P2). What else they held is beside the notes that use it |
| `research/scrub.py` | Takes e-mail addresses out of the Archive metadata the research scripts save: an uploader becomes a hash of the address, any other address `[address]` (audit S2). The surveys call it; run it on a file to scrub one already saved |
| `research/numbers/` | 6925's library: `survey.py` and `details.py` (what the Archive holds of numbers stations, shortwave pirates and the 1960s offshore stations, run on GitHub's servers), `airchecks.py` (the station, frequency, mode and time in a recording's name) `stations.json` (each station's name and the spellings listeners give it, and the pairs of names kept apart) and `curate.py`, which writes `catalog/numbers.json` and `curate.md`, the list for review: what's in, what's held and what Matt has cleared (`held.json`), and why the rest was left out. Its slur screen reads a private term list kept outside the repository (`~/screen/6925.txt`, or `ND_SCREEN`); without one it stops, unless run with `--no-screen`, and `curate.md` says whether it was screened |

## Build and test

Needs Python 3.12 and Node 20.19 or later. The playback test and Gate C also need Google Chrome, and they, the report form check and the lint need `npm ci` (the dev packages: `playwright-core`, `pngjs`, `yaml`, `axe-core`, which Gate C runs over the page, and ESLint with its two config packages). The lint also needs Ruff, at the version `requirements/lint.txt` pins.

```
npm run ci                   # everything CI runs, as CI runs it (tools/ci.js); npm test, the same without the checks that need Chrome
node tools/ci.js --from Playback  # from the first check whose name holds that word
node tools/lint.js           # ESLint and Ruff; Ruff is the version requirements/lint.txt pins (python3 -m pip install --require-hashes -r requirements/lint.txt)
python3 tools/build.py       # writes dist/index.html, dist/catalog.json, dist/version.json and the approved announcements and jingles in dist/audio/
python3 tools/build.py --preview  # also dist/preview.html: catalog/levels.json as it stands, on every week, with a limiter switch
node tools/test_engine.js    # schedule checks; exits non-zero if any fail
node tools/test_archive_check.js  # the Archive check's logic, against a fake archive.org
python3 tools/test_snapshot.py    # the snapshot tool
python3 tools/test_next_week.py   # next week drafted in a scratch copy, as the weekend job will, then built and its schedule checked (audit T9)
node tools/test_check_log.js      # the log checker
node tools/check_log.js log.txt   # check a phone's debug log (Share or Copy from ?debug=1, pasted through a chat app is fine) against Gate B; the screen may wake for up to a minute (--wake) without ending the run
node tools/test_levels.js         # the rules for per-file levels
node tools/limiter_check.js selftest  # the limiter check, on synthetic recordings (needs ffmpeg and Chrome)
node tools/test_report_form.js    # the Report link's issue form
node tools/test_playback.js  # playback checks in headless Chrome (set CHROME_PATH if Chrome is elsewhere)
node tools/gate_c.js         # Gate C: keyboard, screen reader and axe-core checks in headless Chrome
python3 tools/test_screens.py     # the catalog builders stop when their private slur screen is missing
python3 tools/test_privacy.py     # no e-mail address in the repository (research/scrub.py replaces any)
python3 tools/test_repo.py        # the repository stays small: audio only in audio/, no file over 5 MB but the measurements (audit P2)
python3 tools/test_rights.py      # licenses and credits: the lookup's rules, and catalog/rights.json against the catalogs and the page
python3 tools/test_archive_lib.py # the Archive requests every survey and lookup script makes (research/archive.py), against a fake Archive
python3 tools/test_page_data.py   # what the build writes into the page's scripts: no '<' in its data, read back as it went in
python3 tools/test_review.py      # the review pages (tools/review/) build from stand-in runs
python3 tools/test_voice_model.py # the voice model's commit and kokoro's release are pinned, and every take on the air records them
python3 tools/test_builders.py    # the catalog builders make what is committed; 6925's name parser, its rules, one name a station, no show twice
python3 tools/test_site_check.py  # the live-site check, against saved pages
python3 tools/test_pages.py       # branch previews: their folders' names, and which a publish keeps
python3 tools/site_check.py       # is next week's schedule on the live site?
python3 tools/screen.py           # the screened catalogs against their private word lists (needs the lists)
ND_ONLY='lock time' node tools/test_playback.js  # just the checks whose names match
```

The build gives every page a content security policy, in a meta tag right after its charset (GitHub Pages can't send one as a header): scripts and styles run only as the build wrote them, each named by its SHA-256, sound and requests go only to the site itself and archive.org (whose downloads come from its `*.us.archive.org` servers), and nothing else loads: no other site's script, no inline handler, no plugin, no form. A change made to a built page by hand is refused, so rebuild instead. `tools/test_engine.js` checks the policy, and the playback test and Gate C fail on anything it refuses.

`npm run ci` runs them all, as CI does. To listen, serve the build as the site does, `python3 -m http.server -d dist`, and open http://localhost:8000/; the programs stream straight from archive.org. The page fetches its weeks from beside it (`dist/weeks/`), which a browser won't do for a page opened as a file: a line at the top says so. Levels reach the air only with a new week's snapshot, so to hear `catalog/levels.json` before then, open `dist/preview.html` in Chrome or Firefox on a computer: it plays this week's schedule with the levels applied, and its banner switches the limiter on and off and says what it is doing. To check the audio chain in another browser, open the site with `?selftest=1`: it measures the limiter, the high-pass and the fades in that browser and copies the results (the "Self-test in other browsers" workflow runs it in Firefox and WebKit). The playback checks run in Firefox and in WebKit on a Mac too, every night ("Playback in other browsers", audit T4), with `ND_BROWSER=firefox` or `webkit` choosing the engine, and in Chrome at four moments of the week ahead, the week's turn among them ("Playback through the week", `ND_DAYS`, audit T12); the few parts that read Chrome's own tools run only in Chrome, and what can't pass in an engine is listed in the test with why (`KNOWN`). To hear a later week before it airs, add `?debug=1&days=n`: the radio plays the schedule n days on. GitHub Actions runs the same build and checks on every push, and publishes `main` to <https://needleanddial.com/> (through the `gh-pages` branch) once they pass. To hear a branch on the site before it's merged, give its pull request the label `preview` (`docs/workflows.md`).

## Roadmap

Where each part stands, as of 7 December 2026.

1. **Foundations** (done, 25–26 Nov 2026): this repo, hosting, a catalog per station frozen weekly in `snapshots/`, a weekly check of every Archive file, and a code audit every week (Tuesdays from 8 Dec, Monday afternoons from 14 Dec).
2. **On-air fixes** (done, 26–27 Nov): playback with the phone locked, programs on the hour, legal IDs at the top of the hour, a full program guide, loudness matched across recordings; Eastern time with daylight saving from 7 Dec.
3. **Sound and look** (done, 30 Nov to 7 Dec): a new interface, recorded announcers and jingles, a shortwave band, and three new stations: Mission Control, the Jukebox (the National Jukebox's records) and 6925 (numbers and pirates).
4. **Programming** (from the week of 4 Jan 2027): spoken word scheduled as a station would schedule it (Matt, 5 Dec): each series on the night of the week it first aired, weekend marathons of one series, Story Hour's evenings by kind of story with a writer of the week and poems between the stories, and the Gramophone's Sunday-morning hour of sacred records, from 10 Jan. Since 5 Dec each old-time radio series plays in air-date order, from where the week before left it. From 14 Dec, promos in the station breaks name what's coming, the Christmas programs first.
5. **Going public** (the beta 14 Dec to 1 Jan; the launch on 1 Jan 2027, Public Domain Day): the About, Updates, Credits and What doesn't air pages (6 Dec); privacy, terms and a takedown note in the About section (3 Dec); the site's own domain, needleanddial.com, and its addresses, info@, reports@ and takedown@ (6 Dec), with the Report link writing to reports@ (7 Dec). At the launch, search engines may list the site. Still to come: a link to donate to the Internet Archive, and social links.
6. **Live and local** (after the launch): the listener's city in station IDs, weather, DJ segments written ahead, and archival news from this date.
7. **Apps** (after the launch): a progressive web app first, then one app for both Google Play and Apple's App Store, with what a page can't do: CarPlay and Android Auto, a clock radio, widgets, voice assistants, program reminders and casting to a speaker.
8. **Later:** AM and FM pirates on a station (or two) of their own. 6925 keeps to shortwave, so the AM and FM pirates its survey found wait for them: WSQT (Direct Action Radio, 90.5 FM) and the Yonkers pirates WKOV and WSEX (AM 1615 and FM, 1970–71).

## Credits

Audio and metadata come from Internet Archive contributors, the Old Time Radio Researchers, LibriVox, the Great 78 Project, the Live Music Archive tapers, Musopen, NASA (Mission Control's mission commentary and programs), the Library of Congress's National Jukebox (the Jukebox's records, from the Archive's copies), the shortwave listeners who recorded pirate radio off the air and shared it (Sealord above all, and Canklecat, Ragnar Daneskjold, the SWLing Post, Blue Max and the rest credited in `research/numbers/curate.md`), the pirates who kept their own shows and shared them (Kracker Radio's archive, Radio Azteca's, Captain Ganja's The Captain's Bags, Kirk Trummel's collections, WKND, WBNY, Northwoods Radio and the maildrop uploads credited there), the collectors of the 1960s offshore stations' tapes, Irdial-Discs (The Conet Project) and the netlabels credited on air. The jingles' beds are public-domain recordings: 78s from the Library of Congress's National Jukebox, the Great 78 Project and other Archive uploads, a Musopen recording, a netlabel release and NASA's Voyager data. Rights notes for each station are in the app's About section, and a recording under a Creative Commons license names its creator and its license on its card, with a link to the license (`catalog/rights.json`).

## License

Proprietary: all rights reserved (`LICENSE`). The repository is public because GitHub Pages needs that on a free account, which lets anyone read it and fork it on GitHub but gives no right to use the code anywhere else. The recordings the stations play aren't in the repository and keep their own terms. An open-source license may come later; until `LICENSE` says so, none applies (audit D4).
