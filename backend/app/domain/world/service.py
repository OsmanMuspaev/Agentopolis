import math
import random
from typing import TYPE_CHECKING, Any

from app.domain.agents.models import Agent
from app.domain.agents.service import agent_service
from app.domain.world.models import (
    BiomeType,
    Building,
    EventType,
    MapChunk,
    WorldEvent,
    WorldSnapshot,
)

if TYPE_CHECKING:
    import uuid

WORLD_WIDTH = 100
WORLD_HEIGHT = 100
CHUNK_SIZE = 10

BIOME_CODES = {
    BiomeType.PLAINS: "p",
    BiomeType.FOREST: "f",
    BiomeType.MOUNTAIN: "m",
    BiomeType.WATER: "w",
    BiomeType.DESERT: "d",
    BiomeType.CITY: "c",
}

CITY_CENTER = (50, 50)
CITY_RADIUS = 12


def _hash01(ix: int, iy: int, seed: int) -> float:
    """Deterministic hash -> [0, 1)."""
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695040888963407) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / 0xFFFFFF


def _smooth(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def _value_noise(x: float, y: float, scale: float, seed: int) -> float:
    """Bilinear value noise with smoothstep interpolation, deterministic."""
    fx, fy = x / scale, y / scale
    ix, iy = int(fx // 1), int(fy // 1)
    tx, ty = fx - ix, fy - iy
    sx, sy = _smooth(tx), _smooth(ty)

    v00 = _hash01(ix, iy, seed)
    v10 = _hash01(ix + 1, iy, seed)
    v01 = _hash01(ix, iy + 1, seed)
    v11 = _hash01(ix + 1, iy + 1, seed)

    top = v00 + (v10 - v00) * sx
    bottom = v01 + (v11 - v01) * sx
    return top + (bottom - top) * sy


def _fbm(x: float, y: float, seed: int) -> float:
    value = 0.55 * _value_noise(x, y, 34, seed)
    value += 0.30 * _value_noise(x, y, 15, seed + 1)
    value += 0.15 * _value_noise(x, y, 7, seed + 2)
    return value


class WorldService:
    def __init__(self) -> None:
        self._events: list[WorldEvent] = []
        self._chunks: dict[str, MapChunk] = {}
        self._buildings: dict[uuid.UUID, Building] = {}
        self._tiles: list[list[BiomeType]] = []
        self._initialize_world()

    # ------------------------------------------------------------------ #
    # World generation                                                    #
    # ------------------------------------------------------------------ #
    def _initialize_world(self) -> None:
        self._tiles = [
            [self._tile_biome(x, y) for y in range(WORLD_HEIGHT)] for x in range(WORLD_WIDTH)
        ]

        for cx in range(0, WORLD_WIDTH, CHUNK_SIZE):
            for cy in range(0, WORLD_HEIGHT, CHUNK_SIZE):
                biome = self._tiles[cx + CHUNK_SIZE // 2][cy + CHUNK_SIZE // 2]
                self._chunks[f"{cx},{cy}"] = MapChunk(x=cx, y=cy, biome=biome)

        self._place_settlements()
        self._seed_events()

    def _seed_events(self) -> None:
        seeds = [
            ("Небо над городом затянулось тучами", {"severity": 3, "x": 50, "y": 50, "radius": 15}),
            (
                "В горах на северо-востоке обнаружены залежи руды",
                {"severity": 4, "x": 72, "y": 30, "radius": 12},
            ),
            (
                "Готовится праздник основания города",
                {"severity": 6, "x": 50, "y": 50, "radius": 20},
            ),
        ]
        for text, params in seeds:
            self._events.append(self._create_event(self._classify_event(text), text, params))

    @staticmethod
    def _lake_depth(x: int, y: int) -> float:
        """Depth (>0 means water) of the two named lakes with organic edges.

        The southern lake laps against the south-west edge of the city and
        forms a small bay; the northern one is an alpine pond in the mountains.
        """
        wobble = (_fbm(x, y, seed=777) - 0.5) * 4.0
        bay = 7.0 - math.sqrt((x - 39) ** 2 + (y - 61) ** 2) + wobble
        pond = 4.5 - math.sqrt((x - 64) ** 2 + (y - 38) ** 2) + wobble
        return max(bay, pond)

    def _tile_biome(self, x: int, y: int) -> BiomeType:
        dist = ((x - CITY_CENTER[0]) ** 2 + (y - CITY_CENTER[1]) ** 2) ** 0.5
        if dist <= CITY_RADIUS:
            return BiomeType.CITY

        elevation = _fbm(x, y, seed=1337)
        moisture = _fbm(x, y, seed=4242)

        # Push the surroundings of the city into gentle plains.
        if dist <= CITY_RADIUS + 6 and elevation < 0.62:
            elevation = 0.62

        if self._lake_depth(x, y) > 1.0:
            return BiomeType.WATER
        if elevation < 0.34:
            return BiomeType.WATER
        if elevation < 0.39:
            return BiomeType.PLAINS if moisture > 0.62 else BiomeType.DESERT
        if elevation > 0.72:
            return BiomeType.MOUNTAIN
        if moisture > 0.58:
            return BiomeType.FOREST
        if moisture < 0.36:
            return BiomeType.DESERT
        return BiomeType.PLAINS

    def get_tile_biome(self, x: int, y: int) -> BiomeType:
        if 0 <= x < WORLD_WIDTH and 0 <= y < WORLD_HEIGHT:
            return self._tiles[x][y]
        return BiomeType.WATER

    def is_walkable(self, x: int, y: int) -> bool:
        return self.get_tile_biome(x, y) not in (BiomeType.WATER, BiomeType.MOUNTAIN)

    def _determine_biome(self, x: int, y: int) -> BiomeType:
        return self.get_tile_biome(x, y)

    def _place_settlements(self) -> None:
        rnd = random.Random(20261006)
        cx, cy = CITY_CENTER

        layout = [
            ("tower", 0, 0),
            ("tavern", -4, -3),
            ("workshop", 4, -3),
            ("farm", -6, 5),
            ("farm", 6, 5),
            ("house", -3, -6),
            ("house", 3, -6),
            ("house", -7, 0),
            ("house", 7, 0),
            ("house", -2, 6),
            ("house", 2, 6),
            ("house", 0, -8),
            ("house", -5, 2),
            ("house", 5, 2),
        ]

        for building_type, dx, dy in layout:
            self.add_building(
                Building(
                    building_type=building_type,
                    position_x=cx + dx,
                    position_y=cy + dy,
                    level=rnd.randint(1, 3),
                )
            )

        # A small outpost so the map is not all about one city.
        for ox, oy, kind in ((22, 74, "tower"), (76, 26, "workshop"), (78, 78, "tavern")):
            if self.get_tile_biome(ox, oy) in (BiomeType.WATER, BiomeType.MOUNTAIN):
                continue
            self.add_building(Building(building_type=kind, position_x=ox, position_y=oy))

    # ------------------------------------------------------------------ #
    # Shared (camelCase) payloads                                         #
    # ------------------------------------------------------------------ #
    def event_to_shared(self, event: WorldEvent) -> dict[str, Any]:
        area = None
        if event.affected_area_x is not None and event.affected_area_y is not None:
            area = {
                "x": event.affected_area_x,
                "y": event.affected_area_y,
                "radius": event.affected_area_radius or 10,
            }
        payload = {
            "id": str(event.id),
            "type": event.type.value,
            "title": event.title,
            "description": event.description,
            "severity": event.severity,
            "startedAt": event.started_at.isoformat() + "Z",
            "metadata": event.metadata or {},
        }
        if area is not None:
            payload["affectedArea"] = area
        if event.ends_at is not None:
            payload["endsAt"] = event.ends_at.isoformat() + "Z"
        return payload

    @staticmethod
    def building_to_shared(building: Building) -> dict[str, Any]:
        payload = {
            "id": str(building.id),
            "type": building.building_type,
            "position": {"x": building.position_x, "y": building.position_y},
            "level": building.level,
            "health": building.health,
            "createdAt": building.created_at.isoformat() + "Z",
        }
        if building.owner_id is not None:
            payload["ownerId"] = str(building.owner_id)
        return payload

    def map_payload(self) -> dict[str, Any]:
        codes = BIOME_CODES
        # One flat string, indexed as tiles[x * height + y].
        tiles = "".join(
            codes[self._tiles[x][y]] for x in range(WORLD_WIDTH) for y in range(WORLD_HEIGHT)
        )
        return {"width": WORLD_WIDTH, "height": WORLD_HEIGHT, "tiles": tiles}

    def get_snapshot(self) -> dict[str, Any]:
        agents = agent_service.get_all_agents()
        return WorldSnapshot(
            agents=[agent_service.to_shared_format(a) for a in agents],
            events=[self.event_to_shared(e) for e in self._events[-20:]],
            chunks=list(self._chunks.values()),
            buildings=[self.building_to_shared(b) for b in self._buildings.values()],
            map=self.map_payload(),
        ).model_dump(mode="json")

    # ------------------------------------------------------------------ #
    # Events                                                              #
    # ------------------------------------------------------------------ #
    def get_all_events(self) -> list[WorldEvent]:
        return list(self._events)

    def restore_events(self, events: list[WorldEvent]) -> None:
        self._events = list(events)

    def inject_event(
        self,
        event_text: str,
        params: dict[str, Any],
        created_goals: list[dict[str, Any]] | None = None,
    ) -> WorldEvent:
        event_type = self._classify_event(event_text)
        hint = params.get("kind")
        if event_type == EventType.CUSTOM and hint in {kind.value for kind in EventType}:
            event_type = EventType(str(hint))
        event = self._create_event(event_type, event_text, params)
        self._events.append(event)
        if len(self._events) > 100:
            self._events = self._events[-50:]

        goals = self._process_event_effects(event)
        if created_goals is not None:
            created_goals.extend(goals)
        return event

    def _classify_event(self, text: str) -> EventType:
        lower = text.lower()
        if any(
            w in lower
            for w in ["дожд", "снег", "погод", "туч", "облак", "гроз", "rain", "weather", "storm"]
        ):
            return EventType.WEATHER
        if any(
            w in lower for w in ["монстр", "нашест", "disaster", "monster", "invasion", "атака"]
        ):
            return EventType.DISASTER
        if any(w in lower for w in ["праздник", "festival", "celebration", "основани"]):
            return EventType.FESTIVAL
        if any(
            w in lower for w in ["ресурс", "resource", "руд", "золото", "дерев", "залеж", "находк"]
        ):
            return EventType.RESOURCE
        return EventType.CUSTOM

    def _create_event(self, event_type: EventType, text: str, params: dict[str, Any]) -> WorldEvent:
        try:
            severity = int(params.get("severity", 5))
        except (TypeError, ValueError):
            severity = 5
        severity = max(1, min(10, severity))

        def _opt_int(value: Any) -> int | None:
            try:
                return int(value) if value is not None else None
            except (TypeError, ValueError):
                return None

        area_x = _opt_int(params.get("x"))
        area_y = _opt_int(params.get("y"))
        radius = _opt_int(params.get("radius")) or 10
        radius = max(1, min(60, radius))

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

    @staticmethod
    def _agents_in_area(event: WorldEvent) -> list[Agent]:
        agents = agent_service.get_all_agents()
        if event.affected_area_x is None or event.affected_area_y is None:
            return agents
        radius = event.affected_area_radius or 10
        return [
            agent
            for agent in agents
            if (agent.position_x - event.affected_area_x) ** 2
            + (agent.position_y - event.affected_area_y) ** 2
            <= radius**2
        ]

    @staticmethod
    def _event_item(event: WorldEvent) -> str:
        kind = str(event.metadata.get("item") or event.metadata.get("type") or "")
        loot = {
            "rare": "редкая руда",
            "trade": "торговые припасы",
            "gold": "золотая жила",
        }
        return loot.get(kind, "руда")

    def _process_event_effects(self, event: WorldEvent) -> list[dict[str, Any]]:
        """Apply stat effects and return goal payloads for broadcasting."""
        created_goals: list[dict[str, Any]] = []
        targets = self._agents_in_area(event)

        for agent in targets:
            agent_service.add_memory(agent.id, f"{event.title}: {event.description}")

        if event.type == EventType.WEATHER:
            for agent in targets:
                agent_service.add_thought(
                    agent.id,
                    f"Погода изменилась: {event.description}. Нужно найти укрытие.",
                    "observation",
                )
                if agent.energy > 20:
                    agent.energy = max(0, agent.energy - 5)

        elif event.type == EventType.DISASTER:
            for agent in targets:
                agent_service.add_thought(
                    agent.id,
                    f"ОПАСНОСТЬ! {event.description}. Бежать или защищаться!",
                    "observation",
                )
                agent.health = max(0, agent.health - event.severity * 2)
                agent.happiness = max(0, agent.happiness - 10)
                goal = agent_service.create_goal(
                    agent.id, "Выжить во время катастрофы", priority=10
                )
                created_goals.append(agent_service.goal_to_shared(goal))

        elif event.type == EventType.FESTIVAL:
            for agent in targets:
                agent_service.add_thought(
                    agent.id,
                    f"Праздник! {event.description}. Время отдыхать и общаться.",
                    "reflection",
                )
                agent.happiness = min(100, agent.happiness + 15)
                agent_service.add_item(agent.id, "фестивальный сувенир")
                goal = agent_service.create_goal(agent.id, "Участвовать в празднике", priority=3)
                created_goals.append(agent_service.goal_to_shared(goal))

        elif event.type == EventType.RESOURCE:
            for agent in targets:
                agent_service.add_thought(
                    agent.id, f"Новый ресурс: {event.description}. Можно добыть!", "plan"
                )
                agent_service.add_item(agent.id, self._event_item(event))
                goal = agent_service.create_goal(agent.id, "Добыть ресурсы", priority=7)
                created_goals.append(agent_service.goal_to_shared(goal))

        else:
            for agent in targets:
                agent_service.add_thought(agent.id, f"Новость: {event.description}", "observation")

        return created_goals

    def get_recent_events(self, limit: int = 20) -> list[dict[str, Any]]:
        return [self.event_to_shared(e) for e in self._events[-limit:]]

    def get_chunk(self, x: int, y: int) -> MapChunk | None:
        return self._chunks.get(f"{x},{y}")

    def add_building(self, building: Building) -> Building:
        self._buildings[building.id] = building
        chunk_key = f"{building.position_x // CHUNK_SIZE * CHUNK_SIZE},{building.position_y // CHUNK_SIZE * CHUNK_SIZE}"
        if chunk_key in self._chunks:
            self._chunks[chunk_key].buildings.append(building.id)
        return building


world_service = WorldService()
