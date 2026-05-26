#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import socket
import struct
import threading
import traceback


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


def _safe_filename(name: str) -> str:
    name = os.path.basename(name).strip().replace("\x00", "")
    return name or "upload.bin"


def _handle(conn: socket.socket, addr: tuple[str, int], out_dir: str) -> None:
    with conn:
        try:
            meta = json.loads(_recv_frame(conn).decode("utf-8"))
            filename = _safe_filename(str(meta.get("filename", "")))
            size = int(meta.get("size", 0))
            if size < 0:
                raise ValueError("Invalid size")
            os.makedirs(out_dir, exist_ok=True)
            target = os.path.join(out_dir, filename)
            tmp = target + ".part"
            received = 0
            with open(tmp, "wb") as f:
                while received < size:
                    chunk = conn.recv(min(65536, size - received))
                    if not chunk:
                        raise ConnectionError("Socket closed during upload")
                    f.write(chunk)
                    received += len(chunk)
            os.replace(tmp, target)
            _send_frame(conn, json.dumps({"ok": True, "saved_as": filename}).encode("utf-8"))
            print(f"[25.6 server] {addr} uploaded {filename} ({size} bytes)")
        except Exception as e:
            if isinstance(e, (ValueError, ConnectionError)):
                print(f"[25.6 server] error with {addr}: {e}")
            else:
                print(f"[25.6 server] error with {addr}: {e}\n{traceback.format_exc()}")
            try:
                _send_frame(conn, json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
            except Exception:
                pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5006)
    ap.add_argument("--out-dir", default="uploads")
    args = ap.parse_args()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((args.host, args.port))
        srv.listen()
        print(f"[25.6 server] listening on {args.host}:{args.port}, out-dir={args.out_dir}")
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=_handle, args=(conn, addr, args.out_dir), daemon=True).start()


if __name__ == "__main__":
    raise SystemExit(main())
