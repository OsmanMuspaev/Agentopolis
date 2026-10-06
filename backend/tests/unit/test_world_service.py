from app.domain.world.models import BiomeType, EventType, WorldEvent
from app.domain.world.service import (
    BIOME_CODES,
    CITY_CENTER,
    WORLD_HEIGHT,
    WORLD_WIDTH,
    WorldService,
)


def test_map_payload_shape_and_codes() -> None:
    payload = WorldService().map_payload()

    assert payload["width"] == WORLD_WIDTH
    assert payload["height"] == WORLD_HEIGHT
    tiles = payload["tiles"]
    assert isinstance(tiles, str)
    assert len(tiles) == WORLD_WIDTH * WORLD_HEIGHT
    assert set(tiles) <= set(BIOME_CODES.values())


def test_map_generation_is_deterministic() -> None:
    first = WorldService().map_payload()
    second = WorldService().map_payload()

    assert first == second


def test_city_center_is_walkable_city() -> None:
    service = WorldService()
    cx, cy = CITY_CENTER

    assert service.get_tile_biome(cx, cy) == BiomeType.CITY
    assert service.is_walkable(cx, cy)


def test_water_and_mountain_are_not_walkable() -> None:
    service = WorldService()
    water = mountain = None

    for x in range(WORLD_WIDTH):
        for y in range(WORLD_HEIGHT):
            biome = service.get_tile_biome(x, y)
            if biome == BiomeType.WATER and water is None:
                water = (x, y)
            if biome == BiomeType.MOUNTAIN and mountain is None:
                mountain = (x, y)
            if water and mountain:
                break
        if water and mountain:
            break

    assert water is not None, "map must contain at least one water tile"
    assert mountain is not None, "map must contain at least one mountain tile"
    assert not service.is_walkable(*water)
    assert not service.is_walkable(*mountain)
    assert not service.is_walkable(-1, 0)
    assert not service.is_walkable(WORLD_WIDTH, 0)


def test_seed_events_are_present_and_classified() -> None:
    events = WorldService().get_recent_events(limit=10)
    types = {event["type"] for event in events}

    assert {"weather", "resource", "festival"} <= types
    assert len(events) >= 3


def test_event_classification_keywords() -> None:
    service = WorldService()

    assert service._classify_event("В городе сильный дождь") == EventType.WEATHER
    assert service._classify_event("Нашествие монстров") == EventType.DISASTER
    assert service._classify_event("Праздник основания города") == EventType.FESTIVAL
    assert service._classify_event("Обнаружены залежи руды") == EventType.RESOURCE
    assert service._classify_event("Что-то странное") == EventType.CUSTOM


def test_event_to_shared_omits_empty_area_and_uses_z_suffix() -> None:
    service = WorldService()
    without_area = WorldEvent(type=EventType.CUSTOM, title="t", description="d")
    with_area = WorldEvent(
        type=EventType.WEATHER,
        title="t",
        description="d",
        affected_area_x=10,
        affected_area_y=20,
        affected_area_radius=5,
    )

    shared = service.event_to_shared(without_area)
    assert "affectedArea" not in shared
    assert shared["startedAt"].endswith("Z")

    shared_area = service.event_to_shared(with_area)
    assert shared_area["affectedArea"] == {"x": 10, "y": 20, "radius": 5}


def test_get_snapshot_shape() -> None:
    snapshot = WorldService().get_snapshot()

    assert snapshot["timestamp"].endswith("Z")
    assert len(snapshot["agents"]) == 5
    assert len(snapshot["buildings"]) >= 14
    assert len(snapshot["map"]["tiles"]) == WORLD_WIDTH * WORLD_HEIGHT
    assert snapshot["events"], "snapshot must carry the seeded events"
