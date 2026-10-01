from fastapi import APIRouter, Query
from typing import List, Optional
from app.domain.world.service import world_service
from app.domain.world.models import WorldEvent, MapChunk, Building


router = APIRouter()


@router.get("/snapshot")
async def get_world_snapshot():
    return world_service.get_snapshot()


@router.get("/events", response_model=List[dict])
async def get_world_events(limit: int = Query(20, le=100)):
    events = world_service.get_recent_events(limit)
    return [e.model_dump(mode="json") for e in events]


@router.get("/chunks/{x}/{y}")
async def get_chunk(x: int, y: int):
    chunk = world_service.get_chunk(x, y)
    if not chunk:
        return {"error": "Chunk not found"}
    return chunk.model_dump(mode="json")


@router.post("/inject")
async def inject_event(event: str, params: Optional[dict] = None):
    world_event = world_service.inject_event(event, params or {})
    return world_event.model_dump(mode="json")