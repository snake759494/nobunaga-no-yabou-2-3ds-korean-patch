# 한글 코드표·인코더·후킹 코드
import struct,re,json
CODE='code_dec.bin'; TB=0x3d5000; TBO=0x2d5000
_d=open(CODE,'rb').read()
T0=list(struct.unpack_from('<%dH'%(0x2f00),_d,TBO))
HANGUL=[]
for a in range(0xb0,0xc9):
    for b in range(0xa1,0xff): HANGUL.append(bytes([a,b]).decode('euc-kr'))
EXTRA=''
for c in EXTRA:
    if c not in HANGUL: HANGUL.append(c)
HANGUL.sort()
CODES=[]
for h in range(0x81,0xa0):
    for l in range(0x40,0xfd):
        if l in(0x7f,0x5c,0x7c): continue
        c=h<<8|l
        if T0[c-0x8100]==0xffff: CODES.append(c)
CODES=CODES[-len(HANGUL):]
H2C=dict(zip(HANGUL,CODES)); C2H={v:k for k,v in H2C.items()}
PART={'은(는)':0,'이(가)':1,'을(를)':2,'과(와)':3,'(으)로':4,'(이)':5,'아(야)':6}
PREP=re.compile('|'.join(map(re.escape,PART)))
PT=[('은','는'),('이','가'),('을','를'),('과','와'),('으',None),('이',None),('아','야')]
NT=2048
def tcode(i): return (0xe0+i//188)<<8|TR[i%188]
TR=[l for l in range(0x40,0xfd) if l!=0x7f]  # 188
TR=[l for l in TR if l not in(0x5c,0x7c)]    # 186
def tcode(i): return (0xe0+i//186)<<8|TR[i%186]
NT=2040 if False else 10*186      # e0~e9
class Enc:
    def __init__(s): s.tok={}     # (a,b) -> 번호
    def one(s,c):
        if c in H2C: return struct.pack('>H',H2C[c])
        if c=='～': c='〜'
        if c in 'ㆍ·': c='・'
        if c=='—': c='―'
        if c=='…': return b'\x81\x63'
        if c=='〜': return b'\x81\x60'
        if c=='“': return b'\x81\x75'
        if c=='”': return b'\x81\x76'
        b=c.encode('cp932')
        if len(b)==2:
            v=b[0]<<8|b[1]
            if v>=0x889f: raise ValueError('한자 '+c)
        return b
    def units(s,t):
        out=[];i=0
        while i<len(t):
            m=PREP.match(t,i)
            if m: out.append(('p',PART[m.group()]));i=m.end()-(m.group()=='(으)로')   # '로'는 글자로 남긴다
            else: out.append(('c',t[i]));i+=1
        return out
    def enc(s,t,mx=None):
        u=s.units(t)
        def bl(x): return len(s.one(x[1])) if x[0]=='c' else 2
        n=sum(map(bl,u))
        if mx is not None and n>mx:
            # 이음절 압축: 이미 있는 토큰 우선
            while n>mx:
                cand=[i for i in range(len(u)-1) if u[i][0]==u[i+1][0]=='c' and bl(u[i])==bl(u[i+1])==2]
                if not cand: raise OverflowError(f'{t!r} {n}>{mx}')
                i=next((i for i in cand if (u[i][1],u[i+1][1]) in s.tok),cand[0])
                k=(u[i][1],u[i+1][1])
                if k not in s.tok:
                    s.tok[k]=len(s.tok)+8
                    if s.tok[k]>=NT: raise OverflowError('토큰 부족')
                u[i:i+2]=[('t',s.tok[k])]; n-=2
        return b''.join(s.one(x[1]) if x[0]=='c' else struct.pack('>H',tcode(x[1])) for x in u)
def final(c):
    if not c or not('가'<=c<='힣'): return 0
    f=(ord(c)-0xac00)%28
    return 0 if f==0 else (3 if f==8 else 1)   # bit0 받침, bit1 ㄹ
BSS=0x5fa000; MSGB=BSS; STRB=BSS+0x20000; BSSADD=0x26000
def glyphs():
    """한글 → 글리프 칸. 위쪽 빈 칸, 이어서 한자 칸 재사용"""
    free=list(range(3456,73*73-0xa0))
    ks=sorted({v for k,v in enumerate(T0) if v!=0xffff and k>=0x79f},reverse=True)
    need=len(HANGUL)-len(free)
    return dict(zip(HANGUL,free+ks[:need])),set(ks[:need])
def table(code,enc):
    g,dead=glyphs()
    t=[0xffff if v in dead and k>=0x79f else v for k,v in enumerate(T0)]
    for k in range(0x1f00,0x2f00): t[k]=0xffff
    for c,v in g.items():
        f=final(c); t[H2C[c]-0x8100]=v|0x2000|(0x4000 if f&1 else 0)|(0x8000 if f&2 else 0)
    ent={}
    for i,(a,b) in enumerate(PT): ent[i]=(H2C[a],H2C[b] if b else 0)
    for (a,b),i in enc.tok.items():
        x,y=enc.one(a),enc.one(b); ent[i]=(x[0]<<8|x[1],y[0]<<8|y[1])
    for i,(a,b) in ent.items():
        c=tcode(i); k=((c>>8)-0xe0)*192+(c&255)-0x40
        t[0x1f00+k*2]=a; t[0x1f01+k*2]=b
    struct.pack_into('<%dH'%0x2f00,code,TBO,*t)
ASM='''
hook:
 mov r6,r2
 cmp r2,#0
 bxeq lr
 push {r0,r3,r4,r5,r7,r8,r9,lr}
 mov r4,r2
 ldr r5,=%#x
 mov r6,r5
 ldr r8,=%#x
 ldr r9,=0x1fe0
 add r9,r9,r5
 mov r7,#0
loop:
 ldrb r0,[r4],#1
 cmp r0,#0
 beq done
 cmp r5,r9
 bhs done
 cmp r0,#0x1b
 beq esc
 lsr r1,r0,#4
 cmp r1,#8
 cmpne r1,#9
 cmpne r1,#14
 cmpne r1,#15
 beq two
 strb r0,[r5],#1
 sub r1,r0,#0x30
 cmp r1,#9
 bhi loop
 ldr r2,=0x1cb
 lsr r2,r2,r1
 and r7,r2,#1
 ldr r2,=0x182
 lsr r2,r2,r1
 and r2,r2,#1
 orr r7,r7,r2,lsl #1
 b loop
esc:
 strb r0,[r5],#1
 ldrb r0,[r4]
 cmp r0,#0
 beq done
 strb r0,[r5],#1
 add r4,r4,#1
 cmp r0,#0x3d
 beq esc2
 cmp r0,#0x43
 cmpne r0,#0x45
 cmpne r0,#0x52
 bne loop
 b esc1
esc2:
 ldrb r0,[r4]
 cmp r0,#0
 beq done
 strb r0,[r5],#1
 add r4,r4,#1
esc1:
 ldrb r0,[r4]
 cmp r0,#0
 beq done
 strb r0,[r5],#1
 add r4,r4,#1
 b loop
two:
 ldrb r1,[r4],#1
 cmp r1,#0
 beq done
 orr r1,r1,r0,lsl #8
 cmp r1,#0xe000
 bhs token
 bl emit
 b loop
token:
 and r2,r1,#0xff
 sub r2,r2,#0x40
 sub r0,r0,#0xe0
 add r0,r0,r0,lsl #1
 add r2,r2,r0,lsl #6
 ldr r0,=0x3e00
 add r0,r0,r8
 add r0,r0,r2,lsl #2
 cmp r2,#8
 blo part
 ldrh r1,[r0]
 ldrh r3,[r0,#2]
 bl emit
 mov r1,r3
 bl emit
 b loop
part:
 tst r7,#1
 ldrhne r1,[r0]
 ldrheq r1,[r0,#2]
 cmp r2,#4
 bne p2
 tst r7,#2
 movne r1,#0
p2:
 cmp r1,#0
 beq loop
 bl emit
 b loop
emit:
 lsr r0,r1,#8
 strb r0,[r5],#1
 strb r1,[r5],#1
 sub r0,r1,#0x8100
 cmp r0,#0x1f00
 bxhs lr
 lsl r0,r0,#1
 ldrh r0,[r8,r0]
 tst r0,#0x2000
 bxeq lr
 cmp r0,#0xff00
 bxhs lr
 lsr r7,r0,#14
 bx lr
done:
 mov r0,#0
 strb r0,[r5]
 pop {r0,r3,r4,r5,r7,r8,r9,pc}
hook2:
 push {r1,r6,lr}
 push {r0,r1,r2,r3}
 ldr r1,[sp,#60]
 ldr r2,=0x2a60c8
 cmp r1,r2
 bne h2p
 ldr r1,[sp,#0x4a4]
 ldr r2,=0x266eec
 cmp r1,r2
 bne h2p
 mov r1,#0
h2q:
 ldrb r3,[r0,r1]
 cmp r3,#0x20
 beq h2p
 cmp r3,#0
 addne r1,r1,#1
 bne h2q
 cmp r1,#16
 bne h2p
h2u:
 ldrb r3,[r0,r1]
 add r2,r0,r1
 strb r3,[r2,#1]
 sub r1,r1,#1
 cmp r1,#7
 bhi h2u
 mov r3,#0x20
 strb r3,[r0,#8]
h2p:
 pop {r0,r1,r2,r3}
 mov r2,r0
 bl hook
 mov r4,r6
 ldr r5,=ST
 mov r0,#0
 str r0,[r5]
 cmp r4,#0
 beq h2x
 ldr r6,[sp,#44]
 ldr r0,=0x2a60c8
 cmp r6,r0
 bne h2r
 add r7,sp,#0x480
 ldr r6,[r7,#0x14]
 ldr r7,[r7,#0x18]
 ldr r1,=0x1e9588
 cmp r7,r1
 moveq r9,#96
 beq h2m
 ldr r1,=0x1e9590
 cmp r7,r1
 moveq r9,#96
 beq h2m
 ldr r1,=0x283654
 cmp r7,r1
 moveq r9,#124
 beq h2m
 ldr r1,=0x267c64
 cmp r7,r1
 moveq r9,#48
 beq h2m
 ldr r1,=0x1b6834
 cmp r7,r1
 bne h2r
 mov r9,#108
 ldr r1,=0x1b6808
 cmp r6,r1
 moveq r9,#66
 b h2m
h2r:
 ldr r0,=0x24c118
 cmp r6,r0
 bne h2v
 mov r1,#0
h2y:
 ldrb r3,[r4,r1]
 cmp r3,#0
 beq h2x
 add r1,r1,#1
 cmp r1,#10
 bne h2y
 mov r3,#0
 strb r3,[r4,r1]
 b h2x
h2v:
 ldr r0,=0x1d876c
 cmp r6,r0
 moveq r9,#90
 beq h2m
 ldr r0,=0x1d8814
 cmp r6,r0
 moveq r9,#90
 beq h2m
 ldr r0,=0x18ea94
 cmp r6,r0
 moveq r9,#96
 beq h2m
 ldr r0,=0x1bd0bc
 cmp r6,r0
 ldrbeq r9,[r5,#12]
 beq h2m
 ldr r0,=0x1bd0fc
 cmp r6,r0
 ldrbeq r9,[r5,#13]
 beq h2m
 ldr r0,=0x244b3c
 cmp r6,r0
 moveq r9,#90
 beq h2m
 ldr r0,=0x26f5a8
 cmp r6,r0
 moveq r9,#97
 beq h2m
 ldr r0,=0x279160
 cmp r6,r0
 moveq r9,#96
 beq h2m
 ldr r0,=0x266eec
 cmp r6,r0
 moveq r9,#92
 beq h2m
 ldr r0,[r5,#8]
 ldr r1,=0x47b7e8
 ldrh r1,[r1]
 cmp r1,#0
 movne r0,#0
 ldr r1,=0x47b7c8
 ldr r1,[r1]
 cmp r0,#1
 subeq r1,r1,#0x20
 cmpeq r1,#0x7c
 mvnhi r9,#0
 bhi h2m
 cmp r0,#1
 mvnne r9,#0
 bne h2m
h2c:
 mov r9,#0
h2m:
 mov r0,r4
 mov r2,#0
 mov r10,#0
h2s:
 ldrb r1,[r0],#1
 cmp r1,#0
 beq h2e
 cmp r1,#10
 beq h2n
 cmp r1,#0x1b
 beq h2b
 lsr r3,r1,#4
 cmp r3,#8
 cmpne r3,#9
 cmpne r3,#14
 cmpne r3,#15
 add r2,r2,#6
 bne h2s
 add r2,r2,#6
 add r0,r0,#1
 b h2s
h2b:
 ldrb r1,[r0],#1
 cmp r1,#0x3d
 addeq r0,r0,#2
 cmp r1,#0x43
 cmpne r1,#0x45
 cmpne r1,#0x52
 addeq r0,r0,#1
 b h2s
h2n:
 cmp r2,r10
 movhi r10,r2
 mov r2,#0
 b h2s
h2e:
 cmp r2,r10
 movlo r2,r10
 cmp r9,#0
 bgt h2w
 beq h2k
 ldr r12,=0x47b7c4
 ldr r0,[r12]
 ldr r1,[r12,#16]
 sub r9,r1,r0
 cmp r2,r9
 ble h2x
 add r0,r2,r2,lsl #1
 add r1,r9,r9,lsl #3
 cmp r1,r0,lsl #1
 blt h2x
 b h2w
h2k:
 ldr r12,=0x47b7c4
 ldr r0,[r12]
 add r10,r0,r2,lsr #1
 ldr r1,=0x501208
 mov r11,#2
 mov r6,#12
h2l:
 ldrh r3,[r1],#16
 cmp r3,#0
 beq h2x
 add r7,r11,r3
 cmp r10,r7
 blo h2f
 mov r11,r7
 subs r6,r6,#1
 bne h2l
 b h2x
h2f:
 sub r7,r7,#3
 sub r9,r7,r0
 cmp r2,r9
 cmpls r11,r0
 bls h2x
 cmp r0,r11
 strlo r11,[r12]
 sublo r9,r7,r11
h2w:
 cmp r2,r9
 bls h2x
 lsl r9,r9,#8
 mov r0,#0
h2d:
 subs r9,r9,r2
 addpl r0,r0,#1
 bpl h2d
 mov r1,#0
 stm r5,{r0,r1}
h2x:
 pop {r1,r6,pc}
adv12:
 mov r3,#12
 b adv
adv6:
 mov r3,#6
adv:
 ldr r1,=ST
 ldr r2,[r1]
 cmp r2,#0
 addeq r0,r0,r3
 bxeq lr
 mul r12,r2,r3
 ldr r3,[r1,#4]
 add r12,r12,r3
 and r3,r12,#0xff
 str r3,[r1,#4]
 add r0,r0,r12,lsr #8
 bx lr
clip:
 mov r5,r3
 cmp r0,#2
 cmpeq r1,#0x25
 cmpeq r2,#0xe3
 ldr r12,=ST
 mov r3,#0
 moveq r3,#1
 str r3,[r12,#8]
 mov r3,r5
 bx lr
tlen:
 push {r3,r12}
 mov r2,#0
tl1:
 ldrb r1,[r0],#1
 cmp r1,#0
 beq tlx
 add r2,r2,#1
 lsr r3,r1,#4
 cmp r3,#8
 cmpne r3,#9
 cmpne r3,#14
 cmpne r3,#15
 bne tl1
 ldrb r12,[r0],#1
 cmp r12,#0
 beq tlx
 add r2,r2,#1
 cmp r1,#0xe0
 blo tl1
 addhi r2,r2,#2
 bhi tl1
 cmp r12,#0x48
 addhs r2,r2,#2
 b tl1
tlx:
 mov r0,r2
 pop {r3,r12}
 bx lr
hcen:
 push {r1,r2,lr}
 mrs r12,apsr
 push {r12}
 mov r0,r8
 bl tlen
 add r0,r0,r0,lsl #1
 rsb r0,r0,#0
 lsl r0,r0,#1
 pop {r12}
 msr apsr_nzcvq,r12
 pop {r1,r2,pc}
nsp:
 cmp r4,#0
 addne r8,r8,#6
 mov r5,#0
 bx lr
gw1:
 ldr r12,=0x10c528
 b gw
gw2:
 ldr r12,=0x10c4cc
gw:
 push {r0,r1}
 ldr r0,=ST
 ldr r0,[r0]
 cmp r0,#0
 beq gwx
 mov r1,#12
 mul r3,r0,r1
 add r3,r3,#0x80
 lsr r3,r3,#8
gwx:
 pop {r0,r1}
 bx r12
spc:
 push {r0,r2}
 ldrb r2,[r1]
 cmp r2,#0
 beq spout
 ldrb r2,[r0]
 cmp r2,#0
 beq spout
splp:
 ldrb r2,[r0],#1
 cmp r2,#0
 bne splp
 mov r2,#0x20
 strb r2,[r0,#-1]
 mov r2,#0
 strb r2,[r0]
spout:
 pop {r0,r2}
 ldr r12,=0x2a8a9d
 bx r12
mask:
 bic r2,r2,#0xe000
 add r0,r2,#0xa0
 bx lr
cpns:
 push {r2,r3,lr}
 mov r2,r1
c1:
 ldrb r3,[r2],#1
 cmp r3,#0
 bne c1
 sub r2,r2,r1
c2:
 ldrb r3,[r1],#1
 cmp r3,#0x20
 cmpeq r2,#18
 beq c2
 strb r3,[r0],#1
 cmp r3,#0
 bne c2
 pop {r2,r3,pc}
wrp:
 push {r4,r5,r6,r7,lr}
 mov r4,r0
 ldr r0,=0x4cecf8
 mov r1,#0x100
 ldr r12,=0x2a7e40
 blx r12
 ldr r0,=0x4cecf8
 mov r1,#0
 mov r2,#0
 mvn r6,#0
w1:
 ldrb r5,[r4],#1
 cmp r5,#0
 beq wd
 cmp r1,#0xfa
 bge wd
 cmp r5,#0x0a
 bne w2
 strb r5,[r0,r1]
 add r1,r1,#1
 mov r2,#0
 mvn r6,#0
 b w1
w2:
 cmp r5,#0x20
 bne w3
 cmp r2,#0
 beq w1
 mov r6,r1
 b w4
w3:
 cmp r5,#0x81
 blo w4
 cmp r5,#0xa0
 blo w5
 cmp r5,#0xe0
 blo w4
w5:
 strb r5,[r0,r1]
 add r1,r1,#1
 add r2,r2,#1
 ldrb r5,[r4],#1
 cmp r5,#0
 beq wd
w4:
 strb r5,[r0,r1]
 add r1,r1,#1
 add r2,r2,#1
 cmp r2,#36
 ble w1
 cmp r6,#0
 blt w6
 mov r7,#0x0a
 strb r7,[r0,r6]
 sub r2,r1,r6
 sub r2,r2,#1
 mvn r6,#0
 b w1
w6:
 mov r7,#0x0a
 strb r7,[r0,r1]
 add r1,r1,#1
 mov r2,#0
 b w1
wd:
 mov r7,#0
 strb r7,[r0,r1]
 pop {r4,r5,r6,r7,pc}
ctr:
 push {r0,r1,r2,r3,r4,r5,r6,lr}
 ldr r0,[sp,#0x2c]
 mov r1,#0
 ldr r12,=0x286be8
 blx r12
 bl tlen
 mov r4,r0
 mov r0,r7
 bl tlen
 mov r5,r0
 add r4,r4,r5
 add r3,r5,r5,lsl #1
 lsl r3,r3,#1
 cmp r4,#16
 movls r1,#255
 movls r2,#255
 addls r3,r3,#0x5f
 bls ct2
 mov r0,#102
 mul r2,r5,r0
 mov r1,#0
ct1:
 subs r2,r2,r4
 addpl r1,r1,#1
 bpl ct1
 rsb r2,r1,#102
 add r3,r1,#0x59
ct2:
 ldr r0,=ST
 strb r1,[r0,#12]
 strb r2,[r0,#13]
 strb r3,[r0,#14]
 pop {r0,r1,r2,r3,r4,r5,r6,lr}
 ldr r12,=0x28f984
 bx r12
ctx:
 ldr r0,=ST
 ldrb r0,[r0,#14]
 bx lr
 .ltorg
'''
TRC="""
 push {r0,r1,r2,r3,r4,r5}
 ldr r4,=0x620000
 ldr r5,[r4]
 add r5,r5,#1
 str r5,[r4]
 and r5,r5,#0x3f
 mov r0,#0x640
 mul r1,r5,r0
 add r4,r4,#0x100
 add r4,r4,r1
 mov r3,#0
tr1:
 ldrb r0,[r2,r3]
 strb r0,[r4,r3]
 add r3,r3,#1
 cmp r3,#32
 blt tr1
 add r4,r4,#32
 mov r2,sp
 mov r3,#0
tr2:
 ldr r0,[r2,r3]
 str r0,[r4,r3]
 add r3,r3,#4
 cmp r3,#0x600
 blt tr2
 pop {r0,r1,r2,r3,r4,r5}
"""
import os
if os.environ.get('TRACE'):
    ASM=ASM.replace('r8,r9,lr}','r8,r9,lr}'+TRC,1); BSSADD=0x37000
HK=0x3d4380
def hook(code):
    from keystone import Ks,KS_ARCH_ARM,KS_MODE_ARM
    ks=Ks(KS_ARCH_ARM,KS_MODE_ARM)
    src=(ASM%(STRB,TB)).replace('=ST'+chr(10),'=%#x'%(STRB+0x1ff0)+chr(10))
    # 리터럴을 직접 배치
    lits=[];
    def f(m):
        v=int(m.group(2),0)
        if v not in lits: lits.append(v)
        return f'ldr {m.group(1)},lit{lits.index(v)}'
    src=re.sub(r'ldr (\w+),=(\w+)',f,src).replace(' .ltorg','\n'.join(f'lit{i}:\n .word {v}' for i,v in enumerate(lits))+''.join(chr(10)+' b '+x for x in('ctr','ctx','hook2','adv12','adv6','gw1','gw2','clip','tlen','hcen','nsp','wrp')))
    b,n=ks.asm(src,HK); b=bytes(b)
    assert len(b)<0xc00,len(b)
    code[HK-0x100000:HK-0x100000+len(b)]=b
    from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
    mk=[i.address for i in Cs(CS_ARCH_ARM,CS_MODE_ARM).disasm(b,HK) if i.mnemonic=='bic'][0]
    def put(a,s):
        x=bytes(ks.asm(s,a)[0]); code[a-0x100000:a-0x100000+len(x)]=x
    sp=mk-17*4; [put(a,f'bl #{sp:#x}') for a in(0x28f970,0x28fa4c,0x3a0774,0x3a7c30,0x3a8238)] # 무장·공주·등록 무장의 성과 이름 사이 공백
    J=HK+len(b)-40; put(0x26615c,f'b #{J+36:#x}'); put(0x191468,f'bl #{J+32:#x}'); put(0x27d048,'mov r1,#0x32'); put(0x27d078,'mov r1,#0x32'); put(0x1bf398,'mov r2,#0x66'); put(0x29014c,f'bl #{J+28:#x}'); put(0x290150,'add r0,sb,r0'); put(0x2a4c44,f'b #{J+24:#x}'); put(0x2a4cdc,f'bl #{J:#x}')
    for a,j in((0x2a4dd0,1),(0x2a4e90,2),(0x2a4db8,3),(0x2a4e7c,3),(0x2a4df0,4),(0x2a4e98,4),(0x2a6e1c,5)): put(a,f'bl #{J+4*j:#x}')
    put(0x1bd124,'cmp r0,#0x9b'); put(0x1bd12c,'blge #0x28f984')   # 띠 뒤에 숨은 '나라 성' 표시: 이름이 길어 문장(가문 문양) 쪽으로 삐져나오면 그리지 않는다
    put(0x1bd0b8,f'bl #{J-8:#x}'); put(0x1bd0e0,f'bl #{J-4:#x}')   # 상단 첫 줄 '나라 성'
    put(0x28341c,'cmp r0,#0x100'); put(0x283534,'cmp r0,#0x100')   # 상단 성·가문 띠: 긴 이름도 문장(%s %s) 위치 그대로, 폭은 hook2가 줄인다
    put(0x25a048,'sub sp,sp,#0x5c'); put(0x25a160,'add sp,sp,#0x5c')   # 파견 이동지: 나라+성 이름이 20바이트 스택 칸을 넘쳐 멈추던 것
    put(0x117de4,f'bl #{HK:#x}')
    put(0x29dbe4,f'b #{mk:#x}')
    put(0x249bf0,f'bl #{mk+12:#x}')   # 전투 화면 부대장 이름(16바이트 칸)
    for a,n,l in((0x256588,16,0x2565c4),(0x256654,12,0x256688)):   # 오른쪽 맞춤: 반각 공백으로 채운다
        f=['rsbs r2,r0,#%d'%n,'movmi r2,#0']+(['ldr','mov r0,#0','mov fp,#0x20'] if n==16 else ['mov r0,#0'])
        q=a
        for x in f:
            if x!='ldr': put(q,x)
            q+=4
        t=q
        for x in('cmp r0,r2','strblt fp,[r7,r0]','addlt r0,r0,#1',f'blt #{t:#x}'): put(q,x); q+=4
        while q<l: put(q,'mov r0,r0'); q+=4
        put(l,'mov r0,r2')
    # 0x29dbe8 로 오는 경로(uxth)는 그대로 둔다
    # 메시지 버퍼 이전
    n=0
    for a in(0x22fd54,0x22fe4c,0x230020,0x2bc928,0x2bca08,0x2bcbc4,0x2bcd48):
        assert struct.unpack_from('<I',code,a-0x100000)[0]==0x5237e8
        struct.pack_into('<I',code,a-0x100000,MSGB)
def exheader(h):
    h=bytearray(h); v,=struct.unpack_from('<I',h,0x3c); struct.pack_into('<I',h,0x3c,v+BSSADD); return bytes(h)
