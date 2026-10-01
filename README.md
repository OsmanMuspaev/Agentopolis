# Agentopolis

Веб-симулятор жизни ИИ-агентов. Интерактивная песочница в стиле пиксель-арт / дашборд.

## Стек

**Backend:** FastAPI + WebSockets + LangChain/CrewAI + PostgreSQL + Redis
**Frontend:** React + Phaser.js + Zustand + TanStack Query + Tailwind CSS v4
**Shared:** TypeScript types (Zod schemas) с генерацией Python моделей

## Архитектура

```
Agentopolis/
├── backend/                 # FastAPI приложение
│   ├── app/
│   │   ├── api/            # REST + WebSocket эндпоинты
│   │   ├── core/           # Конфиг, lifespan
│   │   ├── domain/         # Бизнес-логика (agents, world, llm)
│   │   ├── infrastructure/ # Адаптеры (WS manager, persistence)
│   │   └── presentation/   # Pydantic схемы
│   └── tests/
├── frontend/               # React + Phaser приложение
│   ├── src/
│   │   ├── app/           # Providers, routing
│   │   ├── pages/         # Страницы (MapPage)
│   │   ├── widgets/       # Композитные блоки (WorldMap, AgentPanel, ChatInput)
│   │   ├── features/      # Бизнес-фичи (agent-sync)
│   │   ├── entities/      # Domain types
│   │   ├── shared/        # UI kit, lib, config
│   │   └── styles/        # Design tokens (CSS variables)
│   └── public/            # Static assets (tilesets, sprites)
└── shared/types/          # Единый источник типов (Zod -> TS + Python)
```

## Быстрый старт

```bash
# Клонировать и перейти
cd Agentopolis

# Запустить всё через Docker
docker compose up --build

# Или отдельно:

# Backend
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

Открыть: http://localhost:5173

## API

- `GET /health` — health check
- `GET /api/agents` — список агентов
- `GET /api/world/snapshot` — полный снапшот мира
- `WS /ws/connect` — WebSocket для реального времени

## WebSocket протокол

```typescript
// Входящие (сервер -> клиент)
type WSMessage =
  | { type: 'agent:spawn'; payload: Agent }
  | { type: 'agent:move'; payload: { id: string; x: number; y: number } }
  | { type: 'agent:think'; payload: AgentThought }
  | { type: 'world:event'; payload: WorldEvent }
  | { type: 'sync:full'; payload: WorldSnapshot }
  | { type: 'error'; payload: { code: string; message: string } }

// Исходящие (клиент -> сервер)
  | { type: 'user:inject'; payload: { event: string; params?: Record<string, unknown> } }
  | { type: 'sync:request'; payload: { clientId: string } }
```

## Команды для чата

- `В городе дождь` — погода
- `Обнаружен редкий ресурс` — ресурсы
- `Нашествие монстров` — катастрофа
- `Праздник основания города` — фестиваль
- `Торговый караван прибыл` — торговля

## Конвенции

См. [CONVENTIONS.md](CONVENTIONS.md) — единый стиль кода, коммитов, архитектуры.

### Коммиты (Conventional Commits, одна строка)
```
feat(backend): add agent memory persistence
fix(frontend): resolve position desync on reconnect
refactor(shared): unify AgentState schema
```

## Разработка

```bash
# Линтинг
cd backend && ruff check . && black --check .
cd frontend && biome check .

# Типы
cd backend && mypy --strict .
cd frontend && tsc --noEmit

# Тесты
cd backend && pytest
cd frontend && npm test
```