import importlib.util
import os
import pathlib
import tempfile
import unittest


def _load():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "31.14" / "main.py"
    spec = importlib.util.spec_from_file_location("lab31_14", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 31.14/main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test31_14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_check_and_move_file_found_goes_to_catalog2(self):
        with tempfile.TemporaryDirectory() as d:
            c1 = os.path.join(d, "c1")
            c2 = os.path.join(d, "c2")
            c3 = os.path.join(d, "c3")
            os.makedirs(c1, exist_ok=True)
            path = os.path.join(c1, "a.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("hello\nTARGET\nbye\n")
            new_path = self.mod.check_and_move_file(path, r"TARGET", c2, c3)
            self.assertIsNotNone(new_path)
            self.assertTrue(new_path.startswith(c2))
            self.assertTrue(os.path.isfile(new_path))
            self.assertFalse(os.path.exists(path))

    def test_check_and_move_file_not_found_goes_to_catalog3(self):
        with tempfile.TemporaryDirectory() as d:
            c1 = os.path.join(d, "c1")
            c2 = os.path.join(d, "c2")
            c3 = os.path.join(d, "c3")
            os.makedirs(c1, exist_ok=True)
            path = os.path.join(c1, "b.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("hello\nbye\n")
            new_path = self.mod.check_and_move_file(path, r"TARGET", c2, c3)
            self.assertIsNotNone(new_path)
            self.assertTrue(new_path.startswith(c3))


if __name__ == "__main__":
    unittest.main()

