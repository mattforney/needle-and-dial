// src/page/11-media-session.js, part of the page's own script (audit M9): the lock screen and the media controls.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Media Session ---------- */
// What the phone's lock screen and the media controls show: what's on, the station, and the station's picture (its call
// letters, name and frequency on the cabinet, drawn by tools/icons.js; Matt picked this on 9 Dec 2026).
const artOf = (S) => [{ src: new URL('icons/stations/' + S.key + '.jpg', document.baseURI).href, sizes: '512x512', type: 'image/jpeg' }];
function setMediaSession(S, seg) { if (!('mediaSession' in navigator)) return; try { const d = describe(S, seg); navigator.mediaSession.metadata = new MediaMetadata({ title: d.title, artist: S.call + ' ' + S.fLabel + ' · ' + nameOf(S), album: d.line, artwork: artOf(S) }); } catch (e) {} }
function setPlaybackState() { if (!('mediaSession' in navigator)) return; try { navigator.mediaSession.playbackState = R.on && !A.held ? 'playing' : 'paused'; } catch (e) {} }
if ('mediaSession' in navigator) {
  const act = (a, fn) => { try { navigator.mediaSession.setActionHandler(a, () => { touched(); fn(); }); } catch (e) {} }; // each a touch, for the sleep timer
  act('play', () => { if (R.on) resume('media key'); else power(true); });
  act('pause', () => power(false));
  act('stop', () => power(false));
  act('nexttrack', () => seek(1));
  act('previoustrack', () => seek(-1));
}

