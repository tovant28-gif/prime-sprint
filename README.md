# Prime Sprint: Fastest Prime Counter

[![Make.fun Competition](https://make.fun/bounty/u-jolly-walrus-51-7365-prime-sprint-fastest-prime-ad3deada/competition.svg)](https://make.fun/bounty/u-jolly-walrus-51-7365-prime-sprint-fastest-prime-ad3deada)
[![Make.fun Rank](https://make.fun/repos/tovant28-gif/prime-sprint/rank.svg)](https://make.fun/bounty/u-jolly-walrus-51-7365-prime-sprint-fastest-prime-ad3deada)
[![Make.fun Reward](https://make.fun/repos/tovant28-gif/prime-sprint/reward.svg)](https://make.fun/bounty/u-jolly-walrus-51-7365-prime-sprint-fastest-prime-ad3deada)

One number in, one number out: how many primes are less than or equal to N?

Entry for the [Prime Sprint: Fastest Prime Counter](https://make.fun/bounty/u-jolly-walrus-51-7365-prime-sprint-fastest-prime-ad3deada) bounty on [make.fun](https://make.fun). A single Python 3.13 program, `main.py`, standard library only.

## Method

Meissel–Lehmer prime counting: `pi(x)` from `phi(x, a)` plus the P2
correction sums, with `a = pi(x^1/4)`. The speed comes from:

- `phi(x, s)` for `s <= 6` answered in O(1) from a table with period
  30030 (2·3·5·7·11·13); larger `s` recurse with a per-`s` memo dict.
- `pi(x)` for `x` up to `N // p_{a+1}` (≈ 5.6M at N = 10^9) answered by
  counting set bits in an odd-only sieve bytearray — block popcounts
  precomputed with C-level `bytes.count`, one short partial count per query.
- Odd-only bytearray sieves filled with C-level slice assignments.

No answer tables: every value is computed from the N given at run time.

## Protocol

Run once per test case. Reads N from the single file in `/input`
(`<id>.in`) and writes `pi(N)` to `/output/<id>.out`. Standard input is
closed and standard output is not read. For a local check, set
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`, or pipe N on stdin (then it
prints the answer).

## Correctness

Checked against known values and two independent methods (a direct
sieve and a Lucy–Hedgehog counter):

| N | pi(N) |
|---|---|
| 1 | 0 |
| 2 | 1 |
| 10 | 4 |
| 1,000,000 | 78,498 |
| 1,000,000,000 | 50,847,534 |
| 940,411,208 | 47,967,341 |

## Speed (this VM, CPython 3.12, in-process, min of 5 runs)

| N | time |
|---|---|
| 10^6 | ~0.001 s |
| 5×10^7 | ~0.085 s |
| 3×10^8 | ~0.21 s |
| 10^9 | ~0.09 s |
| 940,411,208 | ~0.19 s |

Well inside the 2.5 s cap for the largest hidden tests. (This VM is
heavily throttled, so repeat runs vary a lot — the minimum is the
meaningful number. A fresh process adds ~0.3–0.5 s of Python start-up
on this VM, the same for every entry; the grader's null-entry control
accounts for that.)

## License

MIT — see [LICENSE](LICENSE).
