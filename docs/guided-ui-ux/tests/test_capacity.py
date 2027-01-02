from pathlib import Path
import sys,os,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from capacity import sample
count=0
def check(cond,label):
 global count
 assert cond,label
 count+=1
 print('pass',label)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['GUIDED_CHROMIUM'])
 page=b.new_page(viewport={'width':320,'height':240})
 page.set_content("""<style>body{margin:0}article{display:flex;height:55px}span{width:50%;overflow:hidden;white-space:nowrap}</style>
 <article><span>PrivateValue</span><span>10</span></article>
 <article><span>Test</span><span>11</span></article>
 <article><span>Test</span><span>12</span></article>
 <article><span>Test</span><span>13</span></article>
 <article><span>Test</span><span>14</span></article>
 <article><span>Test</span></article>""")
 def get():return sample(page,'article','span',2)
 r=get();check(r['mounted']==6 and r['inFrame']==[0,1,2,3],'partial last record excluded')
 check(r['missing']==[5],'incomplete records flagged')
 check('PrivateValue' not in json.dumps(r),'no raw labels')
 check(not r['overlaps'],'no overlap at shared boundary')
 check(sample(page,'article',limit=3)['status']=='partial','cap disclosed')
 check(sample(page,'aside')['status']=='absent','absence not success')
 check(sample(page,'[')['status']=='invalid selector','invalid selector')
 page.add_style_tag(content="article:nth-child(2){transform:translateY(-8px)}")
 check(get()['overlaps']==[[0,1,2560]],'transformed overlaps')
 page.add_style_tag(content="article:nth-child(3){opacity:0}article:nth-child(4)>span{width:3px}")
 r=get();check(2 in r['missing'],'transparent peer');check(3 in r['checkOverflow'],'overflow flagged separately')
 page.add_style_tag(content="body:after{content:'';position:fixed;inset:0;background:white}")
 r=get();check(0 in r['checkCoverage'] and not r['inFrame'],'overlay blocks visible centers')
 check(page.evaluate('scrollY')==0,'no movement')
 for params in [('',),('article','span'),('article',None,5),('article','span',False),('article','span',33),('article',None,None,101),('article',None,None,0)]:
  try:sample(page,*params)
  except ValueError:check(True,'reject '+str(params))
  else:raise AssertionError(params)
 page.set_content("""<style>body{margin:0}article{display:flex;height:50px}span{width:50%;overflow:hidden;white-space:nowrap}article+article{margin-top:240px}</style>
 <article><span>A</span><span>B</span></article>
 <article><span>LongWordRepeatedLongWordRepeatedLongWord</span><span>B</span></article>""")
 r=get()
 check(r['inFrame']==[0] and r['checkOverflow']==[1],'offscreen overflow separate from capacity')
 page.evaluate("scrollTo(0, document.body.scrollHeight)")
 r=get()
 check(r['inFrame']==[1] and r['checkOverflow']==[1],'clipped cell flags its visible row')
print(count,'capacity checks passed')
