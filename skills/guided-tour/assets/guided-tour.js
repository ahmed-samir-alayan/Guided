/**
 * Guided Tour engine 3.0.0. MIT. Made by Eng. Ahmed Samir.
 * Dependency-free, opt-in, non-modal. Needs the four guided-tour-*.js modules and guided-tour.css beside it.
 * Options and step fields: guided-tour.d.ts.
 * Practice results are heard from start to exit, so acting early counts and work from an
 * earlier run does not. The tour follows the learner, not the other way round.
 */
import {
  EDGE, NEAR, area, boxOf, choosePlace, controlsIn, coverOf, focusables, isShown, matchTheme, namedIn, rect, resolve, reveal, ringOf, scrollerOf, tuck, union, viewport, visiblePart,
} from './guided-tour-geometry.js';
import { keepStill, settle, shield, slotFor } from './guided-tour-strip.js';
import { followSubject, goalOf } from './guided-tour-subject.js';
import { MOTION, createGlide, createSpot, enter as fadeIn, feel, isCalm, shake } from './guided-tour-motion.js';

const WAIT = 4000; // ms a target may take before Try again / Exit
const BLINK = 300; // ms a shown target may be away with nothing changing: the app is redrawing
const GONE = 200; // ms more before the tour looks for the step that fits
const NARROW = 600; // px, below this help sits in the page
const HOLD = 250; // ms the ring stays where it was while the next target loads
const PAUSE = 700; // ms without typing before a finished form points at its button
const SETTLE = 24; // unchanged frames before measuring stops
const canPopover = typeof CSS !== 'undefined' && CSS.supports('selector(:popover-open)');
const MODAL = 'dialog:modal, [aria-modal="true"]';
const HOST_LAYER = [MODAL, canPopover && ':popover-open', '[aria-haspopup][aria-expanded="true"]',
  '[role="combobox"][aria-expanded="true"]', '[role="menu"]', '[role="dialog"]:focus-within'].filter(Boolean).join(', ');
/** Layers the app opens over the page. The card stays off them even when nothing links them to their button. */
const POPUPS = [canPopover && ':popover-open', '[role="listbox"]', '[role="menu"]', '[role="dialog"]:not([aria-modal="true"])',
  '[role="tooltip"]', '[data-radix-popper-content-wrapper]', '[data-floating-ui-portal] > *'].filter(Boolean).join(', ');
const MESSAGES = '[role="status"], [role="alert"], [aria-live="polite"], [aria-live="assertive"], output, [class*="toast" i], [class*="snackbar" i]';
const PANELS = 'dialog, [popover], [role="dialog"], [role="alertdialog"]';
/** A dialog, or any box that floats over the page, such as a drawer. */
const inPanel = (el) => { for (let n = el; n && n !== document.body; n = n.parentElement) if (n.matches(PANELS) || getComputedStyle(n).position === 'fixed') return true; return false; };
const LABELS = {
  next: 'Next', back: 'Back', done: 'Done', exit: 'Exit guide', skip: 'Skip practice', retry: 'Try again',
  waiting: 'Waiting for this part of the page…', busy: 'Working…',
  missing: 'This part of the page is not available right now.', failed: 'That did not work. You can try again.',
  notReady: 'Finish this part first.', another: 'Choose another', gone: 'This one is not here any more. Somebody else may have it.', progress: (n, total) => `${n} of ${total}`,
};
/** A control that was just hidden keeps focus until the next frame, so check its boxes too. */
const isFocusLost = () => !document.activeElement?.getClientRects().length || document.activeElement === document.body;
let running = null; // one tour per page
/** The open tour's id, or null. Hints and checklists stay quiet while it is set. */
export const openTour = () => running?.id ?? null;

const read = (value, about) => (typeof value === 'function' ? value(about) : value);
const make = (tag, className, props) => Object.assign(document.createElement(tag), { className }, props);
const isFilled = (el) => {
  const all = controlsIn(el).concat(el.matches('input, select, textarea') ? el : []).filter((n) => n.matches('input, select, textarea') && !n.disabled);
  return all.every((n) => (/^(checkbox|radio)$/.test(n.type) ? n.validity.valid : n.value.trim() && n.validity.valid) && n.getAttribute('aria-invalid') !== 'true');
};
const put = (node, value = '') => {
  const isSame = value instanceof Node ? node.firstChild === value : node.textContent === String(value);
  if (!isSame) node.replaceChildren(value);
};

/**
 * A `watch` that accepts only the result of work started since the tour opened. The app
 * dispatches start / success / failure events that carry the same id.
 */
export function watchOperation(source, { start, success, failure, busyText, failText, id = (e) => e.detail?.id }) {
  return ({ signal, busy, done, fail }) => {
    const mine = new Set();
    source.addEventListener(start, (e) => {
      if (id(e) == null) throw new Error(`watchOperation: the "${start}" event needs its own id, such as detail.id. Without it, an old save looks like a new one.`);
      mine.add(id(e));
      busy(busyText);
    }, { signal });
    source.addEventListener(success, (e) => { if (mine.has(id(e))) done(); }, { signal });
    if (failure) source.addEventListener(failure, (e) => { if (mine.delete(id(e))) fail(failText); }, { signal });
  };
}

