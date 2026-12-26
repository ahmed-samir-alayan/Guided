// Onboarding tour for the bookings of meeting rooms
const steps = [
  { el: '.filter', text: 'Filter rooms by floor.' },
  { el: '.save', text: 'Press Save to keep your choice.', practice: true },
  { el: '#calendar-old', text: 'See the week here.' },
];
let index = 0;
export function startTour() {
  document.body.insertAdjacentHTML('beforeend', '<div class="tour-dim"></div><div class="tour-card" style="position:fixed"></div>');
  show();
}
function show() {
  const step = steps[index];
  const target = document.querySelector(step.el);
  const box = target.getBoundingClientRect();
  const card = document.querySelector('.tour-card');
  card.innerHTML = `<p>${step.text}</p>${step.practice ? '' : '<button id="tour-next">Next</button>'}`;
  card.style.left = box.right + 12 + 'px';
  card.style.top = box.top + 'px';
  if (step.practice) target.addEventListener('click', next);
  else document.querySelector('#tour-next').onclick = next;
  window.addEventListener('scroll', show);
}
function next() {
  index += 1;
  if (index === steps.length) document.querySelector('.tour-card').remove();
  else show();
}
