# Runbook

What to do when the live site goes wrong, step by step. The other pages in `docs/` explain how each part works; this is
the short version for when it matters (audit O5).

The site is <https://needleanddial.com/> (GitHub Pages, under its own domain: `dist/CNAME` names it). CI publishes `main` to it once its run passes, 10 to 15 minutes after a
push, and only once every check passes, so a change that fails its checks never goes live: the site keeps the last
build that passed. Each published build is tagged on the commit it came from, `site/<UTC date>-<time>-<commit>`.
Publishes go one at a time, and one whose commit `main` has moved past doesn't push when the site already has the
later build: its run says "Not published" (audit O7). A tag GitHub refuses is a warning; the build is still live.
The build on the air is in `version.json` at the site's root, and in every report a listener files.

## Roll back a bad build

For a build that passed its checks and is wrong anyway.

1. Find the last good build. The tags list what went live, newest first:
   `git fetch --tags && git tag --list 'site/*' --sort=-refname | head`
2. See what has changed since: `git log --oneline <that tag>..origin/main`.
3. Undo the change that did it with a revert, which `main` takes; it refuses a force push, so there's no resetting it.
   - A merged pull request: its page on GitHub has a Revert button, which opens a pull request undoing it. Merge that.
   - From a terminal: `git revert -m 1 <merge commit>` for a merged pull request, or `git revert <commit>` for a
     single commit, then push to `main`.
4. CI publishes the revert once its run passes, 10 to 15 minutes later (each check's time is in the run's log, beside its usual). A page already open finds it within the hour, or when it's
   brought back to the front: with the radio off it loads it at once, and one that's playing says so in a line at
   the top and loads it when it's switched off.

Leave the weekly snapshot commits alone unless one of them is the trouble: each is next week's schedule, and
reverting it takes next week back to the week before's catalog.

## Redraw a week

A week's pin, `snapshots/pins/<Monday>.json`, holds every station's week as its snapshot gives it, and CI fails a
change that redraws a pinned week (`tools/test_pins.js`). So whenever you redraw a week on purpose, pin it again,
`node tools/pins.js write <Monday>`, and commit the pin with the change. When CI fails on a pin you didn't mean to
move, the change in the pull request is what redraws the week: its log names the station.

- **Next week, already drafted:** run the Weekly Archive check by hand (Actions, Weekly Archive check, Run
  workflow). It checks the Archive again, drafts the week again from `catalog/` and republishes. From a terminal,
  `python3 tools/snapshot.py` drafts it without a fresh check; pin it, then commit `snapshots/<Monday>.json` and
  `snapshots/pins/<Monday>.json` and push.
- **One station that starts or changes after its week was drafted:**
  `python3 tools/snapshot.py --add <station> --week <Monday>`, the station by its file in `catalog/`. Every other
  station stays as drafted. Pin the week again, commit and push.
- **This week, already on the air:** a snapshot is fixed once its week starts, and the tool won't draft one. To
  change what plays anyway, edit `snapshots/<this Monday>.json` by hand (to take a file off, add its `item/file` to
  the `exclude` list), knowing that it reshuffles that station from that moment. Pin the week again, commit and push.
- **The week after a redrawn one:** each snapshot keeps what the week before it started in its last 12 hours (its
  tail, so that week is built from its own snapshot). When a redraw changes that, the pins check fails on the next
  week's snapshot and gives the commands: `python3 tools/snapshot.py --tail <next Monday>`, then pin that week again.

## Old snapshots out of the tree

Each week's snapshot is about 3 MB, toward the 200 MB of files that `tools/test_repo.py` allows (it warns from 160).
Since a week is built from its own snapshot alone (it keeps its tail, above), the snapshots of weeks that ended more
than a month ago can move to the branch `snapshots-archive`, with their pins. CI's repository check warns once four are
due ("Snapshots due to move"), first on 21 January 2027. `python3 tools/snapshot_archive.py` lists them, and with
`--move` commits them there without touching what is checked out, and takes them out of the tree. Push the branch
(`git push origin snapshots-archive`) and merge the rest as a pull request. Story Hour's nights of the weeks moved go
to `snapshots/archived/nights.json`, so its genre hours and author round play on from them. The first move was tried on
22 Dec 2026 in a copy with the clock at 23 January: every check passes without the four weeks it takes.

