#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import html
import json
import time
import typing as t
import urllib.parse
from wsgiref.simple_server import make_server


AUTH_USERS = {"student": "student", "admin": "admin"}


def _cookie_parse(cookie_header: str | None) -> dict[str, str]:
    if not cookie_header:
        return {}
    out: dict[str, str] = {}
    for part in cookie_header.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _read_form(environ: dict[str, t.Any]) -> dict[str, str]:
    try:
        length = int(environ.get("CONTENT_LENGTH") or "0")
    except ValueError:
        length = 0
    body = environ["wsgi.input"].read(length) if length > 0 else b""
    ctype = environ.get("CONTENT_TYPE") or ""
    if "application/x-www-form-urlencoded" in ctype:
        return {k: v[0] for k, v in urllib.parse.parse_qs(body.decode("utf-8")).items()}
    return {}


def _page(title: str, body: str) -> bytes:
    doc = f"""
    <!doctype html>
        <html lang="uk">
        <head>
          <meta charset="utf-8"/>
          <meta name="viewport" content="width=device-width, initial-scale=1"/>
          <title>{html.escape(title)}</title>
          <style>
            body {{ font-family: system-ui, -apple-system, Segoe UI, sans-serif; margin: 24px; }}
            .card {{ max-width: 820px; padding: 16px; border: 1px solid #ddd; border-radius: 12px; }}
            input, button, textarea {{ padding: 8px; font-size: 14px; }}
            input[type="text"], input[type="password"], textarea {{ width: 100%; }}
            .row {{ display: flex; gap: 12px; flex-wrap: wrap; }}
            .row > * {{ flex: 1; min-width: 140px; }}
            .muted {{ color: #666; font-size: 13px; }}
            .err {{ color: #b00020; }}
            code {{ background: #f6f6f6; padding: 2px 4px; border-radius: 6px; }}
          </style>
        </head>
        <body>
          <div class="card">
          {body}
          </div>
        </body>
    </html>
    """
    return doc.encode("utf-8")


def _auth_token_for(user: str) -> str:
    raw = json.dumps({"u": user, "t": time.time()}).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _auth_ok(environ: dict[str, t.Any]) -> bool:
    cookies = _cookie_parse(environ.get("HTTP_COOKIE"))
    token = cookies.get("token")
    if not token:
        return False
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii") + b"===").decode("utf-8")
        payload = json.loads(raw)
        user = payload.get("u")
        ts = float(payload.get("t"))
        if user not in AUTH_USERS:
            return False
        if time.time() - ts > 3600:
            return False
        return True
    except Exception:
        return False


