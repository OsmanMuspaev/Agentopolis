"""Snapshot persistence: whole in-memory state <-> database.

The world map itself is not stored — tiles and buildings regenerate
deterministically from hard-coded seeds — so only mutable state travels:
agents, thoughts, goals and world events. Writes replace the previous
snapshot atomically; a crash loses at most one save interval.
"""

import asyncio
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.agents.models import Agent, AgentGoal, AgentThought
from app.domain.agents.service import AgentService, agent_service
from app.domain.world.models import EventType, WorldEvent
from app.domain.world.service import WorldService, world_service
from app.infrastructure.database import Base, get_session_factory
from app.infrastructure.models import AgentRow, EventRow, GoalRow, ThoughtRow


def _agent_to_row(agent: Agent) -> AgentRow:
    return AgentRow(
        id=str(agent.id),
        name=agent.name,
        personality=agent.personality,
        position_x=agent.position_x,
        position_y=agent.position_y,
        health=agent.health,
        energy=agent.energy,
        happiness=agent.happiness,
        current_goal=agent.current_goal,
        inventory=list(agent.inventory),
        memory=list(agent.memory),
        created_at=agent.created_at,
    )


def _agent_from_row(row: AgentRow) -> Agent:
    return Agent(
        id=uuid.UUID(row.id),
        name=row.name,
        personality=row.personality,
        position_x=row.position_x,
        position_y=row.position_y,
        health=row.health,
        energy=row.energy,
        happiness=row.happiness,
        current_goal=row.current_goal,
        inventory=list(row.inventory or []),
        memory=list(row.memory or []),
        created_at=row.created_at,
    )


def _event_to_row(event: WorldEvent) -> EventRow:
    return EventRow(
        id=str(event.id),
        type=event.type.value,
        title=event.title,
        description=event.description,
        area_x=event.affected_area_x,
        area_y=event.affected_area_y,
        area_radius=event.affected_area_radius,
        severity=event.severity,
        started_at=event.started_at,
        ends_at=event.ends_at,
        extra=dict(event.metadata),
    )


def _event_from_row(row: EventRow) -> WorldEvent:
    return WorldEvent(
        id=uuid.UUID(row.id),
        type=EventType(row.type),
        title=row.title,
        description=row.description,
        affected_area_x=row.area_x,
        affected_area_y=row.area_y,
        affected_area_radius=row.area_radius,
        severity=row.severity,
        started_at=row.started_at,
        ends_at=row.ends_at,
        metadata=dict(row.extra or {}),
    )


class PersistenceService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession] | None = None,
        agents: AgentService | None = None,
        world: WorldService | None = None,
    ) -> None:
        self._factory_override = session_factory
        self._agents = agents or agent_service
        self._world = world or world_service
        self._lock = asyncio.Lock()

    @property
    def _factory(self) -> async_sessionmaker[AsyncSession]:
        return self._factory_override or get_session_factory()

    async def save(self) -> None:
        """Atomically replace the stored snapshot with the in-memory state."""
        agent_rows = [_agent_to_row(a) for a in self._agents.get_all_agents()]
        thought_rows = [
            ThoughtRow(
                id=str(t.id),
                agent_id=str(t.agent_id),
                thought=t.thought,
                thought_type=t.thought_type,
                created_at=t.created_at,
            )
            for t in self._agents.get_all_thoughts()
        ]
        goal_rows = [
            GoalRow(
                id=str(g.id),
                agent_id=str(g.agent_id),
                description=g.description,
                status=g.status,
                priority=g.priority,
                created_at=g.created_at,
                completed_at=g.completed_at,
            )
            for g in self._agents.get_all_goals()
        ]
        event_rows = [_event_to_row(e) for e in self._world.get_all_events()]

        async with self._lock, self._factory() as session, session.begin():
            # No FK constraints: delete+insert inside one transaction is the sync.
            for model in (ThoughtRow, GoalRow, EventRow, AgentRow):
                await session.execute(delete(model))
            rows: list[Base] = [*agent_rows, *thought_rows, *goal_rows, *event_rows]
            session.add_all(rows)

    async def restore(self) -> bool:
        """Load the snapshot into the services; False if the database is empty."""
        async with self._lock, self._factory() as session:
            agent_rows = list((await session.execute(select(AgentRow))).scalars())
            if not agent_rows:
                return False
            thought_rows = list((await session.execute(select(ThoughtRow))).scalars())
            goal_rows = list((await session.execute(select(GoalRow))).scalars())
            event_rows = list((await session.execute(select(EventRow))).scalars())

        self._agents.restore_state(
            agents=[_agent_from_row(r) for r in agent_rows],
            thoughts=[
                AgentThought(
                    id=uuid.UUID(r.id),
                    agent_id=uuid.UUID(r.agent_id),
                    thought=r.thought,
                    thought_type=r.thought_type,
                    created_at=r.created_at,
                )
                for r in thought_rows
            ],
            goals=[
                AgentGoal(
                    id=uuid.UUID(r.id),
                    agent_id=uuid.UUID(r.agent_id),
                    description=r.description,
                    status=r.status,
                    priority=r.priority,
                    created_at=r.created_at,
                    completed_at=r.completed_at,
                )
                for r in goal_rows
            ],
        )
        if event_rows:
            self._world.restore_events([_event_from_row(r) for r in event_rows])
        return True


persistence = PersistenceService()
