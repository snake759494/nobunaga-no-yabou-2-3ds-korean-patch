import sys,os,glob;sys.path.insert(0,'scripts')
import g1t,numpy as np
from tex import decode
from bctex import _etc,MOD
from PIL import Image,ImageDraw
FM={0x09:0,0x3d:4,0x44:11,0x47:'e',0x48:'ea'}
def dec(b,t):
    o,f,w,h,hd=t
    p=o+8
    if hd[7]&0x10 or 0: pass
    raw=b[p:]
    k=FM[f]
    if k=='e': return _etc(np.frombuffer(raw,np.uint8,w*h//2),w,h,False,MOD)
    if k=='ea': return _etc(np.frombuffer(raw,np.uint8,w*h),w,h,True,MOD)
    return decode(raw,w,h,k)
if __name__=='__main__':
    for p in sorted(glob.glob('romfs/**/*.g1t',recursive=True)):
        n=os.path.basename(p)[:-4]
        if n.startswith('font'): continue
        b=open(p,'rb').read(); ts=g1t.load(b); ims=[]
        for i,t in enumerate(ts):
            im=dec(b,t)[::-1]
            im=Image.fromarray(np.ascontiguousarray(im).astype('uint8'),'RGBA'); im.save(f'tex/{n}_{i:03d}.png'); ims.append(im)
        print(n,len(ims))
