/* Threads. Each run of words any of the Acts has ever contained is drawn as a bar, coloured by
   the Act or order that wrote it, shown from the day it arrived until the day it was removed.
   Every provision gets a fixed slot, wide enough for its longest-ever text, so the layout stays
   still while the words inside it change.
   Data: window.CHARTA (inlined by site/build.py) or data.json beside this file. */
const D = window.CHARTA ?? await (await fetch('data.json')).json();

const ms = s => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10));
const YEAR = 365.2425 * 864e5;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const FADE = calm ? 0 : 0.9 * YEAR;  // words grow in over the months before their day, and fade out before they go
const NAME = {
  base: 'As first passed',
  act: 'Changed by an Act of Parliament',
  instrument: 'Changed by a statutory instrument (an order made under an Act)',
  unexplained: 'Changed, and no annotation says why',
  editorial: 'Typesetting only',
};
const SHORT = {base: 'as first passed', act: 'by Acts', instrument: 'by statutory instruments', unexplained: 'unexplained', editorial: 'typesetting'};
const VAR = {base: '--base', act: '--act', instrument: '--order', unexplained: '--unexplained', editorial: '--editorial'};
const css = getComputedStyle(document.documentElement);
const COLOUR = Object.fromEntries(Object.entries(VAR).map(([k, v]) => [k, css.getPropertyValue(v).trim()]));
const $ = id => document.getElementById(id);
const words = s => (s.match(/\S+/g) || []).length;
const fmt = t => new Date(t).toLocaleDateString('en-GB', {day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'});
const n0 = n => n.toLocaleString('en-GB');

/* ------------------------------------------------------------------ threads */
const P = D.provisions.map(p => {
  const act = D.acts[p.act];
  let L = p.enacted != null ? [{w: p.enacted, b: ms(act.base_day || act.enacted), d: Infinity, k: 'base', s: null}] : [];
  for (const e of p.edits) {
    const t = ms(e[0]), k = e[1], s = e[2];
    if (e[3] === 'omit' || e[3] === 'create') {
      L.forEach(x => { if (x.d === Infinity) x.d = t; });
      if (e[3] === 'create') L.push({w: e[4], b: t, d: Infinity, k, s});
      continue;
    }
    const pos = e[3], q = pos + e[4], nw = {w: e[5], b: t, d: Infinity, k, s}, out = [];
    let c = 0, put = false;
    for (const x of L) {
      if (x.d !== Infinity) { out.push(x); continue; }
      const a0 = c, n = x.w.length;
      c += n;
      const i = Math.min(n, Math.max(0, pos - a0)), j = Math.min(n, Math.max(0, q - a0));
      if (i) out.push({...x, w: x.w.slice(0, i)});
      if (!put && pos < c) { out.push(nw); put = true; }
      if (j > i) out.push({...x, w: x.w.slice(i, j), d: t});
      if (j < n) out.push({...x, w: x.w.slice(j)});
    }
    if (!put) out.push(nw);
    L = out.filter(x => x.w.length);
  }
  L.forEach(x => { x.n = words(x.w); });
  // slot width: the longest the provision is ever drawn, checked where its drawn length can change
  const at = [...new Set(L.flatMap(x => [x.b - FADE, x.b, x.d - FADE, x.d]).filter(Number.isFinite))];
  const room = Math.max(40, ...at.map(t => L.reduce((a, x) => a + x.w.length * shown(x, t), 0)));
  return {...p, act: act, ai: p.act, L, room};
});

/** How much of a thread is drawn at time t, 0 to 1: it is whole on the day it came, gone on the day it went. */
function shown(x, t) {
  const grow = FADE ? Math.min(1, Math.max(0, (t - x.b + FADE) / FADE)) : +(t >= x.b);
  const fade = x.d === Infinity ? 1 : FADE ? Math.min(1, Math.max(0, (x.d - t) / FADE)) : +(t < x.d);
  const k = Math.min(grow, fade);
  return k * k * (3 - 2 * k);
}

/* ------------------------------------------------------------------ events */
const T0 = Math.min(...D.acts.map(a => ms(a.base_day || a.enacted))) - 2 * YEAR;
const T1 = Math.max(...D.acts.map(a => ms(a.today)));
const ev = new Map();
D.acts.forEach((a, i) => ev.set(`${a.enacted}|base|${a.id}`, {t: ms(a.base_day || a.enacted), k: 'base', title: a.base === 'enacted' ? `${a.title} passed` : `${a.title}: text on record from ${fmt(ms(a.base_day))}`, add: P.filter(p => p.ai === i).reduce((s, p) => s + words(p.enacted || ''), 0), del: 0, provs: new Set()}));
P.forEach(p => p.edits.forEach(e => {
  if (e[1] === 'editorial') return;
  const key = `${e[0]}|${e[1]}|${e[2]}`, src = D.sources[e[2]];
  const g = ev.get(key) ?? ev.set(key, {t: ms(e[0]), k: e[1], title: src ? src.title : 'No annotation', add: 0, del: 0, provs: new Set()}).get(key);
  g.provs.add(`${p.act.short} ${label(p)}`);
  if (e[3] === 'create') g.add += words(e[4]);
  else if (typeof e[3] === 'number') { g.add += words(e[5]); g.del += e[4] ? Math.max(1, Math.round(e[4] / 6)) : 0; }
}));
const events = [...ev.values()].sort((a, b) => a.t - b.t);

function label(p) {
  const m = p.id.match(/^section-(\w+)$/);
  if (m) return `s. ${m[1]}`;
  const a = p.id.match(/^schedule-(\w+)(?:-part-(\w+))?(?:-article-(\w+))?/);
  return a ? `Sch. ${a[1]}${a[2] ? ` Pt. ${a[2]}` : ''}${a[3] ? ` Art. ${a[3]}` : ''}` : p.id;
}

/* ------------------------------------------------------------------ the field of threads */
const cv = $('field'), cx = cv.getContext('2d');
let G = null, t = T1, hits = [];

function layout() {
  const W = cv.clientWidth, H = cv.clientHeight, head = 22, rowH = W < 600 ? 6 : 8, gap = W < 600 ? 2 : 4;
  const acts = D.acts.map((a, i) => P.filter(p => p.ai === i));
  const R = Math.floor((H - acts.length * head) / rowH);
  const rows = per => acts.reduce((r, ps) => r + Math.ceil(ps.reduce((s, p) => s + p.room / per + gap, 0) / W), 0);
  let lo = 1e-3, hi = 1e5;  // characters per pixel
  for (let k = 0; k < 60; k++) { const m = Math.sqrt(lo * hi); if (rows(m) <= R) hi = m; else lo = m; }
  let y = 0;
  const heads = acts.map((ps, i) => {
    const h = {text: D.acts[i].title + (D.acts[i].base === 'enacted' ? '' : ` (text from ${D.acts[i].base_day.slice(0, 4)})`), y: y + 15};
    y += head;
    let flat = 0;
    for (const p of ps) { p.x0 = flat; p.y0 = y; flat += p.room / hi + gap; }
    y += Math.ceil(flat / W) * rowH;
    return h;
  });
  G = {W, H, per: hi, rowH, th: Math.max(2, rowH * 0.62), heads};
}

function draw() {
  const d = Math.min(2, devicePixelRatio || 1), {W, H} = G;
  if (cv.width !== Math.round(W * d) || cv.height !== Math.round(H * d)) { cv.width = Math.round(W * d); cv.height = Math.round(H * d); }
  cx.setTransform(d, 0, 0, d, 0, 0);
  cx.clearRect(0, 0, W, H);
  cx.font = '13px "IBM Plex Sans", system-ui, sans-serif';
  cx.fillStyle = css.getPropertyValue('--soft').trim();
  G.heads.forEach(h => cx.fillText(h.text, 0, h.y));
  hits = [];
  for (const p of P) {
    let at = p.x0;
    for (const x of p.L) {
      const len = x.w.length * shown(x, t) / G.per;
      if (len <= 0.05) continue;
      let left = len, f = at;
      cx.fillStyle = COLOUR[x.k];
      while (left > 0.05) {
        const row = Math.floor(f / W), col = f - row * W, piece = Math.min(left, W - col);
        const r = {x: col, y: p.y0 + row * G.rowH + (G.rowH - G.th) / 2, w: Math.max(0.6, piece - (piece === left && piece > 2.5 ? 0.8 : 0)), h: G.th, p, x0: x};
        cx.fillRect(r.x, r.y, r.w, r.h);
        hits.push(r);
        left -= piece;
        f += piece;
      }
      at += len;
    }
  }
}

/* ------------------------------------------------------------------ the timeline */
const bars = $('bars'), when = $('when');
when.min = T0; when.max = T1; when.step = 864e5; when.value = T1;

function timeline() {
  const w = bars.clientWidth, h = 62, X = v => (v - T0) / (T1 - T0) * w;
  const top = Math.max(...events.map(e => Math.sqrt(e.add + e.del)));
  bars.setAttribute('viewBox', `0 0 ${w} ${h}`);
  bars.innerHTML = events.map(e => {
    const bh = 3 + (h - 6) * Math.sqrt(e.add + e.del) / top;
    return `<rect x="${(X(e.t) - 1.5).toFixed(1)}" y="${(h - bh).toFixed(1)}" width="3" height="${bh.toFixed(1)}" fill="${COLOUR[e.k]}"/>`;
  }).join('');
  const span = (T1 - T0) / YEAR, step = span > 200 ? 50 : span > 80 ? 20 : 10;
  const ys = [];
  for (let y = Math.ceil(new Date(T0).getUTCFullYear() / step) * step; Date.UTC(y, 0, 1) < T1; y += step) ys.push(y);
  $('years').innerHTML = ys.map(y => `<span style="left:${(X(Date.UTC(y, 0, 1)) / w * 100).toFixed(2)}%">${y}</span>`).join('');
}

/* ------------------------------------------------------------------ readout and story */
function readout() {
  $('date').textContent = fmt(t);
  const by = {}, live = new Set();
  for (const p of P) for (const x of p.L) if (x.b <= t && t < x.d) { by[x.k] = (by[x.k] || 0) + x.n; live.add(p); }
  const total = Object.values(by).reduce((a, b) => a + b, 0);
  $('count').textContent = total
    ? `${n0(total)} words in ${live.size} provisions: ` + ['base', 'act', 'instrument', 'unexplained'].filter(k => by[k]).map(k => `${n0(by[k])} ${SHORT[k]}`).join(', ')
    : 'None of these Acts has been passed yet';
  let cur = -1;
  events.forEach((e, i) => { if (e.t <= t) cur = i; });
  document.querySelectorAll('#story button').forEach((b, i) => b.setAttribute('aria-current', i === cur));
}

$('key').innerHTML = ['base', 'act', 'instrument', 'unexplained'].map(k => `<li><i style="background:${COLOUR[k]}"></i>${NAME[k]}</li>`).join('');
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
$('story').innerHTML = events.map((e, i) => {
  const provs = [...e.provs];
  const what = e.k === 'base' ? `${n0(e.add)} words` : `${provs.slice(0, 4).join(', ')}${provs.length > 4 ? ` and ${provs.length - 4} more` : ''}`;
  return `<li><button type="button" data-i="${i}"><time>${esc(fmt(e.t))}</time><i style="background:${COLOUR[e.k]}"></i><span>${esc(e.title)}<small>${esc(what)}</small></span></button></li>`;
}).join('');

/* ------------------------------------------------------------------ playing */
let playing = false, last = 0;
const play = $('play');
function set(v) { t = Math.min(T1, Math.max(T0, v)); when.value = t; draw(); readout(); }
function stop() { playing = false; play.textContent = '▶'; play.setAttribute('aria-label', 'Play'); }
function frame(now) {
  if (!playing) return;
  const dt = Math.min(64, now - last);
  last = now;
  // quiet decades pass quickly; years with changes in them slowly
  const near = events.some(e => Math.abs(e.t - t) < 1.2 * YEAR);
  set(t + dt / 1000 * (near ? 2.6 : 12) * YEAR);
  if (t >= T1) return stop();
  requestAnimationFrame(frame);
}
function step() {  // with reduced motion: from one change to the next, no tweening
  if (!playing) return;
  const next = events.find(e => e.t > t);
  if (!next) { set(T1); return stop(); }
  set(next.t);
  setTimeout(step, 900);
}
play.addEventListener('click', () => {
  if (playing) return stop();
  if (t >= T1) set(T0);
  playing = true;
  play.textContent = '❚❚';
  play.setAttribute('aria-label', 'Pause');
  if (calm) step(); else { last = performance.now(); requestAnimationFrame(frame); }
});
when.addEventListener('input', () => { stop(); set(+when.value); });
$('story').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  stop();
  set(events[+b.dataset.i].t);
  cv.scrollIntoView({behavior: calm ? 'auto' : 'smooth', block: 'center'});
});

