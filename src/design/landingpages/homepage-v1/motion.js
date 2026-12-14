(() => {
  const root = document.body;
  const hero = document.querySelector('.hero-home');
  const background = hero.querySelector('[data-hero-motion]');
  const pageToggle = document.querySelector('[data-page-motion]');
  const heroToggle = hero.querySelector('[data-home-motion]');
  const band = document.querySelector('[data-service-band]');
  const bandToggle = band.querySelector('[data-band-toggle]');
  const preference = matchMedia('(prefers-reduced-motion: no-preference) and (forced-colors: none)');
  let enabled = true;
  let restoreBand = false;
  const animations = new Map();
  const played = new WeakSet();
  const allowed = () => enabled && preference.matches && !document.hidden;
  const targets = [...document.querySelectorAll('.section-heading,.proof-strip,.story-row,.service-stage,.subheading,.stack-card .service-copy,.feature-work,.work-pair article,.framework-art,.framework-layout li,.difference-layout>img,.difference-list article,.process-list li,.team-list article,.review-card,.insight-list article,.faq-list details,.contact-block>div,.contact-audit')];

  function cancelAll() {
    for (const animation of animations.values()) animation.cancel();
    animations.clear();
  }
  function sync() {
    root.dataset.motion = allowed() ? 'on' : 'off';
    pageToggle.hidden = !preference.matches;
    pageToggle.textContent = enabled ? 'Pause motion' : 'Resume motion';
    pageToggle.setAttribute('aria-pressed', String(!enabled));
    heroToggle.hidden = !preference.matches;
    heroToggle.textContent = pageToggle.textContent;
    heroToggle.setAttribute('aria-pressed', String(!enabled));
    if (!allowed()) cancelAll();
  }
  function animate(target, keyframes, options) {
    if (!allowed() || !target.animate || target.contains(document.activeElement)) return;
    animations.get(target)?.cancel();
    const animation = target.animate(keyframes, options);
    animations.set(target, animation);
    animation.finished.catch(() => {}).finally(() => {
      if (animations.get(target) === animation) animations.delete(target);
    });
  }
  function reveal(target) {
    if (played.has(target) || !allowed() || target.contains(document.activeElement)) return;
    played.add(target);
    const siblings = target.parentElement.children;
    const index = Math.min(4, [...siblings].indexOf(target));
    animate(target, [
      {opacity:.38, transform:'translateY(22px)'},
      {opacity:1, transform:'none'}
    ], {duration:620, delay:index * 65, easing:'cubic-bezier(.2,.7,.2,1)', fill:'backwards'});
  }
  const revealObserver = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) reveal(entry.target);
  }, {threshold:.10});
  targets.forEach(target => revealObserver.observe(target));

  const activeObserver = new IntersectionObserver(entries => {
    entries.forEach(entry => entry.target.classList.toggle('is-visible',entry.isIntersecting));
  }, {threshold:.12});
  document.querySelectorAll('.service-art,.framework-art').forEach(target => activeObserver.observe(target));

  background.addEventListener('click', () => {
    enabled = !enabled;
    if (!enabled) {
      restoreBand = band.hasAttribute('data-moving');
      if (restoreBand) bandToggle.click();
    } else if (restoreBand && !band.hasAttribute('data-moving')) {
      bandToggle.click();
    }
    sync();
    measure();
  });
  pageToggle.addEventListener('click', () => background.click());
  heroToggle.addEventListener('click', () => background.click());
  preference.addEventListener('change', sync);
  document.addEventListener('visibilitychange', sync);
  document.addEventListener('focusin', event => {
    for (const [target, animation] of animations) {
      if (target.contains(event.target)) animation.cancel();
    }
  });
  document.querySelectorAll('[data-reactive]').forEach(target => {
    target.addEventListener('pointermove', event => {
      if (!allowed() || event.pointerType === 'touch') return;
      const rect = target.getBoundingClientRect();
      target.style.setProperty('--spot-x', ((event.clientX - rect.left) / rect.width * 100) + '%');
      target.style.setProperty('--spot-y', ((event.clientY - rect.top) / rect.height * 100) + '%');
    });
    target.addEventListener('pointerleave', () => {
      target.style.removeProperty('--spot-x');
      target.style.removeProperty('--spot-y');
    });
  });
  visualSelector.addEventListener('change', () => {
    animate(visual, [{opacity:.45,transform:'scale(.97)'},{opacity:1,transform:'none'}], {duration:400,easing:'ease-out'});
  });
  document.querySelectorAll('.faq-list details').forEach(detail => {
    detail.addEventListener('toggle', () => {
      if (detail.open) animate(detail.querySelector('p'),[{opacity:.4,transform:'translateY(-5px)'},{opacity:1,transform:'none'}],{duration:240,easing:'ease-out'});
    });
  });

  sync();
})();
