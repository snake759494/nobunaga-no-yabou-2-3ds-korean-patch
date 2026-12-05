"""공개 저장소의 해시 사전(text/dict)과 사용자의 원본에서 빌드용 대조표를 되살린다.
_work 폴더에서: python scripts/restore.py <저장소>/text/dict [출력 폴더(기본 tr)]
먼저 python scripts/names.py 로 names_jp.json 을 만든다."""
import sys,os,re,json,hashlib,struct,collections
sys.path.insert(0,'scripts')
H=lambda s:hashlib.sha1(('nb2'+s).encode('utf8')).hexdigest()[:14]
D=sys.argv[1]; O=sys.argv[2] if len(sys.argv)>2 else 'tr'
d=open('code_dec.bin','rb').read()
def rd(n): return [l.rstrip('\n').split('\t') for l in open(f'{D}/{n}.txt',encoding='utf8')]
# 1) 실행 파일 문자열 위치표 → 원문
CI={}
for o,n,m in rd('code_idx'): CI[int(o)]=[d[int(o):int(o)+int(n)].decode('cp932'),int(m)]
# 2) 원문 후보
J=json.load(open('names_jp.json',encoding='utf8')); C=set()
for s,g,ys,yg in J: C|={s+'|'+ys,g+'|'+yg,s+g,s,g}
import glob
for f in sorted(glob.glob('romfs/FILES/SCE*.NB8')+glob.glob('romfs/FILES/NEWBD.NB8')):
    b=open(f,'rb').read()
    for m in re.finditer(rb'[^\0]{2,40}',b):
        for k in range(min(4,len(m[0]))):
            try: C.add(m[0][k:].decode('cp932'))
            except UnicodeDecodeError: pass
    z=lambda x:x.split(bytes(1))[0].decode('cp932','replace')
    if 'SCEF' in f:
        for q,e,n,w in((0x17dc,0x3334,20,13),(0x3334,0x3eec,12,11),(0x3eec,0x4144,15,9),(0x4144,0x4374,14,13)): C|={z(b[o:o+w]) for o in range(q,e,n)}
    if 'SCES' in f: C|={z(b[o:o+14]) for o in range(0x1dfcc,0x21b70,94)}
    if 'NEWBD' in f:
        for o in range(0,0x14e08,84): C.add(z(b[o:o+9])+z(b[o+9:o+18]))
for t,_ in CI.values():
    C|={t,t.strip('　 ')}
    for k in range(1,len(t)): C.add(t[k:])
import msgx   # 열전의 이름과 대사 속 낱말
for *_,seg in msgx.allseg():
    v=msgx.view(seg)
    C.add(v.split('<1b6b>')[0].strip('　 '))
    for w in re.findall('[々一-龥ケヶノ]+',v):
        for i in range(len(w)):
            for j in range(i+1,min(len(w),i+6)+1): C.add(w[i:j])
R={H(s):s for s in C}
miss=0
def back(n):
    global miss
    r={}
    for k,v in rd(n):
        if k in R: r[R[k]]=v
        else: miss+=1; print('못 찾음',n,v)
    return r
os.makedirs(O,exist_ok=True)
def out(n,x,**k): json.dump(x,open(f'{O}/{n}.json','w',encoding='utf8'),ensure_ascii=False,**k)
out('code_idx',CI)
out('names',{k:back('names_'+k) for k in('S','G','full')})
out('terms_ko',{k:back(k) for k in('terms','items')})
open(('scripts' if O=='tr' else O)+'/tailtr.py','w',encoding='utf8').write('T='+repr(back('tail'))+'\n')
# 3) 메시지 번호표 (batch.py 와 같은 순서)
import msgx
U=collections.OrderedDict(); bios=set()
for s,i,j,seg in msgx.allseg():
    v=re.sub(r'(<00>)+$','',msgx.view(seg))
    if '1b6b' in v: bios.add((s,i+1)); continue
    if s==0 or not re.search('[ぁ-んァ-ヶ一-龥]',v): continue
    if (s,i) in bios: v=v.replace('\n','')
    U.setdefault(v,1)
out('msg_idx',{n:v for n,v in enumerate(U,1)},indent=0)
print('되살림 끝, 못 찾음',miss)
