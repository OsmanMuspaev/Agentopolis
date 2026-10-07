import { cn } from "@/lib/utils";
import type { Agent, AgentGoal, AgentThought } from "@agentopolis/shared-types";
import { useEffect, useRef } from "react";

interface AgentPanelProps {
  agent: Agent | null;
  thoughts: AgentThought[];
  goals: AgentGoal[];
  className?: string;
}

const statConfig = [
  { key: "health", label: "ЗДОРОВЬЕ", color: "#ff4444", glow: "text-pixel-red-400", icon: "♥" },
  { key: "energy", label: "ЭНЕРГИЯ", color: "#ffcc00", glow: "text-pixel-amber-400", icon: "⚡" },
  { key: "happiness", label: "СЧАСТЬЕ", color: "#44ff44", glow: "text-pixel-green-400", icon: "★" },
] as const;

const THOUGHT_META: Record<string, { label: string; cls: string }> = {
  observation: { label: "НАБЛЮДЕНИЕ", cls: "text-pixel-blue-400" },
  plan: { label: "ПЛАН", cls: "text-pixel-green-400" },
  reflection: { label: "РАЗМЫШЛЕНИЕ", cls: "text-pixel-purple-400" },
  dialogue: { label: "ДИАЛОГ", cls: "text-pixel-amber-400" },
};

function paletteIndex(id: string): number {
  let hash = 0;
  for (let i = 0; i < id.length; i++) hash = (hash * 31 + id.charCodeAt(i)) | 0;
  return Math.abs(hash) % 8;
}

function AgentAvatar({ agent }: { agent: Agent }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const draw = (image: HTMLImageElement) => {
      const row = paletteIndex(agent.id);
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      // frame 0 (idle) of the agent's palette row
      ctx.drawImage(image, 0, row * 24, 16, 24, 4, 0, 40, 48);
    };

    const image = new Image();
    image.src = "/assets/agents.png";
    if (image.complete && image.naturalWidth > 0) draw(image);
    else image.addEventListener("load", () => draw(image), { once: true });
  }, [agent.id]);

  return <canvas ref={canvasRef} className="pixelated h-full w-full" width={48} height={48} />;
}

