"""Seeded arithmetic, scheduling, and constraint-satisfaction tasks."""

from __future__ import annotations

from itertools import permutations
from typing import Any, Callable

from generator.models import TaskInstance, make_task
from generator.randomness import rng_for


def _arithmetic(seed: int) -> tuple[str, Any, dict[str, Any]]:
    rng = rng_for(seed, "reasoning-arithmetic")
    opening = rng.randint(80, 180)
    changes = [rng.randint(12, 40), -rng.randint(7, 25), rng.randint(10, 35), -rng.randint(5, 20)]
    answer = opening + sum(changes)
    prompt = (
        f"A warehouse opens with {opening} units. Across four events its inventory "
        f"changes by {changes[0]:+d}, {changes[1]:+d}, {changes[2]:+d}, and {changes[3]:+d} "
        "units, in that order. What is the final inventory?"
    )
    return prompt, answer, {"event_count": 4}


def _scheduling(seed: int) -> tuple[str, Any, dict[str, Any]]:
    rng = rng_for(seed, "reasoning-scheduling")
    slots = list(range(8))
    while True:
        busy = set(rng.sample(slots, 3))
        starts = [slot for slot in range(7) if slot not in busy and slot + 1 not in busy]
        if starts:
            break
    answer_slot = starts[0]
    answer = f"{9 + answer_slot:02d}:00"
    busy_labels = [f"{9 + slot:02d}:00–{10 + slot:02d}:00" for slot in sorted(busy)]
    prompt = (
        "A workday runs from 09:00 through 17:00 in one-hour slots. A two-hour "
        f"meeting must occupy consecutive free slots. The busy slots are: {', '.join(busy_labels)}. "
        "What is the earliest possible start time?"
    )
    return prompt, answer, {"busy_slots": sorted(busy), "duration_slots": 2}


def _constraint(seed: int) -> tuple[str, Any, dict[str, Any]]:
    rng = rng_for(seed, "reasoning-constraint")
    tasks = ["Aster", "Birch", "Cedar", "Dune"]
    target = tasks[:]
    rng.shuffle(target)

    all_orders = list(permutations(tasks))
    candidate_clues: list[tuple[str, Callable[[tuple[str, ...]], bool]]] = []
    for left_index, left in enumerate(target):
        for right in target[left_index + 1 :]:
            candidate_clues.append(
                (f"{left} occurs before {right}", lambda order, a=left, b=right: order.index(a) < order.index(b))
            )
    for index, task in enumerate(target):
        candidate_clues.append(
            (f"{task} is in position {index + 1}", lambda order, t=task, i=index: order[i] == t)
        )
    rng.shuffle(candidate_clues)

    remaining = all_orders
    selected: list[str] = []
    for text, predicate in candidate_clues:
        narrowed = [order for order in remaining if predicate(order)]
        if len(narrowed) < len(remaining):
            remaining = narrowed
            selected.append(text)
        if len(remaining) == 1:
            break

    answer = list(remaining[0])
    clue_lines = "\n".join(f"- {clue}" for clue in selected)
    prompt = (
        "Four tasks—Aster, Birch, Cedar, and Dune—occupy positions 1 through 4, "
        "one task per position. Determine the full order from these clues:\n"
        f"{clue_lines}"
    )
    return prompt, answer, {"clue_count": len(selected)}


TEMPLATES = (_arithmetic, _scheduling, _constraint)


def generate_reasoning_task(seed: int) -> TaskInstance:
    selector = rng_for(seed, "reasoning-selector")
    template = selector.choice(TEMPLATES)
    problem, answer, template_metadata = template(seed)
    template_id = template.__name__.removeprefix("_") + "-v0"
    prompt = f"""{problem}

Return exactly one JSON object with the single key `answer`; do not add commentary.
The task is self-contained: do not use tools, files, or network access."""
    return make_task(
        category="reasoning",
        template_id=template_id,
        seed=seed,
        prompt=prompt,
        ground_truth={"expected": answer},
        metadata=template_metadata,
    )
