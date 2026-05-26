#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import typing as t
import urllib.request
from collections import Counter
from html.parser import HTMLParser


class PravdaHeadlinesParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_header_div = False
        self._in_a = False
        self._buf: list[str] = []
        self.headlines: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "div" and dict(attrs).get("class") == "article_title":
            self._in_header_div = True
        if self._in_header_div and tag == "a":
            self._in_a = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_a:
            text = html.unescape("".join(self._buf)).strip()
            if text:
                self.headlines.append(text)
            self._in_a = False
            self._buf = []
        if tag == "div" and self._in_header_div:
            self._in_header_div = False

    def handle_data(self, data: str) -> None:
        if self._in_a:
            self._buf.append(data)


def http_get_text(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; labs/1.0)",
            "Accept": "text/html,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1251", errors="replace")


def extract_headlines(html_text: str, use_regex: bool) -> list[str]:
    if use_regex:
        rx = re.compile(r'<div\s+class="article_title"[^>]*>.*?>\s*([^<]+?)\s*</a>', re.DOTALL)
        return [html.unescape(m.group(1)).strip() for m in rx.finditer(html_text)]
    parser = PravdaHeadlinesParser()
    parser.feed(html_text)
    return parser.headlines


def capitalized_words(headlines: list[str]) -> list[str]:
    text = " ".join(headlines)
    rx = re.compile(r"\b[А-ЯІЇЄҐA-Z][а-яіїєґa-zA-Z'-]+\b")
    return rx.findall(text)


def normalize_similar(word: str) -> str:
    """
    Дуже просте (евристичне) групування "подібних" слів без NLP-бібліотек:
    - нижній регістр
    - зняття частих закінчень відмінків (укр./рос.), якщо слово достатньо довге
    Мета: згрупувати типові форми на кшталт "Київ/Києві/Києву", "Україна/Україні/України".
    """
    w = word.strip().lower().replace("’", "'")
    if len(w) <= 3:
        return w

    # Special-case: country/city names with "-ія" where cases change the ending.
    # росія/росії/росію/росією -> росія
    if w.endswith("ія"):
        return w
    if w.endswith("ії") and len(w) >= 4:
        return w[:-1] + "я"
    if w.endswith("ію") and len(w) >= 4:
        return w[:-1] + "я"
    if w.endswith("ією") and len(w) >= 5:
        return w[:-3] + "я"

    # Special-case: very common plural demonyms -> base country (best-effort).
    if w.startswith("росі") and w.endswith(("яни", "яни́", "янин", "янами", "янах")):
        return "росія"

    # Special-case: Київ has a stem alternation Київ/Києв- in oblique cases.
    if w.startswith("києв"):
        return "київ"

    suffixes = [
        "ами",
        "ями",
        "ові",
        "еві",
        "ому",
        "ему",
        "ого",
        "ьом",
        "ом",
        "ем",
        "ам",
        "ям",
        "ів",
        "їв",
        "ей",
        "ою",
        "ею",
        "ю",
        "у",
        "і",
        "ї",
        "а",
        "я",
        "е",
        "о",
        "и",
    ]

    for suf in suffixes:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            break

    return w


def group_similar_counts(words: list[str]) -> list[tuple[str, int]]:
    """
    Повертає список (representative, count), де representative — найчастіший варіант у групі,
    при рівності — найкоротший.
    """
    grouped: dict[str, Counter[str]] = {}
    for w in words:
        key = normalize_similar(w)
        grouped.setdefault(key, Counter())[w] += 1

    out: list[tuple[str, int]] = []
    for key, variants in grouped.items():
        total = sum(variants.values())
        best = sorted(variants.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]
        out.append((best, total))
    out.sort(key=lambda kv: (-kv[1], kv[0]))
    return out


def _json(obj: t.Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("date", help="dd.mm.yyyy")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--regex", action="store_true")
    ap.add_argument("--group-similar", action="store_true", help="групувати подібні слова (евристично)")
    args = ap.parse_args()

    d = dt.datetime.strptime(args.date, "%d.%m.%Y").date()
    ddmmyyyy = d.strftime("%d%m%Y")
    url = f"http://www.pravda.com.ua/news/date_{ddmmyyyy}/"

    html_text = http_get_text(url)
    headlines = extract_headlines(html_text, args.regex)
    words = capitalized_words(headlines)
    if args.group_similar:
        top = group_similar_counts(words)[: args.top]
    else:
        top = Counter(words).most_common(args.top)

    print(_json({"url": url, "date": args.date, "headlines_count": len(headlines), "top": top}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
