import uuid

from app.domain.agents.models import AgentCreate, AgentGoal, AgentThought
from app.domain.agents.service import agent_service


def test_default_agents_are_seeded() -> None:
    names = {agent.name for agent in agent_service.get_all_agents()}

    assert names == {"Альфа", "Бета", "Гамма", "Дельта", "Эпсилон"}


def test_create_and_delete_agent_keeps_state_clean() -> None:
    agent = agent_service.create_agent(
        AgentCreate(name="Тест", personality="тестовый", position_x=1, position_y=1)
    )

    assert agent_service.get_agent(agent.id) is not None
    assert agent_service.delete_agent(agent.id) is True
    assert agent_service.get_agent(agent.id) is None


def test_shared_format_omits_empty_goal_and_uses_z_suffix() -> None:
    agent = agent_service.get_all_agents()[0]
    agent = agent.model_copy(update={"current_goal": None})

    payload = agent_service.to_shared_format(agent)
    assert "currentGoal" not in payload
    assert payload["createdAt"].endswith("Z")
    assert set(payload["stats"]) == {"health", "energy", "happiness"}

    payload_with_goal = agent_service.to_shared_format(
        agent.model_copy(update={"current_goal": "Цель"})
    )
    assert payload_with_goal["currentGoal"] == "Цель"


def test_thought_and_goal_shared_payloads() -> None:
    agent_id = uuid.uuid4()
    thought = AgentThought(
        id=uuid.uuid4(),
        agent_id=agent_id,
        thought="текст мысли",
        thought_type="plan",
        created_at=agent_service.get_all_agents()[0].created_at,
    )
    goal = AgentGoal(
        id=uuid.uuid4(),
        agent_id=agent_id,
        description="исследовать",
        status="active",
        priority=7,
        created_at=thought.created_at,
    )

    shared_thought = agent_service.thought_to_shared(thought)
    assert shared_thought["agentId"] == str(agent_id)
    assert shared_thought["type"] == "plan"
    assert shared_thought["timestamp"].endswith("Z")

    shared_goal = agent_service.goal_to_shared(goal)
    assert shared_goal["status"] == "active"
    assert shared_goal["priority"] == 7
    assert "completedAt" not in shared_goal

    completed = agent_service.goal_to_shared(
        goal.model_copy(update={"status": "completed", "completed_at": thought.created_at})
    )
    assert completed["completedAt"].endswith("Z")


def test_goal_lifecycle_persists_completion_time() -> None:
    agent = agent_service.get_all_agents()[0]
    goal = agent_service.create_goal(agent.id, "проверить", priority=3)
    assert goal.status == "pending"

    updated = agent_service.update_goal(goal.id, status="completed")
    assert updated is not None
    assert updated.status == "completed"
    assert updated.completed_at is not None

    goals = agent_service.get_agent_goals(agent.id)
    assert any(g.id == goal.id for g in goals)


def test_add_memory_is_stamped_and_capped() -> None:
    agent = agent_service.get_all_agents()[0]
    original_memory = list(agent.memory)
    try:
        agent.memory = []

        updated = agent_service.add_memory(agent.id, "первая запись")
        assert updated[-1].endswith("— первая запись")

        for index in range(30):
            agent_service.add_memory(agent.id, f"запись {index}")

        assert len(agent.memory) == 20
        assert agent.memory[-1].endswith("— запись 29")
    finally:
        agent.memory = original_memory


def test_add_item_deduplicates_and_caps_inventory() -> None:
    agent = agent_service.get_all_agents()[0]
    original_inventory = list(agent.inventory)
    try:
        agent.inventory = []

        agent_service.add_item(agent.id, "руда")
        agent_service.add_item(agent.id, "руда")
        assert agent.inventory == ["руда"]

        for index in range(15):
            agent_service.add_item(agent.id, f"предмет {index}")

        assert len(agent.inventory) <= 10
    finally:
        agent.inventory = original_inventory
