# BlazeAI

多模态 AI 创作平台 + OpenAI 兼容 API 网关。前端 Vue 3 + TypeScript，后端 FastAPI，统一模型网关接入多上游 AI 能力；账号、积分、卡密充值、API 密钥、用量计费与工单在同一套系统里。

> 已并入 uniTokenHub.ai 的业务域，合并映射与数据迁移见 [MERGE.md](./MERGE.md)。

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

完整环境（Postgres / Redis / MinIO / Celery）见 `docker-compose.yml`，这是生产与验收用的标准部署方式。

**本机零依赖演示**（没有 Postgres / Celery 也能把创作、计费、API 网关全跑通）：

```
# 后端：SQLite + 进程内任务，不需要 docker 和 celery worker
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
DATABASE_URL=sqlite+aiosqlite:///./data/blazeai.db alembic upgrade head
DATABASE_URL=sqlite+aiosqlite:///./data/blazeai.db TASK_EXECUTION_MODE=inline python -m scripts.seed
DATABASE_URL=sqlite+aiosqlite:///./data/blazeai.db TASK_EXECUTION_MODE=inline uvicorn app.main:app --reload

# 前端：另一个终端，/api 代理到上面的 8010（默认 8000）
API_PROXY_TARGET=http://127.0.0.1:8010 pnpm dev:web
```

前端默认走**同源 /api/v1**，生产部署不需要写死 localhost:8000；本地代理目标可用 `API_PROXY_TARGET` 覆盖。

```
# 测试
cd apps/api && pytest -q                      # 后端 120 项
pnpm --filter @blazeai/web test:run           # 前端单测
pnpm build:web                                # 类型检查 + 生产构建
```

## 一期已实现（v0.2.0）

- **统一模型网关**：能力抽象（模态 × 能力）、Provider 适配器、路由、`OpenAICompatibleProvider` + `StubProvider`、上游配置/账号池、逐次调用日志与记账
- **账户计费**：积分余额/流水、定价配置、预扣/退还、充值订单（模拟支付）、Admin 定价管理
- **生图/视频闭环**：Celery 任务 → 网关调用 → 资产落库 → SSE 实时进度；前端任务列表与结果预览
- **无限画布**：AntV X6 节点编排（提示词/生成节点）、连线触发生成、SSE 进度回写、画布保存/加载/删除
- **Admin**：上游配置管理、网关调用日志查询

## Agents 模式（v0.5.0）

`Agents 模式` 菜单：用 LLM 编排 3D 场景。

- **入参**：场景描述（提示词）+ 参考图片 URL + 已有 3D 模型 URL
- **LLM 自定义接入**：Admin 在页面「LLM 配置」中保存 OpenAI 兼容 Chat Completions 的 base_url / model / api_key；不选则走内置规则规划器
- **资产复用优先**：规划时把当前用户资产库里的 3D 模型传给 LLM，能复用的对象直接引用，不重复生成
- **缺失才生成**：资产库和输入模型中没有的对象，经统一网关调用 `image3d` 能力生成，按生成对象数扣积分
- **实时进度**：SSE 推送规划/生成进度；Three.js 预览场景（glb/gltf 加载失败时显示占位方块）
- **API**：`GET/POST /agents/scenes`、`GET/DELETE /agents/scenes/{id}`、`GET /agents/scenes/{id}/stream`、`GET /agents/assets`、`GET/POST /agents/llm-configs`

## API 网关与计费（v0.8.0）

对外提供 OpenAI 兼容接口，任何支持自定义 base_url 的 SDK 都能直接接入：

```bash
curl https://blazeai.m3it.cn/v1/chat/completions \
  -H "Authorization: Bearer sk-你的密钥" \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-4o-mini","messages":[{"role":"user","content":"你好"}]}'
```

- 端点：`GET /v1/models`、`GET /v1/models/{id}`、`POST /v1/chat/completions`（含 SSE 流式）、`POST /v1/images/generations`
- 密钥：控制台「API 密钥」自助创建，仅保存 sha256 摘要；支持过期时间、IP 白名单、每分钟限流、剩余次数
- 计费：模型库按「积分 / 百万 tokens」配置输入、输出、缓存价，请求后按实际 token 计费并落 `api_call_logs`
- 运营：控制台「用量统计」看模型维度消耗；管理端看近 N 天请求、token、成功率、Top 用户、最近错误
- 充值：套餐下单（模拟支付）/ 卡密核销两条链路，管理端可批量生成卡密、上下架套餐
- 工单：用户提交 → 管理端回复 → 标记已解决，支持分类与优先级
- 邀请：每人生成邀请码，注册时填写双方各得积分（额度见 `SIGNUP_BONUS_CREDITS` / `INVITE_*`）

## 初始化数据库

```bash
cd apps/api
alembic upgrade head        # 需要先启动 Postgres
```

