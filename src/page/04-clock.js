// src/page/04-clock.js, part of the page's own script (audit M9): clock sync: the schedule's time, from the site's.
// SPDX-License-Identifier: MPL-2.0
// Clock sync: the schedule assumes every listener's clock agrees. The page reads the time from
// the server it came from (the Date header, to the second) and corrects the device clock when it
// is clearly off. Within 2 s the device, usually set by the network, is the better clock.
const CLOCK = { off: 0, checked: 0, rtt: 0, shift: 0 }; // shift: ?debug=1&days=n plays the schedule n days on, &at=… from a given moment, for testing
const nowS = () => (Date.now() + CLOCK.off + CLOCK.shift) / 1000;
async function syncClock() {
  if (!/^https?:$/.test(location.protocol)) return;
  try {
    const t0 = Date.now(), r = await fetch(location.href.split('#')[0], { method: 'HEAD', cache: 'no-store' }), t1 = Date.now();
    const d = Date.parse(r.headers.get('date') || '');
    if (!Number.isFinite(d)) return;
    // The header is truncated to the second and was stamped somewhere inside the round trip, so this
    // is good to within 0.5 s plus half the round trip. Correct the clock only when it is clearly off.
    const off = Math.round(d + 500 - (t0 + t1) / 2), rtt = t1 - t0;
    Object.assign(CLOCK, { checked: t1, rtt });
    CLOCK.off = Math.abs(off) > 2000 + rtt / 2 ? off : 0;
    dlog(`clock: device ${off >= 0 ? 'behind' : 'ahead of'} the server by ${(Math.abs(off) / 1000).toFixed(1)} s${CLOCK.off ? '; correcting' : ''} (round trip ${t1 - t0} ms)`);
  } catch (e) {}
}

