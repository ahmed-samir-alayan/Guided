/**
 * Guided Tour survey 3.0.0, browser side. MIT. Made by Eng. Ahmed Samir.
 * Paste or inject into a running page, then call GuidedSurvey.read(). It reads, and leaves nothing behind.
 * Returns { page, library, look, controls, lists, stops, notes }. survey.py prints it and can press things first.
 */
(() => {
  if (typeof window === 'undefined') {
    console.log('Runs inside a web page, not in Node. Inject this file with a browser tool, then call GuidedSurvey.read().\nOr run survey.py --help.');
    process.exit(process.argv.includes('--help') ? 0 : 2);
  }
  const CONTROL = 'button, a[href], input:not([type="hidden"]), select, textarea, summary, [contenteditable="true"], [draggable="true"], [tabindex]:not([tabindex="-1"]), '
    + ['button', 'link', 'tab', 'switch', 'checkbox', 'radio', 'combobox', 'slider', 'spinbutton', 'menuitem', 'option', 'treeitem', 'gridcell', 'textbox'].map((r) => `[role="${r}"]`).join(', ');
  // Words that make a press costly. English, Arabic, French, Spanish, German.
  const RISKY = /\b(delete|remove|erase|discard|clear all|reset|send|publish|post|submit order|pay|checkout|place order|cancel (plan|subscription|account)|deactivate|archive|revoke|sign out|log ?out|leave|transfer|merge|deploy|supprimer|envoyer|publier|eliminar|borrar|enviar|publicar|löschen|senden|veröffentlichen)\b|حذف|مسح|إرسال|ارسال|نشر|دفع|إلغاء الاشتراك|تسجيل الخروج/i;
  const HELP = /\b(help|guide|guides|tour|how it works|getting started|support|what'?s new|learn)\b|^\?$|مساعدة|دليل|الأدلة|جولة|كيف/i;
  const LIBRARIES = [
    ['driver.js', () => window.driver || document.querySelector('.driver-popover, .driver-overlay')],
    ['React Joyride', () => document.querySelector('#react-joyride-portal, .react-joyride__spotlight, [data-test-id="floater"]')],
    ['Shepherd', () => window.Shepherd || document.querySelector('.shepherd-element')],
    ['Intro.js', () => window.introJs || document.querySelector('.introjs-overlay')],
    ['Intercom', () => window.Intercom], ['Appcues', () => window.Appcues], ['Pendo', () => window.pendo], ['Userpilot', () => window.userpilot], ['Chameleon', () => window.chmln],
    ['Guided Tour', () => window.GuidedTour || document.querySelector('.gt-layer')],
  ];
  const clean = (text) => (text || '').replace(/\s+/g, ' ').trim();
  const isShown = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && (!el.checkVisibility || el.checkVisibility({ visibilityProperty: true, opacityProperty: true }));
  };
  const isLasting = (id) => id && !/^(:|«|_)|\d{3,}|radix|headlessui|react-aria|mui-|ember|[a-f0-9]{8,}|^[a-z]{1,3}\d+$/i.test(id);
  const count = (selector) => { try { return document.querySelectorAll(selector).length; } catch { return 0; } };

  /** A selector that will survive the next build, or a path marked as weak. */
  function selectorOf(el) {
    const tag = el.tagName.toLowerCase();
    for (const name of ['data-tour', 'data-testid', 'data-test', 'data-cy']) {
      if (el.getAttribute(name)) return { selector: `[${name}="${CSS.escape(el.getAttribute(name))}"]`, isWeak: false };
    }
    if (isLasting(el.id)) return { selector: `#${CSS.escape(el.id)}`, isWeak: false };
    const name = el.getAttribute('name');
    const form = el.closest('form[id]');
    if (name && count(`${tag}[name="${CSS.escape(name)}"]`) === 1) return { selector: `${tag}[name="${CSS.escape(name)}"]`, isWeak: false };
    if (el.matches('[type="submit"], form button:not([type])') && isLasting(form?.id) && count(`#${CSS.escape(form.id)} [type="submit"], #${CSS.escape(form.id)} button:not([type])`) === 1) {
      return { selector: `#${CSS.escape(form.id)} ${el.type === 'submit' && el.hasAttribute('type') ? '[type="submit"]' : 'button:not([type])'}`, isWeak: false };
    }
    const own = [...el.classList].find((c) => !/^(css-|sc-|jsx-)|\d{2,}|[:[\]/]/.test(c) && count(`${tag}.${CSS.escape(c)}`) === 1);
    if (own) return { selector: `${tag}.${CSS.escape(own)}`, isWeak: false };
    const path = [];
    for (let n = el; n && n !== document.body; n = n.parentElement) {
      const mark = n !== el && ['data-tour', 'data-testid'].find((name) => n.getAttribute(name));
      if (mark) { path.unshift(`[${mark}="${CSS.escape(n.getAttribute(mark))}"]`); break; }
      if (n !== el && isLasting(n.id)) { path.unshift(`#${CSS.escape(n.id)}`); break; }
      const twins = [...(n.parentElement?.children ?? [])].filter((c) => c.tagName === n.tagName);
      path.unshift(n.tagName.toLowerCase() + (twins.length > 1 ? `:nth-of-type(${twins.indexOf(n) + 1})` : ''));
    }
    return { selector: path.join(' > '), isWeak: true };
  }

  const byIds = (ids) => clean((ids || '').split(/\s+/).map((id) => document.getElementById(id)?.textContent).join(' '));
  /** What a person reads on the control. innerText keeps text-transform, so capitals come out as shown. */
  const labelOf = (el) => (el.matches('[role="region"], [role="grid"], table, ul, ol, section, div:not([role])[tabindex]') ? clean(byIds(el.getAttribute('aria-labelledby')) || el.getAttribute('aria-label')) : clean(
    (el.labels?.length && [...el.labels].map((l) => { const c = l.cloneNode(true); c.querySelectorAll('input, select, textarea').forEach((n) => n.remove()); return isShown(l) ? (l.children.length ? c.textContent : l.innerText) : c.textContent; }).join(' '))
    || (el.matches('input[type="submit"], input[type="button"]') && el.value) || (isShown(el) ? el.innerText : [...el.childNodes].map((n) => n.textContent).join(' '))
    || el.placeholder || '')).slice(0, 80);
  const nameOf = (el) => clean(byIds(el.getAttribute('aria-labelledby')) || el.getAttribute('aria-label') || labelOf(el) || el.title || el.querySelector('img')?.alt || el.querySelector('svg title')?.textContent).slice(0, 80);
  const kindOf = (el) => el.getAttribute('role') || (el.matches('input') ? el.type : el.matches('[contenteditable="true"]') ? 'editor' : el.matches('[draggable="true"]') ? 'draggable' : { a: 'link', summary: 'disclosure' }[el.tagName.toLowerCase()] || el.tagName.toLowerCase());

  /** The nearest box that hides el, and the control that opens it, if the page says so. */
  function hiddenBy(el) {
    for (let n = el; n && n !== document.body; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0 || (n.tagName === 'DIALOG' && !n.open)) {
        let box = n;
        while (box.parentElement && box.parentElement !== document.body && (getComputedStyle(box.parentElement).display === 'none' || (s.visibility === 'hidden' && getComputedStyle(box.parentElement).visibility === 'hidden'))) box = box.parentElement;
        const opener = box.id && document.querySelector(`[aria-controls~="${CSS.escape(box.id)}"], [popovertarget="${CSS.escape(box.id)}"], [commandfor="${CSS.escape(box.id)}"]`);
        return { box: selectorOf(box).selector, opener: opener ? selectorOf(opener).selector : '' };
      }
    }
    const closed = el.closest('details:not([open])');
    return { box: closed ? selectorOf(closed).selector : 'size 0', opener: closed ? selectorOf(closed.querySelector('summary')).selector : '' };
  }

  function readControl(el) {
    const { selector, isWeak } = selectorOf(el);
    const box = el.getBoundingClientRect();
    const [label, name] = [labelOf(el), nameOf(el)];
    const shown = isShown(el);
    const notes = [];
    if (!shown) { const h = hiddenBy(el); notes.push(`hidden in ${h.box}${h.opener ? `, opened by ${h.opener}` : ''}`); }
    const matches = count(selector);
    if (matches > 1) notes.push(`selector matches ${matches}, ${[...document.querySelectorAll(selector)].filter(isShown).length} visible`);
    if (isWeak) notes.push('weak selector: add data-tour');
    if (!name) notes.push('no name');
    else if (label && !name.toLowerCase().includes(label.toLowerCase().slice(0, 40))) notes.push(`screen reader hears "${name}"`);
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') notes.push('disabled');
    if (shown && (box.width < 24 || box.height < 24) && !(el.labels?.length)) notes.push(`${Math.round(box.width)}x${Math.round(box.height)}px, under 24`);
    if (el.getAttribute('aria-haspopup') || el.hasAttribute('popovertarget')) notes.push(`opens ${el.getAttribute('aria-haspopup')?.replace('true', 'menu') || 'popover'}`);
    if (el.required || el.getAttribute('aria-required') === 'true') notes.push('required');
    const isRisky = RISKY.test(`${label} ${name}`) && el.matches('button, a, [role="button"], [role="menuitem"], input[type="submit"]');
    return { el, selector, label, name, kind: kindOf(el), isShown: shown, isRisky, isHelp: HELP.test(name) && el.matches('button, a, summary, [role="button"]'), isBelow: shown && box.top > innerHeight, notes };
  }

  /** The app's own look, for --gt-* variables and button classes. */
  function readLook() {
    const body = getComputedStyle(document.body);
    const vars = {};
    for (const sheet of document.styleSheets) {
      let rules = [];
      try { rules = [...sheet.cssRules]; } catch { continue; } // another origin
      for (const rule of rules) if (/:root|^html|^body/.test(rule.selectorText || '')) for (const key of rule.style) if (key.startsWith('--') && !key.startsWith('--gt-') && !key.startsWith('--tw-')) vars[key] = clean(rule.style.getPropertyValue(key));
    }
    const gray = (c) => { const m = c.match(/[\d.]+/g)?.map(Number) || []; return Math.max(...m.slice(0, 3)) - Math.min(...m.slice(0, 3)) < 24; };
    const buttons = [...document.querySelectorAll('button, [role="button"], input[type="submit"], a[class*="btn"], a[class*="button"]')].filter((b) => isShown(b) && !b.closest('.gt-layer'));
    const strong = buttons.filter((b) => !/transparent|rgba\(0, 0, 0, 0\)|rgb\(255, 255, 255\)/.test(getComputedStyle(b).backgroundColor))
      .sort((a, b) => gray(getComputedStyle(a).backgroundColor) - gray(getComputedStyle(b).backgroundColor))[0];
    const quiet = buttons.find((b) => b !== strong && b.className !== strong?.className && /transparent|rgba\(0, 0, 0, 0\)|rgb\(255, 255, 255\)/.test(getComputedStyle(b).backgroundColor));
    const describe = (b) => { if (!b) return null; const s = getComputedStyle(b); return { selector: selectorOf(b).selector, class: b.className || '', background: s.backgroundColor, color: s.color, radius: s.borderTopLeftRadius }; };
    const ground = [document.body, document.documentElement].map((el) => getComputedStyle(el).backgroundColor).find((c) => c !== 'rgba(0, 0, 0, 0)') || 'rgb(255, 255, 255)';
    return { background: ground, color: body.color, font: body.fontFamily.slice(0, 90), colorScheme: getComputedStyle(document.documentElement).colorScheme, primary: describe(strong), quiet: describe(quiet), variables: Object.fromEntries(Object.entries(vars).slice(0, 40)) };
  }

  /** A ready :root block for the card: the app's own variables where one has the same color. */
  function guideCss(look) {
    const probe = document.body.appendChild(Object.assign(document.createElement('i'), { hidden: true }));
    const solve = (value) => { probe.style.color = ''; probe.style.color = value; return probe.style.color ? getComputedStyle(probe).color : ''; };
    const names = Object.entries(look.variables).map(([name]) => [name, solve(`var(${name})`)]);
    const plain = solve('var(--guided-none)'); // what an unusable variable gives
    const nameFor = (color, words) => {
      const same = names.filter(([name, value]) => value && value === solve(color) && (value !== plain || words.test(name)));
      return same.length ? `var(${(same.find(([name]) => words.test(name)) ?? same[0])[0]})` : color;
    };
    const isSolid = (c) => c && !/transparent|rgba\(.*, 0\)/.test(c);
    const raised = [...document.querySelectorAll('dialog, [role="menu"], [role="dialog"], [class*="popover"], [class*="card"], [class*="panel"], form, section, article')]
      .filter((el) => !el.closest('[role="menu"] *')).sort((a, b) => b.matches('dialog, form, [class*="card"], [class*="panel"]') - a.matches('dialog, form, [class*="card"], [class*="panel"]')).map((el) => getComputedStyle(el)).find((s) => isSolid(s.backgroundColor));
    const lines = {
      '--gt-bg': nameFor(raised?.backgroundColor ?? look.background, /surface|card|sheet|panel|bg|background/i),
      ...(parseFloat(raised?.borderTopLeftRadius) ? { '--gt-radius': raised.borderTopLeftRadius } : {}),
      '--gt-fg': nameFor(look.color, /text|ink|fg|foreground|body/i),
      ...(look.primary && look.primary.background !== 'rgb(239, 239, 239)' ? { '--gt-accent': nameFor(look.primary.background, /accent|brand|primary/i), '--gt-on-accent': nameFor(look.primary.color, /^--on|contrast|inverse/i), '--gt-button-radius': look.primary.radius } : {}),
    };
    probe.remove();
    return `:root { ${Object.entries(lines).map(([k, v]) => `${k}: ${v};`).join(' ')} }`;
  }

  function readPage() {
    const root = document.documentElement;
    const bars = [...document.querySelectorAll('header, nav, footer, [class*="sticky"], [class*="fixed"], body > *, main > *')]
      .filter((el) => /sticky|fixed/.test(getComputedStyle(el).position) && isShown(el) && !el.closest('.gt-layer'))
      .map((el) => { const r = el.getBoundingClientRect(); return `${selectorOf(el).selector} (${Math.round(r.width)}x${Math.round(r.height)} at ${Math.round(r.left)},${Math.round(r.top)})`; });
    const scrollers = [...document.querySelectorAll('body *')].filter((el) => /auto|scroll/.test(getComputedStyle(el).overflowY) && el.scrollHeight > el.clientHeight + 8 && isShown(el)).map((el) => selectorOf(el).selector);
    return {
      url: location.href, title: document.title, lang: root.lang || '(not set)', dir: getComputedStyle(root).direction, size: `${innerWidth}x${innerHeight}`,
      screens: Number((root.scrollHeight / innerHeight).toFixed(1)), sticky: [...new Set(bars)].slice(0, 6), scrollers: scrollers.slice(0, 6), isWide: root.scrollWidth > root.clientWidth + 1,
      frames: document.querySelectorAll('iframe').length, canvases: document.querySelectorAll('canvas').length,
      openDialog: Boolean(document.querySelector('dialog:modal, [aria-modal="true"]')),
      languages: [...document.querySelectorAll('[hreflang], [lang]:not(html)')].map((el) => el.lang || el.hreflang).filter((v, i, a) => a.indexOf(v) === i).slice(0, 8),
      headings: [...document.querySelectorAll('h1, h2')].filter(isShown).map((el) => clean(el.innerText).slice(0, 60)).slice(0, 8),
    };
  }

  /** Things in a row or on a board that carry an id: what they are, where they sit, and every way to act on them. */
  function readItems() {
    const groups = new Map();
    for (const el of document.querySelectorAll('li, article, tr, div, [draggable="true"], [role="listitem"], [role="row"]')) {
      const key = Object.keys(el.dataset).find((name) => /id$|key$|ref$/i.test(name)) ?? (el.draggable && Object.keys(el.dataset)[0]) ?? (el.parentElement?.children.length > 1 && el.matches('li, article, tr') && [...el.parentElement.children].every((n) => Object.keys(n.dataset)[0] && Object.keys(n.dataset)[0] === Object.keys(el.dataset)[0]) && Object.keys(el.dataset)[0]);
      if (!key || el.closest('.gt-layer')) continue;
      groups.set(key, [...(groups.get(key) ?? []), el]);
    }
    return [...groups].filter(([, els]) => els.length > 1 && els.filter(isShown).length).map(([key, els]) => {
      const attr = `data-${key.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}`;
      const [one] = els.filter(isShown);
      let home = one.parentElement;
      while (home && home !== document.body && !(home.parentElement && [...home.parentElement.children].filter((n) => n.tagName === home.tagName).length > 1 && (home.id || Object.keys(home.dataset)[0] || home.getAttribute('aria-label')))) home = home.parentElement;
      const mark = home && home !== document.body ? Object.keys(home.dataset)[0] : '';
      const style = getComputedStyle(one);
      const names = [...one.querySelectorAll('button, a[href], select, [role="button"]')].filter(isShown).map((b) => ({ label: labelOf(b), name: nameOf(b), selector: selectorIn(one, b), opens: Boolean(b.getAttribute('aria-haspopup')) }));
      return {
        selector: `[${attr}]`, attr, count: els.length, label: clean(one.innerText).slice(0, 40), actions: names.slice(0, 5),
        place: mark ? `[data-${mark.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}]` : '', placeKey: mark || '',
        canDrag: one.draggable || /grab|move/.test(style.cursor) || Boolean(one.getAttribute('aria-roledescription') || one.querySelector('[aria-roledescription], [class*="handle"]')),
        isKeyboard: one.tabIndex >= 0 || Boolean(one.querySelector('[aria-roledescription]')),
      };
    }).slice(0, 4);
  }
  const selectorIn = (root, el) => {
    const own = [...el.classList].find((c) => root.querySelectorAll(`.${CSS.escape(c)}`).length === 1);
    return own ? `.${CSS.escape(own)}` : `${el.tagName.toLowerCase()}${root.querySelectorAll(el.tagName).length > 1 ? `:nth-of-type(${[...el.parentElement.children].filter((n) => n.tagName === el.tagName).indexOf(el) + 1})` : ''}`;
  };

  /** Sentences that promise something: links to share, "live", "ready". They must agree with what a checklist says. */
  const readClaims = () => [...document.querySelectorAll('p, li, small, span, strong, a, h2, h3')].filter((el) => isShown(el) && !el.children.length && !el.closest('.gt-layer, .gt-checklist'))
    .map((el) => clean(el.innerText)).filter((text) => text.length > 7 && text.length < 160 && /\b(share|send (this|the|your)|your link|is live|ready|published|open to|can now|visit)\b|شارك|أرسل|الرابط|جاهز|منشور|متاح/i.test(text)).slice(0, 6);

  /** Parts of a setup page: a heading, and the first control under it. */
  const readParts = () => [...document.querySelectorAll('section, fieldset, form, details, article, .card, [class*="card"], [class*="panel"]')]
    .filter((el) => el.querySelector('input:not([type="hidden"]), select, textarea, button') && !el.closest('.gt-layer, dialog') && !el.querySelector('section, fieldset, form, details, article'))
    .map((el) => ({ selector: selectorOf(el).selector, label: clean((el.querySelector('h1, h2, h3, h4, legend, summary') ?? el.closest('details, section')?.querySelector('h2, h3, summary'))?.textContent).slice(0, 50), isShown: isShown(el),
      fields: [...el.querySelectorAll('input:not([type="hidden"]), select, textarea')].slice(0, 6).map((n) => ({ selector: selectorOf(n).selector, kind: kindOf(n), isRequired: n.required })), button: [...el.querySelectorAll('button, input[type="submit"]')].slice(0, 1).map((n) => selectorOf(n).selector)[0] ?? '' })).filter((part) => part.label).slice(0, 10);

  /** Where results land: lists, tables and live messages, and whether they are empty now. */
  const readLists = () => [...document.querySelectorAll('table, ul, ol, [role="list"], [role="grid"], [role="status"], [role="alert"], [aria-live]')]
    .filter((el) => !el.closest('nav, .gt-layer, [role="menu"]') && !el.parentElement.closest('table, ul, ol'))
    .map((el) => {
      const rows = el.matches('table') ? el.querySelectorAll('tbody tr').length : el.querySelectorAll(':scope > li, :scope > [role="listitem"], :scope > [role="row"]').length;
      const actions = [...new Set([...el.querySelectorAll('button, a[href]')].filter(isShown).map(labelOf))].filter(Boolean).slice(0, 6);
      return { selector: selectorOf(el).selector, kind: el.getAttribute('role') || (el.hasAttribute('aria-live') ? 'live' : el.tagName.toLowerCase()), rows, isShown: isShown(el), actions };
    }).slice(0, 10);

  /** A first draft, to correct by hand: one form task, or the main regions. */
  function draft(controls, lists) {
    const stops = [];
    const safe = controls.filter((c) => !c.isRisky && !c.isHelp);
    const forms = [...document.querySelectorAll('form')].filter((f) => f.querySelector('input:not([type="hidden"]):not([type="search"]), select, textarea') && !f.closest('.gt-layer'));
    const form = forms.find(isShown) || forms[0];
    if (form) {
      const own = controls.filter((c) => form.contains(c.el));
      const fields = own.filter((c) => c.el.matches('input:not([type="submit"]):not([type="button"]), select, textarea, [role="combobox"]'));
      const submit = own.find((c) => c.el.matches('[type="submit"], button:not([type])'));
      if (!isShown(form)) {
        const { opener } = hiddenBy(form);
        const guess = safe.find((c) => c.selector === opener) || safe.find((c) => c.isShown && c.el.matches('button, [role="button"]') && /add|new|create|record|log|\+|إضافة|أضف|جديد|تسجيل/i.test(c.name));
        if (guess) stops.push({ id: 'open', target: guess.selector, label: guess.label, kind: 'practice', done: 'the form is on the page' });
      }
      stops.push({
        id: 'save', target: selectorOf(form).selector, label: submit?.label || '?', kind: 'practice', done: 'the app confirms this save',
        ...(fields.length > 1 ? { fields: fields.map((f) => ({ target: f.selector, label: f.label, ...(fields.some((one) => one.el.required) && !f.el.required ? { optional: true } : {}) })), submit: submit?.selector } : {}), ...(submit?.isRisky ? { warning: 'risky: use sample data' } : {}),
      });
      const home = lists.find((l) => /table|ul|ol|list|grid/.test(l.kind) && !form.contains(document.querySelector(l.selector)));
      stops.push({ id: 'result', target: `the new row${home ? ` in ${home.selector}` : ''}`, label: '?', kind: 'orient', done: 'Done', after: 'save' });
      return stops;
    }
    const main = [...document.querySelectorAll('main section, main > *, [role="toolbar"], [role="tablist"], nav')].filter((el) => isShown(el) && el.getBoundingClientRect().height > 30);
    return main.slice(0, 4).map((el, i) => ({ id: `area-${i + 1}`, target: selectorOf(el).selector, label: clean(el.querySelector('h1, h2, h3')?.innerText || el.getAttribute('aria-label') || '').slice(0, 50) || '?', kind: 'orient', done: 'Next' }));
  }

  function read({ limit = 80 } = {}) {
    const all = [...document.querySelectorAll(CONTROL)].filter((el) => !el.closest('.gt-layer, .driver-popover, [aria-hidden="true"]')).map(readControl);
    const seen = new Map();
    const controls = all.filter((c) => { const key = `${c.label}|${c.kind}|${c.isShown}|${c.selector.replace(/\d+/g, '#')}`; const n = (seen.get(key) || 0) + 1; seen.set(key, n); return n <= 2; }); // rows repeat: two are enough
    const lists = readLists();
    const names = new Map();
    all.filter((c) => c.label).forEach((c) => names.set(c.label, [...(names.get(c.label) || []), c]));
    const notes = [...names].filter(([, group]) => group.length > 1 && group.some((c) => !c.isShown) && group.some((c) => c.isShown)).map(([label, group]) => `"${label}" also exists in a hidden place (${group.find((c) => !c.isShown).selector}). Target the visible one.`);
    const stops = draft(all, lists);
    const look = readLook();
    look.guideCss = guideCss(look);
    return {
      page: readPage(), library: LIBRARIES.filter(([, test]) => { try { return test(); } catch { return false; } }).map(([name]) => name), look,
      items: readItems(), claims: readClaims(), parts: readParts(),
      controls: controls.slice(0, limit).map(({ el, ...rest }) => rest), left: Math.max(0, controls.length - limit), repeats: all.length - controls.length, lists, stops, notes,
    };
  }
  window.GuidedSurvey = { read, selectorOf: (el) => selectorOf(el).selector };
})();
