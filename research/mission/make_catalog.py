#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Writes catalog/mission.json, Mission Control's catalog, from the survey (survey.json: files and their lengths),
NASA's tape log (commentary.json: each commentary tape's mission elapsed time) and the choices below.

  m  missions, in the order they air: name, Archive item, launch time (GMT), and the tapes, each
     "file|seconds|mission time at its start|at its end|title" (mission time in seconds from liftoff)
  p  programs that go between tapes (10 to 55 minutes): "file|seconds|title|date", by Archive item, with
     the series or source (x) where there is one
  s  short pieces for the last minutes before the next tape (under 10 minutes), the same way
  h  Archive items whose files are raw control-room recordings, played through the hum filter

Titles name what happens on each tape: Apollo 11's by hand, from NASA's Apollo 11 timeline (SP-4029) and the tape
log's notes; the other missions' from timelines.py (the same source for each), as title() below sets out.
Dates are left out where the Archive's own disagree with the series' numbering.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
survey = json.load(open(os.path.join(HERE, 'survey.json')))
items = {x['identifier']: x for x in survey['items'] + survey['outside']}
secs = lambda item, f: math.ceil(next(x['secs'] for x in items[item]['files'] if x['name'] == f))

# Apollo 11's Mission Commentary tapes in order, with the end of the mission: mission time as the tape log
# gives it (h:mm), corrected where its OCR garbled it (164 and 165 meet at 55:00), and a title for each.
A11 = [
    ('155-AAA', '-1:30', '2:52', 'Launch, and the burn for the Moon'),
    ('156-AAA', '2:53', '6:25', 'Docking with the lunar module'),
    ('157-AAA', '6:25', '10:16', 'Translunar coast'),
    ('158-AAA', '10:16', '23:51', 'The first TV broadcast, then the first rest'),
    ('159-AAA', '23:51', '27:08', 'Midcourse correction'),
    ('160-AAA', '27:08', '30:14', 'Translunar coast, day two'),
    ('161-AAA', '30:14', '34:36', 'TV from Apollo 11'),
    ('162-AAA', '34:36', '48:49', 'A rest, then day three'),
    ('163-AAA', '48:49', '53:05', 'Translunar coast, day three'),
    ('164-AAA', '53:05', '55:00', 'Preparing to enter the lunar module'),
    ('165-AAA', '55:00', '58:01', 'Inside Eagle, on TV'),
    ('166-AAA', '58:01', '61:39', 'The crew plays music'),
    ('167-AAA', '61:39', '73:55', "Into the Moon's pull"),
    ('168-AAA', '73:55', '77:34', 'Lunar orbit insertion'),
    ('169-AAA', '77:34', '82:30', 'TV from lunar orbit'),
    ('170-AAA', '82:30', '85:23', 'In lunar orbit'),
    ('171-AAA', '85:23', '98:16', 'The night before the landing'),
    ('172-AAA', '98:16', '102:12', 'Undocking'),
    ('173-AAA', '102:12', '106:17', 'The landing'),
    ('174-AAA', '106:17', '109:21', 'Preparing for the moonwalk'),
    ('175-AAA', '109:21', '111:37', 'The moonwalk'),
    ('176-AAA', '111:37', '113:31', 'After the moonwalk'),
    ('177-AAA', '113:31', '123:05', 'A night on the Moon'),
    ('178-AAA', '123:05', '126:55', 'Liftoff from the Moon'),
    ('179-AAA', '126:55', '132:38', 'Docking with Columbia'),
    ('180-AAA', '132:38', '135:32', 'The burn for home'),
    ('181-AAA', '135:32', '148:59', 'Homeward'),
    ('182-AAA', '148:59', '151:27', 'Midcourse correction'),
    ('183-AAA', '151:27', '156:34', 'TV from Columbia'),
    ('184-AAA', '156:34', '173:00', 'Homeward, day seven'),
    ('185-AAA', '173:00', '177:12', 'Homeward, day eight'),
    ('186-AAA', '177:12', '179:50', 'The farewell broadcast'),
    ('187-AAA', '179:50', '190:11', 'The last night out'),
    ('188-AAA', '190:11', '193:23', 'Approaching Earth'),
    ('313-AAA', '193:23', '195:30', 'Entry and splashdown'),  # "Air to Ground thru Splashdown"; splashdown at 195:18:35
]
hm = lambda s: (-1 if s.startswith('-') else 1) * (int(s.strip('-').split(':')[0]) * 3600 + int(s.split(':')[1]) * 60)
apollo11 = {'n': 'Apollo 11', 'i': 'Apollo11Audio', 'L': '1969-07-16T13:32:00Z',
            't': [f"{t}.mp3|{secs('Apollo11Audio', t + '.mp3')}|{hm(a)}|{hm(b)}|{title}" for t, a, b, title in A11]}

