"""Procedural task generator — seeded, reproducible instances (amendment A8)."""

from generator.models import GENERATOR_VERSION, TASK_SUITE_VERSION, TaskInstance
from generator.suite import generate_suite, generate_suite_json

__all__ = [
    "GENERATOR_VERSION",
    "TASK_SUITE_VERSION",
    "TaskInstance",
    "generate_suite",
    "generate_suite_json",
]
