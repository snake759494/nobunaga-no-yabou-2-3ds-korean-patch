"""모든 텍스처를 펼쳐 본다: allimg.py 파일 출력 열수 배율 [시작 끝]"""
import sys,os,struct;sys.path.insert(0,'scripts')
import g1t,dumpg,numpy as np
from PIL import Image,ImageDraw
def load(p):
    b=open(p,'rb').read(); i=0; L=[]
    while (i:=b.find(b'GT1G',i))>=0:
        z=struct.unpack_from('<I',b,i+8)[0]
        for t in g1t.load(b[i:i+z] if p.endswith('.bin') else b[i:]):
            L.append(Image.fromarray(np.ascontiguousarray(dumpg.dec(b[i:i+z] if p.endswith('.bin') else b[i:],t)[::-1]).astype('uint8'),'RGBA'))
        i+=4
    return L
def sheet(L,cols,sc,bg=(70,40,90)):
    W=int(max(m.width for m in L)*sc)+4; H=int(max(m.height for m in L)*sc)+12; S=Image.new('RGB',(W*cols,H*(-(-len(L)//cols))),bg); d=ImageDraw.Draw(S)
    for k,m in enumerate(L):
        m=m.resize((max(1,int(m.width*sc)),max(1,int(m.height*sc))),Image.BOX if sc<1 else Image.NEAREST); x,y=k%cols*W,k//cols*H; S.paste(m,(x,y+10),m); d.text((x,y),str(k),fill='yellow')
    return S
if __name__=='__main__':
    L=load(sys.argv[1]); a,b=(int(x) for x in sys.argv[5:7]) if len(sys.argv)>5 else (0,9999); sheet(L[a:b],int(sys.argv[3]),float(sys.argv[4])).save('_view/'+sys.argv[2]+'.png')
