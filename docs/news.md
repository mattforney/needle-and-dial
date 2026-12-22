# The news

840's newscasts (Matt's calls of 10 Dec 2026, in the doc "840: WEMP and KOTW, imaging and a sample news day", and of
19 Dec): each day's news is written as of midnight Eastern on the same date in 1999 (2027's calendar is 1999's), a week
ahead, and Matt reads each week's batch with its sources before it airs. This is how a day gets from copy to the air.
Where it airs, and when: `docs/schedule.md`, **The news**.

## A day's copy

One file a day, `news/YYYY-MM-DD.md`, named by the Eastern date it airs. `news/2026-12-15.md` is the doc's sample day
(it aired nowhere). Its first line is the date it's written as of; then a section for each piece, its stories a
paragraph each, then its sources, which aren't read:

```
# Monday 11 January 1999
pron: Erez /ˈɛɹɛz/

## nnd-top
The first story.

The second story.

Sources: AP, 10 Jan · ...
```

The pieces are `nnd-top` and `nnd-bottom` (NND News Radio, at the top of the hour and the half hour, read by Claire
Whitmore), `wempnews-top` and `wempnews-bottom` (WEMP News, Joanna Sterling), and `wempnews-wx` (WEMP's weather, also
hers). The opens and closes around each are the approved takes, the opens over their sounders, so a piece's copy is its
stories alone. Numbers are written as they're said, and so is anything the voice might read letter by letter: write
"A P" or "the Associated Press", not "AP".

## How names are said

The voice guesses at names it doesn't know, and some it gets wrong (the sample day's Giuliani and LoBiondo, Matt's
notes of 20 Dec 2026). `news/pron.txt` gives the phonemes for those, for every day, a `pron:` line a name, as in
`tools/voices/scripts.txt`:

```
pron: Giuliani /ʤuliˈɑni/
pron: LoBiondo /lObiˈɑndO/
```

in Kokoro's American phonemes (misaki's: `O` is the "oh" of "go", `ɑ` the "ah" of "father", `ˈ` before the stressed
syllable). A day's own `pron:` lines, before its first piece, win over these for the day; the scripts' lines for every
station apply too, under both. A name keeps its line once it has one, so it's said the same way all year.

Each piece's hash (`newscopy.read`) is of its stories and how the names in them are said, so a new or changed line
records again only the pieces with that name in them, and leaves every other recording as it is.

Each piece runs to the most its slot leaves it, its longest open and close taken off: about 1:52 for NND News Radio at
the top of the hour, 0:52 at the half hour, 1:48 and 0:47 for WEMP News, 0:49 for the weather. Written to run just under
that, at the anchors' own pace (Claire Whitmore reads about 158 words a minute, Joanna Sterling about 178): some 290
words, 135, 310, 135 and 140. A piece can run shorter: it takes the time it needs, and the commercials before the
weather take up the rest.

    python3 tools/news/newscopy.py 2027-01-11..2027-01-17

checks the copy and estimates each piece's length against its most.

## Recording

The Record the news workflow (`news.yml`) runs on each push to a pull request that changes copy or `news/pron.txt`: it
records each day from three weeks back whose copy the `news-audio` branch hasn't recorded as it stands, and in each day
only the pieces whose hash changed (`record.py --keep`): the others keep their recordings, file and all, so what Matt
has heard and marked stays as it is. A push that changes nothing the anchors read records nothing. By hand (Actions,
Record the news, Run workflow), it records every piece of the days asked for again. It reads each piece in the anchors'
Kokoro voices (`tools/news/record.py`), a breath between stories, levelled as the takes
are, at 64 kbit/s. A piece that runs past its most is read again a little quicker, up
to 6%; one still too long is listed as over, to cut and record again. Each piece's file is named by its day, its key
and its content.

The recordings go on the `news-audio` branch (`tools/news/store.py`), not on `main`: a day is some 3 MB, every day of
the year, more than `main` could hold for long (`tools/test_repo.py`). The branch holds the days still to air and the
last three weeks, with a manifest of each day's pieces: the text read, the copy's hash, the file, where its voice ends,
and the time the piece takes in its break. A recording replaced after its week was drafted stays too, until that week is
over, since the draft still names it. Each run replaces the branch with what it keeps, so it has no history.

## Matt's read, then the air

Matt reads each week's batch, the copy and its sources, and hears it, before it airs (the first week whole, then spot
checks), on a review page: each day's pieces in the order they air, each mixed between its 7 o'clock open and close as
the radio joins them. A mark on the page stays with the recording it was made on, so a piece recorded again comes back
unmarked and the rest keep his marks:

    python3 tools/news/store.py get /tmp/store
    python3 tools/review/build.py news /tmp/store /tmp/news-review --preset week --days 2027-01-11..2027-01-17

Once he's OK'd it:

    python3 tools/news/approve.py --days 2027-01-11..2027-01-17 --date <the day he OK'd it>

lists each day in `catalog/news.json` (a pull request, merged by Matt): its pieces as `file|seconds|length`, the
recording, where its voice ends, and the time it takes. A day goes in only whole, recorded from its copy as it stands
(its hash), with no piece too long. The weekend job's snapshot of the week takes the week's days in
(`tools/ndlib.py news_week`), and the build fetches the files they name from the `news-audio` branch into
`audio/news/`, which isn't committed (`tools/build.py news_audio`). It checks each file's content against the digits in its
name, so what airs is the recording Matt heard, and takes one the branch has lost or changed from the copy the site already
serves (audits S10 and A15, 21 Dec 2026). A week naming a file neither has isn't published; the site keeps the build before,
and [runbook.md](runbook.md#when-the-build-cant-find-a-newscast) says what to do.

So a week's news is in `catalog/news.json` before the Saturday check that drafts the week: the copy by the Wednesday
before, Matt's read, the recording, then approval.
