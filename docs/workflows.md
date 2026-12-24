# Workflows and the token

## The token

- Every workflow's token can only read by default. In each, the jobs that touch outside input (the Archive, the
  Library of Congress, ffmpeg on their files, packages from PyPI) run with that read-only token and no stored
  credentials, and upload what they make.
- One small last job writes it to the repository, usually through `.github/workflows/save-results.yml`, which commits
  only the files the workflow names, after checking that its JSON parses.
- Actions are pinned to commit hashes (the release each one follows is noted beside it), and the Python packages CI and
  the voice, jingle-bed, Mission Control and listening jobs install come from lock files in `requirements/`, every file
  pinned by hash. To change those, edit the `.in` file and push it: the Lock the Python packages workflow compiles the
  `.txt` locks on a runner, checks that each installs, and commits them to that branch.
- A ruleset on `main` (Settings, Rules, Rulesets) blocks force pushes and deletion. Another keeps the `news-audio` branch,
  which holds the newscasts' recordings, from being deleted.

## Pull requests from forks

The code is open source, so a pull request can come from anyone, with changes to the workflows themselves in it.

- None of its runs starts until Matt approves it (Settings, Actions, General, "Require approval for all external
  contributors", since 24 Dec 2026). Look at what it changes in `.github/` and `tools/` before approving.
- A run that starts has a token that can only read, and there are no stored secrets for it to find: the workflows use
  none.
- It gets no preview and records no news, and its runs share no group with this repository's, so they can't cancel a
  preview or a recording that's waiting (`preview.yml`, `news.yml`).
- Keep it so in a new workflow: a job that writes, or a group that runs share, first checks that a pull request's branch is
  this repository's own (`github.event.pull_request.head.repo.full_name == github.repository`), and none starts on
  `pull_request_target`, which hands a stranger's pull request a token that writes.
- In the fork itself, CI checks a push to `main` but doesn't publish it, or the fork's site would call itself
  needleanddial.com (`ci.yml`, publish).

## Jobs started by hand

The one-off jobs start only by hand: Actions, the workflow, then Run workflow, choosing the branch it should commit
to. They are each station's survey and details, the measuring (one workflow for every library, Measure a library:
audit M4), the voices, the jingle beds, the news (Record the news, `news.yml`: `docs/news.md`), the browser self-test, the call-sign check between its monthly runs, and
Compare readings (`compare-readings.yml`), which measures the Christmas programming's stories and poems read more
than once and names the cleanest reading of each to keep (`research/christmas/readings.py`); like the licences'
workflow, it also runs on a branch that changes its script. A
push to a branch named after one no longer starts it, so a stale branch can't set off a whole measuring run (audit
O4).

## Checks in other browsers

CI runs the playback checks in Chrome on every push. Playback in other browsers (`.github/workflows/playback-browsers.yml`,
audit T4) runs them in Firefox on Linux and in WebKit on a Mac, every night at 09:17 UTC, on a pull request that
changes the checks, and from the Actions tab. WebKit on Linux isn't run: it plays through GStreamer, which Safari never
does. A check that can't pass in an engine is listed in `tools/test_playback.js` (`KNOWN`), with why; it runs and
prints what it found, but doesn't fail the run. The Self-test in other browsers workflow, started by hand, measures the
audio chain in Firefox and WebKit on both.

Playback through the week (`.github/workflows/playback-sweep.yml`, audit T12, 14 Dec 2026) runs the same checks in
Chrome at four moments of the week ahead, every night at 07:47 UTC, on a pull request that changes the checks, and from
the Actions tab: 25 minutes before the next week's turn (`ND_DAYS=turn`), and 1.3, 3.1 and 4.9 days on (`ND_DAYS`).
Some checks meet what the schedule plays when they run, such as the break that opens a week, a break the week gave a
promo or the Gramophone's Christmas records, and CI runs them only at the moment it runs: on 13 and 14 Dec 2026 seven
checks failed that way at certain hours, and a run on main that lands there doesn't publish. A failure here shows such a
fault a day or more before CI meets it. The job's log names the moment its checks ran at ("the checks' clock"); to run
them there again by hand, give `ND_DAYS` the days from now to that moment.

## Branch previews

A branch can be heard on the site before it's merged, at `preview/<branch>/` beside the live page (audit O2):

- Give its pull request the label `preview`. The Preview a branch workflow (`.github/workflows/preview.yml`) builds the
  branch and publishes it, and comments the link on the pull request; each push to the branch updates it while the
  label stays. For a branch without a pull request: Actions, Preview a branch, Run workflow, on the branch.
- The preview is the branch's own page, with a line at its foot saying it's a preview (`tools/build.py --branch`), its
  debug copy, the levels preview and the next-station page. Search engines are asked to leave it out, and it never
  loads the live site's newer builds.
- CI's publish replaces the site whole each time, all but the previews of branches still on GitHub, which
  `tools/pages.py` carries over. So a preview lasts until its branch is deleted, which on merging is at once. Each
  preview carries its own copy of the page's recordings, about 40 MB, so the publish says how big the site is, its
  previews apart, and warns past 500 MB, half GitHub's limit for a site (`tools/pages.py size`; audit P6): delete the
  branches whose previews are done with.
- A preview is on the live site's address, so in a browser it shares the live page's saved settings: one that saves
  them differently can reset them.
- Its build job reads; the one that writes touches only `preview/<branch>/` on `gh-pages` and the pull request's
  comment. Pull requests from forks get no preview.
