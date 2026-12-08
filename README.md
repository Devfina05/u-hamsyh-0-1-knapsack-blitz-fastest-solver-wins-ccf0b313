[![make.fun competition](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/badge.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![make.fun rank](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![make.fun reward](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

# 0/1 Knapsack Blitz: Fastest Solver Wins

Exact 0/1 knapsack solver in Python 3.13 (standard library only), built for the
[make.fun bounty](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
by [Devfina05](https://github.com/Devfina05).

`main.py` reads a batch of cases from `/input/<id>.in` and writes one optimal
value per case to `/output/<id>.out`. Input format: first line `T`, then per
case a line `N W` followed by `N` lines `weight value`. Every answer is the
exact optimal integer value — no heuristics, no approximations.

## Algorithm

Per case, the solver dispatches to the cheapest exact method the case's
bounds allow:

1. **Drop useless items** — heavier than `W`, or value `0`.
2. **All-fit** — if every usable item fits, the answer is the sum of values.
3. **Capacity DP** — when `n * W <= 2,000,000`. Two implementations, picked
   by size: a tight reversed loop for small `W`, and a slice/list-comprehension
   vector update for large `W`. A per-weight cap (at most `W // w` items of
   weight `w` can ever fit, so only the most valuable that many are kept)
   shrinks the work sharply when there are far more items than capacity
   slots — exact, because any feasible solution uses at most that many items
   of one weight.
4. **Value DP** — when `n * sum(values) <= 2,000,000`: minimum weight for
   each exact value, then the largest value whose weight fits (found with a
   suffix-minimum + binary search, all C-level).
5. **Meet in the middle** — when `n <= 30`: subset sums per half, dominated
   subsets pruned, binary search for the best complement.
6. **Pareto frontier** — defensive fallback (the brief guarantees every case
   meets one of the four bounds above).

Edge cases handled: `N = 0`, `W = 0`, every item too heavy, zero-value items,
duplicate/equal items (no dominance filtering — dropping a "dominated" item
would be wrong when both copies fit), exact fits, `W` up to `10^18`,
weights up to `10^12`, values up to `10^9`.

## Benchmarks

Timed locally (Python 3.12.3 on this VM; graders run Python 3.13 at roughly
4–5× a fast laptop, caps 1.0–1.6 s per test). All answers verified against an
independently written textbook reference solver, plus 3,000 random small
cases against brute-force enumeration and all 4 public examples
(`ex1-brief`, `ex2-brief`, `ex3-edges`, `p1-practice` — all match).

| Hidden-like test | Time (local) | Cap |
| --- | --- | --- |
| 16 hand-made edge cases | 66 ms | 1.0 s |
| 1,500 small random cases | 50 ms | 1.5 s |
| 3 × 15,000 items, all fit | 69 ms | 1.5 s |
| N = 20,000, W = 4,000 (250 usable) | 97 ms | 1.5 s |
| 40 mixed cases | 50 ms | 1.5 s |
| 3 meet-in-the-middle cases (N = 26/28/30) | 165 ms | 1.6 s |
| N = 150, W = 8,000 (1.2M cells) | 104 ms | 1.6 s |
| N = 20,000, W = 60 (1.2M cells) | 59 ms | 1.6 s |
| 20 cases, N = 80–120, W = 500–800 | 106 ms | 1.6 s |
| 2 × N = 500, values 1–4 | 156 ms | 1.6 s |

Deterministic: two runs write byte-identical outputs.

## Layout

- `main.py` — the whole solver (the entry)
- `LICENSE` — MIT
