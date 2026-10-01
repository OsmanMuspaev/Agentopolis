import { cn } from "@/lib/utils";
import type { Agent, AgentGoal, AgentThought } from "@agentopolis/shared-types";

interface AgentPanelProps {
  agent: Agent | null;
  thoughts: AgentThought[];
  goals: AgentGoal[];
  className?: string;
}

const statConfig = [
  { key: "health", label: "ЗДОРОВЬЕ", color: "text-pixel-red-400", icon: "♥" },
  { key: "energy", label: "ЭНЕРГИЯ", color: "text-pixel-amber-400", icon: "⚡" },
  { key: "happiness", label: "СЧАСТЬЕ", color: "text-pixel-green-400", icon: "★" },
] as const;

export function AgentPanel({ agent, thoughts, goals, className }: AgentPanelProps) {
  if (!agent) {
    return (
      <div className={cn("panel w-full h-full pixel-border pixel-font-body", className)}>
        <div className="flex items-center justify-center h-full text-pixel-muted-foreground">
          <p>Выберите агента для просмотра деталей</p>
        </div>
      </div>
    );
  }

  return (
    <div
      className={cn("panel w-full h-full flex flex-col pixel-border pixel-font-body", className)}
    >
      <div className="panel-header pixel-border-b p-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="relative pixel-border" style={{ width: 48, height: 48 }}>
            <canvas className="w-full h-full pixelated" width={48} height={48} />
          </div>
          <div>
            <h2 className="pixel-font-display text-xs text-pixel-white">{agent.name}</h2>
            <p className="text-pixel-muted-foreground text-[8px]">ID: {agent.id.slice(0, 8)}</p>
          </div>
        </div>
        <div className="pixel-font-display text-[8px] text-pixel-muted-foreground">
          POS: {agent.position.x}, {agent.position.y}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        <section>
          <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
            ХАРАКТЕРИСТИКИ
          </h3>
          <div className="grid grid-cols-3 gap-2">
            {statConfig.map(({ key, label, color, icon }) => (
              <div key={key} className="pixel-border p-2 text-center">
                <div className={cn("pixel-font-display text-lg", color)}>
                  {icon} {agent.stats[key]}
                </div>
                <div className="pixel-font-body text-[7px] text-pixel-muted-foreground mt-1">
                  {label}
                </div>
              </div>
            ))}
          </div>
        </section>

        <section>
          <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
            ТЕКУЩАЯ ЦЕЛЬ
          </h3>
          <div className="pixel-border p-3 pixel-font-body text-sm">
            {agent.currentGoal || "Нет активной цели"}
          </div>
        </section>

        <section>
          <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
            ИНВЕНТАРЬ
          </h3>
          <div className="flex flex-wrap gap-1">
            {agent.inventory.length > 0 ? (
              agent.inventory.map((item: string) => (
                <span key={item} className="pixel-border px-2 py-1 pixel-font-body text-[8px]">
                  {item}
                </span>
              ))
            ) : (
              <span className="text-pixel-muted-foreground pixel-font-body text-[8px]">Пусто</span>
            )}
          </div>
        </section>

        {thoughts.length > 0 && (
          <section>
            <h3 className="pixel-font-display text-[8px] text-pixel-secondary mb-2 uppercase tracking-wider">
              ПОСЛЕДНИЕ МЫСЛИ
            </h3>
            <div className="space-y-1 max-h-32 overflow-y-auto">
              {thoughts.slice(-5).map((thought) => (
                <div
                  key={thought.timestamp + thought.agentId}
                  className="pixel-border p-2 pixel-font-body text-[8px] text-pixel-blue-400"
                >
                  <span className="text-pixel-muted-foreground">[{thought.type}]</span>{" "}
                  {thought.thought}
                </div>
              ))}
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
                .slice(0, 3)
                .map((goal) => (
                  <div
                    key={goal.id}
                    className={cn(
                      "pixel-border p-2 pixel-font-body text-[8px]",
                      goal.status === "active" && "border-pixel-green-500",
                      goal.status === "completed" && "border-pixel-blue-500",
                      goal.status === "failed" && "border-pixel-red-500"
                    )}
                  >
                    <div className="flex justify-between">
                      <span>{goal.description}</span>
                      <span
                        className={cn(
                          "pixel-font-display text-[7px]",
                          goal.status === "active" && "text-pixel-green-400",
                          goal.status === "completed" && "text-pixel-blue-400",
                          goal.status === "failed" && "text-pixel-red-400",
                          goal.status === "pending" && "text-pixel-amber-400"
                        )}
                      >
                        {goal.status.toUpperCase()}
                      </span>
                    </div>
                    <div className="text-pixel-muted-foreground text-[7px] mt-1">
                      Приоритет: {goal.priority}/10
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
