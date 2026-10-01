from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid
from enum import Enum


class EventType(str, Enum):
    WEATHER = "weather"
    DISASTER = "disaster"
    FESTIVAL = "festival"
    RESOURCE = "resource"
    CUSTOM = "custom"


class BiomeType(str, Enum):
    PLAINS = "plains"
    FOREST = "forest"
    MOUNTAIN = "mountain"
    WATER = "water"
    DESERT = "desert"
    CITY = "city"


class WorldEvent(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    type: EventType = EventType.CUSTOM
    title: str
    description: str
    affected_area_x: Optional[int] = None
    affected_area_y: Optional[int] = None
    affected_area_radius: Optional[int] = None
    severity: int = Field(default=5, ge=1, le=10)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ends_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        from_attributes = True


class MapChunk(BaseModel):
    x: int
    y: int
    biome: BiomeType = BiomeType.PLAINS
    buildings: List[uuid.UUID] = Field(default_factory=list)
    resources: Dict[str, int] = Field(default_factory=dict)
    agents: List[uuid.UUID] = Field(default_factory=list)


class Building(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    building_type: str = "house"
    position_x: int
    position_y: int
    owner_id: Optional[uuid.UUID] = None
    level: int = Field(default=1, ge=1, le=10)
    health: int = Field(default=100, ge=0, le=100)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True


class WorldSnapshot(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    agents: List[dict] = Field(default_factory=list)
    events: List[WorldEvent] = Field(default_factory=list)
    chunks: List[MapChunk] = Field(default_factory=list)
    buildings: List[Building] = Field(default_factory=list)