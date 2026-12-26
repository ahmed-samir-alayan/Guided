/**
 * Guided extras 3.0.0. MIT. Made by Eng. Ahmed Samir.
 * Hint with a beacon, nudge after a behaviour, setup checklist, and what's new.
 * They share the tour's card, so keyboard, right-to-left, dark mode and placement are the same.
 * Needs guided-tour.js (and its two modules), guided-tour.css and guided-extras.css beside it.
 */
import { createTour, openTour } from './guided-tour.js';
import { area, coverOf, focusables, isShown, matchTheme, resolve, scrollerOf, viewport, visiblePart } from './guided-tour-geometry.js';
import { MOTION, isCalm } from './guided-tour-motion.js';
import { shield } from './guided-tour-strip.js';

const DAY = 86400000;
const read = (value) => (typeof value === 'function' ? value() : value);
const make = (tag, className, props) => Object.assign(document.createElement(tag), { className }, props);

/* ---------- Quiet rules: what was seen, and may we speak now? ---------- */

/** Remembers in localStorage under "guided". Pass your own { get, set } to keep it with the account. */
export function browserStore(key = 'guided') {
  let memory = {}; // private windows may refuse storage
  return {
    get() { try { return { ...memory, ...JSON.parse(localStorage.getItem(key)) }; } catch { return memory; } },
    set(value) { memory = value; try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* memory only */ } },
  };
}

let offered = null; // one uninvited thing on the page at a time

/**
 * Rules for anything the person did not ask for: at most `max` times (3), one new thing per `rest` (1 day),
 * never again after "Got it", and never during a tour, in a dialog, or while someone types.
 */
export function createQuiet({ store = browserStore(), max = 3, rest = DAY, now = Date.now } = {}) {
  const entry = (id) => store.get()[id] ?? {};
  const save = (id, change) => store.set({ ...store.get(), [id]: { ...entry(id), ...change } });
  const isTyping = () => document.activeElement?.matches('input:not([type="checkbox"], [type="radio"], [type="button"]), textarea, select, [contenteditable="true"]');
  const isBusy = (isStuck) => Boolean(offered || openTour() || document.hidden || document.querySelector('dialog:modal, [aria-modal="true"]') || (!isStuck && isTyping()));
  return {
    entry, save, isBusy,
    may(id, { isStuck = false } = {}) {
      const { count = 0, isOver } = entry(id);
      const last = entry('*').at ?? 0;
      return !isOver && count < max && (now() - last >= rest || entry('*').id === id) && !isBusy(isStuck);
    },
    saw(id) { save(id, { count: (entry(id).count ?? 0) + 1 }); save('*', { at: now(), id }); },
    end(id) { save(id, { isOver: true }); },
    reset(id) { save(id, { count: 0, isOver: false }); },
  };
}

/* ---------- Hint and beacon ---------- */

/** Call draw() whenever el may have moved, at most once a frame. */
function follow(draw, signal) {
  let frame = 0;
  let still = 0;
  let last = '';
  const run = () => { frame = 0; const now = draw(); still = now === last ? still + 1 : 0; last = now; if (still < 12) frame = requestAnimationFrame(run); };
  const wake = () => { still = 0; frame ||= requestAnimationFrame(run); };
  for (const type of ['scroll', 'transitionrun', 'toggle', 'click']) document.addEventListener(type, wake, { signal, capture: true, passive: true });
  window.addEventListener('resize', wake, { signal });
  const seen = new MutationObserver(wake);
  seen.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'style', 'hidden', 'open'] });
  signal.addEventListener('abort', () => { seen.disconnect(); cancelAnimationFrame(frame); }, { once: true });
  wake();
}

