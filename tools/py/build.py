# 전체 빌드: _out/romfs/*, _out/code.bin, _out/exh.bin
import sys,os,re,json,struct,glob,collections;sys.path.insert(0,'scripts')
import ko,msgx,nmsg,font
from batch import seg_text
from mac0 import M0
from chk import load,W,clean
MISS=[]; RO=[0x320460]; LF=chr(10); OUT='_out'; E=ko.Enc(); WARN=[]
def out(p,b):
    p=f'{OUT}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(b)
N=json.load(open('tr/names.json',encoding='utf8'));TM=json.load(open('tr/terms_ko.json',encoding='utf8'))
IDX=json.load(open('tr/msg_idx.json',encoding='utf8'))
TR={}
for f in glob.glob('tr/out/[db]*.txt'):
    for k,v in load(f).items():
        if k in IDX and v!='=': TR[IDX[k]]=v.strip()
FX={}
for k,v in load('tr/fix_m.txt').items(): FX[IDX[k]]=v.rstrip()
def hard(t,v):
    '''원문 짜임(소제목·항목)에 맞춘 줄바꿈'''
    if v.count(LF)<4: return t
    t=re.sub(r'\s*(【)',r'|\1',t); t=re.sub(r'(】)\s*',r'\1|',t) if re.search('】\n',v) else t
    t=re.sub(r'\s*(◎)',r'|\1',t); return t.strip('|')
CT={}
for f in sorted(glob.glob('tr/out/c*.txt')): CT.update(load(f))
for f in glob.glob('tr/fix_c.txt'): CT.update(load(f))
TAGW={'무장':8,'성씨':4,'이름':4,'가문':5,'대명':8,'성':5,'나이':1,'나라':3,'값':3,'문':4}
def tw(t):
    t=re.sub(r'은\(는\)|이\(가\)|을\(를\)|과\(와\)|\(으\)로|아\(야\)|\(이\)','은',t)
    w=0
    for x in re.split(r'(<[^>]*>)',t):
        if x.startswith('<'):
            m=re.match(r'<([가-힣]+)',x); w+=TAGW.get(m[1] if m else '',4)
        else: w+=W(x)
    return w
def wrap(t,w):
    L=[];cur=''
    for word in t.split(' '):
        c=(cur+' '+word) if cur else word
        if tw(c)<=w or not cur: cur=c
        else: L.append(cur); cur=word
    return L+[cur]
def cwrap(t,w):
    L=[];c=''
    for ch in t:
        if W(c+ch)>w and ch not in '.,!?':
            L.append(c); c=''
            if ch==' ': continue
        c+=ch
    return L+[c]
def balance(t,n,w):
    """줄 수를 늘리지 않으면서 고르게"""
    L=wrap(t,w)
    while w>8 and len(wrap(t,w-1))==len(L): w-=1
    return wrap(t,w)
def enc_seg(t):
    o=b''
    for x in re.split(r'(<[^>]*>)',t):
        if x.startswith('<'):
            b=msgx.untag(x)
            if b is None: raise ValueError(x)
            o+=b
        else: o+=E.enc(x)
    return o
