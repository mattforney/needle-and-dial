// src/page/14-presets.js, part of the page's own script (audit M9): the presets: six keys a band, a hold to save, undo, reset, a bank shared in a link.
// SPDX-License-Identifier: MPL-2.0
/* ---------- Presets: a bank of six per band, as on a car radio ---------- */
// A press tunes to the frequency a button holds; holding it (or Shift with its number key) stores the
// frequency the dial is on. By default the AM bank runs WHOX to WGPN and leaves out WPGE.
const BANK = 6, PRESET_KEYS = { AM: ['whodunit', 'midnight', 'rocket', 'saddle', 'laugh', 'gramophone'], FM: ['nocturne', 'freeform', 'tapers', 'fm879', 'fm945', 'shoppers'], SW: ['numbers'] };
const fLabelOf = (band, f) => (band === 'AM' ? Math.round(f) + ' AM' : band === 'SW' ? (f / 1000).toFixed(3) + ' MHz' : f.toFixed(1) + ' FM');
const lettersOf = (S) => (S && S.fRest === S.fLabel ? S.call + ' ' : ''); // said before a frequency: nothing for 87.9, which is named for it
const fqOf = (band, f) => (band === 'AM' ? String(Math.round(f)) : band === 'SW' ? (f / 1000).toFixed(3) : f.toFixed(1)); // a preset key's figure
const defaultBank = (b) => Array.from({ length: BANK }, (_, k) => { const S = STATIONS.find((x) => x.key === PRESET_KEYS[b][k]); return S ? S.f : null; });
const PRESETS = (() => {
  const d = {};
  for (const b of BANDS) d[b] = defaultBank(b);
  try { const s = JSON.parse(localStorage.getItem('needle-dial.presets') || 'null'); if (s) for (const b of BANDS) if (Array.isArray(s[b]) && s[b].length === BANK) d[b] = s[b].map((f) => (typeof f === 'number' && isFinite(f) ? clampF(b, f) : null)); } catch (e) {}
  return d;
})();
const stationAt = (band, f) => bandStations(band).find((S) => signalOf(S, f) > 0.9) || null;
const storePresets = () => { try { localStorage.setItem('needle-dial.presets', JSON.stringify(PRESETS)); } catch (e) {} };
const sameBank = (p, q) => p.every((f, k) => (f == null ? q[k] == null : q[k] != null && Math.abs(f - q[k]) < 1e-6));
const bandName = (b) => (b === 'SW' ? 'shortwave' : b);
const onPreset = (pf) => Math.abs(R.f[R.band] - pf) <= (R.band === 'AM' ? 3 : R.band === 'SW' ? 6 : .05); // whether the dial is on it
function markPresets() { for (const b of document.querySelectorAll('#presets [aria-pressed]')) b.setAttribute('aria-pressed', String(onPreset(PRESETS[R.band][+b.dataset.slot]))); }
function renderPresets() {
  const on = document.activeElement && document.activeElement.closest('#presets button'); // the keyboard keeps its place
  $('#presets').innerHTML = PRESETS[R.band].map((pf, k) => {
    // A key is named by what it shows (audit C1: a name must hold the visible label, so a voice user can say what they
    // see), and a station's key then says which preset it is, the number it doesn't show. How to save is the group's
    // description.
    if (pf == null) return `<button type="button" class="empty" data-slot="${k}"><b>${k + 1}</b><span class="kl">Empty<i class="kh"> · hold to save</i></span></button>`;
    const S = stationAt(R.band, pf), fq = fqOf(R.band, pf), by = S && S.call === fq ? S.band : fq; // 87.9's own name is its figure
    return `<button type="button" data-slot="${k}"${S ? ` data-i="${STATIONS.indexOf(S)}"` : ''} aria-pressed="${onPreset(pf)}" title="${S ? esc(nameOf(S)) + ' — ' + esc(fmtText(S, weekAt(nowS()))) : 'Between stations'}. Hold to save the dial’s frequency here instead."${S ? ` data-key="${S.key}"` : ''}>${S ? `<b>${S.call}</b><span class="kf1"> ${by}</span><span class="kl"><i>${esc(nameOf(S))}</i><span class="kf2"><i> · </i>${by}</span></span><span class="sr">, preset ${k + 1}</span>` : `<b>${k + 1}</b><span class="kl">${fq}</span><span class="sr">${fLabelOf(R.band, pf).slice(fq.length)}, between stations</span>`}</button>`;
  }).join('');
  if (on) $(`#presets button[data-slot="${on.dataset.slot}"]`).focus();
  // Reset and Share show once the band's keys differ from the ones it came with; their names say which band.
  $('#bankTools').hidden = sameBank(PRESETS[R.band], defaultBank(R.band));
  $('#presetReset').setAttribute('aria-label', `Reset the ${bandName(R.band)} presets`);
  $('#presetShare').setAttribute('aria-label', `Share the ${bandName(R.band)} presets`);
}
// Holding a key saves the station to it; if that replaced a different one, the engraving under the keys offers Undo
// for 10 s (and Ctrl+Z or Cmd+Z does the same).
const UNDO = { t: 0, b: '', k: -1, prev: null };
function savePreset(k) {
  const b = R.band, f = TUNED && TUNED.band === b ? TUNED.f : b === 'FM' ? Math.round(R.f[b] * 10) / 10 : Math.round(R.f[b]), S = stationAt(b, f), prev = PRESETS[b][k];
  PRESETS[b][k] = f;
  storePresets();
  renderPresets();
  const btn = $(`#presets button[data-slot="${k}"]`); if (btn) { btn.classList.add('saved'); setTimeout(() => btn.classList.remove('saved'), 700); }
  const was = prev != null && Math.abs(prev - f) > 1e-6 ? prev : null, P = was != null ? stationAt(b, was) : null, name = (x, F) => lettersOf(F) + fLabelOf(b, x);
  tell(`Saved ${name(f, S)} to preset ${k + 1}.` + (was != null ? ` It held ${name(was, P)}; Undo, under the presets, puts it back.` : ''));
  if (was == null) { undoDone(); return; }
  offerUndo({ b, k, prev: was }, `Saved ${S ? S.call : fLabelOf(b, f)} to preset ${k + 1}`);
}
// Undo, under the keys, for a key saved over (k, what it held) or a whole bank replaced (k = BANK, the bank it was).
function offerUndo(u, say, ms) {
  clearTimeout(UNDO.t); Object.assign(UNDO, u);
  if (LINKED.b) linkDone();
  $('#undoSay').textContent = say;
  $('.engrave').classList.add('undoing'); $('.undo-box').hidden = false;
  UNDO.t = setTimeout(undoDone, ms || 10000);
}
function undoDone() { clearTimeout(UNDO.t); UNDO.k = -1; $('.engrave').classList.remove('undoing'); $('.undo-box').hidden = true; }
function undoPreset() {
  if (UNDO.k < 0) return;
  const { b, k, prev } = UNDO, back = document.activeElement === $('#undo');
  if (k === BANK) PRESETS[b] = prev.slice(); else PRESETS[b][k] = prev;
  storePresets();
  undoDone(); if (b === R.band) renderPresets();
  if (k === BANK) tell(`The ${bandName(b)} presets are yours again.`);
  else { const P = stationAt(b, prev); tell(`Preset ${k + 1} is ${lettersOf(P)}${fLabelOf(b, prev)} again.`); }
  if (back) { const kb = $(`#presets button[data-slot="${k === BANK ? 0 : k}"]`); if (kb) kb.focus(); }
}
// Power first (the owner's idea; roadmap, Phase 2): a key pressed with the set off moves the pointer, as a mechanical push
// button does, and the set stays quiet until Power. The Radio Log and the station rows still switch on and tune in one.
function pressPreset(k) {
  const pf = PRESETS[R.band][k];
  if (pf == null) { $('#sr').textContent = `Preset ${k + 1} is empty. Hold it, or press Shift and ${k + 1}, to save the frequency the dial is on.`; adviseOn(k); return; }
  sweepTo(R.band, pf, 700);
  if (!R.on) { const S = stationAt(R.band, pf); $('#sr').textContent = `${lettersOf(S)}${fLabelOf(R.band, pf)}. The radio is off: Power turns it on.`; }
}
// An empty key, pressed: the line under the keys says what it's for, for a few seconds.
const HELP = $('#presetHelp [aria-hidden]').innerHTML;
function adviseOn(k) { const say = $('#presetHelp [aria-hidden]'); say.textContent = `Preset ${k + 1} is empty. Hold it to save this station.`; clearTimeout(adviseOn.t); adviseOn.t = setTimeout(() => { say.innerHTML = HELP; }, 5000); }
// Reset puts the band's keys back to the stations they came with; Undo, under the keys, puts the listener's back.
function resetBank() {
  const b = R.band, prev = PRESETS[b].slice();
  PRESETS[b] = defaultBank(b); storePresets(); renderPresets();
  offerUndo({ b, k: BANK, prev }, `${bandName(b)} presets reset`);
  tell(`The ${bandName(b)} presets are back to the stations they came with. Undo, under the presets, puts yours back.`);
  $('#undo').focus();
}
// Share puts the band's keys in a link, the page's address with #AM=640,1110,… (each key's figure, an empty key blank),
// for another phone or a friend: on a phone through its share sheet, elsewhere copied, and where nothing can be
// copied, in the address bar.
const bankLink = (b) => { const v = PRESETS[b].map((f) => (f == null ? '' : fqOf(b, f))); while (v.length && v[v.length - 1] === '') v.pop(); return location.origin + location.pathname + '#' + b + '=' + v.join(','); };
async function copyText(txt) {
  if (window.isSecureContext && navigator.clipboard && navigator.clipboard.writeText) { try { await navigator.clipboard.writeText(txt); return true; } catch (e) {} }
  const was = document.activeElement, ta = document.createElement('textarea');
  ta.value = txt; ta.readOnly = true; ta.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;font-size:16px';
  document.body.appendChild(ta); ta.focus(); ta.select(); ta.setSelectionRange(0, txt.length);
  let ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
  ta.remove(); if (was && was.focus) was.focus();
  return ok;
}
// A link, shared: on a phone by its own share sheet, elsewhere copied, or left in the address bar where a page may not copy.
// Share on the ticket is the other (src/page/15-played.js): there its button has little room, and `beside`, next to it, steps aside for the longer words.
async function shareLink(btn, url, text, does, beside) {
  if (navigator.share && matchMedia('(pointer: coarse)').matches) { try { await navigator.share({ title: 'Needle & Dial', text, url }); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
  const ok = await copyText(url), said = ok ? 'Link copied' : 'The link is in the address bar';
  if (!ok) try { history.replaceState(null, '', url); } catch (e) {}
  btn.textContent = !beside ? said : ok ? 'Copied' : 'In the address bar'; if (beside) beside.hidden = !ok; tell(`${said}. ${does}`);
  clearTimeout(shareLink.t); shareLink.t = setTimeout(() => { btn.textContent = 'Share'; if (beside) beside.hidden = false; }, 2500);
}
const shareBank = () => { const b = bandName(R.band); return shareLink($('#presetShare'), bankLink(R.band), `My ${b} presets on Needle & Dial`, `It sets the ${b} presets on another phone or a friend’s.`); };
// A bank from a link: the dial shows that band, and a line at the top asks whether to use the link's presets, with Use
// them and Keep mine; nothing is saved until Use, which offers Undo as any change to the keys does (audit S8, 8 Dec
// 2026: the link used to replace the listener's keys as the page loaded, with 30 s to undo it). A link that isn't six
// frequencies or fewer, each where its band's dial reaches, is left alone, and the address drops it either way, so a
// reload doesn't ask again.
const LINKED = { b: null, vals: null };
function takeSharedBank(hash = location.hash) {
  const m = /^#(AM|FM|SW)=([0-9.,]{0,80})$/.exec(hash);
  if (!m) return;
  if (location.hash) try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {}
  const b = m[1], parts = m[2].split(','), vals = [];
  if (parts.length > BANK) return;
  for (let k = 0; k < BANK; k++) {
    const p = parts[k];
    if (p === undefined || p === '') { vals.push(null); continue; }
    if (!/^\d+(\.\d+)?$/.test(p)) return;
    const f = Number(p) * (b === 'SW' ? 1000 : 1);
    if (!(f >= RANGE[b][0] && f <= RANGE[b][1])) return;
    vals.push(b === 'FM' ? Math.round(f * 10) / 10 : Math.round(f));
  }
  if (vals.every((v) => v == null) || sameBank(vals, PRESETS[b])) return;
  Object.assign(LINKED, { b, vals });
  if (R.band !== b) setBand(b);
  const list = andList(vals.filter((v) => v != null).map((v) => { const S = stationAt(b, v); return S ? S.call : fLabelOf(b, v); }));
  $('#linkSay').textContent = `Use the ${bandName(b)} presets in this link: ${list}?`; $('.link-box').hidden = false; $('.link-box').scrollIntoView({ block: 'nearest' });
  $('#sr').textContent = `This link holds a set of ${bandName(b)} presets: ${list}. Use them, or keep yours? The choice is at the top of the page.`;
}
function linkDone() { LINKED.b = null; LINKED.vals = null; $('.link-box').hidden = true; }
function useLinkedBank() {
  const { b, vals } = LINKED;
  if (!b) return;
  const prev = PRESETS[b].slice();
  linkDone();
  PRESETS[b] = vals; storePresets();
  if (R.band !== b) setBand(b);
  renderPresets();
  offerUndo({ b, k: BANK, prev }, `${bandName(b)} presets from the link`);
  $('#sr').textContent = `The ${bandName(b)} presets are now the ones in the link. Undo, under the presets, puts yours back.`;
  $('#undo').focus();
}
function keepMyBank() {
  const b = LINKED.b;
  if (!b) return;
  linkDone();
  $('#sr').textContent = `Your ${bandName(b)} presets stay as they were.`;
  const kb = $('#presets button[data-slot="0"]'); if (kb) kb.focus();
}

