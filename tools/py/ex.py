"""명령 순회: python scripts/ex.py 슬롯 "0 1 2" …  → 각 경로(메뉴 번호들)를 저장상태에서 들어가 캡처. 끝의 a는 추가 결정"""
import sys,subprocess
from PIL import Image
sl=sys.argv[1]; P=sys.argv[2:]; R=[]
for k,p in enumerate(P):
    c=[f'load{sl}','a','w.9']
    for q in p.split():
        if q.isdigit(): c+=['down','w.25']*int(q)+['a','w1']
        else: c+=[q,'w1']
    R+=c+[f's:x{k}']
subprocess.check_call([sys.executable,'scripts/rp.py']+R,stdout=subprocess.DEVNULL)
S=Image.new('RGB',(1600,480*-(-len(P)//4)))
for k in range(len(P)): S.paste(Image.open(f'_view/x{k}.png').convert('RGB'),(k%4*400,k//4*480))
S.save('_view/s.png')
