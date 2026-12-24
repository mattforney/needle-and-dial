// src/page/17-radio-log.js, part of the page's own script (audit M9): the Radio Log: the week ahead, by day and hour.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Radio Log: the week ahead, by day and hour, like a newspaper's radio column ---------- */
const RL = { day: 0, key: '', today: 0, early: false, later: false, turn: Infinity };
// About this many listings show at once: Today's from what's on now, another day's from the evening. A day with no
// more than LOG_WHOLE (one talk station's) prints whole.
const LOG_SOON = 40, LOG_WHOLE = 60, LOG_EVENING = 19;
function dayStart(k) { const d = new Date(nowS() * 1000); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + k); return d.getTime() / 1000; }
// How much of a day the log can list: up to the first week to come that isn't drafted (DRAFTED) or, if the day starts
// in one, none of it (null). A day can hold the week's turn: west of Eastern time, Sunday's last hours are Monday's.
function logUntil(from, to) {
  const on = weekAt(nowS());
  for (let k = weekAt(from); k <= weekAt(to - 1); k++) if (k > on && !DRAFTED.has(k)) return weekStart(k) > from ? weekStart(k) : null;
  return to;
}
function renderRadioLog() {
  RL.today = dayStart(0);
  const from = dayStart(RL.day), to = dayStart(RL.day + 1), sel = RL.key ? STATIONS.find((S) => S.key === RL.key) : null;
  // A redraw from elsewhere (a station's records arriving, 840 changing hands) keeps the keyboard where it was: on its
  // day tab, or on the station picker.
  const fa = document.activeElement, onDay = fa && fa.closest && fa.closest('#rlDays button[data-day]') ? fa.dataset.day : null, onPick = fa === $('#rlStation');
  $('#rlDays').innerHTML = [0, 1, 2, 3, 4, 5, 6].map((k) => { const d = new Date(dayStart(k) * 1000); return `<button type="button" data-day="${k}" aria-pressed="${RL.day === k}">${k === 0 ? 'Today' : k === 1 ? 'Tomorrow' : d.toLocaleDateString([], { weekday: 'long' })}<small>${d.toLocaleDateString([], { month: 'short', day: 'numeric' })}</small></button>`; }).join('');
  $('#rlStation').innerHTML = `<option value="">All stations</option>` + STATIONS.map((S) => `<option value="${S.key}"${S.key === RL.key ? ' selected' : ''}>${S.call} ${esc(S.fLabel)} · ${esc(nameOf(S))}</option>`).join('');
  if (onDay != null) { const b = $(`#rlDays button[data-day="${onDay}"]`); if (b) b.focus(); } else if (onPick) $('#rlStation').focus();
  const until = logUntil(from, to), soon = '<p class="rl-empty">Next week\u2019s programs are posted on Saturday.</p>';
  const shows = until === null ? [] : (sel ? [sel] : STATIONS.filter((S) => S.type !== 'music')).flatMap((S) => SCH.between(S, from, until).filter((u) => !S.sun || holds(S, u.at) || holds(S, u.end - 1)).map((u) => Object.assign(u, { S }))) // 840's stations: what's on while each has it
    .sort((a, b) => a.at - b.at || STATIONS.indexOf(a.S) - STATIONS.indexOf(b.S));
  const hours = new Map();
  for (const u of shows) { const h = new Date(u.at * 1000).getHours(); if (!hours.has(h)) hours.set(h, []); hours.get(h).push(u); }
  const music = sel || until === null ? '' : `<p class="rl-music">Records around the clock on ${andList(STATIONS.filter((S) => S.type === 'music').map((S) => `<b>${S.call} ${esc(S.fLabel)}</b>, ${esc(S.name)} (${esc(lc1(fmtOf(S, weekAt(from))))})`))}; choose one above for its playlist.</p>`;
  const item = (u) => `<li data-at="${u.at}" data-end="${u.end}"><time datetime="${new Date(u.at * 1000).toISOString()}">${fmtTime(u.at).replace(/\s?[AP]M$/i, '')}</time><button type="button" class="rl-call" data-tune="${u.S.key}" aria-label="Tune to ${u.S.call} ${esc(u.S.fLabel)}">${u.S.call}</button><span class="rl-t"><a href="${details(u.seg.id)}" target="_blank" rel="noopener">${esc(progLabel(u.S, u.seg))}</a><span class="rl-len">${Math.max(1, Math.round((u.end - u.at) / 60))} min</span></span></li>`;
  // Today starts at what's on now, another day at 7 PM; about forty listings show, and the hours before and after
  // fold behind a button each (a whole day is some 360 listings, two tab stops each).
  const now = nowS(), groups = [...hours].map(([h, list]) => ({ h, list, early: false, later: false }));
  if (RL.day === 0 || shows.length > LOG_WHOLE) {
    let i = RL.day === 0 ? groups.findIndex((g) => g.list.some((u) => u.end > now)) : groups.findIndex((g) => g.h >= LOG_EVENING), shown = 0;
    if (i < 0) i = RL.day === 0 ? groups.length : 0;
    groups.forEach((g, k) => { if (k < i) g.early = true; else { g.later = shown >= LOG_SOON; shown += g.list.length; } });
  }
  const first = RL.day === 0 && groups.find((g) => !g.early);
  RL.turn = first ? Math.max(...first.list.map((u) => u.end)) : Infinity; // when Today's folds move on
  const early = groups.filter((g) => g.early), later = groups.filter((g) => g.later), hourOf = (u) => new Date(u.at * 1000).toLocaleTimeString([], { hour: 'numeric' });
  const when = RL.day === 0 ? 'today' : RL.day === 1 ? 'tomorrow' : 'on ' + new Date(from * 1000).toLocaleDateString([], { weekday: 'long' });
  const fold = (k, word, gs) => gs.length ? `<button type="button" class="rl-fold rl-${k}" aria-expanded="${RL[k]}">${RL[k] ? 'Hide' : 'Show'} ${word} ${when} (${hourOf(gs[0].list[0])} to ${hourOf(gs[gs.length - 1].list[0])})</button>` : '';
  const sec = (g) => `<section class="rl-hour"${(g.early && !RL.early) || (g.later && !RL.later) ? ' hidden' : ''}><h3>${hourOf(g.list[0])}</h3><ul>${g.list.map(item).join('')}</ul></section>`;
  $('#rlBody').innerHTML = until === null ? soon : music + (groups.length ? fold('early', 'earlier', early) + groups.filter((g) => !g.later).map(sec).join('') + fold('later', 'later', later) + later.map(sec).join('') : '<p class="rl-empty">Nothing listed.</p>') + (until < to ? soon : '');
  updateRadioLog();
}
// Marks what's over and what's on now, without redrawing (so keyboard focus stays put).
function updateRadioLog() {
  if (dayStart(0) !== RL.today) return renderRadioLog(); // past midnight: Today is a new day
  if (nowS() >= RL.turn && !document.querySelector('.radiolog').contains(document.activeElement)) return renderRadioLog(); // an hour is over
  const now = nowS();
  for (const li of $('#rlBody').querySelectorAll('li')) { const at = +li.dataset.at, end = +li.dataset.end; li.classList.toggle('now', at <= now && now < end); li.classList.toggle('past', end <= now); if (at <= now && now < end) li.setAttribute('aria-current', 'time'); else li.removeAttribute('aria-current'); }
}
function renderRights() { $('#rightsList').innerHTML = STATIONS.map(S => `<li><b>${S.call}${S.name === S.call ? '' : ' ' + esc(S.name)}:</b> ${esc(S.rights.replace('{pd}', () => pdYear(weekAt(nowS()))))}${S.note ? ' ' + esc(S.note) : ''}</li>`).join('') + '<li><b>Commercials:</b> from the Archive’s Old Time Radio Advertisements collection.</li>'; }
renderRights();
{ const beds = STATIONS.filter((S) => ANN[S.key] && ANN[S.key].bed); // the jingles' music, credited station by station
  $('#jingleList').innerHTML = beds.map((S) => `<li><b>${S.call}:</b> ${esc(ANN[S.key].bed)}</li>`).join('');
  $('#jinglesh').hidden = $('#jingleNote').hidden = !beds.length; }

