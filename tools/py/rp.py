import sys, time, struct
sys.path.insert(0, 'scripts'); sys.path.insert(0, 'tools/azahar/azahar-windows-msvc-2127.0.1/scripting')
from AzaharRPC import AzaharRPC
import emu
r = AzaharRPC(timeout=3)
h = emu.find_main()
def hold(btns=(), cp=None, t=0.2, touch=None):
    r.set_input(buttons=btns, circle_pad=cp, touch=touch); time.sleep(t); r.set_input(); time.sleep(0.1)
for c in sys.argv[1:]:
    if c.startswith('w'): time.sleep(float(c[1:]))
    elif c.startswith('s:'): r.save_screenshot('D:/3ds/노부나가의야망2/_work/_view/' + c[2:] + '.png')
    elif c.startswith('save'): print('save', r.save_state(int(c[4:]))); time.sleep(2)
    elif c.startswith('load'): print('load', r.load_state(int(c[4:]))); time.sleep(4); r = AzaharRPC(timeout=3)
    elif c.startswith('cp:'):  # cp:x,y,t
        x, y, t = c[3:].split(','); hold(cp=(int(x), int(y)), t=float(t))
    elif c.startswith('t:'):
        x, y = map(int, c[2:].split(',')); hold(touch=(x, y), t=0.2)
    else:  # buttons joined by + with optional ~t
        b, _, t = c.partition('~'); hold(btns=tuple(b.split('+')), t=float(t or 0.15))
