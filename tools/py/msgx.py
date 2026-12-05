# MESSAGE -> 번역 구간 분해
import sys;sys.path.insert(0,'scripts')
import nmsg,struct,re
NAMES={0x32:'무장',0x33:'성씨',0x34:'이름',0x36:'가문',0x37:'대명',0x38:'성',0x3b:'나이',0x52:'나라'}
KEEP={2,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,177,181,182,183,216,218,219,220,221,222}
def msgs():
    for si,(b,o) in enumerate(nmsg.sections()):
        for i,p in enumerate(o):
            e=min([x for x in o if x>p] or [len(b)])
            t=b[p:e]
            yield si,i,t
M0={}
def isctl(x): return x[0]==5 or (x[0]==1 and x[1]!=0x43)
def sents(tk):
    """('x',[제어토큰들]) / ('s',[토큰들])"""
    out=[]
    for k,x in tk:
        c=k=='c' and isctl(x)
        kind='x' if c else 's'
        if out and out[-1][0]==kind: out[-1][1].append((k,x))
        else: out.append((kind,[(k,x)]))
    return out
def expand(n,depth=0):
    tk=M0.get(n)
    if not tk or depth>5: return f'?{n}'
    if n in(0,3): return {0:'わし',3:'私'}[n]
    # 마지막 문장
    s=[]; cur=[]
    for k,x in tk:
        if k=='c' and x==b'\5\5\5': s.append(cur);cur=[]
        else: cur.append((k,x))
    for k,x in (s[-1] if s else []):
        if k=='c' and x[:2]==b'\x01\x4a':
            return expand(struct.unpack('<H',x[2:4])[0],depth+1)
    r=''
    for k,x in (s[-1] if s else []): r+=x if k=='t' else tag(x,depth+1)
    return r
def tag(x,d=0):
    if x[:2]==b'\1\x43':
        n=struct.unpack('<H',x[2:4])[0]
        if n in KEEP: return f'<호{n}>'
        if n<1000: return expand(n,d)
        return f'<문{n}>'
    if x[0]==2:
        if len(x)==3 and x[2] in NAMES: return f'<{NAMES[x[2]]}{x[1]}>'
        if len(x)==2: return f'<값{x[1]:x}>'
    return '<'+x.hex()+'>'
def untag(t):
    """태그 -> 바이트"""
    inv={v:k for k,v in NAMES.items()}
    m=re.fullmatch(r'<호(\d+)>|<문(\d+)>|<값([0-9a-f]+)>|<(무장|성씨|이름|가문|대명|성|나이|나라)(\d+)>|<([0-9a-f]{4,})>',t)
    if not m: return None
    if m[1] or m[2]: return b'\1\x43'+struct.pack('<H',int(m[1] or m[2]))
    if m[3]: return bytes([2,int(m[3],16)])
    if m[4]: return bytes([2,int(m[5]),inv[m[4]]])
    return bytes.fromhex(m[6])
ALL=[(s,i,t) for s,i,t in msgs()]
for s,i,t in ALL:
    if s==0: M0[i]=nmsg.tokens(t)
def view(seg): return ''.join(x if k=='t' else tag(x) for k,x in seg)
def allseg():
    for s,i,t in ALL:
        j=0
        for k,seg in sents(nmsg.tokens(t)):
            if k=='s': yield s,i,j,seg; j+=1
if __name__=='__main__':
    import collections
    U=collections.OrderedDict();bio={}
    for s,i,j,seg in allseg():
        v=view(seg)
        U.setdefault(v,[]).append((s,i,j))
    nb=[v for v,w in U.items() if '1b6b' not in v]
    print(len(U),len(nb),sum(map(len,nb)))
    c=collections.Counter()
    for v in nb: c[U[v][0][0]]+=len(v)
    print(dict(c))
    tg=collections.Counter(t for v in nb for t in re.findall(r'<[^>]*>',v)); print(tg)
    import random
    for v in random.sample(nb,12): print('---',U[v][0]);print(v)
