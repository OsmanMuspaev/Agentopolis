import { cn } from "@/lib/utils";
import { type FormEvent, useRef, useState } from "react";

interface ChatInputProps {
  onInjectEvent: (event: string, params?: Record<string, unknown>) => void;
  className?: string;
}

const exampleEvents = [
  "В городе начался дождь",
  "Обнаружен редкий ресурс",
  "Прорыв в лаборатории",
  "Праздник основания города",
  "Нашествие монстров",
  "Торговый караван прибыл",
];

export function ChatInput({ onInjectEvent, className }: ChatInputProps) {
  const [input, setInput] = useState("");
  const [showExamples, setShowExamples] = useState(false);
  const [history, setHistory] = useState<string[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const { event, params } = parseEvent(input);
    onInjectEvent(event, params);
    setHistory((prev) => [input, ...prev].slice(0, 20));
    setInput("");
    setShowExamples(false);
    inputRef.current?.focus();
  };

  const parseEvent = (text: string) => {
    const lower = text.toLowerCase();
    let event = "custom";
    const params: Record<string, unknown> = { raw: text };

    if (lower.includes("дожд") || lower.includes("rain")) {
      event = "weather";
      params.type = "rain";
      params.severity = lower.includes("сильный") ? 8 : 5;
    } else if (lower.includes("ресурс") || lower.includes("resource")) {
      event = "resource";
      params.type = "rare";
    } else if (lower.includes("праздник") || lower.includes("festival")) {
      event = "festival";
    } else if (lower.includes("монстр") || lower.includes("monster")) {
      event = "disaster";
      params.type = "monster_invasion";
      params.severity = 9;
    } else if (lower.includes("караван") || lower.includes("caravan")) {
      event = "resource";
      params.type = "trade";
    } else if (lower.includes("лаборатор") || lower.includes("lab")) {
      event = "custom";
      params.type = "breakthrough";
    }

    return { event, params };
  };

  const handleExampleClick = (example: string) => {
    setInput(example);
    inputRef.current?.focus();
  };

  return (
    <div className={cn("chat-input pixel-border pixel-font-body", className)}>
      <div className="p-3 border-b border-pixel-border">
        <div className="flex items-center gap-2 mb-2">
          <span className="pixel-font-display text-[8px] text-pixel-secondary">{"КОМАНДА >"}</span>
          <form onSubmit={handleSubmit} className="flex-1">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onFocus={() => setShowExamples(true)}
              onBlur={() => setTimeout(() => setShowExamples(false), 200)}
              placeholder="Введите событие (например: 'В городе дождь')..."
              className="w-full bg-transparent border-none outline-none pixel-font-body text-sm text-pixel-white placeholder-pixel-muted-foreground"
              autoComplete="off"
              spellCheck={false}
            />
          </form>
        </div>

        {showExamples && input.length < 3 && (
          <div className="flex flex-wrap gap-1">
            {exampleEvents.map((ex) => (
              <button
                key={ex}
                type="button"
                onClick={() => handleExampleClick(ex)}
                className="pixel-border px-2 py-1 pixel-font-body text-[7px] text-pixel-muted-foreground hover:text-pixel-white hover:border-pixel-secondary transition-colors"
              >
                {ex}
              </button>
            ))}
          </div>
        )}
      </div>

      {history.length > 0 && (
        <div className="p-3 max-h-40 overflow-y-auto pixel-font-body text-[8px]">
          <div className="text-pixel-secondary mb-1">ИСТОРИЯ:</div>
          {history.map((cmd) => (
            <div key={cmd} className="text-pixel-green-400 mb-1">
              <span className="text-pixel-muted-foreground">{" > "}</span>
              {cmd}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
