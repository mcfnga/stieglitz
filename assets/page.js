/* Small enhancements for the static pages (essays, pages, exhibitions, photographs).
   Everything on those pages works without this file; it adds the sticky-header offsets, menu behaviour,
   the "On this page" highlight, the People and Exhibitions filters, and keyboard shortcuts. */
(function () {
  'use strict';
  const root = document.documentElement;
  const norm = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’‘`]/g, "'").replace(/[–—]/g, '-').toLowerCase();

  // Screen readers hear filter results through a live region (WCAG 4.1.3)
  const status = document.createElement('div');
  status.className = 'sr'; status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite'); status.setAttribute('aria-atomic', 'true');
  document.body.appendChild(status);
  let tm; const announce = msg => { clearTimeout(tm); tm = setTimeout(() => { status.textContent = msg; }, 400); };

  // Keep anchor targets and sticky panels clear of the sticky header (its height varies with screen width)
  const hdr = document.querySelector('header.top');
  const setOffsets = () => {
    if (hdr) root.style.setProperty('--hdr', Math.round(hdr.getBoundingClientRect().height) + 'px');
    const jb = document.querySelector('.jumpbar');
    root.style.setProperty('--jb', (jb ? Math.round(jb.getBoundingClientRect().height) : 0) + 'px');
  };
  setOffsets(); addEventListener('resize', setOffsets);
  if (hdr && window.ResizeObserver) new ResizeObserver(setOffsets).observe(hdr);

  // Menus: one open at a time, kept on screen, closed by Escape or a click elsewhere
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
  document.addEventListener('click', ev => {
    if (!ev.target.closest('nav.main details.dd')) dds.forEach(d => d.removeAttribute('open'));
    if (ev.target.closest('details.toc-m a')) ev.target.closest('details.toc-m').removeAttribute('open');
  });

  // "On this page" and letter/decade bars: highlight the section being read
  const links = [...document.querySelectorAll('[data-toc]')];
  if (links.length && window.IntersectionObserver) {
    const targets = [...new Set(links.map(a => a.dataset.toc))].map(id => document.getElementById(id)).filter(Boolean);
    const update = () => {
      const cs = getComputedStyle(root), line = (parseFloat(cs.getPropertyValue('--hdr')) || 64) + (parseFloat(cs.getPropertyValue('--jb')) || 0) + 60;
      let cur = null; for (const t of targets) if (t.getBoundingClientRect().top < line) cur = t.id;
      links.forEach(a => a.classList.toggle('cur', a.dataset.toc === cur));
    };
    const io = new IntersectionObserver(update, { rootMargin: '0px 0px -40% 0px', threshold: [0, 1] });
    targets.forEach(t => io.observe(t)); update();
  }

  // People in the Key Set: find a person
  const pf = document.getElementById('pfind');
  if (pf) {
    pf.closest('label')?.removeAttribute('hidden');   // hidden in the page until this script runs
    pf.addEventListener('input', () => {
      const q = norm(pf.value).trim();
      document.querySelectorAll('.person').forEach(el => el.classList.toggle('hide', !!q && !(el.dataset.name || '').includes(q) && !norm(el.textContent).includes(q)));
      document.querySelectorAll('#pg-text h2').forEach(h => {
        let n = h.nextElementSibling, any = false;
        while (n && n.tagName !== 'H2') { if (n.classList.contains('person') && !n.classList.contains('hide')) any = true; n = n.nextElementSibling; }
        h.style.display = any || !q ? '' : 'none';
      });
      if (q) { const n = document.querySelectorAll('.person:not(.hide)').length; announce(`${n} ${n === 1 ? 'person' : 'people'} found`); }
    });
  }

  // Exhibitions: filter the list by words and by kind
  const xq = document.getElementById('xq');
  if (xq) {
    let kind = 'all';
    xq.closest('label')?.removeAttribute('hidden'); document.querySelector('.exlist .seg')?.removeAttribute('hidden');
    const count = document.querySelector('.exlist .rhead .count span');
    const apply = () => {
      const words = norm(xq.value).split(/\s+/).filter(Boolean);
      let shown = 0;
      document.querySelectorAll('.exrow').forEach(r => {
        const t = r._t || (r._t = norm(r.textContent));
        const ok = (kind === 'all' || (r.dataset.k || '').split(' ').includes(kind)) && words.every(w => t.includes(w));
        r.hidden = !ok; if (ok) shown++;
      });
      document.querySelectorAll('.exyear').forEach(y => { y.hidden = !y.querySelector('.exrow:not([hidden])'); });
      document.querySelectorAll('.exlist h2.decade').forEach(h => {
        let n = h.nextElementSibling, any = false;
        while (n && !n.matches('h2')) { if (n.classList.contains('exyear') && !n.hidden) any = true; n = n.nextElementSibling; }
        h.hidden = !any;
      });
      if (count) count.textContent = `${shown.toLocaleString('en-US')} shown`;
      announce(`${shown.toLocaleString('en-US')} exhibition${shown === 1 ? '' : 's'} shown`);
    };
    xq.addEventListener('input', apply);
    document.querySelectorAll('.exlist [data-kind]').forEach(b => b.addEventListener('click', () => {
      kind = b.dataset.kind;
      document.querySelectorAll('.exlist [data-kind]').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); });
      apply();
    }));
  }

  // Keyboard: / to search, ← and → for the previous and next page
  document.addEventListener('keydown', ev => {
    const typing = /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName);
    if (typing || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.key === '/') { const q = document.getElementById('q'); if (q) { ev.preventDefault(); q.focus(); } return; }
    if (ev.key === 'Escape') { dds.forEach(d => d.removeAttribute('open')); return; }
    const a = ev.key === 'ArrowLeft' ? document.querySelector('a#prev, a[rel=prev]') : ev.key === 'ArrowRight' ? document.querySelector('a#next, a[rel=next]') : null;
    if (a) location.href = a.href;
  });
})();
