"""Mobiclip(moflex) 비트스트림 변환기
원본의 예측 정보(모드·움직임 벡터)는 비트 그대로 두고, 자막이 닿거나 그 영향을 받는 블록의
잔차만 다시 계산한다. 나머지 화면은 재압축하지 않는다.
O = 원본 복원 화면, N = 새 복원 화면.
"""
import re, os, numpy as np
from numba import njit, int64, uint8, int32
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, '..', 'mv', 'src', 'mobiclip.c'), encoding='utf-8').read()
W, H = 400, 240


def tab(name):
    i = SRC.index(name); i = SRC.index('=', i); j = SRC.index('};', i)
    return [int(x, 0) for x in re.findall(r'0x[0-9A-Fa-f]+|\d+', SRC[i:j])]


def tab2(name):
    i = SRC.index(name); i = SRC.index('=', i); j = SRC.index('};', i)
    return [[int(x) for x in re.findall(r'\d+', r)] for r in re.findall(r'\{([^{}]+)\}', SRC[i:j])]


ZZ4 = np.array(tab('zigzag4x4_tab[]'), np.int64)
ZZ8 = np.array([0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
                35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63], np.int64)
Q4 = np.array(tab('quant4x4_tab[][16]')[:], np.int64)[-96:].reshape(6, 16)
Q8 = np.array(tab('quant8x8_tab[][64]')[:], np.int64)[-384:].reshape(6, 64)
B4 = np.array(tab('block4x4_coefficients_tab[]'), np.int64)
P4 = np.array(tab('pframe_block4x4_coefficients_tab[]'), np.int64)
B8 = np.array(tab('block8x8_coefficients_tab[]'), np.int64)
P8 = np.array(tab('pframe_block8x8_coefficients_tab[]'), np.int64)
RES = np.array(tab('run_residue[2][256]'), np.int64)[-512:].reshape(2, 256)
BITS0 = tab('bits0[]'); SYM = [tab('syms0[]'), tab('syms1[]')]


def inv(t):
    r = np.full(64, -1, np.int64)
    for i, v in enumerate(t): r[v] = i
    return r


assert sorted(B8) == list(range(64)) and sorted(P8) == list(range(64)) and sorted(B4) == list(range(16)) and sorted(P4) == list(range(16))
IB4, IP4, IB8, IP8 = inv(B4), inv(P4), inv(B8), inv(P8)
# 계수 VLC
DEC = np.zeros((2, 4096, 2), np.int64)          # (심볼, 길이)
ENC = np.zeros((2, 4096, 2), np.int64)          # (코드, 길이)
for t in range(2):
    code = 0
    for l, s in zip(BITS0, SYM[t]):
        c = code >> (32 - l)
        DEC[t, c << (12 - l):(c + 1) << (12 - l)] = (s, l)
        if ENC[t, s, 1] == 0 or l < ENC[t, s, 1]: ENC[t, s] = (c, l)
        code += 1 << (32 - l)
    assert code == 1 << 32
# 움직임 VLC (moflex = 1)
MVD = np.zeros((16, 64, 2), np.int64); MVE = np.zeros((16, 10, 2), np.int64)
_b = tab2('mv_bits[2][16][10]')[16:]; _s = tab2('mv_syms[2][16][10]')[16:]
for k in range(16):
    code = 0
    for l, s in zip(_b[k], _s[k]):
        c = code >> (32 - l); MVD[k, c << (6 - l):(c + 1) << (6 - l)] = (s, l); MVE[k, s] = (c, l); code += 1 << (32 - l)


def _inv4(r):
    a, b, c, d = r[0] + r[2], r[0] - r[2], r[1] + r[3] / 2, r[1] / 2 - r[3]
    return [a + c, b + d, b - d, a - c]


def _idctf(a, n):
    if n == 4: return _inv4(a)
    t = _inv4([a[0], a[2], a[4], a[6]])
    e = a[7] + a[1] - a[3] - a[3] / 2; f = a[7] - a[1] + a[5] + a[5] / 2; g = a[5] - a[3] - a[7] - a[7] / 2; h = a[5] + a[3] + a[1] + a[1] / 2
    x3, x2, x1, x0 = g + h / 4, e + f / 4, e / 4 - f, h - g / 4
    return [t[0] + x0, t[1] + x1, t[2] + x2, t[3] + x3, t[3] - x3, t[2] - x2, t[1] - x1, t[0] - x0]


def basis(n):
    B = np.zeros((n * n, n * n))
    for k in range(n * n):
        m = np.zeros((n, n)); m.flat[k] = 1
        m = np.array([_idctf(list(r), n) for r in m]).T
        B[k] = np.array([_idctf(list(r), n) for r in m]).ravel() / 64
    return B / (B ** 2).sum(1, keepdims=True)


F4, F8 = basis(4), basis(8)   # 정변환(픽셀 잔차 → 계수)

# ───── 비트 입출력. S: 상태 [0]=읽기 위치 [1]=moflex [2]=dct표 [3]=q ─────


@njit(cache=True)
def gb(d, S, n):
    v = 0; p = S[0]
    for i in range(n):
        v = v << 1 | (d[p >> 3] >> (7 - (p & 7)) & 1); p += 1
    S[0] = p
    return v


@njit(cache=True)
def pk(d, p, n):
    i = p >> 3
    v = np.int64(d[i]) << 24 | np.int64(d[i + 1]) << 16 | np.int64(d[i + 2]) << 8 | np.int64(d[i + 3])
    return v >> (32 - n - (p & 7)) & ((1 << n) - 1)


@njit(cache=True)
def ue(d, S):
    n = 0
    while gb(d, S, 1) == 0:
        n += 1
        if n > 24: return -1
    return (1 << n | gb(d, S, n)) - 1


@njit(cache=True)
def se(d, S):
    k = ue(d, S)
    return (k + 1) >> 1 if k & 1 else -(k >> 1)


