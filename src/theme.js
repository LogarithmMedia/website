(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  const key = 'lm-theme';
  let preference = 'system';
  try {
    const stored = localStorage.getItem(key);
    if (['light', 'dark', 'system'].includes(stored)) preference = stored;
  } catch {}
  let toggle;
  function apply() {
    const dark = preference === 'system' ? system.matches : preference === 'dark';
    root.dataset.theme = dark ? 'dark' : 'light';
    if (toggle) toggle.setAttribute('aria-checked', String(dark));
  }
  apply();
  system.addEventListener('change', apply);
  document.addEventListener('DOMContentLoaded', () => {
    toggle = document.querySelector('[data-theme-switch]');
    if (!toggle) return;
    apply();
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
      preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(key, preference); } catch {}
      apply();
    });
  });
})();
