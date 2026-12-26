/* Meta Pixel base code for Pixel ID 1895993994621480. Load after consent only. */
(() => {
  let initialized = false;

  function startPixel() {
    if (initialized) {
      window.fbq?.('consent', 'grant');
      return;
    }
    initialized = true;
    !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?
    n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;
    n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;
    t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)
    }(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
    window.fbq('consent','grant');
    window.fbq('init','1895993994621480');
    window.fbq('track','PageView');
    if (new URLSearchParams(location.search).get('lead') === '1') {
      window.__lmLeadConversion = true;
      window.fbq('track','Lead');
      history.replaceState(null,'',location.pathname);
    }
  }

  function stopPixel() {
    if (initialized) window.fbq?.('consent', 'revoke');
  }

  try {
    if (localStorage.getItem('lm-cookie-consent-v1') === 'accepted') startPixel();
  } catch {}
  document.addEventListener('lm-cookie-consent-change', event => {
    if (event.detail?.marketing) startPixel();
    else stopPixel();
  });
})();