Survey data that nothing on `main` reads can go too: its summary stays, and git's history keeps the data. The night
station's five passes went on 22 Dec 2026 (`research/library/stations-to-come.md`). The daytimer's (`dayprograms`,
`dayservice`, `dayshows`, `fullservice`, `smalltown` and `features`, 3.6 MB, and KOTW's own, `kotw_*`, 2.3 MB) can follow
once KOTW's lineup is built.

## When the weekend's job fails

You'll hear of it as an issue labelled `site-check`, opened when next week isn't on the live page after the run, or
by the Live site check on Saturday night.

1. Start it by hand (Actions, Weekly Archive check, Run workflow), or give it time: its backstops run at 8:17 AM,
   2:17 PM and 7:47 PM Central on Saturday, each doing only what's still undone, though GitHub may start each one
   hours late. One that starts more than 48 hours before the week turns does nothing.
2. Read the failed run (Actions, Weekly Archive check):
   - **More than a quarter of the files couldn't be checked**: the Archive was down or slow, and the run won't draft
     from so little. Run the workflow by hand later.
   - **Out of time**: the check stops starting new items after 50 minutes, and its log says how many files it didn't
     reach. A slow week at the Archive does this (19 Dec 2026: 1,411 files, the catalog no bigger than the week before's,
     which finished in 33 minutes): start the check by hand with their Archive identifiers, from the log's `unchecked`
     lines, comma-separated in its items box; it checks only those, and drafts and files nothing. If it's more than a
     quarter, or happens week after week, the catalog has outgrown the two machines the check splits across (since
     6 Dec): give it a third part: a third entry in the check-part job's matrix in `.github/workflows/archive-check.yml`, and 3 for 2 in its `--part` and `--join`.
   - **WEMP has no lineup**: see the next section.
   - **The snapshot is on `main` but not on the site**: CI failed after the commit. Fix it, or re-run it if a check
     was only flaky (Actions, CI, Re-run failed jobs); publishing follows, and the backstops see to the rest.
3. If Monday comes with nothing drafted, nothing goes quiet: a week without a snapshot of its own keeps the one
   before, so the stations play on from last week's catalog. Next Saturday drafts the week after as usual.

## When WEMP or KOTW has no lineup

WEMP's weeks are drafted one at a time, eight days ahead, by a run of their own every Sunday
([weekly.md](weekly.md#wemps-week)). A week without one plays nothing on 840 at night: static on a page opened that
week, the interval signal on one left open. You'll hear of it as an issue labelled `site-check`, "Next week is on the site
with no lineup for WEMP", opened on Saturday.

1. **Sunday's run failed or never started, and Saturday is still to come:** start it again (Actions, Library survey, Run
   workflow, on `main`, with `week` the Monday it's for, the one after next). Or leave it: Saturday's Archive check drafts
   a week `catalog/wemp.json` hasn't, from what `main` holds, and measures its recordings (audit O15). It skips only
   Sunday's search for the shows' own breaks, so a show the search had nothing on keeps WEMP's clock, and stops by it
   ([where its shows stop](weekly.md#where-its-shows-stop)).
2. **Saturday couldn't draft it either:** the step "WEMP's next week, if Sunday's run didn't draft it" in its log says why
   (`tools/wemp_week.py`: a slot outside the week, a day that has aired before, a show with no days left). Put that right on
   `main`, then run the Weekly Archive check by hand before the week starts, Sunday at 11 PM Central: it drafts WEMP's week,
   drafts the snapshot again and republishes. From a terminal, without a fresh check: `python3 tools/wemp_week.py <Monday>`,
   `python3 tools/snapshot.py --add wemp --week <Monday>`, `node tools/pins.js write <Monday>`; commit `catalog/wemp.json`,
   `research/wemp/week.md`, the snapshot and its pin, and push.
3. **The week has started:** its snapshot is fixed, and no tool adds a station to it. WEMP is back the Monday after, once
   that week has its lineup.

KOTW is the same by day ([weekly.md](weekly.md#kotws-week)): the issue names it, Sunday's run lays its week out after
WEMP's, and Saturday's step is "KOTW's next week, the same". Its commands are `python3 tools/kotw_week.py <Monday>`, then
`python3 tools/snapshot.py --add kotw --week <Monday>` and the pin; commit `catalog/kotw.json`, `research/kotw/week.md`,
the snapshot and its pin.

## When the build can't find a newscast

The newscasts aren't on `main`: `catalog/news.json` names each file a day airs, and the build fetches it from the
`news-audio` branch, or from the copy the site already serves if the branch hasn't it, and checks its content against the
digits in its name (`tools/news/store.py`). A line in the build's log, "from the site's own copy", means the branch has lost
some: the next recording puts back those it should keep. When a file is in neither place, every CI run on `main` stops at
Build, "N of the M newscasts the page's weeks name are neither on the news-audio branch nor on the site", and nothing
publishes, a takedown included. So first take the lost newscasts off their week (below), which lets everything else
publish. Then record them again: Actions, Record the news, Run workflow, with their days. Each recording gets a new name, so
Matt hears it and `tools/news/approve.py` lists it ([news.md](news.md)) before it airs, and
`python3 tools/snapshot.py --add news --week <Monday>` puts it into a week already drafted; pin that week again.

## Take a newscast off the air

A day's news is five pieces, and a break airs its news only whole: without a piece, the breaks that would have used it play
commercials, and without the weather, which is in all of them, none of that day's has news. The shows don't move.

1. Take the piece, or the day, out of `catalog/news.json`, so no week drafted after this has it.
2. A week already drafted: `python3 tools/snapshot.py --add news --week <Monday>`, then `node tools/pins.js write <Monday>`.
   The week on the air: take the same lines out of `snapshots/<this Monday>.json` by hand (`catalog`, `news`, `d`), knowing
   WEMP's commercials are dealt again from that moment, and pin it.
3. Commit those files and push to `main`: off the air once CI's run passes, as for a takedown (below).

## Act on a takedown or a report

Rights holders and listeners report through the Report link on the radio's card, or by mail to reports@ or
takedown@needleanddial.com (general questions go to info@), forwarders to Matt's inbox; a held file's reason names a
mailed report by its date, never the sender's address; the page's "If a recording shouldn't be here" note sends
rights holders there. Since 7 Dec 2026 the link writes an email to reports@ in the listener's mail app (no GitHub
account needed), with what was playing when it was pressed already filled in below the listener's own words: the
station, what the card showed, the Archive file and the time into it, when it aired (the listener's time and UTC),
the recording just before it if that ended within ten minutes, and the site version. Reports by mail are private. The
repository's issue form, `.github/ISSUE_TEMPLATE/report.yml`, still takes a report from anyone with a GitHub account,
as a public issue labelled `report`.

Nothing comes off the air on a report alone. To take a recording off:

1. Hold it from now on: add `"<item>/<file>": "<reason> (#<issue>)"` to `catalog/review/held.json`. Every
   snapshot drafted after that leaves it out.
2. Take it off now: add the same `<item>/<file>` to the `exclude` list of the snapshot on the air
   (`snapshots/<this Monday>.json`), and of next week's if it's already drafted. That reshuffles the station from
   that moment.
3. Commit and push to `main`. It's off the air once CI's run passes, 10 to 20 minutes later, for a page already open as soon as that
   page takes the new build (see step 4 of the rollback): the publish waits until the live site serves the build, and
   goes red if GitHub Pages hasn't deployed it in five minutes (audit O13), when a re-run of the job publishes again.
4. Say on the issue what was done, and close it. Removing the file from the Archive itself is between the rights
   holder and the Archive, and the page's note says how.