function buildCard(options, handlers) {
  const id = `gt-${options.id}`;
  const layer = make('div', 'gt-layer', { popover: 'manual' });
  matchTheme(layer);
  const spot = createSpot(layer);
  const card = make('div', `gt-card ${options.classes?.card ?? ''}`.trim(), { tabIndex: -1 });
  const [progress, title, body, also, status] = ['progress', 'title', 'body', 'also', 'status'].map((k) => make('p', `gt-${k}`, { id: `${id}-${k}` }));
  const live = make('p', 'gt-live');
  const track = make('div', 'gt-track');
  track.append(make('i', ''));
  const tick = make('span', 'gt-tick', { hidden: true, innerHTML: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m4.5 10.5 3.6 3.6 7.4-8"/></svg>' });
  const buttons = Object.fromEntries(Object.keys(handlers).map((name) => {
    const shared = { next: 'primary', exit: null }; // exit stays quiet unless it gets its own class
    const own = options.classes?.[name] ?? options.classes?.[name in shared ? shared[name] : 'secondary'];
    const button = make('button', own ?? `gt-button gt-${name}`, { type: 'button' });
    button.dataset.gtAction = name;
    return [name, button];
  }));
  const [top, text, actions] = ['gt-top', 'gt-text', 'gt-actions'].map((name) => make('div', name));
  top.append(progress, buttons.exit);
  text.append(title, body, also, status);
  actions.append(buttons.back, buttons.skip, buttons.retry, buttons.next);
  text.prepend(tick);
  card.append(track, top, text, actions);
  card.setAttribute('role', 'dialog');
  card.setAttribute('aria-labelledby', title.id);
  card.setAttribute('aria-describedby', `${body.id} ${also.id} ${status.id}`);
  live.setAttribute('role', 'status');
  layer.append(...spot.nodes, card, live);
  layer.dataset.gtDim = String(options.dim !== false);
  const strip = make('div', 'gt-scope gt-strip');
  matchTheme(strip);
  // detail > 1 is the second half of a double click. It must not skip a step.
  const press = (e, control) => { if (control?.dataset.gtAction) { if (e.detail < 2) handlers[control.dataset.gtAction]?.(); } else control?.onclick?.(e); };
  const ends = [shield(layer, press), shield(strip, press)];
  return { layer, strip, unshield: () => ends.forEach((end) => end()), spot, glide: createGlide(card), card, live, track, tick, text, buttons, progress, title, body, also, status };
}

/** @param {import('./guided-tour').TourOptions} options @returns {import('./guided-tour').Tour} */
export function createTour(options) {
  let s = null; // the open session, or null
  const emit = (type, extra) => options.onEvent?.({
    type, tour: options.id, step: s?.step?.id, ms: s ? Math.round(performance.now() - s.startedAt) : 0, stepMs: s?.shownAt ? Math.round(performance.now() - s.shownAt) : 0, ...extra,
  });
  const calm = () => options.motion === false || isCalm();
  const isOurs = (el) => Boolean(s && el && (s.ui.layer.contains(el) || s.ui.strip.contains(el)));
  const about = () => s?.subject?.about();
  const say = (value) => read(value, about()); // words may depend on the item in hand
  const label = (key, ...args) => {
    const value = read(options.labels)?.[key] ?? LABELS[key];
    return typeof value === 'function' ? value(...args) : value;
  };

  /* ---------- Open and close ---------- */

  function start({ at, launcher } = {}) {
    if (s) { s.ui.card.focus(); return; }
    const opener = launcher || document.activeElement;
    running?.exit('replaced');
    const steps = options.steps.filter((step) => !step.when || step.when());
    if (!steps.length) return;
    running = tour;
    document.querySelectorAll('.gt-layer[inert]').forEach((el) => el.remove()); // one that is still fading out
    const ui = buildCard(options, { exit: () => exit('exit'), back: () => back(), skip, retry, next });
    s = {
      steps, ui, opener, stop: new AbortController(), index: -1, trail: [], passed: new Set(), completed: new Set(), heard: new Map(), busy: new Map(),
      els: [], named: [], part: null, restless: new WeakSet(), subject: followSubject(options.subject), frame: 0, still: 0, clock: 0, startedAt: performance.now(),
    };
    s.subject?.see();
    ui.layer.guidedTour = { steps, target: () => shown(), subject: () => s?.subject?.id, idOf: (el) => s?.subject?.idOf(el), layout: () => (s?.isInline ? 'inline' : 'floating') }; // read by the auditor
    listen(s.stop.signal);
    emit('start');
    steps.forEach((_, index) => hear(index));
    enter(Math.max(0, steps.findIndex((step) => step.id === at)), 1);
  }

  function listen(signal) {
    s.resize = new ResizeObserver(wake);
    s.resize.observe(s.ui.card);
    s.mutation = new MutationObserver((records) => {
      const mine = new Set([s?.ui.strip]);
      const host = records.filter((r) => !isOurs(r.target) && !(r.type === 'childList' && [...r.addedNodes, ...r.removedNodes].every((n) => mine.has(n)) && r.target.contains(s?.ui.strip ?? null)));
      if (s?.isInline && s.slot && !s.ui.strip.isConnected) { layout(); return; } // the app redrew the box around us: back before anyone sees it
      if (host.some((r) => r.target === document.documentElement && /^(lang|dir)$/.test(r.attributeName))) refresh();
      if (host.length) wake();
    });
    s.mutation.observe(document, {
      subtree: true, childList: true, attributes: true,
      attributeFilter: ['class', 'style', 'hidden', 'open', 'inert', 'lang', 'dir', 'aria-expanded', 'aria-hidden'],
    });
    document.addEventListener('input', () => { s.typedAt = performance.now(); setTimeout(wake, PAUSE + 20); }, { signal, capture: true, passive: true });
    const down = (isDown) => (e) => { if (isOurs(e.target)) return; s.isDown = isDown; if (!isDown) setTimeout(wake, 60); };
    for (const type of ['pointerdown', 'dragstart']) window.addEventListener(type, down(true), { signal, capture: true, passive: true });
    for (const type of ['pointerup', 'pointercancel', 'dragend', 'drop']) window.addEventListener(type, down(false), { signal, capture: true, passive: true });
    for (const type of ['pointerdown', 'click', 'dragstart', 'keydown', 'change']) {
      document.addEventListener(type, (e) => {
        const isDoing = type !== 'pointerdown' && (type !== 'keydown' || /^(Enter| |Arrow\w+)$/.test(e.key));
        if (!isOurs(e.target) && s.subject?.touch(e.target, isDoing)) { s.key = ''; renderSoon(); }
      }, { signal, capture: true, passive: true });
    }
    for (const type of ['focusin', 'focusout', 'scroll', 'transitionrun', 'animationstart', 'toggle', 'input', 'change', 'click']) {
      document.addEventListener(type, wake, { signal, capture: true, passive: true });
    }
    for (const type of ['resize', 'popstate']) window.addEventListener(type, wake, { signal });
    for (const type of ['resize', 'scroll']) window.visualViewport?.addEventListener(type, wake, { signal });
    document.addEventListener('click', (e) => { if (s.els.some((el) => el.contains(e.target))) s.isPressed = true; }, { signal, capture: true });
    let isYielding = false; // read before the host closes its own layer on the same key press
    window.addEventListener('keydown', (e) => { isYielding = e.key === 'Escape' && hasHostLayer(); }, { signal, capture: true });
    window.addEventListener('keydown', (e) => onKey(e, isYielding), { signal });
  }

  function exit(reason = 'exit') {
    if (!s) return;
    const old = s;
    const isFocusOurs = isOurs(document.activeElement) || isFocusLost();
    emit(reason === 'complete' ? 'complete' : 'exit', { reason });
    s = null;
    running = null;
    old.ui.layer.guidedTour.ended = reason;
    old.visit?.abort();
    old.stop.abort();
    old.resize.disconnect();
    old.mutation.disconnect();
    cancelAnimationFrame(old.frame);
    describe(old, null);
    leave(old.ui);
    if (!isFocusOurs) return; // the learner is working in the app: leave focus there
    [read(options.launcher), old.opener, read(options.fallbackFocus)]
      .find((el) => el instanceof HTMLElement && el !== document.body && isShown(el))?.focus();
  }

  /* ---------- Steps ---------- */

  /** Redraw words after the app has reacted to the same event. */
  const renderSoon = () => setTimeout(() => { if (s) { render(); wake(); } }, 0);

  /** "after" ties a step to a practice that really finished. "otherwise" is what it says when it did not. */
  const isEarned = (step) => !step.after || s.completed.has(s.steps.findIndex((other) => other.id === step.after));
  const isPractice = (i) => Boolean(s.steps[i]?.watch || s.steps[i]?.doneWhen);
  const needsPractice = () => isPractice(s.index) && !s.completed.has(s.index);
  const isLast = (i = s.index) => i === s.steps.length - 1;
  /** A finished practice with something to say keeps its card, with or without its target. */
  const isConfirmation = (i = s.index) => isPractice(i) && s.completed.has(i) && (Boolean(s.steps[i].success) || isLast(i));
  const holds = (i) => { try { return Boolean(s.steps[i].doneWhen?.(about())); } catch { return false; } };
  const usesItem = (step) => Boolean(step?.item || step?.ways?.some((way) => way.item));
  const canSee = (i) => { try { return Boolean(s.steps[i] && goalOf(s.steps[i], s.subject).els.length); } catch { return false; } };

  function enter(index, direction) {
    if (!s) return; // an onEvent handler may close the tour
    const plain = s.steps[index];
    if (!plain) { exit('complete'); return; }
    if (!isEarned(plain) && !plain.otherwise) {
      s.passed.add(index);
      if (direction > 0) enter(index + 1, 1); else back(index);
      return;
    }
    const step = isEarned(plain) ? plain : { ...plain, ...plain.otherwise };
    if (usesItem(step) && isPractice(index) && direction < 0) s.subject?.free();
    if (holds(index)) s.completed.add(index);
    const isMoot = s.completed.has(index) && !isConfirmation(index) && !s.trail.some((seen) => seen.index === index);
    if (isMoot && direction > 0) { s.passed.add(index); enter(index + 1, 1); return; }
    s.visit?.abort();
    s.visit = new AbortController();
    const { signal } = s.visit;
    const ifCurrent = (run) => (value) => { if (s && !signal.aborted) run(value); };
    s.passed.delete(index);
    s.travel = s.isIntroduced ? { ring: s.ui.spot.now(), card: s.ui.card.getBoundingClientRect(), at: performance.now(), isNew: true } : null;
    Object.assign(s, { way: null, lostAt: 0, undoneAt: 0, isGone: false, isBuried: false, calmFrames: 0, lastBox: '', hasWaited: false });
    const busy = s.busy.get(index);
    Object.assign(s, {
      index, step, direction, status: 'waiting', note: busy ?? '', tone: busy ? 'busy' : '', hold: '', key: '', stopSeek: null, height: 0,
      part: null, named: [], spot: null, isCompact: false, shownAt: 0, isSlow: false, isShownOnce: false, isTucked: false, isSpoken: false, isPressed: false, isReady: !step.prepare || isConfirmation(index),
    });
    s.was = new Set([...s.steps.keys()].filter((i) => i > index && holds(i)));
    setTarget([]);
    render();
    if (!s.isReady) {
      new Promise((ok) => { ok(step.prepare({ signal, direction })); }).then(
        ifCurrent(() => { s.isReady = true; wake(); layout(); }),
        ifCurrent((error) => miss(error)),
      );
    }
    wake();
    layout();
  }

  function present() {
    s.stopSeek?.();
    const isFirst = !s.isShownOnce;
    Object.assign(s, { status: 'active', isSlow: false, isShownOnce: true });
    if (isFirst) {
      s.shownAt = performance.now();
      s.trail = [...s.trail.filter((seen) => seen.index < s.index), { index: s.index, screens: 1 }];
      s.couldSeeNext = canSee(s.index + 1);
    }
    render();
    if (!isFirst) return; // the same step came back after a rerender
    if (s.els.length) bringIn();
    const { signal } = s.visit;
    emit('step', { index: s.index });
    if (signal.aborted) return;
    if (!s.isIntroduced || isFocusLost()) focusCard();
    s.isIntroduced = true;
    if (!s.isSpoken) announce([!s.ui.progress.hidden && label('progress', ...position()), s.ui.title.textContent, s.ui.body.textContent].filter(Boolean).join('. '));
    if (s.travel?.isNew) feel('step', options.haptics);
    hear(s.index, true);
  }

  /** Counts the cards the learner sees: a confirmation is a card of its own, a passed step is none. */
  function position() {
    const n = s.trail.reduce((sum, seen) => sum + seen.screens, 0);
    const isLost = (i) => { // it needs a practice that was left out
      const need = s.steps[i].after && s.steps.findIndex((other) => other.id === s.steps[i].after);
      return s.steps[i].after && !s.steps[i].otherwise && need < s.index && !s.completed.has(need);
    };
    const cards = (i) => (s.passed.has(i) || isLost(i) || (s.completed.has(i) && !isConfirmation(i)) ? 0 : 1 + (isPractice(i) && !s.completed.has(i) && s.steps[i].success ? 1 : 0));
    const ahead = s.steps.reduce((sum, _, i) => sum + (i > s.index ? cards(i) : 0), needsPractice() && s.step.success ? 1 : 0);
    return [n, n + ahead];
  }

  /* ---------- Practice ---------- */

  /** Subscribe once per practice step, from the start of the tour, so an early result is not lost. */
  function hear(index, isShowing) {
    const watch = s?.steps[index].watch;
    if (!watch || (s.heard.has(index) && (!isShowing || s.heard.get(index)))) return;
    const { signal } = s.stop;
    const ifOpen = (run) => (value) => { if (!signal.aborted) run(value); };
    const say = (key, tone) => ifOpen((text) => {
      const words = text || (() => label(key));
      if (tone === 'busy') s.busy.set(index, words); else s.busy.delete(index);
      if (s.index !== index || !needsPractice()) return;
      if (tone === 'error') feel('warning', options.haptics);
      tell(words, tone);
    });
    s.heard.set(index, isShowing || canSee(index)); // heard before its control existed: ask again when it shows
    try {
      const cleanup = watch({
        signal, target: () => (s?.index === index && s.els[0]) || null, about, undo: ifOpen(() => takeBack(index)),
        busy: say('busy', 'busy'), fail: say('failed', 'error'), done: ifOpen(() => finish(index)),
      });
      if (typeof cleanup === 'function') signal.addEventListener('abort', cleanup, { once: true });
    } catch (error) { // it needs its own target: try again when the step shows
      s?.heard.delete(index);
      if (isShowing) throw error;
    }
  }

  function finish(index) {
    s.busy.delete(index);
    if (s.completed.has(index)) return;
    s.completed.add(index);
    s.hasSkipped = false;
    if (usesItem(s.steps[index])) s.subject?.fix();
    if (s.index < 0) return; // done before the first card
    emit('practice', { step: s.steps[index].id, index });
    if (!s || index < s.index) return;
    cheer();
    if (index > s.index) { if (index === s.index + 1 || !s.els.length) follow(index); return; }
    if (!isConfirmation()) { enter(index + 1, 1); return; }
    s.stopSeek?.();
    if (s.isShownOnce && s.step.success) s.trail.at(-1).screens = 2;
    Object.assign(s, { note: '', tone: '', isSlow: false, status: 'active' });
    render();
    if (isFocusLost()) focusCard();
    announce(s.ui.body.textContent);
    wake();
  }
  const follow = (index) => enter(isConfirmation(index) ? index : index + 1, 1);

  /** Did the learner already do this step, or a later one? Returns true when the tour moved. */
  function notice() {
    const { visit, index } = s;
    if (s.subject?.moved()) render();
    if (isUndone()) return true;
    const last = Math.max(...[...s.completed].filter((i) => i > index));
    if (s.isShownOnce && !s.els.length && last > index && !isConfirmation()) follow(last);
    else if (s.isShownOnce && s.isPressed && !needsPractice() && !s.couldSeeNext && canSee(index + 1)) enter(index + 1, 1);
    else {
      for (let i = s.steps.length - 1; i >= index && s?.visit === visit; i -= 1) {
        if (!s.steps[i].doneWhen || s.completed.has(i)) continue;
        if (!holds(i)) s.was.delete(i);
        else if (i === index || (!s.was.has(i) && (i === index + 1 || !s.els.length))) finish(i);
      }
    }
    return s?.visit !== visit;
  }

  /** Undo in the app: the step that said "it is there" is not true any more. */
  function isUndone() {
    const { after } = s.steps[s.index];
    const need = after ? s.steps.findIndex((step) => step.id === after) : -1;
    if (need < 0 || !s.isShownOnce || !s.completed.has(need) || !s.steps[need].doneWhen || holds(need) || s.subject?.state() === 'gone') { s.undoneAt = 0; return false; }
    s.undoneAt ||= performance.now(); // a redraw also empties a list for a moment
    if (performance.now() - s.undoneAt < BLINK) { setTimeout(wake, BLINK); return false; }
    takeBack(need);
    return true;
  }
  function takeBack(index) {
    if (!s || !s.completed.delete(index) || index > s.index) return;
    emit('undo', { step: s.steps[index].id });
    enter(index, -1);
  }

  function cheer() {
    if (!calm()) s.ui.spot.cheer();
    feel('success', options.haptics);
  }

  /** The target left and no result came, as after Cancel: return to the step that opens it. A save in flight may still answer. */
  function recover() {
    if (s.busy.has(s.index)) { s.gone = setTimeout(recover, GONE); return; }
    let i = s.index - 1;
    while (i >= 0 && !(isPractice(i) && !holds(i) && canSee(i))) i -= 1;
    if (i >= 0) { s.completed.delete(i); enter(i, -1); return; }
    if (usesItem(s.step) && s.subject.state() !== 'here') { lose(); return; }
    const seen = s.trail.filter(({ index }) => index < s.index && !isPractice(index) && canSee(index)).at(-1);
    if (seen) enter(seen.index, -1); else if (s.step.prepare) miss(); // nothing to go back to: say so
  }

  /** The item in hand is in a closed panel, or somebody took it. */
  async function lose() {
    const { visit } = s;
    if (s.subject.state() === 'hidden') { try { await s.subject.reveal(); } catch { /* said below */ } }
    if (s?.visit !== visit || s.els.length) return;
    s.isGone = true;
    miss();
  }

  function next() {
    if (!s || s.status === 'waiting' || needsPractice()) return;
    if (s.hold) { s.ui.live.textContent = ''; announce(s.hold); shake(s.ui.status); feel('blocked', options.haptics); } else enter(s.index + 1, 1);
  }
  function skip() {
    if (!s || !needsPractice()) return;
    const { index } = s;
    emit('skip');
    if (!s) return;
    s.hasSkipped = true;
    enter(index + 1, 1);
  }
  function retry() {
    if (!s) return;
    if (!s.isGone) { enter(s.index, s.direction); return; }
    s.subject.clear();
    const first = s.steps.findIndex(usesItem);
    [...s.completed].filter((i) => i >= first).forEach((i) => s.completed.delete(i));
    enter(first, -1);
  }
  function back(before = s?.index) {
    const seen = s?.trail.filter(({ index }) => index < before).at(-1);
    if (seen) enter(seen.index, -1);
  }

  /* ---------- Finding the target ---------- */

  function setTarget(els) {
    if (els.length === s.els.length && els.every((el, i) => el === s.els[i])) return;
    s.els.forEach((el) => s.resize.unobserve(el));
    els.forEach((el) => s.resize.observe(el));
    s.els = els;
    s.part = null;
    if (s.step.fields) usePart();
    s.named = els.length ? namedIn([s.ui.title.textContent, s.ui.body.textContent].join(' '), s.ui.layer).filter((el) => !isOurs(el)) : [];
    describe(s, isPractice(s.index) ? controls()[0] : null);
  }

  /* ---------- Fields of a form: one step, and the ring goes to the box in use ---------- */

  /** What the ring marks now: the current field with its label, else the whole target. */
  const shown = () => (s?.part?.els.length ? s.part.els : s?.els ?? []);

  function findPart() {
    const { fields, submit } = s.step;
    const active = document.activeElement;
    const parts = fields.map((field) => {
      const [el] = resolve(field.target);
      return el && { ...field, key: field.target, el, isDone: field.done ? Boolean(field.done()) : isFilled(el) };
    }).filter(Boolean);
    const held = parts.find(({ el }) => el.contains(active));
    const open = parts.find((part) => !part.isDone && !part.optional);
    const isTyping = performance.now() - (s.typedAt || 0) < PAUSE;
    if (held && (!held.isDone || open || isTyping)) return held;
    const [button] = submit ? resolve(submit) : [];
    return open || (button && { key: submit, el: button, isSubmit: true }) || null;
  }

  /** Returns true when the ring moved to another field. */
  function usePart() {
    const part = needsPractice() && s.els.length ? findPart() : null;
    if (part?.key === s.part?.key) return false;
    const isFirst = !s.isShownOnce;
    if (!isFirst) s.travel = { ring: s.ui.spot.now(), card: s.ui.card.getBoundingClientRect(), at: performance.now() };
    const own = part && !part.isSubmit ? [...(part.el.labels ?? [])].filter(isShown) : [];
    const labels = own.filter((el) => !el.contains(part.el));
    const around = own.find((el) => el.contains(part.el) && el.offsetWidth < part.el.offsetWidth * 1.6); // <label>Name <input></label>
    s.part = part && { ...part, labels, els: around ? [around] : [part.el, ...labels] };
    Object.assign(s, { key: '', height: 0, isCompact: false });
    render();
    describe(s, controls()[0]);
    if (isFirst) return true;
    if (part && !part.el.contains(document.activeElement)) bringIn();
    announce(s.ui.body.textContent);
    return true;
  }

  /** Tie the instruction to the practice control for screen readers, and undo it later. */
  function describe(session, el) {
    const { id } = session.ui.body;
    const others = (n) => (n.getAttribute('aria-describedby') || '').split(/\s+/).filter((t) => t && t !== id);
    const old = session.described;
    if (old && others(old).length) old.setAttribute('aria-describedby', others(old).join(' '));
    else old?.removeAttribute('aria-describedby');
    el?.setAttribute('aria-describedby', [...others(el), id].join(' '));
    session.described = el;
  }

  function wake() { if (s) { s.still = 0; s.frame ||= requestAnimationFrame(tick); } }
  function tick(now) {
    if (!s) return;
    const seconds = s.clock ? Math.min(0.05, (now - s.clock) / 1000) : 1 / 60;
    s.clock = now;
    s.frame = 0;
    const hasMoved = layout();
    if (!s) return;
    const isGliding = [s.ui.spot.step(seconds), s.ui.glide.step(seconds)].some(Boolean);
    s.still = hasMoved || isGliding ? 0 : s.still + 1;
    if (s.still < SETTLE) s.frame ||= requestAnimationFrame(tick); else s.clock = 0;
  }

  /** Find the target again, then place ring and card. True when something moved. */
  function layout() {
    if (!s) return false;
    if (options.activeWhile && !options.activeWhile()) { exit('context'); return false; }
    const goal = s.isReady ? goalOf(s.step, s.subject) : { els: [] };
    setTarget(goal.els);
    if (goal.way !== s.way) { Object.assign(s, { way: goal.way, also: goal.also, key: '' }); render(); }
    if (s.els.length && s.status !== 'active' && !isSteady()) { wake(); return false; }
    mount();
    if (notice()) return true;
    const isEnough = s.els.length > 0 || isConfirmation();
    if (isEnough) s.lostAt = 0;
    else {
      s.hasWaited = true;
      if (s.status === 'active') { // the app may only be redrawing: change nothing for a moment
        s.lostAt ||= performance.now();
        const left = BLINK - (performance.now() - s.lostAt);
        if (left > 0) { setTimeout(wake, left + 10); return false; }
      }
    }
    if (isEnough && s.status !== 'active') present(); else if (!isEnough && s.status !== 'missing') seek();
    if (s?.step.fields && s.status === 'active') usePart();
    if (s && holdText() !== s.hold) render();
    return s ? place() : false;
  }

  /** A panel that slides in: wait until the target stands still, so the guide never flashes along the way. */
  function isSteady() {
    const [el] = s.els;
    if (!el) return true;
    const isSliding = document.getAnimations().some((one) => one.playState === 'running' && one.effect?.target?.contains?.(el) && !isOurs(one.effect.target)
      && one.effect.getKeyframes().some((frame) => ['transform', 'translate', 'left', 'right', 'top', 'bottom', 'height', 'width', 'inset'].some((key) => key in frame)));
    const { left, top, width, height } = el.getBoundingClientRect();
    const box = [left, top, width, height].map(Math.round).join();
    s.calmFrames = !isSliding && box === s.lastBox ? s.calmFrames + 1 : 0;
    s.lastBox = box;
    return s.hasWaited || isSliding || s.wasSliding ? (s.wasSliding = isSliding || s.calmFrames < 4, !s.wasSliding) : true;
  }

  function seek() {
    if (s.stopSeek) return;
    const session = s;
    const { visit, step } = s;
    if (s.status === 'active') { s.status = 'waiting'; render(); }
    const isSpare = step.optional || s.hasSkipped; // what a skipped practice would have made is not missed
    const poll = setInterval(layout, 200); // for changes no observer reports, such as a media query
    const slow = setTimeout(() => { s.isSlow = true; render(); announce(label('waiting')); }, 400);
    s.gone = s.isShownOnce ? setTimeout(recover, GONE) : 0;
    const limit = setTimeout(() => (s.busy.has(s.index) ? null : isSpare && !s.isShownOnce ? pass() : miss()), step.timeout ?? options.timeout ?? (isSpare ? WAIT / 4 : WAIT));
    s.stopSeek = () => { clearInterval(poll); [slow, session.gone, limit].forEach(clearTimeout); if (s?.visit === visit) s.stopSeek = null; };
    visit.signal.addEventListener('abort', s.stopSeek, { once: true });
  }

  function miss(error) {
    s.stopSeek?.();
    s.status = 'missing'; // a later rerender that brings the target back still resumes the step
    render();
    if (isFocusLost()) focusCard();
    announce(s.ui.status.textContent);
    emit('missing', { error });
  }

  function pass() { // an optional step whose target never came
    s.passed.add(s.index);
    const { direction, index } = s;
    emit('unavailable');
    if (direction > 0) enter(index + 1, 1); else back(index);
  }

  /* ---------- Words ---------- */

  function focusCard() {
    s.ui.live.textContent = '';
    if (s.isInline && !s.ui.strip.isConnected) return;
    s.isSpoken = document.activeElement !== s.ui.card; // moving focus already reads the card out
    s.ui.card.focus({ preventScroll: true });
  }
  function announce(text) { if (s.ui.live.textContent !== text) s.ui.live.textContent = text; }
  function tell(note, tone) { Object.assign(s, { note, tone }); render(); announce(say(note)); }

  const holdText = () => (s.status === 'active' && !needsPractice() && s.step.ready && !s.step.ready(about()) ? say(s.step.readyText) || label('notReady') : '');

  function render() {
    const { ui, step, status } = s;
    const isMissing = status === 'missing';
    const isTask = needsPractice();
    s.hold = holdText();
    const held = document.activeElement;
    put(ui.progress, s.isShownOnce ? label('progress', ...position()) : '');
    put(ui.title, say(step.title));
    const isWin = s.completed.has(s.index) && Boolean(step.success);
    put(ui.body, say((isWin && step.success) || s.part?.body || s.way?.body || step.body));
    put(ui.also, !isWin && s.also ? say(s.also.also ?? s.also.body) : '');
    const isPop = isWin && ui.tick.hidden && s.isShownOnce;
    ui.tick.hidden = !isWin;
    if (isPop && !calm()) ui.tick.animate([{ transform: 'scale(.4)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 420, easing: MOTION.pop });
    const [n, total] = position();
    const isSingle = s.steps.length === 1 && !step.success; // one hint: no count, and Done is its way out
    ui.track.hidden = ui.progress.hidden = isSingle;
    ui.buttons.exit.hidden = isSingle && !isTask && !isMissing && status === 'active';
    ui.track.firstChild.style.transform = `scaleX(${total ? n / total : 0})`;
    put(ui.status, isMissing ? (s.isGone && (say(options.subject.gone) || label('gone'))) || say(step.missing) || label('missing') : s.isSlow && s.tone !== 'busy' ? label('waiting') : s.hold || say(s.note));
    ui.status.dataset.gtTone = isMissing ? 'error' : s.tone;
    for (const [name, button] of Object.entries(ui.buttons)) put(button, label(name === 'next' && isLast() ? 'done' : name === 'retry' && s.isGone ? 'another' : name));
    ui.buttons.back.hidden = !s.trail.some((seen) => seen.index < s.index);
    ui.buttons.retry.hidden = !isMissing;
    ui.buttons.skip.hidden = !isTask || step.skippable === false;
    ui.buttons.next.hidden = isTask || (isMissing && isLast());
    ui.buttons.next.setAttribute('aria-disabled', String(status === 'waiting' || Boolean(s.hold)));
    Object.assign(ui.layer.dataset, { gtStep: step.id, gtStatus: status });
    ui.body.hidden = isMissing && s.isGone;
    if (held?.hidden && ui.card.contains(held)) focusCard();
  }

  /** Call after strings change without a lang or dir change on <html>. */
  function refresh() { if (s) { s.ui.live.textContent = ''; render(); s.key = ''; wake(); } }

  /* ---------- Place ---------- */

  const gap = () => s.step.gap ?? options.gap ?? 4;
  const controls = () => shown().flatMap(focusables).filter((el) => !isOurs(el)); // the target may be the dialog that holds the card
  /** A label is often as wide as the page: mark its words. */
  const look = (el) => (!s.part ? s.step : { fit: s.part.labels.includes(el) ? 'text' : undefined });
  const targetBox = () => union(shown().map((el) => boxOf(el, look(el))));

  /** Help in the page for a task, on a narrow screen, in a panel, or on a busy page. A floating card for a look around. */
  function wantsInline() {
    const wish = s.step.layout ?? options.layout ?? 'auto';
    if (wish !== 'auto') return wish === 'inline';
    if (s.isBuried) return false; // the app's own open panel lies over the page
    if (!s.els.length) return s.isInline ?? viewport().width < NARROW;
    return viewport().width < NARROW || s.steps.some((_, i) => isPractice(i)) || inPanel(s.els[0]) || controlsIn(document).length > 45;
  }

  /** Stay inside an open modal (everything outside it is inert), above it in the top layer. */
  function mount() {
    const { layer, card, strip } = s.ui;
    const modal = [...document.querySelectorAll(MODAL)].filter((el) => !isOurs(el) && isShown(el)).at(-1);
    const popover = canPopover && s.els[0]?.closest(':popover-open');
    const home = modal || popover || read(options.root) || document.body;
    const held = isOurs(document.activeElement) ? document.activeElement : null;
    const isNew = layer.parentNode !== home || !layer.isConnected;
    if (isNew) { home.append(layer); layer.showPopover?.(); }
    const isInline = wantsInline();
    const hasSwitched = isInline !== s.isInline;
    if (hasSwitched) {
      s.isInline = isInline;
      layer.dataset.gtLayout = isInline ? 'inline' : 'floating';
      card.removeAttribute('style');
      s.key = '';
      if (isInline) strip.append(card); else { spotBefore(card, layer); strip.remove(); s.slot = null; }
    }
    const hasMoved = isInline && mountStrip();
    if ((isNew || hasSwitched || hasMoved) && s.isIntroduced && (held || isFocusLost()) && (!isInline || strip.isConnected)) (held?.isConnected && !held.hidden ? held : card).focus({ preventScroll: true });
  }
  /** An open drawer of the app may lie over the strip. Then the card floats beside it. */
  function isCovered() {
    const r = s.ui.card.getBoundingClientRect();
    const y = r.top + r.height / 2;
    if (!s.ui.strip.isConnected || y < 0 || y > window.innerHeight) return false;
    return [0.1, 0.5, 0.9].some((part) => { const hit = document.elementFromPoint(r.left + r.width * part, y); return hit && !isOurs(hit) && !hit.contains(s.ui.strip); });
  }
  const spotBefore = (card, layer) => layer.insertBefore(card, s.ui.live);

  /** Returns true when the strip went to another place in the page. */
  function mountStrip() {
    const { strip } = s.ui;
    if (s.isDown && strip.isConnected) return false; // never move things under a finger
    if (s.slot && !strip.isConnected) { // the app removed the box we were in: from now on, stay outside it
      const keeper = s.slot.chain.find((el) => el.isConnected);
      if (keeper && keeper !== document.body) s.restless.add(keeper);
    }
    const [el] = shown();
    const fixed = say(s.step.slot ?? options.slot);
    if (fixed) return seat({ parent: resolve(fixed)[0] ?? document.body, next: null }, el);
    if (!el) {
      if (strip.isConnected && isShown(strip)) return false;
      if (!s.isSlow && s.status === 'waiting') return false; // no guess before there is something to point at
      const base = read(options.launcher);
      return seat(slotFor(base && isShown(base) ? base : document.body.firstElementChild, s.restless), base);
    }
    const whole = s.els[0];
    const isTall = whole.getBoundingClientRect().height + strip.offsetHeight > viewport().height * 0.85;
    const room = s.slot ? strip.offsetHeight || 160 : 160;
    return seat(slotFor(s.part && isTall ? el : whole, s.restless, room), el);
  }
  function seat(slot, still) {
    const { strip } = s.ui;
    if (slot.next === strip) return false;
    const wasThere = strip.isConnected;
    if (!settle(strip, slot, still)) return false;
    s.slot = { ...slot, chain: ancestors(strip) };
    s.key = '';
    if (!wasThere || s.isShownOnce) fadeIn(strip, { duration: 160 });
    return true;
  }
  const ancestors = (el) => { const list = []; for (let n = el.parentElement; n; n = n.parentElement) list.push(n); return list; };

  /** Bring the target into view, together with the strip when both fit. */
  function bringIn() {
    const [el] = shown();
    if (!s.isInline || !s.ui.strip.isConnected) { reveal(el, targetBox, s.ui.layer); return; }
    const both = () => union([targetBox(), s.ui.strip.getBoundingClientRect()]);
    reveal(el, targetBox, s.ui.layer); // first in its own scroll box, then the page around both
    if (both().height > viewport().height * 0.8) return;
    for (let tries = 0; tries < 2; tries += 1) { // the second look sees a sticky bar that now lies over the strip
      const view = viewport();
      const box = both();
      const bar = coverOf(s.ui.strip, s.ui.strip.getBoundingClientRect(), s.ui.layer)?.getBoundingClientRect();
      const top = box.top - (bar && bar.top < view.height / 2 ? bar.bottom : view.top) - EDGE;
      const push = top < 0 ? top : Math.max(0, Math.min(top, box.bottom - view.bottom + EDGE));
      if (push) scrollerOf(s.ui.strip).scrollBy({ top: push, behavior: 'instant' });
    }
  }

  /** A menu, list or calendar that the target just opened belongs in the light with it. */
  function popups(own, box) {
    const linked = own.flatMap((n) => [n, ...n.querySelectorAll('[aria-expanded="true"]')])
      .map((el) => el.getAttribute('aria-expanded') === 'true' && document.getElementById(el.getAttribute('aria-controls')));
    const isInUse = own.some((el) => el.contains(document.activeElement));
    const isNear = (r) => r.left < box.right + 16 && r.right > box.left - 16 && r.top < box.bottom + 16 && r.bottom > box.top - 16;
    const loose = isInUse ? [...document.querySelectorAll(POPUPS)].filter((el) => !el.contains(own[0]) && isNear(el.getBoundingClientRect())) : [];
    return [...new Set([...linked, ...loose])].filter((el) => el && isShown(el) && !isOurs(el) && el.getBoundingClientRect().height < viewport().height * 0.8);
  }

  /** Everything the card should stay off, by how much it would hurt to hide it. */
  function obstacles() {
    const own = shown();
    const isApart = (el) => !own.some((mine) => mine.contains(el) || el.contains(mine)) && !isOurs(el);
    const list = [];
    const add = (els, weight) => els.forEach((el) => { if (isShown(el) && isApart(el) && !list.some((o) => o.el === el)) list.push({ el, box: el.getBoundingClientRect(), weight }); });
    add(resolve(s.step.avoid), 60);
    add([...document.querySelectorAll(POPUPS)].filter((el) => area(el.getBoundingClientRect()) > 900), 60); // a tiny mark is no menu
    add([...document.querySelectorAll(MESSAGES)].filter((el) => el.textContent.trim()), 60); // a message, or an Undo in it, is never covered
    const active = document.activeElement;
    if (active && active !== document.body) add([active], 50); // focus must stay visible (WCAG 2.4.11)
    add([...s.named, ...own.flatMap((el) => [...(el.labels ?? [])])], 30);
    const context = own[0]?.closest('form, fieldset, dialog, [role="dialog"], [role="group"], [role="toolbar"], table, ul, ol');
    const isNext = (el) => Boolean(own.at(-1).compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING);
    if (!context) add(controlsIn(document).slice(0, 60), 3);
    if (context) controlsIn(context).slice(0, 24).forEach((el) => add([el], isNext(el) ? 5 : 2)); // what comes next matters more than what is done
    return list;
  }

  function place() {
    const { spot: ring, glide, card, layer } = s.ui;
    const view = viewport();
    const free = rect(view.left + EDGE, view.top + EDGE, view.right - EDGE, view.bottom - EDGE);
    const own = shown();
    const bare = own.length ? union(own.map((el) => visiblePart(el, boxOf(el, look(el)), view))) : null;
    const isSeen = Boolean(bare && area(bare));
    const opened = isSeen ? popups(own, bare) : [];
    const box = opened.length ? union([bare, ...opened.map((el) => visiblePart(el, el.getBoundingClientRect(), view)).filter(area)]) : bare;
    const others = isSeen || !own.length ? obstacles() : [];
    const isRtl = getComputedStyle(card).direction === 'rtl';
    const key = JSON.stringify([view, box, others.map((o) => o.box), card.offsetWidth, card.offsetHeight, isRtl]);
    if (key === s.key) return false;
    s.key = key;
    const full = own.length ? targetBox().height : 0;
    if (s.height && full > s.height + 4) { // an error message or menu made the target taller
      s.isTucked = false;
      reveal(own[0], targetBox, layer);
      s.key = '';
    }
    s.height = full;
    card.style.setProperty('--gt-free-inline', `${free.width}px`);
    card.style.setProperty('--gt-free-block', `${Math.min(free.height, Math.max(view.height * 0.6, 180))}px`);
    if (!own.length && !isConfirmation() && !s.isInline) { // nothing to stand beside
      if (!s.wasPlaced && s.status === 'waiting' && !s.isSlow) { card.style.visibility = 'hidden'; s.key = ''; return false; }
      if (s.wasPlaced && s.status !== 'missing') return false; // stay, rather than pass through a corner
    }
    card.style.visibility = '';
    const isHeld = !own.length && s.travel && s.status === 'waiting' && performance.now() - s.travel.at < HOLD;
    if (!isHeld) {
      const corners = own.length === 1 && !opened.length && !(s.part && own[0] !== s.part.el) && s.step.fit !== 'text' && !s.step.region ? own[0] : null;
      const goal = isSeen && options.ring !== false && ringOf({ seen: box, view, gap: gap(), corners });
      const usual = Math.min(10, parseFloat(getComputedStyle(card).borderTopLeftRadius) || 0);
      ring.aim(goal ? { ...goal, view, radii: goal.radii.map((n) => n ?? Math.min(usual, goal.most)) } : null);
    }
    if (s.isInline) {
      const { travel } = s;
      if (s.status === 'active' && !s.isDown && !s.wasSliding && isCovered()) { s.isBuried = true; s.key = ''; mount(); return true; }
      if (!own.length) return true;
      s.travel = null;
      if (travel?.ring && !calm()) ring.from(travel.ring); else if (travel) ring.fade(160);
      if (travel) fadeIn(s.ui.text, { duration: 160 });
      return true;
    }
    const isWide = view.width >= 480;
    layer.dataset.gtNarrow = String(!isWide);
    if (view.height > (s.tightAt ?? 0) + 60) s.isCompact = false; // the keyboard went away
    let spot = null;
    for (const isCompact of s.isCompact ? [true] : [free.height < 330, true]) { // full card first, the short one only when it helps
      layer.dataset.gtCompact = String(isCompact);
      const now = choosePlace({ box: isSeen ? box : null, obstacles: others, free, width: card.offsetWidth, height: card.offsetHeight, isRtl, wish: s.step.placement, far: Math.max(0, gap()) + NEAR, last: s.spot });
      if (!spot || now.overlap + now.hidden < (spot.overlap + spot.hidden) * 0.7) { spot = now; s.isCompact = isCompact; }
      if (!spot.overlap && spot.hidden < 12) break;
    }
    layer.dataset.gtCompact = String(s.isCompact);
    if (s.isCompact) s.tightAt = view.height;
    move(spot, { isSeen, isRtl, glide, ring, card });
    const isSettled = !s.travel;
    if (spot.overlap && !s.isTucked && isSettled) {
      s.isTucked = true;
      tuck(own[0], { box, spot, free, height: card.offsetHeight, layer });
    }
    return true;
  }

  /** Put the card in its place, and let ring and card travel there from where they were. */
  function move(spot, { isSeen, isRtl, glide, ring, card }) {
    const { travel, spot: last } = s;
    const [x, y] = [Math.round(spot.x), Math.round(spot.y)];
    const before = travel?.card ?? (last && last.side !== spot.side ? card.getBoundingClientRect() : null);
    Object.assign(card.style, { left: `${x}px`, top: `${y}px` });
    s.ui.layer.dataset.gtSide = spot.side;
    s.spot = { ...spot, x, y };
    const isWaiting = !isSeen && s.status === 'waiting';
    if (isWaiting && travel) return; // the target is on its way
    s.travel = null;
    if (!s.wasPlaced) {
      s.wasPlaced = true;
      fadeIn(card, { dy: { top: 8, dock: 8 }[spot.side] ?? (spot.side === 'bottom' ? -8 : 0) });
      const { left, top, right, bottom } = ring.nodes[0].getBoundingClientRect();
      if (isSeen && !calm()) ring.from([left - 24, top - 24, right + 24, bottom + 24]);
      ring.fade(MOTION.enter);
      return;
    }
    if (!before) return;
    const [dx, dy] = [before.left - x, before.top - y];
    const isFar = Math.hypot(dx, dy) > MOTION.near;
    const forward = (s.direction < 0 ? -1 : 1) * (isRtl ? -1 : 1);
    if (calm()) {
      glide.rest();
      ring.rest();
      if (travel) { ring.fade(160); fadeIn(card, { duration: 160 }); }
      return;
    }
    glide.rest();
    if (travel?.ring) ring.from(travel.ring); else if (travel) ring.fade(MOTION.enter);
    if (isFar) fadeIn(card, { dx: forward * MOTION.slide }); else glide.from(dx, dy);
    if (travel && !isFar) fadeIn(s.ui.text, { dx: forward * MOTION.slide, duration: MOTION.text });
  }

  /** The tour is over at once. Only a picture of it fades for a moment, out of reach of mouse, keyboard and screen reader. */
  function leave({ layer, strip, unshield }) {
    unshield();
    if (strip.isConnected) {
      const below = strip.nextElementSibling;
      const old = below?.getBoundingClientRect().top;
      strip.remove();
      keepStill(below, old); // the page does not jump under the eyes
    }
    if (document.hidden || options.motion === false) { layer.remove(); return; }
    layer.inert = true;
    layer.querySelectorAll('[id]').forEach((el) => el.removeAttribute('id'));
    layer.animate([{ opacity: 1 }, { opacity: 0 }], { duration: MOTION.leave, easing: 'ease-in', fill: 'forwards' });
    setTimeout(() => layer.remove(), MOTION.leave);
  }

  /* ---------- Keyboard ---------- */

  const hasHostLayer = () => [...document.querySelectorAll(HOST_LAYER)].some((el) => !isOurs(el) && isShown(el));

  function onKey(e, isYielding) {
    if (!s || e.defaultPrevented || e.isComposing) return;
    const { card } = s.ui;
    const active = document.activeElement;
    if (e.key === 'Escape' && !isYielding && !options.yieldEscape?.(e)) { e.preventDefault(); exit('escape'); return; }
    if (e.key !== 'Tab' || !s.els.length) return;
    // In the tab order the card sits just before the target, wherever it is in the DOM.
    const last = focusables(card).filter((el) => el !== card).at(-1);
    const [first] = controls();
    const goal = !e.shiftKey && active === last ? first : e.shiftKey && active === first ? last : null;
    if (goal) { e.preventDefault(); goal.focus(); }
  }

  const tour = {
    id: options.id, start, exit, next, back: () => back(), skip, retry, refresh,
    get state() { return s ? { isActive: true, step: s.step.id, status: s.status, index: s.index } : { isActive: false }; },
  };
  return tour;
}
