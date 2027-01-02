"""Read-only local evidence for an isolated changing cue. Never return page text."""
def inspect_cue(locator, expected, forbidden=()):
    """Match collapsed rendered text exactly. Forbidden fragments are case-insensitive.

    Supply one visible root containing only the value being tested. This does
    not infer units, compute an accessible name, or prove legibility.
    """
    def valid(s):
        return type(s) is str and bool(s.strip()) and len(s) <= 128
    if not valid(expected) or type(forbidden) not in (list, tuple) or len(forbidden) > 12 or not all(valid(x) for x in forbidden):
        raise ValueError("Supply a short expected value and up to twelve nonblank fragments")
    if locator.count() != 1 or not locator.is_visible():
        return {"status": "unverified"}
    return locator.evaluate(r"""(root, args) => {
      const unknown = {status:'unverified'};
      if (!(root instanceof HTMLElement) || root.matches('input,textarea,select') ||
          root.querySelector('input,textarea,select,iframe,canvas') || root.shadowRoot) return unknown;
      const nodes = [root, ...root.querySelectorAll('*')];
      if (nodes.length > 40 || root.textContent.length > 512) return unknown;
      for(let a=root; a; a=a.parentElement) {
        const s=getComputedStyle(a);
        if (+s.opacity===0 || s.contentVisibility==='hidden') return unknown;
      }
      const normalize = x => x.replace(/\s+/gu,' ').trim();
      const fold = x => normalize(x).toLowerCase();
      const actual = normalize(root.innerText);
      const layers = {text:[actual], decoration:[], hint:[]};
      for (const e of nodes) {
        if (e.shadowRoot || e.hasAttribute('aria-labelledby') ||
            e.hasAttribute('aria-describedby')) return unknown;
        if (e !== root && e.closest('[hidden]')) return unknown;
        for (const attr of ['title','aria-label','aria-valuetext']) {
          if (e.hasAttribute(attr)) layers.hint.push(e.getAttribute(attr));
        }
        for (const pseudo of ['::before','::after']) {
          const s=getComputedStyle(e,pseudo), c=s.content;
          if (!['none','normal','""',"''"].includes(c) && s.display!=='none' &&
              s.visibility==='visible' && +s.opacity>0) layers.decoration.push(c);
        }
      }
      const found = values => args[1].some(part=>values.some(v=>fold(v).includes(fold(part))));
      const matches = actual===normalize(args[0]);
      const flags = Object.keys(layers).filter(k=>found(layers[k]));
      return {status: flags.length || !matches ? 'review':'matched',
              nativeMatch:matches, generated:layers.decoration.length>0, flagged:flags};
    }""", [expected, list(forbidden)])
