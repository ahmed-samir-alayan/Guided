/**
 * Guided Tour geometry 3.0.0. MIT. Made by Eng. Ahmed Samir.
 * Finds targets, measures what the user can see of them, and picks a place for the card.
 * All boxes use client coordinates.
 */
export const EDGE = 12; // px between the card and the viewport edge
export const NEAR = 10; // px between the card and the ring
const FOCUSABLE = 'a[href],button,input,select,textarea,summary,[tabindex],[contenteditable="true"]';

export const parentOf = (el) => el.assignedSlot || el.parentElement || el.getRootNode().host || null;

export function isShown(el, opacityProperty = true) {
  const box = el.getBoundingClientRect();
  if (!el.isConnected || !box.width || !box.height) return false;
  return el.checkVisibility ? el.checkVisibility({ visibilityProperty: true, opacityProperty })
    : getComputedStyle(el).visibility === 'visible';
}

/** Selector: the first visible match, so a twin in a hidden tab is never chosen. Function: element(s). */
export function resolve(target, about) {
  const raw = typeof target === 'function' ? target(about) : target;
  if (typeof raw === 'string') return [...document.querySelectorAll(raw)].filter(isShown).slice(0, 1);
  return (raw instanceof Element ? [raw] : [...(raw || [])]).filter((el) => el && isShown(el));
}

/** Opacity does not matter here: the card can take focus from the first frame of its fade-in. */
export const focusables = (el) => [el, ...el.querySelectorAll(FOCUSABLE)]
  .filter((n) => n.matches(FOCUSABLE) && n.tabIndex >= 0 && !n.matches(':disabled') && isShown(n, false));

export const rect = (left, top, right, bottom) =>
  ({ left, top, right, bottom, width: Math.max(0, right - left), height: Math.max(0, bottom - top) });
export const area = (r) => r.width * r.height;
export const cross = (a, b) =>
  rect(Math.max(a.left, b.left), Math.max(a.top, b.top), Math.min(a.right, b.right), Math.min(a.bottom, b.bottom));
export const union = (list) => rect(
  Math.min(...list.map((r) => r.left)), Math.min(...list.map((r) => r.top)),
  Math.max(...list.map((r) => r.right)), Math.max(...list.map((r) => r.bottom)),
);
const grow = (r, by) => rect(r.left - by, r.top - by, r.right + by, r.bottom + by);
const clamp = (v, min, max) => Math.max(min, Math.min(v, max));

/** What the user can see now: excludes pinch zoom and the soft keyboard. */
export function viewport() {
  const v = window.visualViewport;
  return v ? rect(v.offsetLeft, v.offsetTop, v.offsetLeft + v.width, v.offsetTop + v.height)
    : rect(0, 0, document.documentElement.clientWidth, window.innerHeight);
}

/**
 * fit "text" outlines the wrapped lines, with room for Arabic diacritics and descenders.
 * region(el) marks a part of a canvas, chart, map or same-origin iframe: { x, y, width, height } inside it.
 */
export function boxOf(el, { fit, region } = {}) {
  if (region) {
    const own = el.getBoundingClientRect();
    const part = region(el);
    const [x, y] = [own.left + el.clientLeft + part.x, own.top + el.clientTop + part.y];
    return rect(x, y, x + part.width, y + part.height);
  }
  if (fit !== 'text') return el.getBoundingClientRect();
  const range = document.createRange();
  range.selectNodeContents(el);
  const lines = [...range.getClientRects()].filter(area);
  if (!lines.length) return el.getBoundingClientRect();
  const ink = parseFloat(getComputedStyle(el).fontSize) * 0.2;
  const u = union(lines);
  return rect(u.left, u.top - ink, u.right, u.bottom + ink);
}

/** Cut a box down to what its scroll containers and the viewport show. */
export function visiblePart(el, box, view) {
  let seen = cross(box, view);
  let { position } = getComputedStyle(el);
  for (let p = parentOf(el); p && p !== document.body && position !== 'fixed'; p = parentOf(p)) {
    const s = getComputedStyle(p);
    if (position === 'absolute' && s.position === 'static') continue; // not clipped by this one
    if (s.overflow !== 'visible') seen = cross(seen, p.getBoundingClientRect());
    position = s.position;
  }
  return seen;
}

