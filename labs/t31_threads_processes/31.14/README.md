31.14 — Процес-генератор + пул потоків, переміщення файлів

Запуск (приклад):
`python3 main.py --catalog1 catalog1 --catalog2 catalog2 --catalog3 catalog3 --pattern TARGET --pool-n 4 --generate-files 20 --file-kb 256 --scan-interval 0.2 --seed 1`

Підпроцес генерує великі текстові файли в `catalog1`.
Головний процес бачить нові файли і через пул потоків перевіряє, чи є в них рядок за шаблоном (regex).
Файли з шаблоном переміщуються в `catalog2`, решта — в `catalog3`.

