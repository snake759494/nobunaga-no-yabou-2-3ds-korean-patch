import sys,json;sys.path.insert(0,'scripts')
import build
from chk import W
CI=json.load(open('tr/code_idx.json'));n=0
for o,(t,mx) in CI.items():
    v=build.CT.get(f'{int(o):x}')
    if not v or v=='=': continue
    for a,b in zip(v.split('|'),[0]*99):
        if W(a)>20 and max(W(x) for x in t.split('\n'))<=20: n+=1; print(f'{int(o):x}\t{W(a)}\t{v}\t#{t!r}')
print(n)
