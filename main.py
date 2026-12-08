"""Prime Sprint: count the primes up to N, as fast as pure Python allows.

Method: Meissel-Lehmer prime counting.

    pi(x) = phi(x, a) + (b + a - 2)(b - a + 1) / 2
            - sum_{i=a+1..b} pi(x / p_i)
            + sum_{i=a+1..c} sum_{j=i..pi(sqrt(x / p_i))} (pi(x / (p_i p_j)) - (j - 1))

where a = pi(x^1/4), b = pi(x^1/2), c = pi(x^1/3), p_i is the i-th prime
(1-based), and phi(x, s) counts the integers <= x that share no factor with
the first s primes.

Speed comes from three places:

* phi(x, s) for s <= 5 is answered in O(1) from a table with period
  2*3*5*7*11 = 2310, built once at import (kept small so the import stays
  cheap even for the tiny-N tests); s = 6 is one recurrence step away,
  and larger s recurse with a per-s memo dict, so each distinct (x, s)
  pair is evaluated once.
* pi(x) for x up to N // p_{a+1} (about 5.6M at N = 1e9) is answered by
  counting set bits in an odd-only sieve bytearray: block popcounts are
  precomputed with the C-level ``bytes.count``, and each query adds one
  short partial count.  pi(x) for x <= sqrt(N) is a plain list lookup.
* The sieves themselves are odd-only bytearrays filled with C-level
  slice assignments, so the 5.6M sieve costs about 0.1 s.

Protocol (per the bounty rules): the program is run once per test case.
It reads N from the single file in the input directory (/input/<id>.in,
or $MAKEFUN_INPUT_DIR when set for local testing) and writes pi(N) to
/output/<id>.out (or $MAKEFUN_OUTPUT_DIR).  Standard input is not used
and standard output is not read.  With no input directory present it
falls back to reading N from stdin and printing the answer, which is
handy for a quick manual check.

N is between 1 and 1,000,000,000.  pi(10^9) = 50847534.
Standard library only; no third-party code, no lookup tables of answers.
"""

import os
import sys
from itertools import accumulate
from math import isqrt

# --------------------------------------------------------------------------
# phi(x, s) for s <= 5 via a table of period 2310 = 2*3*5*7*11.
# _TBL[s][r] = phi(r, s) for r < 2310; _PHI_FULL[s] = phi(2310, s).
# The period is kept small on purpose: a 30030-period table costs more
# to build than it saves, and the table is built on every run, including
# the tiny-N tests with a 0.6 s cap.  s = 6 is one step of the recurrence
# away: phi(x, 6) = phi(x, 5) - phi(x // 13, 5).
# --------------------------------------------------------------------------
_P = 2310
_PRIMES5 = (2, 3, 5, 7, 11)
_TBL = [list(range(_P))]
for _s in range(1, 6):
    _p = _PRIMES5[_s - 1]
    _prev = _TBL[_s - 1]
    _TBL.append([_prev[_r] - _prev[_r // _p] for _r in range(_P)])
_PHI_FULL = [2310]
for _s in range(1, 6):
    _v = 2310
    for _p in _PRIMES5[:_s]:
        _v = _v // _p * (_p - 1)
    _PHI_FULL.append(_v)


def _icbrt(n):
    """Integer cube root: floor(n ** (1/3)), exact for n <= 10**9."""
    r = round(n ** (1 / 3))
    while (r + 1) ** 3 <= n:
        r += 1
    while r ** 3 > n:
        r -= 1
    return r


def _odd_sieve(limit):
    """Bytearray where index i is 1 iff the odd number 2*i+1 is prime
    (index 0, the number 1, is cleared).  Only odds are stored."""
    bs = bytearray(b"\x01") * ((limit + 1) // 2)
    bs[0] = 0
    for i in range(3, isqrt(limit) + 1, 2):
        if bs[i // 2]:
            start = i * i // 2
            bs[start:len(bs):i] = b"\x00" * ((len(bs) - start + i - 1) // i)
    return bs


def pi_count(n):
    """Number of primes <= n, for 1 <= n <= 10**9."""
    if n < 2:
        return 0
    sq = isqrt(n)

    # Primes up to sqrt(n) (needed for a, b, c and the P2 sums).
    bs = _odd_sieve(sq)
    primes = [2]
    primes.extend(2 * i + 1 for i in range(1, len(bs)) if bs[i])

    # a = pi(n**1/4); the largest pi() argument the P2 sum needs is
    # n // p_{a+1}, so sieve pi up to exactly that limit.
    q = isqrt(sq)
    a = 0
    while primes[a] <= q:
        a += 1
    limit = n // primes[a] + 1

    bl = _odd_sieve(limit)

    # pi(x) for x <= sqrt(n): prefix counts of the odd sieve.
    acc = list(accumulate(bl[:(sq + 1) // 2]))
    pis = [0, 0]
    pis.extend(1 + acc[(x - 1) // 2] for x in range(2, sq + 1))
    if n <= sq:
        return pis[n]

    # pi(w) for w up to `limit`: block popcounts (4096-byte blocks,
    # counted once with the C-level bytes.count) plus one short
    # partial count per query.
    block = 4096
    nblocks = (len(bl) + block - 1) // block
    bp = [0] * (nblocks + 1)
    running = 0
    for k in range(nblocks):
        running += bl.count(1, k * block, min((k + 1) * block, len(bl)))
        bp[k + 1] = running
    count1 = bl.count

    def pi_big(w):
        k = (w - 1) // 2
        blk = k // block
        return 1 + bp[blk] + count1(1, blk * block, k + 1)

    # phi(x, s), memoised per s.  The s <= 6 case is the period table.
    cache = [dict() for _ in range(a + 1)]
    tbl = _TBL
    phifull = _PHI_FULL
    pr = primes

    def phi(x, s):
        if s <= 5:
            return (x // 2310) * phifull[s] + tbl[s][x % 2310]
        if s == 6:
            y = x // 13
            return ((x // 2310) * phifull[5] + tbl[5][x % 2310]
                    - (y // 2310) * phifull[5] - tbl[5][y % 2310])
        p = pr[s - 1]
        if p >= x:
            return 1
        d = cache[s]
        v = d.get(x)
        if v is None:
            v = phi(x, s - 1) - phi(x // p, s - 1)
            d[x] = v
        return v

    b = pis[sq]
    c = pis[_icbrt(n)]
    total = phi(n, a) + (b + a - 2) * (b - a + 1) // 2
    for i in range(a, b):
        w = n // pr[i]
        total -= pi_big(w)
        if i < c:
            bi = pis[isqrt(w)]
            for j in range(i, bi):
                total -= pis[w // pr[j]] - j
    return total


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if in_dir is None and os.path.isdir("/input"):
        in_dir = "/input"
    if out_dir is None and os.path.isdir("/output"):
        out_dir = "/output"
    if in_dir is not None:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
        if not names:
            names = sorted(os.listdir(in_dir))
    if in_dir is not None and names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            n = int(f.read().strip())
        ans = pi_count(n)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        if out_dir is None:
            out_dir = "/output"
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, out_name), "w") as f:
            f.write(str(ans) + "\n")
    else:
        data = sys.stdin.buffer.read().strip()
        if data:
            sys.stdout.write(str(pi_count(int(data))) + "\n")


if __name__ == "__main__":
    main()
