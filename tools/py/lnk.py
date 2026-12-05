import sys,struct;sys.path.insert(0,'scripts')
import trc
B=trc.rd(0x550000,0x20000)
def u(a): return struct.unpack_from('<I',B,a-0x550000)[0]
C0=0x557194-16; S=0x118
while u(C0-S+8) in (0x554f68,) or 0x550000<u(C0-S+8)<0x560000 : C0-=S
CS=[]; a=C0
while 0x550000<u(a+8)<0x560000: CS.append(a); a+=S
