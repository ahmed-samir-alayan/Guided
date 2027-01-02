import os,sys
from pathlib import Path as P
sys.path.insert(0,str(P(sys.argv[1])/'scripts'))
from landing import observe
from playwright.sync_api import sync_playwright
count=0
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['GUIDED_CHROMIUM'])
 page=b.new_page(viewport={'width':320,'height':568})
 page.set_content("""<body style="margin:0"><div id="a">Private</div><div id="b">Second</div>
 <div style="height:10px;overflow:hidden"><div id="c" style="height:60px">clipped</div></div>
 <div id="d" hidden></div><div id="e" style="margin-top:800px">Off</div>
 <div id="f" style="transform:scale(2)">Transform</div>""")
 def check(sel,status):
  global count
  r=observe(page,sel)
  assert r['status']==status and 'Private' not in str(r),r
  count+=1
 check(['#a','#b'],'in frame')
 for name in ['#c','#d','#e','#missing']:check(['#a',name],'review')
 for name in ['div','[','#f']:check([name],'unverified')
 result=observe(page,["#a","#f","["])
 assert result["status"]=="unverified" and result["viewport_only"][0]["fits"] and not result["viewport_only"][1]["fits"] and result["viewport_only"][2] is None
 count+=1
 page.evaluate("""()=>{let d=document.createElement('div');d.style='position:fixed;inset:0;background:black';document.body.append(d)}""")
 check(['#a'],'review')
 assert page.evaluate('scrollY')==0
 for bad in [[],['#a','#a'],[''],[1],'div',list('abcdefghi')]:
  try:observe(page,bad)
  except ValueError:count+=1
  else:raise AssertionError(bad)
print(count,'landing checks passed')
