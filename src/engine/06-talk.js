// SPDX-License-Identifier: MPL-2.0
// src/engine/06-talk.js, part of the schedule engine (src/engine.js): the night station (type 'talk'): a news and talk
// station's week, each show in its slot of the week's grid and on its own program clock.
//
// The owner's calls of 9 Dec 2026: at night, a New York clear channel in news and talk, its grid in Eastern time (the week
// itself starts at Monday 00:00 Eastern), the same for every listener. Its shows keep their own clocks, at full length:
// not every show takes the same breaks, and a show's clock changes over the years. A clock is the breaks a show takes
// each hour, [at, len, kind], at seconds after the hour:
//   top    the top of the hour's local break, at :00 (Coast to Coast AM's runs to :06): the legal ID at :00 exactly,
//          then spots to its end, when the show comes back. Every show gets one ("pretty universal"): a clock that
//          doesn't name it gets TALK_TOP, and the show stops for it at the pause nearest before :00.
//   hard   a fixed break (Coast to Coast AM's at :29:50 and :57:50): the show stops at the pause in its talk nearest
//          the mark, within TALK_HARD of it, and comes back at the mark plus the break's length, wherever it stopped,
//          so the clock keeps time; the break is that much longer or shorter.
//   float  a floating break (the network's, no earlier than :08 and :38): the show stops at the first pause at or
//          after the mark, within TALK_FLOAT of it, and the break runs its length from there.
// Where nothing in the talk is near enough, the show stops at the mark itself. The pauses are measured with the
// recording's levels (tools/loudness_survey.js, 'spread': the quietest moment in each 90 seconds), as Mission
// Control's programs' are; the end of a recording, where a show comes in several, is a place to stop too.
// A show's recordings play in order, each stretch between its breaks a piece of its own: the first piece of a night's
// show has pi 0, the rest count on, and its breaks have pi -1, so the show is one program on the card and in the
// schedule's lists. Its first piece carries the slot's start (at0): the lists give the show from there, the top of the
// hour, its opening break with it, as a newspaper's radio column would (Coast to Coast AM at 1:00, not 1:06). Each piece loads its file again, its load gap (lead) before it.
// A show on its own points (the owner's call of 11 Dec 2026: real clocks can't be had for shows no longer on the air, so
// measure the recordings and make our own; the engine change approved 12 Dec): where a slot's recordings carry due,
// the seconds after the slot's start at which each one's sound is due, the show takes its breaks where its own were,
// not on a clock. The drafter cuts a show's recordings at its own breaks (a station's recording, its spots and local
// news; a podcast, at the stings where its breaks were) and sets each piece due where the show came back, so it keeps
// its own time. Each recording plays whole, and the break before it runs until it's due, the legal ID at each top of
// the hour in it and the liner at its end. A recording that would run into a top of the hour stops at the pause nearest
// before it (within TALK_HARD), the legal ID airs at :00 and the liner, and the recording goes on; one late on its due
// plays after the liner alone; a show not over at the slot's end stops at the pause nearest before it, and a recording due at the
// slot's end or after it (a short week clips the slot) doesn't air: the rest of the slot is fill.
// A pirate (S.free: 87.9 and 558, the owner's calls of 27 Dec 2026) keeps no clock and owes no legal ID, as the stations it
// replays gave none: a slot is the station break and then its recordings straight through, over any top of the hour. The
// break introduces a recording of another station's by where it's from and the year it aired, the pirate's own name first
// (02-breaks.js introTake); before one of its own it's the station's ID, on the hour, or a sweeper. A recording longer than
// its slot stops at the last pause before the slot's end. Between slots, what the week's draft left over goes to a sweeper
// and the station's short pieces (fl: jingles, drops, a ship's commercials).
// A station of shops' tapes (S.tapes: 107.9, the owner's call of 2 Jan 2027) plays them straight through the same way. It has a
// license, though, and a city, so its legal ID airs near each top of the hour, "at a natural break", as the FCC has it: it opens
// every introduction, and a tape that plays through the hour carries it softly (sid, as a program of music does on Nocturne),
// at the pause between two songs that the week's draft found nearest the hour (ids: research/shoppers/build.py).
// A break is the week's fill (spots, PSAs and short features), as close to its length as they come, and the station's
// liner as it ends, where the show comes back right after it: its sweeper, or a promo (promoPass). The interval signal
// takes any seconds left. The week's draft picks each night's episode to fit its slot (tools/ndlib.py): one that runs
// short leaves the rest of its slot to the fill, the legal ID at each top of the hour; one that runs long stops at its
// last break in the slot. An hour the grid leaves empty is fill, the legal ID at its top.
const TALK_HARD = 60, TALK_FLOAT = 180, TALK_EDGE = 30, TALK_TOP = [0, 360, 'top'];
// How long before its slot's end a pirate's recording may stop (freeSlot): its pauses are measured one in every minute and a half.
const TALK_FREE = 120;
// The longest stretch of fill before the interval signal takes the rest: a slot whose show ran short, an empty hour.
const TALK_FILL_MAX = 360;
// The news (the owner's calls of 10 Dec 2026, in the doc "840: WEMP and KOTW, imaging and a sample news day"; the engine's
// part of "voices and news", his go-ahead of 19 Dec). Each day's newscasts are written as of midnight Eastern and air in
// every break that day they fit, from midnight to the 11:30 PM news (P.news, by the day's Eastern date: each piece's file,
// where its voice ends and the time it takes). A station whose table line names its newscast (news: WEMP's "wempnews")
// takes, after the network's (NND News Radio, "nnd"):
//   top     after the legal ID at :00: NND News Radio 2:00, its own news 2:00, commercials, its weather 1:00;
//   bottom  in the break at the half hour: NND News Radio 1:00, its own news 1:00, commercials, its weather 1:00;
// then the liner, where the show comes back. Those are the most each piece takes (NEWS_TOP, NEWS_BOTTOM, NEWS_WX): the
// copy is written to run just under it, and a piece takes the time its recording needs, its open and close with it
// (catalog/news.json, from tools/news/record.py), the commercials taking up the rest, so the weather still ends on its
// mark (the 10 Dec doc). The page plays each piece between its anchor's open and close (src/page/06-sounds.js
// newsPick). WEMP News gives the time, Eastern, in takes recorded for :02, :04 and :06 and for :31, :32 and :34
// (tools/voices/scripts.txt), and the blocks keep those times: the top's starts right after the ID at :00, and the
// bottom's at :29:50, Coast to Coast AM's mark, or where a break that starts after it does, up to :31:00 (NEWS_HALF).
// So a break gets the news only where it holds all of it then: at the top of the hour, a show that comes back at
// least 5:20 after :00; at the half hour, a break from no later than :31:00 to the block's end. The commercials between
// the local news and the weather run to the weather, which ends where the show comes back, or NEWS_ADS after the
// news where the break runs longer, the fill after it. A day without news, and a break it doesn't fit, keep the fill.
const NEWS_TOP = 120, NEWS_BOTTOM = 60, NEWS_WX = 60, NEWS_ADS = 60, NEWS_HALF = [1790, 1860], NEWS_NET = 'NND News Radio';
// The daytimer's news (the owner's calls of 10 and 11 Dec 2026 for KOTW, in the same doc). A station whose table line gives its
// newscast's times too (newsAt, "HH:MM" Central, Monday to Friday) keeps a small town's full-service order:
//   top     after the legal ID at :00, every hour: NND News Radio 2:00, about a minute of commercials, its own news 3:00
//           in an hour that is one of its times, its weather 1:00; then the fill to where the show comes back;
//   within  its own news at its other times (:45, 12:15): in the break that holds it there, from the time itself or from
//           where a break that starts after it does, up to NEWS_LATE later: a show is stopped only where it takes a break
//           itself (his marks on KOTW's first clips, 23 Dec 2026), so the newscast waits for the one nearest its time.
// The break is as long as the program leaves it ("so the programming fits within hour-long blocks"), so nothing here
// ends on a mark: the commercials are as near a minute as they come, and the weather follows them. A day's pieces air as
// it has them (a weekend has no newscast of its own). A show marked nn, a ball game, carries none of it, as a real
// station's games preempt the network's news: the legal ID at :00, and the game goes on.
const NEWS_DAY = 180, NEWS_LATE = 480;
// A show's clock, in order, the top of the hour's break first: its own, or TALK_TOP added to it.
function talkClock(sh) {
  const c = (sh && Array.isArray(sh.c) ? sh.c : []).filter((b) => Array.isArray(b) && b.length >= 3 && b[1] > 0 && ['top', 'hard', 'float'].includes(b[2]));
  return (c.some((b) => b[2] === 'top') ? c : [TALK_TOP].concat(c)).slice().sort((x, y) => x[0] - y[0]);
}
const talkSlots = (S, P) => (P['talk_' + S.key] || []).filter((x) => x.e > x.a && x.items && x.items.length);
// What a talk station fills with: its own commercials and announcements (fl), and any pools the station table names for it
// (fill: [['ads', 2]]: the old-time commercials). Its breaks draw on these, and so does what stands in for a recording that
// won't play (fillerFor, 07-weeks.js).
const talkFill = (S, P) => (P['talkfill_' + S.key] || []).concat(...(S.fill || []).map(([n]) => (Array.isArray(P[n]) ? P[n] : [])));
function buildTalk(S, week, P) {
  const L = weekLen(week), slots = talkSlots(S, P).slice().sort((x, y) => x.a - y.a), shows = P['talkshows_' + S.key] || {};
  if (!slots.length && S.sun !== 'day') return [{ k: 'interval', s: 0, d: L }]; // a daytimer with none yet: its IDs, the fill, the interval signal
  const pool = new Pool(talkFill(S, P), rng(hash(S.key) ^ Math.imul(week + 7, 2654435761)));
  const segs = [], PB = P.brk || ID, ann = { id: 0, imaging: 0, fr: 0 };
  let t = 0, noNews = false, ownAired = -1; // noNews: in a show that carries none (nn); ownAired: the last of the daytimer's own news
  const push = (o, d) => { if (d > 0) { segs.push(Object.assign({}, o, { s: t, d })); t += d; } };
  const brk = (k, d, o) => push(Object.assign({ k, n: ann[k]++ }, o), d);
  // The week's fill for a stretch of `room` seconds, as close to it as it comes. A spot with days of its own (days: its
  // first and last, MM-DD, a Christmas commercial's) airs on those alone, and waits for them at the head of the rotation.
  const dated = pool.a.some((x) => x.days);
  const spots = (room, o) => {
    const md = dated ? eastern(t).dy.slice(5) : '', off = pool.a.filter((x) => x.days && (md < x.days[0] || md > x.days[1]));
    if (off.length) pool.a = pool.a.filter((x) => !off.includes(x));
    if (pool.a.length) pool.use(pool.closest(room, Math.min(48, pool.a.length))).forEach((x) => push(Object.assign({}, x, o), x.d));
    pool.a.unshift(...off);
  };
  // Fill to U: the week's fill, no more than `most` of it; the liner last where the show comes back at U; the interval
  // signal for what's left.
  const fillTo = (U, o, liner, most = Infinity) => {
    const room = Math.min(U - t - (liner ? PB : 0), most);
    if (room >= 15) spots(room, o);
    const left = U - t - (liner ? PB : 0);
    if (left > 0) push(Object.assign({ k: 'interval' }, o), left);
    if (liner && U > t) brk('imaging', U - t, o);
  };
  // The Eastern clock at x seconds into the week: its date, its hour on a twelve-hour clock and its seconds past the hour.
  const W0 = weekStart(week), eastern = (x) => {
    const T = W0 + x, d = new Date((T + easternOffset(T) * 60) * 1000);
    return { dy: d.toISOString().slice(0, 10), hr: d.getUTCHours() % 12 || 12, sec: d.getUTCMinutes() * 60 + d.getUTCSeconds() };
  };
  // A day's newscasts, to air at an hour. A piece: its key (nw), its file and where its voice ends (nf, ne: not f, which
  // is an Archive file's), the date its news is as of (ns), and the part of the hour, the day and the hour it airs in, for
  // the takes that give the time; as long as its recording takes, up to its slot (a day recorded before the lengths were
  // kept takes the slot).
  const newsOf = (day, h, at, o) => {
    const took = (k, most) => Math.min(most, Math.ceil(day[k].len) || most); // whole seconds, as every segment is
    return { took, piece: (k, most) => push(Object.assign({ k: 'news', nw: k, nf: day[k].nf, ne: day[k].end, ns: day.src, h, dy: at.dy, hr: at.hr }, o), took(k, most)) };
  };
  // The daytimer's news in a break from t, the show back at R: the top of the hour's (h 'top', t right after the legal
  // ID), or its own newscast at one of its other times (h 'own' on the piece). Its times by its own clock, Central.
  const ownTimes = (S.newsAt || []).map((x) => { const [h, m] = x.split(':'); return (+h * 60 + +m) * 60; });
  const dayNews = (h, R, o, liner) => {
    const T = W0 + t, d = new Date((T + centralOffset(T) * 60) * 1000), sec = (d.getUTCHours() * 60 + d.getUTCMinutes()) * 60 + d.getUTCSeconds();
    const at = eastern(t), day = P.news[at.dy], own = S.news + '-day', stop = R - (liner ? PB : 0), times = d.getUTCDay() % 6 ? ownTimes : [];
    if (!day) return;
    if (h === 'top') {
      const run = [['nnd-top', NEWS_TOP], [times.includes(sec - (sec % HOUR)) && own, NEWS_DAY], [S.news + '-wx', NEWS_WX]].filter(([k]) => k && day[k]), { piece } = newsOf(day, h, at, o);
      if (!run.length || stop - t < run.reduce((a, [, most]) => a + most, NEWS_ADS)) return;
      if (run.some(([k]) => k === own)) ownAired = t - (sec % HOUR);
      run.forEach(([k, most], i) => { piece(k, most); if (!i) spots(NEWS_ADS + 6, o); });
      return;
    }
    const due = times.map((x) => t + x - sec).find((x) => x >= t - NEWS_LATE && x > ownAired && Math.max(x, t) + NEWS_DAY <= stop);
    if (due == null || !day[own]) return;
    ownAired = due;
    if (due > t) fillTo(due, o, false);
    newsOf(day, 'own', at, o).piece(own, NEWS_DAY);
  };
  // The news in a break from t, where the show comes back at R (the liner before it, if liner): the top of the hour's
  // block (h 'top', t right after the legal ID) or the half hour's ('bottom', where the break holds it); else nothing.
  const newsBlock = (h, R, o, liner) => {
    const own = S.news, news = P.news;
    if (!own || !news || noNews) return;
    if (S.newsAt) { dayNews(h, R, o, liner); return; }
    const top = h === 'top', len = top ? NEWS_TOP : NEWS_BOTTOM, c = eastern(t), B = top ? t : t + Math.max(0, NEWS_HALF[0] - c.sec);
    if (!top && (c.sec > NEWS_HALF[1] || c.sec < NEWS_HALF[0] - HOUR / 4)) return; // not the half hour's break
    const at = eastern(B), day = news[at.dy], keys = ['nnd-' + h, own + '-' + h, own + '-wx'], stop = R - (liner ? PB : 0), need = 2 * len + NEWS_WX;
    if (!day || keys.some((k) => !day[k]) || stop - B < need) return;
    const { took, piece } = newsOf(day, h, at, o);
    if (B > t) fillTo(B, o, false);
    piece(keys[0], len);
    piece(keys[1], len);
    fillTo(Math.min(stop, B + need + NEWS_ADS) - took(keys[2], NEWS_WX), o, false); // the weather ends on its mark
    piece(keys[2], NEWS_WX);
  };
  // The air with no show: fill, the legal ID and the news at each top of the hour. A pirate's, or a shop's tapes': a sweeper,
  // and fill for as long as it takes, as its weeks leave no hour empty.
  const rest = (E) => {
    if (S.free || S.tapes) { if (E - t >= 2 * PB) brk('imaging', PB); if (t < E) fillTo(E, {}, false); return; }
    while (t < E) {
      const h = Math.ceil(t / HOUR) * HOUR;
      if (h === t) { brk('id', Math.min(PB, E - t)); newsBlock('top', Math.min(E, h + HOUR), {}, false); continue; }
      if (S.newsAt) newsBlock('own', Math.min(h, E), {}, false); // the daytimer's own news, in an hour with no show
      fillTo(Math.min(h, E), {}, false, TALK_FILL_MAX);
    }
  };
  // A night's show in its slot, from t to E, on its clock.
  const talkSlot = (sl, E, clock) => {
    const recs = sl.items, T0 = t; // the slot's start
    let ri = 0, pos = recs[0].skip || 0, pi = 0;
    const done = () => ri >= recs.length;
    const from = (k) => (k === ri ? pos : recs[k].skip || 0);
    // When position p of recording k would play, if the show came back now and played on without a stop.
    const when = (k, p) => { let w = t; for (let j = ri; j <= k; j++) w += (recs[j].lead || 0) + (j < k ? Math.ceil(endOf(recs[j]) - from(j)) : p - from(j)); return w; };
    // Play on to position p of recording k: a piece of each recording on the way.
    const playTo = (k, p) => {
      for (let j = ri; j <= k; j++) {
        const x = recs[j], a = from(j), b = j < k ? endOf(x) : Math.min(p, endOf(x)), lead = x.lead || 0;
        if (b - a >= 1) { const p = pi++; push(Object.assign({}, x, { skip: a, out: b, lead, pi: p, s0: x.skip || 0, e0: endOf(x) }, p ? {} : { at0: T0 }), lead + Math.ceil(b - a)); } // at0: the show is listed from its slot's start
      }
      if (p >= endOf(recs[k]) - 0.5) { ri = k + 1; pos = done() ? 0 : recs[ri].skip || 0; } else { ri = k; pos = p; }
    };
    // Where the show stops for a break at mark M: a pause (or a recording's end) in the break's window, nearest the
    // mark (top, hard) or first after it (float); else the mark itself.
    const stopFor = (M, kind) => {
      const lo = kind === 'float' ? M : M - TALK_HARD, hi = kind === 'float' ? M + TALK_FLOAT : kind === 'top' ? M - 1 : M + TALK_HARD; // a second clear of :00, for the pieces' whole seconds
      let best = null;
      for (let k = ri; k < recs.length; k++) {
        const a = from(k), b = endOf(recs[k]);
        if (when(k, a) > hi) break;
        const consider = (p) => { const w = when(k, p); if (w < lo || w > hi) return; const sc = kind === 'float' ? w - M : Math.abs(w - M); if (!best || sc < best.sc) best = { k, p, sc }; };
        for (const y of recs[k].pz || []) if (y > a + TALK_EDGE && y < b - TALK_EDGE) consider(y);
        consider(b);
      }
      if (best) return best;
      let w = t; // nowhere quiet near it: the mark itself (for the top of the hour, a second before it, so the ID keeps :00)
      const X = kind === 'top' ? M - 1 : M;
      for (let k = ri; k < recs.length; k++) {
        const a = from(k), lead = recs[k].lead || 0, len = Math.ceil(endOf(recs[k]) - a);
        if (w + lead + len > X) return { k, p: Math.max(a, a + (X - w - lead)) };
        w += lead + len;
      }
      return { k: recs.length - 1, p: endOf(recs[recs.length - 1]) };
    };
    const marks = [];
    for (let h = Math.floor(t / HOUR) * HOUR; h < E; h += HOUR) for (const [at, len, kind] of clock) if (h + at >= t && h + at < E) marks.push({ M: h + at, len, kind });
    marks.push({ M: E, len: 0, kind: 'end' }); // the slot's end, a top of the hour that is the next slot's: the show stops before it
    marks.sort((x, y) => x.M - y.M);
    marks.forEach((m, i) => {
      if (done()) return;
      if ((m.kind === 'hard' && t > m.M + TALK_HARD) || (m.kind === 'float' && t > m.M + TALK_FLOAT)) return; // passed in a break that ran long
      if (t < m.M) { const c = stopFor(m.M, m.kind === 'end' ? 'top' : m.kind); playTo(c.k, c.p); }
      if (done() || m.kind === 'end') return;
      const next = marks[i + 1], top = marks.find((x, j) => j > i && (x.kind === 'top' || x.kind === 'end')), o = pi ? { pi: -1 } : {}; // o: a break inside the show is the show's
      const R = Math.min(m.kind === 'float' ? t + m.len : Math.max(t, m.M + m.len), top ? top.M : Infinity), back = !next || next.M > R; // back: the show comes back right after
      if (m.kind === 'top') { if (t < m.M) fillTo(m.M, o, false); brk('id', Math.min(PB, R - t), o); }
      newsBlock(m.kind === 'top' ? 'top' : 'bottom', R, o, back);
      fillTo(R, o, back);
    });
    noNews = false; // a game over early: the news again
    rest(E);
  };
  const endOf = (x) => (x.out != null ? x.out : (x.skip || 0) + x.d - (x.lead || 0)); // where a recording ends, in its file
  // Where recording x, playing from position a now, stops before air time X: its pause nearest before X, within
  // TALK_HARD of it (or within) and TALK_EDGE clear of where it picked up and of its end; else a second before X.
  const stopBefore = (x, a, X, within = TALK_HARD) => {
    const lead = x.lead || 0, b = endOf(x), w = (p) => t + lead + Math.ceil(p - a);
    const pz = (x.pz || []).filter((y) => y > a + TALK_EDGE && y < b - TALK_EDGE && w(y) <= X - 1 && w(y) >= X - within);
    return pz.length ? Math.max(...pz) : a + Math.max(0, X - 1 - t - lead);
  };
  // A pirate's slot, or a shop's, from t to E: the station break, then its recordings straight through.
  const freeSlot = (sl, E) => {
    const T0 = t, sh = shows[sl.sh] || {}, fr = sh.fr ? [sh.fr, /^\d{3}0s$/.test(sl.dt) ? sl.dt : (sl.dt || '').slice(0, 4), sh.af || '', 1] : null; // its year, or "1960s"
    let pi = 0;
    if (S.tapes && fr) push({ k: 'imaging', n: ann.fr++, fr }, Math.min(PB, E - t)); // counted by themselves, as every slot of a shop's has one: its sweepers, and the legal IDs these open with, each keep their turns
    else brk(fr || t % HOUR ? 'imaging' : 'id', Math.min(PB, E - t), fr ? { fr } : {});
    for (const x of sl.items) {
      const lead = x.lead || 0, a = x.skip || 0, b = endOf(x), left = E - t - lead;
      if (left < Math.min(TALK_EDGE, b - a)) break; // too little of the slot to start it in
      const p = Math.ceil(b - a) <= left ? b : stopBefore(x, a, E, TALK_FREE);
      const sid = (x.ids || []).filter((q) => q >= a && q + PB <= p).map((q) => [lead + Math.round(q - a), ann.id++]); // where its legal IDs are read over it
      push(Object.assign({}, x, { skip: a, out: p, lead, pi, s0: a, e0: b }, sid.length ? { sid } : {}, pi++ ? {} : { at0: T0 }), lead + Math.ceil(p - a));
      if (p < b) break; // the slot is over
    }
    rest(E);
  };
  // A show on its own points, from t to E: each recording due at its point, the breaks between them.
  const ownSlot = (sl, E) => {
    const recs = sl.items, T0 = t;
    const sh = shows[sl.sh] || {}, from = sh.fr ? [sh.fr, (sl.dt || '').slice(0, 4), sh.af || ''] : null;
    let pi = 0;
    // A piece: recording x from position a to b, its load gap first. The liner before another town's show introduces it:
    // the town, the year it aired, and what goes after them (02-breaks.js introTake).
    const piece = (x, a, b) => { const lead = x.lead || 0, p = pi++, g = segs[segs.length - 1]; if (!p && from && g && g.k === 'imaging') g.fr = from; push(Object.assign({}, x, { skip: a, out: b, lead, pi: p, s0: x.skip || 0, e0: endOf(x) }, p ? {} : { at0: T0 }), lead + Math.ceil(b - a)); };
    // The air from t to U: fill, the legal ID at each top of the hour from now to U, and the liner where the show
    // comes back (liner); a break inside the show is the show's (pi -1).
    const gapTo = (U, liner) => {
      const o = pi ? { pi: -1 } : {}, next = Math.ceil(t / HOUR) * HOUR;
      if (next > t) newsBlock('bottom', Math.min(U, next), o, liner && U <= next); // where the break is the half hour's
      for (let h = next; h <= U || h === t; h += HOUR) { if (t < h) fillTo(h, o, false); if (t === h) { brk('id', PB, o); newsBlock('top', Math.min(U, h + HOUR), o, liner && U <= h + HOUR); } }
      if (t < U) fillTo(U, o, liner); else if (liner && t + PB <= E) brk('imaging', PB, o);
    };
    for (const x of recs) {
      if (t >= E) break;
      const lead = x.lead || 0, U = Math.max(t, T0 + (x.due || 0) - lead);
      if (U >= E) break; // due at the slot's end or after it (a short week cuts the slot): the rest of the slot is fill
      gapTo(U, true); // the break before it, to its due
      let a = x.skip || 0;
      const b = endOf(x);
      while (b - a >= 1 && t < E) {
        const h = (Math.floor(t / HOUR) + 1) * HOUR, X = Math.min(h, E); // the next top of the hour, or the slot's end
        if (t + lead + Math.ceil(b - a) <= (X === E ? E : X - 1)) { piece(x, a, b); break; } // whole to its slot's very end; a second clear of any other top of the hour
        const p = stopBefore(x, a, X);
        if (p - a >= 1) { piece(x, a, p); a = p; }
        if (X === E) break; // the slot's end: the rest doesn't air
        gapTo(h, true); // the legal ID at :00, the liner, and the recording goes on
      }
    }
    noNews = false; // a game over early: the news again
    rest(E);
  };
  for (const sl of slots) {
    const a = Math.max(sl.a, t), e = Math.min(sl.e, L);
    if (a >= e) continue;
    if (a > t) rest(a);
    noNews = !!(shows[sl.sh] || {}).nn;
    if (S.free || S.tapes) freeSlot(sl, e);
    else if (sl.items.some((x) => x.due != null)) ownSlot(sl, e);
    else talkSlot(sl, e, talkClock(shows[sl.sh]));
  }
  if (t < L) rest(L);
  return segs;
}
