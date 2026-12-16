from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.service import grant_credits
from app.core.database import get_db
from app.gateway.registry import init_upstreams, registry
from app.models.asset import Asset
from app.models.billing import CreditTransaction, ModelPricing
from app.models.catalog import ModelCatalog
from app.models.gateway import GatewayCall, UpstreamConfig
from app.models.task import GenerationTask
from app.models.user import User
from app.schemas.asset import AssetBatchPublicIn, AssetOut, AssetPage, AssetPatch
from app.schemas.catalog import (
    CATALOG_KINDS,
    CatalogImportIn,
    DiscoveredModel,
    ModelCatalogIn,
    ModelCatalogOut,
    ModelCatalogPatch,
    PublishIn,
)
from app.schemas.common import APIResponse
from app.schemas.gateway import PROVIDER_TYPES, GatewayCallOut, UpstreamIn, UpstreamOut
from app.schemas.user import UserOut
from app.services.catalog import capabilities_for_kind, discover_models, infer_kind

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(user: User) -> None:
    if not user.is_superuser:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


async def _reload_upstreams(db: AsyncSession) -> None:
    configs = (await db.execute(select(UpstreamConfig))).scalars().all()
    init_upstreams(configs)


async def _sync_pricing(db: AsyncSession, item: ModelCatalog) -> None:
    """模型库价格同步到计费表，保证生成扣费与展示价格一致。"""
    result = await db.execute(select(ModelPricing).where(ModelPricing.model_key == item.model_key))
    pricing = result.scalar_one_or_none()
    if pricing is None:
        pricing = ModelPricing(
            model_key=item.model_key,
            display_name=item.display_name,
            kind=item.kind,
            credits_per_call=item.credits_per_call,
            enabled=item.published,
        )
        db.add(pricing)
    else:
        pricing.display_name = item.display_name
        pricing.kind = item.kind
        pricing.credits_per_call = item.credits_per_call
        pricing.enabled = item.published
    await db.flush()


# ------------------------------ 上游配置 ------------------------------


@router.get("/providers", response_model=APIResponse[list[dict]])
async def providers(user: User = Depends(get_current_user)):
    require_admin(user)
    return APIResponse(data=registry.list_providers())


@router.get("/upstreams", response_model=APIResponse[list[UpstreamOut]])
async def upstreams(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    result = await db.execute(select(UpstreamConfig).order_by(UpstreamConfig.priority))
    return APIResponse(data=[UpstreamOut.model_validate(u) for u in result.scalars()])


@router.post("/upstreams", response_model=APIResponse[UpstreamOut])
async def upsert_upstream(
    payload: UpstreamIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    if payload.provider_type not in PROVIDER_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"provider_type must be one of {sorted(PROVIDER_TYPES)}",
        )
    if payload.provider_type in {"jimeng", "kling"} and not payload.api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{payload.provider_type} requires api_key",
        )
    result = await db.execute(select(UpstreamConfig).where(UpstreamConfig.name == payload.name))
    cfg = result.scalar_one_or_none()
    if cfg is None:
        cfg = UpstreamConfig(
            name=payload.name,
            provider_type=payload.provider_type,
            base_url=payload.base_url,
            api_key_encrypted=payload.api_key,
            capabilities=payload.capabilities,
            models=payload.models,
            priority=payload.priority,
            enabled=payload.enabled,
        )
        db.add(cfg)
    else:
        cfg.provider_type = payload.provider_type
        cfg.base_url = payload.base_url
        if payload.api_key:
            cfg.api_key_encrypted = payload.api_key
        cfg.capabilities = payload.capabilities
        cfg.models = payload.models
        cfg.priority = payload.priority
        cfg.enabled = payload.enabled
    await db.flush()
    await _reload_upstreams(db)
    return APIResponse(data=UpstreamOut.model_validate(cfg))


