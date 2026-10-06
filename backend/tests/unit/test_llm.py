import random
import time

import httpx

from app.domain.agents.llm import LLMClient, parse_goal
from app.domain.agents.llm import llm_client as shared_llm_client

CONTEXT = "Ты Дельта в Агентополисе. Энергия 3/10."


def _client(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler, base_url="http://llm.test/v1")


def _transport(handler: object) -> httpx.MockTransport:
    return httpx.MockTransport(handler)  # type: ignore[arg-type]


def _ok_response(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_parse_goal_extracts_title_and_kind() -> None:
    assert parse_goal('{"title": "Отдохнуть", "kind": "rest"}') == ("Отдохнуть", "rest")


def test_parse_goal_finds_json_inside_fences_and_text() -> None:
    raw = 'Вот ответ:\n```json\n{"title": "Ковать", "kind": "work"}\n```'
    assert parse_goal(raw) == ("Ковать", "work")


def test_parse_goal_repairs_multi_kind_value() -> None:
    assert parse_goal('{"title": "Лавка", "kind": "rest|social"}') == ("Лавка", "rest")


def test_parse_goal_rejects_garbage_and_unknown_kind() -> None:
    assert parse_goal("просто текст без json") is None
    assert parse_goal('{"title": "Цель", "kind": "dance"}') is None
    assert parse_goal('{"kind": "rest"}') is None
    assert parse_goal('{"title": "", "kind": "rest"}') is None


async def test_thought_returns_text_on_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        return _ok_response("Пора двигаться.")

    client = LLMClient(client=_client(_transport(handler)))
    assert await client.thought(CONTEXT) == "Пора двигаться."


async def test_goal_parses_model_answer() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _ok_response('{"title": "Поспать", "kind": "rest"}')

    client = LLMClient(client=_client(_transport(handler)))
    assert await client.goal(CONTEXT) == ("Поспать", "rest")


async def test_circuit_breaker_opens_after_three_failures() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    client = LLMClient(client=_client(_transport(handler)))
    for _ in range(3):
        assert await client.thought(CONTEXT) is None
    assert client.available is False
    # open breaker short-circuits further calls without touching the transport
    assert await client.thought(CONTEXT) is None


async def test_available_false_makes_no_model_calls() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _ok_response("x")

    client = LLMClient(client=_client(_transport(handler)))
    client._disabled_until = time.monotonic() + 60  # noqa: SLF001 - test seam
    assert client.available is False
    assert await client.thought(CONTEXT) is None
    assert calls == 0


async def test_malformed_response_counts_as_failure() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    client = LLMClient(client=_client(_transport(handler)))
    assert await client.thought(CONTEXT) is None
    assert client._failures == 1  # noqa: SLF001 - test seam


async def test_tick_keeps_running_when_llm_unreachable() -> None:
    from app.domain.world.tick import tick

    original_thought = shared_llm_client.thought
    original_goal = shared_llm_client.goal

    async def dead_thought(context: str) -> str | None:
        return None

    async def dead_goal(context: str) -> tuple[str, str] | None:
        return None

    shared_llm_client.thought = dead_thought  # type: ignore[method-assign]
    shared_llm_client.goal = dead_goal  # type: ignore[method-assign]
    try:
        await tick(random.Random(1))
    finally:
        shared_llm_client.thought = original_thought  # type: ignore[method-assign]
        shared_llm_client.goal = original_goal  # type: ignore[method-assign]
