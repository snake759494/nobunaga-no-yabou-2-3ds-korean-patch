import sys;sys.path.insert(0,'scripts')
import numpy as np,tex,ko
from PIL import Image,ImageDraw,ImageFont
TTF='../NanumSquareNeo-bRg.ttf';SZ=13.5;GM=0.8;DY=12.2
TOP,BOT=1.0,13.0   # 잉크가 들어갈 세로 범위(행 13은 비워 아래 잘림을 막는다)
_M=None
def metric(ttf,S=16):
    global _M
    if _M is None:
        ft=ImageFont.truetype(ttf,100*S//4); L=[ft.getbbox(c,anchor='ls') for c in ko.HANGUL]
        t=np.percentile([b[1] for b in L],3); d=np.percentile([b[3] for b in L],97); _M=(t/(100*S//4),d/(100*S//4))
    return _M
def glyph(ch,ttf=TTF,w=14,gm=GM,S=16):
    t,d=metric(ttf); sz=(BOT-TOP)/(d-t); by=TOP-t*sz
    ft=ImageFont.truetype(ttf,int(round(sz*S))); im=Image.new('L',(w*S,18*S)); ImageDraw.Draw(im).text((w*S/2,(by+2)*S),ch,font=ft,fill=255,anchor='ms')
    x0,y0,x1,y1=im.getbbox(); lo,hi=(TOP+2)*S,(BOT+2)*S
    if y0<lo or y1>hi:   # 넘치는 글자는 세로로 눌러 담는다
        n0,n1=max(y0,lo),min(y1,hi); g=im.crop((0,y0,w*S,y1)).resize((w*S,int(n1-n0)),Image.LANCZOS); im=Image.new('L',im.size); im.paste(g,(0,int(n0)))
    a=np.asarray(im.crop((0,2*S,w*S,16*S)).resize((w,14),Image.BOX)).astype(float)/255
    return (a**gm*255).round().astype(np.uint8)
def build(out):
    b=bytearray(open('romfs/UI/font.g1t','rb').read()); o=len(b)-524288
    im=tex.decode(bytes(b[o:]),1024,1024,11)[::-1].copy()
    g,_=ko.glyphs()
    for c,v in g.items():
        r,k=divmod(v+0xa0,73); im[r*14:r*14+14,k*14:k*14+14,3]=glyph(c)
    b[o:]=tex.encode(im[::-1],11); open(out,'wb').write(b)
    return im
if __name__=='__main__':
    im=build(sys.argv[1]); Image.fromarray(im[...,3]).crop((0,0,500,200)).resize((1000,400)).save('_view/font.png')
    Image.fromarray(im[...,3]).crop((0,600,500,800)).resize((1000,400)).save('_view/font2.png')
