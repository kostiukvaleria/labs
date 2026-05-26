#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import typing as t


def _json(obj: t.Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def simulate_once(N: int, m: int, t: int, t1: int, X: int, rng: random.Random) -> bool:
    arrivals = [rng.uniform(-X, 0.0) for _ in range(N)]
    arrivals.sort()
    next_free = [-t * 1.0 for _ in range(m)]
    for a in arrivals:
        idx = min(range(m), key=lambda i: next_free[i])
        start = max(a, next_free[idx], -t * 1.0)
        duration = rng.randint(1, t1)
        next_free[idx] = start + duration
    return max(next_free) <= 0.0


def prob_ok(N: int, m: int, t: int, t1: int, X: int, trials: int, seed: int | None) -> float:
    """
    Оцінка імовірності встигнути для заданого X.
    Використовує детерміновані підсіди на кожен trial, щоб результат був стабільний для тестів.
    """
    base = int(seed or 0)
    ok = 0
    for i in range(trials):
        trial_seed = (base + i * 1_000_003 + X * 9_179) & 0xFFFFFFFF
        rng = random.Random(trial_seed)
        if simulate_once(N, m, t, t1, X, rng):
            ok += 1
    return ok / trials if trials > 0 else 0.0


def find_min_x(N: int, m: int, t: int, t1: int, trials: int, seed: int | None, target_p: float = 0.9) -> dict[str, t.Any]:
    """
    Повертає:
    - {"best": {"X": ..., "p": ...}} якщо знайдено X з p>=target_p
    - або {"best": None, "p_at_hi": ..., "hi": ...} якщо навіть при збільшеній межі p < target_p
    """
    lo = 1
    hi = max(1, t * 3 + t1 * (N // max(1, m)))

    cap = max(hi, t) * 64
    p_hi = prob_ok(N, m, t, t1, hi, trials, seed)
    while p_hi < target_p and hi < cap:
        hi *= 2
        p_hi = prob_ok(N, m, t, t1, hi, trials, seed)

    if p_hi < target_p:
        return {"best": None, "p_at_hi": p_hi, "hi": hi}

    best = None
    while lo <= hi:
        mid = (lo + hi) // 2
        p = prob_ok(N, m, t, t1, mid, trials, seed)
        if p >= target_p:
            best = {"X": mid, "p": p}
            hi = mid - 1
        else:
            lo = mid + 1
    return {"best": best}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, required=True)
    ap.add_argument("--m", type=int, required=True)
    ap.add_argument("--t", type=int, required=True, help="турнікети відкриті з моменту -t (сек)")
    ap.add_argument("--t1", type=int, required=True, help="час проходу: randint(1,t1)")
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    result = find_min_x(args.N, args.m, args.t, args.t1, args.trials, args.seed, target_p=0.9)
    if result.get("best") is None:
        print(_json({**result, "note": "X у секундах до початку матчу"}))
    else:
        print(_json({"best": result["best"], "note": "X у секундах до початку матчу"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
