"""初始化演示数据：把 stub 模型写入模型库并上架，便于全新环境直接跑通创作流程。

用法：
    cd apps/api
    python -m scripts.seed
生产环境请改用管理端录入真实上游模型；本脚本是幂等的，不会覆盖已有条目。
"""

import asyncio

from sqlalchemy import select

from app.billing.service import get_or_create_pricing
from app.core.database import AsyncSessionLocal
from app.models.catalog import ModelCatalog
from app.models.commerce import RechargePlan

SEED_MODELS = [
    ("stub-image", "Stub 图片（演示）", "image", 10, 0, 0),
    ("stub-video", "Stub 视频（演示）", "video", 50, 0, 0),
    ("stub-3d", "Stub 3D（演示）", "image3d", 30, 0, 0),
    ("stub-world", "Stub 场景（演示）", "world", 40, 0, 0),
    ("stub-text", "Stub 文本（演示）", "text", 1, 10, 10),
]


async def main() -> None:
    async with AsyncSessionLocal() as db:
        added = 0
        for key, name, kind, cost, inp, out in SEED_MODELS:
            exists = (
                await db.execute(select(ModelCatalog).where(ModelCatalog.model_key == key))
            ).scalar_one_or_none()
            if exists is not None:
                continue
            db.add(
                ModelCatalog(
                    model_key=key,
                    display_name=name,
                    provider_type="stub",
                    upstream_name="stub",
                    upstream_model="stub-v1",
                    kind=kind,
                    capabilities=[kind],
                    credits_per_call=cost,
                    input_credits_per_mtok=inp,
                    output_credits_per_mtok=out,
                    description="内置演示模型，无需真实上游密钥",
                    published=True,
                    sort_order=10,
                )
            )
            await db.flush()
            await get_or_create_pricing(db, key, kind, name)
            added += 1
        plans = [
            ("体验包", 100, 0, 100, "入门体验", None, 10),
            ("标准包", 1000, 100, 900, "最受欢迎", "热门", 20),
            ("专业包", 5000, 500, 4000, "批量创作", "超值", 30),
        ]
        for name, credits, bonus, price, desc, badge, order in plans:
            exists = (
                await db.execute(select(RechargePlan).where(RechargePlan.name == name))
            ).scalar_one_or_none()
            if exists is not None:
                continue
            db.add(
                RechargePlan(
                    name=name,
                    credits=credits,
                    bonus_credits=bonus,
                    price_cents=price,
                    description=desc,
                    badge=badge,
                    sort_order=order,
                    enabled=True,
                )
            )
            added += 1
        await db.commit()
        print(f"seed complete: {added} record(s) added")


if __name__ == "__main__":
    asyncio.run(main())
