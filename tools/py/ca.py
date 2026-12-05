import sys;sys.argv,A=sys.argv[:1],sys.argv[1:]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('scripts/lf.py').read())
def up(a,d=0,seen=set()):
    i=fs((a-0x100000)//4)
    if d>4 or i in seen: return
    seen.add(i); print('  '*d+h(i),[ [hex(x) for x in ()] ] if 0 else '')
    for y in sorted(C.get(i,())): up(0x100000+y*4,d+1)
for a in A: up(int(a,16))
