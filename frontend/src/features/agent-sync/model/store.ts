import type {
  Agent,
  AgentGoal,
  AgentThought,
  WorldEvent,
  WorldSnapshot,
} from "@agentopolis/shared-types";
import { create } from "zustand";

interface AgentState {
  agents: Map<string, Agent>;
  thoughts: AgentThought[];
  goals: AgentGoal[];
  events: WorldEvent[];
  selectedAgentId: string | null;
  isConnected: boolean;
  lastSync: Date | null;
}

interface AgentActions {
  setAgents: (agents: Agent[]) => void;
  updateAgent: (agent: Agent) => void;
  removeAgent: (id: string) => void;
  addThought: (thought: AgentThought) => void;
  updateGoal: (goal: AgentGoal) => void;
  setEvents: (events: WorldEvent[]) => void;
  addEvent: (event: WorldEvent) => void;
  setSelectedAgent: (id: string | null) => void;
  setConnected: (connected: boolean) => void;
  applySnapshot: (snapshot: WorldSnapshot) => void;
  clear: () => void;
}

const initialState: AgentState = {
  agents: new Map(),
  thoughts: [],
  goals: [],
  events: [],
  selectedAgentId: null,
  isConnected: false,
  lastSync: null,
};

export const useAgentStore = create<AgentState & AgentActions>((set) => ({
  ...initialState,

  setAgents: (agents) =>
    set({
      agents: new Map(agents.map((a) => [a.id, a])),
    }),

  updateAgent: (agent) =>
    set((state) => {
      const newAgents = new Map(state.agents);
      newAgents.set(agent.id, agent);
      return { agents: newAgents };
    }),

  removeAgent: (id) =>
    set((state) => {
      const newAgents = new Map(state.agents);
      newAgents.delete(id);
      return { agents: newAgents };
    }),

  addThought: (thought) =>
    set((state) => ({
      thoughts: [...state.thoughts.slice(-99), thought],
    })),

  updateGoal: (goal) =>
    set((state) => ({
      goals: state.goals.map((g) => (g.id === goal.id ? goal : g)),
    })),

  setEvents: (events) => set({ events }),

  addEvent: (event) =>
    set((state) => ({
      events: [...state.events.slice(-49), event],
    })),

  setSelectedAgent: (id) => set({ selectedAgentId: id }),

  setConnected: (connected) => set({ isConnected: connected }),

  applySnapshot: (snapshot) =>
    set({
      agents: new Map(snapshot.agents.map((a: Agent) => [a.id, a])),
      events: snapshot.events,
      lastSync: new Date(snapshot.timestamp),
    }),

  clear: () => set(initialState),
}));

export const useSelectedAgent = () => {
  const selectedAgentId = useAgentStore((s) => s.selectedAgentId);
  const agents = useAgentStore((s) => s.agents);
  return selectedAgentId ? agents.get(selectedAgentId) || null : null;
};

export const useAgentThoughts = (agentId?: string) => {
  const thoughts = useAgentStore((s) => s.thoughts);
  return agentId ? thoughts.filter((t) => t.agentId === agentId) : thoughts;
};

export const useAgentGoals = (agentId?: string) => {
  const goals = useAgentStore((s) => s.goals);
  return agentId ? goals.filter((g) => g.agentId === agentId) : goals;
};

export const useWorldEvents = () => useAgentStore((s) => s.events);
export const useConnectionStatus = () => useAgentStore((s) => s.isConnected);
