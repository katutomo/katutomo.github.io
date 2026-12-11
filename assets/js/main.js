/* ==========================================================================
   院生ゼミ宮城スクールZ — main.js
   - Mobile navigation toggle
   - Tabs (timetable: campus switcher, supports #hash deep links)
   - Footer copyright year
   Everything degrades gracefully without JavaScript.
   ========================================================================== */
(() => {
  'use strict';

  /* ---------- Mobile navigation ---------- */
  const header = document.querySelector('.site-header');
  const toggle = document.querySelector('.nav-toggle');
  if (header && toggle) {
    const setOpen = (open) => {
      header.classList.toggle('nav-open', open);
      toggle.setAttribute('aria-expanded', String(open));
    };
    toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setOpen(false); });
    header.querySelectorAll('.site-nav a').forEach((a) => a.addEventListener('click', () => setOpen(false)));
    window.matchMedia('(min-width: 961px)').addEventListener('change', (e) => { if (e.matches) setOpen(false); });
  }

  /* ---------- Footer year ---------- */
  document.querySelectorAll('[data-year]').forEach((el) => { el.textContent = String(new Date().getFullYear()); });

  /* ---------- Tabs ---------- */
  document.querySelectorAll('[data-tabs]').forEach((root) => {
    const tabs = Array.from(root.querySelectorAll('[role="tab"]'));
    const panels = tabs.map((t) => document.getElementById(t.getAttribute('aria-controls')));
    if (!tabs.length || panels.some((p) => !p)) return;

    const select = (i, { focus = false, updateHash = false } = {}) => {
      tabs.forEach((t, j) => {
        const on = i === j;
        t.setAttribute('aria-selected', String(on));
        t.tabIndex = on ? 0 : -1;
        panels[j].hidden = !on;
      });
      if (focus) tabs[i].focus();
      if (updateHash) history.replaceState(null, '', '#' + panels[i].id);
    };

    tabs.forEach((t, i) => {
      t.addEventListener('click', () => select(i, { updateHash: true }));
      t.addEventListener('keydown', (e) => {
        const n = tabs.length;
        const next = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
        if (next === undefined) return;
        e.preventDefault();
        select(next, { focus: true, updateHash: true });
      });
    });

    const fromHash = panels.findIndex((p) => '#' + p.id === location.hash);
    select(fromHash >= 0 ? fromHash : 0);
    if (fromHash >= 0) requestAnimationFrame(() => root.scrollIntoView());
  });
})();
