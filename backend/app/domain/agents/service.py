import uuid
from datetime import datetime
from typing import Any

from app.domain.agents.models import Agent, AgentCreate, AgentGoal, AgentThought, AgentUpdate


class AgentService:
    def __init__(self) -> None:
        self._agents: dict[uuid.UUID, Agent] = {}
        self._thoughts: list[AgentThought] = []
        self._goals: dict[uuid.UUID, AgentGoal] = {}
        self._initialize_default_agents()

    def _initialize_default_agents(self) -> None:
        default_agents = [
            AgentCreate(
                name="Альфа",
                personality="Любознательный исследователь, всегда ищет новые места",
                position_x=48,
                position_y=47,
            ),
            AgentCreate(
                name="Бета",
                personality="Прагматичный строитель, любит создавать структуры",
                position_x=53,
                position_y=50,
            ),
            AgentCreate(
                name="Гамма",
                personality="Социальный дипломат, общается со всеми агентами",
                position_x=46,
                position_y=53,
            ),
            AgentCreate(
                name="Дельта",
                personality="Стратег-планировщик, мыслит на шаги вперед",
                position_x=55,
                position_y=46,
            ),
            AgentCreate(
                name="Эпсилон",
                personality="Хаотичный творец, действует непредсказуемо",
                position_x=50,
                position_y=42,
            ),
        ]

        for agent_data in default_agents:
            self.create_agent(agent_data)

    def create_agent(self, agent_data: AgentCreate) -> Agent:
        agent_id = uuid.uuid4()
        now = datetime.utcnow()

        agent = Agent(
            id=agent_id,
            name=agent_data.name,
            personality=agent_data.personality,
            position_x=agent_data.position_x,
            position_y=agent_data.position_y,
            health=agent_data.health,
            energy=agent_data.energy,
            happiness=agent_data.happiness,
            created_at=now,
        )

        self._agents[agent_id] = agent
        return agent

    def get_agent(self, agent_id: uuid.UUID) -> Agent | None:
        return self._agents.get(agent_id)

    def get_all_agents(self) -> list[Agent]:
        return list(self._agents.values())

    def restore_state(
        self,
        agents: list[Agent],
        thoughts: list[AgentThought],
        goals: list[AgentGoal],
    ) -> None:
        self._agents = {agent.id: agent for agent in agents}
        self._thoughts = sorted(thoughts, key=lambda t: t.created_at)
        self._goals = {goal.id: goal for goal in goals}

    def get_all_thoughts(self) -> list[AgentThought]:
        return list(self._thoughts)

    def get_all_goals(self) -> list[AgentGoal]:
        return list(self._goals.values())

    def update_agent(self, agent_id: uuid.UUID, update: AgentUpdate) -> Agent | None:
        agent = self._agents.get(agent_id)
        if not agent:
            return None

        update_data = update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(agent, field, value)

        return agent

    def delete_agent(self, agent_id: uuid.UUID) -> bool:
        if agent_id in self._agents:
            del self._agents[agent_id]
            return True
        return False

    def add_thought(
        self, agent_id: uuid.UUID, thought: str, thought_type: str = "observation"
    ) -> AgentThought:
        thought_obj = AgentThought(
            id=uuid.uuid4(),
            agent_id=agent_id,
            thought=thought,
            thought_type=thought_type,
            created_at=datetime.utcnow(),
        )
        self._thoughts.append(thought_obj)
        if len(self._thoughts) > 1000:
            self._thoughts = self._thoughts[-500:]
        return thought_obj

    def get_agent_thoughts(self, agent_id: uuid.UUID, limit: int = 50) -> list[AgentThought]:
        return [t for t in self._thoughts if t.agent_id == agent_id][-limit:]

    def create_goal(self, agent_id: uuid.UUID, description: str, priority: int = 5) -> AgentGoal:
        goal = AgentGoal(
            id=uuid.uuid4(),
            agent_id=agent_id,
            description=description,
            status="pending",
            priority=priority,
            created_at=datetime.utcnow(),
        )
        self._goals[goal.id] = goal
        return goal

    def update_goal(
        self, goal_id: uuid.UUID, status: str | None = None, description: str | None = None
    ) -> AgentGoal | None:
        goal = self._goals.get(goal_id)
        if not goal:
            return None

        if status:
            goal.status = status
            if status == "completed":
                goal.completed_at = datetime.utcnow()
        if description:
            goal.description = description

        return goal

    def get_agent_goals(self, agent_id: uuid.UUID) -> list[AgentGoal]:
        return [g for g in self._goals.values() if g.agent_id == agent_id]

    def add_memory(self, agent_id: uuid.UUID, text: str) -> list[str]:
        agent = self._agents.get(agent_id)
        if not agent:
            return []
        stamp = datetime.utcnow().strftime("%d.%m %H:%M")
        agent.memory = [*agent.memory, f"{stamp} — {text}"][-20:]
        return agent.memory

    def add_item(self, agent_id: uuid.UUID, item: str) -> list[str]:
        agent = self._agents.get(agent_id)
        if not agent:
            return []
        if item in agent.inventory:
            return agent.inventory
        agent.inventory = [*agent.inventory, item][:10]
        return agent.inventory

    def to_shared_format(self, agent: Agent) -> dict[str, Any]:
        payload = {
            "id": str(agent.id),
            "name": agent.name,
            "personality": agent.personality,
            "position": {"x": agent.position_x, "y": agent.position_y},
            "stats": {
                "health": agent.health,
                "energy": agent.energy,
                "happiness": agent.happiness,
            },
            "inventory": agent.inventory,
            "memory": agent.memory,
            "createdAt": agent.created_at.isoformat() + "Z",
        }
        if agent.current_goal:
            payload["currentGoal"] = agent.current_goal
        return payload

    @staticmethod
    def thought_to_shared(thought: AgentThought) -> dict[str, Any]:
        return {
            "agentId": str(thought.agent_id),
            "thought": thought.thought,
            "timestamp": thought.created_at.isoformat() + "Z",
            "type": thought.thought_type,
        }

    @staticmethod
    def goal_to_shared(goal: AgentGoal) -> dict[str, Any]:
        payload = {
            "id": str(goal.id),
            "agentId": str(goal.agent_id),
            "description": goal.description,
            "status": goal.status,
            "priority": goal.priority,
            "createdAt": goal.created_at.isoformat() + "Z",
        }
        if goal.completed_at is not None:
            payload["completedAt"] = goal.completed_at.isoformat() + "Z"
        return payload


agent_service = AgentService()
