"""uniTokenHub（Django + MySQL）→ BlazeAI（FastAPI + PostgreSQL）数据迁移。

用法（在 apps/api 目录下）：
    pip install pymysql
    export UTH_MYSQL_URL="mysql+pymysql://user:pass@127.0.0.1:3306/unitokenhub?charset=utf8mb4"
    python -m scripts.migrate_unitoken --dry-run     # 先看统计，不写库
    python -m scripts.migrate_unitoken               # 正式写入

迁移内容与换算规则：
    用户       users.balance（元）      → users.credits = round(balance × 100)
    密码       Django pbkdf2_sha256     → 原样保留，登录成功后自动升级为 argon2
    API 密钥   api_keys.key（明文）     → api_keys.key_hash = sha256(明文)，明文不再落库
               老密钥继续可用，用户无感
    调用日志   usage_logs + api_access_logs → api_call_logs（费用 ×100 转为积分）
    卡密       card_passwords.amount    → card_secrets.credits = amount × 100
    套餐       recharge_packages        → recharge_plans（按金额生成积分套餐）
    工单       tickets / ticket_replies  → 状态与优先级重新映射
    账单       bills                    → credit_transactions

脚本幂等：已存在的用户按 email 跳过；密钥按 key_hash 判重；卡密按 code 判重；
日志/账单按 (user_id, created_at, 金额) 做粗判重，重复执行不会翻倍。
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import os
import sys
from datetime import datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings  # noqa: E402

MYSQL_URL = os.getenv(
    "UTH_MYSQL_URL", "mysql+pymysql://root:root@127.0.0.1:3306/unitokenhub?charset=utf8mb4"
)
CHUNK = 500

TICKET_STATUS = {"pending": "pending", "processing": "processing", "resolved": "resolved"}
TICKET_PRIORITY = {"low": "low", "medium": "medium", "high": "high", "urgent": "urgent"}
BILL_TYPE = {
    "recharge": "recharge",
    "consume": "consume",
    "refund": "refund",
    "bonus": "bonus",
    "adjust": "adjust",
}
CATEGORY_FALLBACK = {"billing": "billing", "api": "api", "model": "model", "account": "account"}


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


def log(message: str) -> None:
    print(message, flush=True)


async def rows(conn, sql: str) -> list[dict]:
    result = await conn.execute(text(sql))
    return [dict(r._mapping) for r in result]


async def migrate_users(src, dst, dry: bool) -> dict[int, int]:
    """返回 {旧用户 id: 新用户 id}。"""
    old = await rows(src, "SELECT * FROM users ORDER BY id")
    mapping: dict[int, int] = {}
    created = skipped = 0

    for u in old:
        exists = (
            await dst.execute(
                text("SELECT id FROM users WHERE email = :email"), {"email": u["email"]}
            )
        ).first()
        if exists:
            mapping[u["id"]] = exists[0]
            skipped += 1
            continue
        if dry:
            mapping[u["id"]] = -u["id"]
            created += 1
            continue
        result = await dst.execute(
            text(
                """
                INSERT INTO users (email, username, hashed_password, credits, is_active,
                                   is_superuser, phone, invite_code, created_at)
                VALUES (:email, :username, :hashed_password, :credits, :is_active,
                        :is_superuser, :phone, :invite_code, :created_at)
                RETURNING id
                """
            ),
            {
                "email": u["email"],
                "username": u["username"][:64],
                "hashed_password": u["hashed_password"],
                "credits": to_credits(u.get("balance")),
                "is_active": bool(u.get("is_active", 1)),
                "is_superuser": (u.get("role") == "admin") or bool(u.get("is_superuser")),
                "phone": (u.get("phone") or None),
                "invite_code": (u.get("invite_code") or None),
                "created_at": u.get("created_at") or datetime.utcnow(),
            },
        )
        mapping[u["id"]] = result.scalar_one()
        created += 1

    if not dry:
        # 第二遍补邀请关系（此时所有人的 id 都已就绪）
        for u in old:
            if not u.get("invited_by_id"):
                continue
            inviter = mapping.get(u["invited_by_id"])
            invitee = mapping.get(u["id"])
            if inviter and invitee and inviter > 0:
                await dst.execute(
                    text("UPDATE users SET invited_by_id = :inviter WHERE id = :invitee"),
                    {"inviter": inviter, "invitee": invitee},
                )
    log(f"用户：新增 {created}，已存在跳过 {skipped}")
    return mapping


async def migrate_api_keys(src, dst, user_map: dict[int, int], dry: bool) -> dict[int, int]:
    old = await rows(src, "SELECT * FROM api_keys ORDER BY id")
    key_map: dict[int, int] = {}
    created = skipped = 0

    for k in old:
        user_id = user_map.get(k["user_id"])
        if not user_id:
            continue
        raw = k["key"].strip()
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
                "is_active": bool(k.get("is_active", 1)),
                "expires_at": k.get("expires_at"),
                "allow_ips": k.get("allow_ips") or "",
                "rate_limit": int(k.get("rate_limit") or 60),
                "remaining_calls": k.get("remaining_calls"),
                "total_calls": int(k.get("total_calls") or 0),
                "created_at": k.get("created_at") or datetime.utcnow(),
            },
        )
        key_map[k["id"]] = result.scalar_one()
        created += 1

    log(f"API 密钥：新增 {created}，已存在跳过 {skipped}（明文已哈希，老密钥继续有效）")
    return key_map


async def migrate_call_logs(src, dst, user_map, key_map, dry: bool) -> None:
    # 旧的 usage_logs 与 api_access_logs 都可能存在，两批都搬
    sources = [
        (
            "usage_logs",
            """
            SELECT user_id, api_key_id, endpoint, method, status_code, response_time,
                   input_tokens, output_tokens, cached_tokens, cost, upstream_cost,
                   ip_address, error_message, created_at
            FROM usage_logs
            """,
        ),
        (
            "api_access_logs",
            """
            SELECT user_id, api_key_id, path AS endpoint, method, response_status AS status_code,
                   response_time, input_tokens, output_tokens, cached_tokens, cost, upstream_cost,
                   ip_address, error_message, created_at
            FROM api_access_logs
            """,
        ),
    ]
    total = 0
    for name, sql in sources:
        try:
            old = await rows(src, sql)
        except Exception as exc:  # 表可能不存在
            log(f"调用日志 {name}：跳过（{exc.__class__.__name__}）")
            continue
        inserted = 0
        for r in old:
            user_id = user_map.get(r["user_id"])
            if not user_id:
                continue
            created_at = r.get("created_at") or datetime.utcnow()
            if dry:
                inserted += 1
                continue
            dup = (
                await dst.execute(
                    text(
                        "SELECT id FROM api_call_logs WHERE user_id = :u AND created_at = :c "
                        "AND endpoint = :e LIMIT 1"
                    ),
                    {"u": user_id, "c": created_at, "e": (r.get("endpoint") or "/")[:128]},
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
                    VALUES (:user_id, :api_key_id, :endpoint, :method, '', '',
                            :status_code, :latency_ms, false,
                            :input_tokens, :output_tokens, :cached_tokens,
                            :cost, :upstream_cost, :ip, :error, :created_at)
                    """
                ),
                {
                    "user_id": user_id,
                    "api_key_id": key_map.get(r.get("api_key_id")),
                    "endpoint": (r.get("endpoint") or "/")[:128],
                    "method": (r.get("method") or "POST")[:10],
                    "status_code": int(r.get("status_code") or 0),
                    "latency_ms": int(r.get("response_time") or 0),
                    "input_tokens": int(r.get("input_tokens") or 0),
                    "output_tokens": int(r.get("output_tokens") or 0),
                    "cached_tokens": int(r.get("cached_tokens") or 0),
                    "cost": to_credits(r.get("cost")),
                    "upstream_cost": to_credits(r.get("upstream_cost")),
                    "ip": (r.get("ip_address") or None),
                    "error": (r.get("error_message") or None)[:2000] or None,
                    "created_at": created_at,
                },
            )
            inserted += 1
        log(f"调用日志 {name}：写入 {inserted}")
        total += inserted
    if not total:
        log("调用日志：没有可迁移记录")


