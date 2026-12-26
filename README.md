# Лабораторная работа: «Три бизнеса, один релиз»

## Вариант 1. «Последняя коробка»

REST API-сервис резервирования товаров для магазина настольных игр «Третий ход».

## Установка и запуск

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1


pip install -r requirements-dev.txt
python -m uvicorn app:app
```

По умолчанию сервис загружает начальные остатки из `examples/config.json`. Чтобы передать свой файл конфигурации, задайте переменную окружения `APP_CONFIG`.

## Проверки

```bash
python -m pytest -q
ruff check .
```

## Демонстрационный сценарий (на данных `examples/config.json`)

1. Начальное состояние:
```bash
curl -i http://127.0.0.1:8000/state
```
Ожидаемый ответ: `200 OK`, `{"available":{"A":5},"active_ids":[]}`

2. Резервирование всех 5 единиц под ID `r1`:
```bash
curl -i -X POST http://127.0.0.1:8000/reservations \
  -H "Content-Type: application/json" \
  -d '{"id":"r1","sku":"A","quantity":5}'
```
Ожидаемый ответ: `201 Created`, `{"id":"r1"}`

3. Попытка зарезервировать ещё 1 единицу под ID `r2` (недостаточно товара):
```bash
curl -i -X POST http://127.0.0.1:8000/reservations \
  -H "Content-Type: application/json" \
  -d '{"id":"r2","sku":"A","quantity":1}'
```
Ожидаемый ответ: `409 Conflict`, `{"detail":"insufficient_stock"}`

4. Отмена резерва `r1`:
```bash
curl -i -X DELETE http://127.0.0.1:8000/reservations/r1
```
Ожидаемый ответ: `204 No Content` (пустое тело)

5. Повторный запрос с ID `r2`:
```bash
curl -i -X POST http://127.0.0.1:8000/reservations \
  -H "Content-Type: application/json" \
  -d '{"id":"r2","sku":"A","quantity":1}'
```
Ожидаемый ответ: `201 Created`, `{"id":"r2"}`

6. Итоговое состояние:
```bash
curl -i http://127.0.0.1:8000/state
```
Ожидаемый ответ: `200 OK`, `{"available":{"A":4},"active_ids":["r2"]}`

## GitHub Actions (PR: падение и исправление)

- Упавший запуск в PR: https://github.com/Shumkar101/lab1_python_2module/actions/runs/51879497599/job/160395290179?pr=1
- Успешный запуск после исправления в том же PR: https://github.com/Shumkar101/lab1_python_2module/actions/runs/51879796731/job/160396251588?pr=1
