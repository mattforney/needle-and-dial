# WEMP, the week of 2026-12-28

Drafted by `tools/wemp_week.py` from the weeks before it in `catalog/wemp.json`, taken as aired. The shows' clocks are as they were.

## WEMP weeknights, 1 to 5 AM Eastern: a draft from 2026-12-28, 1 week

Made by `tools/wemp_draft.py` from the fourth survey's every night of Art Bell on the Archive. Each weeknight's block, the morning after the night's date, plays the show of the same date in the year sharing the calendar where there is one, else the nearest match. Under Coast to Coast AM's clock the block holds 2 h 55 min of the show; a night that runs short plays again from the top to fill it, as the clock's own repeated hour did. A night whose breaks the clocks survey measures (`research/wemp/c2c_find.py`; Matt's check of 18 Dec 2026) plays on Art Bell's own breaks instead: cut where they were, the bottom of the hour's and the top's in turn, each hour's first part from :06 and its second from :34.

| Night | Show | Aired | How it matches | Guests or subject | Hours | Again from the top | Breaks |
|---|---|---|---|---|---|---|---|
| Mon 28 Dec 2026 | Coast to Coast AM | Mon 28 Dec 1998 | same date, 1998 | Dr. Jonathan Reed & Robert Raith - Encounter with Alien | 2.45 | 43 min | the clock |
| Tue 29 Dec 2026 | Coast to Coast AM | Tue 29 Dec 1998 | same date, 1998 | Robert Ghostwolf - Hopi Prophecies - Seven Thunders | 2.92 | — | his own, 7 |
| Wed 30 Dec 2026 | Coast to Coast AM | Wed 30 Dec 1998 | same date, 1998 | Death Threats, EQ Pegasi Hoax, Weather Control & Hoagland vs Stephens | 2.71 | 27 min | the clock |
| Thu 31 Dec 2026 | Coast to Coast AM | Fri 31 Dec 1999 | same date, 1999 | Millennium New Years | 8.17 | — | the clock |
| Fri 01 Jan 2027 | Coast to Coast AM | Wed 01 Jan 1997 | same date, 1997 | Open Lines | 2.79 | 22 min | the clock |

## WEMP's weekday shows: a draft from 2026-12-28, 1 week

Made by `tools/wemp_weekdays.py` from the sixth survey pass's every day of each show on the Archive. Each weekday plays the show of the same date in a year sharing the calendar where there is one (1998's first), else the same weekday within three days of the date, the year nearest 1998 first. A show's clock here is WEMP's breaks around what an hour of the show holds in its recordings, until its own clock is in hand; a day that runs short plays again from the top. Each file plays as long as the clocks survey measured it, where it did, not as long as the Archive lists it.

## This Morning with Gordon Deal, 5 AM to 6 AM Eastern

35.0 min an hour in its recordings: floats of 6:20.

Clock: top 0:00 for 6:00, float 12:00 for 6:20, hard 29:50 for 4:10, float 42:00 for 6:20, hard 57:50 for 2:10; the slot holds 0.58 h of the show.

| Day | Show of | How it matches | Hours | Files | Again from the top |
|---|---|---|---|---|---|
| Mon 28 Dec 2026 | Mon 18 Jul 2022 (its ads cut: 2 min) | same weekday, 18 Jul 2022: the nearest time of year it has, 163 days off | 0.5 | 1 | 20 min |
| Tue 29 Dec 2026 | Tue 19 Jul 2022 (its ads cut: 2 min) | same weekday, 19 Jul 2022: the nearest time of year it has, 163 days off | 0.51 | 1 | 20 min |
| Wed 30 Dec 2026 | Wed 20 Jul 2022 (its ads cut: 2 min) | same weekday, 20 Jul 2022: the nearest time of year it has, 163 days off | 0.51 | 1 | 20 min |
| Thu 31 Dec 2026 | Thu 21 Jul 2022 (its ads cut: 2 min) | same weekday, 21 Jul 2022: the nearest time of year it has, 163 days off | 0.51 | 1 | 20 min |
| Fri 01 Jan 2027 | Fri 22 Jul 2022 (its ads cut: 2 min) | same weekday, 22 Jul 2022: the nearest time of year it has, 163 days off | 0.52 | 1 | 19 min |

## Imus in the Morning, 6 AM to 10 AM Eastern

