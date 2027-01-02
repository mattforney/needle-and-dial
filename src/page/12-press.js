// src/page/12-press.js, part of the page's own script (audit M9): the press: the station's poster, printed live behind the first screen, and the inks the page takes from it.
// SPDX-License-Identifier: MPL-2.0
/* ---------- The press ---------- */
// Every station is a poster in four inks (src/stations.json, inks): its ground, its two colours and its key ink, the dark
// one. Its picture is three plates, how much of each ink goes where, with the key plate's drawing over them, and its call
// letters an outline in the colour that leads (posters/, made by tools/posters.py); the press lays the plates down as three
// screens of dots, on paper cut out of the ground. Tuning is the register: on a station the plates land on each other, and
// between stations they slide apart and the ink breaks up into static. Power runs it: off, the poster has its key plate
// alone, a line drawing on its own ground, and switched on, the colours roll over it and its waves go out. A device in its
// dark setting gets the night print: the key ink is the ground. It draws only while something moves, and nothing with the
// sheet out of sight.
const STOCK = TABLE.print, NIGHT = matchMedia('(prefers-color-scheme: dark)');
const rgbOf = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255), hexOf = (c) => '#' + c.map((v) => Math.round(v * 255).toString(16).padStart(2, '0')).join('');
const blend = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
// A station's inks as they're used now, by day or by night: the ground, what letters the page on it, the paper, the two
// colours, the key ink, the call letters', and the one that shows beside theirs when they're out of register.
function inksOf(S) {
  const dark = NIGHT.matches, [own, first, second, key] = S.inks.map(rgbOf), paper = rgbOf(dark ? STOCK.night : STOCK.paper), ink = dark ? blend(own, paper, STOCK.lift) : key;
  return { dark, own, first, second, key, paper, ink, lead: dark ? ink : S.lead === 2 ? second : first, ghost: S.lead === 2 || dark ? first : second, ground: dark ? key : own };
}
// The sheet's one shader. By day an ink darkens what it's laid on; by night, off the cut paper, it covers it. A plate's
// alpha is its picture and the drawing over it (tools/posters.py, LEVELS): a line at three eighths, a thin thing at four
// fifths, the rest of the picture full. By night the lines are the ground's own ink, so the paper is cut to the inside of them.
const PRESS_FS = `precision highp float;
uniform vec2 size,slideA,slideB,mid;uniform float dpr,cell,noise,seed,wave,foot,reach,night;
uniform vec4 art,call,hush1,hush2;uniform vec3 roll,paper,ground,inkA,inkB,inkK,lead,ghost,bare,own;uniform sampler2D plates,letters,grain;
float calm=1.;
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec4 plate(vec2 p){vec2 t=(p-art.xy)/art.z;if(t.x<0.||t.y<0.||t.x>1.||t.y>1.)return vec4(0.);vec4 c=texture2D(plates,t);return vec4(c.rgb*smoothstep(.12,.3,c.a),c.a);}
float letter(vec2 p){vec2 t=(p-call.xy)/call.zw;if(t.x<0.||t.y<0.||t.x>1.||t.y>1.)return 0.;return texture2D(letters,t).a;}
float dots(float ink,float turn,vec2 p,float c,float n,float s){float a=cos(turn),b=sin(turn);vec2 q=vec2(p.x*a+p.y*b,p.y*a-p.x*b)/c;
 ink=mix(ink,pow(hash(floor(q+.5)+s),2.2)*.8,n)*calm;
 float th=.5-.25*(cos(q.x*6.28318)+cos(q.y*6.28318)),e=1.7/(c*dpr);return clamp((ink*1.06-.03-th)/e+.5,0.,1.)*step(.015,ink);}
float hush(vec2 p,vec4 q){vec2 d=max(max(q.xy-p,p-q.xy-q.zw),0.);return smoothstep(0.,34.,length(d));}
vec3 lay(vec3 c,vec3 ink,float d,float on,vec3 off){vec3 m=c*(1.-d*(1.-ink/paper));return mix(m,mix(mix(c,off,d),m,on),night);}
float laid(float w,vec2 p){return clamp((w*1.5-p.x/size.x*dpr-.1)/.32,0.,1.);}
void main(){
 vec2 p=vec2(gl_FragCoord.x,size.y-gl_FragCoord.y)/dpr,g=p-mid;vec4 o=plate(p),a=plate(p-slideA),b=plate(p-slideB);
 float all=smoothstep(.12,.3,o.a),clear=smoothstep(.42,.54,o.a),line=all*(1.-mix(smoothstep(.85,.95,o.a),clear,night)),on=mix(all,clear,night),r=length(g),up=step(p.y,foot+60.),n=noise*up,loose=min(1.,n*4.),m=letter(p)*(1.-on);
 float ring=clamp((.5+.5*cos(r*6.28318/wave))*1.5-.62,0.,1.)*.55*clamp(1.25-r/reach,0.,1.)*(1.-smoothstep(foot,foot+90.,p.y));
 vec3 c=ground*(1.-dots(ring*laid(roll.x,p)*(1.-max(on,m)),.38,g,cell*1.25,0.,0.)*(1.-(ground*.82+inkA*.18)/max(ground,vec3(.01))));
 calm=mix(1.,hush(p,hush1)*hush(p,hush2),min(1.,noise*1.5));
 c=mix(c,paper,max(on,m*loose));
 float la=letter(p-slideA),sA=dots(1.,.2618,g,cell,n,seed*7.),sB=dots(.86,1.309,g,cell,n,seed*3.),fade=.62*smoothstep(.36,1.06,(p.y-call.y)/call.w);
 c=mix(c,ghost,letter(p-slideB)*(1.-on)*loose*sB);
 c=mix(c,mix(bare,lead,laid(roll.y,p)),la*(1.-on)*mix(1.,sA,loose));
 c=mix(c,mix(inkK,mix(lead,inkK,.4),night*(1.-loose)),m*mix(la,1.,loose)*dots(fade,.7854,g,cell*.86,n*.75,seed*11.));
 float one=(o.b*.8+o.r*.36+o.g*.3+.01)*on;
 c=lay(c,inkB,dots(b.g*laid(roll.y,p),1.309,g,cell,n,seed*3.)*up,on,inkB);
 c=lay(c,inkA,dots(a.r*laid(roll.z,p),.2618,g,cell,n,seed*7.)*up,on,inkA);
 c=lay(c,inkK,dots(mix(one,o.b,roll.z),.7854,g,cell*.86,n*.75,seed*11.)*up,on,mix(own,ground,.25));
 c=mix(c,inkK,line*mix(1.,dots(1.,.7854,g,cell*.6,n*.8,seed*5.),loose));
 vec4 q=texture2D(grain,p/256.);gl_FragColor=vec4(mix(c,q.rgb,q.a),1.);}`;
