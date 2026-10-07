import type { AgentSpeak } from "@/features/agent-sync/model/store";
import type { Agent, WorldEvent } from "@agentopolis/shared-types";

export type FeedItem =
  | { kind: "event"; key: string; timestamp: string; event: WorldEvent }
  | {
      kind: "speak";
      key: string;
      timestamp: string;
      speak: AgentSpeak;
      fromName: string;
      toName: string;
    };

/** Merge world events and agent dialogue into one chronological feed. */
export function buildFeedItems(
  events: WorldEvent[],
  speaks: AgentSpeak[],
  agents: Map<string, Agent>,
  limit = 6
): FeedItem[] {
  const items: FeedItem[] = [
    ...events.map((event) => ({
      kind: "event" as const,
      key: `e-${event.id}`,
      timestamp: event.startedAt,
      event,
    })),
    ...speaks.map((speak) => ({
      kind: "speak" as const,
      key: `s-${speak.id}`,
      timestamp: speak.timestamp,
      speak,
      fromName: agents.get(speak.from)?.name ?? "???",
      toName: agents.get(speak.to)?.name ?? "???",
    })),
  ];
  return items.sort((a, b) => b.timestamp.localeCompare(a.timestamp)).slice(0, limit);
}
