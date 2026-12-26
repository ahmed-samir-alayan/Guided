/**
 * Guided Tour strip 3.0.0. MIT. Made by Eng. Ahmed Samir.
 * Help that sits in the page: where a strip fits beside the target, and a shield so that a press on
 * the guide never reaches the app's own "click outside" handlers.
 */
import { isShown, viewport } from './guided-tour-geometry.js';

/** Boxes with their own rules for children, or too tight for a sentence. */
const CLOSED_TO_US = 'ul, ol, dl, table, thead, tbody, tr, td, th, select, p, label, button, a, summary, h1, h2, h3, h4, h5, h6, nav, header, svg, picture, [role="menu"], [role="listbox"], [role="tablist"], [role="toolbar"], [role="grid"], [role="tree"], [role="list"], [role="row"]';
const alike = (el) => [...(el.parentElement?.children ?? [])].some((other) => other !== el && other.tagName === el.tagName && other.className === el.className);

function fits(parent, { isNear }) {
  if (parent.matches(CLOSED_TO_US)) return false;
  const style = getComputedStyle(parent);
  const isWindow = /auto|scroll/.test(style.overflowY) && parent.scrollHeight > parent.clientHeight && !/fixed|absolute/.test(style.position) && !parent.matches('dialog, [role="dialog"], aside');
  if (isWindow) return false; // a small scroll box would cut the strip off
  const isColumn = /^(block|flow-root|list-item)$/.test(style.display)
    || (/flex/.test(style.display) && style.flexDirection.startsWith('column'))
    || (/grid/.test(style.display) && style.gridTemplateColumns.trim().split(/\s+/).length === 1);
  const wide = Math.min(isNear ? 200 : 300, viewport().width * 0.75);
  return isColumn && parent.clientWidth >= wide && (isNear || !alike(parent)); // not into one of many equal boxes
}

/**
 * The nearest place in the flow of the page: straight before the block that holds el, inside its own panel or dialog.
 * restless holds boxes that the app redraws. The strip stays out of them, so a redraw cannot blink it away.
 */
export function slotFor(el, restless = new WeakSet(), room = 160) {
  const search = (how) => {
    for (let block = el; block.parentElement; block = block.parentElement) {
      const parent = block.parentElement;
      const isPanel = /fixed/.test(getComputedStyle(block).position) || block.matches('dialog, [popover], [role="dialog"], [role="alertdialog"]');
      if (isPanel && block !== el) return null;
      if ((fits(parent, how) || parent === document.body) && !restless.has(parent)) {
        const isBar = /sticky|fixed/.test(getComputedStyle(block).position) || block.matches('header, nav');
        return { parent, next: isBar ? block.nextSibling : block };
      }
    }
    return null;
  };
  const best = search({ isNear: false });
  if (best) {
    const top = (best.next instanceof Element ? best.next : best.parent).getBoundingClientRect().top;
    const own = el.getBoundingClientRect();
    const isTogether = Math.min(own.bottom, own.top + viewport().height * 0.4) - top + room < viewport().height * 0.8 && own.top - top > -room; // both in one look
    if (isTogether) return best;
  }
  const near = search({ isNear: true });
  if (near || best) return near ?? best;
  // A panel that is one flat row: after its heading, or first
  const panel = el.closest('dialog, [popover], [role="dialog"], [role="alertdialog"], aside') ?? el.parentElement;
  const heading = [...panel.children].find((child) => child.matches('h1, h2, h3, header'));
  return { parent: panel, next: heading ? heading.nextSibling : panel.firstChild };
}

/** Put node into the slot, and scroll by what it pushed, so the thing under the finger stays there. */
export function settle(node, { parent, next }, still) {
  if (node.parentNode === parent && (node.nextSibling === next || next === node)) return false;
  const old = still?.getBoundingClientRect().top;
  parent.insertBefore(node, next && next.parentNode === parent ? next : null);
  keepStill(still, old);
  return true;
}
export function keepStill(still, old) {
  if (!still || old === undefined || !isShown(still)) return;
  const moved = still.getBoundingClientRect().top - old;
  if (Math.abs(moved) < 1) return;
  for (let box = still.parentElement; box; box = box.parentElement) {
    if (box === document.body || box === document.documentElement) break;
    if (/auto|scroll/.test(getComputedStyle(box).overflowY) && box.scrollHeight > box.clientHeight) { box.scrollTop += moved; return; }
  }
  window.scrollBy({ top: moved, behavior: 'instant' });
}

/* ---------- Shield ---------- */

const owners = new Set();
const isKey = (e) => e.type.startsWith('key');

/**
 * First in line, on window, before the app's own listeners on document. A press on the guide ends here and is handed
 * to the guide. Focus that goes to the guide is not reported as leaving the app's calendar or menu.
 */
function guard(e) {
  if (!owners.size || !(e.target instanceof Node)) return;
  const owner = [...owners].find(({ root }) => root.contains(e.target));
  if (!owner) {
    const isLeavingForUs = /^(focusout|blur)$/.test(e.type) && e.relatedTarget && [...owners].some(({ root }) => root.contains(e.relatedTarget));
    if (isLeavingForUs) e.stopImmediatePropagation();
    return;
  }
  if (isKey(e) && /^(Escape|Tab)$/.test(e.key)) return; // the guide and the app share these two
  const control = e.target.closest?.('button, a[href], input, select, textarea, summary');
  const isForeign = control && !control.dataset.gtAction && !control.onclick; // words given as a Node, with listeners of their own
  if (isForeign) return;
  e.stopImmediatePropagation();
  if (e.type === 'mousedown' && !control?.matches('input, select, textarea')) e.preventDefault(); // focus stays where the person works
  if (isKey(e) && e.key === 'Enter' && e.repeat) e.preventDefault();
  if (e.type === 'click') owner.press(e, control);
}
if (typeof window !== 'undefined') {
  for (const type of ['pointerdown', 'pointerup', 'mousedown', 'mouseup', 'click', 'dblclick', 'touchstart', 'touchend', 'focusin', 'focusout', 'focus', 'blur', 'keydown', 'keyup', 'keypress']) {
    window.addEventListener(type, guard, { capture: true, passive: type.startsWith('touch') });
  }
}
/** press(event, control) gets each click inside root. Returns a function that ends it. */
export function shield(root, press) {
  const owner = { root, press };
  owners.add(owner);
  return () => owners.delete(owner);
}
