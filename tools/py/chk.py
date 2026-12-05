import sys,re,collections;sys.path.insert(0,'scripts')
import ko,os
def W(t): return sum(0.5 if ord(c)<128 else 1 for c in t)
def clean(t): return re.sub(r'<[^>]*>','가나다라',re.sub(r'(은\(는\)|이\(가\)|을\(를\)|과\(와\)|\(으\)로|아\(야\)|\(이\))','은',t))
OK=set(ko.HANGUL)
def wrap(t,w):
    L=[];cur=''
    for word in t.split(' '):
        c=(cur+' '+word) if cur else word
        if W(clean(c))<=w: cur=c
        else:
            if cur: L.append(cur)
            cur=word
    L.append(cur); return L
def load(fn):
    d=collections.OrderedDict()
    for l in open(fn,encoding='utf-8-sig').read().split('\n'):
        if '\t' in l: a,b=l.split('\t',1); d[a.strip()]=b
    return d
def check(n,q=False):
    a=load(f'tr/in/{n}.txt'); b=load(f'tr/out/{n}.txt') if os.path.exists(f'tr/out/{n}.txt') else {}
    e=0
    for k,j in a.items():
        j=re.sub(r'\t\[\d+\]$','',j)
        if k not in b: e+=1; q or print(k,'빠짐'); continue
        t=b[k]; 
        if t=='=': continue
        m=[]
        if sorted(re.findall(r'<[^>]*>',j))!=sorted(re.findall(r'<[^>]*>',t)): m.append('태그 불일치 '+j)
        if re.findall(r'%[-0-9]*[a-z%]',j)!=re.findall(r'%[-0-9]*[a-z%]',t): m.append('서식 불일치 '+j)
        bad={c for c in t if '가'<=c<='힣' and c not in OK or '\u3040'<=c<='\u30ff' and c not in'・ー' or '\u4e00'<=c<='\u9fff'}
        if bad: m.append('못 쓰는 글자 '+''.join(bad))
        if re.search(r'(<[^>]*>|%s)(은|는|을|를|와|과|로|가|이)(?=[ ,.]|$)',t) or re.search(r'(<[^>]*>|%s)(은|는|을|를)(?!\()',t): m.append('태그 뒤 조사 꼴: '+t)
        if not t.strip() : m.append('빈 번역')
        if n[0]=='d':
            mx=max(j.count('|')+1,3)
            if len(wrap(t.replace('|',' '),18))>mx: m.append(f'{mx}줄 초과: '+t)
            if '|' in t: m.append('| 쓰지 말 것')
        if n[0]=='b' and len(wrap(t,18))>4 and W(t)>70: m.append(f'너무 김 {W(t)}칸(≤70): '+t)
        if n[0]=='c':
            if t.count('|')>j.count('|'): m.append('줄 수 초과: '+t)
            w=max(10,max(W(x) for x in j.split('|')))+1
            if any(W(clean(x))>w for x in t.split('|')): m.append(f'줄이 김(≤{w}): '+t)
        for x in m: e+=1; q or print(k,x)
    print(n,len(a),'오류',e)
    return e
if __name__=='__main__':
    for n in sys.argv[1:]: check(n)
