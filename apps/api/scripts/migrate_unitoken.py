"""uniTokenHub（Django + MySQL）→ BlazeAI（FastAPI + PostgreSQL）数据迁移。

用法（在 apps/api 目录下，或在 api 容器内）：

    # 源库：MySQL（异步驱动 aiomysql）或已导出的 JSON 目录（二选一）
    export UTH_MYSQL_URL="mysql+aiomysql://user:pass@127.0.0.1:3306/unitokenhub?charset=utf8mb4"
    export UTH_JSON_DIR=/tmp/uth-json          # 或者：每张表一个 <table>.json
    export UTH_ATTACHMENT_DIR=/app/var/tickets/unassigned   # 工单图片已复制到这里时才会写附件

    python -m scripts.migrate_unitoken --dry-run     # 先看统计，不写库
    python -m scripts.migrate_unitoken               # 正式写入

换算规则
--------
用户      users.balance（元）        → users.credits = balance × 100（1 积分 = 0.01 元）
密码      Django pbkdf2_sha256       → 原样保留，登录成功后自动升级为 argon2
API 密钥  api_keys.key（明文）       → key_hash = sha256(明文)，明文不再落库；**老密钥继续可用**
上游渠道  upstream_accounts          → upstream_configs（openai→openai_compatible，anthropic→anthropic，
                                       gemini 暂不支持，跳过并报告）
模型      ai_models + 绑定 + 分类     → model_catalogs（价格 元/百万 tokens → 积分/百万 tokens ×100）
调用日志  usage_logs + api_access_logs → api_call_logs（费用 ×100，带上模型名与上游名）
卡密/套餐 card_passwords / recharge_packages → card_secrets / recharge_plans
工单      tickets / replies / images  → tickets / ticket_replies，图片按新地址写进 attachments
账单      bills                      → credit_transactions（recharge→purchase，统计口径才对得上）

幂等：用户按 email、密钥按 key_hash、卡密按 code、渠道按 name、模型按 model_key 判重；
日志与账单按 (user_id, created_at, 金额/端点) 粗判重，重复执行不会翻倍。
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings  # noqa: E402

MYSQL_URL = os.getenv("UTH_MYSQL_URL", "")
JSON_DIR = os.getenv("UTH_JSON_DIR", "")
ATTACHMENT_DIR = Path(os.getenv("UTH_ATTACHMENT_DIR", "var/tickets/unassigned"))
ATTACHMENT_PREFIX = "/api/v1/static/tickets/unassigned/"

TICKET_STATUS = {"pending": "pending", "processing": "processing", "resolved": "resolved"}
TICKET_PRIORITY = {"low": "low", "medium": "medium", "high": "high", "urgent": "urgent"}
TICKET_CATEGORY = {
    "account": "account",
    "billing": "billing",
    "tech_support": "api",
    "api": "api",
    "feature": "other",
    "other": "other",
}
BILL_TYPE = {
    "recharge": "purchase",
    "consume": "consume",
    "refund": "refund",
    "bonus": "bonus",
    "adjust": "adjust",
}
#: 旧分类名 → 我们的创作类型；没有映射的（Embedding、语音合成等）不导入
CATEGORY_KIND = {"大语言模型": "text", "视觉模型": "text", "图像生成": "image"}
PROTOCOL_PROVIDER = {"openai": "openai_compatible", "anthropic": "anthropic"}


def to_credits(value) -> int:
    """元 → 积分（1 积分 = 0.01 元）。"""
    if value is None:
        return 0
    return int(round(Decimal(str(value)) * 100))


def to_cents(value) -> int:
    if value is None:
        return 0
    return int(round(Decimal(str(value)) * 100))


def sha256(value: str) -> str:
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


def as_json(value, default):
    """MySQL 的 JSON 列经 aiomysql 回来是字符串，统一成 Python 对象。"""
    if value is None:
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def as_bool(value, default=True) -> bool:
    """MySQL 的 tinyint(1) 经不同驱动可能回来是 0/1、'0'/'1' 或 bool。"""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text_value = str(value).strip().lower()
    if text_value in {"1", "true", "yes", "t"}:
        return True
    if text_value in {"0", "false", "no", "f", ""}:
        return False
    return default


def as_dt(value):
    if isinstance(value, datetime):
        return value
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(str(value)[:26], fmt)
        except ValueError:
            continue
    return None


def log(message: str) -> None:
    print(message, flush=True)


class Source:
    async def fetch(self, table: str) -> list[dict]:  # pragma: no cover - 接口
        raise NotImplementedError

    async def close(self) -> None:
        return None


class MySQLSource(Source):
    def __init__(self, url: str) -> None:
        # 不用连接池：aiomysql 0.2 的 ping() 需要 reconnect 参数，
        # 开着 pool_pre_ping 时第二次取连接就 TypeError（表现为「部分表读不到」）。
        self.engine = create_async_engine(url, poolclass=NullPool)

    async def fetch(self, table: str) -> list[dict]:
        async with self.engine.connect() as conn:
            result = await conn.execute(text(f"SELECT * FROM `{table}`"))
            return [dict(row._mapping) for row in result]

    async def close(self) -> None:
        await self.engine.dispose()


class JSONSource(Source):
    def __init__(self, directory: str) -> None:
        self.directory = Path(directory)

    async def fetch(self, table: str) -> list[dict]:
        path = self.directory / f"{table}.json"
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))


def build_source() -> Source:
    if JSON_DIR:
        log(f"源：JSON 目录 {JSON_DIR}")
        return JSONSource(JSON_DIR)
    if MYSQL_URL:
        log(f"源：MySQL {MYSQL_URL.split('@')[-1]}")
        return MySQLSource(MYSQL_URL)
    raise SystemExit("请设置 UTH_MYSQL_URL 或 UTH_JSON_DIR")


async def safe_fetch(src: Source, table: str) -> list[dict]:
    try:
        return await src.fetch(table)
    except Exception as exc:  # 表可能不存在
        log(f"  跳过表 {table}（{exc.__class__.__name__}）")
        return []


# ------------------------------------------------------------------ 用户与密钥


async def migrate_users(src, dst, dry: bool) -> dict[int, int]:
    old = await safe_fetch(src, "users")
    mapping: dict[int, int] = {}
    created = skipped = renamed = 0

    for u in old:
        email = (u.get("email") or "").strip().lower()
        if not email:
            continue
        exists = (
            await dst.execute(text("SELECT id FROM users WHERE email = :email"), {"email": email})
        ).first()
        if exists:
            mapping[u["id"]] = exists[0]
            skipped += 1
            continue
        if dry:
            mapping[u["id"]] = -u["id"]
            created += 1
            continue

        username = (u.get("username") or email.split("@")[0])[:64]
        clash = (
            await dst.execute(
                text("SELECT id FROM users WHERE username = :name"), {"name": username}
            )
        ).first()
        if clash:
            # 用户名唯一：撞名时带旧 id 后缀，宁可改名也不能让迁移失败
            username = f"{username[:56]}-u{u['id']}"
            renamed += 1

        result = await dst.execute(
            text(
                """
                INSERT INTO users (email, username, hashed_password, credits, is_active,
                                   is_superuser, phone, invite_code, created_at, updated_at)
                VALUES (:email, :username, :hashed_password, :credits, :is_active,
                        :is_superuser, :phone, :invite_code, :created_at, :updated_at)
                RETURNING id
                """
            ),
            {
                "email": email,
                "username": username,
                # 旧表列名是 password（不是 hashed_password）
                "hashed_password": u.get("password") or u.get("hashed_password") or "",
                "credits": to_credits(u.get("balance")),
                "is_active": as_bool(u.get("is_active"), True),
                "is_superuser": (u.get("role") == "admin") or as_bool(u.get("is_superuser"), False),
                "phone": (u.get("phone") or None),
                "invite_code": (u.get("invite_code") or None),
                "created_at": as_dt(u.get("created_at") or u.get("date_joined")) or datetime.utcnow(),
                # updated_at 是 NOT NULL 且无默认值，漏了整批插入会回滚
                "updated_at": as_dt(u.get("updated_at"))
                or as_dt(u.get("created_at") or u.get("date_joined"))
                or datetime.utcnow(),
            },
        )
        mapping[u["id"]] = result.scalar_one()
        created += 1

    if not dry:
        for u in old:
            inviter = mapping.get(u.get("invited_by_id"))
            invitee = mapping.get(u.get("id"))
            if inviter and invitee and inviter > 0 and invitee > 0:
                await dst.execute(
                    text("UPDATE users SET invited_by_id = :inviter WHERE id = :invitee"),
                    {"inviter": inviter, "invitee": invitee},
                )

    log(f"用户：新增 {created}，已存在跳过 {skipped}，撞名改名 {renamed}")
    return mapping


async def migrate_api_keys(src, dst, user_map: dict[int, int], dry: bool) -> dict[int, int]:
    old = await safe_fetch(src, "api_keys")
    key_map: dict[int, int] = {}
    created = skipped = 0

    for k in old:
        user_id = user_map.get(k.get("user_id"))
        raw = (k.get("key") or "").strip()
        if not user_id or not raw:
            continue
        digest = sha256(raw)
        exists = (
            await dst.execute(text("SELECT id FROM api_keys WHERE key_hash = :h"), {"h": digest})
        ).first()
        if exists:
            key_map[k["id"]] = exists[0]
            skipped += 1
            continue
        if dry:
            key_map[k["id"]] = -k["id"]
            created += 1
            continue
        result = await dst.execute(
            text(
                """
                INSERT INTO api_keys (user_id, name, key_prefix, key_hash, is_active,
                                      expires_at, allow_ips, rate_limit, remaining_calls,
                                      total_calls, total_tokens, created_at)
                VALUES (:user_id, :name, :key_prefix, :key_hash, :is_active,
                        :expires_at, :allow_ips, :rate_limit, :remaining_calls,
                        :total_calls, 0, :created_at)
                RETURNING id
                """
            ),
            {
                "user_id": user_id,
                "name": (k.get("name") or "迁移密钥")[:100],
                "key_prefix": raw[:12],
                "key_hash": digest,
                "is_active": as_bool(k.get("is_active"), True),
                "expires_at": as_dt(k.get("expires_at")),
                "allow_ips": k.get("allow_ips") or "",
                "rate_limit": int(k.get("rate_limit") or 60),
                "remaining_calls": k.get("remaining_calls"),
                "total_calls": int(k.get("total_calls") or 0),
                "created_at": as_dt(k.get("created_at")) or datetime.utcnow(),
            },
        )
        key_map[k["id"]] = result.scalar_one()
        created += 1

    log(f"API 密钥：新增 {created}，已存在跳过 {skipped}（明文已哈希，老密钥继续有效）")
    return key_map


# ------------------------------------------------------------------ 渠道与模型


async def migrate_models_and_upstreams(src, dst, dry: bool) -> None:
    """上游渠道 → upstream_configs；模型 + 绑定 → model_catalogs。

    顺序：先算「每个渠道挂了哪些模型」，再写渠道（models 列表），最后写模型
    （模型要引用渠道名）。
    """
    accounts = await safe_fetch(src, "upstream_accounts")
    models = await safe_fetch(src, "ai_models")
    bindings = await safe_fetch(src, "model_upstream_accounts")
    categories = {c["id"]: c.get("name") for c in await safe_fetch(src, "model_categories")}
    providers = {p["id"]: p.get("name") for p in await safe_fetch(src, "model_providers")}

    account_by_id = {a["id"]: a for a in accounts}
    imported_accounts: dict[int, dict] = {}
    skipped_protocol: list[str] = []

    for account in accounts:
        protocol = (account.get("protocol") or "openai").lower()
        provider_type = PROTOCOL_PROVIDER.get(protocol)
        if provider_type is None:
            skipped_protocol.append(f"{account.get('name')}（{protocol}）")
            continue
        imported_accounts[account["id"]] = {
            "name": (account.get("name") or f"upstream-{account['id']}")[:64],
            "provider_type": provider_type,
            "base_url": (account.get("base_url") or "").strip() or None,
            "api_key": (account.get("api_key") or "").strip(),
            # 旧库的 is_available 是 7 月的探测结果，早已过期；这里按 is_active 导入，
            # 真正的可用性交给本网关自己的失败冷却与上线后的探测。
            "enabled": as_bool(account.get("is_active"), True),
            "models": [],
            "capabilities": set(),
        }

    # 模型 → 选中的渠道（启用绑定里权重最高、id 最小者）
    chosen: dict[int, dict] = {}
    for b in bindings:
        if not as_bool(b.get("is_enabled"), True):
            continue
        account = imported_accounts.get(b.get("account_id"))
        if account is None:
            continue
        current = chosen.get(b["model_id"])
        rank = (-int(b.get("weight") or 0), int(b.get("account_id") or 0))
        if current is None or rank < current["rank"]:
            chosen[b["model_id"]] = {"rank": rank, "account": account, "binding": b}

    created = updated = skipped = 0
    for m in models:
        category = categories.get(m.get("category_id"))
        kind = CATEGORY_KIND.get(category or "")
        if kind is None:
            skipped += 1
            continue

        model_key = (m.get("code") or "").strip()[:128]
        if not model_key:
            skipped += 1
            continue

        pick = chosen.get(m["id"])
        account = pick["account"] if pick else None
        binding = pick["binding"] if pick else {}
        if account is not None:
            account["models"].append(model_key)
            account["capabilities"].add(
                "text_to_image" if kind == "image" else "text_generation"
            )

        price_in = to_credits(m.get("input_price"))
        price_out = to_credits(m.get("output_price"))
        price_cached = to_credits(m.get("cached_input_price"))
        per_call = to_credits(m.get("per_image_price")) if kind == "image" else 0
        # 注意 bool()：`and` 链末尾是价格（int），不加会把 200 塞进 boolean 列
        published = bool(
            (m.get("status") == "active")
            and account is not None
            and account["enabled"]
            and ((kind == "text" and (price_in or price_out)) or (kind == "image" and per_call))
        )

        tags = [str(t) for t in as_json(m.get("tags"), [])][:12]
        provider_name = providers.get(m.get("provider_id"))
        if provider_name and provider_name not in tags:
            tags.append(provider_name)

        payload = {
            "model_key": model_key,
            "display_name": (m.get("name") or model_key)[:128],
            "provider_type": account["provider_type"] if account else "openai_compatible",
            "upstream_name": account["name"] if account else None,
            "upstream_model": (m.get("api_model_id") or "").strip() or None,
            "kind": kind,
            "capabilities": json.dumps(
                ["text_to_image"] if kind == "image" else ["text_generation"], ensure_ascii=False
            ),
            "credits_per_call": per_call,
            "input_credits_per_mtok": price_in,
            "output_credits_per_mtok": price_out,
            "cached_credits_per_mtok": price_cached,
            "cost_input_credits_per_mtok": to_credits(binding.get("cost_input_price")),
            "cost_output_credits_per_mtok": to_credits(binding.get("cost_output_price")),
            "description": (m.get("description") or "")[:4000] or None,
            "tags": json.dumps(tags, ensure_ascii=False),
            "form_schema": "[]",
            "published": published,
            "sort_order": int(m.get("order") or 100),
        }

        exists = (
            await dst.execute(
                text("SELECT id FROM model_catalogs WHERE model_key = :k"), {"k": model_key}
            )
        ).first()
        if exists:
            if dry:
                updated += 1
                continue
            await dst.execute(
                text(
                    """
                    UPDATE model_catalogs SET
                        display_name = :display_name, provider_type = :provider_type,
                        upstream_name = :upstream_name, upstream_model = :upstream_model,
                        kind = :kind, capabilities = CAST(:capabilities AS json),
                        credits_per_call = :credits_per_call,
                        input_credits_per_mtok = :input_credits_per_mtok,
                        output_credits_per_mtok = :output_credits_per_mtok,
                        cached_credits_per_mtok = :cached_credits_per_mtok,
                        cost_input_credits_per_mtok = :cost_input_credits_per_mtok,
                        cost_output_credits_per_mtok = :cost_output_credits_per_mtok,
                        description = :description, tags = CAST(:tags AS json),
                        published = :published,
                        sort_order = :sort_order, updated_at = :now
                    WHERE model_key = :model_key
                    """
                ),
                {**payload, "now": datetime.utcnow()},
            )
            updated += 1
        else:
            if dry:
                created += 1
                continue
            await dst.execute(
                text(
                    """
                    INSERT INTO model_catalogs (model_key, display_name, provider_type,
                        upstream_name, upstream_model, kind, capabilities, credits_per_call,
                        input_credits_per_mtok, output_credits_per_mtok, cached_credits_per_mtok,
                        cost_input_credits_per_mtok, cost_output_credits_per_mtok, description,
                        cover_url, tags, form_schema, published, sort_order, created_at, updated_at)
                    VALUES (:model_key, :display_name, :provider_type,
                        :upstream_name, :upstream_model, :kind, CAST(:capabilities AS json),
                        :credits_per_call,
                        :input_credits_per_mtok, :output_credits_per_mtok, :cached_credits_per_mtok,
                        :cost_input_credits_per_mtok, :cost_output_credits_per_mtok, :description,
                        NULL, CAST(:tags AS json), CAST(:form_schema AS json), :published,
                        :sort_order, :now, :now)
                    """
                ),
                {**payload, "now": datetime.utcnow()},
            )
            created += 1

        # 创作端按 model_pricing 计价，保持与模型库一致
        if not dry:
            await dst.execute(
                text(
                    """
                    INSERT INTO model_pricing (model_key, display_name, kind, credits_per_call,
                                               enabled, created_at)
                    VALUES (:model_key, :display_name, :kind, :credits_per_call, true, :now)
                    ON CONFLICT (model_key) DO UPDATE
                    SET display_name = EXCLUDED.display_name, kind = EXCLUDED.kind,
                        credits_per_call = EXCLUDED.credits_per_call
                    """
                ),
                {
                    "model_key": model_key,
                    "display_name": payload["display_name"],
                    "kind": kind,
                    "credits_per_call": max(per_call, 1),
                    "now": datetime.utcnow(),
                },
            )

    up_created = up_updated = 0
    for account in imported_accounts.values():
        params = {
            "name": account["name"],
            "provider_type": account["provider_type"],
            "base_url": account["base_url"],
            "api_key": account["api_key"],
            "capabilities": json.dumps(sorted(account["capabilities"]), ensure_ascii=False),
            "models": json.dumps(sorted(set(account["models"])), ensure_ascii=False),
            "enabled": account["enabled"],
            "now": datetime.utcnow(),
        }
        exists = (
            await dst.execute(text("SELECT id FROM upstream_configs WHERE name = :n"), {"n": params["name"]})
        ).first()
        if exists:
            if not dry:
                await dst.execute(
                    text(
                        """
                        UPDATE upstream_configs SET provider_type = :provider_type,
                            base_url = :base_url, api_key_encrypted = :api_key,
                            capabilities = CAST(:capabilities AS json),
                            models = CAST(:models AS json), enabled = :enabled
                        WHERE name = :name
                        """
                    ),
                    params,
                )
            up_updated += 1
        else:
            if not dry:
                await dst.execute(
                    text(
                        """
                        INSERT INTO upstream_configs (name, provider_type, base_url,
                            api_key_encrypted, capabilities, models, priority, enabled, created_at)
                        VALUES (:name, :provider_type, :base_url, :api_key,
                            CAST(:capabilities AS json), CAST(:models AS json), 100, :enabled, :now)
                        """
                    ),
                    params,
                )
            up_created += 1

    log(
        f"上游渠道：新增 {up_created}，更新 {up_updated}"
        + (f"；不支持的协议跳过 {len(skipped_protocol)} 个：{'、'.join(skipped_protocol)}" if skipped_protocol else "")
    )
    log(f"模型：新增 {created}，更新 {updated}，无分类/无价格跳过 {skipped}")


# ------------------------------------------------------------------ 日志、卡密、套餐


async def migrate_call_logs(src, dst, user_map, key_map, dry: bool) -> None:
    model_names = {
        m["id"]: (m.get("code") or "") for m in await safe_fetch(src, "ai_models")
    }
    account_names = {
        a["id"]: (a.get("name") or "") for a in await safe_fetch(src, "upstream_accounts")
    }
    sources = [
        (
            "usage_logs",
            "endpoint",
            "status_code",
        ),
        (
            "api_access_logs",
            "path",
            "response_status",
        ),
    ]
    total = 0
    for table, endpoint_col, status_col in sources:
        old = await safe_fetch(src, table)
        inserted = 0
        for r in old:
            user_id = user_map.get(r.get("user_id"))
            if not user_id:
                continue
            created_at = as_dt(r.get("created_at")) or datetime.utcnow()
            endpoint = (r.get(endpoint_col) or "/")[:128]
            if dry:
                inserted += 1
                continue
            dup = (
                await dst.execute(
                    text(
                        "SELECT id FROM api_call_logs WHERE user_id = :u AND created_at = :c "
                        "AND endpoint = :e LIMIT 1"
                    ),
                    {"u": user_id, "c": created_at, "e": endpoint},
                )
            ).first()
            if dup:
                continue
            await dst.execute(
                text(
                    """
                    INSERT INTO api_call_logs (user_id, api_key_id, endpoint, method, model,
                                               upstream, status_code, latency_ms, stream,
                                               input_tokens, output_tokens, cached_tokens,
                                               cost_credits, upstream_cost_credits, ip, error,
                                               created_at)
                    VALUES (:user_id, :api_key_id, :endpoint, :method, :model,
                            :upstream, :status_code, :latency_ms, false,
                            :input_tokens, :output_tokens, :cached_tokens,
                            :cost, :upstream_cost, :ip, :error, :created_at)
                    """
                ),
                {
                    "user_id": user_id,
                    "api_key_id": key_map.get(r.get("api_key_id")),
                    "endpoint": endpoint,
                    "method": (r.get("method") or "POST")[:10],
                    "model": (model_names.get(r.get("model_id")) or "")[:128],
                    "upstream": (account_names.get(r.get("upstream_account_id")) or "")[:64],
                    "status_code": int(r.get(status_col) or 0),
                    "latency_ms": int(r.get("response_time") or 0),
                    "input_tokens": int(r.get("input_tokens") or 0),
                    "output_tokens": int(r.get("output_tokens") or 0),
                    "cached_tokens": int(r.get("cached_tokens") or 0),
                    "cost": to_credits(r.get("cost")),
                    "upstream_cost": to_credits(r.get("upstream_cost")),
                    "ip": (r.get("ip_address") or None),
                    "error": (r.get("error_message") or None),
                    "created_at": created_at,
                },
            )
            inserted += 1
        log(f"调用日志 {table}：写入 {inserted}（源 {len(old)} 条）")
        total += inserted
    if not total:
        log("调用日志：没有可迁移记录")


async def migrate_cards(src, dst, user_map, dry: bool) -> None:
    old = await safe_fetch(src, "card_passwords")
    inserted = skipped = 0
    for c in old:
        code = (c.get("code") or "").strip()
        if not code:
            continue
        exists = (
            await dst.execute(text("SELECT id FROM card_secrets WHERE code = :c"), {"c": code})
        ).first()
        if exists:
            skipped += 1
            continue
        if dry:
            inserted += 1
            continue
        await dst.execute(
            text(
                """
                INSERT INTO card_secrets (code, credits, status, batch_no, used_by_id,
                                          used_at, remark, created_at)
                VALUES (:code, :credits, :status, :batch_no, :used_by_id,
                        :used_at, :remark, :created_at)
                """
            ),
            {
                "code": code[:32],
                "credits": to_credits(c.get("amount")),
                "status": "used" if c.get("status") == "used" else "unused",
                "batch_no": (c.get("batch_no") or "")[:50],
                "used_by_id": user_map.get(c.get("used_by_id")),
                "used_at": as_dt(c.get("used_at")),
                "remark": (c.get("remark") or "")[:200],
                "created_at": as_dt(c.get("created_at")) or datetime.utcnow(),
            },
        )
        inserted += 1
    log(f"卡密：写入 {inserted}，已存在跳过 {skipped}")


async def migrate_plans(src, dst, dry: bool) -> None:
    old = await safe_fetch(src, "recharge_packages")
    inserted = 0
    for p in old:
        amount = Decimal(str(p.get("amount") or 0))
        if amount <= 0:
            continue
        name = f"¥{amount.normalize()} 套餐"
        exists = (
            await dst.execute(
                text("SELECT id FROM recharge_plans WHERE name = :n AND price_cents = :p"),
                {"n": name, "p": to_cents(amount)},
            )
        ).first()
        if exists:
            continue
        if dry:
            inserted += 1
            continue
        await dst.execute(
            text(
                """
                INSERT INTO recharge_plans (name, credits, bonus_credits, price_cents,
                                           description, badge, sort_order, enabled, created_at)
                VALUES (:name, :credits, :bonus_credits, :price_cents,
                        :description, NULL, :sort_order, :enabled, :created_at)
                """
            ),
            {
                "name": name[:64],
                "credits": to_credits(amount),
                "bonus_credits": to_credits(p.get("bonus")),
                "price_cents": to_cents(amount),
                "description": (p.get("description") or None),
                "sort_order": int(p.get("sort_order") or 100),
                "enabled": as_bool(p.get("is_active"), True),
                "created_at": as_dt(p.get("created_at")) or datetime.utcnow(),
            },
        )
        inserted += 1
    log(f"充值套餐：写入 {inserted}（源 {len(old)} 条）")


# ------------------------------------------------------------------ 工单与账单


def attachment_url(image_path: str | None) -> str | None:
    """旧图片路径 → 新地址；文件没复制过来就不写，避免工单里出现裂图。"""
    if not image_path:
        return None
    name = Path(str(image_path)).name
    if not name or not (ATTACHMENT_DIR / name).exists():
        return None
    return ATTACHMENT_PREFIX + name


async def migrate_tickets(src, dst, user_map, dry: bool) -> None:
    cats = {c["id"]: (c.get("code") or "other") for c in await safe_fetch(src, "ticket_categories")}
    images = await safe_fetch(src, "ticket_images")

    by_ticket: dict[int, list[str]] = {}
    by_reply: dict[int, list[str]] = {}
    for img in images:
        url = attachment_url(img.get("image"))
        if not url:
            continue
        if img.get("ticket_id"):
            by_ticket.setdefault(img["ticket_id"], []).append(url)
        elif img.get("reply_id"):
            by_reply.setdefault(img["reply_id"], []).append(url)

    old = await safe_fetch(src, "tickets")
    ticket_map: dict[int, int] = {}
    inserted = 0
    for t in old:
        user_id = user_map.get(t.get("user_id"))
        if not user_id:
            continue
        if dry:
            ticket_map[t["id"]] = -t["id"]
            inserted += 1
            continue
        result = await dst.execute(
            text(
                """
                INSERT INTO tickets (user_id, category, title, content, status, priority,
                                     assigned_to_id, resolved_at, attachments, created_at, updated_at)
                VALUES (:user_id, :category, :title, :content, :status, :priority,
                        :assigned_to_id, :resolved_at, CAST(:attachments AS json),
                        :created_at, :updated_at)
                RETURNING id
                """
            ),
            {
                "user_id": user_id,
                "category": TICKET_CATEGORY.get(cats.get(t.get("category_id"), "other"), "other"),
                "title": (t.get("title") or "工单")[:200],
                "content": t.get("content") or "",
                "status": TICKET_STATUS.get(t.get("status"), "pending"),
                "priority": TICKET_PRIORITY.get(t.get("priority"), "medium"),
                "assigned_to_id": user_map.get(t.get("assigned_to_id")),
                "resolved_at": as_dt(t.get("resolved_at")),
                "attachments": json.dumps(by_ticket.get(t["id"], []), ensure_ascii=False),
                "created_at": as_dt(t.get("created_at")) or datetime.utcnow(),
                "updated_at": as_dt(t.get("updated_at")) or datetime.utcnow(),
            },
        )
        ticket_map[t["id"]] = result.scalar_one()
        inserted += 1

    replies = 0
    for r in await safe_fetch(src, "ticket_replies"):
        ticket_id = ticket_map.get(r.get("ticket_id"))
        user_id = user_map.get(r.get("user_id"))
        if not ticket_id or not user_id or dry:
            continue
        await dst.execute(
            text(
                """
                INSERT INTO ticket_replies (ticket_id, user_id, content, is_staff, attachments, created_at)
                VALUES (:ticket_id, :user_id, :content, :is_staff,
                        CAST(:attachments AS json), :created_at)
                """
            ),
            {
                "ticket_id": ticket_id,
                "user_id": user_id,
                "content": r.get("content") or "",
                "is_staff": as_bool(r.get("is_staff_reply"), False),
                "attachments": json.dumps(by_reply.get(r["id"], []), ensure_ascii=False),
                "created_at": as_dt(r.get("created_at")) or datetime.utcnow(),
            },
        )
        replies += 1

    log(
        f"工单：写入 {inserted}，回复 {replies}，"
        f"附件 {sum(len(v) for v in by_ticket.values()) + sum(len(v) for v in by_reply.values())} 张"
        f"（图片未复制到 {ATTACHMENT_DIR} 的不会写）"
    )


async def migrate_bills(src, dst, user_map, dry: bool) -> None:
    old = await safe_fetch(src, "bills")
    inserted = skipped = 0
    for b in old:
        user_id = user_map.get(b.get("user_id"))
        if not user_id:
            continue
        amount = to_credits(b.get("amount"))
        if amount == 0:
            continue
        created_at = as_dt(b.get("created_at")) or datetime.utcnow()
        if dry:
            inserted += 1
            continue
        dup = (
            await dst.execute(
                text(
                    "SELECT id FROM credit_transactions WHERE user_id = :u AND created_at = :c "
                    "AND amount = :a LIMIT 1"
                ),
                {"u": user_id, "c": created_at, "a": amount},
            )
        ).first()
        if dup:
            skipped += 1
            continue
        await dst.execute(
            text(
                """
                INSERT INTO credit_transactions (user_id, amount, balance_after, type,
                                                ref_type, ref_id, description, created_at)
                VALUES (:user_id, :amount, :balance_after, :type,
                        'legacy', NULL, :description, :created_at)
                """
            ),
            {
                "user_id": user_id,
                "amount": amount,
                "balance_after": to_credits(b.get("balance")),
                "type": BILL_TYPE.get(b.get("type"), "adjust"),
                "description": (b.get("description") or "")[:500] or None,
                "created_at": created_at,
            },
        )
        inserted += 1
    log(f"账单流水：写入 {inserted}，已存在跳过 {skipped}")


async def report_configs(src) -> None:
    """邀请比例与邮件配置不写库，只报告出来（要落到 .env.prod）。"""
    for row in await safe_fetch(src, "invite_config"):
        log(
            "邀请配置：rebate_type=%s ratio=%s（建议 INVITE_REBATE_RATIO=%s）"
            % (row.get("rebate_type"), row.get("rebate_ratio"), row.get("rebate_ratio"))
        )
    for row in await safe_fetch(src, "email_config"):
        log(
            "邮件配置：enabled=%s host=%s port=%s ssl=%s tls=%s user=%s from=%s 有效期=%s 分钟 重发间隔=%s 秒"
            % (
                row.get("is_enabled"),
                row.get("smtp_host"),
                row.get("smtp_port"),
                row.get("use_ssl"),
                row.get("use_tls"),
                row.get("smtp_user"),
                row.get("from_email"),
                row.get("code_expire_minutes"),
                row.get("code_resend_seconds"),
            )
        )


async def main(dry: bool) -> None:
    target_url = os.getenv("BLAZE_PG_URL") or settings.DATABASE_URL
    log(f"uniTokenHub → BlazeAI（{'试运行' if dry else '正式写入'}）")
    log(f"目标库：{target_url.split('@')[-1]}")

    src = build_source()
    pg = create_async_engine(target_url, pool_pre_ping=True)

    async with pg.begin() as dst:
        user_map = await migrate_users(src, dst, dry)
        key_map = await migrate_api_keys(src, dst, user_map, dry)
        await migrate_models_and_upstreams(src, dst, dry)
        await migrate_call_logs(src, dst, user_map, key_map, dry)
        await migrate_cards(src, dst, user_map, dry)
        await migrate_plans(src, dst, dry)
        await migrate_tickets(src, dst, user_map, dry)
        await migrate_bills(src, dst, user_map, dry)
        await report_configs(src)

    await src.close()
    await pg.dispose()
    if dry:
        log("试运行结束，数据库未变更。确认统计无误后去掉 --dry-run 正式执行。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="uniTokenHub → BlazeAI 数据迁移")
    parser.add_argument("--dry-run", action="store_true", help="只统计不写库")
    args = parser.parse_args()
    asyncio.run(main(args.dry_run))
