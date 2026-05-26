import importlib.util
import pathlib
import unittest


def _load():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "31.4" / "main.py"
    spec = importlib.util.spec_from_file_location("lab31_4", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 31.4/main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test31_4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_prioritydeque_priority_first(self):
        dq = self.mod.PriorityDeque()
        dq.push_normal("n1")
        dq.push_normal("n2")
        dq.push_priority("p1")
        self.assertEqual(dq.pop_next(), "p1")
        self.assertEqual(dq.pop_next(), "n1")
        self.assertEqual(dq.pop_next(), "n2")


if __name__ == "__main__":
    unittest.main()

