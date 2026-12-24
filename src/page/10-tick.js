// src/page/10-tick.js, part of the page's own script (audit M9): the tick every 200 ms, the heartbeat, the sleep timer, a stalled recording, a late start.
// SPDX-License-Identifier: MPL-2.0
// Runs every 200 ms from a timer and, while the page is hidden, from the players' own progress
// events, which keep coming when a locked phone slows timers down or stops them.
let lastTick = 0;
const TK = { timer: 0, media: 0 };
// How far the player is from the schedule: positive when behind it. A record that is behind when its
// slot ends loses that much of its ending; one that jumped ahead to keep the schedule lost its opening.
const sched = (p) => { const lag = (A.loop && A.len ? wantPos() : nowS() - A.t0) - p; return `${Math.abs(lag).toFixed(1)} s ${lag >= 0 ? 'behind' : 'ahead of'} the schedule`; };
// The debug log's heartbeat, every 30 s while the radio is on (tools/check_log.js reads it).
function beat() { const el = A.el, k = A.keep; dlog(`still here: ${A.kind} at ${here().toFixed(1)} s${A.kind === 'media' ? ', ' + sched(here()) : ''}, ${el.paused ? 'PAUSED' : 'playing'}, ready ${el.readyState}${k ? ', keep-alive ' + (k.paused ? 'PAUSED' : 'on') : ''}, engine ${A.ctx.state}, ticks ${TK.timer}/${TK.media}`); }
// The sleep timer (Matt's calls of 9 Dec 2026): with the radio on and nobody touching it for an hour, the sound fades
// over half a minute and the radio turns off, as if its power key were pressed; play, the power key or the lock screen's
// play brings it back, and the card says the timer turned it off. Night only, the setting it comes with: from 10 PM to
// 6 AM by the listener's own clock, the hour counting from 10 PM at the earliest, so someone listening through the
// evening still has an hour once the night starts; Always: at any hour; Off. A touch is a press, a key or a wheel
// anywhere on the page, or a lock screen's or keyboard's media key (the media session's actions). An iPhone plays the
// files straight and won't turn their volume down, so there the sound stops without fading.
const SLEEP = { after: 3600, fade: 30, touched: 0, from: 0, offAt: 0 };
// The start of the night that t is in (10 PM by this device's clock), or 0 for a moment in the day.
function nightOf(t) { const d = new Date(t * 1000), h = d.getHours(); if (h >= 6 && h < 22) return 0; if (h < 6) d.setDate(d.getDate() - 1); d.setHours(22, 0, 0, 0); return d.getTime() / 1000; }
// When the timer turns the radio off, with the setting as it is and now as it is: 0 for not tonight (or not at all).
function sleepAt(now) {
  if (R.sleep === 'off' || !SLEEP.touched) return 0;
  if (R.sleep === 'always') return SLEEP.touched + SLEEP.after;
  const n = nightOf(now); return n ? Math.max(SLEEP.touched, n) + SLEEP.after : 0;
}
function touched() { SLEEP.touched = nowS(); if (SLEEP.from) { SLEEP.from = 0; dlog('sleep timer: touched while fading; playing on'); } }
for (const ev of ['pointerdown', 'keydown', 'wheel']) addEventListener(ev, touched, { capture: true, passive: true });
// The fade's level (levels): 1, then down to 0 over SLEEP.fade seconds once the timer is due.
const sleepGain = () => (SLEEP.from ? Math.max(0, 1 - (nowS() - SLEEP.from) / SLEEP.fade) : 1);
// From tick: start the fade when it's due, and turn the radio off at its end. True when it turned the radio off.
function sleepTick(now) {
  if (!SLEEP.from) { const at = sleepAt(now); if (!at || now < at) return false; SLEEP.from = now; dlog(`sleep timer: no touch since ${fmtTime(SLEEP.touched)}; fading out`); }
  if (now - SLEEP.from < SLEEP.fade) return false;
  dlog('sleep timer: turning the radio off'); SLEEP.from = 0; power(false); SLEEP.offAt = now; render(); return true;
}
function setSleep(m) { if (!SLEEP_MODES.includes(m)) return; R.sleep = m; save(); for (const b of document.querySelectorAll('#sleepSet button')) b.setAttribute('aria-pressed', b.dataset.sleep === m); dlog('sleep timer: ' + m); }
function tick(src) {
  if (!R.on || !A.ctx) return;
  const t = performance.now();
  if (src === 'media' && t - lastTick < 180) return;
  if (lastTick && t - lastTick > 3000) dlog('scheduler was asleep for ' + ((t - lastTick) / 1000).toFixed(1) + ' s');
  lastTick = t; TK[src === 'media' ? 'media' : 'timer']++;
  if (DBG.on && t - DBG.hb > 30000) { DBG.hb = t; beat(); }
  const now = nowS(); if (sleepTick(now)) return;
  const { S, s } = strongest();
  if (S && s > 0.15) {
    DETUNE = 0;
    // A station is tuned once the dial has rested on it a moment; when 840 changes hands under the dial, at once, so the
    // station that has just given it up plays nothing past its time (a daytimer's night is off the air).
    if (TUNED !== S) { const handover = !!TUNED && TUNED.band === S.band && TUNED.f === S.f; if (handover || (PEND && PEND.S === S && now >= PEND.at)) { TUNED = S; PEND = null; PLAY = { key: '' }; dlog('tuned to ' + S.call + ' ' + S.fLabel); sayTuned(S, now); } else if (!PEND || PEND.S !== S) PEND = { S, at: now + 0.2 }; }
  } else { PEND = null; if (TUNED) { if (!DETUNE) DETUNE = now; else if (now - DETUNE > 1.2) { TUNED = null; PLAY = { key: '' }; stopBytes(BYTES.on); stopBytes(BYTES.next); dlog('off station'); } } }
  if (A.retryAt && now >= A.retryAt && A.kind !== 'standby') { A.retryAt = 0; if (PLAY.key === A.retryKey) { dlog('trying the recording again'); PLAY.key = ''; } } // not over the stand-by: after it
  stallCheck(t);
  standbyTick(now);
  if (TUNED) { const c = SCH.at(TUNED, now); if (PLAY.key !== segKey(TUNED, c)) { if (!finishing(now)) startSeg(TUNED, c, !!PLAY.key && PLAY.S === TUNED && gapFor(c.week) > 0); } else maintain(TUNED, c); softTick(TUNED, c, now); }
  else { if (A.el.paused && !A.held && !A.blocked && !A.el.ended) restartCarrier(); if (SOFT.on) softStop('off station'); }
  levels(S, s);
}

