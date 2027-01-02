"""Offline regression tests. Usage: python quality.py /path/to/guided-ui-ux"""
import sys, tempfile, json, subprocess, re, csv
from pathlib import Path
skill=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(skill/'scripts'))
from compare import compare
from probe import route_id
count=0
def check(success,label):
 global count
 if not success:raise AssertionError(label)
 print('ok',label);count+=1
check(route_id('http://127.0.0.1:39291')==route_id('http://127.0.0.1:39291/'),'bare origin canonicalization')
for path in [skill/'SKILL.md',*sorted((skill/'references').glob('*.md'))]:
 broken=[p for p in re.findall(r'\]\(([^)#]+)',path.read_text()) if '://' not in p and not (path.parent/p).is_file()]
 check(not broken,f'links {path.name}: {broken}')
ids=re.findall(r'\*\*([AR]\d\d) ',''.join((skill/'references'/f'{n}.md').read_text() for n in ['visual-craft','product-quality','interactions']))
expected={f'R{i:02}' for i in range(1,53)}|{f'A{i:02}' for i in range(1,25)}
check(len(ids)==len(expected) and set(ids)==expected,'76 unique concepts')
check(set(re.findall(r'\b[AR]\d\d\b',(skill/'references'/'concept-index.md').read_text()))==expected,'index completeness')
def doc(url='x',contexts=('mobile','desktop'),seen=('mobile','desktop'),profile='fixture',status='measured'):
 return dict(profile=profile,pages=[dict(url=url,context=c,status=status) for c in contexts],
    runtime=[dict(url=url,check='field-label',selector='#form',seen_at=seen)])
for label,other in [('unvisited route',doc('y')),('different profile',doc(profile='other')),('failed page',doc(status='unverified'))]:
 d=compare(doc(),other)
 check(not d['no_longer_seen'] and len(d['unverified'])==2,label)
d=compare(doc(),doc(contexts=['desktop'],seen=['desktop']))
check(len(d['unverified'])==1 and len(d['remaining'])==1 and not d['no_longer_seen'],'partial viewport coverage')
d=compare(doc(seen=['mobile']),doc(seen=['desktop']))
check(len(d['new'])==1 and len(d['no_longer_seen'])==1,'moved to different width')
with tempfile.TemporaryDirectory() as work:
 f=Path(work)/'input'
 def run(file,*args):
  return subprocess.run([sys.executable,str(skill/'scripts'/file),*map(str,args)],capture_output=True,text=True,timeout=12)
 def score(rows,code,name):
  f.write_text('phase,id,area,status,scope,evidence,blocker\n'+rows)
  a=run('score.py',f,'--json','--gate')
  check(a.returncode==code and 'Traceback' not in a.stderr,name)
  if code!=2:return json.loads(a.stdout)
 b='before,save,feedback,fail,x,log1,yes\n';a='after,save,feedback,pass,x,log2,yes\n'
 score('',2,'empty CSV')
 score(b+b+a,2,'duplicate ID')
 score(b+a.replace(',x,',',y,'),1,'scope drift')
 score(b+a.replace(',feedback,',',runtime,'),1,'area drift')
 score(b+a.replace('log2',''),2,'missing evidence')
 score(b+a,0,'verified recovery')
 score(b+a.replace('pass','unverified'),1,'lost critical coverage')
 score(b.replace('fail','unverified')+a.replace('pass','na'),1,'blocker hidden as N/A')
 score(b.replace('fail','pass').replace('yes','no')+a.replace('pass','fail').replace('yes','no'),1,'nonblocking regression')
 z=score(b+a+'before,view,visual,unverified,x,waiting,no\nafter,view,visual,unverified,x,waiting,no\n',0,'partial score')
 check(run('score.py',f,'--require-complete').returncode==1,'reject partial final coverage on request')
 check(z['after']['coverage']==55.56 and z['after']['grade']==100 and z['after']['range']==[55.56,100],'score bounds')
 for color,code in [('#000000',0),('#EEEEEE',1),('#00FF0022',2)]:
  f.write_text(json.dumps(dict(themes=dict(a=dict(surfaces=['#ffffff'],levels=dict(low=dict(fg=color,on='#ffffff',solid='#000000')))))))
  check(run('palette.py',f).returncode==code,'one color '+color)
 check(run('palette.py',skill/'assets/indicators.json').returncode==0,'palette')
 for uri,flags in [('http://127.0.0.1:9000',[]),('https://example.invalid',['--fixture']),('http://user@localhost',['--fixture'])]:
  check(run('fault.py',uri,*flags).returncode==2,'refusal '+uri)
print('Passed',count)
