"""이름 입력 자판을 한글로 바꾼다"""
import struct,ko
PTR=0x37b8b4; POOL=0x316d40; S0=0x37bca8; S1=0x37bd16; LST=0x381f0c
def cho(c): return (ord(c)-0xac00)//588, ((ord(c)-0xac00)%588)//28
def patch(code,e):
    H=ko.HANGUL; keys=[]  # (표시, 시작, 끝)
    for i in [0,2,3,5,6,7,9,11,12,14,15,16,17,18]:
        for a,b in((0,7),(8,17),(18,20)):
            g=[c for c in H if cho(c)[0]==i and a<=cho(c)[1]<=b]; keys.append(g)
    col=keys[:30]; rest=keys[30:]+[[c for c in H if cho(c)[0]==i] for i in(1,4,8,10,13)]
    rows=[[col[k*3+r] for k in range(10)] for r in range(3)]; rest+= [None]*(20-len(rest)); rows+=[rest[:10],rest[10:]]
    lab=[];rng=[]
    for r in rows:
        for g in r[:5]+[None]+r[5:]: lab.append(g[0] if g else '　'); rng.append((ko.H2C[g[0]],ko.H2C[g[-1]]) if g else (0,0))
    lab[54]='외'; rng[54]=struct.unpack_from('<H',code,S0+108)+struct.unpack_from('<H',code,S1+108)
    for i,(a,b) in enumerate(rng): struct.pack_into('<H',code,S0+2*i,a); struct.pack_into('<H',code,S1+2*i,b)
    has=lambda c:ko.T0[int.from_bytes(c.encode('cp932'),'big')-0x8100]!=0xffff
    def board(t,n):
        t=t.ljust(n//11*10,'　'); o=''
        for k in range(0,len(t),10): o+=t[k:k+5]+'　'+t[k+5:k+10]
        return list(o)
    Z=str.maketrans({c:chr(ord(c)+0xfee0) for c in map(chr,range(33,127))})
    U=[c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.translate(Z) if has(c)]; D=list('0123456789'.translate(Z)); X=[c for c in '、。・：？！々～／…（）［］「」『』【】＋－×＝％☆★○◎□■△→'if has(c)]
    low=[c for c in 'abcdefghijklmnopqrstuvwxyz'.translate(Z) if has(c)]
    cells=lab+board(''.join(U).ljust(30,'　')+''.join(low),99)+board(''.join(D+X),99)
    pool={};p=POOL
    for c in cells:
        if c not in pool:
            assert p<POOL+146*4; code[p:p+4]=e.one(c)+b'\0\0'; pool[c]=p+0x100000; p+=4
    for i,c in enumerate(cells[:253]): struct.pack_into('<I',code,PTR+4*i,pool[c])
    L=[ko.H2C[c] for c in H]; n=len(L); assert L==sorted(L)
    ex=[int.from_bytes(c.encode('cp932'),'big') for c in U+low+D+X]
    L+=ex; L+=[0xffff]*(2530-len(L)); struct.pack_into('<2530H',code,LST,*L)
    struct.pack_into('<I',code,0x8ac28,n); struct.pack_into('<I',code,0x8ac24,0x8145)
