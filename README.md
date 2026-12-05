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

## Agents 模式（v0.5.0）

`Agents 模式` 菜单：用 LLM 编排 3D 场景。

- **入参**：场景描述（提示词）+ 参考图片 URL + 已有 3D 模型 URL
- **LLM 自定义接入**：Admin 在页面「LLM 配置」中保存 OpenAI 兼容 Chat Completions 的 base_url / model / api_key；不选则走内置规则规划器
- **资产复用优先**：规划时把当前用户资产库里的 3D 模型传给 LLM，能复用的对象直接引用，不重复生成
- **缺失才生成**：资产库和输入模型中没有的对象，经统一网关调用 `image3d` 能力生成，按生成对象数扣积分
- **实时进度**：SSE 推送规划/生成进度；Three.js 预览场景（glb/gltf 加载失败时显示占位方块）
- **API**：`GET/POST /agents/scenes`、`GET/DELETE /agents/scenes/{id}`、`GET /agents/scenes/{id}/stream`、`GET /agents/assets`、`GET/POST /agents/llm-configs`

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

## 一期已知限制

- 未提供真实上游 API Key 时默认走 `stub` provider（返回占位 URL）
- **即梦图片 URL 有效期 24h、视频 1h**，当前直接存储上游 URL，过期后需重新生成；资源转存（对象存储）待后续实现
- 充值支付为模拟流程，未接真实支付渠道
- B 端 API Key 鉴权与多租户隔离留待二期
