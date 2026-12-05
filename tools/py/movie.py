"""오프닝 동영상에 자막만 얹는다(재압축 없음)"""
import sys,os,numpy as np;sys.path.insert(0,'scripts')
import mofx,mobix
from PIL import Image,ImageDraw,ImageFont
P='romfs/Movie/Nob_Theme_even.moflex'
SUB=[(112,424,'시부사와 코우 프로듀스 작품'),(452,740,'역사 시뮬레이션 게임'),(938,1400,'노부나가의 야망')]
FT=ImageFont.truetype('../NanumSquareNeo-dEb.ttf',15)
def overlay(t):
    im=Image.new('RGBA',(400,240)); d=ImageDraw.Draw(im); w=d.textlength(t,font=FT)
    d.text(((400-w)/2,213),t,font=FT,fill=(255,255,255,255),stroke_width=2,stroke_fill=(0,0,0,255))
    o=np.array(im).astype(float); a=o[...,3]; g=o[...,0]; A=np.zeros((3,240,400),np.uint8); V=np.zeros_like(A)
    A[0]=a; V[0]=np.round(16+219*g/255); c=a.reshape(120,2,200,2).mean((1,3)); A[1:,:120,:200]=c; V[1:,:120,:200]=128
    return A,V
def run():
    it=list(mofx.frames(open(P,'rb').read())); c=mobix.Codec(0.4); n=0; C={}; a0=a1=0
    for i in it:
        if i[0]!='frame' or i[1]!=0: continue
        m=n//2*2; t=next((t for s,e,t in SUB if s<=m<e),None)
        if t and t not in C: C[t]=overlay(t)
        b=c.run(i[3],*(C[t] if t else (None,None))); a0+=len(i[3]); a1+=len(b); i[3]=b; n+=1
    o='_out/'+P; os.makedirs(os.path.dirname(o),exist_ok=True); open(o,'wb').write(mofx.build(it)); print('동영상',n,a0,a1)
if __name__=='__main__': run()
