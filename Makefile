.PHONY: help up down logs dev-web dev-api install install-api test migrate

help:
	@echo "BlazeAI commands:"
	@echo "  make install      - 安装前后端依赖"
	@echo "  make up           - 启动全部服务（Postgres/Redis/MinIO/API/Worker/Web）"
	@echo "  make down         - 停止全部服务"
	@echo "  make logs         - 查看 API 与 Worker 日志"
	@echo "  make dev-web      - 本地启动前端"
	@echo "  make dev-api      - 本地启动后端"
	@echo "  make migrate      - 执行数据库迁移"

install:
	pnpm install
	cd apps/api && pip install -r requirements.txt

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f api worker

dev-web:
	pnpm dev:web

dev-api:
	cd apps/api && uvicorn app.main:app --reload

migrate:
	cd apps/api && alembic upgrade head

test:
	cd apps/api && pytest -q
	pnpm --filter @blazeai/web test:run
