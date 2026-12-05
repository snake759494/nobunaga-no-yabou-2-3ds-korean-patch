import glob,re,collections,json,struct
JP=re.compile('^[々〆ぁ-んァ-ヶー一-龥・①-⑳⑭Ⅰ-Ⅹ--]+$')
def z(b): 
    try:return b.split(b'\0')[0].decode('cp932')
    except: return '!'
def recs(b):
    out=[]
    for i in range(len(b)//114):
        r=b[i*114:i*114+114]
        s,g,ys,yg=z(r[:9]),z(r[9:18]),z(r[18:35]),z(r[35:52])
        ok=lambda x,e=True:(not x and e) or bool(JP.match(x))
        if not(ok(s) and ok(g) and ok(ys) and ok(yg)) or not(s or g): 
            if i<900: out.append((i,'BAD',r[:20])); continue
            break
        out.append((i,s,g,ys,yg))
    return out
if __name__=='__main__':
    P=collections.OrderedDict()
    for p in sorted(glob.glob('romfs/FILES/SCES*.NB8')):
        r=recs(open(p,'rb').read()); print(p[-6:-4],len(r),r[-1],[x for x in r if x[1]=='BAD'][:3])
        for x in r:
            if x[1]!='BAD': P.setdefault(x[1:],[]).append((int(p[-6:-4]),x[0]))
    json.dump([list(k) for k in P],open('names_jp.json','w',encoding='utf8'),ensure_ascii=False)
    S={(a,c) for a,b,c,d in P};G={(b,d) for a,b,c,d in P}
    print(len(P),len(S),len(G))
    # 가나 안에 'う'가 애매한 것
    b=open('romfs/FILES/SCES01.NB8','rb').read()
    e=(len(recs(b)))*114
    for m in re.finditer(rb'(?:[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}',b[e:]):
        try:t=m.group().decode('cp932')
        except:continue
        print(hex(e+m.start()),t,end=' ')
