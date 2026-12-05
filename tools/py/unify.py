# 모든 성을 오다 가문으로 옮긴다(엔딩 확인용)
from lnk import *
O=0x55aa48
w=lambda a,v: trc.r.write_memory(a,struct.pack('<I',v))
cs=[c for c in CS if u(c)]
D={u(c) for c in cs}
first=u(O+12); own=[c for c in cs if u(c)==O]; oth=[c for c in cs if u(c)!=O]
# 오다의 마지막 성을 찾는다
x=first
while u(x+0x38): x=u(x+0x38)
for c in oth:
    w(c,O); w(x+0x38,c-0x34); x=c-0x34
w(x+0x38,0)
for d in D-{O}: w(d+12,0); w(d+16,0)
w(O+16,len(cs)); print(len(cs))
for d in range(0x55a6e8,0x55a6e8+0x60*40,0x60):
    if d!=O: w(d+0x18,0)
w(O+0x14,0)
