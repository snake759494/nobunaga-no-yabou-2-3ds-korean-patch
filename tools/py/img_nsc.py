import sys;sys.path.insert(0,'scripts')
import store,txt,numpy as np,cv2
from PIL import Image
T='''9 200,15,40=대장/g 24,50,40,v=공세 375,50,40,v=수세 200,36=병력 200,52=사기 200,67=부대 200,83=군량 68,163,12=월 98,163,12=일 52,231=전 97,231=통 142,231=지 186,231=정
12 271,34,44=방향/b 271,57,84=진형선택/b 302,136,16=무/n 237,164,26=공격 237,183,26=방어 237,203,26=이동 55,182=유리 55,202=불리
13 273,57,84=진형선택/b 302,136,16=무/n 237,164,26=공격 237,183,26=방어 237,203,26=이동 55,182=유리 55,202=불리
15 180,70,42=위신/B 272,70,42=영지/B 180,94,42=성/B 272,94,42=무장/B 180,116,42=병사/B
17 134,62=다이묘 134,80=성주 302,55=위신 302,73=우호 62,111=금전 149,111=군량 62,131=병사 149,131=부상 62,151=군마 149,151=철포 70,171,46=방어도 238,111=무장 305,111,40=미행동 238,131=재성 309,131=외출
18 103,19,108=군단_유닛/g 178,69,46=이동력 266,69,46=전무장 171,89=군량 266,89,46=병사수 63,157=수송 63,177=금전 147,177=병사 63,197=군마 147,197=철포
19 103,19,108=개발_유닛/g 186,69,62=작업기간 178,89,46=소속성
20 103,18,108=건설_유닛/g 186,70,62=작업기간 178,88,46=소속성
21 164,42=본거 164,60=직책 164,78=관위 75,108=위신 155,108=우호 239,108=혼인 302,108=동맹 82,126=영지 144,126=성 216,126=무장 289,126=조정 99,144,46=병사수 223,144=대포 288,144=철선
22 164,42=본거 187,71,76=종합위신치 121,112=지배 207,112=본성 278,112=지성 121,129=명성 121,147=직책 121,165=관위 105,183,62=혼인동맹 105,200,62=교토지배 105,217,62=조정칙서
23 164,56=거성 164,74=관위 66,103=충성 136,103=훈공 205,103=출사 256,103,16=년 290,103=나이 342,103,16=세 67,127=정치 67,145=전투 67,163=통솔 67,181=지모 71,209=명령 71,226=행동 158,226=보병 208,226=기마 262,226=철포 314,226=수군
24 164,56=거성 164,74=관위 66,103=충성 136,103=훈공 205,103=출사 256,103,16=년 290,103=나이 342,103,16=세
25 172,51=명칭 172,73=종류 172,91=등급 172,109=소유 101,153=능력 221,153=직업 101,171=병과 221,171=특기
26 176,47=명칭 176,69=생년 176,87=부친 176,105=남편
27 59,35=성주 222,35,46=방어도 321,35,16=망루/s 75,54=무장 147,54=재성 217,54=외출 294,54,40=미행동 117,80=금전 161,80=군량 205,80=군마 249,80=철포 293,80=병사 336,80=부상 80,98=보유 69,116,54=다음달 69,133,54=예상수입 69,150,54=예상지출 69,168,54=연간수지 69,184,54=연간수입 69,200,54=연간지출
28 263,41,46=폭설률 92,61=본성 92,79=특산 169,134=군량 227,134=군마 283,134=철포 114,154=유통 114,174=증가 114,194=시세
29 149,99,16=정 197,99,16=전 247,99,16=통 294,99,16=지 149,121,16=보 197,121,16=기 247,121,16=철 295,121,16=수
30 180,71,42=위신/B 273,71,42=영지/B 180,94,42=성/B 273,94,42=무장/B
32 160,19=이름 159,37=독음 160,55=연대 160,73=친부모 54,99,16=정 100,99,16=전 147,99,16=통 193,99,16=지 238,99,16=보 269,99,16=기 301,99,16=철 332,99,16=수
35 160,19=이름 160,37=출생 223,37,16=년 160,55=수명 214,56,16=세 160,73=친부모 54,99,16=정 100,99,16=전 147,99,16=통 193,99,16=지 238,99,16=보 269,99,16=기 301,99,16=철 332,99,16=수'''
BLUE=[(250,253,255),(190,225,255),(90,150,225)]; GOLD=[(255,250,220),(255,225,140),(215,150,40)]
WL=400
def erase(a,box,M=None):
    """글자 상자 안을 좌우 색으로 메운다"""
    x0,y0,x1,y1=box; a=a.astype(float); w=x1-x0
    L=a[y0:y1,max(0,x0-3):x0].mean(1) if x0>2 else a[y0:y1,x1:x1+3].mean(1)
    R=a[y0:y1,x1:x1+3].mean(1) if x1+3<=WL else L; t=np.linspace(0,1,w)[None,:,None]
    a[y0:y1,x0:x1]=L[:,None]*(1-t)+R[:,None]*t
    return a