def group(item, rows, x=None):
    g = {'i': item, 'e': [f"{f}|{secs(item, f)}|{t}|{d}" for f, t, d in rows]}
    if x: g['x'] = x
    return g

HL = 'NasaAudioHighlightReels'
programs = [
    group(HL, [('Apollo7Highlights.mp3', 'Apollo 7 highlights', '1968'), ('Apollo8Highlights.mp3', 'Apollo 8 highlights', '1968'),
               ('Apollo9Highlights.mp3', 'Apollo 9 highlights', '1969'), ('Apollo10Highlights.mp3', 'Apollo 10 highlights', '1969'),
               ('Apollo12Highlights.mp3', 'Apollo 12 highlights', '1969'), ('Apollo13Highlights.mp3', 'Apollo 13 highlights', '1970'),
               ('Apollo14Highlights.mp3', 'Apollo 14 highlights', '1971'), ('Apollo15Highlights.mp3', 'Apollo 15 highlights', '1971'),
               ('Apollo16Highlights.mp3', 'Apollo 16 highlights', '1972'), ('Apollo17Highlights.mp3', 'Apollo 17 highlights', '1972'),
               ('ProjectMercuryHighlights.mp3', 'Project Mercury highlights', '1961–1963'), ('ProjectGeminiHighlights.mp3', 'Project Gemini highlights', '1965–1966'),
               ('Sound-Bite_Random-Mercury-Launch-Clips.mp3', 'Mercury launches', '1961–1963'),
               ('JFK-Rice-Speech.mp3', 'President Kennedy at Rice University: “We choose to go to the Moon”', '1962-09-12')], 'NASA highlight reels'),
    group('NASA218', [('NASA 218 cleaned-levelated.mp3', 'NASA Special Report 218, with The Space Story 998 to 1001', '1982')], 'NASA radio'),
    group('NASA222_Apollo13', [('NASA 222 cleaned-levelated.mp3', 'NASA Special Report 222: Apollo 13, with The Space Story 1014 to 1017', '1983')], 'NASA radio'),
    group('NASA223', [('NASA 223 cleaned-levelated.mp3', 'NASA Special Report 223, with The Space Story 1018 to 1021', '1983')], 'NASA radio'),
    group('NASA224', [('NASA 224 cleaned-levelated.mp3', 'NASA Special Report 224: Sally Ride, with The Space Story 1022 to 1025', '')], 'NASA radio'),
    group('NASA225', [('NASA 225 cleaned-levelated.mp3', 'NASA Special Report 225, with The Space Story 1026 to 1029', '1983')], 'NASA radio'),
    group('NASA227', [('NASA 227 cleaned-levelated.mp3', 'NASA Special Report 227, with The Space Story 1034 to 1037', '1983')], 'NASA radio'),
    # NASA230 (Special Report 230, with The Space Story 1046 to 1049, 1983) is out for now: on 30 Nov 2026 its
    # file stalled on the Archive's servers in six tries over two measuring runs, so a listener's phone would stall
    # on it too. Put it back once it downloads.
    group('NASA231', [('NASA 231 cleaned-levelated.mp3', 'NASA Special Report 231, with The Space Story 1050 to 1053', '1984')], 'NASA radio'),
    group('NASA232', [('NASA 232 cleaned-levelated.mp3', 'NASA Special Report 232, with The Space Story 1056 to 1059', '1984')], 'NASA radio'),
    group('NASA233', [('NASA 233 cleaned-levelated.mp3', 'NASA Special Report 233, with The Space Story 1060 to 1063', '1984')], 'NASA radio'),
    group('NASA234', [('NASA 234 cleaned-levelated.mp3', 'NASA Special Report 234, with The Space Story 1064 to 1067', '1984')], 'NASA radio'),
    group('NASA235', [('NASA 235 cleaned-levelated.mp3', 'NASA Special Report 235, with The Space Story 1068 to 1071', '1984')], 'NASA radio'),
    group('NASA237', [('NASA 237 cleaned-levelated.mp3', 'NASA Special Report 237, with The Space Story 1076 to 1079', '1984')], 'NASA radio'),
    group('NASA238', [('NASA 238 cleaned-levelated.mp3', 'NASA Special Report 238, with The Space Story 1080 to 1083', '1984')], 'NASA radio'),
    group('NASA239', [('NASA 239 cleaned-levelated.mp3', 'NASA Special Report 239, with The Space Story 1084 to 1087', '1984')], 'NASA radio'),
    group('NASA240', [('NASA 240 cleaned-levelated.mp3', 'NASA Special Report 240, with The Space Story 1088 to 1091', '1984')], 'NASA radio'),
    group('NASA242', [('NASA 242 cleaned-levelated.mp3', 'NASA Special Report 242, with The Space Story 1096 to 1099', '1985')], 'NASA radio'),
    group('NASA246', [('NASA 246 cleaned-levelated.mp3', 'NASA Special Report 246, with The Space Story 1112 to 1115', '1985')], 'NASA radio'),
    group('NASASpaceStory1074_Apollo11', [('NASA Space Story 1074 cleaned-levelated.mp3', 'The Space Story 1074: Apollo 11', '1984')], 'NASA radio'),
    group('NASASpaceStory1030', [('NASA Space Story 1030 cleaned-levelated.mp3', 'The Space Story 1030 to 1033', '1983')], 'NASA radio'),
    group('NASASpaceStory59Apollo12', [('NASASpaceStory59Apollo12.mp3', 'The Space Story 59: Apollo 12', '')], 'NASA radio'),
    group('NASASpaceNote8', [('NASA Space Note 81 fixed-cleaned-levelated.mp3', 'NASA Space Note 81', '1984')], 'NASA radio'),
    group('NASASpaceNote80', [('NASA Space Note 80 cleaned-levelated.mp3', 'NASA Space Note 80', '1984')], 'NASA radio'),
    group('FirstSevenAstronautsPressConference', [('491-AAF.mp3', 'The Mercury Seven meet the press, part 1', '1959-04-09'), ('492-AAF.mp3', 'The Mercury Seven meet the press, part 2', '1959-04-09')], 'Press conference'),
    group('14NewAstronautsPressConference', [('492-AAI.mp3', 'NASA introduces fourteen new astronauts', '1963')], 'Press conference'),
    group('Apollo11Audio', [('550-AAG.mp3', 'Apollo 11: the landing, from Mission Control', '1969-07-20'), ('963-AAE.mp3', "Apollo 11: the landing, on the Flight Director's loop", '1969-07-20'),
                            ('938-AAG.mp3', 'Apollo 11: the moonwalk, air-to-ground', '1969-07-20'),
                            ('Apollo11OnboardAudioHighlightClip2.mp3', 'Apollo 11 onboard recording 2', '1969'), ('Apollo11OnboardAudioHighlightClip3.mp3', 'Apollo 11 onboard recording 3', '1969'),
                            ('Apollo11OnboardAudioHighlightClip5.mp3', 'Apollo 11 onboard recording 5', '1969')], 'Apollo 11 recordings'),
]
# Launch sounds and famous moments, for the last minutes before a tape: real launches and lines only (no
# generic rumble), and not Challenger's last call.
LAUNCH = [('Launch-sound_apollo11LiftoffFar.mp3', 'Apollo 11 lifts off', '1969-07-16'), ('Launch-sound_atlasCountdownn.mp3', 'An Atlas countdown', ''),
          ('Launch-sound_atlasLiftoff.mp3', 'An Atlas lifts off', ''), ('Launch-sound_atlas_agenaLiftoff6_1_1966.mp3', 'An Atlas-Agena lifts off', '1966-06-01'),
          ('Launch-Sound_Centaur-Launch-12_11_1964.mp3', 'A Centaur launch', '1964-12-11'), ('Launch-Sound_Thor-Liftoff-10_28_1965.mp3', 'A Thor lifts off', '1965-10-28'),
          ('Launch-Sound_Saturn-I-B-5_25_1973.mp3', 'A Saturn IB launch: Skylab 2', '1973-05-25'), ('Launch-Sound_Redstone-Launch.mp3', 'A Redstone launch', ''),
          ('Launch-Sound_Juno-Launch.mp3', 'A Juno launch', ''), ('Launch-Sound_Jupiter-Launch.mp3', 'A Jupiter launch', ''),
          ('Launch-Sound_GT-12-Launch-Comm.mp3', 'Gemini 12: launch communications', '1966-11-11'), ('Launch-Sound_STS-1-Launch.mp3', 'The first Space Shuttle launch', '1981-04-12')]