def _respond(start_response: t.Callable[..., t.Any], status: str, body: bytes, headers: list[tuple[str, str]] | None = None) -> list[bytes]:
    hdrs = [("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(body)))]
    if headers:
        hdrs.extend(headers)
    start_response(status, hdrs)
    return [body]


def _parse_int_list(text: str) -> list[int]:
    import re

    parts = re.split(r"[,\s]+", text.strip())
    out: list[int] = []
    for p in parts:
        if p:
            out.append(int(p))
    return out


def _html_matrix_inputs(prefix: str, n: int, m: int, form: dict[str, str]) -> str:
    rows = []
    for i in range(n):
        cells = []
        for j in range(m):
            key = f"{prefix}_{i}_{j}"
            val = html.escape(form.get(key) or "")
            cells.append(f'<input name="{key}" type="text" value="{val}" style="width: 80px;"/>')
        rows.append("<div class='row'>" + "".join(cells) + "</div>")
    return "\n".join(rows)


def _html_matrix(name: str, mat: list[list[float]]) -> str:
    lines = [f"<p><b>{html.escape(name)}</b></p>", "<pre>"]
    for row in mat:
        lines.append("  " + " ".join(f"{v:8.3f}" for v in row))
    lines.append("</pre>")
    return "\n".join(lines)


def _route_27_4(environ: dict[str, t.Any], start_response: t.Callable[..., t.Any], form: dict[str, str]) -> list[bytes]:
    method = environ.get("REQUEST_METHOD") or "GET"
    err = ""
    result = ""
    if method == "POST":
        seq = (form.get("seq") or "").strip()
        try:
            nums = _parse_int_list(seq)
            if not nums:
                raise ValueError("Порожня послідовність")
            if nums[-1] != 0:
                raise ValueError("Послідовність має закінчуватись 0")
            vals = nums[:-1]
            if not vals or any(x == 0 for x in vals):
                raise ValueError("До 0 мають бути ненульові цілі")
            changes = sum(1 for a, b in zip(vals, vals[1:]) if (a > 0 > b) or (a < 0 < b))
            result = f"<p><b>Кількість змін знаку:</b> {changes}</p>"
        except Exception as e:
            err = f'<p class="err">{html.escape(str(e))}</p>'

    body = _page(
        "27.4",
        f"""
        <h2>27.4 — Кількість змін знаку</h2>
        <p class="muted">Введіть послідовність цілих (через пробіл або кому), що закінчується 0.</p>
        {err}
        <form method="post">
          <textarea name="seq" rows="3" placeholder="1 -34 8 14 -5 0"></textarea>
          <p><button type="submit">Обчислити</button> <a href="/">Назад</a></p>
        </form>
        {result}
        """,
    )
    return _respond(start_response, "200 OK", body)


def _route_27_10(environ: dict[str, t.Any], start_response: t.Callable[..., t.Any], form: dict[str, str]) -> list[bytes]:
    method = environ.get("REQUEST_METHOD") or "GET"
    err = ""
    result_html = ""

    def parse_matrix(prefix: str, n: int, m: int) -> list[list[float]]:
        mat: list[list[float]] = []
        for i in range(n):
            row: list[float] = []
            for j in range(m):
                key = f"{prefix}_{i}_{j}"
                val = (form.get(key) or "").strip()
                if val == "":
                    raise ValueError("Заповніть усі поля матриць")
                row.append(float(val))
            mat.append(row)
        return mat

    if method == "POST":
        try:
            n = int(form.get("n") or "0")
            m = int(form.get("m") or "0")
            p = int(form.get("p") or "0")
            if n <= 0 or m <= 0 or p <= 0:
                raise ValueError("Розміри мають бути додатніми")
            A = parse_matrix("a", n, m)
            B = parse_matrix("b", m, p)
            C = [[sum(A[i][k] * B[k][j] for k in range(m)) for j in range(p)] for i in range(n)]
            result_html = "<h3>Результат</h3>" + _html_matrix("A", A) + _html_matrix("B", B) + _html_matrix("A×B", C)
        except Exception as e:
            err = f'<p class="err">{html.escape(str(e))}</p>'

    n = int(form.get("n") or "2")
    m = int(form.get("m") or "2")
    p = int(form.get("p") or "2")
    body = _page(
        "27.10",
        f"""
        <h2>27.10 — Добуток матриць</h2>
        {err}
        <form method="post">
          <div class="row">
            <div><label>n</label><input name="n" type="text" value="{n}"/></div>
            <div><label>m</label><input name="m" type="text" value="{m}"/></div>
            <div><label>p</label><input name="p" type="text" value="{p}"/></div>
          </div>
          <h3>Матриця A (n×m)</h3>
          {_html_matrix_inputs('a', n, m, form)}
          <h3>Матриця B (m×p)</h3>
          {_html_matrix_inputs('b', m, p, form)}
          <p><button type="submit">Перемножити</button> <a href="/">Назад</a></p>
        </form>
        {result_html}
        """,
    )
    return _respond(start_response, "200 OK", body)


def wsgi_app(environ: dict[str, t.Any], start_response: t.Callable[..., t.Any]) -> list[bytes]:
    path = environ.get("PATH_INFO") or "/"
    method = environ.get("REQUEST_METHOD") or "GET"
    form = _read_form(environ) if method == "POST" else {}

    if path == "/":
        if _auth_ok(environ):
            body = _page(
                "Задачі",
                """
                <h2>Вибір задачі</h2>
                <ul>
                  <li><a href="/27.4">27.4 — кількість змін знаку</a></li>
                  <li><a href="/27.10">27.10 — добуток матриць</a></li>
                  <li><a href="/logout">Вийти</a></li>
                </ul>
                <p class="muted">Сесія через cookie (без БД), TTL 1 година.</p>
                """,
            )
            return _respond(start_response, "200 OK", body)

        err = ""
        if method == "POST":
            user = (form.get("user") or "").strip()
            pwd = (form.get("password") or "").strip()
            if AUTH_USERS.get(user) == pwd:
                token = _auth_token_for(user)
                body = _page("OK", '<p>Увійдено. <a href="/">Продовжити</a></p>')
                return _respond(start_response, "200 OK", body, headers=[("Set-Cookie", f"token={token}; Path=/; HttpOnly")])
            err = '<p class="err">Невірний логін або пароль</p>'

        body = _page(
            "Login",
            f"""
            <h2>Автентифікація</h2>
            {err}
            <form method="post">
              <div class="row">
                <div>
                  <label>Логін</label>
                  <input name="user" type="text" required/>
                </div>
                <div>
                  <label>Пароль</label>
                  <input name="password" type="password" required/>
                </div>
              </div>
              <p><button type="submit">Увійти</button></p>
              <p class="muted">Тестові: <code>student/student</code>, <code>admin/admin</code></p>
            </form>
            """,
        )
        return _respond(start_response, "200 OK", body)

    if path == "/logout":
        body = _page("Logout", '<p>OK. <a href="/">На головну</a></p>')
        return _respond(start_response, "200 OK", body, headers=[("Set-Cookie", "token=; Path=/; Max-Age=0")])

    if not _auth_ok(environ):
        body = _page("Auth required", '<p class="err">Спочатку <a href="/">увійдіть</a>.</p>')
        return _respond(start_response, "401 Unauthorized", body)

    if path == "/27.4":
        return _route_27_4(environ, start_response, form)
    if path == "/27.10":
        return _route_27_10(environ, start_response, form)

    return _respond(start_response, "404 Not Found", _page("404", "<p>Not found</p>"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()

    print(f"[WSGI] open http://{args.host}:{args.port}  (Ctrl+C to stop)")
    with make_server(args.host, args.port, wsgi_app) as httpd:
        httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

