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

Локальная LLM для мыслей и целей (опционально; без неё работают шаблоны):

```bash
ollama pull qwen2.5:1.5b   # уже скачана в этой среде
```

## API

- `GET /health` — health check
- `GET /api/agents/` — список агентов (общий camelCase-формат)
- `POST /api/agents/` · `GET/PATCH/DELETE /api/agents/{id}` — CRUD агентов
- `GET /api/agents/{id}/thoughts` · `GET /api/agents/{id}/goals` — мысли и квесты
- `GET /api/world/snapshot` — полный снапшот мира (агенты, события, здания, карта)
- `GET /api/world/events?limit=20` — лента событий
- `GET /api/world/chunks/{x}/{y}` — чанк карты
- `POST /api/world/inject?event=...` — внедрить событие (ответ в формате `WorldEventSchema`)
- `WS /ws/connect` — WebSocket для реального времени

## Текущее состояние

Работает:

- Процедурная генерация мира 100×100 (биомы, озёра и залив у города, чанки,
  здания; планировка города с площадью, дорогами и кварталами рисуется на клиенте)
- 5 агентов: блуждают, устают/восстанавливают энергию, думают, ставят цели,
  запоминают события и находки (`memory`), собирают инвентарь (`inventory`)
- WebSocket-протокол: `sync:full`, `agent:spawn/move/think/goal`, `world:event`, `user:inject`
- UI: карта (Phaser) с пляжами, мелководьем, анимацией воды и тенями, панель агента,
  объединённая лента событий и диалогов, реплики агентов всплывают пузырями над
  ними, внедрение событий из чата
- Ассеты генерируются локально (`tools/generate_assets.py`, Pillow) — без API-ключей
- LLM-агенты: мысли, цели и диалоги соседних агентов через OpenAI-совместимый
  API локальной модели (Ollama, `qwen2.5:1.5b`, настройки `LLM_*` в `.env`);
  при недоступности эндпоинта — автоматический откат на шаблоны (circuit breaker)
- Персистентность: снапшот состояния (агенты, мысли, цели, события) в SQLite
  через SQLAlchemy (`backend/data/agentopolis.db`, сохранение каждые 5 тиков
  и на остановке) — состояние переживает рестарт; сама карта восстанавливается
  из детерминированных сидов. Для PostgreSQL достаточно поменять `DATABASE_URL`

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
# Backend (venv: uv sync --extra dev)
cd backend
.venv/bin/ruff check .
.venv/bin/black --check .
.venv/bin/mypy --strict .
.venv/bin/python -m pytest tests -q

# Frontend
cd frontend
npm run lint            # biome check .
npx tsc --noEmit        # типы
npm test                # vitest (unit)
npm run e2e             # playwright (e2e, нужен запущенный dev-сервер)
npm run build           # production build
node scripts/screenshot.mjs http://localhost:5173 /tmp/shot.png 7000   # скриншот карты + лог консоли
```

Тесты: 25 backend (unit + integration, включая WebSocket), 13 frontend unit, 3 e2e.