def snap(a,cx,cy,w,hh):
    """밝은 글자 픽셀로 실제 상자를 찾는다"""
    x0,y0,x1,y1=max(0,cx-w//2-5),max(0,cy-hh),min(WL,cx+w//2+6),cy+hh+1
    s=a[y0:y1,x0:x1,:3].astype(float); l=s.max(2); d=cv2.dilate(255-l.astype(np.uint8),np.ones((3,3)))
    m=(l>125)&(d>165)    # 밝으면서 바로 옆에 검은 테두리
    for y in range(len(m)):
        if (l[y]>120).mean()>.8: m[y]=False
    ys,xs=np.where(m)
    if len(xs)<8: return None
    col=np.median(s[m&(l>=np.percentile(l[m],75))],0)
    return x0+xs.min(),y0+ys.min(),x0+xs.max()+1,y0+ys.max()+1,col
def side(a):
    """공세·수세 자리: 위아래 색을 잇고 아래쪽 무늬 결을 얹어 배경을 되살린다"""
    g=lambda q,k:cv2.GaussianBlur(q,(0,0),k)
    for x0,x1 in((9,47),(354,392)):
        y0,y1=19,88; n=y1-y0; p=a[y1:y1+20,x0:x1,:3].copy(); h=p-g(p,4); h=np.concatenate([h[::-1],h]*3)[-n:]
        T,B=g(a[y0-3:y0,x0:x1,:3].mean(0,keepdims=True),6),g(a[y1:y1+4,x0:x1,:3].mean(0,keepdims=True),6)
        T=np.minimum(T,75); t=np.linspace(0,1,n)[:,None,None]
        a[y0:y1,x0:x1,:3]=np.clip(T*(1-t)+B*t+h*(.5+.5*t),0,255)
def run(f=None):
    global WL
    f=f or store.F('nsc')
    for l in T.split('\n'):
        p=l.split(); i=int(p[0]); WL=320 if i in(12,13) else 400; im=f.get(i); a=np.array(im); src=a.copy(); dr=[]
        for q in p[1:]:
            pos,t=q.split('='); t,_,st=t.replace('_',' ').partition('/'); P=pos.split(','); cx,cy=int(P[0]),int(P[1]); w=int(P[2]) if len(P)>2 else 31; v='v' in P
            if v: b=(cx-20,cy-32,cx+20,cy+36,src[cy-30:cy+30,cx-18:cx+18,:3].reshape(-1,3).astype(int)[0])
            else: b=snap(src,cx,cy,w,12 if st in('b','g','B') else 8)
            if b is None: print('못 찾음',i,q); continue
            x0,y0,x1,y1,col=b; m=2
            e=(max(0,x0-m),max(0,y0-m),min(a.shape[1],x1+m),min(a.shape[0],y1+m))
            if v: continue
            if i==27 and len(t)>=3 and y0>105 and w==54: x0,x1=42,95; b=(x0,y0,x1,y1,col); e=(x0-1,e[1],x1,e[3])
            if i==26 and y0>80: x0,x1=162,191; b=(x0,y0,x1,y1,col); e=(x0-1,e[1],x1+2,e[3])
            if i==9: x0,x1=cx-w//2,cx+w//2+1; b=(x0,y0,x1,y1,col)
            a=erase(a,e)
            dr.append((b,t,st,v,w,cy))
        if i==9: side(a)
        im=Image.fromarray(a.round().astype('uint8'),'RGBA')
        for (x0,y0,x1,y1,col),t,st,v,w,q0 in dr:
            if st in('b','g','B'): r=txt.fit(t,max(w,x1-x0+4),max(18,min(22,y1-y0+2)),fill=BLUE if st=='B' else GOLD if st=='g' else (255,255,255),line=(10,20,60) if st=='B' else (0,0,0))
            elif st=='s': r=txt.render(t,8,stroke=.9,fill=tuple(col),font='tools/galmuri/Galmuri7.ttf')
            elif st=='n': r=txt.render(t,13,16,stroke=0,fill=(130,130,130),font=txt.NB)
            else:   # 원본 글자의 잉크 높이·폭에 맞춘다
                r=txt.fit(t,max(x1-x0+2,16 if len(t)==1 else 26),15,ref='철영',hs=1.06,stroke=.9,fill=tuple(col),font=txt.NB); cc=min(max((y0+y1)/2,q0-1),q0+1); y0=round(cc-7.5); y1=y0+15
                if i==9 and q0<200: r=txt.fit(t,26 if len(t)>1 else 11,13 if len(t)>1 else 12,ref='철영',hs=1.06,stroke=.9,fill=tuple(col),font=txt.NB)
            one=len(t)<(x1-x0)/14
            x=x0+(x1-x0-r.width)//2 if st or v or one or i in(9,10,11,27) else x0-1
            txt.over(im,r,x,y0+(y1-y0-r.height)//2)
        if i==9:
            for t,x,y,k in(('공',26,35,0),('세',32,69,0),('수',377,37,1),('세',372,72,1)):
                r=txt.fit(t,32,31,ref=t,stroke=1.2,fill=[(125,155,245),(60,95,215),(30,45,130)] if k else [(245,110,120),(205,45,60),(115,20,35)],line=(15,8,12)); txt.over(im,r,x-r.width//2,y-r.height//2)
        f.put(i,im)
        if i==9:
            base=np.array(im)
            for k in(10,11):   # 같은 글자, 가운데 마름모만 다르다
                o=np.array(f.get(k)); o2=np.array(f.get(9)); n=o.copy(); ch=(base!=src).any(2); n[ch]=base[ch]; f.put(k,Image.fromarray(n))
    return f
if __name__=='__main__':
    f=run(); f.save()
    for i in range(36): f.get(i).crop((0,0,400,256)).save(f'_view/k{i:02d}.png')