QUOTES = [('Sound-Bite_Apollo-11_Eagle-has-Landed_Quote.mp3', '“The Eagle has landed”', '1969-07-20'), ('Sound-Bite_One-Small-Step.mp3', '“One small step”', '1969-07-20'),
          ('Sound-Bite_Apollo-11_We-Came-in-peace-for-all-mankind_Quote.mp3', '“We came in peace for all mankind”', '1969-07-20'),
          ('Sound-Bite_Apollo-11-Liftoff.mp3', 'Apollo 11: liftoff', '1969-07-16'), ('Sound-Bite_Apollo-13-Initial-Problem-Call.mp3', 'Apollo 13: “Houston, we’ve had a problem”', '1970-04-13'),
          ('Sound-Bite_Apollo-13-Problem-Highlights.mp3', 'Apollo 13: the problem', '1970-04-13'), ('Sound-Bite_Ed-White-First-EVA.mp3', 'Gemini 4: Ed White’s spacewalk', '1965-06-03'),
          ('Sound-Bite_Ed-White_GET-BACK-IN.mp3', 'Gemini 4: “Get back in”', '1965-06-03'), ('Sound-Bite_Go-no-go.mp3', 'Go, no-go', ''),
          ('Sound-Bite_JFK-Rice-1961_We-choose-to-go-to-the-moon_Quote.mp3', '“We choose to go to the Moon”', '1962-09-12'),
          ('Sound-Bite_Mercury-6_God-Speed-John-Glenn_Quote.mp3', '“Godspeed, John Glenn”', '1962-02-20'), ('Sound-Bite_Mercury-6_Zero-G-I-Feel-Fine_Quote.mp3', 'John Glenn: “Zero G, and I feel fine”', '1962-02-20'),
          ('Sound-Bite_STS-41B_McCandless-Heck-of-a-big-leap_Quote.mp3', 'Bruce McCandless: “a heck of a big leap”', '1984-02-07')]
