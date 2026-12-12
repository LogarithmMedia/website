(() => {
  const controls = document.querySelector('.content-inputs');
  const months = document.getElementById('plan-months');
  const primaryPerMonth = document.getElementById('plan-primary');
  const supportPerPiece = document.getElementById('plan-support');
  const monthsLabel = document.getElementById('plan-months-label');
  const primaryLabel = document.getElementById('plan-primary-label');
  const supportLabel = document.getElementById('plan-support-label');
  const primaryTotal = document.getElementById('primary-total');
  const supportTotal = document.getElementById('support-total');
  const plannedTotal = document.getElementById('planned-total');
  const status = document.querySelector('[data-content-status]');

  function renderSchedule() {
    const monthCount = months.valueAsNumber;
    const primaryCount = monthCount * primaryPerMonth.valueAsNumber;
    const supportCount = primaryCount * supportPerPiece.valueAsNumber;
    monthsLabel.textContent = monthCount === 1 ? '1 month' : monthCount + ' months';
    months.setAttribute('aria-valuetext', monthsLabel.textContent);
    primaryLabel.textContent = primaryPerMonth.value;
    supportLabel.textContent = supportPerPiece.value;
    primaryTotal.textContent = primaryCount;
    supportTotal.textContent = supportCount;
    plannedTotal.textContent = primaryCount + supportCount;
  }

  controls.addEventListener('input', renderSchedule);
  controls.addEventListener('change', () => {
    status.textContent = 'Planned pieces: ' + primaryTotal.textContent + ' primary, ' +
      supportTotal.textContent + ' supporting, ' + plannedTotal.textContent + ' total.';
  });
  renderSchedule();
  document.querySelector('.content-model-fallback').hidden = true;
  controls.hidden = false;
})();
