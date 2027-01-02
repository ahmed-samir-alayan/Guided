"""Exercise a known modal on an isolated page. Call from a sync Playwright fixture test."""
from urllib.parse import urlsplit
from playwright.sync_api import Error
from time import monotonic

def inspect_modal(page, trigger, panel, *, close=None, resize=360, tabs=30, fixture=False, timeout=2500):
    """Pass Playwright locators. Use a fresh page with a nondestructive open/close path."""
    if not fixture or urlsplit(page.url).hostname not in {'localhost','127.0.0.1','::1'}:
        raise ValueError('use an isolated disposable local page and fixture=True')
    out={}
    def check(key,v):
        out[key]='pass' if v else 'fail'
    def inside():
        return panel.evaluate('e=>e.contains(document.activeElement)',timeout=timeout)
    def until(condition):
        end=monotonic()+timeout/1000
        while monotonic()<end:
            if condition():return True
            page.wait_for_timeout(40)
        return False
    stage='keyboard_open'
    try:
        trigger.focus(timeout=timeout)
        trigger.press('Enter',timeout=timeout)
        panel.wait_for(state='visible',timeout=timeout)
        check(stage,True)
        stage='initial_focus'
        check(stage,until(inside))
        stage='named_dialog'
        # Test the specified container or a descendant, not an unrelated dialog elsewhere.
        named=panel.evaluate("""e=>{
          const d=e.matches('dialog,[role=dialog],[role=alertdialog]') ? e :
            e.querySelector('dialog,[role=dialog],[role=alertdialog]');
          return !!d && !!(d.getAttribute('aria-label')?.trim() || d.title?.trim() ||
            d.getAttribute('aria-labelledby')?.split(/\\s+/).some(i=>document.getElementById(i)?.textContent.trim()));
        }""",timeout=timeout)
        check(stage,named)
        for key,press in [('reverse_containment','Shift+Tab'),('forward_containment','Tab')]:
            stage=key
            if not inside():
                out[key]='unverified'
                continue
            start=page.evaluate_handle('document.activeElement')
            for n in range(max(1,min(tabs,100))):
                page.keyboard.press(press)
                if not inside():
                    check(key,False)
                    break
                if start.evaluate('e=>document.activeElement===e'):
                    check(key,True)
                    break
            else:out[key]='unverified'
            start.dispose()
            if not inside() and panel.is_visible():
                panel.locator('button:enabled,input:enabled:not([type=hidden]),a[href],[tabindex="0"]').filter(visible=True).first.focus(timeout=timeout)
        stage='escape'
        page.keyboard.press('Escape')
        check(stage,until(lambda:not panel.is_visible()))
        if out[stage]!='pass':return out
        stage='return_focus'
        check(stage,until(lambda:trigger.evaluate('e=>document.activeElement===e',timeout=timeout)))
        stage='pointer_open'
        trigger.click(timeout=timeout)
        panel.wait_for(state='visible',timeout=timeout)
        check(stage,True)
        if resize and page.viewport_size:
            stage='resize_fit'
            page.set_viewport_size({'width':resize,'height':page.viewport_size['height']})
            page.wait_for_timeout(300)
            box=panel.bounding_box(timeout=timeout)
            check(stage,box and box['x']>=-1 and box['x']+box['width']<=resize+1)
        if close is not None:
            stage='pointer_close'
            close.click(timeout=timeout)
            check(stage,until(lambda:not panel.is_visible()))
    except Error as e:
        out[stage]='unverified'
        out['incomplete']=type(e).__name__
    return out
