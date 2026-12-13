/* LM-COMP-009 — quick contact buttons: reveal after a short scroll, and step aside while a form, a
   slider/marquee control or the footer's social links passes through the corner they occupy. Dialog and mobile-menu states are pure CSS. */
(() => {
  const fab = document.querySelector('[data-contact-fab]');
  if (!fab) return;
  const avoid = document.querySelectorAll('main form, .web-slide-controls, .lm-hero-dots, .web-dots, .lm-service-band, .lm-site-footer-socials');
  const under = new Set();
  let observer, frame = 0;
  const update = () => {
    frame = 0;
    const scrollable = document.documentElement.scrollHeight - innerHeight > 320;
    const revealed = !scrollable || scrollY > 160;
    fab.toggleAttribute('data-away', !revealed || under.size > 0);
  };
  const schedule = () => { if (!frame) frame = requestAnimationFrame(update); };
  const watch = () => {
    observer?.disconnect();
    under.clear();
    if (!avoid.length || !('IntersectionObserver' in window)) return;
    // Observe only the strip at the bottom of the viewport that the buttons cover.
    const zone = Math.max(56, Math.ceil(innerHeight - fab.getBoundingClientRect().top) + 8);
    observer = new IntersectionObserver(entries => {
      for (const entry of entries) entry.isIntersecting ? under.add(entry.target) : under.delete(entry.target);
      schedule();
    }, {rootMargin: `-${Math.max(0, innerHeight - zone)}px 0px 0px 0px`});
    for (const element of avoid) observer.observe(element);
  };
  let resizeTimer = 0;
  addEventListener('scroll', schedule, {passive: true});
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { watch(); schedule(); }, 150); });
  update();
  watch();
  fab.dataset.ready = '';
})();
