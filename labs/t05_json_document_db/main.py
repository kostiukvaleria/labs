#!/usr/bin/env python3
from __future__ import annotations

import dataclasses
import json
import re
import typing as t
import uuid


class QueryError(Exception):
    pass


def _get_nested(doc: dict[str, t.Any], path: str) -> tuple[bool, t.Any]:
    cur: t.Any = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def _set_nested(doc: dict[str, t.Any], path: str, value: t.Any) -> None:
    parts = path.split(".")
    cur: t.Any = doc
    for p in parts[:-1]:
        if p not in cur or not isinstance(cur[p], dict):
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = value


def _coerce_value(value: str | None) -> t.Any:
    if value is None:
        return None
    try:
        return json.loads(value)
    except Exception:
        return value


def _match_doc(doc: dict[str, t.Any], field: str, op: str, value: str | None) -> bool:
    op = op.lower()
    if op == "exists":
        ok, _ = _get_nested(doc, field)
        return ok
    ok, v = _get_nested(doc, field)
    if not ok:
        return False
    target = _coerce_value(value)
    if op == "==":
        return v == target
    if op == "!=":
        return v != target
    if op in (">", "<", ">=", "<="):
        if not isinstance(v, (int, float)) or not isinstance(target, (int, float)):
            raise QueryError("Numeric comparison requires numeric field and numeric value")
        if op == ">":
            return v > target
        if op == "<":
            return v < target
        if op == ">=":
            return v >= target
        return v <= target
    if op == "in":
        if not isinstance(v, list):
            return False
        return target in v
    raise QueryError(f"Unknown operator: {op}")


@dataclasses.dataclass
class DocumentCollection:
    docs: dict[str, dict[str, t.Any]] = dataclasses.field(default_factory=dict)

    def add(self, doc: dict[str, t.Any]) -> str:
        doc_id = str(doc.get("id") or uuid.uuid4().hex)
        if doc_id in self.docs:
            raise QueryError(f"Document id already exists: {doc_id}")
        doc = dict(doc)
        doc["id"] = doc_id
        self.docs[doc_id] = doc
        return doc_id

    def delete_by_id(self, doc_id: str) -> bool:
        return self.docs.pop(doc_id, None) is not None

    def find(self, field: str, op: str, value: str | None) -> list[dict[str, t.Any]]:
        return [d for d in self.docs.values() if _match_doc(d, field, op, value)]

    def delete_where(self, field: str, op: str, value: str | None) -> int:
        matches = self.find(field, op, value)
        for d in matches:
            self.docs.pop(str(d["id"]), None)
        return len(matches)

    def update_by_id(self, doc_id: str, field: str, value_json: str) -> None:
        if doc_id not in self.docs:
            raise QueryError("Document not found")
        value = json.loads(value_json)
        _set_nested(self.docs[doc_id], field, value)

    def update_where(self, field: str, op: str, value: str | None, set_field: str, set_value_json: str) -> int:
        value_obj = json.loads(set_value_json)
        matches = self.find(field, op, value)
        for d in matches:
            _set_nested(self.docs[str(d["id"])], set_field, value_obj)
        return len(matches)

    def aggregate(self, operation: str, field: str | None = None) -> t.Any:
        operation = operation.lower()
        if operation == "count":
            return len(self.docs)
        if not field:
            raise QueryError("Field is required for this aggregation")
        values: list[float] = []
        for d in self.docs.values():
            ok, v = _get_nested(d, field)
            if ok and isinstance(v, (int, float)):
                values.append(float(v))
            elif ok and v is not None:
                raise QueryError("Non-numeric value encountered for numeric aggregation")
        if operation == "sum":
            return sum(values)
        if operation == "avg":
            return (sum(values) / len(values)) if values else 0.0
        if operation == "min":
            return min(values) if values else None
        if operation == "max":
            return max(values) if values else None
        raise QueryError(f"Unknown aggregation: {operation}")

    def groupby(self, field: str) -> dict[str, list[dict[str, t.Any]]]:
        groups: dict[str, list[dict[str, t.Any]]] = {}
        for d in self.docs.values():
            ok, v = _get_nested(d, field)
            key = json.dumps(v, ensure_ascii=False) if ok else "null"
            groups.setdefault(key, []).append(d)
        return groups

    def save(self, filename: str) -> None:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(list(self.docs.values()), f, ensure_ascii=False, indent=2)

    def load(self, filename: str) -> None:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise QueryError("Invalid file format: expected list")
        self.docs.clear()
        for item in data:
            if not isinstance(item, dict):
                continue
            doc_id = str(item.get("id") or uuid.uuid4().hex)
            item["id"] = doc_id
            self.docs[doc_id] = item


def _jd(obj: t.Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def main() -> int:
    col = DocumentCollection()
    print("Lab5 JSON DB. Commands: add/delete/update/updatewhere/find/aggregate/groupby/save/load/exit")
    while True:
        try:
            line = input("db> ").strip()
        except EOFError:
            return 0
        if not line:
            continue
        cmd, *rest = line.split(" ", 1)
        arg = rest[0] if rest else ""
        try:
            if cmd in ("exit", "quit"):
                return 0
            if cmd == "add":
                doc = json.loads(arg)
                if not isinstance(doc, dict):
                    raise QueryError("Document must be a JSON object")
                print(col.add(doc))
            elif cmd == "delete":
                if arg.startswith("where "):
                    _, q = arg.split(" ", 1)
                    field, op, *v = q.split(" ")
                    val = v[0] if v else None
                    print(col.delete_where(field, op, val))
                else:
                    print(col.delete_by_id(arg.strip()))
            elif cmd == "update":
                parts = arg.split(" ", 2)
                if len(parts) != 3:
                    raise QueryError("Usage: update <id> <field> <json_value>")
                doc_id, field, value_json = parts
                col.update_by_id(doc_id, field, value_json)
                print("ok")
            elif cmd == "updatewhere":
                m = re.match(r"(\S+)\s+(\S+)\s+(\S+)\s+set\s+(\S+)\s+(.+)$", arg)
                if not m:
                    raise QueryError("Usage: updatewhere <field> <op> <value> set <field2> <json_value>")
                field, op, val, set_field, set_value = m.groups()
                print(col.update_where(field, op, val, set_field, set_value))
            elif cmd == "find":
                parts = arg.split(" ", 2)
                if len(parts) < 2:
                    raise QueryError("Usage: find <field> <op> [<value>]")
                field, op = parts[0], parts[1]
                val = parts[2] if len(parts) == 3 else None
                print(_jd(col.find(field, op, val)))
            elif cmd == "aggregate":
                parts = arg.split(" ", 1)
                op = parts[0]
                field = parts[1] if len(parts) == 2 else None
                print(_jd(col.aggregate(op, field)))
            elif cmd == "groupby":
                print(_jd(col.groupby(arg.strip())))
            elif cmd == "save":
                col.save(arg.strip())
                print("ok")
            elif cmd == "load":
                col.load(arg.strip())
                print("ok")
            else:
                print("unknown command")
        except Exception as e:
            print(f"error: {e}")


if __name__ == "__main__":
    raise SystemExit(main())

