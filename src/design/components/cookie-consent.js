(() => {
  const key = "lm-cookie-consent-v1";
  const banner = document.getElementById("lm-cookie-banner");
  if (!banner) return;

  const settings = document.querySelector(".lm-cookie-settings");
  const accept = banner.querySelector(".lm-cookie-accept");
  const reject = banner.querySelector(".lm-cookie-reject");

  function choice() {
    try { return localStorage.getItem(key); } catch { return null; }
  }

  function setChoice(value) {
    try { localStorage.setItem(key, value); } catch {}
    banner.hidden = true;
    document.dispatchEvent(new CustomEvent("lm-cookie-consent-change", { detail: { marketing: value === "accepted" } }));
  }

  function openSettings() {
    banner.hidden = false;
    accept.focus();
  }

  accept.addEventListener("click", () => setChoice("accepted"));
  reject.addEventListener("click", () => setChoice("rejected"));
  settings?.addEventListener("click", openSettings);

  if (choice() === "accepted" || choice() === "rejected") banner.hidden = true;
  else banner.hidden = false;
})();
