import sys,struct;sys.path.insert(0,'scripts');sys.path.insert(0,'tools/az2/scripting')
from AzaharRPC import AzaharRPC
import ko
r=AzaharRPC(timeout=5)
def rd(a,n):
    o=b''
    while len(o)<n: o+=r.read_memory(a+len(o),min(1024,n-len(o)))
    return o
T=list(struct.unpack('<%dH'%0x2f00,rd(0x3d5000,0x5e00)))
def dec(b):
    o='';i=0
    while i<len(b) and b[i]:
        c=b[i]
        if 0x80<=c<0xa0 or c>=0xe0:
            if i+1>=len(b): break
            v=c<<8|b[i+1]; i+=2
            if v>=0xe000:
                k=((v>>8)-0xe0)*192+(v&255)-0x40; o+=''.join(ko.C2H.get(x,'') for x in T[0x1f00+2*k:0x1f02+2*k])
            else: o+=ko.C2H.get(v) or bytes([v>>8,v&255]).decode('cp932','replace')
        else: o+=chr(c) if c!=27 else '^'; i+=1
    return o
if __name__=='__main__':
    b=rd(0x620000,0x10100); seen=set(); pat=sys.argv[1:]
    for k in range(256):
        e=b[0x100+k*256:0x200+k*256]; s=dec(e[:32]); w=struct.unpack('<56I',e[32:])
        c=[hex(x) for x in w if 0x100000<x<0x3d5000 and x%4==0]
        if pat and not any(p in s for p in pat): continue
        if not c or (s,tuple(c)) in seen: continue
        seen.add((s,tuple(c))); print(repr(s),' '.join(c[:14]))
