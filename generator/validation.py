"""Validation helpers for trusted generator-owned reference artifacts only."""

from __future__ import annotations

from typing import Any

from generator.models import TaskInstance


def validate_coding_reference(task: TaskInstance) -> None:
    """Assert that trusted reference code passes its emitted unit-test cases.

    This function must never receive model-produced code. The hardened execution
    sandbox for untrusted model output is a separate Block 0.8 deliverable.
    """

    if task.category != "coding":
        raise ValueError("reference validation only applies to coding tasks")

    truth = task.ground_truth
    namespace: dict[str, Any] = {}
    safe_builtins = {"int": int, "str": str, "max": max, "sorted": sorted}
    exec(  # noqa: S102 - trusted, generator-owned reference source only
        compile(str(truth["reference_solution"]), "<generator-reference>", "exec"),
        {"__builtins__": safe_builtins},
        namespace,
    )
    function = namespace[str(truth["function_name"])]
    for case in truth["unit_tests"]:
        actual = function(**case["arguments"])
        if actual != case["expected"]:
            raise AssertionError(
                f"reference failed {case['name']}: expected {case['expected']!r}, got {actual!r}"
            )
