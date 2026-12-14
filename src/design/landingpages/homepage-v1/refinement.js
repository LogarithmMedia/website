(() => {
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  for (const rail of document.querySelectorAll('[data-home-rail]')) {
    const viewport = rail.querySelector('[data-rail-viewport]');
    const cards = [...viewport.children];
    const tabs = [...rail.querySelectorAll('[data-rail-index]')];
    const previous = rail.querySelector('[data-rail-prev]');
    const next = rail.querySelector('[data-rail-next]');
    const stage = rail.closest('.framework-layout') || rail;
    const scrollDriven = Boolean(rail.closest('#challenges, #segments, #framework, #process'));
    const track = document.createElement('div');
    track.className = 'rail-scroll-track';
    stage.before(track);
    track.append(stage);
    stage.classList.add('rail-scroll-stage');
    viewport.style.setProperty('--rail-count', cards.length);
    let selected = 0, programmatic = false, settleTimer, frame = 0, distance = 0, stageTop = 0;
    const maxScroll = () => Math.max(0, viewport.scrollWidth - viewport.clientWidth);
    const offset = index => Math.min(maxScroll(), cards[index].offsetLeft - cards[0].offsetLeft);
    const clamp = index => Math.max(0, Math.min(cards.length - 1, index));
    function render(index) {
      selected = index;
      tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
      cards.forEach((card, i) => {
        card.toggleAttribute('data-rail-active', i === index);
        card.inert = i !== index;
      });
      const tab = tabs[index], tabBar = tab.parentElement;
      if (tabBar.scrollWidth > tabBar.clientWidth) {
        const left = tab.offsetLeft - tabs[0].offsetLeft;
        if (left < tabBar.scrollLeft || left + tab.offsetWidth > tabBar.scrollLeft + tabBar.clientWidth) tabBar.scrollLeft = left;
      }
      previous.disabled = index === 0;
      next.disabled = index === cards.length - 1;
      rail.style.setProperty('--rail-progress', `${(index + 1) / cards.length * 100}%`);
    }
    function show(index) {
      programmatic = true;
      clearTimeout(settleTimer);
      render(index);
      viewport.scrollTo({left: offset(index), behavior: 'instant'});
      settleTimer = setTimeout(() => { programmatic = false; }, 120);
    }
    function syncPage() {
      frame = 0;
      if (!track.classList.contains('is-scroll')) return;
      const progress = Math.max(0, Math.min(1, (stageTop - track.getBoundingClientRect().top) / distance));
      const index = Math.round(progress * (cards.length - 1));
      if (index !== selected) show(index);
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(syncPage);
    }
    function choose(index) {
      const target = clamp(index);
      show(target);
      if (track.classList.contains('is-scroll')) {
        const start = track.getBoundingClientRect().top + scrollY - stageTop;
        window.scrollTo({top: start + distance * target / (cards.length - 1), behavior: 'instant'});
      }
    }
    function update() {
      if (programmatic) return;
      const left = viewport.scrollLeft;
      let nearest = selected;
      for (let i = 0; i < cards.length; i++) {
        if (Math.abs(offset(i) - left) < Math.abs(offset(nearest) - left)) nearest = i;
      }
      if (nearest !== selected) choose(nearest);
    }
    function measure() {
      stageTop = (document.querySelector('.site-header')?.offsetHeight || 0) + 16;
      const height = stage.getBoundingClientRect().height;
      const enabled = scrollDriven && !motion.matches && document.body.dataset.motion !== 'off' && innerWidth >= 761 && innerHeight >= 650 && height + stageTop + 16 <= innerHeight;
      track.classList.toggle('is-scroll', enabled);
      if (enabled) {
        distance = (cards.length - 1) * Math.max(220, innerHeight * .42);
        track.style.setProperty('--rail-top', stageTop + 'px');
        track.style.setProperty('--rail-height', height + 'px');
        track.style.setProperty('--rail-distance', distance + 'px');
        schedule();
      }
    }
    tabs.forEach((tab, index) => tab.addEventListener('click', () => choose(index)));
    previous.addEventListener('click', () => choose(selected - 1));
    next.addEventListener('click', () => choose(selected + 1));
    viewport.addEventListener('scroll', update, {passive: true});
    viewport.addEventListener('keydown', event => {
      if (event.target !== viewport) return;
      const targets = {ArrowLeft: selected - 1, ArrowRight: selected + 1, Home: 0, End: cards.length - 1};
      if (!(event.key in targets)) return;
      event.preventDefault();
      choose(targets[event.key]);
    });
    rail.classList.add('is-enhanced');
    rail.querySelector('.rail-controls').hidden = false;
    viewport.tabIndex = 0;
    viewport.setAttribute('aria-label', rail.querySelector('nav').getAttribute('aria-label'));
    show(0);
    window.addEventListener('scroll', schedule, {passive: true});
    window.addEventListener('resize', () => { show(selected); measure(); });
    motion.addEventListener('change', measure);
    new MutationObserver(measure).observe(document.body, {attributes: true, attributeFilter: ['data-motion']});
    new ResizeObserver(measure).observe(stage);
    measure();
  }
})();
