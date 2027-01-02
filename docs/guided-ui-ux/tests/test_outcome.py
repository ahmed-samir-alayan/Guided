from pathlib import Path
import json,subprocess,sys
tool=Path(sys.argv[1])/'scripts/outcome.py'
n=0
def test(obj,code):
 global n
 a=subprocess.run([sys.executable,str(tool),'-'],input=obj if type(obj)==str else json.dumps(obj),text=True,capture_output=True)
 assert a.returncode==code and 'Traceback' not in a.stderr,(a,obj)
 assert json.loads(a.stdout)['status']==('match','mismatch','unverified')[code]
 n+=1
q=dict(mode='read',expected=[1,3],pages=[[1],[3]],ordered=True,complete=True)
for change,c in [({},0),({'pages':[[3],[1]]},1),({'pages':[[3],[1]],'ordered':False},0),({'pages':[[1],[1]]},1),({'pages':[[1,2]]},1),({'pages':[]},2),({'pages':[[]],'expected':[]},0),({'complete':False},2),({'expected':[True]},2),({'expected':[1,1]},2),({'bogus':1},2)]:test(q|change,c)
r=dict(action='lock',scope='some',ids=[4,8])
w=dict(mode='add',before=[1],after=[8,4,1],expected=[4,8],review=r,sent=r,action='lock',scope='some',writes=1,complete=True,display_count=2)
for change,c in [({},0),({'after':[4,9,1]},1),({'after':[4,8]},1),({'sent':r|dict(ids=[8,9])},1),({'sent':r|dict(ids=[8,8])},2),({'display_count':1},1),({'scope':'all'},1),({'action':'unlock'},1),({'review':r|dict(scope='all')},1),({'writes':2},1),({'writes':True},2),({'after':None},2),({'before':[4]},2),({'mode':'remove','before':[8,4,1],'after':[1]},0),({'mode':'remove','before':[8,4,1],'after':[4]},1)]:test(w|change,c)
cancel=dict(mode='cancel',before=[2],after=[2],writes=0,complete=True)
for change,c in [({},0),({'after':[3]},1),({'writes':1},1),({'complete':0},2)]:test(cancel|change,c)
for a in ['{"mode":"read","mode":"read"}','not json','{}','null',dict(mode='unknown')]:test(a,2)
for pages in [[[],[1,3]],[[1],[],[3]],[[1,3],[]]]:test(q|dict(pages=pages),1)
test(q|dict(expected=[],pages=[[],[]]),1)
test(q|dict(expected=[chr(0xd800)],pages=[[chr(0xd800)]]),2)
bad=json.dumps(q|dict(expected=['bad'],pages=[['bad']])).encode().replace(b'bad',bytes([255]))
a=subprocess.run([sys.executable,str(tool),'-'],input=bad,capture_output=True)
assert a.returncode==2 and json.loads(a.stdout)['status']=='unverified'
n+=1
print(n,'cases passed')
