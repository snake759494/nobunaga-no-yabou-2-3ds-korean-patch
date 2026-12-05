import re
d=open('code_dec.bin','rb').read(); b=open('_out/code.bin','rb').read()
for m in re.finditer(rb'(?<!\x1b)C[0-9]',b[0x2d8000:0x321000]):
    o=m.start()+0x2d8000
    if b[o-3:o+6]!=d[o-3:o+6]: print(hex(o),end=' ')
