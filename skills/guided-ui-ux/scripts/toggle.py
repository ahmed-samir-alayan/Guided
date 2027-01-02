"""Paired state check for a reversible binary switch on an isolated fixture."""
from urllib.parse import urlsplit
from playwright.sync_api import Error

def inspect_toggle(page, control, surface, *, fixture=False, settle=250):
    """Supply sync locators for the focusable input and its visible representation."""
    if not fixture or urlsplit(page.url).hostname not in {'localhost','127.0.0.1','::1'}:
        raise ValueError('local disposable fixture required')
    if not 0<=settle<=5000:
        raise ValueError('settle must be between 0 and 5000 ms')
    out={'semantic': 'unverified','visual':'unverified','restored':'unverified'}
    def sample():
        page.wait_for_timeout(settle)
        value=control.evaluate("""e=>{
            if(e.matches('input[type=checkbox]'))return e.indeterminate ? null : e.checked;
            const state=e.getAttribute('aria-checked') ?? e.getAttribute('aria-pressed');
            return state==='true'?true:state==='false'?false:null;
        }""",timeout=2000)
        return value,surface.screenshot(timeout=3000,caret='hide')
    try:
        control.focus(timeout=2000)
        if not control.evaluate('e=>e===document.activeElement',timeout=2000):
            out['reason']='control not focused'
            return out
        # Normalize keyboard modality before comparing :focus-visible styles.
        page.keyboard.press("Shift")
        first,image=sample()
        if first is None:
            out['reason']='no supported binary state'
            return out
        control.press('Space',timeout=2000)
        second,changed=sample()
        if second is None or second==first:
            out['reason']='no stable binary reversal observed, inspect keyboard support and timing'
            return out
        out['semantic']='changed'
        control.press('Space',timeout=2000)
        third,restored=sample()
        out['restored']='yes' if first==third else 'unverified'
        if first==third and restored==image:
            out['visual']='changed' if image!=changed else 'identical'
        else:
            out['reason']='initial state or rendering did not repeat'
    except Error as error:
        out['reason']=type(error).__name__
    return out