const PRESS = { up: false, gl: null, at: {}, key: '', q: 1, power: 0, seen: null, t: 0, raf: 0, later: 0, plates: new Map(), type: null, near: true, seed: 0, said: '', flat: '' };
// Which poster is on the press at a frequency, its neighbour that way, and how near register it is: 1 on the station, 0
// half way to the next.
function proofAt(b, f) {
  const L = bandStations(b).sort((p, q) => p.f - q.f); if (!L.length) return null;
  const S = L.reduce((x, y) => (Math.abs(y.f - f) < Math.abs(x.f - f) ? y : x)), up = f > S.f, N = L.filter((x) => (up ? x.f > S.f : x.f < S.f)).reduce((x, y) => (!x || Math.abs(y.f - S.f) < Math.abs(x.f - S.f) ? y : x), null);
  const half = N ? Math.abs(N.f - S.f) / 2 : Math.max(1e-6, Math.abs(RANGE[b][up ? 1 : 0] - S.f)), w = b === 'AM' ? 14 : b === 'SW' ? 25 : .32, off = Math.abs(f - S.f);
  return { S, N, q: 1 - Math.min(1, Math.max(0, off - w * .3) / Math.max(half - w * .3, w * .5)), t: N ? Math.min(.5, off / half / 2) : 0 };
}
// How much of its square a picture fills: from its foot up, so that a wide, low one (the hat on the diner) is drawn as large
// as its place allows, and across, row by row. A browser that lets no script read a canvas makes it all of it.
function shapeOf(im) {
  const n = 80, c = document.createElement('canvas'); c.width = c.height = n;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0, n, n);
  const px = x.getImageData(0, 0, n, n).data, rows = Array.from({ length: n }, (_, r) => { let l = n, e = 0; for (let k = 0; k < n; k++) if (px[(r * n + k) * 4 + 3] > 60) { l = Math.min(l, k); e = k + 1; } return [l / n, e / n]; });
  const top = rows.findIndex(([l]) => l < 1); return { tall: top < 0 ? 1 : 1 - top / n, wide: Math.max(...rows.map((r) => r[1])), left: rows.map((r) => r[0]) };
}
// Where a picture goes in its box: as large as it fits, in the middle, and off the site's name, which a phone's low poster
// has beside it. It moves over for the name first, and only then gets smaller.
function seat(T, [ax, ay, aw, ah], clear, [mx, my, mw, mh]) {
  let s = Math.min(aw, (ah - clear) / (T ? T.tall : 1)), x = ax + (aw - s) / 2;
  for (let k = 0; T && k < 40; k++, s *= .985) {
    const y = ay + ah - s; x = ax + (aw - s) / 2;
    T.left.forEach((l, r) => { if (l < 1 && y + r / 80 * s < my + mh + 2) x = Math.max(x, mx + mw + 7 - l * s); });
    if (x + T.wide * s <= ax + aw + .5) break;
  }
  return [x, ay + ah - s, s];
}
// A station's plates and its call letters, asked for as the dial comes near it, and kept.
function platesOf(key) {
  const have = PRESS.plates.get(key); if (have) return have.tex ? have : null;
  const o = { tex: null, img: new Image(), call: new Image() }; PRESS.plates.set(key, o);
  o.call.crossOrigin = 'anonymous'; // as a style's mask asks for the same file, so one request, the head's, serves both
  const load = (im, src) => new Promise((ok, no) => { im.onload = ok; im.onerror = no; im.src = 'posters/' + src; });
  Promise.all([load(o.img, key + '-plates.webp'), load(o.call, key + '-call.svg')]).then(() => { if (PRESS.gl) { o.tex = PRESS.gl.createTexture(); Object.assign(o, shapeOf(o.img)); takeTexture(0, o.tex, o.img); pressGo(); } else PRESS.plates.delete(key); }, () => { dlog(`${key}'s poster didn't load`); setTimeout(() => PRESS.plates.delete(key), 30000); });
  return null;
}
function takeTexture(unit, tex, from, wrap = PRESS.gl.CLAMP_TO_EDGE) {
  const { gl } = PRESS; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, from);
  for (const [k, v] of [[gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
}
// With no graphics chip, a browser works WebGL out on the processor the radio keeps its time by: a second's tuning takes
// it a second or two on every core, and the sound comes in late. Such a computer has the printed poster too. The browser is
// asked not to give a slow WebGL (failIfMajorPerformanceCaveat); one that gives it all the same, as Firefox does, is known
// by the chip's name. The name alone won't do: Brave keeps it from every page, so its listeners without a chip had the live
// poster, and it came apart as the page was scrolled down and back up (2 Jan 2027). Brave, Chrome and Edge, drawing a page
// without the chip, leave out the part of a WebGL canvas that mirrors what covers it, here the dial: the old page shows there.
function onProcessor(gl) {
  let name = gl.getParameter(gl.RENDERER); if (name === 'WebKit WebGL') { const e = gl.getExtension('WEBGL_debug_renderer_info'); if (e) name = gl.getParameter(e.UNMASKED_RENDERER_WEBGL); }
  return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(name);
}
function pressReady() {
  const gl = $('#sheet').getContext('webgl', { alpha: false, antialias: false, powerPreference: 'low-power', failIfMajorPerformanceCaveat: true }); if (!gl || onProcessor(gl)) return false;
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}'], [gl.FRAGMENT_SHADER, PRESS_FS]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) { dlog('the press: ' + gl.getShaderInfoLog(h)); return false; } gl.attachShader(p, h); }
  gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const a = gl.getAttribLocation(p, 'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
  for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) - 1; i >= 0; i--) { const { name } = gl.getActiveUniform(p, i); PRESS.at[name] = gl.getUniformLocation(p, name); }
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.uniform1i(PRESS.at.plates, 0); gl.uniform1i(PRESS.at.letters, 1); gl.uniform1i(PRESS.at.grain, 2);
  Object.assign(PRESS, { gl, type: { tex: gl.createTexture(), c: document.createElement('canvas'), id: '' } }); PRESS.plates.clear();
  const grain = gl.createTexture(), im = new Image(); takeTexture(2, grain, new ImageData(1, 1), gl.REPEAT); // the stock's grain, the page's own tile of it, once it's here
  im.onload = () => { if (PRESS.gl === gl) { takeTexture(2, grain, im, gl.REPEAT); pressGo(); } }; im.src = 'posters/grain.webp'; return true;
}
// Where the poster's parts are on the sheet: the page's own boxes for them, so the style decides the layout.
function pressSize() {
  const s = $('#radio'), c = $('#sheet'), w = s.clientWidth, h = s.clientHeight; if (!w || !PRESS.up) return;
  const at = s.getBoundingClientRect(), of = (sel) => { const r = $(sel).getBoundingClientRect(); return [r.left - at.left, r.top - at.top, r.width, r.height]; }, d = Math.min(2, devicePixelRatio || 1, Math.sqrt(6e6 / (w * h)));
  const W = Math.round(w * d), H = Math.round(h * d); if (PRESS.gl && (c.width !== W || c.height !== H)) { c.width = W; c.height = H; }
  const mark = of('.mark'), line = of('header.top'), num = of('#num'); if (w < 600) num[2] = Math.min(num[2], 128); // what's written on the poster, which the static keeps off
  const art = of('#art'), clear = Math.max(art[3] * .05, num[1] < art[1] + 8 ? num[1] + num[3] - art[1] : 0); // over the picture: the frequency, on a phone, or a little of the ground
  Object.assign(PRESS, { w, h, d, art, clear, mark, room: of('#room'), foot: of('#tuneDial')[1] - 34, words: [$('header.top .sub').offsetHeight ? [mark[0], mark[1], line[0] + line[2] - mark[0], line[1] + line[3] - mark[1]] : mark, num] }); pressGo();
}
// The page's own ink follows the poster's: its ground, its lettering, its two colours, and the browser's own bars where they take one.
function pressInk(S, on = R.on) {
  const id = [S.key, on, NIGHT.matches].join(' '), r = document.documentElement.style; if (PRESS.said === id) return; PRESS.said = id;
  const k = inksOf(S), ground = hexOf(k.ground), ink = hexOf(k.ink);
  for (const [name, c] of [['--flood', ground], ['--key', ink], ['--ia', on ? hexOf(k.first) : ink], ['--ib', on ? hexOf(k.second) : ink]]) r.setProperty(name, c);
  for (const m of document.querySelectorAll('meta[name="theme-color"]')) m.content = ground;
}
// Without WebGL, or a graphics chip to run it, the page shows the poster printed beforehand, whether the set is on or off:
// its picture as wide as the live one, and its call letters.
function pressFlat() {
  const p = proofAt(R.band, R.f[R.band]), { art } = PRESS; if (!p || !art) return; pressInk(p.S, true);
  const wide = Math.round(Math.min(art[2], art[3]) * 1.11), id = [p.S.key, NIGHT.matches, wide].join(' '), r = $('#room').style; if (PRESS.flat === id) return; PRESS.flat = id; // the needle asks at every step it moves
  Object.assign($('#art').style, { backgroundImage: `url(posters/${p.S.key}${NIGHT.matches ? '-night' : ''}.webp)`, backgroundSize: wide + 'px auto' });
  r.maskImage = r.webkitMaskImage = `url(posters/${p.S.key}-call.svg)`; r.background = hexOf(inksOf(p.S).lead);
}
function pressGo() { if (!PRESS.up) return; if (!PRESS.gl) return pressFlat(); if (!PRESS.raf && PRESS.near) PRESS.raf = requestAnimationFrame(pressStep); }
function pressStep(t) {
  const X = PRESS, dt = Math.min(.05, Math.max(.001, (t - X.t) / 1000 || .016)); X.raf = 0; X.t = t; if (!X.w || !X.gl) return;
  const f = R.f[R.band], p = proofAt(R.band, f); if (!p) return;
  const calm = CALM.matches, ease = (s) => (calm ? 1 : 1 - Math.exp(-dt / s)), want = R.on ? p.q : 1, goal = R.on ? 1 : 0, k = inksOf(p.S), n = p.N && inksOf(p.N);
  if (p.S.key !== X.key) { X.q = X.key && R.on ? Math.min(X.q, .1) : want; X.key = p.S.key; }
  pressInk(p.S);
  X.q = want < X.q ? want : X.q + (want - X.q) * ease(.1); if (want - X.q < .004) X.q = want; // out of register at once, back into it as a plate settles
  X.power = calm ? goal : goal ? Math.min(1, X.power + dt / 1.5) : Math.max(0, X.power - dt / .45);
  const to = [n ? blend(k.ground, n.ground, p.t * p.t * 2) : k.ground, k.first, k.second, k.key, k.own, k.lead, k.ghost]; // half way to the next station, half way to its ground
  X.seen = X.seen && X.power > 0 ? X.seen.map((c, i) => blend(c, to[i], ease(.13))) : to;
  const moving = X.power !== goal || X.q !== want || X.seen.some((c, i) => c.some((v, j) => Math.abs(v - to[i][j]) > .003)), off = R.on ? 1 - X.q : 0; if (!moving) X.seen = to;
  pressDraw(p.S, k, off, f); if (p.N) platesOf(p.N.key);
  if (moving) X.raf = requestAnimationFrame(pressStep);
  else if (off > .02 && !calm && !X.later && X.near) X.later = setTimeout(() => { X.later = 0; X.seed = (X.seed + 1) % 97; pressGo(); }, 120); // the static moves, eight times a second
}
function pressDraw(S, k, off, f) {
  const X = PRESS, { gl, d, type } = X, T = platesOf(S.key), roll = (a, b) => { const x = 1 - Math.min(1, Math.max(0, (X.power - a) / (b - a))); return 1 - x * x; }; // each ink's turn as the power comes up
  const [ax, ay, aw, ah] = X.art, side = Math.min(aw, ah), [x, y, s] = seat(T, X.art, X.clear, X.mark), [rx, ry, rw, rh] = X.room, ratio = T ? T.call.naturalWidth / T.call.naturalHeight : 4, whole = (v) => Math.round(v * d) / d, lw = whole(Math.min(rw, rh * ratio, 4096 / d)), lh = whole(lw / ratio); // the letters on whole pixels, so their edges are clean
  const slip = side * (.2 * Math.pow(off, 1.35) + (R.on ? .035 * (1 - roll(.75, 1)) : 0)), id = [S.key, lw, d].join(' '), one = (n, v) => gl.uniform1f(X.at[n], v), two = (n, ...v) => gl.uniform2f(X.at[n], ...v), three = (n, v) => gl.uniform3f(X.at[n], ...v), four = (n, v) => gl.uniform4f(X.at[n], ...v);
  if (T && type.id !== id) { type.id = id; type.c.width = Math.round(lw * d); type.c.height = Math.max(1, Math.round(lh * d)); type.c.getContext('2d').drawImage(T.call, 0, 0, type.c.width, type.c.height); takeTexture(1, type.tex, type.c); } // the call letters, at the size they're shown
  gl.activeTexture(gl.TEXTURE0); if (T) gl.bindTexture(gl.TEXTURE_2D, T.tex);
  gl.viewport(0, 0, gl.canvas.width, gl.canvas.height); two('size', gl.canvas.width, gl.canvas.height); two('mid', ax + aw / 2, ay + ah - side * .55); const cell = Math.max(3.7, Math.min(5.6, side / 86)); two('slideA', whole(cell * .12 - slip * .8), whole(slip * .3 - cell * .08)); two('slideB', slip - cell * .14, cell * .1 - slip * .4); // never quite in register, as no press is
  one('dpr', d); one('cell', cell * (1 + off * 1.7)); one('noise', Math.pow(off, .8) * .92); one('seed', X.seed); one('foot', X.foot); one('reach', X.w * .8); one('night', k.dark ? 1 : 0);
  one('wave', S.band === 'AM' ? 38000 / f : S.band === 'SW' ? 34 : 24); // its transmitter's waves, closer together up the AM dial as they are in the air
  four('art', [T ? x : -9999, y, s, 0]); four('call', [T ? whole(rx) : -9999, whole(ry + rh - lh), lw, lh]); four('hush1', X.words[0]); four('hush2', X.words[1]); three('roll', [roll(0, .5), roll(.28, .75), roll(.5, .95)]);
  for (const [i, n] of ['ground', 'inkA', 'inkB', 'inkK', 'own', 'lead', 'ghost'].entries()) three(n, X.seen[i]); three('paper', k.paper); three('bare', k.ink);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
// The poster tunes too: drawn along, it goes half as far as the dial would.
{
  const s = $('#poster'); let x = 0, f = 0, b = '';
  slide(s, {
    hold: (e) => { x = e.clientX; b = R.band; f = R.f[b]; }, waits: () => true, tap: () => {},
    move: (e) => { if (b !== R.band) return; cancelAnimationFrame(SWEEP); R.f[b] = clampF(b, f + (e.clientX - x) / Math.max(320, s.clientWidth * .8) * (RANGE[b][1] - RANGE[b][0]) * .5); drawNeedle(); },
    drop: (e) => settle(reachOf(e)), back: () => { if (b === R.band) { R.f[b] = f; drawNeedle(); } },
  });
}
function startPress() {
  const c = $('#sheet'); PRESS.up = true;
  NIGHT.addEventListener('change', () => { PRESS.seen = null; pressGo(); });
  const flat = (yes) => { $('#radio').classList.toggle('nogl', yes); PRESS.flat = ''; if (yes) { PRESS.gl = null; pressFlat(); } else for (const q of ['#art', '#room']) $(q).removeAttribute('style'); };
  if (!pressReady()) flat(true);
  // A phone may take the sheet back while the page is out of sight, and give it again later: the printed poster stands in.
  c.addEventListener('webglcontextlost', (e) => { e.preventDefault(); flat(true); }); c.addEventListener('webglcontextrestored', () => { if (pressReady()) { flat(false); pressSize(); } });
  new IntersectionObserver(([e]) => { PRESS.near = e.isIntersecting; if (PRESS.near) pressGo(); }).observe(c); const o = new ResizeObserver(pressSize); o.observe($('#radio')); o.observe($('#num')); pressSize(); // the frequency too: the static keeps clear of it, however long the station's name
}
