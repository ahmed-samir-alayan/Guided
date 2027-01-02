import sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'scripts'))
from composition import check_insertion as test
source="راجع QA-27 مع سارة"
i=source.index("A")
valid="راجع Q~A-27 مع سارة"
for after,undo,expected in [(valid,source,'matched'),(source[:i+1]+'~'+source[i+1:],source,'matched'),(source+'~',source,'failed'),(valid+'x',source,'failed'),(source,source,'failed'),(valid,source+'~','failed'),(valid,None,'unverified')]:
 r=test(source,after,'~',(i,i+1),undo)
 assert r['status']==expected and 'راجع' not in str(r)
for pair in [(0,0),(-1,0),(0,3),(True,2),None,[],(len(source),len(source)+1)]:
 assert test(source,valid,'~',pair,source)['status']=='unverified'
for m in ['','QA',None]:
 assert test(source,valid,m,(i,i+1),source)['status']=='unverified'
print('17 insertion checks passed')
