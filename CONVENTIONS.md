# Agentopolis — Conventions & Style Guide

> **Single source of truth** для кодстайла, коммитов, архитектуры. Никаких исключений.

---

## 1. Git — Conventional Commits (strict)

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types (только эти)
| Type | When |
|------|------|
| `feat` | Новая фича для пользователя |
| `fix` | Багфикс |
| `refactor` | Рефакторинг без изменения поведения |
| `perf` | Оптимизация производительности |
| `style` | Форматирование, отсутствующие точки с запятой и т.д. |
| `docs` | Только документация |
| `test` | Добавление/исправление тестов |
| `chore` | CI, депы, обновление депенденси, tooling |
| `build` | Сборка, бандлеры, зависимости сборки |

### Scope (обязателен)
```
backend    # FastAPI, WebSockets, LLM-интеграция
frontend   # Canvas/Phaser, UI, WebSocket-клиент
shared     # Общие типы, схемы, утилиты
infra      # Docker, CI/CD, конфиги
docs       # Документация
```

### Примеры
```
feat(backend): add agent memory persistence with Redis
fix(frontend): resolve agent position desync on reconnect
refactor(shared): unify AgentState schema across WS/REST
perf(backend): batch WebSocket broadcasts for 100+ agents
chore(infra): add docker-compose for local dev stack
```

### Правила
- Subject ≤ 72 chars, imperative mood ("add" not "added")
- **No body, no footer** — one line only
- One commit = one logical change

---

## 2. Python (FastAPI Backend) — Ruff + Black

```toml
# pyproject.toml (enforced)
[tool.ruff]
line-length = 100
target-version = "py311"
select = ["E", "F", "I", "UP", "B", "C4", "SIM", "TCH", "PTH", "ERA", "RET"]
ignore = ["E501", "B008"]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
skip-magic-trailing-comma = false

[tool.black]
line-length = 100
```

### Comments — Minimal & Purposeful
- **Only** at: module docstring, public class docstring, complex algorithm explanation, non-obvious business rule
- Style: imperative, present tense ("Handle agent spawn" not "Handles...")
- No inline comments for obvious code
- English only

### Naming
| Entity | Convention | Example |
|--------|------------|---------|
| Modules/packages | `snake_case` | `agent_memory.py` |
| Classes | `PascalCase` | `AgentOrchestrator` |
| Functions/variables | `snake_case` | `get_agent_thoughts()` |
| Constants | `UPPER_SNAKE` | `MAX_AGENTS_PER_CHUNK` |
| Type vars | `PascalCase` + `_T` | `AgentState_T` |
| Private | `_leading_underscore` | `_internal_cache` |

### Архитектура (Layered)
```
backend/
├── app/
│   ├── api/           # FastAPI routers (thin)
│   ├── core/          # Config, security, lifespan
│   ├── domain/        # Pure business logic (no FastAPI deps)
│   │   ├── agents/    # Agent, Memory, Personality, Goals
│   │   ├── world/     # Map, Chunk, Building, EventSystem
│   │   └── llm/       # LangChain/CrewAI wrappers, prompts
│   ├── infrastructure/# External adapters (Redis, WS, DB)
│   │   ├── persistence/
│   │   ├── websocket/
│   │   └── llm/
│   └── presentation/  # Pydantic schemas, WS message types
├── tests/
│   ├── unit/          # Domain logic only
│   ├── integration/   # API + WS + LLM mocks
│   └── e2e/           # Full scenarios
└── scripts/           # Dev tooling (seed, migrate, bench)
```

### Типизация — **Strict**
- `mypy --strict` в CI
- Все public функции: полные аннотации
- `TypedDict` для WS сообщений, `pydantic.BaseModel` для REST
- `Protocol` для LLM-провайдеров (swap без переписывания домена)

---

## 3. TypeScript (Frontend) — Biome + TypeScript Strict

```json
// biome.json
{
  "formatter": { "indentStyle": "space", "lineWidth": 100 },
  "linter": { "enabled": true, "rules": { "recommended": true } },
  "javascript": { "formatter": { "quoteStyle": "double" } }
}
```

```json
// tsconfig.json (strict)
{ "compilerOptions": { "strict": true, "noUncheckedIndexedAccess": true, "exactOptionalPropertyTypes": true } }
```

### Comments — Minimal & Purposeful
- **Only** at: file header (complex widgets), public API exports, non-obvious Phaser lifecycle hooks, WebSocket message handlers
- Style: imperative, present tense ("Sync agent position" not "Syncs...")
- No JSDoc for obvious props
- English only

### Naming
| Entity | Convention |
|--------|------------|
| Files (components) | `PascalCase.tsx` — `AgentCard.tsx` |
| Files (utils/hooks) | `camelCase.ts` — `useAgentSync.ts` |
| Components/Classes | `PascalCase` |
| Functions/variables | `camelCase` |
| Types/Interfaces | `PascalCase` (no `I` prefix) |
| Constants | `UPPER_SNAKE` |
| CSS Modules | `kebab-case.module.css` |

### Clean Code Principles
- Functions ≤ 20 lines, single responsibility
- No magic numbers — constants in `shared/config`
- Early returns, avoid nesting > 2 levels
- Dependency inversion — domain depends on protocols, not implementations
- Pure functions in domain, side effects at boundaries (infra)

