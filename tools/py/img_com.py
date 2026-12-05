import sys;sys.path.insert(0,'scripts')
import store,txt,numpy as np,cv2,img_nsc
from PIL import Image
# 번호 행범위 글자(정렬 c가운데 l왼쪽)
ROWS={34:[(52,71,'예'),(72,92,'아니요')],80:[(0,20,'이어서 하기'),(20,40,'처음부터'),(40,60,'신무장·신가보 등록'),(60,80,'튜토리얼'),(80,100,'옵션'),(100,121,'전국통신')],
81:[(0,20,'일반 플레이 모드'),(20,40,'쇼트 플레이 모드'),(40,60,'신다이묘 플레이 모드')],
169:[(0,20,'무장FILE: 노부나가의 야망'),(20,40,'무장FILE: 기타'),(40,60,'역사 이벤트')],
170:[(0,20,'신무장 등록'),(20,40,'신무장 변경'),(40,60,'신무장 삭제'),(60,80,'신가보 등록'),(80,100,'신가보 변경'),(100,121,'신가보 삭제')],
171:[(0,20,'가상 스타트'),(20,40,'모반 스타트'),(40,60,'후계 스타트')]}
ROWS[35]=ROWS[36]=ROWS[34]
TIT={100:'게임 메뉴',101:'시나리오 선택',102:'세력 선택',103:'환경 설정',160:'무장FILE',161:'역사 이벤트',162:'용어집',163:'신무장·신가보',164:'신다이묘 플레이',165:'쇼트 플레이',166:'가상 스타트',167:'모반 스타트',168:'후계 스타트',178:'튜토리얼'}
def style(a):
    """원본 글자의 세로 색 흐름과 테두리 색"""
    op=a[...,3]>200; l=a[...,:3].max(2); ys=np.where(op.any(1))[0]; f=[]
    for q in np.array_split(ys,3):
        m=op[q]; th=np.percentile(l[q][m],80); f.append(np.median(a[q][m&(l[q]>=th)][:,:3],0))
    d=a[op&(l<=np.percentile(l[op],15))][:,:3]
    return f,np.median(d,0)
def bb(a):
    m=a[...,3]>60; y=np.where(m.any(1))[0]; x=np.where(m.any(0))[0]; return x[0],y[0],x[-1]+1,y[-1]+1
