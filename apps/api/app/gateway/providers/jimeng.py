"""即梦 AI（火山引擎）Provider。

参考文档：
- 图片生成 4.0: https://docs.volcengine.com/docs/jimeng-ai/jimeng-ai-image-generation-40-interface-documentation
- 视频生成 3.0 Pro: https://docs.volcengine.com/docs/jimeng-ai/jimeng-ai-video-generation-30-pro-interface-documentation
- API Key 鉴权: https://docs.volcengine.com/docs/AIGCAIzhongtaigongyongwendang/api-key-usage-guide

接口为异步任务：提交任务 -> 轮询结果。本 Provider 在 generate() 内部完成轮询，
通过 progress_callback 把阶段进度透传给 SSE。
"""

import asyncio
from typing import Any, Awaitable, Callable

import httpx

from app.gateway.base import BaseProvider, GenerateRequest, GenerateResult, ProviderError
from app.gateway.capabilities import Capability

ProgressCallback = Callable[[int, str], Awaitable[None]]

API_BASE = "https://openapi.cv.volces.com"
SUBMIT_PATH = "/api/common/v3/submit_task_v2"
RESULT_PATH = "/api/common/v3/get_result_v2"

REQ_KEY_BY_CAPABILITY: dict[Capability, str] = {
    Capability.TEXT_TO_IMAGE: "jimeng_t2i_v40",
    Capability.IMAGE_TO_IMAGE: "jimeng_t2i_v40",
    Capability.TEXT_TO_VIDEO: "jimeng_ti2v_v30_pro",
    Capability.IMAGE_TO_VIDEO: "jimeng_ti2v_v30_pro",
}

SUCCESS_CODE = 10000
TERMINAL_FAILURES = {"not_found", "expired"}


