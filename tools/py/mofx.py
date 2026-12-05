"""moflex 컨테이너 분해: 블록/프레임 구조를 그대로 읽는다"""
import struct
class Bits:
    def __init__(s, d, p): s.d = d; s.p = p; s.n = 0
    def bit(s):
        v = s.d[s.p + (s.n >> 3)] >> (7 - (s.n & 7)) & 1; s.n += 1; return v
    def get(s, k):
        v = 0
        for _ in range(k): v = v * 2 + s.bit()
        return v
    def end(s): return s.p + (s.n + 7 >> 3)
def length(b):
    n = 1
    while not b.bit(): n += 1
    return n
def var(d, p):
    v = 0
    while 1:
        c = d[p]; p += 1; v = v << 7 | c & 127
        if not c & 128: return v, p
def parse(d):
    """yields dict(kind='sync'|'ep'...)"""
    p = 0; size = 4096; ts = 0; ev = []
    while p < len(d):
        start = p
        if d[p:p+2] == b'L2':
            ts = struct.unpack_from('>Q', d, p + 4)[0]; size = struct.unpack_from('>H', d, p + 12)[0] + 1
            q = p + 14
            while 1:
                t, q = var(d, q); n, q = var(d, q); q += n
                if t == 0: break
            ev.append(('sync', start, ts, size, d[p+14:q])); p = q
        fl = d[p]; p += 1
        ev.append(('blk', start, fl))
        if fl & 2: ev.append(('flag2', d[p:p+2].hex())); p += 2
        while p < min(len(d), start + size):
            if d[p] == 0: p += 1; ev.append(('term', p)); break
            b = Bits(d, p); k = length(b); si = b.get(k); ef = b.bit(); ex = None
            if ef:
                k1 = length(b); ft = b.get(k1); neg = b.bit(); k2 = length(b); rel = b.get(k2 * 2 + 26); ex = (k1, ft, neg, k2, rel)
            sz = b.get(13) + 1; q = b.end()
            ev.append(('ep', si, ef, ex, q, sz)); p = q + sz
        if fl & 1 == 0: p = start + size
    return ev
if __name__ == '__main__':
    import sys
    d = open(sys.argv[1], 'rb').read(); ev = parse(d)
    from collections import Counter
    print(len(d), Counter(e[0] for e in ev), Counter(e[1] for e in ev if e[0] == 'ep'))
    for e in ev[:int(sys.argv[2])]: print(e if e[0] != 'sync' else (*e[:4], e[4].hex()))
    print('sizes', Counter(e[3] for e in ev if e[0] == 'sync').most_common(3), 'flags', Counter(e[2] & 3 for e in ev if e[0] == 'blk'))

def put_ep(si, ef, ex, n):
    bits = ''
    k = max(1, si.bit_length()); bits += '0' * (k - 1) + '1' + format(si, '0%db' % k) + str(ef)
    if ef:
        k1, ft, neg, k2, rel = ex
        bits += '0' * (k1 - 1) + '1' + format(ft, '0%db' % k1) + str(neg) + '0' * (k2 - 1) + '1' + format(rel, '0%db' % (k2 * 2 + 26))
    bits += format(n - 1, '013b'); bits += '0' * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, 'big')
def frames(d):
    """원본 순서 그대로의 항목: ['sync',ts,desc] / ['flush'] / ['frame',si,ex,bytes]"""
    ev = parse(d); out = []; part = {}; bs = 0; ps = None
    for e in ev:
        if e[0] == 'sync': out.append(['sync', e[2], e[4], e[3]]); ps = e[1]
        elif e[0] == 'blk': bs = e[1] if ps is None else ps; ps = None
        elif e[0] == 'term':
            if bs + 4096 - e[1] + 1 >= 5: out.append(['flush'])
        elif e[0] == 'ep':
            _, si, ef, ex, q, n = e; part[si] = part.get(si, b'') + d[q:q+n]
            if ef: out.append(['frame', si, ex, part.pop(si)])
    assert not part
    return out
def build(items):
    """같은 규칙으로 다시 묶고 탐색표(offset)를 갱신"""
    o = bytearray(); st = None; ctr = 1; size = 4096; sync_off = {}; seek = None
    def opn():
        nonlocal st
        st = len(o) if st is None else st; o.append(ctr << 2 | 1)
    pend = None; isopen = False
    for it in items:
        if it[0] == 'sync':
            if isopen: o.append(0)
            st = len(o); ts = it[1]; sync_off.setdefault(ts, []).append(st); ctr = ctr + 1 if ctr < 63 else 1; size = it[3]
            c = (ts >> 16 & 0xffff) ^ (ts >> 48) ^ 0xAAAA ^ (ts >> 32 & 0xffff) ^ (ts & 0xffff)
            o.extend(b'L2' + struct.pack('>HQH', c, ts, size - 1) + it[2]); o.append(ctr << 2 | 1); isopen = True
        elif it[0] == 'flush':
            if isopen: o.append(0); isopen = False
        else:
            _, si, ex, data = it; p = 0
            while p < len(data):
                if not isopen: st = len(o); o.append(ctr << 2 | 1); isopen = True
                av = st + size - len(o); h1 = len(put_ep(si, 1, ex, 1)); h0 = len(put_ep(si, 0, None, 1)); rem = len(data) - p
                if h1 + rem <= av:
                    o.extend(put_ep(si, 1, ex, rem))
                    if si == 2: seek = len(o)
                    o.extend(data[p:]); p = len(data)
                    if len(o) >= st + size: isopen = False
                elif av > h0:
                    n = min(av - h0, rem - 1)
                    o.extend(put_ep(si, 0, None, n)); o.extend(data[p:p+n]); p += n
                    if len(o) < st + size: o.append(0)
                    isopen = False
                else: o.append(0); isopen = False
    # 탐색표
    n = struct.unpack_from('<I', o, seek)[0]
    for i in range(n):
        q = seek + 16 + i * 24; fr, ts, off = struct.unpack_from('<QQQ', o, q)
        c = [x for x in sync_off.get(ts, []) if x > 0] or [x for x in sync_off.get(ts + 1, []) if x > 0]
        assert c, (i, fr, ts, off); struct.pack_into('<Q', o, q + 16, c[0])
    return bytes(o)
