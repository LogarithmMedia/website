(() => {
  const dialog = document.getElementById('contact-dialog');
  if (!dialog || typeof dialog.showModal !== 'function') return;
  const isContact = link => {
    if (!link) return false;
    const url = new URL(link.href, location.href);
    return url.origin === location.origin && url.pathname.endsWith('/contact-us/') && url.hash === '#contact-form';
  };
  for (const link of document.querySelectorAll('a[href]')) {
    if (isContact(link)) link.setAttribute('aria-haspopup', 'dialog');
  }
  let opener;
  let packageNote = dialog.querySelector('[data-contact-package-note]');
  const applyContext = trigger => {
    const pkg = trigger?.dataset?.contactPackage?.trim() || '';
    const services = new Set(
      (trigger?.dataset?.contactServices || '')
        .split(',')
        .map(s => s.trim())
        .filter(Boolean)
    );
    if (!packageNote && pkg) {
      const headCopy = dialog.querySelector('.production-dialog-head > div');
      if (headCopy) {
        packageNote = document.createElement('p');
        packageNote.className = 'production-dialog-package';
        packageNote.setAttribute('data-contact-package-note', '');
        headCopy.appendChild(packageNote);
      }
    }
    if (packageNote) {
      if (pkg) {
        packageNote.textContent = 'Selected: ' + pkg;
        packageNote.hidden = false;
      } else {
        packageNote.textContent = '';
        packageNote.hidden = true;
      }
    }
    for (const field of dialog.querySelectorAll('input[name="service"]')) {
      field.checked = services.size ? services.has(field.value) : field.defaultChecked;
    }
  };
  dialog.addEventListener('command', event => {
    if (event.command === 'show-modal' && event.source) {
      opener = event.source;
      applyContext(event.source);
    }
  });
  document.addEventListener('click', event => {
    const invoker = event.target.closest('button[commandfor="contact-dialog"][command]');
    if (invoker && !event.defaultPrevented) {
      const cmd = invoker.getAttribute('command').toLowerCase();
      if (cmd === 'show-modal' && !dialog.open && !('commandForElement' in HTMLButtonElement.prototype)) {
        opener = invoker;
        applyContext(invoker);
        dialog.showModal();
      } else if (cmd === 'close' && dialog.open && !('commandForElement' in HTMLButtonElement.prototype)) {
        dialog.close();
      }
      return;
    }
    const link = event.target.closest('a[href]');
    if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !isContact(link) || link.target === '_blank' || link.hasAttribute('download')) return;
    if (dialog.open) return;
    event.preventDefault();
    opener = link;
    applyContext(link);
    dialog.showModal();
  });
  // Invoker Commands (commandfor/command="show-modal"|"close"). Older browsers load the polyfill on demand.
  if (!('commandForElement' in HTMLButtonElement.prototype)) {
    import('/assets/vendor/invokers-polyfill.js').then(polyfill => polyfill.apply()).catch(() => {});
  }
  dialog.addEventListener('close', () => {
    if (opener?.isConnected) opener.focus({preventScroll: true});
    opener = null;
  });
  // The static review uses inert form containers, with reset still available.
  for (const button of document.querySelectorAll('[data-preview-reset]')) {
    button.addEventListener('click', () => {
      for (const field of button.closest('.production-consultation').querySelectorAll('input')) {
        if (field.type === 'checkbox') field.checked = field.defaultChecked;
        else field.value = field.defaultValue;
      }
    });
  }
})();
