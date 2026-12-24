# What the license covers

Needle & Dial's code is open source, under the [Mozilla Public License 2.0](LICENSE) (MPL):

> This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0. If a copy of the MPL was not
> distributed with this file, You can obtain one at https://mozilla.org/MPL/2.0/.

That notice applies to every file in this repository but those listed below, whether or not the file carries it. Source
files do, in its short form: `SPDX-License-Identifier: MPL-2.0`.

Copyright (c) 2026 mattforney (https://github.com/mattforney).

In short, anyone may use the code, change it and share it, for any purpose. Whoever publishes a changed copy, a website
included, has to offer their version of these files under the same license and say where to get it. Files they add of
their own can stay closed. The [license](LICENSE) is what counts, not this summary; Mozilla answers
[common questions](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) about it.

## What it doesn't cover

| What | Where | Its terms |
|---|---|---|
| The announcers' recordings, the jingles and the newscasts' opens and closes | `audio/` | All rights reserved, but for testing (below). The music under the jingles and the opens is in the public domain, and stays so: each `manifest.json` names the recording |
| The news: its copy and its recordings | `news/`, and the `news-audio` branch | All rights reserved, but for testing (below) |
| The name Needle & Dial, its logo, and the stations' names, call letters and pictures | `icons/`, and wherever they appear | Not licensed: a copy needs its own (below) |
| What others wrote: the titles, credits, descriptions and other details of recordings, saved from the Internet Archive, the Library of Congress, NASA and other sources | In `catalog/`, `snapshots/` and `research/` | Its owners'. The MPL covers what this project added: which recordings, in what order, the notes and the code |
| The page's typefaces | `fonts/` | The SIL Open Font License, a copy beside each |
| The recordings the stations play | Not here: they stream from the Internet Archive | Their uploaders' and rights holders'. `catalog/rights.json` lists those under a Creative Commons license |
| The packages the tools use | Not here: `package.json` and `requirements/` name them | Each its own |

**For testing.** You may copy the files in `audio/` and `news/`, unchanged, as far as it takes to build and test the site
on your own machine or in your fork on GitHub, and to suggest a change here. Please don't publish them anywhere else.

## Publishing a copy of your own

You're welcome to, with a name and a voice of its own:

1. Take out `audio/` and `news/`, and empty the list of days in `catalog/news.json` (`"d": {}`). The site builds without
   them, and its stations then mark their breaks with chimes. The schedule checks look for an announcer on every
   station, so they fail until you record your own (`tools/voices/`).
2. Change the name and the pictures: `src/index.template.html`, `tools/site_pages.py`, `src/stations.json` and `icons/`.
3. Change the addresses, so that your listeners' reports and takedown requests reach you: the site's in `src/site.json`,
   the mail addresses in `src/page/15-report.js`, `src/index.template.html`, `tools/site_pages.py` and
   `.github/SECURITY.md`, and the repository's wherever `mattforney/needle-and-dial` appears. The Internet Archive reads
   that last one, in the tools' requests, to know whose they are.
4. Keep the license lines, and link to your own source where the page names this repository.
