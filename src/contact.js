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
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !isContact(link) || link.target === '_blank' || link.hasAttribute('download')) return;
    if (dialog.open) return;
    event.preventDefault();
    opener = link;
    dialog.showModal();
  });
  // The close button uses Invoker Commands (commandfor/command="close"). Older browsers load the polyfill on demand.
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
