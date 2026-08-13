"""Stable namespace-separated random-number generation."""

from __future__ import annotations

import hashlib
import random


def rng_for(seed: int, namespace: str) -> random.Random:
    """Return a deterministic RNG isolated from every other generator."""

    material = f"tokenticker:v0:{namespace}:{seed}".encode("utf-8")
    derived_seed = int.from_bytes(hashlib.sha256(material).digest()[:16], "big")
    return random.Random(derived_seed)
