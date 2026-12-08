[English](README.md) · **Русский**

# Agentopolis

Веб-симулятор жизни ИИ-агентов — интерактивная песочница в стиле пиксель-арт и живой дашборд, где автономные агенты исследуют процедурный мир, формируют мысли и цели, общаются друг с другом и реагируют на события из чата.

## Стек

- **Backend:** Python, FastAPI, WebSockets, SQLAlchemy (SQLite / PostgreSQL), Redis, OpenAI-совместимый API локальных LLM (Ollama)
- **Frontend:** React, TypeScript, Phaser.js, Zustand, TanStack Query, Tailwind CSS v4
- **Shared:** Единый источник типов (Zod → TypeScript + Python-модели)

## Архитектура

```text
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
│   │   ├── app/            # Providers, routing
│   │   ├── pages/          # Страницы (MapPage)
│   │   ├── widgets/        # Композитные блоки (WorldMap, AgentPanel, ChatInput)
│   │   ├── features/       # Бизнес-фичи (agent-sync)
│   │   ├── entities/       # Domain types
│   │   ├── shared/         # UI kit, lib, config
│   │   └── styles/         # Design tokens (CSS variables)
│   └── public/             # Статические ассеты (tilesets, sprites)
└── shared/types/           # Единый источник типов (Zod -> TS + Python)
```

## Быстрый старт

```bash
# Запустить всё через Docker
docker compose up --build
```

Или отдельно:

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

Открыть: http://localhost:5173

Локальная LLM для мыслей, целей и диалогов (опционально; при недоступности автоматически работают шаблоны):

```bash
ollama pull qwen2.5:1.5b
```

## API

- `GET /health` — health check
- `GET /api/agents/` — список агентов
- `POST /api/agents/` · `GET/PATCH/DELETE /api/agents/{id}` — CRUD агентов
- `GET /api/agents/{id}/thoughts` · `GET /api/agents/{id}/goals` — мысли и цели
- `GET /api/world/snapshot` — полный снапшот мира (агенты, события, здания, карта)
- `GET /api/world/events?limit=20` — лента событий
- `GET /api/world/chunks/{x}/{y}` — чанк карты
- `POST /api/world/inject?event=...` — внедрить событие
- `WS /ws/connect` — WebSocket для реального времени

## Текущее состояние

Реализовано:
- Процедурная генерация мира 100×100 (биомы, озёра и залив, чанки, здания, планировка города).
- 5 автономных агентов: перемещение, энергия, мысли, цели, память (`memory`) и инвентарь (`inventory`).
- WebSocket-протокол: `sync:full`, `agent:spawn/move/think/goal`, `world:event`, `user:inject`.
- Интерактивная карта на Phaser (анимация воды, тени, пузыри реплик), панель агента, лента событий и диалогов, внедрение событий из чата.
- Локальная генерация ассетов (`tools/generate_assets.py`, Pillow) без внешних API-ключей.
- LLM-агенты через OpenAI-совместимый API Ollama (`LLM_*` в `.env`) с автоматическим откатом на шаблоны (circuit breaker).
- Персистентность состояния через SQLAlchemy (SQLite по умолчанию; для PostgreSQL достаточно указать `DATABASE_URL`).

## Разработка и тесты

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
npx tsc --noEmit        # типы
npm test                # vitest (unit)
npm run e2e             # playwright (e2e)
```

Конвенции кода и коммитов см. в [CONVENTIONS.md](CONVENTIONS.md).

## Лицензия

[MIT](LICENSE)
