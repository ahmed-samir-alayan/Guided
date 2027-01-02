import sys,os
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from target import inspect_target
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['GUIDED_CHROMIUM'])
 g=b.new_page(viewport=dict(width=320,height=640),has_touch=True,is_mobile=True)
 g.set_content('''<meta name="viewport" content="width=device-width, initial-scale=1">
 <style>body{margin:0;height:1000px} button{position:absolute;width:44px;height:44px;font-size:16px}
 #ok{top:8px;left:8px}#covered{top:65px;left:8px}#cover{position:absolute;top:60px;left:0;width:80px;height:60px;background:#eee}
 #off{top:800px;left:8px}#disabled{top:140px;left:8px}
 #wrap{position:absolute;top:200px;left:8px;overflow:hidden;width:24px;height:44px}
 #clipped{left:0;top:0}</style>
 <button id="ok">ok</button><button id="covered">covered</button><div id="cover"></div>
 <button id="off">off</button><button id="disabled" disabled>no</button>
 <div id="wrap"><button id="clipped">clip</button></div>''')
 def data(i):return inspect_target(g.locator('#'+i))
 assert data('ok')['center_hit'] and data('ok')['effective_target_size']==[44,44]
 assert data('covered')['center_hit'] is False
 assert not data('off')['viewport_contained'] and not data('off')['center_hit']
 assert not data('disabled')['likely_enabled']
 x=data('clipped')
 assert any(x['hit_samples']) and not all(x['hit_samples'])
 assert g.evaluate('scrollY')==0
 g.set_content('<meta name="viewport" content="width=device-width, initial-scale=0.8"><button style="width:44px;height:44px;font-size:16px">x</button>')
 x=inspect_target(g.locator('button'))
 assert 34<=x['effective_target_size'][0]<=37 and .79<=x['viewport_scale']<=.81
 g.set_content('<meta name="viewport" content="width=device-width, initial-scale=1"><iframe style="position:absolute;top:900px" srcdoc="<button>Offscreen frame</button>"></iframe>')
 x=inspect_target(g.frame_locator('iframe').get_by_role('button'))
 assert not x['top_level_viewport'] and x['center_hit'] is None and all(v is None for v in x['hit_samples'])
 b.close()
print('8 checks passed')
