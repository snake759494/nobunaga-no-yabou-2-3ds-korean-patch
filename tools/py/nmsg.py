import struct
OFFS=list(struct.unpack_from('<66I',open('code_dec.bin','rb').read(),0x3855f8))
OFFS=OFFS[:OFFS.index(0x8b000)+1]
HALF=open('code_dec.bin','rb').read()[0x3841e0+0x44:][:0x3a]
class P:
    def __init__(s,b,p): s.b=b; s.p=p
    def u(s): v=s.b[s.p]; s.p+=1; return v
    def prim(s):
        c=s.u()
        if c==2:
            v=s.u()
            if 1<=v<=0x45 and (v-1)%10<=8:
                if s.b[s.p]>=0x20: s.u()
            elif 0x65<=v<=0x6d or 0x6f<=v<=0x77: pass
            elif v>=0xc9:
                i=v-0xc9
                if i<4: s.expr()
                elif i in(4,5,6,7,8,0xd): s.p+=4
                elif i in(9,0x10): s.p+=2
            return
        if c==0x25 or 0x30<=c<=0x39:
            while 0x30<=s.b[s.p]<=0x39: s.p+=1
            return
        raise ValueError(f'prim {c:02x} @{s.p:x}')
    def expr(s):
        s.prim()
        while s.b[s.p]==3: s.p+=2; s.prim()
    def cmp1(s):
        s.expr()
        if s.b[s.p]==4: s.p+=2; s.expr()
    def cond(s):
        s.cmp1()
        while s.b[s.p]==6: s.p+=2; s.cmp1()
def half(c,nxt,kata):
    """반각 가나 -> 전각 문자, 소비바이트"""
    r=HALF[c-0xa6]; used=1
    if nxt==0xde: r=r+1 if r!=0x45 else 0x94; used=2
    elif nxt==0xdf: r+=2; used=2
    if kata: v=0x8300|r
    else: v=0x8200|((r-(1 if r>=0x80 else 0)+0x5f)&0xff)
    return bytes([v>>8,v&255]).decode('cp932'),used
def tokens(b):
    """('t',text) / ('c',bytes) 목록. 끝까지 파싱"""
    q=P(b,0); out=[]; kata=False; txt=''
    def flush():
        nonlocal txt
        if txt: out.append(('t',txt)); txt=''
    n=len(b); b=b+b'\0'*8; q.b=b
    while q.p<n:
        s=q.p; c=q.u()
        if c==5 and b[q.p]==5:
            q.u(); k=q.u()
            if k==4: q.cond()
            flush(); out.append(('c',b[s:q.p]))
        elif c in(0x1b,0x1a):
            k=q.u()
            if k==0x4b: kata=True
            elif k==0x48: kata=False
            else: flush(); out.append(('c',b[s:q.p]))
        elif c==1:
            k=q.u()
            if k in(0x43,0x4a): q.p+=2
            elif k==0x52: q.expr()
            elif k==0x53: q.expr()
            elif k==0x4d: q.p+=2; q.expr()
            flush(); out.append(('c',b[s:q.p]))
        elif c==2:
            q.p=s; q.expr(); flush(); out.append(('c',b[s:q.p]))
        elif c==0x0a: txt+='\n'
        elif c<0x20: flush(); out.append(('c',b[s:q.p]))
        elif 0xa6<=c<=0xdf:
            ch,u=half(c,b[q.p],kata); txt+=ch; q.p=s+u
        elif 0x81<=c<=0x9f or 0xe0<=c<=0xfc:
            d=q.u(); txt+=bytes([c,d]).decode('cp932')
        else: txt+=chr(c) if c<0x80 else bytes([c]).decode('cp932')
    flush()
    return out
def sections(b=None):
    b=b or open('romfs/FILES/MESSAGE.NB8','rb').read(); res=[]
    for i in range(len(OFFS)-1):
        s=b[OFFS[i]:OFFS[i+1]]; n,=struct.unpack_from('<H',s,0); o=struct.unpack_from(f'<{n}H',s,2)
        res.append((s,o))
    return res
def show(tk): return ''.join(x if k=='t' else '{'+x.hex()+'}' for k,x in tk)
