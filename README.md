# Лабораторная работа: «Три бизнеса, один релиз»

## Вариант 1. «Последняя коробка»

REST API-сервис резервирования товаров для магазина настольных игр «Третий ход».

## Установка и запуск

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements-dev.txt
python -m uvicorn app:app
