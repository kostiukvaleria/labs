import json
import socket
import threading
import time
import unittest


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Socket closed")
        buf.extend(chunk)
    return bytes(buf)


def _send_frame(sock: socket.socket, payload: bytes) -> None:
    import struct

    sock.sendall(struct.pack("!I", len(payload)))
    sock.sendall(payload)


def _recv_frame(sock: socket.socket) -> bytes:
    import struct

    (size,) = struct.unpack("!I", _recv_exact(sock, 4))
    return _recv_exact(sock, size)


def _recv_json(sock: socket.socket, timeout: float = 1.0):
    sock.settimeout(timeout)
    data = _recv_frame(sock)
    return json.loads(data.decode("utf-8"))


def _recv_until_type(sock: socket.socket, msg_type: str, timeout: float = 1.0):
    deadline = time.time() + timeout
    while True:
        remaining = max(0.01, deadline - time.time())
        msg = _recv_json(sock, timeout=remaining)
        if msg.get("type") == msg_type:
            return msg


def _recv_last_turn(sock: socket.socket, timeout: float = 1.0, settle: float = 0.15):
    """
    Після підключення може прийти кілька повідомлень turn (спочатку wait, потім реальний хід).
    Читаємо до першого turn, потім ще трохи "дочитуємо" і повертаємо останній turn.
    """
    last = _recv_until_type(sock, "turn", timeout=timeout)
    deadline = time.time() + settle
    while True:
        remaining = deadline - time.time()
        if remaining <= 0:
            return last
        try:
            msg = _recv_json(sock, timeout=max(0.01, remaining))
        except socket.timeout:
            return last
        if msg.get("type") == "turn":
            last = msg


class TestTurnBasedRelay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from t25_global_network_structure._test_imports import load_25_11_server

        cls.server_mod = load_25_11_server()

    def test_turn_switching_and_delivery(self):
        relay = self.server_mod.TurnBasedRelay()

        s1, c1 = socket.socketpair()
        s2, c2 = socket.socketpair()
        self.addCleanup(s1.close)
        self.addCleanup(c1.close)
        self.addCleanup(s2.close)
        self.addCleanup(c2.close)

        cid1 = relay.accept_connection(s1, ("local", 1))
        self.assertIsNotNone(cid1)
        cid2 = relay.accept_connection(s2, ("local", 2))
        self.assertIsNotNone(cid2)

        # Both clients should receive hello
        m1 = _recv_until_type(c1, "hello")
        self.assertEqual(m1["type"], "hello")
        m2 = _recv_until_type(c2, "hello")
        self.assertEqual(m2["type"], "hello")

        # Each should receive (possibly multiple) "turn" messages; take the last stable one
        t1 = _recv_last_turn(c1)
        t2 = _recv_last_turn(c2)
        self.assertEqual(t1["type"], "turn")
        self.assertEqual(t2["type"], "turn")

        # Determine who starts
        starter_sock = c1 if t1.get("your_turn") else c2
        other_sock = c2 if starter_sock is c1 else c1
        starter_id = m1["client_id"] if starter_sock is c1 else m2["client_id"]

        # Starter sends a message
        _send_frame(starter_sock, json.dumps({"type": "msg", "text": "hi"}).encode("utf-8"))

        delivered = _recv_until_type(other_sock, "msg")
        self.assertEqual(delivered["type"], "msg")
        self.assertEqual(delivered["from"], starter_id)
        self.assertEqual(delivered["text"], "hi")

        # After delivery, both should get turn update; other becomes your_turn
        upd1 = _recv_last_turn(c1)
        upd2 = _recv_last_turn(c2)
        self.assertEqual(upd1["type"], "turn")
        self.assertEqual(upd2["type"], "turn")
        self.assertNotEqual(bool(upd1["your_turn"]), bool(upd2["your_turn"]), msg=f"{upd1} vs {upd2}")

    def test_reject_message_when_not_your_turn(self):
        relay = self.server_mod.TurnBasedRelay()

        s1, c1 = socket.socketpair()
        s2, c2 = socket.socketpair()
        self.addCleanup(s1.close)
        self.addCleanup(c1.close)
        self.addCleanup(s2.close)
        self.addCleanup(c2.close)

        relay.accept_connection(s1, ("local", 1))
        relay.accept_connection(s2, ("local", 2))

        _recv_until_type(c1, "hello")
        _recv_until_type(c2, "hello")
        t1 = _recv_last_turn(c1)
        t2 = _recv_last_turn(c2)

        not_turn_sock = c1 if not t1.get("your_turn") else c2
        _send_frame(not_turn_sock, json.dumps({"type": "msg", "text": "nope"}).encode("utf-8"))
        err = _recv_until_type(not_turn_sock, "error")
        self.assertEqual(err["type"], "error")
        self.assertIn("хід", err["error"])


if __name__ == "__main__":
    unittest.main()
