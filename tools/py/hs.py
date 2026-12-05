import sys;sys.path.insert(0,'scripts')
import ko
b=bytearray(0x400000)
try: ko.hook(b)
except AssertionError as e: print('A',e)
print(len(bytes(b[ko.HK-0x100000:]).split(b'\0'*32)[0]))
