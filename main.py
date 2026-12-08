#!/usr/bin/env python3
"""Exact 0/1 knapsack solver.

make.fun bounty: 0/1 Knapsack Blitz - Fastest Solver Wins
(u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Usage: python3 main.py [input_dir] [output_dir]
Defaults: /input and /output (the harness layout). Reads the single
<input>/<id>.in file, writes one answer per case to <output>/<id>.out.

       python3 main.py --verify   # self-check the solver against brute
                                  # force on seeded small cases; exit 0
                                  # when every case matches
       python3 main.py --help     # print this usage

Method, per case (exact, no heuristics, no approximations):
  1. drop items heavier than W and items of value 0 (they cannot help);
  2. if every usable item fits, the answer is the sum of their values;
  3. otherwise pick the cheapest exact method the case's bounds allow:
       - capacity DP  (n * W small),
       - value DP     (n * sum(values) small),
       - meet in the middle (n <= 30),
       - Pareto frontier (defensive fallback; the brief guarantees
         every case meets at least one of the four bounds).
  A per-weight cap (at most floor(W / w) items of weight w can ever fit,
  so only the most valuable that many are kept) shrinks the capacity-DP
  work when there are far more items than capacity slots.

Standard library only; deterministic; no network; no I/O besides the
input file and the output file.
"""

import os
import sys
from bisect import bisect_right
from itertools import accumulate

INF = 1 << 62
BOUND = 2_000_000


# ---------------------------------------------------------------- capacity DP

