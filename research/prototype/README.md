# The first stations: how their catalogs were made

The catalogs of the first ten stations and the commercials (`catalog/ads.json`) were made on 25 November 2026, in the browser, while Needle & Dial was still the Skywave prototype. They came from the Internet Archive's search and metadata APIs, and no script was kept, so the catalogs themselves are the record. This note says how they were chosen, so that a station rebuilt or added to later keeps to the same rules.

Two of them were screened by a word list: The Gramophone and the commercials. The lists are kept out of the repository. Matt has them, and `tools/screen.py` checks the catalogs against them (see "Screens" in the main README). The other stations were chosen by series and collection, without a word list: Whodunit, Midnight, Rocket, Prairie, Laugh Line, Story Hour, Nocturne, Free Form and The Taper's Section. Laugh Line's comedy is of its era.

## The Gramophone (WGPN)

- **Candidates:** the first 600 results of `collection:georgeblood AND date:[1890-01-01 TO 1925-12-31] AND mediatype:audio` (the Great 78 Project, 1925 and earlier), with each item's title, performers, date and subjects.
- **The screen:** a candidate was left out if its title, performers or subjects carried any of the 49 words in the Gramophone's list (`~/screen/gramophone.txt`). Each word was matched anywhere in the lower-cased text, so "coon" also matched "cocoon". The words cover slurs, caricature, dialect and minstrel-show words, plus comedy and talking records, which the station leaves out as not music.
- **Skipped:** items with no title, or with "None legible" in the identifier. No performer could have more than three items. Collection stopped at 170 candidates.
- **Left out by hand:** titles containing "i'se gwine", "dixie", "wigwam", "africa", "folk music of the united states", "daily dozen", "midsummer night", "bugle calls", "swingin' for a swiss miss", "walkin' the streets", "arkansaw traveler", "hello ma baby", "marseillaise", "god save", "christmas", "o holy night", "jesus", "hosanna", "holy, holy", "nearer my god" and "phedre"; records by Frankie Masters; any title already taken.
- **Files:** each item's VBR MP3s of 100 to 330 seconds, the restored copy where there was one, at most two per item. Two items were then dropped: `78_carmen-volumes-i-and-ii_enrico-caruso-rossini_gbia8006672` and `78_easter-fantasia_peerless-orchestra-m-l-lake_gbia0083299b`.
- **Result:** 135 records, from 1898 to 1925.

Its Christmas and New Year's records (`catalog/holiday.json`, from `research/christmas/`) were picked by hand, without the screen. Checked against it on 2 Dec, none carries a listed word.

## The commercials (`catalog/ads.json`)

The five drama stations play these between programs.

- **Candidates:** the original MP3s in the Archive item `Old_Radio_Adverts_01` that run 20 to 95 seconds.
- **The screen:** a commercial was left out if its file name, with underscores read as spaces, carried any word in the commercials' list (`~/screen/commercials.txt`, the same 49 words as the Gramophone's).
- **Picks:** 64, spread evenly through the alphabetical list.
- **Dropped by hand:** nine, seven of them cigarette commercials (`ChesterfieldA`, `ChesterfieldF`, `ChesterfieldV`, `Chesterfield5`, `Fatima_Cigs2`, `L_and_M_Cigs8`, `Lucky_Strike7`) and two fragments (`Pepsodent1_part`, `RCA_part1`).
- **Result:** 55 commercials.
