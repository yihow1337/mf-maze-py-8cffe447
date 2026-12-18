# SPDX-License-Identifier: MIT
# Shortest S->E path length in grid mazes (4-neighbour moves), pure stdlib.
import os

# '.', 'S', 'E' -> 1 (open); everything else ('#', newline) -> 0 (wall).
OPEN = bytes(1 if c in b'.SE' else 0 for c in range(256))


def meet(a, b, fa, fb, d, W, stop):
    # Bidirectional breadth-first search, one whole level at a time, always
    # growing the smaller frontier.
    # a / b: 1 = open and not yet reached from S / from E, 0 = wall or reached.
    # fa / fb: the two frontiers; d: levels expanded so far (both sides).
    # Returns the path length, -1 if there is no path, or the search state
    # (a, b, fa, fb) once d reaches `stop`.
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
        if d == stop:
            return a, b, fa, fb
    return -1


def hop(a, b, fa, fb, d, W, stop):
    # The same search for a lattice maze, where rooms sit on every second
    # row and column and every cell diagonal to a room is a wall: an open
    # cell between two rooms touches nothing else, so the search steps from
    # room to room (two moves) and never visits the cells in between.
    V = W + W
    while fa:
        if len(fb) < len(fa):
            fa, fb = fb, fa
            a, b = b, a
        d += 2
        nf = []
        ap = nf.append
        for i in fa:
            if a[i + 1]:
                j = i + 2
                if a[j]:
                    a[j] = 0
                    if b[j]:
                        ap(j)
                    else:
                        return d
            if a[i - 1]:
                j = i - 2
                if a[j]:
                    a[j] = 0
                    if b[j]:
                        ap(j)
                    else:
                        return d
            if a[i + W]:
                j = i + V
                if a[j]:
                    a[j] = 0
                    if b[j]:
                        ap(j)
                    else:
                        return d
            if a[i - W]:
                j = i - V
                if a[j]:
                    a[j] = 0
                    if b[j]:
                        ap(j)
                    else:
                        return d
        fa = nf
        if d == stop:
            return a, b, fa, fb
    return -1


def finish(step, a, b, fa, fb, W):
    # Run `step` (meet or hop) from its first level to the end. A search
    # still going after 80 moves is a long one: lists of ints index faster
    # than bytearrays, which repays converting them (measured on whole cold
    # runs, page faults included); short searches never pay for it.
    r = step(a, b, fa, fb, 0, W, 80)
    if r.__class__ is tuple:
        a, b, fa, fb = r
        r = step(list(a), list(b), fa, fb, 80, W, 0)
    return r


