/**
 * Guided Tour motion 3.0.0. MIT. Made by Eng. Ahmed Samir.
 * The ring and dim are twelve small pieces moved by transform only, so a glide costs no layout.
 * Springs start from wherever things are, so a quick second press never waits and never jumps.
 */
export const MOTION = {
  lead: 0.26, // s, response of the ring edge in front
  trail: 0.36, // s, response of the edge behind: the ring stretches toward the next target
  card: 0.32, // s, response of the card
  near: 260, // px, a farther card fades in at its new place instead of crossing the page
  slide: 10, // px, how far text and a far card slide, toward the reading direction
  enter: 200, leave: 120, text: 220, // ms
  out: 'cubic-bezier(.16, 1, .3, 1)',
  pop: 'linear(0, .36 12%, .82 28%, 1.06 45%, 1.09 55%, 1.03 72%, .995 86%, 1)', // a spring with one soft overshoot
};

export const isCalm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** One value that returns to 0. Exact for any frame rate. damping 1 = no overshoot. */
function spring(response, damping = 1) {
  let [x, v] = [0, 0];
  const w = () => (2 * Math.PI) / response;
  return {
    get x() { return x; },
    set(value, speed = v, time = response) { x = value; v = speed; response = time; },
    step(dt) {
      if (!x && !v) return false;
      const k = w();
      const fade = Math.exp(-damping * k * dt);
      if (damping < 1) {
        const f = k * Math.sqrt(1 - damping * damping);
        const b = (v + damping * k * x) / f;
        const [c, s] = [Math.cos(f * dt), Math.sin(f * dt)];
        [x, v] = [fade * (x * c + b * s), fade * (v * c - (f * x + damping * k * b) * s)];
      } else {
        const b = v + k * x;
        [x, v] = [(x + b * dt) * fade, (v - k * b * dt) * fade];
      }
      if (Math.abs(x) < 0.4 && Math.abs(v) < 12) [x, v] = [0, 0];
      return true;
    },
  };
}

const UNIT = 20; // px, the size of a piece before scaling. Larger than 1, so that its edges stay sharp at 125% and 150%
const EDGE_NAMES = ['left', 'top', 'right', 'bottom'];

