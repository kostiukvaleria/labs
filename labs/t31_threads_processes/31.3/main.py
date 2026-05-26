#!/usr/bin/env python3
from __future__ import annotations

import argparse
import queue
import random
import threading
import time
import typing as t


def simulate_order(count: int, seed: int | None, t1: int, t2: int) -> list[int]:
    """
    Детермінована модель без sleep/threads: повертає порядок обробки (id повідомлень).
    Для черги FIFO порядок обробки має дорівнювати порядку надходження.
    """
    rng = random.Random(seed)
    arrival = 0.0
    events: list[tuple[float, int]] = []
    for i in range(1, count + 1):
        arrival += rng.randint(1, t1)
        events.append((arrival, i))
    events.sort()
    return [i for _, i in events]


def run_threaded(t1: int, t2: int, count: int, seed: int | None) -> None:
    rng = random.Random(seed)
    q: queue.Queue[str] = queue.Queue()
    stop = threading.Event()

    def producer() -> None:
        for i in range(1, count + 1):
            time.sleep(rng.randint(1, t1))
            q.put(f"msg#{i} at {time.time():.3f}")
        stop.set()

    def consumer() -> None:
        while not (stop.is_set() and q.empty()):
            try:
                msg = q.get(timeout=0.2)
            except queue.Empty:
                continue
            time.sleep(rng.randint(1, t2))
            print(f"[processed] {msg}")
            q.task_done()

    tp = threading.Thread(target=producer, daemon=True)
    tc = threading.Thread(target=consumer, daemon=True)
    tp.start()
    tc.start()
    tp.join()
    tc.join()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--t1", type=int, required=True, help="інтервал генерації: randint(1,t1)")
    ap.add_argument("--t2", type=int, required=True, help="час обробки: randint(1,t2)")
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    run_threaded(args.t1, args.t2, args.count, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
