/**
 * Guided Tour subject 3.0.0. MIT. Made by Eng. Ahmed Samir.
 * Follow the thing the person works on, by its id, wherever it goes. And teach the way that fits the device.
 */
import { isShown, resolve } from './guided-tour-geometry.js';

/** The nearest box around el that has a name of its own, such as a column. Lasts through a redraw. */
function namedBox(el) {
  for (let box = el?.parentElement; box && box !== document.body; box = box.parentElement) {
    const name = box.id || box.getAttribute('aria-label') || Object.values(box.dataset)[0];
    if (name) return name;
  }
  return '';
}

/** config: { items: selector, id?: (el) => id, place?: (el) => name of the column, list or shelf it is in } */
export function followSubject(config) {
  if (!config) return null;
  const idOf = (el) => String(config.id ? config.id(el) : el.dataset.id || el.id || el.dataset.key || Object.values(el.dataset)[0] || '');
  const all = () => [...document.querySelectorAll(config.items)];
  const placeOf = (el) => (el ? String(config.place ? config.place(el) ?? '' : namedBox(el)) : '');
  const every = (id) => all().filter((el) => idOf(el) === id);
  const start = new Map(); // id -> the place it was in when the guide opened
  let chosen = null;
  let touched = null;
  let isFixed = false; // the practice is done: other items no longer count
  const see = () => all().forEach((el) => { if (!start.has(idOf(el))) start.set(idOf(el), placeOf(el)); });
  const item = () => (chosen === null ? all().find(isShown) : every(chosen).find(isShown)) ?? null;
  return {
    see, item,
    get id() { return chosen; },
    idOf: (el) => (el.closest(config.items) ? idOf(el.closest(config.items)) : null),
    /** What steps get as their argument. */
    about() { const el = item(); const id = chosen ?? (el ? idOf(el) : null); return { subject: id, item: el, place: placeOf(el), startPlace: start.get(id) ?? '' }; },
    /** A press, a key or a drag on an item. isDoing is false for a mere pointer down, which may be a scroll. */
    touch(target, isDoing) {
      const el = target.closest?.(config.items);
      if (!el) return false;
      see();
      touched = { id: idOf(el), at: performance.now() };
      if (!isDoing || isFixed || chosen === touched.id) return false;
      chosen = touched.id;
      return true;
    },
    /** Any drag library, any way: the item the person had in hand is now somewhere else. */
    moved() {
      if (!touched || isFixed || chosen === touched.id || performance.now() - touched.at > 8000) return false;
      const el = every(touched.id).find(isShown);
      if (!el || placeOf(el) === start.get(touched.id)) return false;
      chosen = touched.id;
      return true;
    },
    fix() { if (chosen === null) { const el = item(); if (el) chosen = idOf(el); } isFixed = true; },
    free() { isFixed = false; },
    clear() { [chosen, touched, isFixed] = [null, null, false]; start.clear(); see(); },
    /** here, hidden (in a closed tab or panel), or gone */
    state() { if (chosen === null || item()) return 'here'; return every(chosen).length ? 'hidden' : 'gone'; },
    reveal() { return config.reveal?.(chosen, every(chosen)[0]); },
  };
}

/* ---------- Ways ---------- */

let lastInput = '';
if (typeof window !== 'undefined') {
  window.addEventListener('keydown', (e) => { if (/^(Tab|Arrow\w+)$/.test(e.key) && !e.target.matches?.('input, textarea, select')) lastInput = 'keyboard'; }, { capture: true, passive: true });
  window.addEventListener('pointerdown', (e) => { lastInput = e.pointerType || 'mouse'; }, { capture: true, passive: true });
}
/** mouse, touch or keyboard: what the person uses now, else what the device has. */
export const deviceNow = () => (lastInput === 'keyboard' ? lastInput : /touch|pen/.test(lastInput) || matchMedia('(pointer: coarse)').matches ? 'touch' : 'mouse');

const inside = (root, within) => (within ? [...root.querySelectorAll(within)].filter(isShown).slice(0, 1) : [root]);

/** The elements a step marks now, and the way it teaches. */
export function goalOf(step, subject) {
  const about = subject?.about() ?? {};
  const find = (target, item) => {
    if (item && about.item) { const found = inside(about.item, typeof item === 'string' ? item : ''); return found.length ? found : [about.item]; }
    return item ? [] : resolve(target, about);
  };
  if (!step.ways) return { els: find(step.target, step.item) };
  const device = deviceNow();
  const ways = step.ways.map((way) => ({ way, els: find(way.target ?? step.target, way.item ?? (way.target ? null : step.item)) }));
  const best = ways.find(({ way, els }) => (!way.for || [].concat(way.for).includes(device)) && els.length) ?? ways.find(({ els }) => els.length);
  if (!best) return { els: [] };
  const also = best.way.for ? step.ways.find((way) => way !== best.way && !way.for) : null; // the one that works for everybody
  return { ...best, also };
}
