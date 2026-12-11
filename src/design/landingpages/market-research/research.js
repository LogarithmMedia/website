(() => {
  const controls = document.querySelector('.research-inputs');
  const target = document.getElementById('survey-target');
  const startRate = document.getElementById('survey-start-rate');
  const completionRate = document.getElementById('survey-completion-rate');
  const targetLabel = document.getElementById('survey-target-label');
  const startLabel = document.getElementById('survey-start-label');
  const completionLabel = document.getElementById('survey-completion-label');
  const startsOutput = document.getElementById('survey-starts');
  const invitesOutput = document.getElementById('survey-invites');
  const status = document.querySelector('[data-research-status]');
  const number = new Intl.NumberFormat('en-IN');

  function updateOutreach() {
    const starts = Math.ceil(target.valueAsNumber * 100 / completionRate.valueAsNumber);
    const invitations = Math.ceil(starts * 100 / startRate.valueAsNumber);
    targetLabel.textContent = number.format(target.valueAsNumber);
    startLabel.textContent = startRate.value + '%';
    completionLabel.textContent = completionRate.value + '%';
    startRate.setAttribute('aria-valuetext', startRate.value + ' percent');
    completionRate.setAttribute('aria-valuetext', completionRate.value + ' percent');
    startsOutput.textContent = number.format(starts);
    invitesOutput.textContent = number.format(invitations);
  }

  controls.addEventListener('input', updateOutreach);
  controls.addEventListener('change', () => {
    status.textContent = 'Estimated outreach: ' + startsOutput.textContent +
      ' survey starts and ' + invitesOutput.textContent + ' invitations.';
  });
  updateOutreach();
  document.querySelector('.research-model-fallback').hidden = true;
  controls.hidden = false;
})();