### Architecture (Feature-Sliced Design lite)
```
frontend/
├── src/
│   ├── app/                 # Providers, router, entry
│   ├── pages/               # Route-level (MapPage, AgentDetailPage)
│   ├── widgets/             # Композитные блоки (WorldMap, AgentPanel, ChatInput)
│   ├── features/            # Бизнес-фичи (agent-sync, event-injection, quest-tracker)
│   │   └── agent-sync/
│   │       ├── api/         # WS hooks, REST calls
│   │       ├── model/       # State (zustand/jotai), types
│   │       └── ui/          # Компоненты фичи
│   ├── entities/            # Domain types (Agent, WorldEvent, Quest)
│   ├── shared/              # UI kit, lib, config, hooks
│   └── styles/              # Global CSS, tokens, reset
├── public/                  # Static assets (tilesets, fonts)
└── tests/                   # Vitest + Playwright
```

### Phaser/Canvas правила
- Один `Phaser.Game` инстанс — в `WorldMap` widget
- Агенты = `Phaser.GameObjects.Sprite` + `AgentData` component
- Render system отделен от Game Logic (ECS-like)
- WebSocket messages → Zustand store → Phaser sync (один путь данных)

---

## 4. Shared Types (Backend ↔ Frontend)

`shared/types/` — **единственный источник правды** для WS сообщений.

```
shared/
├── types/
│   ├── agent.ts          # Agent, AgentThought, AgentGoal
│   ├── world.ts          # WorldEvent, MapChunk, Building
│   ├── websocket.ts      # WSMessage<Type, Payload>, enums
│   └── api.ts            # REST DTOs
└── package.json          # "exports" для npm/workspace
```

- Генерируется **только** из TypeScript
- Python читает через `pydantic` модели, сгенерированные `datamodel-code-generator` из JSON Schema
- CI проверяет синхронизацию схем

---

## 5. WebSocket Protocol

```typescript
// Все сообщения — дискриминированные юнионы
type WSMessage =
  | { type: 'agent:spawn'; payload: Agent }
  | { type: 'agent:move'; payload: { id: string; x: number; y: number } }
  | { type: 'agent:think'; payload: { id: string; thought: string } }
  | { type: 'agent:speak'; payload: { from: string; to: string; text: string } }
  | { type: 'world:event'; payload: WorldEvent }
  | { type: 'user:inject'; payload: { event: string; params?: Record<string, unknown> } }
  | { type: 'sync:full'; payload: WorldSnapshot }
  | { type: 'error'; payload: { code: string; message: string } };
```

- Клиент **ничего не шлёт** кроме `user:inject` и `sync:request`
- Сервер — единственный источник авторитетного состояния
- Дедупликация по `messageId` (UUID v7)

---

## 6. LLM Integration (LangChain/CrewAI)

- **Prompts** — только в `backend/app/domain/llm/prompts/` как `.jinja` или `.txt`
- **Chains/Agents** — обёрнуты в `Protocol` интерфейсы
- **Temperature/params** — в config, не в коде
- **Streaming** — через WebSocket `agent:think:stream` чанки
- **Observability** — каждый LLM вызов логируется с `trace_id`

---

## 7. Testing Standards

| Layer | Tool | Coverage Target |
|-------|------|-----------------|
| Unit (domain) | pytest / vitest | ≥ 90% |
| Integration (API+WS) | pytest-asyncio / MSW | ≥ 70% |
| E2E (critical paths) | Playwright | 10+ scenarios |
| Contract (WS schemas) | schemathesis / zod | 100% |

- `backend/tests/unit` — **ни одного** внешнего вызова (моки только на границах)
- `frontend/tests` — Vitest для логики, Playwright для визуальных регрессов

---

## 8. Documentation

- `README.md` — quickstart, архитектура (Mermaid), ссылки
- `ARCHITECTURE.md` — ADR записи для ключевых решений
- `API.md` — OpenAPI (auto) + WS протокол (ручной)
- Docstrings: Google style (Python), JSDoc (TS) — **только public API**

---

## 9. CI Pipeline (GitHub Actions)

```yaml
# .github/workflows/ci.yml
jobs:
  lint:
    - ruff check . && black --check .
    - biome check .
    - tsc --noEmit
  typecheck:
    - mypy --strict backend/
  test:
    - pytest --cov=backend --cov-fail-under=90
    - vitest run --coverage
  contract:
    - schemathesis run --checks=all http://localhost:8000/openapi.json
  e2e:
    - playwright test
```

**Merge только после зелёного CI.** Нет `skip-ci`.

---

## 10. Local Dev Workflow

```bash
# One command start
docker compose up --build  # postgres, redis, backend, frontend

# Или по отдельности
cd backend && uv run uvicorn app.main:app --reload
cd frontend && npm run dev
```

- Pre-commit: `ruff`, `biome`, `tsc --noEmit` (husky)
- Branch naming: `<type>/<scope>-<short-desc>` → `feat/backend-agent-memory`
- PR title = будущий commit subject (Conventional Commits)

---

## 11. Non-Negotiables

1. **Никаких `any` / `Any`** — только конкретные типы или `unknown`
2. **Никаких `print` / `console.log`** в прод-коде — только `structlog` / `pino`
3. **Никаких магических чисел** — только именованные константы в `config`
4. **Никаких inline стилей** в React — только CSS Modules / Tailwind (если подключён)
5. **Никаких прямых импортов** через `../..` — только через `@/` aliases
6. **Каждая новая сущность** — начинается с типов в `shared/types/`

---

> **Этот файл — закон. Любое отклонение = блокер в PR.**