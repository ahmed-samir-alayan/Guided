"""Read-only, top-level sync Playwright probes. Use synthetic fixtures.
No page text, URLs or screenshots in results. These are evidence, not grades.
"""
def inspect_token(locator, token, *, timeout=2500):
    """One literal, compact ASCII technical token in ordinary horizontal DOM text.
    Requires one ancestor containing exactly one occurrence. Coordinates are CSS px.
    """
    if not isinstance(token,str) or not 2 <= len(token) <= 128 or not token.isascii() or not token.isprintable() or ' ' in token:
        raise ValueError('Use a compact printable ASCII fixture token (2–128 characters)')
    if locator.count()!=1:
        return dict(status='unverified',reason='locator must be unique')
    return locator.evaluate("""(el,t)=>{
      const unknown=reason=>({status:'unverified',reason});
      if(window!==window.top || getComputedStyle(el).writingMode!=='horizontal-tb')
        return unknown('frame or vertical text');
      let w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,s='',nodes=[];
      while(n=w.nextNode()){
        if(s.length+n.length>32768)return unknown('narrow the text scope');
        s+=n.data;nodes.push([n,s.length-n.length,s.length]);
      }
      const start=s.indexOf(t);
      if(start<0 || s.indexOf(t,start+1)>=0)return unknown('missing or repeated substring');
      const range=document.createRange(),p=[];
      let clipped=false,inView=true;
      const v=visualViewport;
      for(let i=start;i<start+t.length;i++){
        const [node,j]=nodes.find(a=>i>=a[1]&&i<a[2]);
        const parent=node.parentElement;
        const style=getComputedStyle(parent);
        if(style.visibility!=='visible'||style.writingMode!=='horizontal-tb'||style.textTransform!=='none')
          return unknown('hidden, vertical or transformed text');
        range.setStart(node,i-j);range.setEnd(node,i-j+1);
        const boxes=range.getClientRects();
        if(boxes.length!==1||!boxes[0].width||!boxes[0].height)return unknown('no unique glyph box');
        const r=boxes[0];
        if(r.left<v.offsetLeft||r.right>v.offsetLeft+v.width||r.top<v.offsetTop||r.bottom>v.offsetTop+v.height)inView=false;
        for(let e=parent;e;e=e.parentElement){
          const c=getComputedStyle(e);
          if(+c.opacity===0||c.transform!=='none'||[c.scale,c.translate,c.rotate,c.webkitTextSecurity].some(x=>x&&x!=='none'))
            return unknown('masked, opacity or transform');
          if(e===document.documentElement||e===document.body||c.display==='inline')continue;
          const a=e.getBoundingClientRect(),x=a.left+e.clientLeft,y=a.top+e.clientTop;
          if((c.overflowX!=='visible'&&(r.left<x-1||r.right>x+e.clientWidth+1))||
             (c.overflowY!=='visible'&&(r.top<y-1||r.bottom>y+e.clientHeight+1)))clipped=true;
        }
        p.push([r.left+r.width/2,r.top+r.height/2]);
      }
      const ys=p.map(a=>a[1]),oneLine=Math.max(...ys)-Math.min(...ys)<=2;
      const increasing=p.every(([x],i)=>!i||x>p[i-1][0]);
      return {status:'sampled',one_line:oneLine,ltr:oneLine?increasing:null,
        inside_viewport:inView,possible_clip:clipped,visual_scale:v.scale};
    }""",token,timeout=timeout)


def compare_position(before, after):
    """Compare two capture_position samples. Also verify visual state and actual hit."""
    import math
    for k in ['viewport_css_px','viewport_scale','scroll_xy','nested_scroll','top_level_viewport']:
        if k not in before or k not in after or before[k]!=after[k]:
            return dict(status='unverified',reason='unmatched context')
    if not before['top_level_viewport']:
        return dict(status='unverified',reason='frame-local coordinates')
    a,b=before['bounds_css_px'],after['bounds_css_px']
    if any(len(r)!=4 or not all(math.isfinite(x) for x in r) or min(r[2:])<=0 for r in [a,b]):
        return dict(status='unverified',reason='missing geometry')
    delta=[b[i]+b[i+2]/2-a[i]-a[i+2]/2 for i in (0,1)]
    return dict(status='sampled',dx=round(delta[0],2),dy=round(delta[1],2),
                center_shift_css_px=round(math.hypot(*delta),2),
                width_change_css_px=round(b[2]-a[2],2),
                height_change_css_px=round(b[3]-a[3],2))


def capture_position(locator, *, timeout=2500):
    """Sample only. No auto-scroll, focus or click. Use on the same logical control."""
    if locator.count()!=1:
        return dict(status='unverified',reason='locator must be unique')
    return locator.evaluate("""e=>{
      const v=visualViewport, r=e.getBoundingClientRect(), nested_scroll=[];
      if(getComputedStyle(e).visibility!=='visible')return {status:'unverified',reason:'hidden'};
      for(let p=e;p;p=p.parentElement){
        let c=getComputedStyle(p);
        if(+c.opacity===0||c.contentVisibility==='hidden')return {status:'unverified',reason:'hidden ancestor'};
        if(p!==e&&p!==document.scrollingElement&&(p.scrollLeft||p.scrollTop))
          nested_scroll.push([p.scrollLeft,p.scrollTop]);
      }
      return {nested_scroll,viewport_css_px:[v.offsetLeft,v.offsetTop,v.width,v.height],
        viewport_scale:v.scale,top_level_viewport:window===top,scroll_xy:[scrollX,scrollY],
        bounds_css_px:[r.left,r.top,r.width,r.height]};
    }""",timeout=timeout)
