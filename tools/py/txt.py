import numpy as np
from PIL import Image,ImageDraw,ImageFont
S=6; HB='../SeoulHangangEB.ttf'; NB='../NanumSquareNeo-dEb.ttf'
def render(t,sz,maxw=None,font=HB,stroke=1.0,fill=(255,255,255),line=(0,0,0),sp=0,vert=False):
    """글자를 외곽선과 함께 그려 RGBA로 돌려준다(여백 포함)"""
    ft=ImageFont.truetype(font,int(sz*S)); st=int(stroke*S+.5); p=st+S
    if vert:
        cs=[ft.getbbox(c) for c in t]; W=int(max(b[2] for b in cs))+2*p; H=int((sz+sp)*S*len(t))+2*p
        pos=[((W-(b[2]+b[0]))//2,p+int((sz+sp)*S*i)+int((sz*S-(b[3]+b[1]))/2),c) for i,(b,c) in enumerate(zip(cs,t))]
    else:
        x=p;pos=[]
        for c in t: pos.append((x,p,c)); x+=ft.getlength(c)+sp*S
        W=int(x-sp*S)+p; H=int(sz*S*1.25)+2*p
    m=Image.new('L',(W,H)); o=Image.new('L',(W,H)); dm=ImageDraw.Draw(m); do=ImageDraw.Draw(o)
    for x,y,c in pos:
        dm.text((x,y),c,font=ft,fill=255)
        do.text((x,y),c,font=ft,fill=255,stroke_width=st) if st else None
    if not st: o=m
    bb=o.getbbox(); m=m.crop(bb); o=o.crop(bb); w,h=bb[2]-bb[0],bb[3]-bb[1]
    tw,th=-(-w//S),-(-h//S)
    if maxw and not vert and tw>maxw: tw=int(maxw)
    if maxw and vert and th>maxw: th=int(maxw)
    m=np.asarray(m.resize((tw,th),Image.BOX if w//S<=tw else Image.LANCZOS)).astype(float)/255; o=np.asarray(o.resize((tw,th),Image.BOX if w//S<=tw else Image.LANCZOS)).astype(float)/255
    o=np.maximum(m,o); f=np.array(fill,float);l=np.array(line,float)
    if f.ndim==2: f=np.stack([np.interp(np.linspace(0,1,th),np.linspace(0,1,len(f)),f[:,k]) for k in range(3)],1)[:,None]   # 세로 그라데이션
    r=m/np.maximum(o,1e-6); rgb=f*r[...,None]+l*(1-r[...,None])
    return Image.fromarray(np.dstack([rgb,o*255]).round().astype('uint8'),'RGBA')
def center(im,box,t,sz,clear=True,**k):
    """box(x0,y0,x1,y1) 안을 비우고 가운데에 그린다"""
    x0,y0,x1,y1=box
    if clear: im.paste((0,0,0,0),(x0,y0,x1,y1))
    r=render(t,sz,(y1-y0) if k.get('vert') else (x1-x0),**k)
    over(im,r,x0+(x1-x0-r.width)//2,y0+(y1-y0-r.height)//2)
def over(im,r,x,y):
    l=Image.new('RGBA',im.size); l.paste(r,(x,y)); im.alpha_composite(l) if im.getpixel((0,0)) is not None else 0
def fit(t,w,h,ref=None,font=HB,hs=1.12,**k):
    """원본 잉크 상자(w×h, 테두리 포함)에 맞춘 글자. 높이는 ref(기준 글자)로 맞추고 폭은 자간·가로 늘림으로 채운다"""
    ref=ref or '출렴활'; s=h*.95
    for _ in range(8):
        q=render(ref,s,font=font,**k).height
        if q>h: s-=.35*(q-h)
        elif q<h: s+=.35*(h-q)
        else: break
    while render(ref,s,font=font,**k).height>h: s-=.2
    r=render(t,s,font=font,**k)
    if r.width<w and len(t)>1:
        sp=min((w-r.width)/(len(t)-1),s*.09); r=render(t,s,font=font,sp=sp,**k)
    if r.width>w: r=render(t,s,w,font=font,**k)
    elif r.width<w and len(t)>1: r=r.resize((min(w,round(r.width*hs)),r.height),Image.LANCZOS)
    return r
