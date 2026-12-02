/* Alfred Stieglitz Key Set — interactive edition
 * Data: window.KEYSET (data/keyset.js) and window.EXHIBITIONS (data/exhibitions.js)
 * Routes (location.hash): #home, #browse, #ks-<n>, #exhibitions, #exhibitions-<year>, #ex-<id>, #biography, #about
 */
(function () {
  // Keep scroll offsets and sticky elements clear of the sticky header, whose height varies with screen width
  (function trackHeader() {
    const hdr = document.querySelector('header.top'); if (!hdr) return;
    const root = document.documentElement;
    const set = () => {
      root.style.setProperty('--hdr', Math.round(hdr.getBoundingClientRect().height) + 'px');
      const jb = document.querySelector('.jumpbar');   // sticky letter/decade bar on People and Chronology
      root.style.setProperty('--jb', (jb ? Math.round(jb.getBoundingClientRect().height) : 0) + 'px');
    };
    set(); addEventListener('resize', set); addEventListener('hashchange', () => requestAnimationFrame(set));
    if (window.ResizeObserver) new ResizeObserver(set).observe(hdr);
    window.__setOffsets = set;
  })();
  'use strict';
  const KS = window.KEYSET, EXD = window.EXHIBITIONS;
  const ITEMS = KS.items;
  const BY = new Map(ITEMS.map(o => [o.ks, o]));
  const EXS = EXD.exhibitions;
  const EXBY = new Map(EXS.map(e => [e.id, e]));
  const ES = window.ESSAYS || [];
  const PG = window.PAGES || [];
  const PGBY = new Map(PG.map(p => [p.id, p]));
  const PEOPLE = window.PEOPLE || {};
  const AUTH_PAGE = PG.find(p => p.id === 'authors');
  const AUTHORS = AUTH_PAGE ? AUTH_PAGE.blocks.filter(b => b.t === 'h2').map(b => ({ name: b.author, id: b.id })) : [];
  const authorLinks = str => { let h = esc(str || ''); for (const a of AUTHORS) h = h.replace(new RegExp(a.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'g'), `<a href="#page-authors--${a.id}">${esc(a.name)}</a>`); return h; };
  const ESBY = new Map(ES.map(e => [e.id, e]));
  const app = document.getElementById('app');
  const qInput = document.getElementById('q');

  const IIIF = (id, s) => `https://api.nga.gov/iiif/${id}/full/!${s},${s}/0/default.jpg`;
  const IIIF_SQ = (id, s) => IIIF(id, s * 2); // cropped to a square with CSS object-fit
  const NGA_URL = acc => `https://nga.gov/accession/${encodeURIComponent(acc)}`;
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const strip = s => String(s ?? '').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>');
  /* Every section except the photograph browser is a static page (built by tools/prerender.py).
     staticPath() maps an old in-app route (#essay-…, #ks-…) to its page; realLinks() rewrites links to point there. */
  const PRERENDER = !!window.__PRERENDER;
  function staticPath(r) {
    let m;
    if ((m = r.match(/^ks-(\d+)$/))) return `photographs/${m[1]}/`;
    if (r === 'essays') return 'essays/';
    if ((m = r.match(/^essay-(.+?)(?:--(.+))?$/))) return `essays/${m[1]}/` + (m[2] ? '#' + m[2] : '');
    if ((m = r.match(/^page-(.+?)(?:--(.+))?$/))) return `pages/${m[1]}/` + (m[2] ? '#' + m[2] : '');
    if ((m = r.match(/^exhibitions(?:-(\d{4}))?$/))) return 'exhibitions/' + (m[1] ? '#y-' + m[1] : '');
    if ((m = r.match(/^ex-(.+)$/))) return `exhibitions/${m[1]}/`;
    if (r === 'biography' || r === 'about') return r + '/';
    return null;
  }
  const FILTER_PARAMS = [['group', 'subject'], ['medium', 'medium'], ['q', 'q'], ['person', 'person'], ['exfilter', 'exhibition'], ['sort', 'sort']];
  // base: path from the page being written back to the site root ('' for index.html); self: that page's own path
  function realLinks(root, base = '', self = null) {
    const relative = u => u && !/^(#|\/|[a-z][a-z0-9+.-]*:)/i.test(u);
    root.querySelectorAll('a[href]').forEach(a => {
      const h = a.getAttribute('href');
      if (a.dataset.jump) { a.setAttribute('href', '#' + a.dataset.jump); return; }
      if (a.dataset.essayq != null) { a.setAttribute('href', `${base}index.html?essayq=${encodeURIComponent(a.dataset.essayq)}`); return; }
      const f = FILTER_PARAMS.find(([k]) => a.dataset[k] != null);
      if (f) { a.setAttribute('href', `${base}index.html?${f[1]}=${encodeURIComponent(a.dataset[f[0]])}#browse`); return; }
      if (h.startsWith('#')) {
        const p = staticPath(decodeURIComponent(h.slice(1)));
        if (p) {
          let [path, anchor] = p.split('#');
          if (!anchor && a.dataset.para != null) anchor = 'p-' + a.dataset.para;   // a search hit: open at its paragraph
          a.setAttribute('href', self !== null && path === self && anchor ? '#' + anchor : base + path + (anchor ? '#' + anchor : ''));
        }
        else if (base && (h === '#home' || h === '#browse')) a.setAttribute('href', base + 'index.html' + (h === '#browse' ? '#browse' : ''));
        return;
      }
      if (base && relative(h)) a.setAttribute('href', base + h);
    });
    if (base) {
      root.querySelectorAll('img[src]').forEach(i => { const u = i.getAttribute('src'); if (relative(u)) i.setAttribute('src', base + u); });
      root.querySelectorAll('form[action]').forEach(f => { const u = f.getAttribute('action'); if (relative(u)) f.setAttribute('action', base + u); });
    }
  }
  window.__realLinks = realLinks;
  // Screen readers hear result counts through a live region outside the re-rendered content (WCAG 4.1.3)
  let announced = '';
  const announce = msg => {
    const el = document.getElementById('status'); if (!el || PRERENDER || msg === announced) return;
    announced = msg; el.textContent = ''; setTimeout(() => { el.textContent = msg; }, 50);
  };
  const norm = s => strip(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’‘`]/g, "'").replace(/[–—]/g, '-').toLowerCase();
  const fmt = n => n.toLocaleString('en-US');

  /* ---------- derived data ---------- */
  const GROUPS = ['Animals', 'Architecture', 'Clouds', 'Europe', "Georgia O'Keeffe", 'Lake George', 'Landscape', 'New York City', 'Portraits', 'Transportation', 'Trees', 'Weather'];
  const MEDIA = ['Gelatin silver print', 'Platinum print', 'Palladium print', 'Photogravure', 'Carbon print', 'Autochrome', 'Other'];
  for (const o of ITEMS) { o._ex = [...new Set((o.lex || []).filter(Boolean))]; o._pp = []; }
  for (const [name, list] of Object.entries(PEOPLE)) for (const k of list) { const o = BY.get(k); if (o) o._pp.push(name); }
  const PEOPLE_NAMES = Object.keys(PEOPLE).sort((a, b) => a.localeCompare(b));
  const personLabel = n => { const [last, first] = n.split(/,\s*/); return first ? `${first} ${last}` : n; };
  const HAS = [
    ['rem', 'Remarks', o => o.rem || o.note],
    ['rel', 'Related Key Set photographs', o => o.rel.length],
    ['neg', 'Same-negative prints', o => o.rel.some(r => /same negative/i.test(r[1]))],
    ['le', 'Lifetime exhibitions', o => o.le],
    ['lp', 'Lifetime publications', o => o.lp],
    ['sc', 'Stieglitz collections', o => o.sc],
    ['oc', 'Other collections', o => o.oc],
    ['exh', 'Exhibition history', o => o.exh],
    ['ins', 'Inscriptions', o => o.ins]
  ];
  const YEARS = ITEMS.map(o => o.y); const YMIN = Math.min(...YEARS), YMAX = Math.max(...YEARS);
  const exTitle = e => e.title || strip(e.index_title);
  const exLabel = e => `${e.year}, ${e.place}`;

  for (const o of ITEMS) {
    const parts = [o.ks, 'key set ' + o.ks, o.t, o.d, o.m, o.acc, o.est, o.cr, o.mk.map(m => m.join(' ')).join(' '), o.dim.join(' '),
      (o.rem || []).join(' '), (o.note || []).join(' '), (o.ins || []).join(' '), (o.prov || []).join(' '), (o.exh || []).join(' '),
      ...['sc', 'oc', 'le', 'lp'].map(k => o[k] ? o[k][1].join(' ') : ''), o.bib.map(b => b.join(' ')).join(' '), o.g.join(' '),
      o._ex.map(id => { const e = EXBY.get(id); return e ? exTitle(e) + ' ' + e.place : ''; }).join(' '), o._pp.map(personLabel).join(' ')];
    o._s = norm(parts.join(' \u0001 '));
    o._t = norm(o.t);
  }
  for (const e of EXS) {
    e._s = norm([e.year, e.place, e.index_title, e.title, e.venue, e.organizer, e.dates_text, (e.notes || []).join(' '),
      e.works.map(w => w[2]).join(' '), e.reviews.join(' ')].join(' '));
  }

  const PARAS = [];
  for (const e of ES) e.blocks.forEach((b, i) => { if (b.t === 'p' || b.t === 'quote') PARAS.push({ e, i, h: b.h, n: norm(b.h), href: '#essay-' + e.id, label: 'The Key Set: ' + e.short }); });
  for (const pg of PG) pg.blocks.forEach((b, i) => { if (b.t === 'p' || b.t === 'quote' || b.t === 'person') PARAS.push({ e: pg, i, h: b.h, n: norm(b.h), href: '#page-' + pg.id, label: pg.short }); });
  const essayHits = q => { const T = norm(q).split(/\s+/).filter(Boolean); return T.length ? PARAS.filter(p => T.every(t => p.n.includes(t))) : []; };

  /* ---------- state ---------- */
  const S = { q: '', g: new Set(), m: new Set(), h: new Set(), ex: '', person: '', y0: YMIN, y1: YMAX, sort: 'ks', view: 'grid', shown: 96, scroll: 0 };
  const X = { q: '', kind: 'all' };
  try {
    const saved = JSON.parse(sessionStorage.getItem('ks-state2') || 'null');
    if (saved) Object.assign(S, saved, { g: new Set(saved.g), m: new Set(saved.m), h: new Set(saved.h) });
  } catch (e) { /* storage unavailable */ }
  const save = () => { try { sessionStorage.setItem('ks-state2', JSON.stringify({ ...S, g: [...S.g], m: [...S.m], h: [...S.h] })); } catch (e) { } };
  // Links from the static photograph pages (and shared links) can set a search or filter in the address:
  // index.html?q=…, ?subject=…, ?medium=…, ?person=…, ?exhibition=…  → open the filtered photograph list
  (function fromQuery() {
    const p = new URLSearchParams(location.search); if (![...p.keys()].length) return;
    if (p.get('essayq')) { window.__essayq = p.get('essayq'); history.replaceState(null, '', location.pathname + '#essays'); return; }
    const g = p.get('subject'), m = p.get('medium'), who = p.get('person'), ex = p.get('exhibition'), q = p.get('q'), sort = p.get('sort');
    if (q === null && !g && !m && !who && !ex && !sort) return;
    Object.assign(S, { q: q || '', g: new Set(), m: new Set(), h: new Set(), ex: '', person: '', y0: YMIN, y1: YMAX, shown: 96, scroll: 0 });
    if (g) S.g.add(g); if (m) S.m.add(m); if (who && PEOPLE[who]) S.person = who; if (ex && EXBY.has(ex)) S.ex = ex; if (sort) S.sort = sort;
    save();
    history.replaceState(null, '', location.pathname + '#browse');
  })();
  qInput.value = S.q;

  const terms = () => norm(S.q).split(/\s+/).filter(Boolean);
  const reEsc = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function hl(html, T = terms()) {
    T = T.filter(t => t.length > 1); if (!T.length) return html;
    const re = new RegExp('(' + T.map(reEsc).join('|') + ')', 'gi');
    return html.split(/(<[^>]+>)/).map(p => p.startsWith('<') ? p : p.replace(re, '<mark>$1</mark>')).join('');
  }

  /* ---------- browse ---------- */
  function matches(o, skip) {
    const T = terms();
    if (T.length && !T.every(t => o._s.includes(t))) return false;
    if (skip !== 'g' && S.g.size && !o.g.some(g => S.g.has(g))) return false;
    if (skip !== 'm' && S.m.size && !S.m.has(o.mc)) return false;
    if (skip !== 'y' && (o.y < S.y0 || o.y > S.y1)) return false;
    if (skip !== 'x' && S.ex && !o._ex.includes(S.ex)) return false;
    if (skip !== 'p' && S.person && !o._pp.includes(S.person)) return false;
    if (skip !== 'h') for (const k of S.h) { if (!HAS.find(h => h[0] === k)[2](o)) return false; }
    return true;
  }
  function results() {
    const T = terms();
    const r = ITEMS.filter(o => matches(o));
    const cmp = {
      ks: (a, b) => a.ks - b.ks,
      date: (a, b) => a.y - b.y || a.ks - b.ks,
      dated: (a, b) => b.y - a.y || a.ks - b.ks,
      title: (a, b) => a._t.localeCompare(b._t) || a.ks - b.ks,
      exh: (a, b) => b._ex.length - a._ex.length || a.ks - b.ks,
      rel: (a, b) => (T.filter(t => b._t.includes(t)).length - T.filter(t => a._t.includes(t)).length) || a.ks - b.ks
    }[S.sort === 'rel' && !T.length ? 'ks' : S.sort];
    return r.sort(cmp);
  }
  let CURRENT = results();

  function snippet(o) {
    const T = terms(); if (!T.length || T.every(t => o._t.includes(t))) return '';
    const fields = [...(o.rem || []), ...(o.note || []), ...(o.ins || []), ...(o.exh || []), ...['sc', 'oc', 'le', 'lp'].flatMap(k => o[k] ? o[k][1] : []), ...(o.prov || []), ...o.bib.map(b => b[1])].map(strip);
    for (const f of fields) {
      const i = norm(f).indexOf(T[0]);
      if (i >= 0) { const a = Math.max(0, i - 70), b = Math.min(f.length, i + 110); return (a ? '…' : '') + hl(esc(f.slice(a, b))) + (b < f.length ? '…' : ''); }
    }
    return '';
  }
  function facetCounts(key, values, fn) {
    const c = Object.fromEntries(values.map(v => [v, 0]));
    for (const o of ITEMS) if (matches(o, key)) for (const v of fn(o)) if (v in c) c[v]++;
    return c;
  }
  const EX_WITH_KS = EXS.filter(e => e.ks.length);
  function filtersHTML() {
    const gc = facetCounts('g', GROUPS, o => o.g), mc = facetCounts('m', MEDIA, o => [o.mc]);
    const base = ITEMS.filter(o => matches(o, 'h')); const hc = {};
    for (const [k, , f] of HAS) hc[k] = base.filter(o => [...S.h].every(x => HAS.find(h => h[0] === x)[2](o)) && f(o)).length;
    const yc = {}; for (const o of ITEMS) if (matches(o, 'y')) yc[o.y] = (yc[o.y] || 0) + 1;
    const ymax = Math.max(1, ...Object.values(yc));
    const xc = {}; for (const o of ITEMS) if (matches(o, 'x')) for (const id of o._ex) xc[id] = (xc[id] || 0) + 1;
    const opt = (name, v, n, on) => `<label class="opt${n ? '' : ' zero'}"><input type="checkbox" data-f="${name}" value="${esc(v)}"${on ? ' checked' : ''}><span>${esc(v)}</span><span class="n">${n}</span></label>`;
    let hist = ''; for (let y = YMIN; y <= YMAX; y++) hist += `<div data-y="${y}" class="${y >= S.y0 && y <= S.y1 ? 'in' : ''}" style="height:${Math.max(2, (yc[y] || 0) / ymax * 100)}%" title="${y}: ${yc[y] || 0}"></div>`;
    const yrs = Array.from({ length: YMAX - YMIN + 1 }, (_, i) => YMIN + i);
    const ysel = (id, val) => `<select data-yr="${id}" aria-label="${id === 'y0' ? 'From year' : 'To year'}">${yrs.map(y => `<option${y === val ? ' selected' : ''}>${y}</option>`).join('')}</select>`;
    const exsel = `<select data-exsel aria-label="Lifetime exhibition"><option value="">Any exhibition</option>${EX_WITH_KS.map(e => `<option value="${esc(e.id)}"${S.ex === e.id ? ' selected' : ''}>${esc(exLabel(e))} — ${esc(exTitle(e)).slice(0, 60)} (${xc[e.id] || 0})</option>`).join('')}</select>`;
    return `
    <div class="fgroup"><h3>Subject</h3>${GROUPS.map(g => opt('g', g, gc[g], S.g.has(g))).join('')}</div>
    <div class="fgroup"><h3>Date made</h3><div class="hist" aria-hidden="true">${hist}</div><div class="yr">${ysel('y0', S.y0)}<span>to</span>${ysel('y1', S.y1)}</div></div>
    <div class="fgroup"><h3>Medium</h3>${MEDIA.map(m => opt('m', m, mc[m], S.m.has(m))).join('')}</div>
    <div class="fgroup"><h3>Person pictured</h3>${(() => { const pc = {}; for (const o of ITEMS) if (matches(o, 'p')) for (const n of o._pp) pc[n] = (pc[n] || 0) + 1;
      return `<select data-personsel aria-label="Person pictured"><option value="">Anyone</option>${PEOPLE_NAMES.map(n => `<option value="${esc(n)}"${S.person === n ? ' selected' : ''}>${esc(n)} (${pc[n] || 0})</option>`).join('')}</select>`; })()}
      <p class="note" style="margin:6px 0 0"><a href="#page-people">About these people →</a></p></div>
    <div class="fgroup"><h3>Shown in a lifetime exhibition</h3>${exsel}</div>
    <div class="fgroup"><h3>Entry includes</h3>${HAS.map(([k, l]) => `<label class="opt${hc[k] ? '' : ' zero'}"><input type="checkbox" data-f="h" value="${k}"${S.h.has(k) ? ' checked' : ''}><span>${esc(l)}</span><span class="n">${hc[k]}</span></label>`).join('')}</div>`;
  }
  function chipsHTML() {
    const c = [];
    if (S.q.trim()) c.push(`<button class="chip" data-x="q"><b>Search</b> ${esc(S.q)} ×</button>`);
    for (const g of S.g) c.push(`<button class="chip" data-x="g" data-v="${esc(g)}">${esc(g)} ×</button>`);
    for (const m of S.m) c.push(`<button class="chip" data-x="m" data-v="${esc(m)}">${esc(m)} ×</button>`);
    if (S.y0 !== YMIN || S.y1 !== YMAX) c.push(`<button class="chip" data-x="y">${S.y0 === S.y1 ? S.y0 : S.y0 + '–' + S.y1} ×</button>`);
    if (S.person) c.push(`<button class="chip" data-x="person"><b>Pictured</b> ${esc(personLabel(S.person))} ×</button>`);
    if (S.ex && EXBY.get(S.ex)) c.push(`<button class="chip" data-x="ex"><b>Exhibited</b> ${esc(exLabel(EXBY.get(S.ex)))} ×</button>`);
    for (const h of S.h) c.push(`<button class="chip" data-x="h" data-v="${h}"><b>Has</b> ${esc(HAS.find(x => x[0] === h)[1])} ×</button>`);
    if (c.length > 1) c.push(`<button class="chip clear" data-x="all">Clear all</button>`);
    return c.length ? `<div class="chips">${c.join('')}</div>` : '';
  }
  function cardHTML(o, size) {
    return `<a class="card" href="#ks-${o.ks}"><div class="thumb"><img loading="lazy" src="${IIIF(o.img, size || 400)}" alt="${esc(o.alt || o.t)}"></div>
      <div class="meta"><div class="k">Key Set ${o.ks}</div><div class="t">${hl(esc(o.t))}</div><div class="k">${esc(o.d)}</div></div></a>`;
  }
  function rowHTML(o) {
    const sn = snippet(o);
    return `<a class="row" href="#ks-${o.ks}"><div class="thumb"><img loading="lazy" src="${IIIF(o.img, 200)}" alt="${esc(o.alt || o.t)}"></div>
      <div><div class="t">${hl(esc(o.t))}</div><div class="sub">Key Set ${o.ks} · ${esc(o.d)} · ${esc(o.m)} · ${esc(o.acc)}${o._ex.length ? ` · ${o._ex.length} lifetime exhibition${o._ex.length > 1 ? 's' : ''}` : ''}</div>${sn ? `<div class="snip">${sn}</div>` : ''}</div></a>`;
  }
  function renderResults() {
    const box = document.getElementById('results'); if (!box) return;
    box.className = S.view === 'grid' ? 'grid' : 'list';
    box.innerHTML = CURRENT.slice(0, S.shown).map(o => S.view === 'grid' ? cardHTML(o) : rowHTML(o)).join('');
    document.getElementById('empty').hidden = !!CURRENT.length;
    const more = document.getElementById('more');
    const left = Math.max(0, CURRENT.length - S.shown);
    more.hidden = left === 0;
    more.textContent = `Show more (${fmt(left)} remaining)`;
  }
  function renderBrowse(keepScroll) {
    CURRENT = results();
    const f = filtersHTML();
    const sorts = [['ks', 'Key Set number'], ['date', 'Date, oldest first'], ['dated', 'Date, newest first'], ['title', 'Title A–Z'], ['exh', 'Most exhibited'], ['rel', 'Best title match']];
    app.innerHTML = `<div class="browse">
      <aside class="filters" aria-label="Filters">${f}</aside>
      <section>
        <details class="mobilefilters"><summary>Filters</summary>${f}</details>
        <div class="rhead"><h1 class="count">${fmt(CURRENT.length)} <span>of ${fmt(ITEMS.length)} photographs</span></h1>
          <div class="tools"><label class="sr" for="sort">Sort</label><select id="sort">${sorts.map(([v, l]) => `<option value="${v}"${S.sort === v ? ' selected' : ''}>${l}</option>`).join('')}</select>
          <div class="seg" role="group" aria-label="View"><button data-view="grid" class="${S.view === 'grid' ? 'on' : ''}" aria-pressed="${S.view === 'grid'}">Grid</button><button data-view="list" class="${S.view === 'list' ? 'on' : ''}" aria-pressed="${S.view === 'list'}">List</button></div></div></div>
        ${chipsHTML()}
        ${(() => { const n = S.q.trim() ? essayHits(S.q).length : 0; return n ? `<div class="alsoin">Also in the essays and texts: <a href="#essays" data-essayq="${esc(S.q)}">${n} passage${n > 1 ? 's' : ''} mention “${esc(S.q)}” →</a></div>` : ''; })()}
        <div id="results"></div>
        <div class="empty" id="empty" hidden>No photographs match. Try fewer words or remove a filter.</div>
        <button class="btn more" id="more" hidden></button>
      </section></div>`;
    renderResults();
    announce(`${fmt(CURRENT.length)} photograph${CURRENT.length === 1 ? '' : 's'}`);
    document.title = 'Photographs · Alfred Stieglitz Key Set';
    if (keepScroll) requestAnimationFrame(() => window.scrollTo(0, S.scroll));
    save();
  }
  function update() { S.shown = 96; S.scroll = 0; save(); if (route.current === 'browse') { renderBrowse(); window.scrollTo(0, 0); } else location.hash = 'browse'; }
  function resetFilters() { S.q = ''; qInput.value = ''; S.g.clear(); S.m.clear(); S.h.clear(); S.ex = ''; S.person = ''; S.y0 = YMIN; S.y1 = YMAX; }

  /* ---------- object page ---------- */
  function linkKS(html) {
    return html.replace(/(Key Set (?:numbers?|nos?\.)\s+)((?:\d{1,4}(?:\s*[–-]\s*\d{1,4})?(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or)\s+)?)+)/g,
      (all, lead, nums) => lead + nums.replace(/\d{1,4}/g, n => BY.has(+n) ? `<a href="#ks-${+n}">${n}</a>` : n));
  }
  const P = arr => arr.map(p => `<p>${linkKS(p)}</p>`).join('');
  function listSec(id, title, v, links) {
    if (!v) return '';
    return `<section class="sec${links ? ' lex' : ''}" id="s-${id}"><h2>${title}</h2>${v[0] ? `<p class="intro">${v[0]}</p>` : ''}<ul>${v[1].map((i, n) => {
      const exid = links && links[n];
      return `<li>${exid && EXBY.get(exid) ? `<a href="#ex-${esc(exid)}">${linkKS(i)}</a>` : linkKS(i)}</li>`;
    }).join('')}</ul></section>`;
  }
  function renderObject(ks) {
    const o = BY.get(ks);
    if (!o) { app.innerHTML = `<div class="empty">There is no Key Set number ${esc(ks)}. <a href="#browse">Browse all photographs</a></div>`; return; }
    let list = CURRENT, i = list.indexOf(o), ctx = 'results';
    if (i < 0) { list = ITEMS; i = list.indexOf(o); ctx = 'all'; }
    const prev = list[i - 1], next = list[i + 1];
    const filtered = list.length !== ITEMS.length || S.q.trim();
    const facts = [
      ['Medium', esc(o.m)],
      ...o.dim.map(d => { const k = d.indexOf(':'); return [esc(d.slice(0, k).replace(/^./, c => c.toUpperCase())), esc(d.slice(k + 1).trim())]; }),
      ['Credit', esc(o.cr)], ['Accession', esc(o.acc)],
      o.est ? ['Stieglitz Estate no.', esc(o.est)] : null,
      ['Key Set no.', o.ks],
      o._pp.length ? ['People pictured', o._pp.map(n => `<a href="#browse" data-person="${esc(n)}">${esc(personLabel(n))}</a>`).join(', ')] : null,
      o._ex.length ? ['Lifetime exhibitions', `<a href="#ks-${o.ks}" data-jump="s-le">${o._ex.length}</a>`] : null
    ].filter(Boolean);
    const rel = o.rel.length ? `<section class="sec" id="s-rel"><h2>Related Key Set photographs</h2><div class="rel">${o.rel.map(([k, note]) => { const r = BY.get(k); return r ? `<div>${cardHTML(r, 300)}${note ? `<div class="note">${esc(note)}</div>` : ''}</div>` : ''; }).join('')}</div></section>` : '';
    const secs = [
      ['rel', 'Related', rel],
      ['rem', 'Remarks', o.rem ? `<section class="sec" id="s-rem"><h2>Remarks</h2>${P(o.rem)}</section>` : ''],
      ['note', 'Note', o.note ? `<section class="sec" id="s-note"><h2>Note</h2>${P(o.note)}</section>` : ''],
      ['sc', 'Stieglitz collections', listSec('sc', 'Stieglitz collections', o.sc)],
      ['oc', 'Other collections', listSec('oc', 'Other collections', o.oc)],
      ['le', 'Lifetime exhibitions', listSec('le', 'Lifetime exhibitions', o.le, o.lex)],
      ['lp', 'Lifetime publications', listSec('lp', 'Lifetime publications', o.lp)],
      ['ins', 'Inscription', o.ins ? `<section class="sec" id="s-ins"><h2>Inscription</h2>${P(o.ins)}</section>` : ''],
      ['prov', 'Provenance', o.prov ? `<section class="sec" id="s-prov"><h2>Provenance</h2>${P(o.prov)}</section>` : ''],
      ['exh', 'Exhibition history', o.exh ? `<section class="sec" id="s-exh"><h2>Exhibition history</h2>${P(o.exh)}</section>` : ''],
      ['bib', 'Bibliography', o.bib.length ? `<section class="sec" id="s-bib"><h2>Bibliography</h2><div class="bib">${o.bib.map(([y, t]) => `<div>${esc(y)}</div><div>${t}</div>`).join('')}</div></section>` : '']
    ].filter(s => s[2]);
    app.innerHTML = `
    <div class="onav">
      <a class="btn" href="#browse">← ${filtered && ctx === 'results' ? 'Back to results' : 'All photographs'}</a>
      <span class="pos">${ctx === 'results' && filtered ? `${i + 1} of ${fmt(list.length)} results` : `Key Set ${o.ks} of ${fmt(ITEMS.length)}`}</span>
      <span class="pn">${prev ? `<a class="btn" id="prev" href="#ks-${prev.ks}" title="Previous (←)">‹ ${prev.ks}</a>` : ''}${next ? `<a class="btn" id="next" href="#ks-${next.ks}" title="Next (→)">${next.ks} ›</a>` : ''}</span>
    </div>
    <article class="obj">
      <figure class="plate"><img src="${IIIF(o.img, 1200)}" srcset="${IIIF(o.img, 800)} 800w, ${IIIF(o.img, 1200)} 1200w, ${IIIF(o.img, 1800)} 1800w" sizes="(max-width:900px) 92vw, 55vw" alt="${esc(o.alt || o.t)}" data-zoom="${o.ks}" id="mainimg"></figure>
      <div class="tomb">
        <div class="mk">${o.mk.map(([n, nat]) => `${esc(n)}${nat ? `<span>${esc(nat)}</span>` : ''}`).join('<br>')}</div>
        <h1>${esc(o.t)}</h1>
        <div class="date">${esc(o.d)}</div>
        <dl class="facts">${facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>
        <a class="ext" href="${NGA_URL(o.acc)}" target="_blank" rel="noopener">View ${esc(o.acc)} on nga.gov ↗</a>
        <p class="interactive"><a href="photographs/${o.ks}/">Permanent page for this photograph</a></p>
        <div class="tags">${o.g.map(g => `<button class="chip" data-group="${esc(g)}">${esc(g)}</button>`).join('')}</div>
        ${secs.length > 2 ? `<nav class="jump" aria-label="Sections">${secs.map(([id, l]) => `<a href="#ks-${o.ks}" data-jump="s-${id}">${l}</a>`).join('')}</nav>` : ''}
        ${secs.map(s => s[2]).join('')}
      </div>
    </article>`;
    if (terms().length) highlightIn(app.querySelector('.tomb'));
    document.title = `${o.t} (Key Set ${o.ks}) · Alfred Stieglitz Key Set`;
  }
  function highlightIn(root) {
    const T = terms().filter(t => t.length > 1); if (!T.length || !root) return;
    const re = new RegExp('(' + T.map(reEsc).join('|') + ')', 'gi');
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const nodes = [];
    while (w.nextNode()) { re.lastIndex = 0; if (re.test(w.currentNode.nodeValue)) nodes.push(w.currentNode); }
    for (const n of nodes) { const s = document.createElement('span'); s.innerHTML = esc(n.nodeValue).replace(re, '<mark>$1</mark>'); n.replaceWith(s); }
  }
  function openLightbox(o) {
    const d = document.createElement('div'); d.className = 'lb'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', o.t);
    d.innerHTML = `<img src="${IIIF(o.img, 2400)}" alt="${esc(o.alt || o.t)}"><button type="button">Close (Esc)</button>`;
    d.addEventListener('click', closeLightbox); document.body.appendChild(d); d.querySelector('button').focus();
  }
  function closeLightbox() { document.querySelector('.lb')?.remove(); document.getElementById('mainimg')?.focus(); }

  /* ---------- exhibitions ---------- */
  const EX_KINDS = [['all', 'All'], ['checklist', 'With a checklist'], ['keyset', 'With Key Set prints'], ['install', 'With installation photographs']];
  function exMatches(e) {
    const T = norm(X.q).split(/\s+/).filter(Boolean);
    if (T.length && !T.every(t => e._s.includes(t))) return false;
    if (X.kind === 'checklist' && !e.has_checklist) return false;
    if (X.kind === 'keyset' && !e.ks.length) return false;
    if (X.kind === 'install' && e.installation_photographs === 'none') return false;
    return true;
  }
  function renderExhibitions(scrollYear) {
    const list = EXS.filter(exMatches);
    const byDecade = new Map();
    for (const e of list) {
      const d = Math.floor(e.year / 10) * 10 + 's';
      if (!byDecade.has(d)) byDecade.set(d, new Map());
      const ym = byDecade.get(d); if (!ym.has(e.year)) ym.set(e.year, []); ym.get(e.year).push(e);
    }
    const T = norm(X.q).split(/\s+/).filter(Boolean);
    app.innerHTML = `
    <div class="exlist">
      <h1 class="count" style="font-size:28px;margin:4px 0 6px">Alfred Stieglitz Lifetime Exhibitions</h1>
      <p class="note" style="font-size:15px;margin:0 0 14px"> ${authorLinks(EXD.collection.compiler)} · ${fmt(EXS.length)} exhibitions, ${EXS[0].year}–${EXS[EXS.length - 1].year} · <a href="#about">About this history</a></p>
      <div class="rhead">
        <label class="search" style="flex:0 1 420px"><span class="sr">Search exhibitions</span><input id="xq" type="search" placeholder="${PRERENDER ? 'Search exhibitions, cities, venues, dates…' : 'Search exhibitions, venues, works, reviews…'}" value="${esc(X.q)}"></label>
        <div class="seg" role="group" aria-label="Show">${EX_KINDS.map(([k, l]) => `<button data-kind="${k}" class="${X.kind === k ? 'on' : ''}" aria-pressed="${X.kind === k}">${l}</button>`).join('')}</div>
        <span class="count"><span>${fmt(list.length)} shown</span></span>
      </div>
      ${list.length ? '' : '<div class="empty">No exhibitions match.</div>'}
      ${[...byDecade].map(([d, ym]) => `<h2 class="decade">${d}</h2>${[...ym].map(([y, es]) => `
        <div class="exyear" id="y-${y}"><b>${y}</b><div>${es.map(e => `
          <div class="exrow" data-k="${[e.has_checklist ? 'checklist' : '', e.ks.length ? 'keyset' : '', e.installation_photographs !== 'none' ? 'install' : ''].join(' ').trim()}"><div><div class="place">${esc(e.place)}${e.venue ? ' · ' + esc(e.venue) : ''}</div>
            <a class="ttl" href="#ex-${esc(e.id)}">${hl(esc(exTitle(e)), T)}</a>
            ${e.ks.length ? `<div class="minis">${e.ks.slice(0, 6).map(k => BY.get(k)).filter(Boolean).map(o => `<img loading="lazy" src="${IIIF_SQ(o.img, 72)}" alt="">`).join('')}</div>` : ''}</div>
            <div class="meta">${esc(e.dates_text || '')}<br>${e.works.length ? fmt(e.works.length) + ' works listed' : 'No checklist'}${e.ks.length ? ' · ' + e.ks.length + ' Key Set' : ''}${e.installation_photographs !== 'none' ? ' · †' : ''}</div></div>`).join('')}</div></div>`).join('')}`).join('')}
    </div>`;
    const xq = document.getElementById('xq');
    let t; xq.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { X.q = xq.value; const pos = xq.selectionStart; renderExhibitions(); const n = document.getElementById('xq'); n.focus(); n.setSelectionRange(pos, pos); }, 200); });
    if (X.q || X.kind !== 'all') announce(`${fmt(list.length)} exhibition${list.length === 1 ? '' : 's'} shown`);
    document.title = 'Lifetime exhibitions · Alfred Stieglitz Key Set';
    if (scrollYear) { const el = document.getElementById('y-' + scrollYear) || [...document.querySelectorAll('.exyear')].find(x => +x.id.slice(2) >= scrollYear); if (el) el.scrollIntoView(); }
  }
  function renderExhibition(id) {
    const e = EXBY.get(id);
    if (!e) { app.innerHTML = `<div class="empty">Exhibition not found. <a href="#exhibitions">All exhibitions</a></div>`; return; }
    const i = EXS.indexOf(e), prev = EXS[i - 1], next = EXS[i + 1];
    const facts = [['Venue', e.venue], ['City', e.place], ['Organizer', e.organizer], ['Dates', e.dates_text ? `${e.dates_text}${/\d{4}/.test(e.dates_text) ? '' : ', ' + e.year}` : String(e.year)]].filter(f => f[1]);
    let works = '';
    if (e.works.length) {
      let sec = null, out = '';
      for (const [no, section, raw, ks] of e.works) {
        if (section !== sec) { if (out) out += '</ul>'; out += `${section ? `<h3>${esc(section)}</h3>` : ''}<ul class="works">`; sec = section; }
        else if (!out) out += '<ul class="works">';
        const text = no ? raw.replace(new RegExp('^\\s*' + reEsc(no).replace(/–|-/g, '[–-]') + '\\s*'), '') : raw;
        out += `<li><span class="no">${esc(no || '')}</span><span>${text}</span><span class="kslinks">${ks.map(k => BY.get(k)).filter(Boolean).map(o => `<a href="#ks-${o.ks}" title="Key Set ${o.ks}: ${esc(o.t)}"><img loading="lazy" src="${IIIF_SQ(o.img, 88)}" alt="Key Set ${o.ks}"></a>`).join('')}</span></li>`;
      }
      works = `<section class="sec" id="s-works"><h2>Works exhibited</h2>${out}</ul>${e.symbol_notes.filter(s => s.position_after === 'Works Exhibited').map(s => `<p class="symnote"><sup>${s.symbol}</sup> ${s.text_html}</p>`).join('')}</section>`;
    }
    const otherSym = e.symbol_notes.filter(s => s.position_after !== 'Works Exhibited');
    const ksPhotos = e.ks.map(k => BY.get(k)).filter(Boolean);
    app.innerHTML = `
    <div class="onav">
      <a class="btn" href="#exhibitions-${e.year}">← All exhibitions</a>
      <span class="pos">${i + 1} of ${EXS.length}</span>
      <span class="pn">${prev ? `<a class="btn" id="prev" href="#ex-${esc(prev.id)}" title="${esc(exLabel(prev))}">‹ ${esc(exLabel(prev))}</a>` : ''}${next ? `<a class="btn" id="next" href="#ex-${esc(next.id)}" title="${esc(exLabel(next))}">${esc(exLabel(next))} ›</a>` : ''}</span>
    </div>
    <article class="exh">
      <div class="note" style="font-size:14px">Alfred Stieglitz Lifetime Exhibition · ${esc(exLabel(e))}${e.disambiguation ? ' (' + esc(e.disambiguation) + ')' : ''}</div>
      <h1>${esc(exTitle(e))}</h1>
      ${e.title_supplement ? `<p class="desc">[${esc(e.title_supplement)}]</p>` : ''}
      <dl class="facts">${facts.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
      <div class="tags" style="gap:14px">
        <a class="ext" href="${esc(e.url)}" target="_blank" rel="noopener">View on nga.gov ↗</a>
        ${e.archived_url ? `<a class="ext" href="${esc(e.archived_url)}" target="_blank" rel="noopener">Archived 2024 version ↗</a>` : ''}
      </div>
      ${e.notes.length ? `<section class="sec"><h2>Notes</h2>${e.notes.map(n => `<p>${n}</p>`).join('')}</section>` : ''}
      ${works}
      ${ksPhotos.length ? `<section class="sec" id="s-ks"><h2>Key Set photographs (${ksPhotos.length})</h2>
        <p class="note">Key Set prints whose catalogue entries cite this exhibition. <a href="#browse" data-exfilter="${esc(e.id)}">Open these in the photograph browser →</a></p>
        <div class="rel">${ksPhotos.map(o => cardHTML(o, 300)).join('')}</div></section>` : ''}
      ${e.reviews.length ? `<section class="sec"><h2>Select reviews</h2>${e.reviews.map(r => `<p>${r}</p>`).join('')}</section>` : ''}
      ${otherSym.map(s => `<p class="symnote"><sup>${s.symbol}</sup> ${s.text_html}</p>`).join('')}
    </article>`;
    const twin = EXS.some(x => x !== e && exLabel(x) === exLabel(e) && exTitle(x) === exTitle(e));
    document.title = `${exLabel(e)}: ${exTitle(e)}${twin && e.disambiguation ? ` (${strip(e.disambiguation)})` : ''} · Alfred Stieglitz Lifetime Exhibitions`;
  }

  /* ---------- essays ---------- */
  const leadFig = e => e.blocks.find(b => b.t === 'fig' && !b.label);
  const wordsOf = e => e.blocks.reduce((n, b) => n + ((b.t === 'p' || b.t === 'person' || b.t === 'quote') ? strip(b.h).split(/\s+/).length : 0), 0);
  const pageLead = p => { const i = p.blocks.findIndex(b => b.t === 'p' || b.t === 'person'); const f = p.blocks.find((b, k) => (b.t === 'fig') && !b.label && (i < 0 || k < i)); return f; };
  // card images chosen for specific pages (Key Set number, or an external image URL)
  const CARD_IMAGES = {
    'practices-lantern-slides': { ks: 264 },
    // 'authors': { local: 'assets/figures/authors-card.jpg' },  // add once the image file is in the repo
    'people': { ks: 1018 },
    'portfolios': { ks: 1355 },
    'practices-chronology': { ks: 322 },
    'notes-to-the-reader': { ks: 1039 }
  };
  const cardImg = p => {
    const c = CARD_IMAGES[p.id];
    if (c && c.ks && BY.get(c.ks) && BY.get(c.ks).img) return IIIF(BY.get(c.ks).img, 600);
    if (c && c.local) return c.local;
    const f = pageLead(p) || p.blocks.find(b => b.t === 'fig' && b.img);
    return f && f.img ? IIIF(f.img, 600) : '';
  };
  const pageCard = p => { const src = cardImg(p);
    return `<a class="escard" href="#page-${p.id}"><div class="im">${src ? `<img loading="lazy" src="${esc(src)}" alt="" onerror="this.remove()">` : ''}</div><div class="tx"><b>${esc(p.short)}</b>${p.author ? `<div class="mt">${esc(p.author)}</div>` : ''}<div class="mt">About ${Math.max(1, Math.round(wordsOf(p) / 230))} min read</div></div></a>`; };
  const SECTION_LABEL = { career: 'Stieglitz Career Overview', practices: 'Stieglitz’s Photographic Practices and Processes', essays: 'Essay', people: 'People in the Key Set', about: 'About the publication' };

  /* in-page navigation: entries [{id, label, level}] */
  function tocHTML(entries, title) {
    if (!entries.length) return { side: '', top: '' };
    const links = entries.map(e => `<a href="${esc(location.hash)}" data-jump="${esc(e.id)}" data-toc="${esc(e.id)}" class="${e.level === 2 ? 'l2' : ''}">${e.label}</a>`).join('');
    return { side: `<nav class="toc" aria-label="On this page"><h2>${esc(title || 'On this page')}</h2>${links}</nav>`,
             top: `<details class="toc-m"><summary>${esc(title || 'On this page')}</summary><div class="tocbody">${links}</div></details>` };
  }
  let spy = null;
  function scrollSpy() {
    if (spy) { spy.disconnect(); spy = null; }
    const links = [...document.querySelectorAll('[data-toc]')]; if (!links.length) return;
    const ids = [...new Set(links.map(a => a.dataset.toc))];
    const targets = ids.map(id => document.getElementById(id)).filter(Boolean);
    const vis = new Map();
    spy = new IntersectionObserver(es => {
      for (const e of es) vis.set(e.target.id, e.isIntersecting ? e.boundingClientRect.top : null);
      const cs = getComputedStyle(document.documentElement), line = (parseFloat(cs.getPropertyValue('--hdr')) || 64) + (parseFloat(cs.getPropertyValue('--jb')) || 0) + 60;
      let cur = null; for (const t of targets) { const r = t.getBoundingClientRect(); if (r.top < line) cur = t.id; }
      links.forEach(a => a.classList.toggle('cur', a.dataset.toc === cur));
    }, { rootMargin: '0px 0px -40% 0px', threshold: [0, 1] });
    targets.forEach(t => spy.observe(t));
  }

  function withAuthorWorks(html) {
    // put each author's "In this edition" list after their biography (before the next author heading)
    const parts = html.split(/(?=<h2 id=")/);
    return parts.map(part => {
      const m = part.match(/^<h2 id="([^"]+)">/); if (!m) return part;
      const a = AUTHORS.find(x => x.id === m[1]); const works = a ? authoredBy(a.name) : [];
      return part + (works.length ? `<div class="aw"><p class="note" style="margin:8px 0 0">In this edition:</p><ul class="authorworks">${works.map(w => `<li><a href="${w[0]}">${esc(w[1])}</a></li>`).join('')}</ul></div>` : '');
    }).join('');
  }
  function authoredBy(name) {
    const out = [];
    for (const e of ES) if ((e.author || '').includes(name)) out.push(['#essay-' + e.id, e.title]);
    for (const p of PG) if ((p.author || '').includes(name)) out.push(['#page-' + p.id, p.section === 'career' ? 'Stieglitz Career Overview: ' + p.short : p.section === 'practices' && p.id !== 'practices' ? 'Practices and Processes: ' + p.short : p.title]);
    if ((EXD.collection.compiler || '').includes(name)) out.push(['#exhibitions', 'Alfred Stieglitz Lifetime Exhibitions']);
    return out;
  }
  function renderPage(id, anchor) {
    const p = PGBY.get(id);
    if (!p) { app.innerHTML = `<div class="empty">Page not found. <a href="#essays">Essays and texts</a></div>`; return false; }
    const group = PG.filter(x => x.section === p.section);
    const gi = group.indexOf(p), prev = group[gi - 1], next = group[gi + 1];
    const lead = pageLead(p);
    const heads = p.blocks.filter(b => b.t === 'h2' || b.t === 'h3');
    let toc = [], jumpbar = '', find = '';
    if (p.kind === 'people') {
      jumpbar = `<nav class="jumpbar" aria-label="Jump to letter">${heads.map(h => `<a href="#page-${p.id}" data-jump="${h.id}" data-toc="${h.id}">${strip(h.h)}</a>`).join('')}</nav>`;
      find = `<label class="search findbox"><span class="sr">Find a person</span><input id="pfind" type="search" placeholder="Find a person…"></label>`;
    } else if (p.kind === 'chronology') {
      jumpbar = `<nav class="jumpbar" aria-label="Jump to decade">${heads.filter(h => h.t === 'h2').map(h => `<a href="#page-${p.id}" data-jump="${h.id}" data-toc="${h.id}">${strip(h.h)}</a>`).join('')}</nav>`;
      toc = heads.map(h => ({ id: h.id, label: esc(strip(h.h)), level: h.t === 'h2' ? 1 : 2 }));
    } else if (heads.length >= 2) {
      toc = heads.map(h => ({ id: h.id, label: esc(strip(h.h)), level: h.t === 'h2' ? 1 : 2 }));
    }
    const figName = b => b.label || strip(b.cap).split(/,\s*(?:c\.\s*|in or before\s*|probably\s*)?\d{4}|,\s*The International|\s*\(/)[0].slice(0, 56);
    const figs = p.blocks.map((b, n) => [b, n]).filter(([b]) => (b.t === 'fig' || b.t === 'figgroup') && b !== lead);
    const long = wordsOf(p) > 1500;
    if (p.kind === 'article' && long && !toc.length) toc = [{ id: 'pg-text', label: 'Text', level: 1 }, ...figs.map(([b, n]) => ({ id: 'f-' + n, label: esc(figName(b)), level: 2 }))];
    if (p.notes.length && (toc.length || long)) toc.push({ id: 'pg-notes', label: `Notes (${p.notes.length})`, level: 1 });
    const t = tocHTML(toc);
    const kicker = (SECTION_LABEL[p.section] || '') === p.title ? '' : (SECTION_LABEL[p.section] || '');
    const firstHead = p.blocks.findIndex(b => b.t === 'h2' || b.t === 'h3');
    const introIdx = (p.kind === 'people' || p.kind === 'chronology') && firstHead > 0 ? new Set(p.blocks.slice(0, firstHead).map((b, k) => b.t === 'p' ? k : -1).filter(k => k >= 0)) : new Set();
    const intro = [...introIdx].map(k => `<p id="p-${k}"${/^Originally published/.test(strip(p.blocks[k].h)) ? ' class="small"' : ''}>${p.blocks[k].h}</p>`).join('');
    const body = p.blocks.map((b, n) => {
      if (b === lead || introIdx.has(n)) return '';
      if (b.t === 'p' && /^[A-Z ]{4,30}$/.test(strip(b.h))) return `<h3 id="p-${n}">${esc(strip(b.h).charAt(0) + strip(b.h).slice(1).toLowerCase())}</h3>`;
      if (b.t === 'p' && AUTHORS.length && strip(b.h).split(/,\s*(?:and\s+)?|\s+and\s+/).every(n => AUTHORS.some(a => a.name === n.trim()))) return `<p id="p-${n}">${authorLinks(strip(b.h))}</p>`;
      if (b.t === 'p') return `<p id="p-${n}"${/^Originally published/.test(strip(b.h)) ? ' class="small"' : ''}>${b.h}</p>`;
      if (b.t === 'quote') return `<blockquote id="p-${n}">${b.h}</blockquote>`;
      if (b.t === 'h2' && p.kind === 'authors') return `<h2 id="${b.id}">${b.h}</h2>`;
      if (b.t === 'h2') return `<h2 id="${b.id}">${b.h}</h2>`;
      if (b.t === 'h3' || b.t === 'h4') return `<h3 id="${b.id}">${b.h}</h3>`;
      if (b.t === 'ul' || b.t === 'ol') return `<${b.t}>${b.items.map(x => `<li>${x}</li>`).join('')}</${b.t}>`;
      if (b.t === 'person') { const nP = b.key && PEOPLE[b.key] ? PEOPLE[b.key].length : 0;
        return `<div class="person" id="${b.id}" data-name="${esc(norm(b.name))}"><p id="p-${n}">${b.h}</p>${nP ? `<div class="pl"><a href="#browse" data-person="${esc(b.key)}">${nP} photograph${nP > 1 ? 's' : ''} in the Key Set →</a></div>` : ''}</div>`; }
      if (b.t === 'fig' || b.t === 'figgroup') return `<div id="f-${n}">${figHTML(b)}</div>`;
      return '';
    }).join('');
    const body2 = p.kind === 'authors' ? withAuthorWorks(body) : body;
    const groupNav = group.length > 1 ? `<span class="pos">${gi + 1} of ${group.length}</span>` : '';
    app.innerHTML = `<div class="pg${t.side ? '' : ' nonav'}"><article class="essay ${p.kind === 'chronology' ? 'chrono' : ''}">
      <div class="onav"><a class="btn" href="#essays">← Essays and texts</a>${groupNav}</div>
      ${kicker ? `<div class="kicker">${esc(kicker)}</div>` : ''}
      <h1>${esc(p.title)}</h1>
      ${p.author ? `<p class="byline">${authorLinks(p.author)}</p>` : '<div style="height:14px"></div>'}
      ${p.epigraph.length ? `<div class="epigraph">${p.epigraph.map(x => `<p>${x}</p>`).join('')}</div>` : ''}
      ${lead ? figHTML(lead, true) : ''}
      ${intro ? `<div class="body">${intro}</div>` : ''}
      ${p.kind === 'authors' ? '<p class="note">Biographies as published in the 2019 online edition; positions may have changed since.</p>' : ''}
      ${t.top}${jumpbar}${find}
      <div class="body" id="pg-text">${body2}</div>
      ${p.id === p.section && group.length > 1 ? `<section class="sec"><h2>In this section</h2><div class="sectcards">${group.filter(x => x !== p).map(pageCard).join('')}</div></section>` : ''}
      ${p.notes.length ? `<section class="sec notes" id="pg-notes"><h2>Notes</h2><ol>${p.notes.map((x, k) => `<li id="fn-${p.id}-${k + 1}">${x} <a class="backref" href="#page-${p.id}" data-jump="fnref-${p.id}-${k + 1}" aria-label="Back to text">↩</a></li>`).join('')}</ol></section>` : ''}
      ${group.length > 1 ? `<nav class="epager" aria-label="Pages in this section">${prev ? `<a id="prev" href="#page-${prev.id}"><small>Previous</small>${esc(prev.short)}</a>` : '<span></span>'}${next ? `<a id="next" class="nx" href="#page-${next.id}"><small>Next</small>${esc(next.short)}</a>` : ''}</nav>` : ''}
    </article>${t.side}</div>`;
    document.title = `${p.title} · Alfred Stieglitz Key Set`;
    if (window.__setOffsets) window.__setOffsets();
    const pf = document.getElementById('pfind');
    if (pf) pf.addEventListener('input', () => {
      const q = norm(pf.value).trim();
      app.querySelectorAll('.person').forEach(el => el.classList.toggle('hide', !!q && !el.dataset.name.includes(q) && !norm(el.textContent).includes(q)));
      app.querySelectorAll('#pg-text h2').forEach(h => { let n = h.nextElementSibling, any = false; while (n && n.tagName !== 'H2') { if (n.classList.contains('person') && !n.classList.contains('hide')) any = true; n = n.nextElementSibling; } h.style.display = any || !q ? '' : 'none'; });
    });
    scrollSpy();
    if (anchor) {
      const el = document.getElementById(anchor);
      if (el) { const go = () => el.scrollIntoView({ block: 'start' }); requestAnimationFrame(go); setTimeout(go, 300); el.classList.add('para-flash'); setTimeout(() => el.classList.remove('para-flash'), 2000); return true; }
    }
    if (pendingPara != null) {
      const el = document.getElementById('p-' + pendingPara); pendingPara = null;
      if (el) { const go = () => el.scrollIntoView({ block: 'center' }); requestAnimationFrame(go); setTimeout(go, 350); setTimeout(go, 900);
        el.classList.add('para-flash'); setTimeout(() => el.classList.remove('para-flash'), 2200); return true; }
    }
    return false;
  }
  let ESQ = '';
  let pendingPara = null;
  function figHTML(b, lead) {
    const label = b.label ? `<b>${esc(b.label)}</b>` : '';
    if (b.t === 'figgroup' && b.items && b.items.length) {
      return `<figure class="efig group"><div class="frame">${b.items.map(it => `<a href="#ks-${it.ks}"><img loading="lazy" src="${IIIF(it.img, 500)}" alt="${esc(it.alt)}"></a>`).join('')}</div><figcaption>${label}${b.cap}</figcaption></figure>`;
    }
    if (b.local) {
      const dims = b.w_local && b.h_local ? ` width="${b.w_local}" height="${b.h_local}"` : '';
      return `<figure class="efig"><div class="frame"><img loading="lazy"${b.w_local ? '' : ' class="tech"'} src="${esc(b.local)}"${dims} alt="${esc(strip(b.cap)).slice(0, 200)}"></div><figcaption>${label}${b.cap}</figcaption></figure>`;
    }
    if (b.img) {
      const link = b.ks ? `#ks-${b.ks}` : `https://nga.gov/accession/${encodeURIComponent(b.acc)}`;
      const ext = b.ks ? '' : ' target="_blank" rel="noopener"';
      const dims = b.w && b.h ? ` width="${Math.round(b.w * Math.min(1, 1200 / Math.max(b.w, b.h)))}" height="${Math.round(b.h * Math.min(1, 1200 / Math.max(b.w, b.h)))}"` : '';
      return `<figure class="efig${lead ? ' lead' : ''}"><div class="frame"><a href="${link}"${ext}><img ${lead ? '' : 'loading="lazy" '}src="${IIIF(b.img, 1200)}"${dims} alt="${esc(b.alt)}"></a></div><figcaption>${label}${b.cap}</figcaption></figure>`;
    }
    const ngaCredit = /National Gallery of Art/.test(strip(b.cap));
    return `<figure class="efig noimg"><div class="frame">${ngaCredit ? 'Image not reproduced here: no image of this item is available from the National Gallery of Art’s image service.' : 'Image not reproduced here: this work is not in the National Gallery of Art’s collection.'}</div><figcaption>${label}${b.cap}</figcaption></figure>`;
  }
  function renderEssays() {
    const hits = ESQ.trim() ? essayHits(ESQ) : [];
    const T = norm(ESQ).split(/\s+/).filter(Boolean);
    app.innerHTML = `<div class="exlist">
      <h1 class="count" style="font-size:28px;margin:4px 0 6px">The Key Set</h1>
      <p class="note" style="font-size:15px;margin:0 0 4px">An essay in four parts by ${authorLinks(ES[0] ? ES[0].author : '')}, from the NGA Online Edition (2019).</p>
      <div class="eslist">${ES.map(e => { const f = leadFig(e); const nf = e.blocks.reduce((n, b) => n + (b.label ? (b.label.match(/\d+/g) || []).length : 0), 0);
        return `<a class="escard" href="#essay-${e.id}"><div class="im">${f && f.img ? `<img loading="lazy" src="${IIIF(f.img, 600)}" alt="">` : ''}</div>
        <div class="tx"><b>${esc(e.short)}</b>${e.epigraph[0] ? `<div class="ep">${e.epigraph[0]}</div>` : ''}<div class="mt">About ${Math.max(1, Math.round(wordsOf(e) / 230))} min read · ${nf} figures · ${e.notes.length} notes</div></div></a>`; }).join('')}</div>
      <h2 class="decade">Career Overview <span class="note" style="font-weight:400;font-size:14px">· ${authorLinks('Mark Levitch')}</span></h2>
      <div class="sectcards">${PG.filter(p => p.section === 'career').map(pageCard).join('')}</div>
      <h2 class="decade">More essays and resources</h2>
      <div class="sectcards">${['portfolios', 'practices', 'practices-chronology', 'people', 'notes-to-the-reader', 'authors'].map(id => PGBY.get(id)).filter(Boolean).map(pageCard).join('')}</div>
      <h2 class="decade">Search</h2>
      ${PRERENDER ? `<form class="search" style="max-width:520px" action="index.html" method="get" role="search" aria-label="Search the essays and texts"><label class="sr" for="esq">Search the essays and texts</label><input id="esq" name="essayq" type="search" placeholder="Search all essays and texts…"></form>`
        : `<label class="search" style="max-width:520px"><span class="sr">Search the essays and texts</span><input id="esq" type="search" placeholder="Search all essays and texts…" value="${esc(ESQ)}"></label>`}
      <div class="hits">${ESQ.trim() ? `<p class="note">${hits.length} passage${hits.length === 1 ? '' : 's'} found</p>` + hits.slice(0, 100).map(h => {
        const t = strip(h.h); const i = Math.max(0, norm(t).indexOf(T[0])); const a = Math.max(0, i - 90), z = Math.min(t.length, i + 160);
        return `<a class="hit" href="${h.href}" data-para="${h.i}"><small>${esc(h.label)}</small>${a ? '…' : ''}${hl(esc(t.slice(a, z)), T)}${z < t.length ? '…' : ''}</a>`; }).join('') : ''}</div>
    </div>`;
    const inp = document.getElementById('esq');
    let tm; if (!PRERENDER) inp.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => { ESQ = inp.value; const pos = inp.selectionStart; renderEssays(); const n = document.getElementById('esq'); n.focus(); n.setSelectionRange(pos, pos); }, 200); });
    if (ESQ.trim()) announce(`${hits.length} passage${hits.length === 1 ? '' : 's'} found`);
    document.title = 'Essays · Alfred Stieglitz Key Set';
  }
  function renderEssay(id, anchor) {
    const e = ESBY.get(id);
    if (!e) { app.innerHTML = `<div class="empty">Essay not found. <a href="#essays">All essays</a></div>`; return; }
    const i = ES.indexOf(e), prev = ES[i - 1], next = ES[i + 1];
    const lead = leadFig(e);
    const body = e.blocks.map((b, n) => {
      if (b === lead) return '';
      if (b.t === 'p') return `<p id="p-${n}"${/^Originally published/.test(strip(b.h)) ? ' class="small"' : ''}>${b.h}</p>`;
      if (b.t === 'quote') return `<blockquote id="p-${n}">${b.h}</blockquote>`;
      if (b.t === 'h2' || b.t === 'h3' || b.t === 'h4') return `<h2>${b.h}</h2>`;
      if (b.t === 'ul' || b.t === 'ol') return `<${b.t}>${b.items.map(x => `<li>${x}</li>`).join('')}</${b.t}>`;
      if (b.t === 'fig' || b.t === 'figgroup') return `<div id="f-${n}">${figHTML(b)}</div>`;
      return '';
    }).join('');
    const efigs = e.blocks.map((b, n) => [b, n]).filter(([b]) => (b.t === 'fig' || b.t === 'figgroup') && b.label);
    const etoc = tocHTML(wordsOf(e) > 1500 ? [{ id: 'pg-text', label: 'Text', level: 1 }, ...efigs.map(([b, n]) => ({ id: 'f-' + n, label: esc(b.label), level: 2 })), ...(e.notes.length ? [{ id: 'pg-notes', label: `Notes (${e.notes.length})`, level: 1 }] : [])] : []);
    app.innerHTML = `<div class="pg${etoc.side ? '' : ' nonav'}"><article class="essay">
      <div class="onav"><a class="btn" href="#essays">← Essays</a><span class="pos">Part ${i + 1} of ${ES.length}</span></div>
      <div class="kicker">Alfred Stieglitz Key Set · Essay</div>
      <h1>${esc(e.title)}</h1>
      <p class="byline">${authorLinks(e.author)}</p>
      ${e.epigraph.length ? `<div class="epigraph">${e.epigraph.map(x => `<p>${x}</p>`).join('')}</div>` : ''}
      ${lead ? figHTML(lead, true) : ''}
      ${etoc.top}
      <div class="body" id="pg-text">${body}</div>
      ${e.notes.length ? `<section class="sec notes" id="pg-notes"><h2>Notes</h2><ol>${e.notes.map((t, k) => `<li id="fn-${e.id}-${k + 1}">${t} <a class="backref" href="#essay-${e.id}" data-jump="fnref-${e.id}-${k + 1}" aria-label="Back to text">↩</a></li>`).join('')}</ol></section>` : ''}
      <nav class="epager" aria-label="Essay parts">${prev ? `<a id="prev" href="#essay-${prev.id}"><small>Previous</small>${esc(prev.title)}</a>` : '<span></span>'}${next ? `<a id="next" class="nx" href="#essay-${next.id}"><small>Next</small>${esc(next.title)}</a>` : ''}</nav>
    </article>${etoc.side}</div>`;
    setTimeout(scrollSpy, 0);
    document.title = `${e.title} · Alfred Stieglitz Key Set`;
    if (anchor) {
      const el = document.getElementById(anchor);
      if (el) { const go = () => el.scrollIntoView({ block: 'start' }); requestAnimationFrame(go); setTimeout(go, 300); setTimeout(go, 900); el.classList.add('para-flash'); setTimeout(() => el.classList.remove('para-flash'), 2000); return true; }
    }
    if (pendingPara != null) {
      const el = document.getElementById('p-' + pendingPara); pendingPara = null;
      if (el) {
        const go = () => el.scrollIntoView({ block: 'center' });
        requestAnimationFrame(go); setTimeout(go, 350); setTimeout(go, 900);
        el.classList.add('para-flash'); setTimeout(() => el.classList.remove('para-flash'), 2200);
        return true;
      }
    }
    return false;
  }

  /* ---------- home ---------- */
  const FEATURED = [82, 92, 277, 287, 310, 460, 949, 1114];
  function renderHome() {
    const feat = FEATURED.map(k => BY.get(k)).filter(Boolean);
    const exYears = {}; for (const e of EXS) exYears[e.year] = (exYears[e.year] || 0) + 1;
    const y0 = EXS[0].year, y1 = 1946; const maxY = Math.max(...Object.values(exYears));
    let bars = ''; for (let y = y0; y <= y1; y++) { const n = exYears[y] || 0; bars += `<span style="height:${n ? Math.max(4, n / maxY * 100) : 0}%" title="${y}: ${n} exhibition${n === 1 ? '' : 's'}"></span>`; }
    // Chosen card images for subject tiles (Key Set numbers); other subjects use a photograph a third of the way through the list
    const SUBJECT_IMAGES = {
      Animals: 359, Architecture: 155, Europe: 115, "Georgia O'Keeffe": 458, 'Lake George': 864, Landscape: 866,
      'New York City': 1383, Portraits: 169, Transportation: 278, Trees: 779,
    };
    const groupTiles = GROUPS.map(g => { const list = ITEMS.filter(o => o.g.includes(g)); const pick = (SUBJECT_IMAGES[g] && BY.get(SUBJECT_IMAGES[g])) || list[Math.floor(list.length / 3)]; return [g, list.length, pick]; });
    const most = [...ITEMS].sort((a, b) => b._ex.length - a._ex.length || a.ks - b.ks).slice(0, 6);
    const works = EXS.reduce((n, e) => n + e.works.length, 0);
    const pre = app.querySelector('.hero-img a[href]');
    const hf = (pre && feat.find(o => pre.getAttribute('href').replace(/\/$/, '').endsWith('/' + o.ks))) || feat[Math.floor(Math.random() * feat.length)];
    const more = ['career-1886-1894', 'practices', 'portfolios', 'people'].map(id => PGBY.get(id)).filter(Boolean);
    app.innerHTML = `
    <section class="hero2">
      <div class="hero-text">
        <h1>Alfred Stieglitz Key Set</h1>
        <p class="intro">In 1949, Georgia O’Keeffe and the Alfred Stieglitz Estate donated 1,311 photographs by Alfred Stieglitz to the National Gallery of Art and placed on deposit an additional collection of 331 portraits of O’Keeffe, which were later given to the Gallery in 1980. This collection, known as the Key Set, is an unparalleled selection of Stieglitz’s photographs, containing at least one print of every mounted photograph in his possession at the time of his death. It remains one of the most important photographic collections in existence. Carefully selected by O’Keeffe to include the finest examples, the Key Set traces the evolution of Stieglitz’s work, from its inception in the 1880s to its rich maturation in the 1930s, and thoroughly documents all aspects of his decisive contribution to the art of photography.</p>
        <p>Previously available only in print, the Alfred Stieglitz Key Set Online Edition represents the definitive publication on the artist’s work. Incorporating updated scholarship, including recent conservation findings, as well as overviews of the major periods in his art, robust search functionality, and advanced image viewing and comparison tools, the Online Edition opens up new avenues for researching—and being inspired by—Stieglitz’s work.</p>
        <div class="ctas">
          <a class="btn primary" href="#browse">Browse the photographs</a>
          <a class="btn" href="#essays">Read the essays</a>
          <a class="dl" href="downloads/alfred-stieglitz-key-set-2019.pdf" download><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12m0 0l-5-5m5 5l5-5M5 21h14"/></svg>Download the publication (PDF, 91&nbsp;MB)</a>
        </div>
      </div>
      ${hf ? `<figure class="hero-img"><a href="#ks-${hf.ks}"><img src="${IIIF(hf.img, 900)}" alt="${esc(hf.alt || hf.t)}"></a><figcaption><a href="#ks-${hf.ks}"><i>${esc(hf.t)}</i>, ${esc(String(hf.y))}</a> · Key Set ${hf.ks}</figcaption></figure>` : ''}
    </section>
    <dl class="stats2">
      <div><dt>${fmt(ITEMS.length)}</dt><dd>photographs, ${YMIN}–${YMAX}</dd></div>
      <div><dt>${fmt(EXS.length)}</dt><dd>lifetime exhibitions, ${y0}–${EXS[EXS.length - 1].year}</dd></div>
      <div><dt>${fmt(works)}</dt><dd>exhibited works transcribed</dd></div>
      <div><dt>${fmt(ITEMS.filter(o => o._ex.length).length)}</dt><dd>prints linked to an exhibition</dd></div>
    </dl>
    <section class="sect2">
      <div class="sh"><h2>Browse by subject</h2><a href="#browse">All photographs →</a></div>
      <p class="lead">The twelve subjects of the original online edition, assigned from the keywords in the Gallery’s open data. A photograph can be in more than one.</p>
      <div class="subjects">${groupTiles.map(([g, n, o]) => `<a href="#browse" data-group="${esc(g)}"><div class="im">${o ? `<img loading="lazy" src="${IIIF_SQ(o.img, 300)}" alt="">` : ''}</div><b>${esc(g)}</b><span>${fmt(n)}</span></a>`).join('')}</div>
    </section>
    ${ES.length ? `<section class="sect2">
      <div class="sh"><h2>Read the essay</h2><a href="#essays">All essays →</a></div>
      <p class="lead">Sarah Greenough’s essay on the Key Set and Stieglitz’s photographs, in four parts.</p>
      <div class="essays2">${ES.map(e => { const f = leadFig(e); return `<a href="#essay-${e.id}"><div class="im">${f && f.img ? `<img loading="lazy" src="${IIIF(f.img, 600)}" alt="">` : ''}</div><b>${esc(e.short || e.title)}</b>${e.epigraph && e.epigraph[0] ? `<span>${e.epigraph[0]}</span>` : ''}</a>`; }).join('')}</div>
      ${more.length ? `<h3 class="more-h">Further reading</h3><div class="more2">${more.map(p => { const src = cardImg(p); return `<a href="#page-${p.id}"><div class="im">${src ? `<img loading="lazy" src="${esc(src)}" alt="" onerror="this.remove()">` : ''}</div><div><b>${esc(p.section === 'career' ? 'Career Overview' : p.short)}</b>${p.author ? `<span>${esc(p.author)}</span>` : ''}</div></a>`; }).join('')}</div>` : ''}
    </section>` : ''}
    <section class="sect2">
      <div class="sh"><h2>Exhibitions, year by year</h2><a href="#exhibitions">All exhibitions →</a></div>
      <p class="lead">Number of exhibitions that included Stieglitz’s photographs each year, from his first known show in 1888 to his death in 1946. Select the chart to see the exhibitions year by year.</p>
      <a class="timeline" href="#exhibitions" aria-label="Chart of exhibitions per year, ${y0} to ${EXS[EXS.length - 1].year}: open the list of exhibitions by year">${bars}</a>
      <div class="tl-axis"><span>${y0}</span><span>1900</span><span>1910</span><span>1920</span><span>1930</span><span>1946</span></div>
    </section>
    <section class="sect2">
      <div class="sh"><h2>Most exhibited during Stieglitz’s lifetime</h2><a href="#browse" data-sort="exh">See all →</a></div>
      <p class="lead">Key Set prints whose catalogue entries cite the most lifetime exhibitions.</p>
      <div class="grid most">${most.map(o => cardHTML(o).replace('</div></a>', `<div class="k">${o._ex.length} exhibitions</div></div></a>`)).join('')}</div>
    </section>`;
    document.title = 'Alfred Stieglitz Key Set';
  }

  /* ---------- text pages ---------- */
  function renderBio() {
    const b = KS.bio; const body = b.slice(0, -2), by = b.slice(-2);
    app.innerHTML = `<article class="prose"><h1>Alfred Stieglitz</h1><div class="by">American, 1864–1946 · Biography by ${esc(strip(by[0]))}, ${esc(strip(by[1]))}</div>${body.map(p => `<p>${p}</p>`).join('')}</article>`;
    document.title = 'Biography · Alfred Stieglitz Key Set';
  }
  function renderAbout() {
    const rows = [['Key Set photographs', ITEMS.length], ...GROUPS.map(g => [g, ITEMS.filter(o => o.g.includes(g)).length])];
    app.innerHTML = `<article class="prose"><h1>About this edition</h1>
      <p>This site combines two National Gallery of Art online publications: <i>Alfred Stieglitz Key Set</i> by Sarah Greenough (NGA Online Editions, published April 25, 2019), including her four-part essay “The Key Set,” and <i>Alfred Stieglitz Lifetime Exhibitions</i> by Janet Blyberg (originally published 2002 and adapted for the online edition). It is an independent interactive version and is not published by the National Gallery of Art.</p>
      <p>The Key Set catalogue covers 1,642 photographs in the Alfred Stieglitz Collection. According to the provenance in each entry, 1,640 were gifts of Georgia O’Keeffe to the Gallery (1,311 in 1949 and 329 in 1980), and two were gifts of the Georgia O’Keeffe Foundation in 1990.</p>
      <h2>Where the content comes from</h2>
      <p>Catalogue text was extracted from the PDF of the 2019 edition and reflects the catalogue as of that date. Exhibition records were transcribed from the exhibition pages on nga.gov as saved in November 2026; the list of exhibitions comes from the index page as captured by the Internet Archive on September 29, 2024. The Gallery may have revised either publication since.</p>
      <p>Images are served by the Gallery’s IIIF image service and matched to entries by accession number using the Gallery’s open data (<a href="https://github.com/NationalGalleryOfArt/opendata" target="_blank" rel="noopener">NationalGalleryOfArt/opendata</a>). In that data set these images are not flagged as open access. Image descriptions used as alternative text come from the same data.</p>
      <h2>Other essays and resources</h2>
      <p>The Career Overview (Mark Levitch), “Stieglitz’s Portfolios and Other Published Photographs” and the Chronology of Stieglitz’s Processes and Techniques (Julia Thompson), the Practices and Processes section (introduction and seven process pages by Sarah Greenough, Constance McCabe, Joan M. Walker, Sarah S. Wagner, and Courtney Helion), People in the Key Set, the Forewords, Notes to the Reader, the Credits and Acknowledgments, and the author biographies were transcribed from the online edition’s pages as captured by the Internet Archive in 2024–2025. The “Person pictured” filter uses the people keywords in the Gallery’s open data. Technical images on the process pages (details and spectra) are the Gallery’s own and are reproduced from the saved pages.</p>
      <h2>The essays</h2>
      <p>The text of Sarah Greenough’s essay “The Key Set” and its notes were transcribed from the online edition’s essay pages as captured by the Internet Archive in 2024. Figures of works in the National Gallery of Art’s collection are shown from the Gallery’s IIIF image service and link to their Key Set entries or Gallery records. All other figures, including works in other collections, are reproduced from the images of the 2019 online edition and stored with this site; their credit and copyright lines are given in each caption. Key Set numbers mentioned in the text link to the photographs in this edition.</p>
      <h2>How exhibitions and photographs are linked</h2>
      <p>The former online edition listed the related Key Set prints at the foot of each exhibition page; the current nga.gov pages do not. Here those lists are rebuilt from the “Lifetime exhibitions” lines in the Key Set entries, matched to exhibitions by year and city and, where several exhibitions share a year and city, by catalogue number. For three exhibitions checked against the former pages (1897 Toronto, 1904 Washington, 1909 Dresden) the rebuilt lists are identical. Of 1,002 such lines, 1,000 are linked; 45 links rest on explicit rules (for example, “R.P.S.” as the Royal Photographic Society’s annual exhibition) and should be treated as editorial inferences.</p>
      <h2>Symbols</h2>
      ${EXD.collection.symbol_key.map(s => `<p><sup>${esc(s.symbol)}</sup> ${esc(s.meaning)}.</p>`).join('')}
      <h2>Subjects</h2>
      <p>The twelve subjects are those of the 2019 online edition’s “Browse by subject” page. They are assigned here from the keywords in the National Gallery of Art’s open data: each subject is the keyword of the same name (Portraits from “Portrait”; Georgia O’Keeffe from “O’Keeffe, Georgia”), except Europe, which uses the place where the photograph was made (Germany, Italy, the Netherlands, France, Austria, Switzerland, England or “Europe”), and Animals, which combines the keywords Horses, Goat, Dog, Birds, Cattle, Sheep and Horse races. A photograph can be in several subjects; ${fmt(ITEMS.filter(o => !o.g.length).length)} have none of these keywords and appear only in the full list.</p>
      <table>${rows.map(([k, v]) => `<tr><td>${esc(k)}</td><td class="r">${fmt(v)}</td></tr>`).join('')}</table>
      <h2>About the exhibition history</h2>
      ${EXD.collection.introduction_html}
      <h2>How to cite the publications</h2>
      <p>Sarah Greenough, <i>Alfred Stieglitz Key Set</i>, NGA Online Editions, https://purl.org/nga/collection/catalogue/alfred-stieglitz-key-set/2019-04-25.</p>
      <p>Janet Blyberg, “Alfred Stieglitz Lifetime Exhibitions,” in <i>Alfred Stieglitz Key Set</i>, NGA Online Editions, <a href="${esc(EXD.collection.source_url)}" target="_blank" rel="noopener">${esc(EXD.collection.source_url)}</a>.</p>
      <h2>Tips</h2>
      <p>Press / to search. Search matches every word you type across all fields, ignoring accents. On a photograph, essay or exhibition page, use the ← and → keys to move to the previous or next one. On a photograph’s page, click the image to open it at full size.</p>
    </article>`;
    document.title = 'About · Alfred Stieglitz Key Set';
  }

  /* ---------- events ---------- */
  app.addEventListener('change', ev => {
    const t = ev.target;
    if (t.dataset.f) { const set = S[t.dataset.f]; t.checked ? set.add(t.value) : set.delete(t.value); update(); }
    else if (t.dataset.yr) { S[t.dataset.yr] = +t.value; if (S.y0 > S.y1) [S.y0, S.y1] = [S.y1, S.y0]; update(); }
    else if ('exsel' in t.dataset) { S.ex = t.value; update(); }
    else if ('personsel' in t.dataset) { S.person = t.value; update(); }
    else if (t.id === 'sort') { S.sort = t.value; update(); }
  });
  app.addEventListener('click', ev => {
    const t = ev.target.closest('button, .hist div, a, [data-zoom]'); if (!t) return;
    if (t.dataset.jump) {
      ev.preventDefault(); const el = document.getElementById(t.dataset.jump);
      if (el) { el.scrollIntoView({ block: (el.tagName === 'LI' || /^H[23]$/.test(el.tagName) || el.id.startsWith('f-') || el.id.startsWith('pg-') || el.classList.contains('person')) ? 'start' : 'center' }); t.closest('details.toc-m')?.removeAttribute('open'); el.classList.add('para-flash'); setTimeout(() => el.classList.remove('para-flash'), 1600); }
      return;
    }
    if (t.dataset.essayq != null) { ev.preventDefault(); ESQ = t.dataset.essayq; location.hash = 'essays'; return; }
    if (t.dataset.para != null) { pendingPara = +t.dataset.para; if (location.hash === t.getAttribute('href')) { ev.preventDefault(); renderEssay(location.hash.slice(7)); } return; }
    if (t.dataset.group) { ev.preventDefault(); resetFilters(); S.g = new Set([t.dataset.group]); update(); return; }
    if (t.dataset.medium) { ev.preventDefault(); resetFilters(); S.m = new Set([t.dataset.medium]); update(); return; }
    if (t.dataset.q) { ev.preventDefault(); resetFilters(); S.q = t.dataset.q; qInput.value = S.q; update(); return; }
    if (t.dataset.person) { ev.preventDefault(); resetFilters(); S.person = t.dataset.person; update(); return; }
    if (t.dataset.exfilter) { ev.preventDefault(); resetFilters(); S.ex = t.dataset.exfilter; update(); return; }
    if (t.dataset.sort) { ev.preventDefault(); resetFilters(); S.sort = t.dataset.sort; update(); return; }
    if (t.dataset.kind) { X.kind = t.dataset.kind; renderExhibitions(); return; }
    if (t.matches('a')) { if (route.current === 'browse') { S.scroll = window.scrollY; save(); } return; }
    if (t.dataset.view) { S.view = t.dataset.view; save(); renderBrowse(true); }
    else if (t.id === 'more') { S.shown += 96; save(); renderResults(); }
    else if (t.dataset.y) { const y = +t.dataset.y; if (S.y0 === y && S.y1 === y) { S.y0 = YMIN; S.y1 = YMAX; } else { S.y0 = S.y1 = y; } update(); }
    else if (t.dataset.x) {
      const x = t.dataset.x, v = t.dataset.v;
      if (x === 'q') { S.q = ''; qInput.value = ''; }
      else if (x === 'y') { S.y0 = YMIN; S.y1 = YMAX; }
      else if (x === 'ex') { S.ex = ''; }
      else if (x === 'person') { S.person = ''; }
      else if (x === 'all') resetFilters();
      else S[x].delete(v);
      update();
    }
    else if (t.dataset.zoom) openLightbox(BY.get(+t.dataset.zoom));
  });
  let qt;
  qInput.addEventListener('input', () => { clearTimeout(qt); qt = setTimeout(() => { S.q = qInput.value; update(); }, 180); });
  document.addEventListener('keydown', ev => {
    const typing = /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName);
    if (ev.key === '/' && !typing) { ev.preventDefault(); qInput.focus(); return; }
    if (document.querySelector('.lb')) { if (ev.key === 'Escape') closeLightbox(); return; }
    if (typing || !/^#(ks|ex|essay|page)-/.test(location.hash)) return;
    if (ev.key === 'ArrowLeft') { const a = document.getElementById('prev'); if (a) location.hash = a.getAttribute('href'); }
    if (ev.key === 'ArrowRight') { const a = document.getElementById('next'); if (a) location.hash = a.getAttribute('href'); }
  });

  /* ---------- router ---------- */
  function route() {
    const h = location.hash.replace(/^#/, '');
    if (h === 'essays' && window.__essayq) { ESQ = window.__essayq; window.__essayq = null; }
    const sp = staticPath(h);
    if (sp && !PRERENDER && !(h === 'essays' && ESQ)) { location.replace(sp); return; }   // old in-app links
    let m, sect = 'home';
    if ((m = h.match(/^ks-(\d+)$/))) { sect = 'browse'; route.current = 'ks'; renderObject(+m[1]); window.scrollTo(0, 0); }
    else if ((m = h.match(/^ex-(.+)$/))) { sect = 'exhibitions'; route.current = 'ex'; renderExhibition(decodeURIComponent(m[1])); window.scrollTo(0, 0); }
    else if ((m = h.match(/^page-(.+?)(?:--(.+))?$/))) { const pg = PGBY.get(m[1]); sect = pg ? ({ career: 'essays', essays: 'essays', practices: 'practices', people: 'people', about: 'about' }[pg.section]) : 'essays'; route.current = 'page'; if (!renderPage(m[1], m[2])) window.scrollTo(0, 0); }
    else if ((m = h.match(/^essay-(.+?)(?:--(.+))?$/))) { sect = 'essays'; route.current = 'essay'; if (!renderEssay(m[1], m[2])) window.scrollTo(0, 0); }
    else if (h === 'essays') { sect = 'essays'; route.current = 'essays'; renderEssays(); window.scrollTo(0, 0); }
    else if ((m = h.match(/^exhibitions(?:-(\d{4}))?$/))) { sect = 'exhibitions'; route.current = 'exhibitions'; window.scrollTo(0, 0); renderExhibitions(m[1] ? +m[1] : null); }
    else if (h === 'browse') { sect = 'browse'; route.current = 'browse'; renderBrowse(true); }
    else if (h === 'biography') { sect = 'essays'; route.current = 'biography'; renderBio(); window.scrollTo(0, 0); }
    else if (h === 'about') { sect = 'about'; route.current = 'about'; renderAbout(); window.scrollTo(0, 0); }
    else { route.current = 'home'; renderHome(); window.scrollTo(0, 0); }
    document.querySelectorAll('nav.main > a, nav.main > details').forEach(a => a.classList.toggle('on', a.dataset.nav === sect));
    document.querySelectorAll('nav.main details[open]').forEach(d => d.removeAttribute('open'));
  }
  const dds = [...document.querySelectorAll('nav.main details.dd')];
  dds.forEach(d => d.addEventListener('toggle', () => {
    if (!d.open) return;
    dds.forEach(o => { if (o !== d) o.removeAttribute('open'); });
    const pnl = d.querySelector('.panel'); pnl.style.transform = '';
    if (getComputedStyle(pnl).position !== 'absolute') return;
    const r = pnl.getBoundingClientRect(), pad = 8;
    const shift = r.left < pad ? pad - r.left : (r.right > innerWidth - pad ? innerWidth - pad - r.right : 0);
    if (shift) pnl.style.transform = `translateX(${Math.round(shift)}px)`;
  }));
  document.addEventListener('click', ev => { if (!ev.target.closest('nav.main details.dd')) dds.forEach(d => d.removeAttribute('open')); if (ev.target.closest('.dd .panel a')) dds.forEach(d => d.removeAttribute('open')); });
  document.addEventListener('keydown', ev => { if (ev.key === 'Escape') dds.forEach(d => d.removeAttribute('open')); });
  window.addEventListener('hashchange', route);
  if (PRERENDER) window.__route = route;
  else {
    realLinks(document.querySelector('header.top')); realLinks(document.querySelector('footer'));
    new MutationObserver(() => realLinks(app)).observe(app, { childList: true, subtree: true });
  }
  route();
})();
