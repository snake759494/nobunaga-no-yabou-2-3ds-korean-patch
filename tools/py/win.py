import ctypes,subprocess
from ctypes import wintypes as w
u=ctypes.windll.user32
def txt(h):
    b=ctypes.create_unicode_buffer(400);u.GetWindowTextW(h,b,400);return b.value
P=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
o=subprocess.run('tasklist /fi "imagename eq azahar.exe" /fo csv /nh',shell=True,capture_output=True).stdout.decode('cp949')
pid=int(o.split('","')[1])
def f(h,l):
    p=w.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(p))
    if p.value==pid and u.IsWindowVisible(h): print(h,repr(txt(h)))
    return True
u.EnumWindows(P(f),0)
