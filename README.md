# Python Docker Template — Telegram Bot + Background Worker

Шаблон для быстрого старта MVP на Python: Telegram-бот ([aiogram 3](https://docs.aiogram.dev/)), фоновая обработка задач через очередь ([ARQ](https://arq-docs.helpmanual.io/) + Redis), PostgreSQL с миграциями Alembic — всё в Docker Compose.

Типовой сценарий: пользователь отправляет команду боту → бот создаёт задачу в БД и кладёт её в очередь → воркер забирает задачу, выполняет долгую работу (генерация, обращение к внешним API и т.п.) и обновляет статус.

## Стек

- **Python 3.11**, asyncio
- **aiogram 3** — Telegram-бот (long polling)
- **ARQ + Redis** — очередь фоновых задач
- **PostgreSQL 16 + SQLAlchemy 2 (async) + Alembic** — хранение данных и миграции
- **Docker Compose + Makefile** — окружение и команды

## Архитектура

Шаблон построен по принципам clean architecture (облегчённая гексагональная схема): бизнес-логика в `application` зависит только от портов (`typing.Protocol`), а конкретные реализации — SQLAlchemy-репозитории и ARQ-очередь — подключаются на границах приложения.

```
Telegram ──► app/main.py (bot)                      app/worker.py (ARQ worker)
                │                                        ▲
                ▼                                        │ Redis (очередь)
   interfaces/telegram/handlers.py ──► enqueue ──────────┘
                │
                ▼
   application/services  ──►  application/ports (Protocol)
                │                   ▲           ▲
                ▼                   │           │
   application/dto        repos/* (SQLAlchemy)  infrastructure/queue_arq.py
                                    │
                                    ▼
                               PostgreSQL
```

### Структура проекта

```
app/
├── main.py                     # Точка входа бота: логирование, dispatcher, polling
├── worker.py                   # Точка входа ARQ-воркера: обработка задач из очереди
├── config.py                   # Настройки из env/.env
├── application/                # Слой бизнес-логики (не знает про aiogram/SQLAlchemy)
│   ├── dto/                    # Иммутабельные DTO (User, GenerationJob, JobStatus)
│   ├── ports/                  # Интерфейсы: репозитории и очередь (Protocol)
│   └── services/               # Application-сервисы (UserService, GenerationJobService)
├── interfaces/
│   └── telegram/               # Хендлеры и клавиатуры aiogram (composition root бота)
├── infrastructure/
│   └── queue_arq.py            # Реализация JobQueuePort поверх ARQ/Redis
├── repos/                      # SQLAlchemy-адаптеры портов репозиториев
├── models/                     # ORM-модели: User, GenerationJob, GenerationLog
└── storage/                    # Engine и фабрики сессий

env/
├── docker-compose.yml          # app (бот), worker, redis, postgres
├── app/Dockerfile              # Образ бота
├── worker/Dockerfile           # Образ воркера
├── migrations/                 # Alembic-миграции
├── alembic.ini
├── requirements.txt
└── .env-example                # Шаблон переменных окружения
```

### Жизненный цикл задачи

1. Пользователь отправляет `/runjob` боту.
2. Хендлер через `GenerationJobApplicationService` создаёт запись `GenerationJob` со статусом `queued` и коммитит транзакцию.
3. После коммита `job_id` кладётся в очередь ARQ (Redis).
4. Воркер получает `job_id` и **атомарно** переводит задачу `queued → processing` (`UPDATE ... WHERE status = 'queued' RETURNING`), что защищает от двойной обработки.
5. Выполняется полезная работа (в шаблоне — заглушка `fake_long_task`), статус становится `done` или `failed`.
6. Каждый этап пишется в `generation_logs` в отдельной транзакции — лог сохранится, даже если основная транзакция откатится.

## Быстрый старт

### 1. Подготовка

```bash
git clone <repo-url>
cd PythonDockerTemplate
cp env/.env-example env/.env
```

В `env/.env` укажите токен бота (получить у [@BotFather](https://t.me/BotFather)):

```dotenv
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
```

При необходимости поменяйте учётные данные PostgreSQL.

### 2. Запуск

```bash
make build      # собрать образы
make up         # поднять app, worker, redis, postgres
make migrate    # применить миграции Alembic
make logs       # смотреть логи всех сервисов
```

### 3. Проверка

Напишите боту `/start`, затем `/runjob любой текст` — задача попадёт в очередь, воркер обработает её (~3 секунды), статусы и логи появятся в таблицах `generation_jobs` и `generation_logs`.

## Команды Makefile

| Команда | Описание |
|---|---|
| `make build` | Собрать образы |
| `make up` / `make stop` / `make down` | Запустить / остановить / удалить контейнеры |
| `make reup` | Пересоздать контейнеры (`down` + `up`) |
| `make logs` | Логи всех сервисов (follow) |
| `make ps` | Статус контейнеров |
| `make sh` | Bash внутри контейнера `app` |
| `make migrate` | Применить миграции (`alembic upgrade head`) |
| `make newmigrate name=add_field` | Создать автогенерируемую миграцию |
| `make backmigrate` | Откатить последнюю миграцию |
| `make reload name=worker` | Перезапустить один сервис |

## Как адаптировать под свой проект

1. **Своя бизнес-логика воркера** — замените `fake_long_task` в `app/worker.py` на реальный pipeline (генерация, вызовы внешних API и т.д.).
2. **Свои команды бота** — добавьте хендлеры в `app/interfaces/telegram/handlers.py` и зарегистрируйте их в `TelegramHandlers.register`.
3. **Свои сущности** — добавьте модель в `app/models/`, DTO в `app/application/dto/`, порт в `app/application/ports/`, репозиторий в `app/repos/`, затем `make newmigrate name=...` и `make migrate`.
4. **Другая очередь / брокер** — реализуйте `JobQueuePort` новым адаптером в `app/infrastructure/` (в `env/` уже есть заготовка конфига RabbitMQ); код application-слоя менять не придётся.

Благодаря портам на `Protocol` сервисы легко тестировать с фейковыми реализациями без БД и Redis.

## Переменные окружения

Все настройки читаются из `env/.env` (см. `env/.env-example`):

| Переменная | Описание |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Токен Telegram-бота |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT` | Подключение к PostgreSQL |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`, `REDIS_PASSWORD` | Подключение к Redis |
| `DEBUG` | Включает уровень логирования DEBUG |
| `LOG_DIR` | Каталог для файловых логов (по умолчанию `env/logs`) |

## Лицензия

Используйте свободно как основу для своих проектов.
