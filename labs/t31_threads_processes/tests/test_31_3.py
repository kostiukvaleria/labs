import importlib.util
import pathlib
import unittest


def _load():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "31.3" / "main.py"
    spec = importlib.util.spec_from_file_location("lab31_3", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 31.3/main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test31_3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_simulate_order_is_fifo(self):
        order = self.mod.simulate_order(count=50, seed=1, t1=5, t2=3)
        self.assertEqual(order, list(range(1, 51)))


if __name__ == "__main__":
    unittest.main()

