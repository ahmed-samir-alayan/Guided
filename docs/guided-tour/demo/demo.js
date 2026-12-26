import { strings } from './strings.js';
import { createTours } from './tours.js';
import { createChecklist, createHint, createNews, createNudge, createQuiet } from '../../../skills/guided-tour/assets/guided-extras.js';

const $ = (selector) => document.querySelector(selector);
const bus = new EventTarget(); // the app's own save events
const STATIONS = ['bridge', 'ferry', 'reeds'];
const facts = JSON.parse(localStorage.getItem('river') || '{}'); // what this volunteer really did
const note = (key) => { facts[key] = true; localStorage.setItem('river', JSON.stringify(facts)); list?.refresh(); };
let list = null;
const state = {
  lang: new URLSearchParams(location.search).get('lang') === 'ar' ? 'ar' : 'en',
  station: 'all',
  rows: Array.from({ length: 14 }, (_, i) => ({ day: i + 1, station: STATIONS[i % 3], ph: (6.8 + ((i * 7) % 11) / 10).toFixed(1) })),
};
const t = () => strings[state.lang];

function render() {
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  $('#lang').textContent = state.lang === 'ar' ? 'English' : 'العربية';
  $('#lang').lang = state.lang === 'ar' ? 'en' : 'ar';
  document.querySelectorAll('[data-t]').forEach((el) => { el.textContent = t()[el.dataset.t]; });
  $('.stations').setAttribute('aria-label', t().stations);
  $('.stations').replaceChildren(...['all', ...STATIONS].map((key) => {
    const button = Object.assign(document.createElement('button'), { type: 'button', textContent: t()[key] });
    button.setAttribute('aria-pressed', String(state.station === key));
    button.onclick = () => { state.station = key; render(); };
    return button;
  }));
  const chosen = $('select').value || 'bridge';
  $('select').replaceChildren(...STATIONS.map((key) => new Option(t()[key], key, false, key === chosen)));
  renderRows();
}

function renderRows() {
  const days = new Intl.DateTimeFormat(state.lang, { day: 'numeric', month: 'short', numberingSystem: 'latn' });
  $('#rows').replaceChildren(...state.rows.filter((r) => state.station === 'all' || r.station === state.station).map((row) => {
    const tr = document.createElement('tr');
    if (row.isNew) { tr.className = 'new'; tr.dataset.tour = 'new-row'; }
    const day = row.isNew ? t().today : days.format(new Date(2026, 4, 20 - row.day));
    for (const [text, name] of [[day], [t()[row.station]], [row.ph, 'num']]) {
      tr.append(Object.assign(document.createElement('td'), { textContent: text, className: name || '' }));
    }
    return tr;
  }));
}

function toggleForm(isOpen) {
  $('#form').hidden = !isOpen;
  $('#new').setAttribute('aria-expanded', String(isOpen));
  if (isOpen) $('#form').ph.focus();
}

let saves = 0;
let isSaving = false;
async function save(event) {
  event.preventDefault();
  if (isSaving) return;
  const { ph, station } = $('#form');
  const isValid = /^\d+([.,]\d+)?$/.test(ph.value.trim()) && parseFloat(ph.value.replace(',', '.')) <= 14;
  $('#ph-error').textContent = isValid ? '' : t().phError;
  if (!isValid) { ph.focus(); nudge.fail(); return; }
  const id = ++saves;
  const willFail = $('#fail').checked;
  const send = (type) => bus.dispatchEvent(new CustomEvent(type, { detail: { id } }));
  isSaving = true;
  $('#save').setAttribute('aria-disabled', 'true');
  $('#save').textContent = t().saving;
  send('save-start');
  await new Promise((done) => { setTimeout(done, $('#slow').checked ? 2500 : 500); });
  isSaving = false;
  $('#save').removeAttribute('aria-disabled');
  $('#save').textContent = t().save;
  if (willFail) { $('#fail').checked = false; $('#ph-error').textContent = t().saveError; send('save-failed'); return; }
  state.rows = [{ isNew: true, station: station.value, ph: Number(ph.value.replace(',', '.')).toFixed(1) }, ...state.rows.map((r) => ({ ...r, isNew: false }))];
  state.station = 'all';
  ph.value = '';
  toggleForm(false);
  render();
  note('record');
  send('save-done');
}

