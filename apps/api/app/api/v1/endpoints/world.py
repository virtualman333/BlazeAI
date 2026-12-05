from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.billing.service import InsufficientCredits, refund_credits, reserve_credits
from app.core.database import get_db
from app.models.user import User
from app.models.world import WorldProject
from app.schemas.common import APIResponse
from app.schemas.world import (
    WorldActionOut,
    WorldDemo,
    WorldKeyframe,
    WorldMeshIn,
    WorldPose,
    WorldPricingItem,
    WorldPricingOut,
    WorldProjectCreate,
    WorldProjectOut,
    WorldProjectSummary,
    WorldRenderIn,
    WorldSplatsIn,
    WorldStateIn,
    WorldView,
)
from app.world import demos as world_demos
from app.world import scene as world_scene

router = APIRouter(prefix="/world", tags=["world"])

# 与 Atlas Viewfinder 的任务粒度对齐，价格换算成平台积分
SCENE_CREDITS = 400  # 场景生成 + 输入机位 (250 + 150)
RENDER_CREDITS = 100  # 每个目标机位
SPLATS_CREDITS = {"draft": 500, "refined": 5000}
MESH_CREDITS = 400

PRICING = [
    WorldPricingItem(key="scene", label="场景生成 + 输入机位", credits=SCENE_CREDITS, note="提示词 → 初始场景、四个输入视角"),
    WorldPricingItem(key="render", label="新视角生成", credits=RENDER_CREDITS, note="每个目标机位，回传图像与深度"),
    WorldPricingItem(key="splats_draft", label="高斯重建 · 草稿", credits=SPLATS_CREDITS["draft"], note="约 30 秒出可漫游场景"),
    WorldPricingItem(key="splats_refined", label="高斯重建 · 精修", credits=SPLATS_CREDITS["refined"], note="更多点、更干净的表面"),
    WorldPricingItem(key="mesh", label="网格导出 GLB", credits=MESH_CREDITS, note="高斯 → 可下载网格"),
]


def _view(pose: WorldPose, kind: str, label: str) -> dict:
    return WorldView(id=f"v_{uuid4().hex[:10]}", label=label, kind=kind, pose=pose).model_dump()


def _keyframe(pose: WorldPose, label: str, status_: str = "pending", view_id: str | None = None) -> dict:
    return WorldKeyframe(id=f"k_{uuid4().hex[:10]}", label=label, pose=pose, status=status_, view_id=view_id).model_dump()


async def _get_project(db: AsyncSession, user: User, project_id: int) -> WorldProject:
    project = (
        await db.execute(
            select(WorldProject).where(WorldProject.id == project_id, WorldProject.user_id == user.id)
        )
    ).scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="世界模型项目不存在")
    return project


def _heal_scene(project: WorldProject) -> None:
    """容器重建会丢 var/ 下的场景文件：读项目时缺失就按原参数重算，避免前端拿到 404。"""
    url = project.scene_url or ""
    if "/static/world/" not in url or "/demo/" in url:
        return
    name = url.rsplit("/", 1)[-1]
    if not name or world_scene.scene_path(name).exists():
        return
    try:
        world_scene.write_scene(project.scene_id, project.prompt, project.revision, project.quality or "draft")
    except Exception:  # 重算失败不影响读取，前端会提示场景不可用
        pass


async def _charge(db: AsyncSession, user: User, amount: int, ref_id: str) -> None:
    try:
        await reserve_credits(db, user, amount, "world", ref_id)
    except InsufficientCredits as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc


@router.get("/pricing", response_model=APIResponse[WorldPricingOut])
async def world_pricing(user: User = Depends(get_current_user)):
    payload = WorldPricingOut(items=PRICING, credits=user.credits)
    return APIResponse(data=payload)


@router.get("/demos", response_model=APIResponse[list[WorldDemo]])
async def list_demos(user: User = Depends(get_current_user)):
    """内置示例模型：直接使用 atlasWeb 的真实重建资产，免费体验，不扣积分。"""
    return APIResponse(
        data=[
            WorldDemo(
                key=key,
                name=d["name"],
                prompt=d["prompt"],
                quality=d.get("quality", "draft"),
                tags=d.get("tags", []),
                preview_url=world_demos.preview(key),
                format=world_demos.format_label(key),
                source=d.get("source", ""),
                points=world_demos.points_hint(key),
                view_count=len(d.get("views") or []),
            )
            for key, d in world_demos.DEMOS.items()
        ]
    )


@router.post("/demos/{key}/projects", response_model=APIResponse[WorldActionOut])
async def create_demo_project(
    key: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """从示例模型开一个项目：不扣费，之后的新视角/重建/导出仍按正常价格计费。"""
    demo = world_demos.find(key)
    if demo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="示例场景不存在")

    scene_url = world_demos.ensure(key)
    demo_views = [WorldView(**v) for v in world_demos.views(key)]
    project = WorldProject(
        user_id=user.id,
        name=demo["name"],
        prompt=demo["prompt"],
        status="ready",
        scene_id=f"demo_{key}",
        scene_url=scene_url,
        preview_url=world_demos.preview(key),
        revision=1,
        quality=demo.get("quality", "draft"),
        views=[v.model_dump() for v in demo_views],
        keyframes=[],
        credits_spent=0,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    return APIResponse(
        data=WorldActionOut(
            project=WorldProjectOut.model_validate(project),
            credits=user.credits,
            added_views=len(demo_views),
            asset_url=scene_url,
        )
    )


@router.get("/projects", response_model=APIResponse[list[WorldProjectSummary]])
async def list_projects(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(WorldProject).where(WorldProject.user_id == user.id).order_by(WorldProject.updated_at.desc())
        )
    ).scalars().all()
    return APIResponse(
        data=[
            WorldProjectSummary(
                id=p.id,
                name=p.name,
                prompt=p.prompt,
                preview_url=p.preview_url,
                revision=p.revision,
                quality=p.quality,
                view_count=len(p.views or []),
                credits_spent=p.credits_spent,
                updated_at=p.updated_at,
            )
            for p in rows
        ]
    )


