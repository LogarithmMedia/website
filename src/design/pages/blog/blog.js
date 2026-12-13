(() => {
  const toc = document.querySelector('[data-blog-toc]');
  if (!toc) return;

  const details = toc.querySelector('details');
  if (details && window.matchMedia('(max-width: 1080px)').matches) {
    details.open = false;
  }

  const links = Array.from(toc.querySelectorAll('a[href^="#"]'));
  const targets = links
    .map((link) => {
      const id = link.getAttribute('href').slice(1);
      const heading = document.getElementById(id);
      return heading ? { link, heading } : null;
    })
    .filter(Boolean);

  if (!targets.length) return;

  function setActive(activeLink) {
    for (const { link } of targets) {
      if (link === activeLink) {
        link.setAttribute('aria-current', 'location');
      } else {
        link.removeAttribute('aria-current');
      }
    }
  }

  setActive(targets[0].link);

  if (!('IntersectionObserver' in window)) return;

  const visible = new Set();
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      const firstVisible = targets.find(({ heading }) => visible.has(heading));
      if (firstVisible) {
        setActive(firstVisible.link);
        return;
      }
      let current = targets[0];
      for (const item of targets) {
        if (item.heading.getBoundingClientRect().top <= 120) current = item;
      }
      setActive(current.link);
    },
    { rootMargin: '-20px 0px -65% 0px', threshold: 0 }
  );

  for (const { heading } of targets) observer.observe(heading);
})();