def fullname(a): return N['full'].get(a)
def message():
    secs=nmsg.sections(); res=[]; miss=0
    bios=set()
    for s,i,j,seg in msgx.allseg():
        if '1b6b' in seg_text(seg): bios.add((s,i+1))
    for si,(b,o) in enumerate(secs):
        parts=[]; WW=18 if si in range(16,34) or si in(47,54,61,62,63,64) else 16.5   # 대사 상자는 전각 17자까지
        for i,p in enumerate(o):
            e=min([x for x in o if x>p] or [len(b)]); tk=nmsg.tokens(b[p:e]); m=b''
            for k,seg in msgx.sents(tk):
                if k=='x': m+=b''.join(x for _,x in seg); continue
                v=seg_text(seg); raw=None
                if '目標まで' in v: m+=E.enc('목표까지 유닛을 이동한다'); continue
                if '1b6b' in v:
                    nm,r=v.split(' ',1) if ' ' in v else (v,''); mm=re.search(r'[0-9?？]{1,4}～[0-9?？]{1,4}.*$',v)
                    nm=nm.split('<')[0]; f=fullname(nm)
                    if f is None: WARN.append('열전 이름 '+v); f=nm
                    tail=re.sub(r'<[^>]*>','',v.split('<1b6b>')[1]); tail=re.sub(r'^[ぁ-んァ-ヶー・･ｦ-ﾟ]+\s*','',tail)
                    try: m+=E.enc(f)+b' kH '+tail.strip().encode('cp932') if si==33 else E.enc(f+'  ')+tail.encode('cp932')
                    except Exception as x: WARN.append(f'열전 {v} {x}')
                    continue
                key=v.replace('\n','') if (si,i) in bios else v
                if si==0:
                    if not re.search('[ぁ-んァ-ヶ一-龥]',v): m+=b''.join(x if k=='c' else x.encode('cp932') for k,x in seg if x!=b'\0')
                    else: m+=enc_seg(M0.get(v,''))
                    continue
                if ((si==33 and (si,i) not in bios) or (si==63 and 90<=i<=98)) and (key in TR or '<문63090><문63093>'==key):   # 게임이 자동 줄바꿈하는 조합문
                    m+=enc_seg(TR.get(key,'<문63090> <문63093>').replace('|',' ')); continue
                if key in FX or (key in TR and (si,i) not in bios and '|' in hard(TR[key].replace('|',' '),v)):
                    t=FX[key] if key in FX else hard(TR[key].replace('|',' '),v); L=[]
                    for q in t.split('|'): L+=wrap(q,WW)
                    if len(L)>max(4,v.count(LF)+1): WARN.append(f'표줄수 {si}:{i} {len(L)}>{v.count(LF)+1} {t}')
                    m+=enc_seg(LF.join(L)); continue
                if key in TR:
                    t=TR[key].replace('|',' ')
                    t=re.sub(r' ?<문(37002|37003|38000)> ?',r'|<문\1>|',t).strip('|')
                    if '|' in t:
                        L=[]
                        for q in t.split('|'): L+=balance(q,0,WW)
                        if len(L)>4: WARN.append(f'줄수 {si}:{i} {t}')
                        m+=enc_seg(LF.join(L)); continue
                    if (si,i) in bios: L=wrap(t,WW); L=L if len(L)<=4 else cwrap(t,WW)
                    else: L=balance(t,0,WW)
                    if len(L)>max(4,v.count('\n')+1): WARN.append(f'줄수 {si}:{i} {len(L)} {t}')
                    m+=enc_seg('\n'.join(L))
                elif re.search('[ぁ-んァ-ヶ一-龥]',v): miss+=1; m+='…'.encode('cp932')
                else: m+=b''.join(x if k=='c' else enc_seg(x) for k,x in seg if x!=b'\0')
            parts.append(m+b'\0')
        h=struct.pack('<H',len(parts)); q=2+2*len(parts); body=b''
        for m in parts: h+=struct.pack('<H',q+len(body)); body+=m
        s=h+body; assert len(s)<0x10000,(si,len(s)); res.append(s+b'\0'*(-len(s)%4))
    print('미번역 구간',miss,'섹션 최대',max(map(len,res)))
    return res