@router.post("/projects", response_model=APIResponse[WorldActionOut])
async def create_project(
    payload: WorldProjectCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _charge(db, user, SCENE_CREDITS, "world:scene")
    scene_id = f"ws_{uuid4().hex[:14]}"
    try:
        scene_url = world_scene.write_scene(scene_id, payload.prompt, 1, payload.quality)
        preview_url = world_scene.write_preview(scene_id, payload.prompt)
        views = [
            _view(WorldPose(**pose), "input", f"View {i + 1} · 输入")
            for i, pose in enumerate(world_scene.walk_poses())
        ]
        project = WorldProject(
            user_id=user.id,
            name=(payload.name or payload.prompt)[:60],
            prompt=payload.prompt,
            status="ready",
            scene_id=scene_id,
            scene_url=scene_url,
            preview_url=preview_url,
            revision=1,
            quality="none",
            views=views,
            keyframes=[],
            credits_spent=SCENE_CREDITS,
        )
        db.add(project)
        await db.commit()
        await db.refresh(project)
    except Exception:
        await refund_credits(db, user, SCENE_CREDITS, "world", "world:scene")
        await db.commit()
        raise

    return APIResponse(
        data=WorldActionOut(
            project=WorldProjectOut.model_validate(project),
            credits=user.credits,
            added_views=len(views),
            asset_url=scene_url,
        )
    )


@router.get("/projects/{project_id}", response_model=APIResponse[WorldProjectOut])
async def get_project(
    project_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    project = await _get_project(db, user, project_id)
    _heal_scene(project)
    return APIResponse(data=WorldProjectOut.model_validate(project))


@router.patch("/projects/{project_id}", response_model=APIResponse[WorldProjectOut])
async def patch_project(
    project_id: int,
    payload: WorldStateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """保存视图启用状态与机位列表（排除视角后需要重新计算点云）。"""
    project = await _get_project(db, user, project_id)
    if payload.views is not None:
        project.views = [v.model_dump() for v in payload.views]
    if payload.keyframes is not None:
        project.keyframes = [k.model_dump() for k in payload.keyframes]
    await db.commit()
    await db.refresh(project)
    return APIResponse(data=WorldProjectOut.model_validate(project))


@router.delete("/projects/{project_id}", response_model=APIResponse[dict])
async def delete_project(
    project_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    project = await _get_project(db, user, project_id)
    await db.delete(project)
    await db.commit()
    return APIResponse(data={"deleted": project_id})


@router.post("/projects/{project_id}/render", response_model=APIResponse[WorldActionOut])
async def render_views(
    project_id: int,
    payload: WorldRenderIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """在目标机位生成新视角（atlasGenerate）：每帧计费，返回追加的视图。"""
    project = await _get_project(db, user, project_id)
    count = len(payload.target_cameras)
    cost = RENDER_CREDITS * count
    await _charge(db, user, cost, f"world:render:{project_id}")

    try:
        index = len(project.views or [])
        added = [
            _view(pose, "generated", f"View {index + i + 1} · 生成") for i, pose in enumerate(payload.target_cameras)
        ]
        project.views = [*(project.views or []), *added]
        project.credits_spent += cost
        await db.commit()
        await db.refresh(project)
    except Exception:
        await refund_credits(db, user, cost, "world", f"world:render:{project_id}")
        await db.commit()
        raise

    return APIResponse(
        data=WorldActionOut(
            project=WorldProjectOut.model_validate(project), credits=user.credits, added_views=len(added)
        )
    )


@router.post("/projects/{project_id}/splats", response_model=APIResponse[WorldActionOut])
async def rebuild_splats(
    project_id: int,
    payload: WorldSplatsIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """高斯重建（posedImages2Splats）：生成新一版场景资产。"""
    project = await _get_project(db, user, project_id)
    cost = SPLATS_CREDITS[payload.quality]
    await _charge(db, user, cost, f"world:splats:{project_id}")

    try:
        revision = project.revision + 1
        scene_url = world_scene.write_scene(project.scene_id, project.prompt, revision, payload.quality)
        project.revision = revision
        project.quality = payload.quality
        project.scene_url = scene_url
        project.credits_spent += cost
        await db.commit()
        await db.refresh(project)
    except Exception:
        await refund_credits(db, user, cost, "world", f"world:splats:{project_id}")
        await db.commit()
        raise

    return APIResponse(
        data=WorldActionOut(
            project=WorldProjectOut.model_validate(project), credits=user.credits, asset_url=scene_url
        )
    )


@router.post("/projects/{project_id}/mesh", response_model=APIResponse[WorldActionOut])
async def export_mesh(
    project_id: int,
    payload: WorldMeshIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """高斯 → GLB 网格导出（splats2Mesh）。"""
    project = await _get_project(db, user, project_id)
    await _charge(db, user, MESH_CREDITS, f"world:mesh:{project_id}")

    try:
        mesh_url = world_scene.write_mesh(project.scene_id, project.prompt, project.revision)
        project.mesh_url = mesh_url
        project.credits_spent += MESH_CREDITS
        await db.commit()
        await db.refresh(project)
    except Exception:
        await refund_credits(db, user, MESH_CREDITS, "world", f"world:mesh:{project_id}")
        await db.commit()
        raise

    return APIResponse(
        data=WorldActionOut(
            project=WorldProjectOut.model_validate(project), credits=user.credits, asset_url=mesh_url
        )
    )
