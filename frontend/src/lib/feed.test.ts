import type { AgentSpeak } from "@/features/agent-sync/model/store";
import type { Agent, WorldEvent } from "@agentopolis/shared-types";
import { describe, expect, it } from "vitest";
import { buildFeedItems } from "./feed";

const T1 = "2026-10-06T00:00:00.000Z";
const T2 = "2026-10-06T00:01:00.000Z";
const T3 = "2026-10-06T00:02:00.000Z";

function makeEvent(id: string, startedAt: string): WorldEvent {
  return {
    id,
    type: "custom",
    title: `event ${id}`,
    description: "desc",
    severity: 3,
    startedAt,
    metadata: {},
  };
}

function makeSpeak(id: number, timestamp: string, from: string, to: string): AgentSpeak {
  return { id, from, to, text: `line ${id}`, timestamp };
}

function makeAgent(id: string, name: string): Agent {
  return {
    id,
    name,
    personality: "test",
    position: { x: 0, y: 0 },
    stats: { health: 100, energy: 100, happiness: 50 },
    inventory: [],
    memory: [],
    createdAt: T1,
  };
}

describe("buildFeedItems", () => {
  it("merges events and speaks sorted by timestamp desc", () => {
    const events = [makeEvent("e1", T1), makeEvent("e2", T3)];
    const speaks = [makeSpeak(1, T2, "a", "b")];
    const items = buildFeedItems(events, speaks, new Map());

    expect(items.map((i) => i.kind)).toEqual(["event", "speak", "event"]);
    expect(items[0]?.timestamp).toBe(T3);
    expect(items[1]?.timestamp).toBe(T2);
    expect(items[2]?.timestamp).toBe(T1);
  });

  it("resolves speaker names from agents and keeps unknown as ???", () => {
    const agents = new Map([
      ["a", makeAgent("a", "Альфа")],
      ["b", makeAgent("b", "Бета")],
    ]);
    const speaks = [makeSpeak(1, T1, "a", "b"), makeSpeak(2, T1, "x", "y")];
    const items = buildFeedItems([], speaks, agents);

    const first = items.find((i) => i.kind === "speak" && i.speak.id === 1);
    expect(first?.kind).toBe("speak");
    if (first?.kind === "speak") {
      expect(first.fromName).toBe("Альфа");
      expect(first.toName).toBe("Бета");
    }
    const second = items.find((i) => i.kind === "speak" && i.speak.id === 2);
    if (second?.kind === "speak") {
      expect(second.fromName).toBe("???");
      expect(second.toName).toBe("???");
    }
  });

  it("limits the feed size", () => {
    const events = Array.from({ length: 10 }, (_, i) =>
      makeEvent(`e${i}`, new Date(Date.parse(T1) + i * 1000).toISOString())
    );
    expect(buildFeedItems(events, [], new Map(), 6)).toHaveLength(6);
  });

  it("produces unique keys", () => {
    const events = [makeEvent("e1", T1)];
    const speaks = [makeSpeak(1, T2, "a", "b")];
    const keys = buildFeedItems(events, speaks, new Map()).map((i) => i.key);
    expect(new Set(keys).size).toBe(keys.length);
  });
});
