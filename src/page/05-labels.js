// src/page/05-labels.js, part of the page's own script (audit M9): what the cards say: dates, mission time, a 78 in parts, a reading's credit, a story read in parts.
// SPDX-License-Identifier: MPL-2.0
// A date, or a span of years as a catalog gives it ("1961–1963").
const yearsOf = (y) => (/^\d{4}–\d{4}$/.test(y || '') ? y : fmtDate(y));
// Mission time as NASA wrote it, hours and minutes from liftoff (T minus before it).
const fmtMET = (x) => { const a = Math.abs(x), h = Math.floor(a / 3600), m = Math.floor(a % 3600 / 60); return (x < 0 ? 'T−' : '') + h + ':' + String(m).padStart(2, '0'); };
// The mission's day a tape starts on, counted from liftoff.
const feedDay = (seg) => Math.floor(Math.max(0, seg.ms) / 86400) + 1;
// A 78 in parts plays its sides back to back (a catalog line's part n of m, joinParts in src/engine.js): the card's top
// line and the dial's rows say which side is on, since a record's sides can share a title (The "Daily Dozen"). The owner
// picked this on 9 Dec 2026.
const sideOf = (seg, pre, post = '') => (seg.part && seg.part[1] > 1 ? pre + seg.part[0] + ' of ' + seg.part[1] + post : '');
// A reading's credit on the card: by its author; a source rather than a writer (the Bible, "adapted from the Russian",
// "traditional") as a source; no author, no credit (the owner's report of 8 Dec 2026: "by  · read by a LibriVox volunteer").
const creditOf = (a) => (!a ? '' : /\bbible\b/i.test(a) && /^the\b/i.test(a) ? 'from ' + a.replace(/^The\b/, 'the')
  : /^((adapted|translated) )?from |^traditional$/i.test(a) ? a.charAt(0).toLowerCase() + a.slice(1) : 'by ' + a);
// A story read in parts plays as one program on Story Hour, each part a segment of it, so the dial's rows and the Radio
// Log name the story, not its first part, and the card names the story with the part now playing (the owner's report of
// 8 Dec 2026: A Christmas Carol showed as "Preface and Stave 1"; and his ask that the library's stories in parts be
// named the same way).
// A story read in parts carries its name on each part (bk): a Christmas serial its book's, its parts titled as the
// parts they are ("Stave 2"); a story in the library the name its parts give (research/library/build.py story_name),
// each part titled "<story>, Part 2", "<story> - Part 2 of 4" or "<story>: Part Two - <its own title>" (or Part II,
// Chapter 1, Stave 3), the part what comes from "Part" on. A part from a week drafted before the library's parts had
// names shows as its own title, as it did.
const PART_OF = /^(.+?)[\s,:;\u2013\u2014-]*\(?\b((?:part|chapter|stave)\s+(?:\d+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\b.*?)\)?$/i;
function storyParts(seg) {
  if (!seg || seg.k !== 'prog' || !seg.bk) return null;
  const m = seg.ser ? null : PART_OF.exec(seg.t || '');
  return { name: seg.bk, part: m ? m[2].charAt(0).toUpperCase() + m[2].slice(1).replace(/[\s:;\u2013\u2014-]+$/, '') : seg.t };
}
// A title, or the line under it, as it's set: no line of it starts on a dash or a dot ("- Here Comes Santa Claus)"), and
// none ends between a month and its day ("January 26") or inside "part 1 of 4".
const titled = (t) => esc(t).replace(/\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d\d?\b|\bpart \d+ of \d+/g, '<span class="nb">$&</span>').replace(/(\S+) ([-–—·]) /g, '<span class="nb">$1 $2</span> ');
const progLabel = (S, seg) => { if (!seg) return ''; if (seg.k === 'signon' || seg.k === 'signoff') return S.call + (seg.k === 'signon' ? ' signs on' : ' signs off'); if (seg.tape) return seg.m + ', day ' + feedDay(seg) + ': ' + seg.t; if (S.key === 'mission') return seg.t; if (S.key === 'tapers') return seg.a + ', ' + fmtDate(seg.y); if (S.key === 'nocturne') return seg.a.split(' ').pop() + ': ' + seg.w; if (S.type === 'music') return seg.t + sideOf(seg, ' (side ', ')') + (seg.a ? ' — ' + seg.a : ''); if (S.key === 'storytime') { const sp = storyParts(seg), n = sp ? sp.name : seg.t; return seg.a ? n + ' (' + seg.a + ')' : n; } if (S.key === 'numbers') { const when = redate((seg.x || '').split(' · ').find((x) => /\b(19|20)\d\d\b/.test(x))); return seg.t + (when ? ', ' + when.replace(/^Heard /, '').replace(/, \d\d:\d\d UTC$/, '') : ''); } if (S.type === 'talk' && (S.free || S.tapes)) return seg.x + ': ' + seg.t + (seg.y ? ', ' + seg.y.replace(/-.*/, '') : ''); return seg.a + ': ' + seg.t; };

