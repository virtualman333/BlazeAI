"""把上游返回的临时资产 URL 转存到本地，避免 24h / 1h 后链接失效。

转存是尽力而为：下载失败、超时、超大文件都保留原 URL 并记录原因，
绝不阻断创作任务本身。生产环境可把这里换成 S3 / MinIO，接口不变。
"""

import logging
import mimetypes
import uuid
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

ASSET_ROOT = Path(__file__).resolve().parents[2] / "var" / "assets"
PUBLIC_PREFIX = "/api/v1/files"
MAX_BYTES = 50 * 1024 * 1024

EXT_BY_MIME = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "model/gltf-binary": ".glb",
    "application/json": ".json",
    "text/plain": ".txt",
}


async def persist_asset(
    url: str,
    *,
    user_id: int,
    task_id: str,
    mime_type: str | None = None,
) -> tuple[str, dict]:
    """返回 (可长期访问的 URL, 需要合并进资产 meta 的字段)。"""
    if not url or not url.startswith(("http://", "https://")):
        return url, {}

    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            async with client.stream("GET", url) as response:
                if response.status_code >= 400:
                    return url, {"persist_error": f"upstream {response.status_code}"}
                content_type = (
                    response.headers.get("content-type") or mime_type or ""
                ).split(";")[0].strip().lower()
                ext = EXT_BY_MIME.get(content_type) or mimetypes.guess_extension(content_type) or ".bin"
                folder = ASSET_ROOT / str(user_id)
                folder.mkdir(parents=True, exist_ok=True)
                filename = f"{uuid.uuid4().hex}{ext}"
                path = folder / filename
                size = 0
                with path.open("wb") as target:
                    async for chunk in response.aiter_bytes(64 * 1024):
                        size += len(chunk)
                        if size > MAX_BYTES:
                            path.unlink(missing_ok=True)
                            return url, {"persist_error": "asset exceeds 50MB"}
                        target.write(chunk)
        return f"{PUBLIC_PREFIX}/{user_id}/{filename}", {
            "source_url": url,
            "stored": True,
            "bytes": size,
        }
    except Exception as exc:
        logger.warning("asset persist failed for %s: %s", url, exc)
        return url, {"persist_error": str(exc)[:200]}


def remove_persisted_asset(url: str | None) -> None:
    """删除转存到本地的资产文件，只处理 /api/v1/files/<user>/<file>。

    由 persist_asset 生成的文件名全局唯一，删除不会影响其它资产；
    demo / world 下的共享文件不在这里处理。
    """
    if not url or not url.startswith(PUBLIC_PREFIX + "/"):
        return
    try:
        relative = url[len(PUBLIC_PREFIX) + 1 :]
        if "/" not in relative:
            return
        path = (ASSET_ROOT / relative).resolve()
        parent = ASSET_ROOT.resolve()
        if parent not in path.parents:
            return
        path.unlink(missing_ok=True)
    except Exception as exc:
        logger.warning("remove persisted asset failed for %s: %s", url, exc)
