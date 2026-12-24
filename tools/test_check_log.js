// SPDX-License-Identifier: MPL-2.0
// Tests for tools/check_log.js on real logs (a friend's iPhone, desktop browsers, headless Chrome) and on
// made-up two-hour logs, good and bad.
const fs = require('fs');
const path = require('path');
const { check } = require('./check_log');

let fail = 0;
const expect = (name, cond, r) => { if (!cond) { fail++; console.log('FAIL', name); if (r) console.log(r.report.split('\n').map((l) => '     | ' + l).join('\n')); } };

// A made-up Brave-on-Android session: power on, tune in, lock, a record every `every` seconds that
// starts `wait` seconds after its change, a heartbeat every 30 s, then unlock. `edit` can change
// the timed events before they're written out.
function synth({ start = 14 * 3600 + 30 * 60, hours = 2.02, every = 180, wait = 0.8, edit } = {}) {
  const ev = [], at = (t, msg, bg = true) => ev.push({ t, msg, bg });
  const ua = 'Mozilla/5.0 (Linux; Android 14; moto g power 5G - 2024) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
  let t = start;
  at(t, 'page loaded · build 44a2955 2026-11-26 08:04Z · ' + ua, false); at(t + 0.1, 'browser is Brave', false);
  at(t + 5, 'audio through Web Audio, with keep-alive', false); at(t + 5.1, '→ silence (power on)', false); at(t + 5.11, 'power on', false); at(t + 5.2, 'playing silence', false);
  at(t + 6, 'tuned to WGPN 1340 AM', false); at(t + 6.01, '→ WGPN music “Song 0” at 30 of 200 s, aiming 3.0 s ahead', false); at(t + 6.9, 'playing media after 0.9 s, 0.4 s ahead of the schedule', false);
  const lock = t + 10, unlock = lock + hours * 3600;
  at(lock, 'page hidden');
  for (let k = 1, c = lock + 60; c < unlock - 30; k++, c += every) { at(c, `→ WGPN music “Song ${k}” at 0 of ${every} s`); at(c + 0.1, 'buffering'); at(c + wait, 'playing media'); }
  for (let b = lock + 30; b < unlock; b += 30) at(b, `still here: media at ${((b - lock) % every).toFixed(1)} s, playing, ready 4, keep-alive on, engine running, ticks 1/2`);
  at(unlock, 'page visible', false);
  const evs = edit ? edit(ev) || ev : ev;
  evs.sort((a, b) => a.t - b.t);
  const clock = (s) => { s = ((s % 86400) + 86400) % 86400; const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = Math.floor(s % 60), ms = Math.round((s % 1) * 1000) % 1000; return [h, m, x].map((v) => String(v).padStart(2, '0')).join(':') + '.' + String(ms).padStart(3, '0'); };
  return ['Needle & Dial 44a2955 2026-11-26 08:04Z', ua, ...evs.map((e) => `${clock(e.t)} ${e.bg ? '[bg] ' : ''}${e.msg}`)].join('\n');
}
const changeAt = (ev, k) => ev.find((e) => e.msg.startsWith(`→ WGPN music “Song ${k}”`));
const lineAfter = (ev, e, re) => ev.filter((x) => x.t > e.t && re.test(x.msg)).sort((a, b) => a.t - b.t)[0];

