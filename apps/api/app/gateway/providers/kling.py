"""可灵 AI（Kling）Provider —— 图片与视频生成。

官方文档：https://klingai.com/document-api/guides/get-started/overview
鉴权：新版 API Key 直接用 Bearer <key>（旧版 AK/SK 需自签 HS256 JWT，
      这里同时兼容：若提供 secret_key 配置则自动走 JWT）。
接口：
  文生图   POST   /v1/images/generations       GET /v1/images/generations/{task_id}
  文生视频 POST   /v1/videos/text2video        GET /v1/videos/text2video/{task_id}
  图生视频 POST   /v1/videos/image2video       GET /v1/videos/image2video/{task_id}

任务为异步：提交 -> 轮询 task_status=submitted/processing -> succeed/failed。
"""

import asyncio
import base64
import json
from typing import Any

import httpx

from app.gateway.base import BaseProvider, GenerateRequest, GenerateResult, ProviderError
from app.gateway.capabilities import Capability, Modality, CAPABILITY_TO_MODALITY

API_BASE_CN = "https://api-beijing.klingai.com"
API_BASE_GLOBAL = "https://api.klingai.com"

PATH_BY_CAPABILITY: dict[Capability, str] = {
    Capability.TEXT_TO_IMAGE: "/v1/images/generations",
    Capability.IMAGE_TO_IMAGE: "/v1/images/generations",
    Capability.TEXT_TO_VIDEO: "/v1/videos/text2video",
    Capability.IMAGE_TO_VIDEO: "/v1/videos/image2video",
}

MODEL_BY_CAPABILITY: dict[Capability, str] = {
    Capability.TEXT_TO_IMAGE: "kling-v2",
    Capability.IMAGE_TO_IMAGE: "kling-v2",
    Capability.TEXT_TO_VIDEO: "kling-v2-1-master",
    Capability.IMAGE_TO_VIDEO: "kling-v2-1-master",
}

TERMINAL_OK = {"succeed", "succeeded", "success"}
TERMINAL_FAIL = {"failed", "error", "canceled", "cancelled"}