/** The sticky or fixed host element drawn over the box, if any. */
export function coverOf(el, box, layer) {
  const x = (box.left + box.right) / 2;
  for (const y of [box.top + 2, box.bottom - 2]) {
    const hit = document.elementsFromPoint(x, y).find((n) => !layer.contains(n));
    if (!hit || el.contains(hit) || hit.contains(el)) continue;
    for (let n = hit; n; n = parentOf(n)) if (/sticky|fixed/.test(getComputedStyle(n).position)) return n;
  }
  return null;
}

export function scrollerOf(el) {
  for (let p = parentOf(el); p && p !== document.body; p = parentOf(p)) {
    if (/auto|scroll/.test(getComputedStyle(p).overflowY) && p.scrollHeight > p.clientHeight) return p;
  }
  return document.scrollingElement;
}

/** Scroll only when the target is cut off or under a sticky bar. Leaves focus alone. */
export function reveal(el, measure, layer) {
  const view = viewport();
  const box = measure();
  const seen = visiblePart(el, box, view);
  const isTall = box.height > view.height * 0.6;
  const isSeen = isTall ? seen.height > view.height * 0.4 : area(seen) > area(box) * 0.98 && !coverOf(el, box, layer);
  if (isSeen) return;
  el.scrollIntoView({ block: isTall ? 'start' : 'center', inline: 'nearest', behavior: 'instant' });
  const now = measure();
  const isPart = now.top < view.top || now.bottom > view.bottom; // a region of something larger than the screen
  if (isPart && !isTall) scrollerOf(el).scrollBy({ top: (now.top + now.bottom - view.top - view.bottom) / 2, behavior: 'instant' });
  for (let tries = 0; tries < 2; tries += 1) { // a bar above, then a message below
    const cover = coverOf(el, measure(), layer)?.getBoundingClientRect();
    if (!cover) return;
    const isBelow = cover.top > view.top + view.height / 2;
    scrollerOf(el).scrollBy({ top: isBelow ? measure().bottom - cover.top + EDGE : measure().top - cover.bottom - EDGE, behavior: 'instant' });
  }
}

/** The ring's box and its four corner radii (physical, so already right in RTL). A square corner stays square. */
export function ringOf({ seen, view, gap, corners }) {
  const box = cross(grow(seen, gap), grow(view, -3));
  const style = corners && getComputedStyle(corners);
  const most = Math.min(box.width, box.height) / 2;
  const radii = ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map((corner) => {
    const own = style?.[`border${corner}Radius`].split(' ')[0];
    if (!own) return null; // the caller's default
    const px = own.endsWith('%') ? (parseFloat(own) / 100) * Math.min(seen.width, seen.height) : parseFloat(own);
    return px ? clamp(px + gap, 0, most) : 0;
  });
  return { box, radii, most };
}

/**
 * Try every sensible place and take the one that hides least.
 * Hiding the target costs most, then "obstacles": what the text names, an open menu, the field in use
 * (weight 60 to 30) and other controls of the same form (weight 5 for those still to come, 2 for those before). The wished side only breaks ties.
 */
