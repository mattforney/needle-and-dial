# Contributing

Needle & Dial is a noncommercial hobby project that one person, Matt, runs, so an answer can take a while. Help with the
code is welcome.

## Something wrong on the air

Reporting it takes none of what follows.

- **A broken recording, a wrong title, or something that shouldn't play:** press Report by email on the radio's card
  while it plays, or [file a report here](https://github.com/mattforney/needle-and-dial/issues/new?template=report.yml).
- **A recording you hold the rights to:** write to takedown@needleanddial.com.
- **A security problem:** please keep it out of the public issues. [SECURITY.md](.github/SECURITY.md) says where to send it.

## What's welcome

- Fixes: a bug, a phone or browser the radio misbehaves in (its debug log helps: [docs/playback.md](docs/playback.md)),
  or anything a keyboard or a screen reader can't reach.
- Tests, and corrections to the docs.
- Anything bigger, or a change to how the site looks or works: please
  [open an issue](https://github.com/mattforney/needle-and-dial/issues/new) first, so your work doesn't go to waste.

What's on the air is Matt's to decide: the stations, what each plays and when, and what's kept off. So are the announcers,
the jingles and the news. Ideas for them are welcome, in an issue or at info@needleanddial.com, but please don't send
recordings, or a pull request that changes `audio/`, `news/`, `catalog/` or `snapshots/`.

## Making a change

1. Fork the repository and start a branch from `main`.
2. Build the site and listen to it. The README's [Build and test](README.md#build-and-test) says what you need installed.

   ```
   npm ci
   python3 tools/build.py
   python3 -m http.server -d dist    # then open http://localhost:8000/
   ```

3. Run the checks: `npm test`, or `npm run ci` for those that need Chrome too. They take about 6 and 15 minutes.
4. Start any new source file with the license line, as the others do: `// SPDX-License-Identifier: MPL-2.0`, with `#` for
   `//` in Python. The lint looks for it.
5. Open a pull request, one change in each, that says what it does and how you tried it. Its checks wait until Matt
   approves the run, so they won't start at once.

## The license

What you send comes in under the license of the files it changes, the [Mozilla Public License 2.0](LICENSE), and by sending
it you say you have the right to give it, as
[GitHub's terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#6-contributions-under-repository-license)
have it. The copyright in it stays yours. [LICENSING.md](LICENSING.md) lists what the license doesn't cover, and what to
change before publishing a copy of your own.
