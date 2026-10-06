import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.domain.agents.models import AgentCreate, AgentUpdate
from app.domain.agents.service import agent_service

router = APIRouter()


@router.get("/", response_model=list[dict[str, Any]])
async def list_agents() -> list[dict[str, Any]]:
    agents = agent_service.get_all_agents()
    return [agent_service.to_shared_format(a) for a in agents]


@router.post("/", response_model=dict)
async def create_agent(agent_data: AgentCreate) -> dict[str, Any]:
    agent = agent_service.create_agent(agent_data)
    return agent_service.to_shared_format(agent)


@router.get("/{agent_id}", response_model=dict)
async def get_agent(agent_id: uuid.UUID) -> dict[str, Any]:
    agent = agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_service.to_shared_format(agent)


@router.patch("/{agent_id}", response_model=dict)
async def update_agent(agent_id: uuid.UUID, update: AgentUpdate) -> dict[str, Any]:
    agent = agent_service.update_agent(agent_id, update)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_service.to_shared_format(agent)


@router.delete("/{agent_id}")
async def delete_agent(agent_id: uuid.UUID) -> dict[str, Any]:
    success = agent_service.delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"ok": True}


@router.get("/{agent_id}/thoughts")
async def get_agent_thoughts(
    agent_id: uuid.UUID, limit: int = Query(50, le=100)
) -> list[dict[str, Any]]:
    agent = agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    thoughts = agent_service.get_agent_thoughts(agent_id, limit)
    return [{**agent_service.thought_to_shared(t), "id": str(t.id)} for t in thoughts]


@router.get("/{agent_id}/goals")
async def get_agent_goals(agent_id: uuid.UUID) -> list[dict[str, Any]]:
    agent = agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    goals = agent_service.get_agent_goals(agent_id)
    return [agent_service.goal_to_shared(g) for g in goals]
