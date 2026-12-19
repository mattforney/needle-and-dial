# WEMP's weekends: a draft from 2026-12-14, 3 weeks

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
| Sat 19 Dec 2026 | Sat 16 Dec 2006 | same weekday, 2006, 3 days earlier | 1.67 | 29 min |
| Sun 20 Dec 2026 | Sun 19 Dec 2004 | same weekday, 2004, 1 day earlier | 1.54 | 37 min |
| Sat 26 Dec 2026 | Sat 24 Dec 2005 | same weekday, 2005, 2 days earlier | 1.94 | — |
| Sun 27 Dec 2026 | Sun 26 Dec 2004 | same weekday, 2004, 1 day earlier | 1.8 | 21 min |
| Sat 02 Jan 2027 | Sat 03 Jan 2004 | same weekday, 2004, 1 day later | 1.59 | 33 min |
| Sun 03 Jan 2027 | Sun 02 Jan 2005 | same weekday, 2005, 1 day earlier | 1.99 | — |

## RM World Travel, Saturday 7 to 9 PM

| Saturday | Show of | How it matches | Hours | Played |
|---|---|---|---|---|
| Sat 19 Dec 2026 | Sat 21 Dec 2024 | same weekday, 2024, 2 days later | 1.52 | on its own points: 6.0, 5.9 min cut |
| Sat 26 Dec 2026 | Sat 28 Dec 2024 | same weekday, 2024, 2 days later | 1.52 | on its own points: 6.0, 5.9 min cut |
| Sat 02 Jan 2027 | Sat 04 Jan 2025 | same weekday, 2025, 2 days later | 1.52 | on its own points: 6.0, 5.9 min cut |

On its own points (`tools/wemp_weekends.py`'s `maxa_points()`, `tools/wemp_points.py`'s `hour_points()`, from Matt's calls on 21 Dec 2024's two hours, `research/wemp/maxa_heard.json`): each hour from :06, its stretches due where they were, WEMP's breaks where its commercials are cut, and at the break cut out of the recording what the hour lacks, so its last stretch ends at :59. Cut, minutes and seconds into each hour, and the break cut out:

- Sat 19 Dec 2026: hour 1 9:00–10:59, 21:48–22:47, 29:47–32:46, break at 38:47; hour 2 9:00–10:58, 21:48–22:47, 29:47–32:46, break at 38:47
- Sat 26 Dec 2026: hour 1 9:00–10:59, 21:48–22:47, 29:46–32:45, break at 38:47; hour 2 9:00–10:58, 21:48–22:47, 29:46–32:45, break at 38:47
- Sat 02 Jan 2027: hour 1 9:00–10:59, 21:47–22:46, 29:47–32:46, break at 38:47; hour 2 9:00–10:58, 21:48–22:47, 29:47–32:46, break at 38:47

## The Rush Limbaugh Show, Sunday 7 to 10 PM: Friday's three hours again

| Week of | Friday's show of | Hours | Played |
|---|---|---|---|
| 2026-12-14 | Fri 18 Dec 2009 | 1.8 | on his own points, 15 segments |
| 2026-12-21 | Fri 23 Dec 2005 | 1.82 | on his own points, 15 segments |
| 2026-12-28 | Fri 01 Jan 2010 | 1.85 | on his own points, 15 segments |

## Art Bell, Saturday 9 PM to 1 AM and Sunday 10 PM to 1 AM

