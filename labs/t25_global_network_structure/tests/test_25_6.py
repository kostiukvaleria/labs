import json
import os
import socket
import tempfile
import threading
import unittest


class TestFileTransfer25_6(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from t25_global_network_structure._test_imports import load_25_6_server

        cls.server = load_25_6_server()

    def _run_server_handle(self, server_sock: socket.socket, out_dir: str):
        self.server._handle(server_sock, ("local", 0), out_dir)

    def test_upload_saves_file_and_responds_ok(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            s, c = socket.socketpair()
            self.addCleanup(s.close)
            self.addCleanup(c.close)

            t = threading.Thread(target=self._run_server_handle, args=(s, tmpdir), daemon=True)
            t.start()

            content = b"hello world\nbinary\x00data"
            meta = {"filename": "test.bin", "size": len(content)}
            self.server._send_frame(c, json.dumps(meta).encode("utf-8"))
            c.sendall(content)

            resp = json.loads(self.server._recv_frame(c).decode("utf-8"))
            self.assertTrue(resp.get("ok"), msg=resp)
            self.assertEqual(resp.get("saved_as"), "test.bin")

            saved_path = os.path.join(tmpdir, "test.bin")
            self.assertTrue(os.path.isfile(saved_path))
            with open(saved_path, "rb") as f:
                self.assertEqual(f.read(), content)

    def test_filename_is_sanitized(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            s, c = socket.socketpair()
            self.addCleanup(s.close)
            self.addCleanup(c.close)

            threading.Thread(target=self._run_server_handle, args=(s, tmpdir), daemon=True).start()

            content = b"abc"
            meta = {"filename": "../evil.txt", "size": len(content)}
            self.server._send_frame(c, json.dumps(meta).encode("utf-8"))
            c.sendall(content)
            resp = json.loads(self.server._recv_frame(c).decode("utf-8"))
            self.assertTrue(resp.get("ok"), msg=resp)
            self.assertEqual(resp.get("saved_as"), "evil.txt")
            self.assertTrue(os.path.isfile(os.path.join(tmpdir, "evil.txt")))

    def test_negative_size_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            s, c = socket.socketpair()
            self.addCleanup(s.close)
            self.addCleanup(c.close)

            threading.Thread(target=self._run_server_handle, args=(s, tmpdir), daemon=True).start()

            meta = {"filename": "x.bin", "size": -1}
            self.server._send_frame(c, json.dumps(meta).encode("utf-8"))

            resp = json.loads(self.server._recv_frame(c).decode("utf-8"))
            self.assertFalse(resp.get("ok"), msg=resp)
            self.assertIn("Invalid size", resp.get("error", ""))


if __name__ == "__main__":
    unittest.main()

