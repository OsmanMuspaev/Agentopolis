import { useWebSocket } from "@/features/agent-sync/api/useWebSocket";
import {
  useAgentGoals,
  useAgentStore,
  useAgentThoughts,
  useConnectionStatus,
  useLastSpeak,
  useSelectedAgent,
  useWorldEvents,
} from "@/features/agent-sync/model/store";
import { buildFeedItems } from "@/lib/feed";
import { cn } from "@/lib/utils";
import { AgentPanel } from "@/widgets/AgentPanel/AgentPanel";
import { ChatInput } from "@/widgets/ChatInput/ChatInput";
import { WorldMap } from "@/widgets/WorldMap/WorldMap";
import type { AgentGoal, WorldEvent } from "@agentopolis/shared-types";
import { useCallback, useEffect, useMemo, useState } from "react";

/** Frame indexes inside /assets/icons.png */
const EVENT_ICON: Record<WorldEvent["type"], number> = {
  weather: 3,
  disaster: 4,
  festival: 5,
  resource: 6,
  custom: 7,
};

const EVENT_ACCENT: Record<WorldEvent["type"], string> = {
  weather: "text-pixel-blue-400",
  disaster: "text-pixel-red-400",
  festival: "text-pixel-amber-400",
  resource: "text-pixel-green-400",
  custom: "text-pixel-purple-400",
};

function PixelIcon({ frame, size = 16 }: { frame: number; size?: number }) {
  return (
    <span
      aria-hidden
      className="pixelated inline-block shrink-0"
      style={{
        width: size,
        height: size,
        backgroundImage: "url(/assets/icons.png)",
        backgroundPosition: `-${frame * 16}px 0`,
        backgroundSize: "auto 100%",
      }}
    />
  );
}

