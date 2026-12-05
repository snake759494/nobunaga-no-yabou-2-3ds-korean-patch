import struct,numpy as np,sys
sys.path.insert(0,'scripts')
import tex
from numba import njit
def info(b):
    t=b.find(b'TXOB'); h,w=struct.unpack_from('<II',b,t+0x14)
    fmt,=struct.unpack_from('<I',b,t+0x30); sz,rel=struct.unpack_from('<II',b,t+0x40)
    return w,h,fmt,t+0x44+rel,sz
MOD=np.array([[2,8],[5,17],[9,29],[13,42],[18,60],[24,80],[33,106],[47,183]],np.int32)
@njit(cache=True)
def _etc(data,w,h,alpha,MOD):
    out=np.zeros((h,w,4),np.uint8); p=0
    for ty in range(0,h,8):
        for tx in range(0,w,8):
            for k in range(4):
                bx=tx+(k&1)*4; by=ty+(k>>1)*4
                if alpha:
                    for i in range(16):
                        a=(data[p+(i>>1)]>>(4*(i&1)))&15
                        out[by+(i&3),bx+(i>>2),3]=a*17
                    p+=8
                v=0
                lo=np.int64(0);hi=np.int64(0)
                for i in range(4): lo|=np.int64(data[p+i])<<(8*i); hi|=np.int64(data[p+4+i])<<(8*i)
                p+=8
                flip=hi&1; diff=(hi>>1)&1
                t=(int((hi>>5)&7),int((hi>>2)&7))
                c=np.zeros((2,3),np.int32)
                for j in range(3):
                    s=24-8*j
                    if diff:
                        a5=(hi>>(s+3))&31; d=(hi>>s)&7
                        if d>3:d-=8
                        b5=a5+d
                        c[0,j]=(a5<<3)|(a5>>2); c[1,j]=((b5<<3)|(b5>>2))&255
                    else:
                        a4=(hi>>(s+4))&15; b4=(hi>>s)&15
                        c[0,j]=a4*17; c[1,j]=b4*17
                for x in range(4):
                    for y in range(4):
                        i=x*4+y
                        s=(y>>1) if flip else (x>>1)
                        m=MOD[t[s],(lo>>i)&1]
                        if (lo>>(16+i))&1: m=-m
                        for j in range(3):
                            q=c[s,j]+m
                            out[by+y,bx+x,j]=0 if q<0 else 255 if q>255 else q
                        if not alpha: out[by+y,bx+x,3]=255
    return out
def decode(b):
    w,h,f,o,sz=info(b); d=b[o:o+sz]
    if f in(12,13): return _etc(np.frombuffer(d,np.uint8),w,h,f==13,MOD)
    return tex.decode(d,w,h,f)
