(() => {
  const inputs = document.querySelector('.ppc-inputs');
  const spend = document.querySelector('#ppc-spend');
  const cpc = document.querySelector('#ppc-cpc');
  const rate = document.querySelector('#ppc-rate');
  const spendValue = document.querySelector('#spend-value');
  const cpcValue = document.querySelector('#cpc-value');
  const rateValue = document.querySelector('#rate-value');
  const clicksValue = document.querySelector('#clicks-value');
  const conversionsValue = document.querySelector('#conversions-value');
  const costValue = document.querySelector('#cost-value');
  const modelStatus = document.querySelector('[data-model-status]');
  const rupees = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 });
  const approximate = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 });

  function updateModel() {
    const clicks = spend.valueAsNumber / cpc.valueAsNumber;
    const conversionRate = rate.valueAsNumber / 100;
    spendValue.textContent = rupees.format(spend.valueAsNumber);
    cpcValue.textContent = rupees.format(cpc.valueAsNumber);
    rateValue.textContent = rate.value + '%';
    spend.setAttribute('aria-valuetext', spend.value + ' rupees');
    cpc.setAttribute('aria-valuetext', cpc.value + ' rupees');
    rate.setAttribute('aria-valuetext', rate.value + ' percent');
    clicksValue.textContent = approximate.format(clicks);
    conversionsValue.textContent = approximate.format(clicks * conversionRate);
    costValue.textContent = rupees.format(cpc.valueAsNumber / conversionRate);
  }

  inputs.addEventListener('input', updateModel);
  inputs.addEventListener('change', () => {
    modelStatus.textContent = 'Illustrative estimates: ' + clicksValue.textContent + ' clicks and ' +
      conversionsValue.textContent + ' conversions per day, at ' + costValue.textContent + ' per conversion.';
  });
  updateModel();
  document.querySelector(".ppc-model-fallback").hidden = true;
  inputs.hidden = false;
})();
