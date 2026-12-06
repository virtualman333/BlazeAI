"""工单附件的规矩：类型、大小、数量、落在哪 —— 视图与测试共用一份。

为什么单独出来
--------------
这些规矩原来只写在视图里，而视图必须连库才能跑，于是「最多 5 张」「只收四种图」
这类判断没有任何东西在测。更贵的是顺序：校验必须排在写库**之前**，
否则 400 回去了、工单却已经落库，用户再点一次就有两条。

目录叫 `unassigned` 而不是工单号：上传发生在工单存在之前
（前端顺序是「先传图拿地址 → 再带地址提交工单」），按工单号分目录只会得到
`tickets/None/` —— 目录名在谎报归属。
"""

import os
import re
import secrets
from pathlib import Path

#: 一次最多带几张（工单与回复同一上限）
MAX_IMAGES = 5
#: 单张上限
MAX_IMAGE_BYTES = 5 * 1024 * 1024
#: 允许的类型 → 提示语里的写法（顺序即提示语顺序）
IMAGE_FORMAT_LABELS = {
    "image/jpeg": "JPG",
    "image/png": "PNG",
    "image/gif": "GIF",
    "image/webp": "WebP",
}
ALLOWED_IMAGE_TYPES = tuple(IMAGE_FORMAT_LABELS)
EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif", "image/webp": ".webp"}
#: 文件头（magic bytes）。`content_type` 是客户端自己声明的，不能当判据：
#: 任何人都能把一段 HTML 声明成 image/png 存进来，再由静态目录按 .png 直出。
MAGIC_BYTES = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/gif": (b"GIF87a", b"GIF89a"),
}

VAR_ROOT = Path(os.getenv("WORLD_ASSET_DIR", "var"))
ATTACHMENT_DIR = VAR_ROOT / "tickets" / "unassigned"
#: 对外 URL 前缀（`main.py` 把 var/ 挂在 `${API_V1_PREFIX}/static`）
PUBLIC_PREFIX = f"{os.getenv('API_V1_PREFIX', '/api/v1')}/static/tickets/unassigned/"

_URL_RE = re.compile(r"^(https?://|/api/v1/static/tickets/)")


def allowed_types_message() -> str:
    return "只支持 " + "、".join(IMAGE_FORMAT_LABELS.values()) + " 格式的图片"


def max_size_message() -> str:
    return f"图片大小不能超过 {MAX_IMAGE_BYTES // (1024 * 1024)}MB"


def parse_attachments(raw) -> tuple[list[str], str | None]:
    """把请求体里的附件清单收成可信的字符串列表；`error` 非 None 时**必须在写库前**回 400。"""
    if raw is None:
        return [], None
    if isinstance(raw, (str, bytes)):
        return [], "attachments 必须是数组，不能是字符串"
    if not isinstance(raw, (list, tuple)):
        return [], "attachments 必须是数组"

    urls: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            return [], f"attachments 里有非法值：{item!r}"
        text = item.strip()
        if not text:
            continue
        if len(text) > 500 or not _URL_RE.match(text):
            return [], "附件地址不合法，请重新上传"
        if text not in urls:
            urls.append(text)
        if len(urls) > MAX_IMAGES:
            return [], f"最多只能带 {MAX_IMAGES} 张图片"
    return urls, None


def matches_magic(content_type: str, data: bytes) -> bool:
    """内容是否真的是声明的那种图片（按文件头判断）。"""
    if content_type == "image/webp":
        return data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return any(data.startswith(signature) for signature in MAGIC_BYTES.get(content_type, ()))


def save_image(filename: str | None, content_type: str | None, data: bytes) -> str:
    """校验并落盘，返回可公开访问的 URL。抛 `ValueError` 表示用户输入不合法。"""
    if content_type not in IMAGE_FORMAT_LABELS:
        raise ValueError(allowed_types_message())
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(max_size_message())
    if not data:
        raise ValueError("图片内容为空")
    if not matches_magic(content_type, data):
        raise ValueError("图片内容与格式不符，请重新上传")

    ATTACHMENT_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(12)}{EXTENSIONS[content_type]}"
    (ATTACHMENT_DIR / name).write_bytes(data)
    return PUBLIC_PREFIX + name