def dive(g, s, e, W, limit):
    # Goal-directed 0-1 search from s to e. A move that brings us closer to
    # e (in rows + columns) costs 0, any other move costs 1, so the path
    # length is h0 + 2 * cost. Each cost level is explored depth first, which
    # in an open grid walks almost straight to e.
    # Returns the cost, -1 if e is unreachable, -2 if `limit` pops ran out.
    ec = e % W
    lo = e - ec
    hi = lo + W
    sc = s % W
    # line[c]: the cell of column c on the straight line from s to e. The
    # dive prefers the move that keeps it near this line, so it does not run
    # into e's row or column early (where a single wall would block it).
    # This only orders the search; it never changes the answer.
    down = lo > s
    if sc != ec:
        num = (lo - s + sc) // W
        den = ec - sc
        base = s - sc
        line = [base + ((c - sc) * num // den) * W + c for c in range(W)]
    else:
        line = [0] * W
    g[s] = 0
    cur = [s]
    push = cur.append
    pop = cur.pop
    done = []
    rec = done.append
    k = 0
    for _ in range(limit):
        if not cur:
            # Level k is exhausted: every open neighbour not yet reached
            # needs exactly one more costly move.
            for i in done:
                for j in (i + 1, i - 1, i + W, i - W):
                    if g[j]:
                        g[j] = 0
                        push(j)
            if not cur:
                return -1
            done.clear()
            k += 1
        i = pop()
        rec(i)
        c = i % W
        # jh / jv: the horizontal / vertical move towards e (0 = none; cell
        # 0 is padding, never open).
        if c < ec:
            jh = i + 1
        elif c > ec:
            jh = i - 1
        else:
            jh = 0
        if i < lo:
            jv = i + W
        elif i >= hi:
            jv = i - W
        else:
            if i == e:
                return k
            jv = 0
        if (i < line[c]) == down:
            if g[jh]:
                g[jh] = 0
                push(jh)
            if g[jv]:
                g[jv] = 0
                push(jv)
        else:
            if g[jv]:
                g[jv] = 0
                push(jv)
            if g[jh]:
                g[jh] = 0
                push(jh)
    return -2


def solve(D, T, lo, hi):
    # D[lo:hi]: one maze, rows joined by b'\n', no trailing newline.
    # T: the same bytes with open cells turned to 1 and all others to 0.
    # Fresh memory is slow to touch, so a maze gets two working arrays and
    # no other copy: a clean grid is copied back in place from T.
    n = D.find(b'\n', lo, hi)
    if n < 0:
        n = hi
    n -= lo
    W = n + 1
    s = D.find(b'S', lo, hi) - lo
    e = D.find(b'E', lo, hi) - lo
    sc = s % W
    ec = e % W
    dc = abs(sc - ec)
    dr = abs(s // W - e // W)
    h0 = dr + dc
    walls = D.count(b'#', lo, hi)
    if not walls:
        return h0
    # The newline ending each row is the left/right sentinel wall; one
    # padding row above and one below close the grid, so no bounds checks.
    pad = bytes(W)
    src = memoryview(T)[lo:hi]
    a = bytearray().join((pad, src, pad))
    b = a[:]
    v = W + hi - lo
    S = s + W
    E = e + W
    a[S] = 0
    b[E] = 0
    # A few levels from both ends settle the easy cases at once: S next to
    # E, or either of them shut inside a small region.
    r = meet(a, b, [S], [E], 0, W, 8)
    if r.__class__ is not tuple:
        return r
    if walls * 16 < (hi - lo) * 5:
        # Sparse walls. A full row of walls strictly between S's and E's
        # rows, or a full column strictly between their columns, cuts the
        # grid in two.
        x = lo + min(s, e)
        y = lo + max(s, e)
        if D.find(b'\n' + b'#' * n + b'\n', x, y) >= 0:
            return -1
        y = lo + max(sc, ec)
        c = D.find(b'#', lo + min(sc, ec) + 1, y)
        while c >= 0:
            if 1 not in T[c:hi:W]:
                return -1
            c = D.find(b'#', c + 1, y)
        # Try the dive, from S and then from E, on a budget. When S and E
        # are nearly in line the dive only has to explore a thin band, so
        # it is given more room there.
        a[W:v] = src
        if dr * 8 < dc or dc * 8 < dr:
            k = dive(a, S, E, W, 16 * h0 + 64)
        else:
            k = dive(a, S, E, W, 2 * h0 + 64)
            if k == -2:
                a[W:v] = src
                k = dive(a, E, S, W, 4 * h0 + 64)
        if k > -2:
            return h0 + 2 * k if k >= 0 else -1
    a[W:v] = src
    b[W:v] = src
    # Lattice maze? Look for a row parity and a column parity on which every
    # cell is a wall (the pillars between rooms). S and E are open, so their
    # own parity cannot be it.
    ps = (s // W & 1) * 2 + (sc & 1)
    pe = (e // W & 1) * 2 + (ec & 1)
    for q in (0, 3, 1, 2):
        if q == ps or q == pe:
            continue
        p = q & 1
        for x in range(lo + (q >> 1) * W + p, hi, W + W):
            if 1 in T[x:x - p + n:2]:
                break
        else:
            # Pillars found. A cell sharing the pillars' row or column
            # parity lies between two rooms: start from its open
            # neighbours (all rooms) and count one move for it. S and E
            # are more than 8 moves apart here, so the two never collide.
            fa = [S]
            off = 0
            if (ps ^ q) != 3:
                fa = [j for j in (S + 1, S - 1, S + W, S - W) if a[j]]
                off = 1
            fb = [E]
            if (pe ^ q) != 3:
                fb = [j for j in (E + 1, E - 1, E + W, E - W) if a[j]]
                off += 1
            for j in fa:
                a[j] = 0
            for j in fb:
                b[j] = 0
            r = finish(hop, a, b, fa, fb, W)
            return r + off if r > 0 else r
    a[S] = 0
    b[E] = 0
    return finish(meet, a, b, [S], [E], W)


def main():
    ind = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    outd = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    for name in os.listdir(ind):
        if not name.endswith('.in'):
            continue
        with open(os.path.join(ind, name), 'rb') as f:
            D = f.read()
        if b'\r' in D:
            D = D.replace(b'\r', b'')
        T = D.translate(OPEN)
        end = len(D)
        while end and D[end - 1] == 10:
            end -= 1
        out = []
        lo = 0
        while lo < end:
            if D[lo] == 10:
                lo += 1
                continue
            hi = D.find(b'\n\n', lo, end)
            if hi < 0:
                hi = end
            out.append(str(solve(D, T, lo, hi)))
            lo = hi + 2
        with open(os.path.join(outd, name[:-3] + '.out'), 'wb') as f:
            f.write(('\n'.join(out) + '\n').encode())
    # Every answer is written and its file closed: leave at once instead of
    # paying for the interpreter to tear down each module and buffer.
    os._exit(0)


main()
