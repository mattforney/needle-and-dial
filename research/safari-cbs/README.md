# The CBS ad in Safari (27 Nov 2026)

Safari reported the CBS ad (`OldRadio_Adv--CBS_Radio3.mp3`) ended the moment it began, after the page tuned in
mid-item. `repro.js` plays ads as the page does (set the source, set the time before the metadata, play) in
Playwright's WebKit, six times at each of six seeks, and records whether `ended` fires long before the end:
`results-linux.json.gz` and `results-darwin.json.gz` (Apple's media stack). `headers.txt.gz` has the Archive's response headers for each ad's download, redirect and all. The
ads it played (`list.txt`) were in `files/` on the `safari-cbs` branch, deleted on 4 Dec 2026 (audit P2): to run it
again, download them from the Archive's `Old_Radio_Adverts_01` into `files/` first. The workflow that ran it is
`research/experiments/safari-cbs.yml`.