/** One tip on one control. show() is for a press on Help. offer() puts a small dot there, if the quiet rules allow it. */
export function createHint({ id, target, title, body, placement, labels, quiet = createQuiet(), onEvent, ...options }) {
  let stop = null;
  const emit = (type) => onEvent?.({ type, hint: id });
  const card = createTour({
    id: `hint-${id}`, dim: false, ...options,
    labels: () => ({ done: 'Got it', ...read(labels) }),
    steps: [{ id, target, title, body, placement }],
    onEvent: (e) => { if (e.type === 'complete') { quiet.end(id); emit('done'); } if (e.type === 'exit') emit('left'); },
  });

  function hide() {
    stop?.abort();
    stop = null;
    if (offered === hint) offered = null;
  }

  function offer(how) {
    if (stop || !quiet.may(id, how) || !resolve(target).length) return false;
    offered = hint;
    quiet.saw(id);
    stop = new AbortController();
    const { signal } = stop;
    const layer = make('div', 'gt-layer gt-beacon-layer');
    const dot = make('button', 'gt-beacon', { type: 'button' });
    const words = () => { dot.ariaLabel = `${read(labels)?.tip ?? 'Tip'}: ${read(title)}`; };
    words();
    matchTheme(layer);
    layer.append(dot);
    document.body.append(layer);
    follow(() => {
      const [el] = resolve(target);
      if (!el) { dot.hidden = true; return ''; }
      const box = visiblePart(el, el.getBoundingClientRect(), viewport());
      dot.hidden = !area(box);
      const isRtl = getComputedStyle(el).direction === 'rtl';
      const edge = viewport();
      const x = Math.max(edge.left + 22, Math.min(edge.right - 22, isRtl ? box.left : box.right));
      dot.style.transform = `translate(${Math.round(x)}px, ${Math.round(box.top)}px)`;
      words();
      return dot.style.transform + dot.hidden;
    }, signal);
    // The control itself did the job: no tip needed any more.
    document.addEventListener('click', (e) => { if (resolve(target)[0]?.contains(e.target)) { quiet.end(id); emit('used'); hide(); } }, { signal });
    dot.onclick = () => { hide(); emit('open'); card.start({ launcher: resolve(target)[0] }); };
    const end = shield(layer, () => dot.onclick());
    signal.addEventListener('abort', () => { end(); layer.remove(); }, { once: true });
    emit('offer');
    return true;
  }

  const hint = { id, offer, hide, show: (launcher) => { hide(); emit('open'); card.start({ launcher }); }, get isOpen() { return Boolean(stop) || card.state.isActive; } };
  return hint;
}

/* ---------- Nudge: offer a hint when someone seems stuck ---------- */

/**
 * errors: rejected tries inside scope. idle: ms in scope with nothing done. rage: fast presses on one spot.
 * It only offers the dot. It never opens a card by itself, and it stops after one offer.
 */
export function createNudge({ scope, hint, errors = 2, idle = 15000, rage = 4 }) {
  const stop = new AbortController();
  const { signal } = stop;
  const root = () => resolve(scope)[0];
  let failed = 0;
  let presses = [];
  let timer = 0;
  const speak = () => { if (hint.offer({ isStuck: true })) end(); }; // a dot takes no focus, so it may appear while they type
  const later = (run) => setTimeout(run, 0); // after the app has reacted
  const end = () => { clearTimeout(timer); stop.abort(); };
  const rest = () => { clearTimeout(timer); if (idle && root()?.matches(':focus-within, :hover')) timer = setTimeout(speak, idle); };
  const fail = () => { failed += 1; if (errors && failed >= errors) later(speak); };
  document.addEventListener('invalid', (e) => { if (root()?.contains(e.target)) fail(); }, { signal, capture: true });
  document.addEventListener('pointerdown', (e) => {
    if (!root()?.contains(e.target)) return;
    presses = [...presses.filter((p) => e.timeStamp - p.at < 1200 && Math.hypot(p.x - e.clientX, p.y - e.clientY) < 24), { at: e.timeStamp, x: e.clientX, y: e.clientY }];
    if (rage && presses.length >= rage) { presses = []; later(speak); }
  }, { signal, capture: true });
  for (const type of ['pointermove', 'focusin', 'input', 'keydown', 'click']) document.addEventListener(type, rest, { signal, capture: true, passive: true });
  return { fail, stop: end };
}

/* ---------- Checklist ---------- */

