// Hero slider for the landing-page "browser" card (WAI-ARIA APG auto-rotating carousel pattern).
// Driven entirely by markup: [data-hero-slider] holds [data-hero-slide] ×n (role=group, aria-roledescription=slide)
// inside [data-hero-slides], with matching [data-hero-caption] and [data-hero-dot] ×n in the bottom strip and an
// optional pause button ([data-web-motion], owned by web.js, which also pauses the page's other motion).
// Rotation follows body[data-motion]: it never auto-advances under reduced motion or forced colours, while the
// user has paused motion, while the tab is hidden, or while the card is off screen, hovered or keyboard-focused.
// The current indicator's CSS fill animation times each slide; its animationend advances to the next one.
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const forced = matchMedia('(forced-colors: active)');
  const motionAllowed = () => {
    const state = document.body.dataset.motion;
    if (state) return state === 'on';
    return !reduced.matches && !forced.matches && !document.hidden;
  };

  function init(root) {
    const slides = [...root.querySelectorAll('[data-hero-slide]')];
    const captions = [...root.querySelectorAll('[data-hero-caption]')];
    const dots = [...root.querySelectorAll('[data-hero-dot]')];
    const region = root.querySelector('[data-hero-slides]');
    const controls = root.querySelector('[data-hero-controls]');
    const toggle = root.querySelector('[data-web-motion]');
    if (slides.length < 2 || dots.length !== slides.length || !region) return;

    let index = Math.max(0, slides.findIndex(slide => slide.classList.contains('is-active')));
    let request = 0;
    let hovered = false;
    let focused = false;
    let onScreen = true;

    // Reveal a slide for loading (it stays invisible until it is the active one) and wait until it can paint.
    function prepare(slide) {
      if (!slide) return Promise.resolve();
      slide.hidden = false;
      const img = slide.querySelector('img');
      if (!img) return Promise.resolve();
      if (img.loading === 'lazy') img.loading = 'eager';
      return img.decode ? img.decode().catch(() => {}) : Promise.resolve();
    }

    function sync() {
      const autoplay = motionAllowed();
      const playing = autoplay && !hovered && !focused && onScreen;
      root.toggleAttribute('data-autoplay', autoplay);
      root.toggleAttribute('data-playing', playing);
      // Announce slide changes only when they are not happening automatically.
      region.setAttribute('aria-live', playing ? 'off' : 'polite');
    }

    async function show(next) {
      next = (next + slides.length) % slides.length;
      if (next === index) return;
      const ticket = ++request;
      await prepare(slides[next]);
      if (ticket !== request) return;
      [slides, captions].forEach(list => list.forEach((item, i) => {
        if (!item) return;
        if (i === next) item.hidden = false;
        item.classList.toggle('is-active', i === next);
      }));
      dots.forEach((dot, i) => dot.setAttribute('aria-current', String(i === next)));
      index = next;
      prepare(slides[(next + 1) % slides.length]);
    }

    dots.forEach((dot, i) => dot.addEventListener('click', () => show(i)));
    root.addEventListener('animationend', event => {
      if (event.animationName === 'lm-hero-slide-progress' && root.hasAttribute('data-playing')) show(index + 1);
    });
    root.addEventListener('pointerenter', event => { if (event.pointerType === 'mouse') { hovered = true; sync(); } });
    root.addEventListener('pointerleave', event => { if (event.pointerType === 'mouse') { hovered = false; sync(); } });
    // Keyboard focus inside the carousel stops rotation; the pause button itself is exempt so "play" takes effect.
    root.addEventListener('focusin', event => {
      focused = event.target !== toggle && event.target.matches(':focus-visible');
      sync();
    });
    root.addEventListener('focusout', event => {
      if (!root.contains(event.relatedTarget)) { focused = false; sync(); }
    });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(entries => {
        onScreen = entries[entries.length - 1].isIntersecting;
        sync();
      }).observe(root);
    }
    new MutationObserver(sync).observe(document.body, {attributes: true, attributeFilter: ['data-motion']});
    [reduced, forced].forEach(query => query.addEventListener('change', sync));
    document.addEventListener('visibilitychange', sync);

    // Captions for every slide share one grid cell, so the strip keeps the height of the longest one.
    captions.forEach(caption => { caption.hidden = false; });
    root.classList.add('is-enhanced');
    if (controls) controls.hidden = false;
    sync();
    // Preload the next visual once the page has finished loading, so it never competes with the first paint.
    const preload = () => prepare(slides[(index + 1) % slides.length]);
    if (document.readyState === 'complete') preload();
    else addEventListener('load', preload, {once: true});
  }

  document.querySelectorAll('[data-hero-slider]').forEach(init);
})();
