import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import agents, websocket, world
from app.core.config import get_settings
from app.domain.world.tick import world_tick_loop
from app.infrastructure.database import create_tables, dispose_database
from app.infrastructure.persistence import persistence
from app.infrastructure.websocket.manager import connection_manager

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await connection_manager.startup()
    try:
        await create_tables()
        await persistence.restore()
    except Exception as exc:  # noqa: BLE001 - a broken snapshot must not block startup
        print(f"[persistence] restore failed, starting fresh: {exc}")
    task = asyncio.create_task(world_tick_loop())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
    try:
        await persistence.save()
    except Exception as exc:  # noqa: BLE001 - best effort on shutdown
        print(f"[persistence] save on shutdown failed: {exc}")
    await connection_manager.shutdown()
    await dispose_database()


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(world.router, prefix="/api/world", tags=["world"])
app.include_router(websocket.router, prefix="/ws", tags=["websocket"])


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