/** Ring + dim. The goal may move (scrolling) and the drawing stays glued to it; only "travel" glides. */
export function createSpot(layer) {
  const box = Object.assign(document.createElement('div'), { className: 'gt-ring', hidden: true }); // the ring's true box, for reading
  const art = Object.assign(document.createElement('div'), { className: 'gt-spot', hidden: true });
  const piece = (kind) => art.appendChild(Object.assign(document.createElement('i'), { className: `gt-${kind}` }));
  const shades = [0, 1, 2, 3].map(() => piece('shade'));
  const lines = [0, 1, 2, 3].map(() => piece('line'));
  const corners = [0, 1, 2, 3].map(() => piece('corner'));
  const off = EDGE_NAMES.map(() => spring(MOTION.trail, 0.86));
  let goal = null;
  let drawn = '';

  const now = () => goal && EDGE_NAMES.map((name, i) => goal.box[name] + off[i].x);

  function draw() {
    if (!goal) return;
    const dots = window.devicePixelRatio || 1;
    const snap = (n) => Math.round(n * dots) / dots; // whole device pixels: no seams, no blur
    const { view, radii } = goal;
    let [l, t, r, b] = now().map(snap);
    [r, b] = [Math.max(r, l + 8), Math.max(b, t + 8)];
    const key = [l, t, r, b, view.right, view.bottom, ...radii].join();
    if (key === drawn) return;
    drawn = key;
    const most = Math.min(r - l, b - t) / 2;
    const thick = Math.max(1 / dots, snap(2));
    const size = radii.map((n) => (n < 3 ? 0 : snap(Math.min(n, most)))); // corner pieces, clockwise from top left. A square corner needs none
    const put = (el, x, y, w, h) => { el.style.transform = `translate(${x}px, ${y}px) scale(${Math.max(0, w / UNIT)}, ${Math.max(0, h / UNIT)})`; };
    const [x0, y0, x1, y1] = [view.left - 200, view.top - 200, view.right + 200, view.bottom + 200]; // beyond the edge, for rubber-band scrolling
    put(shades[0], x0, y0, x1 - x0, t - y0);
    put(shades[1], x0, b, x1 - x0, y1 - b);
    put(shades[2], x0, t, l - x0, b - t);
    put(shades[3], r, t, x1 - r, b - t);
    put(lines[0], l + size[0], t, r - l - size[0] - size[1], thick);
    put(lines[1], r - thick, t + size[1], thick, b - t - size[1] - size[2]);
    put(lines[2], l + size[3], b - thick, r - l - size[2] - size[3], thick);
    put(lines[3], l, t + size[0], thick, b - t - size[0] - size[3]);
    [[l, t], [r - size[1], t], [r - size[2], b - size[2]], [l, b - size[3]]].forEach(([x, y], i) => {
      const { style, dataset } = corners[i];
      if (dataset.size !== String(size[i])) {
        dataset.size = size[i];
        style.width = style.height = `${size[i]}px`;
        style.setProperty('--r', `${size[i]}px`);
        style.setProperty('--t', `${thick}px`);
      }
      corners[i].hidden = !size[i];
      style.transform = `translate(${x}px, ${y}px)`;
    });
  }

  return {
    nodes: [box, art],
    /** Where the ring belongs now. null hides it. */
    aim(next) {
      box.hidden = art.hidden = !next;
      if (!next) { goal = null; drawn = ''; return; }
      goal = next;
      Object.assign(box.style, { left: `${next.box.left}px`, top: `${next.box.top}px`, width: `${next.box.width}px`, height: `${next.box.height}px` });
      box.style.borderRadius = next.radii.map((n) => `${n}px`).join(' ');
      draw();
    },
    /** Call before the first aim() of a new target, with the box it leaves. */
    from(old) {
      if (!goal || !old) return;
      const [dx, dy] = [goal.box.left + goal.box.right - old[0] - old[2], goal.box.top + goal.box.bottom - old[1] - old[3]];
      const isFront = [dx < 0, dy < 0, dx >= 0, dy >= 0];
      off.forEach((s, i) => s.set(old[i] - goal.box[EDGE_NAMES[i]], undefined, isFront[i] ? MOTION.lead : MOTION.trail));
      drawn = '';
      draw();
    },
    now,
    rest() { off.forEach((s) => s.set(0, 0)); drawn = ''; draw(); },
    step(dt) { const isMoving = off.map((s) => s.step(dt)).some(Boolean); if (isMoving) draw(); return isMoving; },
    fade(duration) { if (!art.hidden) art.animate([{ opacity: 0 }, { opacity: 1 }], { duration, easing: 'ease-out' }); },
    /** The practice worked: the ring breathes out once. */
    cheer() {
      if (!goal || isCalm()) return;
      const wave = Object.assign(document.createElement('i'), { className: 'gt-wave' });
      Object.assign(wave.style, { left: box.style.left, top: box.style.top, width: box.style.width, height: box.style.height, borderRadius: box.style.borderRadius });
      layer.append(wave);
      const grow = Math.min(1.25, 1 + 28 / Math.max(goal.box.width, 1));
      const tall = Math.min(1.6, 1 + 28 / Math.max(goal.box.height, 1));
      wave.animate([{ opacity: 0.9, transform: 'none' }, { opacity: 0, transform: `scale(${grow}, ${tall})` }], { duration: 520, easing: MOTION.out }).onfinish = () => wave.remove();
      setTimeout(() => wave.remove(), 700); // a hidden tab never finishes an animation
    },
  };
}

/** The card keeps its real place in left/top and catches up by transform. */
export function createGlide(card) {
  const [x, y] = [spring(MOTION.card), spring(MOTION.card)];
  const draw = () => { card.style.transform = x.x || y.x ? `translate(${x.x.toFixed(1)}px, ${y.x.toFixed(1)}px)` : ''; };
  return {
    from(dx, dy) { x.set(x.x + dx); y.set(y.x + dy); draw(); },
    rest() { x.set(0, 0); y.set(0, 0); draw(); },
    step(dt) { const isMoving = [x.step(dt), y.step(dt)].some(Boolean); if (isMoving) draw(); return isMoving; },
  };
}

/** Fade and slide in. Calm: fade only. */
export function enter(el, { dx = 0, dy = 0, duration = MOTION.enter } = {}) {
  const from = isCalm() ? { opacity: 0 } : { opacity: 0, translate: `${dx}px ${dy}px` };
  el.animate([from, isCalm() ? { opacity: 1 } : { opacity: 1, translate: '0px 0px' }], { duration, easing: MOTION.out });
}
export function shake(el) {
  if (!isCalm()) el.animate([0, -5, 4, -2, 0].map((n) => ({ translate: `${n}px 0px` })), { duration: 260, easing: 'ease-out' });
}

/* ---------- Haptics ---------- */

/** ms on, off, on. Short on purpose: a clear tick is 10 to 20 ms, longer feels like a buzz. */
export const HAPTICS = { step: 8, success: [12, 70, 18], blocked: [16, 50, 16], warning: 30 };

/**
 * Android browsers only. Safari has no vibration and Firefox on desktop removed it, so this is
 * always an extra on top of what the eye and the screen reader get. Silent until a real press.
 */
export function feel(kind, isOn) {
  if (!(typeof isOn === 'function' ? isOn() : isOn) || !navigator.vibrate || navigator.userActivation?.hasBeenActive === false) return false;
  return navigator.vibrate(HAPTICS[kind]);
}