shorts = [
    group(HL, LAUNCH + QUOTES, 'NASA sound'),
    group('NASASpaceStory208Apollo4', [('NASASpaceStory208Apollo4.mp3', 'The Space Story 208: Apollo 4', '')], 'NASA radio'),
    group('NASASpaceStory319Apollo12', [('NASASpaceStory319Apollo12.mp3', 'The Space Story 319: Apollo 12', '')], 'NASA radio'),
    group('TheSpaceStory305MarinerMarsFlyBy', [('The-Space-Story-305_Mariner-Mars-Fly-By.mp3', 'The Space Story 305: Mariner flies past Mars', '')], 'NASA radio'),
    group('NASASpaceStory1054', [('NASA 1054 cleaned-levelated.mp3', 'The Space Story 1054 and 1055', '1984')], 'NASA radio'),
    group('Apollo11Audio', [('Apollo11OnboardAudioHighlightClip1.mp3', 'Apollo 11 onboard recording 1', '1969'), ('Apollo11OnboardAudioHighlightClip4.mp3', 'Apollo 11 onboard recording 4', '1969'),
                            ('3172.mp3', 'Apollo 11: go, no-go for lunar orbit, the landing and liftoff', '1969')], 'Apollo 11 recordings'),
]
# The other missions' tapes (tapes.py: files and mission clock), each titled by what happens in it
# (timelines.py, NASA's mission timelines): a turning point of the mission that happens in the tape (two, if
# there are two, "A, then B"), else a long one (a moonwalk) it is still in, else a TV broadcast or docking, else a
# lesser moment or routine burn, else where the mission is ("Translunar coast"). NOTES puts what the tape log
# says a tape holds before all of that.
sys.path.insert(0, HERE)
import timelines as TL
# h:mm or h:mm:ss: zip stops at the shorter, so an h:mm takes hours and minutes
hms = lambda s: (-1 if s.startswith('-') else 1) * sum(int(x) * k for x, k in zip(s.strip('-').split(':'), (3600, 60, 1), strict=False))
clock = lambda mission, real: real + sum(add for at, add in TL.CLOCK.get(mission, []) if real >= hms(at))
NOTES = {'400-AAA.mp3': 'President Nixon calls the crew'}  # Apollo 12: "Mission Commentary through President Nixon's Phone Call"
KEEP = ('Snoopy', 'Spider', 'Schweickart', 'Scott', 'Casper', 'Mattingly', 'Worden', 'Evans', 'Intrepid', 'Falcon', 'Orion', 'Challenger',
        'Antares', 'Charlie', 'TV', 'Color')

