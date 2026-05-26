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
textarea, button {{ padding: 8px; font-size: 14px; width: 100%; }}
.card {{ max-width: 820px; padding: 16px; border: 1px solid #ddd; border-radius: 12px; }}
.err {{ color: #b00020; }}
</style>
</head>
<body><div class="card">{body}</div></body></html>"""
    return doc.encode("utf-8")


def _parse_int_list(text: str) -> list[int]:
    import re

    parts = re.split(r"[,\s]+", text.strip())
    return [int(p) for p in parts if p]


def main() -> int:
    import cgi

    form = cgi.FieldStorage()
    seq = (form.getfirst("seq") or "").strip()
    err = ""
    res = ""
    if os.environ.get("REQUEST_METHOD", "GET").upper() == "POST" and seq:
        try:
            nums = _parse_int_list(seq)
            if not nums or nums[-1] != 0:
                raise ValueError("Послідовність має закінчуватись 0")
            vals = nums[:-1]
            if not vals or any(x == 0 for x in vals):
                raise ValueError("До 0 мають бути ненульові цілі")
            changes = sum(1 for a, b in zip(vals, vals[1:]) if (a > 0 > b) or (a < 0 < b))
            res = f"<p>Змін знаку: <b>{changes}</b></p>"
        except Exception as e:
            err = f"<p class='err'>{html.escape(str(e))}</p>"

    body = _page(
        "27.4 CGI",
        f"""
        <h2>27.4 (CGI)</h2>
        {err}
        <form method="post">
          <textarea name="seq" rows="3" placeholder="1 -34 8 14 -5 0">{html.escape(seq)}</textarea>
          <p><button type="submit">Обчислити</button></p>
        </form>
        {res}
        """,
    )
    sys.stdout.write("Content-Type: text/html; charset=utf-8\r\n\r\n")
    sys.stdout.buffer.write(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
