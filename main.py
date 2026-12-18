# SPDX-License-Identifier: MIT
# Shortest S->E path length in grid mazes (4-neighbour moves), pure stdlib.
import os

# '.', 'S', 'E' -> 1 (open); everything else ('#', newline) -> 0 (wall).
OPEN = bytes(1 if c in b'.SE' else 0 for c in range(256))


def meet(a, b, s, e, W):
    # Bidirectional breadth-first search, one whole level at a time.
    # a / b: 1 = open and not yet reached from S / from E, 0 = wall or reached.
    a[s] = 0
    b[e] = 0
    fa = [s]
    fb = [e]
    d = 0
    while fa:
        if len(fb) < len(fa):
            fa, fb = fb, fa
            a, b = b, a
        d += 1
        nf = []
        ap = nf.append
        for i in fa:
            j = i + 1
            if a[j]:
                a[j] = 0
                if b[j]:
                    ap(j)
                else:
                    return d
            j = i - 1
            if a[j]:
                a[j] = 0
                if b[j]:
                    ap(j)
                else:
                    return d
            j = i + W
            if a[j]:
                a[j] = 0
                if b[j]:
                    ap(j)
                else:
                    return d
            j = i - W
            if a[j]:
                a[j] = 0
                if b[j]:
                    ap(j)
                else:
                    return d
        fa = nf
    return -1


def solve(m):
    # m: one maze, rows joined by b'\n', no trailing newline.
    n = m.find(b'\n')
    if n < 0:
        n = len(m)
    W = n + 1
    s = m.find(b'S') + W
    e = m.find(b'E') + W
    # The newline ending each row is the left/right sentinel wall; one
    # padding row above and one below close the grid, so no bounds checks.
    pad = bytes(W)
    g = pad + m.translate(OPEN) + pad
    return meet(bytearray(g), bytearray(g), s, e, W)


def main():
    ind = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    outd = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    for name in os.listdir(ind):
        if not name.endswith('.in'):
            continue
        with open(os.path.join(ind, name), 'rb') as f:
            data = f.read()
        data = data.replace(b'\r', b'').strip(b'\n')
        out = [str(solve(m)) for m in data.split(b'\n\n')]
        with open(os.path.join(outd, name[:-3] + '.out'), 'wb') as f:
            f.write(('\n'.join(out) + '\n').encode())


main()