export function AgentPanel({ agent, thoughts, goals, className }: AgentPanelProps) {
  if (!agent) {
    return (
      <div className={cn("panel w-full h-full flex flex-col", className)}>
        <div className="flex-1 flex flex-col items-center justify-center gap-3 p-6 text-center">
          <div className="pixel-border p-4 text-3xl text-pixel-muted-foreground">░▒▓</div>
          <p className="pixel-font-display text-[10px] text-pixel-muted-foreground leading-relaxed">
            ВЫБЕРИТЕ АГЕНТА
          </p>
          <p className="pixel-font-body text-[13px] text-pixel-muted-foreground">
            Кликните по персонажу на карте, чтобы увидеть характеристики, мысли и квесты.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={cn("panel w-full flex flex-col min-h-0 flex-1", className)}>
      <div className="panel-header pixel-border-b p-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="pixel-border bg-pixel-darker" style={{ width: 48, height: 48 }}>
            <AgentAvatar agent={agent} />
          </div>
          <div className="min-w-0">
            <h2 className="pixel-font-display text-[11px] text-pixel-white truncate">
              {agent.name}
            </h2>
            <p className="pixel-font-body text-[12px] text-pixel-muted-foreground truncate">
              {agent.personality}
            </p>
          </div>
        </div>
        <div className="pixel-font-display text-[8px] text-pixel-secondary text-right shrink-0 whitespace-nowrap leading-tight">
          POS
          <br />
          {agent.position.x}·{agent.position.y}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-4 min-h-0">
        <section>
          <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
            ХАРАКТЕРИСТИКИ
          </h3>
          <div className="space-y-2">
            {statConfig.map(({ key, label, color, glow, icon }) => {
              const value = agent.stats[key];
              return (
                <div key={key} className="pixel-border px-2 py-1.5">
                  <div className="flex items-center justify-between mb-1">
                    <span className={cn("pixel-font-body text-[13px]", glow)}>
                      {icon} {label}
                    </span>
                    <span className="pixel-font-display text-[9px] text-pixel-white">
                      {value}/100
                    </span>
                  </div>
                  <div className="stat-bar">
                    <span style={{ width: `${value}%`, background: color }} />
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <section>
          <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
            ТЕКУЩАЯ ЦЕЛЬ
          </h3>
          <div className="pixel-border p-3 pixel-font-body text-[14px] text-pixel-amber-400 bg-pixel-darker">
            {agent.currentGoal || "Нет активной цели — блуждает по миру"}
          </div>
        </section>

        <section>
          <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
            ИНВЕНТАРЬ
          </h3>
          <div className="flex flex-wrap gap-1">
            {agent.inventory.length > 0 ? (
              agent.inventory.map((item: string) => (
                <span
                  key={item}
                  className="pixel-border px-2 py-0.5 pixel-font-body text-[12px] text-pixel-white bg-pixel-darker"
                >
                  {item}
                </span>
              ))
            ) : (
              <span className="text-pixel-muted-foreground pixel-font-body text-[13px]">
                пусто — ресурсы ещё не найдены
              </span>
            )}
          </div>
        </section>

        {agent.memory.length > 0 && (
          <section>
            <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
              ПАМЯТЬ
            </h3>
            <div className="space-y-1">
              {agent.memory
                .slice(-5)
                .reverse()
                .map((entry, index) => (
                  <div
                    key={`${index}-${entry}`}
                    className="pixel-border p-2 pixel-font-body text-[12px] text-pixel-purple-400 bg-pixel-darker"
                  >
                    {entry}
                  </div>
                ))}
            </div>
          </section>
        )}

        {thoughts.length > 0 && (
          <section>
            <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
              ПОСЛЕДНИЕ МЫСЛИ
            </h3>
            <div className="space-y-1">
              {thoughts
                .slice(-6)
                .reverse()
                .map((thought) => {
                  const meta = THOUGHT_META[thought.type];
                  const isDialogue = thought.type === "dialogue";
                  return (
                    <div
                      key={thought.timestamp + thought.agentId}
                      className={cn(
                        "pixel-border p-2 pixel-font-body text-[13px] bg-pixel-darker",
                        meta?.cls ?? "text-pixel-blue-400"
                      )}
                    >
                      <span className="text-pixel-muted-foreground">
                        [{meta?.label ?? thought.type}]
                      </span>{" "}
                      {isDialogue ? `«${thought.thought}»` : thought.thought}
                    </div>
                  );
                })}
            </div>
          </section>
        )}

        {goals.length > 0 && (
          <section>
            <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
              КВЕСТЫ
            </h3>
            <div className="space-y-1">
              {goals
                .filter((g) => g.agentId === agent.id)
                .slice(0, 4)
                .map((goal) => (
                  <div
                    key={goal.id}
                    className={cn(
                      "pixel-border p-2 pixel-font-body text-[13px] bg-pixel-darker",
                      goal.status === "active" && "border-pixel-green-500",
                      goal.status === "completed" && "border-pixel-blue-500",
                      goal.status === "failed" && "border-pixel-red-500"
                    )}
                  >
                    <div className="flex justify-between gap-2">
                      <span className="text-pixel-white truncate">{goal.description}</span>
                      <span
                        className={cn(
                          "pixel-font-display text-[7px] shrink-0 whitespace-nowrap",
                          goal.status === "active" && "text-pixel-green-400",
                          goal.status === "completed" && "text-pixel-blue-400",
                          goal.status === "failed" && "text-pixel-red-400",
                          goal.status === "pending" && "text-pixel-amber-400"
                        )}
                      >
                        {goal.status.toUpperCase()}
                      </span>
                    </div>
                    <div className="text-pixel-muted-foreground text-[11px] mt-1">
                      приоритет {goal.priority}/10
                    </div>
                  </div>
                ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
