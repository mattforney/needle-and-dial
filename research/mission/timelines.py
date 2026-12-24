# SPDX-License-Identifier: MPL-2.0
"""What happens when on each Apollo mission, for titling Mission Control's tapes.

From NASA's mission timelines in Apollo by the Numbers (SP-2000-4029, rev. 2004; history.nasa.gov/SP-4029,
pages Apollo_nnx_Timeline.htm), read 1 December 2026, and its launch times (General Background table).
Times there are true elapsed time from liftoff (they add up to the launch and splashdown GMTs). Apollo 14, 16
and 17 moved their mission clocks forward during the flight to match the flight plan, and NASA's commentary
(and so the tape log) gives the clock as it then read: CLOCK lists those updates, at true elapsed time.

Each event: true elapsed time (h:mm), priority (1 a turning point of the mission, 2 a TV broadcast or a
docking, 3 a lesser moment, 4 a routine burn), the words for a tape's title, and for a long one (a moonwalk, a
spacewalk) its end, so the tapes after the one it starts on carry it on. Moments inside a moonwalk come from
the tape log's notes or the mission's well-known record: Apollo 14's golf, Apollo 15's hammer and feather,
Apollo 16's flag (with the jump salute) and grand prix, Apollo 17's orange soil.
"""

LAUNCH = {
    'Apollo 8': '1968-12-21T12:51:00Z', 'Apollo 9': '1969-03-03T16:00:00Z', 'Apollo 10': '1969-05-18T16:49:00Z',
    'Apollo 11': '1969-07-16T13:32:00Z', 'Apollo 12': '1969-11-14T16:22:00Z', 'Apollo 14': '1971-01-31T21:03:02Z',
    'Apollo 15': '1971-07-26T13:34:00Z', 'Apollo 16': '1972-04-16T17:54:00Z', 'Apollo 17': '1972-12-07T05:33:00Z',
}

# Mission clock updates: (true elapsed time h:mm:ss, seconds added)
CLOCK = {
    'Apollo 14': [('54:53:36', 40 * 60 + 3)],                       # 000:40:02.9 added (launched 40 minutes late)
    'Apollo 16': [('118:06:31', 11 * 60 + 48), ('202:18:12', 24 * 3600 + 34 * 60 + 12)],  # landing delayed; home a day early
    'Apollo 17': [('65:00:00', 2 * 3600 + 40 * 60)],                 # launched 2 h 40 min late
}

