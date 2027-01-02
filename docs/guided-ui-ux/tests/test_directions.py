import sys,copy,json,subprocess,tempfile
from pathlib import Path as P
module=P(sys.argv[1]).resolve()/'scripts'
sys.path.insert(0,str(module))
from directions import screen
states=('arrival','choosing','saved')
def row(n):
 return dict(structure=n,frames={k:dict(capture=n+k,outcome=True,review='gain',reason='value in view') for k in states},
  timing={m:[dict(block=str(i),before=dict(value=100,ok=True),after=dict(value=100,ok=True)) for i in range(5)] for m in ['ready','action']})
d=dict(profile='mobile',threshold_pct=10,control={k:k for k in states},choices={k:row(k) for k in ['list','grid']})
n=0
def trial(path,value,status):
 global n
 data=copy.deepcopy(d)
 p=data['choices']['grid']
 for part in path[:-1]:p=p[part]
 p[path[-1]]=value
 try:
  r=screen(data);actual=r['grid']['status'];assert r['list']['status']=='inspect'
 except ValueError:actual='invalid'
 assert actual==status,(path,value,actual,status)
 n+=1
for k in states:
 for field,v,expect in [('outcome',False,'hold'),('outcome',None,'unverified'),('outcome',1,'invalid'),('capture',k,'invalid'),('review','loss','hold'),('review','unknown','unverified'),('review','same','inspect'),('reason',' ','invalid')]:
  trial(['frames',k,field],v,expect)
for m in ('ready','action'):
 trial(['timing',m,0,'after','ok'],False,'hold')
 trial(['timing',m,0,'before','value'],110,'invalid')
 trial(['timing',m,0,'after','value'],120,'check_timing')
 trial(['timing',m,0,'block'],'3','invalid')
 q=row('x')['timing'][m]
 for s in q:s['after']['value']=115
 trial(['timing',m],q,'hold')
 trial(['timing',m],q[:4],'invalid')
trial(['structure'],'List','invalid')
trial(['frames'],{},'invalid')
q=row('grid')['frames']
for f in q.values():f['review']='same'
trial(['frames'],q,'keep_control')
with tempfile.TemporaryDirectory() as td:
 fn=P(td)/'trial.json'
 for raw,expected in [(json.dumps(d),0),(json.dumps(d,sort_keys=True),0),('{"x":1,"x":2}',2),('{}',2)]:
  fn.write_text(raw)
  p=subprocess.run([sys.executable,str(module/'directions.py'),str(fn)],capture_output=True)
  assert p.returncode==expected and json.loads(p.stdout);n+=1
for a,b,expected,screened in [(0.1,0.11,'regression','hold'),(0.1,0.09,'improvement','inspect'),(100,109,'no_clear_change','check_timing'),(100,100,'no_clear_change','inspect')]:
 data=copy.deepcopy(d)
 for variant in data['choices'].values():
  for pair in variant['timing']['action']:
   pair['before']['value']=a
   pair['after']['value']=b
 r=screen(data)['grid']
 assert r['status']==screened and r['timing']['action']['status']==expected,r
 n+=1
data=copy.deepcopy(d)
for variant in data['choices'].values():variant['timing']['action'][0]['before']['ok']=False
assert screen(data)['list']['status']=='unverified'
n+=1
print('Passed',n)
