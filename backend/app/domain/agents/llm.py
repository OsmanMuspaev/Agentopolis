"""Best-effort local LLM (OpenAI-compatible, e.g. Ollama) for thoughts and goals.

Every call is optional: on any failure the client returns None and callers fall
back to template phrases, so the simulation never depends on the model being
reachable. A circuit breaker stops hammering a dead endpoint.
"""

import json
import re
import time
from typing import Final

import httpx

from app.core.config import get_settings

GOAL_KINDS: Final = ("rest", "work", "social", "explore")

THOUGHT_SYSTEM: Final = (
    "Ты — житель города Агентополис. Отвечай одной короткой мыслью на русском, "
    "до 15 слов, без кавычек и без пояснений.\n"
    "Примеры:\n"
    "Энергия 3/10, дождь, у лавки → Сижу под навесом и жду, пока дождь утихнет.\n"
    "Энергия 9/10, лес → В лесу тихо, самое время собрать ветки для костра.\n"
    "Цель: разведать север → К северу меня тянет, там ещё никто не был."
)

GOAL_SYSTEM: Final = (
    "Ты — планировщик целей жителей Агентополиса. Ответь ТОЛЬКО валидным JSON:\n"
    '{"title": "...", "kind": "rest|work|social|explore"}\n'
    "title — на русском, до 6 слов, по ситуации; kind — ровно одно слово из списка.\n"
    "Примеры:\n"
    'Энергия 2/10, дождь → {"title": "Отдохнуть в таверне", "kind": "rest"}\n'
    'Энергия 9/10, навык кузнец → {"title": "Ковать в мастерской", "kind": "work"}'
)

DIALOGUE_SYSTEM: Final = (
    "Ты пишешь короткий диалог двух жителей города Агентополиса.\n"
    "Пример формата:\nКак дела, сосед?\nСпешу — на севере руду нашли.\n"
    "Ответь так же: РОВНО ДВЕ СТРОКИ — первая реплика первого собеседника, "
    "вторая ответ второго. Каждая строка с новой строки, до 10 слов, по-русски, "
    "без нумерации, имён и кавычек. Ровно две строки."
)

_BREAKER_FAILURES: Final = 3
_BREAKER_COOLDOWN: Final = 120.0
_MAX_THOUGHT_CHARS: Final = 200


def _repair_kind(kind: str) -> str | None:
    token = kind.strip().lower()
    if token in GOAL_KINDS:
        return token
    for part in re.split(r"[^a-z]+", token):
        if part in GOAL_KINDS:
            return part
    return None


def parse_goal(text: str) -> tuple[str, str] | None:
    """Extract (title, kind) from a model answer, repairing common defects."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match is None:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    title = data.get("title")
    kind = data.get("kind")
    if not isinstance(title, str) or not title.strip():
        return None
    if not isinstance(kind, str):
        return None
    repaired = _repair_kind(kind)
    if repaired is None:
        return None
    return title.strip()[:80], repaired


_QUOTE_CHARS = "\"'«»“”„‘’`"


def parse_dialogue(raw: str) -> tuple[str, str] | None:
    """Split a model answer into (first line, second line), tolerating noise."""
    lines: list[str] = []
    for line in raw.splitlines():
        text = line.strip().strip(_QUOTE_CHARS)
        if not text:
            continue
        if ":" in text:
            prefix, rest = text.split(":", 1)
            if prefix and " " not in prefix and rest.strip():
                text = rest.strip().strip(_QUOTE_CHARS)
        # skip fences and other marker-only lines ("```", "---", ...)
        if not any(char.isalnum() for char in text):
            continue
        lines.append(text[:120])
    if len(lines) >= 2:
        return lines[0], lines[1]
    return None


class LLMClient:
    """Chat client with a failure circuit breaker; every answer is optional."""

    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client
        self._failures = 0
        self._disabled_until = 0.0

    @property
    def available(self) -> bool:
        return get_settings().llm_enabled and time.monotonic() >= self._disabled_until

    async def thought(self, context: str) -> str | None:
        raw = await self._chat(THOUGHT_SYSTEM, context)
        if raw is None:
            return None
        text = raw.strip().strip('"')
        if not text or len(text) > _MAX_THOUGHT_CHARS:
            return None
        return text

    async def goal(self, context: str) -> tuple[str, str] | None:
        raw = await self._chat(GOAL_SYSTEM, context, temperature=0.3)
        if raw is None:
            return None
        return parse_goal(raw)

    async def dialogue(self, context: str) -> tuple[str, str] | None:
        last_raw = ""
        for attempt in range(2):
            raw = await self._chat(
                DIALOGUE_SYSTEM,
                context,
                temperature=0.5 if attempt == 0 else 0.2,
                max_tokens=120,
            )
            if raw is None:
                return None
            last_raw = raw
            parsed = parse_dialogue(raw)
            if parsed is not None:
                return parsed
        print(f"[llm] dialogue unparsed after retry: {last_raw!r}")
        return None

    async def _chat(
        self,
        system: str,
        user: str,
        temperature: float | None = None,
        max_tokens: int = 80,
    ) -> str | None:
        if not self.available:
            return None
        settings = get_settings()
        client = self._get_client()
        try:
            response = await client.post(
                "/chat/completions",
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "temperature": (
                        settings.llm_temperature if temperature is None else temperature
                    ),
                    "max_tokens": max_tokens,
                    "stream": False,
                },
            )
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            print(f"[llm] chat error: {type(exc).__name__}: {exc}")
            self._register_failure()
            return None
        if not isinstance(content, str) or not content.strip():
            self._register_failure()
            return None
        self._failures = 0
        return content

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            settings = get_settings()
            self._client = httpx.AsyncClient(
                base_url=settings.llm_base_url,
                timeout=settings.llm_timeout,
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            )
        return self._client

    def _register_failure(self) -> None:
        self._failures += 1
        if self._failures >= _BREAKER_FAILURES:
            self._failures = 0
            self._disabled_until = time.monotonic() + _BREAKER_COOLDOWN
            print(f"[llm] unreachable, falling back to templates for " f"{_BREAKER_COOLDOWN:.0f}s")

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


llm_client = LLMClient()
