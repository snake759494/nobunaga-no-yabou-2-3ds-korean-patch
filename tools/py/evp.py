# 이벤트 자동 재생: evp.py 시작 끝 → _view/ev.png 누적 시트
import sys,time;sys.path.insert(0,'scripts')
sys.argv,A=sys.argv[:1],sys.argv[1:]
exec(open('scripts/rp.py',encoding='utf8').read().split('for c in')[0])
from PIL import Image,ImageChops
import trc
def shot():
    p='D:/3ds/노부나가의야망2/_work/_view/e.png'; r.save_screenshot(p); time.sleep(.15)
    for _ in range(10):
        try: return Image.open(p).convert('RGB').copy()
        except Exception: time.sleep(.1)
def diff(a,b): 
    d=ImageChops.difference(a,b).convert('L').histogram(); return sum(d[40:])
def strings():
    b=trc.rd(0x620000,0x10100); return {trc.dec(b[0x100+k*256:0x120+k*256]) for k in range(256)}
base=shot(); box=(40,240,260,262); S=set(); out=[]
for e in range(int(A[0]),int(A[1])):
    hold(('a',)); time.sleep(3); n=0; last=None
    while n<90:
        m=shot(); S|=strings()
        if n>0 and diff(m.crop(box),base.crop(box))<60: break
        if last is None or diff(m.crop((0,120,400,480)),last)>400: out.append(m); last=m.crop((0,120,400,480))
        hold(('a',)); time.sleep(.8); n+=1
    print(e,n,len(out),flush=True); time.sleep(1); r.write_memory(0x4ceb4c,bytes([1,0])*55); hold(('down',)); time.sleep(.5)
open('_view/ev%s.txt'%A[0],'w',encoding='utf8').write('\n'.join(sorted(S)))
W,H=310,180; c=6
k=0
while out:
    q,out=out[:60],out[60:]; o=Image.new('RGB',(W*c,H*((len(q)+c-1)//c)))
    for i,m in enumerate(q): o.paste(m.crop((45,255,355,435)),(i%c*W,i//c*H))
    o.save(f'_view/ev{A[0]}_{k}.png'); k+=1
