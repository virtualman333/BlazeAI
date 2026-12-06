import asyncio
import hashlib

from app.gateway.base import BaseProvider, GenerateRequest, GenerateResult, ProgressCallback
from app.gateway.capabilities import CAPABILITY_TO_MODALITY, Capability, Modality
from app.gateway.providers import demo_assets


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
        seed = hashlib.sha1((request.prompt or "").encode("utf-8")).hexdigest()
        if modality == Modality.IMAGE:
            url = demo_assets.demo_image(request.prompt, seed)
        elif modality == Modality.MODEL3D:
            url = demo_assets.demo_model(request.prompt, f"stub_{seed[:12]}")
        elif modality == Modality.WORLD:
            url = demo_assets.demo_scene(request.prompt, f"stub_{seed[:12]}")
        elif modality == Modality.TEXT:
            url = demo_assets.demo_text(request.prompt, seed)
        else:
            # 视频暂无本地编码器，保留占位 URL
            url = f"https://stub.blazeai.local/{request.capability.value}.{ext}"

        return GenerateResult(
            provider=self.name,
            model=request.model or self.models[0],
            assets=[
                {
                    "url": url,
                    "mime_type": mime,
                    "name": f"stub-{request.capability.value}.{ext}",
                    "meta": {"prompt": request.prompt, "stub": True, "local_demo": url.startswith("/")},
                }
            ],
            raw={"note": "stub provider with real local demo assets; replace with real upstream"},
        )
