# The word screens

Four catalogs were built with a word screen that keeps slurs, caricature and minstrel-show words off the air: 6925's,
the Jukebox's, the Gramophone's and the commercials'. The library build of 5 Dec screens what it adds to the Gramophone,
Free Form and the Taper's Section the same way.

The old-time radio stations (Whodunit, Midnight, Rocket, Prairie, Laugh Line) and Story Hour have no word list (Matt's
call, 5 Dec 2026): he heard what the lists held there and cleared all of it, and their builders read no list and hold
nothing by one. On 5 Dec he also dropped three words from the lists that caught far more innocent titles than offensive
ones.

## The lists

- The lists are kept outside the repository. Matt has them; they go in `~/screen/` (`6925.txt`, `jukebox.txt`,
  `gramophone.txt`, `commercials.txt`) or wherever `ND_SCREEN`, `ND_JUKEBOX_SCREEN`, `ND_GRAMOPHONE_SCREEN` and
  `ND_COMMERCIALS_SCREEN` point.
- The Jukebox and the Gramophone share one list since 2 Dec, word for word, read against titles only, since a group's
  own name is not a slur. Minstrel troupes and blackface acts are held by their performer name instead, a rule in the
  code (`TROUPE`), for Matt to hear.

## The builders

- 6925's and the Jukebox's builders (`research/numbers/curate.py`, `research/jukebox/catalog.py`) screen what they add
  and stop without their list unless run with `--no-screen`, and so do the library build's `gramophone`, `freeform`
  and `tapers` parts (`research/library/build.py`, with the Gramophone's list); its `christmas` and `otr` parts have
  none.
- The Gramophone and the commercials were made once, in the browser (`research/prototype/`).
- A record Matt has heard and wants on the air goes under `cleared`, with his reason, in its station's `held.json`
  (`research/numbers/`, `research/jukebox/`, `research/gramophone/`, and `research/library/` for Free Form and the
  Taper's Section), and one he holds stays listed there.

## The check

- `python3 tools/screen.py` checks all four catalogs, their holiday records included, against the lists, and warns
  when the Jukebox's and the Gramophone's differ. Run it when one of them changes, and in the monthly audit.
- It stops without the lists, names what it flags by item and file with the word blotted out, and lets stand what Matt
  has heard and cleared. CI can't run it, since the lists aren't in the repository.

## Screening a branch in a Codespace

1. Open a Codespace on the branch, and put the lists in `~/screen/`, outside the repository.
2. Run the builders whose catalogs the branch changes (`python3 research/numbers/curate.py`,
   `python3 research/jukebox/catalog.py`), then `python3 tools/screen.py`.
3. Commit what the builders wrote (the catalog, and 6925's `curate.md`, which then says it was screened) and push.
   Leave out anything else that changed, `package-lock.json` included.
