"""Read-only geometric evidence for a unique sync Playwright status locator.
Supply synthetic expected fragments. No actual page text is returned.
"""
def inspect_feedback(locator, identity, next_step=None, *, timeout=2000):
    for part in [identity] + ([] if next_step is None else [next_step]):
        if not isinstance(part, str) or not part.strip():
            raise ValueError("Use nonempty expected text")
    if locator.count() != 1:
        return {"status":"unverified","reason":"missing or ambiguous locator"}
    return locator.evaluate("""async (e,parts)=>{
        const norm=t=>t.replace(/\\s+/g," ").trim();
        const text=norm(e.innerText || "");
        const r=e.getBoundingClientRect(), v=window.visualViewport;
        const box=[r.x,r.y,r.width,r.height];
        const inside=r.width>0 && r.height>0 && r.x>=(v?.offsetLeft||0) && r.y>=(v?.offsetTop||0)
          && r.right<=(v?.offsetLeft||0)+(v?.width||innerWidth)
          && r.bottom<=(v?.offsetTop||0)+(v?.height||innerHeight);
        let drawn=getComputedStyle(e).visibility==='visible';
        for(let p=e;p;p=p.parentElement) if(+getComputedStyle(p).opacity===0)drawn=false;
        const ratio=await new Promise(resolve=>{
          const finish=n=>{clearTimeout(timer);ob.disconnect();resolve(n)};
          const ob=new IntersectionObserver(([entry])=>finish(entry.intersectionRatio));
          const timer=setTimeout(()=>finish(null),350);
          ob.observe(e);
        });
        const now=e.getBoundingClientRect();
        const stable=e.isConnected && [now.x,now.y,now.width,now.height].every((x,i)=>x===box[i])
          && text===norm(e.innerText || "");
        const id=text.includes(norm(parts[0])),step=parts[1]===null?null:text.includes(norm(parts[1]));
        const fits=e.scrollWidth<=e.clientWidth+1 && e.scrollHeight<=e.clientHeight+1;
        return {status:stable && ratio!==null && window===window.top?'sampled':'unverified',
           identity:id,next_step:step,role:e.getAttribute('role'),live:e.getAttribute('aria-live'),
           bounds:box,intersection:ratio,inside,drawn,fits,stable,has_focus:e.contains(document.activeElement),
           geometric_match:stable && window===window.top && id && step!==false && inside && drawn && fits && ratio>=0.99999};
    }""",[identity,next_step],timeout=timeout)
