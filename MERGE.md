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
| POST | `/auth/send-code` | 发送邮箱验证码（忘记密码用；未配置 SMTP 时 DEBUG 下回传 `dev_code`） |
| POST | `/auth/reset-password` | 凭邮箱验证码重设密码（先验码、再查人） |
| GET | `/keys` · POST `/keys` · PATCH `/keys/{id}` · POST `/keys/{id}/rotate` · DELETE `/keys/{id}` | API 密钥管理 |
| GET | `/usage/logs` · `/usage/summary` | 调用明细与聚合（按模型） |
| GET | `/usage/runway` | 余额续航天数、日均消耗与分级（按 `credit_transactions` 统计） |
| GET | `/billing/balance` · `/summary` · `/plans` · `/orders` | 余额、消费概览、套餐、订单 |
| POST | `/billing/orders` · `/billing/orders/{no}/pay` | 下单、模拟支付 |
| POST | `/billing/cards/redeem` | 卡密核销 |
| GET/POST | `/tickets` · `/tickets/{id}` · `/tickets/{id}/replies` | 工单，正文与回复均可带最多 5 张图 |
| POST | `/tickets/attachments` | 上传工单图片（JPG/PNG/GIF/WebP，单张 ≤ 5MB） |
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

流式请求会**强制**带上 `stream_options.include_usage = true`：OpenAI 协议的流式响应默认不回 usage，不主动索取就只能指望上游顺手给，严格实现的上游会让整次调用静默计费为 0。上游 HTTP 200 但 body 里带 `error` 时按失败处理（不扣费、返回 502）。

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
SIGNUP_BONUS_CREDITS=0        # 注册赠送积分（默认关闭）
INVITE_WELCOME_CREDITS=0      # 被邀请人首次注册赠送（默认关闭）
INVITE_REWARD_CREDITS=0       # 邀请人注册奖励（默认关闭，改走充值返利）
INVITE_REBATE_RATIO=0.1       # 被邀请人充值后，邀请人获得 10% 积分返利（同一被邀请人只返一次）

# 忘记密码：邮件验证码
SMTP_HOST=
SMTP_PORT=465
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
SMTP_SSL=true
VERIFY_CODE_TTL_MINUTES=10
VERIFY_CODE_INTERVAL_SECONDS=60
```

> 与旧系统的取舍：uniTokenHub 后续提交移除了「注册即送」，改为「被邀请人充值后返利」，这里默认值与之一致；
> 返利挂在下单支付与卡密核销两个真实到账入口，并在邀请人行加锁后查重。

## 6. 与旧系统相比的差异

1. **充值支付**仍是模拟流程（`/billing/orders/{no}/pay` 直接置为已支付），真实支付渠道待接。
2. **营销首页**合并为站内概览页，不再有独立营销站点与 SEO 落地页。
3. **工单图片附件**已重建：图片落在 `var/tickets/unassigned/`，按 `/api/v1/static/...` 直出，不写 `ticket_images` 表。
4. **邮件验证码**只用于忘记密码，注册不强制邮箱验证；**页面统计**（`page_views`）不迁移。
5. 旧的第三方充值跳转（`recharge_channels.redirect_url`）暂未保留，套餐直接站内下单。
6. **Anthropic 协议适配**已补上（`app/gateway/anthropic.py`）：上游 `provider_type=anthropic` 时，`/v1/chat/completions` 的请求、响应与 SSE 逐事件互相转换，缓存 token 并入 `prompt_tokens`、`tool_calls` ↔ `tool_use` 互转、鉴权改用 `x-api-key` + `anthropic-version`。
   仍不提供 Anthropic 原生的 `/v1/messages` 入口（对外统一是 OpenAI 兼容接口），图片/视频等能力 Anthropic 协议本身也没有。

## 7. 与 GitHub 最新代码的同步

`legacy/uniTokenHub/` 已同步到 GitHub `master` 的 `ed46d2b`（比首次合并多 46 个提交）。
其中会影响线上行为的改动，已逐项落到 FastAPI 侧：

| 旧提交 | 内容 | 落地情况 |
|---|---|---|
| `29b3630` | 忘记密码两个端点从未实现 | 新增 `email_verify_codes` 表 + `/auth/send-code`、`/auth/reset-password`，判定收敛到 `services/verify_code.py` |
| `04c79cc` | 工单附件校验排在写库之后、绑定 0 行不报错 | 新增 `services/ticket_files.py`：**先校验后写库**、数量/类型/大小白名单、地址前缀校验 |
| `47368f1` `e4e3b3c` | 余额续航与低余额预警 | `billing/runway.py` + `/usage/runway` + 概览页续航条与「建议充值」提示 |
| `fd298f1` `c1663d5` | 邀请返利判定/到账不一致；移除注册即送 | 关闭注册赠送，改为充值返利；邀请人行锁 + 查重，同一被邀请人只发一次 |
| `e5cc5de` `upstream_body` | 流式主动索取 usage | 流式分支强制 `stream_options.include_usage`，并解析 `cached_tokens` |
| `c9f2eda` | 上游 200 但 body 含 error | 视为失败：不扣费、记日志、返回 502 |
| `d875bf1` `76f61a4` | 图片「余额不足却已出图」 | 出图前按 `n × 单价` 预校验余额，不足直接 402 |
| `5fe23ef` `d875bf1` | 并发扣费竞态 | `reserve_credits` / `refund_credits` / `grant_credits` 改条件更新或原子自增 |
| `f2ce7f3` | 不再自动拼 `/v1` | `normalize_base_url` 只在裸域名补 `/v1`，已带 `/v1`、`/v3`、`/api/` 的原样使用 |

未迁的部分集中在 Django 专属的测试契约（`apps/docs/tests/*`）、SEO/部署脚本，以及 Anthropic 原生 `/v1/messages` 对外入口。

**后续补充（Anthropic 直连）**：`app/gateway/anthropic.py` 提供纯函数适配，`app/gateway/providers/anthropic.py` 让 Agents 也能用 Claude 上游，`PROVIDER_TYPES` 与管理端上游表单已加 `anthropic`。计费口径：`prompt_tokens = input_tokens + cache_creation_input_tokens + cache_read_input_tokens`，`prompt_tokens_details.cached_tokens` 只取 `cache_read`，按缓存折扣价计费。