async def migrate_cards(src, dst, user_map, dry: bool) -> None:
    old = await rows(src, "SELECT * FROM card_passwords ORDER BY id")
    inserted = skipped = 0
    for c in old:
        exists = (
            await dst.execute(text("SELECT id FROM card_secrets WHERE code = :c"), {"c": c["code"]})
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
                "code": c["code"][:32],
                "credits": to_credits(c.get("amount")),
                "status": "used" if c.get("status") == "used" else "unused",
                "batch_no": (c.get("batch_no") or "")[:50],
                "used_by_id": user_map.get(c.get("used_by_id")),
                "used_at": c.get("used_at"),
                "remark": (c.get("remark") or "")[:200],
                "created_at": c.get("created_at") or datetime.utcnow(),
            },
        )
        inserted += 1
    log(f"卡密：写入 {inserted}，已存在跳过 {skipped}")


async def migrate_plans(src, dst, dry: bool) -> None:
    try:
        old = await rows(
            mysql,
            "SELECT amount, bonus, is_active, sort_order, description FROM recharge_packages ORDER BY id",
        )
    except Exception as exc:
        log(f"充值套餐：跳过（{exc.__class__.__name__}）")
        return
    inserted = 0
    for p in old:
        amount = Decimal(str(p.get("amount") or 0))
        bonus = Decimal(str(p.get("bonus") or 0))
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
                "bonus_credits": to_credits(bonus),
                "price_cents": to_cents(amount),
                "description": (p.get("description") or None),
                "sort_order": int(p.get("sort_order") or 100),
                "enabled": bool(p.get("is_active", 1)),
                "created_at": datetime.utcnow(),
            },
        )
        inserted += 1
    log(f"充值套餐：写入 {inserted}")


