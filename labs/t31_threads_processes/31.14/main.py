#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import random
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Event as MpEvent
from multiprocessing import Process


def generator_proc(catalog1: str, generate_files: int, file_kb: int, pattern_literal: str, stop: MpEvent, seed: int | None) -> None:
    if seed is not None:
        random.seed(seed + 1)
    words = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta"]
    for i in range(generate_files):
        if stop.is_set():
            return
        name = f"file_{i+1:04d}.txt"
        path = os.path.join(catalog1, name)
        total_bytes = file_kb * 1024
        inject = random.random() < 0.4
        inject_line = f"*** {pattern_literal} ***\n"
        with open(path, "w", encoding="utf-8") as f:
            written = 0
            if inject:
                f.write(inject_line)
                written += len(inject_line.encode("utf-8"))
            while written < total_bytes:
                line = " ".join(random.choice(words) for _ in range(12)) + "\n"
                f.write(line)
                written += len(line.encode("utf-8"))
        time.sleep(random.uniform(0.05, 0.3))


def check_and_move_file(path: str, pattern: str, catalog2: str, catalog3: str) -> str | None:
    """
    Перевіряє файл на наявність regex `pattern` і переміщує:
    - у catalog2 якщо знайдено
    - у catalog3 якщо не знайдено
    Повертає шлях нового розміщення або None якщо файл не існує.
    """
    if not os.path.isfile(path):
        return None
    rx = re.compile(pattern)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        found = any(rx.search(line) for line in f)
    target_dir = catalog2 if found else catalog3
    os.makedirs(target_dir, exist_ok=True)
    new_path = os.path.join(target_dir, os.path.basename(path))
    shutil.move(path, new_path)
    return new_path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog1", default="catalog1")
    ap.add_argument("--catalog2", default="catalog2")
    ap.add_argument("--catalog3", default="catalog3")
    ap.add_argument("--pattern", default=r"TARGET", help="regex pattern")
    ap.add_argument("--pattern-literal", default="TARGET", help="text injected by generator (not regex)")
    ap.add_argument("--pool-n", type=int, default=4)
    ap.add_argument("--generate-files", type=int, default=20)
    ap.add_argument("--file-kb", type=int, default=256)
    ap.add_argument("--scan-interval", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    os.makedirs(args.catalog1, exist_ok=True)
    os.makedirs(args.catalog2, exist_ok=True)
    os.makedirs(args.catalog3, exist_ok=True)

    stop = MpEvent()
    gen = Process(
        target=generator_proc,
        args=(args.catalog1, args.generate_files, args.file_kb, args.pattern_literal, stop, args.seed),
        daemon=True,
    )
    gen.start()

    seen: set[str] = set()
    def check_and_move(path: str) -> None:
        try:
            check_and_move_file(path, args.pattern, args.catalog2, args.catalog3)
        except Exception as e:
            print(f"[31.14] failed to process {path}: {e}")

    try:
        with ThreadPoolExecutor(max_workers=args.pool_n) as ex:
            while True:
                for name in os.listdir(args.catalog1):
                    path = os.path.join(args.catalog1, name)
                    if not os.path.isfile(path) or path in seen:
                        continue
                    seen.add(path)
                    ex.submit(check_and_move, path)
                time.sleep(args.scan_interval)
    except KeyboardInterrupt:
        stop.set()
    finally:
        stop.set()
        gen.join(timeout=2.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