// The real thing: a friend's iPhone, locked a second after tuning, for half a minute.
{
  const r = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'iphone-lock-restart.log'), 'utf8'));
  expect('iPhone log: fails on time and changes', !r.ok && /short of 2 h/.test(r.report) && /no program changed/.test(r.report), r);
  expect('iPhone log: the restart is timed', /paused as the screen locked while loading: sound back after 1\.9 s/.test(r.report), r);
  expect('iPhone log: device', /build 1f08420 · iPhone, Safari/.test(r.report), r);
  expect('iPhone log: buffering after the restart is part of it', !/mid-program/.test(r.report), r);
}
// The real thing: Firefox on a computer, 27 Nov, playing the 30 Nov week (load gap) with ?days=3. Never
// locked, so nothing for Gate B; the record timing still reads.
{
  const r = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'firefox-desktop-gap.log'), 'utf8'));
  expect('desktop log: Gate B not tested', !r.ok && /Gate B, locked phone: not tested/.test(r.report) && !/Gate B, locked phone: FAIL/.test(r.report), r);
  expect('desktop log: record timing', r.timing && r.timing.ok && /4 at their slot: 4 on time from their start point/.test(r.report) && /Late finishes\s+1 record finished past its slot, by up to 0\.4 s/.test(r.report), r);
}
// The real thing: Safari on a friend's Mac, 27 Nov, the 30 Nov week with ?days=3, on slow loads: two late
// finishes carry into the next record, and a station break catches up the third.
{
  const r = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'safari-desktop-gap.log'), 'utf8'));
  expect('Safari log: device', /build 6bdea99 · Mac, Safari/.test(r.report), r);
  expect('Safari log: what each late finish led to', r.timing && r.timing.ok && /Late finishes\s+3 records finished past their slot, by up to 2\.9 s; after 2, the next record started behind too \(up to 3\.0 s\); after 1, a station break caught up/.test(r.report), r);
  expect('Safari log: the margin to the 4 s cut', /furthest 3\.3 s behind the schedule, at 11:35:54 .*; a record is cut once it runs 4 s past its slot/.test(r.report), r);
}
// The real thing: a friend's iPhone, 2 Dec, the live site playing the 7 Dec week with ?days=6. Mission
// Control locked through its hour break (the legal ID between the Quindar tones, then the commentary from
// where it stopped); after a reload, the Jukebox locked for a quarter hour through five records and its
// noon legal ID, which had no room for the chime. No stops; too short for Gate B's two hours.
{
  const text = fs.readFileSync(path.join(__dirname, 'fixtures', 'iphone-kapo-jukebox.log'), 'utf8');
  const r = check(text, { all: true });
  expect('iPhone breaks log: device', /build d246e5a · iPhone, Safari/.test(r.report), r);
  expect('iPhone breaks log: no stops, every change started', /Stops\s+none/.test(r.report) && /Program changes\s+7, all started/.test(r.report), r);
  expect('iPhone breaks log: the Quindar ID and the Jukebox ID', r.breaks && r.breaks.ok && /Station breaks\s+2 \(2 legal IDs; all while locked\): 1 the recording and the chime, 1 the recording alone \(no room for the chime\)$/m.test(r.report), r);
  expect('iPhone breaks log: record timing', r.timing && r.timing.ok, r);
  expect('iPhone breaks log: short of Gate B only on time', !r.ok && /short of 2 h/.test(r.report) && check(text, { hours: 0.25 }).ok, r);
}
// A clean two hours.
{
  const r = check(synth());
  expect('clean: passes', r.ok && /PASS/.test(r.report) && r.changes >= 40, r);
  expect('clean: names the device and the tune-in', /Android, Brave/.test(r.report) && /Tune-ins: 1, loading in 0\.9 s; furthest from the schedule 0\.4 s ahead/.test(r.report), r);
  expect('clean: all changes started', /all started: median 0\.8 s/.test(r.report), r);
}
// Past midnight.
{
  const r = check(synth({ start: 23 * 3600 + 30 * 60 }));
  expect('past midnight: still two hours', r.ok && r.stretch.dur > 7200, r);
}
// Record timing (builds from 27 Nov on): each record's start against its start point, and the heartbeat's
// distance from the schedule.
const timed = (from, lag = 0.1, beat = lag) => (ev) => {
  let k = 0;
  for (const e of ev) {
    if (e.msg === 'playing media') { const f = typeof from === 'function' ? from(++k) : from; e.msg = `playing media from ${f.from.toFixed(1)} s (start point ${f.sp.toFixed(1)} s), ${Math.abs(f.lag ?? lag).toFixed(1)} s ${(f.lag ?? lag) >= 0 ? 'behind' : 'ahead of'} the schedule`; e.k = k; }
  }
  for (const e of ev) if (/^still here: media at/.test(e.msg)) { const b = typeof beat === 'function' ? beat(e) : beat; e.msg = e.msg.replace(/(media at [\d.]+ s)/, `$1, ${Math.abs(b).toFixed(1)} s ${b >= 0 ? 'behind' : 'ahead of'} the schedule`); }
};
{
  const r = check(synth({ edit: timed({ from: 2.4, sp: 2.4 }) }));
  expect('timing: clean', r.ok && r.timing && r.timing.ok && /Record timing: PASS/.test(r.report), r);
  expect('timing: starts on time', /Record starts\s+\d+ at their slot: \d+ on time from their start point$/m.test(r.report), r);
  expect('timing: start points taken', /Start points\s+\d+ records began past a silent lead-in: all taken/.test(r.report) && /Mid-record\s+within 0\.5 s of the schedule/.test(r.report), r);
}
{
  const r = check(synth({ edit: timed((k) => (k % 3 ? { from: 2.4, sp: 2.4 } : { from: 4.6, sp: 2.4, lag: 0 })) }));
  expect('timing: jumps ahead are counted, not failed', r.timing.ok && /\d+ jumped ahead to keep the schedule, skipping 1\.9 s of the opening$/m.test(r.report), r);
}
{
  const r = check(synth({ edit: timed((k) => (k === 5 ? { from: 0, sp: 2.4, lag: 2.4 } : { from: 2.4, sp: 2.4 }), 0.1, (e) => (e.t > 14 * 3600 + 30 * 60 + 10 + 60 + 4 * 180 && e.t < 14 * 3600 + 30 * 60 + 10 + 60 + 5 * 180 ? 2.4 : 0.1)) }));
  expect('timing: a missed start point fails', !r.timing.ok && /Record timing: FAIL/.test(r.report) && /Song 5” started at 0\.0 s, before its 2\.4 s start point/.test(r.report), r);
  expect('timing: running behind fails', /Song 5” was 2\.4 s behind the schedule, so it loses about that much of its ending/.test(r.report) && r.ok, r);
}
{
  const r = check(synth());
  expect('timing: older logs have no verdict', r.timing === null && !/Record timing/.test(r.report), r);
}
// Weeks with a load gap: a late record finishing past its slot is counted, running behind mid-record
// is not a failure, and a record cut with some of it unplayed is.
{
  const gapLine = (ev) => { ev.push({ t: 14 * 3600 + 30 * 60 + 0.5, msg: 'schedule: this week has a 2 s load gap before each recording', bg: false }); };
  const late = (ev) => { gapLine(ev); timed((k) => (k === 5 ? { from: 2.4, sp: 2.4, lag: 0.7 } : { from: 2.4, sp: 2.4, lag: -1.8 }), -1.8, (e) => (e.t > 14 * 3600 + 30 * 60 + 10 + 60 + 4 * 180 && e.t < 14 * 3600 + 30 * 60 + 10 + 60 + 5 * 180 ? 1.7 : -1.8))(ev);
    const c6 = changeAt(ev, 6); ev.push({ t: c6.t - 0.01, msg: 'letting it finish: 0.6 s to go, past its slot', bg: true }); };
  let r = check(synth({ edit: late }));
  expect('gap: a late finish is counted, behind mid-record is fine', r.timing.ok && /Late finishes\s+1 record finished past its slot, by up to 0\.6 s/.test(r.report) && /Mid-record\s+furthest 1\.7 s behind/.test(r.report), r);
  r = check(synth({ edit: (ev) => { late(ev); const c9 = changeAt(ev, 9); ev.push({ t: c9.t - 0.01, msg: 'cut WGPN music “Song 8” with 2.2 s of it unplayed', bg: true }); } }));
  expect('gap: a cut record fails', !r.timing.ok && /Song 8” was cut with 2\.2 s of it unplayed/.test(r.report), r);
}
// A false end on Safari, loaded again (build from 27 Nov on): counted, and not a failure.
{
  const r = check(synth({}).replace(/\n(\d\d:\d\d:\d\d\.\d{3}) \[bg\] still here/, (m, t) => `\n${t} [bg] file reported ended at 9.1 of 34 s; loading it again${m}`));
  expect('false end: counted', r.ok && /1 file reported ended early \(loaded again\)/.test(r.report), r);
}
// Too short.
{
  const r = check(synth({ hours: 1.5 }));
  expect('short: fails', !r.ok && /locked for 1 h 30 min, short of 2 h/.test(r.report), r);
}
// A record that never starts.
{
  const r = check(synth({ edit: (ev) => { const c = changeAt(ev, 7); return ev.filter((e) => e !== lineAfter(ev, c, /^playing media$/)); } }));
  expect('never started: fails', !r.ok && /Song 7” never started/.test(r.report), r);
}
// A slow start.
{
  const r = check(synth({ edit: (ev) => { const c = changeAt(ev, 9); lineAfter(ev, c, /^playing media$/).t = c.t + 15; } }));
  expect('slow start: fails', !r.ok && /Song 9” took 15\.0 s to start/.test(r.report), r);
}
// A refusal that leaves 40 s of silence.
{
  const r = check(synth({ edit: (ev) => { const c = changeAt(ev, 12); ev.push({ t: c.t + 20, msg: 'play refused (restart): NotAllowedError', bg: true }, { t: c.t + 60, msg: 'playing again', bg: true }); } }));
  expect('long stop: fails', !r.ok && /the browser refused to play, silent for 40\.0 s/.test(r.report), r);
}
// A quick recovery is fine.
{
  const r = check(synth({ edit: (ev) => { const c = changeAt(ev, 12); ev.push({ t: c.t + 20, msg: 'carrier was stopped; restarting it', bg: true }, { t: c.t + 21.5, msg: 'playing again', bg: true }); } }));
  expect('quick stop: passes and is listed', r.ok && /found the player stopped: sound back after 1\.5 s/.test(r.report), r);
}
// Five minutes without a heartbeat.
{
  const r = check(synth({ edit: (ev) => { const c = changeAt(ev, 20); return ev.filter((e) => !(/^still here/.test(e.msg) && e.t > c.t && e.t < c.t + 300)); } }));
  expect('heartbeat gap: fails', !r.ok && /no sign of the page for 5 min/.test(r.report), r);
}
// A paused player at a heartbeat.
{
  const r = check(synth({ edit: (ev) => { const b = ev.find((e) => /^still here/.test(e.msg) && e.t > changeAt(ev, 15).t); b.msg = b.msg.replace('playing, ready 4', 'PAUSED, ready 4'); } }));
  expect('paused heartbeat: fails', !r.ok && /heartbeat found the player paused/.test(r.report), r);
}
// Buffering mid-record, timed by newer builds.
{
  const r = check(synth({ edit: (ev) => { const c = changeAt(ev, 5); ev.push({ t: c.t + 60, msg: 'buffering', bg: true }, { t: c.t + 72.5, msg: 'back after 12.5 s of buffering', bg: true }); } }));
  expect('long buffering: fails', !r.ok && /buffered for 12\.5 s/.test(r.report) && /Buffering {8}1 time mid-program, longest 12\.5 s/.test(r.report), r);
  const q = check(synth({ edit: (ev) => { const c = changeAt(ev, 5); ev.push({ t: c.t + 60, msg: 'buffering', bg: true }, { t: c.t + 63, msg: 'back after 3.0 s of buffering', bg: true }); } }));
  expect('short buffering: passes', q.ok && /longest 3\.0 s/.test(q.report), q);
}
// Power off while locked ends the stretch.
{
  const r = check(synth({ edit: (ev) => { ev.push({ t: changeAt(ev, 10).t + 30, msg: 'power off', bg: true }); } }));
  expect('power off: the stretch ends there', !r.ok && /short of 2 h/.test(r.report) && r.stretch.dur < 3600, r);
}
// The same log pasted through a chat app: a header on each message, lines cut between messages.
{
  const clean = synth(), lines = clean.split('\n'), out = [];
  let msg = '[11/26/2026 2:31 PM] Matt Forney: ';
  for (let i = 0; i < lines.length; i++) {
    const L = lines[i];
    if (i % 53 === 0) out.push(msg + L); // a message starting on a whole line
    else if (i % 47 === 0) { const cut = 3 + (i % 11); out.push(L.slice(0, cut)); out.push(msg + L.slice(cut)); } // one cut mid-line
    else out.push(L);
  }
  const a = check(clean), b = check(out.join('\n'));
  expect('chat paste: same verdict and counts', b.ok === a.ok && b.changes === a.changes && Math.abs(b.stretch.dur - a.stretch.dur) < 1e-6, b);
  const cutAtSpace = clean.replace('\n' + clean.split('\n').find((l) => /\[bg\] still here/.test(l)), (m) => m.replace(' [bg]', '\n[11/26/2026 2:31 PM] Matt Forney: [bg]'));
  expect('chat paste: a cut at the space after the time', check(cutAtSpace).ok, check(cutAtSpace));
}
// The screen lighting up for a few seconds doesn't end the run; a long look does, and so does a reload.
{
  const blip = (secs, also = []) => synth({ edit: (ev) => { const c = changeAt(ev, 20); ev.forEach((e) => { if (e.t > c.t + 30 && e.t < c.t + 30 + secs) e.bg = false; }); ev.push({ t: c.t + 30, msg: 'page visible', bg: false }, ...also.map((m, k) => ({ t: c.t + 30.5 + k * 0.1, msg: m, bg: false })), { t: c.t + 30 + secs, msg: 'page hidden', bg: true }); } });
  const r = check(blip(9.5));
  expect('short wake: passes and is listed', r.ok && /Screen woke {6}1 time: \d\d:\d\d:\d\d for 9\.5 s; longest stretch without a wake 1 h/.test(r.report), r);
  const q = check(blip(300));
  expect('long wake: ends the run', !q.ok && /short of 2 h/.test(q.report), q);
  const w = check(blip(9.5, ['page loaded · build 44a2955 2026-11-26 08:05Z · x', 'power on']));
  expect('reload during a wake: ends the run', !w.ok && /short of 2 h/.test(w.report), w);
}
// A log that opens with an earlier page's lines (the page keeps its log across loads): an evening test the day
// before, locked, its last lines while still playing. The checks start at the last page load and say what they
// left out; with --all the earlier page counts, and its silence till the next load reads as a suspension.
{
  const good = synth();
  const old = ['21:19:45.658 audio through Web Audio, limiter on, with keep-alive', '21:19:45.664 power on', '21:19:46.264 tuned to KAPO 1200 AM',
    '21:20:18.005 [bg] page hidden', '21:20:46.065 [bg] still here: media at 3025.4 s, 1.0 s ahead of the schedule, playing, ready 4, keep-alive on, engine running, ticks 302/20',
    '22:06:57.065 [bg] still here: media at 5782.1 s, 1.3 s behind the schedule, playing, ready 4, keep-alive on, engine running, ticks 14159/1997'];
  const [h1, h2, ...rest] = good.split('\n'), both = [h1, h2, ...old, ...rest].join('\n');
  const r = check(both);
  expect('an earlier page in the log: checked from the last load', r.ok && /^Left out: an earlier page's 6 lines, 21:19:45 to 22:06:57; this page loaded at 14:30:00/m.test(r.report), r);
  const a = check(both, { all: true });
  expect('an earlier page in the log, --all: the whole log counts', !a.ok && /no sign of the page for/.test(a.report) && !/^Left out/m.test(a.report), a);
}
// Station breaks in the station's recorded voice (builds from 28 Nov on). Real logs from headless Chrome on
// build 69944f1: a sweeper readied and played with the chime; and the same with its recordings not found.
{
  const r = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'chrome-break.log'), 'utf8'));
  expect('break log: played with the chime', r.breaks && r.breaks.ok && /Station breaks {3}1 \(1 sweeper; none while locked\): 1 the recording and the chime$/m.test(r.report) && /Station breaks: PASS/.test(r.report), r);
  // Mission Control frames its voice with the Quindar tones instead of a chime: the same break, played whole.
  const qd = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'chrome-break.log'), 'utf8').replace('sweeper-5 and the chime', 'sweeper-5 between the Quindar tones'));
  expect('break log: between the Quindar tones', qd.breaks && qd.breaks.ok && /: 1 the recording and the chime$/m.test(qd.report), qd);
  const f = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'chrome-break-fails.log'), 'utf8'));
  expect('break log: a recording that won’t load', f.breaks && !f.breaks.ok && /1 the chime instead of a recording that wouldn’t load/.test(f.report) && /Not readied {6}WGPN sweeper-5: HTTP 404 \(12:54:15\); WGPN sweeper-1: HTTP 404 \(12:54:42\)/.test(f.report), f);
  expect('break log: what failed', /Station breaks: FAIL\n {2}- 12:54:42 WGPN sweeper-5 wouldn't load, so the chime played instead\n {2}- WGPN sweeper-5 couldn't be readied for its break: HTTP 404/.test(f.report), f);
}
// Made up: breaks 10 s before some of the records, while locked.
const brk = (k, how, kind = 'imaging', off = 0, also = []) => (ev) => {
  const c = changeAt(ev, k), t = c.t - 10 + off;
  ev.push({ t, msg: `→ WGPN ${kind} at ${off} of 10 s${how ? ': ' + how : ''}`, bg: true }, { t: t + 0.03, msg: `playing ${kind}`, bg: true });
  also.forEach(([dt, msg]) => ev.push({ t: t + dt, msg, bg: true }));
};
const breaks = (...fs) => (ev) => { for (const f of fs) f(ev); };
const fine = [brk(2, 'legal-1 and the chime', 'id'), brk(4, 'sweeper-1 and the chime'), brk(6, 'sweeper-2'), brk(8, 'legal-3', 'id'), brk(10, 'sweeper-3 and the chime')];
{
  const r = check(synth({ edit: breaks(...fine) }));
  expect('breaks: clean', r.ok && r.breaks && r.breaks.ok && r.breaks.count === 5 && /Station breaks: PASS/.test(r.report), r);
  expect('breaks: what played', /Station breaks {3}5 \(2 legal IDs, 3 sweepers; all while locked\): 3 the recording and the chime, 2 the recording alone \(no room for the chime\)$/m.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(...fine, brk(12, 'sweeper-4, straight from its file', 'imaging', 0, [[6.2, '→ silence to the end of the break'], [6.21, 'playing silence']])) }));
  expect('breaks: not ready in time fails', r.ok && !r.breaks.ok && /1 the recording straight from its file/.test(r.report) && /- \d\d:\d\d:\d\d WGPN sweeper-4 wasn't ready in time, so it played straight from its file, without the chime/.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(...fine, brk(12, 'sweeper-4, straight from its file', 'imaging', 0, [[-90, "couldn't ready WGPN sweeper-4 for its break: EncodingError: Unable to decode audio data"], [0.02, 'load error 4: MEDIA_ELEMENT_ERROR: Format error (imaging)'], [0.025, '→ WGPN imaging: the chime instead']])) }));
  expect('breaks: readying failed, then the chime instead', !r.breaks.ok && /Not readied {6}WGPN sweeper-4: EncodingError: Unable to decode audio data/.test(r.report) && /sweeper-4 wouldn't load, so the chime played instead/.test(r.report) && /WGPN sweeper-4 couldn't be readied for its break: EncodingError/.test(r.report), r);
}
{
  const tuneIn = (ev) => { const c = changeAt(ev, 12); ev.push({ t: c.t - 12, msg: 'tuned to WGPN 1340 AM', bg: true }); };
  const r = check(synth({ edit: breaks(...fine, tuneIn, brk(12, 'sweeper-4, straight from its file', 'imaging', 4)) }));
  expect('breaks: just after a tune-in, from its file is fine', r.breaks.ok && /Joined {11}1 break already under way at a tune-in/.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(...fine, brk(12, 'sweeper-4 and the chime', 'imaging', 2, [[-1.5, 'letting it finish: 1.8 s to go, past its slot']]), brk(14, 'no recording fits, the chime', 'imaging', 4, [[-3.5, 'letting it finish: 3.9 s to go, past its slot']])) }));
  expect('breaks: late starts are listed, not failed', r.breaks.ok && /Started late {5}2 breaks after a record that ran long, up to 4 s into their slot; 1 with too little left for any recording/.test(r.report) && /1 the chime alone/.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(brk(2, 'jingle-1', 'id'), brk(4, 'sweeper-1 and the chime'), brk(6, 'jingle-2, straight from its file', 'id')) }));
  expect('breaks: jingles', !r.breaks.ok && /Station breaks {3}3 \(2 legal IDs, 1 sweeper; all while locked\): 1 a jingle, 1 the recording and the chime, 1 the recording straight from its file$/m.test(r.report) && /WGPN jingle-2 wasn't ready in time/.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(brk(4, 'the chime', 'id')) }));
  expect('breaks: no recordings on the page fails', !r.breaks.ok && /WGPN has no recorded legal IDs on this page, so its break was the chime alone/.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(brk(4, ''), brk(6, '', 'id')) }));
  expect('breaks: older builds have no verdict', r.ok && r.breaks === null && !/Station breaks/.test(r.report), r);
}
// Promos (builds from 7 Dec on), and breaks after a record that ran into them. The real thing: a friend's iPhone on
// 9 Dec, two hours locked on KRCT on the evening of 15 Dec (the test link's clock): the 9:30 science promo played; two
// breaks started late after records that ran long and played from their files, without the chime, as they should.
{
  const r = check(fs.readFileSync(path.join(__dirname, 'fixtures', 'iphone-krct-promos.log'), 'utf8'));
  expect('iPhone promos log: Gate B and the breaks pass', r.ok && r.breaks && r.breaks.ok && /Gate B, locked phone: PASS/.test(r.report) && /Station breaks: PASS/.test(r.report), r);
  expect('iPhone promos log: the promo played', /Promos {11}1 played \(promo-science-et\)$/m.test(r.report), r);
  expect('iPhone promos log: late breaks from their files', /Started late {5}2 breaks after a record that ran long, up to 3 s into their slot; 2 played from their files, without the chime$/m.test(r.report), r);
}
{
  const r = check(synth({ edit: breaks(...fine, brk(12, 'promo-science-et'), brk(14, 'promo-saturday-et+name-suspense and the chime')) }));
  expect('promos: played, alone or with the chime', r.breaks.ok && /Promos {11}2 played \(promo-science-et, promo-saturday-et\+name-suspense\)$/m.test(r.report) && !/isn’t a break this checker knows/.test(r.report), r);
}
{
  const late = brk(12, 'sweeper-5, straight from its file', 'imaging', 1, [[-1.5, 'letting it finish: 0.7 s to go, past its slot'], [-0.01, "WGPN imaging at 1 of 10 s: promo-serials-et doesn't fit the 9.0 s left"]]);
  const r = check(synth({ edit: breaks(...fine, late) }));
  expect('promos: one that gave way after a late start is listed, not failed', r.breaks.ok && /Promos {11}0 played; 1 gave way: WGPN promo-serials-et at \d\d:\d\d:\d\d \(9 s left, after a record ran into the break\)$/m.test(r.report) && /1 played from its file, without the chime/.test(r.report), r);
}
{
  const unready = brk(12, 'sweeper-2 and the chime', 'imaging', 0, [[-0.01, "WGPN imaging at 0 of 10 s: promo-tonight-et wasn't ready, a sweeper instead"]]);
  const tooLong = brk(14, 'sweeper-3 and the chime', 'imaging', 0, [[-0.01, "WGPN imaging at 0 of 10 s: promo-dollar-et doesn't fit the 10.0 s left"]]);
  const r = check(synth({ edit: breaks(...fine, unready, tooLong) }));
  expect('promos: not ready on time, or too long for a whole break, fail', !r.breaks.ok && /WGPN promo-tonight-et wasn't ready in time, so a sweeper took its break/.test(r.report) && /WGPN promo-dollar-et doesn't fit a whole break \(10 s\)/.test(r.report), r);
}
// Introductions (KOTW's, before another town's show): a break as a promo is, listed on a line of their own.
{
  const unready = brk(16, 'sweeper-2 and the chime', 'imaging', 0, [[-0.01, "WGPN imaging at 0 of 10 s: from-sox+aired-1977 wasn't ready, a sweeper instead"]]);
  const r = check(synth({ edit: breaks(...fine, brk(12, 'from-wkac+aired-2011+after-dial and the chime'), brk(14, 'promo-science-et')) })), f = check(synth({ edit: breaks(...fine, unready) }));
  expect('introductions: played', r.breaks.ok && /Introductions {4}1 played \(from-wkac\+aired-2011\+after-dial\)$/m.test(r.report) && /Promos {11}1 played \(promo-science-et\)$/m.test(r.report), r);
  expect('introductions: not ready on time fails', !f.breaks.ok && /WGPN from-sox\+aired-1977 wasn't ready in time, so a sweeper took its break/.test(f.report) && !/Promos/.test(f.report), f);
}
// The soft legal ID (builds from 4 Dec on): read over the music at the top of the hour, mixed in or from the second
// player; a stop by the listener is counted, a refusal or a take not ready fails.
{
  const soft = (k, msg, dt = 30) => (ev) => { const c = changeAt(ev, k); ev.push({ t: c.t + dt, msg, bg: true }); };
  const r = check(synth({ edit: breaks(soft(3, 'soft ID: KTPA legal-1 over “Dark Star >”, in 7.9 s, the music 10 dB under it'), soft(23, 'soft ID: KTPA legal-2 over “Morning Dew”, joined 1.6 s in, the music 10 dB under it'), soft(23, 'soft ID stopped: tuned away', 33)) }));
  expect('soft IDs: clean', r.ok && r.soft && r.soft.ok && r.soft.count === 2 && /Soft legal IDs {3}2 \(all while locked\): 2 mixed in, the music dipped; 1 joined after :00; 1 stopped by the listener \(tuned away\)$/m.test(r.report) && /Soft legal IDs: PASS/.test(r.report), r);
  const f = check(synth({ edit: breaks(soft(3, 'soft ID: WNOT legal-1 over “Symphony No. 9: IV. Finale”, from a player of its own, the music undipped'), soft(23, 'soft ID refused (its player): NotAllowedError simulated'), soft(30, "couldn't ready KTPA legal-2 for the soft ID: HTTP 404")) }));
  expect('soft IDs: refused and not readied fail', f.ok && f.soft && !f.soft.ok && /Soft legal IDs {3}1 \(all while locked\): 1 from a player of its own, the music undipped$/m.test(f.report) && /Soft legal IDs: FAIL\n {2}- \d\d:\d\d:\d\d the browser refused the soft ID's player: NotAllowedError simulated\n {2}- \d\d:\d\d:\d\d KTPA legal-2 couldn't be readied for the soft ID: HTTP 404/.test(f.report), f);
  const none = check(synth({}));
  expect('soft IDs: a log without them has no verdict', none.soft === null && !/Soft legal IDs/.test(none.report), none);
}
// A stall retry (from 30 Nov): the page asks for the recording again, and the change is timed from its
// first "→" to the sound, not taken for one that never started.
const stallRetry = (k, sound) => (ev) => {
  const c = changeAt(ev, k), t = c.t, out = ev.filter((e) => e !== lineAfter(ev, c, /^playing media$/));
  out.push({ t: t + 3.2, msg: 'network stalled', bg: true }, { t: t + 6.2, msg: 'retry 1: stalled 6.2 s, asking for the recording again', bg: true },
    { t: t + 6.21, msg: `→ WGPN music “Song ${k}” at 6 of 180 s, aiming 3.0 s ahead`, bg: true }, { t: t + 6.25, msg: 'buffering', bg: true }, { t: t + sound, msg: 'playing media after 1.0 s, 0.2 s ahead of the schedule', bg: true });
  return out;
};
{
  const r = check(synth({ edit: stallRetry(5, 7.2) }));
  expect('stall retry: one change, started, and counted', r.ok && !/never started/.test(r.report) && /1 stall retry \(asked for the recording again\)/.test(r.report) && /slowest 7\.2 s/.test(r.report), r);
}
{
  const r = check(synth({ edit: stallRetry(5, 14) }));
  expect('stall retry: timed across the retry', !r.ok && /Song 5.* took 14\.0 s to start/.test(r.report) && !/never started/.test(r.report), r);
}
// Nothing to read.
{
  const r = check('hello\nthere');
  expect('unreadable', r.unreadable === true);
}
console.log(fail ? `${fail} LOG-CHECK TESTS FAILED` : 'ALL LOG-CHECK TESTS PASSED');
process.exitCode = fail ? 1 : 0;
