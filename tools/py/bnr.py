import struct,numpy as np
def lz11(d,p):
    n=struct.unpack_from('<I',d,p)[0]>>8; p+=4; r=bytearray()
    while len(r)<n:
        f=d[p];p+=1
        for i in range(8):
            if len(r)>=n:break
            if f&(0x80>>i):
                a=d[p];h=a>>4
                if h==0: L=((a&15)<<4|d[p+1]>>4)+0x11; D=((d[p+1]&15)<<8|d[p+2])+1;p+=3
                elif h==1: L=((a&15)<<12|d[p+1]<<4|d[p+2]>>4)+0x111; D=((d[p+2]&15)<<8|d[p+3])+1;p+=4
                else: L=h+1; D=((a&15)<<8|d[p+1])+1;p+=2
                for _ in range(L): r.append(r[-D])
            else: r.append(d[p]);p+=1
    return bytes(r)
class C:
    def __init__(s,d): s.d=bytearray(d)
    def W(s,o): return struct.unpack_from('<I',s.d,o)[0]
    def P(s,o): return o+s.W(o)
    def shape(s,S):
        r={'attr':[],'prim':[]}
        for k in range(s.W(S+0x38)):
            a=s.P(s.P(S+0x3c)+4*k); r['attr'].append((hex(a),hex(s.W(a)),[hex(s.W(a+4*j)) for j in range(1,14)]))
        for k in range(s.W(S+0x2c)):
            a=s.P(s.P(S+0x30)+4*k); r['prim'].append((hex(a),[hex(s.W(a+4*j)) for j in range(8)]))
        return r
SH=dict(f2=0x2048,s2=0x2204,f=0x23c8,s=0x2584)
def info(c,S):
    a=c.P(c.P(S+0x3c)); n=c.W(a+0x14); p=c.P(a+0x18); st=c.W(a+0x24)
    # 색인 버퍼
    q=S
    while c.W(q) not in(0x1401,0x1403) or c.W(q+4)!=0x100: q+=4
    k=c.W(q); cnt=c.W(q+8); ip=c.P(q+12)
    return dict(a=a,n=n,p=p,st=st,q=q,k=k,cnt=cnt,ip=ip)
