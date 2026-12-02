import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.service import get_or_create_pricing
from app.gateway.base import GenerateRequest, ProviderError
from app.gateway.capabilities import KIND_TO_CAPABILITY
from app.gateway.registry import registry
from app.models.gateway import GatewayCall


class NoProviderAvailable(Exception):
    pass


async def dispatch(
    db: AsyncSession,
    task_id: str,
    user_id: int,
    kind: str,
    prompt: str,
    params: dict,
    model: str | None = None,
    progress_callback=None,
) -> dict:
    capability = KIND_TO_CAPABILITY[kind]
    route = registry.route(capability, model)
    if route is None:
        raise NoProviderAvailable(f"No provider supports {capability.value}")

    provider, chosen_model = route
    pricing = await get_or_create_pricing(db, chosen_model, kind)

    if progress_callback:
        await progress_callback(15, f"调用上游 {provider.name}/{chosen_model}")

    started = time.time()
    try:
        result = await provider.generate(
            GenerateRequest(capability=capability, prompt=prompt, params=params, model=chosen_model),
            progress_callback=progress_callback,
        )
        latency = int((time.time() - started) * 1000)
        call = GatewayCall(
            task_id=task_id,
            user_id=user_id,
            provider=provider.name,
            model=chosen_model,
            capability=capability.value,
            status="succeeded",
            latency_ms=latency,
            cost_credits=pricing.credits_per_call,
        )
        db.add(call)
        await db.flush()
        if progress_callback:
            await progress_callback(90, "上游返回成功")
        return {
            "provider": result.provider,
            "model": result.model,
            "assets": result.assets,
            "raw": result.raw,
            "cost_credits": pricing.credits_per_call,
        }
    except ProviderError as exc:
        latency = int((time.time() - started) * 1000)
        call = GatewayCall(
            task_id=task_id,
            user_id=user_id,
            provider=provider.name,
            model=chosen_model,
            capability=capability.value,
            status="failed",
            latency_ms=latency,
            cost_credits=0,
            error=str(exc)[:500],
        )
        db.add(call)
        await db.flush()
        raise
