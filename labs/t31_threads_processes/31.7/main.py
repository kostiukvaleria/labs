#!/usr/bin/env python3
from __future__ import annotations

import argparse
import dataclasses
import json
import random
import typing as t


@dataclasses.dataclass
class CashierState:
    active: bool = True
    on_break_until: float = 0.0


def _json(obj: t.Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def _rebalance_to_reserve(queues: list[int], states: list[CashierState], m: int) -> None:
    reserve_idxs = [i for i in range(m, len(states)) if states[i].active]
    if not reserve_idxs or m <= 0:
        return
    for _ in range(10):
        longest = max(range(0, m), key=lambda i: queues[i])
        emptiest = min(reserve_idxs, key=lambda i: queues[i])
        if queues[longest] <= queues[emptiest] + 1:
            return
        queues[longest] -= 1
        queues[emptiest] += 1


def run_once_simulated(
    m: int,
    k: int,
    t1: int,
    t2: int,
    t3: int,
    t4: int,
    sim_seconds: int,
    threshold: int,
    reserve: int,
    rng: random.Random,
    tick: float = 0.1,
) -> int:
    queues = [0 for _ in range(m + reserve)]
    states = [CashierState(active=True) for _ in range(m)] + [CashierState(active=False) for _ in range(reserve)]

    for i in range(k):
        queues[i % max(1, m)] += 1

    service_rem = [0.0 for _ in range(m + reserve)]
    now = 0.0
    next_arrival = now + rng.randint(1, t1)
    next_break = now + rng.randint(1, t3)
    max_q = max(queues) if queues else 0

    steps = int(sim_seconds / tick) if sim_seconds > 0 else 0
    for _ in range(steps):
        if now >= next_arrival:
            enabled = [i for i, st in enumerate(states) if st.active]
            idx = min(enabled, key=lambda i: queues[i]) if enabled else 0
            queues[idx] += 1
            next_arrival = now + rng.randint(1, t1)

        if now >= next_break and m > 0:
            cid = rng.randrange(0, m)
            states[cid].on_break_until = now + rng.randint(1, t4)
            next_break = now + rng.randint(1, t3)

        for i in range(m, m + reserve):
            if not states[i].active and max(queues[:m] or [0]) >= threshold:
                states[i].active = True

        _rebalance_to_reserve(queues, states, m)

        for i, st in enumerate(states):
            if not st.active:
                continue
            if i < m and st.on_break_until > now:
                continue
            if queues[i] <= 0:
                continue
            if service_rem[i] <= 0:
                service_rem[i] = float(rng.randint(1, t2))
            service_rem[i] -= tick
            if service_rem[i] <= 0:
                queues[i] -= 1

        max_q = max(max_q, max(queues) if queues else 0)
        now += tick
    return max_q


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, required=True)
    ap.add_argument("--m", type=int, required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--t1", type=int, required=True)
    ap.add_argument("--t2", type=int, required=True)
    ap.add_argument("--t3", type=int, required=True)
    ap.add_argument("--t4", type=int, required=True)
    ap.add_argument("--lmax", type=int, required=True)
    ap.add_argument("--sim-seconds", type=int, default=20)
    ap.add_argument("--threshold-min", type=int, default=1)
    ap.add_argument("--threshold-max", type=int, default=15)
    ap.add_argument("--max-reserve", type=int, default=5)
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    best: dict[str, t.Any] | None = None
    for threshold in range(args.threshold_min, args.threshold_max + 1):
        for reserve in range(0, args.max_reserve + 1):
            max_seen = 0
            ok = True
            for trial_idx in range(args.trials):
                trial_seed = (int(args.seed or 0) + threshold * 1009 + reserve * 9173 + trial_idx * 1000003) & 0xFFFFFFFF
                rng = random.Random(trial_seed)
                max_q = run_once_simulated(args.m, args.k, args.t1, args.t2, args.t3, args.t4, args.sim_seconds, threshold, reserve, rng)
                max_seen = max(max_seen, max_q)
                if max_q > args.lmax:
                    ok = False
                    break
            if ok:
                best = {"threshold": threshold, "reserve_cashiers": reserve, "max_queue_observed": max_seen}
                break
        if best:
            break

    print(
        _json(
            {
                "params": {"N": args.N, "m": args.m, "k": args.k, "t1": args.t1, "t2": args.t2, "t3": args.t3, "t4": args.t4, "lmax": args.lmax},
                "best": best,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
