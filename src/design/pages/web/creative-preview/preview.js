const buttons = [...document.querySelectorAll('[data-variant]')];
const hero = document.querySelector('.hero-image');
const variantStatus = document.querySelector('#variant-status');
function selectVariant(button) {
  for (const item of buttons) item.setAttribute('aria-pressed', String(item === button));
  hero.src = button.dataset.src;
  hero.alt = button.dataset.alt;
  variantStatus.textContent = 'Variant ' + button.textContent;
}
for (const button of buttons) button.addEventListener('click', () => selectVariant(button));
const requested = new URLSearchParams(location.search).get('hero');
const selected = buttons.find(button => button.dataset.variant === requested);
if (selected) selectVariant(selected);
const form = document.querySelector('#preview-form');
const status = document.querySelector('#form-status');
const requiredFields = [document.querySelector('#name'), document.querySelector('#email')];
function validate(field) {
  const valid = field.validity.valid && field.value.trim().length > 0;
  field.setAttribute('aria-invalid', String(!valid));
  document.querySelector('#' + field.id + '-error').hidden = valid;
  return valid;
}
for (const field of requiredFields) field.addEventListener('input', () => {
  if (field.hasAttribute('aria-invalid')) validate(field);
});
form.addEventListener('submit', event => {
  event.preventDefault();
  const invalid = requiredFields.filter(field => !validate(field));
  if (invalid.length) {
    status.textContent = 'Check the required fields.';
    invalid[0].focus();
    return;
  }
  status.textContent = 'Preview complete. No enquiry was sent.';
});
