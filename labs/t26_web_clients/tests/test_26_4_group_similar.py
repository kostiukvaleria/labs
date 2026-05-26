import importlib.util
import pathlib
import unittest


def _load_26_4_module():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "26.4" / "main.py"
    spec = importlib.util.spec_from_file_location("lab26_4", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load 26.4/main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test26_4GroupSimilar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_26_4_module()

    def test_normalize_similar_basic_cases(self):
        n = self.mod.normalize_similar
        self.assertEqual(n("Україна"), n("України"))
        self.assertEqual(n("Україна"), n("Україні"))
        self.assertEqual(n("Київ"), n("Києві"))
        self.assertEqual(n("Київ"), n("Києву"))
        self.assertEqual(n("Верховен"), n("Верховена"))
        self.assertEqual(n("Верховен"), n("Верховеном"))
        self.assertEqual(n("Усик"), n("Усика"))

    def test_group_similar_counts_aggregates(self):
        words = [
            "Росія",
            "Росії",
            "Росіяни",
            "Україна",
            "України",
            "Україні",
            "Київ",
            "Києві",
            "Києву",
            "Як",
            "Як",
        ]
        grouped = dict(self.mod.group_similar_counts(words))
        # Kyiv forms grouped
        self.assertEqual(grouped["Київ"], 3)
        # Ukraine forms grouped
        self.assertEqual(grouped["Україна"], 3)
        # "Як" stays as-is
        self.assertEqual(grouped["Як"], 2)
        # Russia group: Росія + Росії + Росіяни => 3 (best-effort)
        self.assertEqual(grouped["Росія"], 3)


if __name__ == "__main__":
    unittest.main()