function describe(S, seg) {
  const d = described(S, seg), R = seg && isMedia(seg) ? rightsOf(seg) : null;
  // A newscast is the site's own, written as of its date: the card says so where a recording's license goes. Between real
  // shows of the 1990s it would pass for a broadcast of its day (audit C9, 21 Dec 2026).
  if (seg && seg.k === 'news') return Object.assign(d, { lic: { name: 'Written for Needle & Dial' }, credit: '' });
  if (!R) return d;
  // Free Form's line credits each track's own artist; elsewhere the Archive's creator, unless the card already names it.
  // A line of its own, the license last, so a narrow card cuts the credit short before the license.
  const credit = S.key !== 'freeform' && R.credit && !(d.title + ' · ' + d.line).includes(R.credit) ? R.credit : '';
  return Object.assign(d, { lic: R, credit });
}
function described(S, seg) {
  if (!seg) return { title: S.name, line: '' };
  switch (seg.k) {
    case 'prog':
      if (seg.tape) return { kick: seg.m + ' · Mission Commentary', title: 'Day ' + feedDay(seg) + ': ' + seg.t, line: 'Mission time ' + fmtMET(seg.ms) + ' to ' + fmtMET(seg.me) + ' · tape ' + seg.n + ' of ' + seg.of + ' · NASA' };
      if (S.key === 'mission') return { kick: seg.x || 'From NASA', title: seg.t, line: seg.y ? yearsOf(seg.y) + ' · NASA' : 'NASA' };
      if (S.key === 'tapers') return { kick: 'Live · track ' + seg.n + ' of ' + seg.of, title: seg.t, line: seg.a + ' · ' + fmtDate(seg.y) + ' · ' + seg.x };
      if (S.key === 'nocturne') return { kick: seg.of > 1 ? 'Movement ' + seg.n + ' of ' + seg.of : 'Now playing', title: seg.w + (seg.t ? ' — ' + seg.t : ''), line: seg.a + ' · ' + seg.x };
      if (S.key === 'storytime') { const sp = storyParts(seg); return { kick: sp ? 'Story · ' + sp.part : 'Story', title: sp ? sp.name : seg.t, line: [creditOf(seg.a), 'read by a LibriVox volunteer'].filter(Boolean).join(' · ') }; }
      if (S.key === 'numbers') return { kick: seg.g === 'u' ? 'Offshore radio, the 1960s' : seg.g === 's' ? 'Pirate radio · a studio tape' : seg.g === 'o' ? 'Pirate radio · the station’s own recording' : 'Pirate radio · heard off the air', title: seg.t, line: redate(seg.x) };
      if (seg.cd) return { kick: seg.a + ' · chapter ' + seg.n + ' of ' + seg.of, title: seg.t, line: 'First aired ' + fmtDate(seg.y) }; // a countdown serial's
      if (S.type === 'talk' && S.free) return { kick: [seg.x, seg.a].filter(Boolean).join(' · '), title: seg.t, line: seg.y ? 'First aired ' + fmtDate(seg.y) : 'Original air date unknown' }; // the pirate a recording is of, and where it was
      if (S.type === 'talk' && S.tapes) return { kick: [seg.x, seg.a].filter(Boolean).join(' · '), title: seg.t, line: !seg.y ? 'Date unknown' : !seg.did && /-\d\d-/.test(seg.y) ? 'First aired ' + fmtDate(seg.y) : (seg.did || 'First aired') + ' ' + fmtIn(seg.y) }; // the shop a tape played in, or the station it's of
      if (S.type === 'talk') return { kick: [seg.x, seg.a].filter((v, i, a) => v && a.indexOf(v) === i).join(' with '), title: seg.t, line: seg.y ? 'First aired ' + fmtDate(seg.y) : '' }; // the night station's shows
      return { kick: seg.a, title: seg.t, line: seg.y ? 'First aired ' + fmtDate(seg.y) : 'Original air date unknown' };
    case 'ad': if (S.type === 'talk' && S.free) return { kick: 'Between shows', title: seg.t, line: seg.y ? fmtDate(seg.y) : '' }; // a pirate's jingles, drops and commercials
      if (S.tapes) return { kick: 'Attention, Kmart shoppers', title: seg.t, line: seg.y ? 'Played in stores ' + fmtIn(seg.y) : 'Played in stores' }; // an announcement off one of its tapes
      return { kick: 'A word from our sponsor', title: seg.t, line: seg.y ? 'Radio commercial, ' + seg.y : 'Vintage radio commercial' };
    case 'psa': return { kick: 'Public service announcement', title: seg.t, line: seg.y ? 'Radio announcement, ' + seg.y : 'Vintage radio announcement' }; // in WEMP's breaks (research/spots)
    case 'news': return /-wx$/.test(seg.nw) ? { kick: 'Weather', title: S.call + ' weather', line: seg.ns ? 'The forecast as of ' + fmtDate(seg.ns) : '' } // src/engine/06-talk.js newsBlock
      : { kick: seg.h === 'top' ? 'News at the top of the hour' : seg.h === 'own' ? 'Local news' : 'News at the half hour', title: seg.nw.indexOf(S.news + '-') === 0 ? S.call + ' News' : NEWS_NET, line: seg.ns ? 'The news as of ' + fmtDate(seg.ns) : '' };
    case 'signon': return { kick: S.call + ' signs on', title: seg.t || 'Sign-on', line: [seg.a, 'At sunrise in ' + (S.city || 'town')].filter(Boolean).join(' · ') };
    case 'signoff': return { kick: S.call + ' signs off', title: seg.t || 'Sign-off', line: [seg.a, 'At sunset in ' + (S.city || 'town') + nightStation(S)].filter(Boolean).join(' · ') };
    case 'off': return { kick: 'Off the air', title: S.name, line: 'From sunset to sunrise' + nightStation(S) };
    case 'poem': return { kick: 'Poetry interlude', title: seg.t, line: creditOf(seg.a) };
    case 'clip': return { kick: 'From the NASA archive', title: seg.t, line: [seg.x, yearsOf(seg.y)].filter(Boolean).join(' · ') };
    case 'num': return { kick: 'Numbers station', title: seg.t, line: redate(seg.x) };
    case 'odd': return { kick: 'Also on the band', title: seg.t, line: redate(seg.x) };
    case 'music':
      if (S.type === 'music' && S.key === 'freeform') return { kick: seg.cut ? 'Playing us into the top of the hour' : 'Now playing', title: seg.t, line: [seg.a, seg.al].filter(Boolean).join(' · ') }; // and its license, from describe
      if (S.type === 'music') return { kick: (seg.cut ? 'Playing us into the top of the hour' : 'Now spinning') + sideOf(seg, ' · side '), title: seg.t, line: [seg.a, seg.y].filter(Boolean).join(' · ') + ' · 78 rpm' };
      if (seg.vault) return { kick: seg.cut ? 'From the vault · playing us into the next show' : 'From the vault', title: seg.t, line: seg.a + ' · ' + fmtDate(seg.y) };
      if (seg.id === 'musopen-chopin') return { kick: 'Interlude', title: seg.t, line: seg.a + ' · ' + seg.x };
      return { kick: 'Musical interlude', title: seg.t, line: [seg.a, seg.y].filter(Boolean).join(' · ') + ' · from a 78 rpm record' };
    case 'id': return { kick: 'Station identification', title: (S.name === S.call ? S.tag : S.call) + ' · ' + S.fLabel, line: nameOf(S) + ' — ' + fmtText(S, weekAt(nowS())) };
    case 'imaging': return { kick: 'You’re listening to', title: (S.name === S.call ? S.tag : S.name) + ' · ' + S.fLabel, line: fmtText(S, weekAt(nowS())) };
    default: return { kick: 'Stand by', title: S.name, line: 'Interval signal' };
  }
}
// The station that has the daytimer's frequency at night, for its card: ", when 840 is WEMP's".
const nightStation = (S) => { const N = STATIONS.find((x) => x.sun === 'night' && x.band === S.band && x.f === S.f); return N ? ', when ' + N.fLabel.replace(/ AM$/, '') + ' is ' + N.call + '’s' : ''; };
