import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class EventType(StrEnum):
    WEATHER = "weather"
    DISASTER = "disaster"
    FESTIVAL = "festival"
    RESOURCE = "resource"
    CUSTOM = "custom"


class BiomeType(StrEnum):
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
    affected_area_x: int | None = None
    affected_area_y: int | None = None
    affected_area_radius: int | None = None
    severity: int = Field(default=5, ge=1, le=10)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ends_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class MapChunk(BaseModel):
    x: int
    y: int
    biome: BiomeType = BiomeType.PLAINS
    buildings: list[uuid.UUID] = Field(default_factory=list)
    resources: dict[str, int] = Field(default_factory=dict)
    agents: list[uuid.UUID] = Field(default_factory=list)


class Building(BaseModel):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    building_type: str = "house"
    position_x: int
    position_y: int
    owner_id: uuid.UUID | None = None
    level: int = Field(default=1, ge=1, le=10)
    health: int = Field(default=100, ge=0, le=100)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(from_attributes=True)


class WorldSnapshot(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    @field_serializer("timestamp")
    def _serialize_timestamp(self, value: datetime) -> str:
        return value.isoformat() + ("Z" if value.tzinfo is None else "")

    agents: list[dict[str, Any]] = Field(default_factory=list)
    events: list[dict[str, Any]] = Field(default_factory=list)
    chunks: list[MapChunk] = Field(default_factory=list)
    buildings: list[dict[str, Any]] = Field(default_factory=list)
    map: dict[str, Any] = Field(default_factory=dict)