BOX='농업 상업 건설 등용 외교 삼단 포락 기돌 기철 닌자 다인 검호 승려'.split()
def badge(im,x,y,t):
    """35x20 딱지: 글자만 바꾼다"""
    a=np.array(im); b=a[y+2:y+17,x+2:x+32]; l=b[...,:3].astype(int).sum(2); bg=np.median(b[l<=np.percentile(l,45)],0) ; fg=np.median(b[l>=np.percentile(l,97)],0)
    b[:]=bg; im.paste(Image.fromarray(a)); r=txt.render(t,14,30,stroke=.5,font='../NanumSquareNeo-cBd.ttf',fill=tuple(fg[:3]),line=tuple(bg[:3]*.5))
    txt.over(im,r,x+17-r.width//2,y+10-r.height//2)
def rows(f,D,st=1.0,hs=1.12,wx=1):
    """원본 줄마다 잉크 상자를 재어 같은 높이·중심으로 그린다"""
    for i,R in D.items():
        im=f.get(i); a=np.array(im); B=[bb(a[y0:y1]) for y0,y1,t in R]; H=max(b[3]-b[1] for b in B)
        for (y0,y1,t),(x0,u,x1,v) in zip(R,B):
            fl,ln=style(a[y0+u:y0+v,x0:x1]); im.paste((0,0,0,0),(0,y0,im.width,y1)); h=H if H<26 else v-u
            r=txt.fit(t,round((x1-x0)*wx),h,hs=hs,stroke=st,fill=fl,line=tuple(ln)); txt.over(im,r,round((x0+x1-r.width)/2),y0+round((u+v-r.height)/2) if H>=26 else min(y0+round((u+v-r.height)/2),im.height-r.height))
        f.put(i,im)
def titles(f,D):
    for i,t in D.items():
        im=f.get(i); a=np.array(im); x0,u,x1,v=bb(a); fl,ln=style(a); im.paste((0,0,0,0),(0,0)+im.size)
        r=txt.fit(t,x1-x0,v-u,fill=fl,line=tuple(ln)); txt.over(im,r,x0,round((u+v-r.height)/2)); f.put(i,im)
def glow(f,i,L,fill,c1,c2):
    """L: (y0,y1,글자) 원본 빛 번짐까지 포함한 상자에 맞춘다"""
    im=f.get(i); o=np.array(im); im.paste((0,0,0,0),(0,0)+im.size)
    for y0,y1,t in L:
        x0,u,x1,v=bb(o[y0:y1]); u+=y0; v+=y0; G=(v-u)*2; c=None
        C=Image.new('RGBA',(int(G*(len(t)+2)),G*2))
        for st,k in((6,c1),(3.4,c2),(0,None)):
            r=txt.render(t,G*.8,stroke=st,fill=k or fill,line=k or (0,0,0),sp=2)
            if st==6: q=np.pad(np.array(r),((6,6),(6,6),(0,0))); q[...,:3]=k; q[...,3]=cv2.GaussianBlur(q[...,3],(0,0),2); r=Image.fromarray(q)
            txt.over(C,r,(C.width-r.width)//2,(C.height-r.height)//2)
        C=C.crop(bb(np.array(C))); h=v-u; w=min(x1-x0,round(C.width*h/C.height*1.15)); p=C.convert('RGBa').resize((w,h),Image.LANCZOS).convert('RGBA')
        txt.over(im,p,round((x0+x1-w)/2),u)
    f.put(i,im)
def run():
    f=store.F('common'); rows(f,ROWS); titles(f,TIT)
    def new(i,x,y,w,t,sz,**k):
        im=f.get(i); r=txt.render(t,sz,w,**k); im.paste((0,0,0,0),(0,0)+im.size); txt.over(im,r,x-r.width//2,y-r.height//2); f.put(i,im)
    G=[(255,250,200),(250,200,60),(190,120,10)]
    glow(f,62,[(0,64,'승리')],G,(255,255,255),(60,25,5))
    glow(f,73,[(0,27,'START 버튼을 누르거나'),(27,64,'아래 화면을 터치하세요')],(255,255,255),(230,70,30),(130,20,10))
    glow(f,129,[(0,64,'공세')],[(255,120,120),(230,30,40),(150,10,20)],(255,255,255),(255,240,240))
    glow(f,130,[(0,64,'수세')],[(120,150,255),(40,70,230),(10,20,140)],(255,255,255),(240,240,255))
    im=f.get(179); x0,y0,x1,y1=bb(np.array(im)); im.paste((0,0,0,0),(0,0)+im.size); r=txt.fit('끝',x1-x0,y1-y0,ref='끝',stroke=2.5); txt.over(im,r,(x0+x1-r.width)//2,y0); f.put(179,im)
    im=f.get(71); im.paste((215,190,130,255),(76,21,89,34)); r=txt.render('완',12.5,13,font=txt.NB,stroke=0,fill=(70,45,10)); txt.over(im,r,82-r.width//2+1,27-r.height//2+1); f.put(71,im)
    for i in(43,44):
        im=f.get(i)
        for k in range(3): badge(im,k*35,0,BOX[k])
        f.put(i,im)
    P=[(0,0),(40,0),(80,0),(120,0),(160,0),(200,0),(240,0),(0,20),(40,20),(80,20),(120,20),(160,20),(200,20)]
    for i,rg in((116,range(0,5)),(117,range(5,9)),(118,range(9,13)),(119,range(13))):
        im=f.get(i)
        for k in rg: badge(im,*P[k],BOX[k])
        f.put(i,im)
    for i in(123,124):
        im=f.get(i); a=np.array(im); b=a[3:22,203:222]; s=b[...,:3].max(2); fg=(255,255,255) if i==123 else (110,110,110)
        c=a[3:22,178:197]; b[:]=np.median(c[c[...,:3].min(2)>90],0); im=Image.fromarray(a); r=txt.render('무',15,18,font=txt.NB,fill=fg,line=(0,0,0)); txt.over(im,r,212-r.width//2,12-r.height//2); f.put(i,im)
    im=f.get(134); a=np.array(im)
    for x0,y0,x1,y1,t in((279,0,322,12,'미행동'),(30,38,49,60,'혼'),(50,38,69,60,'도')):
        fg=np.median(a[y0:y1,x0:x1][(a[y0:y1,x0:x1,:3].max(2)>200)&(a[y0:y1,x0:x1,3]>200)],0)[:3]
        im.paste((0,0,0,0),(x0,y0,x1,y1)); r=txt.render(t,12.5,x1-x0-2,font=txt.NB,fill=tuple(fg)); txt.over(im,r,(x0+x1-r.width)//2,(y0+y1-r.height)//2)
    f.put(134,im)
    season(f); troops(f)
    img_nsc.T='''176 164,56=거성 164,74=관위 66,103=충성 136,103=훈공 205,103=출사 256,103,16=년 290,103=나이 342,103,16=세 54,130,16=정 100,130,16=전 147,130,16=통 193,130,16=지 238,130,16=보 269,130,16=기 301,130,16=철 332,130,16=수
177 180,71,42=위신/B 273,71,42=영지/B 180,94,42=성/B 273,94,42=무장/B'''
    img_nsc.run(f)
    return f
def season(f):
    for i,t,x,c in((51,'봄',50,(190,60,170)),(52,'여름',47,(40,50,170)),(53,'가을',47,(90,85,10)),(54,'겨울',50,(25,50,70))):
        im=f.get(i); a=np.array(im); m=np.zeros(a.shape[:2],np.uint8); q=a[0:44,x-20:x+23,:3]; m[0:44,x-20:x+23]=q.min(2)>215
        m=cv2.dilate(m,np.ones((5,5))); rgb=cv2.inpaint(np.ascontiguousarray(a[...,:3]),m,4,cv2.INPAINT_TELEA); a[...,:3]=rgb
        im=Image.fromarray(a)
        for st in(2.6,1.2):
            r=txt.render(t,34 if len(t)==1 else 27,60,stroke=st,line=c)
            if st>2: q=np.array(r); q[...,3]=q[...,3]//2; r=Image.fromarray(q)
            txt.over(im,r,x-r.width//2,21-r.height//2)
        b=np.array(im); b[...,3]=np.where(b[...,3]>0,b[...,3],0); f.put(i,Image.fromarray(b))
def troops(f):
    im=f.get(108); a=np.array(im)
    for (x0,y0,x1,y1),(u0,v0,u1,v1),t in(((10,50,60,76),(0,160,50,182),'보병'),((92,50,142,76),(50,160,98,182),'기마'),((10,132,60,158),(0,190,50,214),'철포'),((92,132,142,158),(50,190,99,214),'기철')):
        s=a[y0:y1,x0:x1]; w=(s[...,:3].min(2)>225)&(s[...,3]>250); ys,xs=np.where(w); s2=a[v0:v1,u0:u1]; y=(s2[...,0]>225)&(s2[...,1]>225)&(s2[...,2]<60); yy,xx=np.where(y)
        cx,cy=x0+(xs.min()+xs.max())//2,y0+ys.max()-8; dx=u0+(xx.min()+xx.max())//2-cx; dy=v0+yy.max()-8-cy; print(t,cx,cy,dx,dy)
        im.paste((0,0,0,0),(x0,cy-6,x1,y1)); r=txt.fit(t,41,20); im2=im.copy(); txt.over(im2,r,cx-r.width//2,cy-r.height//2)
        im=im2; im.paste((0,0,0,0),(u0,v0,u1,v1)); r=txt.fit(t,41,20,fill=(255,255,0)); txt.over(im,r,cx+dx-r.width//2,cy+dy-r.height//2)
    f.put(108,im)
ED={6:[(0,24,'디렉터')],7:[(0,24,'리드 플래너')],8:[(0,24,'리드 프로그래머')],9:[(0,24,'CG 디렉터')],10:[(0,25,'사운드 디렉터')],11:[(0,24,'프로듀서')],12:[(0,24,'제너럴 프로듀서'),(25,62,'시부사와 코우')],
13:[(0,27,'플래너'),(144,168,'프로그래머'),(371,393,'CG'),(738,763,'CG 제작 관리'),(889,913,'음악')],
14:[(0,29,'소프트웨어 매뉴얼'),(145,169,'홍보'),(336,359,'디자인'),(505,530,'협력'),(532,565,'폰트웍스 주식회사'),(565,597,'주식회사 쇼와서체'),(597,630,'합동회사 레인보 오브 조이')]}
STAFF={6:[(25,62,'고야마 히로유키')],7:[(25,63,'나카야마 시게키')],8:[(25,62,'우치노 준이치')],9:[(25,62,'사나다 다카시')],10:[(26,62,'마쓰무라 유키')],11:[(25,63,'오가사와라 겐이치')],
13:[(y,y+35,t) for y,t in zip((30,70,171,210,250,395,435,475,515,555,626,665,764,914),'오쿠야마 다카유키,에노모토 준,야마토 하지메,미네 히사야,히로카와 소시,간노 시오리,스즈키 와타루,노구치 히데키,오카무라 사키,오치 에미,이케자와 조지,가메이 료타,마쓰나미 미키오,야마시타 고스케'.split(','))],
14:[(y,y+35,t) for y,t in zip((30,171,211,361,401),'가토 마사히로,노무라 에이스케,도키토모 마리,가와바타 히데노부,이소자키 마사시'.split(','))]}   # 한자 이름의 통상 읽기
TU={7:[(0,20,'어느새 통신'),(20,40,'엇갈림 통신'),(40,60,'다운로드 구입')],8:[(0,20,'어느새 통신 등록'),(20,40,'어느새 통신 정지')],9:[(0,20,'배포 무장 선택'),(20,40,'수신 무장 선택'),(40,60,'배포 가보 선택'),(60,82,'수신 가보 선택')]}
def more():
    e=store.F('ed')
    for i,R in ED.items():
        for r in R: rows(e,{i:[r]},2.2)
    for i,R in STAFF.items():
        for r in R: rows(e,{i:[r]},2.2,wx=1.4)
    e.save()
    t=store.F('tusin'); rows(t,TU); titles(t,{10:'전국통신',11:'어느새 통신',12:'다운로드 구입',13:'엇갈림 통신'})
    G=[(255,255,210),(255,215,80),(250,150,20)]
    for i,s,f1,c in((4,'구입 완료',G,(70,20,0)),(5,'등록 중',G,(70,20,0)),(6,'수신 가능',[(240,255,255),(140,250,230),(40,190,180)],(0,40,60))):
        glow(t,i,[(0,64,s)],f1,tuple(min(255,v*2+20) for v in c),c)
    img_nsc.T="""0 160,19=이름 160,37=출생 223,37,16=년 160,55=수명 214,56,16=세 160,73=제작자 54,99,16=정 100,99,16=전 147,99,16=통 193,99,16=지 238,99,16=보 269,99,16=기 301,99,16=철 332,99,16=수
1 172,51=명칭 172,73=종류 172,91=등급 172,109=제작자 101,153=능력 221,153=직업 101,171=병과 221,171=특기"""
    img_nsc.run(t); t.save(); return e,t
if __name__=='__main__':
    e,t=more()
    for i in range(6,15): e.get(i).save(f'_view/e{i:02d}.png')
    for i in range(14): t.get(i).save(f'_view/t{i:02d}.png')
    f=run(); f.save()
    for i in [51,52,53,54,108]+list(ROWS)+list(TIT)+[43,44,62,73,116,117,118,119,123,124,129,130,134,176,177,179]: f.get(i).save(f'_view/k{i:03d}.png')
