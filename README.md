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

## 一期已实现（v0.2.0）

- **统一模型网关**：能力抽象（模态 × 能力）、Provider 适配器、路由、`OpenAICompatibleProvider` + `StubProvider`、上游配置/账号池、逐次调用日志与记账
- **账户计费**：积分余额/流水、定价配置、预扣/退还、充值订单（模拟支付）、Admin 定价管理
- **生图/视频闭环**：Celery 任务 → 网关调用 → 资产落库 → SSE 实时进度；前端任务列表与结果预览
- **无限画布**：AntV X6 节点编排（提示词/生成节点）、连线触发生成、SSE 进度回写、画布保存/加载/删除
- **Admin**：上游配置管理、网关调用日志查询

## 初始化数据库

```bash
cd apps/api
alembic upgrade head        # 需要先启动 Postgres
```

新用户注册后默认 0 积分。可通过充值接口（`POST /billing/recharge` + `POST /billing/orders/{no}/pay`）获得积分，或建 superuser 手动调整。

## 一期已知限制

- 未提供真实上游 API Key 时默认走 `stub` provider（返回占位 URL）
- 充值支付为模拟流程，未接真实支付渠道
- B 端 API Key 鉴权与多租户隔离留待二期
