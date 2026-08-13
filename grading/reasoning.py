"""Verifiable-final-answer grader for reasoning tasks."""

from __future__ import annotations

from typing import Any

from grading.json_response import parse_json_object, strict_json_equal
from grading.models import GradeResult


def grade_reasoning(response: str, expected: Any) -> GradeResult:
    try:
        parsed = parse_json_object(response)
    except (TypeError, ValueError) as exc:
        return GradeResult("fail_extract", str(exc))
    if set(parsed) != {"answer"}:
        return GradeResult("fail_extract", "response must contain only the `answer` key")
    if strict_json_equal(parsed["answer"], expected):
        return GradeResult("pass")
    return GradeResult("fail_tests", "final answer did not match computed ground truth")
