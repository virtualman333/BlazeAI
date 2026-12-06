"""Anthropic 上游：只支持文本生成（Messages 协议）。

请求与响应都经 `app.gateway.anthropic` 转换，缓存 token 因此能被正确计入
prompt_tokens —— 否则命中缓存的请求会被少算。
"""

import httpx

from app.gateway.anthropic import (
    anthropic_endpoint,
    anthropic_headers,
    anthropic_to_openai,
    openai_to_anthropic,
)
from app.gateway.base import (
    BaseProvider,
    GenerateRequest,
    GenerateResult,
    ProgressCallback,
    ProviderError,
)
from app.gateway.capabilities import Capability


class AnthropicProvider(BaseProvider):
    name = "anthropic"
    supported = {Capability.TEXT_GENERATION}
    models = ["claude-sonnet-4-5"]

    def __init__(self, api_key: str, base_url: str = "https://api.anthropic.com/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def health_check(self) -> bool:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                anthropic_endpoint(self.base_url),
                headers=anthropic_headers(self.api_key),
                json={
                    "model": self.models[0],
                    "max_tokens": 1,
                    "messages": [{"role": "user", "content": "ping"}],
                },
            )
            return response.status_code < 500

    async def generate(
        self, request: GenerateRequest, progress_callback: ProgressCallback | None = None
    ) -> GenerateResult:
        if request.capability is not Capability.TEXT_GENERATION:
            raise ProviderError(f"Unsupported capability: {request.capability}")

        model = request.model or self.models[0]
        messages = list(
            request.params.get("messages") or [{"role": "user", "content": request.prompt}]
        )
        system = request.params.get("system")
        if system:
            messages.insert(0, {"role": "system", "content": system})

        # 只带值的参数才传：Anthropic 对 `temperature: null` 这类空值会直接 400
        options = {
            key: request.params[key]
            for key in ("max_tokens", "temperature", "top_p", "tools", "tool_choice", "stop")
            if request.params.get(key) is not None
        }
        payload = openai_to_anthropic({"messages": messages, **options}, model)

        async with httpx.AsyncClient(timeout=300) as client:
            response = await client.post(
                anthropic_endpoint(self.base_url),
                headers=anthropic_headers(self.api_key),
                json=payload,
            )
            if response.status_code != 200:
                raise ProviderError(
                    f"Upstream error {response.status_code}: {response.text[:200]}"
                )
            data = anthropic_to_openai(response.json())

        content = data["choices"][0]["message"]["content"]
        return GenerateResult(
            provider=self.name,
            model=model,
            assets=[{"url": "", "mime_type": "text/plain", "name": "result.txt", "meta": {}}],
            raw={"content": content, "usage": data.get("usage"), "tool_calls": data["choices"][0][
                "message"
            ].get("tool_calls")},
        )
