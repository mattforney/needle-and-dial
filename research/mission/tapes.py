#!/usr/bin/env python3
"""Each mission's Mission Commentary tapes in the order they air, with their files and mission times.

From tapetimes.json (the tape log's rows, timed by the commentary transcripts) and the Archive's files
(survey.json), with what the OCR of the tape log got wrong put right (FILES: a row whose tape number it misread,
or whose file has another name), tapes the log leaves out (ADD) and tapes left out here (DROP). Mission time is
the mission clock, as the commentary gave it: start from the transcript where it places the tape, else the
tape log's; end where the next tape starts. AT sets a tape's times by hand where neither will do.

Writes tapes.json: per mission, [file, seconds, start, end, how the times were found]. Run after tapetimes.py.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timelines as T

hm = lambda s: (-1 if s.startswith('-') else 1) * (int(s.strip('-').split(':')[0]) * 3600 + int(s.split(':')[1]) * 60)

# (tape log row, which time that label appears) -> the file it is
FILES = {
    'Apollo 8': {('OU-AAA', 1): '011-AAA.mp3', ('011-AAA', 1): '017-AAA.mp3'},
    'Apollo 14': {('461-AAA', 2): '467-AAA.mp3', ('481-AAA', 2): '487-AAA.mp3'},
    'Apollo 16': {('661-AAA', 2): '667-AAA.mp3', ('61\\-AAA', 1): '671-AAA.mp3', ('6T0-AAA', 1): '675-AAA.mp3', ('616-AAA', 1): '676-AAA.mp3',
                  ('611-AAA', 1): '677-AAA.mp3', ('69\\-AAA', 1): '691-AAA.mp3',
                  **{(f'{n}-AAA', 1): f'{n}-AAA_Apollo-16_Mission_Audio.mp3' for n in range(703, 711)}},
    'Apollo 17': {('8U-AAA', 1): '811-AAA.mp3'},
}
# tapes on the Archive the log leaves out: after which file, [file, start, end] (h:mm, or None to take from neighbours)
ADD = {
    'Apollo 8': [(None, '000-AAA.mp3', '-0:05', '1:07')],                 # the launch: 1.2 hours to where 001 starts
    'Apollo 10': [('853-AAC.mp3', '854-AAC.mp3', None, None)],
    'Apollo 12': [('378-AAA.mp3', '379-AAA.mp3', '132:55', '136:32'), ('379-AAA.mp3', '380-AAA.mp3', '136:32', '140:04'), ('380-AAA.mp3', '381-AAA.mp3', '140:04', '143:40')],
    'Apollo 16': [('681-AAA.mp3', '682-AAA.mp3', None, None), ('683-AAA.mp3', '686-AAA.mp3', None, None), ('686-AAA.mp3', '687-AAA.mp3', None, None)],
    'Apollo 17': [('807-AAA.mp3', '808-AAA.mp3', '185:42', '189:33')],
}
# left out: Apollo 8's 021 (64:45 to 67:55) is also on 056, the commentary tape that alone has lunar orbit
# insertion; Apollo 10's "Historical" series (094 to 098) repeats its Mission Commentary tapes, and 910 is the
# countdown before 911's launch
DROP = {'Apollo 8': {'021-AAA.mp3'}, 'Apollo 10': {'094-AAA.mp3', '095-AAA.mp3', '910-AAC.mp3'}}
# Apollo 10's tape log gives a tape one commentary number ("MC-397"), its last, not its first: its own times are
# used, which agree with that reading (928 ends at 110:55; commentary 397 is at 110:44)
LOG_ONLY = {'Apollo 10'}
# times by hand (h:mm): where the log and the transcripts leave a tape unplaced or misplaced
AT = {
    'Apollo 8': {'056-AAA.mp3': ('64:45', '71:04'), '023-AAA.mp3': ('71:04', '73:41'), '048-AAA.mp3': ('146:35', '149:15')},
    'Apollo 9': {'065-AAA.mp3': ('-0:30', '4:14'), '074-AAA.mp3': ('74:35', '85:36'), '077-AAA.mp3': ('97:46', '101:59'), '080-AAA.mp3': ('124:00', '141:38')},
    'Apollo 10': {'911-AAC.mp3': ('-1:08', '1:56'), '912-AAC.mp3': ('1:56', '6:04'), '913-AAC.mp3': ('6:04', '13:00'), '914-AAC.mp3': ('13:00', '26:30'),
                  '915-AAC.mp3': ('26:30', '31:37'), '916-AAC.mp3': ('31:37', '45:37'), '917-AAC.mp3': ('45:37', '49:10'), '918-AAC.mp3': ('49:10', '52:39'),
                  '919-AAC.mp3': ('52:39', '59:54'), '923-AAC.mp3': ('79:32', '83:21'), '852-AAC.mp3': ('138:11', '147:26'), '855-AAC.mp3': ('147:26', '150:59'),
                  '853-AAC.mp3': ('150:59', '158:15'), '854-AAC.mp3': ('158:15', '165:31'), '859-AAC.mp3': ('173:14', '176:27'), '861-AAC.mp3': ('190:21', '192:10')},
    'Apollo 12': {'358-AAA.mp3': ('-1:25', '1:48'), '363-AAA.mp3': None, '399-AAA.mp3': ('241:46', '244:40'), '400-AAA.mp3': ('244:40', '246:10')},
    'Apollo 14': {'441-AAA.mp3': ('-0:30', '3:31')},
    'Apollo 15': {'540-AAA.mp3': ('-0:30', '4:11')},
    # Apollo 16, 681 to 687: the transcripts put 681 (commentary 412-426) at 112:22, not the log's 117:20; 683 holds
    # the flag planted in the first moonwalk (clock 120:27), so it comes before the log's 129:39; 684 and 685 are
    # not on the Archive
    'Apollo 16': {'657-AAA.mp3': ('-0:30', '2:50'), '681-AAA.mp3': ('112:22', '117:20'), '682-AAA.mp3': ('117:20', '119:10'), '683-AAA.mp3': ('119:10', '122:23'),
                  '686-AAA.mp3': ('126:30', '129:45'), '687-AAA.mp3': ('129:45', '133:00'), '695-AAA.mp3': ('163:57', '165:50'), '696-AAA.mp3': ('165:50', '168:57'),
                  '697-AAA.mp3': ('168:57', '171:28'), '710-AAA_Apollo-16_Mission_Audio.mp3': ('286:05', '291:16'),
                  # the clock moved forward 24:34 at 202:30 (in 702): 703 starts after it, at the log's 227:34
                  '702-AAA.mp3': ('197:20', '227:34'), '703-AAA_Apollo-16_Mission_Audio.mp3': ('227:34', '238:21')},
    'Apollo 17': {'765-AAA.mp3': ('-1:22', '2:39'), '797-AAA.mp3': ('143:45', '147:04'), '830-AAA.mp3': ('302:23', '305:36')},
}

def main():
    survey = json.load(open(os.path.join(HERE, 'survey.json')))
    items = {x['identifier']: x for x in survey['items'] + survey['outside']}
    tt = json.load(open(os.path.join(HERE, 'tapetimes.json')))
    out = {}
    for mission in ['Apollo 8', 'Apollo 9', 'Apollo 10', 'Apollo 12', 'Apollo 14', 'Apollo 15', 'Apollo 16', 'Apollo 17']:
        item = tt[mission]['item']
        files = {f['name']: f['secs'] for f in items[item]['files']}
        seen, rows = {}, []
        for x in tt[mission]['tapes']:
            seen[x['tape']] = seen.get(x['tape'], 0) + 1
            f = FILES.get(mission, {}).get((x['tape'], seen[x['tape']])) or (x['files'][0]['name'] if x['files'] else None)
            if not f or f not in files or files[f] < 60 or f in DROP.get(mission, set()): continue
            by_tt = x['src'] in ('transcript', 'between') and mission not in LOG_ONLY
            s = x['start'] if by_tt else (x['log'][0] if x['log'][0] not in (None, 0) else None)
            # its end: by the transcripts, where the next tape in the log starts (on the Archive or not); by the log,
            # its own end where the log gives one after its start
            e = x['end'] if by_tt else (x['log'][1] if x['log'][1] and s is not None and x['log'][1] > s else None)
            rows.append({'f': f, 'secs': files[f], 'start': s, 'end': e, 'how': 'transcript' if by_tt else 'log'})
        for after, f, a, b in ADD.get(mission, []):
            i = 0 if after is None else next(k for k, r in enumerate(rows) if r['f'] == after) + 1
            rows.insert(i, {'f': f, 'secs': files[f], 'start': hm(a) if a else None, 'end': hm(b) if b else None, 'how': 'added'})
        for r in rows:
            fix = AT.get(mission, {}).get(r['f'], False)
            if fix: r['start'], r['end'], r['how'] = hm(fix[0]), hm(fix[1]), 'by hand'
        rows = [r for r in rows if r['start'] is not None or AT.get(mission, {}).get(r['f'], 0) is not None]
        rows.sort(key=lambda r: (r['start'] if r['start'] is not None else math.inf))
        for i, r in enumerate(rows):
            nxt = rows[i + 1]['start'] if i + 1 < len(rows) else None
            if r['end'] is None or r['end'] <= r['start']: r['end'] = nxt if nxt is not None else r['start'] + round(r['secs'])
            if nxt is not None and r['end'] > nxt: r['end'] = nxt  # tapes don't overlap
        out[mission] = {'item': item, 'tapes': [[r['f'], round(r['secs']), r['start'], r['end'], r['how']] for r in rows]}
        warn = [r['f'] for r in rows if r['start'] is None or r['end'] <= r['start'] or r['secs'] > r['end'] - r['start'] + 1800]
        print(f"{mission:10} {len(rows):3} tapes, {sum(r['secs'] for r in rows) / 3600:6.1f} h; check: {warn}")
    json.dump(out, open(os.path.join(HERE, 'tapes.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