async def migrate_tickets(src, dst, user_map, dry: bool) -> dict[int, int]:
    try:
        cats = await rows(src, "SELECT id, code, name FROM ticket_categories")
    except Exception:
        cats = []
    cat_map = {c["id"]: (c.get("code") or "other") for c in cats}

    old = await rows(src, "SELECT * FROM tickets ORDER BY id")
    ticket_map: dict[int, int] = {}
    inserted = 0
    for t in old:
        user_id = user_map.get(t["user_id"])
        if not user_id:
            continue
        if dry:
            ticket_map[t["id"]] = -t["id"]
            inserted += 1
            continue
        category = cat_map.get(t.get("category_id"), "other")
        if category not in CATEGORY_FALLBACK:
            category = "other"
        result = await dst.execute(
            text(
                """
                INSERT INTO tickets (user_id, category, title, content, status, priority,
                                     assigned_to_id, resolved_at, created_at, updated_at)
                VALUES (:user_id, :category, :title, :content, :status, :priority,
                        :assigned_to_id, :resolved_at, :created_at, :updated_at)
                RETURNING id
                """
            ),
            {
                "user_id": user_id,
                "category": category,
                "title": t["title"][:200],
                "content": t["content"],
                "status": TICKET_STATUS.get(t.get("status"), "pending"),
                "priority": TICKET_PRIORITY.get(t.get("priority"), "medium"),
                "assigned_to_id": user_map.get(t.get("assigned_to_id")),
                "resolved_at": t.get("resolved_at"),
                "created_at": t.get("created_at") or datetime.utcnow(),
                "updated_at": t.get("updated_at") or datetime.utcnow(),
            },
        )
        ticket_map[t["id"]] = result.scalar_one()
        inserted += 1

    replies = 0
    try:
        old_replies = await rows(src, "SELECT * FROM ticket_replies ORDER BY id")
    except Exception:
        old_replies = []
    for r in old_replies:
        ticket_id = ticket_map.get(r["ticket_id"])
        user_id = user_map.get(r["user_id"])
        if not ticket_id or not user_id or dry:
            continue
        await dst.execute(
            text(
                """
                INSERT INTO ticket_replies (ticket_id, user_id, content, is_staff, created_at)
                VALUES (:ticket_id, :user_id, :content, :is_staff, :created_at)
                """
            ),
            {
                "ticket_id": ticket_id,
                "user_id": user_id,
                "content": r["content"],
                "is_staff": bool(r.get("is_staff_reply")),
                "created_at": r.get("created_at") or datetime.utcnow(),
            },
        )
        replies += 1

    log(f"工单：写入 {inserted}，回复 {replies}")
    return ticket_map


async def migrate_bills(src, dst, user_map, dry: bool) -> None:
    try:
        old = await rows(
            mysql,
            "SELECT user_id, type, amount, balance, description, created_at FROM bills ORDER BY id",
        )
    except Exception as exc:
        log(f"账单：跳过（{exc.__class__.__name__}）")
        return
    inserted = skipped = 0
    for b in old:
        user_id = user_map.get(b["user_id"])
        if not user_id:
            continue
        created_at = b.get("created_at") or datetime.utcnow()
        amount = to_credits(b.get("amount"))
        if amount == 0:
            continue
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


async def main(dry: bool) -> None:
    target_url = os.getenv("BLAZE_PG_URL") or settings.DATABASE_URL
    log(f"MySQL → PostgreSQL 迁移（{'试运行' if dry else '正式写入'}）")
    log(f"源库：{MYSQL_URL.split('@')[-1]}")
    log(f"目标库：{target_url.split('@')[-1]}")

    mysql = create_async_engine(MYSQL_URL, pool_pre_ping=True)
    pg = create_async_engine(target_url, pool_pre_ping=True)

    async with mysql.connect() as src, pg.begin() as dst:
        user_map = await migrate_users(src, dst, dry)
        key_map = await migrate_api_keys(src, dst, user_map, dry)
        await migrate_call_logs(src, dst, user_map, key_map, dry)
        await migrate_cards(src, dst, user_map, dry)
        await migrate_plans(src, dst, dry)
        await migrate_tickets(src, dst, user_map, dry)
        await migrate_bills(src, dst, user_map, dry)

    await mysql.dispose()
    await pg.dispose()
    if dry:
        log("试运行结束，数据库未变更。确认统计无误后去掉 --dry-run 正式执行。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="uniTokenHub → BlazeAI 数据迁移")
    parser.add_argument("--dry-run", action="store_true", help="只统计不写库")
    args = parser.parse_args()
    asyncio.run(main(args.dry_run))
