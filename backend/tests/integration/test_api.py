import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "Agentopolis"}


def test_list_agents_uses_shared_shape() -> None:
    response = client.get("/api/agents/")

    assert response.status_code == 200
    agents = response.json()
    assert len(agents) == 5

    first = agents[0]
    assert set(first) >= {
        "id",
        "name",
        "personality",
        "position",
        "stats",
        "inventory",
        "createdAt",
    }
    assert "position_x" not in first
    assert first["createdAt"].endswith("Z")
    assert set(first["stats"]) == {"health", "energy", "happiness"}


def test_agent_crud_roundtrip() -> None:
    created = client.post(
        "/api/agents/",
        json={"name": "Тестовый", "personality": "тест", "position_x": 50, "position_y": 50},
    )
    assert created.status_code == 200
    agent_id = created.json()["id"]

    fetched = client.get(f"/api/agents/{agent_id}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Тестовый"

    patched = client.patch(f"/api/agents/{agent_id}", json={"personality": "обновлён"})
    assert patched.status_code == 200
    assert patched.json()["personality"] == "обновлён"

    missing = client.get(f"/api/agents/{uuid.uuid4()}")
    assert missing.status_code == 404

    deleted = client.delete(f"/api/agents/{agent_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/agents/{agent_id}").status_code == 404


def test_agent_thoughts_and_goals_endpoints() -> None:
    agent_id = client.get("/api/agents/").json()[0]["id"]

    thoughts = client.get(f"/api/agents/{agent_id}/thoughts")
    assert thoughts.status_code == 200
    assert isinstance(thoughts.json(), list)

    goals = client.get(f"/api/agents/{agent_id}/goals")
    assert goals.status_code == 200
    for goal in goals.json():
        assert set(goal) >= {"id", "agentId", "description", "status", "priority", "createdAt"}
        assert "completedAt" not in goal or goal["completedAt"] is not None


def test_world_snapshot_shape() -> None:
    snapshot = client.get("/api/world/snapshot").json()

    assert snapshot["timestamp"].endswith("Z")
    assert len(snapshot["agents"]) == 5
    assert snapshot["map"]["width"] * snapshot["map"]["height"] == len(snapshot["map"]["tiles"])
    assert len(snapshot["buildings"]) >= 14
    assert snapshot["events"], "seeded events must be present"


def test_world_events_and_chunks() -> None:
    events = client.get("/api/world/events", params={"limit": 5})
    assert events.status_code == 200
    assert len(events.json()) >= 3

    chunk = client.get("/api/world/chunks/0/0")
    assert chunk.status_code == 200
    payload: dict[str, Any] = chunk.json()
    assert payload.get("biome") in {"plains", "forest", "mountain", "water", "desert", "city"}

    missing = client.get("/api/world/chunks/999/999")
    assert missing.status_code == 200
    assert missing.json() == {"error": "Chunk not found"}


def test_inject_event_returns_shared_payload() -> None:
    response = client.post("/api/world/inject", params={"event": "В городе сильный дождь"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["type"] == "weather"
    assert payload["startedAt"].endswith("Z")
    assert "started_at" not in payload


def test_websocket_sync_flow() -> None:
    with client.websocket_connect("/ws/connect") as ws:
        first = ws.receive_json()
        assert first["message"]["type"] == "sync:full"
        snapshot: dict[str, Any] = first["message"]["payload"]
        assert len(snapshot["agents"]) == 5

        ws.send_text(
            '{"id": "1", "timestamp": "2026-10-06T00:00:00Z",'
            ' "message": {"type": "sync:request", "payload": {"clientId": "x"}}}'
        )
        second = ws.receive_json()
        assert second["message"]["type"] == "sync:full"


def test_websocket_inject_broadcasts_event() -> None:
    with client.websocket_connect("/ws/connect") as ws:
        ws.receive_json()  # sync:full

        ws.send_text(
            '{"id": "2", "timestamp": "2026-10-06T00:00:00Z",'
            ' "message": {"type": "user:inject",'
            ' "payload": {"event": "Нашествие монстров", "params": {"severity": 9}}}}'
        )

        seen: set[str] = set()
        for _ in range(8):
            message = ws.receive_json()["message"]
            seen.add(message["type"])
            if message["type"] == "world:event":
                assert message["payload"]["type"] == "disaster"
                assert message["payload"]["severity"] == 9
            if {"world:event", "agent:spawn"} <= seen:
                break

        assert "world:event" in seen


def test_inject_resource_event_grants_loot_and_memories() -> None:
    response = client.post("/api/world/inject", params={"event": "Обнаружены залежи руды"})
    assert response.status_code == 200

    agents = client.get("/api/agents/").json()
    assert all(agent["inventory"] for agent in agents), "resource event must fill inventories"
    assert all(agent["memory"] for agent in agents), "resource event must be remembered"
    assert all(
        agent["memory"][-1].endswith("Обнаружение ресурсов: Обнаружены залежи руды")
        for agent in agents
    )
