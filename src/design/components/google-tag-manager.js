/* Load the existing Google Tag Manager container only after cookie acceptance. */
(() => {
  const container = 'GTM-544N2WZS';
  const granted = { analytics_storage: 'granted', ad_storage: 'granted', ad_user_data: 'granted', ad_personalization: 'granted' };
  const denied = { analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' };
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function(){ window.dataLayer.push(arguments); };
  window.gtag('consent', 'default', denied);
  let loaded = false;
  let leadQueued = false;

  function queueLead() {
    if (leadQueued || (new URLSearchParams(location.search).get('lead') !== '1' && !window.__lmLeadConversion)) return;
    window.dataLayer.push({ event: 'generate_lead' });
    leadQueued = true;
    if (location.search) history.replaceState(null, '', location.pathname);
  }

  function start() {
    window.gtag('consent', 'update', granted);
    if (loaded) { queueLead(); return; }
    loaded = true;
    window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
    queueLead();
    const script = document.createElement('script');
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtm.js?id=${container}`;
    document.head.appendChild(script);
  }

  function stop() { window.gtag('consent', 'update', denied); }

  try {
    if (localStorage.getItem('lm-cookie-consent-v1') === 'accepted') start();
  } catch {}
  document.addEventListener('lm-cookie-consent-change', event => {
    if (event.detail?.marketing) start();
    else stop();
  });
})();
