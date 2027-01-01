"""Visual leads for a finite set of peer panels or repeated data rows.

Works with the sync Playwright API on a top-level page. Never scrolls, writes to
the page, reads values or emits labels. Geometry and hit tests require visual review.
"""


def sample(page, peers, cells=None, expected=None, limit=60):
    """Pass CSS selectors for comparable peers and optionally their required cells.

    expected is the number of cells per record, not the total result count.
    Use a selector for direct children if records can nest. Match the same logical
    controls and ensure the same IDs separately before comparing snapshots.
    """
    if (not isinstance(peers, str) or not peers.strip() or len(peers) > 256
            or type(limit) is not int or not 1 <= limit <= 100):
        raise ValueError('Use a short CSS selector and a limit from 1 to 100')
    if cells is None:
        if expected is not None:
            raise ValueError('A cell count requires a cell selector')
    elif (not isinstance(cells, str) or not cells.strip() or len(cells) > 256
          or type(expected) is not int or not 1 <= expected <= 32):
        raise ValueError('Supply the selector and the exact number of required cells')
    return page.evaluate("""([selector, cells, count, limit])=>{
      const v=window.visualViewport;
      if(!v || window!==window.top || v.offsetTop || v.offsetLeft)
        return {status:'unverified'};
      let all;
      try { all=document.querySelectorAll(selector); if(cells)document.querySelector(cells) }
      catch { return {status:'invalid selector'} }
      if(!all.length)return {status:'absent'};
      let boxes=[], covered=[], missing=[], full=[], overflow=[], overlaps=[];
      const shown=e=>{
        if(!e.getClientRects().length||getComputedStyle(e).visibility!=='visible')return false;
        for(let a=e;a;a=a.parentElement){
          const s=getComputedStyle(a);
          if(+s.opacity===0 || s.contentVisibility==='hidden')return false;
        }
        return true;
      }
      for (const [i,peer] of Array.from(all).slice(0,limit).entries()) {
        const r=peer.getBoundingClientRect();
        if(!r.width||!r.height||!shown(peer)){missing.push(i);continue}
        for(const [j,b] of boxes){
          const w=Math.min(r.right,b.right)-Math.max(r.left,b.left);
          const h=Math.min(r.bottom,b.bottom)-Math.max(r.top,b.top);
          if(w>1 && h>1)overlaps.push([j,i,Math.round(w*h)])
        }
        boxes.push([i,r]);
        const parts=cells?Array.from(peer.querySelectorAll(cells)):[peer];
        if(parts.length!==(count||1)){missing.push(i);continue}
        let ok=true;
        for(const e of parts){
          const b=e.getBoundingClientRect();
          if(e.clientWidth && (e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1))
            if(!overflow.includes(i))overflow.push(i);
          if(!b.width||!b.height||b.top<0||b.left<0||b.bottom>v.height||
             b.right>v.width||!shown(e)){ok=false;continue}
          if(![.1,.5,.9].every(t=>e.contains(document.elementFromPoint(
               b.x+b.width/2,b.y+t*b.height)))){
            if(!covered.includes(i))covered.push(i);
            ok=false
          }
        }
        if(ok)full.push(i);
      }
      return {status:all.length>limit?'partial':'sampled',mounted:all.length,
              sampled:Math.min(all.length,limit),inFrame:full,checkCoverage:covered,
              checkOverflow:overflow,missing,overlaps,viewport:[v.width,v.height]};
    }""", [peers, cells, expected, limit])
