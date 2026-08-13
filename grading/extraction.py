"""Exact-match grader for extraction tasks."""

from __future__ import annotations

from typing import Any, Mapping

from grading.json_response import parse_json_object, strict_json_equal
from grading.models import GradeResult


def grade_extraction(response: str, expected: Mapping[str, Any]) -> GradeResult:
    try:
        parsed = parse_json_object(response)
    except (TypeError, ValueError) as exc:
        return GradeResult("fail_extract", str(exc))
    if strict_json_equal(parsed, dict(expected)):
        return GradeResult("pass")
    return GradeResult("fail_tests", "parsed fields did not exactly match planted ground truth")
