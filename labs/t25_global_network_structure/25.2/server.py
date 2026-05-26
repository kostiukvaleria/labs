#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import json
import socket
import struct
import threading
import traceback
from tokenize import t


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


class SafeExprEvaluator(ast.NodeVisitor):
    def eval(self, expr: str) -> float:
        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError as e:
            raise ValueError(f"Syntax error: {e.msg}") from e
        return float(_eval_ast(tree.body))


def _eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Only numeric constants are allowed")
        return float(node.value)

    if isinstance(node, ast.Num):
        return float(node.n)

    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _eval_ast(node.operand)
        return +v if isinstance(node.op, ast.UAdd) else -v

    if isinstance(node, ast.BinOp):
        left = _eval_ast(node.left)
        right = _eval_ast(node.right)
        op = node.op
        if isinstance(op, ast.Add):
            return left + right
        if isinstance(op, ast.Sub):
            return left - right
        if isinstance(op, ast.Mult):
            return left * right
        if isinstance(op, ast.Div):
            return left / right
        if isinstance(op, ast.FloorDiv):
            return left // right
        if isinstance(op, ast.Mod):
            return left % right
        if isinstance(op, ast.Pow):
            return left**right
        raise ValueError(f"Disallowed operator: {op.__class__.__name__}")
    raise ValueError(f"Disallowed syntax: {node.__class__.__name__}")


def _handle(conn: socket.socket, addr: tuple[str, int], evaluator: SafeExprEvaluator) -> None:
    with conn:
        try:
            while True:
                try:
                    payload = _recv_frame(conn)
                except ConnectionError:
                    return
                req = json.loads(payload.decode("utf-8"))
                expr = str(req.get("expr", "")).strip()
                resp: dict[str, t.Any] = {"ok": False}
                if not expr:
                    resp["error"] = "Empty expression"
                else:
                    try:
                        resp.update({"ok": True, "value": evaluator.eval(expr)})
                    except Exception as e:
                        resp["error"] = str(e)
                _send_frame(conn, json.dumps(resp).encode("utf-8"))
        except Exception:
            print(f"[25.2 server] error with {addr}\n{traceback.format_exc()}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5002)
    args = ap.parse_args()

    evaluator = SafeExprEvaluator()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((args.host, args.port))
        srv.listen()
        print(f"[25.2 server] listening on {args.host}:{args.port}")
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=_handle, args=(conn, addr, evaluator), daemon=True).start()

if __name__ == "__main__":
    raise SystemExit(main())
