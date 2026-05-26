#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import socket
import struct
import threading
import traceback
import typing as t


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        try:
            chunk = sock.recv(n - len(buf))
        except OSError as e:
            raise ConnectionError("Socket error") from e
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


def _now_iso() -> str:
    return dt.datetime.now().replace(microsecond=0).isoformat()


class TurnBasedRelay:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._clients: dict[int, socket.socket] = {}
        self._next_id = 1
        self._turn: int | None = None

    def accept_connection(self, conn: socket.socket, addr: tuple[str, int]) -> int | None:
        with self._lock:
            cid = self._next_id
            self._next_id += 1
            if len(self._clients) >= 2:
                self._send_raw(conn, {"type": "error", "error": "Server full"})
                try:
                    conn.close()
                except Exception:
                    pass
                return None
            self._clients[cid] = conn

        threading.Thread(target=self._handle, args=(cid, conn, addr), daemon=True).start()
        self.broadcast(0, {"type": "info", "text": f"Client #{cid} connected"})
        return cid

    def broadcast(self, sender_id: int, msg: dict[str, t.Any]) -> None:
        with self._lock:
            targets = [cid for cid in self._clients.keys() if cid != sender_id]
            if not targets:
                return
            payload = json.dumps(msg, ensure_ascii=False).encode("utf-8")
            for cid in targets:
                try:
                    with self._send_lock:
                        _send_frame(self._clients[cid], payload)
                except Exception:
                    pass

    def _send_raw(self, sock: socket.socket, msg: dict[str, t.Any]) -> None:
        payload = json.dumps(msg, ensure_ascii=False).encode("utf-8")
        with self._send_lock:
            _send_frame(sock, payload)

    def send_to(self, cid: int, msg: dict[str, t.Any]) -> None:
        with self._lock:
            sock = self._clients.get(cid)
        if sock is None:
            return
        try:
            self._send_raw(sock, msg)
        except Exception:
            pass

    def _other_client_id(self, cid: int) -> int | None:
        with self._lock:
            ids = [x for x in self._clients.keys() if x != cid]
        return ids[0] if ids else None

    def _update_turn_state(self) -> None:
        with self._lock:
            ids = sorted(self._clients.keys())
            if len(ids) < 2:
                self._turn = None
        if len(ids) < 2:
            for cid in ids:
                self.send_to(cid, {"type": "turn", "your_turn": False, "note": "Очікування другого клієнта"})
            return

        with self._lock:
            if self._turn not in ids:
                self._turn = ids[0]
            turn = self._turn
        for cid in ids:
            self.send_to(cid, {"type": "turn", "your_turn": cid == turn})

    def _handle(self, cid: int, conn: socket.socket, addr: tuple[str, int]) -> None:
        with conn:
            try:
                self._send_raw(conn, {"type": "hello", "client_id": cid})
                self._update_turn_state()
                while True:
                    try:
                        payload = _recv_frame(conn)
                    except ConnectionError:
                        return
                    msg = json.loads(payload.decode("utf-8"))
                    if msg.get("type") != "msg":
                        continue
                    text = str(msg.get("text", ""))
                    with self._lock:
                        current_turn = self._turn
                    if current_turn is None:
                        self.send_to(cid, {"type": "error", "error": "Потрібно 2 клієнти для обміну"})
                        continue
                    if cid != current_turn:
                        self.send_to(cid, {"type": "error", "error": "Зараз не ваш хід"})
                        continue
                    other = self._other_client_id(cid)
                    if other is None:
                        self.send_to(cid, {"type": "error", "error": "Другий клієнт відсутній"})
                        continue
                    self.send_to(other, {"type": "msg", "from": cid, "text": text, "ts": _now_iso()})
                    with self._lock:
                        self._turn = other
                    self._update_turn_state()
            except Exception:
                print(f"[25.11 server] error with {addr}\n{traceback.format_exc()}")
            finally:
                with self._lock:
                    self._clients.pop(cid, None)
                    if self._turn == cid:
                        self._turn = None
                self.broadcast(0, {"type": "info", "text": f"Client #{cid} disconnected"})
                self._update_turn_state()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5011)
    args = ap.parse_args()

    relay = TurnBasedRelay()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((args.host, args.port))
        srv.listen()
        print(f"[25.11 server] listening on {args.host}:{args.port} (max 2 clients)")
        while True:
            conn, addr = srv.accept()
            relay.accept_connection(conn, (str(addr[0]), int(addr[1])))


if __name__ == "__main__":
    raise SystemExit(main())
