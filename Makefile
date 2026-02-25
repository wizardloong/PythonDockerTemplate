# ---- Paths ----
ENV_DIR := env
DOCKER_COMPOSE := docker compose -f $(ENV_DIR)/docker-compose.yml

# ---- Core ----

build:
	$(DOCKER_COMPOSE) build

up:
	$(DOCKER_COMPOSE) up -d

stop:
	$(DOCKER_COMPOSE) stop

down:
	$(DOCKER_COMPOSE) down

reup: down up

logs:
	$(DOCKER_COMPOSE) logs -f

ps:
	$(DOCKER_COMPOSE) ps

# ---- Shells ----

sh:
	$(DOCKER_COMPOSE) exec app bash

dbsh:
	$(DOCKER_COMPOSE) exec mysql bash

# ---- Cleanup ----

prune:
	docker system prune -a --volumes --force

# ---- Migrations ----

migrate:
	$(DOCKER_COMPOSE) exec -w /project/env app alembic upgrade head

# Создать новую миграцию (пример: make newmigrate name=init)
newmigrate:
	$(DOCKER_COMPOSE) exec -w /project/env app alembic revision --autogenerate -m "$(name)"

backmigrate:
	$(DOCKER_COMPOSE) exec -w /project/env app alembic downgrade -1

# ---- Containers ----

# Перезагрузить один контейнер (пример: make reload name=app)
reload:
	$(DOCKER_COMPOSE) restart $(name)