"""원본과 한글판 비교: 바뀐 것/안 바뀐 것으로 나눠 시트로 만든다"""
import sys,os;sys.path.insert(0,'scripts')
import allimg,numpy as np
from PIL import Image,ImageDraw
def pack(items,W,out,bg=(70,40,90)):
    S=Image.new('RGB',(W,9000),bg); d=ImageDraw.Draw(S); x=y=h=0; pg=0
    for t,m in items:
        if x+m.width>W: x=0;y+=h+12;h=0
        S.paste(m,(x,y+10),m); d.text((x,y),t,fill='yellow'); x+=m.width+6; h=max(h,m.height)
    S=S.crop((0,0,W,y+h+12)); S.save(out); print(out,S.size)
def crop(m):
    b=m.getchannel('A').getbbox(); return (0,0,m.width,min(m.height,b[3]+2)) if b else (0,0,8,8)
if __name__=='__main__':
    n,ext=sys.argv[1],sys.argv[2]; p=f'romfs/N8/{n}.{ext}'; A=allimg.load(p); B=allimg.load('_out/'+p); same=[];ch=[]
    for i,(a,b) in enumerate(zip(A,B)):
        c=crop(a)
        if a.tobytes()==b.tobytes(): same.append((str(i),a.crop(c)))
        else:
            m=Image.new('RGBA',(a.width,(c[3])*2+2)); m.paste(a.crop(c),(0,0)); m.paste(b.crop(c),(0,c[3]+2)); w=max(a.getchannel('A').getbbox()[2],(b.getchannel('A').getbbox() or (0,0,0,0))[2]); ch.append((str(i),m.crop((0,0,w,m.height))))
    print(n,'같음',[t for t,_ in same]); 
    pack(same,1500,f'_view/{n}_s.png') if same else 0; pack(ch,1500,f'_view/{n}_c.png') if ch else 0
