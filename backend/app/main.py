from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import (
    auth,
    inventory,
    keys,
    notifications,
    playbooks,
    repos,
    runs,
    schedules,
    telemetry,
    users,
    analytics,
)
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, init_db
from app.services.auth_service import ensure_default_admin

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inventory.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(playbooks.router, prefix="/api/v1")
app.include_router(keys.router, prefix="/api/v1")
app.include_router(schedules.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")
app.include_router(runs.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(repos.router, prefix="/api/v1")
app.include_router(telemetry.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api")


@app.on_event("startup")
async def startup() -> None:
    await init_db()
    async with AsyncSessionLocal() as session:
        await ensure_default_admin(session)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
