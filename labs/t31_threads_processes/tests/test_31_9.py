import importlib.util
import pathlib
import unittest


def _load_31_9_module():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "31.9" / "main.py"
    spec = importlib.util.spec_from_file_location("lab31_9", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 31.9/main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test31_9(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_31_9_module()

    def test_find_min_x_returns_solution(self):
        # Same parameters the user used, but with fewer trials to keep tests fast.
        res = self.mod.find_min_x(N=1000, m=10, t=900, t1=3, trials=80, seed=1, target_p=0.9)
        self.assertIsNotNone(res["best"], msg=res)
        X = res["best"]["X"]
        p = res["best"]["p"]
        self.assertGreaterEqual(p, 0.9)
        self.assertGreater(X, 0)

    def test_minimality_property(self):
        res = self.mod.find_min_x(N=300, m=6, t=300, t1=3, trials=120, seed=42, target_p=0.9)
        self.assertIsNotNone(res["best"], msg=res)
        X = int(res["best"]["X"])
        pX = self.mod.prob_ok(300, 6, 300, 3, X, 120, 42)
        self.assertGreaterEqual(pX, 0.9)
        if X > 1:
            pPrev = self.mod.prob_ok(300, 6, 300, 3, X - 1, 120, 42)
            self.assertLess(pPrev, 0.9)


if __name__ == "__main__":
    unittest.main()