def _cap_dp_loop(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        for c in range(W, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
    return dp[W]


def _cap_dp_vec(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        shifted = [x + v for x in dp[:W + 1 - w]]
        dp[w:] = [a if a >= b else b for a, b in zip(dp[w:], shifted)]
    return dp[W]


def cap_dp(items, W):
    # At most W // w items of weight w can fit in capacity W, so per
    # weight class only the most valuable that many can ever be used.
    # This is exact: any feasible solution uses at most W // w items of
    # weight w, and swapping them for the most valuable ones of that
    # weight never lowers the value.
    if len(items) > W > 0:
        by_w = {}
        for w, v in items:
            by_w.setdefault(w, []).append(v)
        reduced = []
        for w, vals in by_w.items():
            k = W // w
            if len(vals) > k:
                vals.sort(reverse=True)
                vals = vals[:k]
            reduced.extend((w, v) for v in vals)
        items = reduced
    if W < 256:
        return _cap_dp_loop(items, W)
    return _cap_dp_vec(items, W)


# -------------------------------------------------------------------- value DP

def _best_value(best, W):
    # c[x] = min weight to reach value >= x; non-decreasing in x.
    c = list(accumulate(best[::-1], min))[::-1]
    return bisect_right(c, W) - 1


def _val_dp_loop(items, W, total_v):
    best = [INF] * (total_v + 1)
    best[0] = 0
    for w, v in items:
        for x in range(total_v, v - 1, -1):
            nw = best[x - v] + w
            if nw < best[x]:
                best[x] = nw
    return _best_value(best, W)


def _val_dp_vec(items, W, total_v):
    best = [INF] * (total_v + 1)
    best[0] = 0
    for w, v in items:
        shifted = [x + w for x in best[:total_v + 1 - v]]
        best[v:] = [a if a <= b else b for a, b in zip(best[v:], shifted)]
    return _best_value(best, W)


def val_dp(items, W, total_v):
    if total_v < 256:
        return _val_dp_loop(items, W, total_v)
    return _val_dp_vec(items, W, total_v)


# --------------------------------------------------------- meet in the middle

def _subsets(part, W):
    subs = [(0, 0)]
    for w, v in part:
        subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
    # Prune dominated subsets: sort by weight asc, value desc, keep the
    # record-high values. A dropped subset is beaten on both axes by a
    # kept one, so it can never be part of an optimum.
    subs.sort(key=lambda t: (t[0], -t[1]))
    pruned = []
    best_v = -1
    for sw, sv in subs:
        if sv > best_v:
            pruned.append((sw, sv))
            best_v = sv
    return pruned


def mitm(items, W):
    half = len(items) // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    rw = [w for w, _ in right]
    rv = [v for _, v in right]
    ans = 0
    for w, v in left:
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


# ------------------------------------------------- Pareto frontier (fallback)

def frontier(items, W):
    front = [(0, 0)]  # (weight, value), weights asc, values strictly asc
    for w, v in items:
        cand = [(sw + w, sv + v) for sw, sv in front if sw + w <= W]
        if not cand:
            continue
        merged = sorted(front + cand)
        new = []
        best_v = -1
        for sw, sv in merged:
            if sv > best_v:
                new.append((sw, sv))
                best_v = sv
        front = new
    return front[-1][1]


# ------------------------------------------------------------------ per case

def solve_case(items, W):
    usable = []
    total_w = 0
    total_v = 0
    for w, v in items:
        if w <= W and v > 0:
            usable.append((w, v))
            total_w += w
            total_v += v
    if not usable:
        return 0
    if total_w <= W:
        return total_v
    n = len(usable)
    cap_ok = n * W <= BOUND
    val_ok = n * total_v <= BOUND
    mitm_ok = n <= 30
    cost_cap = n * (W + 1) if cap_ok else None
    cost_val = n * (total_v + 1) + total_v if val_ok else None
    cost_mitm = (1 << (n // 2)) * 8 + 1000 if mitm_ok else None
    if (cost_cap is not None
            and (cost_val is None or cost_cap <= cost_val)
            and (cost_mitm is None or cost_cap <= cost_mitm)):
        return cap_dp(usable, W)
    if cost_val is not None and (cost_mitm is None or cost_val <= cost_mitm):
        return val_dp(usable, W, total_v)
    if cost_mitm is not None:
        return mitm(usable, W)
    return frontier(usable, W)


# ------------------------------------------------------- self-check (--verify)

def _brute_force(items, W):
    # Exhaustive reference used only by --verify; never on the hot path.
    best = 0
    n = len(items)
    for mask in range(1 << n):
        w = v = 0
        for i in range(n):
            if mask >> i & 1:
                w += items[i][0]
                v += items[i][1]
        if w <= W and v > best:
            best = v
    return best


def _verify_cases():
    import random
    rng = random.Random(20261208)  # fixed seed: the check is deterministic
    cases = []
    for _ in range(500):
        n = rng.randint(0, 15)
        W = rng.randint(0, 50)
        cases.append(([(rng.randint(1, 30), rng.randint(0, 40))
                       for _ in range(n)], W))
    # Hand-picked edges: empty, zero capacity, overweight items, zero
    # values, everything fits.
    cases += [
        ([], 10),
        ([(1, 5), (2, 7)], 0),
        ([(11, 5), (12, 7)], 10),
        ([(2, 0), (3, 0)], 10),
        ([(10, 5), (20, 7)], 100),
    ]
    return cases


def verify():
    cases = _verify_cases()
    failed = 0
    for items, W in cases:
        if solve_case(items, W) != _brute_force(items, W):
            failed += 1
    total = len(cases)
    print(f"verify: {total - failed}/{total} cases passed")
    return 0 if failed == 0 else 1


# ----------------------------------------------------------------------- main

def main(argv):
    if len(argv) > 1 and argv[1] in ("--help", "-h"):
        print(__doc__.strip())
        return 0
    if len(argv) > 1 and argv[1] == "--verify":
        return verify()
    in_dir = argv[1] if len(argv) > 1 else "/input"
    out_dir = argv[2] if len(argv) > 2 else "/output"
    names = sorted(os.listdir(in_dir))
    in_name = next((nm for nm in names if nm.endswith(".in")), names[0])
    with open(os.path.join(in_dir, in_name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    if not nums:
        return
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        items = [(nums[idx + 2 * i], nums[idx + 2 * i + 1]) for i in range(n)]
        idx += 2 * n
        out.append(str(solve_case(items, W)))
    stem = in_name[:-3] if in_name.endswith(".in") else in_name
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "w") as f:
        f.write("\n".join(out))
        f.write("\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
