import httpx

from app.gateway.base import (
    BaseProvider,
    GenerateRequest,
    GenerateResult,
    ProgressCallback,
    ProviderError,
)
from app.gateway.capabilities import Capability


class OpenAICompatibleProvider(BaseProvider):
    """支持 OpenAI 风格 /v1/images/generations 与 /v1/chat/completions 的上游。"""

    name = "openai_compatible"
    supported = {
        Capability.TEXT_TO_IMAGE,
        Capability.IMAGE_TO_IMAGE,
        Capability.TEXT_GENERATION,
    }
    models = ["gpt-image-1", "dall-e-3", "gpt-4o-mini"]

    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def health_check(self) -> bool:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            return response.status_code == 200

    async def generate(
        self, request: GenerateRequest, progress_callback: ProgressCallback | None = None
    ) -> GenerateResult:
        model = request.model or self.models[0]
        headers = {"Authorization": f"Bearer {self.api_key}"}

        async with httpx.AsyncClient(timeout=300) as client:
            if request.capability in {Capability.TEXT_TO_IMAGE, Capability.IMAGE_TO_IMAGE}:
                payload = {
                    "model": model,
                    "prompt": request.prompt,
                    "n": request.params.get("n", 1),
                    "size": request.params.get("size", "1024x1024"),
                    "response_format": "url",
                }
                response = await client.post(
                    f"{self.base_url}/images/generations",
                    headers=headers,
                    json=payload,
                )
                if response.status_code != 200:
                    raise ProviderError(f"Upstream error {response.status_code}: {response.text[:200]}")
                data = response.json()
                assets = [
                    {
                        "url": item.get("url") or item.get("b64_json", ""),
                        "mime_type": "image/png",
                        "name": f"{model}-{idx}.png",
                        "meta": {"revised_prompt": item.get("revised_prompt")},
                    }
                    for idx, item in enumerate(data.get("data", []))
                ]
                return GenerateResult(provider=self.name, model=model, assets=assets, raw=data)

            if request.capability == Capability.TEXT_GENERATION:
                payload = {
                    "model": model,
                    "messages": [{"role": "user", "content": request.prompt}],
                }
                response = await client.post(
                    f"{self.base_url}/chat/completions", headers=headers, json=payload
                )
                if response.status_code != 200:
                    raise ProviderError(f"Upstream error {response.status_code}: {response.text[:200]}")
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return GenerateResult(
                    provider=self.name,
                    model=model,
                    assets=[{"url": "", "mime_type": "text/plain", "name": "result.txt", "meta": {}}],
                    raw={"content": content},
                )

        raise ProviderError(f"Unsupported capability: {request.capability}")
