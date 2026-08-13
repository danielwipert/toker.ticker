"""Strict JSON response parsing shared by deterministic graders."""

from __future__ import annotations

import json
from typing import Any


def parse_json_object(response: str) -> dict[str, Any]:
    def reject_nonstandard_constant(value: str) -> None:
        raise ValueError(f"non-standard JSON constant is not allowed: {value}")

    value = json.loads(response.strip(), parse_constant=reject_nonstandard_constant)
    if not isinstance(value, dict):
        raise ValueError("response must be a JSON object")
    return value


def strict_json_equal(actual: Any, expected: Any) -> bool:
    """Compare JSON-shaped values without Python's bool/number coercions."""

    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            strict_json_equal(actual[key], expected[key]) for key in expected
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            strict_json_equal(actual_item, expected_item)
            for actual_item, expected_item in zip(actual, expected)
        )
    return actual == expected
