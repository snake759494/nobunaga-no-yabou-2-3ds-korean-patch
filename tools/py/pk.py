# python scripts/pk.py 주소 16진바이트  |  주소 길이(r)
import sys;sys.path.insert(0,'tools/az2/scripting')
from AzaharRPC import AzaharRPC
r=AzaharRPC(timeout=5);a=int(sys.argv[1],16)
if sys.argv[2]=='r': print(r.read_memory(a,int(sys.argv[3])).hex(' '))
else: r.write_memory(a,bytes.fromhex(sys.argv[2]))