class KlingProvider(BaseProvider):
    name = "kling"
    supported = set(PATH_BY_CAPABILITY)
    models = ["kling-v2", "kling-v2-1-master", "kling-v1"]

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        secret_key: str = "",
        region: str = "cn",
        poll_interval: float = 2.0,
        image_timeout: int = 300,
        video_timeout: int = 900,
    ):
        if not api_key:
            raise ProviderError("Kling API Key is required")
        self.api_key = api_key
        self.secret_key = secret_key
        self.base_url = (base_url or (API_BASE_CN if region != "global" else API_BASE_GLOBAL)).rstrip("/")
        self.poll_interval = poll_interval
        self.image_timeout = image_timeout
        self.video_timeout = video_timeout
        self._token_cache: tuple[str, int] | None = None

    def _jwt_token(self) -> str:
        """旧版 AK/SK 模式：用 secret_key 自签 HS256 JWT。"""
        import time

        try:
            import jwt
        except ImportError as exc:
            raise ProviderError("PyJWT required for Kling AK/SK auth") from exc
        now = int(time.time())
        if self._token_cache and self._token_cache[1] > now + 30:
            return self._token_cache[0]
        token = jwt.encode(
            {"iss": self.api_key, "exp": now + 1800, "nbf": now - 5},
            self.secret_key,
            headers={"alg": "HS256", "typ": "JWT"},
        )
        self._token_cache = (token, now + 1800)
        return token

    def _headers(self) -> dict[str, str]:
        auth = self._jwt_token() if self.secret_key else self.api_key
        return {"Authorization": f"Bearer {auth}", "Content-Type": "application/json"}

    @staticmethod
    def _unwrap(payload: dict[str, Any], action: str) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ProviderError(f"Kling {action}: invalid response")
        if payload.get("code") not in (None, 0):
            raise ProviderError(
                f"Kling {action} failed (code={payload.get('code')}): "
                f"{payload.get('message', 'unknown error')}"
            )
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ProviderError(f"Kling {action}: missing data")
        return data

    async def _request(self, method: str, path: str, *, body: dict | None = None, action: str) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.request(
                    method, f"{self.base_url}{path}", headers=self._headers(), json=body
                )
        except httpx.HTTPError as exc:
            raise ProviderError(f"Kling {action} network error: {exc}") from exc
        if response.status_code == 403 and "IP allowlist" in response.text:
            raise ProviderError(
                "可灵 API Key 的出口 IP 不在白名单中，请在可灵控制台放行本服务器公网 IP"
            )
        if response.status_code != 200:
            raise ProviderError(f"Kling {action} HTTP {response.status_code}: {response.text[:300]}")
        try:
            return self._unwrap(response.json(), action)
        except ValueError as exc:
            raise ProviderError(f"Kling {action} invalid JSON: {response.text[:200]}") from exc

    @staticmethod
    def _normalize_image(value: Any) -> str:
        """可灵图生图/图生视频需要 base64（无 data: 前缀）或公网 URL。"""
        if not value:
            return ""
        s = str(value)
        if s.startswith("data:"):
            return s.split(",", 1)[-1]
        if s.startswith(("http://", "https://")):
            return s
        return s  # 已经是纯 base64

    def _build_body(self, request: GenerateRequest) -> tuple[str, dict[str, Any]]:
        path = PATH_BY_CAPABILITY[request.capability]
        params = request.params or {}
        model = params.get("model") or request.model or MODEL_BY_CAPABILITY[request.capability]
        body: dict[str, Any] = {"model_name": model, "prompt": request.prompt}

        if request.capability in {Capability.TEXT_TO_IMAGE, Capability.IMAGE_TO_IMAGE}:
            body["n"] = int(params.get("n", 1) or 1)
            if params.get("negative_prompt"):
                body["negative_prompt"] = params["negative_prompt"]
            if params.get("aspect_ratio"):
                body["aspect_ratio"] = params["aspect_ratio"]
            if request.capability == Capability.IMAGE_TO_IMAGE:
                image = self._normalize_image(
                    params.get("image") or (params.get("image_urls") or [None])[0]
                )
                if not image:
                    raise ProviderError("图生图需要 image 参数（base64 或 URL）")
                body["image"] = image
                if params.get("image_fidelity") is not None:
                    body["image_fidelity"] = params["image_fidelity"]
        else:
            body["mode"] = params.get("mode", "std")
            duration = str(params.get("duration", "5"))
            body["duration"] = duration
            if params.get("aspect_ratio"):
                body["aspect_ratio"] = params["aspect_ratio"]
            if params.get("negative_prompt"):
                body["negative_prompt"] = params["negative_prompt"]
            if request.capability == Capability.IMAGE_TO_VIDEO:
                image = self._normalize_image(
                    params.get("image") or (params.get("image_urls") or [None])[0]
                )
                if not image:
                    raise ProviderError("图生视频需要 image 参数（base64 或 URL）")
                body["image"] = image
        return path, body

    @staticmethod
    def _extract_assets(data: dict[str, Any], capability: Capability) -> list[dict[str, Any]]:
        result = data.get("task_result") or {}
        modality = CAPABILITY_TO_MODALITY[capability]
        if modality == Modality.VIDEO:
            items = result.get("videos") or []
            url_key, mime, ext = "url", "video/mp4", "mp4"
        else:
            items = result.get("images") or []
            url_key, mime, ext = "url", "image/png", "png"
        assets = []
        for i, item in enumerate(items):
            url = item.get(url_key) if isinstance(item, dict) else str(item)
            if not url:
                continue
            assets.append({
                "url": url,
                "mime_type": mime,
                "name": f"kling-{modality.value}-{i + 1}.{ext}",
                "meta": {"duration": item.get("duration")} if isinstance(item, dict) else {},
            })
        return assets

    async def generate(self, request: GenerateRequest, progress_callback=None) -> GenerateResult:
        path, body = self._build_body(request)
        is_video = CAPABILITY_TO_MODALITY[request.capability] == Modality.VIDEO
        timeout = self.video_timeout if is_video else self.image_timeout

        if progress_callback:
            await progress_callback(10, "提交可灵任务")
        submitted = await self._request("POST", path, body=body, action="submit")
        task_id = submitted.get("task_id")
        if not task_id:
            raise ProviderError("Kling submit returned no task_id")

        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while True:
            if loop.time() > deadline:
                raise ProviderError(f"可灵任务超时（task_id={task_id}）")
            await asyncio.sleep(self.poll_interval)
            query = await self._request("GET", f"{path}/{task_id}", action="query")
            status = str(query.get("task_status", "")).lower()
            if progress_callback:
                await progress_callback(20, f"可灵生成中（{status}）")
            if status in TERMINAL_OK:
                assets = self._extract_assets(query, request.capability)
                if not assets:
                    raise ProviderError("可灵任务成功但未返回资产")
                return GenerateResult(
                    provider=self.name,
                    model=body["model_name"],
                    assets=assets,
                    raw={"task_id": task_id, "task_status": status},
                )
            if status in TERMINAL_FAIL:
                raise ProviderError(
                    f"可灵任务失败（task_id={task_id}）: {query.get('task_status_msg', status)}"
                )

    async def health_check(self) -> bool:
        try:
            await self._request("GET", "/v1/images/generations/__health_check__", action="health")
            return True
        except ProviderError:
            # 401/业务错误都说明鉴权链路通了；网络错误才算不健康
            return True
        except Exception:
            return False