35.0 min an hour in its recordings: floats of 6:20.

On its own points (`tools/wemp_points.py`'s `kcaa_cuts()`) where KCAA's breaks were found in its recordings, 5 of its 5 days: from Matt's calls on two mornings he heard (`research/wemp/imus_heard.json`), KCAA's top of each hour cut, from its first spot after Imus's bumper about :56 to his intro at about :06, and its breaks, its spots and the traffic or news between them; what's left due where it was in its hour, so WEMP's breaks fall where KCAA's did; his two hours again from the top from 8 AM. A day not measured plays on its clock:

Clock: top 0:00 for 6:00, float 12:00 for 6:20, hard 29:50 for 4:10, float 42:00 for 6:20, hard 57:50 for 2:10; the slot holds 2.33 h of the show.

| Day | Show of | How it matches | Hours | Files | Again from the top |
|---|---|---|---|---|---|
| Mon 28 Dec 2026 | Mon 27 Dec 2010 (KCAA's breaks cut: 56 min) | same weekday, 2010, 1 day earlier | 1.15 | 1 | from 8 AM (its own points: 8 stretches) |
| Tue 29 Dec 2026 | Tue 28 Dec 2010 (KCAA's breaks cut: 56 min) | same weekday, 2010, 1 day earlier | 1.15 | 1 | from 8 AM (its own points: 8 stretches) |
| Wed 30 Dec 2026 | Wed 29 Dec 2010 (KCAA's breaks cut: 56 min) | same weekday, 2010, 1 day earlier | 1.15 | 1 | from 8 AM (its own points: 8 stretches) |
| Thu 31 Dec 2026 | Thu 30 Dec 2010 (KCAA's breaks cut: 52 min) | same weekday, 2010, 1 day earlier | 1.22 | 1 | from 8 AM (its own points: 7 stretches) |
| Fri 01 Jan 2027 | Fri 04 Jan 2013 (KCAA's breaks cut: 55 min) | same weekday, 2013, 3 days later | 1.16 | 1 | from 8 AM (its own points: 8 stretches) |

Set aside: Fri 01 Jan 2010, KCAA's own programming that New Year's Day, none of it Imus (Matt heard it, 13 Dec 2026).

KCAA's cuts in each morning's recording, from and to, hours, minutes and seconds into the file:

- Mon 27 Dec 2010: 0:00:00–0:05:55, 0:13:44–0:19:01, 0:24:35–0:29:50, 0:48:47–0:54:07, 0:56:15–1:06:05, 1:20:28–1:25:43, 1:32:20–1:37:31, 1:48:30–1:53:43, 1:56:14–2:04:42
- Tue 28 Dec 2010: 0:00:00–0:06:00, 0:17:49–0:23:33, 0:29:11–0:34:14, 0:46:46–0:52:03, 0:56:14–1:06:04, 1:15:16–1:20:30, 1:27:23–1:32:28, 1:47:26–1:52:39, 1:56:14–2:04:43
- Wed 29 Dec 2010: 0:00:00–0:05:59, 0:19:22–0:24:33, 0:31:22–0:36:32, 0:45:59–0:51:31, 0:56:16–1:06:03, 1:17:18–1:22:35, 1:28:53–1:34:08, 1:47:12–1:52:28, 1:56:13–2:04:42
- Thu 30 Dec 2010: 0:00:00–0:05:45, 0:20:35–0:23:39, 0:34:41–0:38:59, 0:51:13–1:06:33, 1:17:10–1:22:32, 1:23:54–1:26:23, 1:29:04–1:37:41, 1:57:48–2:04:42
- Fri 04 Jan 2013: 0:00:00–0:06:26, 0:15:59–0:21:16, 0:25:31–0:29:59, 0:50:32–0:55:30, 0:56:10–1:06:12, 1:21:06–1:26:17, 1:29:15–1:34:12, 1:39:40–1:44:59, 1:56:15–2:04:43

## The Rush Limbaugh Show, 3 PM to 6 PM Eastern

36.1 min an hour in its recordings: floats of 5:50.

On its own points (`tools/wemp_points.py`) where its recordings were measured, 5 of its 5 days: each hour of the day an hour of the slot, his segments between his stings, the first from :06, the one before the hard break ending at :29:30 and the hour's last at :59. A day not measured plays on its clock:

Clock: top 0:00 for 6:00, float 12:00 for 5:50, hard 29:50 for 4:10, float 42:00 for 5:50, hard 57:50 for 2:10; the slot holds 1.80 h of the show.

| Day | Show of | How it matches | Hours | Files | Again from the top |
|---|---|---|---|---|---|
| Mon 28 Dec 2026 | Mon 28 Dec 2009 | same date, 2009 | 1.82 | 3 | — (its own points: 15 segments) |
| Tue 29 Dec 2026 | Tue 29 Dec 2009 | same date, 2009 | 1.82 | 3 | — (its own points: 15 segments) |
| Wed 30 Dec 2026 | Wed 30 Dec 2009 | same date, 2009 | 1.81 | 3 | — (its own points: 15 segments) |
| Thu 31 Dec 2026 | Thu 31 Dec 2009 | same date, 2009 | 1.82 | 3 | — (its own points: 15 segments) |
| Fri 01 Jan 2027 | Fri 01 Jan 2010 | same date, 2010 | 1.85 | 3 | — (its own points: 15 segments) |

## The Tom Leykis Show, 6 PM to 10 PM Eastern

36.2 min an hour in its recordings: floats of 5:40.

Clock: top 0:00 for 6:00, float 12:00 for 5:40, hard 29:50 for 4:10, float 42:00 for 5:40, hard 57:50 for 2:10; the slot holds 2.42 h of the show.

| Day | Show of | How it matches | Hours | Files | Again from the top |
|---|---|---|---|---|---|
| Mon 28 Dec 2026 | Mon 29 Dec 2003 (its ads cut: 18 min) | same weekday, 2003, 1 day later | 2.34 | 4 | 20 min |
| Tue 29 Dec 2026 | Tue 28 Dec 2004 | same weekday, 2004, 1 day earlier | 2.4 | 4 | 16 min |
| Wed 30 Dec 2026 | Wed 29 Dec 2004 | same weekday, 2004, 1 day earlier | 2.41 | 4 | 16 min |
| Thu 31 Dec 2026 | Thu 30 Dec 2004 | same weekday, 2004, 1 day earlier | 2.38 | 4 | 18 min |
| Fri 01 Jan 2027 | Fri 02 Jan 2004 (its ads cut: 1 min) | same weekday, 2004, 1 day later | 2.35 | 4 | 19 min |

## The Phil Hendrie Show, 10 PM to 1 AM Eastern

39.3 min an hour in its recordings: floats of 4:10.

On its own points (`tools/wemp_weekdays.py`'s `heard_hours()`, `tools/wemp_points.py`'s `hour_points()`) where Matt heard its breaks, 4 of its 5 days: an hour a file, its breaks cut out of the recording (his calls on 23 and 29 Dec 1999's, 22 Dec 2000's, 4 Jan 2002's and 21, 22, 23, 28 and 29 Dec 2009's three hours, `research/wemp/hendrie_heard.json`): in 1999 each a join where the bumper music going out jumps to the music coming back, in 2000 and 2002 where the music fades into a moment's silence and a new song starts, in 2009 where the music fades and a new song starts; from :06, each stretch due where it was, the breaks taking what the hour lacks, its last stretch, the closing bumper, ending at :59; an off-air start he cut trimmed. A day he hasn't heard plays on its clock:

Clock: top 0:00 for 6:00, float 12:00 for 4:10, hard 29:50 for 4:10, float 42:00 for 4:10, hard 57:50 for 2:10; the slot holds 1.97 h of the show.

| Day | Show of | How it matches | Hours | Files | Again from the top |
|---|---|---|---|---|---|
| Mon 28 Dec 2026 | Mon 28 Dec 2009 | same date, 2009 | 2.06 | 3 | — (its own points: 12 segments) |
| Tue 29 Dec 2026 | Tue 29 Dec 2009 | same date, 2009 | 2.05 | 3 | — (its own points: 12 segments) |
| Wed 30 Dec 2026 | Wed 29 Dec 1999 (what Matt cut: 3 min) | same weekday, 1999, 1 day earlier | 1.92 | 3 | — (its own points: 12 segments) |
| Thu 31 Dec 2026 | Thu 31 Dec 1998 | same date, 1998 | 1.79 | 1 | 26 min |
| Fri 01 Jan 2027 | Fri 04 Jan 2002 | same weekday, 2002, 3 days later | 1.96 | 3 | — (its own points: 12 segments) |

What's cut and the breaks cut out of the recording, minutes and seconds into each hour's file:

- Mon 28 Dec 2009: hour 1, breaks at 13:09, 20:35, 36:03; hour 2, breaks at 14:02, 20:29, 34:18; hour 3, breaks at 14:20, 20:59, 37:51
- Tue 29 Dec 2009: hour 1, breaks at 15:19, 20:24, 38:53; hour 2, breaks at 14:38, 20:35, 39:04; hour 3, breaks at 15:47, 20:25, 33:47
- Wed 29 Dec 1999: hour 1, 0:00–2:57; breaks at 13:51, 20:38, 35:26; hour 2, breaks at 9:58, 17:55, 33:23; hour 3, breaks at 9:55, 17:50, 29:41
- Fri 04 Jan 2002: hour 1, breaks at 13:23, 19:45, 32:23; hour 2, breaks at 10:32, 20:10, 26:28; hour 3, breaks at 9:56, 20:14, 29:34

## WEMP's weekends: a draft from 2026-12-28, 1 week

Made by `tools/wemp_weekends.py`. The Tech Guy has the afternoons, 4 to 7 PM Eastern, each day matched as a weekday is; RM World Travel has Saturday 7 to 9 PM and Rush Limbaugh Sunday 7 to 10 PM, Friday's three hours again; Art Bell has Saturday 9 PM to 1 AM, a Coast to Coast AM from an earlier year, and Sunday 10 PM to 1 AM, a Midnight in the Desert on its own points (its third hour after midnight is the next week's); Heather Wade has Saturday and Sunday nights, 1 to 5 AM, each the episode of the nearest date (her shows aired on weeknights); and Friday night's Coast to Coast AM and Saturday night's Heather Wade play again from 5 to 9 AM.

- laporte: 38.1 min an hour in its recordings.
- The Tech Guy (Leo Laporte): top 0:00 for 6:00, float 12:00 for 4:50, hard 29:50 for 4:10, float 42:00 for 4:50, hard 57:50 for 2:10; 38.0 min of the show an hour.
- RM World Travel (Robert & Mary Carey and Rudy Maxa): top 0:00 for 6:00, float 12:00 for 1:00, hard 29:50 for 4:10, float 42:00 for 1:00, hard 57:50 for 2:10; 45.7 min of the show an hour.
- The Rush Limbaugh Show (Rush Limbaugh): top 0:00 for 6:00, float 12:00 for 5:50, hard 29:50 for 4:10, float 42:00 for 5:50, hard 57:50 for 2:10; 36.0 min of the show an hour.
- Coast to Coast AM (Art Bell): top 0:00 for 6:00, float 8:00 for 2:00, hard 29:50 for 4:10, float 38:00 for 2:00, hard 57:50 for 2:10; 43.7 min of the show an hour.
- Midnight in the Desert (Heather Wade): top 0:00 for 6:00; 54.0 min of the show an hour.
- The Kingdom of Nye (Heather Wade): top 0:00 for 6:00; 54.0 min of the show an hour.

## The Tech Guy, Saturday and Sunday 4 to 7 PM

| Day | Show of | How it matches | Hours | Again from the top |
|---|---|---|---|---|
| Sat 02 Jan 2027 | Sat 03 Jan 2004 | same weekday, 2004, 1 day later | 1.59 | 33 min |
| Sun 03 Jan 2027 | Sun 02 Jan 2005 | same weekday, 2005, 1 day earlier | 1.99 | — |

## RM World Travel, Saturday 7 to 9 PM

| Saturday | Show of | How it matches | Hours | Played |
|---|---|---|---|---|
| Sat 02 Jan 2027 | Sat 04 Jan 2025 | same weekday, 2025, 2 days later | 1.52 | on its own points: 6.0, 5.9 min cut |

On its own points (`tools/wemp_weekends.py`'s `maxa_points()`, `tools/wemp_points.py`'s `hour_points()`, from Matt's calls on 21 Dec 2024's two hours, `research/wemp/maxa_heard.json`): each hour from :06, its stretches due where they were, WEMP's breaks where its commercials are cut, and at the break cut out of the recording what the hour lacks, so its last stretch ends at :59. Cut, minutes and seconds into each hour, and the break cut out:

- Sat 02 Jan 2027: hour 1 9:00–10:59, 21:47–22:46, 29:47–32:46, break at 38:47; hour 2 9:00–10:58, 21:48–22:47, 29:47–32:46, break at 38:47

## The Rush Limbaugh Show, Sunday 7 to 10 PM: Friday's three hours again

| Week of | Friday's show of | Hours | Played |
|---|---|---|---|
| 2026-12-28 | Fri 01 Jan 2010 | 1.85 | on his own points, 15 segments |

## Art Bell, Saturday 9 PM to 1 AM and Sunday 10 PM to 1 AM

A Saturday's Coast to Coast AM whose breaks the clocks survey measures plays on Art Bell's own breaks (`tools/wemp_draft.py`'s `own_pieces()`); the others, on Coast to Coast AM's clock.

| Day | Show | Night of | Title | How it matches | Hours | Breaks |
|---|---|---|---|---|---|---|
| Sat 02 Jan 2027 | Coast to Coast AM | Mon 05 Jan 1998 | BIG UFO Disclosure Show | 1998, 3 days later | 3.34 | the clock |
| Sun 03 Jan 2027 | Midnight in the Desert | Tue 08 Dec 2015 | Dr David Jacobs Alien Experimentation on Humans | Tue 08 Dec 2015: the nearest time of year he has, 26 days off | 2.37 | its own points |

Midnight in the Desert plays on its own points: each hour of the show an hour of the slot, from :06 to :59, its hours turning and its segments ending where its bumper music starts (the clocks survey's measure), else at its thirds and its pauses:

| Sunday | Night of | Its hours begin | Turns heard | Segments ending at its music |
|---|---|---|---|---|
| Sun 03 Jan 2027 | Tue 08 Dec 2015 | 0:00:00, 0:45:26, 1:33:52 | 2 of 2 | 4 of 8 |

Its third hour is the next week's Monday midnight to 1 AM:

| Monday | Its third hour | Night of | From |
|---|---|---|---|
| Mon 28 Dec 2026 | Neil Sanders Modern Mind Control (the Sunday before the first week, drafted for this hour: Mon 07 Dec 2015: the nearest time of year he has, 20 days off) | Mon 07 Dec 2015 | 1:35:27 |

## Heather Wade, Saturday and Sunday nights, 1 to 5 AM

| Night | Episode | Show | How it matches | Hours | Again from the top |
|---|---|---|---|---|---|
| Sun 27 Dec 2026 | Dr Stephen Braude - Psychokinesis | The Kingdom of Nye | Thursday 27 Dec 2018, the same date | 3.98 | — (its own points: 8 stretches, her 7 breaks cut, 27 min) |
| Sat 02 Jan 2027 | Wayne Mallows - Vampyre Tales | Midnight in the Desert | Tuesday 2 Jan 2018, the same date | 3.23 | — (its own points: 8 segments, her 7 breaks as Matt heard them) |

Her nights on their own points (`tools/wemp_points.py`'s `pods_cuts()`, from Matt's calls in `research/wemp/wade_heard.json`: a break he heard as he called it, the others where the commercials he cut lie in them): each break's commercials cut, what's left due where it was, so WEMP's breaks fall where hers did. A night whose breaks weren't found keeps WEMP's top of the hour. The cuts, from and to, hours, minutes and seconds into the file:

- Thu 27 Dec 2018: 0:27:31–0:31:12, 0:57:17–1:00:50, 1:27:45–1:31:32, 1:57:57–2:01:51, 2:28:41–2:32:27, 2:57:37–3:01:35, 3:28:02–3:31:58

Her recordings with her breaks cut out, on their own points (`tools/wemp_points.py`'s `joined()`, from where Matt heard each break, `research/wemp/wade_heard.json`): an hour of hers to an hour of the slot, from :06, her half-hour break between its two segments, the last ending at :59, WEMP's top of the hour where hers was. Her breaks, hours, minutes and seconds into the file, each hour turning at the second of a pair:

- Tue 02 Jan 2018: 0:24:12, 0:47:35 (the hour), 1:11:49, 1:35:33 (the hour), 1:59:17, 2:23:21 (the hour), 2:47:27

## The replays, 5 to 9 AM

| Week of | Saturday: Coast to Coast AM | Sunday: Heather Wade |
|---|---|---|
| 2026-12-28 | Open Lines, 1997-01-01 | Wayne Mallows - Vampyre Tales, 2018-01-02 |
