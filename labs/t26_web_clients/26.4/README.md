26.4 — Заголовки новин Pravda за дату, частотний аналіз

Запуск:
- HTMLParser: `python3 main.py 25.05.2026 --top 15`
- Regex: `python3 main.py 25.05.2026 --top 15 --regex`

Скрипт тягне сторінку:
`http://www.pravda.com.ua/news/date_ddmmyyyy/`
і шукає заголовки з блоку `<div class="article_header">...`.
Після цього рахує слова, що починаються з великої літери.

