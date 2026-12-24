// src/page/20-start.js, part of the page's own script (audit M9): the start: the stations' records waiting, and the page's names for the tests (window.SKY).
// SPDX-License-Identifier: MPL-2.0
if (QS.get('selftest') === '1') runSelftest();
PARTS_LIVE = true;
if (Object.keys(PARTS).length > PARTS_AT_START) partsSoon();
for (const w of WEEKS) for (const src of partsMissing(w, PARTS)) fetchPart(src); // those PART_WAIT went past, still coming
window.SKY = { R, STATIONS, STATIONS_ALL, SCH, A, holds, SLEEP, sleepAt, nightOf, setSleep, sleepGain, get parts() { return Object.keys(PARTS); }, PRESETS, bankLink, posOf, fAt, fadeTo, fadeNow, power, seek, sweepTo, beat, FADE, selftest, LIMITER, LIM, makeupDb, setLimiter, hpCoeffs, ANN, annPrep, annStart, newsPick, newsStart, describe, SOFT, SOFT_DIP, dipNow, log: () => DBG.lines.join('\n'), clock: CLOCK, get snapshots() { return SNAPS.map((s) => s.from); }, get later() { return LATER.map((s) => s.from); }, get PLAY() { return PLAY; }, get FILL() { return FILL; }, get TUNED() { return TUNED; }, get TROUBLE() { return TROUBLE; }, OUTAGE, STANDBY };
