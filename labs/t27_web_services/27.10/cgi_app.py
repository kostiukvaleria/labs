#!/usr/bin/env python3
from __future__ import annotations

import html
import os
import sys


def _page(title: str, body: str) -> bytes:
    doc = f"""<!doctype html>
<html lang="uk">
<head><meta charset="utf-8"/><title>{html.escape(title)}</title>
<style>
body {{ font-family: system-ui, -apple-system, Segoe UI, sans-serif; margin: 24px; }}
input, button {{ padding: 8px; font-size: 14px; }}
.card {{ max-width: 820px; padding: 16px; border: 1px solid #ddd; border-radius: 12px; }}
.row {{ display: flex; gap: 12px; flex-wrap: wrap; }}
.row > * {{ flex: 1; min-width: 140px; }}
.err {{ color: #b00020; }}
</style>
</head>
<body><div class="card">{body}</div></body></html>"""
    return doc.encode("utf-8")


def _inputs(prefix: str, n: int, m: int) -> str:
    rows = []
    for i in range(n):
        cells = []
        for j in range(m):
            key = f"{prefix}_{i}_{j}"
            cells.append(f'<input name="{key}" type="text" style="width:80px;" />')
        rows.append("<div class='row'>" + "".join(cells) + "</div>")
    return "\n".join(rows)


def _matrix_pre(name: str, mat: list[list[float]]) -> str:
    lines = [f"<p><b>{html.escape(name)}</b></p>", "<pre>"]
    for row in mat:
        lines.append("  " + " ".join(f"{v:8.3f}" for v in row))
    lines.append("</pre>")
    return "\n".join(lines)


def main() -> int:
    import cgi

    form = cgi.FieldStorage()

    def gs(name: str, default: str) -> str:
        return (form.getfirst(name) or default).strip()

    err = ""
    res = ""
    n = m = p = 2
    try:
        n = int(gs("n", "2"))
        m = int(gs("m", "2"))
        p = int(gs("p", "2"))
        if n <= 0 or m <= 0 or p <= 0:
            raise ValueError("Розміри мають бути додатніми")

        def get_mat(prefix: str, r: int, c: int) -> list[list[float]]:
            mat: list[list[float]] = []
            for i in range(r):
                row: list[float] = []
                for j in range(c):
                    v = (form.getfirst(f"{prefix}_{i}_{j}") or "").strip()
                    if v == "":
                        raise ValueError("Заповніть усі поля")
                    row.append(float(v))
                mat.append(row)
            return mat

        if os.environ.get("REQUEST_METHOD", "GET").upper() == "POST":
            A = get_mat("a", n, m)
            B = get_mat("b", m, p)
            C = [[sum(A[i][k] * B[k][j] for k in range(m)) for j in range(p)] for i in range(n)]
            res = "<h3>Результат</h3>" + _matrix_pre("A×B", C)
    except Exception as e:
        err = f"<p class='err'>{html.escape(str(e))}</p>"

    body = _page(
        "27.10 CGI",
        f"""
        <h2>27.10 (CGI)</h2>
        {err}
        <form method="post">
          <div class="row">
            <div><label>n</label><input name="n" type="text" value="{n}"/></div>
            <div><label>m</label><input name="m" type="text" value="{m}"/></div>
            <div><label>p</label><input name="p" type="text" value="{p}"/></div>
          </div>
          <h3>A</h3>
          {_inputs('a', n, m)}
          <h3>B</h3>
          {_inputs('b', m, p)}
          <p><button type="submit">Перемножити</button></p>
        </form>
        {res}
        """,
    )
    sys.stdout.write("Content-Type: text/html; charset=utf-8\r\n\r\n")
    sys.stdout.buffer.write(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
