import struct,sys,numpy as np
sys.path.insert(0,'scripts')
from tex import decode,encode,BPP
def load(b):
    hs,n=struct.unpack_from('<II',b,12)[0],struct.unpack_from('<I',b,16)[0]
    ho=struct.unpack_from('<I',b,12)[0]
    out=[]
    for i in range(n):
        o=ho+struct.unpack_from('<I',b,ho+4*i)[0]
        h=b[o:o+8]; w,hh=1<<(h[2]&15),1<<(h[2]>>4); fmt=h[1]
        p=o+8
        if h[7]&0x10 or h[4]: 
            pass
        out.append((o,fmt,w,hh,h))
    return out
