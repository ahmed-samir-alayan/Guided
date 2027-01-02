"""Compare a small list of visual anchors in matched browser frames.

Use only fixed selectors in synthetic fixtures. No screenshots, text, URLs, storage,
styling or interactions. These measurements are leads for review, never ratings.
"""
def sample_group(page, selectors):
    """Take one atomic layout read from a Playwright Page. Results use input order."""
    if type(selectors) not in (list, tuple) or not 1 <= len(selectors) <= 24:
        raise ValueError('supply 1 to 24 CSS selectors')
    if not all(type(x) is str and 0 < len(x.strip()) <= 256 for x in selectors):
        raise ValueError('use short non-empty CSS selectors')
    return page.evaluate("""selectors=>{
      const vv=window.visualViewport;
      if(!vv||window!==window.top)return {status:'unverified'};
      const rnd=x=>Math.round(x*100)/100;
      const left=vv.offsetLeft,top=vv.offsetTop;
      const sample=sel=>{
        let matches;
        try{matches=document.querySelectorAll(sel)}catch{return {state:'invalid'}}
        if(!matches.length)return {state:'absent'};
        if(matches.length!==1)return {state:'ambiguous'};
        const e=matches[0],r=e.getBoundingClientRect(),s=getComputedStyle(e);
        if(!r.width||!r.height||s.visibility!=='visible')return {state:'hidden'};
        let escaped=false;
        let x=left,y=top,X=x+vv.width,Y=y+vv.height;
        for(let a=e;a;a=a.parentElement){
          const c=getComputedStyle(a);
          if(+c.opacity===0||c.contentVisibility==='hidden')return {state:'hidden'};
          if(c.display==='contents')continue;
          if(c.zoom&&parseFloat(c.zoom)!==1)return {state:'unsupported'};
          if(c.transform!=='none'||[c.translate,c.rotate,c.scale].some(v=>v&&v!=='none')
             ||c.clipPath!=='none'||c.writingMode!=='horizontal-tb'
             ||(c.maskImage&&c.maskImage!=='none'))return {state:'unsupported'};
          const clips=c.overflowX!=='visible'||c.overflowY!=='visible';
          if(a!==e && (/(paint|strict|content$)/.test(c.contain)||c.contentVisibility==='auto'))
            return {state:'unsupported'};
          if(clips && a!==e && c.display!=='inline' &&
            (escaped||a===document.body||a===document.documentElement))return {state:'unsupported'};
          if(c.position==='fixed'||c.position==='absolute')escaped=true;
          if(a===e||a===document.documentElement||c.display==='inline')continue;
          const b=a.getBoundingClientRect();
          if(c.overflowX!=='visible'){x=Math.max(x,b.left+a.clientLeft);X=Math.min(X,b.left+a.clientLeft+a.clientWidth)}
          if(c.overflowY!=='visible'){y=Math.max(y,b.top+a.clientTop);Y=Math.min(Y,b.top+a.clientTop+a.clientHeight)}
        }
        const visible=Math.max(0,Math.min(r.right,X)-Math.max(r.left,x))*Math.max(0,Math.min(r.bottom,Y)-Math.max(r.top,y));
        const full=r.left>=x-.5&&r.top>=y-.5&&r.right<=X+.5&&r.bottom<=Y+.5;
        const pixel=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
        return {state:visible===0?'outside':full?'inside':'partial',
          exposed_percent:rnd(100*visible/(r.width*r.height)),
          center_in_subtree:!!pixel&&e.contains(pixel),
          box:[r.left-left,r.top-top,r.width,r.height].map(rnd),
          edge_gaps:[r.left-left,left+vv.width-r.right].map(rnd),
          apparent_font_px:rnd(parseFloat(s.fontSize)*vv.scale),
          direction:s.direction}
      };
      return {status:'sampled',screen:[vv.width*vv.scale,vv.height*vv.scale].map(rnd),
        scale:vv.scale,scroll:[scrollX,scrollY],anchors:selectors.map(sample)}
    }""",list(selectors))


def compare_groups(before, after):
    """Flag changes at matching displayed viewport dimensions. Review each in context.

    The caller must match the journey, input, screen, theme, scroll and logical
    anchor order. This permits different selectors for equivalent new controls.
    """
    if (before.get('status')!='sampled' or after.get('status')!='sampled'
            or len(before['anchors'])!=len(after['anchors'])
            or before['scroll']!=after['scroll']
            or any(abs(a-b)>1 for a,b in zip(before['screen'],after['screen']))):
        return dict(status='unverified',reason='unmatched frames')
    flags=[]
    for i,(a,b) in enumerate(zip(before['anchors'],after['anchors'])):
        x,y=a['state'],b['state']
        if {x,y} & {'ambiguous','invalid','unsupported'}:
            flags.append([i,'unverified'])
        elif x in ('partial','inside','outside') and y in ('hidden','absent'):
            flags.append([i,'check replacement path'])
        if (x=='inside' and y in ('outside','partial')) or (x=='partial' and y=='outside'):
            flags.append([i,'lost first-frame space'])
        if x==y=='partial' and b['exposed_percent']<a['exposed_percent']:
            flags.append([i,'smaller visible fragment'])
        if a.get('center_in_subtree') and b.get('center_in_subtree') is False:
            flags.append([i,'inspect obstruction or pointer delegation'])
        if 'direction' in a and 'direction' in b and a['direction']!=b['direction']:
            flags.append([i,'check reading direction'])
    return dict(status='sampled',review=flags,scale_changed=before['scale']!=after['scale'])


def check_insertion(before, after, marker, boundaries, undone=None):
    """Compare a disposable edit and its undo. Never return the source text."""
    if (not all(type(x) is str for x in (before, after, marker))
            or not marker or marker in before or type(boundaries) not in (list, tuple)
            or len(boundaries) != 2 or any(type(i) is not int for i in boundaries)
            or not 0 <= boundaries[0] < boundaries[1] <= len(before)
            or boundaries[1] != boundaries[0] + 1
            or (undone is not None and type(undone) is not str)):
        return {"status": "unverified", "reason": "invalid fixture or boundary"}
    placed = any(after == before[:i] + marker + before[i:] for i in boundaries)
    restored = None if undone is None else undone == before
    status = "failed" if not placed or restored is False else (
        "unverified" if restored is None else "matched")
    return {"status": status, "placement": placed, "restored": restored}
