(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  const key = 'lm-theme';
  let preference = 'system';
  try {
    const stored = localStorage.getItem(key);
    if (['light', 'dark', 'system'].includes(stored)) preference = stored;
  } catch {}
  let toggles = [];
  function apply() {
    const dark = preference === 'system' ? system.matches : preference === 'dark';
    root.dataset.theme = dark ? 'dark' : 'light';
    for (const toggle of toggles) toggle.setAttribute('aria-checked', String(dark));
  }
  apply();
  system.addEventListener('change', apply);
  document.addEventListener('DOMContentLoaded', () => {
    toggles = document.querySelectorAll('[data-theme-switch]');
    apply();
    for (const toggle of toggles) {
      toggle.hidden = false;
      toggle.addEventListener('click', () => {
        preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
        try { localStorage.setItem(key, preference); } catch {}
        apply();
      });
    }
  });
})();
