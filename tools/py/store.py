# 텍스처 저장소: 실제로 읽는 파일에서 텍스처를 꺼내고 되써넣는다
import sys,os,struct,numpy as np;sys.path.insert(0,'scripts')
import g1t,dumpg,tex
from etcenc import enc as etc
from bctex import MOD
from PIL import Image
class F:
    def __init__(s,n):
        s.n=n; s.bin=n in('command','nsc','mmap')
        s.path=f'romfs/N8/{n}.'+('bin' if s.bin else 'g1t'); s.b=bytearray(open(s.path,'rb').read()); s.t=[]
        if s.bin:
            q=open(f'romfs/N8/{n}_info.bin','rb').read(); q=struct.unpack('<%dI'%(len(q)//4),q)
            for i in range(q[0]):
                z,o=q[1+2*i:3+2*i]; t=g1t.load(bytes(s.b[o:o+z]))[0]; s.t.append((o+t[0],)+t[1:])
        else: s.t=g1t.load(bytes(s.b))
    def get(s,i):
        o,f,w,h,hd=s.t[i]; return Image.fromarray(np.ascontiguousarray(dumpg.dec(bytes(s.b[o:o+8+w*h*4]),(0,f,w,h,hd))[::-1]).astype('uint8'),'RGBA')
    def put(s,i,im):
        o,f,w,h,hd=s.t[i]; p=o+8; new=np.array(im)[::-1].copy(); old=np.array(s.get(i))[::-1].copy(); k=dumpg.FM[f]
        if k in('e','ea'):
            n=w*h//2 if k=='e' else w*h; d=etc(np.frombuffer(bytes(s.b[p:p+n]),np.uint8).copy(),new,old,w,h,k=='ea',MOD).tobytes()
        else: d=tex.encode(new,k)
        s.b[p:p+len(d)]=d
    def save(s):
        o='_out/'+s.path; os.makedirs(os.path.dirname(o),exist_ok=True); open(o,'wb').write(s.b)
if __name__=='__main__':
    for n in('command','nsc'):
        f=F(n)
        for i in range(len(f.t)): f.get(i).save(f'tex/{n}_{i:03d}.png')
