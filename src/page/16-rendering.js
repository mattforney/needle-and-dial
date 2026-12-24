// src/page/16-rendering.js, part of the page's own script (audit M9): the tab's title, the card and the dial's rows.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Rendering ---------- */
// The tab's title: what's playing and where, or the site's name with the radio off.
const BASE_TITLE = document.title;
function setTitle(t) { const full = (PREVIEW ? 'Preview · ' : '') + (t ? t + ' — Needle & Dial' : BASE_TITLE); if (document.title !== full) document.title = full; }
function render() {
  const now = nowS(); $('#clock').textContent = new Date(now * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  drawFlag(); if (markRow.k !== TUNED) markRow(); const card = $('#card');
  if (!R.on) { setTitle(''); card.dataset.key = ''; card.dataset.state = 'off'; card.innerHTML = `<div class="st-line"><span class="call">Off</span><span class="st-fmt">${((n) => COUNT[n] || n)(STATIONS.filter((S) => holds(S, nowS())).length)} stations are on the air right now.</span></div>${SLEEP.offAt ? `<div class="ptitle">The sleep timer turned the radio off at ${fmtTime(SLEEP.offAt)}.</div><div class="pline">Press power to listen again. <a href="#sleeph">The sleep timer</a> is under How it works.</div>` : '<div class="ptitle">Press power to warm up the tubes.</div><div class="pline">Then drag the dial or press a preset. Static between stations is part of the experience.</div>'}`; return; }
  const dialAt = R.band + ' ' + fqOf(R.band, R.f[R.band]);
  if (nowS() - warmT < 1.2) { setTitle(dialAt); card.dataset.key = ''; card.dataset.state = 'warm'; card.innerHTML = `<div class="st-line"><span class="call">${dialAt}</span></div><div class="ptitle">Warming up…</div>`; return; }
  const { S, s } = strongest();
  const warn = (archiveDown() ? (OUTAGE.why === 'this device is offline' ? 'This device is offline, so nothing can play; the radio picks up when it’s back.' : 'The Internet Archive isn’t answering, so nothing can play; the radio keeps trying.') : TROUBLE) || (A.blocked ? 'Your browser stopped the radio. Tap anywhere on the page to start it again.' : A.held ? 'Paused by your phone or browser. Tap anywhere on the page to resume.' : '');
  const late = !S || s <= 0 ? [...LATE.values()].find((x) => x.band === R.band && signalOf(x, R.f[R.band]) > 0.5) : null; // a station still waiting for its records
  if (!TUNED || !S || S !== TUNED) { const near = S && s > 0 ? `Getting closer to ${S.call} ${S.fLabel}.` : late ? `${late.call} ${late.fLabel}: tuning in. Its schedule is on its way.` : 'Nothing on this frequency. Keep turning, or press SEEK.'; setTitle(dialAt + ' · Static'); card.dataset.key = ''; card.dataset.state = 'static'; card.innerHTML = `<div class="st-line"><span class="call">${dialAt}</span><span class="st-fmt">Static</span></div><div class="ptitle">${near}</div>${warn ? `<div class="trouble">${esc(warn)}</div>` : ''}`; drawEye(s); return; }
  const c = SCH.at(TUNED, now), F = filling() && PLAY.S === TUNED ? FILL.cur : null, seg = F ? F.it : c.seg, off = F ? now - F.at : c.off;
  const d = describe(TUNED, seg), el = A.kind === 'media' && isMedia(seg) ? A.el : null;
  setTitle(TUNED.call + ' · ' + d.title);
  const nxt = SCH.upcoming(TUNED, now, 1, now + DAY)[0]; // "Next at" gives a time, so only within the day ahead
  const waiting = A.kind === 'loading' && now > c.start + (c.seg.lead || 0); // a stretch whose bytes aren't here yet (src/page/08-bytes.js)
  const buffering = !!((waiting || (el && (el.readyState < 3 || el.seeking))) && !warn);
  const key = [TUNED.key, c.week, c.i, F ? 'filler ' + FILL.i : '', warn, buffering, nxt ? nxt.at : 0].join('|');
  if (card.dataset.key !== key) {
    card.dataset.key = key; card.dataset.state = 'tuned';
    const link = isMedia(seg) ? `<a href="${details(seg.id)}" target="_blank" rel="noopener">Archive item &#8599;</a>` : '';
    const report = `<a class="report" href="${esc(reportURL())}" title="Flag this for review: writes an email to ${REPORT_TO} in your mail app, with what’s playing filled in">Report by email &#8599;</a>`;
    card.innerHTML = `<div class="st-line"><span class="call">${TUNED.call}</span><span class="st-name">${esc(TUNED.fLabel)} · ${esc(nameOf(TUNED))}</span><span class="st-fmt">${esc(fmtOf(TUNED, c.week))}</span></div>
    <div class="kicker">${esc(d.kick || '')}${buffering ? ' · tuning in…' : ''}</div><div class="ptitle">${esc(d.title)}</div><div class="pline">${esc(d.line)}</div>${d.lic ? `<div class="prights">${d.credit ? `<span class="pcredit">Credit: ${esc(d.credit)}</span><span class="psep" aria-hidden="true">·</span>` : ''}${d.lic.url ? `<a class="plic" href="${esc(d.lic.url)}" target="_blank" rel="noopener license" title="The license this recording is shared under">${esc(d.lic.name)} &#8599;</a>` : `<span class="plic">${esc(d.lic.name)}</span>`}</div>` : ''}
    ${warn ? `<div class="trouble">${esc(warn)}</div>` : ''}
    <div class="prog"><span id="pEl"></span><span class="bar"><i id="pBar"></i></span><span>${fmtDur(seg.e0 != null ? seg.e0 - seg.s0 : seg.d - (seg.lead || 0))}</span></div>
    <div class="links">${link}${report}${nxt ? `<span class="nextup">Next at ${fmtTime(nxt.at)}: ${esc(progLabel(TUNED, nxt.seg))}</span>` : ''}</div>`;
  }
  // a piece of a recording the station stopped for a break (Mission Control's): where it is in the whole recording
  const pl = seg.lead || 0, po = Math.max(0, off - pl), into = seg.e0 != null ? seg.skip - seg.s0 + po : po, len = seg.e0 != null ? seg.e0 - seg.s0 : seg.d - pl;
  $('#pEl').textContent = fmtDur(into); $('#pBar').style.width = Math.min(100, into / len * 100).toFixed(1) + '%';
  drawEye(s);
}
// On the dial: each station's row is a button that stays put while its text updates, so keyboard focus survives the refresh.
function renderLog() {
  const now = nowS(), box = $('#rows');
  if (!box.querySelector('.row')) box.innerHTML = BANDS.map((b) => `<h3 class="band-h">${b === 'SW' ? 'Shortwave' : b + ' band'}</h3>` + bandStations(b).map((S) => `<button class="row" data-key="${S.key}" aria-describedby="fm-${S.key} on-${S.key}-0 on-${S.key}-1"></button>`).join('')).join('');
  for (const el of box.querySelectorAll('.row')) {
    const S = STATIONS.find((x) => x.key === el.dataset.key), cur = SCH.current(S, now), up = SCH.upcoming(S, now, 2, now + DAY); // times only: the day ahead
    const nowTxt = S.type === 'music' ? progLabel(S, cur.seg.k === 'music' ? cur.seg : null) || 'Station break' : cur.seg.k === 'signon' || cur.seg.k === 'signoff' ? progLabel(S, cur.seg) : (cur.inProg ? progLabel(S, cur.head) : 'Between programs');
    const sinceTxt = S.type === 'music' ? 'Now playing' : (cur.inProg ? 'On now · since ' + fmtTime(cur.at) : 'On now');
    // A row is named by its label as shown, call letters, frequency and name, from its own text (audit C1: a name must
    // hold the visible label, so a voice user can say what they see). The format and what's on are its description:
    // hidden from the name, which stays short, and read from aria-describedby.
    const html = `<span class="rc"><b>${S.call}</b> ${esc(S.fLabel)}<span class="sr">, </span><span class="rn">${esc(nameOf(S))}<span aria-hidden="true"> · </span><span id="fm-${S.key}" aria-hidden="true">${esc(fmtOf(S, weekAt(now)))}<span class="sr">.</span></span></span></span>
      <span class="slot" id="on-${S.key}-0" aria-hidden="true"><small>${sinceTxt}</small><span class="sr">: </span><span class="t">${esc(nowTxt)}</span></span>
      ${up.map((u, i) => `<span class="slot${i ? ' later' : ''}" id="on-${S.key}-${i + 1}" aria-hidden="true"><small>${i ? '' : 'Next at '}${fmtTime(u.at)}</small><span class="sr">: </span><span class="t">${esc(progLabel(S, u.seg))}</span></span>`).join('')}`;
    if (el._html !== html) { el._html = html; el.innerHTML = html; }
  }
  markRow();
}
function markRow() { for (const el of document.querySelectorAll('#rows .row')) el.setAttribute('aria-current', String(!!TUNED && el.dataset.key === TUNED.key)); markRow.k = TUNED; }
