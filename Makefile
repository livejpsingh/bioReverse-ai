.PHONY: up down test lint build migrate

up:
	docker compose up --build -d

down:
	docker compose down

migrate:
	cd backend && alembic upgrade head

test:
	cd backend && python -m pytest

lint:
	cd backend && python -m ruff check app tests migrations
	cd frontend && npm run lint

build:
	cd frontend && npm run build