/* ------------------------------------------------------------------ hover */
const tip = $('tip');
cv.addEventListener('pointermove', e => {
  const r = cv.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
  const h = hits.find(q => px >= q.x - 1 && px <= q.x + q.w + 1 && py >= q.y - 2 && py <= q.y + q.h + 2);
  if (!h) { tip.style.display = 'none'; return; }
  const x = h.x0, src = x.s && D.sources[x.s];
  const who = x.k === 'base' ? (h.p.act.base === 'enacted' ? `As passed, ${fmt(x.b)}` : `On record from ${fmt(x.b)}`) : `${src ? src.title : NAME[x.k]}, ${fmt(x.b)}`;
  const gone = x.d !== Infinity ? ` Removed ${fmt(x.d)}.` : '';
  tip.innerHTML = '';
  const b = document.createElement('b'), s = document.createElement('span'), q = document.createElement('q');
  b.textContent = `${h.p.act.title}, ${label(h.p)}${h.p.title ? ` (${h.p.title.replace(/\.$/, '')})` : ''}`;
  s.textContent = `${who}.${gone}`;
  q.textContent = x.w.length > 220 ? x.w.slice(0, 220) + '…' : x.w;
  tip.append(b, s, q);
  tip.style.display = 'block';
  tip.style.left = Math.min(innerWidth - tip.offsetWidth - 8, e.clientX + 14) + 'px';
  tip.style.top = Math.min(innerHeight - tip.offsetHeight - 8, e.clientY + 14) + 'px';
});
cv.addEventListener('pointerleave', () => { tip.style.display = 'none'; });

const ro = new ResizeObserver(() => { layout(); timeline(); draw(); });
ro.observe(cv);
layout(); timeline(); set(T1);
document.fonts?.ready.then(draw);