export function choosePlace({ box, obstacles = [], free, width: w, height: h, isRtl, wish = 'bottom', far = NEAR, last }) {
  const [start, end] = isRtl ? ['right', 'left'] : ['left', 'right'];
  const [atStart, atEnd] = isRtl ? [free.right - w, free.left] : [free.left, free.right - w];
  const docks = [[atEnd, free.bottom - h], [atEnd, free.top], [atStart, free.bottom - h], [atStart, free.top]]
    .map(([x, y], i) => ({ x, y, side: 'dock', cost: 6 + i * 0.1 + (box ? Math.hypot(x + w / 2 - (box.left + box.right) / 2, y + h / 2 - (box.top + box.bottom) / 2) / 300 : 0) })); // far from the target is worse
  const first = { start, end }[wish] || wish;
  const flip = { top: 'bottom', bottom: 'top', left: 'right', right: 'left' };
  const order = [...new Set([first, flip[first], 'bottom', 'top', end, start])];
  const beside = !box ? [] : order.flatMap((side, rank) => {
    const isTall = side === 'left' || side === 'right';
    const along = isTall ? [box.top, (box.top + box.bottom - h) / 2, box.bottom - h]
      : [isRtl ? box.right - w : box.left, (box.left + box.right - w) / 2, isRtl ? box.left : box.right - w];
    return along.map((at, i) => ({
      side, cost: rank + i * 0.1,
      x: isTall ? (side === 'left' ? box.left - far - w : box.right + far) : clamp(at, free.left, Math.max(free.left, free.right - w)),
      y: isTall ? clamp(at, free.top, Math.max(free.top, free.bottom - h)) : (side === 'top' ? box.top - far - h : box.bottom + far),
    }));
  }).filter((p) => p.x >= free.left - 1 && p.y >= free.top - 1 && p.x + w <= free.right + 1 && p.y + h <= free.bottom + 1);
  const price = (p) => {
    const own = rect(p.x, p.y, p.x + w, p.y + h);
    const overlap = box ? area(cross(box, own)) : 0;
    const hidden = obstacles.reduce((sum, o) => { const part = area(cross(o.box, own)) / (area(o.box) || 1); return sum + (part > 0.02 ? o.weight * (0.4 + 0.6 * part) : 0); }, 0);
    const isLast = last && Math.abs(last.x - p.x) < 2 && Math.abs(last.y - p.y) < 2;
    return { ...p, overlap, hidden, cost: p.cost + hidden + (overlap ? 200 + (800 * overlap) / area(box) : 0) - (isLast ? 0.5 : 0) };
  };
  return [...beside, ...docks].map(price).reduce((best, p) => (p.cost < best.cost ? p : best));
}

/** Little room (small popup, open keyboard): scroll the target away from the docked card. */
export function tuck(el, { box, spot, free, height, layer }) {
  if (box.height + height + NEAR * 2 > free.height) return;
  const cover = coverOf(el, rect(box.left, free.top, box.right, free.top + 4), layer);
  const line = cover ? cover.getBoundingClientRect().bottom + EDGE : free.top;
  const isCardLow = spot.y > free.top;
  scrollerOf(el).scrollBy({ top: isCardLow ? box.top - line : box.bottom - free.bottom, behavior: 'instant' });
}

const CONTROL = 'button, a[href], input:not([type="hidden"]), select, textarea, summary, [role="button"], [role="tab"], [role="switch"], [role="option"], [role="menuitem"], [role="link"]';
export const controlsIn = (root) => [...root.querySelectorAll(CONTROL)].filter((el) => isShown(el));
export const wordsOf = (el) => (el.getAttribute('aria-label') || el.labels?.[0]?.textContent || el.innerText || el.value || '').replace(/\s+/g, ' ').trim();

/** Controls that the card's own text names, so that the card never covers what it talks about. */
export function namedIn(text, layer) {
  const said = text.replace(/\s+/g, ' ');
  return controlsIn(document).filter((el) => {
    if (layer.contains(el)) return false;
    const words = wordsOf(el);
    return words.length > 2 && words.length < 60 && said.includes(words);
  }).slice(0, 8);
}

function isDarkPage() {
  const back = [document.body, document.documentElement].map((el) => getComputedStyle(el).backgroundColor).find((c) => !/^(transparent|rgba\(.*, 0\))$/.test(c));
  if (!back) return false;
  const c = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d');
  if (!c) return false;
  c.fillStyle = back;
  c.fillRect(0, 0, 1, 1);
  const [red, green, blue] = c.getImageData(0, 0, 1, 1).data;
  return red * 0.3 + green * 0.59 + blue * 0.11 < 110;
}
/** A dark page that never set color-scheme would otherwise get a white card. */
export function matchTheme(el) {
  if (getComputedStyle(document.documentElement).colorScheme === 'normal') el.style.colorScheme = isDarkPage() ? 'dark' : 'light';
}
