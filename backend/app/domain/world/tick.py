"""World simulation tick: agents wander, think and react to the biome."""

import asyncio
import random
import uuid
from typing import TYPE_CHECKING, Any

from app.core.config import get_settings
from app.domain.agents.llm import llm_client
from app.domain.agents.service import agent_service
from app.domain.world.models import BiomeType
from app.domain.world.service import world_service
from app.infrastructure.persistence import persistence
from app.infrastructure.websocket.manager import connection_manager

if TYPE_CHECKING:
    from app.domain.agents.models import Agent

BIOME_LABELS = {
    BiomeType.PLAINS: "равнины",
    BiomeType.FOREST: "лес",
    BiomeType.MOUNTAIN: "предгорья",
    BiomeType.WATER: "берег",
    BiomeType.DESERT: "пустыня",
    BiomeType.CITY: "город",
}

BIOME_NAMES = {
    BiomeType.PLAINS: "равнинах",
    BiomeType.FOREST: "лесу",
    BiomeType.MOUNTAIN: "предгорьях",
    BiomeType.WATER: "берегу",
    BiomeType.DESERT: "пустыне",
    BiomeType.CITY: "городе",
}

OBSERVATIONS = [
    "Оглядываюсь, тут спокойно.",
    "Слышу странный шум за холмом.",
    "Свет садится, пора двигаться.",
    "Вижу следы других агентов.",
    "Пахнет дымом — где-то горит костёр.",
    "Проверяю запасы.",
]

PLANS = [
    "Нужно найти место для лагеря.",
    "Собираюсь к разведке севера.",
    "План: добраться до города.",
    "Стоит построить что-нибудь полезное.",
    "Иду за ресурсами, пока есть энергия.",
]

REFLECTIONS = [
    "Думаю, это была хорошая идея.",
    "Устал, но не останавливаюсь.",
    "Это место мне нравится.",
    "Надо быть осторожнее.",
]

GOAL_HINTS = [
    "Исследовать окрестности",
    "Найти ресурсы",
    "Вернуться в город",
    "Построить укрытие",
    "Поговорить с соседями",
]

DIALOGUE_TEMPLATES = [
    ("Как дела, сосед?", "Пока живой, не жалуюсь."),
    ("Куда направился?", "К северу — говорят, руду нашли."),
    ("Заходил к лавке?", "Как раз пироги привезли, успей."),
    ("Дождь ещё долго?", "Похоже, до вечера не отстанет."),
    ("Видел мою новую постройку?", "Видел — стоит крепко, так держать."),
    ("Не скучно тебе?", "Тут всегда кто-нибудь на пути попадётся."),
    ("Слышал про праздник?", "Готовятся, говорят, будет весело."),
    ("Куда бы нам отправиться?", "Давай на север, там ещё никто не был."),
]

DIALOGUE_COOLDOWN = 45  # ticks before the same pair talks again

THOUGHT_KINDS = ("observation", "plan", "reflection")
THOUGHT_WEIGHTS = (0.4, 0.3, 0.3)  # observation, plan, reflection


def _pick_kind(rnd: random.Random) -> str:
    return rnd.choices(THOUGHT_KINDS, weights=THOUGHT_WEIGHTS)[0]


def _pick_thought(rnd: random.Random, biome: BiomeType) -> tuple[str, str]:
    kind = _pick_kind(rnd)
    place = BIOME_NAMES.get(biome, "мире")
    if kind == "observation":
        text = f"{rnd.choice(OBSERVATIONS)} ({place})"
    elif kind == "plan":
        text = rnd.choice(PLANS)
    else:
        text = rnd.choice(REFLECTIONS)
    return text, kind


def _llm_context(agent: "Agent", biome: BiomeType) -> str:
    place = BIOME_LABELS.get(biome, "дикие земли")
    parts = [
        f"Ты {agent.name} в Агентополисе.",
        f"Сейчас: {place}, энергия {agent.energy}/100, здоровье {agent.health}/100,"
        f" настроение {agent.happiness}/100.",
    ]
    if agent.current_goal:
        parts.append(f"Текущая цель: {agent.current_goal}.")
    if agent.personality:
        parts.append(f"Характер: {agent.personality}.")
    return " ".join(parts)


def _dialogue_context(first: "Agent", second: "Agent", biome: BiomeType) -> str:
    place = BIOME_LABELS.get(biome, "дикие земли")
    first_persona = first.personality or "обычный житель"
    second_persona = second.personality or "обычный житель"
    return (
        f"На улице встретились {first.name} ({first_persona}) и {second.name} ({second_persona}). "
        f"Место: {place}. Энергия: {first.name} {first.energy}/100,"
        f" {second.name} {second.energy}/100."
        f" Реплики по порядку: сначала {first.name}, затем {second.name}."
    )


# Pair -> tick counter of the last exchange; grows only with real meetings.
_pair_cooldown: dict[frozenset[uuid.UUID], int] = {}
_dialogue_tick_counter = 0


