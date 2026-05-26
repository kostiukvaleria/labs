Лабораторна робота #5 — спрощена документно-орієнтована БД для JSON-документів

Запуск REPL:
`python3 main.py`

Команди:
- `add <json>`
- `delete <id>`
- `delete where <field> <op> <value>`
- `update <id> <field> <json_value>`
- `updatewhere <field> <op> <value> set <field2> <json_value>`
- `find <field> <op> [<value>]`
- `aggregate <operation> [<field>]`  (count/sum/avg/min/max)
- `groupby <field>`
- `save <filename>`
- `load <filename>`
- `exit`

Оператори для `find`/`delete where`/`updatewhere`:
- `==`, `!=`, `>`, `<`, `>=`, `<=` (для чисел)
- `exists` (наявність поля)
- `in` (пошук елемента в списку)

Вкладені поля: через крапку, напр. `address.city`.

