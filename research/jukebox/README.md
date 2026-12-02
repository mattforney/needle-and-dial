# National Jukebox: research

The research behind the station that plays the Library of Congress's National Jukebox recordings, from the
Internet Archive. Begun 1 December 2026, on the jukebox branch.

| File | What it is |
|---|---|
| `survey.py` | Surveys the Archive's copies (run on GitHub's servers by `.github/workflows/jukebox-survey.yml`) |
| `items.json.gz` | Every item tagged National Jukebox: title, performers, date, subjects, description, downloads |
| `sample.json` | 702 items' full metadata and files: about 25 a year and the 60 most played |
| `survey.md` | The survey's summary |
| `catalog.py` | Builds `catalog/jukebox.json`, the station's library. It screens the titles against a private term list kept outside the repository (`~/screen/jukebox.txt`, or `ND_JUKEBOX_SCREEN`; the Gramophone's list too, since 2 Dec) and stops without it, unless run with `--no-screen`, which builds from `held.json` alone. It also leaves out the Library's "ethnic characterizations" genre and the sides of minstrel troupes and blackface acts, by performer (`TROUPE`) |
| `held.json` | The sides held off the air for a slur, a caricature or a minstrel-show word in their titles, by identifier only; and under `cleared`, any Matt has heard and wants on the air, which nothing then holds |

What it shows (1 Dec 2026):

- 20,122 items, one side each, identified `loc-jukebox-<LoC id>-<title>`: Victor 14,662, Columbia 5,395, other
  65. Recorded 1900 to 1925, peaking in 1916 and 1917 (over 1,500 a year).
- They are a mirror made in October 2026: bit-exact copies of the MP3s the Library of Congress serves, uploaded by
  the Hessel Digital Library to the Archive's 78rpm collection, with the Library's metadata (performers and
  composers in one list, matrix and take, genre, language, recording date). One MP3 an item; a side runs a median
  176 seconds (141 to 217 s for the middle 80%). Most are rarely played: a median of 3 downloads.
- Genres (the Library's): vocal 12,548, popular 7,542, instrumental 6,641, ethnic music 4,274 (Mexican, Jewish,
  Neapolitan and other Italian, German, Swedish, Cuban, Polish, Norwegian, Czech and more), opera 1,563,
  classical 1,476, musical theater 811, ethnic characterizations 805, humorous songs 773, spoken 735, ragtime and
  jazz 654, religious 604, comedies 339, recitations 295, blues 132, speeches 37.
- Rights: the Library says every recording in the Jukebox was issued on labels now owned by Sony, which licensed
  it to stream them, and digitized them from the discs. Sound recordings first published in 1925 or earlier are
  in the public domain in the US under the Music Modernization Act (17 U.S.C. sec. 1401); the mirror's rights
  statement takes each side's recording year as its year of publication. Sides recorded in 1925 (184) can have
  been first issued in 1926, which stays protected until 1 January 2027, so they wait until then.
- Takes: 579 matrices have two or more takes in the Jukebox (1,218 items), the same performance recorded again,
  often because the stampers wore out; a station keeps one take a matrix.
- Content: the Library's own advisory warns that the recordings may contain content offensive to listeners. 805
  sides are in its "ethnic characterizations" genre (dialect and blackface caricature), and 83 more carry slurs
  or minstrel-show words in their titles. The comedy genres (humorous songs, comedies, descriptive specialties,
  ethnic spoken word: 933 more) can't be screened by title. Holding out all three leaves 18,126 sides, about 886
  hours, from 1900 to 1924.
- The Gramophone (WGPN) plays 135 sides, 82 of them from 1920 to 1924 and mostly from the Great 78 Project; 11 of
  them are in the Jukebox too. It plays about 3,000 records a week, so each of its sides about 22 times a week.
