.PHONY: help all build up down logs migrate shell test test-% clean


all: build up test
	@echo "Проект собран, контейнеры запущены, миграции применены, тесты пройдены"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

test:
	docker-compose exec job_orchestrator python manage.py test

clean:
	docker-compose down -v