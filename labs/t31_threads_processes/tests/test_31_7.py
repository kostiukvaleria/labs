import importlib.util
import pathlib
import random
import sys
import unittest


def _load():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "31.7" / "main.py"
    spec = importlib.util.spec_from_file_location("lab31_7", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 31.7/main.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class Test31_7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_reserve_does_not_increase_max_queue(self):
        # Deterministic run: compare no-reserve vs with-reserve.
        params = dict(m=3, k=60, t1=1, t2=3, t3=10, t4=5, sim_seconds=10, threshold=3)
        base = self.mod.run_once_simulated(**params, reserve=0, rng=random.Random(123))
        with_reserve = self.mod.run_once_simulated(**params, reserve=1, rng=random.Random(123))
        self.assertLessEqual(with_reserve, base)


if __name__ == "__main__":
    unittest.main()
