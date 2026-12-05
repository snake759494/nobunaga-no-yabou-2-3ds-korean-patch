import numpy as np,struct
from numba import njit,prange
from bctex import MOD,info,decode
@njit(cache=True)
def sub(px,w,n,MOD,bits,pr,pg,pb,fix):
    # best color/table for n pixels; returns err,r,g,b,t,idx
    s=np.zeros(3);W=1e-6
    for i in range(n):
        W+=w[i]
        for c in range(3): s[c]+=px[i,c]*w[i]
    mx=(1<<bits)-1
    q0=np.empty(3,np.int64)
    for c in range(3):
        q0[c]=int(min(mx,max(0,round(s[c]/W*mx/255))))
    best=1e18;br=bg=bb=bt=0;bi=np.zeros(8,np.int64);ti=np.zeros(8,np.int64)
    for dr in range(-1,2):
      for dg in range(-1,2):
        for db in range(-1,2):
            r=q0[0]+dr;g=q0[1]+dg;b=q0[2]+db
            if min(r,g,b)<0 or max(r,g,b)>mx: continue
            if fix and not(-4<=r-pr<=3 and -4<=g-pg<=3 and -4<=b-pb<=3): continue
            if bits==4: R=r*17;G=g*17;B=b*17
            else: R=(r<<3)|(r>>2);G=(g<<3)|(g>>2);B=(b<<3)|(b>>2)
            for t in range(8):
                e=0.0
                for i in range(n):
                    be=1e18;bk=0
                    for k in range(4):
                        m=MOD[t,k&1]
                        if k&2:m=-m
                        x=min(255,max(0,R+m))-px[i,0];y=min(255,max(0,G+m))-px[i,1];z=min(255,max(0,B+m))-px[i,2]
                        d=x*x*0.6+y*y*1.2+z*z*0.4
                        if d<be:be=d;bk=k
                    ti[i]=bk;e+=be*w[i]
                    if e>=best:break
                if e<best:
                    best=e;br=r;bg=g;bb=b;bt=t
                    for i in range(n):bi[i]=ti[i]
    return best,br,bg,bb,bt,bi
@njit(cache=True)
def block(px,w,MOD):
    # px[y,x,3], w[y,x]
    BE=1e18;bh=np.int64(0);bl=np.int64(0)
    A=np.zeros((8,3));wa=np.zeros(8);C=np.zeros((8,3));wc=np.zeros(8)
    for flip in range(2):
        na=nc=0
        pa=np.zeros(8,np.int64);pc=np.zeros(8,np.int64)
        for x in range(4):
            for y in range(4):
                s=(y>>1) if flip else (x>>1)
                if s==0:
                    A[na]=px[y,x];wa[na]=w[y,x];pa[na]=x*4+y;na+=1
                else:
                    C[nc]=px[y,x];wc[nc]=w[y,x];pc[nc]=x*4+y;nc+=1
        for diff in range(2):
            bits=5 if diff else 4
            e1,r1,g1,b1,t1,i1=sub(A,wa,8,MOD,bits,0,0,0,False)
            e2,r2,g2,b2,t2,i2=sub(C,wc,8,MOD,bits,r1,g1,b1,diff==1)
            e=e1+e2
            if e<BE:
                BE=e
                if diff: h=(r1<<27)|(((r2-r1)&7)<<24)|(g1<<19)|(((g2-g1)&7)<<16)|(b1<<11)|(((b2-b1)&7)<<8)
                else: h=(r1<<28)|(r2<<24)|(g1<<20)|(g2<<16)|(b1<<12)|(b2<<8)
                h|=(t1<<5)|(t2<<2)|(diff<<1)|flip
                l=0
                for i in range(8):
                    l|=(i1[i]&1)<<pa[i]; l|=((i1[i]>>1)&1)<<(16+pa[i])
                    l|=(i2[i]&1)<<pc[i]; l|=((i2[i]>>1)&1)<<(16+pc[i])
                bh=h;bl=l
    return bh,bl
@njit(cache=True,parallel=True)
def enc(data,new,old,w,h,alpha,MOD):
    out=data.copy();bs=16 if alpha else 8
    ntx=w//8;nt=ntx*(h//8)
    for t in prange(nt):
        tx=(t%ntx)*8;ty=(t//ntx)*8
        for k in range(4):
            bx=tx+(k&1)*4;by=ty+(k>>1)*4
            ch=False
            for y in range(4):
                for x in range(4):
                    for c in range(4):
                        if new[by+y,bx+x,c]!=old[by+y,bx+x,c]: ch=True
            if not ch: continue
            p=(t*4+k)*bs
            if alpha:
                for i in range(8): out[p+i]=0
                for x in range(4):
                    for y in range(4):
                        i=x*4+y;v=(int(new[by+y,bx+x,3])+8)//17
                        out[p+(i>>1)]|=np.uint8(v<<(4*(i&1)))
                p+=8
            px=np.zeros((4,4,3));ww=np.zeros((4,4));s=0.0
            for y in range(4):
                for x in range(4):
                    for c in range(3):px[y,x,c]=new[by+y,bx+x,c]
                    ww[y,x]=(new[by+y,bx+x,3]/255.0)**1.0+0.002 if alpha else 1.0
            hi,lo=block(px,ww,MOD)
            for i in range(4): out[p+i]=np.uint8((lo>>(8*i))&255); out[p+4+i]=np.uint8((hi>>(8*i))&255)
    return out
def encode(b,new):
    w,h,f,o,sz=info(b);d=np.frombuffer(b,np.uint8,sz,o)
    if f in(12,13):
        old=decode(b);r=enc(d,np.ascontiguousarray(new),old,w,h,f==13,MOD).tobytes()
    else:
        import tex; r=tex.encode(new,f)
    assert len(r)==sz
    return b[:o]+r+b[o+sz:]
