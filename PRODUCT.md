# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Radio, music and podcast enthusiasts who are nostalgic for the experience of listening to the radio. They listen in three ways, all of them common:

- a computer browser tab left playing while they work;
- a phone in a pocket or on a counter with the screen locked, listening in the background;
- hands-on, on a phone, tablet or computer, turning the dial and exploring the stations.

## Product Purpose

Needle & Dial is a set of radio stations built from the Internet Archive's audio. Its job, as the owner puts it: be user-friendly while replicating the experience of listening to an actual radio as closely as possible.

## Positioning

Four things together, each one confirmed as something every design decision protects:

- **A live, shared schedule.** Every station runs on a fixed weekly schedule computed from the same starting moment, so everyone tuned to a station hears the same moment. There is no pausing, skipping or picking an episode.
- **Real stations.** Each station has call letters, its own announcer and jingles, legal IDs at the top of the hour, sweepers, vintage commercials and interludes between programs, and dramas that start on the hour or half hour, the way a real station hit its marks.
- **Physical radio controls.** A dial and tuning knob across AM and FM, six presets, seek, a band switch, power, and static between stations.
- **Real archival audio.** Genuine recordings streamed straight from the Internet Archive, matched to each station's era and format.

## Operating Context

- Listening is long and in the background (a locked phone, a background tab) as often as it is short and hands-on (tuning around to see what's on).
- Times are shown in the listener's own time zone. The "On the dial" list shows what each station is playing now and its next two programs; the Radio Log lists every program on every station for the week ahead.
- Programs stream from archive.org; when the Archive is down, the dial goes quiet.
- The schedule comes from weekly snapshots: catalog changes reach the air the following Monday, after an automated check of every file each Saturday.

## Capabilities and Constraints

- **Stations (ten):** WHOX Whodunit (AM 640, crime and detectives), WGHO Midnight (AM 760, suspense and the supernatural), KRCT Rocket (AM 900, golden-age science fiction), KRIE Prairie (AM 1070, westerns), WHAH Laugh Line (AM 1240, golden-age comedy), WGPN The Gramophone (AM 1340, 78 rpm records 1898–1925), WPGE Story Hour (AM 1500, short stories and poems read aloud), WNOT Nocturne (FM 89.5, classical, complete works), KFRF Free Form (FM 93.3, netlabel music under Creative Commons), KTPA The Taper's Section (FM 101.9, full concerts from the Live Music Archive).
- **Controls:** drag the dial or the tuning knob; press a preset, or hold one to save the station you're on; seek; switch bands; power. Keyboard: ← → to tune (Shift seeks), 1–6 for presets (Shift saves), B for bands, Space for power. One tuning pointer serves both bands, and power comes first (the owner's decisions).
- **Finding something to hear:** the radio's rules stay (programs play on schedule; nothing is skipped or chosen), and lists make stations easy to find: the "On the dial" list and the Radio Log switch the radio on and tune it in one tap.
- **Station sound:** each station's breaks use its own recorded announcer and jingles; the page's own sounds (the ID chime, the interval tune) and every recording are matched in loudness. iPhone and iPad play the audio directly, so the page cannot set their volume. The phone's lock screen shows what's playing.
- **Reporting:** a Report link on the radio's card opens a GitHub issue form with what was playing filled in.
- **Technical:** one static page on GitHub Pages; no server until a planned Cloudflare Worker (the listener's city and weather, Phase 3). Playback must keep going with the screen locked on iPhone and Android. Budget is $0 a month before launch.
- **Rights:** programs are not hosted here; only the stations' announcements and jingles are. Every station carries rights notes, and jingle beds are public domain.
- **Terminology:** station, call letters, legal ID, sweeper, jingle, bed, station break, preset, band, dial, Radio Log, "On the dial".
- **Undecided:** the first new stations (Mission Control, National Jukebox, Numbers & Pirates) come after the announcement and jingle systems are live; the listener's city in the IDs and weather wait for Phase 3; the domain name isn't chosen.

## Brand Commitments

- Name: Needle & Dial.
- Call letters are fictional. W stations are licensed to New York and K stations to Los Angeles, until the listener's city arrives in Phase 3.
- Each station has its own synthetic announcer voice (Kokoro) and jingles; the scripts are in `tools/voices/scripts.txt`. The site says the voices are synthetic.
- Needle & Dial is a prototype, not affiliated with the Internet Archive, and asks listeners to donate to the Archive.

## Evidence on Hand

- The working prototype at https://mattforney.github.io/needle-and-dial/, the ten stations' catalogs (`catalog/`), 80 approved announcements (`audio/announcements/`) and 29 approved jingles (`audio/jingles/`).
- There are no testimonials, listener numbers, press or usage data; nothing may claim them.

## Product Principles

1. **The broadcast is shared and live.** The schedule decides what plays, never the listener: no pause-and-resume, skipping or episode picking.
2. **It behaves like a radio set.** Tuning, presets, bands, power and static are the primary controls; lists help listeners find a station, then tune the same radio.
3. **Something good is always easy to find.** What's on now and next is one glance away, and any station one tap away.
4. **Stations sound run by people.** Station identity, breaks and filler land on the clock, the way a real station hit its marks.
5. **Truthful about sources.** Real recordings, credited with rights notes; synthetic voices disclosed.

## Accessibility & Inclusion

- The redesign must pass Impeccable's audit and a keyboard and screen-reader check before it ships (the roadmap's Gate C).
- Every control already has a keyboard path (listed above), which the redesign must keep.
