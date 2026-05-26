#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import socket
import struct


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Socket closed")
        buf.extend(chunk)
    return bytes(buf)


def _send_frame(sock: socket.socket, payload: bytes) -> None:
    sock.sendall(struct.pack("!I", len(payload)))
    sock.sendall(payload)


def _recv_frame(sock: socket.socket) -> bytes:
    (size,) = struct.unpack("!I", _recv_exact(sock, 4))
    return _recv_exact(sock, size)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5002)
    args = ap.parse_args()

    print("[25.2 client] enter expressions; empty line to exit")
    with socket.create_connection((args.host, args.port)) as sock:
        while True:
            expr = input("> ").strip()
            if not expr:
                return 0
            _send_frame(sock, json.dumps({"expr": expr}).encode("utf-8"))
            resp = json.loads(_recv_frame(sock).decode("utf-8"))
            if resp.get("ok"):
                print(resp["value"])
            else:
                print(f"ERROR: {resp.get('error')}")


if __name__ == "__main__":
    raise SystemExit(main())

