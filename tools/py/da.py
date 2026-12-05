import sys
from capstone import *
d=open('code_dec.bin','rb').read()
a,b=int(sys.argv[1],16),int(sys.argv[2],16)
for i in Cs(CS_ARCH_ARM,CS_MODE_ARM).disasm(d[a-0x100000:b-0x100000],a): print(hex(i.address),i.mnemonic,i.op_str)
