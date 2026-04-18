# tbs1p

## Стек

### Backend
- FastAPI
- Pydantic
- SQLAlchemy async
- asyncpg

### СУБД
- PostgreSQL 16

### Инфраструктура
- Docker
- Docker Compose
- uv

### Безопасность
- JWT

### Тестирование
- pytest
- pytest-asyncio

## Структура проекта

```
.
├── app/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── settings.py      # настройка сервиса
│   │   ├── security.py      # JWT, хэширование, работа с токенами
│   │   └── errors.py        # кастомные ошибки
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── base.py          # Base для SQLAlchemy
│   │   └── db.py            # engine, sessionmaker, get_session
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── models.py        # ORM
│   │
│   ├── schemas/             # схемы запросов и ответов
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── rooms.py
│   │   ├── schedule.py
│   │   ├── bookings.py
│   │   ├── slots.py
│   │   ├── errors.py
│   │   └── schemas.py
│   │
│   ├── routers/              # эндпоинты
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── rooms.py
│   │   ├── schedules.py
│   │   ├── bookings.py
│   │   └── slots.py
│   │
│   ├── services/             # бизнес логика
│   │   ├── __init__.py
│   │   └── services.py
│   │
│   ├── __init__.py
│   └── dependencies.py       # зависимости FastAPI
│ 
├── test/                     # тесты
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_mapper_config.py
│   └── test_models.py
│ 
├── main.py                   # точка входа FastAPI
├── Dockerfile
├── docker-compose.yml
├── .python-version
├── pyproject.toml
├── uv.lock
├── pytest.ini
├── .env.example
└── README.md
```

## Быстрый старт через Docker Compose

```bash
docker compose up --build
```
После запуска сервис будет доступен по адресу:
```bash
http://localhost:8080
```
Swagger UI (OpenAPI):
```bash
http://localhost:8080/docs
```