def lower(label):
    return label if label.startswith(KEEP) else label[0].lower() + label[1:]

def title(mission, a, b, f):
    if f in NOTES: return NOTES[f]
    ev = sorted((clock(mission, hms(e[0])), e[1], e[2], clock(mission, hms(e[3])) if len(e) > 3 else None) for e in TL.EVENTS[mission])
    inside = [e for e in ev if a <= e[0] < b]
    top = [e for e in inside if e[1] == 1]
    if top:
        first, *more = top
        if more and len(first[2]) + len(more[-1][2]) < 56: return first[2] + ', then ' + lower(more[-1][2])
        return first[2]
    going = [e for e in ev if e[3] and e[0] < a and e[3] - a >= 600]  # a moonwalk still going, for 10 minutes or more of the tape
    if going: return going[-1][2] + ', continued'
    if inside: return min(inside, key=lambda e: (e[1], e[0]))[2]
    mid = (a + b) / 2
    return [name for t, name in sorted((clock(mission, hms(t)), name) for t, name in TL.PHASES[mission]) if t <= mid][-1]

def mission(name):
    t = json.load(open(os.path.join(HERE, 'tapes.json')))[name]
    return {'n': name, 'i': t['item'], 'L': TL.LAUNCH[name], 't': [f"{f}|{math.ceil(secs)}|{a}|{b}|{title(name, a, b, f)}" for f, secs, a, b, how in t['tapes']]}

missions = [mission('Apollo 8'), mission('Apollo 9'), mission('Apollo 10'), apollo11, mission('Apollo 12'), mission('Apollo 14'), mission('Apollo 15'),
            mission('Apollo 16'), mission('Apollo 17')]
# The hum filter: the missions whose tapes carry 60 Hz mains hum (hum.json: Apollo 9, 10, 11 and 12; not 8 or 14 to 17)
cat = {'k': 'mission', 'm': missions, 'p': programs, 's': shorts, 'h': ['Apollo9', 'Apollo10', 'Apollo11Audio', 'Apollo12Audio']}
# checks: every file is on the Archive and plays; programs fit between tapes; shorts are short
for g in programs:
    for e in g['e']:
        d = int(e.split('|')[1]); assert 600 <= d <= 55 * 60, (g['i'], e)
for g in shorts:
    for e in g['e']:
        d = int(e.split('|')[1]); assert d < 600, (g['i'], e)
out = os.path.join(ROOT, 'catalog', 'mission.json')
with open(out, 'w', encoding='utf-8') as f:
    f.write('{"k":"mission",\n"m":[\n' + ',\n'.join(json.dumps(m, ensure_ascii=False) for m in cat['m']) + '],\n'
            '"p":[\n' + ',\n'.join(json.dumps(g, ensure_ascii=False) for g in programs) + '],\n'
            '"s":[\n' + ',\n'.join(json.dumps(g, ensure_ascii=False) for g in shorts) + '],\n'
            '"h":' + json.dumps(cat['h']) + '}\n')
json.load(open(out))
n = lambda gs: sum(len(g['e']) for g in gs)
hours = lambda gs, k: sum(int(e.split('|')[1]) for g in gs for e in g['e']) / 3600
print(', '.join(f"{m['n']} {len(m['t'])} tapes" for m in missions) + f"; {sum(int(t.split('|')[1]) for m in missions for t in m['t']) / 3600:.0f} h of tapes; "
      f"{n(programs)} programs, {hours(programs, 0):.1f} h; {n(shorts)} short pieces, {hours(shorts, 0) * 60:.0f} min → {os.path.relpath(out, ROOT)}")