@router.delete("/upstreams/{name}", response_model=APIResponse[dict])
async def delete_upstream(
    name: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    cfg = (
        await db.execute(select(UpstreamConfig).where(UpstreamConfig.name == name))
    ).scalar_one_or_none()
    if cfg is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upstream not found")
    await db.delete(cfg)
    await db.flush()
    await _reload_upstreams(db)
    return APIResponse(data={"deleted": name})


@router.get("/calls", response_model=APIResponse[list[GatewayCallOut]])
async def calls(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    result = await db.execute(
        select(GatewayCall).order_by(GatewayCall.created_at.desc()).limit(200)
    )
    return APIResponse(data=[GatewayCallOut.model_validate(c) for c in result.scalars()])


# ------------------------------ 模型库 ------------------------------


@router.get("/catalog", response_model=APIResponse[list[ModelCatalogOut]])
async def list_catalog(
    kind: str | None = Query(default=None),
    published: bool | None = Query(default=None),
    keyword: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    stmt = select(ModelCatalog)
    if kind:
        stmt = stmt.where(ModelCatalog.kind == kind)
    if published is not None:
        stmt = stmt.where(ModelCatalog.published.is_(published))
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(
            or_(ModelCatalog.model_key.ilike(like), ModelCatalog.display_name.ilike(like))
        )
    stmt = stmt.order_by(ModelCatalog.sort_order, ModelCatalog.id)
    rows = (await db.execute(stmt)).scalars().all()
    return APIResponse(data=[ModelCatalogOut.model_validate(r) for r in rows])


@router.get("/catalog/discover", response_model=APIResponse[list[DiscoveredModel]])
async def discover_catalog(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """列出上游已配置的模型，标记是否已在模型库中。"""
    require_admin(user)
    upstreams = (await db.execute(select(UpstreamConfig))).scalars().all()
    catalog = (await db.execute(select(ModelCatalog))).scalars().all()
    return APIResponse(data=[DiscoveredModel(**d) for d in discover_models(upstreams, catalog)])


@router.post("/catalog", response_model=APIResponse[ModelCatalogOut])
async def upsert_catalog(
    payload: ModelCatalogIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """新建或按 model_key 覆盖模型库条目。"""
    require_admin(user)
    if payload.kind not in CATALOG_KINDS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"kind must be one of {sorted(CATALOG_KINDS)}",
        )
    item = (
        await db.execute(select(ModelCatalog).where(ModelCatalog.model_key == payload.model_key))
    ).scalar_one_or_none()
    caps = payload.capabilities or capabilities_for_kind(payload.kind)
    if item is None:
        item = ModelCatalog(
            model_key=payload.model_key,
            display_name=payload.display_name,
            provider_type=payload.provider_type,
            upstream_name=payload.upstream_name,
            upstream_model=payload.upstream_model,
            kind=payload.kind,
            capabilities=caps,
            credits_per_call=payload.credits_per_call,
            input_credits_per_mtok=payload.input_credits_per_mtok,
            output_credits_per_mtok=payload.output_credits_per_mtok,
            cached_credits_per_mtok=payload.cached_credits_per_mtok,
            cost_input_credits_per_mtok=payload.cost_input_credits_per_mtok,
            cost_output_credits_per_mtok=payload.cost_output_credits_per_mtok,
            description=payload.description,
            cover_url=payload.cover_url,
            tags=payload.tags,
            form_schema=payload.form_schema,
            published=payload.published,
            sort_order=payload.sort_order,
        )
        db.add(item)
    else:
        item.display_name = payload.display_name
        item.provider_type = payload.provider_type
        item.upstream_name = payload.upstream_name
        item.upstream_model = payload.upstream_model
        item.kind = payload.kind
        item.capabilities = caps
        item.credits_per_call = payload.credits_per_call
        item.input_credits_per_mtok = payload.input_credits_per_mtok
        item.output_credits_per_mtok = payload.output_credits_per_mtok
        item.cached_credits_per_mtok = payload.cached_credits_per_mtok
        item.cost_input_credits_per_mtok = payload.cost_input_credits_per_mtok
        item.cost_output_credits_per_mtok = payload.cost_output_credits_per_mtok
        item.description = payload.description
        item.cover_url = payload.cover_url
        item.tags = payload.tags
        item.form_schema = payload.form_schema
        item.published = payload.published
        item.sort_order = payload.sort_order
    await db.flush()
    await _sync_pricing(db, item)
    return APIResponse(data=ModelCatalogOut.model_validate(item))


@router.post("/catalog/import", response_model=APIResponse[list[ModelCatalogOut]])
async def import_catalog(
    payload: CatalogImportIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """把上游发现的模型批量导入模型库（草稿，未上架）。"""
    require_admin(user)
    if not payload.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="items 不能为空")

    upstreams = (await db.execute(select(UpstreamConfig))).scalars().all()
    upstream_by_name = {u.name: u for u in upstreams}
    existing = {
        c.model_key for c in (await db.execute(select(ModelCatalog))).scalars().all()
    }

    created: list[ModelCatalog] = []
    for raw in payload.items:
        model_key = str(raw.get("model") or "").strip()
        provider = str(raw.get("provider") or "").strip()
        if not model_key or model_key in existing:
            continue
        cfg = upstream_by_name.get(provider)
        caps = list(cfg.capabilities or []) if cfg else []
        kind = raw.get("kind") or infer_kind(caps)
        if kind not in CATALOG_KINDS:
            kind = "image"
        item = ModelCatalog(
            model_key=model_key,
            display_name=str(raw.get("display_name") or model_key),
            provider_type=cfg.provider_type if cfg else "openai_compatible",
            upstream_name=provider or None,
            kind=kind,
            capabilities=caps or capabilities_for_kind(kind),
            credits_per_call=int(raw.get("credits_per_call") or 10),
            description=raw.get("description"),
            tags=raw.get("tags") or [],
            form_schema=[],
            published=False,
            sort_order=100,
        )
        db.add(item)
        existing.add(model_key)
        created.append(item)

    await db.flush()
    for item in created:
        await _sync_pricing(db, item)
    return APIResponse(data=[ModelCatalogOut.model_validate(i) for i in created])


@router.patch("/catalog/{catalog_id}", response_model=APIResponse[ModelCatalogOut])
async def patch_catalog(
    catalog_id: int,
    payload: ModelCatalogPatch,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    item = (
        await db.execute(select(ModelCatalog).where(ModelCatalog.id == catalog_id))
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")

    data = payload.model_dump(exclude_unset=True)
    if "kind" in data and data["kind"] not in CATALOG_KINDS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"kind must be one of {sorted(CATALOG_KINDS)}",
        )
    for key, value in data.items():
        setattr(item, key, value)
    if "kind" in data and "capabilities" not in data:
        item.capabilities = capabilities_for_kind(item.kind)
    await db.flush()
    await _sync_pricing(db, item)
    return APIResponse(data=ModelCatalogOut.model_validate(item))


@router.post("/catalog/{catalog_id}/publish", response_model=APIResponse[ModelCatalogOut])
async def publish_catalog(
    catalog_id: int,
    payload: PublishIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """模型上架 / 下架。"""
    require_admin(user)
    item = (
        await db.execute(select(ModelCatalog).where(ModelCatalog.id == catalog_id))
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")
    item.published = payload.published
    await db.flush()
    await _sync_pricing(db, item)
    return APIResponse(data=ModelCatalogOut.model_validate(item))


@router.delete("/catalog/{catalog_id}", response_model=APIResponse[dict])
async def delete_catalog(
    catalog_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    item = (
        await db.execute(select(ModelCatalog).where(ModelCatalog.id == catalog_id))
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")
    await db.delete(item)
    await db.flush()
    return APIResponse(data={"deleted": catalog_id})


# ------------------------------ 资产库 ------------------------------


@router.get("/assets", response_model=APIResponse[AssetPage])
async def admin_assets(
    kind: str | None = Query(default=None),
    scope: str = Query(default="all", description="all | public | private"),
    user_id: int | None = Query(default=None),
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    stmt = select(Asset)
    count_stmt = select(func.count(Asset.id))
    if kind:
        stmt = stmt.where(Asset.kind == kind)
        count_stmt = count_stmt.where(Asset.kind == kind)
    if scope == "public":
        stmt = stmt.where(Asset.is_public.is_(True))
        count_stmt = count_stmt.where(Asset.is_public.is_(True))
    elif scope == "private":
        stmt = stmt.where(Asset.is_public.is_(False))
        count_stmt = count_stmt.where(Asset.is_public.is_(False))
    if user_id:
        stmt = stmt.where(Asset.user_id == user_id)
        count_stmt = count_stmt.where(Asset.user_id == user_id)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(Asset.name.ilike(like))
        count_stmt = count_stmt.where(Asset.name.ilike(like))

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Asset.created_at.desc(), Asset.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return APIResponse(
        data=AssetPage(
            items=[AssetOut.model_validate(a) for a in rows],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.patch("/assets/{asset_id}", response_model=APIResponse[AssetOut])
async def patch_asset(
    asset_id: int,
    payload: AssetPatch,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    asset = (await db.execute(select(Asset).where(Asset.id == asset_id))).scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(asset, key, value)
    await db.flush()
    return APIResponse(data=AssetOut.model_validate(asset))


@router.post("/assets/batch-public", response_model=APIResponse[dict])
async def batch_public_assets(
    payload: AssetBatchPublicIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """批量加入 / 移出公共资产库。"""
    require_admin(user)
    if not payload.ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ids 不能为空")
    rows = (await db.execute(select(Asset).where(Asset.id.in_(payload.ids)))).scalars().all()
    for asset in rows:
        asset.is_public = payload.is_public
    await db.flush()
    return APIResponse(data={"updated": len(rows), "is_public": payload.is_public})


@router.delete("/assets/{asset_id}", response_model=APIResponse[dict])
async def delete_asset(
    asset_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    asset = (await db.execute(select(Asset).where(Asset.id == asset_id))).scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    await db.delete(asset)
    await db.flush()
    return APIResponse(data={"deleted": asset_id})


# ------------------------------ 用户 ------------------------------


@router.get("/users", response_model=APIResponse[list[UserOut]])
async def admin_users(
    keyword: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)
    stmt = select(User)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.username.ilike(like)))
    rows = (await db.execute(stmt.order_by(User.id.desc()).limit(200))).scalars().all()
    return APIResponse(data=[UserOut.model_validate(u) for u in rows])


@router.patch("/users/{target_id}", response_model=APIResponse[UserOut])
async def patch_user(
    target_id: int,
    payload: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """启用/禁用账号、授予/撤销管理员。"""
    require_admin(user)
    target = (await db.execute(select(User).where(User.id == target_id))).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能修改当前登录管理员")

    if "is_active" in payload:
        target.is_active = bool(payload["is_active"])
    if "is_superuser" in payload:
        target.is_superuser = bool(payload["is_superuser"])
    await db.flush()
    return APIResponse(data=UserOut.model_validate(target))


@router.post("/users/{target_id}/credits", response_model=APIResponse[UserOut])
async def adjust_credits(
    target_id: int,
    payload: dict,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """管理员调整积分：amount 正数增加，负数扣减。"""
    require_admin(user)
    target = (await db.execute(select(User).where(User.id == target_id))).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    amount = int(payload.get("amount") or 0)
    if amount == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="amount 不能为 0")
    if target.credits + amount < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"扣减后余额为负（当前 {target.credits}）",
        )
    description = str(payload.get("description") or "管理员调整积分")
    await grant_credits(db, target, amount, "admin_adjust", str(user.id), description)
    return APIResponse(data=UserOut.model_validate(target))


# ------------------------------ 概览统计 ------------------------------


@router.get("/stats", response_model=APIResponse[dict])
async def stats(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(user)

    async def count(model, *conditions) -> int:
        stmt = select(func.count()).select_from(model)
        for cond in conditions:
            stmt = stmt.where(cond)
        return (await db.execute(stmt)).scalar_one()

    task_total = await count(GenerationTask)
    task_succeeded = await count(GenerationTask, GenerationTask.status == "succeeded")
    task_failed = await count(GenerationTask, GenerationTask.status == "failed")
    task_running = await count(
        GenerationTask, GenerationTask.status.in_(["pending", "running"])
    )

    asset_total = await count(Asset)
    asset_public = await count(Asset, Asset.is_public.is_(True))
    asset_kinds = dict(
        (
            await db.execute(select(Asset.kind, func.count(Asset.id)).group_by(Asset.kind))
        ).all()
    )

    catalog_total = await count(ModelCatalog)
    catalog_published = await count(ModelCatalog, ModelCatalog.published.is_(True))

    upstream_total = await count(UpstreamConfig)
    upstream_enabled = await count(UpstreamConfig, UpstreamConfig.enabled.is_(True))

    call_total = await count(GatewayCall)
    call_failed = await count(GatewayCall, GatewayCall.status == "failed")
    avg_latency = (
        await db.execute(select(func.avg(GatewayCall.latency_ms)))
    ).scalar_one()

    consumed = (
        await db.execute(
            select(func.coalesce(func.sum(CreditTransaction.amount), 0)).where(
                CreditTransaction.amount < 0
            )
        )
    ).scalar_one()

    return APIResponse(
        data={
            "users": {
                "total": await count(User),
                "active": await count(User, User.is_active.is_(True)),
            },
            "tasks": {
                "total": task_total,
                "succeeded": task_succeeded,
                "failed": task_failed,
                "running": task_running,
            },
            "assets": {"total": asset_total, "public": asset_public, "by_kind": asset_kinds},
            "catalog": {"total": catalog_total, "published": catalog_published},
            "upstreams": {"total": upstream_total, "enabled": upstream_enabled},
            "calls": {
                "total": call_total,
                "failed": call_failed,
                "success_rate": round((call_total - call_failed) / call_total, 4) if call_total else None,
                "avg_latency_ms": int(avg_latency) if avg_latency else 0,
            },
            "credits": {"consumed": abs(int(consumed or 0))},
        }
    )
