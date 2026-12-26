/**
 * Guided Tour auditor 3.0.0, browser side. MIT. Made by Eng. Ahmed Samir.
 * Paste or inject into a running page. Works with the bundled engine, driver.js, React Joyride,
 * or any tour through custom selectors. It reads the page and changes nothing.
 *
 *   GuidedAudit.begin('guided')                      before opening the tour
 *   await GuidedAudit.check({ id, target })          at each step; returns findings
 *   GuidedAudit.end({ launcher })                    after the tour closed
 *   await GuidedAudit.run({ open, launcher, steps }) walks the whole tour with DOM clicks
 * The bundled engine lists its own steps and targets, so "steps" is only needed for other engines.
 *
 * A finding is { step, check, level: 'fail' | 'warn', detail, fix }.
 */
(() => {
  if (typeof window === 'undefined') { // started with node by mistake, or asked for help
    console.log('Runs inside a web page, not in Node. Inject this file with a browser tool, then:\n'
      + "  await GuidedAudit.run({ engine: 'guided', open: '#help', launcher: '#help' })\n"
      + 'It returns { ok, checks, findings }. For real clicks, sizes and directions use audit_tour.py --help.');
    process.exit(process.argv.includes('--help') ? 0 : 2);
  }
  const ENGINES = {
    guided: {
      card: '.gt-card', ring: '.gt-ring', extra: '.gt-layer', next: '[data-gt-action="next"]',
      exit: '[data-gt-action="exit"]', skip: '[data-gt-action="skip"]', step: '.gt-layer[data-gt-status="active"]',
    },
    driver: { card: '.driver-popover', ring: null, extra: '.driver-overlay', next: '.driver-popover-next-btn', exit: '.driver-popover-close-btn', active: '.driver-active-element' },
    joyride: {
      card: '.react-joyride__tooltip', ring: null, extra: '.react-joyride__overlay', next: '.react-joyride__tooltip [data-action="primary"]',
      exit: '.react-joyride__tooltip [data-action="skip"], .react-joyride__tooltip [data-action="close"]',
    },
  };
  const FIXES = {
    'one-card': 'Close the old card before showing the next.',
    'target-found': 'The selector is wrong, or the part is not on the page yet. Copy a selector from survey.py, or open the part in "prepare".',
    'target-visible': 'Open its panel, tab or menu first: as a practice step, or in "prepare".',
    'target-unique': 'Add data-tour to the right one and target that.',
    'card-in-view': 'Shorten the text, or let the engine place the card.', 'card-text-fits': 'Let long words wrap, and set no fixed width.',
    'exit-visible': 'Add a visible exit with words.', 'button-reachable': 'Move the card, or raise it above what covers it.',
    'button-named': 'Give it text or an aria-label.', 'button-size': 'Make it at least 24x24 px, and 44 px high on phones.',
    'button-keyboard': 'Use a real <button>.', 'text-contrast': 'Use a stronger text color: 4.5:1 for normal text.',
    'focus-kept': 'Move focus to the card when the focused control goes away.', 'focus-visible': 'Keep the card off the field in use.',
    'card-direction': 'Let the card inherit dir from the page.', 'no-page-overflow': 'Use position: fixed for the layer.',
    'target-in-view': 'Scroll it into view when the step opens.', 'target-whole': 'Scroll it out from under the sticky bar, or ring a smaller part.',
    'card-off-target': 'Shorten the text, ring a smaller part, or split the step. For a form use "fields".',
    'target-clickable': 'Set pointer-events: none on the dim layer, or scroll the control out from under what covers it.',
    'ring-visible': 'Draw a ring, or say why there is none.', 'ring-on-target': 'Target the element whose border you see, and measure again after layout changes.',
    'ring-contrast': 'Set --gt-ring to a color with 3:1 against the page.', 'nothing-left': 'Remove card, ring and dim on every way out.',
    'page-restored': 'Undo what the tour changed on the page.', 'launcher-named': 'Give the launcher text or an aria-label.',
    'focus-returned': 'Focus the launcher when the tour closes.', 'step-opens': 'Check the step before it, its target, and "prepare".',
    'label-on-screen': 'Copy the label from the screen, letter by letter, in the language shown. If the list is empty, say what to do first.',
    'named-visible': 'Keep the card off everything its text names, or name only what is ringed.',
    'ring-covers-all': 'Ring the whole list when the text says "any" or "each".',
    'blocked-look': 'Give [aria-disabled="true"] a flat gray look. A host class often styles only :disabled.',
    'claims-after-skip': 'Tie the step to the practice: after: "<practice id>", with otherwise: { body } if it should still show.',
    'progress-unique': 'Count the cards people see, so that no two share a number.', 'motion-calm': 'Under prefers-reduced-motion use a fade only.',
    'motion-cheap': 'Animate transform and opacity only.', 'motion-smooth': 'Look for layout work in each frame. Run it again on a quiet machine before you trust this.',
    'one-form-step': 'Use "fields" so that the ring goes field by field, or split the step.', 'opens-by-itself': 'Start only from a press on the launcher.',
    'result-visible': 'Ring the new item on the next step, or scroll it into view.', 'replay': 'Reset what the tour remembers, and let steps cope with work that is already done.',
    'escape-order': 'On Escape close the open menu first. Close the tour on the next press.', 'after-cancel': 'When the target goes away, return to the step that opens it.',
    'failure-stays': 'Move on from the app\'s own success, never from the click. Keep the step open after a failure.',
    'failure-shown': 'Send the failure event, so that the card can say what to do.',
    'late-save': 'Match the id of the save, as watchOperation does.',
    'card-click': 'Stop pointerdown, mousedown, click and touchstart on the tour layer, or tell the app that the card is not outside.',
    'card-closes-popup': 'Keep events of the card away from the app. The bundled engine does. With another engine stop them in the capture phase on window.',
    'message-covered': 'Never cover a message or its Undo. Use layout: "inline" on this screen.', 'control-covered': 'Use layout: "inline", where help takes its own room.',
    'follows-item': 'Give the tour a subject: { items, id, place }, and point later steps at it with item.', 'undo-leads-back': 'Tie the later step with after, and let doneWhen read the state, so that Undo makes it false.',
    'blinks': 'Keep the same card through a redraw of the app, and mount it outside the box that is redrawn.', 'flashes': 'Show the step only when its target stands still.',
    'early-action': 'Use "watch" or "doneWhen" on that step, or join the two steps.', 'app-result': 'The app did not show its result. Check the action, the test data, and "expect".',
    'launcher-works': 'Check "open" in the config and the click handler.', 'tour-closes': 'Handle this way out.', 'next-works': 'See what blocks Next.',
    'practice-works': 'A person could not do this action either. See what covers or hides the control.', 'skip-works': 'Show Skip practice, or give the auditor "do" actions.',
    'no-script-errors': 'Fix the error first.',
  };
  let engine = ENGINES.guided;
  let before = null;
  let opened = null; // the bundled tour, kept to read how it ended

  const all = (selector) => (selector ? [...document.querySelectorAll(selector)] : []);
  const isShown = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && (el.checkVisibility ? el.checkVisibility({ visibilityProperty: true, opacityProperty: true }) : true);
  };
  const shown = (selector) => all(selector).filter(isShown);
  const box = (l, t, r, b) => ({ left: l, top: t, right: r, bottom: b, width: Math.max(0, r - l), height: Math.max(0, b - t) });
  const cross = (a, b) => box(Math.max(a.left, b.left), Math.max(a.top, b.top), Math.min(a.right, b.right), Math.min(a.bottom, b.bottom));
  const area = (r) => r.width * r.height;
  const round = (r) => [r.left, r.top, r.right, r.bottom].map(Math.round).join(',');
  const name = (el) => (el ? `<${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${el.classList[0] ? `.${el.classList[0]}` : ''}>` : 'nothing');
  const view = () => {
    const v = window.visualViewport;
    return box(v.offsetLeft, v.offsetTop, v.offsetLeft + v.width, v.offsetTop + v.height);
  };
  const visiblePart = (el) => {
    let seen = cross(el.getBoundingClientRect(), view());
    let { position } = getComputedStyle(el);
    for (let p = el.parentElement; p && p !== document.body && position !== 'fixed'; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (position === 'absolute' && s.position === 'static') continue;
      if (s.overflow !== 'visible') seen = cross(seen, p.getBoundingClientRect());
      position = s.position;
    }
    return seen;
  };
  const rgba = (color) => { // any CSS color, through a canvas pixel
    const c = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
    c.fillStyle = color;
    c.fillRect(0, 0, 1, 1);
    return [...c.getImageData(0, 0, 1, 1).data];
  };
  const luminance = ([r, g, b]) => [r, g, b].map((v) => v / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
  const contrast = (a, b) => { const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05); };
  const backdrop = (el) => {
    for (let n = el; n; n = n.parentElement) { const c = rgba(getComputedStyle(n).backgroundColor); if (c[3] === 255) return c; if (c[3] > 0) return null; }
    return null;
  };

  const tour = () => (engine === ENGINES.guided ? document.querySelector(engine.extra)?.guidedTour : null);
  const targetOf = (step) => (step.target && !step.isPart ? shown(step.target)[0] : tour()?.target()[0]);

  /** The steps of the open tour, with what the config adds to each. */
  function steps(listed = []) {
    if (!tour()) return listed;
    opened = tour();
    const own = tour().steps.map((step) => ({
      id: step.id, fit: step.fit, isPart: Boolean(step.fields || step.region || step.item || step.ways), usesItem: Boolean(step.item || step.ways?.some((way) => way.item)), isPractice: Boolean(step.watch || step.doneWhen),
      ...(typeof step.target === 'string' ? { target: step.target } : {}), ...listed.find((extra) => extra.id === step.id),
    }));
    const unknown = listed.filter((extra) => !own.some((step) => step.id === extra.id)).map((extra) => extra.id);
    if (unknown.length) throw new Error(`The tour has no step "${unknown.join('", "')}". It has: ${own.map((step) => step.id).join(', ')}`);
    return own;
  }

  /** What the learner is looking at. Changes when the tour moves; empty when it is closed. */
  const place = () => {
    const layer = tour() && document.querySelector(engine.extra);
    if (layer) return `${layer.dataset.gtStep}|${layer.dataset.gtStatus}|${document.querySelector('.gt-progress')?.textContent ?? ''}`;
    const card = shown(engine.card)[0];
    return card ? `${card.innerText}|${round(card.getBoundingClientRect())}` : '';
  };
  const isOff = (el) => el.disabled || el.getAttribute('aria-disabled') === 'true';
  const canPressNext = () => shown(engine.next).some((el) => !isOff(el));
  /** "complete", or why the tour closed before its end. */
  const ending = () => opened?.ended || 'unknown';
  const isInTarget = (el, step) => Boolean(targetOf(step)?.contains(el));

  const snapshot = () => ({
    html: [document.documentElement, document.body].map((el) => `${el.className}|${el.getAttribute('style') || ''}`).join('||'),
    inert: all('[inert], body > [aria-hidden="true"]').length,
    described: all('[aria-describedby*="gt-"]').length,
    children: document.body.childElementCount,
    overflow: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
  });

  function begin(kind = 'guided') {
    engine = typeof kind === 'string' ? ENGINES[kind] : kind;
    if (!engine?.card || !engine.exit) throw new Error(`Unknown engine. Use ${Object.keys(ENGINES).join(', ')}, or { card, exit, next, ring } selectors.`);
    before = snapshot();
    return true;
  }

  /** Wait until the card stops moving. */
  async function settle(limit = 3000) {
    const until = performance.now() + limit;
    let last = '';
    let still = 0;
    while (performance.now() < until && still < 8) {
      await new Promise((ok) => { setTimeout(ok, 25); });
      const now = [...shown(engine.card), ...shown(engine.ring)].map((el) => round(el.getBoundingClientRect())).join('|');
      still = now && now === last ? still + 1 : 0;
      last = now;
    }
    return still >= 8;
  }

  /* ---------- Words: does the card talk about what is really there? ---------- */

  const clean = (text) => (text || '').replace(/\s+/g, ' ').trim();
  const KEYS = /^(?:(?:enter|return|escape|esc|tab|space|shift|ctrl|control|cmd|command|alt|option|delete|backspace)(?:$|[+.]|\s+(?:key|bar|to|again|twice|or|and)\b)|arrow )/i;
  const VERBS = /(?:\b(?:press|click|tap|choose|select|open|hit)(?: on)?(?: the)?|(?:اضغط|انقر|اختر|افتح)(?: على| زر)*)\s+/giu;
  const ANY = /\b(?:press|click|tap|choose|select|open|pick|use)\b[^.!?]*\b(?:any|each|every|one of the)\b|(?:اضغط|انقر|اختر|افتح)[^.!؟]*\s(?:أي|أيّ|كل|أحد)\s/iu;
  const CLAIMS = /\b(?:is|are|was|were|has been|have been|been|now|you(?:'ve| have)|it'?s) (?:now |just |successfully )?(?:saved|sent|created|added|published|uploaded|recorded|done|finished|completed|booked|lent|in the list|on the (?:list|sheet|board))\b|\b(?:saved|created|added|published|uploaded) (?:it|your first|successfully)\b|\byour (?:new|first) [\w ]{2,30} (?:is|appears|shows)\b|(?:تم|تمّ) (?:حفظ|إرسال|إضافة|إنشاء|تسجيل|نشر|رفع)|(?:حُفظ|أُضيف|أُرسل|أصبح)/iu;

  /** The card's own words, without its buttons. */
  function wordsOf(card) {
    const own = engine === ENGINES.guided ? [...card.querySelectorAll('.gt-title, .gt-body')] : [];
    if (own.length) return { text: clean(own.map((el) => el.innerText).join('. ')), strong: own.flatMap((el) => [...el.querySelectorAll('b, strong')]).map((el) => clean(el.innerText)) };
    const copy = card.cloneNode(true);
    copy.querySelectorAll('button, a[href], [role="button"], footer').forEach((el) => el.remove());
    copy.querySelectorAll('p, div, h1, h2, h3, h4, li, br').forEach((el) => el.append(' '));
    return { text: clean(copy.textContent), strong: [...copy.querySelectorAll('b, strong')].map((el) => clean(el.textContent)) };
  }

  /** Every short text a person could look for: labels, buttons, headings, names of icons. */
  function labels(card) {
    const list = [];
    for (const el of document.querySelectorAll('button, a[href], summary, label, legend, option, h1, h2, h3, h4, th, td, li, input, select, textarea, [role], [aria-label]')) {
      if (card.contains(el) && !el.matches('button')) continue;
      const own = [el.innerText, el.getAttribute('aria-label'), el.placeholder, el.matches('input[type="submit"], input[type="button"]') ? el.value : ''];
      for (const text of own.map(clean)) if (text && text.length < 70) list.push({ text: text.replace(/\s*[:*]$/, ''), el, isShown: isShown(el) || (el.matches('option') && isShown(el.closest('select') ?? el)) });
    }
    return list;
  }

  function checkWords(card, step, test) {
    const { text: seen, strong } = wordsOf(card);
    // A form step shows one field's words at a time. Read the rest from the step itself.
    const raw = tour()?.steps.find((one) => one.id === step.id);
    const more = raw?.fields ? [raw.body, ...raw.fields.map((f) => f.body)].map((v) => (typeof v === 'function' ? v() : v)).filter((v) => typeof v === 'string') : [];
    const text = [...new Set([seen, ...more])].join(' ');
    const list = labels(card);
    const quoted = [...text.matchAll(/“([^”]{2,50})”|"([^"]{2,50})"|«([^»]{2,50})»|(?<![\p{L}\d])['‘]([^'’]{2,50})['’](?![\p{L}\d])/gu)].map((m) => clean(m.slice(1).find(Boolean)));
    const named = [];
    const say = (words, isExact) => {
      if (KEYS.test(words) || /^[\d.,\s]+$/.test(words)) return;
      const fits = (one) => (isExact ? one.text === words : one.text.length > 1 && (words === one.text || words.startsWith(`${one.text} `) || new RegExp(`^${one.text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\d])`, 'u').test(words)));
      const hits = list.filter(fits);
      const best = hits.find((one) => one.isShown) ?? hits[0];
      if (best?.isShown) { named.push(...hits.filter((one) => one.isShown).map((one) => one.el)); return; }
      const lower = words.toLowerCase();
      const near = list.find((one) => one.isShown && (isExact ? one.text.toLowerCase() === lower : lower.startsWith(one.text.toLowerCase()) && one.text.length > 2))
        ?? list.find((one) => one.isShown && one.text.length > 3 && one.text.split(' ')[0].toLowerCase() === lower.split(/[ .,]/)[0]);
      const what = isExact ? words : words.split(' ').slice(0, 3).join(' ');
      test(false, 'label-on-screen', best ? `the text says "${best.text}", but it is hidden now` : `the text says "${what}", which is not on the screen${near ? `. The screen says "${near.text}"` : ''}`, isExact || best || near ? 'fail' : 'warn');
    };
    [...new Set([...quoted, ...strong])].forEach((words) => say(words, true));
    for (const match of text.matchAll(VERBS)) {
      const rest = text.slice(match.index + match[0].length).split(/[.,;:!?،؛]\s|[.!?]$/)[0];
      const isLabel = /^[\p{Lu}+]/u.test(rest) || (/^\p{Script=Arabic}/u.test(rest) && list.some((one) => rest.startsWith(one.text)));
      if (isLabel && !/^["“«'‘]/.test(rest)) say(clean(rest), false);
    }
    const c = card.getBoundingClientRect();
    for (const el of new Set(named)) {
      if (!el.matches('button, a[href], input, select, textarea, label, summary, [role="button"], [role="tab"], [role="switch"]') || card.contains(el)) continue;
      const part = visiblePart(el);
      const isLater = more.length && !seen.includes(clean(el.innerText));
      if (area(part) && !isLater) test(area(cross(part, c)) / area(part) < 0.05, 'named-visible', `the card hides "${clean(el.innerText || el.getAttribute('aria-label')).slice(0, 40)}", which its text names`);
    }
    const target = targetOf(step);
    if (target && ANY.test(text)) {
      const alike = [...(target.parentElement?.children ?? [])].filter((el) => el !== target && el.tagName === target.tagName && el.className === target.className && isShown(el));
      const rows = target.closest('li, tr, [role="listitem"], [role="row"]');
      const others = rows ? [...rows.parentElement.children].filter((el) => el !== rows && el.tagName === rows.tagName && isShown(el)) : alike;
      test(!others.length || (tour()?.target().length ?? 1) > 1, 'ring-covers-all', `the text allows any of them, but the ring marks one of ${others.length + 1}`);
      const container = (rows ?? target).parentElement;
      if (others.length && container) test(area(cross(visiblePart(container), c)) / (area(visiblePart(container)) || 1) < 0.15, 'named-visible', 'the card hides other items that the text invites people to use');
    }
    return text;
  }
  /** A quiet spot on the card, to press as people do by accident. */
  function cardSpot() {
    const card = shown(engine.card)[0];
    const words = card && [...card.querySelectorAll('p, h1, h2, h3, h4, div, span')].find((el) => isShown(el) && el.textContent.trim() && !el.closest('button, a') && !el.querySelector('button, a'));
    if (!words) return null;
    const r = words.getBoundingClientRect();
    return [r.left + Math.min(12, r.width / 2), r.top + r.height / 2];
  }
  const isTargetShown = (step) => !step.target || (step.isPart ? Boolean(shown(step.target).length) : Boolean(targetOf(step)));

  /** Used on the path where practice was skipped. */
  const claim = () => { const card = shown(engine.card)[0]; const hit = card && wordsOf(card).text.match(CLAIMS); return hit ? hit[0] : ''; };

  async function check(step) {
    await settle();
    const found = [];
    const add = (level, id, detail) => found.push({ step: step.id || step.target, check: id, level, detail, fix: FIXES[id] });
    const test = (ok, id, detail, level = 'fail') => { found.count = (found.count || 0) + 1; if (!ok) add(level, id, detail); };
    const cards = shown(engine.card);
    test(cards.length === 1, 'one-card', `${cards.length} visible tour cards`);
    const card = cards[0];
    const matches = step.target ? shown(step.target) : [];
    if (step.target) {
      test(all(step.target).length > 0, 'target-found', `"${step.target}" matches nothing`);
      if (all(step.target).length) test(matches.length > 0, 'target-visible', `"${step.target}" exists but is hidden`);
      test(matches.length < 2, 'target-unique', `"${step.target}" matches ${matches.length} visible elements`);
    }
    if (!card) return { step: step.id, findings: found, checks: found.count };
    const v = view();
    const c = card.getBoundingClientRect();
    const target = targetOf(step);

    test(c.left >= v.left - 1 && c.top >= v.top - 1 && c.right <= v.right + 1 && c.bottom <= v.bottom + 1, 'card-in-view', `card ${round(c)} in viewport ${round(v)}`);
    test(card.scrollWidth <= card.clientWidth + 1, 'card-text-fits', `card content is ${card.scrollWidth - card.clientWidth}px too wide`);
    const exit = shown(engine.exit).find((el) => card.contains(el));
    const hasNext = shown(engine.next).some((el) => card.contains(el));
    test(Boolean(exit) || tour()?.steps.length === 1, 'exit-visible', hasNext ? 'no exit control, only the primary button. Fine on the last step alone' : `no visible exit (${engine.exit})`, hasNext ? 'warn' : 'fail');
    for (const button of [...card.querySelectorAll('button, a[href], [role="button"]')].filter(isShown)) {
      const b = button.getBoundingClientRect();
      const label = (button.getAttribute('aria-label') || button.textContent || button.title).trim();
      const hit = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
      test(isOff(button) || button.contains(hit), 'button-reachable', `"${label || name(button)}" is covered by ${name(hit)} or cut off`);
      test(Boolean(label), 'button-named', `${name(button)} has no accessible name`);
      test(b.width >= 23.5 && b.height >= 23.5, 'button-size', `"${label}" is ${Math.round(b.width)}x${Math.round(b.height)}px, under 24x24`);
      test(isOff(button) || button.tabIndex >= 0, 'button-keyboard', `"${label}" cannot be reached with Tab`);
    }
    for (const el of [...card.querySelectorAll('*')].filter((n) => isShown(n) && [...n.childNodes].some((t) => t.nodeType === 3 && t.data.trim()))) {
      const s = getComputedStyle(el);
      const back = backdrop(el);
      const isFaded = el.matches(':disabled, [aria-disabled="true"], [aria-disabled="true"] *') || el.getBoundingClientRect().width <= 1;
      if (!back || isFaded) continue;
      const ratio = contrast(rgba(s.color), back);
      const isLarge = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && Number(s.fontWeight) >= 700);
      test(ratio >= (isLarge ? 3 : 4.5), 'text-contrast', `"${el.textContent.trim().slice(0, 30)}" is ${ratio.toFixed(1)}:1`);
    }
    checkWords(card, step, test);
    const isOver = (el) => { const part = visiblePart(el); return area(part) > 0 && area(cross(part, c)) / area(part) > 0.05; };
    const messages = shown('[role="status"], [role="alert"], [aria-live], output, [class*="toast" i], [class*="snackbar" i]').filter((el) => el.textContent.trim() && !isOurs(el) && !el.contains(card));
    test(!messages.some(isOver), 'message-covered', `the card hides the message "${clean(messages.find(isOver)?.innerText).slice(0, 50)}"`);
    const hidden = shown('button, a[href], input, select, textarea, [role="checkbox"], [role="button"]').filter((el) => !isOurs(el) && !card.contains(el) && !el.closest('header, nav, footer') && isOver(el));
    test(hidden.length < 2 || v.width >= 600, 'control-covered', `on this narrow screen the card hides ${hidden.length} controls, such as "${clean(hidden[0]?.innerText || hidden[0]?.getAttribute('aria-label') || name(hidden[0])).slice(0, 30)}"`, 'warn');
    for (const next of shown(engine.next)) checkBlocked(next, test);
    const held = document.activeElement;
    if (held && held !== document.body && !card.contains(held) && !held.contains(card)) {
      const part = visiblePart(held);
      if (area(part)) test(area(cross(part, c)) / area(part) < 0.5, 'focus-visible', `the card hides ${name(held)}, which has the keyboard focus`);
    }
    if (view().width < 500) {
      const small = [...card.querySelectorAll('button')].filter((b) => isShown(b) && b.getBoundingClientRect().height < 36);
      test(!small.length, 'button-size', `${small.map((b) => `"${clean(b.innerText)}"`).join(', ')} under 36 px high on a phone`, 'warn');
      const boxes = target && !step.isPart ? [...target.querySelectorAll('input:not([type="hidden"]), select, textarea')].filter(isShown).length : 0;
      test(boxes < 2 || (boxes < 3 && target.getBoundingClientRect().height < v.height * 0.4), 'one-form-step', `one step holds ${boxes} fields and fills ${Math.round((100 * (target?.getBoundingClientRect().height ?? 0)) / v.height)}% of a phone screen`, 'warn');
    }
    test(document.activeElement && document.activeElement !== document.body, 'focus-kept', 'keyboard focus fell back to <body>');
    test(getComputedStyle(card).direction === getComputedStyle(document.documentElement).direction, 'card-direction', `card is ${getComputedStyle(card).direction}, page is ${getComputedStyle(document.documentElement).direction}`);
    const wide = document.documentElement.scrollWidth - document.documentElement.clientWidth;
    test(!before || wide <= before.overflow + 1, 'no-page-overflow', `the tour made the page ${wide}px too wide`);
    if (target) checkTarget(target, card, step, test);
    return { step: step.id || step.target, findings: [...found], checks: found.count };
  }

  /** Does a blocked Next look blocked? Compare it with itself, unblocked for one moment. */
  function checkBlocked(next, test) {
    if (!isOff(next)) return;
    const look = () => { const s = getComputedStyle(next); return [s.backgroundColor, s.color, s.opacity, s.filter]; };
    const old = [next.getAttribute('aria-disabled'), next.disabled, next.style.transition];
    next.style.transition = 'none';
    const off = look();
    next.setAttribute('aria-disabled', 'false');
    next.disabled = false;
    const on = look();
    if (old[0] === null) next.removeAttribute('aria-disabled'); else next.setAttribute('aria-disabled', old[0]);
    next.disabled = old[1];
    getComputedStyle(next).color; // settle before transitions come back
    next.style.transition = old[2];
    if (!next.getAttribute('style')) next.removeAttribute('style');
    const apart = (a, b) => contrast(rgba(a), rgba(b));
    test(apart(off[0], on[0]) > 1.4 || apart(off[1], on[1]) > 1.6 || Number(off[2]) < Number(on[2]) * 0.65 || off[3] !== on[3], 'blocked-look', `"${clean(next.innerText)}" is blocked but looks almost the same as when it works`);
  }

  function checkTarget(target, card, step, test) {
    const seen = visiblePart(target);
    const full = target.getBoundingClientRect();
    const c = card.getBoundingClientRect();
    test(area(seen) > 0, 'target-in-view', `target ${round(full)} is scrolled or clipped out of view`);
    if (!area(seen)) return;
    const isBig = full.height > view().height * 0.6 || full.width * full.height > area(view()) * 0.5;
    test(isBig || area(seen) > area(full) * 0.9, 'target-whole', `only ${Math.round((100 * area(seen)) / area(full))}% of the target is visible`, 'warn');
    if (step.isPart && tour()?.target().length !== 1) return;
    const covered = area(cross(seen, c)) / area(seen);
    const isEdge = !isBig && covered < 0.15; // its controls are tested one by one below
    test(isBig ? covered < 0.5 : covered < 0.02, 'card-off-target', `card hides ${Math.round(covered * 100)}% of the target${isEdge ? '. Look at the screenshot: nothing the text names may be hidden' : ''}`, isEdge ? 'warn' : 'fail');
    const controls = [target, ...target.querySelectorAll('button, a[href], input, select, textarea')].filter((el) => isShown(el) && !el.disabled && !card.contains(el));
    for (const el of controls.length > 1 ? controls.slice(1, 12) : controls) {
      const r = visiblePart(el);
      if (!area(r)) continue;
      const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
      const isOwn = hit && (el.contains(hit) || hit.contains(el) || [...(el.labels || [])].some((l) => l.contains(hit)));
      const isMessage = hit && !isOurs(hit) && hit.closest('[role="status"], [role="alert"], [aria-live], [class*="toast" i], [class*="snackbar" i]'); // the app's own, for a moment
      test(isOwn, 'target-clickable', `a click on ${name(el)} lands on ${name(hit)}`, isMessage ? 'warn' : 'fail');
    }
    if (engine.active) test(shown(engine.active).includes(target), 'ring-on-target', `highlight is on ${name(shown(engine.active)[0])}`);
    if (!engine.ring) return;
    const ring = shown(engine.ring)[0];
    test(Boolean(ring), 'ring-visible', 'no highlight ring');
    if (ring && !step.isPart) {
      const color = engine === ENGINES.guided ? getComputedStyle(document.querySelector('.gt-line')).backgroundColor : getComputedStyle(ring).borderTopColor;
      const ground = backdrop(document.body) ?? backdrop(document.documentElement) ?? [255, 255, 255, 255];
      test(contrast(rgba(color), ground) >= 3, 'ring-contrast', `the ring is ${contrast(rgba(color), ground).toFixed(1)}:1 against the page`, 'warn');
    }
    if (!ring || step.fit === 'text' || step.isPart) return;
    const r = ring.getBoundingClientRect();
    const v = view();
    const gaps = { left: seen.left - r.left, top: seen.top - r.top, right: r.right - seen.right, bottom: r.bottom - seen.bottom };
    const atEdge = { left: r.left < v.left + 6, top: r.top < v.top + 6, right: r.right > v.right - 6, bottom: r.bottom > v.bottom - 6 };
    const free = Object.keys(gaps).filter((side) => !atEdge[side]).map((side) => gaps[side]);
    const isEven = !free.length || Math.max(...free) - Math.min(...free) <= 2;
    test(isEven && free.every((g) => g >= -8 && g <= 16), 'ring-on-target', `ring ${round(r)} around target ${round(seen)}`);
  }

  function end({ launcher } = {}) {
    const found = [];
    let checks = 0;
    const test = (ok, id, detail, level = 'fail') => { checks += 1; if (!ok) found.push({ step: '(after exit)', check: id, level, detail, fix: FIXES[id] }); };
    for (const [part, selector] of Object.entries({ card: engine.card, ring: engine.ring, extra: engine.extra })) {
      if (selector) test(!shown(selector).length, 'nothing-left', `${part} is still on the page (${selector})`);
    }
    const now = snapshot();
    if (before) {
      test(now.html === before.html, 'page-restored', `html/body class or style changed: "${before.html}" to "${now.html}"`, 'warn');
      test(now.inert <= before.inert, 'page-restored', 'inert or aria-hidden was left on the page');
      test(now.described <= before.described, 'page-restored', 'aria-describedby was left on a control');
    }
    const opener = launcher && document.querySelector(launcher);
    if (opener) {
      const labels = (opener.getAttribute('aria-labelledby') || '').split(/\s+/).map((id) => id && document.getElementById(id)?.textContent);
      const words = [opener.getAttribute('aria-label'), opener.textContent, opener.title, opener.querySelector('img')?.alt, ...labels];
      test(words.some((text) => text?.trim()), 'launcher-named', `${launcher} has no accessible name`);
    }
    const active = document.activeElement;
    const isLost = !active || active === document.body;
    test(!isLost, 'focus-returned', 'focus fell back to <body>');
    if (launcher && !isLost) test(active.matches(launcher), 'focus-returned', `focus is on ${name(active)}, not ${launcher}. Fine only if the learner was working there`, 'warn');
    return { step: '(after exit)', findings: found, checks };
  }

  /* ---------- Progress and motion ---------- */

  const progress = () => {
    const own = shown('.gt-progress, .driver-popover-progress-text')[0]?.innerText ?? clean(shown(engine.card)[0]?.innerText).match(/\d+\s*(?:\/|of|من)\s*\d+/)?.[0];
    return clean(own);
  };
  const isOurs = (el) => Boolean(el?.closest?.([engine.card, engine.ring, engine.extra, '.gt-strip'].filter(Boolean).join(', ')));
  const COSTLY = ['left', 'top', 'right', 'bottom', 'width', 'height', 'margin', 'marginTop', 'marginLeft', 'inset'];
  /** Running tour animations that move something, and those that force layout. */
  function motion() {
    const seen = { moves: [], costly: [] };
    for (const one of document.getAnimations()) {
      if (!isOurs(one.effect?.target) || !one.effect.getComputedTiming().duration) continue;
      const frames = one.effect.getKeyframes();
      const differs = (key) => new Set(frames.map((f) => f[key]).filter((v) => v !== undefined)).size > 1;
      const what = `${name(one.effect.target)} ${one.transitionProperty || one.animationName || ''}`.trim();
      if (['transform', 'translate', 'scale', 'rotate', ...COSTLY].some(differs)) seen.moves.push(what);
      if (COSTLY.some(differs)) seen.costly.push(what);
    }
    return seen;
  }
  /** Where card and ring were in each frame, in page coordinates. */
  let film = null;
  function shoot(isOn) {
    if (!isOn) { const seen = film ?? []; film = null; return seen; }
    film = [];
    const node = shown(engine.card)[0];
    const at = (selector) => { const el = shown(selector)[0]; if (!el) return null; const r = el.getBoundingClientRect(); return [Math.round(r.left / 14), Math.round((r.top + scrollY) / 14)].join(); };
    const tick = () => { if (!film) return; film.push({ card: at(engine.card), ring: at(engine.ring), isSame: shown(engine.card)[0] === node }); requestAnimationFrame(tick); };
    tick();
    return true;
  }
  const calmOf = (list, part) => { const places = list.map((f) => f[part]); const runs = places.filter((p, i) => p !== places[i - 1]); return { places: [...new Set(places.filter(Boolean))].length, gaps: runs.filter((p, i) => !p && i > 0 && i < runs.length - 1).length }; };
  /** The app throws its rows away and writes them again, as many do after each poll. */
  async function redraw(step) {
    const target = tour()?.target()[0] ?? targetOf(step);
    const box = target?.closest('ul, ol, tbody, table, section, form, [data-redrawn]')?.parentElement ?? target?.parentElement;
    if (!box || box === document.body) return null;
    shoot(true);
    for (let i = 0; i < 4; i += 1) {
      await new Promise((ok) => { setTimeout(ok, 180); });
      const card = shown(engine.card)[0];
      const copies = [...box.childNodes].filter((n) => !(n.contains(card) && n.classList?.contains('gt-strip'))).map((n) => { const copy = n.cloneNode(true); copy.querySelectorAll?.('.gt-strip').forEach((s) => s.remove()); return copy; });
      box.replaceChildren(...copies);
    }
    await new Promise((ok) => { setTimeout(ok, 500); });
    const seen = shoot(false);
    return { frames: seen.length, lost: seen.filter((f) => !f.card).length, swapped: seen.filter((f) => f.card && !f.isSame).length, card: calmOf(seen, 'card'), ring: calmOf(seen, 'ring') };
  }
  const settled = () => { const seen = shoot(false); return { card: calmOf(seen, 'card'), ring: calmOf(seen, 'ring') }; };
  const popups = () => document.querySelectorAll('[role="dialog"], [role="listbox"], [role="menu"], [role="grid"], :popover-open').length && [...document.querySelectorAll('[role="dialog"], [role="listbox"], [role="menu"], [role="grid"], :popover-open')].filter((el) => isShown(el) && !isOurs(el) && !el.querySelector(engine.card)).length;
  const subject = () => tour()?.subject?.() ?? null;
  /** Which row, card, or list entry an element belongs to. */
  const itemOf = (el) => { const item = el?.closest?.('[draggable="true"], li, tr, article, [role="listitem"], [role="row"]'); return item ? Object.values(item.dataset)[0] || clean(item.innerText).slice(0, 40) : null; };
  const pointedItem = (step) => itemOf(tour()?.target()[0] ?? (step && targetOf(step)));

  let frames = null;
  function record(isOn) {
    if (!isOn) { const gaps = frames ?? []; frames = null; return { count: gaps.length, late: gaps.filter((g) => g > 34).length, worst: Math.round(Math.max(0, ...gaps)) }; }
    frames = [];
    let last = 0;
    const tick = (now) => { if (!frames) return; if (last) frames.push(now - last); last = now; requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
    return true;
  }

  /** The step's own card is up: matters when the previous step used the same card element. */
  const isReady = (id) => {
    if (engine !== ENGINES.guided) return shown(engine.card).length === 1;
    return all(engine.step).some((el) => el.dataset.gtStep === id);
  };

  async function run({ open, steps: listed, launcher, engine: kind }) {
    const wait = async (test, ms = 6000) => {
      for (const until = performance.now() + ms; performance.now() < until;) { if (test()) return true; await new Promise((ok) => { setTimeout(ok, 50); }); }
      return false;
    };
    begin(kind);
    const reports = [];
    const counts = new Map();
    for (const selector of [].concat(open)) document.querySelector(selector)?.click();
    await wait(() => shown(engine.card).length);
    for (const step of steps(listed)) {
      if (!await wait(() => isReady(step.id))) { reports.push({ step: step.id, checks: 1, findings: [{ step: step.id, check: 'step-opens', level: 'fail', detail: 'the step did not appear', fix: FIXES['step-opens'] }] }); break; }
      reports.push(await check(step));
      const count = progress();
      if (count && counts.has(count)) reports.push({ step: step.id, checks: 1, findings: [{ step: step.id, check: 'progress-unique', level: 'fail', detail: `"${count}" was already on "${counts.get(count)}"`, fix: FIXES['progress-unique'] }] });
      counts.set(count, step.id);
      (shown(engine.next)[0] || shown(engine.skip)[0])?.click();
    }
    await wait(() => !shown(engine.card).length, 1500);
    reports.push(end({ launcher }));
    const findings = reports.flatMap((r) => r.findings);
    return { ok: !findings.some((f) => f.level === 'fail'), checks: reports.reduce((n, r) => n + r.checks, 0), findings };
  }

  window.GuidedAudit = { shoot, settled, redraw, popups, subject, itemOf, pointedItem, fixes: FIXES, cardSpot, isTargetShown, claim, progress, motion, record, begin, check, end, run, steps, settle, isReady, place, ending, canPressNext, isInTarget, selectors: () => engine };
})();