// A recording that has been waiting for data for STALL_S, loading or mid-play, with none arriving for the last
// 3 s, is asked for again from where the schedule has reached: a fresh request often gets past a stalled
// connection (30 Nov: an Android phone sat 15.2 s on one record before it started). The quiet is measured
// from the element's progress events, not its 'stalled' event, which Chrome doesn't fire for a request that
// gets no answer at all. A slow download that is still arriving is left to finish. Twice a record at most;
// after that it waits, as before. tools/check_log.js counts the retries.
const STALL_S = 6;
function stallCheck(t) {
  if (!(A.waitAt && A.kind === 'media' && !A.el.paused && !A.held && t - A.waitAt > STALL_S * 1000 && t - Math.max(A.waitAt, A.progAt) > 3000)) return;
  const sched = PLAY.seg && isMedia(PLAY.seg) && A.src === ia(PLAY.seg.id, PLAY.seg.f), fill = filling() && FILL.cur && A.src === ia(FILL.cur.it.id, FILL.cur.it.f);
  if (!sched && !fill) return; // the scheduled recording, or the filler standing in for it
  const key = fill ? PLAY.key + '|' + A.src : PLAY.key, n = A.stalls[key] = (A.stalls[key] || 0) + 1, waited = (t - A.waitAt) / 1000;
  A.waitAt = 0;
  if (n > 2) return;
  dlog(`retry ${n}: stalled ${waited.toFixed(1)} s, asking for the recording again`);
  if (fill) { const { it, at } = FILL.cur, src = A.src; A.src = ''; return carry(src, 'media', at, 0, false, `${PLAY.S.call} filler ${it.k}${it.t ? ' “' + it.t + '”' : ''} again`, it); }
  A.src = ''; PLAY.key = ''; // the next lines of tick() start it again, from the schedule's position
}

// In a week with a load gap, a recording that started late finishes before the next item starts, up to
// 4 s past its slot, while it is playing; the next item's lead takes up the delay. Past that it is cut,
// and the log says how much of it went unplayed.
const gapFor = (w) => SNAPS.reduce((g, s) => (s.week <= w ? s.gap : g), SNAPS[0].gap);
function finishing(now) {
  const it = A.it, el = A.el;
  if (!(it && it.lead) || A.kind !== 'media' || it !== PLAY.seg || A.held) return false;
  const over = now - (PLAY.start + PLAY.seg.d), left = fileEnd(it, A.skip) - here();
  if (over < 0) return false; // still inside its slot: a recording being asked for again, not one running late
  if (!byItself(it) && (left < 0.05 || el.ended)) return false; // by itself, it's over when onEnded hears of it: WebKit's el.ended is true once its clock is at the file's length
  if (over > 4 || el.paused) { if (left > 0.3) dlog(`cut ${PLAY.S.call} ${it.k}${it.t ? ' “' + it.t + '”' : ''} with ${left.toFixed(1)} s of it unplayed`); return false; }
  if (!A.over) { A.over = true; dlog(`letting it finish: ${Math.max(0, left).toFixed(1)} s to go${byItself(it) ? ' by its clock' : ''}, past its slot`); }
  fadeOutNearEnd(Infinity);
  return true;
}

