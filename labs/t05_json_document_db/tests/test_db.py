import importlib.util
import pathlib
import tempfile
import unittest
import sys


def _load_db_module():
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "main.py"
    spec = importlib.util.spec_from_file_location("lab5_db", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load t05_json_document_db/main.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestJsonDocDb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_db_module()

    def setUp(self):
        self.col = self.mod.DocumentCollection()

    def test_add_assigns_id_and_rejects_duplicates(self):
        doc_id = self.col.add({"name": "Ivan", "age": 21})
        self.assertIn(doc_id, self.col.docs)
        self.assertEqual(self.col.docs[doc_id]["id"], doc_id)

        with self.assertRaises(self.mod.QueryError):
            self.col.add({"id": doc_id, "name": "Dup"})

    def test_find_exact_and_exists_and_nested(self):
        self.col.add({"id": "1", "name": "Ivan", "active": True, "address": {"city": "Kyiv"}, "grades": [90, 100]})
        self.col.add({"id": "2", "name": "Oleh", "active": False, "address": {"city": "Lviv"}, "grades": [70]})

        self.assertEqual(len(self.col.find("name", "==", '"Ivan"')), 1)
        self.assertEqual(len(self.col.find("active", "==", "true")), 1)
        self.assertEqual(len(self.col.find("address.city", "==", '"Kyiv"')), 1)
        self.assertEqual(len(self.col.find("address.street", "exists", None)), 0)
        self.assertEqual(len(self.col.find("grades", "in", "100")), 1)

    def test_numeric_comparisons(self):
        self.col.add({"id": "1", "age": 21})
        self.col.add({"id": "2", "age": 18})
        self.assertEqual({d["id"] for d in self.col.find("age", ">", "20")}, {"1"})
        self.assertEqual({d["id"] for d in self.col.find("age", "<=", "18")}, {"2"})

    def test_update_nested_and_updatewhere(self):
        self.col.add({"id": "1", "address": {"city": "Kyiv"}, "active": True})
        self.col.add({"id": "2", "address": {"city": "Lviv"}, "active": True})

        self.col.update_by_id("1", "address.city", '"Odesa"')
        self.assertEqual(self.col.docs["1"]["address"]["city"], "Odesa")

        updated = self.col.update_where("active", "==", "true", "address.country", '"UA"')
        self.assertEqual(updated, 2)
        self.assertEqual(self.col.docs["1"]["address"]["country"], "UA")
        self.assertEqual(self.col.docs["2"]["address"]["country"], "UA")

    def test_delete_where_and_delete_by_id(self):
        self.col.add({"id": "1", "group": "A"})
        self.col.add({"id": "2", "group": "B"})
        self.col.add({"id": "3", "group": "A"})
        deleted = self.col.delete_where("group", "==", '"A"')
        self.assertEqual(deleted, 2)
        self.assertEqual(set(self.col.docs.keys()), {"2"})
        self.assertTrue(self.col.delete_by_id("2"))
        self.assertFalse(self.col.delete_by_id("2"))

    def test_aggregate_and_groupby(self):
        self.col.add({"id": "1", "age": 20, "group": "G1"})
        self.col.add({"id": "2", "age": 22, "group": "G1"})
        self.col.add({"id": "3", "age": 18, "group": "G2"})

        self.assertEqual(self.col.aggregate("count"), 3)
        self.assertEqual(self.col.aggregate("sum", "age"), 60.0)
        self.assertAlmostEqual(self.col.aggregate("avg", "age"), 20.0)
        self.assertEqual(self.col.aggregate("min", "age"), 18.0)
        self.assertEqual(self.col.aggregate("max", "age"), 22.0)

        groups = self.col.groupby("group")
        self.assertIn('"G1"', groups)
        self.assertIn('"G2"', groups)
        self.assertEqual({d["id"] for d in groups['"G1"']}, {"1", "2"})

    def test_save_and_load_roundtrip(self):
        self.col.add({"id": "1", "name": "Ivan", "age": 21})
        self.col.add({"id": "2", "name": "Oleh", "age": 18})
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "db.json"
            self.col.save(str(path))

            col2 = self.mod.DocumentCollection()
            col2.load(str(path))
            self.assertEqual(set(col2.docs.keys()), {"1", "2"})
            self.assertEqual(col2.docs["1"]["name"], "Ivan")


if __name__ == "__main__":
    unittest.main()
