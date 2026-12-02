# BlazeAI

多模态 AI 创作与分发平台。前端 Vue 3 + TypeScript，后端 FastAPI，统一模型网关接入多上游 AI 能力。

## 架构

```
apps/
  web/       Vue 3 + TS 前端（Vite / Pinia / Router / Tailwind）
  api/       FastAPI 后端（API / Celery worker / 网关 / 编排）
packages/
  shared/    前后端共享契约与类型定义
```

技术栈：FastAPI + Celery + Redis + PostgreSQL + 对象存储；进度推送 SSE；画布 Vue Flow / AntV X6；3D 预览 Three.js。

## 快速开始

```bash
# 前端
pnpm install
pnpm dev:web

# 后端
cd apps/api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

完整环境（Postgres / Redis / MinIO）见 `docker-compose.yml`。

## 开发状态

一期 MVP：生图/视频 + 画布 + 统一模型网关 + 账户计费。
