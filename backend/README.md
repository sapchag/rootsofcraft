# Корни ремесла — Backend-сервис платформы

REST API цифровой образовательной платформы «Корни ремесла». Сервис обслуживает две роли:

- **Специалист (личный кабинет/витрина):** каталог программ, карточка, подбор занятия, AI-методист, расчёт материалов, отчёт о занятии.
- **Администратор:** регистрация пользователей, создание и публикация программ, привязка материалов, агрегация статистики.

## Запуск

Весь проект поднимается одной командой (требуется Docker):

```bash
cp .env.example .env
docker compose up --build
```

При старте автоматически выполняются миграции Alembic, seed-скрипт (тестовый администратор, программы, специалисты и сессии) и запускается сервис на http://localhost:8000. Документация Swagger — http://localhost:8000/docs, включая витрину `/api/v1/programs`, `/api/v1/materials`, `/api/v1/programs/match`, `/api/v1/ai/chat`, `/api/v1/calculator/materials`, `/api/v1/sessions`.

### Запуск тестов

```bash
python -m venv venv
pip install -r requirements.txt
pytest
```

### Локальный запуск без Docker

```bash
pip install -r requirements.txt
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

## Технологии и почему

- **Python 3.11 + FastAPI** — современный асинхронный фреймворк с валидацией через Pydantic и автодокументацией.
- **PostgreSQL + SQLAlchemy 2.0** — надёжное хранилище с ORM.
- **Alembic** — версионирование схемы базы данных.
- **passlib[bcrypt]** — хэширование паролей (bcrypt).
- **python-jose** — JWT-токены доступа.
- **pytest + httpx** — тестирование API и расчётных функций.

## Архитектура

```
app/
  api/v1/          — HTTP-маршруты (auth, admin, programs, materials, stats, catalog, storefront)
  core/            — конфигурация, безопасность (JWT, bcrypt, роли)
  db/              — подключение к БД, seed-скрипт
  models/          — SQLAlchemy-модели (User, Program, Material, Session)
  schemas/         — Pydantic-схемы входа/выхода
  services/        — бизнес-логика (создание программ, расчёт статистики)
```

- **Два контура API:**
  - `catalog.py` + `storefront.py` — публичная витрина для специалиста: каталог с фильтрами, карточка программы (сценарий, ТБ, видео/презентация, квиз, инструменты, материалы), подбор занятия, AI-методист на базе знаний (локальный RAG), расчёт материалов, отчёты.
  - `auth.py`, `admin.py`, `programs.py`, `materials.py`, `stats.py` — административный контур: список программ (вкл. черновики, `GET /api/v1/programs/admin`), отчёты со специалистом и программой (`GET /api/v1/admin/sessions`), создание/публикация программ, привязка и удаление материалов, статистика (`GET /api/v1/stats/overview`), профиль текущего пользователя (`GET /api/v1/auth/me`).

- **AI-методист (локальный RAG)**: `app/services/rag.py` строит базу знаний из опубликованных программ и общих правил ТБ, отвечает на вопросы retrieval'ом по релевантности с источниками и уверенностью, а найденные риски нарушения техники безопасности отсекаются проверкой `verify_answer_safety`. Работает офлайн, без внешних LLM; `POST /api/v1/ai/chat` использует его напрямую.
- **Расчёты** отделены от слоя API: агрегация статистики (counts, top_programs) вынесена в `app/services/admin_service.py` как чистая функция `compute_overview(db)` — тестируется без поднятия HTTP. Эвристики подбора и расчёт материалов реализованы в `storefront.py`.
- **Ролевой доступ**: каталог и сервисы витрины открыты; регистрация/вход публичны; создание/публикация программ, привязка материалов и статистика — только администратору (`is_admin=True`). Не-админ получает `403`.
- **Жизненный цикл программы**: `черновик → опубликована`. Публикация требует заполненных `scenario`, `safety_instructions`, `description` (иначе `400` со списком недостающих полей). Повторная публикация — `409`. Материалы привязываются только к опубликованным программам (`409` к черновику).
- **Масштабируемость**: витрина вынесена в отдельные роутеры, бизнес-логика декомпозирована по сервисам, что позволяет расширять каталог и число пользователей без переписывания ядра.

## Переменные окружения (.env)

| Переменная | Описание | Демо-значение |
|---|---|---|
| `DATABASE_URL` | URL подключения к PostgreSQL | `postgresql+psycopg2://korni:korni@db:5432/korni` |
| `JWT_SECRET_KEY` | Секрет для подписи JWT | `demo-secret-key-change-me` |
| `APP_ENV` | Окружение (`development`/`production`) | `development` |
| `BOOTSTRAP_ADMIN_EMAIL` | Email тестового администратора | `admin@korni.ru` |
| `BOOTSTRAP_ADMIN_PASSWORD` | Пароль тестового администратора | `AdminPass123!` |
| `JWT_ALGORITHM` | Алгоритм JWT | `HS256` |
| `JWT_ACCESS_EXPIRE_SECONDS` | Время жизни токена (сек) | `3600` |

В `.env.example` приведены только безопасные демонстрационные значения. Пароли и JWT-секрет не коммитятся в репозиторий.

## Пример ответа GET /api/v1/stats/overview

```json
{
  "programs_total": 3,
  "programs_published": 2,
  "specialists_total": 3,
  "sessions_total": 3,
  "participants_total": 31,
  "top_programs": [
    { "program_id": "prg_pine_9_11", "sessions": 2, "participants": 24 }
  ]
}
```

Seed-данные подобраны так, что после `docker compose up` статистика воспроизводит именно эти значения.