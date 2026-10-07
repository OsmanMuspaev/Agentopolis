import type {
  Agent,
  AgentGoal,
  AgentThought,
  Building,
  MapInfo,
  WorldEvent,
  WorldSnapshot,
} from "@agentopolis/shared-types";
import { create } from "zustand";

export interface AgentSpeak {
  id: number;
  from: string;
  to: string;
  text: string;
  timestamp: string;
}

interface AgentState {
  agents: Map<string, Agent>;
  thoughts: AgentThought[];
  goals: AgentGoal[];
  events: WorldEvent[];
  speaks: AgentSpeak[];
  map: MapInfo | null;
  buildings: Building[];
  selectedAgentId: string | null;
  isConnected: boolean;
  lastSync: Date | null;
}

interface AgentActions {
  setAgents: (agents: Agent[]) => void;
  updateAgent: (agent: Agent) => void;
  moveAgent: (id: string, x: number, y: number) => void;
  removeAgent: (id: string) => void;
  addThought: (thought: AgentThought) => void;
  upsertGoal: (goal: AgentGoal) => void;
  setEvents: (events: WorldEvent[]) => void;
  addEvent: (event: WorldEvent) => void;
  addSpeak: (payload: { from: string; to: string; text: string }) => void;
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
  speaks: [],
  map: null,
  buildings: [],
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

  moveAgent: (id, x, y) =>
    set((state) => {
      const current = state.agents.get(id);
      if (!current || (current.position.x === x && current.position.y === y)) return state;
      const newAgents = new Map(state.agents);
      newAgents.set(id, { ...current, position: { x, y } });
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

  upsertGoal: (goal) =>
    set((state) => {
      const index = state.goals.findIndex((g) => g.id === goal.id);
      if (index === -1) {
        const goals = [...state.goals, goal];
        return { goals: goals.length > 200 ? goals.slice(-150) : goals };
      }
      const goals = [...state.goals];
      goals[index] = goal;
      return { goals };
    }),

  setEvents: (events) => set({ events }),

  addEvent: (event) =>
    set((state) => ({
      events: [...state.events.slice(-49), event],
    })),

  addSpeak: (payload) =>
    set((state) => {
      const lastId = state.speaks.at(-1)?.id ?? 0;
      const speak: AgentSpeak = {
        ...payload,
        id: lastId + 1,
        timestamp: new Date().toISOString(),
      };
      return { speaks: [...state.speaks.slice(-29), speak] };
    }),

  setSelectedAgent: (id) => set({ selectedAgentId: id }),

  setConnected: (connected) => set({ isConnected: connected }),

  applySnapshot: (snapshot) =>
    set((state) => ({
      agents: new Map(snapshot.agents.map((a: Agent) => [a.id, a])),
      events: snapshot.events,
      map: snapshot.map ?? state.map,
      buildings: snapshot.buildings ?? state.buildings,
      lastSync: new Date(snapshot.timestamp),
    })),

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

export const useLastSpeak = () => useAgentStore((s) => s.speaks.at(-1) ?? null);
