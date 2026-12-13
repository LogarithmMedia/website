// Progressive enhancement for /sitemap.html: client-side filter across all directory links.
// Without JavaScript the filter bar stays hidden and every link remains visible.
(() => {
  const root = document.querySelector('[data-sitemap-root]');
  if (!root) return;

  const filterBar = root.querySelector('[data-sitemap-filter]');
  const input = root.querySelector('[data-sitemap-input]');
  const clearBtn = root.querySelector('[data-sitemap-clear]');
  const statusBar = root.querySelector('[data-sitemap-status-bar]');
  const status = root.querySelector('[data-sitemap-status]');
  const empty = root.querySelector('[data-sitemap-empty]');
  const emptyQuery = root.querySelector('[data-sitemap-empty-query]');
  const coreGrid = root.querySelector('[data-sitemap-core]');
  const topicTrio = root.querySelector('[data-sitemap-trio]');
  const resetBtns = [...root.querySelectorAll('[data-sitemap-reset]')];

  if (!filterBar || !input) return;

  const items = [...root.querySelectorAll('[data-sitemap-item]')];
  const subgroups = [...root.querySelectorAll('[data-sitemap-subgroup]')];
  const categories = [...root.querySelectorAll('[data-sitemap-cat]')];
  const sections = [...root.querySelectorAll('[data-sitemap-section]')];
  const total = items.length;

  const originalCounts = new Map();
  for (const el of root.querySelectorAll('[data-sitemap-count]')) {
    originalCounts.set(el, el.textContent);
  }

  const update = () => {
    const raw = input.value.trim();
    const terms = raw ? raw.toLowerCase().split(/\s+/).filter(Boolean) : [];
    const active = terms.length > 0;
    root.classList.toggle('is-filtered', active);

    let visibleCount = 0;
    for (const item of items) {
      const hay = item.dataset.search || '';
      const match = !active || terms.every(t => hay.includes(t));
      item.hidden = !match;
      if (match) visibleCount += 1;
    }

    for (const sub of subgroups) {
      const shown = sub.querySelectorAll('[data-sitemap-item]:not([hidden])').length;
      sub.hidden = shown === 0;
    }

    for (const cat of categories) {
      const shown = cat.querySelectorAll('[data-sitemap-item]:not([hidden])').length;
      cat.hidden = shown === 0;
      const badge = cat.querySelector('[data-sitemap-count]');
      if (badge) {
        badge.textContent = active ? String(shown) : (originalCounts.get(badge) || String(shown));
      }
    }

    for (const sec of sections) {
      const shown = sec.querySelectorAll('[data-sitemap-item]:not([hidden])').length;
      sec.hidden = shown === 0;
      const badge = sec.querySelector(':scope > .sitemap-card-head [data-sitemap-count], :scope > .sitemap-insights-head [data-sitemap-count]');
      if (badge) {
        if (!active) {
          badge.textContent = originalCounts.get(badge) || String(shown);
        } else if (badge.dataset.countUnit) {
          const unit = shown === 1 ? badge.dataset.countSingular : badge.dataset.countUnit;
          badge.textContent = `${shown} ${unit}`;
        } else {
          badge.textContent = String(shown);
        }
      }
    }

    if (coreGrid) {
      const coreShown = coreGrid.querySelectorAll('[data-sitemap-section]:not([hidden])').length;
      coreGrid.hidden = coreShown === 0;
    }

    if (topicTrio) {
      const trioShown = topicTrio.querySelectorAll('[data-sitemap-cat]:not([hidden])').length;
      topicTrio.hidden = trioShown === 0;
    }

    if (clearBtn) clearBtn.hidden = !active;
    if (statusBar) statusBar.hidden = !active;

    if (status) {
      if (!active) {
        status.textContent = '';
      } else {
        const strong = document.createElement('strong');
        strong.textContent = String(visibleCount);
        const noun = total === 1 ? 'page' : 'pages';
        status.replaceChildren('Showing ', strong, ` of ${total} ${noun} matching “${raw}”`);
      }
    }

    if (empty) {
      empty.hidden = visibleCount > 0;
      if (emptyQuery) emptyQuery.textContent = raw;
    }
  };

  const reset = () => {
    input.value = '';
    update();
    input.focus();
  };

  input.addEventListener('input', update);
  input.addEventListener('keydown', event => {
    if (event.key === 'Escape' && input.value) {
      event.preventDefault();
      reset();
    }
  });
  if (clearBtn) clearBtn.addEventListener('click', reset);
  for (const btn of resetBtns) btn.addEventListener('click', reset);

  filterBar.hidden = false;
})();
