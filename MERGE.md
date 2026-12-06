# 合并说明：uniTokenHub.ai → BlazeAI

两个项目已经合并成一个仓库、一个后端、一套前端。本文记录合并形态、领域映射、接口清单与数据迁移步骤。

## 1. 合并形态

| 项目 | 原来 | 现在 |
|---|---|---|
| 仓库 | `aiUniTokenHub`（master）/ `BlazeAI`（main） | **BlazeAI 单仓库**，uniTokenHub 全量历史保存在 `legacy/uniTokenHub/`，另有归档分支 `archive/unitoken-master` |
| 后端 | Django 4.2 + DRF + MySQL / FastAPI + async SQLAlchemy | **FastAPI 单一后端**（Postgres） |
| 前端 | Vue3 + Element Plus（营销页 + 控制台 + 管理端）/ Vue3 + TS + Tailwind | **Vue3 + TS + Tailwind 单前端**，统一 BlazeAI UI |
| 账号 | 两套用户表 | 一套 `users`，兼容旧 Django 密码哈希 |
| 计费 | 余额（元）+ 积分两套口径 | 统一**积分**，1 积分 = 0.01 元 |

`legacy/uniTokenHub/` 只作参考与数据迁移来源，不参与构建、不部署。

## 2. 领域映射

| uniTokenHub（Django） | BlazeAI（FastAPI） | 说明 |
|---|---|---|
| `users.balance`（元） | `users.credits`（积分） | ×100 换算 |
| `users.invite_code` / `invited_by` | 同名字段 | 邀请码唯一，注册时校验 |
| `api_keys.key`（明文） | `api_keys.key_hash`（sha256）+ `key_prefix` | 明文只在创建/轮换时返回一次；老密钥迁移后继续可用 |
| `usage_logs` / `api_access_logs` | `api_call_logs` | 统一字段：endpoint/model/status/latency/tokens/费用/上游成本 |
| `card_passwords` | `card_secrets` | 卡密核销直接充积分 |
| `recharge_packages` | `recharge_plans` | 价格用分、到账用积分 |
| `tickets` / `ticket_replies` | 同名表 | 状态 pending / processing / resolved，优先级 low / medium / high / urgent |
| `bills` | `credit_transactions` | type: recharge / consume / refund / bonus / adjust |
| `APIChannel` / `ModelChannelBinding` | `upstream_configs` + `model_catalogs.upstream_name` | 渠道→上游配置；模型绑定→模型库 |
| `AIModel` | `model_catalogs` | 增加 kind（image/video/image3d/agent/world/text）与 API 计价字段 |
| 营销首页（Django 模板） | 前端 `/`（DashboardView） | 由概览页承接产品门面 |

## 3. 对外接口

**用户端（`/api/v1`，JWT）**

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/auth/register` | 注册（可带 `invite_code`，赠送积分由配置决定） |
| POST | `/auth/login` | 登录（旧 pbkdf2 密码登录成功后自动升级 argon2） |
| GET | `/keys` · POST `/keys` · PATCH `/keys/{id}` · POST `/keys/{id}/rotate` · DELETE `/keys/{id}` | API 密钥管理 |
| GET | `/usage/logs` · `/usage/summary` | 调用明细与聚合（按模型） |
| GET | `/billing/balance` · `/summary` · `/plans` · `/orders` | 余额、消费概览、套餐、订单 |
| POST | `/billing/orders` · `/billing/orders/{no}/pay` | 下单、模拟支付 |
| POST | `/billing/cards/redeem` | 卡密核销 |
| GET/POST | `/tickets` · `/tickets/{id}` · `/tickets/{id}/replies` | 工单 |
| GET | `/invite` | 邀请码、已邀请人数、累计奖励 |

**管理端（`/api/v1/admin`，superuser）**

`/cards`（生成/列表/作废）、`/plans`（套餐 CRUD）、`/tickets`（列表/详情/改状态/回复）、`/api-keys`、`/usage`（近 N 天请求、token、积分、成功率、Top 用户、最近错误），以及原有的 `/models`、`/assets`、`/users`、`/upstreams`、`/stats`、`/calls`。

**OpenAI 兼容网关（根路径 `/v1`，用平台 `sk-` 密钥）**

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/models` | 只返回已上架且配置了 API 价格的模型 |
| GET | `/v1/models/{id}` | 单模型详情 |
| POST | `/v1/chat/completions` | 支持 SSE 流式；按 token 计费，流式结束后补写用量 |
| POST | `/v1/images/generations` | 走模型库 `image` 类模型，按次计费 |

鉴权头：`Authorization: Bearer sk-...`。错误响应为 OpenAI 结构 `{"error": {"message", "type", "code"}}`，覆盖 401 密钥无效 / 429 限流与额度 / 402 余额不足。

计价：`model_catalogs` 上的 `input_credits_per_mtok` / `output_credits_per_mtok` / `cached_credits_per_mtok` 为对外价，`cost_*` 为上游成本价；请求结束按实际 token 计算并向上取整到 1 积分，写入 `api_call_logs` 与 `credit_transactions`。

## 4. 数据迁移

```bash
cd apps/api
pip install pymysql
export UTH_MYSQL_URL="mysql+pymysql://user:pass@127.0.0.1:3306/unitokenhub?charset=utf8mb4"
alembic upgrade head
python -m scripts.migrate_unitoken --dry-run   # 先看统计
python -m scripts.migrate_unitoken            # 正式写入
```

脚本行为：

- 用户按 email 去重；余额 ×100 转积分；`role=admin` 映射为 superuser；第二遍补邀请关系
- API 密钥把旧明文做 sha256 存入 `key_hash`，`key_prefix` 保留前 12 位，**老密钥无需更换**
- 密码沿用 Django `pbkdf2_sha256`，登录成功后透明重算为 argon2
- 调用日志、卡密、套餐、工单、账单按主键/业务唯一键判重，重复执行不会翻倍
- 试运行不写库，只打印每类数据的写入/跳过数量

## 5. 配置项（`apps/api/.env`）

```ini
SIGNUP_BONUS_CREDITS=0        # 注册赠送积分
INVITE_WELCOME_CREDITS=100    # 被邀请人首次注册赠送
INVITE_REWARD_CREDITS=200     # 邀请人奖励
```

## 6. 与旧系统相比的差异

1. **充值支付**仍是模拟流程（`/billing/orders/{no}/pay` 直接置为已支付），真实支付渠道待接。
2. **营销首页**合并为站内概览页，不再有独立营销站点与 SEO 落地页。
3. **工单图片附件**（`ticket_images`）未迁移，附件走资产库。
4. **邮件验证码 / 页面统计**（`email_verify_codes`、`page_views`）不迁移，注册不强制邮箱验证。
5. 旧的第三方充值跳转（`recharge_channels.redirect_url`）暂未保留，套餐直接站内下单。
