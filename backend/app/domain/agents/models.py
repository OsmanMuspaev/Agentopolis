import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    personality: str = Field(default="", max_length=500)
    position_x: int = Field(default=0, ge=0)
    position_y: int = Field(default=0, ge=0)
    health: int = Field(default=100, ge=0, le=100)
    energy: int = Field(default=100, ge=0, le=100)
    happiness: int = Field(default=50, ge=0, le=100)


class AgentCreate(AgentBase):
    pass


class AgentUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=50)
    personality: str | None = Field(None, max_length=500)
    position_x: int | None = Field(None, ge=0)
    position_y: int | None = Field(None, ge=0)
    health: int | None = Field(None, ge=0, le=100)
    energy: int | None = Field(None, ge=0, le=100)
    happiness: int | None = Field(None, ge=0, le=100)
    current_goal: str | None = None


class Agent(AgentBase):
    id: uuid.UUID
    current_goal: str | None = None
    inventory: list[str] = Field(default_factory=list)
    memory: list[str] = Field(default_factory=list)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentThought(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    thought: str
    thought_type: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentGoal(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    description: str
    status: str = Field(default="pending")
    priority: int = Field(default=5, ge=1, le=10)
    created_at: datetime
    completed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
