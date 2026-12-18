/* Three readings of the histories (tools/analyse.py): what lasted, who holds the power, and time
   limits. Drawn as HTML rows; every value from the data is set as text, never as markup.
   Data: window.CHARTA (inlined by site/build.py) or data.json beside this file. */
const D = window.CHARTA ?? await (await fetch('data.json')).json();
const A = D.analysis;
const $ = id => document.getElementById(id);
const ms = s => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10));
const fmt = s => new Date(ms(s)).toLocaleDateString('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
const year = s => s.slice(0, 4);
const n0 = n => n.toLocaleString('en-GB');
const pct = x => `${Math.round(x * 100)}%`;
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const label = id => {
  if (!id) return '';
  const s = id.match(/^(section|article|regulation)-(\w+)$/);
  if (s) return `${{section: 's.', article: 'art.', regulation: 'reg.'}[s[1]]} ${s[2]}`;
  const a = id.match(/^schedule(?:-(\d+\w*))?(?:-part-(\w+))?(?:-(?:article|paragraph)-(\w+))?/);
  if (!a) return id;
  const kind = /-article-/.test(id) ? 'Art.' : 'para.';
  return `Sch.${a[1] ? ` ${a[1]}` : ''}${a[2] ? ` Pt. ${a[2]}` : ''}${a[3] ? ` ${kind} ${a[3]}` : ''}`;
};
const KIND = {act: 'var(--act)', instrument: 'var(--order)', base: 'var(--base)'};
/** A title with 'the' in front, unless it already has one: 'the Parliament Act 1949', 'The Transfer of Functions Order'. */
const the = t => /^the\s/i.test(t) ? t : `the ${t}`;

/* ------------------------------------------------------------------ what lasted */
{
  const L = A.lasting, root = $('lasting');
  const hra = L.acts.find(a => a.act === 'ukpga/1998/42'), gone = L.sources.filter(s => s.kept === 0);
  $('lasting-lede').textContent =
    `${L.acts.filter(a => a.words).map(a => `${a.title}: ${pct(a.kept)} of ${n0(a.words)} words${a.base === 'enacted' ? '' : ` (from ${a.base_day.slice(0, 4)})`}`).join('; ')}. ` +
    `${L.sources.length} later Acts and orders changed them. Every word written by ${gone.length} of them has since gone: ` +
    gone.map(s => the(s.title)).join(' and ') + '.';
  const rows = [
    ...L.acts.map(a => ({day: a.base_day, title: a.base === 'enacted' ? `${a.title}, as passed` : `${a.title}, as on ${fmt(a.base_day)} (no text as passed on record)`, kind: 'base', words: a.words, kept: a.kept, note: `${n0(a.words)} words; ${pct(a.kept)} still there`})),
    ...L.sources.map(s => {
      const parts = [];
      if (s.words) parts.push(`wrote ${n0(s.words)} word${s.words === 1 ? '' : 's'}; ${s.kept === 1 ? 'all still there' : s.kept === 0 ? 'none left' : `${pct(s.kept)} still there`}`);
      if (s.removed.length) parts.push(s.removed.map(r => `${pct(r.share)} removed ${fmt(r.day)} by ${the(r.by_title)}`).join('; '));
      if (s.took_out) parts.push(`took out ${n0(s.took_out)} word${s.took_out === 1 ? '' : 's'}`);
      return {day: s.first, title: s.title, kind: s.kind, words: s.words, kept: s.kept, note: parts.join('. ')};
    }),
  ].sort((a, b) => a.day.localeCompare(b.day));
  for (const r of rows) {
    const row = el('li', 'row');
    row.append(el('time', null, year(r.day)));
    const body = el('div');
    body.append(el('b', null, r.title));
    const bar = el('div', 'bar');
    if (r.words) {
      const k = el('i'); k.style.width = `${(r.kept ?? 0) * 100}%`; k.style.background = KIND[r.kind];
      bar.append(k);
    } else bar.classList.add('none');
    body.append(bar, el('small', null, r.note));
    row.append(body);
    root.append(row);
  }
}

/* ------------------------------------------------------------------ who holds the power */
{
  const O = A.offices, root = $('offices');
  const T0 = ms('1998-11-09'), T1 = ms(D.acts.reduce((m, a) => a.today > m ? a.today : m, '0'));
  const X = s => ((s ? ms(s) : T1) - T0) / (T1 - T0) * 100;
  const NAME = {'Secretary of State': 'Secretary of State', 'Lord Chancellor': 'Lord Chancellor'};
  const who = sp => !sp.exists ? null : sp.offices.length === 2 ? 'both' : sp.offices.length ? sp.offices[0] : null;
  const CLS = {both: 'both', 'Secretary of State': 'sos', 'Lord Chancellor': 'lc'};
  for (const r of O.rows) {
    const row = el('li', 'row');
    row.append(el('time', null, label(r.provision)));
    const body = el('div');
    body.append(el('b', null, r.title.replace(/\.$/, '')));
    const track = el('div', 'track');
    for (const sp of r.spans) {
      const w = who(sp);
      if (!w) continue;
      const seg = el('span', CLS[w], w === 'both' ? 'Lord Chancellor or Secretary of State' : NAME[w]);
      seg.style.left = `${X(sp.from)}%`;
      seg.style.width = `${X(sp.to) - X(sp.from)}%`;
      seg.title = `${w === 'both' ? 'Lord Chancellor or Secretary of State' : w}, ${fmt(sp.from)} to ${sp.to ? fmt(sp.to) : 'today'}`;
      track.append(seg);
    }
    body.append(track);
    row.append(body);
    root.append(row);
  }
  const axis = el('div', 'axis');
  for (const y of [2000, 2005, 2010, 2015, 2020, 2025]) { const t = el('span', null, String(y)); t.style.left = `${X(`${y}-01-01`)}%`; axis.append(t); }
  root.after(axis);
  const list = $('office-changes');
  for (const c of O.changes) {
    const li = el('li');
    // provisions that changed the same way are named together
    const ways = new Map();
    for (const q of c.provisions) {
      const gone = q.from.filter(o => !q.to.includes(o)), came = q.to.filter(o => !q.from.includes(o));
      const what = gone.length && came.length ? `${gone.join(' and ')} replaced by ${came.join(' and ')}`
        : gone.length ? `${gone.join(' and ')} taken out` : `${came.join(' and ')} put back in`;
      ways.set(what, [...(ways.get(what) || []), label(q.id)]);
    }
    li.append(el('time', null, fmt(c.day)), el('span', null,
      `${the(c.title).replace(/^the/, 'The')}: ` + [...ways].map(([what, ids]) => `${what} in ${ids.join(', ')}`).join('; ')));
    list.append(li);
  }
}

/* ------------------------------------------------------------------ time limits */
{
  const T = A.time_limits, root = $('limits');
  const T0 = ms(T.reduce((m, o) => o.from < m ? o.from : m, '9999')), T1 = ms(D.acts.reduce((m, a) => a.today > m ? a.today : m, '0'));
  const X = s => ((s ? ms(s) : T1) - T0) / (T1 - T0) * 100;
  let act = '';
  for (const o of T) {
    if (o.act_title !== act) { act = o.act_title; root.append(el('li', 'group', act)); }
    const row = el('li', 'row');
    row.append(el('time', null, label(o.provision)));
    const body = el('div');
    const head = el('b', null, o.phrase);
    const when = o.until ? `${year(o.from)} to ${year(o.until)}, removed by ${the(o.until_title)}` : `since ${year(o.from)}${o.from_title ? `, put in by ${the(o.from_title)}` : ''}`;
    body.append(head, el('small', 'when', when));
    const track = el('div', 'track thin');
    const seg = el('span', o.from_by ? (D.sources[o.from_by]?.kind ?? 'act') : 'base');
    seg.style.left = `${X(o.from)}%`;
    seg.style.width = `${Math.max(0.6, X(o.until) - X(o.from))}%`;
    track.append(seg);
    body.append(track, el('q', null, o.quote));
    row.append(body);
    root.append(row);
  }
  const axis = el('div', 'axis');
  const y0 = new Date(T0).getUTCFullYear(), step = 2026 - y0 > 200 ? 50 : 20;
  for (let y = Math.ceil(y0 / step) * step; y < 2027; y += step) { const t = el('span', null, String(y)); t.style.left = `${X(`${y}-01-01`)}%`; axis.append(t); }
  root.after(axis);
}

/* ------------------------------------------------------------------ checked against the source */
{
  const Q = A.quotes, root = $('quotes');
  const ok = Q.passages.filter(o => o.status.startsWith('in the cited provision'));
  $('quotes-lede').textContent =
    `${ok.length} of the ${Q.passages.length} inserted passages long enough to check stand, letter for letter, in the provision ` +
    `of the Act or order their annotation cites, as first enacted or made. ` +
    `${Q.too_short} shorter ones, such as "two" or "second", are counted but not checked.`;
  const by = new Map();
  for (const o of Q.passages) by.set(o.source, [...(by.get(o.source) || []), o]);
  for (const [, os] of [...by].sort((a, b) => a[1][0].day.localeCompare(b[1][0].day))) {
    const row = el('li', 'row');
    row.append(el('time', null, year(os[0].day)));
    const body = el('div');
    body.append(el('b', null, os[0].source_title));
    const into = [...new Set(os.map(o => `${o.lean.replace(/\d{4}$/, m => ' ' + m)} ${label(o.provision)}`))];
    const found = [...new Set(os.map(o => o.found_in ? label(o.found_in) : null).filter(Boolean))];
    const good = os.every(o => o.status.startsWith('in the cited provision'));
    body.append(el('small', null, `${os.length} passage${os.length === 1 ? '' : 's'} into ${into.join(', ')}: ` +
      (good ? `found in ${found.join(', ')}` : os.map(o => o.status).join('; '))));
    row.append(body);
    root.append(row);
  }
}

/* ------------------------------------------------------------------ pointing at nothing */
{
  const R = A.references, root = $('refs');
  const fails = R.flatMap(r => r.failing.map(x => ({...x, act: r.act})));
  const inter = R.reduce((n, r) => n + r.internal, 0), ext = R.reduce((n, r) => n + r.external, 0), rep = R.reduce((n, r) => n + r.repealed, 0);
  $('refs-lede').textContent =
    `In force today, these Acts make ${n0(inter)} references to their own sections and Schedules, and ${n0(ext)} to other Acts. ` +
    `${fails.length} of their own references point at something that is no longer there; they are listed below for checking, ` +
    `as some are spent provisions and a few may be read wrongly. ${rep} references name an Act that has since been repealed as a ` +
    `whole; almost all of them do so on purpose, in repealing it, saving its effects or defining law by what it was.`;
  const WHY = {'section gone': 'that section is repealed', 'subsection gone': 'that subsection is repealed',
    'no such section': 'there is no such section', 'no such subsection': 'there is no such subsection',
    'schedule gone': 'that Schedule is repealed', 'no such schedule': 'there is no such Schedule'};
  for (const x of fails) {
    const row = el('li', 'row');
    row.append(el('time', null, label(x.from)));
    const body = el('div');
    body.append(el('b', null, `${x.act}: “${x.words}”`), el('small', null, WHY[x.fails] || x.fails), el('q', null, x.quote));
    row.append(body);
    root.append(row);
  }
}
