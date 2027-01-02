() => {
  const controls=[...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[contenteditable=true],[tabindex]')].filter(e=>e.tabIndex>=0&&!e.disabled&&e.getClientRects().length&&!e.closest('[inert]'));
  const style=(e,pseudo=null)=>{
    if(!e)return '';
    const s=getComputedStyle(e,pseudo);
    return [s.outlineStyle,s.outlineWidth,s.outlineColor,s.boxShadow,s.borderColor,s.backgroundColor,s.textDecorationLine,s.color,s.opacity,s.fill,s.filter,s.content].join('|')
  };
  const snapshot=e=>[e,e.parentElement,e.nextElementSibling,e.previousElementSibling,...(e.labels||[]),e.firstElementChild].filter(Boolean).map(x=>style(x)+style(x,':before')+style(x,':after')).join('/');
  const batch=controls.slice(0,60), baseline=new Map(batch.map(e=>[e,snapshot(e)])), visited=new Set();
  window.__guidedCheckFocus=()=>{
    const e=document.activeElement;
    if(!baseline.has(e)||visited.has(e))return null;
    visited.add(e);
    const selector=/^[a-z][a-z_-]{0,39}$/i.test(e.id)?'#'+CSS.escape(e.id):e.localName+' [tab sample '+(batch.indexOf(e)+1)+']';
    return {selector,unchanged:baseline.get(e)===snapshot(e)};
  };
  return {available:controls.length,sampled:batch.length};
}
