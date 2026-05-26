25.6 — Обмін файлами (TCP)

Запуск:
- Сервер: `python3 server.py --host 127.0.0.1 --port 5006 --out-dir uploads`
- Клієнт: `python3 client.py --host 127.0.0.1 --port 5006 path/to/file.bin`

Клієнт ініціює обмін і передає файл; сервер зберігає у вказаний каталог.

