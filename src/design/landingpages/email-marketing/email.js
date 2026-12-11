(() => {
  const controls = document.querySelector('.email-inputs');
  const delivered = document.getElementById('delivered');
  const clickRate = document.getElementById('click-rate');
  const actionRate = document.getElementById('action-rate');
  const deliveredLabel = document.getElementById('delivered-label');
  const clickRateLabel = document.getElementById('click-rate-label');
  const actionRateLabel = document.getElementById('action-rate-label');
  const clicksOutput = document.getElementById('email-clicks');
  const conversionsOutput = document.getElementById('email-conversions');
  const status = document.querySelector('[data-email-status]');
  const number = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 });

  function updateEstimates() {
    const clicks = delivered.valueAsNumber * clickRate.valueAsNumber / 100;
    const conversions = clicks * actionRate.valueAsNumber / 100;
    deliveredLabel.textContent = number.format(delivered.valueAsNumber);
    clickRateLabel.textContent = clickRate.value + '%';
    actionRateLabel.textContent = actionRate.value + '%';
    delivered.setAttribute('aria-valuetext', deliveredLabel.textContent + ' delivered emails');
    clickRate.setAttribute('aria-valuetext', clickRate.value + ' percent');
    actionRate.setAttribute('aria-valuetext', actionRate.value + ' percent');
    clicksOutput.textContent = number.format(clicks);
    conversionsOutput.textContent = number.format(conversions);
  }

  controls.addEventListener('input', updateEstimates);
  controls.addEventListener('change', () => {
    status.textContent = 'Illustrative estimates: ' + clicksOutput.textContent +
      ' clicks and ' + conversionsOutput.textContent + ' conversions.';
  });
  updateEstimates();
  document.querySelector('.email-model-fallback').hidden = true;
  controls.hidden = false;
})();