const CHECK = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m5 10.4 3.3 3.3 6.7-7.2"/></svg>';
const LIST_LABELS = {
  progress: (n, total) => `${n} of ${total} done`, hide: 'Hide', done: 'Done', todo: 'To do', waiting: 'Waiting', theirs: (who) => `For ${who}`,
  finished: 'All set. You can open this list again from Help.', unknown: 'The list could not be checked just now. What you did is safe.',
};

/**
 * Take people to the exact place of an item: open what hides it, scroll it out from under a sticky bar, focus its first field.
 * open: a function that shows the section first, such as switching a tab. May return a promise.
 */
export async function landOn(target, { open, field } = {}) {
  await open?.();
  let el = null;
  for (let tries = 0; !el && tries < 60; tries += 1) {
    const raw = document.querySelector(target);
    for (let box = raw?.closest('details:not([open])'); box; box = box.parentElement?.closest('details:not([open])')) box.open = true;
    [el] = resolve(target);
    if (!el) await new Promise((ok) => { setTimeout(ok, 50); });
  }
  if (!el) return false;
  const first = field ? resolve(field)[0] : focusables(el).find((n) => n.matches('input, select, textarea')) ?? focusables(el)[0];
  el.scrollIntoView({ block: el.offsetHeight > viewport().height * 0.7 ? 'start' : 'center', behavior: 'instant' });
  const cover = coverOf(el, el.getBoundingClientRect(), document.createElement('i'));
  if (cover) scrollerOf(el).scrollBy({ top: el.getBoundingClientRect().top - cover.getBoundingClientRect().bottom - 12, behavior: 'instant' });
  if (first) first.focus({ preventScroll: Boolean(area(visiblePart(first, first.getBoundingClientRect(), viewport()))) });
  else { el.tabIndex = -1; el.focus({ preventScroll: true }); }
  return true;
}

/**
 * Setup steps that show the app's own state. items: { id, label, detail?, run?, status() } where status() is
 *   'done' | 'todo' | { state: 'waiting', note, actions? } | { state: 'theirs', who, note? }
 * load(): asks the app's own rule, such as GET /setup, and returns { [id]: status }. It wins over status().
 * The list never keeps a rule of its own, so it cannot say "ready" while the app refuses.
 */
