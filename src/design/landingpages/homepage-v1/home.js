document.documentElement.classList.add('js');
const menu = document.querySelector('.menu-toggle');
const navigation = document.querySelector('#navigation');
menu.addEventListener('click', () => {
  const open = menu.getAttribute('aria-expanded') !== 'true';
  menu.setAttribute('aria-expanded', String(open));
  navigation.classList.toggle('is-open', open);
});
navigation.addEventListener('click', event => {
  if (event.target.closest('a') && menu.getAttribute('aria-expanded') === 'true') {
    menu.setAttribute('aria-expanded', 'false');
    navigation.classList.remove('is-open');
  }
});
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  const mega = document.querySelector('.mega');
  if (mega.open) {
    mega.open = false;
    mega.querySelector('summary').focus();
  } else if (menu.getAttribute('aria-expanded') === 'true') {
    menu.setAttribute('aria-expanded', 'false');
    navigation.classList.remove('is-open');
    menu.focus();
  }
});
const visualSelector = document.querySelector('#hero-visual');
const visual = document.querySelector('.web-main-art');
const story = document.querySelector('#hero-story');
const storyTitles = {founders:'Building businesses together',website:'Designing better digital experiences',marketing:'Finding the right customers',research:'Turning insights into decisions'};
visualSelector.addEventListener('change', () => {
  const item = homeHeroVisuals[visualSelector.value];
  if (!item) return;
  visual.src = item.src;
  visual.alt = item.alt;
  visual.width = item.width;
  visual.height = item.height;
  story.textContent = storyTitles[visualSelector.value];
});
const track = document.querySelector('.service-track');
const stage = document.querySelector('.service-stage');
const buttons = [...stage.querySelectorAll('[data-service-tab]')];
const panels = [...stage.querySelectorAll('.flagship')];
const preference = matchMedia('(prefers-reduced-motion: no-preference) and (forced-colors: none)');
let active = -1, scrolling = false, stageTop = 0, distance = 0, frame = 0, animation;
function select(index, animate = false) {
  if (index === active) return;
  if (active >= 0 && panels[active].contains(document.activeElement)) buttons[index].focus({preventScroll:true});
  active = index;
  animation?.cancel();
  buttons.forEach((button,i) => button.setAttribute('aria-pressed',String(i === index)));
  panels.forEach((panel,i) => {panel.hidden = i !== index; panel.inert = i !== index;});
  stage.querySelector('.stage-count').textContent = String(index+1).padStart(2,'0') + ' / 04';
  if (animate && preference.matches && document.body.dataset.motion !== 'off') animation = panels[index].animate([{opacity:.4,transform:'translateY(7px)'},{opacity:1,transform:'none'}],{duration:220});
}
function update() {
  if (!scrolling) return;
  const progress = Math.max(0,Math.min(1,(stageTop-track.getBoundingClientRect().top)/distance));
  track.style.setProperty('--stage-progress',progress);
  select(Math.round(progress*(panels.length-1)),true);
}
function measure() {
  scrolling = false;
  track.classList.remove('is-scroll');
  if (!preference.matches || document.body.dataset.motion === 'off' || innerWidth < 761 || innerHeight < 650) return;
  track.classList.add('is-scroll');
  const height = stage.offsetHeight;
  const header = document.querySelector('.site-header').offsetHeight;
  stageTop = header + 20;
  if (height > innerHeight-stageTop-20) {
    track.classList.remove('is-scroll');
    return;
  }
  distance = Math.round(Math.max(220, innerHeight*.42)*(panels.length-1));
  track.style.setProperty('--stage-top',stageTop+'px');
  track.style.setProperty('--stage-height',height+'px');
  track.style.setProperty('--stage-distance',distance+'px');
  scrolling = true;
  update();
}
buttons.forEach((button,index) => button.addEventListener('click', () => {
  if (scrolling) {
    const start = track.getBoundingClientRect().top + scrollY - stageTop;
    scrollTo({top:start+distance*index/(panels.length-1),behavior:'instant'});
    update();
  } else select(index,true);
}));
select(0);
stage.dataset.enhanced = '';
addEventListener('scroll', () => {
  if (!scrolling || frame) return;
  frame=requestAnimationFrame(()=>{frame=0;update();});
},{passive:true});
addEventListener('resize',measure);
preference.addEventListener('change',measure);
document.fonts?.ready.then(measure);
measure();
