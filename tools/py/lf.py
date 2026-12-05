import struct,glob,bisect
c=open(glob.glob('**/code_dec.bin',recursive=True)[0],'rb').read()
N=0x2d5000//4; W=struct.unpack('<%dI'%N,c[:0x2d5000])
F=[i for i,w in enumerate(W) if (w>>16)==0xe92d and w&0x4000]
def fs(i): return F[bisect.bisect_right(F,i)-1]
C={}
tg=set()
for i,w in enumerate(W):
    if (w>>24) in(0xeb,0x1b,0x0b,0xea):
        t=i+2+(((w&0xffffff)^0x800000)-0x800000)
        if 0<=t<N:
            if (w>>24)==0xea and fs(t)==fs(i): continue
            C.setdefault(t,set()).add(fs(i))
h=lambda i:hex(0x100000+i*4)
S0={fs(i) for i,w in enumerate(W) if w==0x5011e8}
T=set()
for a in(0x2a6d7c,0x2a4cd8,0x28f984,0x2a605c): T|=C.get((a-0x100000)//4,set())
S1={t for t,cs in C.items() if cs and cs<=S0 and fs(t)==t and t in T}
print('직접',[h(x) for x in sorted(S0&T)]); print('하위',[(h(x),[h(y) for y in C[x]]) for x in sorted(S1)])
print('후보')
for t,cs in sorted(C.items()):
    if fs(t)==t and t in T and cs&S0 and t not in S1: print(h(t),len(cs),[h(y) for y in cs][:6])
