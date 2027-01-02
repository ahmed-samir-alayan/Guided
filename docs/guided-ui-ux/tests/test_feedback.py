from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,os
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from feedback import inspect_feedback
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['GUIDED_CHROMIUM'])
 p=b.new_page(viewport={'width':320,'height':640})
 def check(parent='',style='',identity='Edition 193',step='Save',expect=False):
  p.set_content(f'<div style="{parent}"><div role="status" style="{style}">Edition 193. Save to apply</div></div>')
  r=inspect_feedback(p.locator('[role=status]'),identity,step)
  assert r['geometric_match']==expect,r
  assert 'Edition' not in str(r)
  print('ok',parent,style,expect)
 check(expect=True);check(identity='Edition 42');check(step='Saved');check(step=None,expect=True)
 for s in ['display:none','visibility:hidden','opacity:0','margin-top:660px','width:4px;overflow:hidden','position:absolute;top:635px','height:5px;overflow:hidden','transform:translateX(-25px)']:check(style=s)
 check('opacity:0');check('height:6px;overflow:hidden;border:30px solid')
 check('overflow:hidden;height:2px','position:fixed;top:0',expect=True)
 for selector in ['section','div']:
  assert inspect_feedback(p.locator(selector),'X')['status']=='unverified'
 try:inspect_feedback(p.locator('div'),' ')
 except ValueError:pass
 else:raise AssertionError
 print('18 feedback checks passed')
