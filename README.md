# Заметки

Установка зависимостей и запуск тестов из папки проекта

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest
```

Тесты проверяют поля формы, параметры списка, вход, права доступа и работу с заметками. База и сессии временные.
