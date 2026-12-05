# 적 성의 병력·방어를 최소로, 아군 성은 넉넉하게(전투 승리 확인용)
from lnk import *
for c in CS:
    if not u(c): continue
    me=u(c)==0x55aa48
    trc.r.write_memory(c+16,struct.pack('<HH',9000 if me else 300,9000 if me else 50))
    trc.r.write_memory(c+24,struct.pack('<H',9000 if me else 40))
