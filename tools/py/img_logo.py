import sys,os,struct;sys.path.insert(0,'scripts')
import tex,txt,store,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
A='romfs/Layout/title_u.arc'
def logo_src():
    b=open(A,'rb').read(); return np.ascontiguousarray(np.rot90(tex.decode(b[0x200:],128,512,4),1)).astype('uint8')
def sub():
    """원본 로고는 그대로, 아래에 자막만"""
    L=Image.new('RGBA',(512,128)); r=txt.render('역사 시뮬레이션 게임  노부나가의 야망 2',13,262,font=txt.NB,stroke=1.6); txt.over(L,r,222-r.width//2,108); return L
def run():
    im=Image.fromarray(logo_src()); L=sub(); im.alpha_composite(L)
    b=bytearray(open(A,'rb').read()); e=tex.encode(np.ascontiguousarray(np.rot90(np.array(im),-1)),4); b[0x200:0x200+len(e)]=e
    os.makedirs('_out/romfs/Layout',exist_ok=True); open('_out/'+A,'wb').write(b); return im,L
def full(f,L):
    s=logo_src(); im=f.get(14); a=np.array(im); t=s[40:104,366:425]
    r=cv2.matchTemplate(a[...,:3],np.ascontiguousarray(t[...,:3]),cv2.TM_SQDIFF,mask=np.ascontiguousarray((t[...,3]>250).astype(np.uint8)*255)); _,_,p,_=cv2.minMaxLoc(r)
    txt.over(im,L,p[0]-366,p[1]-40); f.put(14,im); return im
def icon():
    for p in('exefs/icon.icn','romfs/Icon/IconEx.icn'):
        b=bytearray(open(p,'rb').read())
        for i in range(16):
            o=8+i*0x200
            for a,n in((o,0x80),(o+0x80,0x100)):
                t=bytes(b[a:a+n]).decode('utf-16le').split('\0')[0]
                if t: x='노부나가의 야망 2'.encode('utf-16le'); b[a:a+n]=x+bytes(n-len(x))
        os.makedirs(os.path.dirname('_out/'+p),exist_ok=True); open('_out/'+p,'wb').write(b)