class JimengProvider(BaseProvider):
    """即梦 AI Provider，使用 API Key Bearer 鉴权。"""

    name = "jimeng"
    supported = {
        Capability.TEXT_TO_IMAGE,
        Capability.IMAGE_TO_IMAGE,
        Capability.TEXT_TO_VIDEO,
        Capability.IMAGE_TO_VIDEO,
    }
    models = ["jimeng-t2i-4.0", "jimeng-ti2v-3.0-pro"]

    def __init__(
        self,
        api_key: str,
        base_url: str = API_BASE,
        poll_interval: float = 2.0,
        image_timeout: int = 300,
        video_timeout: int = 900,
    ):
        if not api_key:
            raise ProviderError("Jimeng API Key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.poll_interval = poll_interval
        self.image_timeout = image_timeout
        self.video_timeout = video_timeout

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _check_code(payload: dict[str, Any], action: str) -> dict[str, Any]:
        code = payload.get("code")
        if code != SUCCESS_CODE:
            raise ProviderError(
                f"Jimeng {action} failed (code={code}): {payload.get('message', 'unknown error')} "
                f"request_id={payload.get('request_id', '')}"
            )
        return payload.get("data") or {}

    async def _post(self, path: str, body: dict[str, Any], action: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=60) as client:
            try:
                response = await client.post(
                    f"{self.base_url}{path}", headers=self._headers(), json=body
                )
            except httpx.HTTPError as exc:
                raise ProviderError(f"Jimeng {action} network error: {exc}") from exc

        if response.status_code != 200:
            raise ProviderError(
                f"Jimeng {action} HTTP {response.status_code}: {response.text[:300]}"
            )
        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError(f"Jimeng {action} invalid JSON: {response.text[:200]}") from exc

    async def submit(self, req_key: str, payload: dict[str, Any]) -> str:
        body = {"req_key": req_key, **payload}
        data = self._check_code(await self._post(SUBMIT_PATH, body, "submit"), "submit")
        task_id = data.get("task_id")
        if not task_id:
            raise ProviderError("Jimeng submit returned no task_id")
        return str(task_id)

    async def query(self, req_key: str, task_id: str) -> dict[str, Any]:
        body = {"req_key": req_key, "task_id": task_id, "req_json": '{"return_url":true}'}
        data = self._check_code(await self._post(RESULT_PATH, body, "query"), "query")
        return data

    async def health_check(self) -> bool:
        try:
            # 用一个无效 req_key 探测鉴权：鉴权失败会返回 401，鉴权通过返回业务错误码
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    f"{self.base_url}{SUBMIT_PATH}",
                    headers=self._headers(),
                    json={"req_key": "__health_check__", "prompt": "test"},
                )
            return response.status_code != 401
        except httpx.HTTPError:
            return False

    async def generate(
        self,
        request: GenerateRequest,
        progress_callback: ProgressCallback | None = None,
    ) -> GenerateResult:
        req_key = REQ_KEY_BY_CAPABILITY.get(request.capability)
        if req_key is None:
            raise ProviderError(f"Jimeng does not support {request.capability.value}")

        is_video = request.capability in {
            Capability.TEXT_TO_VIDEO,
            Capability.IMAGE_TO_VIDEO,
        }
        timeout = self.video_timeout if is_video else self.image_timeout

        # 构建业务参数（只透传文档支持的字段，避免上游报错）
        body: dict[str, Any] = {"prompt": request.prompt}
        params = request.params or {}
        for key in (
            "image_urls",
            "size",
            "width",
            "height",
            "scale",
            "force_single",
            "min_ratio",
            "max_ratio",
            "seed",
            "frames",
            "aspect_ratio",
        ):
            if key in params and params[key] is not None:
                body[key] = params[key]

        if progress_callback:
            await progress_callback(10, "提交即梦任务")
        task_id = await self.submit(req_key, body)

        if progress_callback:
            await progress_callback(20, f"即梦任务已提交 {task_id[:12]}")

        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        last_status = ""

        while loop.time() < deadline:
            await asyncio.sleep(self.poll_interval)
            data = await self.query(req_key, task_id)
            status = data.get("status", "")
            if status != last_status:
                last_status = status
                if progress_callback and status in {"in_queue", "generating"}:
                    await progress_callback(
                        30 if status == "in_queue" else 50,
                        "即梦任务排队中" if status == "in_queue" else "即梦生成中",
                    )

            if status == "done":
                return self._build_result(req_key, task_id, data, request)

            if status in TERMINAL_FAILURES:
                raise ProviderError(f"Jimeng task {task_id} {status}")

        raise ProviderError(f"Jimeng task {task_id} timed out after {timeout}s")

    def _build_result(
        self, req_key: str, task_id: str, data: dict[str, Any], request: GenerateRequest
    ) -> GenerateResult:
        assets: list[dict[str, Any]] = []

        if req_key == "jimeng_t2i_v40":
            urls = data.get("image_urls") or []
            if not urls:
                b64s = data.get("binary_data_base64") or []
                assets = [
                    {
                        "url": f"data:image/png;base64,{b64}",
                        "mime_type": "image/png",
                        "name": f"jimeng-{task_id}-{idx}.png",
                        "meta": {"source": "jimeng", "task_id": task_id, "expires_hours": 24},
                    }
                    for idx, b64 in enumerate(b64s)
                ]
            else:
                assets = [
                    {
                        "url": url,
                        "mime_type": "image/png",
                        "name": f"jimeng-{task_id}-{idx}.png",
                        "meta": {"source": "jimeng", "task_id": task_id, "expires_hours": 24},
                    }
                    for idx, url in enumerate(urls)
                ]
        else:
            url = data.get("video_url")
            if not url:
                raise ProviderError(f"Jimeng task {task_id} done but no video_url")
            assets = [
                {
                    "url": url,
                    "mime_type": "video/mp4",
                    "name": f"jimeng-{task_id}.mp4",
                    "meta": {"source": "jimeng", "task_id": task_id, "expires_hours": 1},
                }
            ]

        if not assets:
            raise ProviderError(f"Jimeng task {task_id} done but no assets")

        return GenerateResult(
            provider=self.name,
            model=request.model or ("jimeng-t2i-4.0" if req_key == "jimeng_t2i_v40" else "jimeng-ti2v-3.0-pro"),
            assets=assets,
            raw={"task_id": task_id, "req_key": req_key, "aigc_meta_tagged": data.get("aigc_meta_tagged")},
        )
