from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    admin_ops,
    agent_runs,
    agents,
    assets,
    auth,
    billing,
    canvas,
    generation,
    health,
    invite,
    keys,
    models,
    tickets,
    usage,
    world,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(billing.router)
api_router.include_router(generation.router)
api_router.include_router(models.router)
api_router.include_router(assets.router)
api_router.include_router(canvas.router)
api_router.include_router(admin.router)
api_router.include_router(admin_ops.router)
api_router.include_router(agents.router)
api_router.include_router(agent_runs.router)
api_router.include_router(world.router)
api_router.include_router(keys.router)
api_router.include_router(usage.router)
api_router.include_router(tickets.router)
api_router.include_router(invite.router)