export function createChecklist({ id, root, title, items, load, when, finish, hidden, labels, store = browserStore(), onEvent }) {
  let box = null;
  let stop = null;
  let known = null; // ids that were done at the last drawing
  let answer = {}; // the app's last word
  let turn = 0;
  let isUnsure = false;
  const label = (key, ...args) => { const value = read(labels)?.[key] ?? LIST_LABELS[key]; return typeof value === 'function' ? value(...args) : value; };
  const memory = hidden ?? { // give { get, set } that talk to the account, and Hide follows the person to other devices
    get: () => Boolean(store.get()[`list-${id}`]?.isHidden), set: (value) => store.set({ ...store.get(), [`list-${id}`]: { isHidden: value } }),
  };
  const list = () => read(items).filter((item) => !item.when || item.when());
  const statusOf = (item) => {
    let raw;
    try { raw = answer[item.id] ?? (item.status ? item.status() : item.isDone?.() ? 'done' : 'todo'); } catch { raw = 'todo'; }
    return typeof raw === 'object' && raw ? { ...raw, state: raw.state ?? 'todo' } : { state: raw === true ? 'done' : raw || 'todo' };
  };
  const isOver = (rows) => rows.length > 0 && rows.every(({ status }) => status.state === 'done');
  const rowsNow = () => list().map((item) => ({ item, status: statusOf(item) }));

  function rowOf({ item, status }, next, isFresh) {
    const { state } = status;
    const row = make('li', 'gt-item');
    Object.assign(row.dataset, { gtItem: item.id, state, done: String(state === 'done'), next: String(item === next) });
    const canRun = state === 'todo' && item.run;
    const main = make(canRun ? 'button' : 'div', 'gt-row', canRun ? { type: 'button', onclick: (e) => { onEvent?.({ type: 'item', list: id, item: item.id }); item.run(e.currentTarget); } } : {});
    const mark = make('span', 'gt-mark', { innerHTML: CHECK });
    const words = make('span', 'gt-words');
    words.append(make('b', '', { textContent: read(item.label) }));
    const note = read(status.note) || (item === next ? read(item.detail) : '');
    if (note) words.append(make('small', '', { textContent: note }));
    main.append(mark, words, make('span', 'gt-state', { textContent: state === 'theirs' ? label('theirs', read(status.who)) : label(state) }));
    row.append(main);
    const actions = (read(status.actions) ?? []).map((action) => make('button', 'gt-button gt-do', { type: 'button', textContent: read(action.label), onclick: () => { onEvent?.({ type: 'way', list: id, item: item.id }); action.run(); } }));
    if (actions.length) { const line = make('div', 'gt-ways'); line.append(...actions); row.append(line); }
    if (isFresh && !isCalm()) mark.firstChild.animate([{ transform: 'scale(.3)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 420, easing: MOTION.pop });
    return row;
  }

  function draw() {
    if (!box) return;
    if (when && !when()) { hide(); return; }
    const rows = rowsNow();
    const done = new Set(rows.filter(({ status }) => status.state === 'done').map(({ item }) => item.id));
    const fresh = known ? [...done].filter((key) => !known.has(key)) : [];
    const held = document.activeElement?.closest?.('.gt-item')?.dataset.gtItem;
    const next = rows.find(({ status, item }) => status.state === 'todo' && item.run)?.item;
    const over = isOver(rows);
    const find = (name) => box.querySelector(name);
    find('.gt-list-title').textContent = read(title);
    find('.gt-list-count').textContent = label('progress', done.size, rows.length);
    find('.gt-list-bar > i').style.transform = `scaleX(${rows.length ? done.size / rows.length : 0})`;
    find('.gt-list-hide').textContent = label('hide');
    const ending = over ? [make('span', '', { textContent: read(finish?.text) ?? label('finished') })] : isUnsure ? [make('span', '', { textContent: label('unknown') })] : [];
    if (over && finish?.action) ending.push(make('button', 'gt-button gt-next', { type: 'button', textContent: read(finish.action.label), onclick: () => finish.action.run() }));
    find('.gt-list-end').replaceChildren(...ending);
    find('ul').replaceChildren(...rows.map((row) => rowOf(row, next, fresh.includes(row.item.id))));
    if (held) (find(`[data-gt-item="${CSS.escape(held)}"] button`) ?? find('button.gt-row') ?? find('.gt-list-hide')).focus({ preventScroll: true });
    if (fresh.length) {
      const names = rows.filter(({ item }) => fresh.includes(item.id)).map(({ item }) => read(item.label));
      find('.gt-list-live').textContent = `${names.join(', ')}. ${label('done')}. ${label('progress', done.size, rows.length)}`;
      fresh.forEach((key) => onEvent?.({ type: 'done', list: id, item: key }));
      if (over) onEvent?.({ type: 'complete', list: id });
    }
    known = done;
  }

  /** Ask the app again. An old answer that comes late is dropped. A failed one changes no tick. */
  async function refresh() {
    draw();
    if (!load) return;
    const mine = ++turn;
    try { const now = await load(); if (mine !== turn) return; answer = now ?? {}; isUnsure = false; } catch { if (mine !== turn) return; isUnsure = true; }
    draw();
  }

  /** isAsked false: only for someone who still needs it and did not hide it. */
  async function show({ isAsked = true } = {}) {
    if (box) return true;
    if (when && !when()) return false;
    if (!isAsked && await memory.get()) return false;
    if (load) await refresh();
    if (!isAsked && isOver(rowsNow())) return false;
    if (box) return true;
    if (isAsked) memory.set(false);
    stop = new AbortController();
    const { signal } = stop;
    box = make('section', 'gt-scope gt-checklist');
    box.setAttribute('aria-labelledby', `gt-list-${id}`);
    box.innerHTML = '<div class="gt-list-top"><h2 class="gt-list-title"></h2><button type="button" class="gt-button gt-list-hide"></button></div>'
      + '<p class="gt-list-count"></p><div class="gt-list-bar" aria-hidden="true"><i></i></div><ul role="list"></ul><p class="gt-list-end"></p><p class="gt-live gt-list-live" role="status"></p>';
    box.querySelector('h2').id = `gt-list-${id}`;
    box.querySelector('.gt-list-hide').onclick = () => { onEvent?.({ type: 'hide', list: id }); hide(); memory.set(true); };
    matchTheme(box);
    read(root).append(box);
    known = null;
    draw();
    let timer = 0;
    const soon = () => { clearTimeout(timer); timer = setTimeout(refresh, 250); };
    for (const type of ['click', 'change', 'submit']) document.addEventListener(type, (e) => { if (!box?.contains(e.target)) soon(); }, { signal, capture: true, passive: true });
    document.addEventListener('visibilitychange', soon, { signal });
    window.addEventListener('focus', soon, { signal });
    signal.addEventListener('abort', () => clearTimeout(timer), { once: true });
    return true;
  }
  function hide() { stop?.abort(); box?.remove(); box = null; }
  return { show, hide, refresh, get isOpen() { return Boolean(box); } };
}

/* ---------- What's new ---------- */

/**
 * A dot on an existing button, and a short list behind it. Never opens by itself.
 * items, newest first: { id, date: '2026-12-01', title, body, action?: { label, run } }.
 * since: when this person joined. Older news is not news to them.
 */
export function createNews({ id = 'news', launcher, title, items, since, labels, store = browserStore(), limit = 5, onEvent }) {
  const key = `news-${id}`;
  const joined = since ? new Date(since).getTime() : 0;
  const all = () => read(items).filter((item) => new Date(item.date).getTime() >= joined).slice(0, limit);
  const seen = () => new Set(store.get()[key] ?? []);
  const fresh = () => all().filter((item) => !seen().has(item.id));
  let view = null;

  function badge() {
    const button = read(launcher);
    if (!button) return;
    const count = fresh().length;
    let dot = button.querySelector(':scope > .gt-badge');
    if (!count) { dot?.remove(); return; }
    if (!dot) { dot = make('span', 'gt-scope gt-badge'); matchTheme(dot); button.append(dot); }
    dot.replaceChildren(make('span', 'gt-live', { textContent: ` ${(read(labels)?.count ?? ((n) => `${n} new`))(count)}` }));
  }

  const card = createTour({
    id: key, dim: false, ring: false, layout: 'floating', launcher: () => read(launcher),
    labels: () => ({ done: 'Close', ...read(labels) }),
    steps: [{ id: 'list', target: () => read(launcher), title: () => read(title), body: () => view }],
  });

  function open() {
    const unseen = new Set(fresh().map((item) => item.id));
    view = make('ul', 'gt-news');
    view.setAttribute('role', 'list');
    const dates = new Intl.DateTimeFormat(document.documentElement.lang || undefined, { day: 'numeric', month: 'short', year: 'numeric' });
    const rows = all().map((item) => {
      const row = make('li', '');
      row.dataset.fresh = String(unseen.has(item.id));
      row.append(make('time', '', { dateTime: item.date, textContent: dates.format(new Date(item.date)) }), make('b', '', { textContent: read(item.title) }), make('p', '', { textContent: read(item.body) }));
      if (item.action) row.append(make('button', 'gt-button gt-news-go', { type: 'button', textContent: read(item.action.label), onclick: () => { onEvent?.({ type: 'action', news: id, item: item.id }); card.exit('action'); item.action.run(); } }));
      return row;
    });
    view.append(...(rows.length ? rows : [make('li', '', { textContent: read(labels)?.empty ?? 'Nothing new yet.' })]));
    store.set({ ...store.get(), [key]: [...new Set([...seen(), ...all().map((item) => item.id)])] });
    onEvent?.({ type: 'open', news: id });
    badge();
    card.start({ launcher: read(launcher) });
  }
  badge();
  return { open, badge, get count() { return fresh().length; } };
}
