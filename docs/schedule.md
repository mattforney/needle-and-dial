# How the schedule works

Each station's week is built from that week's catalog snapshot (see [weekly.md](weekly.md)), the same for every
listener. `tools/test_engine.js` checks every rule below for every week the page carries. Because the week is fixed,
the page's Radio Log can list every program on every station for the seven days ahead, by day and hour, with a
station's full playlist on request.

## Every station

- Every hour opens with the legal ID at :00.
- A program starts after a station break, on a minute its length allows, so it ends before the top of the hour:
  - up to 14:50 long: on a quarter hour
  - up to 29:50: on :00 or :30
  - up to 59:50: on :00
- The break is 10 seconds. From the week of 7 December it is 12 (a snapshot's `brk`), so the longest recorded
  announcements fit it with the load gap after them. Before a program those 2 seconds would push out of its slot (a
  29:49 episode would otherwise need a whole hour), it stays 10.
- Ads, 78s, poems, interludes or vault tracks fill the gaps, packed so nothing is faded out, and up to a minute of
  interval signal covers the rest. (6925's gaps are its own: below.)

## The music stations

- The legal ID opens each hour.
- From 7 December a sweeper plays between records about every quarter hour: before the first record to start at or
  after :15, :30 and :45.

## Stations with clocks of their own

- **Story Hour and Nocturne** start a piece on any five-minute mark from which it ends before the hour.
- **KTPA's concerts** start on :00 or :30 and, like anything longer than an hour, run through the top of the hour,
  with the legal ID in the break between tracks or movements nearest it.
- **6925**, on shortwave, keeps no clock, as a pirate wouldn't:
  - A show starts on any five-minute mark and runs through the hour as long as it lasts.
  - There is no legal ID: it identifies itself in its breaks, the one on the hour from its top-of-hour lines.
  - Numbers stations and other signals heard on the band fill the gaps between shows.
  - Its library outlasts a week many times over, so each week's snapshot takes the next 180 hours of shows in a fixed
    order. Each show's place comes from a hash of its own Archive item and file, so a show added to the library or
    taken out of it moves the others by its length and leaves their order alone.

The schedule's settings (the weeks' start, the load gap, the break, 6925's 180 hours) are in `src/stations.json`, each
with a note, and each station's own rules (`clock`, `longForm`, its filler) are on its line there.
