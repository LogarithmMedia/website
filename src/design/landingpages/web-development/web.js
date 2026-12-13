(() => {
  const root = document.body;
  const hero = document.querySelector('.web-hero');
  const motion = hero.querySelector('[data-web-motion]');
  const background = hero.querySelector('[data-hero-motion]');
  const preference = matchMedia('(prefers-reduced-motion: no-preference) and (forced-colors: none)');
  let enabled = true;
  const animations = new Map();
  const played = new WeakSet();
  const targets = [...document.querySelectorAll('[data-reveal]')];
  const allowed = () => enabled && preference.matches && !document.hidden;
  function cancelAll() {
    for (const animation of animations.values()) animation.cancel();
    animations.clear();
    targets.forEach(target => target.classList.remove('web-animated'));
  }
  function update() {
    root.dataset.motion = allowed() ? 'on' : 'off';
    motion.hidden = !preference.matches;
    motion.setAttribute('aria-pressed', String(!enabled));
    if (!allowed()) cancelAll();
  }
  function reveal(target) {
    if (!allowed() || played.has(target) || target.contains(document.activeElement)) return;
    played.add(target);
    target.classList.add('web-animated');
    if (!target.animate) return;
    const animation = target.animate([
      {transform:'translateY(18px)', opacity:.74},
      {transform:'none', opacity:1}
    ], {duration:720, easing:'cubic-bezier(.2,.7,.2,1)', id:'web-reveal'});
    animations.set(target, animation);
    animation.finished.catch(() => {}).finally(() => {
      if (animations.get(target) === animation) animations.delete(target);
    });
  }
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) if (entry.isIntersecting) reveal(entry.target);
    }, {threshold:.12});
    targets.forEach(target => observer.observe(target));
    preference.addEventListener('change', () => {
      update();
      if (allowed()) targets.forEach(target => {observer.unobserve(target);observer.observe(target);});
    });
  } else preference.addEventListener('change', update);
  motion.addEventListener('click', () => {
    enabled = !enabled;
    background.click();
    update();
  });
  document.addEventListener('visibilitychange', update);
  document.addEventListener('focusin', event => {
    for (const [target, animation] of animations) {
      if (target.contains(event.target)) animation.cancel();
    }
  });
  update();
  const summary = document.getElementById('project-summary');
  if (summary) document.querySelectorAll('input[name=project]').forEach(input => input.addEventListener('change', () => {
    summary.textContent = 'Selected: ' + input.value;
  }));
  document.querySelectorAll('.web-faq-list details').forEach(details => details.addEventListener('toggle', () => {
    const answer = details.querySelector('p');
    if (details.open && allowed() && answer.animate) {
      const animation = answer.animate([{opacity:.65,transform:'translateY(5px)'},{opacity:1,transform:'none'}],{duration:300,easing:'ease-out',id:'web-faq'});
      animations.set(answer,animation);
      animation.finished.catch(()=>{}).finally(()=>{if(animations.get(answer)===animation)animations.delete(answer);});
    }
  }));
})();
