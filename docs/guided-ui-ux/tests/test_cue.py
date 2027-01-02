from pathlib import Path
import os, sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from cue import inspect_cue
count=0
def check(test,label):
 global count
 assert test,label
 count+=1;print('pass',label)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['GUIDED_CHROMIUM'])
 g=b.new_page()
 def test(markup,expected='3',bad=('hours',)):
  g.set_content(markup)
  return inspect_cue(g.locator('button'),expected,bad)
 def status(markup):
  return test(markup)['status']
 check(status('<p>3</p>')=='unverified','absent')
 check(status('<button>3</button><button>3</button>')=='unverified','ambiguous')
 check(status('<button hidden>3</button>')=='unverified','hidden')
 check(status('<div style="opacity:0"><button>3</button></div>')=='unverified','transparent ancestor')
 check(status('<button>3</button>')=='matched','count')
 check(status('<button>33</button>')=='review','strict value')
 check(test('<button dir=rtl>٤٠   ساعة</button>','٤٠ ساعة')['nativeMatch'],'RTL and whitespace')
 check(test('<button>3 <b>hOuRS</b></button>')['flagged']==['text'],'stale visible unit')
 stale=test('<style>span::after{content:" HOURS"}</style><button><span>3</span></button>')
 check(stale['generated'] and stale['flagged']==['decoration'],'stale CSS unit')
 check(test('<button title="40 Hours">3</button>')['flagged']==['hint'],'stale title')
 check(test('<button aria-label="hours">3</button>')['flagged']==['hint'],'stale name')
 check(test('<button aria-valuetext="3 hours">3</button>')['flagged']==['hint'],'stale valuetext')
 check(status('<button><input value="3"></button>')=='unverified','form')
 check(status('<button>'+'<i></i>'*41+'3</button>')=='unverified','large subtree')
 check(status('<button>'+'a'*550+'</button>')=='unverified','large text')
 check('private' not in json.dumps(test('<button>private</button>')),'no customer text')
 check(test('<style>button::before{content:"3"}</style><button style="width:30px;height:20px"></button>')['status']=='review','generated-only value')
 g.set_content('<button>40 hours</button>')
 target=g.locator('button')
 check(inspect_cue(target,'40 hours',[])['status']=='matched','sum before transition')
 target.evaluate("e=>e.innerText='3'")
 check(inspect_cue(target,'3',['hours'])['status']=='matched','count after transition')
 for expect,bad in [('',[]),(True,[]),('x','x'),('x',[None]),('x',['a']*13),('x',[' '])]:
  try:inspect_cue(target,expect,bad)
  except ValueError:check(True,'input validation')
  else:raise AssertionError('bad input accepted')
 check(status('<button aria-labelledby="mode">3</button><span id="mode">hours</span>')=='unverified','external label')
 check(status('<button aria-describedby="meta">3</button>')=='unverified','external description')
 check(status('<button>3<span hidden>hours</span></button>')=='unverified','ambiguous hidden child')
 g.set_content('<style>.sum::after{content:" hrs"}</style><button class=sum>3</button>')
 check(inspect_cue(target,'3',['hrs'])['status']=='review','same number and stale suffix')
 target.evaluate("e=>e.classList.remove('sum')")
 check(inspect_cue(target,'3',['hrs'])['status']=='matched','same number and corrected suffix')
 b.close()
print(count,'cue checks passed')
