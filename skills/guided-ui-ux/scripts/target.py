"""Sample visible target geometry without opening, scrolling or pressing it.

Import inspect_target in a sync Playwright fixture test. Use this as a lead,
then demonstrate the actual touch and keyboard journey.
"""


def inspect_target(locator, timeout=2500):
    return locator.evaluate("""el => {
      const r = el.getBoundingClientRect();
      const vv = window.visualViewport;
      const scale = vv ? vv.scale : 1;
      const vp = {left:vv?.offsetLeft || 0, top:vv?.offsetTop || 0,
                  width:vv?.width || innerWidth, height:vv?.height || innerHeight};
      const style = getComputedStyle(el);
      const topLevel = window === window.top;
      const round = n => Math.round(n * 100) / 100;
      const contained = r.width > 0 && r.height > 0 &&
        r.x >= vp.left && r.y >= vp.top &&
        r.right <= vp.left+vp.width && r.bottom <= vp.top+vp.height;
      const hit = (fx, fy) => {
        if (!topLevel || r.width <= 0 || r.height <= 0 || vp.left || vp.top) return null;
        const x = r.x + fx * r.width, y = r.y + fy * r.height;
        if (x < 0 || y < 0 || x >= vp.width || y >= vp.height) return false;
        const node = document.elementFromPoint(x,y);
        return node ? el === node || el.contains(node) : false;
      };
      const samples = [[.5,.5],[.25,.25],[.75,.25],[.25,.75],[.75,.75]].map(a=>hit(...a));
      return {
        bounds_css_px:[r.x,r.y,r.width,r.height].map(round),
        viewport_css_px:[vp.left,vp.top,vp.width,vp.height].map(round),
        viewport_scale:round(scale),
        top_level_viewport:topLevel,
        effective_target_size:[round(r.width*scale),round(r.height*scale)],
        effective_font_size:round(parseFloat(style.fontSize)*scale),
        viewport_contained:contained,
        center_hit:samples[0],
        hit_samples:samples,
        likely_enabled:!(el.matches(':disabled') || el.closest('[aria-disabled="true"],[inert]')),
        note:'Frame-local bounds; hit samples only for top-level viewport. Scale-adjusted estimates, not physical sizes; font transforms/zoom, clipping, parent frames, fragmented boxes, custom gestures and accessibility need real input checks.'
      };
    }""", timeout=timeout)