新用户注册后默认 0 积分。可通过充值接口（`POST /billing/recharge` + `POST /billing/orders/{no}/pay`）获得积分，或建 superuser 手动调整。

## 即梦 AI 接入

已按[火山引擎即梦文档](https://docs.volcengine.com/docs/jimeng-ai/list?lang=zh)接入 Provider：

| 能力 | req_key | 模型标识 |
|---|---|---|
| 文生图 4.0 / 图生图 | `jimeng_t2i_v40` | `jimeng-t2i-4.0` |
| 文生视频 3.0 Pro / 图生视频 | `jimeng_ti2v_v30_pro` | `jimeng-ti2v-3.0-pro` |

**配置步骤**：

1. 在火山引擎[控制台](https://console.volcengine.com/ai/overview)开通即梦能力，并在 API 访问密钥页创建 **API Key**（注意是 API Key Secret，不是 AK/SK）
2. 用 superuser 调用 Admin 接口配置上游：

```bash
curl -X POST https://blazeai.m3it.cn/api/v1/admin/upstreams \
  -H "Authorization: Bearer <管理员TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "jimeng-main",
    "provider_type": "jimeng",
    "api_key": "<你的 API Key Secret>",
    "capabilities": ["text_to_image", "image_to_image", "text_to_video", "image_to_video"],
    "models": ["jimeng-t2i-4.0", "jimeng-ti2v-3.0-pro"],
    "priority": 10,
    "enabled": true
  }'
```

3. 提交生成任务时指定 `"model": "jimeng-t2i-4.0"` 或 `"jimeng-ti2v-3.0-pro"`，网关会路由到即梦；不指定则优先真实上游。

**实现要点**：
- 鉴权：`Authorization: Bearer <API_KEY>`（火山引擎 API Key 方式，无需 AK/SK 签名）
- 接口：`POST /api/common/v3/submit_task_v2` 提交，`POST /api/common/v3/get_result_v2` 轮询；`code=10000` 为成功
- 轮询进度通过 SSE 实时推送（提交 10% → 排队 30% → 生成中 50% → 完成 100%）
- 已做：业务错误码处理、QPS/并发重试提示、超时保护（图片 5min / 视频 15min）、鉴权失败降级到 stub

## 账号设置

「账号设置」页面展示账号信息与邀请码（可复制），并支持登录后自助修改密码（校验旧密码， argon2 重新哈希）。接口为 `POST /auth/change-password`。

## 资产库

「资产库」页面集中管理所有生成物：按类型 / 所有权 / 关键词筛选，支持预览、重命名、设为公开（进入 Agents 公共资产库）、删除与批量操作（批量公开/私有/删除）。用户接口为 `GET/PATCH/DELETE/POST /assets/batch`，只能操作自己的资产。

## 演示数据与网关

`python -m scripts.seed` 会写入 5 个 **stub 演示模型**（图片 / 视频 / 3D / 场景 / 文本）并上架，外加 3 档充值套餐；脚本幂等，可重复执行。
其中 `stub-text` 是内置的 OpenAI 兼容演示模型：创建 API 密钥后即可直接调用 `/v1/models`、`/v1/chat/completions`（含流式），无需任何外部密钥，调用会正常计费并落用量日志。

## 支付渠道

`POST /billing/orders/{no}/checkout` 返回当前渠道的收银台信息；真实渠道配置 `PAYMENT_PROVIDER=webhook` 后，支付平台回调 `POST /billing/payments/callback`，携带 header `X-Payment-Signature: HMAC-SHA256(body, PAYMENT_WEBHOOK_SECRET)` 即可幂等入账。接入微信 / 支付宝 / Stripe 时只需实现 `app/billing/payments.py` 的 `PaymentProvider`，订单与积分逻辑无需改动。

## 已知限制

- 未提供真实上游 API Key 时默认走 `stub` provider：图片会生成真实 PNG、3D/场景生成真实 GLB/PLY、文本生成 txt（见 `app/gateway/providers/demo_assets.py`），前端可直接预览下载；视频暂无本地编码器，仍返回占位 URL
- **即梦图片 URL 有效期 24h、视频 1h**：创作产物已自动转存到 `/api/v1/files/<用户>/<文件>`（见 `app/services/asset_store.py`），转存失败才保留原链接并在资产 meta 里记 `persist_error`。生产可把该服务替换为 S3 / MinIO
- 充值支付为模拟流程，未接真实支付渠道（微信 / 支付宝待接）
- 世界模型：`splats` 生成真实 PLY 点云、`mesh` 生成真实 GLB 网格、`render` 通过本地点云投影生成真实 PNG 新视角（见 `app/world/render.py`）；接入 Atlas 类上游后替换 `render_view_image` / `build_scene` 即可，前端无需改动
- 旧 uniTokenHub 的工单图片附件、邮件验证码、页面统计未迁移（见 MERGE.md 第 6 节）
