"""Public suite-generation interface."""

from __future__ import annotations

import json

from generator.coding import generate_coding_task
from generator.extraction import generate_extraction_task
from generator.models import TaskInstance
from generator.reasoning import generate_reasoning_task


def generate_suite(seed: int) -> tuple[TaskInstance, TaskInstance, TaskInstance]:
    """Generate one admitted task for each MVP category in canonical order."""

    return (
        generate_coding_task(seed),
        generate_extraction_task(seed),
        generate_reasoning_task(seed),
    )


def generate_suite_json(seed: int, *, indent: int | None = None) -> str:
    """Serialize a suite deterministically for publication and reproduction."""

    return json.dumps(
        [task.to_dict() for task in generate_suite(seed)],
        sort_keys=True,
        separators=(",", ":") if indent is None else None,
        ensure_ascii=False,
        indent=indent,
    )
