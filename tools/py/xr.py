import sys,struct
c=open('code_dec.bin','rb').read() if __import__('os').path.exists('code_dec.bin') else None
import glob
if c is None: c=open(glob.glob('**/code_dec.bin',recursive=True)[0],'rb').read()
for t in sys.argv[1:]:
    t=int(t,16)
    print(hex(t),[hex(i+0x100000) for i in range(0,0x300000,4) if (lambda w:(w>>24)&15 in(10,11) and (w>>28)!=15 and ((((w&0xffffff)^0x800000)-0x800000)*4+i+0x100008)==t)(struct.unpack_from('<I',c,i)[0])])