@njit(cache=True)
def wb(o, P, v, n):
    p = P[0]
    for i in range(n - 1, -1, -1):
        if v >> i & 1: o[p >> 3] |= np.uint8(128 >> (p & 7))
        else: o[p >> 3] &= np.uint8(255 ^ (128 >> (p & 7)))
        p += 1
    P[0] = p


@njit(cache=True)
def wue(o, P, v):
    v += 1; n = 0
    while v >> (n + 1): n += 1
    wb(o, P, 0, n); wb(o, P, v, n + 1)


@njit(cache=True)
def cp(o, P, d, a, b):
    while a < b:
        n = min(16, b - a); wb(o, P, pk(d, a, n), n); a += n


# ───── 계수 ─────
@njit(cache=True)
def rdcoef(d, S, size, lv, DEC, RES):
    """계수 레벨을 위치(pos)별로 읽는다"""
    t = S[2]; lv[:] = 0; pos = 0
    while True:
        i = pk(d, S[0], 12); s = DEC[t, i, 0]; S[0] += DEC[t, i, 1]
        last = s >> 11 & 1; run = s >> 5 & 63; l = s & 31
        if l:
            if gb(d, S, 1): l = -l
        elif gb(d, S, 1) == 0:
            i = pk(d, S[0], 12); s = DEC[t, i, 0]; S[0] += DEC[t, i, 1]
            last = s >> 11 & 1; run = s >> 5 & 63; l = (s & 31) + RES[t, 64 * last + run]
            if gb(d, S, 1): l = -l
        elif gb(d, S, 1) == 0:
            i = pk(d, S[0], 12); s = DEC[t, i, 0]; S[0] += DEC[t, i, 1]
            last = s >> 11 & 1; run = s >> 5 & 63; l = s & 31; run += RES[t, 128 + 64 * last + l]
            if gb(d, S, 1): l = -l
        else:
            last = gb(d, S, 1); run = gb(d, S, 6); l = gb(d, S, 12)
            if l >= 2048: l -= 4096
        pos += run
        if pos >= size * size: return -1
        lv[pos] = l; pos += 1
        if last: return 0


@njit(cache=True)
def wrcoef(o, P, t, size, lv, ENC, RES):
    n = -1
    for i in range(size * size):
        if lv[i]: n = i
    run = 0
    for i in range(n + 1):
        if lv[i] == 0: run += 1; continue
        last = 1 if i == n else 0; l = abs(lv[i]); sg = 1 if lv[i] < 0 else 0
        e0 = ENC[t, 0, 0]; e1 = ENC[t, 0, 1]
        s = last << 11 | run << 5 | l
        best = e1 + 21; mode = 3
        if l < 32 and ENC[t, s, 1]: best = ENC[t, s, 1] + 1; mode = 0
        l2 = l - RES[t, 64 * last + run]; s1 = last << 11 | run << 5 | l2
        if 1 <= l2 < 32 and ENC[t, s1, 1] and e1 + 2 + ENC[t, s1, 1] < best: best = e1 + 2 + ENC[t, s1, 1]; mode = 1
        s2 = 0
        if l < 32:
            r2 = run - RES[t, 128 + 64 * last + l]
            if r2 >= 0:
                s2 = last << 11 | r2 << 5 | l
                if ENC[t, s2, 1] and e1 + 3 + ENC[t, s2, 1] < best: best = e1 + 3 + ENC[t, s2, 1]; mode = 2
        if mode == 0: wb(o, P, ENC[t, s, 0], ENC[t, s, 1]); wb(o, P, sg, 1)
        elif mode == 1: wb(o, P, e0, e1); wb(o, P, 0, 1); wb(o, P, ENC[t, s1, 0], ENC[t, s1, 1]); wb(o, P, sg, 1)
        elif mode == 2: wb(o, P, e0, e1); wb(o, P, 2, 2); wb(o, P, ENC[t, s2, 0], ENC[t, s2, 1]); wb(o, P, sg, 1)
        else: wb(o, P, e0, e1); wb(o, P, 3, 2); wb(o, P, last, 1); wb(o, P, run, 6); wb(o, P, lv[i] & 4095, 12)
        run = 0


@njit(cache=True)
def idct(a, o, size):
    if size == 4:
        r0 = a[o]; r1 = a[o + 1]; r2 = a[o + 2]; r3 = a[o + 3]
    else:
        r0 = a[o]; r1 = a[o + 2]; r2 = a[o + 4]; r3 = a[o + 6]
    p = r0 + r2; q = r0 - r2; c = r1 + (r3 >> 1); d = (r1 >> 1) - r3
    t0 = p + c; t1 = q + d; t2 = q - d; t3 = p - c
    if size == 4:
        a[o] = t0; a[o + 1] = t1; a[o + 2] = t2; a[o + 3] = t3; return
    a1 = a[o + 1]; a3 = a[o + 3]; a5 = a[o + 5]; a7 = a[o + 7]
    e = a7 + a1 - a3 - (a3 >> 1); f = a7 - a1 + a5 + (a5 >> 1); g = a5 - a3 - a7 - (a7 >> 1); h = a5 + a3 + a1 + (a1 >> 1)
    x3 = g + (h >> 2); x2 = e + (f >> 2); x1 = (e >> 2) - f; x0 = h - (g >> 2)
    a[o] = t0 + x0; a[o + 1] = t1 + x1; a[o + 2] = t2 + x2; a[o + 3] = t3 + x3
    a[o + 4] = t3 - x3; a[o + 5] = t2 - x2; a[o + 6] = t1 - x1; a[o + 7] = t0 - x0


