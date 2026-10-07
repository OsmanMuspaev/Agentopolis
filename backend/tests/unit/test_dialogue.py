import random

from app.domain.agents import llm as llm_module
from app.domain.agents.llm import parse_dialogue
from app.domain.agents.service import agent_service
from app.domain.world import tick as tick_module


def test_parse_dialogue_takes_first_two_lines() -> None:
    raw = "Как дела, сосед?\nПока живой, не жалуюсь."
    assert parse_dialogue(raw) == ("Как дела, сосед?", "Пока живой, не жалуюсь.")


def test_parse_dialogue_strips_speaker_prefixes_and_fences() -> None:
    raw = "```\nАльфа: Куда собрался?\nБета: На север, руду искать.\n```"
    assert parse_dialogue(raw) == ("Куда собрался?", "На север, руду искать.")


def test_parse_dialogue_strips_smart_quotes() -> None:
    raw = '«Здравствуй, как дела?»\n"Привет, всё хорошо."'
    assert parse_dialogue(raw) == ("Здравствуй, как дела?", "Привет, всё хорошо.")


def test_parse_dialogue_rejects_single_line() -> None:
    assert parse_dialogue("Просто одна строка") is None
    assert parse_dialogue("") is None


def _reset_dialogue_state() -> None:
    tick_module._pair_cooldown.clear()
    tick_module._dialogue_tick_counter = 0
    for index, agent in enumerate(agent_service.get_all_agents()):
        agent.position_x = 10 + index * 6
        agent.position_y = 10


async def test_adjacent_agents_exchange_dialogue_with_template_fallback() -> None:
    _reset_dialogue_state()
    agents = agent_service.get_all_agents()
    first, second = agents[0], agents[1]
    first.position_x, first.position_y = 60, 60
    second.position_x, second.position_y = 61, 60

    original_dialogue = llm_module.llm_client.dialogue

    async def dead_dialogue(context: str) -> tuple[str, str] | None:
        return None

    broadcasts: list[tuple[str, dict[str, object]]] = []

    async def capture(msg_type: str, payload: dict[str, object]) -> None:
        broadcasts.append((msg_type, payload))

    llm_module.llm_client.dialogue = dead_dialogue  # type: ignore[method-assign]
    original_broadcast = tick_module._broadcast
    tick_module._broadcast = capture
    try:
        exchanged = await tick_module._maybe_dialogue(random.Random(3))
    finally:
        llm_module.llm_client.dialogue = original_dialogue  # type: ignore[method-assign]
        tick_module._broadcast = original_broadcast

    assert exchanged is True
    first_thoughts = agent_service.get_agent_thoughts(first.id, limit=50)
    second_thoughts = agent_service.get_agent_thoughts(second.id, limit=50)
    assert first_thoughts[-1].thought_type == "dialogue"
    assert second_thoughts[-1].thought_type == "dialogue"

    # each line is announced as agent:speak for map bubbles
    speaks = [payload for kind, payload in broadcasts if kind == "agent:speak"]
    assert len(speaks) == 2
    assert speaks[0] == {
        "from": str(first.id),
        "to": str(second.id),
        "text": first_thoughts[-1].thought,
    }
    assert speaks[1] == {
        "from": str(second.id),
        "to": str(first.id),
        "text": second_thoughts[-1].thought,
    }

    # same pair within the cooldown window: no second exchange
    assert await tick_module._maybe_dialogue(random.Random(4)) is False


async def test_distant_agents_do_not_dialogue() -> None:
    _reset_dialogue_state()
    assert await tick_module._maybe_dialogue(random.Random(5)) is False
