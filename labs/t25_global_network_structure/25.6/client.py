#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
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
    ap.add_argument("--port", type=int, default=5006)
    ap.add_argument("path")
    ap.add_argument("--remote-name", default=None)
    args = ap.parse_args()

    if not os.path.isfile(args.path):
        raise FileNotFoundError(args.path)
    filename = args.remote_name or os.path.basename(args.path)
    size = os.path.getsize(args.path)

    with socket.create_connection((args.host, args.port)) as sock:
        _send_frame(sock, json.dumps({"filename": filename, "size": size}).encode("utf-8"))
        with open(args.path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                sock.sendall(chunk)
        resp = json.loads(_recv_frame(sock).decode("utf-8"))
        print(json.dumps(resp, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