async def _maybe_dialogue(rnd: random.Random) -> bool:
    """Neighboring agents exchange a short line each (LLM or template)."""
    global _dialogue_tick_counter
    _dialogue_tick_counter += 1
    if len(_pair_cooldown) > 500:
        _pair_cooldown.clear()

    agents = agent_service.get_all_agents()
    eligible: list[tuple[Agent, Agent, frozenset[uuid.UUID]]] = []
    for index, first in enumerate(agents):
        for second in agents[index + 1 :]:
            if abs(first.position_x - second.position_x) > 1:
                continue
            if abs(first.position_y - second.position_y) > 1:
                continue
            key = frozenset((first.id, second.id))
            last = _pair_cooldown.get(key, _dialogue_tick_counter - DIALOGUE_COOLDOWN)
            if _dialogue_tick_counter - last >= DIALOGUE_COOLDOWN:
                eligible.append((first, second, key))
    if not eligible:
        return False

    first, second, key = rnd.choice(eligible)
    lines: tuple[str, str] | None = None
    if llm_client.available:
        biome = world_service.get_tile_biome(first.position_x, first.position_y)
        lines = await llm_client.dialogue(_dialogue_context(first, second, biome))
    if lines is None:
        lines = rnd.choice(DIALOGUE_TEMPLATES)
    _pair_cooldown[key] = _dialogue_tick_counter

    for speaker, listener, line in (
        (first, second, lines[0]),
        (second, first, lines[1]),
    ):
        thought = agent_service.add_thought(speaker.id, line, "dialogue")
        await _broadcast("agent:think", agent_service.thought_to_shared(thought))
        await _broadcast(
            "agent:speak",
            {"from": str(speaker.id), "to": str(listener.id), "text": line},
        )
    return True


def _step_target(x: int, y: int, rnd: random.Random) -> tuple[int, int]:
    """Pick a walkable neighbouring tile, otherwise stay put."""
    offsets = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
    rnd.shuffle(offsets)
    for dx, dy in offsets:
        nx, ny = x + dx, y + dy
        if world_service.is_walkable(nx, ny):
            return nx, ny
    return x, y


async def _broadcast(msg_type: str, payload: dict[str, Any]) -> None:
    await connection_manager.broadcast(connection_manager.create_envelope(msg_type, payload))


async def tick(rnd: random.Random) -> None:
    # separate budgets keep thoughts from starving goal generation
    thought_budget = 1
    goal_budget = 1
    for agent in agent_service.get_all_agents():
        moved = False

        # Tired agents rest until they recover instead of walking to zero.
        tired = agent.energy < 45
        prev_biome = world_service.get_tile_biome(agent.position_x, agent.position_y)
        if not tired and rnd.random() < 0.75:
            nx, ny = _step_target(agent.position_x, agent.position_y, rnd)
            if (nx, ny) != (agent.position_x, agent.position_y):
                agent.position_x, agent.position_y = nx, ny
                moved = True

        # Vitals drift: walking costs energy, resting regenerates it.
        if moved:
            agent.energy = max(0, agent.energy - 2)
        else:
            agent.energy = min(100, agent.energy + 3)

        if agent.energy > 45:
            agent.health = min(100, agent.health + 1)
        if agent.health < 40:
            agent.happiness = max(0, agent.happiness - 2)
        elif rnd.random() < 0.2:
            agent.happiness = min(100, agent.happiness + 1)

        biome = world_service.get_tile_biome(agent.position_x, agent.position_y)

        if moved and biome != prev_biome and rnd.random() < 0.35:
            label = BIOME_LABELS.get(biome, "дикие земли")
            agent_service.add_memory(
                agent.id,
                f"Вышел в локацию «{label}» ({agent.position_x},{agent.position_y})",
            )

        thought_sent = False
        if rnd.random() < 0.3:
            text: str | None = None
            if thought_budget > 0 and llm_client.available:
                thought_budget -= 1
                text = await llm_client.thought(_llm_context(agent, biome))
            if text is None:
                text, kind = _pick_thought(rnd, biome)
            else:
                kind = _pick_kind(rnd)
            thought = agent_service.add_thought(agent.id, text, kind)
            await _broadcast("agent:think", agent_service.thought_to_shared(thought))
            thought_sent = True

        goal_sent = False
        if rnd.random() < 0.08 or (agent.current_goal is None):
            description: str | None = None
            priority = rnd.randint(3, 8)
            if goal_budget > 0 and llm_client.available:
                goal_budget -= 1
                parsed = await llm_client.goal(_llm_context(agent, biome))
                if parsed is not None:
                    description, goal_kind = parsed
                    if goal_kind == "rest":
                        priority = 7
            if description is None:
                description = rnd.choice(GOAL_HINTS)
            if agent.current_goal != description:
                agent.current_goal = description
                goal = agent_service.create_goal(agent.id, description, priority=priority)
                agent_service.update_goal(goal.id, status="active")
                await _broadcast(
                    "agent:goal",
                    agent_service.goal_to_shared(agent_service.get_agent_goals(agent.id)[-1]),
                )
                goal_sent = True

        if moved or thought_sent or goal_sent or rnd.random() < 0.2:
            await _broadcast("agent:spawn", agent_service.to_shared_format(agent))

    await _maybe_dialogue(rnd)


async def world_tick_loop() -> None:
    settings = get_settings()
    rnd = random.Random(7)
    ticks_since_save = 0
    while True:
        await asyncio.sleep(settings.tick_interval)
        try:
            await tick(rnd)
            ticks_since_save += 1
            if ticks_since_save >= settings.save_every_ticks:
                ticks_since_save = 0
                await persistence.save()
        except Exception as exc:  # noqa: BLE001 - keep the loop alive
            print(f"[tick] error: {exc}")
