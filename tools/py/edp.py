import sys,time;sys.argv=['x'];
exec(open('scripts/rp.py',encoding='utf8').read().split('for c in')[0])
from PIL import Image
import numpy as np
P='D:/3ds/노부나가의야망2/_work/_view/'
def shot(n): r.save_screenshot(P+n); time.sleep(.3); return np.array(Image.open(P+n).convert('RGB')).astype(int)
hold(('x',)); time.sleep(1); hold(('a',)); time.sleep(6); hold(('a',)); time.sleep(5)
ref=shot('e.png')[2:20,100:380]; i=0
while i<60:
    m=shot('e.png')
    if abs(m[2:20,100:380]-ref).mean()>12:
        time.sleep(1.5); m=shot('e.png')
        if abs(m[2:20,100:380]-ref).mean()>12: break
    hold(('a',)); time.sleep(2); i+=1
print(i)
for k in range(24): shot(f'c{k}.png'); time.sleep(4)
