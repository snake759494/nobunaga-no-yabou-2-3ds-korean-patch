import sys,glob
from PIL import Image,ImageDraw
def sheet(files,out,cols=4,cw=256):
    ims=[Image.open(f).convert('RGBA') for f in files]; cells=[]
    for f,i in zip(files,ims):
        s=min(1.0 if i.width<=cw else cw/i.width,99); i=i.resize((int(i.width*s),int(i.height*s)),3 if s<1 else 0); cells.append((f,i))
    rows=[cells[k:k+cols] for k in range(0,len(cells),cols)]
    H=sum(max(i.height for _,i in r)+12 for r in rows); S=Image.new('RGB',(cols*(cw+4),H),(90,60,120)); d=ImageDraw.Draw(S); y=0
    for r in rows:
        for c,(f,i) in enumerate(r):
            d.text((c*(cw+4),y),f[4:-4],fill='yellow'); S.paste(i,(c*(cw+4),y+12),i)
        y+=max(i.height for _,i in r)+12
    S.save(out); print(S.size)
if __name__=='__main__':
    sheet(sorted(sum((glob.glob(p) for p in sys.argv[2].split(',')),[])),sys.argv[1],int(sys.argv[3]) if len(sys.argv)>3 else 4,int(sys.argv[4]) if len(sys.argv)>4 else 256)
