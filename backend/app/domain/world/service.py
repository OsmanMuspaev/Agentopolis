import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from app.domain.world.models import WorldEvent, WorldSnapshot, MapChunk, BiomeType, EventType, Building
from app.domain.agents.service import agent_service


class WorldService:
    def __init__(self):
        self._events: List[WorldEvent] = []
        self._chunks: Dict[str, MapChunk] = {}
        self._buildings: Dict[uuid.UUID, Building] = {}
        self._initialize_world()

    def _initialize_world(self):
        width, height = 100, 100
        for x in range(0, width, 10):
            for y in range(0, height, 10):
                chunk_key = f"{x},{y}"
                biome = self._determine_biome(x, y)
                self._chunks[chunk_key] = MapChunk(x=x, y=y, biome=biome)

    def _determine_biome(self, x: int, y: int) -> BiomeType:
        import random
        rand = random.Random(x * 1000 + y)
        biomes = list(BiomeType)
        weights = [0.3, 0.2, 0.1, 0.15, 0.1, 0.15]
        return rand.choices(biomes, weights=weights)[0]

    def get_snapshot(self) -> dict:
        agents = agent_service.get_all_agents()
        return WorldSnapshot(
            timestamp=datetime.utcnow(),
            agents=[agent_service.to_shared_format(a) for a in agents],
            events=self._events[-20:],
            chunks=list(self._chunks.values()),
            buildings=list(self._buildings.values()),
        ).model_dump(mode="json")

    def inject_event(self, event_text: str, params: Dict[str, Any]) -> WorldEvent:
        event_type = self._classify_event(event_text)
        event = self._create_event(event_type, event_text, params)
        self._events.append(event)
        if len(self._events) > 100:
            self._events = self._events[-50:]

        self._process_event_effects(event)
        return event

    def _classify_event(self, text: str) -> EventType:
        lower = text.lower()
        if any(w in lower for w in ["дожд", "снег", "погод", "rain", "weather", "storm"]):
            return EventType.WEATHER
        if any(w in lower for w in ["монстр", "нашест", "disaster", "monster", "invasion", "атака"]):
            return EventType.DISASTER
        if any(w in lower for w in ["праздник", "festival", "celebration", "основани"]):
            return EventType.FESTIVAL
        if any(w in lower for w in ["ресурс", "resource", "руда", "золото", "дерев"]):
            return EventType.RESOURCE
        return EventType.CUSTOM

    def _create_event(self, event_type: EventType, text: str, params: Dict[str, Any]) -> WorldEvent:
        severity = params.get("severity", 5)
        area_x = params.get("x")
        area_y = params.get("y")
        radius = params.get("radius", 10)

        titles = {
            EventType.WEATHER: "Изменение погоды",
            EventType.DISASTER: "Критическое событие",
            EventType.FESTIVAL: "Праздник в городе",
            EventType.RESOURCE: "Обнаружение ресурсов",
            EventType.CUSTOM: "Пользовательское событие",
        }

        return WorldEvent(
            type=event_type,
            title=titles.get(event_type, "Событие"),
            description=text,
            affected_area_x=area_x,
            affected_area_y=area_y,
            affected_area_radius=radius,
            severity=severity,
            metadata=params,
        )

    def _process_event_effects(self, event: WorldEvent):
        agents = agent_service.get_all_agents()

        if event.type == EventType.WEATHER:
            for agent in agents:
                thought = f"Погода изменилась: {event.description}. Нужно найти укрытие."
                agent_service.add_thought(agent.id, thought, "observation")
                if agent.energy > 20:
                    agent.energy = max(0, agent.energy - 5)

        elif event.type == EventType.DISASTER:
            for agent in agents:
                thought = f"ОПАСНОСТЬ! {event.description}. Бежать или защищаться!"
                agent_service.add_thought(agent.id, thought, "observation")
                agent.health = max(0, agent.health - event.severity * 2)
                agent_service.create_goal(agent.id, "Выжить во время катастрофы", priority=10)

        elif event.type == EventType.FESTIVAL:
            for agent in agents:
                thought = f"Праздник! {event.description}. Время отдыхать и общаться."
                agent_service.add_thought(agent.id, thought, "observation")
                agent.happiness = min(100, agent.happiness + 15)
                agent_service.create_goal(agent.id, "Участвовать в празднике", priority=3)

        elif event.type == EventType.RESOURCE:
            for agent in agents:
                thought = f"Новый ресурс: {event.description}. Можно добыть!"
                agent_service.add_thought(agent.id, thought, "plan")
                agent_service.create_goal(agent.id, "Добыть ресурсы", priority=7)

    def get_recent_events(self, limit: int = 20) -> List[WorldEvent]:
        return self._events[-limit:]

    def get_chunk(self, x: int, y: int) -> Optional[MapChunk]:
        return self._chunks.get(f"{x},{y}")

    def add_building(self, building: Building) -> Building:
        self._buildings[building.id] = building
        chunk_key = f"{building.position_x // 10 * 10},{building.position_y // 10 * 10}"
        if chunk_key in self._chunks:
            self._chunks[chunk_key].buildings.append(building.id)
        return building


world_service = WorldService()