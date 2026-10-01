import uuid
from typing import List, Optional
from datetime import datetime
from app.domain.agents.models import Agent, AgentCreate, AgentUpdate, AgentThought, AgentGoal


class AgentService:
    def __init__(self):
        self._agents: dict[uuid.UUID, Agent] = {}
        self._thoughts: list[AgentThought] = []
        self._goals: dict[uuid.UUID, AgentGoal] = {}
        self._initialize_default_agents()

    def _initialize_default_agents(self):
        default_agents = [
            AgentCreate(
                name="Альфа",
                personality="Любознательный исследователь, всегда ищет новые места",
                position_x=10,
                position_y=10,
            ),
            AgentCreate(
                name="Бета",
                personality="Прагматичный строитель, любит создавать структуры",
                position_x=15,
                position_y=12,
            ),
            AgentCreate(
                name="Гамма",
                personality="Социальный дипломат, общается со всеми агентами",
                position_x=8,
                position_y=15,
            ),
            AgentCreate(
                name="Дельта",
                personality="Стратег-планировщик, мыслит на шаги вперед",
                position_x=12,
                position_y=8,
            ),
            AgentCreate(
                name="Эпсилон",
                personality="Хаотичный творец, действует непредсказуемо",
                position_x=20,
                position_y=20,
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

    def get_agent(self, agent_id: uuid.UUID) -> Optional[Agent]:
        return self._agents.get(agent_id)

    def get_all_agents(self) -> List[Agent]:
        return list(self._agents.values())

    def update_agent(self, agent_id: uuid.UUID, update: AgentUpdate) -> Optional[Agent]:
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

    def add_thought(self, agent_id: uuid.UUID, thought: str, thought_type: str = "observation") -> AgentThought:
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

    def get_agent_thoughts(self, agent_id: uuid.UUID, limit: int = 50) -> List[AgentThought]:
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

    def update_goal(self, goal_id: uuid.UUID, status: Optional[str] = None, description: Optional[str] = None) -> Optional[AgentGoal]:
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

    def get_agent_goals(self, agent_id: uuid.UUID) -> List[AgentGoal]:
        return [g for g in self._goals.values() if g.agent_id == agent_id]

    def to_shared_format(self, agent: Agent) -> dict:
        return {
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
            "currentGoal": agent.current_goal,
            "memory": agent.memory,
            "createdAt": agent.created_at.isoformat() + "Z",
        }