@njit(cache=True)
def recon(pic, x, y, size, lv, qt, zz, m):
    """pic[y,x] 블록(예측값)에 잔차를 더한다"""
    n = size * size; m[:n] = 0
    for i in range(n):
        if lv[i]: m[zz[i]] = lv[i] * qt[i]
    m[0] += 32
    for r in range(size): idct(m, r * size, size)
    for r in range(size):
        for c in range(r + 1, size):
            t = m[r * size + c]; m[r * size + c] = m[c * size + r]; m[c * size + r] = t
    for r in range(size):
        idct(m, r * size, size)
        for c in range(size):
            v = pic[y + r, x + c] + (m[r * size + c] >> 6)
            pic[y + r, x + c] = 0 if v < 0 else 255 if v > 255 else v


# ───── 화면 내 예측 ─────
@njit(cache=True)
def pget(p, w, h, ax, ay, x, y, size):
    if x == -1 and y >= size: rx = -1; ry = size - 1
    elif x >= -1 and y >= -1: rx = x; ry = y
    elif x == -1 and y == -2: rx = 0; ry = -1
    elif x == -2 and y == -1: rx = -1; ry = 0
    else: rx = x; ry = y
    yy = min(max(ay + ry, 0), h - 1); xx = min(max(ax + rx, 0), w - 1)
    return np.int64(p[yy, xx])