EVENTS = {
    'Apollo 8': [
        ('0:00', 1, 'Launch'), ('2:50', 1, 'The burn for the Moon'), ('3:20', 3, 'Leaving the S-IVB behind'),
        ('10:59', 4, 'Midcourse correction'), ('31:10', 2, 'The first TV broadcast'), ('55:02', 2, 'The second TV broadcast'),
        ('55:38', 3, "Into the Moon's pull"), ('60:59', 4, 'Midcourse correction'),
        ('69:08', 1, 'Behind the Moon: lunar orbit insertion'), ('71:40', 2, 'TV from lunar orbit'),
        ('73:35', 4, 'Circularizing the orbit'), ('85:43', 1, 'The Christmas Eve broadcast'),
        ('89:19', 1, 'The burn for home'), ('104:24', 2, 'TV on the way home'), ('127:45', 2, 'The last TV broadcast'),
        ('146:46', 1, 'Entry and splashdown'),
    ],
    'Apollo 9': [
        ('0:00', 1, 'Launch'), ('3:01', 2, 'Docking with Spider'), ('4:08', 3, 'Pulling Spider free'),
        ('5:59', 4, 'The first engine burn'), ('22:12', 4, 'The second engine burn'), ('25:17', 4, 'The third engine burn'),
        ('28:24', 4, 'The fourth engine burn'), ('43:15', 2, 'Into Spider'), ('46:28', 2, 'TV from Spider'),
        ('49:41', 3, "Firing Spider's descent engine"), ('54:26', 4, 'The fifth engine burn'),
        ('72:59', 1, "Schweickart's spacewalk", '73:46'), ('74:58', 2, 'TV from Spider'), ('92:39', 2, 'Spider undocks'),
        ('93:47', 1, "Spider's flight alone", '99:02'), ('96:16', 3, 'Staging'), ('99:02', 1, 'Rendezvous and docking'),
        ('101:22', 3, "Spider's ascent stage set loose"), ('123:25', 4, 'The sixth engine burn'),
        ('169:39', 4, 'The seventh engine burn'), ('240:31', 1, 'Entry and splashdown'),
    ],
    'Apollo 10': [
        ('0:00', 1, 'Launch'), ('2:39', 1, 'The burn for the Moon'), ('3:06', 2, 'Docking with Snoopy, on color TV'),
        ('5:06', 2, 'Color TV from Charlie Brown'), ('7:11', 2, 'TV from Charlie Brown'), ('26:32', 4, 'Midcourse correction'),
        ('27:00', 2, 'TV from Charlie Brown'), ('48:00', 3, 'TV from Charlie Brown'), ('53:35', 2, 'TV from Charlie Brown'),
        ('61:50', 3, "Into the Moon's pull"), ('72:37', 2, 'TV of the approaching Moon'),
        ('75:55', 1, 'Lunar orbit insertion'), ('80:44', 2, 'TV from lunar orbit'), ('81:30', 3, 'Into Snoopy'),
        ('95:02', 3, 'Into Snoopy'), ('98:11', 1, 'Snoopy undocks'), ('100:41', 1, "Snoopy's low pass over the landing site"),
        ('102:44', 1, 'Snoopy tumbles at staging'), ('106:22', 1, 'Rendezvous and docking'), ('108:24', 3, 'Snoopy set loose'),
        ('132:07', 2, 'TV from lunar orbit'), ('137:36', 1, 'The burn for home'), ('137:50', 2, 'TV of the receding Moon'),
        ('147:23', 2, 'TV on the way home'), ('152:29', 2, 'TV on the way home'), ('173:27', 2, 'TV on the way home'),
        ('186:51', 2, 'The last TV broadcast'), ('188:49', 4, 'Midcourse correction'), ('191:48', 1, 'Entry and splashdown'),
    ],
    'Apollo 12': [
        ('0:00', 1, 'Launch, and the lightning strikes'), ('2:53', 1, 'The burn for the Moon'),
        ('3:25', 2, 'Docking with Intrepid, on TV'), ('30:18', 2, 'TV from Yankee Clipper'), ('30:52', 4, 'Midcourse correction'),
        ('62:52', 2, 'TV from Yankee Clipper'), ('68:30', 3, "Into the Moon's pull"), ('83:25', 1, 'Lunar orbit insertion'),
        ('84:00', 2, 'TV from lunar orbit'), ('103:45', 3, 'Into Intrepid'), ('107:54', 2, 'Intrepid undocks'),
        ('110:20', 1, 'The landing in the Ocean of Storms'), ('115:10', 1, 'The first moonwalk', '119:06'),
        ('131:32', 1, 'The second moonwalk: Surveyor 3', '135:22'), ('142:03', 1, 'Liftoff from the Moon'),
        ('145:36', 2, 'Docking with Yankee Clipper'), ('147:59', 3, 'Intrepid set loose'), ('159:04', 4, 'A plane change'),
        ('172:27', 1, 'The burn for home'), ('172:45', 2, 'TV of the receding Moon'), ('188:27', 4, 'Midcourse correction'),
        ('224:07', 2, 'The last TV broadcast'), ('241:21', 4, 'Midcourse correction'), ('244:22', 1, 'Entry and splashdown'),
    ],
    'Apollo 14': [
        ('0:00', 1, 'Launch'), ('2:34', 1, 'The burn for the Moon'), ('3:13', 1, 'Six tries to dock with Antares'),
        ('11:00', 2, 'TV: a look at the docking probe'), ('30:36', 4, 'Midcourse correction'), ('60:05', 2, 'TV from Antares'),
        ('66:09', 3, "Into the Moon's pull"), ('76:58', 4, 'Midcourse correction'), ('81:56', 1, 'Lunar orbit insertion'),
        ('86:10', 3, 'Descent orbit insertion'), ('101:20', 3, 'Into Antares'), ('103:47', 2, 'Antares undocks'),
        ('107:58', 1, 'The abort switch, then the landing at Fra Mauro'), ('113:39', 1, 'The first moonwalk', '118:27'),
        ('131:08', 1, 'The second moonwalk: Cone Crater', '135:42'),
        ('135:08', 1, 'The second moonwalk: golf on the Moon'), ('141:45', 1, 'Liftoff from the Moon'),
        ('143:32', 2, 'Docking with Kitty Hawk'), ('148:36', 1, 'The burn for home'), ('165:34', 4, 'Midcourse correction'),
        ('171:30', 2, 'TV: experiments in weightlessness'), ('194:29', 2, 'The last TV broadcast'),
        ('215:47', 1, 'Entry and splashdown'),
    ],
    'Apollo 15': [
        ('0:00', 1, 'Launch'), ('2:50', 1, 'The burn for the Moon'), ('3:25', 2, 'Docking with Falcon, on TV'),
        ('28:40', 4, 'Midcourse correction'), ('34:55', 2, 'TV from Endeavour and Falcon'), ('63:55', 3, "Into the Moon's pull"),
        ('73:31', 4, 'Midcourse correction'), ('74:06', 3, 'The science bay door comes off'),
        ('78:31', 1, 'Lunar orbit insertion'), ('82:39', 3, 'Descent orbit insertion'), ('95:00', 2, 'TV of the landing site'),
        ('100:14', 2, 'Falcon undocks, at the second try'), ('104:30', 1, 'The landing at Hadley'),
        ('106:42', 1, 'Scott stands up in the hatch'), ('119:39', 1, 'The first moonwalk, and the rover', '126:11'),
        ('142:14', 1, 'The second moonwalk: the Apennine Front', '149:27'), ('163:18', 1, 'The third moonwalk', '168:08'),
        ('167:22', 1, 'The third moonwalk: the hammer and the feather'),
        ('171:30', 1, 'Liftoff from the Moon, on TV'), ('173:36', 2, 'Docking with Endeavour'),
        ('179:30', 3, 'Falcon set loose'), ('222:39', 2, 'A subsatellite left in lunar orbit'),
        ('223:48', 1, 'The burn for home'), ('241:57', 1, "Worden's spacewalk", '242:36'), ('269:00', 3, 'An eclipse of the Moon'),
        ('291:56', 4, 'Midcourse correction'), ('294:58', 1, 'Entry and splashdown'),
    ],
    'Apollo 16': [
        ('0:00', 1, 'Launch'), ('2:39', 1, 'The burn for the Moon'), ('3:10', 2, 'Docking with Orion, on TV'),
        ('7:18', 2, 'Particles streaming from Orion'), ('25:05', 2, 'An experiment in electrophoresis'), ('30:39', 4, 'Midcourse correction'),
        ('33:00', 3, 'Into Orion'), ('59:19', 3, "Into the Moon's pull"), ('69:59', 3, 'The science bay door comes off'),
        ('74:28', 1, 'Lunar orbit insertion'), ('78:33', 3, 'Descent orbit insertion'), ('96:13', 2, 'Orion undocks'),
        ('97:40', 1, "Casper's engine trouble: the landing on hold"), ('104:17', 1, 'The landing at Descartes'),
        ('118:53', 1, 'The first moonwalk', '126:04'), ('142:39', 1, 'The second moonwalk: Stone Mountain', '150:02'),
        ('165:31', 1, 'The third moonwalk: North Ray Crater', '171:11'),
        ('120:15', 1, 'The first moonwalk: the flag, and a jump salute'), ('124:54', 1, 'The first moonwalk: the grand prix'), ('175:15', 1, 'Liftoff from the Moon, on TV'),
        ('177:41', 2, 'Docking with Casper'), ('195:00', 3, 'Orion set loose'), ('200:21', 1, 'The burn for home'),
        ('202:57', 2, 'TV from Casper'), ('214:35', 4, 'Midcourse correction'), ('218:39', 1, "Mattingly's spacewalk", '220:03'),
        ('243:35', 2, 'A press conference from space'), ('262:37', 4, 'Midcourse correction'), ('265:37', 1, 'Entry and splashdown'),
    ],
    'Apollo 17': [
        ('0:00', 1, 'The night launch'), ('3:18', 1, 'The burn for the Moon'), ('3:50', 2, 'Docking with Challenger, on TV'),
        ('35:29', 4, 'Midcourse correction'), ('40:10', 3, 'Into Challenger'), ('42:55', 3, 'Heat flow and convection'),
        ('70:37', 3, "Into the Moon's pull"), ('81:32', 3, 'The science bay door comes off'),
        ('86:14', 1, 'Lunar orbit insertion'), ('90:31', 3, 'Descent orbit insertion'), ('107:47', 2, 'Challenger undocks'),
        ('110:09', 1, 'The landing at Taurus-Littrow'), ('114:21', 1, 'The first moonwalk', '121:33'),
        ('137:55', 1, 'The second moonwalk', '145:32'), ('160:52', 1, 'The third moonwalk', '168:07'),
        ('142:46', 1, 'The second moonwalk: orange soil'),
        ('185:21', 1, 'Liftoff from the Moon, on TV'), ('187:37', 2, 'Docking with America'), ('191:18', 3, 'Challenger set loose'),
        ('234:02', 1, 'The burn for home'), ('254:54', 1, "Evans's spacewalk", '256:00'), ('281:20', 2, 'A press conference from space'),
        ('298:38', 4, 'Midcourse correction'), ('301:38', 1, 'Entry and splashdown'),
    ],
}

