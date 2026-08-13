"""Shared deterministic grading result."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GradeResult:
    outcome: str
    detail: str = ""

    @property
    def passed(self) -> bool:
        return self.outcome == "pass"
