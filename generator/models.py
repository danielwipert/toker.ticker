"""Canonical Block 0.4 task-instance contract."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Any, Mapping

TASK_SUITE_VERSION = "v0"
GENERATOR_VERSION = "0.1.0"
SUPPORTED_CATEGORIES = frozenset({"coding", "extraction", "reasoning"})


@dataclass(frozen=True)
class TaskInstance:
    """One reproducible task plus the private material needed to verify it."""

    task_suite_version: str
    generator_version: str
    category: str
    template_id: str
    instance_id: str
    seed: int
    prompt: str
    ground_truth: Mapping[str, Any]
    metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        if self.category not in SUPPORTED_CATEGORIES:
            raise ValueError(f"unsupported deterministic category: {self.category}")
        if not self.prompt.strip():
            raise ValueError("task prompt cannot be empty")
        if not self.ground_truth:
            raise ValueError("deterministic tasks require ground truth")
        if self.metadata.get("requires_web") is not False:
            raise ValueError("v0 tasks must explicitly require no web access")
        if self.metadata.get("requires_tools") is not False:
            raise ValueError("v0 tasks must explicitly require no tools")
        try:
            json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("task instances must be JSON serializable") from exc

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        """Return the byte-stable public representation of this instance."""

        return json.dumps(
            self.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )


def make_task(
    *,
    category: str,
    template_id: str,
    seed: int,
    prompt: str,
    ground_truth: Mapping[str, Any],
    metadata: Mapping[str, Any] | None = None,
) -> TaskInstance:
    """Build an admitted task and derive its stable content identifier."""

    full_metadata = {
        "requires_tools": False,
        "requires_web": False,
        **(metadata or {}),
    }
    identity_payload = {
        "task_suite_version": TASK_SUITE_VERSION,
        "generator_version": GENERATOR_VERSION,
        "category": category,
        "template_id": template_id,
        "seed": seed,
        "prompt": prompt,
        "ground_truth": ground_truth,
        "metadata": full_metadata,
    }
    canonical = json.dumps(
        identity_payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return TaskInstance(
        instance_id=f"{category}-{digest}",
        **identity_payload,
    )
