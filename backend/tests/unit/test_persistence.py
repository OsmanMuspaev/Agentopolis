from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.domain.agents.service import AgentService
from app.domain.world.models import EventType, WorldEvent
from app.domain.world.service import WorldService
from app.infrastructure.database import Base
from app.infrastructure.persistence import PersistenceService


@pytest.fixture
async def session_factory(tmp_path: Path) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/persist.db")
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield factory
    await engine.dispose()


async def test_snapshot_roundtrip_preserves_agents_thoughts_goals_events(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    agents_a = AgentService()
    world_a = WorldService()
    agent = agents_a.get_all_agents()[0]
    agent.energy = 42
    agent.current_goal = "Проверить персистентность"
    agents_a.add_thought(agent.id, "Мысль до рестарта", "plan")
    goal = agents_a.create_goal(agent.id, "Сохраниться", priority=9)
    agents_a.update_goal(goal.id, status="active")
    world_a.restore_events(
        world_a.get_all_events()
        + [WorldEvent(type=EventType.FESTIVAL, title="Тестовое событие", description="описание")]
    )

    await PersistenceService(session_factory, agents_a, world_a).save()

    agents_b = AgentService()
    world_b = WorldService()
    restored = await PersistenceService(session_factory, agents_b, world_b).restore()

    assert restored is True
    b_agent = agents_b.get_agent(agent.id)
    assert b_agent is not None
    assert b_agent.energy == 42
    assert b_agent.current_goal == "Проверить персистентность"
    assert b_agent.personality == agent.personality

    assert [t.thought for t in agents_b.get_agent_thoughts(agent.id)] == ["Мысль до рестарта"]
    goals = agents_b.get_agent_goals(agent.id)
    assert len(goals) == 1
    assert goals[0].description == "Сохраниться"
    assert goals[0].status == "active"
    assert goals[0].priority == 9

    titles = [e.title for e in world_b.get_all_events()]
    assert "Тестовое событие" in titles


async def test_restore_empty_database_keeps_seeded_state(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    agents = AgentService()
    world = WorldService()
    names_before = {a.name for a in agents.get_all_agents()}

    restored = await PersistenceService(session_factory, agents, world).restore()

    assert restored is False
    assert {a.name for a in agents.get_all_agents()} == names_before
    assert len(world.get_all_events()) == 3


async def test_save_drops_rows_removed_from_memory(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    agents_a = AgentService()
    world_a = WorldService()
    victim = agents_a.get_all_agents()[-1]
    agents_a.delete_agent(victim.id)

    await PersistenceService(session_factory, agents_a, world_a).save()

    agents_b = AgentService()
    restored = await PersistenceService(session_factory, agents_b, world_a).restore()

    assert restored is True
    assert agents_b.get_agent(victim.id) is None
    assert len(agents_b.get_all_agents()) == 4
