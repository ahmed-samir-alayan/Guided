from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from visual import inspect_token as read,capture_position as capture,compare_position as compare
from playwright.sync_api import sync_playwright
n=0
def test(x,note):
 global n
 assert x,note
 n+=1;print('ok',note)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['GUIDED_CHROMIUM'])
 g=b.new_page(viewport={'width':390,'height':844},is_mobile=True)
 t='2026-12-14'
 def fixture(s,sty=''):
  g.set_content('<meta name=viewport content="width=device-width,initial-scale=1"><div dir=rtl style="font:18px sans-serif">التاريخ <span id=x style="'+sty+'">'+s+'</span> اليوم</div>')
  return read(g.locator('#x'),t)
 r=fixture(t);test(not r['ltr'] and r['one_line'],'visual order differs from textContent')
 r=fixture('<bdi dir=ltr>'+t+'</bdi>');test(r['ltr'] and r['inside_viewport'],'isolated ISO')
 test(t not in str(r),'no token leak')
 test(fixture('<bdi dir=ltr>2026-<em>12</em>-14</bdi>')['ltr'],'split nodes')
 test(fixture(t+' '+t)['status']=='unverified','duplicate')
 test(fixture('none')['status']=='unverified','missing text')
 for sty in ['display:none','visibility:hidden','opacity:0','writing-mode:vertical-lr','text-transform:uppercase','display:block;transform:scale(.5)']:
  test(fixture(t,sty)['status']=='unverified',sty)
 test(fixture(t,'display:block;direction:ltr;width:32px;word-break:break-all')['ltr'] is None,'wrap not inversion')
 test(fixture(t,'display:block;direction:ltr;width:32px;white-space:nowrap;overflow:hidden')['possible_clip'],'clipping')
 test(not fixture(t,'position:absolute;top:1500px')['inside_viewport'],'offscreen')
 for token in ['','a','مصر','X Y','x'*129]:
  try:read(g.locator('#x'),token)
  except ValueError:test(True,'bad input')
  else:raise AssertionError
 g.set_content('<meta name=viewport content="width=device-width,initial-scale=1"><button>A</button><button>B</button><div style="height:2000px"></div>')
 a=g.locator('button').first
 test(read(g.locator('button'),'AB')['status']=='unverified','ambiguous scope')
 test(read(g.locator('section'),'AB')['status']=='unverified','missing scope')
 old=capture(a);test(compare(old,capture(a))['center_shift_css_px']==0,'stable')
 a.evaluate('e=>e.style.transform="translate(3px,4px)"')
 test(compare(old,capture(a))['center_shift_css_px']==5,'moved')
 g.evaluate('scrollTo(0,100)');test(compare(old,capture(a))['status']=='unverified','different scroll')
 g.evaluate('scrollTo(0,0)');g.set_viewport_size(dict(width=320,height=600));test(compare(old,capture(a))['status']=='unverified','different viewport')
 test(compare(old,capture(g.locator("section")))['status']=='unverified','missing target')
 test(compare(old,{**old,'bounds_css_px':[0,0,0,0]})['status']=='unverified','zero area')
 for sty in ['scale:-1 1','rotate:180deg','translate:10px','-webkit-text-security:disc']:
  test(fixture(t,sty)['status']=='unverified',sty)
 g.set_content('<div style="height:50px;overflow:auto"><aside style="height:36px"></aside><button>OK</button><footer style="height:180px"></footer></div>')
 a=g.locator('button');old=capture(a);g.locator('div').evaluate('e=>e.scrollTop=35')
 test(compare(old,capture(a))['status']=='unverified','nested scroll changed')
 g.locator('div').evaluate('e=>e.scrollTop=0')
 a.evaluate('e=>e.style.visibility="hidden"')
 test(compare(old,capture(a))['status']=='unverified','hidden but stable geometry')
 a.evaluate('e=>e.style.visibility="visible"')
 g.locator('div').evaluate('e=>e.style.opacity=0')
 test(compare(old,capture(a))['status']=='unverified','transparent ancestor')
 g.set_content('<div style="display:grid;place-items:center;height:300px"><button style="width:164px;height:73px">row</button></div>')
 cell=g.locator('button')
 old=capture(cell)
 cell.evaluate("e=>Object.assign(e.style,{width:'82px',height:'112px'})")
 diff=compare(old,capture(cell))
 test(diff['center_shift_css_px']==0 and diff['width_change_css_px']==-82 and diff['height_change_css_px']==39,'stable center hides collapsed width')
 cell.evaluate("e=>Object.assign(e.style,{width:'164px',height:'73px'})")
 test(compare(old,capture(cell))['width_change_css_px']==0,'identifier width restored')
 print(n,'visual checks passed')
