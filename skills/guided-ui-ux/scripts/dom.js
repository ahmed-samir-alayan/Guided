() => {
  // Snapshot only. Keep names, labels, field values, hrefs and page copy out of findings.
  const d = document.documentElement, body = document.body, out = [];
  const all = [...body.querySelectorAll('*')], ids = new Map(), paths = new Map();
  for (const e of document.querySelectorAll('[id]')) {
    if (e.id) ids.set(e.id, (ids.get(e.id) || 0) + 1);
  }
  function sel(e) {
    if (!e) return 'document';
    const path = [];
    for (; e; e = e.parentElement) {
      if (ids.get(e.id) === 1 && /^[a-z][a-z_-]{0,39}$/i.test(e.id)) {
        path.unshift('#' + e.id);
        break;
      }
      // Cache sibling positions once. Classes can be generated, change by theme or contain data.
      const parent = e.parentElement;
      if (!parent) { path.unshift(e.localName); break; }
      if (!paths.has(e)) {
        const counts = new Map();
        for (const child of parent.children) {
          const tag = CSS.escape(child.localName);
          if (!counts.has(tag)) counts.set(tag, []);
          counts.get(tag).push(child);
        }
        for (const [tag, group] of counts)
          group.forEach((child, i) => paths.set(child, group.length > 1 ? tag + ':nth-of-type(' + (i+1) + ')' : tag));
      }
      path.unshift(paths.get(e));
    }
    return path.join('>');
  }
  const add = (check, severity, e, detail) => out.push({check, severity, selector: sel(e), detail});
  const style = e => getComputedStyle(e);
  const rect = e => e.getBoundingClientRect();
  const text = e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join(' ').trim();
  const attr = (e, k) => e.getAttribute(k)?.trim() || '';
  const refs = (e, k) => attr(e,k).split(/\s+/).filter(Boolean);
  const modal = document.querySelector('dialog:modal');
  const rendered = e => {
    const r = rect(e);
    return r.width > 0 && r.height > 0 && style(e).visibility === 'visible';
  };
  const active = e => !e.closest('[inert]') && (!modal || modal.contains(e));
  const excluded = '[aria-hidden="true" i]';
  const disabled = ':disabled,[aria-disabled="true" i]';
  const visible = e => rendered(e) && active(e) && !e.closest(excluded);
  const painted = e => rendered(e) && (!e.checkVisibility || e.checkVisibility({opacityProperty:true}));
  if (!d.lang.trim()) add('html-lang','medium',null,'Missing document language');
  if (!document.title.trim()) add('page-title','medium',null,'Missing page title');
  const vp = document.querySelector('meta[name="viewport" i]');
  if (!vp) add('viewport-meta','medium',null,'Missing viewport meta');
  else {
    const max = vp.content.match(/maximum-scale\s*=\s*([\d.]+)/i);
    if (/user-scalable\s*=\s*(no|0)\b/i.test(vp.content) || (max && +max[1] < 2))
      add('zoom-blocked','high',null,'Viewport settings restrict zoom below 200%');
  }
  if (d.scrollWidth > d.clientWidth + 1) {
    const offender = all.find(e => {
      const r = rect(e);
      return (r.right > d.clientWidth+1 || r.left < -1) && rendered(e);
    });
    add('horizontal-overflow','high',offender,'Page width ' + d.scrollWidth + 'px exceeds viewport ' + d.clientWidth + 'px');
  }
  for (const [id,count] of ids) if (count > 1)
    add('duplicate-id','medium',document.getElementById(id),count + ' elements share this ID');

  // Approximate name sources. A hidden referenced label can name a control. An
  // aria-hidden icon or a wrapped select's options cannot supply its label.
  const field = 'input:not([type=hidden],[type=button],[type=submit],[type=reset],[type=image]),select,textarea,[role=textbox],[role=searchbox],[role=combobox],[role=listbox],[role=slider],[role=spinbutton]';
  const control = 'button,a[href],summary,input:is([type=button],[type=submit],[type=reset],[type=image]),[role=button],[role=link],[role=tab],[role=switch],[role=checkbox],[role=radio],[role=menuitem],[role=menuitemradio],[role=menuitemcheckbox],[role=treeitem]';
  const dialog = 'dialog,[role=dialog],[role=alertdialog]';
  const native = 'a[href],button,input,textarea,select,summary,[contenteditable]:not([contenteditable=false]),audio[controls],video[controls]';
  const widget = field + ',' + control + ',[role=option]';
  const managed = '[role=tablist],[role=menu],[role=menubar],[role=listbox],[role=tree],[role=grid],[role=radiogroup],[role=toolbar]';
  const attributes = ['aria-labelledby','aria-describedby','aria-controls','aria-owns','aria-activedescendant','aria-details','aria-errormessage','aria-flowto'];
  const hiddenLabel = e => e.closest('[hidden],[inert],' + excluded) || style(e).visibility === 'hidden' || style(e).display === 'none';
  function hasText(e, allowHidden = false) {
    if (!allowHidden && hiddenLabel(e)) return false;
    if (e.matches('script,style,template,input,select,textarea')) return false;
    if (attr(e,'aria-label') || text(e) || (e.matches('img') && attr(e,'alt'))) return true;
    return [...e.children].some(child => hasText(child,allowHidden));
  }
  function named(e) {
    if (refs(e,'aria-labelledby').some(id => {
      const label = document.getElementById(id);
      return label && hasText(label,!!hiddenLabel(label));
    })) return true;
    if (attr(e,'aria-label') || attr(e,'title') || [...(e.labels || [])].some(l => hasText(l))) return true;
    if (e.matches('input[type=image]')) return !!attr(e,'alt');
    if (e.matches('input:is([type=submit],[type=reset],[type=button])'))
      return !!attr(e,'value') || (!e.hasAttribute('value') && e.type !== 'button');
    return e.matches(control) && hasText(e);
  }
  const targets = [];
  for (const e of all) {
    if (/(^|[-_ ])(modal|dialog|drawer)($|[-_ ])/i.test(attr(e,'class')+' '+e.id) &&
        style(e).position === 'fixed' && !e.closest(dialog) && !e.querySelector(dialog))
      add('dialog-semantics','medium',e,'Possible custom overlay. Open it and check role, name, Escape and focus return');
    if (!active(e)) continue;
    if (e.closest(excluded)) {
      // An empty box can be a tab stop even when its area is zero.
      if (e.tabIndex >= 0 && !e.matches(':disabled') && e.getClientRects().length && style(e).visibility==='visible')
        add('hidden-focus','high',e,'Tab stop inside aria-hidden content');
      continue;
    }
    if (!rendered(e)) continue;
    const broken = attributes.filter(k => {
      if (k === 'aria-controls' && e.matches('[aria-expanded=false]')) return false;
      return refs(e,k).some(id => !ids.has(id) || ids.get(id) > 1);
    });
    if (broken.length) add('aria-reference','medium',e,broken.join(', ') + ' references a missing or duplicate ID');
    if (e.matches('label[for]') && !e.control)
      add('label-reference','medium',e,'Label does not reference a labelable control');
    if (e.matches(field) && !named(e))
      add('field-label','high',e,attr(e,'placeholder') ? 'Placeholder without a label' : 'No associated label found');
    else if (e.matches(control) && !named(e)) add('control-name','high',e,'No accessible name found');
    if (e.matches(dialog) && !named(e)) add('dialog-name','high',e,'Dialog has no accessible name');
    if (e.matches('img:not([alt],[role=none],[role=presentation])') && !named(e))
      add('img-alt','medium',e,'Missing image alternative. Use an empty alt for decoration');
    if (e.closest(disabled)) continue;
    if (e.tabIndex > 0) add('positive-tabindex','medium',e,'tabindex=' + e.tabIndex + ' overrides reading order');
    const handler = typeof e.onclick === 'function' || e.hasAttribute('onclick');
    if (e.matches('a') && !handler && !e.matches('[role=button]')) {
      const h = attr(e,'href');
      if ((e.hasAttribute('href') && (!h || h === '#' || /^javascript:/i.test(h))) ||
          (!e.hasAttribute('href') && (e.matches('[role=link]') || style(e).cursor === 'pointer')))
        add('dead-link','medium',e,'No usable navigation destination. Verify handler or fragment');
    }
    const explicit = e.matches(widget);
    const pointer = !explicit && style(e).cursor === 'pointer' && style(e.parentElement).cursor !== 'pointer';
    const custom = (handler || pointer) && !e.closest(native+',label,'+widget) && !e.querySelector(native+','+widget);
    if (!explicit && !custom) continue;
    if (e.tabIndex < 0 && !e.matches(native) && !e.isContentEditable &&
        !(e.closest(managed) && (e.hasAttribute('tabindex') || e.closest('[aria-activedescendant]'))) &&
        !e.querySelector(native+',[tabindex="0"]'))
      add('not-keyboard-operable','high',e,'Clickable element lacks a keyboard stop. Verify keyboard activation');
    // A composite container is not a second pointer target over its own options.
    if (painted(e) && !e.matches('[role=listbox]:has([role=option])')) targets.push(e);
  }

  // A small target needs clearance both from another 24px circle AND from
  // neighboring target boxes. Keep alternate label targets and prose in mind.
  const boxes = targets.map(e => {
    const r = rect(e);
    return {e,r,x:r.x+r.width/2,y:r.y+r.height/2,small:r.width<24 || r.height<24};
  }).sort((a,b) => a.r.top - b.r.top);
  const nearby = new Set();
  let cursor = 0;
  for (const t of boxes.filter(b => b.small).sort((a,b) => a.y-b.y)) {
    const {e,r,x,y} = t;
    while (cursor < boxes.length && boxes[cursor].r.top < y+24) nearby.add(boxes[cursor++]);
    for (const o of nearby) if (o.r.bottom <= y-24) nearby.delete(o);
    if ([...(e.labels || [])].some(l => painted(l) && rect(l).width >= 24 && rect(l).height >= 24)) continue;
    if (e.matches('a') && style(e).display === 'inline' && text(e.parentElement)) continue;
    for (const o of nearby) {
      if (o === t || o.r.left >= x+24 || o.r.right <= x-24 || e.contains(o.e) || o.e.contains(e)) continue;
      const q = o.r;
      if (Math.hypot(Math.max(q.left-x,0,x-q.right), Math.max(q.top-y,0,y-q.bottom)) < 12 ||
          (o.small && Math.hypot(x-o.x,y-o.y) < 24)) {
        add('target-size','medium',e,Math.round(r.width)+'×'+Math.round(r.height)+'px, insufficient clearance from '+sel(o.e)+' (check WCAG 2.5.8 exceptions)');
        break;
      }
    }
  }

  // Composite the foreground and the background separately. Group opacity
  // applies after an element paints its own background, including opaque fills.
  const cx = Object.assign(document.createElement('canvas'),{width:1,height:1})
    .getContext('2d',{willReadFrequently:true});
  const colors = new Map();
  function rgba(c) {
    if (!colors.has(c)) {
      cx.clearRect(0,0,1,1);
      cx.fillStyle = c;
      cx.fillRect(0,0,1,1);
      const a = cx.getImageData(0,0,1,1).data;
      colors.set(c,[a[0],a[1],a[2],a[3]/255]);
    }
    return colors.get(c);
  }
  const clear = [0,0,0,0];
  function over(f,b,opacity=1) {
    const a = f[3] + b[3]*(1-f[3]);
    if (!a) return clear;
    return [0,1,2].map(i => (f[i]*f[3]+b[i]*b[3]*(1-f[3]))/a).concat(a*opacity);
  }
  function lum(c) {
    const [r,g,b] = c.slice(0,3).map(x => { x/=255; return x<=.04045 ? x/12.92 : ((x+.055)/1.055)**2.4; });
    return .2126*r + .7152*g + .0722*b;
  }
  const dark = style(d).colorScheme.includes('dark') &&
    (!style(d).colorScheme.includes('light') || matchMedia('(prefers-color-scheme: dark)').matches);
  const base = dark ? [18,18,18,1] : [255,255,255,1];
  const seen = new Set(), groups = new Map();
  let skipped = 0;
  function contrast(e, ink, mark=false, opacity=1) {
    let fg = over(rgba(ink), clear, opacity), bg = clear;
    for (let n=e; n; n=n.parentElement) {
      const s = style(n);
      if ((s.backgroundImage !== 'none' && bg[3]<1) || s.filter !== 'none' || s.mixBlendMode !== 'normal') {
        skipped++;
        return;
      }
      const fill = mark && n === e ? clear : rgba(s.backgroundColor);
      fg = over(fg,fill,+s.opacity);
      bg = over(bg,fill,+s.opacity);
    }
    fg = over(fg,base);
    bg = over(bg,base);
    const a = lum(fg), b = lum(bg);
    return {ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05), key:fg.join()+'|'+bg.join()};
  }
  function checkText(e,s,ink,kind) {
    if (s.textShadow !== 'none') { skipped++; return; }
    const pair = contrast(e,ink,false,kind==='Placeholder' ? +s.opacity : 1);
    if (!pair) return;
    const px = parseFloat(s.fontSize);
    const need = px>=24 || (px>=18.66 && +s.fontWeight>=700) ? 3 : 4.5;
    const key = kind + pair.key + need;
    if (pair.ratio < need && !seen.has(key)) {
      seen.add(key);
      add('text-contrast','high',e,kind+' '+pair.ratio.toFixed(2)+':1, needs '+need+':1');
    }
  }
  for (const e of [body,...all]) {
    if (!painted(e) || e.closest(disabled+',option,script,style,svg,template')) continue;
    const s = style(e), r = rect(e);
    if (r.width<=1 && r.height<=1 && s.overflow==='hidden') continue;
    if (text(e) && !e.matches('textarea')) checkText(e,s,s.webkitTextFillColor || s.color,'Text');
    if (e.matches('input:placeholder-shown,textarea:placeholder-shown') && attr(e,'placeholder')) {
      const p = getComputedStyle(e,'::placeholder');
      if (+p.opacity > 0) checkText(e,p,p.color,'Placeholder');
    }
    if (r.width<4 || r.width>20 || r.height<4 || r.height>20 || e.children.length || text(e) ||
        e.matches('input,img,button,select,textarea,canvas,video') || !rgba(s.backgroundColor)[3]) continue;
    const mark = contrast(e,s.backgroundColor,true);
    if (mark && mark.ratio<3 && !parseFloat(s.borderTopWidth) && s.boxShadow==='none')
      add('indicator-faint','high',e,'Possible state mark '+mark.ratio.toFixed(2)+':1 against its surface. Verify 3:1 if meaningful');
    // Group like shapes within one component. A screen-reader label alone
    // does not disambiguate colors for sighted users.
    const parent = e.parentElement;
    if (text(parent) || [...parent.children].some(c => c!==e && painted(c) &&
        rect(c).width>1 && (text(c) || c.matches('svg,img')))) continue;
    const scope = e.closest('table,ul,ol,[role=list],[role=grid]') || parent.parentElement || parent;
    const key = [sel(scope),parent.localName,e.localName,r.width,r.height,s.borderRadius,s.clipPath,s.transform].join('|');
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(e);
  }
  for (const marks of groups.values()) {
    if (new Set(marks.map(e => style(e).backgroundColor)).size>1)
      add('color-only-indicator','high',marks[0],marks.length+' similar marks vary by color. Verify visible state names or distinct shapes');
  }
  if (skipped) add('contrast-unverified','info',null,skipped+' samples on images, gradients or effects need visual checks');

  let last = 0, headings = 0;
  for (const h of document.querySelectorAll('h1,h2,h3,h4,h5,h6,[role=heading]')) {
    if (!visible(h) || h.matches('[role=none],[role=presentation]')) continue;
    const level = +(attr(h,'aria-level') || h.localName[1]);
    if (level===1) headings++;
    if (last && level>last+1) add('heading-skip','low',h,'Heading level '+last+' followed by '+level);
    if (level) last = level;
  }
  if (headings!==1 && !modal) add('h1-count','low',null,headings+' rendered level-one headings');
  const txt = body.innerText || '';
  if (/lorem ipsum|john doe|jane doe|acme (inc|corp)|your (text|title) here/i.test(txt))
    add('placeholder-content','medium',null,'Possible sample content. Verify the displayed data');
  const scriptCount = re => (txt.match(re)||[]).filter(c => /\p{Letter}/u.test(c)).length;
  const ar = scriptCount(/\p{Script=Arabic}/gu), he = scriptCount(/\p{Script=Hebrew}/gu);
  if ((ar+he)*2 > (txt.match(/\p{Letter}/gu)||[]).length) {
    const script = ar >= he ? 'Arabic' : 'Hebrew';
    if (style(body).direction !== 'rtl' &&
        ![...body.querySelectorAll('main,[role=main]')].some(e => visible(e) && style(e).direction==='rtl'))
      add('rtl-direction','high',null,'Majority '+script+' script in a left-to-right document');
    if (/^(en|fr|es|de|it|pt|ja|zh|ko|ru|nl)(-|$)/i.test(d.lang))
      add('html-lang','medium',null,'Check page language against majority '+script+' script');
  }
  for (const e of [body,...all]) {
    if (!visible(e) || e.matches('script,style,textarea,option')) continue;
    const t = text(e);
    if (/(?=\p{Letter})\p{Script=Arabic}/u.test(t) && parseFloat(style(e).letterSpacing))
      add('arabic-letter-spacing','medium',e,'Check spacing on joined Arabic script');
    if (/\+[\p{Nd}][\p{Nd} ()-]{6,}[\p{Nd}]/u.test(t) &&
        !/[\u2066-\u2069\u200e]/.test(t) && !e.closest('bdi,bdo') && !e.closest('[dir]')?.matches('[dir=ltr i]') &&
        (style(e).direction === 'rtl' || /[\p{Script=Arabic}\p{Script=Hebrew}]/u.test(t)))
      add('bidi-isolation','medium',e,'Check phone number order in RTL text. Consider bdi dir=ltr');
  }

  // Probe several interior points, allowing a label or a descendant to
  // receive the pointer. Recenter before reporting sticky-bar occlusion.
  const scroll = new Map([[window,[scrollX,scrollY]]]);
  function blocked(e) {
    const r = rect(e);
    if (r.width<8 || r.height<8 || e.getClientRects().length>1) return null;
    let blocker = null;
    for (const [u,v] of [[.5,.5],[.15,.25],[.85,.25],[.15,.75],[.85,.75]]) {
      const hit = document.elementFromPoint(r.x+r.width*u,r.y+r.height*v);
      if (!hit) return undefined;
      if (e.contains(hit) || hit.contains(e) || [...(e.labels || [])].some(l => l.contains(hit))) return null;
      blocker ||= hit;
    }
    return blocker;
  }
  try {
    for (const e of targets) {
      if (blocked(e) === null) continue;
      for (let n=e.parentElement; n && n!==d; n=n.parentElement) {
        if (!scroll.has(n) && (n.scrollWidth>n.clientWidth || n.scrollHeight>n.clientHeight))
          scroll.set(n,[n.scrollLeft,n.scrollTop]);
      }
      e.scrollIntoView({block:'center',inline:'center',behavior:'instant'});
      const h = blocked(e);
      if (h) add('control-obscured','high',e,'All five pointer samples blocked after scrolling. Center hits '+sel(h));
    }
  } finally {
    for (const [n,[left,top]] of scroll) n.scrollTo({left,top,behavior:'instant'});
  }
  return out;
}
