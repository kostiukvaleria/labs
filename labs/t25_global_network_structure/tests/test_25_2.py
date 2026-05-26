import importlib.util
import pathlib
import unittest


def _load_server_module():
    # Directory "25.2" is not a valid Python package name, so load by file path.
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "25.2" / "server.py"
    spec = importlib.util.spec_from_file_location("lab25_2_server", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load server.py spec")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestSafeExprEvaluator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = _load_server_module()
        cls.eval = cls.server.SafeExprEvaluator()

    def test_simple_arithmetic(self):
        self.assertAlmostEqual(self.eval.eval("2+2"), 4.0)
        self.assertAlmostEqual(self.eval.eval("10-3*2"), 4.0)
        self.assertAlmostEqual(self.eval.eval("57*(33+25/4)"), 57 * (33 + 25 / 4))

    def test_parentheses_and_unary(self):
        self.assertAlmostEqual(self.eval.eval("-(1+2)*3"), -9.0)
        self.assertAlmostEqual(self.eval.eval("+5"), 5.0)
        self.assertAlmostEqual(self.eval.eval("(-5)"), -5.0)

    def test_supported_ops(self):
        self.assertAlmostEqual(self.eval.eval("7//2"), 3.0)
        self.assertAlmostEqual(self.eval.eval("7%2"), 1.0)
        self.assertAlmostEqual(self.eval.eval("2**3"), 8.0)

    def test_invalid_syntax(self):
        with self.assertRaises(ValueError):
            self.eval.eval("2+")
        with self.assertRaises(ValueError):
            self.eval.eval(")(")

    def test_disallowed_names_and_calls(self):
        for expr in [
            "x+1",
            "__import__('os')",
            "open('file')",
            "(__import__('os')).system('echo hi')",
        ]:
            with self.subTest(expr=expr):
                with self.assertRaises(ValueError):
                    self.eval.eval(expr)

    def test_disallowed_non_numeric_constants(self):
        with self.assertRaises(ValueError):
            self.eval.eval("'1'+2")
        with self.assertRaises(ValueError):
            self.eval.eval("True")

    def test_division_by_zero_raises(self):
        with self.assertRaises(ZeroDivisionError):
            self.eval.eval("1/0")


if __name__ == "__main__":
    unittest.main()

