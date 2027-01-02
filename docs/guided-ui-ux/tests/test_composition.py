import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from composition import sample_group as sample,compare_groups as diff
from playwright.sync_api import sync_playwright
n=0
def check(ok,note):
 global n
 assert ok,note
 n+=1;print('ok',note)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('GUIDED_CHROMIUM','/tmp/chromium'))
 g=b.new_page(viewport=dict(width=390,height=844),is_mobile=True)
 g.set_content('<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}main{overflow:hidden;width:200px}button{display:block;border:none;width:140px;height:45px;font:16px serif}</style><main><button id="test">private-word</button></main><div></div><div></div>')
 def at():return sample(g,['#test'])
 def state():return at()['anchors'][0]['state']
 old=at();el=g.locator('#test')
 check(state()=='inside','inside')
 check(old['anchors'][0]['edge_gaps']==[0,250],'physical gutters')
 check('private-word' not in str(old) and '#test' not in str(old),'no text or selectors')
 check(old['anchors'][0]['apparent_font_px']==16,'font')
 check(diff(old,at())['review']==[],'steady')
 def style(s):el.evaluate('(e,s)=>e.style.cssText=s',s)
 style('width:250px');check(state()=='partial','partial overflow')
 check(diff(old,at())['review']==[[0,'lost first-frame space']],'loss')
 style('margin-left:300px');check(state()=='outside','nested overflow')
 style('display:none');check(state()=='hidden','display');check(diff(old,at())['review'][0][1]=='check replacement path','missing path')
 style('direction:rtl');check('direction' in diff(old,at())['review'][0][1],'rtl')
 style('transform:scale(1)');check(state()=='unsupported','transform')
 style('');g.locator('main').evaluate("e=>e.style.opacity='0'");check(state()=='hidden','ancestor')
 g.locator('main').evaluate("e=>e.style.opacity='1'")
 g.locator('div').first.evaluate("e=>e.style.cssText='position:fixed;inset:0;background:red'")
 check('obstruction' in diff(old,at())['review'][0][1],'covered')
 a=sample(g,['div','[','aside']);check([x['state'] for x in a['anchors']]==['ambiguous','invalid','absent'],'unique required')
 check(diff(old,a)['status']=='unverified','shape mismatch')
 g.set_viewport_size(dict(width=320,height=700));check(diff(old,at())['status']=='unverified','viewport mismatch')
 for v in ['bad',[],['p']*25,['  ']]:
  try:sample(g,v)
  except ValueError:check(True,'input')
  else:raise AssertionError('input')
 g.set_content('<meta name=viewport content="width=device-width,initial-scale=1"><main style="width:15px;overflow:hidden"><button id=test style="width:120px">test</button></main>')
 partial=at()
 style('width:120px;margin-left:10px')
 check(diff(partial,at())['review']==[[0,'smaller visible fragment']],'partial loss')
 check(0<at()['anchors'][0]['exposed_percent']<5,'narrow fragment')
 style('margin-left:300px;direction:rtl;width:120px')
 check(len(diff(partial,at())['review'])==2,'direction and lost fragment')
 style('position:fixed;left:0;top:0');check(state()=='unsupported','escaped clip')
 style('width:120px')
 def parent(s):g.locator('main').evaluate('(e,s)=>e.style.cssText=s',s)
 parent('display:contents;overflow:hidden');check(state()=='inside','no clipping box')
 parent('width:20px;contain:paint');check(state()=='unsupported','paint containment')
 parent('zoom:.8');check(state()=='unsupported','CSS zoom')
 parent('');g.locator('body').evaluate("e=>e.style.overflow='hidden'")
 check(state()=='unsupported','root scroll lock')
 print(n,'composition checks passed')
