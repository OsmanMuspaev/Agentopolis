from typing import Any

from fastapi import APIRouter, Query

from app.domain.world.service import world_service

router = APIRouter()


@router.get("/snapshot")
async def get_world_snapshot() -> dict[str, Any]:
    return world_service.get_snapshot()


@router.get("/events", response_model=list[dict[str, Any]])
async def get_world_events(limit: int = Query(20, le=100)) -> list[dict[str, Any]]:
    return world_service.get_recent_events(limit)


@router.get("/chunks/{x}/{y}")
async def get_chunk(x: int, y: int) -> dict[str, Any]:
    chunk = world_service.get_chunk(x, y)
    if not chunk:
        return {"error": "Chunk not found"}
    return chunk.model_dump(mode="json")


@router.post("/inject")
async def inject_event(event: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    world_event = world_service.inject_event(event, params or {})
    return world_service.event_to_shared(world_event)
