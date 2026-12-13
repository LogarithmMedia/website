(() => {
  const band = document.querySelector('[data-service-band]');
  if (!band) return;
  const toggle = band.querySelector('[data-band-toggle]');
  const list = band.querySelector('[data-band-list]');
  const copy = list.cloneNode(true);
  copy.removeAttribute('data-band-list');
  copy.setAttribute('data-band-copy', '');
  copy.setAttribute('aria-hidden', 'true');
  list.after(copy);

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const forced = matchMedia('(forced-colors: active)');
  const unavailable = () => reduced.matches || forced.matches;
  // The toggle is an icon button with a fixed accessible name; aria-pressed="true" means the list is paused.
  let userPaused = false;
  function setMoving(moving) {
    const active = moving && !unavailable();
    band.toggleAttribute('data-moving', active);
    toggle.setAttribute('aria-pressed', String(!active));
    toggle.hidden = unavailable();
  }
  toggle.addEventListener('click', () => {
    userPaused = band.hasAttribute('data-moving');
    setMoving(!userPaused);
  });
  band.addEventListener('pointerup', event => {
    if (event.pointerType === 'touch' && !event.target.closest('button') && !unavailable()) toggle.click();
  });
  reduced.addEventListener('change', () => setMoving(!userPaused));
  forced.addEventListener('change', () => setMoving(!userPaused));
  // Follow the page-wide motion preference (the hero pause control sets data-motion on <body>).
  new MutationObserver(() => setMoving(document.body.dataset.motion !== 'off' && !userPaused))
    .observe(document.body, {attributes: true, attributeFilter: ['data-motion']});
  setMoving(document.body.dataset.motion !== 'off');
})();