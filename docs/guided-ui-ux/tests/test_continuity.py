from pathlib import Path as P
import sys
sys.path.insert(0,str(P(sys.argv[1])/'scripts'))
from continuity import token_cycle, same_destination
s=dict(status='sampled',one_line=True,ltr=True,inside_viewport=True,possible_clip=False,visual_scale=1)
def probe(sample=s,**overrides):
 k=dict(raw_equal=True,insertion=True,restored=True)
 k.update(overrides)
 return token_cycle(s,sample,s,**k)
n=0
def chk(r,expected):
 global n
 assert r['status']==expected and 'private_' not in str(r),r
 n+=1
chk(probe(),'matched')
for key in ['status','one_line','ltr','inside_viewport','possible_clip','visual_scale']:
 chk(probe({k:v for k,v in s.items() if k!=key}),'unverified')
for x in [None,[],1,{'status':'unverified','reason':'private_example'}]:chk(probe(x),'unverified')
for k,v in [('one_line',False),('inside_viewport',False),('possible_clip',True),('visual_scale',1.5),('visual_scale',float('nan')),('visual_scale',False),('ltr',1)]:chk(probe({**s,k:v}),'unverified')
for k in ['raw_equal','insertion','restored']:
 chk(probe(**{k:False}),'failed')
 chk(probe(**{k:None}),'unverified')
 chk(probe(**{k:1}),'unverified')
for i in range(3):
 a=[s]*3;a[i]={**s,'ltr':False}
 chk(token_cycle(*a,raw_equal=True,insertion=True,restored=True),'failed')
chk(probe(None,restored=False),'failed')
for bad in [None,[],['a','a'],[' '],['a',1],True]:
 chk(same_destination(['a'],bad),'unverified')
 chk(same_destination(bad,['a']),'unverified')
chk(same_destination(['a','b'],['b','a']),'matched')
chk(same_destination(['private_1','b'],['b','private_2']),'failed')
chk(same_destination(['a','b'],['a']),'failed')
print(n,'continuity checks passed')
