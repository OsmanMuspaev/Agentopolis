import type {
  Agent,
  AgentGoal,
  AgentThought,
  WorldEvent,
  WorldSnapshot,
} from "@agentopolis/shared-types";
import { beforeEach, describe, expect, it } from "vitest";
import { useAgentStore } from "./store";

const NOW = "2026-10-06T00:00:00.000Z";

function makeAgent(id: string, x = 10, y = 10): Agent {
  return {
    id,
    name: `Agent ${id}`,
    personality: "test",
    position: { x, y },
    stats: { health: 100, energy: 100, happiness: 50 },
    inventory: [],
    memory: [],
    createdAt: NOW,
  };
}

function makeEvent(index: number): WorldEvent {
  return {
    id: `00000000-0000-4000-8000-00000000000${index % 10}`,
    type: "custom",
    title: `event ${index}`,
    description: `description ${index}`,
    severity: 5,
    startedAt: NOW,
    metadata: {},
  };
}

function makeThought(agentId: string, index: number): AgentThought {
  return {
    agentId,
    thought: `thought ${index}`,
    timestamp: NOW,
    type: "observation",
  };
}

function makeGoal(agentId: string, id: string): AgentGoal {
  return {
    id,
    agentId,
    description: "find resources",
    status: "active",
    priority: 5,
    createdAt: NOW,
  };
}

function makeSnapshot(): WorldSnapshot {
  return {
    timestamp: NOW,
    agents: [makeAgent("11111111-1111-4111-8111-111111111111")],
    events: [makeEvent(1)],
    chunks: [],
    buildings: [],
    map: { width: 2, height: 2, tiles: "ppff" },
  };
}

const AGENT_ID = "11111111-1111-4111-8111-111111111111";

describe("agent store", () => {
  beforeEach(() => {
    useAgentStore.getState().clear();
  });

  it("applies a full snapshot", () => {
    useAgentStore.getState().applySnapshot(makeSnapshot());

    const state = useAgentStore.getState();
    expect(state.agents.size).toBe(1);
    expect(state.agents.get(AGENT_ID)?.name).toBe("Agent 11111111-1111-4111-8111-111111111111");
    expect(state.events).toHaveLength(1);
    expect(state.map?.tiles).toBe("ppff");
    expect(state.lastSync?.toISOString()).toBe(NOW);
  });

  it("keeps the previous map when a snapshot omits it", () => {
    useAgentStore.getState().applySnapshot(makeSnapshot());
    const withoutMap = { ...makeSnapshot(), map: undefined } as unknown as WorldSnapshot;

    useAgentStore.getState().applySnapshot(withoutMap);

    expect(useAgentStore.getState().map?.width).toBe(2);
  });

  it("moves an agent and ignores unknown ids", () => {
    useAgentStore.getState().setAgents([makeAgent(AGENT_ID, 5, 5)]);

    useAgentStore.getState().moveAgent(AGENT_ID, 9, 9);
    expect(useAgentStore.getState().agents.get(AGENT_ID)?.position).toEqual({ x: 9, y: 9 });

    useAgentStore.getState().moveAgent("missing", 1, 1);
    expect(useAgentStore.getState().agents.size).toBe(1);
  });

  it("caps the event feed at 50 entries", () => {
    for (let i = 0; i < 60; i++) {
      useAgentStore.getState().addEvent(makeEvent(i));
    }

    const events = useAgentStore.getState().events;
    expect(events).toHaveLength(50);
    expect(events[events.length - 1]?.title).toBe("event 59");
    expect(events[0]?.title).toBe("event 10");
  });

  it("caps stored thoughts at 100 entries", () => {
    for (let i = 0; i < 120; i++) {
      useAgentStore.getState().addThought(makeThought(AGENT_ID, i));
    }

    expect(useAgentStore.getState().thoughts).toHaveLength(100);
  });

  it("appends speaks with incrementing ids", () => {
    const payload = { from: AGENT_ID, to: AGENT_ID, text: "привет" };
    useAgentStore.getState().addSpeak(payload);
    useAgentStore.getState().addSpeak(payload);

    const speaks = useAgentStore.getState().speaks;
    expect(speaks).toHaveLength(2);
    expect(speaks[0]?.id).toBe(1);
    expect(speaks[1]?.id).toBe(2);
    expect(speaks[0]?.timestamp).toBeTruthy();
  });

  it("caps speaks at 30 entries", () => {
    for (let i = 0; i < 40; i++) {
      useAgentStore.getState().addSpeak({ from: AGENT_ID, to: AGENT_ID, text: `l${i}` });
    }

    const speaks = useAgentStore.getState().speaks;
    expect(speaks).toHaveLength(30);
    expect(speaks.at(-1)?.text).toBe("l39");
    expect(speaks.at(-1)?.id).toBe(40);
  });

  it("inserts then updates goals by id", () => {
    const goal = makeGoal(AGENT_ID, "22222222-2222-4222-8222-222222222222");

    useAgentStore.getState().upsertGoal(goal);
    expect(useAgentStore.getState().goals).toHaveLength(1);

    useAgentStore.getState().upsertGoal({ ...goal, status: "completed" });
    expect(useAgentStore.getState().goals).toHaveLength(1);
    expect(useAgentStore.getState().goals[0]?.status).toBe("completed");
  });

  it("resolves the selected agent", () => {
    useAgentStore.getState().setAgents([makeAgent(AGENT_ID)]);
    useAgentStore.getState().setSelectedAgent(AGENT_ID);
    expect(useAgentStore.getState().selectedAgentId).toBe(AGENT_ID);

    useAgentStore.getState().setSelectedAgent(null);
    expect(useAgentStore.getState().selectedAgentId).toBeNull();
  });
});
