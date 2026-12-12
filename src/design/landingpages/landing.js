(() => {
  const select = document.getElementById('hero-direction');
  const data = document.getElementById('hero-data');
  if (select && data) {
    const directions = JSON.parse(data.textContent);
    const artwork = document.querySelector('.hero-art');
    const title = document.getElementById('visual-title');
    const description = document.getElementById('visual-desc');
    const counter = document.querySelector('.float-top .mono:last-child');
    function update(direction) {
      if (!Object.hasOwn(directions, direction)) return;
      const choice = directions[direction];
      artwork.src = choice.src;
      artwork.alt = choice.alt;
      title.textContent = choice.label;
      description.textContent = choice.description;
      counter.textContent = String(Object.keys(directions).indexOf(direction)+1).padStart(2,'0') + ' / 04';
      select.value = direction;
    }
    const requested = new URL(location.href).searchParams.get('hero');
    if (requested) update(requested);
    select.addEventListener('change', () => {
      update(select.value);
      const url = new URL(location.href);
      if (select.value === 'storefront') url.searchParams.delete('hero');
      else url.searchParams.set('hero', select.value);
      history.replaceState(null, '', url);
    });
  }
  const project = document.getElementById('project-summary');
  if (project) document.querySelectorAll('input[name=project]').forEach(input => {
    input.addEventListener('change', () => { project.textContent = 'Selected: ' + input.value; });
  });
})();
