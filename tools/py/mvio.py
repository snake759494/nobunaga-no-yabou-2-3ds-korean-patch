import subprocess, numpy as np
import os
FF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 'mobipeg', 'ffmpeg.exe')
W, H = 400, 240
def frames(path, step=1):
    p = subprocess.Popen([FF, '-v', 'error', '-i', path, '-map', '0:v', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    n = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        if n % step == 0: yield n, np.frombuffer(b, np.uint8).reshape(H, W, 3)
        n += 1
    p.wait()
