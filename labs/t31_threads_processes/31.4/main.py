#!/usr/bin/env python3
from __future__ import annotations

import argparse
import random
import threading
import time
from collections import deque
import typing as t


class PriorityDeque(deque[str]):
    def push_normal(self, msg: str) -> None:
        self.append(msg)

    def push_priority(self, msg: str) -> None:
        self.appendleft(msg)

    def pop_next(self) -> str:
        return self.popleft()


def simulate_priority_order(
    count: int, seed: int | None, p_priority: float
) -> tuple[list[int], list[int]]:
    """
    Детермінована модель без sleep/threads.
    Повертає (arrival_ids, processed_ids) для перевірки пріоритетної обробки.
    """
    rng = random.Random(seed)
    dq: deque[int] = deque()
    arrivals: list[int] = []
    processed: list[int] = []
    for i in range(1, count + 1):
        arrivals.append(i)
        if rng.random() < p_priority:
            dq.appendleft(i)
        else:
            dq.append(i)
        processed.append(dq.popleft())
    while dq:
        processed.append(dq.popleft())
    return arrivals, processed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--t1", type=int, required=True, help="інтервал генерації: randint(1,t1)")
    ap.add_argument("--t2", type=int, required=True, help="час обробки: randint(1,t2)")
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--p-priority", type=float, default=0.25)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    dq = PriorityDeque()
    lock = threading.Lock()
    stop = threading.Event()

    def producer() -> None:
        for i in range(1, args.count + 1):
            time.sleep(rng.randint(1, args.t1))
            is_pri = rng.random() < args.p_priority
            msg = f"{'PRIORITY' if is_pri else 'normal'} msg#{i} at {time.time():.3f}"
            with lock:
                (dq.push_priority if is_pri else dq.push_normal)(msg)
        stop.set()

    def consumer() -> None:
        while True:
            with lock:
                msg = dq.pop_next() if len(dq) > 0 else None
            if msg is None:
                if stop.is_set():
                    return
                time.sleep(0.05)
                continue
            time.sleep(rng.randint(1, args.t2))
            print(f"[processed] {msg}")

    threading.Thread(target=producer, daemon=True).start()
    consumer()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
