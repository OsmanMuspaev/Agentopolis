**English** · [Русский](README.ru.md)

# Agentopolis

Web-based AI agent life simulator — an interactive pixel-art sandbox and live dashboard where autonomous agents explore a procedural world, form thoughts and goals, interact with each other, and react to user-injected events.

## Tech Stack

- **Backend:** Python, FastAPI, WebSockets, SQLAlchemy (SQLite / PostgreSQL), Redis, OpenAI-compatible local LLM API (Ollama)
- **Frontend:** React, TypeScript, Phaser.js, Zustand, TanStack Query, Tailwind CSS v4
- **Shared:** Single source of truth for schemas (Zod → TypeScript + Python models)

## Architecture

```text
Agentopolis/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/            # REST + WebSocket endpoints
│   │   ├── core/           # Config, lifespan
│   │   ├── domain/         # Business logic (agents, world, llm)
│   │   ├── infrastructure/ # Adapters (WS manager, persistence)
│   │   └── presentation/   # Pydantic schemas
│   └── tests/
├── frontend/               # React + Phaser.js application
│   ├── src/
│   │   ├── app/            # Providers, routing
│   │   ├── pages/          # Pages (MapPage)
│   │   ├── widgets/        # Composite blocks (WorldMap, AgentPanel, ChatInput)
│   │   ├── features/       # Business features (agent-sync)
│   │   ├── entities/       # Domain types
│   │   ├── shared/         # UI kit, lib, config
│   │   └── styles/         # Design tokens (CSS variables)
│   └── public/             # Static assets (tilesets, sprites)
└── shared/types/           # Shared schemas (Zod -> TS + Python)
```

## Quick Start

```bash
# Run everything with Docker
docker compose up --build
```

Or run services separately:

```bash
# Backend
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

Open: http://localhost:5173

Optional local LLM for agent thoughts, goals, and dialogues (falls back to templates automatically if unavailable):

```bash
ollama pull qwen2.5:1.5b
```

## API Overview

- `GET /health` — health check
- `GET /api/agents/` — list agents
- `POST /api/agents/` · `GET/PATCH/DELETE /api/agents/{id}` — agent CRUD
- `GET /api/agents/{id}/thoughts` · `GET /api/agents/{id}/goals` — agent thoughts and goals
- `GET /api/world/snapshot` — full world snapshot (agents, events, buildings, map)
- `GET /api/world/events?limit=20` — event feed
- `GET /api/world/chunks/{x}/{y}` — map chunk
- `POST /api/world/inject?event=...` — inject a world event
- `WS /ws/connect` — real-time WebSocket stream

## Current Status

Implemented:
- Procedural 100×100 world generation (biomes, lakes, bay, chunks, buildings, city layout).
- 5 autonomous agents with energy, wandering, thoughts, goals, memory, and inventory.
- Real-time WebSocket protocol (`sync:full`, `agent:spawn/move/think/goal`, `world:event`, `user:inject`).
- Interactive Phaser map with animated water, shadows, speech bubbles, agent inspector, and event/dialogue feed.
- Local procedural asset generation (`tools/generate_assets.py`, Pillow) — no external API keys required.
- Local LLM integration via OpenAI-compatible Ollama API with automatic circuit-breaker fallback to templates.
- State persistence via SQLAlchemy (SQLite by default; switchable to PostgreSQL via `DATABASE_URL`).

## Development & Tests

```bash
# Backend
cd backend
.venv/bin/ruff check .
.venv/bin/black --check .
.venv/bin/mypy --strict .
.venv/bin/python -m pytest tests -q

# Frontend
cd frontend
npm run lint            # biome check .
npx tsc --noEmit        # typecheck
npm test                # vitest (unit)
npm run e2e             # playwright (e2e)
```

See [CONVENTIONS.md](CONVENTIONS.md) for coding and commit conventions.

## License

[MIT](LICENSE)
