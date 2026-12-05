import sys,re;sys.path.insert(0,'scripts')
import msgx,build
from batch import seg_text
D={}
for s,i,j,seg in msgx.allseg(): D.setdefault((s,i),[]).append(seg_text(seg))
refs=set()
for (s,i),vs in sorted(D.items()):
    for v in vs:
        for m in re.findall('<문(\d+)>',v):
            n=int(m); refs.add((n//1000,n%1000))
            print(f'{s}:{i}',v.replace('\n','|'),'=>',build.TR.get(v))
for r in sorted(refs):
    print('##',r); 
    for v in D.get(r,[]): print('   ',v.replace('\n','|'),'=>',build.TR.get(v))