# Where a mission is: the stretch of mission it falls in, by the events that bound each (true elapsed time).
PHASES = {
    'Apollo 8': [('0:00', 'Earth orbit'), ('2:56', 'Translunar coast'), ('69:08', 'In lunar orbit'), ('89:22', 'Homeward'), ('146:46', 'Entry')],
    'Apollo 9': [('0:00', 'In Earth orbit')],
    'Apollo 10': [('0:00', 'Earth orbit'), ('2:39', 'Translunar coast'), ('75:55', 'In lunar orbit'), ('137:39', 'Homeward'), ('191:48', 'Entry')],
    'Apollo 12': [('0:00', 'Earth orbit'), ('2:53', 'Translunar coast'), ('83:25', 'In lunar orbit'), ('110:32', 'On the Moon'), ('142:03', 'In lunar orbit'), ('172:29', 'Homeward'), ('244:22', 'Entry')],
    'Apollo 14': [('0:00', 'Earth orbit'), ('2:34', 'Translunar coast'), ('81:56', 'In lunar orbit'), ('108:15', 'On the Moon'), ('141:45', 'In lunar orbit'), ('148:38', 'Homeward'), ('215:47', 'Entry')],
    'Apollo 15': [('0:00', 'Earth orbit'), ('2:56', 'Translunar coast'), ('78:31', 'In lunar orbit'), ('104:42', 'On the Moon'), ('171:37', 'In lunar orbit'), ('223:51', 'Homeward'), ('294:58', 'Entry')],
    'Apollo 16': [('0:00', 'Earth orbit'), ('2:39', 'Translunar coast'), ('74:28', 'In lunar orbit'), ('104:29', 'On the Moon'), ('175:31', 'In lunar orbit'), ('200:24', 'Homeward'), ('265:37', 'Entry')],
    'Apollo 17': [('0:00', 'Earth orbit'), ('3:18', 'Translunar coast'), ('86:14', 'In lunar orbit'), ('110:21', 'On the Moon'), ('185:21', 'In lunar orbit'), ('234:04', 'Homeward'), ('301:38', 'Entry')],
}
