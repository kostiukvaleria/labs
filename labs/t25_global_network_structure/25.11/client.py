#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import socket
import struct
import threading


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
    ap.add_argument("--port", type=int, default=5011)
    args = ap.parse_args()

    stop = threading.Event()
    my_turn = threading.Event()
    my_turn.clear()

    def reader(sock: socket.socket) -> None:
        while not stop.is_set():
            try:
                payload = _recv_frame(sock)
            except Exception:
                stop.set()
                return
            try:
                msg = json.loads(payload.decode("utf-8"))
            except Exception:
                continue
            tpe = msg.get("type")
            if tpe == "msg":
                print(f"[from {msg.get('from')}] {msg.get('text')}")
            elif tpe == "info":
                print(f"[info] {msg.get('text')}")
            elif tpe == "hello":
                print(f"[hello] client_id={msg.get('client_id')}")
            elif tpe == "error":
                print(f"[error] {msg.get('error')}")
            elif tpe == "turn":
                if msg.get("your_turn"):
                    my_turn.set()
                    print("[turn] your turn")
                else:
                    my_turn.clear()
                    note = msg.get("note")
                    print(f"[turn] wait{': ' + str(note) if note else ''}")

    try:
        sock = socket.create_connection((args.host, args.port))
    except OSError as e:
        print(f"[error] connect failed: {e}")
        return 2

    with sock:
        threading.Thread(target=reader, args=(sock,), daemon=True).start()
        print("[25.11 client] messages are turn-based; empty line to exit")
        while not stop.is_set():
            if not my_turn.wait(timeout=0.2):
                continue
            print("[turn] type your message and press Enter")
            text = input("> ").rstrip("\n")
            if not text:
                stop.set()
                return 0
            _send_frame(sock, json.dumps({"type": "msg", "text": text}, ensure_ascii=False).encode("utf-8"))
            my_turn.clear()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
