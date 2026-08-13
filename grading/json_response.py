"""Strict JSON response parsing shared by deterministic graders."""

from __future__ import annotations

import json
from typing import Any


def parse_json_object(response: str) -> dict[str, Any]:
    value = json.loads(response.strip())
    if not isinstance(value, dict):
        raise ValueError("response must be a JSON object")
    return value
