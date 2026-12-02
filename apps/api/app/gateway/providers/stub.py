import asyncio

from app.gateway.base import BaseProvider, GenerateRequest, GenerateResult, ProgressCallback
from app.gateway.capabilities import CAPABILITY_TO_MODALITY, Capability


class StubProvider(BaseProvider):
    name = "stub"
    supported = set(Capability)
    models = ["stub-v1"]

    async def generate(
        self, request: GenerateRequest, progress_callback: ProgressCallback | None = None
    ) -> GenerateResult:
        await asyncio.sleep(2)
        modality = CAPABILITY_TO_MODALITY[request.capability]
        ext = {"image": "png", "video": "mp4", "model3d": "glb", "text": "txt", "world": "json", "audio": "mp3"}[modality]
        mime = {
            "image": "image/png",
            "video": "video/mp4",
            "model3d": "model/gltf-binary",
            "text": "text/plain",
            "world": "application/json",
            "audio": "audio/mpeg",
        }[modality]
        return GenerateResult(
            provider=self.name,
            model=request.model or self.models[0],
            assets=[
                {
                    "url": f"https://stub.blazeai.local/{request.capability.value}.{ext}",
                    "mime_type": mime,
                    "name": f"stub-{request.capability.value}.{ext}",
                    "meta": {"prompt": request.prompt, "stub": True},
                }
            ],
            raw={"note": "stub provider, replace with real upstream"},
        )