def mesh(c,S):
    i=info(c,S); V=np.frombuffer(bytes(c.d[i['p']:i['p']+i['n']]),'<f4').reshape(-1,i['st']//4)
    b=bytes(c.d[i['ip']:i['ip']+i['cnt']]); I=np.frombuffer(b,np.uint8 if i['k']==0x1401 else '<u2').astype(int)
    return V,I,i
def clz11(b):
    n=len(b); out=bytearray(struct.pack('<I',0x11|n<<8)); H={}; p=0
    while p<n:
        fi=len(out); out.append(0)
        for i in range(8):
            if p>=n: break
            best=0;bd=0; k=b[p:p+3]; L=H.get(k,[])
            for q in reversed(L[-24:]):
                if p-q>0x1000: break
                m=3
                while m<0x110 and p+m<n and b[q+m]==b[p+m]: m+=1
                if m>best: best,bd=m,p-q
                if m>=0x110: break
            if best>=3:
                out[fi]|=0x80>>i; D=bd-1
                if best<=0x10: out+=bytes([(best-1)<<4|D>>8,D&255])
                else: x=best-0x11; out+=bytes([x>>4,(x&15)<<4|D>>8,D&255])
            else: best=1; out.append(b[p])
            for z in range(p,min(p+best,n-2)): H.setdefault(b[z:z+3],[]).append(z)
            p+=best
    return bytes(out)
R0,R1=209,235      # 한글 명판이 들어갈 텍스처 줄
def build(src='exefs/banner.bnr',dst='_out/exefs/banner.bnr',text='노부나가의 야망 2'):
    import tex; from PIL import Image,ImageDraw,ImageFont
    raw=open(src,'rb').read(); g=lz11(raw,0x88); c=C(g); d=c.d
    TA,TN=0xd800,0x2d800
    A=tex.decode(bytes(d[TA:TA+0x20000]),256,256,4).copy(); N=tex.decode(bytes(d[TN:TN+0x20000]),256,256,5).copy()
    gray=A[226:254].copy(); ol=A[212:223].copy()
    # 옆면이 쓰는 회색·암록 띠를 아래로 압축
    A[246:]=gray[np.linspace(0,27,10).astype(int)]; A[R1+1:246]=ol[np.linspace(0,10,246-R1-1).astype(int)]
    h=R1-R0; S=4; f=ImageFont.truetype('../NanumSquareNeo-eHv.ttf',21*S); m=Image.new('L',(256*S,h*S)); D=ImageDraw.Draw(m)
    b=D.textbbox((0,0),text,font=f); w=(b[2]-b[0])//S+10; D.text((5*S-b[0],(h*S-(b[3]-b[1]))//2-b[1]),text,font=f,fill=255)
    M=np.array(m.resize((256,h),Image.LANCZOS)).astype(float)/255
    y=np.linspace(0,1,h)[:,None,None]; rng=np.random.default_rng(1); nz=np.array(Image.fromarray((rng.random((8,64))*255).astype('uint8')).resize((256,h),3)).astype(float)/255
    gold=(1-y)*np.array([205,185,90])+y*np.array([160,125,38])+(nz[...,None]-.5)*26
    z=A[R0:R1]=0
    A[R0:R1,:,:3]=(gold*M[...,None]+np.array([6,8,0])*(1-M[...,None])).clip(0,255); A[R0:R1,:,3]=M*215
    gy,gx=np.gradient(M); N[R0:R1,:,0]=(127-gx*150).clip(30,225); N[R0:R1,:,3]=(128+gy*150).clip(30,225)
    d[TA:TA+0x20000]=tex.encode(A,4); d[TN:TN+0x20000]=tex.encode(N,5)
    end=len(d); assert end==0x4d800
    def add(b):
        o=len(d); d.extend(b); d.extend(bytes(-len(d)%128)); return o
    def put(S,V,I):
        i=info(c,S); V=V.astype('<f4'); k=0x1403 if i['k']==0x1403 else 0x1401; assert k==0x1403 or len(V)<256
        o=add(V.tobytes()); struct.pack_into('<I',d,i['a']+0x14,V.nbytes); struct.pack_into('<I',d,i['a']+0x18,o-(i['a']+0x18))
        J=I.astype('<u2' if k==0x1403 else np.uint8).tobytes(); o=add(J); struct.pack_into('<II',d,i['q']+8,len(J),o-(i['q']+12))
    def mv(V):
        p=V[:,7]*256; V[:,7]=np.where(p<31,2+(p-3)*6/27,np.where(p<36,11.5,17))/256
    # 명판 판때기: 로고 아래 가운데
    pw=w*.155; ph=h*.155; cx=-2.5; y1=-6.1; y0=y1-ph; x0,x1=cx-pw/2,cx+pw/2; r=.7
    P=np.array([(x0+r,y0),(x1-r,y0),(x1,y0+r),(x1,y1-r),(x1-r,y1),(x0+r,y1),(x0,y1-r),(x0,y0+r)])
    V,I,_=mesh(c,SH['f']); n=len(V); u=(P[:,0]-x0)/pw*w/256; v=(256-R1+(P[:,1]-y0)/ph*h)/256
    Q=np.c_[P,np.full(8,V[0,2]),u,v]; T=[q for k in range(1,7) for q in(n,n+k,n+k+1)]
    put(SH['f'],np.r_[V,Q],np.r_[I,T])
    V,I,_=mesh(c,SH['s2']); V=V.copy(); mv(V); put(SH['s2'],V,I)
    V,I,_=mesh(c,SH['s']); V=V.copy(); mv(V); X=[];T=[]
    dp=-1.6
    for k in range(8):
        a,b2=P[k],P[(k+1)%8]; e=b2-a; nn=np.array([e[1],-e[0]])/np.hypot(*e); n=len(V)+len(X)
        for q,zz,vv in((a,0,11.5),(b2,0,11.5),(b2,dp,17),(a,dp,17)): X.append((q[0],q[1],zz,nn[0],nn[1],0,.5,vv/256))
        t=[(0,1,2),(0,2,3)]
        for q in t:
            p=np.array([X[n-len(V)+j][:3] for j in q]); s=np.cross(p[1]-p[0],p[2]-p[0])@np.array([nn[0],nn[1],0]); T+= [n+j for j in(q if s>0 else q[::-1])]
    n=len(V)+len(X); X+=[(q[0],q[1],dp,0,0,-1,.5,5/256) for q in P]; T+=[q for k in range(1,7) for q in(n,n+k+1,n+k)]
    put(SH['s'],np.r_[V,np.array(X)],np.r_[I,T])
    # 경계 상자(가운데·크기)
    for k in('f','s'):
        S=SH[k]; V,_,_=mesh(c,S); lo,hi=V[:,:3].min(0),V[:,:3].max(0); o=S+0x34+0x1c
        q=S+0x1c; o=q+c.W(q); ctr=(lo+hi)/2; sz=hi-lo+np.array([0,0,0])
        struct.pack_into('<3f',d,o+4,*ctr); struct.pack_into('<9f',d,o+16,1,0,0,0,1,0,0,0,1); struct.pack_into('<3f',d,o+52,*sz)
    struct.pack_into('<I',d,0xc,len(d)); i=d.find(b'IMAG',0x5300); struct.pack_into('<I',d,i+4,c.W(i+4)+len(d)-end)
    z=clz11(bytes(d)); assert lz11(z,0)==bytes(d) and len(d)<0x80000
    cw=struct.unpack_from('<I',raw,0x84)[0]; o=bytearray(raw[:0x88])+z; o+=bytes(-len(o)%32); struct.pack_into('<I',o,0x84,len(o)); o+=raw[cw:]
    open(dst,'wb').write(o); print('배너',len(raw),len(o),'명판폭',w); return bytes(d)
def view(d,out,ang=0):
    """앞면·옆면을 그려 확인"""
    import tex; from PIL import Image
    c=C(d); A=tex.decode(bytes(d[0xd800:0x2d800]),256,256,4).astype(float); W,H=1000,560; im=np.full((H,W,3),70.); Z=np.full((H,W),-1e9); ca,sa=np.cos(ang),np.sin(ang)
    for k,S in SH.items():
        V,I,_=mesh(c,S); x=V[:,0]*ca+V[:,2]*sa; z=-V[:,0]*sa+V[:,2]*ca; X=W/2+(x+2.5)*18; Y=230-V[:,1]*18
        for t in I.reshape(-1,3):
            a,b,e=t; D=(X[b]-X[a])*(Y[e]-Y[a])-(X[e]-X[a])*(Y[b]-Y[a])
            if D>=0: continue
            x0,x1,y0,y1=int(X[t].min()),int(X[t].max())+2,int(Y[t].min()),int(Y[t].max())+2
            gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); w1=((gx-X[a])*(Y[e]-Y[a])-(X[e]-X[a])*(gy-Y[a]))/D; w2=((X[b]-X[a])*(gy-Y[a])-(gx-X[a])*(Y[b]-Y[a]))/D; w0=1-w1-w2
            m=(w0>=-.01)&(w1>=-.01)&(w2>=-.01)&(gx>=0)&(gx<W)&(gy>=0)&(gy<H)
            zz=w0*z[a]+w1*z[b]+w2*z[e]; u=w0*V[a,-2]+w1*V[b,-2]+w2*V[e,-2]; v=w0*V[a,-1]+w1*V[b,-1]+w2*V[e,-1]
            gx,gy,zz,u,v=gx[m],gy[m],zz[m],u[m],v[m]; q=zz>Z[gy,gx]; gx,gy=gx[q],gy[q]; Z[gy,gx]=zz[q]; im[gy,gx]=A[(255-v[q]*256).round().astype(int).clip(0,255),(u[q]*256).astype(int)%256,:3]
    Image.fromarray(im.clip(0,255).astype('uint8')).save(out)
if __name__=='__main__':
    import sys; sys.path.insert(0,'scripts'); d=build()
    if 'v' in sys.argv: view(d,'_view/b0.png'); view(d,'_view/b1.png',.6)
