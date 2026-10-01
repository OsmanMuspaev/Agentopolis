from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid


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
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    personality: Optional[str] = Field(None, max_length=500)
    position_x: Optional[int] = Field(None, ge=0)
    position_y: Optional[int] = Field(None, ge=0)
    health: Optional[int] = Field(None, ge=0, le=100)
    energy: Optional[int] = Field(None, ge=0, le=100)
    happiness: Optional[int] = Field(None, ge=0, le=100)
    current_goal: Optional[str] = None


class Agent(AgentBase):
    id: uuid.UUID
    current_goal: Optional[str] = None
    inventory: list[str] = Field(default_factory=list)
    memory: list[str] = Field(default_factory=list)
    created_at: datetime

    class Config:
        from_attributes = True


class AgentThought(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    thought: str
    thought_type: str
    created_at: datetime

    class Config:
        from_attributes = True


class AgentGoal(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    description: str
    status: str = Field(default="pending")
    priority: int = Field(default=5, ge=1, le=10)
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True