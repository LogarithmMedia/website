// Work hub and case-category views: service/industry filters and sorting for the project card grid.
// Without JavaScript every card (or the category's preset selection) stays visible and the toolbar stays hidden.
(() => {
  const root = document.querySelector('[data-pf-listing]');
  if (!root) return;
  const grid = root.querySelector('[data-pf-grid]');
  const items = [...grid.querySelectorAll('[data-pf-item]')];
  const toolbar = root.querySelector('[data-pf-toolbar]');
  const count = root.querySelector('[data-pf-count]');
  const empty = root.querySelector('[data-pf-empty]');
  const resets = [...root.querySelectorAll('[data-pf-reset]')];
  const sort = root.querySelector('[data-pf-sort]');
  const chips = [...root.querySelectorAll('[data-pf-filter]')];
  const preset = root.dataset.pfPreset || '';
  const total = items.length;
  const label = (kind, value) => {
    const chip = chips.find(c => c.dataset.pfFilter === kind && c.dataset.pfValue === value);
    return chip && value ? chip.firstChild.textContent.trim() : '';
  };
  const known = (kind, value) => value === '' || chips.some(c => c.dataset.pfFilter === kind && c.dataset.pfValue === value);
  const params = new URLSearchParams(location.search);
  const read = (name, kind, fallback) => {
    if (!params.has(name)) return fallback;
    const value = params.get(name) === 'all' ? '' : params.get(name);
    return known(kind, value) ? value : fallback;
  };
  const state = {
    service: read('service', 'service', preset),
    sector: read('industry', 'sector', ''),
    sort: params.get('sort') === 'az' ? 'az' : 'featured',
  };

  const writeUrl = () => {
    const next = new URLSearchParams(location.search);
    if (state.service === preset) next.delete('service'); else next.set('service', state.service || 'all');
    if (state.sector) next.set('industry', state.sector); else next.delete('industry');
    if (state.sort === 'az') next.set('sort', 'az'); else next.delete('sort');
    const query = next.toString();
    history.replaceState(history.state, '', location.pathname + (query ? '?' + query : '') + location.hash);
  };

  const render = () => {
    let shown = 0;
    for (const item of items) {
      const match = (!state.service || item.dataset.service.split(' ').includes(state.service))
        && (!state.sector || item.dataset.sector === state.sector);
      item.hidden = !match;
      if (match) shown += 1;
    }
    const ordered = [...items].sort(state.sort === 'az'
      ? (a, b) => a.dataset.name.localeCompare(b.dataset.name)
      : (a, b) => Number(a.dataset.order) - Number(b.dataset.order));
    for (const item of ordered) grid.append(item);
    for (const chip of chips) chip.setAttribute('aria-pressed', String(state[chip.dataset.pfFilter] === chip.dataset.pfValue));
    sort.value = state.sort;
    const scope = [label('service', state.service), label('sector', state.sector)].filter(Boolean).join(' · ');
    const strong = document.createElement('strong');
    strong.textContent = String(shown);
    count.replaceChildren('Showing ', strong, ` of ${total} ${total === 1 ? 'project' : 'projects'}${scope ? ' in ' + scope : ''}`);
    empty.hidden = shown !== 0;
    const filtered = Boolean(state.service || state.sector);
    for (const reset of resets) if (!empty.contains(reset)) reset.hidden = !filtered;
  };

  for (const chip of chips) {
    chip.addEventListener('click', () => {
      state[chip.dataset.pfFilter] = chip.dataset.pfValue;
      render();
      writeUrl();
    });
  }
  sort.addEventListener('change', () => {
    state.sort = sort.value === 'az' ? 'az' : 'featured';
    render();
    writeUrl();
  });
  for (const reset of resets) {
    reset.addEventListener('click', () => {
      state.service = '';
      state.sector = '';
      render();
      writeUrl();
      chips.find(c => c.dataset.pfFilter === 'service' && c.dataset.pfValue === '')?.focus();
    });
  }
  for (const node of root.querySelectorAll('noscript')) node.remove();
  toolbar.hidden = false;
  render();
  // On narrow screens chip rows scroll sideways; bring the active chips into view.
  for (const chip of chips) {
    const row = chip.parentElement;
    if (chip.getAttribute('aria-pressed') !== 'true') continue;
    const offset = chip.getBoundingClientRect().right - row.getBoundingClientRect().right;
    if (offset > -34) row.scrollLeft += offset + 40;
  }
})();