def escfix(v): return re.sub('(?<!'+chr(27)+')C[0-9]',lambda m:chr(27)+m.group(),v)
def code(secs):
    c=bytearray(ko._d); ko.hook(c)
    off=[0]
    for s in secs: off.append(off[-1]+len(s))
    assert len(off)==66
    struct.pack_into('<66I',c,0x3855f8,*off)
    l0=len(secs[0]); assert l0+max(map(len,secs[1:]))<0x1fff0
    for a in(0x3acef4,0x3ad0a0):
        assert struct.unpack_from('<I',c,a-0x100000)[0]==0x2e3d; struct.pack_into('<I',c,a-0x100000,l0)
    import tails; from tailtr import T as TT
    TL=tails.find(); CI=json.load(open('tr/code_idx.json')); byT={}
    for k,v in CT.items():
        o=int(k,16)
        if str(o) in CI and v!='=': byT[CI[str(o)][0]]=v
    n=0; import arrs; d0=ko._d
    AR=list(arrs.items(ko._d)); AS={o for o,*_ in AR}
    for o,m,j,v in AR:
        try: b=E.enc(v,m)
        except Exception as x: WARN.append(f'배열 {o:x} {j} {x}'); continue
        c[o:o+m]=b+b'\0'*(m-len(b))
    for l in open('tr/extra.txt',encoding='utf8').read().strip().split(LF):
        o,v=l.split(chr(9)); o=int(o,16); e=d0.index(0,o); q=e
        while d0[q]==0: q+=1
        q=min(q,(e+4)//4*4) if o<0x2d5000 else q
        AR.append((o,q-1-o,'',v)); m=q-1-o
        try: b=E.enc(v.replace('|',LF),m)
        except Exception as x: WARN.append(f'추가 {o:x} {x}'); continue
        c[o:o+m]=b+bytes(m-len(b))
    for o,(t,mx) in CI.items():
        o=int(o)
        if o in AS or any(a<=o<a+m for a,m,_,_ in AR): continue
        if 'BIS' in os.environ and not eval(os.environ['BIS']): continue
        if o<0x2d5000 and mx<=len(t.encode('cp932')) and len(t)<4 and not re.search('[ぁ-んァ-ヶー]',t): continue
        v=CT.get(f'{o:x}') or byT.get(t)
        if v=='=': continue
        if v is None and t in TM['terms'] and 0x30cc00<=o<0x30d7a0: v=TM['terms'][t]
        if v is None: n+=1; MISS.append((hex(o),t)); continue
        v=v.replace('|','\n')
        if chr(27) in t: v=escfix(v)
        if t.endswith('\n') and not v.endswith('\n'): v+='\n'
        try: b=E.enc(v,mx)
        except OverflowError as x:
            ptr=struct.pack('<I',o+0x100000); ps=[]; i=c.find(ptr)
            while i>=0: ps.append(i); i=c.find(ptr,i+1)
            b=E.enc(v)+b'\0'; p=RO[0]
            if not ps or p+len(b)>0x321000: WARN.append(f'code {o:x} {x}'); continue
            c[p:p+len(b)]=b; RO[0]=p+len(b)
            for i in ps: struct.pack_into('<I',c,i,p+0x100000)
            continue
        except Exception as x: WARN.append(f'code {o:x} {x}'); continue
        c[o:o+mx]=b+b'\0'*(mx-len(b))
    # 글자 바이트 수로 단추 폭을 재는 짧은 꼬리표: 공백·토큰 없이 새 자리에 둔다
    LB='''30daf8 넘김 315fb4 전부삭제 315fbc 계획취소 315fd0 개발위탁 3157fc 국전환 315804 성전환 3157dc 출발지변경 3157e8 도착지변경 3162c8 정렬
315778 옛무장 3157d0 등록가보 315788 지배범위 315794 표시시간 3157b8 자국전투 3157c4 타국전투 315758 생략 3159f8 다이묘정보 315a18 시점이동 315a3c 성정보 315c58 목표설정 315cdc 데모플레이 3155d8 데이터삭제'''.split()
    for o,v in zip(LB[::2],LB[1::2]):
        b=E.enc(v)+bytes(1); b+=bytes(-len(b)%4); p=(RO[0]+3)//4*4; ptr=struct.pack('<I',int(o,16)+0x100000); i=c.find(ptr); assert i>0 and p+len(b)<0x321000,o
        c[p:p+len(b)]=b; RO[0]=p+len(b)
        while i>=0: struct.pack_into('<I',c,i,p+0x100000); i=c.find(ptr,i+1)
    for o,(t,k,ps) in TL.items():
        if t not in TT: continue
        b=E.enc(TT[t])+b'\0'; p=RO[0]
        assert p+len(b)<0x321000
        c[p:p+len(b)]=b; RO[0]=p+len(b)
        for i in ps: struct.pack_into('<I',c,i,p+0x100000)
    # 본문 중간을 코드가 직접 가리키는 문자열: 원문과 같은 자리에서 조각이 시작되게 맞춘다
    for o,sz,*pp in ((0x83908,32,16,'%s의 모든 본성들',12,'을 지배한다.',0,LF),(0x12672c,32,16,'%s의 모든 본성들',12,'을 지배한다.',0,LF),
      (0x83e58,20,16,'야마시로 %s 공략',0,LF),(0x126c78,20,16,'야마시로 %s 공략',0,LF),(0x9dd34,34,8,'새 군단 ',0,'수송 물자를 배분하세요'),
      (0x14a298,20,16,chr(27)+'C4　다이묘: '+chr(27)+'C0',0,'%s'),(0x16a954,14,0,'%s 명령 중'),(0x2ca884,6,4,'부대장'),
      (0x83928,8,0,'%s '),(0x12674c,8,0,'%s ')):
        b=b''
        for w,t in zip(pp[::2],pp[1::2]):
            x=E.enc(t,w or None); assert not w or len(x)==w,(hex(o),t,len(x)); b+=x
        assert len(b)<sz and (o not in(0x83928,0x12674c) or ko._d[o:o+5]==b'%-12s'),hex(o)
        c[o:o+sz]=b+bytes(sz-len(b))
    for o,(t,mx) in CI.items():   # 제어문자 대조
        q=CT.get(f'{int(o):x}'); g=lambda x:sorted(re.findall(chr(27)+'..',x))
        if q and q!='=' and chr(27) in t+q and g(t)!=g(escfix(q)): print('제어',hex(int(o)),repr(t)[:90],repr(q)[:90])
    print('케이브 끝',hex(RO[0]))
    print('코드 미번역',n,'토큰',len(E.tok))
    return c
def field(b,o,n,t,what=''):
    try: x=E.enc(t,n-1)
    except Exception as e: WARN.append(f'{what} {t} {e}'); return
    b[o:o+n]=x+b'\0'*(n-len(x))
def z(b): return b.split(b'\0')[0].decode('cp932','replace')
def names():
    SC=[l.split('\t') for l in open('tr/sce.txt',encoding='utf8').read().strip().split('\n')]
    from names import recs
    for i in range(13):
        fn=f'romfs/FILES/SCES{i:02d}.NB8'; b=bytearray(open(fn,'rb').read())
        for r in recs(bytes(b)):
            if r[1]=='BAD': continue
            o=r[0]*114
            s,g,ys,yg=z(b[o:o+9]),z(b[o+9:o+18]),z(b[o+18:o+35]),z(b[o+35:o+52])
            if not s and not g: continue
            S=N['S'].get(s+'|'+ys) if s else ''; G=N['G'].get(g+'|'+yg) if g else ''
            if S is None or G is None: WARN.append(f'이름 {i} {s}|{ys} {g}|{yg}'); continue
            field(b,o,9,S,'성');field(b,o+9,9,G,'이름');field(b,o+18,17,S);field(b,o+35,17,G)
        o=0x1dfcc
        while o<0x21b70:
            t=z(b[o:o+14])
            if t and t[0]>' ':
                if t in TM['terms']: field(b,o,13,TM['terms'][t],'성이름')
                elif '' not in t: WARN.append(f'성 {i} {o:x} {t!r}')
            o+=94
        field(b,0x21b7f,13,SC[i][0],'시나리오')
        out(f'romfs/FILES/SCES{i:02d}.NB8',bytes(b))
        h=bytearray(open(f'romfs/FILES/SceHeader{i:02d}.DAT','rb').read())
        field(h,2,13,SC[i][0],'시나리오'); L=wrap(SC[i][1],19); L=L if len(L)<=10 else cwrap(SC[i][1],19)
        if len(L)>10: WARN.append(f'소개 {i} {len(L)}줄')
        x=E.enc('\n'.join(L),398-len(L)).replace(b'\n',b'\\n'); assert len(x)<400,(i,len(x))
        h[19:422]=x+b'\0'*(403-len(x)); out(f'romfs/FILES/SceHeader{i:02d}.DAT',bytes(h))
        f=bytearray(open(f'romfs/FILES/SCEF{i:02d}.NB8','rb').read())
        for a,e,n,w,d in((0x17dc,0x3334,20,13,TM['items']),(0x3334,0x3eec,12,11,TM['terms']),(0x3eec,0x4144,15,9,TM['terms']),(0x4144,0x4374,14,13,TM['terms'])):
            for o in range(a,e,n):
                t=z(f[o:o+w])
                if t in d: field(f,o,w,d[t],'용어')
                elif t: WARN.append(f'SCEF{i} {o:x} {t!r}')
        out(f'romfs/FILES/SCEF{i:02d}.NB8',bytes(f))
    b=bytearray(open('romfs/FILES/NEWBD.NB8','rb').read())
    for o in range(0,0x14e08,84):
        s,g=z(b[o:o+9]),z(b[o+9:o+18])
        S=G=None
        if s+g in N['full']:
            f=N['full'][s+g].split(' ',1); S,G=(f if s and g else (f[0],'') if s else ('',f[0]))
            field(b,o,9,S,'NEWBD');field(b,o+9,9,G,'NEWBD')
        elif s or g:
            if '' not in s+g: WARN.append(f'NEWBD {o:x} {s} {g}')
    out('romfs/FILES/NEWBD.NB8',bytes(b))
if __name__=='__main__':
    names(); secs=message(); c=code(secs); ko.table(c,E); import kbd; kbd.patch(c,E)
    out('romfs/FILES/MESSAGE.NB8',b''.join(secs)); out('code.bin',bytes(c)); out('exh.bin',ko.exheader(open('exh.bin','rb').read()))
    os.makedirs(OUT+'/romfs/UI',exist_ok=True); font.build(OUT+'/romfs/UI/font.g1t')
    open('warn.txt','w',encoding='utf8').write('\n'.join(WARN)); print('경고',len(WARN)); print('\n'.join(WARN[:40]))
