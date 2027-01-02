"""Run against candidate or final folder containing scripts/performance.py."""
import json,copy,sys,subprocess
from pathlib import Path
tool=Path(sys.argv[1])/'scripts/performance.py'
n=0
def case(vals,status,mutate=None,base=None):
 global n
 base=base or [100]*len(vals)
 data=dict(metric='ready ms',profile='390px same fixture',threshold_pct=10,samples=[dict(block=str(i),before=dict(value=b,ok=True),after=dict(value=v,ok=True)) for i,(b,v) in enumerate(zip(base,vals))])
 if mutate:mutate(data)
 run(data,status)
def run(data,status):
 global n
 raw=data if isinstance(data,bytes) else json.dumps(data).encode()
 p=subprocess.run([sys.executable,str(tool),'-'],input=raw,capture_output=True)
 assert not p.stderr,(data,p.stderr)
 report=json.loads(p.stdout)
 assert report['status']==status,(data,report)
 assert p.returncode=={'unverified':2,'regression':1}.get(status,0)
 n+=1
case([80]*5,'improvement')
case([120]*5,'regression')
case([91]*5,'no_clear_change')
case([80]*3+[150]*2,'no_clear_change')
case([80]*4+[150],'improvement')
case([120]*4+[50],'regression')
case([100]*5,'no_clear_change')
case([90]*5,'improvement')
case([110]*5,'regression') # tolerance for floating-point threshold
case([80]*4,'unverified')
case([80]*5,'unverified',lambda d:d['samples'][0]['after'].update(ok=False))
case([80]*5,'unverified',lambda d:d['samples'][0]['before'].update(ok=False))
case([80]*5,'unverified',lambda d:d['samples'][0]['after'].update(ok=1))
case([80]*5,'unverified',lambda d:d['samples'][0]['after'].pop('value'))
case([80]*5,'unverified',lambda d:d['samples'][0].update(block='1'))
case([80]*5,'unverified',lambda d:d.update(profile=''))
case([80]*5,'unverified',lambda d:d.update(threshold_pct=0))
case([80]*5,'unverified',lambda d:d.update(threshold_pct=100))
case([80]*5,'unverified',lambda d:d.update(threshold_pct=True))
case([80]*5,'unverified',lambda d:d.update(extra='unknown'))
for v in [True,-1,float('inf'),float('nan'),None,'20']:
 case([v]*5,'unverified')
case([1]*5,'regression',base=[0]*5)
case([0]*5,'no_clear_change',base=[0]*5)
case([0]*5,'improvement')
case([1e300]*5,'unverified',base=[1e-300]*5)
case([1e308]*6,'unverified',base=[0]*6)
for d in [b'{"metric":"a","metric":"b"}',b'\xff',b'[]',b'null',b'not json']:run(d,'unverified')
# Adverse tail cannot be hidden by a favorable median; disagreement is explicit.
sys.path.insert(0,str(tool.parent))
from performance import compare
def pair(b,a):
 return dict(metric='ready ms',profile='same',threshold_pct=10,samples=[dict(block=str(i),before=dict(value=x,ok=True),after=dict(value=y,ok=True)) for i,(x,y) in enumerate(zip(b,a))])
r=compare(pair([500,510,490,505,495],[400,410,390,395,10000]));assert r['status']=='improvement' and r['requires_review'] and r['adverse_blocks']==['4'] and r['largest_paired_increase']==9505 and r['candidate_range']==[390,10000];n+=1
r=compare(pair([10,20,30,40,100],[12,24,36,48,1]));assert r['status']=='no_clear_change' and r['change_pct']==-20 and r['paired_median_change_pct']==20 and len(r['adverse_blocks'])==4;n+=1
d=pair([100]*5,[80]*5);d['samples'][0]['after']['ok']=False;r=compare(d);assert r['status']=='unverified' and r['candidate_only_failures']==['0'] and r['requires_review'];n+=1
r=compare(pair([0]*5,[0,1,0,0,0]));assert r['paired_median_change_pct'] is None and r['requires_review'] and r['adverse_blocks']==['1'];n+=1
r=compare(pair([10,11,100,101,102],[9.9,10.9,99.9,100.9,9.8]));assert r['requires_review'] and r['median_disagreement'] and not r['adverse_blocks'];n+=1
r=compare(pair([100]*5,[90]*5));assert not r['median_disagreement'] and not r['requires_review'];n+=1
r=compare(pair([10,20,30,40,100],[12,24,36,48,1]));assert r['median_disagreement'];n+=1
print(n,'cases passed')