@njit(cache=True)
def h3(a, b, c): return ((a + b + b + c) * 2 // 4 + 1) // 2


@njit(cache=True)
def hh(p, w, h, ax, ay, x, y, s): return h3(pget(p, w, h, ax, ay, x - 1, y, s), pget(p, w, h, ax, ay, x, y, s), pget(p, w, h, ax, ay, x + 1, y, s))


@njit(cache=True)
def hv(p, w, h, ax, ay, x, y, s): return h3(pget(p, w, h, ax, ay, x, y - 1, s), pget(p, w, h, ax, ay, x, y, s), pget(p, w, h, ax, ay, x, y + 1, s))


@njit(cache=True)
def intra(p, w, h, ax, ay, mode, size, delta):
    if mode == 9: return
    if mode == 2:
        ty = max(ay - 1, 0); lx = max(ax - 1, 0)
        top = np.zeros(16, np.int64); a1 = np.zeros(16, np.int64); lf = np.zeros(16, np.int64); a2 = np.zeros(16, np.int64)
        bm = np.int64(p[ay + size - 1, lx]); rm = np.int64(p[ty, ax + size - 1])
        avg = (bm + rm + 1) // 2 + 2 * delta
        r6 = avg - bm; r9 = avg - rm
        if size == 16: r6 = (r6 + 1) >> 1; r9 = (r9 + 1) >> 1
        sh = 3 if size >= 8 else 2
        for i in range(size):
            top[i] = p[ty, ax + i]; lf[i] = p[ay + i, lx]
            v = (bm - top[i]) * (1 << sh) + r6 * (i + 1); u = (rm - lf[i]) * (1 << sh) + r9 * (i + 1)
            if size == 16: v = (v + 1) >> 1; u = (u + 1) >> 1
            a1[i] = v; a2[i] = u
        # 주의: 원본 디코더는 left/top 포인터를 직접 읽으므로 블록이 가장자리에 있으면 갱신된 값을 쓴다
        for y in range(size):
            for x in range(size):
                t = np.int64(p[ty, ax + x]); l = np.int64(p[ay + y, lx])
                s = t + l + ((a1[x] * (y + 1) + a2[y] * (x + 1)) >> (2 * sh)) + 1
                q = s // 2 if s >= 0 else -((-s) // 2)
                p[ay + y, ax + x] = np.uint8(q & 255)
        return
    if mode == 3:
        sl = 0; st = 0
        if ax >= 1:
            for i in range(size): sl += p[ay + i, ax - 1]
        if ay >= 1:
            for i in range(size): st += p[ay - 1, ax + i]
        if ax == 0 and ay == 0: f = 128
        elif ax >= 1 and ay >= 1: f = ((sl + st) * 2 // (2 * size) + 1) // 2
        elif ax >= 1: f = (sl * 2 // size + 1) // 2
        else: f = (st * 2 // size + 1) // 2
        p[ay:ay + size, ax:ax + size] = np.uint8(f)
        return
    for y in range(size):
        for x in range(size):
            if mode == 0: v = pget(p, w, h, ax, ay, x, y - 1, size)
            elif mode == 1: v = pget(p, w, h, ax, ay, x - 1, y, size)
            elif mode == 4:
                if x % 2 == 0: v = (pget(p, w, h, ax, ay, -1, y + x // 2, size) + pget(p, w, h, ax, ay, -1, y + x // 2 + 1, size) + 1) // 2
                else: v = hv(p, w, h, ax, ay, -1, y + x // 2 + 1, size)
            elif mode == 5:
                if x == 0: v = (pget(p, w, h, ax, ay, -1, y - 1, size) + pget(p, w, h, ax, ay, -1, y, size) + 1) // 2
                elif y == 0: v = hh(p, w, h, ax, ay, x - 2, y - 1, size)
                elif x == 1: v = hv(p, w, h, ax, ay, x - 2, y - 1, size)
                else: v = pget(p, w, h, ax, ay, x - 2, y - 1, size)
            elif mode == 6:
                if y == 0: v = (pget(p, w, h, ax, ay, x - 1, -1, size) + pget(p, w, h, ax, ay, x, -1, size) + 1) // 2
                elif x == 0: v = hv(p, w, h, ax, ay, x - 1, y - 2, size)
                elif y == 1: v = hh(p, w, h, ax, ay, x - 1, y - 2, size)
                else: v = pget(p, w, h, ax, ay, x - 1, y - 2, size)
            elif mode == 7:
                clr = pget(p, w, h, ax, ay, x - 1, y - 1, size)
                if x and y: v = clr
                else:
                    if x == 0: c1 = pget(p, w, h, ax, ay, -1, y, size)
                    else: c1 = pget(p, w, h, ax, ay, x - 2, -1, size)
                    if y == 0: c2 = pget(p, w, h, ax, ay, x, -1, size)
                    else: c2 = pget(p, w, h, ax, ay, -1, y - 2, size)
                    v = h3(c1, clr, c2)
            else:
                if y == 0: v = (pget(p, w, h, ax, ay, x, -1, size) + pget(p, w, h, ax, ay, x + 1, -1, size) + 1) // 2
                elif y == 1: v = hh(p, w, h, ax, ay, x + 1, y - 2, size)
                elif x < size - 1: v = pget(p, w, h, ax, ay, x + 1, y - 2, size)
                elif y % 2 == 0: v = (pget(p, w, h, ax, ay, y // 2 + size - 1, -1, size) + pget(p, w, h, ax, ay, y // 2 + size, -1, size) + 1) // 2
                else: v = hh(p, w, h, ax, ay, y // 2 + size, -1, size)
            p[ay + y, ax + x] = np.uint8(v)


# ───── 움직임 예측 ─────
@njit(cache=True)
def mc(dst, src, x, y, w, h, mx, my):
    sx = x + (mx >> 1); sy = y + (my >> 1); k = (mx & 1) | (my & 1) << 1
    for r in range(h):
        for c in range(w):
            a = src[sy + r, sx + c]
            if k == 0: v = a
            elif k == 1: v = (a >> 1) + (src[sy + r, sx + c + 1] >> 1)
            elif k == 2: v = (a >> 1) + (src[sy + r + 1, sx + c] >> 1)
            else: v = (((a >> 1) + (src[sy + r, sx + c + 1] >> 1)) >> 1) + (((src[sy + r + 1, sx + c] >> 1) + (src[sy + r + 1, sx + c + 1] >> 1)) >> 1)
            dst[y + r, x + c] = np.uint8(v)


@njit(cache=True)
def motion(d, S, O, N, cur, same, mv, om, idx0, x0, y0, MVD, ops):
    """16x16 분할을 스택으로 순회. ops에 (표, 종류, 절대 mv) 기록, 반환 = 개수"""
    stk = np.zeros((64, 6), np.int64); n = 1; no = 0
    stk[0, 0] = idx0; stk[0, 1] = x0; stk[0, 2] = y0; stk[0, 3] = 16; stk[0, 4] = 16
    while n:
        n -= 1; idx = stk[n, 0]; x = stk[n, 1]; y = stk[n, 2]; w = stk[n, 3]; h = stk[n, 4]; t = 0
        if idx < 0:
            a = 0 if h == 16 else 1 if h == 8 else 2 if h == 4 else 3
            b = 0 if w == 16 else 1 if w == 8 else 2 if w == 4 else 3
            t = a * 4 + b; i = pk(d, S[0], 6); idx = MVD[t, i, 0]; S[0] += MVD[t, i, 1]
        ops[no, 0] = t; ops[no, 1] = idx
        if idx <= 5:
            r = (cur - max(1, idx)) % 6; mx = mv[0, 0]; my = mv[0, 1]
            if idx > 0: mx += se(d, S); my += se(d, S)
            mv[om, 0] = mx; mv[om, 1] = my; ops[no, 2] = mx; ops[no, 3] = my
            for k in range(1 if same else 2):
                A = O if k == 0 else N
                mc(A[cur, 0], A[r, 0], x, y, w, h, mx, my)
                for p in range(1, 3): mc(A[cur, p], A[r, p], x >> 1, y >> 1, w >> 1, h >> 1, mx >> 1, my >> 1)
        else:
            ax = 0 if idx == 8 else w // 2; ay = h // 2 if idx == 8 else 0
            for i in range(1, -1, -1):
                stk[n, 0] = -1; stk[n, 1] = x + i * ax; stk[n, 2] = y + i * ay; stk[n, 3] = w - ax; stk[n, 4] = h - ay; n += 1
        no += 1
    return no


@njit(cache=True)
def wse(o, P, v): wue(o, P, 2 * v - 1 if v > 0 else -2 * v)


@njit(cache=True)
def wmot(o, P, ops, no, px, py, MVE):
    """움직임 트리를 새 예측 벡터 기준으로 다시 쓴다"""
    for i in range(no):
        t = ops[i, 0]; k = ops[i, 1]
        if k == 0 and (ops[i, 2] != px or ops[i, 3] != py): k = 1
        wb(o, P, MVE[t, k, 0], MVE[t, k, 1])
        if 1 <= k <= 5: wse(o, P, ops[i, 2] - px); wse(o, P, ops[i, 3] - py)


# ───── 새 잔차 선택 ─────
@njit(cache=True)
def ssd(a, T, x, y, s):
    e = 0
    for r in range(s):
        for c in range(s):
            v = np.int64(a[y + r, x + c]) - np.int64(T[y + r, x + c]); e += v * v
    return e


@njit(cache=True)
def quant(p, T, x, y, size, F, qt, zz, lv, dz):
    nz = 0
    for i in range(size * size):
        k = zz[i]; s = 0.0
        for r in range(size):
            for c in range(size): s += F[k, r * size + c] * (np.float64(T[y + r, x + c]) - np.float64(p[y + r, x + c]))
        s /= qt[i]
        v = int(abs(s) + dz); v = min(v, 2047)
        lv[i] = -v if s < 0 else v
        if v: nz += 1
    return nz


@njit(cache=True)
def save(p, x, y, s, b):
    for r in range(s):
        for c in range(s): b[r * s + c] = p[y + r, x + c]


@njit(cache=True)
def load(p, x, y, s, b):
    for r in range(s):
        for c in range(s): p[y + r, x + c] = b[r * s + c]


@njit(cache=True)
def choose(p, T, x, y, size, olv, has, F, qt, zz, lam, t, lv, m, b0, scr, SP, ENC, RES, dirty_text):
    """p의 예측 블록에 대해 {잔차 없음, 원본 잔차, 새 잔차} 중 최적 선택. lv에 결과, 반환 = 계수 유무"""
    save(p, x, y, size, b0)
    best = float(ssd(p, T, x, y, size)); res = 0
    n = size * size
    lv2 = np.zeros(64, np.int64); lv[:n] = 0
    if best == 0: return 0
    if has:
        recon(p, x, y, size, olv, qt, zz, m); SP[0] = 0; wrcoef(scr, SP, t, size, olv, ENC, RES)
        c = ssd(p, T, x, y, size) + lam * SP[0]
        if c < best:
            best = c; res = 1
            for i in range(n): lv[i] = olv[i]
        load(p, x, y, size, b0)
    if quant(p, T, x, y, size, F, qt, zz, lv2, 0.5 if dirty_text else 0.42):
        recon(p, x, y, size, lv2, qt, zz, m); SP[0] = 0; wrcoef(scr, SP, t, size, lv2, ENC, RES)
        c = ssd(p, T, x, y, size) + lam * SP[0]
        if c < best:
            best = c; res = 1
            for i in range(n): lv[i] = lv2[i]
        load(p, x, y, size, b0)
    return res


@njit(cache=True)
def eq(a, b, x, y, s):
    for r in range(s):
        for c in range(s):
            if a[y + r, x + c] != b[y + r, x + c]: return False
    return True


@njit(cache=True)
def blend(T, O, A, V, x, y, s):
    for r in range(y, y + s):
        for c in range(x, x + s):
            a = np.int64(A[r, c]); T[r, c] = O[r, c] if a == 0 else np.uint8((np.int64(O[r, c]) * (256 - a) + np.int64(V[r, c]) * a + 128) >> 8)


@njit(cache=True)
def iblock(d, S, O, N, T, A, V, cur, same, x, y, pm, has, pl, o, P, bo, BP, pre, qt4, qt8, lam, tb, E):
    """화면 내 8x8 블록. bo/BP: MB 임시 출력. 반환 = 새 스트림의 계수 플래그"""
    (ZZ4, ZZ8, B4, IB4, DEC, ENC, RES, F4, F8) = tb
    lv, nl, m, b0, scr, SP, so, SOP = E
    w = 400 if pl == 0 else 200; h = 240 if pl == 0 else 120
    tmp = 0
    if has: tmp = ue(d, S)
    if not has or tmp == 0:
        s0 = S[0]; mode = pm
        if pm < 0:
            i = (y & 12) | (x // 4 % 4)
            v = min(pre[i], 9 if i % 4 == 0 else pre[i + 3])
            if v == 9: v = 3
            if gb(d, S, 1) == 0:
                q = gb(d, S, 3); v = q + (1 if q >= v else 0)
            pre[i + 4] = v; pre[i + 5] = v; pre[i + 8] = v; pre[i + 9] = v; mode = v
        dl = se(d, S) if mode == 2 else 0
        s1 = S[0]
        intra(O[cur, pl], w, h, x, y, mode, 8, dl)
        if has: rdcoef(d, S, 8, lv, DEC, RES); recon_o = True
        if not same: intra(N[cur, pl], w, h, x, y, mode, 8, dl)
        cl = same or eq(O[cur, pl], N[cur, pl], x, y, 8)
        if has: recon(O[cur, pl], x, y, 8, lv, qt8, ZZ8, m)
        if same: return has
        blend(T[pl], O[cur, pl], A[pl], V[pl], x, y, 8)
        cl = cl and eq(T[pl], O[cur, pl], x, y, 8)
        if cl:
            if has: wue(bo, BP, 0)
            cp(bo, BP, d, s0, S[0]); load_from(N[cur, pl], O[cur, pl], x, y, 8)
            return has
        r = choose(N[cur, pl], T[pl], x, y, 8, lv, has, F8, qt8, ZZ8, lam, S[2], nl, m, b0, scr, SP, ENC, RES, True)
        if r:
            wue(bo, BP, 0); cp(bo, BP, d, s0, s1); wrcoef(bo, BP, S[2], 8, nl, ENC, RES); recon(N[cur, pl], x, y, 8, nl, qt8, ZZ8, m)
        else: cp(bo, BP, d, s0, s1)
        return r
    fl = B4[tmp - 1]; SOP[0] = 0; nf = 0
    for k in range(4):
        bx = x + (k & 1) * 4; by = y + (k >> 1) * 4; s0 = S[0]; mode = pm; hc = fl >> k & 1
        if pm < 0:
            i = (by & 12) | (bx // 4 % 4)
            v = min(pre[i], 9 if i % 4 == 0 else pre[i + 3])
            if v == 9: v = 3
            if gb(d, S, 1) == 0:
                q = gb(d, S, 3); v = q + (1 if q >= v else 0)
            pre[i + 4] = v; mode = v
        dl = se(d, S) if mode == 2 else 0
        s1 = S[0]
        intra(O[cur, pl], w, h, bx, by, mode, 4, dl)
        if not same: intra(N[cur, pl], w, h, bx, by, mode, 4, dl)
        cl = same or eq(O[cur, pl], N[cur, pl], bx, by, 4)
        if hc: rdcoef(d, S, 4, lv, DEC, RES); recon(O[cur, pl], bx, by, 4, lv, qt4, ZZ4, m)
        if same: continue
        blend(T[pl], O[cur, pl], A[pl], V[pl], bx, by, 4)
        if cl and eq(T[pl], O[cur, pl], bx, by, 4):
            cp(so, SOP, d, s0, S[0]); load_from(N[cur, pl], O[cur, pl], bx, by, 4); nf |= hc << k; continue
        cp(so, SOP, d, s0, s1)
        if choose(N[cur, pl], T[pl], bx, by, 4, lv, hc, F4, qt4, ZZ4, lam, S[2], nl, m, b0, scr, SP, ENC, RES, True):
            wrcoef(so, SOP, S[2], 4, nl, ENC, RES); recon(N[cur, pl], bx, by, 4, nl, qt4, ZZ4, m); nf |= 1 << k
    if not same: wue(bo, BP, IB4[nf] + 1); cp(bo, BP, so, 0, SOP[0])
    return 1


@njit(cache=True)
def load_from(N, O, x, y, s):
    for r in range(y, y + s):
        for c in range(x, x + s): N[r, c] = O[r, c]


@njit(cache=True)
def imb(d, S, O, N, T, A, V, cur, same, x, y, pred, o, P, bo, BP, pre, qt4, qt8, lam, tb, E, B8, IB8):
    fl = B8[ue(d, S)]; BP[0] = 0; nf = 0; pm = -1
    if not pred:
        s0 = S[0]; pm = gb(d, S, 3)
        if pm == 2:
            dl = se(d, S); intra(O[cur, 0], 400, 240, x, y, 2, 16, dl)
            if not same: intra(N[cur, 0], 400, 240, x, y, 2, 16, dl)
            pm = 9
        if not same: cp(bo, BP, d, s0, S[0])
    for k in range(4):
        nf |= iblock(d, S, O, N, T, A, V, cur, same, x + (k & 1) * 8, y + (k >> 1) * 8, pm, fl >> k & 1, 0, o, P, bo, BP, pre, qt4, qt8, lam, tb, E) << k
    s0 = S[0]; pm = gb(d, S, 3)
    if pm == 2:
        for p in range(1, 3):
            dl = se(d, S); intra(O[cur, p], 200, 120, x >> 1, y >> 1, 2, 8, dl)
            if not same: intra(N[cur, p], 200, 120, x >> 1, y >> 1, 2, 8, dl)
        pm = 9
    if not same: cp(bo, BP, d, s0, S[0])
    for p in range(1, 3):
        nf |= iblock(d, S, O, N, T, A, V, cur, same, x >> 1, y >> 1, pm, fl >> (3 + p) & 1, p, o, P, bo, BP, pre, qt4, qt8, lam, tb, E) << (3 + p)
    if not same: wue(o, P, IB8[nf]); cp(o, P, bo, 0, BP[0])


@njit(cache=True)
def getmb(p, cur, x, y, B):
    for r in range(16):
        for c in range(16): B[0, r, c] = p[cur, 0, y + r, x + c]
    for q in range(1, 3):
        for r in range(8):
            for c in range(8): B[q, r, c] = p[cur, q, (y >> 1) + r, (x >> 1) + c]


@njit(cache=True)
def putmb(p, cur, x, y, B):
    for r in range(16):
        for c in range(16): p[cur, 0, y + r, x + c] = B[0, r, c]
    for q in range(1, 3):
        for r in range(8):
            for c in range(8): p[cur, q, (y >> 1) + r, (x >> 1) + c] = B[q, r, c]


@njit(cache=True)
def pparse(d, S, O, cur, x, y, qt4, qt8, tb, m, P8, P4, L8, L4, F, R):
    """원본 잔차를 읽어 O를 복원. F: 블록 종류(-1 없음, -2 8x8, 그 외 4x4 플래그), R: 비트 범위"""
    (ZZ4, ZZ8, B4, IB4, DEC, ENC, RES, F4, F8) = tb
    fl = P8[ue(d, S)]
    for k in range(6):
        pl = 0 if k < 4 else k - 3
        bx = x + (k & 1) * 8 if k < 4 else x >> 1; by = y + (k >> 1) * 8 if k < 4 else y >> 1
        F[k] = -1; R[k, 0] = S[0]; o4 = O[cur, pl]
        if fl >> k & 1:
            i = ue(d, S)
            if i == 0: F[k] = -2; rdcoef(d, S, 8, L8[k], DEC, RES); recon(o4, bx, by, 8, L8[k], qt8, ZZ8, m)
            else:
                F[k] = P4[i]
                for j in range(4):
                    if F[k] >> j & 1:
                        rdcoef(d, S, 4, L4[k, j], DEC, RES); recon(o4, bx + (j & 1) * 4, by + (j >> 1) * 4, 4, L4[k, j], qt4, ZZ4, m)
        R[k, 1] = S[0]


@njit(cache=True)
def penc(d, S, O, N, T, OP, cur, x, y, bo, BP, qt4, qt8, lam, tb, E, IP8, IP4, L8, L4, F, R, rm):
    """N[cur]에 있는 예측값 기준으로 잔차를 정한다. 반환 = 비용(J)"""
    (ZZ4, ZZ8, B4, IB4, DEC, ENC, RES, F4, F8) = tb
    lv, nl, m, b0, scr, SP, so, SOP = E
    N4 = np.zeros((4, 64), np.int64); bp = np.zeros(64, np.int64); bn = np.zeros(64, np.int64)
    SOP[0] = 0; nf = 0; J = 0.0
    for k in range(6):
        pl = 0 if k < 4 else k - 3
        bx = x + (k & 1) * 8 if k < 4 else x >> 1; by = y + (k >> 1) * 8 if k < 4 else y >> 1
        n_ = N[cur, pl]; t_ = T[pl]; hc = F[k] != -1; f4 = F[k]; cl = True
        ox = (k & 1) * 8 if k < 4 else 0; oy = (k >> 1) * 8 if k < 4 else 0
        for r in range(8):
            for c in range(8):
                if OP[pl, oy + r, ox + c] != n_[by + r, bx + c]: cl = False
        if cl and eq(t_, O[cur, pl], bx, by, 8):
            load_from(n_, O[cur, pl], bx, by, 8)
            if hc: cp(so, SOP, d, R[k, 0], R[k, 1]); nf |= 1 << k; J += lam * (R[k, 1] - R[k, 0])
            continue
        save(n_, bx, by, 8, bp); best = float(ssd(n_, t_, bx, by, 8)); kind = 0; g = 0
        if best > 0:
            if hc:
                if f4 == -2: recon(n_, bx, by, 8, L8[k], qt8, ZZ8, m)
                else:
                    for j in range(4):
                        if f4 >> j & 1: recon(n_, bx + (j & 1) * 4, by + (j >> 1) * 4, 4, L4[k, j], qt4, ZZ4, m)
                c = ssd(n_, t_, bx, by, 8) + lam * (R[k, 1] - R[k, 0])
                if c < best: best = c; kind = 1; save(n_, bx, by, 8, bn)
                load(n_, bx, by, 8, bp)
            if quant(n_, t_, bx, by, 8, F8, qt8, ZZ8, nl, 0.45):
                recon(n_, bx, by, 8, nl, qt8, ZZ8, m); SP[0] = 0; wrcoef(scr, SP, S[2], 8, nl, ENC, RES)
                c = ssd(n_, t_, bx, by, 8) + lam * (SP[0] + 1)
                if c < best: best = c; kind = 2; save(n_, bx, by, 8, bn)
                load(n_, bx, by, 8, bp)
            SP[0] = 0
            for j in range(4):
                ux = bx + (j & 1) * 4; uy = by + (j >> 1) * 4
                if quant(n_, t_, ux, uy, 4, F4, qt4, ZZ4, N4[j], 0.45):
                    e0 = ssd(n_, t_, ux, uy, 4); save(n_, ux, uy, 4, b0); r0 = SP[0]
                    wrcoef(scr, SP, S[2], 4, N4[j], ENC, RES); recon(n_, ux, uy, 4, N4[j], qt4, ZZ4, m)
                    if ssd(n_, t_, ux, uy, 4) + lam * (SP[0] - r0) < e0: g |= 1 << j
                    else: load(n_, ux, uy, 4, b0); SP[0] = r0
            if g:
                c = ssd(n_, t_, bx, by, 8) + lam * (SP[0] + 5)
                if c < best: best = c; kind = 3; save(n_, bx, by, 8, bn)
            load(n_, bx, by, 8, bp)
        J += best
        if kind == 0: continue
        nf |= 1 << k; load(n_, bx, by, 8, bn)
        if kind == 1: cp(so, SOP, d, R[k, 0], R[k, 1])
        elif kind == 2: wue(so, SOP, 0); wrcoef(so, SOP, S[2], 8, nl, ENC, RES)
        else:
            wue(so, SOP, IP4[g])
            for j in range(4):
                if g >> j & 1: wrcoef(so, SOP, S[2], 4, N4[j], ENC, RES)
    r0 = BP[0]; wue(bo, BP, IP8[nf]); J += lam * (BP[0] - r0); cp(bo, BP, so, 0, SOP[0])
    return J


@njit(cache=True)
def med(a, b, c): return max(min(a, b), min(max(a, b), c))


@njit(cache=True)
def frame(d, S, O, N, T, A, V, cur, same, o, lamk, tb, E, bo, BP, age, MVE, Q4, Q8, MVD, B8, IB8, P8, IP8, P4, IP4):
    """same: O만 복원(새 스트림은 원본 그대로). 반환 = 새 비트 수(오류 < 0)"""
    P = np.zeros(1, np.int64); S[0] = 0; mv = np.zeros((32, 2), np.int64); mn = np.zeros((32, 2), np.int64); pre = np.full(32, 9, np.int64)
    ops = np.zeros((128, 4), np.int64); op2 = np.zeros((8, 4), np.int64); L8 = np.zeros((6, 64), np.int64); L4 = np.zeros((6, 4, 64), np.int64)
    F = np.zeros(6, np.int64); R = np.zeros((6, 2), np.int64); m = E[2]
    OP = np.zeros((3, 16, 16), np.uint8); NP = OP.copy(); BN = OP.copy(); SB = OP.copy()
    b2 = np.zeros(1 << 15, np.uint8); P2 = np.zeros(1, np.int64)
    key = gb(d, S, 1)
    if key: S[1] = gb(d, S, 1); S[2] = gb(d, S, 1); S[3] = gb(d, S, 6)
    else: S[2] = 0; S[3] += se(d, S)
    q = S[3]
    if q < 12 or q > 161: return -1
    qt4 = Q4[q % 6] << (q // 6); qt8 = Q8[q % 6] << (q // 6 - 2) if q >= 12 else Q8[q % 6]
    lam = lamk * 2.0 ** ((q - 12) / 3.0)
    if not same: cp(o, P, d, 0, S[0])
    for y in range(0, 240, 16):
        for x in range(0, 400, 16):
            s0 = S[0]
            if key:
                pr = gb(d, S, 1)
                if not same: wb(o, P, pr, 1)
                imb(d, S, O, N, T, A, V, cur, same, x, y, pr, o, P, bo, BP, pre, qt4, qt8, lam, tb, E, B8, IB8)
                continue
            i = x // 16
            mv[0, 0] = med(mv[i + 1, 0], mv[i + 2, 0], mv[i + 3, 0]); mv[0, 1] = med(mv[i + 1, 1], mv[i + 2, 1], mv[i + 3, 1])
            mv[i + 2, 0] = 0; mv[i + 2, 1] = 0
            px = med(mn[i + 1, 0], mn[i + 2, 0], mn[i + 3, 0]); py = med(mn[i + 1, 1], mn[i + 2, 1], mn[i + 3, 1])
            mn[i + 2, 0] = 0; mn[i + 2, 1] = 0
            k = pk(d, S[0], 6); idx = MVD[0, k, 0]; S[0] += MVD[0, k, 1]
            if idx == 6 or idx == 7:
                if not same: cp(o, P, d, s0, S[0])
                imb(d, S, O, N, T, A, V, cur, same, x, y, idx == 7, o, P, bo, BP, pre, qt4, qt8, lam, tb, E, B8, IB8)
                continue
            no = motion(d, S, O, N, cur, same, mv, i + 2, idx, x, y, MVD, ops)
            getmb(O, cur, x, y, OP)
            pparse(d, S, O, cur, x, y, qt4, qt8, tb, m, P8, P4, L8, L4, F, R)
            if same: continue
            blend(T[0], O[cur, 0], A[0], V[0], x, y, 16)
            for p in range(1, 3): blend(T[p], O[cur, p], A[p], V[p], x >> 1, y >> 1, 8)
            txt = False
            for r in range(y, y + 16, 2):
                for c in range(x, x + 16, 2):
                    if A[0, r, c]: txt = True
            BP[0] = 0; mx = mv[i + 2, 0]; my = mv[i + 2, 1]
            if txt and age >= 2: getmb(N, cur, x, y, NP)
            wmot(bo, BP, ops, no, px, py, MVE); j0 = lam * BP[0]
            j0 += penc(d, S, O, N, T, OP, cur, x, y, bo, BP, qt4, qt8, lam, tb, E, IP8, IP4, L8, L4, F, R, 0)
            if txt and age >= 2:
                rf = (cur - 2) % 6; ux = mx; uy = my
                for cand in range(2):      # 0: 전체를 같은 눈의 앞 프레임에서 복사, 1: 8x8 단위로 선택
                    if cand == 1 and no != 1: break
                    getmb(N, cur, x, y, BN)
                    getmb(N, rf, x, y, SB)
                    if cand == 0:
                        putmb(N, cur, x, y, SB); op2[0, 0] = 0; op2[0, 1] = 2; op2[0, 2] = 0; op2[0, 3] = 0; n2 = 1; lx = 0; ly = 0
                    else:
                        putmb(N, cur, x, y, NP); n2 = 0; cnt = 0; lx = mx; ly = my
                        op2[0, 0] = 0; op2[0, 1] = 8; n2 = 1
                        for q in range(4):
                            if q & 1 == 0: op2[n2, 0] = 4; op2[n2, 1] = 9; n2 += 1
                            qx = x + (q & 1) * 8; qy = y + (q >> 1) * 8
                            e0 = ssd(N[cur, 0], T[0], qx, qy, 8); e1 = ssd(N[rf, 0], T[0], qx, qy, 8)
                            op2[n2, 0] = 5
                            if e1 < e0:
                                load_from(N[cur, 0], N[rf, 0], qx, qy, 8)
                                for p in range(1, 3): load_from(N[cur, p], N[rf, p], qx >> 1, qy >> 1, 4)
                                op2[n2, 1] = 2; op2[n2, 2] = 0; op2[n2, 3] = 0; lx = 0; ly = 0; cnt += 1
                            else: op2[n2, 1] = ops[0, 1]; op2[n2, 2] = mx; op2[n2, 3] = my; lx = mx; ly = my
                            n2 += 1
                        if cnt == 0 or cnt == 4: putmb(N, cur, x, y, BN); continue
                    P2[0] = 0; wmot(b2, P2, op2, n2, px, py, MVE); j1 = lam * P2[0]
                    j1 += penc(d, S, O, N, T, OP, cur, x, y, b2, P2, qt4, qt8, lam, tb, E, IP8, IP4, L8, L4, F, R, 0)
                    if j1 < j0: j0 = j1; BP[0] = 0; cp(bo, BP, b2, 0, P2[0]); ux = lx; uy = ly
                    else: putmb(N, cur, x, y, BN)
                mn[i + 2, 0] = ux; mn[i + 2, 1] = uy
            else: mn[i + 2, 0] = mx; mn[i + 2, 1] = my
            cp(o, P, bo, 0, BP[0])
    return P[0]


class Codec:
    def __init__(s, lam=0.12):
        z = lambda *a: np.zeros(a, np.int64)
        s.O = np.zeros((6, 3, 240, 400), np.uint8); s.N = s.O.copy(); s.T = np.zeros((3, 240, 400), np.uint8)
        s.S = z(4); s.cur = 0; s.lam = lam; s.clean = True; s.age = 0; s.o = np.zeros(1 << 20, np.uint8); s.bo = np.zeros(1 << 16, np.uint8)
        s.E = (z(64), z(64), z(64), z(64), np.zeros(1 << 14, np.uint8), z(1), np.zeros(1 << 14, np.uint8), z(1))
        s.tb = (ZZ4, ZZ8, B4, IB4, DEC, ENC, RES, F4, F8); s.BP = z(1)
        s.zero = np.zeros((3, 240, 400), np.uint8)

    def run(s, pkt, A=None, V=None, force=False):
        """pkt: 원본 프레임. A,V: 자막 알파/색(3,240,400) 또는 None. 새 프레임 바이트 반환"""
        d = np.frombuffer(pkt + b'\0' * (len(pkt) & 1), np.uint8).reshape(-1, 2)[:, ::-1].ravel()
        d = np.concatenate([d, np.zeros(16, np.uint8)])
        key = d[0] >> 7
        if key: s.age = 0
        same = A is None and not force and (s.clean or bool(key))
        Z = s.zero
        n = frame(d, s.S, s.O, s.N, s.T, Z if A is None else A, Z if V is None else V, s.cur, same, s.o, s.lam, s.tb, s.E, s.bo, s.BP, s.age, MVE,
                  Q4, Q8, MVD, B8, IB8, P8, IP8, P4, IP4)
        assert n >= 0 and s.S[0] <= len(pkt) * 8 + 16, (n, s.S, len(pkt))
        s.used = int(s.S[0])
        if same: s.N[s.cur] = s.O[s.cur]; out = pkt
        else:
            k = (n + 15) // 16 * 2
            b = s.o[:k].copy()
            if n & 7: b[n >> 3] &= 256 - (1 << (8 - (n & 7)))
            b[(n + 7) >> 3:] = 0
            out = b.reshape(-1, 2)[:, ::-1].tobytes() + pkt[(s.used + 15) // 16 * 2:]   # 첫 프레임 뒤 꼬리 보존
        s.age += 1
        s.clean_hist = (getattr(s, 'clean_hist', []) + [same or np.array_equal(s.O[s.cur], s.N[s.cur])])[-5:]
        if key: s.clean_hist = s.clean_hist[-1:]
        s.clean = all(s.clean_hist)
        s.cur_done = s.cur; s.cur = (s.cur + 1) % 6
        return out
