"""按探测结果收敛导入的渠道与模型状态。

- Key 失效 / 域名不可达的渠道：停用（保留配置，管理员换 Key 后可再启用）
- 绑定到停用渠道的模型：下架（published=false），避免对外展示调不通的模型
- 小米渠道仍可用，但上游已换代到 mimo-v2.6-*：把旧模型名映射到现役型号，
  价格沿用旧档位（需管理员在模型库复核）
"""

import asyncio
import json
import sys

sys.path.insert(0, "/app")

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings

DEAD_UPSTREAMS = [
    "foxcode中转站渠道-GPT",
    "foxcode中转站渠道-claude-aws",
    "foxcode中转站渠道-claude-ultra",
    "us中转站渠道-claude",
    "foxcode中转站渠道-GPT-image",
]

MODEL_REMAP = {
    "mimo-v2.5": "mimo-v2.6-flash",
    "mimo-v2.5-pro": "mimo-v2.6-pro",
}

XIAOMI_MODELS = [
    "mimo-v2.5",
    "mimo-v2.5-pro",
    "mimo-v2.6-flash",
    "mimo-v2.6-pro",
    "mimo-v2.6-pro-ultraspeed",
    "mimo-v2.5-tts",
    "mimo-v2.5-asr",
]


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.begin() as conn:
        for name in DEAD_UPSTREAMS:
            await conn.execute(
                text("UPDATE upstream_configs SET enabled = false WHERE name = :n"), {"n": name}
            )
            await conn.execute(
                text("UPDATE model_catalogs SET published = false WHERE upstream_name = :n"),
                {"n": name},
            )
        for model_key, upstream_model in MODEL_REMAP.items():
            await conn.execute(
                text(
                    "UPDATE model_catalogs SET upstream_model = :u WHERE model_key = :k"
                ),
                {"u": upstream_model, "k": model_key},
            )
        await conn.execute(
            text("UPDATE upstream_configs SET models = CAST(:m AS json) WHERE name = :n"),
            {"m": json.dumps(XIAOMI_MODELS, ensure_ascii=False), "n": "xiaomi账号"},
        )

        rows = list(
            await conn.execute(
                text(
                    "SELECT model_key, published, upstream_name, upstream_model FROM model_catalogs "
                    "WHERE kind = 'text' ORDER BY published DESC, id"
                )
            )
        )
        ups = list(
            await conn.execute(
                text("SELECT name, provider_type, enabled FROM upstream_configs ORDER BY id")
            )
        )
    await engine.dispose()

    print("渠道：")
    for name, provider_type, enabled in ups:
        print(f"  {name:32s} {provider_type:18s} enabled={enabled}")
    print("文本模型：")
    for model_key, published, upstream_name, upstream_model in rows:
        print(f"  {model_key:26s} published={published} upstream={upstream_name} -> {upstream_model}")


asyncio.run(main())
