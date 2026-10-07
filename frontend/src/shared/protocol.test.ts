import rawSnapshot from "@/fixtures/world-snapshot.json";
import {
  WSMessageSchema,
  type WorldSnapshot,
  WorldSnapshotSchema,
} from "@agentopolis/shared-types";
import { describe, expect, it } from "vitest";

const snapshot = rawSnapshot as WorldSnapshot;

describe("shared protocol", () => {
  it("accepts the live world snapshot", () => {
    const result = WorldSnapshotSchema.safeParse(snapshot);

    expect(result.success).toBe(true);
    expect(snapshot.agents).toHaveLength(5);
    expect(snapshot.map.tiles).toHaveLength(snapshot.map.width * snapshot.map.height);
  });

  it("accepts every message the backend can send", () => {
    const messages = [
      { type: "sync:full", payload: snapshot },
      { type: "agent:spawn", payload: snapshot.agents[0] },
      { type: "agent:move", payload: { id: snapshot.agents[0]?.id, x: 1, y: 2 } },
      {
        type: "agent:think",
        payload: {
          agentId: snapshot.agents[0]?.id,
          thought: "osoznayu mir",
          timestamp: "2026-10-06T00:00:00.000Z",
          type: "observation",
        },
      },
      {
        type: "agent:goal",
        payload: {
          id: "22222222-2222-4222-8222-222222222222",
          agentId: snapshot.agents[0]?.id,
          description: "find resources",
          status: "active",
          priority: 5,
          createdAt: "2026-10-06T00:00:00.000Z",
        },
      },
      { type: "world:event", payload: snapshot.events[0] },
      {
        type: "agent:speak",
        payload: { from: snapshot.agents[0]?.id, to: snapshot.agents[0]?.id, text: "привет" },
      },
      { type: "user:inject", payload: { event: "rain", params: { severity: 7 } } },
      { type: "sync:request", payload: { clientId: "33333333-3333-4333-8333-333333333333" } },
      { type: "error", payload: { code: "bad", message: "boom" } },
    ];

    for (const message of messages) {
      expect(WSMessageSchema.safeParse(message).success, JSON.stringify(message)).toBe(true);
    }
  });

  it("rejects malformed messages", () => {
    expect(WSMessageSchema.safeParse({ type: "agent:move", payload: { x: 1 } }).success).toBe(
      false
    );
    expect(WSMessageSchema.safeParse({ type: "unknown:type", payload: {} }).success).toBe(false);
    expect(WorldSnapshotSchema.safeParse({ ...snapshot, timestamp: "not-a-date" }).success).toBe(
      false
    );
  });
});
