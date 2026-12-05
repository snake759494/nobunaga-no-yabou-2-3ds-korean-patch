# 꼬리 공유 문자열(문자열 중간을 가리키는 포인터) 찾기
import struct,json,bisect
d=open('code_dec.bin','rb').read()
def find():
    C={int(k):v for k,v in json.load(open('tr/code_idx.json')).items()}
    ks=sorted(C); w=struct.unpack('<%dI'%(len(d)//4),d); R={}
    for i,v in enumerate(w):
        o=v-0x100000
        if 0x30a000<=o<0x322000:
            j=bisect.bisect_right(ks,o)-1; k=ks[j]
            n=len(C[k][0].encode('cp932'))
            if k<o<k+n:
                try: t=d[o:k+n].decode('cp932')
                except: continue
                # 글자 경계
                if C[k][0].endswith(t): R.setdefault(o,[t,k,[]])[2].append(i*4)
    return R
if __name__=='__main__':
    R=find(); 
    C={int(k):v for k,v in json.load(open('tr/code_idx.json')).items()}
    from collections import Counter
    import sys,glob;sys.path.insert(0,'scripts')
    from chk import load
    CT={}
    for f in glob.glob('tr/out/c*.txt'): CT.update(load(f))
    byT={C[int(k,16)][0]:v for k,v in CT.items() if int(k,16) in C}
    print(len(R))
    for o,(t,k,ps) in R.items(): print(hex(o),repr(t),'<-',repr(C[k][0]),len(ps),byT.get(t))