export function MapPage() {
  const { injectEvent } = useWebSocket();
  const agentsMap = useAgentStore((s) => s.agents);
  const map = useAgentStore((s) => s.map);
  const buildings = useAgentStore((s) => s.buildings);
  const speaks = useAgentStore((s) => s.speaks);
  const setSelectedAgent = useAgentStore((s) => s.setSelectedAgent);
  const upsertGoal = useAgentStore((s) => s.upsertGoal);
  const selectedAgent = useSelectedAgent();
  const thoughts = useAgentThoughts(selectedAgent?.id);
  const goals = useAgentGoals(selectedAgent?.id);
  const events = useWorldEvents();
  const lastSpeak = useLastSpeak();
  const isConnected = useConnectionStatus();
  const [showScanlines, setShowScanlines] = useState(true);

  const agents = useMemo(() => Array.from(agentsMap.values()), [agentsMap]);
  const lastEvent = events.length > 0 ? (events[events.length - 1] as WorldEvent) : null;
  const feedItems = useMemo(
    () => buildFeedItems(events, speaks, agentsMap, 6),
    [events, speaks, agentsMap]
  );

  const handleAgentSelect = useCallback(
    (agent: { id: string } | null) => {
      setSelectedAgent(agent?.id ?? null);
    },
    [setSelectedAgent]
  );

  const handleInjectEvent = useCallback(
    (event: string, params?: Record<string, unknown>) => {
      injectEvent(event, params);
    },
    [injectEvent]
  );

  // Goals are only broadcast on rare ticks, so a fresh page load would leave
  // the КВЕСТЫ section empty — backfill them over REST on selection.
  useEffect(() => {
    const agentId = selectedAgent?.id;
    if (!agentId) return;
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch(`/api/agents/${agentId}/goals`);
        if (!res.ok) return;
        const goals = (await res.json()) as AgentGoal[];
        if (!cancelled) for (const goal of goals) upsertGoal(goal);
      } catch {
        /* REST backfill is best-effort; WS updates still arrive */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [selectedAgent?.id, upsertGoal]);

  const handleSave = () => {
    const snapshot = {
      savedAt: new Date().toISOString(),
      agents,
      events,
      buildings,
      map,
    };
    const blob = new Blob([JSON.stringify(snapshot, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `agentopolis-${Date.now()}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="h-screen bg-pixel-darker pixel-font-body flex flex-col overflow-hidden">
      <header className="header pixel-border-b px-4 py-2 flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <h1 className="pixel-font-display text-base text-pixel-red-400 glow-red tracking-wider">
            AGENTOPOLIS
          </h1>
          <div className="hidden md:flex items-center gap-2 pixel-border px-3 py-1">
            <span
              className={cn(
                "w-2 h-2",
                isConnected ? "bg-pixel-green-400 animate-pulse" : "bg-pixel-red-400"
              )}
            />
            <span className="pixel-font-body text-[10px] text-pixel-muted-foreground">
              {isConnected ? "ONLINE" : "OFFLINE"}
            </span>
          </div>
          <div className="flex items-center gap-3 pixel-border px-3 py-1">
            <span className="pixel-font-body text-[10px] text-pixel-secondary">
              АГЕНТОВ: <span className="text-pixel-white">{agents.length}</span>
            </span>
            <span className="pixel-font-body text-[10px] text-pixel-secondary">
              СОБЫТИЙ: <span className="text-pixel-white">{events.length}</span>
            </span>
            <span className="pixel-font-body text-[10px] text-pixel-secondary">
              ОБЪЕКТОВ: <span className="text-pixel-white">{buildings.length}</span>
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleSave}
            className="pixel-btn pixel-btn-ghost px-3 py-1 pixel-font-body text-[10px]"
          >
            СОХРАНИТЬ
          </button>
          <button
            type="button"
            onClick={() => setShowScanlines((v) => !v)}
            className="pixel-btn pixel-btn-ghost px-3 py-1 pixel-font-body text-[10px]"
          >
            {showScanlines ? "ЭФФЕКТЫ: ВКЛ" : "ЭФФЕКТЫ: ВЫКЛ"}
          </button>
        </div>
      </header>

      <main className="flex-1 flex overflow-hidden">
        <div className="world-map-container flex-1 min-w-0 relative">
          <WorldMap
            agents={agents}
            map={map}
            buildings={buildings}
            selectedAgentId={selectedAgent?.id ?? null}
            lastEvent={lastEvent}
            lastSpeak={lastSpeak}
            onAgentSelect={handleAgentSelect}
            className={showScanlines ? "" : "no-fx"}
          />

          <div className="pointer-events-none absolute left-3 bottom-3 z-30 flex flex-col gap-2 max-w-[360px]">
            {feedItems.map((item) =>
              item.kind === "event" ? (
                <div
                  key={item.key}
                  className="event-card pixel-border px-2 py-1 flex items-start gap-2 animate-slide-in"
                >
                  <PixelIcon frame={EVENT_ICON[item.event.type] ?? 7} />
                  <div className="min-w-0">
                    <div
                      className={cn(
                        "pixel-font-display text-[8px] uppercase",
                        EVENT_ACCENT[item.event.type] ?? "text-pixel-muted-foreground"
                      )}
                    >
                      {item.event.title}
                    </div>
                    <div className="pixel-font-body text-[12px] leading-tight text-pixel-white truncate">
                      {item.event.description}
                    </div>
                  </div>
                  <span className="pixel-font-display text-[8px] text-pixel-muted-foreground ml-auto">
                    {item.event.severity}
                  </span>
                </div>
              ) : (
                <div
                  key={item.key}
                  className="dialogue-card pixel-border px-2 py-1 flex items-start gap-2 animate-slide-in bg-pixel-darker/85"
                >
                  <span
                    aria-hidden
                    className="pixel-border shrink-0 px-1 leading-tight text-pixel-amber-400 text-[10px]"
                  >
                    »
                  </span>
                  <div className="min-w-0">
                    <div className="pixel-font-display text-[8px] uppercase text-pixel-amber-400">
                      ДИАЛОГ · {item.fromName}
                    </div>
                    <div className="pixel-font-body text-[12px] leading-tight text-pixel-white truncate">
                      «{item.speak.text}»
                    </div>
                    <div className="pixel-font-body text-[10px] text-pixel-muted-foreground truncate">
                      → {item.toName}
                    </div>
                  </div>
                </div>
              )
            )}
          </div>

          <div className="pointer-events-none absolute right-3 bottom-3 z-30 pixel-border px-2 py-1 bg-pixel-darker/80 hidden lg:block">
            <div className="pixel-font-display text-[8px] text-pixel-secondary mb-1">БИОМЫ</div>
            <div className="grid grid-cols-3 gap-x-3 gap-y-0.5 pixel-font-body text-[11px] text-pixel-muted-foreground">
              <span className="flex items-center gap-1">
                <i className="legend-swatch" style={{ background: "#4f8530" }} />
                равнины
              </span>
              <span className="flex items-center gap-1">
                <i className="legend-swatch" style={{ background: "#2d5f20" }} />
                лес
              </span>
              <span className="flex items-center gap-1">
                <i className="legend-swatch" style={{ background: "#706d75" }} />
                горы
              </span>
              <span className="flex items-center gap-1">
                <i className="legend-swatch" style={{ background: "#215483" }} />
                вода
              </span>
              <span className="flex items-center gap-1">
                <i className="legend-swatch" style={{ background: "#cbb066" }} />
                пустыня
              </span>
              <span className="flex items-center gap-1">
                <i className="legend-swatch" style={{ background: "#515163" }} />
                город
              </span>
            </div>
          </div>
        </div>

        <aside className="panel w-80 md:w-96 pixel-border-l flex flex-col">
          <AgentPanel agent={selectedAgent} thoughts={thoughts} goals={goals} />
          <div className="pixel-border-t p-3">
            <ChatInput onInjectEvent={handleInjectEvent} />
          </div>
        </aside>
      </main>
    </div>
  );
}