A Saturday's Coast to Coast AM whose breaks the clocks survey measures plays on Art Bell's own breaks (`tools/wemp_draft.py`'s `own_pieces()`); the others, on Coast to Coast AM's clock.

| Day | Show | Night of | Title | How it matches | Hours | Breaks |
|---|---|---|---|---|---|---|
| Sat 19 Dec 2026 | Coast to Coast AM | Wed 20 Dec 1995 | Emanuel McLittle - Destiny Magazine Publisher | 1995, 1 day later | 2.92 | his own, 7 |
| Sun 20 Dec 2026 | Midnight in the Desert | Tue 08 Dec 2015 | Dr David Jacobs Alien Experimentation on Humans | Tue 08 Dec 2015: the nearest time of year he has, 12 days off | 2.37 | its own points |
| Sat 26 Dec 2026 | Coast to Coast AM | Thu 26 Dec 1996 | HAARP - Nick Begich | same date, 1996 | 2.8 | his own, 7 |
| Sun 27 Dec 2026 | Midnight in the Desert | Mon 07 Dec 2015 | Neil Sanders Modern Mind Control | Mon 07 Dec 2015: the nearest time of year he has, 20 days off | 2.38 | its own points |
| Sat 02 Jan 2027 | Coast to Coast AM | Mon 05 Jan 1998 | BIG UFO Disclosure Show | 1998, 3 days later | 3.34 | the clock |
| Sun 03 Jan 2027 | Midnight in the Desert | Fri 04 Dec 2015 | Open Lines Inhuman Encounter Line | Fri 04 Dec 2015: the nearest time of year he has, 30 days off | 2.34 | its own points |

Midnight in the Desert plays on its own points: each hour of the show an hour of the slot, from :06 to :59, its hours turning and its segments ending where its bumper music starts (the clocks survey's measure), else at its thirds and its pauses:

| Sunday | Night of | Its hours begin | Turns heard | Segments ending at its music |
|---|---|---|---|---|
| Sun 20 Dec 2026 | Tue 08 Dec 2015 | 0:00:00, 0:45:26, 1:33:52 | 2 of 2 | 4 of 8 |
| Sun 27 Dec 2026 | Mon 07 Dec 2015 | 0:00:00, 0:47:30, 1:35:27 | 1 of 2 | 4 of 8 |
| Sun 03 Jan 2027 | Fri 04 Dec 2015 | 0:00:00, 0:45:07, 1:32:28 | 2 of 2 | 7 of 8 |

Its third hour is the next week's Monday midnight to 1 AM:

| Monday | Its third hour | Night of | From |
|---|---|---|---|
| Mon 14 Dec 2026 | Sally Vander Veer Legal Marijuana (the Sunday before the first week, drafted for this hour: Thu 03 Dec 2015: the nearest time of year he has, 10 days off) | Thu 03 Dec 2015 | 1:34:16 |
| Mon 21 Dec 2026 | Dr David Jacobs Alien Experimentation on Humans | Tue 08 Dec 2015 | 1:33:52 |
| Mon 28 Dec 2026 | Neil Sanders Modern Mind Control | Mon 07 Dec 2015 | 1:35:27 |

## Heather Wade, Saturday and Sunday nights, 1 to 5 AM

| Night | Episode | Show | How it matches | Hours | Again from the top |
|---|---|---|---|---|---|
| Sun 13 Dec 2026 | Jason Offutt - Time Travel | The Kingdom of Nye | Thursday 13 Dec 2018, the same date | 3.98 | — (its own points: 8 stretches, her 7 breaks cut, 26 min) |
| Sat 19 Dec 2026 | Terry Lovelace - Incident at Devils Den | The Kingdom of Nye | Wednesday 19 Dec 2018, the same date | 3.99 | — (its own points: 8 stretches, her 7 breaks cut, 27 min) |
| Sun 20 Dec 2026 | Open Lines - Life Changing Paranormal Experiences | The Kingdom of Nye | Thursday 20 Dec 2018, the same date | 3.99 | — (its own points: 8 stretches, her 7 breaks cut, 27 min) |
| Sat 26 Dec 2026 | Dr Stephen Braude - Psychokinesis | The Kingdom of Nye | Thursday 27 Dec 2018, 1 day later | 3.98 | — (its own points: 8 stretches, her 7 breaks cut, 27 min) |
| Sun 27 Dec 2026 | Peter Maxwell Slattery - ECETI Australia | The Kingdom of Nye | Friday 28 Dec 2018, 1 day later | 3.98 | — (its own points: 8 stretches, her 7 breaks cut, 26 min) |
| Sat 02 Jan 2027 | Wayne Mallows - Vampyre Tales | Midnight in the Desert | Tuesday 2 Jan 2018, the same date | 3.23 | — (its own points: 8 segments, her 7 breaks as Matt heard them) |

Her nights on their own points (`tools/wemp_points.py`'s `pods_cuts()`, from Matt's calls in `research/wemp/wade_heard.json`: a break he heard as he called it, the others where the commercials he cut lie in them): each break's commercials cut, what's left due where it was, so WEMP's breaks fall where hers did. A night whose breaks weren't found keeps WEMP's top of the hour. The cuts, from and to, hours, minutes and seconds into the file:

- Thu 13 Dec 2018: 0:27:53–0:31:34, 0:57:11–1:01:07, 1:26:25–1:30:27, 1:59:13–2:03:17, 2:28:04–2:30:56, 2:58:02–3:01:35, 3:27:18–3:31:19
- Wed 19 Dec 2018: 0:27:31–0:31:27, 0:57:35–1:01:13, 1:27:48–1:31:42, 1:58:21–2:02:08, 2:28:25–2:32:11, 2:58:35–3:02:30, 3:27:53–3:31:34
- Thu 20 Dec 2018: 0:27:38–0:31:16, 0:57:24–1:01:20, 1:28:05–1:31:43, 1:57:46–2:01:40, 2:27:52–2:31:33, 2:57:51–3:01:55, 3:27:29–3:31:31
- Thu 27 Dec 2018: 0:27:31–0:31:12, 0:57:17–1:00:50, 1:27:45–1:31:32, 1:57:57–2:01:51, 2:28:41–2:32:27, 2:57:37–3:01:35, 3:28:02–3:31:58
- Fri 28 Dec 2018: 0:27:45–0:31:23, 0:57:49–1:01:35, 1:27:41–1:31:36, 1:57:52–2:01:39, 2:28:32–2:32:28, 2:57:30–3:01:11, 3:27:35–3:31:09

Her recordings with her breaks cut out, on their own points (`tools/wemp_points.py`'s `joined()`, from where Matt heard each break, `research/wemp/wade_heard.json`): an hour of hers to an hour of the slot, from :06, her half-hour break between its two segments, the last ending at :59, WEMP's top of the hour where hers was. Her breaks, hours, minutes and seconds into the file, each hour turning at the second of a pair:

- Tue 02 Jan 2018: 0:24:12, 0:47:35 (the hour), 1:11:49, 1:35:33 (the hour), 1:59:17, 2:23:21 (the hour), 2:47:27

## The replays, 5 to 9 AM

| Week of | Saturday: Coast to Coast AM | Sunday: Heather Wade |
|---|---|---|
| 2026-12-14 | David John Oates - Reversing Harlot the Witch, 1997-12-18 | Terry Lovelace - Incident at Devils Den, 2018-12-19 |
| 2026-12-21 | Mel Waters - Bottomless Hole - Replay Compilation (1-29-02, 12-20-02), 2002-12-25 | Dr Stephen Braude - Psychokinesis, 2018-12-27 |
| 2026-12-28 | Open Lines, 1997-01-01 | Wayne Mallows - Vampyre Tales, 2018-01-02 |
