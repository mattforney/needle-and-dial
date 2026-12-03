# The first stations: how their catalogs were made

The catalogs of the first ten stations and the commercials (`catalog/ads.json`) were made on 25 November 2026, in the browser, while Needle & Dial was still the Skywave prototype. They came from the Internet Archive's search and metadata APIs, and no script was kept, so the catalogs themselves are the record. This note says how they were chosen, so that a station rebuilt or added to later keeps to the same rules.

Two of them were screened by a word list: The Gramophone and the commercials. The lists are kept out of the repository. Matt has them, and `tools/screen.py` checks the catalogs against them (see "Screens" in the main README). The other stations were chosen by series and collection, without a word list: Whodunit, Midnight, Rocket, Prairie, Laugh Line, Story Hour, Nocturne, Free Form and The Taper's Section. Laugh Line's comedy is of its era.

## The Gramophone (WGPN)

- **Candidates:** the first 600 results of `collection:georgeblood AND date:[1890-01-01 TO 1925-12-31] AND mediatype:audio` (the Great 78 Project, 1925 and earlier), with each item's title, performers, date and subjects.
- **The screen:** a candidate was left out if its title, performers or subjects carried any of the 49 words in the Gramophone's list as it was then (kept in `~/screen/archive/`). Each word was matched anywhere in the lower-cased text, so a listed word inside a longer one counted too. The words cover slurs, caricature, dialect and minstrel-show words, plus comedy and talking records, which the station then left out as not music (until 2 Dec; see below).
- **Skipped:** items with no title, or with "None legible" in the identifier. No performer could have more than three items. Collection stopped at 170 candidates.
- **Left out by hand:** titles containing "i'se gwine", "dixie", "wigwam", "africa", "folk music of the united states", "daily dozen", "midsummer night", "bugle calls", "swingin' for a swiss miss", "walkin' the streets", "arkansaw traveler", "hello ma baby", "marseillaise", "god save", "christmas", "o holy night", "jesus", "hosanna", "holy, holy", "nearer my god" and "phedre"; records by Frankie Masters; any title already taken.
- **Files:** each item's VBR MP3s of 100 to 330 seconds, the restored copy where there was one, at most two per item. Two items were then dropped: `78_carmen-volumes-i-and-ii_enrico-caruso-rossini_gbia8006672` and `78_easter-fantasia_peerless-orchestra-m-l-lake_gbia0083299b`.
- **Result:** 135 records, from 1898 to 1925.

Its Christmas and New Year's records (`catalog/holiday.json`, from `research/christmas/`) were picked by hand, without the screen. Checked against it on 2 Dec, none carries a listed word.

**Replayed on 2 Dec.** The same search, run again, still holds every one of the catalog's 132 items in its first 600 results, and 130 of the 133 candidates it keeps are in the catalog, so the replay shows what the screen did. Before collection stopped (around the 200th result), the list left out eight records: one for a slur in its title, and seven comedy and talking records (a recitation, a laughing record, comic songs and sketches; one, Marion Harris's "It Had to Be You", only because its subjects say "Comedy"). Further down the 600 it would have caught 24 more, never reached; among them were records it should not have caught: words inside longer ones, band names, and Jewish art music. The hand exclusions above took out 37 of the 170 candidates. Matt has the replay as a listening page.

**One list with the Jukebox, from 2 Dec.** The Gramophone and the Jukebox now share one list (`~/screen/gramophone.txt` is `~/screen/jukebox.txt`, word for word), matched at the start of a word, against titles only: a group's own name is not a slur, and a word inside a longer one no longer counts. Minstrel troupes and blackface acts are held by their performer name instead (`TROUPE` in `research/jukebox/catalog.py` and `tools/screen.py`), for Matt to hear.

**Matt's calls, 2 Dec.** He listened to the 32 records the 25 Nov list caught in the 600 results, the 8 left out before collection stopped and the 24 past it, and cleared 27. They are in the catalog now, which has 162 records: comic songs, recitations, monologues and laughing records among them, since spoken word is welcome on the Gramophone from 2 Dec, as intermission pieces between songs, and the comedy and talking rule is gone. Five stay held, for slurs in their titles or lyrics. `research/gramophone/held.json` lists the five and the 27 with his reasons; a rebuild must keep to it.

**Matt's calls, 3 Dec.** He then heard the 38 records left out by hand and the one only the merged list catches. Into the catalog, which now has 187 records: the instrumentals (the Dixie and Dixieland titles, Wigwam, African Rag, the Arkansaw Traveler), the anthems (God Save the King twice, La Marseillaise twice), Edna Bailey's Midsummer Night's Dream in its two parts, Sarah Bernhardt's Phèdre, the bugle calls, Walter Camp's Daily Dozen, a third Yes! We Have No Bananas, two more Moon Rivers, and two arias from the 1920 Victrola album the Archive calls "Carmen" (it holds none of Carmen: Caruso's Celeste Aïda and Martinelli's M'appari, under their own titles). Ten hymns and Christmas records play at Christmas only: five were among the holiday records already, and five are added to them (`research/christmas/curate.py`, `GRAMOPHONE_HYMNS`). The Easter Fantasia waits for Easter programming. Held: two records for their content, one instrumental for its title, three 1930s records the Archive dates too early, for copyright, and the Library of Congress's album of 1930s field recordings (published in 1942) until Matt decides about it, as it falls outside the station's years. All of it is in `research/gramophone/held.json`.

## The commercials (`catalog/ads.json`)

The five drama stations play these between programs.

- **Candidates:** the original MP3s in the Archive item `Old_Radio_Adverts_01` that run 20 to 95 seconds.
- **The screen:** a commercial was left out if its file name, with underscores read as spaces, carried any word in the commercials' list (`~/screen/commercials.txt`, the same 49 words as the Gramophone's).
- **Picks:** 64, spread evenly through the alphabetical list.
- **Dropped by hand:** nine, seven of them cigarette commercials (`ChesterfieldA`, `ChesterfieldF`, `ChesterfieldV`, `Chesterfield5`, `Fatima_Cigs2`, `L_and_M_Cigs8`, `Lucky_Strike7`) and two fragments (`Pepsodent1_part`, `RCA_part1`).
- **Result:** 55 commercials. On 3 Dec Matt heard the nine and cleared the cigarette commercials, so the catalog has 62; the two fragments stay out, being incomplete.
