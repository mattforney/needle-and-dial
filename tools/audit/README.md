# Audit tools

The measurements behind the code audit of 2 Dec 2026, kept so that each later audit starts from the same ones and can compare. None of them changes anything. The checks that can run on every push already do, in CI: the test suites, Gate C (with axe-core), the screen tests and the site check. These go further, and some need a person to judge what they print.

Build first (`python3 tools/build.py`) and `npm install`. The browser scripts need Google Chrome (`CHROME_PATH` if it is elsewhere), and they answer the Archive offline, so no run needs the network or touches the Archive.

| Script | What it does | 2 Dec 2026 |
|---|---|---|
| `axe.js` | axe-core's WCAG 2.2 A and AA rules and best practices on a desktop and a phone, light and dark, off and playing. It lists every violation with examples, and what axe leaves for a person to judge. | 1 rule violated, on 17 controls (C1). Since C1: none |
| `inject.py`, then `inject_tour.js` | The injection test. Every outside string in a copy of the site carries markup that would run if it reached the page as HTML: the page's weeks, each station's records in its own file (`parts/`, since 8 Dec), the Jukebox's records and the announcements. `inject.py` stops if a file the page lists carries none (audit T13: from 8 to 14 Dec it skipped the parts, 28% of the strings, and said nothing). The tour then works through every preset, the dial, and every day and station of the Radio Log. Give the tour a time (`2026-12-24T20:00:00Z`) to see another week. | 6,010 strings; none ran or became an element. 15 Dec: 38,200 strings, 32,744 of them in the 23 week and station files the page lists |
| `schedule.js` | Builds every station's schedule for each week a built page carries, under six time zones and two locales, compares them, and times the engine. Point it at a page built with later weeks to cover them. | 5 weeks, 119,614 segments, alike everywhere |
| `perf.js` | What the page downloads, how soon it is usable, its memory, and the processor it takes off and playing, on a desktop and phone-class (4× slower), then where idle time goes. `--profile` adds the busiest functions. | 203 KB; usable in 0.40 s, 1.14 s phone-class; idle off, 6 to 7% of a core (P1) |
| `catalog_scan.py` | Every catalog's text for characters decoded wrongly, overlong lines and files listed twice. 6925's station names spelled more than one way, with dates left in, or that are only numbers; its card lines without a year or frequency. | 16 decoded wrongly; 56 of 6925's stations spelled more than one way |
| `../lint.js` (was `lint.sh`) | ESLint's recommended rules over the page's script and the Node tools, and Ruff's pyflakes and bugbear rules over the Python. Since audit T5 it lints every JavaScript and Python file, from the settings at the repository's root (`eslint.config.mjs`, `ruff.toml`), and CI runs it. | The page, clean but for a build-time constant; the tools, 18 notes; the Python, 20 |
| `lib.js` | What the browser scripts share: a server for the site that answers as GitHub Pages does, Chrome, and the offline Archive | |

```
node tools/audit/axe.js
python3 tools/audit/inject.py && node tools/audit/inject_tour.js
node tools/audit/schedule.js
node tools/audit/perf.js
python3 tools/audit/catalog_scan.py
node tools/lint.js                     # in CI since audit T5 (npm ci, and Ruff from requirements/lint.txt)
python3 tools/screen.py                # the screened catalogs against their private word lists (see the main README)
```

Not scripted: the W3C's Nu HTML checker (`npx vnu-jar` gives the jar's path; run `java -jar <path> --format json dist/index.html`), the searches for secrets and personal data, and the reading of workflow runs. The audit document says how each was done.