function setMenu(button, isOpen) {
  button.setAttribute('aria-expanded', String(isOpen));
  document.getElementById(button.getAttribute('aria-controls')).hidden = !isOpen;
}
const menus = [$('#help'), $('#export')];
menus.forEach((button) => { button.onclick = () => { setMenu(button, button.getAttribute('aria-expanded') !== 'true'); if (button.id === 'export') note('export'); }; });
document.addEventListener('click', (e) => menus.forEach((b) => { if (!b.parentElement.contains(e.target)) setMenu(b, false); }));
document.addEventListener('keydown', (e) => {
  const open = menus.find((b) => b.getAttribute('aria-expanded') === 'true');
  if (e.key === 'Escape' && open) { setMenu(open, false); open.focus(); }
});

/* ---------- Guides, list, news, hint ---------- */

function report(event) { // the only place events go. Nothing leaves this page
  const { type, step, hint, item, ms } = event;
  const line = Object.assign(document.createElement('li'), { textContent: [type, step ?? hint ?? item, ms ? `${(ms / 1000).toFixed(1)}s` : ''].filter(Boolean).join('  ') });
  $('#log').prepend(line);
  [...$('#log').children].slice(5).forEach((old) => old.remove());
  if (type === 'complete' && event.tour === 'look') note('look');
}
const makeTours = () => createTours({
  bus, words: t, isFormOpen: () => !$('#form').hidden, openForm: () => { if ($('#form').hidden) toggleForm(true); }, launcher: () => $('#help'),
  onEvent: report, isCalm: $('#calm').checked, haptics: () => $('#touch').checked,
});
let tours = makeTours();
const go = (name) => tours[name].start({ launcher: $('#help') });
const setup = () => t().setup;
list = createChecklist({
  id: 'first-day', root: () => $('#setup'), title: () => setup().title, labels: () => setup().labels, onEvent: report,
  items: [
    { id: 'look', label: () => setup().look, detail: () => setup().lookDetail, isDone: () => facts.look, run: () => go('look') },
    { id: 'record', label: () => setup().record, detail: () => setup().recordDetail, isDone: () => facts.record, run: () => go('record') },
    { id: 'export', label: () => setup().export, detail: () => setup().exportDetail, isDone: () => facts.export, run: () => $('#export').focus() },
  ],
});
const news = createNews({ launcher: () => $('#news'), title: () => t().news, items: () => t().updates, labels: () => t().updateLabels, onEvent: report });
const phHint = createHint({
  id: 'ph-range', target: '[name="ph"]', title: () => t().hint.title, body: () => t().hint.body, labels: () => t().hint.labels, quiet: createQuiet({ rest: 0 }), onEvent: report,
});
const nudge = createNudge({ scope: '#form', hint: phHint, errors: 2, idle: 0 }); // two readings refused: offer the rule

$('#lang').onclick = () => { state.lang = state.lang === 'ar' ? 'en' : 'ar'; render(); list.refresh(); news.badge(); };
$('#new').onclick = () => toggleForm($('#form').hidden);
$('#form').addEventListener('submit', save);
$('#news').onclick = () => news.open();
$('#show-list').onclick = () => { setMenu($('#help'), false); list.show(); $('#setup').scrollIntoView({ block: 'nearest' }); };
$('#dark').checked = matchMedia('(prefers-color-scheme: dark)').matches;
$('#dark').onchange = () => document.documentElement.classList.toggle('dark', $('#dark').checked);
$('#dark').onchange();
$('#calm').onchange = () => { Object.values(tours).forEach((tour) => tour.exit()); tours = makeTours(); };
render();
list.show({ isAsked: false });
document.querySelectorAll('[data-tour-start]').forEach((item) => {
  item.onclick = () => { setMenu($('#help'), false); go(item.dataset.tourStart); };
});
