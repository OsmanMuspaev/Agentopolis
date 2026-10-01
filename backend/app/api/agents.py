from fastapi import APIRouter, HTTPException, Query
from typing import List
import uuid
from app.domain.agents.service import agent_service
from app.domain.agents.models import AgentCreate, AgentUpdate, Agent


router = APIRouter()


@router.get("/", response_model=List[dict])
async def list_agents():
    agents = agent_service.get_all_agents()
    return [agent_service.to_shared_format(a) for a in agents]


@router.post("/", response_model=dict)
async def create_agent(agent_data: AgentCreate):
    agent = agent_service.create_agent(agent_data)
    return agent_service.to_shared_format(agent)


@router.get("/{agent_id}", response_model=dict)
async def get_agent(agent_id: uuid.UUID):
    agent = agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_service.to_shared_format(agent)


@router.patch("/{agent_id}", response_model=dict)
async def update_agent(agent_id: uuid.UUID, update: AgentUpdate):
    agent = agent_service.update_agent(agent_id, update)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_service.to_shared_format(agent)


@router.delete("/{agent_id}")
async def delete_agent(agent_id: uuid.UUID):
    success = agent_service.delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"ok": True}


@router.get("/{agent_id}/thoughts")
async def get_agent_thoughts(agent_id: uuid.UUID, limit: int = Query(50, le=100)):
    agent = agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    thoughts = agent_service.get_agent_thoughts(agent_id, limit)
    return [
        {
            "id": str(t.id),
            "agentId": str(t.agent_id),
            "thought": t.thought,
            "type": t.thought_type,
            "timestamp": t.created_at.isoformat() + "Z",
        }
        for t in thoughts
    ]


@router.get("/{agent_id}/goals")
async def get_agent_goals(agent_id: uuid.UUID):
    agent = agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    goals = agent_service.get_agent_goals(agent_id)
    return [
        {
            "id": str(g.id),
            "agentId": str(g.agent_id),
            "description": g.description,
            "status": g.status,
            "priority": g.priority,
            "createdAt": g.created_at.isoformat() + "Z",
            "completedAt": g.completed_at.isoformat() + "Z" if g.completed_at else None,
        }
        for g in goals
    ]