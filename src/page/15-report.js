// src/page/15-report.js, part of the page's own script (audit M9): the Report link: an email to reports@ about what's on.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Report: a listener flags what's on, for review ---------- */
// The Report link on the card writes an email to reports@ in the listener's mail app (Matt's call of 7 Dec 2026: a
// report needs no GitHub account), with what's playing filled in, read at the moment the link is pressed; the listener
// says what's wrong above it and sends it. Nothing comes off the air on a report alone: each one is reviewed by hand.
const REPORT_TO = 'reports@needleanddial.com';
const REPORT_ASK = 'What’s wrong? (A wrong title, it won’t play, it sounds bad, it’s offensive, a rights problem, something else.)';
const said = (S, seg) => { const d = describe(S, seg); return [d.kick, d.title, d.line].filter(Boolean).join(' · '); };
function lastRecording(S, t) { // the last recording on S's schedule that started before t, and when it ended
  for (let k = 0; k < 8; k++) { const p = SCH.at(S, t - 0.5); if (isMedia(p.seg)) return { seg: p.seg, end: p.start + p.seg.d }; t = p.start; }
  return null;
}
// What the radio fills in, as [label, value] lines in this order (tools/test_playback.js reads them back), and the
// email's subject.
function reportFields() {
  const S = TUNED;
  if (!S) return { subject: 'Report', lines: [['Site version', BUILD]] };
  const now = nowS(), c = SCH.at(S, now), F = filling() && PLAY.S === S ? FILL.cur : null, seg = F ? F.it : c.seg, off = F ? now - F.at : c.off;
  const d = describe(S, seg), when = new Date(now * 1000);
  const prev = F && FILL.i >= 2 ? { seg: FILL.items[FILL.i - 2], end: F.at } : lastRecording(S, c.start);
  return {
    subject: ('Report: ' + S.call + ' · ' + (isMedia(seg) ? d.title : d.kick || d.title)).slice(0, 120),
    lines: [
      ['Station', `${S.call} ${S.fLabel} · ${nameOf(S)}`],
      ['Playing', said(S, seg) + (F ? ` (filler, in place of “${c.seg.t || 'the scheduled recording'}”, which wouldn’t play)` : '')],
      ['Recording', isMedia(seg) ? ia(seg.id, seg.f) : 'None: a station sound the page makes itself'],
      ['Time in the recording', fmtDur((seg.skip || 0) + Math.max(0, off - (seg.lead || 0))) + ' of ' + fmtDur((seg.skip || 0) + seg.d - (seg.lead || 0))], // in the Archive file
      ['Aired', when.toLocaleString([], { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', second: '2-digit', timeZoneName: 'short' }) + ' · ' + when.toISOString().slice(0, 19) + 'Z'],
      ['Just before', prev && now - prev.end < 600 ? `${said(S, prev.seg)} · ended ${fmtDur(now - prev.end)} before this report · ${ia(prev.seg.id, prev.seg.f)}` : ''],
      ['Site version', BUILD],
    ].filter(([, v]) => v),
  };
}
function reportURL() {
  const r = reportFields();
  const mail = (lines) => 'mailto:' + REPORT_TO + '?subject=' + encodeURIComponent(r.subject) + '&body='
    + encodeURIComponent([REPORT_ASK, '', '', '', '— Filled in by the radio —', ...lines.map(([k, v]) => k + ': ' + v)].join('\r\n'));
  // Some mail apps take a link of no more than about 2,000 characters: the line before goes first, then long lines
  // are shortened.
  let u = mail(r.lines);
  if (u.length > 1900) u = mail(r.lines.filter(([k]) => k !== 'Just before'));
  if (u.length > 1900) u = mail(r.lines.filter(([k]) => k !== 'Just before').map(([k, v]) => [k, v.length > 120 ? v.slice(0, 119) + '…' : v]));
  return u;
}

