import sys
from PIL import Image
n=sys.argv[1:]; ims=[Image.open(f'_view/{x}.png').convert('RGB') for x in n]
w,h=ims[0].size; c=min(4,len(ims)); o=Image.new('RGB',(w*c,h*((len(ims)+c-1)//c)))
for i,m in enumerate(ims): o.paste(m,(i%c*w,i//c*h))
o.save('_view/s.png')
